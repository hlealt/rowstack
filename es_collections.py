"""EmulationStation custom collections for JSM (SPEC.md § v2 › Collections), extended for Row
Stack (SPEC.md § Collections and favourites) with two more pending op kinds: "setting" (one
es_settings.cfg value, edited in place) and "favorite" (one game's `<favorite>` row).

A third op kind, "played" ({"op": "played", "game": "<system>/<path>", "playcount": <int>,
"lastplayed": "<YYYYMMDDTHHMMSS>"}), rides the same gamelist path as "favorite": Row Stack, not
EmulationStation, launches the game, so nothing else would ever update "last played".

A fourth, "collection_delete" ({"op": "collection_delete", "name": "<collection>"}), is the
destructive one (SPEC.md § Round 2, item 18): it backs up and removes that collection's
`custom-<name>.cfg` and drops the name from CollectionSystemsCustom. EmulationStation's own
automatic collections (Favorites, Last played, All games) are REFUSED, never deleted.

A fifth, "collection_rename" ({"op": "collection_rename", "name": "<old>", "to": "<new>"}), is
the rename the Collections row's edit screen stages. It is a create plus a delete and reuses both:
`replay` moves the member list onto the new name, so `apply`'s write loop writes
`custom-<new>.cfg` and `enable_in_settings` turns the new name on, and `_delete_names` reports the
OLD name, so the same `_apply_deletes` that serves "collection_delete" backs up and removes
`custom-<old>.cfg` and drops it from CollectionSystemsCustom. Deletes run LAST in `apply`, so the
new file is on disk before the old one goes. EmulationStation is renamed with us - it reads the
same folder - which is the whole point of renaming the file rather than aliasing the name in Row
Stack only (owner ruling 2026-09-14).

ponytail: a rename that changes only LETTER CASE ("party" -> "Party") is safe on the device, whose
filesystem is case-sensitive: the new file and the old one are two files, written then deleted in
that order. On a case-INSENSITIVE filesystem (the Windows test harness) they are one file, so the
delete would take the file the write just made. Upgrade path if Row Stack ever runs for real on
such a filesystem: pass the written names into `_apply_deletes` and skip a delete whose path is
`os.path.samefile` as one of them.

A sixth, "script" ({"op": "script", "cmd": "<shell command>", "label": "<name>", and for one
staged by a settings ROW also "row": "<row key>", "value": <the value picked>, "base": <the value
on disk when the sitting began>}), is settings.py's `stage: True` items - Quick Mode, the Video
Boot pair, the LED pair, Set device model (named "Which handheld this is" until 2026-09-16) - which cannot run in process: they are stock
ArkOS scripts and Row Stack is EmulationStation's own child
(archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/schema.md, "the staged script op"). It runs LAST of every op
kind, after every collection file, setting and delete this batch already wrote, and it is the one
kind whose failure never keeps collections-pending.json alive: unlike a "setting" op, these
commands are not all safe to replay blind on the next run.

⚠ `row` is what makes a settings row stage ONE op however many times it is pressed, and `base` is
what lets a press that returns the row to where it started CANCEL it instead of queueing a second
toggle - `stage()` below owns both rules and says what went wrong without them.

Reads the `custom-<name>.cfg` sets, stages JSM's/Row Stack's edits in `collections-pending.json`,
and applies them all with EmulationStation STOPPED (`python3 es_collections.py --apply`, run by
JSM.sh/RowStack.sh): EmulationStation rewrites enabled collection files and es_settings.cfg from
memory when it exits, so a file written while it runs is lost. Never writes a collection file, a
gamelist or es_settings.cfg outside `apply`; a "setting" op never touches any line but its own, a
"favorite" op never touches any row but its own game's.
Python 3.7, stdlib only.
"""
import argparse
import fnmatch
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from xml.etree.ElementTree import ParseError

import health_checks
import library

import engine_path
engine_path.add_to_path()  # puts the game-library engine's core/ on sys.path

from core import backup as backup_core  # noqa: E402
from core import gamelist as gamelist_core  # noqa: E402

_FAVORITE_RE = re.compile(rb"<favorite>.*?</favorite>", re.S)
_PLAYCOUNT_RE = re.compile(rb"<playcount>.*?</playcount>", re.S)
_LASTPLAYED_RE = re.compile(rb"<lastplayed>.*?</lastplayed>", re.S)
_PATH_TAG_RE = re.compile(rb"<path>.*?</path>", re.S)
_LASTPLAYED_VALUE_RE = re.compile(r"^\d{8}T\d{6}$")

PENDING = "collections-pending.json"
SETTING = "CollectionSystemsCustom"
_BAD_NAME_RE = re.compile(r"[/\\\x00-\x1f]")

# EmulationStation's own automatic collections (es_settings.cfg CollectionSystemsAuto =
# "all,favorites,recent"). They have no custom-*.cfg of ours; a delete op naming one is refused.
AUTO_COLLECTIONS = ("all games", "favorites", "last played")


def collections_dir():
    """The device collections folder; JSM_COLLECTIONS_DIR overrides it on the PC."""
    return os.environ.get("JSM_COLLECTIONS_DIR") or "/home/ark/.emulationstation/collections"


def es_settings_path(root):
    """The first es_settings.cfg that exists, in Health's own candidate order, or None."""
    return next((p for p in health_checks._es_settings_candidates(root) if os.path.isfile(p)), None)


def collection_name(filename):
    """`custom-Fighting.cfg` -> `Fighting`."""
    name = filename
    if name.startswith("custom-"):
        name = name[7:]
    if name.endswith(".cfg"):
        name = name[:-4]
    return name


def read_sets(folders):
    """[{name, source_file, paths}] from every readable folder, first folder wins a name, plus
    (files, lines, unreadable_folders). Health's export and JSM's popup read through this."""
    sets = []
    seen = set()
    unreadable = []
    n_lines = 0
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            unreadable.append(folder)
            continue
        for name in names:
            if not fnmatch.fnmatch(name, "custom-*.cfg") or name in seen:
                continue
            seen.add(name)
            try:
                with open(os.path.join(folder, name), "r", encoding="utf-8", errors="replace") as f:
                    paths = [line for line in f.read().splitlines() if line.strip()]
            except OSError:
                continue
            n_lines += len(paths)
            sets.append({"name": collection_name(name), "source_file": name, "paths": paths})
    return sets, len(sets), n_lines, unreadable


def game_path(root, game_id):
    """The absolute path EmulationStation stores for a game: `<root>/<id>`, always `/`-joined."""
    return root.rstrip("/\\").replace("\\", "/") + "/" + game_id


def _load_pending(app_dir):
    try:
        with open(os.path.join(app_dir, PENDING), "r", encoding="utf-8") as f:
            data = json.load(f)
        ops = data.get("ops")
        return ops if isinstance(ops, list) else []
    except (OSError, ValueError):
        return []


def replay(members, ops):
    """Applies ops in order to {name: [paths]} (a new dict); a create of an existing name is a no-op,
    an add of a present path or a remove of an absent one changes nothing, and a "collection_delete"
    drops the name entirely - so `current()` stops offering a collection the moment its delete is
    staged, and `apply()` never writes a file it is about to remove."""
    out = dict((k, list(v)) for k, v in members.items())
    for op in ops:
        name = op.get("name")
        if not name:
            continue
        if op.get("op") == "create":
            out.setdefault(name, [])
        elif op.get("op") == "add":
            paths = out.setdefault(name, [])
            if op.get("path") not in paths:
                paths.append(op["path"])
        elif op.get("op") == "remove" and name in out:
            out[name] = [p for p in out[name] if p != op.get("path")]
        elif op.get("op") == "collection_delete":
            out.pop(name, None)
        elif op.get("op") == "collection_rename":
            to = (op.get("to") or "").strip()
            # a rename onto a name that already exists would silently swallow that collection's
            # games; the edit screen refuses it (`valid_name`) and this is the backstop
            if to and name in out and to not in out:
                out[to] = out.pop(name)
    return out


def overlay_records(app_dir, games):
    """Apply the staged "favorite" and "played" ops to `games` (in place) and return it.

    The ops in collections-pending.json are the truth about a game's star and its play count until
    RowStack.sh applies them to the gamelists with EmulationStation stopped. The gamelists - and
    therefore every record parsed out of a slice file - still say what they said BEFORE he pressed
    the button, so a page built from freshly-read records shows the old state and he presses it
    again (review.md finding 1). `replay` above does the same job for collection MEMBERSHIP; this
    does it for the two fields that live on the record itself.

    Idempotent, so applying it to a list that already went through it changes nothing, and safe on
    a torn pending file (`_load_pending` returns [] for one).
    """
    staged = {}
    for op in _load_pending(app_dir):
        if op.get("op") in ("favorite", "played") and op.get("game"):
            staged.setdefault(op["game"], []).append(op)
    if not staged:
        return games
    for game in games:
        for op in staged.get(game.get("id")) or ():
            if op.get("op") == "played":
                if isinstance(op.get("playcount"), int) and not isinstance(op["playcount"], bool):
                    game["playcount"] = op["playcount"]
                if op.get("lastplayed"):
                    game["lastplayed"] = op["lastplayed"]
            else:
                game["favorite"] = bool(op.get("on"))
    return games


def staged_game_ids(app_dir, kind):
    """The game ids carrying a staged op of `kind` ("favorite" or "played").

    `library.load_flagged` reads Favorites and Last played from the flag lists the SCAN recorded,
    and a star pressed this session is in none of them - the gamelists still say what they said
    before he pressed it. This is the set that must be read anyway so `overlay_records` has a
    record to put the staged state on; library.py cannot ask for it itself (importing this module
    there closes an import cycle), so the caller passes it in."""
    return set(op["game"] for op in _load_pending(app_dir)
               if op.get("op") == kind and op.get("game"))


def current(app_dir, folder=None):
    """{name: [paths]} as JSM should show it: the files overlaid with the pending ops."""
    sets = read_sets([folder or collections_dir()])[0]
    return replay(dict((s["name"], s["paths"]) for s in sets), _load_pending(app_dir))


def valid_name(name, existing):
    name = (name or "").strip()
    return bool(name) and not _BAD_NAME_RE.search(name) and name not in existing


def _rewrite_pending(app_dir, ops):
    """collections-pending.json becomes exactly `ops`, in ONE atomic write - or is removed when
    `ops` is empty, because a pending file that exists at all makes RowStack.sh re-run the apply
    at the next start and keeps the header's attention mark up, even with nothing in it to apply.

    The single writer of that file: `stage()` and `apply()`'s retry path both come here, so
    "how the file is written" is decided in one place and cannot drift between them."""
    if not ops:
        _remove_pending(app_dir)
        return
    fd, tmp = tempfile.mkstemp(dir=app_dir, prefix=".tmp-pending-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps({"ops": ops}, ensure_ascii=False))
    os.replace(tmp, os.path.join(app_dir, PENDING))


def stage(app_dir, new_ops):
    """Appends ops to collections-pending.json in one atomic write. An empty ops list is a no-op:
    a pending file holding nothing still makes RowStack.sh/JSM.sh re-run the apply at the next
    start, for nothing.

    ⚠ ONE exception to "appends": an op carrying a `row` (a System-row settings row's key)
    REPLACES whatever was already staged for that same row. A settings row has exactly one target
    value, so the file must hold exactly one op for it. Without this, every press queued another
    one - on 2026-09-15 a single sitting on one row left FOURTEEN copies, and because each copy
    runs a stock script that restarts EmulationStation, the way out of Row Stack became fourteen
    consecutive restarts: the "EmulationStation reboots nonstop" the owner reported.

    An op with a `row` and NO `cmd` CANCELS that row instead of staging anything. It is what
    settings.py stages when the owner walks a value back to where it started - which matters most
    on the self-replacing pairs (the LED colour, Resume last game), where "both directions run the
    same toggle script" means two presses must net out to NOTHING, not to running the toggle
    twice. When cancelling empties the file, the file is REMOVED, because a pending file that
    exists at all costs a stop/apply/start cycle on the next exit."""
    new_ops = list(new_ops)
    if not new_ops:
        return
    superseded = set(op["row"] for op in new_ops if op.get("row"))
    ops = [op for op in _load_pending(app_dir) if op.get("row") not in superseded]
    ops += [op for op in new_ops if op.get("cmd") or not op.get("row")]
    _rewrite_pending(app_dir, ops)


def membership_ops(members, name, paths, on):
    """The add/remove ops that make every path in/out of `name`, skipping ones already there."""
    have = set(members.get(name) or [])
    if on:
        return [{"op": "add", "name": name, "path": p} for p in paths if p not in have]
    return [{"op": "remove", "name": name, "path": p} for p in paths if p in have]


def enable_in_settings(text, names):
    """es_settings.cfg text with `names` appended to CollectionSystemsCustom (created before
    </config> when absent). Every other line is returned byte-identical."""
    line_re = re.compile(r'(<string name="%s" value=")([^"]*)(" */>)' % SETTING)
    m = line_re.search(text)
    if m:
        have = [n for n in m.group(2).split(",") if n]
        add = [n for n in names if n not in have]
        if not add:
            return text
        return text[:m.start(2)] + ",".join(have + add) + text[m.end(2):]
    if not names:
        return text
    line = '<string name="%s" value="%s" />\n' % (SETTING, ",".join(names))
    idx = text.rfind("</config>")
    return text + line if idx < 0 else text[:idx] + line + text[idx:]


def disable_in_settings(text, names):
    """es_settings.cfg text with `names` dropped from CollectionSystemsCustom. The mirror of
    `enable_in_settings`, and it matches names the same way - raw, exactly as that function wrote
    them. Dropping the LAST name KEEPS the row with an empty value (`value=""`): that is what
    EmulationStation itself writes when no custom collection is enabled, it stays valid XML, and
    `enable_in_settings` refills the same row later (its `[n for n in ... if n]` already reads an
    empty value as no names). An absent row, or a name that is not in the value, returns the text
    byte-identical - including the ScreenScraper login lines."""
    line_re = re.compile(r'(<string name="%s" value=")([^"]*)(" */>)' % SETTING)
    m = line_re.search(text)
    if not m:
        return text
    have = [n for n in m.group(2).split(",") if n]
    keep = [n for n in have if n not in names]
    if keep == have:
        return text
    return text[:m.start(2)] + ",".join(keep) + text[m.end(2):]


def _delete_names(ops, after):
    """Every name whose `custom-<name>.cfg` this run must remove, in staged order, without repeats:
    each "collection_delete" op's name, plus the OLD name of each "collection_rename" - a rename's
    members have already been replayed onto the new name, so the old file is now a stale duplicate
    and goes the same way a deleted one does.

    ⚠ `after` - the end state `replay()` resolved - is the ONE authority on what still exists, and
    a name alive in it is NEVER deleted here. Reading the raw ops alone answered a different
    question ("was this name ever deleted or renamed away?") and got the batch wrong whenever a
    name came BACK: deleting a collection and then making a new one with the same name wrote the
    new file and then removed it, and renaming A->B and back to A deleted A's file outright
    (2026-09-15). That was two independent resolutions of one fact; there is now one."""
    out = []
    for op in ops:
        if op.get("op") not in ("collection_delete", "collection_rename"):
            continue
        name = (op.get("name") or "").strip()
        # a rename that goes nowhere (same name, or no target) must not delete the collection
        if op.get("op") == "collection_rename" and (op.get("to") or "").strip() in ("", name):
            continue
        if name and name not in out and name not in after:
            out.append(name)
    return out


def _apply_deletes(ops, folder, settings, after):
    """Removes each "collection_delete" op's `custom-<name>.cfg` from `folder` - backed up FIRST
    with core/backup.py's numbered `.bak-collection-delete.N` (never overwritten, unlike
    `_backup_once`, whose single `.bak-jsm` may already hold an older revision) - and then drops
    the names from CollectionSystemsCustom, re-reading es_settings.cfg from disk so the
    `enable_in_settings` and "setting" writes that ran before it are never clobbered.

    Nothing raises out of here: an escaping exception would leave collections-pending.json on
    disk, and the apply would just re-run at every later start and game end, forever, with the
    header's attention mark stuck on.

    -> {"removed": [names whose file this run deleted],
        "missing": [names with no file - already gone, or the op replayed; never an error],
        "refused": [an automatic collection, a name with a path separator, or a file the card
                    would not let us back up or remove]}"""
    result = {"removed": [], "missing": [], "refused": []}
    names = _delete_names(ops, after)
    if not names:
        return result
    for name in names:
        if name.casefold() in AUTO_COLLECTIONS or _BAD_NAME_RE.search(name):
            result["refused"].append(name)  # backstop: the UI is told not to offer these
            continue
        path = os.path.join(folder, "custom-%s.cfg" % name)
        if not os.path.isfile(path):
            result["missing"].append(name)
            continue
        try:
            backup_core.backup(path, "collection-delete")
            os.remove(path)
        except OSError:
            result["refused"].append(name)
            continue
        result["removed"].append(name)
    drop = result["removed"] + result["missing"]  # a name with no file still leaves the setting
    if drop and settings:
        # ponytail: an es_settings.cfg that cannot be read or written here leaves the name in
        # CollectionSystemsCustom with the file gone - EmulationStation then shows that collection
        # empty. The destructive half is done and reported; re-staging the same delete drops the
        # name (the file is "missing", the setting edit retried). Upgrade path if that is not
        # enough: a fourth bucket and keeping the pending file, the way settings_skipped does.
        try:
            text = _read_text(settings)
            if text is not None:
                new_text = disable_in_settings(text, drop)
                if new_text != text:
                    _backup_once(settings)
                    _write(settings, new_text)
        except OSError:
            pass
    return result


def _set_setting(text, name, value):
    """es_settings.cfg text with `name`'s row value set to `value` (edited in place), or a new
    `<string name="name" value="value" />` row appended before `</config>` when absent. Every
    other line, and the row's own tag/attributes, are returned byte-identical. Both name and
    value are XML-escaped: a bare `"`, `&` or `<` would produce a file EmulationStation's parser
    rejects, losing every setting including the ScreenScraper login.
    `value` None REMOVES the row's line: EmulationStation's own "use the default" for a sparse key -
    an absent `<system>.governor` means "follow GlobalPerformanceGovernor". Never "" for that: the
    Emulators card legitimately writes `<system>.core` = "" for an emulator with no cores."""
    name = html.escape(name)
    line_re = re.compile(r'(<\w+ name="%s" value=")([^"]*)(" */>)' % re.escape(name))
    m = line_re.search(text)
    if value is None:
        if not m:
            return text
        start = text.rfind("\n", 0, m.start()) + 1
        end = text.find("\n", m.end())
        return text[:start] + (text[end + 1:] if end >= 0 else text[m.end():])
    value = html.escape(value)
    if m:
        return text if m.group(2) == value else text[:m.start(2)] + value + text[m.end(2):]
    line = '<string name="%s" value="%s" />\n' % (name, value)
    idx = text.rfind("</config>")
    return text + line if idx < 0 else text[:idx] + line + text[idx:]


def _apply_settings(ops, settings_path):
    """Edits `settings_path` in place for every "setting" op; returns (changed names, skipped
    names). A value already matching changes nothing. A settings file that is missing or cannot
    be decoded is NOT applied and reports every name as skipped, so apply() keeps the pending
    file instead of destroying the owner's staged choice in silence."""
    names = [op["name"] for op in ops if op.get("op") == "setting" and op.get("name")]
    if not names:
        return [], []
    text = _read_text(settings_path) if settings_path else None
    if text is None:
        return [], names
    changed = []
    for op in ops:
        if op.get("op") != "setting" or not op.get("name"):
            continue
        new_text = _set_setting(text, op["name"], op["value"] if "value" in op else "")
        if new_text != text:
            text = new_text
            changed.append(op["name"])
    if changed:
        _backup_once(settings_path)
        _write(settings_path, text)
    return changed, []


def _favorite_block(block, on):
    """`block` with its `<favorite>` row set/cleared, or None when already in that state."""
    m = _FAVORITE_RE.search(block)
    if on:
        if m:
            return None if m.group(0) == b"<favorite>true</favorite>" else (
                block[:m.start()] + b"<favorite>true</favorite>" + block[m.end():])
        close = block.rfind(b"</game>")
        return block[:close] + b"<favorite>true</favorite>" + block[close:]
    if m is None or m.group(0) == b"<favorite>false</favorite>":
        return None  # already not a favourite: no rewrite, no new .bak-favorite.N
    return block[:m.start()] + block[m.end():]


def _playcount_value(value):
    """The bytes of a "played" op's playcount, or None when it is not a whole number."""
    try:
        return str(int(value)).encode("ascii")
    except (TypeError, ValueError):
        return None


def _lastplayed_value(value):
    """The bytes of a "played" op's lastplayed in EmulationStation's own `%Y%m%dT%H%M%S` shape,
    or None: nothing else is ever written into the row."""
    if isinstance(value, str) and _LASTPLAYED_VALUE_RE.match(value):
        return value.encode("ascii")
    return None


def _played_block(block, playcount, lastplayed):
    """`block` with `<playcount>`/`<lastplayed>` set to those values - each tag replaced in place
    when present, created just before `</game>` when absent, every other tag byte-identical - or
    None when the block already holds exactly them. An unusable value is skipped, never written."""
    new = block
    for regex, tag, value in ((_PLAYCOUNT_RE, b"playcount", _playcount_value(playcount)),
                              (_LASTPLAYED_RE, b"lastplayed", _lastplayed_value(lastplayed))):
        if value is None:
            continue
        row = b"<" + tag + b">" + value + b"</" + tag + b">"
        m = regex.search(new)
        if m is None:
            close = new.rfind(b"</game>")
            new = new[:close] + row + new[close:]
        elif m.group(0) != row:
            new = new[:m.start()] + row + new[m.end():]
    return None if new == block else new


def _edit_block(block, op):
    """The op's edit of one `<game>` block, or None when the block already holds that state."""
    if op.get("op") == "played":
        return _played_block(block, op.get("playcount"), op.get("lastplayed"))
    return _favorite_block(block, bool(op.get("on")))


def _block_index(raw):
    """{`<path>...</path>` bytes: [blocks]} for one gamelist, built ONCE per system.
    find_game_block re-runs the whole-file block regex for every entry, which turns a big batch
    into minutes of black screen; the needles it matches are exactly these keys."""
    index = {}
    for block in gamelist_core.game_blocks(raw):
        m = _PATH_TAG_RE.search(block)
        if m:
            index.setdefault(m.group(0), []).append(block)
    return index


def _find_block(index, rel):
    """find_game_block's own semantics over the prebuilt index: the ArkOS `./` form first, then
    the bare Recalbox form; a duplicate `<path>` raises ValueError exactly as it does."""
    for prefix in (True, False):
        hits = index.get(gamelist_core.path_needle(rel, prefix=prefix))
        if hits:
            if len(hits) > 1:
                raise ValueError("expected <=1 match for %s, got %s" % (rel, len(hits)))
            return hits[0]
    return None


def _report_missing(result, op, game_id):
    result["played" if op.get("op") == "played" else "favorites"]["missing"].append(game_id)


def _record_change(changes, op, game_id):
    """The op's edit as the fields a RESCAN of the row we just wrote would produce - int
    playcount, raw lastplayed text, bool favorite - merged into `changes[game id]`.

    Mirrors `_played_block` exactly, including what it SKIPS: a playcount that is not a whole
    number and a lastplayed that is not EmulationStation's `%Y%m%dT%H%M%S` are never written into
    the row, so they must never be written into the cache either. Ops are merged in the order they
    were staged, which is the order they went into the gamelist, so two presses on one game settle
    the same way in both places."""
    fields = changes.setdefault(game_id, {})
    if op.get("op") != "played":
        fields["favorite"] = bool(op.get("on"))
        return
    if _playcount_value(op.get("playcount")) is not None:
        fields["playcount"] = int(op["playcount"])
    if _lastplayed_value(op.get("lastplayed")) is not None:
        fields["lastplayed"] = op["lastplayed"]


def _mark_stale_quietly(app_dir, system):
    """`library.mark_stale`, with nothing able to escape it.

    It is called from the `except Exception` backstop in `_apply_game_ops`, and an exception
    raised INSIDE that backstop escapes `_apply_game_ops` exactly as the one it was catching
    would have - leaving collections-pending.json on disk, so the apply just re-runs at every
    later start and game end, forever, with the header's attention mark stuck on. `mark_stale`
    guards only OSError itself, so the guard it needs has to live here."""
    try:
        library.mark_stale(app_dir, system)
    except Exception as exc:      # noqa: BLE001 - the backstop's own backstop; see above
        print("could not mark %s for a rescan: %r" % (system, exc), file=sys.stderr)


def _apply_game_ops(ops, root, app_dir=None):
    """Applies every "favorite" and "played" op to its own game's gamelist row, through
    core/gamelist.py, with the backup step rowfix uses (core/backup.py, numbered, never
    overwritten), an ATOMIC write and the re-parse rowfix.py:51 does. A game whose system's
    gamelist.xml or row is missing or ambiguous, and an edit that would not re-parse, are
    reported in "missing" - nothing raises out of here, because an escaping exception would
    leave collections-pending.json on disk, so the apply just re-runs at every later start and
    game end, forever, with the header's attention mark stuck on.
    -> {"favorites": {"set", "cleared", "missing"}, "played": {"updated", "missing"}}"""
    result = {"favorites": {"set": [], "cleared": [], "missing": []},
              "played": {"updated": [], "missing": []}}
    game_ops = [op for op in ops if op.get("op") in ("favorite", "played") and op.get("game")]
    if not game_ops:
        return result
    by_system = {}
    for op in game_ops:
        system, sep, rel = op["game"].partition("/")
        if not sep:
            _report_missing(result, op, op["game"])
            continue
        by_system.setdefault(system, []).append((rel, op))
    for system in sorted(by_system):
        entries = by_system[system]
        gl_path = os.path.join(root, system, "gamelist.xml")
        try:
            raw = gamelist_core.read(gl_path)
            index = _block_index(raw)
        except (OSError, ValueError):
            for rel, op in entries:
                _report_missing(result, op, system + "/" + rel)
            continue
        staged = []
        for rel, op in entries:
            game_id = system + "/" + rel
            try:
                block = _find_block(index, rel)
                if block is None:
                    _report_missing(result, op, game_id)
                    continue
                new_block = _edit_block(block, op)
                if new_block is None:
                    continue
                raw = gamelist_core.replace_once(raw, block, new_block)
            except ValueError:
                _report_missing(result, op, game_id)
                continue
            staged.append((op, game_id))
        if not staged:
            continue
        try:
            gamelist_core.parse(raw)  # never write bytes the parser rejects
            # ONE pristine backup per game list, not one per apply. `backup_core.backup` never
            # overwrites and nothing prunes, and since the save moved to the end of the GAME
            # (build3) an apply happens once per game played - so a five-game SNES evening used to
            # leave five full copies of a 1.84 MB list beside it, forever. Card 1 is ~97 % full and
            # 390 KB of stray files already stopped Row Stack from starting once
            # (areas/gaming/vintage/r36h/memory/20260915-i-card-1-under-the-union-reserve-stopped-row-stack-starting.md).
            # The FIRST copy is the one worth keeping: it is the list as it was before Row Stack
            # ever touched it. The check is scoped HERE, never in core/backup.py - the PC `game-library`
            # CLI backs up the same files through that module and deletes each copy once its write is
            # verified (`backup.discard`); this `.bak-favorite` copy is the one that stays.
            if not glob.glob(gl_path + ".bak-favorite.*"):
                backup_core.backup(gl_path, "favorite")
            # Stat IMMEDIATELY before the write: this is the file as the cache should have been
            # describing it. `update_records` refuses unless the skeleton agrees with it, so a
            # gamelist someone else moved while we were not looking gets the rescan it is owed
            # instead of a "fresh" stamp on records that are already wrong.
            before_mtime = library.gamelist_mtime(root, system)
            _write_bytes(gl_path, raw)
            gamelist_core.parse(gamelist_core.read(gl_path))  # rowfix.py:51, after the write
        except (OSError, ParseError, ValueError):
            for op, game_id in staged:
                _report_missing(result, op, game_id)
            continue
        changes = {}
        for op, game_id in staged:
            _record_change(changes, op, game_id)
            if op.get("op") == "played":
                result["played"]["updated"].append(game_id)
            elif op.get("on"):
                result["favorites"]["set"].append(game_id)
            else:
                result["favorites"]["cleared"].append(game_id)
        # We are the ONLY thing that writes these three tags into a gamelist here, and we know
        # exactly which game and which fields just moved - so carry it into the cache now instead
        # of letting the next launch rescan this whole console to rediscover it (1,680 ms of a
        # 5,751 ms launch, measured on the device 2026-09-15). Any doubt inside marks the console
        # for a rescan and the launch simply costs what it used to; nothing raises out of it.
        if app_dir:
            try:
                library.update_records(app_dir, root, system, changes, before_mtime)
            except Exception as exc:      # noqa: BLE001 - see the docstring's "nothing raises"
                # The gamelist is ALREADY written and this is only the cache. Nothing may raise
                # out of this function: an escaping exception leaves collections-pending.json on
                # disk, so the apply just re-runs at every later start and game end, forever, with
                # the header's attention mark stuck on. `update_records` handles its own OSError;
                # this is the backstop for everything else, the same guard ui_health.py has always
                # had round its own index call. `mark_stale` is what makes the recovery CERTAIN rather than likely:
                # a gamelist mtime is whole seconds, so a rewrite inside the same second leaves
                # the recorded mtime matching and nothing would rescan. The cost of landing here
                # is exactly the rescan we were trying to avoid, never a wrong record.
                print("cache update raised for %s, leaving it to be rescanned: %r"
                      % (system, exc), file=sys.stderr)
                _mark_stale_quietly(app_dir, system)
    return result


# Generous: several "script" ops restart EmulationStation itself, which is real wall time on this
# hardware, not a hang. The cap exists only so a truly stuck command cannot wedge the systemd unit
# forever - leaving the console stuck on a black screen with EmulationStation never restarted -
# not to punish a slow-but-working one.
_SCRIPT_TIMEOUT = 120


def _apply_scripts(ops):
    """Runs every "script" op's `cmd` through the shell, in staged order. Nothing raises out of
    here, same reason as every other _apply_* helper: an escaping exception would leave
    collections-pending.json on disk, so the apply just re-runs at every later start and game
    end, forever, with the header's attention mark stuck on. A command that fails - a nonzero
    exit, a `_SCRIPT_TIMEOUT` timeout (treated as a failure, never a crash: a command still
    running past its budget is presumed stuck, not done), or one the shell could not even start -
    is reported and does NOT stop the ones staged after it: one broken script must not swallow
    the rest of the batch.

    Called LAST in apply(), after the collection files, the settings and the deletes are already
    written: several of these commands restart EmulationStation themselves, and a restart
    mid-apply would leave everything staged after it unwritten.

    -> (ran: [labels whose command exited 0],
        failed: [labels whose command did not - including a timeout, a missing "cmd", or a
                 command the shell could not even start])"""
    ran, failed = [], []
    for op in ops:
        if op.get("op") != "script":
            continue
        label = op.get("label") or op.get("cmd") or "(unnamed script)"
        cmd = op.get("cmd")
        if not cmd:
            failed.append(label)
            continue
        try:
            code = subprocess.call(cmd, shell=True, timeout=_SCRIPT_TIMEOUT)
        except (OSError, subprocess.SubprocessError):
            failed.append(label)
            continue
        (ran if code == 0 else failed).append(label)
    return ran, failed


def _backup_once(path):
    bak = path + ".bak-jsm"
    if os.path.isfile(path) and not os.path.exists(bak):
        shutil.copy2(path, bak)


def _write(path, text):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-jsm-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def _write_bytes(path, data):
    """`_write` for the gamelist's pure bytes. gamelist_core.write is a plain open(path,"wb") -
    an in-place truncate, so a full card or a power cut mid-write leaves that system's whole menu
    file empty; the temp file + os.replace here either lands whole or not at all."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".tmp-jsm-")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _read_text(path):
    """`path` read as UTF-8 text, or None when it is missing, unreadable or not UTF-8. No
    errors="replace": es_settings.cfg is written back WHOLE, and a replacement character would
    corrupt the ScreenScraper password line."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except (OSError, ValueError):
        return None


def _remove_pending(app_dir):
    """Removes collections-pending.json. A pending file left behind - even an empty or torn one -
    makes RowStack.sh/JSM.sh re-run the apply on EVERY later start and game end, forever, with
    the header's attention mark stuck on."""
    try:
        os.remove(os.path.join(app_dir, PENDING))
    except OSError:
        pass


def apply(app_dir, root, folder=None, settings=None):
    """Replays the pending ops onto the files (EmulationStation MUST be stopped). Returns
    {"written": [names], "enabled": [names], "settings": [names], "settings_skipped": [names],
    "favorites": {"set", "cleared", "missing"}, "played": {"updated", "missing"},
    "collections_removed": {"removed", "missing", "refused"},
    "scripts": {"ran": [labels], "failed": [labels]}}; the pending file is removed after every
    write, and kept ONLY when a setting could not be applied at all (every op is replay-safe, so
    the next run applies it instead of losing it) - a failed "script" op never keeps it: unlike a
    setting, these commands are not all safe to replay blind, so a failure is dropped rather than
    retried.

    Order of the es_settings.cfg stages, each re-reading the file from disk so none clobbers the
    one before: (1) `enable_in_settings` adds the names created this run, (2) `_apply_settings`
    applies the "setting" ops, (3) `_apply_deletes` drops the deleted names. Deletes go LAST so a
    delete and an enable staged in the same batch settle the way the owner pressed them - the
    collection is gone, not re-enabled - and so nothing enables a name whose file this run
    removed. "script" ops run LAST OF ALL, after every collection file, setting and delete is on
    disk: several of them restart EmulationStation itself, and a restart mid-apply would leave
    everything staged after it unwritten."""
    folder = folder or collections_dir()
    settings = settings or es_settings_path(root)
    empty = {"written": [], "enabled": [], "settings": [], "settings_skipped": [],
              "favorites": {"set": [], "cleared": [], "missing": []},
              "played": {"updated": [], "missing": []},
              "collections_removed": {"removed": [], "missing": [], "refused": []},
              "scripts": {"ran": [], "failed": []}}
    ops = _load_pending(app_dir)
    if not ops:
        _remove_pending(app_dir)  # present but unusable (torn, or staged empty): never leave it
        return empty
    before = dict((s["name"], s["paths"]) for s in read_sets([folder])[0])
    # ignores "setting"/"favorite"/"played" ops; a "collection_delete" drops its name, so the
    # write loop below never writes (nor the enable step enables) a file about to be removed.
    after = replay(before, ops)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    written = []
    for name in sorted(after):
        if name in before and before[name] == after[name]:
            continue
        path = os.path.join(folder, "custom-%s.cfg" % name)
        _backup_once(path)
        _write(path, "".join(p + "\n" for p in after[name]))
        written.append(name)
    created = [n for n in after if n not in before]
    enabled = []
    text = _read_text(settings) if (created and settings) else None
    if text is not None:
        new_text = enable_in_settings(text, created)
        if new_text != text:
            _backup_once(settings)
            _write(settings, new_text)
            enabled = created
    changed_settings, skipped_settings = _apply_settings(ops, settings)
    removed = _apply_deletes(ops, folder, settings, after)
    game_edits = _apply_game_ops(ops, root, app_dir)
    # The pending file is settled BEFORE any "script" op runs - a script command is never replayed,
    # so it must already be gone from the file when it starts. A script may restart EmulationStation
    # (settings.py strips the stock restart out of the scripts IT stages, but an op from anywhere
    # else may not be), and since the standalone boot change that service IS Row Stack's, with this
    # apply running inside it: a restart mid-script kills this process, and a pending file still on
    # disk would replay the same restart at every start, forever.
    if skipped_settings:
        # Keep ONLY what still needs applying. Keeping the WHOLE file - which is what this did
        # until 2026-09-15 - kept every "script" op that had ALREADY RUN, so one unreadable
        # es_settings.cfg made those scripts replay on every later exit, forever. The retry is
        # for the skipped settings; nothing else in the batch is owed a second run.
        _rewrite_pending(app_dir, [op for op in ops if op.get("op") == "setting"
                                   and op.get("name") in skipped_settings])
    else:
        _remove_pending(app_dir)
    # LAST of all, for the same restart: everything above must already be on disk before one runs.
    # failed_scripts deliberately does NOT join skipped_settings: a "setting" is always safe to
    # retry, but these shell commands are not, so a failed one is dropped, never replayed blind.
    ran_scripts, failed_scripts = _apply_scripts(ops)
    return {"written": written, "enabled": enabled, "settings": changed_settings,
            "settings_skipped": skipped_settings, "favorites": game_edits["favorites"],
            "played": game_edits["played"], "collections_removed": removed,
            "scripts": {"ran": ran_scripts, "failed": failed_scripts}}


def _selftest():
    tmp = tempfile.mkdtemp(prefix="jsm-collections-selftest-")
    try:
        coll = os.path.join(tmp, "coll")
        app = os.path.join(tmp, "app")
        os.makedirs(coll)
        os.makedirs(app)
        with open(os.path.join(coll, "custom-Fighting.cfg"), "w", encoding="utf-8") as f:
            f.write("/roms/snes/SF2.zip\n\n/roms/arcade/mk.zip\n")
        with open(os.path.join(coll, "notes.txt"), "w") as f:
            f.write("x")
        settings = os.path.join(tmp, "es_settings.cfg")
        with open(settings, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0"?>\n<config>\n<string name="ThemeSet" value="x" />\n</config>\n')

        # -- a tag this program does not own survives its own gamelist writes. The library's
        #    <gametype> value (and a scraper's <hash>) sit in the row Row Stack edits for a
        #    favourite and for a play; each write may move ONLY its own tag, byte for byte.
        hroot = os.path.join(tmp, "hackroot")
        os.makedirs(os.path.join(hroot, "snes"))
        hrow = (b'  <game id="77" source="ScreenScraper.fr">\r\n    <path>./Kaizo.zip</path>\r\n'
                b"    <name>Kaizo &amp; Co</name>\r\n    <hash>ABCD</hash>\r\n"
                b"    <gametype>hack</gametype>\r\n  </game>\r\n")
        hdoc = (b"<gameList>\r\n" + hrow
                + b"  <game><path>./Plain.zip</path><name>Plain</name></game>\r\n</gameList>\r\n")
        hgl = os.path.join(hroot, "snes", "gamelist.xml")

        def _hack_write(op, want_row):
            _apply_game_ops([dict(op, game="snes/Kaizo.zip")], hroot)
            with open(hgl, "rb") as f:
                got = f.read()
            assert got == hdoc.replace(hrow, want_row), (
                "a Row Stack write moved more than its own tag", op, got)

        with open(hgl, "wb") as f:
            f.write(hdoc)
        hfav = hrow.replace(b"  </game>", b"  <favorite>true</favorite></game>")
        _hack_write({"op": "favorite", "on": True}, hfav)
        hplayed = b"<playcount>3</playcount><lastplayed>20261006T101500</lastplayed></game>"
        _hack_write({"op": "played", "playcount": 3, "lastplayed": "20261006T101500"},
                    hfav.replace(b"</game>", hplayed))
        _hack_write({"op": "favorite", "on": False}, hrow.replace(b"  </game>", b"  " + hplayed))

        sets, files, lines, bad = read_sets([coll, os.path.join(tmp, "missing")])
        assert (files, lines, bad) == (1, 2, []) and sets[0]["name"] == "Fighting", sets
        assert game_path("/roms/", "snes/A B.zip") == "/roms/snes/A B.zip"
        assert game_path("E:\\", "snes/A.zip") == "E:/snes/A.zip"

        members = current(app, coll)
        assert members == {"Fighting": ["/roms/snes/SF2.zip", "/roms/arcade/mk.zip"]}
        assert membership_ops(members, "Fighting", ["/roms/snes/SF2.zip"], True) == [], "already in"
        stage(app, membership_ops(members, "Fighting", ["/roms/snes/SF2.zip", "/roms/psx/T.chd"], False))
        stage(app, [{"op": "create", "name": "Mario"}, {"op": "add", "name": "Mario", "path": "/roms/snes/SMW.zip"}])
        members = current(app, coll)
        assert members == {"Fighting": ["/roms/arcade/mk.zip"], "Mario": ["/roms/snes/SMW.zip"]}, members
        with open(os.path.join(coll, "custom-Fighting.cfg"), encoding="utf-8") as f:
            assert "SF2" in f.read(), "staging never writes a collection file"

        assert valid_name(" Street Fighter ", members)
        assert not valid_name("Mario", members) and not valid_name("", members) and not valid_name("a/b", members)

        text = '<config>\n<string name="CollectionSystemsCustom" value="Fighting" />\n<int name="x" value="1" />\n</config>'
        assert enable_in_settings(text, ["Mario"]).count("Fighting,Mario") == 1
        assert enable_in_settings(text, ["Fighting"]) == text
        assert '<int name="x" value="1" />' in enable_in_settings(text, ["Mario"])

        # -- a Row Stack setting op rides along with the collection ops, same pending file
        stage(app, [{"op": "setting", "name": "PowerSaverMode", "value": "instant"}])

        # -- a favorite op: one system with a real row, one game the ledger never wrote
        roms = os.path.join(tmp, "roms")
        os.makedirs(os.path.join(roms, "psx"))
        with open(os.path.join(roms, "psx", "gamelist.xml"), "wb") as f:
            f.write(b'<?xml version="1.0"?>\n<gameList>\n'
                    b'  <game><path>./Twin.chd</path><name>Twin</name></game>\n'
                    b'</gameList>\n')
        stage(app, [{"op": "favorite", "game": "psx/Twin.chd", "on": True},
                    {"op": "favorite", "game": "psx/Missing.chd", "on": True}])

        # EmulationStation rewrote Fighting from memory on exit: the pending ops still land on top.
        with open(os.path.join(coll, "custom-Fighting.cfg"), "w", encoding="utf-8") as f:
            f.write("/roms/snes/SF2.zip\n/roms/arcade/mk.zip\n")
        result = apply(app, roms, coll, settings)
        assert sorted(result["written"]) == ["Fighting", "Mario"] and result["enabled"] == ["Mario"], result
        with open(os.path.join(coll, "custom-Fighting.cfg"), encoding="utf-8") as f:
            assert f.read() == "/roms/arcade/mk.zip\n"
        with open(os.path.join(coll, "custom-Mario.cfg"), encoding="utf-8") as f:
            assert f.read() == "/roms/snes/SMW.zip\n"
        with open(settings, encoding="utf-8") as f:
            s = f.read()
        assert '<string name="CollectionSystemsCustom" value="Mario" />' in s and "ThemeSet" in s, s
        assert '<string name="PowerSaverMode" value="instant" />' in s, s
        assert os.path.isfile(os.path.join(coll, "custom-Fighting.cfg.bak-jsm")) and os.path.isfile(settings + ".bak-jsm")
        assert result["settings"] == ["PowerSaverMode"], result
        assert result["favorites"] == {"set": ["psx/Twin.chd"], "cleared": [],
                                        "missing": ["psx/Missing.chd"]}, result
        with open(os.path.join(roms, "psx", "gamelist.xml"), "rb") as f:
            psx_raw = f.read()
        assert b"<favorite>true</favorite>" in psx_raw
        assert b"<name>Twin</name>" in psx_raw, "only the <favorite> row was added, nothing else touched"
        assert os.path.isfile(os.path.join(roms, "psx", "gamelist.xml.bak-favorite.1"))
        assert not os.path.exists(os.path.join(app, PENDING)), "pending removed after a full apply"
        nothing = {"written": [], "enabled": [], "settings": [], "settings_skipped": [],
                   "favorites": {"set": [], "cleared": [], "missing": []},
                   "played": {"updated": [], "missing": []},
                   "collections_removed": {"removed": [], "missing": [], "refused": []},
                   "scripts": {"ran": [], "failed": []}}
        assert apply(app, roms, coll, settings) == nothing, "nothing pending: no-op"

        # -- clearing a favorite touches only that one row
        stage(app, [{"op": "favorite", "game": "psx/Twin.chd", "on": False}])
        result2 = apply(app, roms, coll, settings)
        assert result2["favorites"] == {"set": [], "cleared": ["psx/Twin.chd"], "missing": []}, result2
        with open(os.path.join(roms, "psx", "gamelist.xml"), "rb") as f:
            assert b"<favorite>" not in f.read()

        # -- the gamelist write is ATOMIC: a temp file + os.replace, never gamelist_core.write's
        #    in-place truncate (a failure mid-write empties that system's whole menu file)
        stage(app, [{"op": "favorite", "game": "psx/Twin.chd", "on": True}])
        replaced = []
        real_replace, real_write = os.replace, gamelist_core.write

        def _spy_replace(src, dst):
            replaced.append(dst)
            return real_replace(src, dst)

        def _no_write(*_a, **_k):
            raise AssertionError("gamelist_core.write (in-place truncate) must never be used")

        os.replace, gamelist_core.write = _spy_replace, _no_write
        try:
            result3 = apply(app, roms, coll, settings)
        finally:
            os.replace, gamelist_core.write = real_replace, real_write
        assert result3["favorites"]["set"] == ["psx/Twin.chd"], result3
        assert any(str(p).endswith("gamelist.xml") for p in replaced), replaced

        # -- a second system: a <favorite>false</favorite> row, a duplicate <path>, a played row
        nes = os.path.join(roms, "nes")
        os.makedirs(nes)
        with open(os.path.join(nes, "gamelist.xml"), "wb") as f:
            f.write(b'<?xml version="1.0"?>\n<gameList>\n'
                    b'  <game><path>./False.zip</path><favorite>false</favorite></game>\n'
                    b'  <game><path>./Dup.zip</path></game>\n'
                    b'  <game><path>./Dup.zip</path></game>\n'
                    b'  <game><path>./Play.zip</path><name>P</name></game>\n'
                    b'</gameList>\n')
        with open(os.path.join(nes, "gamelist.xml"), "rb") as f:
            nes_before = f.read()
        stage(app, [{"op": "favorite", "game": "nes/False.zip", "on": False},
                    {"op": "favorite", "game": "nes/Dup.zip", "on": True}])
        result4 = apply(app, roms, coll, settings)
        assert result4["favorites"] == {"set": [], "cleared": [],
                                         "missing": ["nes/Dup.zip"]}, result4
        with open(os.path.join(nes, "gamelist.xml"), "rb") as f:
            assert f.read() == nes_before, "a no-op clear and a duplicate <path> rewrite nothing"
        assert not os.path.exists(os.path.join(nes, "gamelist.xml.bak-favorite.1")), "no backup"

        # -- a played op: tags created, then replaced, never doubled; a missing row is reported
        stage(app, [{"op": "played", "game": "nes/Play.zip", "playcount": 1,
                      "lastplayed": "20260913T101500"},
                    {"op": "played", "game": "nes/Gone.zip", "playcount": 1,
                      "lastplayed": "20260913T101500"}])
        result5 = apply(app, roms, coll, settings)
        assert result5["played"] == {"updated": ["nes/Play.zip"],
                                      "missing": ["nes/Gone.zip"]}, result5
        with open(os.path.join(nes, "gamelist.xml"), "rb") as f:
            nes_raw = f.read()
        assert b"<playcount>1</playcount>" in nes_raw and b"<name>P</name>" in nes_raw, nes_raw
        assert b"<lastplayed>20260913T101500</lastplayed>" in nes_raw, nes_raw
        stage(app, [{"op": "played", "game": "nes/Play.zip", "playcount": 2,
                      "lastplayed": "20260913T110000"}])
        assert apply(app, roms, coll, settings)["played"]["updated"] == ["nes/Play.zip"]
        with open(os.path.join(nes, "gamelist.xml"), "rb") as f:
            nes_raw = f.read()
        assert nes_raw.count(b"<playcount>") == 1 and b"<playcount>2</playcount>" in nes_raw
        assert b"<lastplayed>20260913T110000</lastplayed>" in nes_raw, nes_raw
        stage(app, [{"op": "played", "game": "nes/Play.zip", "playcount": 2,
                      "lastplayed": "20260913T110000"}])
        assert apply(app, roms, coll, settings)["played"]["updated"] == [], "already in that state"

        # -- an edit that would not re-parse is caught: nothing is written, the games are missing
        broken = os.path.join(roms, "gb")
        os.makedirs(broken)
        with open(os.path.join(broken, "gamelist.xml"), "wb") as f:
            f.write(b'<?xml version="1.0"?>\n<gameList>\n'
                    b'  <game><path>./Half.zip</path></game>\n')  # no </gameList>
        with open(os.path.join(broken, "gamelist.xml"), "rb") as f:
            broken_before = f.read()
        stage(app, [{"op": "favorite", "game": "gb/Half.zip", "on": True}])
        result6 = apply(app, roms, coll, settings)
        assert result6["favorites"]["missing"] == ["gb/Half.zip"], result6
        with open(os.path.join(broken, "gamelist.xml"), "rb") as f:
            assert f.read() == broken_before, "a half-written gamelist is never written to"

        # -- an empty pending file is REMOVED: JSM.sh tests only for its existence
        stage(app, [])
        assert not os.path.exists(os.path.join(app, PENDING)), "stage([]) writes nothing"
        with open(os.path.join(app, PENDING), "w", encoding="utf-8") as f:
            f.write('{"ops": []}')
        assert apply(app, roms, coll, settings) == nothing
        assert not os.path.exists(os.path.join(app, PENDING)), "empty pending file removed"

        # -- a missing es_settings.cfg keeps the staged choice instead of destroying it
        stage(app, [{"op": "setting", "name": "PowerSaverMode", "value": "default"}])
        result7 = apply(app, roms, coll, os.path.join(tmp, "no-such-es_settings.cfg"))
        assert result7["settings"] == [] and result7["settings_skipped"] == ["PowerSaverMode"], result7
        assert os.path.isfile(os.path.join(app, PENDING)), "the staged choice survives"
        assert apply(app, roms, coll, settings)["settings"] == ["PowerSaverMode"]
        assert not os.path.exists(os.path.join(app, PENDING))

        # -- a non-UTF-8 byte in es_settings.cfg skips the settings write, never crashes the apply
        bad = os.path.join(tmp, "bad_es_settings.cfg")
        with open(bad, "wb") as f:
            f.write(b'<config>\n<string name="PowerSaverMode" value="\xff" />\n</config>\n')
        stage(app, [{"op": "setting", "name": "PowerSaverMode", "value": "instant"}])
        result8 = apply(app, roms, coll, bad)
        assert result8["settings_skipped"] == ["PowerSaverMode"], result8
        with open(bad, "rb") as f:
            assert b"\xff" in f.read(), "an undecodable settings file is never written back"
        _remove_pending(app)

        # -- a setting value is XML-escaped: an unescaped & would break the whole file
        assert '<string name="X" value="a&amp;b" />' in _set_setting("<config>\n</config>", "X", "a&b")
        # -- value None REMOVES the key (a console's speed back to "same as all games"), every other
        #    line byte-identical; an empty string is still a real value (an emulator with no core)
        cfg = ('<config>\n<string name="GlobalPerformanceGovernor" value="powersave" />\n'
               '<string name="n64.governor" value="performance" />\n</config>\n')
        assert _set_setting(cfg, "n64.governor", None) == (
            '<config>\n<string name="GlobalPerformanceGovernor" value="powersave" />\n</config>\n')
        assert _set_setting(cfg, "snes.governor", None) == cfg, "removing an absent key changes nothing"
        assert 'name="n64.core" value=""' in _set_setting(cfg, "n64.core", "")

        # -- item 18: {"op": "collection_delete"}. Its own fixture, with the two clear-text
        #    ScreenScraper lines the real file holds, so "every other line byte-identical" is
        #    proved against the whole file and not just a couple of substrings.
        dcoll = os.path.join(tmp, "dcoll")
        dapp = os.path.join(tmp, "dapp")
        os.makedirs(dcoll)
        os.makedirs(dapp)
        for cname in ("Shooters", "Puzzles"):
            with open(os.path.join(dcoll, "custom-%s.cfg" % cname), "w", encoding="utf-8") as f:
                f.write("/roms/nes/A.zip\n")
        dset = os.path.join(tmp, "d_es_settings.cfg")
        head = ('<?xml version="1.0"?>\n<config>\n'
                '<string name="ScreenScraperUser" value="henri" />\n'
                '<string name="ScreenScraperPass" value="p&amp;ss w&quot;rd" />\n'
                '<string name="CollectionSystemsCustom" value="Shooters,Puzzles" />\n'
                '<string name="ThemeSet" value="x" />\n</config>\n')

        def _write_dset(value):
            with open(dset, "w", encoding="utf-8") as f:
                f.write(head.replace('value="Shooters,Puzzles"', 'value="%s"' % value))

        def _read_dset():
            with open(dset, encoding="utf-8") as f:
                return f.read()

        def _customs():
            return sorted(n for n in os.listdir(dcoll) if fnmatch.fnmatch(n, "custom-*.cfg"))

        _write_dset("Shooters,Puzzles")

        # a staged delete leaves current() at once - the UI stops offering the card before apply
        stage(dapp, [{"op": "collection_delete", "name": "Shooters"}])
        assert sorted(current(dapp, dcoll)) == ["Puzzles"], current(dapp, dcoll)
        assert _customs() == ["custom-Puzzles.cfg", "custom-Shooters.cfg"], "staging deletes nothing"

        # one removed, one already gone, the three automatic collections refused (any case)
        stage(dapp, [{"op": "collection_delete", "name": "Favorites"},
                      {"op": "collection_delete", "name": "last played"},
                      {"op": "collection_delete", "name": "All games"},
                      {"op": "collection_delete", "name": "Gone"}])
        d1 = apply(dapp, roms, dcoll, dset)
        assert d1["collections_removed"] == {
            "removed": ["Shooters"], "missing": ["Gone"],
            "refused": ["Favorites", "last played", "All games"]}, d1
        assert d1["written"] == [] and d1["enabled"] == [], d1
        assert _customs() == ["custom-Puzzles.cfg"], _customs()
        bak = os.path.join(dcoll, "custom-Shooters.cfg.bak-collection-delete.1")
        with open(bak, encoding="utf-8") as f:
            assert f.read() == "/roms/nes/A.zip\n", "the backup holds exactly what was deleted"
        assert _read_dset() == head.replace('value="Shooters,Puzzles"', 'value="Puzzles"'), _read_dset()
        assert not os.path.exists(os.path.join(dapp, PENDING))

        # the LAST name: the row stays with an empty value, and refills later
        stage(dapp, [{"op": "collection_delete", "name": "Puzzles"}])
        assert apply(dapp, roms, dcoll, dset)["collections_removed"] == {
            "removed": ["Puzzles"], "missing": [], "refused": []}
        d_last = _read_dset()
        assert d_last == head.replace('value="Shooters,Puzzles"', 'value=""'), d_last
        assert _customs() == [], _customs()
        assert enable_in_settings(d_last, ["Puzzles"]).count('value="Puzzles"') == 1, "row refills"

        # replaying the same delete: reported missing, raises nothing, changes nothing
        stage(dapp, [{"op": "collection_delete", "name": "Puzzles"}])
        assert apply(dapp, roms, dcoll, dset)["collections_removed"] == {
            "removed": [], "missing": ["Puzzles"], "refused": []}
        assert _read_dset() == d_last, "a replayed delete rewrites nothing"

        # a name that would escape the collections folder is refused, never joined into a path
        stage(dapp, [{"op": "collection_delete", "name": "../../etc/passwd"}])
        assert apply(dapp, roms, dcoll, dset)["collections_removed"] == {
            "removed": [], "missing": [], "refused": ["../../etc/passwd"]}

        # a create and a delete of the same name in one batch: the delete wins, nothing is enabled
        stage(dapp, [{"op": "create", "name": "Temp"},
                      {"op": "collection_delete", "name": "Temp"}])
        d2 = apply(dapp, roms, dcoll, dset)
        assert d2["written"] == [] and d2["enabled"] == [], d2
        assert d2["collections_removed"]["missing"] == ["Temp"], d2
        assert _customs() == [] and _read_dset() == d_last, _read_dset()

        # a batch mixing collection_delete with a setting and a favorite op: all three land, the
        # two es_settings.cfg stages do not clobber each other, the pending file goes
        with open(os.path.join(dcoll, "custom-Racing.cfg"), "w", encoding="utf-8") as f:
            f.write("/roms/psx/T.chd\n")
        _write_dset("Racing")
        stage(dapp, [{"op": "setting", "name": "PowerSaverMode", "value": "instant"},
                      {"op": "favorite", "game": "psx/Twin.chd", "on": False},
                      {"op": "collection_delete", "name": "Racing"}])
        d3 = apply(dapp, roms, dcoll, dset)
        assert d3["collections_removed"]["removed"] == ["Racing"], d3
        assert d3["settings"] == ["PowerSaverMode"], d3
        assert d3["favorites"]["cleared"] == ["psx/Twin.chd"], d3
        mixed = _read_dset()
        assert '<string name="CollectionSystemsCustom" value="" />' in mixed, mixed
        assert '<string name="PowerSaverMode" value="instant" />' in mixed, mixed
        assert '<string name="ScreenScraperPass" value="p&amp;ss w&quot;rd" />' in mixed, mixed
        assert _customs() == [] and not os.path.exists(os.path.join(dapp, PENDING))

        # -- {"op": "collection_rename"}: the file is renamed, the games ride along, and
        # EmulationStation's CollectionSystemsCustom swaps the old name for the new one
        with open(os.path.join(dcoll, "custom-Party.cfg"), "w", encoding="utf-8") as f:
            f.write("/roms/psx/T.chd\n/roms/snes/SMW.zip\n")
        _write_dset("Party")
        assert replay({"Party": ["a"]}, [{"op": "collection_rename", "name": "Party", "to": "Kids"}]) == {
            "Kids": ["a"]}, "the members move with the name"
        stage(dapp, [{"op": "collection_rename", "name": "Party", "to": "Kids"}])
        assert list(current(dapp, dcoll)) == ["Kids"], "the row shows the new name at once"
        r1 = apply(dapp, roms, dcoll, dset)
        assert r1["written"] == ["Kids"] and r1["enabled"] == ["Kids"], r1
        assert r1["collections_removed"]["removed"] == ["Party"], r1
        assert _customs() == ["custom-Kids.cfg"], _customs()
        with open(os.path.join(dcoll, "custom-Kids.cfg"), encoding="utf-8") as f:
            assert f.read().split() == ["/roms/psx/T.chd", "/roms/snes/SMW.zip"], "games kept"
        renamed = _read_dset()
        assert '<string name="CollectionSystemsCustom" value="Kids" />' in renamed, renamed

        # a rename that goes nowhere must never delete the collection
        # `after` (what replay() resolved) is the authority on what survives: a name alive there
        # is never deleted, whatever the ops did on the way.
        assert _delete_names([{"op": "collection_rename", "name": "Kids", "to": "Kids"}], {}) == []
        assert _delete_names([{"op": "collection_rename", "name": "Kids", "to": ""}], {}) == []
        assert _delete_names([{"op": "collection_rename", "name": "Kids", "to": "Pals"}],
                             {"Pals": []}) == ["Kids"]
        # the two shapes that used to destroy a live collection (2026-09-15)
        assert _delete_names([{"op": "collection_delete", "name": "Racing"}],
                             {"Racing": ["/roms/snes/a.zip"]}) == [], (
            "deleted then re-created under the same name: the new file must NOT be removed")
        assert _delete_names([{"op": "collection_rename", "name": "A", "to": "B"},
                              {"op": "collection_rename", "name": "B", "to": "A"}],
                             {"A": []}) == ["B"], (
            "renamed away and back: only the intermediate name is cleaned up, never A itself")
        # renaming ONTO an existing name would swallow its games: replay refuses, so both survive
        assert replay({"A": ["x"], "B": ["y"]},
                      [{"op": "collection_rename", "name": "A", "to": "B"}]) == {"A": ["x"], "B": ["y"]}

        # -- {"op": "script"}: a harmless command that writes a temp file (proves it actually
        #    ran, not just that it reported success), and one that fails - neither raises, the
        #    failure does not stop a command staged after it, and a failed script never keeps
        #    the pending file alive (unlike a "setting")
        marker = os.path.join(tmp, "script-ran.txt")
        runner = os.path.join(tmp, "write_marker.py")
        with open(runner, "w", encoding="utf-8") as f:
            f.write("open(%r, 'w').close()\n" % marker)
        ok_cmd = '"%s" "%s"' % (sys.executable, runner)
        stage(dapp, [{"op": "script", "cmd": ok_cmd, "label": "write marker"},
                      {"op": "script", "cmd": "exit 1", "label": "always fails"},
                      {"op": "script", "cmd": "", "label": "no cmd at all"}])
        r_scripts = apply(dapp, roms, dcoll, dset)
        assert r_scripts["scripts"] == {"ran": ["write marker"],
                                         "failed": ["always fails", "no cmd at all"]}, r_scripts
        assert os.path.isfile(marker), "the successful command actually ran"
        assert not os.path.exists(os.path.join(dapp, PENDING)), \
            "a failed script must not keep the pending file alive"

        # -- the pending file is GONE before a script runs: a script that restarts the service this
        #    apply runs inside kills it mid-batch, and a file still on disk then replays that
        #    restart at every start (standalone boot change, 2026-09-15)
        checker = os.path.join(tmp, "pending_gone.py")
        with open(checker, "w", encoding="utf-8") as f:
            f.write("import os, sys\nsys.exit(1 if os.path.exists(%r) else 0)\n"
                    % os.path.join(dapp, PENDING))
        stage(dapp, [{"op": "script", "cmd": '"%s" "%s"' % (sys.executable, checker),
                      "label": "pending already gone"}])
        assert apply(dapp, roms, dcoll, dset)["scripts"]["ran"] == ["pending already gone"], \
            "the pending file must be settled BEFORE any script op runs"

        # -- a settings ROW stages ONE op however many times it is pressed (2026-09-15). The old
        #    behaviour appended: fourteen presses on one row left fourteen script ops, and each
        #    one restarted EmulationStation on the way out of Row Stack.
        for value in range(1, 15):
            stage(dapp, [{"op": "script", "row": "led", "value": value, "base": 0,
                          "cmd": "true", "label": "Front light colour"}])
        staged = _load_pending(dapp)
        assert len(staged) == 1, ("one row, one op, whatever the press count", staged)
        assert staged[0]["value"] == 14, ("the LAST press wins", staged)
        assert staged[0]["base"] == 0, ("base is where the row stood at the first press", staged)

        # a SECOND row does not disturb the first - replacement is per row, not per file
        stage(dapp, [{"op": "script", "row": "boot_video", "value": True, "base": False,
                      "cmd": "true", "label": "Video at power-on"}])
        assert [op["row"] for op in _load_pending(dapp)] == ["led", "boot_video"], _load_pending(dapp)

        # -- walking a row back to where it started CANCELS it: an op with a `row` and no `cmd`.
        #    This is what makes the self-replacing pairs behave - both directions run the SAME
        #    toggle script, so two presses must run it zero times, not twice.
        stage(dapp, [{"op": "script", "row": "led", "value": 0, "base": 0,
                      "label": "Front light colour"}])
        assert [op["row"] for op in _load_pending(dapp)] == ["boot_video"], _load_pending(dapp)
        stage(dapp, [{"op": "script", "row": "boot_video", "value": False, "base": False,
                      "label": "Video at power-on"}])
        assert not os.path.exists(os.path.join(dapp, PENDING)), (
            "cancelling the last op REMOVES the file: one that merely exists still costs a "
            "stop/apply/start on the next exit")

        # -- a skipped "setting" keeps ONLY itself for the retry. Keeping the whole file - the old
        #    behaviour - kept every script op that had ALREADY RUN, so one unreadable
        #    es_settings.cfg made those scripts replay on every later exit, forever.
        os.remove(marker)
        stage(dapp, [{"op": "script", "cmd": ok_cmd, "label": "write marker"},
                     {"op": "setting", "name": "PowerSaverMode", "value": "instant"}])
        # ⚠ `bad` (the undecodable fixture above), NEVER None: apply() resolves settings=None to
        #    the CONSOLE's own es_settings.cfg, so a selftest passing None edits the real file.
        r_retry = apply(dapp, roms, dcoll, bad)           # unreadable es_settings.cfg -> skipped
        assert r_retry["settings_skipped"] == ["PowerSaverMode"], r_retry
        assert r_retry["scripts"]["ran"] == ["write marker"], r_retry
        assert os.path.isfile(marker), "the script really ran"
        kept = _load_pending(dapp)
        assert kept == [{"op": "setting", "name": "PowerSaverMode", "value": "instant"}], (
            "only the skipped setting is held for the retry - never the script that already ran",
            kept)
        _remove_pending(dapp)

        # -- review2 HIGH 1: SOMEBODY ELSE moved the gamelist between two Row Stack runs.
        #    RowStack.sh runs save_staged BEFORE app.py and that process never calls
        #    refresh_index, so the applier works from whatever cache the LAST app.py run left.
        #    Boot with staged ops surviving (the power button, a crash, a flat battery) after
        #    EmulationStation or the PC game-library CLI rewrote the gamelists, and `update_records`
        #    used to rebuild the console from those STALE slices and stamp the CURRENT mtime -
        #    so no launch ever rescanned and the cache stayed wrong until the file moved again.
        wapp = os.path.join(tmp, "wapp")
        wroot = os.path.join(tmp, "wroot")
        os.makedirs(wapp)
        os.makedirs(os.path.join(wroot, "snes"))
        for stem in ("A", "B", "C"):
            with open(os.path.join(wroot, "snes", stem + ".zip"), "wb") as f:
                f.write(b"x")
        wgl = os.path.join(wroot, "snes", "gamelist.xml")

        def _write_wgl(rows, when):
            with open(wgl, "w", encoding="utf-8", newline="\n") as f:
                f.write("<gameList>\n%s</gameList>\n" % "".join(
                    "  <game><path>./%s</path><name>%s</name><genre>%s</genre>%s</game>\n" % r
                    for r in rows))
            os.utime(wgl, (when, when))

        plain = [("A.zip", "A", "Fighting", ""), ("B.zip", "B", "Platformer", ""),
                 ("C.zip", "C", "Racing", "")]
        t0 = int(time.time()) - 3600
        _write_wgl(plain, t0)
        library.refresh_index(wapp, wroot)            # a Row Stack session builds a TRUE cache
        stage(wapp, [{"op": "favorite", "game": "snes/A.zip", "on": True}])
        # the battery dies; he boots EmulationStation instead, stars B and plays C
        _write_wgl([plain[0],
                    ("B.zip", "B", "Platformer", "<favorite>true</favorite>"),
                    ("C.zip", "C", "Racing",
                     "<playcount>9</playcount><lastplayed>20260915T120000</lastplayed>")],
                   t0 + 1800)
        apply(wapp, wroot, os.path.join(tmp, "wcoll"), os.path.join(tmp, "w_es_settings.cfg"))
        rescanned = []
        library.refresh_index(wapp, wroot, lambda n, i, t: rescanned.append(n))
        assert rescanned == ["snes"], (
            "a gamelist moved by somebody else between two runs must be RESCANNED, never "
            "stamped fresh from the cache the writer never proved current", rescanned)
        byid = lambda games: dict((g["id"], (g.get("favorite"), g.get("playcount")))
                                  for g in games)
        assert byid(library.load_index(wapp, wroot)["games"]) == byid(library.scan(wroot)["games"]),             "after that rescan the cache must say exactly what the card holds"

        # -- review2 LOW 4: the `except Exception` backstop must guard `mark_stale` ITSELF. An
        #    exception raised INSIDE the backstop escapes `_apply_game_ops` exactly as the one it
        #    was catching would have, leaving collections-pending.json on disk - and that file
        #    makes the apply just re-run at every later start and game end, forever.
        real_update, real_mark = library.update_records, library.mark_stale

        def _boom_update(*_a, **_k):
            raise RuntimeError("cache update blew up")

        def _boom_mark(*_a, **_k):
            raise RuntimeError("and so did marking it stale")

        library.update_records, library.mark_stale = _boom_update, _boom_mark
        try:
            stage(wapp, [{"op": "favorite", "game": "snes/A.zip", "on": False}])
            r_boom = apply(wapp, wroot, os.path.join(tmp, "wcoll"),
                           os.path.join(tmp, "w_es_settings.cfg"))
        finally:
            library.update_records, library.mark_stale = real_update, real_mark
        assert r_boom["favorites"]["cleared"] == ["snes/A.zip"], (
            "the gamelist write itself still landed", r_boom)
        assert not os.path.exists(os.path.join(wapp, PENDING)), (
            "a mark_stale that raises must not escape the applier and strand the pending file")
    finally:
        shutil.rmtree(tmp)
    print("es_collections selftest OK")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="replay collections-pending.json (EmulationStation stopped)")
    ap.add_argument("--root", default="/roms")
    ap.add_argument("--data", default=None,
                    help="folder holding collections-pending.json (default: this file's folder)")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return 0 if _selftest() else 1
    if args.apply:
        result = apply(args.data or os.path.dirname(os.path.abspath(__file__)), args.root)
        print("collections applied: written=%s enabled=%s settings=%s settings_skipped=%s "
              "favorites=%s played=%s collections_removed=%s scripts=%s"
              % (result["written"], result["enabled"], result["settings"],
                 result["settings_skipped"], result["favorites"], result["played"],
                 result["collections_removed"], result["scripts"]))
        return 0
    ap.error("--apply or --selftest")


if __name__ == "__main__":
    sys.exit(main())
