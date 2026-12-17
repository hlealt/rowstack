"""library.py - Jay's Library indexer. Scans /roms into index.json (plus descs.json
beside it, the scraped descriptions), reads/writes marks.json. Pure stdlib, Python
3.7.5 syntax only. Importable AND runnable:
    python library.py --root /roms --out index.json [--progress]
    python library.py --selftest
See ../SPEC.md ("Files", "index.json", "marks.json") for the contract.
"""
import argparse
import collections
import fnmatch
import hashlib
import html
import json
import os
import re
import shlex
import stat
import sys
import tempfile
import time
from xml.etree import ElementTree as ET

# ---------------------------------------------------------------- constants

# Bumped whenever index.json gains a field old caches don't have (here: the
# per-game "emulator"/"core" launch-override fields) so load_index rescans
# instead of trusting a cache written by an older version of this file.
# 3: unlisted entries are filtered by es_systems.cfg extensions (saves and emulator
# folders are no longer games), so a v2 cache holds records v3 would not.
# 4: hidden rows (<hidden>true</hidden>) are no longer games.
# 5: folder-game systems (ports) are indexed, so a v4 cache is missing every port.
# 6: games gained "favorite" and "mtime", missing from a v5 cache.
# 7: scraped descriptions left the index for descs.json beside it (game_desc reads them on
#    demand) - a v6 cache carries "desc" on every game and has no side file to read.
# 8: the game RECORDS left index.json for per-(system, genre) slice files and the descriptions
#    were split per system - a v7 cache is one 8.13 MB blob with no slices to read.
# 9: every system summary gained "fav" and "play" - the FLAG INDEX, [genre, game id] per
#    favourite and per played game - so Favorites and Last played read the handful of slice files
#    those games live in instead of all 1,350. A v8 summary carries the counts and not the lists,
#    which is unusable for that read and indistinguishable from "he has no favourites".
# 11: games gained "gametype" (the row's <gametype>VALUE</gametype>, the Type filter) - a v9
#     record has no such key, and a console whose gamelist was tagged BEFORE this program was
#     installed would keep reading "commercial release" from a cache whose mtime still matches.
#     (10 was the same day's yes/no "hack" key: copied to the card, never run on the console.)
# 12: a gamelist row whose file is not on the card is not a game. A v11 cache still counts it
#     (measured 2026-12-01: atari800 and nds, one missing rom each), so the mtime match would
#     keep the ghost in All games after this file is deployed.
INDEX_VERSION = 12

# The TYPE of a game: (value in the gamelist's <gametype> tag, label on screen). The library
# writes the tag (`game-library gametype apply`, one value per game); this program only reads it.
# No tag = a commercial release, and so is a value this list does not know - every game is
# in exactly one of them. Cracked or copier-altered computer copies, multicarts and official
# competition cartridges are commercial releases on purpose (the library's rule, not a gap).
GAME_TYPES = (
    ("", "Commercial release"),
    ("hack", "Hack"),
    ("translation", "Fan translation"),
    ("pirate", "Pirate / unlicensed"),
    ("homebrew", "Homebrew"),
    ("prototype", "Prototype"),
)


def game_type(text):
    """A <gametype> tag's text -> one of GAME_TYPES' values ("" when absent or unknown)."""
    value = (text or "").strip().lower()
    return value if any(value == known for known, _label in GAME_TYPES) else ""

# ---------------------------------------------------------------- where the records live (v8)
#
# index.json is now a SKELETON: version, root, the per-system summaries and the empty systems.
# It carries no game record at all, so nothing rewrites it by the megabyte. The records sit in
# `data/slices/<system>/g-<genre-slug>.<hash>.json`, ONE file per (system, genre) pair:
#
#   entering one console = read that console's own files       (biggest console 0.115 s on the device)
#   entering one genre   = read that genre's file in each system that has one
#   playing a game       = ONE system's gamelist.xml moves, so only THAT system's files are
#                          rewritten (~0.6 MB for the biggest console, against 18 MB before)
#
# WHY one copy grouped both ways rather than two copies (one by system, one by genre): a second
# copy grouped by genre would have to be rewritten for EVERY genre the changed system touches -
# a played game on a console with 20 genres would rewrite 20 genre files spanning every other
# console's records, which is the 18 MB write coming back in through the other door. The single
# (system, genre) grid is the only layout where "one console changed" bounds the write.
SLICES_DIR = "slices"

# The descriptions, moved out of the index: 9.9 M of index.json's old 18.8 M characters were
# scraped <desc> text and the landing screen never shows one (measured 2026-09-14). Split per
# system in v8 (`data/descs/<system>.json`) for the same reason as the records: a game's detail
# page reads ONE system's file, and a rescan rewrites at most the systems it rescanned.
DESCS_DIR = "descs"
DESCS_NAME = "descs.json"   # the v7 single file - only ever DELETED now (it is 10 MB on a full card)

# summary.json: the landing screen's finished NUMBERS - count per genre, count per system, the
# favourites count, the played count, the total, and the per-collection present-counts - and not one
# game record. A few dozen numbers, kilobytes.
#
# WHY it exists: every number the four rows draw is an AGGREGATE, yet building them read all 15,588
# records. index.json is 8.13 MB and parsing it is 0.89 s of a 5.1 s launch on the device - the only
# second of that launch that is Row Stack's own (archives/gaming-records/rowstack-build/rowstack-followups-20260915/
# startup-attribution.md; the other 4.2 s is PySDL2 binding, the window, and the panel's first frame).
#
# Bump SUMMARY_VERSION whenever a field is added, removed or reinterpreted: a file written by
# another version is not read, it is rebuilt.
# 2: `games` (and the genre / favourite / played sums beside it) count only a system the
#    console row lists. v1 added every system, including one under rows.MIN_SYSTEM_BYTES,
#    so All games stayed above the consoles on screen (measured 2026-12-01: 15399 vs 15395).
SUMMARY_NAME = "summary.json"
SUMMARY_VERSION = 2

# Top-level folders never scanned as systems (SPEC "Files" section).
SKIP_TOP = {"archive", "backup", "bios", "bgmusic", "tools", "ports"}

# Systems where one GAME is a FOLDER plus a launcher script, never a single ROM
# file - a PortMaster port unzips into ports/<Game>/ with no fixed extension, so
# the row/extension logic every other system uses cannot see it at all (owner
# rulings 52+58, task 102). `game-library`'s core.systems.FOLDER_GAME_SYSTEMS is the
# same set and core.verify.folder_games keys on the same identity (the folder).
#
# They stay in SKIP_TOP above on purpose: _list_systems is what HEALTH walks
# (health.py), and Health must keep skipping ports. Its dead-row check reads a
# device-absolute <path> (/storage/roms/ports/X.sh - unresolvable off the
# console) as dead, and the ports gamelist carries pre-existing dead rows with no
# connection to any game (71 measured 2026-09-12, core/deletefs.py). Only the
# INDEX opts in, through _index_systems.
FOLDER_GAME_SYSTEMS = frozenset({"ports"})

# Folders inside a folder-game system that are never a game: PortMaster's own
# install and the drop folder its autoinstall empties (reference/portmaster.md).
FOLDER_SYSTEM_SKIP = {"portmaster", "autoinstall"}

# Folders whose contents are never games (ported from ../../disk-usage/scan.py).
MEDIA_DIRS = {"media", "images", "videos", "manuals", "marquees", "screenshots", "boxart",
              "downloaded_images", "downloaded_videos", "wheel", "mix", "box"}
EMULATOR_DIRS = {"ppsspp", "psp", "backup", "savestates"}
# Root-level junk that is never a game (ported from ../../disk-usage/scan.py's
# MISC_ROOT_RE): gamelist backups/exports and stray text/cfg notes.
MISC_ROOT_RE = re.compile(r"^(gamelist\..*|.*\.bak-.*|.*\.txt|.*\.cfg)$", re.IGNORECASE)

# ponytail: unlisted-game discovery only walks each system's TOP-LEVEL entries
# (media/emulator subfolders are never opened for orphan files). A stray file
# buried inside a subfolder the gamelist doesn't reference would go uncounted.
# Upgrade to a full recursive walk if the owner ever needs that caught.

MARKS_INSTRUCTIONS = (
    "JSM marks — written on the R36H console. Keys are '<system>/<path>' exactly as in "
    "gamelist <path> minus './'. HOW TO APPLY (agent on the PC, card in the reader, open "
    "areas/gaming/r36h/CLAUDE.md first): (1) mark=drop, mirror AND cards: `game-library marks` "
    "previews; the owner runs its --apply line. It DELETES the game file, companions, menu "
    "row and artwork (nothing is archived any more) and removes the applied drops from this "
    "file. (2) mark=drop the owner rules CARD-ONLY (mirror keeps it): `game-library delete --file "
    "<list> --from <card LABEL>`, then `game-library inventory discard add --pattern <key> --roots "
    "sd1,sd2` so `game-library copy` never re-adds it. `delete` clears a drop mark from this file "
    "once its game is on no mounted handheld card. "
    "(3) mark=keep (retired in JSM 2026-09-13, old records only) protects the game from every "
    "bulk cleanup; keeps stay in this file. (4) tags=[...] (broken, rescrape, image, description, "
    "category) are review notes for the PC; no verb applies them yet, and they leave with the "
    "record when its game is deleted. (5) games deleted ON THE CONSOLE (JSM home > Delete tagged) are already gone from the card "
    "and their marks removed; each round is appended to deletions.jsonl beside this file. "
    "`game-library rowstack-sync --apply` adds them to the discard ledger (roots sd1,sd2; the mirror keeps "
    "them), and `game-library copy` runs that sync first."
)

# The owner's tag list, most used first (owner ruling 2026-09-13). `delete` is stored as mark=drop.
TAGS = ("delete", "broken", "rescrape", "image", "description", "category")

TRAILING_TAG_RE = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]\s*$")
PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
WS_RE = re.compile(r"\s+")


def normalize_title(title):
    """Normalized dup-matching key (ported from ../../scripts/list-columns.py)."""
    t = TRAILING_TAG_RE.sub("", title.strip())
    t = t.casefold()
    t = PUNCT_RE.sub(" ", t)
    t = WS_RE.sub(" ", t).strip()
    if t == "the":
        return ""
    if t.startswith("the "):
        t = t[4:]
    return t


def human_bytes(n):
    """1.42 GB / 756 MB / 12 KB / 33 B style formatting. B/KB/MB are whole numbers (owner
    ruling 2026-09-14, item 21: no decimals needed at that scale); GB keeps decimals - a
    whole-number GB loses too much - up to 2, trailing zeros trimmed (never below 1)."""
    size = float(n)
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return "%d %s" % (round(size), unit)
        size /= 1024
    s = ("%.2f" % size).rstrip("0")
    if s.endswith("."):
        s += "0"
    return "%s GB" % s


# ---------------------------------------------------------------- fs helpers

def _atomic_write_json(path, data):
    d = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-jayslib-", suffix=".json")
    try:
        # surrogateescape: a non-UTF-8 file name (POSIX locale on the device) survives the round trip
        with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape") as f:
            # ONE write: json.dump streams thousands of small writes, and each crosses the
            # console's mergerfs (FUSE) layer - 8.4 s vs 2.0 s for the 18 MB index (2026-09-11).
            f.write(json.dumps(data, ensure_ascii=False))
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _dir_size(path):
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path):
        for fn in filenames:
            try:
                total += os.path.getsize(os.path.join(dirpath, fn))
            except OSError:
                pass
    return total


def _posix(path):
    return path.replace(os.sep, "/")


def _list_systems(root):
    """Top-level folders that are real, non-skipped systems with a gamelist.xml."""
    systems = []
    try:
        entries = sorted(os.listdir(root))
    except OSError:
        return systems
    for name in entries:
        if name.startswith(".") or name.startswith("_"):
            continue
        if name.lower() in SKIP_TOP:
            continue
        full = os.path.join(root, name)
        if not os.path.isdir(full):
            continue
        if not os.path.isfile(os.path.join(full, "gamelist.xml")):
            continue
        systems.append(name)
    return systems


# ---------------------------------------------------------------- gamelist parsing

def _parse_gamelist(path):
    """Returns a list of row dicts, or None if the file could not be parsed.

    Reads bytes (handles BOM/CRLF/encoding) and parses with ET.fromstring, per SPEC.
    Uses root.iter("game") so a <game> nested inside a <folder> grouping node is still
    counted while the <folder> element itself never is.
    """
    try:
        with open(path, "rb") as f:
            data = f.read()
        root_el = ET.fromstring(data)
    except (ET.ParseError, OSError, LookupError):
        # LookupError: a header naming an encoding Python does not know. Uncaught it
        # escaped every caller - one such gamelist killed the whole app with no report
        # written and no browse screen (audit 2026-09-12, item 10).
        return None

    rows = []
    for el in root_el.iter("game"):
        p = (el.findtext("path") or "").strip()
        if p.startswith("./"):
            p = p[2:]
        p = html.unescape(p).replace("\\", "/")
        if not p:
            continue
        image = (el.findtext("image") or el.findtext("thumbnail") or "").strip()
        if image.startswith("./"):
            image = image[2:]
        image = html.unescape(image).replace("\\", "/")
        releasedate = (el.findtext("releasedate") or "").strip()
        rating_raw = (el.findtext("rating") or "").strip()
        rating = None
        if rating_raw:
            try:
                rating = float(rating_raw)
            except ValueError:
                rating = None
        playcount_raw = (el.findtext("playcount") or "").strip()
        try:
            playcount = int(playcount_raw) if playcount_raw else 0
        except ValueError:
            playcount = 0
        rows.append({
            "path": p,
            "name": html.unescape((el.findtext("name") or "").strip()),
            "desc": html.unescape((el.findtext("desc") or "").strip()),
            "genre": html.unescape((el.findtext("genre") or "").strip()),
            "image": image,
            "playcount": playcount,
            "lastplayed": (el.findtext("lastplayed") or "").strip(),
            "players": (el.findtext("players") or "").strip(),
            "year": releasedate[:4] if releasedate else "",
            "developer": html.unescape((el.findtext("developer") or "").strip()),
            "publisher": html.unescape((el.findtext("publisher") or "").strip()),
            "rating": rating,
            "emulator": (el.findtext("emulator") or "").strip(),
            "core": (el.findtext("core") or "").strip(),
            "hidden": (el.findtext("hidden") or "").strip().lower() in ("true", "1", "yes"),
            # raw text: Health counts play-history coverage from it (health.py reads this
            # row instead of parsing every gamelist a second time)
            "favorite": (el.findtext("favorite") or "").strip(),
            "gametype": game_type(el.findtext("gametype")),
        })
    return rows


def _m3u_disc_names(full_m3u_path):
    try:
        with open(full_m3u_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return []
    names = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        names.append(line.replace("\\", "/"))
    return names


def _m3u_bytes(full_m3u_path):
    total = 0
    try:
        total += os.path.getsize(full_m3u_path)
    except OSError:
        pass
    base = os.path.dirname(full_m3u_path)
    for name in _m3u_disc_names(full_m3u_path):
        disc = os.path.join(base, *name.split("/"))
        try:
            total += os.path.getsize(disc)
        except OSError:
            pass
    return total


def _is_favorite(text):
    return (text or "").strip().lower() in ("true", "1", "yes")


def _row_on_disk(system_dir, path, folder_row_count):
    """True when a gamelist row names something that is actually on the card.

    A missing file is not a game: measured 2026-12-01, atari800 and nds each had one
    menu row and no rom, and both were still counted. A folder that one row owns is
    the game (same rule as `_game_bytes`), so that row stays even when the path
    inside it is a launcher name rather than a file of its own. An .m3u counts when
    the playlist file itself is there."""
    if path.lower().endswith(".m3u"):
        return os.path.isfile(os.path.join(system_dir, *path.split("/")))
    parts = path.split("/", 1)
    if len(parts) > 1:
        top_full = os.path.join(system_dir, parts[0])
        if os.path.isdir(top_full) and folder_row_count.get(parts[0], 0) == 1:
            return True
    return os.path.exists(os.path.join(system_dir, *path.split("/")))


def _game_bytes(system_dir, path, folder_row_count):
    """bytes + mtime for one game row, as (bytes, mtime). Multi-disc .m3u: sum every
    disc it lists (ported grouping rule from ../../disk-usage/scan.py) but the mtime
    is the playlist file's own. A path living inside a top-level folder that only ONE
    row references (e.g. a scummvm-style folder game) sums the whole folder and uses
    the folder's own mtime; a folder shared by several rows (e.g. arcade's "Best
    Games") sums just that row's own file.
    """
    if path.lower().endswith(".m3u"):
        full = os.path.join(system_dir, *path.split("/"))
        try:
            mtime = int(os.stat(full).st_mtime)
        except OSError:
            mtime = 0
        return _m3u_bytes(full), mtime

    parts = path.split("/", 1)
    if len(parts) > 1:
        top_full = os.path.join(system_dir, parts[0])
        if os.path.isdir(top_full) and folder_row_count.get(parts[0], 0) == 1:
            try:
                mtime = int(os.stat(top_full).st_mtime)
            except OSError:
                mtime = 0
            return _dir_size(top_full), mtime

    full = os.path.join(system_dir, *path.split("/"))
    try:
        st = os.stat(full)  # one stat per game: the hot loop on a slow microSD
    except OSError:
        return 0, 0  # orphan row: gamelist points at a file that no longer exists
    if stat.S_ISDIR(st.st_mode):
        return _dir_size(full), int(st.st_mtime)
    return st.st_size, int(st.st_mtime)


def _folder_ref_name(value, system):
    """The folder-game name ONE tag value points into: the text right after the last
    "/<system>/" (a device-absolute row) or after a leading "./" (a relative row).
    Only the FIRST path segment counts - never a startswith/prefix match, or
    "Soul Blade" matches "Soul Blade II". Same rule as `game-library`'s
    core/deletefs.py `_folder_ref_name`; kept local so a scan never depends on
    core/ being deployed (only a delete round does)."""
    v = html.unescape((value or "").strip()).replace("\\", "/")
    marker = "/%s/" % system
    idx = v.lower().rfind(marker.lower())
    if idx >= 0:
        v = v[idx + len(marker):]
    elif v.startswith("./"):
        v = v[2:]
    return v.split("/", 1)[0] if v else ""


def _scan_folder_system(root, system):
    """_scan_system's counterpart for a FOLDER_GAME_SYSTEMS system: one game is the
    DIRECTORY, plus the launcher script sitting beside it at the system root. The
    gamelist is metadata ONLY - a harvested port carries no row at all (owner ruling
    52), and the rows that exist name the launcher, whose <path> is often
    device-absolute. So the disk is the source of truth and rows are matched back
    onto folders by whichever tag points inside one (usually <image>).

    `bytes` is the folder's walk plus the launcher, so the port weighs what it
    actually costs; `launch_path` is the file to run, since `path` is the folder.
    """
    system_dir = os.path.join(root, system)
    gl_path = os.path.join(system_dir, "gamelist.xml")
    rows = _parse_gamelist(gl_path) or []

    by_folder = {}
    for row in rows:
        if row["hidden"]:
            continue
        for value in (row["image"], row["path"]):
            name = _folder_ref_name(value, system)
            if name and os.path.isdir(os.path.join(system_dir, name)):
                by_folder.setdefault(name.casefold(), row)
                break

    try:
        entries = sorted(os.listdir(system_dir))
    except OSError:
        entries = []

    games = []
    for entry in entries:
        if entry.startswith(".") or entry.startswith("_"):
            continue
        low = entry.lower()
        if low in MEDIA_DIRS or low in FOLDER_SYSTEM_SKIP:
            continue
        full = os.path.join(system_dir, entry)
        if not os.path.isdir(full):
            continue  # a root-level launcher is part of its folder-game, never one itself
        bytes_ = _dir_size(full)
        if not bytes_:
            continue  # an empty folder is not a game (same rule as game-library's folder_games)
        try:
            mtime_ = int(os.stat(full).st_mtime)  # folder game: the folder's own mtime
        except OSError:
            mtime_ = 0

        row = by_folder.get(entry.casefold())
        launch_path = ""
        image_field = None
        has_image = False
        if row:
            if row["path"] and not row["path"].startswith("/"):
                rel = html.unescape(row["path"]).lstrip("./")
                launcher = os.path.join(system_dir, *rel.split("/"))
                if os.path.isfile(launcher):
                    launch_path = rel
                    try:
                        bytes_ += os.path.getsize(launcher)
                    except OSError:
                        pass
            if row["image"] and not row["image"].startswith("/"):
                image_full = os.path.join(system_dir, *row["image"].split("/"))
                image_field = _posix(image_full)
                try:
                    has_image = os.path.getsize(image_full) > 0
                except OSError:
                    has_image = False
        name = (row or {}).get("name") or entry
        games.append({
            "id": system + "/" + entry,
            "system": system,
            "path": entry,
            "launch_path": launch_path,
            "name": name,
            "bytes": bytes_,
            "playcount": (row or {}).get("playcount", 0),
            "lastplayed": (row or {}).get("lastplayed", ""),
            "genre": (row or {}).get("genre", ""),
            "image": image_field,
            "has_image": has_image,
            "desc": (row or {}).get("desc", ""),
            "players": (row or {}).get("players", ""),
            "year": (row or {}).get("year", ""),
            "developer": (row or {}).get("developer", ""),
            "publisher": (row or {}).get("publisher", ""),
            "rating": (row or {}).get("rating"),
            "emulator": (row or {}).get("emulator", ""),
            "core": (row or {}).get("core", ""),
            "favorite": _is_favorite((row or {}).get("favorite", "")),
            "gametype": (row or {}).get("gametype", ""),
            "mtime": mtime_,
            "key": normalize_title(name),
        })

    try:
        mtime = int(os.path.getmtime(gl_path))
    except OSError:
        mtime = 0
    return games, {"bytes": sum(g["bytes"] for g in games), "count": len(games), "mtime": mtime}


def _scan_system(root, system, accepted=None):
    """`accepted` = the system's es_systems.cfg extensions, or None when unknown. An
    unlisted top-level entry is a game only when EmulationStation would show it: a FILE
    whose extension is accepted. Saves (.srm), emulator folders (Snes9x/) and
    screenshots are not games - owner ruling 2026-09-11, after 33 of them appeared
    in the delete list on card 1."""
    if system in FOLDER_GAME_SYSTEMS:
        return _scan_folder_system(root, system)
    accepted_low = None if accepted is None else {e.lower() for e in accepted}
    system_dir = os.path.join(root, system)
    gl_path = os.path.join(system_dir, "gamelist.xml")
    rows = _parse_gamelist(gl_path)
    if rows is None:
        print("library.py: failed to parse gamelist for system %r" % system, file=sys.stderr)
        rows = []

    listed_top = set()
    folder_row_count = collections.Counter()
    for row in rows:
        top = row["path"].split("/", 1)[0]
        listed_top.add(top)
        if "/" in row["path"]:
            folder_row_count[top] += 1

    consumed_top = set(listed_top)
    for row in rows:
        if "/" not in row["path"] and row["path"].lower().endswith(".m3u"):
            for disc in _m3u_disc_names(os.path.join(system_dir, row["path"])):
                if "/" not in disc:
                    consumed_top.add(disc)

    games = []
    for row in rows:
        # a hidden row is not a game: Disc 2 of a multi-disc set, a BIOS zip (neogeo.zip) - marking
        # and deleting one broke the kept game (review M5). Its file still counts as listed above.
        if row["hidden"]:
            continue
        rel = row["path"]
        if not _row_on_disk(system_dir, rel, folder_row_count):
            continue
        bytes_, mtime_ = _game_bytes(system_dir, rel, folder_row_count)
        image_field = None
        has_image = False
        if row["image"]:
            image_full = os.path.join(system_dir, *row["image"].split("/"))
            image_field = _posix(image_full)
            try:
                has_image = os.path.getsize(image_full) > 0
            except OSError:
                has_image = False
        name = row["name"] or os.path.splitext(os.path.basename(rel))[0]
        games.append({
            "id": system + "/" + rel,
            "system": system,
            "path": rel,
            "name": name,
            "bytes": bytes_,
            "playcount": row["playcount"],
            "lastplayed": row["lastplayed"],
            "genre": row["genre"],
            "image": image_field,
            "has_image": has_image,
            "desc": row["desc"],
            "players": row["players"],
            "year": row["year"],
            "developer": row["developer"],
            "publisher": row["publisher"],
            "rating": row["rating"],
            "emulator": row["emulator"],
            "core": row["core"],
            "favorite": _is_favorite(row["favorite"]),
            "gametype": row["gametype"],
            "mtime": mtime_,
            "key": normalize_title(name),
        })

    try:
        top_entries = sorted(os.listdir(system_dir))
    except OSError:
        top_entries = []
    for entry in top_entries:
        if entry.startswith(".") or entry.startswith("_"):
            continue
        low = entry.lower()
        if low in MEDIA_DIRS or low in EMULATOR_DIRS:
            continue
        if MISC_ROOT_RE.match(entry):
            continue
        if entry in consumed_top:
            continue
        full = os.path.join(system_dir, entry)
        if accepted_low is not None:
            # ponytail: an unlisted FOLDER game is hidden too; every folder game on the
            # cards has a row (scummvm), and the delete screen cannot delete folders anyway.
            if os.path.splitext(entry)[1].lower() not in accepted_low or os.path.isdir(full):
                continue
        if os.path.isdir(full):
            bytes_ = _dir_size(full)
            try:
                mtime_ = int(os.stat(full).st_mtime)
            except OSError:
                mtime_ = 0
        else:
            try:
                st = os.stat(full)  # one stat per game: size + mtime together
            except OSError:
                continue
            bytes_ = st.st_size
            mtime_ = int(st.st_mtime)
        stem = os.path.splitext(entry)[0]
        games.append({
            "id": system + "/" + entry, "system": system, "path": entry, "name": stem,
            "bytes": bytes_, "playcount": 0, "lastplayed": "", "genre": "", "image": None,
            "has_image": False, "desc": "", "players": "", "year": "", "developer": "",
            "publisher": "", "rating": None, "emulator": "", "core": "",
            "favorite": False, "mtime": mtime_,
            "key": normalize_title(stem),
        })

    total_bytes = sum(g["bytes"] for g in games)
    try:
        mtime = int(os.path.getmtime(gl_path))
    except OSError:
        mtime = 0
    summary = {"bytes": total_bytes, "count": len(games), "mtime": mtime}
    return games, summary


def _build_duplicates(games):
    by_key = collections.defaultdict(list)
    for g in games:
        if g["key"]:
            by_key[g["key"]].append(g)
    dups = []
    for key, group in by_key.items():
        if len({g["system"] for g in group}) < 2:
            continue
        dups.append({
            "key": key,
            "name": group[0]["name"],
            "ids": [g["id"] for g in group],
            "bytes": sum(g["bytes"] for g in group),
        })
    dups.sort(key=lambda d: -d["bytes"])
    return dups


# ---------------------------------------------------------------- launch command

_PERFMAX_RE = re.compile(r"sudo perfmax %GOVERNOR% %ROM%;\s*")
_PERFNORM_RE = re.compile(r";\s*sudo perfnorm\s*")
_NICE_RE = re.compile(r"nice -n -\d+ ")
_PLACEHOLDER_RE = re.compile(r"%[A-Z]+%")


_BARE_AMP_RE = re.compile(br"&(?!(?:[A-Za-z]+|#[0-9]+|#x[0-9A-Fa-f]+);)")
_XML_DECL_RE = re.compile(br"^\s*<\?xml[^>]*\?>")


def _es_candidates(root):
    out = []
    env = os.environ.get("JSM_ES_SYSTEMS")
    if env:
        out.append(env)
    out.append("/etc/emulationstation/es_systems.cfg")
    out.append(os.path.join(root, "_es-export", "es_systems.cfg"))
    return out


def _parse_es_root(raw):
    """Parse EmulationStation cfg bytes to a root element.

    The two ES cfg files have different shapes: es_systems.cfg is a rooted
    document (<systemList>), while ArkOS writes es_settings.cfg as a ROOTLESS
    fragment - an <?xml?> declaration followed by sibling <string>/<bool>
    elements. Both are parsed here; a fragment is re-parsed inside a synthetic
    root so its elements are reachable. Bare '&' is escaped first, as ES writes
    it raw. A file that is neither raises ET.ParseError for the caller to report.
    """
    cleaned = _BARE_AMP_RE.sub(b"&amp;", raw)
    try:
        return ET.fromstring(cleaned)
    except ET.ParseError:
        body = _XML_DECL_RE.sub(b"", cleaned, count=1)
        return ET.fromstring(b"<es-fragment>" + body + b"</es-fragment>")


def _parse_es_bytes(raw):
    root_el = _parse_es_root(raw)
    ext_map = {}
    aliases = {}
    for sysel in root_el.findall("system"):
        p = (sysel.findtext("path") or "").strip().rstrip("/")
        if not p:
            continue
        folder = p.rsplit("/", 1)[-1]
        if not folder:
            continue
        tokens = (sysel.findtext("extension") or "").split()
        ext_map[folder] = set(tokens)
        aliases[folder] = folder
        nm = (sysel.findtext("name") or "").strip()
        if nm:
            aliases[nm] = folder
    return ext_map, aliases


def accepted_extensions(root):
    """Return ({folder: set(ext)}, path_read). Missing/unreadable -> ({}, None)."""
    for cand in _es_candidates(root):
        if not cand or not os.path.isfile(cand):
            continue
        try:
            with open(cand, "rb") as f:
                raw = f.read()
            ext_map, _aliases = _parse_es_bytes(raw)
        except (OSError, ET.ParseError, LookupError):
            continue
        return ext_map, cand
    return {}, None


def _es_settings_text():
    """Raw es_settings.cfg text, or None off-device / missing / unreadable. JSM_ES_SETTINGS (a PC
    copy) replaces the device path - the same override settings.py's _settings_path() uses, so PC
    fixtures work with no code change. Duplicated here (not imported from settings.py) because
    settings.py imports library.py - importing it back would be circular."""
    path = os.environ.get("JSM_ES_SETTINGS") or "/home/ark/.emulationstation/es_settings.cfg"
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def _es_setting(text, key):
    """One value out of es_settings.cfg's `name="KEY" value="..."` rows, or None when `text` is
    None or the key is absent. Same regex settings.py's _read_setting_index() uses on the same
    file - kept in lockstep with it, not a second parser."""
    if not text:
        return None
    m = re.search(r'name="%s" value="([^"]*)"' % re.escape(key), text)
    return m.group(1) if m else None


def _resolve_emulator_core(emulators, sys_emulator, sys_core, game_emulator=None, game_core=None):
    """(emulator, core) in effect for one system, given its parsed `emulators` (a list of
    (name, [core, ...]) from es_systems.cfg), the per-system `<system>.emulator` / `<system>.core`
    choice read from es_settings.cfg (EmulationStation's own GuiMenu::openSystemEmulatorSettings -
    verified against the binary, 2026-09-14), and an optional per-game gamelist override.

    Precedence, narrowest scope wins: the per-game override (attached to one <game> row) beats the
    per-system choice (applies to every game on that system) beats the first <core> of the first
    <emulator> (today's fallback, unchanged when nothing above applies). Owner ruling R3: this stays
    per-console only - `game_emulator`/`game_core` are the pre-existing per-game read; do not extend
    it.

    A `sys_emulator`/`sys_core` naming something not actually in `emulators` (a stale or hand-typed
    setting) is IGNORED, never trusted - a bad setting must not make a game unlaunchable."""
    names = set(name for name, _cores in emulators)
    emulator = game_emulator or (sys_emulator if sys_emulator in names else None) \
        or (emulators[0][0] if emulators else "")
    core = game_core
    if not core and sys_core:
        for name, cores in emulators:
            if name == emulator and sys_core in cores:
                core = sys_core
                break
    if not core:
        for name, cores in emulators:
            if name == emulator:
                core = cores[0] if cores else ""
                break
    return emulator, core or ""


def emulator_options(es_systems_bytes, es_settings_text=None):
    """Read-only helper for a future "Emulators" card (per-console only, R3 - never per-game).

    For every <system> in es_systems.cfg, returns its selectable emulator/core options and which
    one is currently in effect - the same precedence `launch_command` uses, minus the per-game
    override (a card lists console-wide choices; it has no single game to read one from).

    Returns {system_folder: {"emulators": [(name, [core, ...]), ...],
                              "current_emulator": name, "current_core": name,
                              "governed": bool}}. "governed" is whether that system's raw <command>
    contains %GOVERNOR% - EmulationStation only wraps a speed governor around consoles that have it
    (e.g. love2d does not), so it is the one source of truth for whether Row Stack should touch speed
    at all (review.md finding 1, 2026-09-15).
    Never raises: a malformed or missing es_systems.cfg yields {}. No UI, no writes, no menu rows -
    building the card itself is a later seat's job."""
    if isinstance(es_systems_bytes, str):
        es_systems_bytes = es_systems_bytes.encode("utf-8")
    cleaned = _BARE_AMP_RE.sub(b"&amp;", es_systems_bytes)
    try:
        cfg_root = ET.fromstring(cleaned)
    except ET.ParseError:
        return {}
    if es_settings_text is None:
        es_settings_text = _es_settings_text()

    out = {}
    for sysel in cfg_root.findall("system"):
        path = (sysel.findtext("path") or "").rstrip("/")
        folder = path.rsplit("/", 1)[-1] if path else ""
        if not folder:
            continue
        emulators = [(em.get("name") or "", [c.text or "" for c in em.findall("cores/core")])
                     for em in sysel.findall("emulators/emulator")]
        sys_emulator = _es_setting(es_settings_text, "%s.emulator" % folder)
        sys_core = _es_setting(es_settings_text, "%s.core" % folder)
        emulator, core = _resolve_emulator_core(emulators, sys_emulator, sys_core)
        governed = "%GOVERNOR%" in (sysel.findtext("command") or "")
        out[folder] = {"emulators": emulators, "current_emulator": emulator, "current_core": core,
                        "governed": governed}
    return out


def launch_command(es_systems_bytes, root, game):
    """Build the shell command that launches `game` (an index.json game dict —
    needs "system", "path", "emulator", "core") against es_systems.cfg's raw
    bytes, for `root` (the app's --root, e.g. "/roms"). Returns None when no
    <system> block matches or an unresolved %PLACEHOLDER% remains (see SPEC/
    task notes: match by <path>, drop the perfmax/perfnorm/nice wrapper,
    resolve %EMULATOR%/%CORE%/%ROM%). Emulator/core precedence: per-game gamelist override, then
    the per-system es_settings.cfg choice (`<system>.emulator`/`.core` - EmulationStation's own
    per-console picker), then the first <core> of the first <emulator> - see
    _resolve_emulator_core()."""
    # The real file is not well-formed XML: a Tools block carries a bare "&" in
    # "2>&1", which made ET reject the WHOLE file (every launch said "no command",
    # console run #6). Escape bare ampersands first; ET unescapes them back.
    if isinstance(es_systems_bytes, str):
        es_systems_bytes = es_systems_bytes.encode("utf-8")
    cleaned = _BARE_AMP_RE.sub(b"&amp;", es_systems_bytes)
    try:
        cfg_root = ET.fromstring(cleaned)
    except ET.ParseError:
        return None

    system = game["system"]
    if system in FOLDER_GAME_SYSTEMS and not game.get("launch_path"):
        return None  # a harvested port with no row has no launcher to run
    want_path = root.rstrip("/") + "/" + system
    block = None
    fallback = None
    for sysel in cfg_root.findall("system"):
        path = (sysel.findtext("path") or "").rstrip("/")
        if path == want_path:
            block = sysel
            break
        if fallback is None and (sysel.findtext("name") or "") == system:
            fallback = sysel
    if block is None:
        block = fallback
    if block is None:
        return None

    cmd = (block.findtext("command") or "").strip()
    if not cmd:
        return None
    # Stripped on purpose: set_speed applies the same speed writes at launch and restore
    # (owner ruling 2026-09-15). Measured 2026-09-28 on Dead or Alive 2 (dreamcast): identical
    # speed state, no gain from perfmax or nice, and stock perfmax crashed remote launches.
    cmd = _PERFMAX_RE.sub("", cmd)
    cmd = _PERFNORM_RE.sub("", cmd)
    cmd = _NICE_RE.sub("", cmd, count=1)

    emulators = [(em.get("name") or "", [c.text or "" for c in em.findall("cores/core")])
                 for em in block.findall("emulators/emulator")]

    es_settings_text = _es_settings_text()
    sys_emulator = _es_setting(es_settings_text, "%s.emulator" % system)
    sys_core = _es_setting(es_settings_text, "%s.core" % system)
    emulator, core = _resolve_emulator_core(
        emulators, sys_emulator, sys_core, game.get("emulator"), game.get("core"))

    # a folder game's "path" is its FOLDER; the thing %ROM% must name is the
    # launcher script beside it ("launch_path"), or `bash <a directory>` is the
    # command the console would run.
    rom = root.rstrip("/") + "/" + system + "/" + (game.get("launch_path") or game["path"])
    cmd = cmd.replace("%EMULATOR%", emulator).replace("%CORE%", core).replace("%ROM%", shlex.quote(rom))

    if _PLACEHOLDER_RE.search(cmd):
        return None
    return cmd


# ---------------------------------------------------------------- descriptions side file

_DESCS = {}  # {(app_dir, system): {game id: description}} - read once per system per process


def _desc_sig(games):
    """One system's description fingerprint, stored in its `systems` summary as "desc_sig".
    It is what lets a rescan tell whether that system's descriptions file is still current
    WITHOUT reading it: EmulationStation touches a gamelist every time a game is played, which
    moves playcount and never a description, so that launch must not rewrite the descriptions.

    Sorted by id on purpose: EmulationStation rewrites a whole gamelist when it stops, and a row
    order that came back different would otherwise read as "the descriptions changed"."""
    h = hashlib.md5()
    for gid, text in sorted((g["id"], g.get("desc") or "") for g in games):
        h.update(gid.encode("utf-8", "surrogateescape"))
        h.update(b"\x1f")
        h.update(text.encode("utf-8", "surrogateescape"))
        h.update(b"\x1e")
    return h.hexdigest()


def _descs_path(app_dir, system):
    return os.path.join(app_dir, DESCS_DIR, system + ".json")


def _read_descs(path):
    """{game id: description} from one system's descriptions file - {} when it is missing,
    unreadable, or was written by a different INDEX_VERSION. Never raises: a description that
    cannot be read is a blank panel, and the key IS the game id, so a game can never be handed
    another game's text."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError):
        return {}
    if not isinstance(data, dict) or data.get("version") != INDEX_VERSION:
        return {}
    descs = data.get("descs")
    return descs if isinstance(descs, dict) else {}


def _write_descs(app_dir, fresh, recorded, gone):
    """Write the descriptions of the systems just scanned into `descs/<system>.json`.

    `fresh` is {system: summary} for the systems this run SCANNED - each summary carries the
    scanned text under "_descs", which this function consumes and removes. The systems carried
    over from the previous skeleton are not here: their files are already on disk and are left
    untouched, which is the whole point of splitting them. `recorded` is the previous skeleton's
    summaries, `gone` the systems that left the card.

    A system's file is rewritten only when its "desc_sig" moved or the file is missing: a played
    game moves a gamelist and forces a rescan, but never a description, and rewriting the biggest
    console's descriptions on every after-playing launch would put back part of the write this
    layout removes.
    """
    # FIRST, before a single new byte is asked for: v7 left ONE 10 MB descs.json beside the index,
    # nothing reads it any more, and card 1 is 100 % full. Freeing it last meant the first launch
    # after deploy had to hold both copies at once (review.md finding 6).
    _unlink(os.path.join(app_dir, DESCS_NAME))
    for system, summary in fresh.items():
        text = summary.pop("_descs", None) or {}
        path = _descs_path(app_dir, system)
        if (summary.get("desc_sig") == (recorded.get(system) or {}).get("desc_sig")
                and os.path.isfile(path)):
            continue
        _ensure_dir(os.path.join(app_dir, DESCS_DIR))
        _atomic_write_json(path, {"version": INDEX_VERSION, "descs": text})
        _DESCS.pop((app_dir, system), None)
    for system in gone:
        _unlink(_descs_path(app_dir, system))
        _DESCS.pop((app_dir, system), None)


def game_desc(app_dir, game):
    """The game's scraped description, or "" - read on demand from its system's descriptions
    file. The games page calls this where it used to read game["desc"]:

        library.game_desc(self.app_dir, game)

    `game` is an index game dict; its "id" and "system" are read, and an id the file does not
    carry reads as "". A caller that never calls this shows an empty description - nothing raises.

    v8 reads ONE system's file (the biggest is a fraction of the 9.5 MB v7 read on the first
    description of a session), so the stall this used to carry is gone with the split."""
    game = game or {}
    key = (app_dir, game.get("system") or "")
    if key not in _DESCS:
        _DESCS[key] = _read_descs(_descs_path(app_dir, key[1]))
    return _DESCS[key].get(game.get("id") or "", "")


# ---------------------------------------------------------------- the record slices (v8)

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def genre_file(genre):
    """The file name one (system, genre) pair's records live in, computed from the genre string
    alone so a reader goes straight to it and no manifest can disagree with the disk.

    Two halves, both needed. The slug is for the human debugging a card. The md5 is what makes it
    CORRECT: genres are free text out of a gamelist and two of them can slug to the same name,
    which would silently merge two lists. The `g-` prefix keeps a genre called "Con", "Aux" or
    "Nul" from becoming a reserved Windows device name on the PC side of this program."""
    genre = genre or ""
    slug = _SLUG_RE.sub("-", genre.lower()).strip("-")[:40]
    digest = hashlib.md5(genre.encode("utf-8", "surrogateescape")).hexdigest()[:8]
    return "g-%s.%s.json" % (slug, digest)


def _slice_dir(app_dir, system):
    return os.path.join(app_dir, SLICES_DIR, system)


def _ensure_dir(path):
    try:
        os.makedirs(path)
    except OSError:
        if not os.path.isdir(path):
            raise


def _unlink(path):
    try:
        os.remove(path)
    except OSError:
        pass


def _slice_names(d):
    try:
        return [n for n in os.listdir(d) if n.startswith("g-") and n.endswith(".json")]
    except OSError:
        return []


def _read_slice(app_dir, system, genre, count):
    """One (system, genre) file's records, or None on ANY doubt - missing, unreadable, written by
    another version, describing another pair, or holding a different number of records than the
    skeleton says it should. None always means "rescan it", never "show a shorter list": Row Stack
    is the console's only front-end and a quietly incomplete list is worse than a slow one."""
    path = os.path.join(_slice_dir(app_dir, system), genre_file(genre))
    try:
        with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
            data = json.load(f)
    except (ValueError, OSError):
        return None
    if not isinstance(data, dict) or data.get("version") != INDEX_VERSION:
        return None
    if data.get("system") != system or data.get("genre") != genre:
        return None
    games = data.get("games")
    if not isinstance(games, list) or len(games) != count:
        return None
    return games


def read_system_slices(app_dir, summary, system):
    """Every record of ONE system, or None on any doubt. `summary` is that system's entry in the
    skeleton, and its "genres" map is the manifest: which files must exist and how many records
    each must hold. Genres are walked in sorted order so the list a console shows is the same
    every time."""
    genres = (summary or {}).get("genres")
    if not isinstance(genres, dict):
        return None
    out = []
    for genre in sorted(genres):
        got = _read_slice(app_dir, system, genre, genres[genre])
        if got is None:
            return None
        out.extend(got)
    if len(out) != summary.get("count"):
        return None
    return out


def _write_if_changed(path, data):
    """Write the file only when its bytes would actually differ.

    A rescan is triggered by a gamelist's mtime moving, and Row Stack moves it every time a game
    is launched - one <playcount>, in one genre, on one console. Without this check that single
    launch rewrote every genre file of that console (measured on the PC mirror: 19 files / 1.06 MB
    for mame2003, and 236 files for a console whose gamelist carries junk genre strings). With it,
    it rewrites the ONE file that changed.

    Reading the old file to find out is far cheaper than writing it: on the card a write crosses
    mergerfs three times (temp file, write, rename) and a read crosses it once. The comparison is
    exact - byte-identical means current, with nothing to trust and no signature to go wrong."""
    try:
        with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
            if f.read() == json.dumps(data, ensure_ascii=False):
                return
    except (OSError, ValueError):
        pass
    _atomic_write_json(path, data)


def _write_slices(app_dir, games, fresh, gone):
    """Rewrite the slice files of the systems just scanned, and drop the ones that left.

    The skeleton is written by the CALLER, AFTER this: a crash in the middle leaves the OLD
    skeleton pointing at a directory that no longer matches it, and every reader here checks the
    count, so the next run rescans that system instead of trusting half a set."""
    by_system = {}
    for g in games:
        by_system.setdefault(g["system"], {}).setdefault(g.get("genre") or "", []).append(g)
    for system in fresh:
        d = _slice_dir(app_dir, system)
        _ensure_dir(d)
        wanted = {}
        for genre, group in by_system.get(system, {}).items():
            wanted[genre_file(genre)] = {"version": INDEX_VERSION, "system": system,
                                         "genre": genre, "games": group}
        for name in _slice_names(d):
            if name not in wanted:
                _unlink(os.path.join(d, name))   # that genre has no game on this console now
        for name, payload in wanted.items():
            _write_if_changed(os.path.join(d, name), payload)
    for system in gone:
        d = _slice_dir(app_dir, system)
        for name in _slice_names(d):
            _unlink(os.path.join(d, name))
        try:
            os.rmdir(d)
        except OSError:
            pass


def system_aggregates(games):
    """The landing screen's per-system numbers, counted the way its own rows count them.

    WARNING - every expression below is the one its reader uses today, character for character:
    `rows.genre_rows` buckets on `game.get("genre", "")`, and `rows.collection_rows` counts a
    favourite as `favorite in (True, "true")` and a played game as `playcount > 0`. Changing one
    of them here and not there is exactly how a card starts showing a number nothing else agrees
    with, which is a worse bug than the slow launch this layout exists to remove.

    Counted ONCE, at scan time, and stored in the skeleton, so `build_summary` sums a few dozen
    numbers instead of walking 15,588 records. "genres" doubles as the slice manifest.

    "fav" and "play" are the FLAG INDEX (v9): one [genre, game id] pair per favourite and per
    played game, which is exactly what `load_flagged` needs to go straight to the slice file that
    record lives in. They are built in the SAME pass as the counts beside them, from the same
    expression, so the number on the landing screen and the list behind it cannot drift apart -
    the count IS the length of the list. Small: tens of entries against 15,588 records."""
    genres = {}
    fav, play = [], []
    for game in games:
        genre = game.get("genre", "")
        if not isinstance(genre, str):
            # A JSON object key is always a string, so a null genre would be written "null" and
            # read back as a key no genre card ever asks for. Bucket it where an absent genre
            # already goes - neither reaches a card either way, and the file says what it means.
            genre = ""
        genres[genre] = genres.get(genre, 0) + 1
        if game.get("favorite") in (True, "true"):
            fav.append([genre, game.get("id")])
        if game.get("playcount", 0) > 0:
            play.append([genre, game.get("id")])
    return {"genres": genres, "favorites": len(fav), "played": len(play),
            "fav": fav, "play": play}


# ---------------------------------------------------------------- public API

def _scan_many(root, to_scan, progress):
    """Scan the named systems -> (their games, {system: summary}, {empty system: summary}).

    Each non-empty system's summary carries "desc_sig", the landing screen's aggregates, and the
    scanned description text under "_descs" - `_write_descs` consumes and removes that key before
    the summary is stored. Nothing here reads a system it was not asked to scan, which is what
    makes an after-playing launch cost one gamelist instead of the whole library."""
    ext_map, _path = accepted_extensions(root)
    games, systems, empty = [], {}, {}
    n = len(to_scan)
    for i, system in enumerate(to_scan):
        sys_games, summary = _scan_system(root, system, ext_map.get(system))
        if summary["count"]:
            summary["desc_sig"] = _desc_sig(sys_games)
            summary.update(system_aggregates(sys_games))
            summary["_descs"] = dict((g["id"], g["desc"]) for g in sys_games if g.get("desc"))
            for g in sys_games:
                g.pop("desc", None)   # the text lives in descs/<system>.json from v7 on
            games.extend(sys_games)
            systems[system] = summary
        else:
            empty[system] = summary
        if progress:
            progress(system, i + 1, n)
    return games, systems, empty


def _index_systems(root):
    """What the INDEX walks: _list_systems plus each folder-game system present on
    disk. SKIP_TOP keeps those out of _list_systems for every other reader, Health
    above all - see the FOLDER_GAME_SYSTEMS comment for why that must stay true."""
    systems = _list_systems(root)
    for name in sorted(FOLDER_GAME_SYSTEMS):
        if name not in systems and os.path.isdir(os.path.join(root, name)):
            systems.append(name)
    return systems


def _gamelist_mtime(root, system):
    try:
        return int(os.path.getmtime(os.path.join(root, system, "gamelist.xml")))
    except OSError:
        return None


# Public because the WRITER needs the same reading: `es_collections._apply_game_ops` must stat the
# gamelist immediately BEFORE it writes, and hand that number to `update_records` as the proof
# that the cache it is about to stamp fresh was describing that very file (see `update_records`).
gamelist_mtime = _gamelist_mtime


def _read_skeleton(app_dir):
    """index.json as it is on disk, or None when it cannot be trusted at all. `empty` is the
    parallel record of systems with zero games (movies, atari800...) - kept OUT of `systems` so
    they never show as a console, but tracked by mtime so a rescan can still skip them."""
    try:
        with open(os.path.join(app_dir, "index.json"), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError):
        return None
    if not isinstance(data, dict) or data.get("version") != INDEX_VERSION:
        return None
    if not isinstance(data.get("systems"), dict) or not isinstance(data.get("empty"), dict):
        return None
    return data


def refresh_index(app_dir, root, progress=None, force=()):
    """Bring the SKELETON up to date and return it - the per-system summaries and nothing else.

    Rescans ONLY what changed: a system whose gamelist.xml mtime differs from the skeleton, a new
    system, one whose descriptions file has gone missing, and every system in `force` (a delete
    round names its systems - an unlisted game's delete leaves the gamelist untouched). Removed
    systems drop out. No usable skeleton -> full scan. The changed systems' slice files and
    descriptions are rewritten; nothing else on disk is touched.

    THIS is what makes the first launch after a game cost what any other launch costs. Every
    number the landing screen draws is a sum of these summaries (`build_summary`), so that launch
    rescans one gamelist and rewrites one console's slices instead of re-serialising 18 MB."""
    cached = _read_skeleton(app_dir)
    current = _index_systems(root)
    if cached is not None and cached.get("root") != root:
        cached = None   # the card moved; nothing recorded against the old path can be trusted
    if cached is None:
        recorded, recorded_empty, to_scan, gone = {}, {}, list(current), set()
    else:
        recorded = cached.get("systems") or {}
        recorded_empty = cached.get("empty") or {}
        known = dict(recorded_empty)
        known.update(recorded)  # a system cannot be both; `recorded` wins if it somehow were
        to_scan = [s for s in current
                   if s in force or known.get(s, {}).get("mtime") != _gamelist_mtime(root, s)]
        # only a scan can rebuild a system's descriptions, so a missing file is a rescan of that
        # system alone - in v7 it condemned the whole index to a full rescan
        rest = set(to_scan)
        to_scan += [s for s in current
                    if s in recorded and s not in rest and not os.path.isfile(_descs_path(app_dir, s))]
        gone = (set(recorded) | set(recorded_empty)) - set(current)
        if not to_scan and not gone:
            return cached
    games, fresh, fresh_empty = _scan_many(root, to_scan, progress)
    drop = set(to_scan) | gone
    systems = dict((k, v) for k, v in recorded.items() if k not in drop)
    systems.update(fresh)
    empty = dict((k, v) for k, v in recorded_empty.items() if k not in drop)
    empty.update(fresh_empty)
    # a system that was rescanned and turned out EMPTY loses its old files exactly as one that
    # left the card does - otherwise its records outlive the console they came from
    emptied = gone | set(s for s in to_scan if s not in fresh)
    skeleton = {"generated": int(time.time()), "version": INDEX_VERSION, "root": root,
                "systems": systems, "empty": empty}
    try:
        _write_descs(app_dir, fresh, recorded, emptied)   # pops "_descs" out of every fresh summary
        _write_slices(app_dir, games, fresh, emptied)
        _atomic_write_json(os.path.join(app_dir, "index.json"), skeleton)
    except OSError as exc:
        # The cache is an OPTIMISATION and this is the launch path: Row Stack is the console's
        # only front-end, so a write that cannot happen must cost a slow launch, never no
        # front-end at all. A full card raised Errno 28 out of here on 2026-09-15 and took the
        # owner to the blue BaRT rescue menu at every power-on
        # (areas/gaming/vintage/r36h/memory/20260915-i-card-1-under-the-union-reserve-stopped-row-stack-starting.md).
        # The skeleton is returned UNWRITTEN and is correct in memory; every reader already
        # treats a slice that does not match it as "rescan", so the next launch simply scans
        # again. ui_health.py has guarded the same call since it was written; this path had not.
        print("index write failed, running without the cache: %s" % exc, file=sys.stderr)
        for summary in fresh.values():
            summary.pop("_descs", None)   # _write_descs may have stopped partway through
    return skeleton


def _assemble(app_dir, skeleton, tick=None):
    """(every record in the library, systems whose slices could not be read).

    `tick` is a no-argument yield point called between two consoles - the UI passes its
    `tick_loading`, so the busy screen's cassette keeps turning while this runs. It reads one
    slice file per genre off the card (216 files for the owner's 16,175 games), and a library
    whose skeleton is already current comes through here with NO scan in front of it, so without
    this the screen froze for the whole cold read: 3.1 s on the PC's first read of a fresh set,
    0.02 s once the OS has them cached - and the console reads them off an SD card with nothing
    cached after a boot.

    ⚠ It is NOT `progress`, though both end at the same repaint. `progress(system, i, n)` means
    "this console is being SCANNED", and the incremental-rescan checks below read it as exactly
    that - `calls == ["sysb"]` is how "only the changed console was rescanned" is tested. This
    pass reads back EVERY console in the skeleton, so reporting it through `progress` would make
    that probe say every console was rescanned and quietly void four checks."""
    games, bad = [], []
    systems = sorted(skeleton.get("systems") or {})
    for system in systems:
        if tick:
            tick()
        got = read_system_slices(app_dir, skeleton["systems"][system], system)
        if got is None:
            bad.append(system)
        else:
            games.extend(got)
    return games, bad


def load_index(app_dir, root, progress=None, force=(), tick=None):
    """THE FULL READ: the skeleton plus every game record and the cross-system duplicate groups.

    Same dict every caller has always got ("systems", "empty", "games", "duplicates", "root",
    "version", "generated"), so nothing downstream changed - only where the records were read
    from. Wanted by All games, Health, the reports, the delete rounds and the duplicate screen;
    entering ONE console or ONE genre must NOT come through here (see `load_system` /
    `load_genre`), and neither must the landing screen.

    A system whose slices are missing, corrupt or the wrong length is RESCANNED rather than
    silently shortened, and a library that still will not read after that is scanned whole.

    Two yield points, because they answer two different questions and one caller wants both:
    `progress(system, i, n)` fires when a console is SCANNED (and is read as exactly that by the
    incremental-rescan checks), `tick()` fires while the already-current slices are READ BACK -
    the part that runs even when nothing is rescanned. The UI hangs the same `tick_loading` off
    both, so the busy screen's cassette turns through either phase."""
    skeleton = refresh_index(app_dir, root, progress, force=force)
    games, bad = _assemble(app_dir, skeleton, tick)
    if bad:
        skeleton = refresh_index(app_dir, root, progress, force=tuple(bad))
        games, bad = _assemble(app_dir, skeleton, tick)
    if bad:
        # the slices cannot be rebuilt system by system: start from nothing, which is the same
        # recovery a corrupt index.json has always had
        _unlink(os.path.join(app_dir, "index.json"))
        skeleton = refresh_index(app_dir, root, progress)
        games, bad = _assemble(app_dir, skeleton, tick)
        if bad:
            # Three attempts and a console still will not read back - an unwritable card, or two
            # genres colliding on their md5 prefix. Taking `games` here would return a library
            # SHORTER than the skeleton it comes with: the landing screen would count that console
            # and All games / Health / the reports / the delete rounds would see none of it
            # (review.md finding 3). Scan the card whole, in memory, written nowhere: slow and
            # true beats fast and short.
            print("slices unreadable for %s: scanning in memory" % ", ".join(sorted(bad)),
                  file=sys.stderr)
            return scan(root, progress)
    out = dict(skeleton)
    out["games"] = games
    out["duplicates"] = _build_duplicates(games)
    return out


def scan(root, progress=None):
    """Full scan of `root` -> the index dict, records and all, written by nobody. Used by the CLI
    and by callers that want a library in memory without a cache on disk."""
    games, systems, empty = _scan_many(root, _index_systems(root), progress)
    for summary in systems.values():
        summary.pop("_descs", None)
    return {"generated": int(time.time()), "version": INDEX_VERSION, "root": root,
            "systems": systems, "empty": empty, "games": games,
            "duplicates": _build_duplicates(games)}


def load_system(app_dir, root, system):
    """Every record of ONE console, or None when anything at all is in doubt.

    The caller refreshes the skeleton first (`refresh_index`), so a mismatch here means a slice
    file is missing, corrupt, or from another version - and None then sends the caller to the
    full read, which rebuilds it. Measured on the device: the biggest console (mame2003, 1,843
    games) 0.115 s, the median console ~4 ms, against 0.89 s for all 15,588 records."""
    skeleton = _read_skeleton(app_dir)
    if skeleton is None or skeleton.get("root") != root:
        return None
    if system in (skeleton.get("empty") or {}):
        return []
    summary = (skeleton.get("systems") or {}).get(system)
    if summary is None:
        return None
    if summary.get("mtime") != _gamelist_mtime(root, system):
        return None
    return read_system_slices(app_dir, summary, system)


def load_genre(app_dir, root, genre):
    """Every record of ONE genre, across the consoles that have it, or None on any doubt.

    Stricter than `load_system` on purpose: a genre card's list is only complete if EVERY system
    is accounted for, so one system whose gamelist has moved, or one that appeared on the card
    since the skeleton was written, sends the whole read back to the full path. The systems are
    walked in sorted order, which is the order the full read builds them in."""
    skeleton = _read_skeleton(app_dir)
    if skeleton is None or skeleton.get("root") != root:
        return None
    systems = skeleton.get("systems") or {}
    empty = skeleton.get("empty") or {}
    if set(_index_systems(root)) != set(systems) | set(empty):
        return None
    out = []
    for system in sorted(systems):
        summary = systems[system]
        if summary.get("mtime") != _gamelist_mtime(root, system):
            return None
        count = (summary.get("genres") or {}).get(genre)
        if count is None:
            continue
        got = _read_slice(app_dir, system, genre, count)
        if got is None:
            return None
        out.extend(got)
    for system in empty:
        if empty[system].get("mtime") != _gamelist_mtime(root, system):
            return None
    return out


# ---- the flag index: Favorites and Last played without reading every record (v9) -------------

# {the key in a system summary: the count beside it that must equal its length}
_FLAG_COUNT = {"fav": "favorites", "play": "played"}


def load_flagged(app_dir, root, field, extra=()):
    """Every record carrying one flag - `field` "fav" (a favourite) or "play" (played at least
    once) - or None on any doubt.

    Favorites and Last played are the FIRST card of the Collections row, so this is the path the
    owner opens most, and until v9 it was the one that got slower: a flag can be on any console,
    so both took the full read - 1,350 slice files for a few dozen games. The flag index in each
    system summary (`system_aggregates`) says which games carry the flag and, crucially, WHICH
    GENRE each one is in, so this opens only the slice files those games actually live in.

    `extra` is game ids that must come back whether or not the cache records them flagged - the
    ops staged in collections-pending.json, which the caller reads (this file may not import
    es_collections: that closes an import cycle). A staged star is on a game the gamelists have
    never called a favourite, so it is in no slice file's flag list; its console is read whole
    instead, which is one console, not the library.

    VALIDATED against the skeleton before a single record is trusted, and ANY doubt returns None -
    which sends the caller to the full read, and the full read repairs the cache:
      - the skeleton must be the one written for THIS rom root,
      - the consoles on disk must be exactly the consoles it knows (a new one can hold favourites,
        exactly as it can hold a genre - the `load_genre` rule),
      - every console's gamelist.xml must still be at the mtime it was scanned at,
      - each flag list must be as long as the count stored beside it (a v8 summary has the count
        and no list, and reads as doubt rather than as "no favourites"),
      - every genre it names must be a genre the skeleton counts, its slice file must read back at
        the right length, and every id must be found in it.
    """
    skeleton = _read_skeleton(app_dir)
    if skeleton is None or skeleton.get("root") != root or field not in _FLAG_COUNT:
        return None
    systems = skeleton.get("systems") or {}
    empty = skeleton.get("empty") or {}
    if set(_index_systems(root)) != set(systems) | set(empty):
        return None
    for system in empty:
        if empty[system].get("mtime") != _gamelist_mtime(root, system):
            return None
    staged = {}
    for gid in extra:
        system, sep, _rel = (gid or "").partition("/")
        if sep and system in systems:
            staged.setdefault(system, set()).add(gid)
        # an id naming no console, or a console that is not on the card, can have no record here -
        # the full read would find none either, so it is skipped rather than escalated
    out = []
    for system in sorted(systems):
        summary = systems[system]
        if summary.get("mtime") != _gamelist_mtime(root, system):
            return None
        entries = summary.get(field)
        if not isinstance(entries, list) or len(entries) != summary.get(_FLAG_COUNT[field]):
            return None
        if not entries and system not in staged:
            continue
        if system in staged:
            # a staged flag names a game this console's lists do not carry, and only the record
            # itself says which genre it is in: read the console whole (its slice files, not the
            # library) and take the union
            games = read_system_slices(app_dir, summary, system)
            if games is None:
                return None
            # SAME strictness as the branch below: a malformed entry is doubt, and doubt is a
            # full read. Dropping it silently would return a Favorites list one game short - the
            # single thing this function promises never to do.
            for entry in entries:
                if not (isinstance(entry, (list, tuple)) and len(entry) == 2):
                    return None
            wanted = staged[system] | set(e[1] for e in entries)
            got = dict((g.get("id"), g) for g in games)
            for gid in wanted - staged[system]:
                if gid not in got:
                    return None      # a flagged id the console's own records do not carry
            out.extend(g for g in games if g.get("id") in wanted)
            continue
        by_genre = {}
        for entry in entries:
            if not (isinstance(entry, (list, tuple)) and len(entry) == 2):
                return None
            by_genre.setdefault(entry[0], []).append(entry[1])
        records = {}
        for genre in by_genre:
            count = (summary.get("genres") or {}).get(genre)
            if count is None:
                return None
            got = _read_slice(app_dir, system, genre, count)
            if got is None:
                return None
            wanted = set(by_genre[genre])
            records.update((g.get("id"), g) for g in got if g.get("id") in wanted)
        for _genre, gid in entries:
            record = records.get(gid)
            if record is None:
                return None
            out.append(record)
    return out


# ---- carrying Row Stack's OWN writes into the cache (v9) -------------------------------------

def mark_stale(app_dir, system):
    """Mark one console for a rescan at the next launch, and say nothing if even that cannot be
    written. The landing screen keeps counting it and its records are rebuilt from its gamelist -
    a rescan of one console costs a slow launch, a wrong record left in the cache costs the owner
    his trust in every number on the screen. EVERY doubt in `update_records` ends here.

    Public because the applier needs it too: it must not rely on the gamelist's mtime having
    moved to get the rescan it is owed. That mtime is whole SECONDS, so a gamelist rewritten
    inside the same second it was scanned in reads as unchanged - this is the one signal that
    does not depend on the clock."""
    try:
        skeleton = _read_skeleton(app_dir)
        if skeleton is None:
            return
        found = False
        for key in ("systems", "empty"):
            entry = (skeleton.get(key) or {}).get(system)
            if isinstance(entry, dict):
                entry["mtime"] = -1   # no real mtime is negative, so this can never match again
                found = True
        if found:
            _atomic_write_json(os.path.join(app_dir, "index.json"), skeleton)
    except OSError:
        pass


def update_records(app_dir, root, system, changes, before_mtime):
    """Carry into the cache an edit Row Stack ITSELF just made to one console's gamelist.xml.

    `before_mtime` is `gamelist_mtime(root, system)` taken by the caller IMMEDIATELY BEFORE it
    wrote the file, and it is the only thing here that proves the cache was TRUE a moment ago.
    Everything else this function does rebuilds the console's entry from the CACHED slices and
    then stamps the gamelist's new mtime on it - so if something else had moved that gamelist
    since the last scan, this would stamp "fresh" on records that were already wrong and no
    launch would ever rescan again. That is not hypothetical: `RowStack.sh` runs `save_staged`
    BEFORE `app.py` and that process never calls `refresh_index`, so a boot where staged ops
    survived (the power button, a crash, a flat battery) and EmulationStation or the PC
    `game-library` CLI moved the gamelists meanwhile lands here with a stale cache. Unless the
    skeleton's stored mtime equals `before_mtime`, this marks the console stale and returns
    False - the rescan the cache was owed all along.

    `changes` is {game id: {field: new value}} - exactly the fields the write changed, in the
    types a rescan of that gamelist would produce. Row Stack is the only thing that writes
    <playcount>, <lastplayed> or <favorite> into a gamelist on this card (es_collections.apply,
    EmulationStation stopped), and it knows which game and which fields it changed. Without this
    the file's mtime moved, and the NEXT launch rescanned that whole console to rediscover what
    this program had just done - 1,680 ms of a 5,751 ms launch, measured on the device.

    Three things move together, and the order is the one `refresh_index` uses for the same
    reason: the records in their (system, genre) slice files FIRST, then the console's entry in
    the skeleton - its aggregates, its flag lists and its gamelist mtime taken AFTER the write -
    LAST. A crash between them leaves the old mtime pointing at slices that no longer match it,
    and every reader already treats that as "rescan". A `genre` in `changes` MOVES the record
    between slice files, because `_write_slices` groups by genre from the records themselves.

    ANY doubt at all - no skeleton, another rom root, a console the skeleton does not carry,
    slices that will not read back, an id that is not in them, a failed write - marks that console
    for a rescan instead of leaving a wrong cache behind, and returns False. Nothing raises: this
    runs inside the applier that must never leave collections-pending.json on disk.
    -> True when the cache now matches the disk, False when a rescan was left owing instead."""
    if not changes:
        return True
    skeleton = _read_skeleton(app_dir)
    if skeleton is None or skeleton.get("root") != root:
        return False      # no cache to keep current - the next launch builds one from scratch
    summary = (skeleton.get("systems") or {}).get(system)
    if not isinstance(summary, dict):
        mark_stale(app_dir, system)   # unknown, or recorded as empty while we just edited it
        return False
    if before_mtime is None or summary.get("mtime") != before_mtime:
        # the cache was ALREADY describing a different file than the one we just edited - never
        # stamp fresh on records nothing proved current
        mark_stale(app_dir, system)
        return False
    games = read_system_slices(app_dir, summary, system)
    if games is None:
        mark_stale(app_dir, system)
        return False
    by_id = dict((g.get("id"), g) for g in games)
    if any(gid not in by_id for gid in changes):
        mark_stale(app_dir, system)
        return False
    for gid, fields in changes.items():
        by_id[gid].update(fields)
    summary = dict(summary)
    summary.update(system_aggregates(games))   # counts, genre tallies AND the flag lists
    try:
        _write_slices(app_dir, games, {system: summary}, ())
        mtime = _gamelist_mtime(root, system)
        if mtime is None:
            # the gamelist we were told was just written is not there to stat: never record a
            # mtime for a file we cannot see - a rescan is the only honest answer
            mark_stale(app_dir, system)
            return False
        summary["mtime"] = mtime
        skeleton["systems"][system] = summary
        _atomic_write_json(os.path.join(app_dir, "index.json"), skeleton)
    except OSError as exc:
        print("cache update failed for %s, leaving it to be rescanned: %s" % (system, exc),
              file=sys.stderr)
        mark_stale(app_dir, system)
        return False
    return True


# ------------------------------------------------- the landing screen's summary (2026-09-15)

def _stat_sig(path):
    """[size, mtime] of a file, or None when it is not there. A LIST and never a tuple, because
    this is compared against a stamp read back out of JSON, where a tuple has already become a
    list and `(1, 2) != [1, 2]` would make every summary read as stale forever."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    return [st.st_size, int(st.st_mtime)]


def summary_stamp(app_dir, root, watch=()):
    """Everything summary.json's numbers were computed from, as stat() facts only - nothing is
    read, nothing is parsed. Staleness is COMPUTED from this, never assumed: the summary is used
    only while a freshly taken stamp still equals the one in the file.

    Three parts, each for a way a number can move:
      - `index`: index.json's own size and mtime, so a rewrite by anything at all (this program,
        or the PC-side `game-library` CLI) invalidates it.
      - `gamelists`: every system's gamelist.xml mtime - the SAME signal `load_index` rescans on.
        This is the one that matters most: EmulationStation writes <playcount>/<lastplayed> into a
        gamelist when a game is played, and that moves the Collections row's "Last played" count.
        Skipping it would leave a summary that is internally consistent and shows yesterday's
        number. A system that appears or disappears changes the dict's KEYS, so it is caught too.
      - `watch`: files the caller names whose contents change a count - the collection .cfg files
        and collections-pending.json. library.py does not know where those live; ui_rows does.
        Same key rule: one appearing or disappearing is a change.
    """
    return {
        "index": _stat_sig(os.path.join(app_dir, "index.json")),
        "gamelists": dict((s, _gamelist_mtime(root, s)) for s in _index_systems(root)),
        "watch": dict((_posix(p), _stat_sig(p)) for p in watch),
    }


def summary_watch(app_dir, coll_dir, pending_name):
    """The files OUTSIDE index.json whose contents change a number on the landing screen: every
    collection file, the folder that holds them, and the pending ops staged over them. The result
    goes to `summary_stamp`, which stats each one.

    Listed fresh on every call, so a collection file that APPEARED or disappeared changes the
    stamp exactly as surely as one that was edited. The folder itself is in the list because an
    unreadable one yields no names at all - its own stat is what notices it coming back.

    The caller supplies the two paths rather than this file finding them: only it knows where
    EmulationStation keeps them (`es_collections.collections_dir()` / `es_collections.PENDING`),
    and importing that module here would close an import cycle - es_collections imports
    health_checks, which imports this file."""
    paths = [os.path.join(app_dir, pending_name), coll_dir]
    try:
        paths += [os.path.join(coll_dir, n) for n in sorted(os.listdir(coll_dir))
                  if fnmatch.fnmatch(n, "custom-*.cfg")]
    except OSError:
        pass
    return paths


def build_summary(skeleton, collections, stamp):
    """The finished numbers, SUMMED from the skeleton's per-system aggregates - not one game
    record is read. `skeleton` is what `refresh_index` returns.

    `collections` is {collection name: how many of its games are actually present} - the caller
    computes it (`ui_rows.collection_counts`), because only it knows how a game id becomes the
    path a `custom-<name>.cfg` stores. Counting a collection file's LINES instead is forbidden:
    such a file can still name a game that has been deleted since.

    The counting RULES live in `system_aggregates`, which runs once per system at scan time; this
    function only adds up what it produced. That is what lets the first launch after a game cost
    what any other launch costs: the played console is rescanned, its aggregates are recomputed,
    and every other console's numbers are added from the skeleton without touching its records."""
    systems = skeleton.get("systems") or {}
    genres = {}
    favorites = played = total = 0
    # Same rule as rows._has_games / MIN_SYSTEM_BYTES. Imported here, not copied:
    # the console row and All games must not be able to drift apart again.
    # rows does not import this module, so the import cannot cycle.
    import rows as rows_mod
    for summary in systems.values():
        if not rows_mod._has_games(summary):
            continue
        for genre, n in (summary.get("genres") or {}).items():
            genres[genre] = genres.get(genre, 0) + n
        favorites += summary.get("favorites", 0)
        played += summary.get("played", 0)
        total += summary.get("count", 0)
    return {
        "version": SUMMARY_VERSION,
        "stamp": stamp,
        "genres": genres,
        # only the two fields `rows.console_rows` reads: the count it draws, and the bytes its
        # MIN_SYSTEM_BYTES filter needs. The rest of a system summary is the games page's business.
        "systems": dict((name, {"count": s.get("count", 0), "bytes": s.get("bytes", 0)})
                        for name, s in systems.items()),
        "favorites": favorites,
        "played": played,
        "games": total,
        "collections": dict(collections or {}),
    }


def _summary_shaped(data):
    """True when every field is the type its reader will index into. A half-written or
    hand-edited summary must read as untrustworthy HERE, not raise out of the draw loop three
    frames later - nothing in this program may throw into a frame."""
    for key in ("favorites", "played", "games"):
        value = data.get(key)
        if not isinstance(value, int) or isinstance(value, bool):
            return False
    for key in ("genres", "collections"):
        got = data.get(key)
        if not isinstance(got, dict) or not all(isinstance(v, int) for v in got.values()):
            return False
    systems = data.get("systems")
    if not isinstance(systems, dict):
        return False
    for entry in systems.values():
        if (not isinstance(entry, dict) or not isinstance(entry.get("count"), int)
                or not isinstance(entry.get("bytes"), int)):
            return False
    return True


def load_summary(app_dir, stamp):
    """The summary's numbers while they can still be trusted, otherwise None.

    None means "rebuild me from the full index" - it NEVER means "draw a zero". It covers every
    doubt there is: no file, an unreadable one, one written by another SUMMARY_VERSION, one whose
    stamp no longer matches what is on disk, and one whose shape is not the shape this version
    writes. That is the whole safety argument for this file: the only way a wrong number can reach
    a card is a stale summary being believed, so every uncertainty resolves to a rebuild."""
    try:
        with open(os.path.join(app_dir, SUMMARY_NAME), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("version") != SUMMARY_VERSION:
        return None
    if data.get("stamp") != stamp:
        return None
    if not _summary_shaped(data):
        return None
    return data


def write_summary(app_dir, summary):
    """One atomic write, same as every other file here. Kilobytes - a few dozen numbers."""
    _atomic_write_json(os.path.join(app_dir, SUMMARY_NAME), summary)


def load_marks(app_dir):
    """Returns the whole marks.json dict, creating it if absent. An existing file whose
    _instructions differ from MARKS_INSTRUCTIONS is rewritten with the current text, so a
    code update reaches the file on the card instead of the first-ever text living forever."""
    path = os.path.join(app_dir, "marks.json")
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("marks"), dict):
                if data.get("_instructions") != MARKS_INSTRUCTIONS:
                    data = {"_instructions": MARKS_INSTRUCTIONS, "marks": data["marks"]}
                    _atomic_write_json(path, data)
                return data
        except (ValueError, OSError):
            pass
    data = {"_instructions": MARKS_INSTRUCTIONS, "marks": {}}
    _atomic_write_json(path, data)
    return data


def game_tags(marks, game_id):
    """The game's tags in TAGS order; `delete` is the stored drop mark (SPEC § marks.json v2)."""
    rec = marks["marks"].get(game_id) or {}
    have = set(rec.get("tags") or [])
    if rec.get("mark") == "drop":
        have.add("delete")
    return [t for t in TAGS if t in have]


def set_tag(app_dir, marks, game_id, tag):
    """Set exactly `tag` on the game, or CLEAR it if the game already carries it (a hotkey has to
    be able to undo itself - owner 2026-09-14, the stick hotkeys). Returns (marks, tag or None).
    Same record shape and same one atomic write as `cycle_tag`."""
    if tag not in TAGS:
        return marks, None
    new = None if tag in game_tags(marks, game_id) else tag
    return _write_tag(app_dir, marks, game_id, new)


def cycle_tag(app_dir, marks, game_id):
    """L1 (owner ruling 2026-09-13): ONE tag per game, each press moves to the next —
    none -> delete -> broken -> ... -> category -> none. Returns (marks, new tag or None); one atomic
    write. `delete` is stored as mark=drop, any other tag as `tags: [tag]`; a record with neither is
    removed. A game carrying several tags (written before this ruling) moves on from its first."""
    current = game_tags(marks, game_id)
    order = (None,) + TAGS
    new = order[(order.index(current[0] if current else None) + 1) % len(order)]
    return _write_tag(app_dir, marks, game_id, new)


def _write_tag(app_dir, marks, game_id, new):
    """The one writer for a game's single tag: `delete` is stored as mark=drop, any other tag as
    `tags: [tag]`, and a record left with neither is removed. Shared by `cycle_tag` and `set_tag`
    so the two can never disagree about the record shape."""
    rec = dict(marks["marks"].get(game_id) or {})
    rec.pop("tags", None)
    if rec.get("mark") == "drop":
        del rec["mark"]
    if new == "delete":
        rec["mark"] = "drop"
    elif new:
        rec["tags"] = [new]
    if rec.get("mark") or rec.get("tags"):
        rec["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        marks["marks"][game_id] = rec
    else:
        marks["marks"].pop(game_id, None)
    _atomic_write_json(os.path.join(app_dir, "marks.json"), marks)
    return marks, new


def remove_marks(app_dir, marks, game_ids):
    """Drops the marks of game_ids (games a delete round removed). Writes atomically."""
    for game_id in game_ids:
        marks["marks"].pop(game_id, None)
    _atomic_write_json(os.path.join(app_dir, "marks.json"), marks)
    return marks


# ---------------------------------------------------------------- self-test

def _selftest():
    import shutil

    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    tmp = tempfile.mkdtemp(prefix="jayslib-selftest-")
    try:
        root = os.path.join(tmp, "roms")
        sysa = os.path.join(root, "sysa")
        sysb = os.path.join(root, "sysb")
        os.makedirs(sysa)
        os.makedirs(sysb)
        os.makedirs(os.path.join(sysa, "Extras"))

        # sysa: BOM + CRLF, covers m3u multi-disc, a <folder>-wrapped nested <game>
        # (folder game), an &amp; title, two same-system same-title rows (must NOT
        # dup-match each other), plus one file left unlisted.
        gamelist_a = (
            '<?xml version="1.0"?>\r\n'
            "<gameList>\r\n"
            "  <game>\r\n"
            "    <path>./Chrono Trigger.chd</path>\r\n"
            "    <name>Chrono Trigger</name>\r\n"
            "    <genre>RPG</genre>\r\n"
            "    <favorite>true</favorite>\r\n"
            "    <gametype>hack</gametype>\r\n"
            "  </game>\r\n"
            "  <game>\r\n"
            "    <path>./Zelda &amp; Link.chd</path>\r\n"
            "    <name>Zelda &amp; Link</name>\r\n"
            "  </game>\r\n"
            "  <game>\r\n"
            "    <path>./Game One.m3u</path>\r\n"
            "    <name>Game One</name>\r\n"
            "  </game>\r\n"
            "  <folder>\r\n"
            "    <path>./Extras</path>\r\n"
            "    <name>Extras</name>\r\n"
            "    <game>\r\n"
            "      <path>./Extras/Bonus Game.chd</path>\r\n"
            "      <name>Bonus Game</name>\r\n"
            "    </game>\r\n"
            "  </folder>\r\n"
            "  <game>\r\n"
            "    <path>./Same Title.chd</path>\r\n"
            "    <name>Same Title</name>\r\n"
            "  </game>\r\n"
            "  <game>\r\n"
            "    <path>./Same Title 2.chd</path>\r\n"
            "    <name>Same Title</name>\r\n"
            "  </game>\r\n"
            "</gameList>\r\n"
        )
        with open(os.path.join(sysa, "gamelist.xml"), "wb") as f:
            f.write(b"\xef\xbb\xbf" + gamelist_a.encode("utf-8"))  # UTF-8 BOM

        with open(os.path.join(sysa, "Chrono Trigger.chd"), "wb") as f:
            f.write(b"C" * 100)
        with open(os.path.join(sysa, "Zelda & Link.chd"), "wb") as f:
            f.write(b"Z" * 250)
        with open(os.path.join(sysa, "Game One (Disc 1).chd"), "wb") as f:
            f.write(b"D" * 300)
        with open(os.path.join(sysa, "Game One (Disc 2).chd"), "wb") as f:
            f.write(b"D" * 400)
        m3u_path = os.path.join(sysa, "Game One.m3u")
        with open(m3u_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("Game One (Disc 1).chd\nGame One (Disc 2).chd\n")
        with open(os.path.join(sysa, "Extras", "Bonus Game.chd"), "wb") as f:
            f.write(b"B" * 50)
        with open(os.path.join(sysa, "Extras", "data.bin"), "wb") as f:
            f.write(b"E" * 20)
        with open(os.path.join(sysa, "Same Title.chd"), "wb") as f:
            f.write(b"S" * 10)
        with open(os.path.join(sysa, "Same Title 2.chd"), "wb") as f:
            f.write(b"S" * 10)
        with open(os.path.join(sysa, "Mystery.rom"), "wb") as f:
            f.write(b"M" * 33)

        # sysb: plain LF, cross-system duplicate partner for "Chrono Trigger".
        gamelist_b = (
            "<gameList>\n"
            "  <game>\n"
            "    <path>./Chrono Trigger (b).chd</path>\n"
            "    <name>Chrono Trigger</name>\n"
            "  </game>\n"
            "  <game>\n"
            "    <path>./Override Game.chd</path>\n"
            "    <name>Override Game</name>\n"
            "    <emulator>retroarch32</emulator>\n"
            "    <core>picodrive</core>\n"
            "  </game>\n"
            "  <game><path>./neogeo.zip</path><name>BIOS</name><hidden>true</hidden></game>\n"
            "  <game><path>./Gone.rom</path><name>Gone</name></game>\n"
            "</gameList>\n"
        )
        with open(os.path.join(sysb, "gamelist.xml"), "w", encoding="utf-8", newline="\n") as f:
            f.write(gamelist_b)
        with open(os.path.join(sysb, "Chrono Trigger (b).chd"), "wb") as f:
            f.write(b"C" * 60)
        with open(os.path.join(sysb, "Override Game.chd"), "wb") as f:
            f.write(b"O" * 40)
        with open(os.path.join(sysb, "neogeo.zip"), "wb") as f:
            f.write(b"B" * 10)

        # a broken gamelist system: must still index its files as unlisted games.
        sysc = os.path.join(root, "sysc")
        os.makedirs(sysc)
        with open(os.path.join(sysc, "gamelist.xml"), "w", encoding="utf-8") as f:
            f.write("<gameList><game><path>./oops.chd</unclosed>")
        with open(os.path.join(sysc, "orphan.chd"), "wb") as f:
            f.write(b"O" * 77)

        progress_calls = []
        data = scan(root, progress=lambda s, i, n: progress_calls.append((s, i, n)))

        check("3 systems scanned", set(data["systems"].keys()) == {"sysa", "sysb", "sysc"})
        check("progress called once per system", len(progress_calls) == 3, progress_calls)

        by_id = {g["id"]: g for g in data["games"]}
        check("sysa game count == 7", data["systems"]["sysa"]["count"] == 7,
              data["systems"]["sysa"]["count"])
        check("folder row not counted as its own game", "sysa/Extras" not in by_id)

        g = by_id.get("sysa/Zelda & Link.chd")
        check("&amp; title unescaped and file found", g is not None and g["bytes"] == 250,
              g)
        check("non-favorite row gets favorite=False", g is not None and g["favorite"] is False, g)
        check("non-favorite row gets real mtime", g is not None and g["mtime"] > 0, g)

        g = by_id.get("sysa/Chrono Trigger.chd")
        check("favorite row parsed as favorite=True", g is not None and g["favorite"] is True, g)
        check("a row carrying <gametype>hack</gametype> is a hack",
              g is not None and g["gametype"] == "hack", g)
        check("a row without the tag, and an unlisted file, are commercial releases",
              by_id["sysa/Zelda & Link.chd"]["gametype"] == ""
              and not by_id["sysc/orphan.chd"].get("gametype"))
        check("every known type is read as itself; an unknown or empty value is the default",
              [game_type(t) for t in (" Hack ", "translation", "pirate", "homebrew", "prototype",
                                      "cracked", "", None)]
              == ["hack", "translation", "pirate", "homebrew", "prototype", "", "", ""])

        g = by_id.get("sysa/Game One.m3u")
        expected_m3u_bytes = len("Game One (Disc 1).chd\nGame One (Disc 2).chd\n".encode("utf-8")) + 300 + 400
        check("m3u bytes include both discs", g is not None and g["bytes"] == expected_m3u_bytes,
              (g["bytes"] if g else None, expected_m3u_bytes))
        check("m3u discs excluded as separate unlisted games",
              "sysa/Game One (Disc 1).chd" not in by_id and "sysa/Game One (Disc 2).chd" not in by_id)

        g = by_id.get("sysa/Extras/Bonus Game.chd")
        check("folder game sums whole folder", g is not None and g["bytes"] == 50 + 20, g)

        g = by_id.get("sysa/Mystery.rom")
        check("unlisted file indexed with empty metadata",
              g is not None and g["bytes"] == 33 and g["name"] == "Mystery" and g["genre"] == "",
              g)
        check("unlisted file gets favorite=False", g is not None and g["favorite"] is False, g)
        check("unlisted file gets real mtime", g is not None and g["mtime"] > 0, g)

        g = by_id.get("sysc/orphan.chd")
        check("bad gamelist still indexes its files as unlisted",
              g is not None and g["bytes"] == 77, g)

        g = by_id.get("sysb/Override Game.chd")
        check("emulator/core override fields indexed",
              g is not None and g["emulator"] == "retroarch32" and g["core"] == "picodrive", g)
        g = by_id.get("sysb/Chrono Trigger (b).chd")
        check("emulator/core default to empty string when absent",
              g is not None and g["emulator"] == "" and g["core"] == "", g)
        g = by_id.get("sysa/Mystery.rom")
        check("unlisted game gets empty emulator/core",
              g is not None and g["emulator"] == "" and g["core"] == "", g)

        check("index carries INDEX_VERSION", data["version"] == INDEX_VERSION)
        check("hidden row (BIOS zip) is not a game and not re-added as unlisted",
              "sysb/neogeo.zip" not in by_id, sorted(i for i in by_id if i.startswith("sysb/")))
        check("a gamelist row whose file is not on the card is not a game",
              "sysb/Gone.rom" not in by_id and data["systems"]["sysb"]["count"] == 2)

        dup_keys = {d["key"]: d for d in data["duplicates"]}
        check("cross-system duplicate found", "chrono trigger" in dup_keys)
        if "chrono trigger" in dup_keys:
            d = dup_keys["chrono trigger"]
            check("cross-system duplicate has both systems",
                  set(gid.split("/")[0] for gid in d["ids"]) == {"sysa", "sysb"}, d)
        check("same-system same-title is NOT a duplicate group", "same title" not in dup_keys)

        check("normalize_title strips trailing tag and 'the'",
              normalize_title("The Legend of Zelda (USA)") == "legend of zelda")
        check("human_bytes: B is a whole number", human_bytes(33) == "33 B", human_bytes(33))
        check("human_bytes: KB is a whole number, no decimals",
              human_bytes(12 * 1024) == "12 KB" and human_bytes(2600) == "3 KB",
              (human_bytes(12 * 1024), human_bytes(2600)))
        check("human_bytes: MB is a whole number, no decimals",
              human_bytes(756 * 1024 * 1024) == "756 MB", human_bytes(756 * 1024 * 1024))
        check("human_bytes: GB keeps decimals, trailing zeros trimmed but never below 1",
              human_bytes(int(1.2 * 1024 ** 3)) == "1.2 GB"
              and human_bytes(int(2 * 1024 ** 3)) == "2.0 GB"
              and human_bytes(int(1.42 * 1024 ** 3)) == "1.42 GB",
              (human_bytes(int(1.2 * 1024 ** 3)), human_bytes(int(2 * 1024 ** 3)), human_bytes(int(1.42 * 1024 ** 3))))

        # load_index cache rule: unchanged mtimes -> same object back, untouched.
        app_dir = os.path.join(tmp, "app")
        os.makedirs(app_dir)
        idx1 = load_index(app_dir, root)
        idx2 = load_index(app_dir, root)
        check("load_index cache hit returns same generated stamp",
              idx1["generated"] == idx2["generated"])
        os.utime(os.path.join(sysa, "gamelist.xml"), None)
        time.sleep(1.1)
        os.utime(os.path.join(sysa, "gamelist.xml"), None)
        idx3 = load_index(app_dir, root)
        check("load_index rescans when a gamelist mtime changed",
              idx3["generated"] >= idx2["generated"])

        # incremental: only the changed system is rescanned; force= adds one; a removed
        # system drops out (owner ask 2026-09-11: the post-delete scan re-read every console)
        calls = []
        record = lambda s, i, n: calls.append(s)  # noqa: E731
        with open(os.path.join(sysb, "gamelist.xml"), "a") as f:
            f.write("\n")
        os.utime(os.path.join(sysb, "gamelist.xml"), (time.time() + 5, time.time() + 5))
        idx5 = load_index(app_dir, root, record)
        check("load_index rescans only the system whose gamelist changed", calls == ["sysb"], calls)
        check("incremental rescan keeps the other systems' games",
              len(idx5["games"]) == len(idx3["games"]), (len(idx5["games"]), len(idx3["games"])))
        del calls[:]
        load_index(app_dir, root, record, force=("sysc",))
        check("force= rescans a system whose gamelist did not change", calls == ["sysc"], calls)
        del calls[:]
        check("nothing changed -> no rescan", load_index(app_dir, root, record) is not None and calls == [], calls)
        shutil.rmtree(sysc)
        idx7 = load_index(app_dir, root, record)
        check("removed system drops out without rescanning the rest",
              calls == [] and "sysc" not in idx7["systems"]
              and not any(g["system"] == "sysc" for g in idx7["games"]), calls)

        # es_systems.cfg extensions: an unlisted save, screenshot or emulator folder is not a game
        with open(os.path.join(sysa, "Chrono Trigger.srm"), "wb") as f:
            f.write(b"save")
        os.makedirs(os.path.join(sysa, "Snes9x"))
        cfg_path = os.path.join(tmp, "es_systems.cfg")
        with open(cfg_path, "w", encoding="utf-8") as f:
            f.write("<systemList><system><name>sysa</name><path>/roms/sysa/</path>"
                    "<extension>.chd .CHD .m3u .rom</extension><command>x 2>&1</command></system></systemList>")
        os.environ["JSM_ES_SYSTEMS"] = cfg_path
        try:
            filtered = {g["id"] for g in scan(root)["games"]}
        finally:
            del os.environ["JSM_ES_SYSTEMS"]
        check("unlisted save / emulator folder hidden by es_systems extensions",
              "sysa/Chrono Trigger.srm" not in filtered and "sysa/Snes9x" not in filtered, filtered)
        check("unlisted file with an accepted extension still a game", "sysa/Mystery.rom" in filtered)
        check("a system es_systems.cfg does not name is not filtered", "sysb/Chrono Trigger (b).chd" in filtered)

        # a pre-existing cache written before "emulator"/"core" existed (no
        # "version" key) must be treated as stale and rescanned.
        stale_dir = os.path.join(tmp, "app_stale")
        os.makedirs(stale_dir)
        stale = dict(idx3)
        del stale["version"]
        with open(os.path.join(stale_dir, "index.json"), "w", encoding="utf-8") as f:
            json.dump(stale, f)
        idx4 = load_index(stale_dir, root)
        check("load_index rescans a versionless (pre-emulator/core) cache",
              idx4.get("version") == INDEX_VERSION)

        # launch_command: pure function over an es_systems.cfg-shaped cfg.
        fake_cfg = (
            "<systemList>\n"
            "  <system><name>gb</name><path>/roms/gb/</path>\n"
            "    <command>sudo perfmax %GOVERNOR% %ROM%; nice -n -19 "
            "/usr/local/bin/%EMULATOR% -L /home/ark/.config/%EMULATOR%/cores/%CORE%_libretro.so %ROM%; "
            "sudo perfnorm</command>\n"
            "    <emulators><emulator name=\"retroarch\"><cores><core>gambatte</core><core>mgba</core>"
            "</cores></emulator></emulators>\n"
            "  </system>\n"
            "  <system><name>msdos</name><path>/roms/dos/</path>\n"
            "    <command>sudo perfmax %GOVERNOR% %ROM%; nice -n -19 "
            "/usr/local/bin/%EMULATOR% -L /home/ark/.config/%EMULATOR%/cores/%CORE%_libretro.so %ROM%; "
            "sudo perfnorm</command>\n"
            "    <emulators><emulator name=\"retroarch\"><cores><core>dosbox_pure</core></cores>"
            "</emulator></emulators>\n"
            "  </system>\n"
            "  <system><name>megadrive</name><path>/roms/megadrive/</path>\n"
            "    <command>sudo perfmax %GOVERNOR% %ROM%; nice -n -19 "
            "/usr/local/bin/%EMULATOR% -L /home/ark/.config/%EMULATOR%/cores/%CORE%_libretro.so %ROM%; "
            "sudo perfnorm</command>\n"
            "    <emulators><emulator name=\"retroarch\"><cores><core>genesis_plus_gx</core></cores>"
            "</emulator><emulator name=\"retroarch32\"><cores><core>picodrive</core></cores>"
            "</emulator></emulators>\n"
            "  </system>\n"
            "  <system><name>dup</name><path>/roms2/dup/</path><command>/wrong/%ROM%</command></system>\n"
            "  <system><name>dup</name><path>/roms/dup/</path>\n"
            "    <command>/usr/local/bin/dup.sh %ROM%</command>\n"
            "  </system>\n"
            "  <system><name>ports</name><path>/roms/ports/</path>\n"
            "    <command>/roms/ports/launch.sh %ROM%</command>\n"
            "  </system>\n"
            "</systemList>\n"
        ).encode("utf-8")

        cmd = launch_command(fake_cfg, "/roms", {"system": "gb", "path": "Tetris.gb", "emulator": "", "core": ""})
        check("(a) gb default emulator/core, perfmax/perfnorm/nice stripped",
              cmd == "/usr/local/bin/retroarch -L /home/ark/.config/retroarch/cores/gambatte_libretro.so "
                     "/roms/gb/Tetris.gb", cmd)

        cmd = launch_command(fake_cfg, "/roms", {"system": "megadrive", "path": "Sonic.md",
                                                  "emulator": "retroarch32", "core": "picodrive"})
        check("(b) per-game emulator/core override resolved",
              cmd == "/usr/local/bin/retroarch32 -L /home/ark/.config/retroarch32/cores/picodrive_libretro.so "
                     "/roms/megadrive/Sonic.md", cmd)

        cmd = launch_command(fake_cfg, "/roms", {"system": "dos", "path": "game.exe", "emulator": "", "core": ""})
        check("(c) 'dos' folder matches the 'msdos'-named block by <path>",
              cmd == "/usr/local/bin/retroarch -L /home/ark/.config/retroarch/cores/dosbox_pure_libretro.so "
                     "/roms/dos/game.exe", cmd)

        cmd = launch_command(fake_cfg, "/roms", {"system": "dup", "path": "g.rom", "emulator": "", "core": ""})
        check("(d) duplicate-name block matched by /roms/... path, not /roms2/...",
              cmd == "/usr/local/bin/dup.sh /roms/dup/g.rom", cmd)

        # ports is a folder game: "path" is the folder, "launch_path" the .sh %ROM% names
        cmd = launch_command(fake_cfg, "/roms", {"system": "ports", "path": "game",
                                                 "launch_path": "game.sh", "emulator": "", "core": ""})
        check("(e) placeholder-free command passes through with %ROM% substituted",
              cmd == "/roms/ports/launch.sh /roms/ports/game.sh", cmd)

        cmd = launch_command(fake_cfg, "/roms", {"system": "gb", "path": "Jay's Game (test).gb",
                                                  "emulator": "", "core": ""})
        check("(f) ROM path with space+apostrophe survives shlex.split intact",
              cmd is not None and shlex.split(cmd)[-1] == "/roms/gb/Jay's Game (test).gb", cmd)

        cmd = launch_command(fake_cfg, "/roms", {"system": "nope", "path": "x", "emulator": "", "core": ""})
        check("no matching block returns None", cmd is None)

        # The real es_systems.cfg is not well-formed XML (bare & in "2>&1" in the
        # tools block); a strict parse lost every system on the console (run #6).
        amp_cfg = fake_cfg.replace(
            b"<systemList>",
            b"<systemList><system><name>tools</name><path>/roms/tools/</path>"
            b"<command>sudo chmod 666 /dev/tty1; %ROM% 2>&1 > /dev/tty1</command></system>", 1)
        cmd = launch_command(amp_cfg, "/roms",
                             {"system": "gb", "path": "Tetris.gb", "emulator": "", "core": ""})
        check("bare & elsewhere in the cfg does not break lookup", cmd is not None and "gambatte" in cmd)
        cmd = launch_command(amp_cfg, "/roms",
                             {"system": "tools", "path": "x.sh", "emulator": "", "core": ""})
        check("bare & survives the round trip", cmd is not None and "2>&1" in cmd)

        # per-system emulator/core (es_settings.cfg), precedence against the per-game override
        # and the first-<core> fallback - PC fixture via JSM_ES_SETTINGS, same override pattern
        # settings.py's _settings_path() uses.
        settings_path = os.path.join(tmp, "es_settings.cfg")
        with open(settings_path, "w", encoding="utf-8") as f:
            f.write(
                '<?xml version="1.0"?>\n'
                '<config>\n'
                '  <string name="megadrive.emulator" value="retroarch32" />\n'
                '  <string name="megadrive.core" value="picodrive" />\n'
                '  <string name="dos.emulator" value="no_such_emulator" />\n'
                '</config>\n'
            )
        os.environ["JSM_ES_SETTINGS"] = settings_path
        try:
            # no per-system key for "gb" -> falls back to today's behaviour (first core).
            cmd = launch_command(fake_cfg, "/roms", {"system": "gb", "path": "Tetris.gb",
                                                      "emulator": "", "core": ""})
            check("(g) no es_settings.cfg key: falls back to first <core>",
                  cmd is not None and "gambatte" in cmd, cmd)

            # "megadrive" has a key -> honoured when the game has no override of its own.
            cmd = launch_command(fake_cfg, "/roms", {"system": "megadrive", "path": "Sonic.md",
                                                      "emulator": "", "core": ""})
            check("(h) es_settings.cfg per-system choice honoured with no per-game override",
                  cmd is not None and "retroarch32" in cmd and "picodrive" in cmd, cmd)

            # a per-game override still wins over the per-system choice.
            cmd = launch_command(fake_cfg, "/roms", {"system": "megadrive", "path": "Sonic.md",
                                                      "emulator": "retroarch", "core": "genesis_plus_gx"})
            check("(i) per-game override still wins over the es_settings.cfg per-system choice",
                  cmd is not None and "retroarch " in cmd and "genesis_plus_gx" in cmd
                  and "retroarch32" not in cmd, cmd)

            # "dos" names an emulator that does not exist in this system's <emulators> block ->
            # ignored, degrades to today's fallback, never unlaunchable.
            cmd = launch_command(fake_cfg, "/roms", {"system": "dos", "path": "game.exe",
                                                      "emulator": "", "core": ""})
            check("(j) unknown emulator name in es_settings.cfg degrades, does not crash",
                  cmd is not None and "dosbox_pure" in cmd, cmd)
        finally:
            del os.environ["JSM_ES_SETTINGS"]

        # emulator_options(): pure read, no game in the picture.
        opts = emulator_options(fake_cfg, es_settings_text=(
            '<string name="megadrive.emulator" value="retroarch32" />'
            '<string name="megadrive.core" value="picodrive" />'))
        check("emulator_options lists every system", set(opts.keys()) == {"gb", "dos", "dup", "ports", "megadrive"}, opts.keys())
        check("emulator_options reports the es_settings.cfg choice as current",
              opts["megadrive"]["current_emulator"] == "retroarch32"
              and opts["megadrive"]["current_core"] == "picodrive", opts["megadrive"])
        check("emulator_options falls back to the first core with no es_settings.cfg key",
              opts["gb"]["current_emulator"] == "retroarch" and opts["gb"]["current_core"] == "gambatte",
              opts["gb"])
        check("emulator_options lists the full option set, not just the current one",
              opts["megadrive"]["emulators"] == [("retroarch", ["genesis_plus_gx"]),
                                                  ("retroarch32", ["picodrive"])], opts["megadrive"])
        check("emulator_options marks a %GOVERNOR%-wrapped command as governed",
              opts["gb"]["governed"] is True, opts["gb"])
        check("emulator_options marks a command with no %GOVERNOR% as not governed",
              opts["ports"]["governed"] is False, opts["ports"])

        # marks + tags (SPEC § marks.json v2): ONE tag per game, L1 cycles; delete IS mark=drop.
        marks_dir = os.path.join(tmp, "app2")
        os.makedirs(marks_dir)
        m = load_marks(marks_dir)
        check("marks.json starts with instructions and empty marks",
              m["_instructions"] == MARKS_INSTRUCTIONS and m["marks"] == {})
        gid = "sysa/Chrono Trigger.chd"
        seen = []
        for _ in range(len(TAGS) + 1):
            m, tag = cycle_tag(marks_dir, m, gid)
            seen.append(tag)
            if tag == "delete":
                check("delete tag stored as mark=drop", m["marks"][gid] .get("mark") == "drop" and "tags" not in m["marks"][gid])
            elif tag:
                check("one tag at a time: %s" % tag, game_tags(m, gid) == [tag] and "mark" not in m["marks"][gid])
        check("L1 cycles every tag then clears", seen == list(TAGS) + [None], seen)
        check("a record with nothing left is removed", gid not in m["marks"])
        m["marks"]["sysa/Old.chd"] = {"mark": "keep"}
        check("a retired keep record reads as no tag and survives", game_tags(m, "sysa/Old.chd") == [])
        m["marks"]["sysa/Multi.chd"] = {"mark": "drop", "tags": ["image"]}
        m, tag = cycle_tag(marks_dir, m, "sysa/Multi.chd")
        check("an older several-tag record moves on from its first tag", tag == "broken" and game_tags(m, "sysa/Multi.chd") == ["broken"])
        m, _tag = cycle_tag(marks_dir, m, gid)
        m_reloaded = load_marks(marks_dir)
        check("mark persisted after reload", m_reloaded["marks"].get(gid, {}).get("mark") == "drop")
        # stale instructions from an older JSM are refreshed on load; marks survive.
        _atomic_write_json(os.path.join(marks_dir, "marks.json"),
                           {"_instructions": "old text", "marks": m_reloaded["marks"]})
        m_stale = load_marks(marks_dir)
        with open(os.path.join(marks_dir, "marks.json"), "r", encoding="utf-8") as f:
            on_disk = json.load(f)
        check("stale instructions refreshed on disk, marks kept",
              on_disk["_instructions"] == MARKS_INSTRUCTIONS
              and on_disk["marks"].get(gid, {}).get("mark") == "drop"
              and m_stale["marks"] == on_disk["marks"])

        # -- folder games (ports): the real EASYROMS/ports shapes ----------------
        # opentyrian: relative launcher + <image> inside the folder (the usual port)
        # Half-Life: device-absolute <path>, folder named in <image>
        # Quake: harvested, NO row at all (owner ruling 52)
        # PortMaster.sh / autoinstall / PortMaster: never games
        ports = os.path.join(root, "ports")
        for sub in ("opentyrian", "Half-Life", "Quake", "autoinstall", "PortMaster", "Empty"):
            os.makedirs(os.path.join(ports, sub))
        for rel, text in (("opentyrian/opentyrian.bin", "xxxxx"), ("opentyrian/cover.png", "p"),
                          ("Half-Life/hl.sh", "x"), ("Half-Life/cover.png", "p"),
                          ("Quake/quake.pak", "xxx"), ("autoinstall/x.zip", "z"),
                          ("PortMaster/control.txt", "c"),
                          ("OpenTyrian.sh", "s"), ("PortMaster.sh", "s")):
            with open(os.path.join(ports, *rel.split("/")), "w") as f:
                f.write(text)
        with open(os.path.join(ports, "gamelist.xml"), "wb") as f:
            f.write(b'<?xml version="1.0"?>\n<gameList>\n'
                    b'  <game><path>./OpenTyrian.sh</path><name>Tyrian</name>'
                    b'<image>./opentyrian/cover.png</image></game>\n'
                    b'  <game><path>/storage/roms/ports/Half-Life.sh</path><name>Half-Life</name>'
                    b'<image>./Half-Life/cover.png</image></game>\n'
                    b'  <game><path>/storage/roms/ports/PortMaster.sh</path><name>PortMaster</name></game>\n'
                    b'</gameList>\n')
        pgames, psummary = _scan_system(root, "ports")
        pby = {g["id"]: g for g in pgames}
        check("ports is indexed, one record per FOLDER",
              sorted(pby) == ["ports/Half-Life", "ports/Quake", "ports/opentyrian"], sorted(pby))
        check("a port weighs its folder PLUS its launcher",
              pby["ports/opentyrian"]["bytes"] == 7, pby.get("ports/opentyrian", {}).get("bytes"))
        check("a port's name and art come from the row that points into its folder",
              pby["ports/opentyrian"]["name"] == "Tyrian"
              and pby["ports/opentyrian"]["has_image"] is True)
        check("a device-absolute row still finds its folder through <image>",
              pby["ports/Half-Life"]["name"] == "Half-Life"
              and pby["ports/Half-Life"]["launch_path"] == "")
        check("a harvested port with no row is still a game, named by its folder",
              pby["ports/Quake"]["name"] == "Quake" and pby["ports/Quake"]["bytes"] == 3)
        check("PortMaster, autoinstall, an empty folder and a bare .sh are not games",
              not {"ports/PortMaster", "ports/autoinstall", "ports/Empty",
                   "ports/PortMaster.sh", "ports/OpenTyrian.sh"} & set(pby))
        check("ports summary counts the folder games", psummary["count"] == 3)
        check("SKIP_TOP still hides ports from Health's system list",
              "ports" not in _list_systems(root) and "ports" in _index_systems(root))
        cmd_port = launch_command(
            b'<systemList><system><path>%s/ports</path><name>ports</name>'
            b'<command>bash %%ROM%%</command></system></systemList>' % root.encode("utf-8"),
            root, pby["ports/opentyrian"])
        check("launching a port runs its launcher .sh, never the folder",
              cmd_port is not None and cmd_port.rstrip("'").endswith("OpenTyrian.sh"), cmd_port)
        check("a port with no launcher has no launch command",
              launch_command(b'<systemList><system><path>%s/ports</path>'
                             b'<command>bash %%ROM%%</command></system></systemList>'
                             % root.encode("utf-8"), root, pby["ports/Quake"]) is None)

        # -- empty systems (owner: "atari800 and easyrpg, which have no games") -------
        # an empty system (gamelist.xml present, no games at all) is dropped from the
        # index entirely and never appears, in an isolated root so it cannot disturb the
        # incremental-scan assertions above.
        eroot = os.path.join(tmp, "eroms")
        sysd = os.path.join(eroot, "sysd")
        os.makedirs(sysd)
        with open(os.path.join(sysd, "gamelist.xml"), "w", encoding="utf-8") as f:
            f.write("<gameList></gameList>")
        data_empty = scan(eroot)
        check("empty system dropped from index[systems]", "sysd" not in data_empty["systems"],
              sorted(data_empty["systems"]))
        check("empty system contributes no games",
              not any(g["system"] == "sysd" for g in data_empty["games"]))
        check("empty system still walked by _index_systems (so it can be re-checked later)",
              "sysd" in _index_systems(eroot))

        # a system that HAD games and loses all of them (deleted on the console) is
        # dropped from a cached index on the next incremental rescan, same as a brand-new
        # empty system - never left behind at its stale count.
        edir = os.path.join(tmp, "eapp")
        os.makedirs(edir)
        with open(os.path.join(sysd, "gamelist.xml"), "w", encoding="utf-8") as f:
            f.write("<gameList><game><path>./g.rom</path><name>G</name></game></gameList>")
        with open(os.path.join(sysd, "g.rom"), "wb") as f:
            f.write(b"g")
        first = load_index(edir, eroot)
        check("system with one game is kept", first["systems"].get("sysd", {}).get("count") == 1)
        os.remove(os.path.join(sysd, "g.rom"))
        with open(os.path.join(sysd, "gamelist.xml"), "w", encoding="utf-8") as f:
            f.write("<gameList></gameList>")
        os.utime(os.path.join(sysd, "gamelist.xml"),
                 (time.time() + 5, time.time() + 5))
        second = load_index(edir, eroot)
        check("system emptied on disk drops out of the index on rescan", "sysd" not in second["systems"],
              sorted(second["systems"]))
        check("its mtime is still tracked so it is not re-walked (side-channel cache)",
              second.get("empty", {}).get("sysd", {}).get("mtime") == _gamelist_mtime(eroot, "sysd"))

        # the whole point: a warm reopen with an untouched empty system must short-circuit
        # exactly like a normal system - no rescan, same cached object, back in <1s.
        calls = []
        third = load_index(edir, eroot, lambda s, i, n: calls.append(s))
        check("warm reopen with an empty system present does not rescan it", calls == [], calls)
        check("warm reopen returns the exact same cached generated stamp",
              third["generated"] == second["generated"])

        # -- descriptions live in descs.json, never in the index (v7) -----------------
        # own root + app dir so none of the incremental assertions above can be disturbed.
        droot = os.path.join(tmp, "droms")
        dsys = os.path.join(droot, "dsys")
        dapp = os.path.join(tmp, "dapp")
        os.makedirs(dsys)
        os.makedirs(dapp)
        for fn in ("A.rom", "B.rom"):
            with open(os.path.join(dsys, fn), "wb") as f:
                f.write(b"x")

        def write_dsys(text, bump=0):
            """Rewrite dsys's gamelist: game A carries `text`, game B never has a description."""
            gl = os.path.join(dsys, "gamelist.xml")
            with open(gl, "w", encoding="utf-8") as fh:
                fh.write("<gameList><game><path>./A.rom</path><name>A</name><desc>%s</desc></game>"
                         "<game><path>./B.rom</path><name>B</name></game></gameList>" % text)
            if bump:
                os.utime(gl, (time.time() + bump, time.time() + bump))

        def dside():
            """dsys's own descriptions file - one per system since v8."""
            return _descs_path(dapp, "dsys")

        def dbid(stem):
            return {"id": "dsys/%s.rom" % stem, "system": "dsys"}

        write_dsys("First text")
        didx = load_index(dapp, droot)
        dby = {g["id"]: g for g in didx["games"]}
        check("no index game carries a desc field", all("desc" not in g for g in didx["games"]))
        check("the index text no longer holds the description",
              "First text" not in json.dumps(didx))
        check("the skeleton on disk carries no game record at all",
              "games" not in (_read_skeleton(dapp) or {"games": 1}))
        check("game_desc reads the description from its system's descs file",
              game_desc(dapp, dby["dsys/A.rom"]) == "First text",
              game_desc(dapp, dby["dsys/A.rom"]))
        check("a game with no description reads as empty",
              game_desc(dapp, dby["dsys/B.rom"]) == "")
        check("an unknown game reads as empty, never another game's text",
              game_desc(dapp, {"id": "nope/x.rom", "system": "dsys"}) == ""
              and game_desc(dapp, {}) == "")
        with open(dside(), "r", encoding="utf-8") as f:
            check("the descriptions file carries INDEX_VERSION", json.load(f)["version"] == INDEX_VERSION)

        # a game played (playcount bumped, descriptions untouched) must NOT rewrite the side file
        side_mtime = os.path.getmtime(dside())
        time.sleep(1.1)
        write_dsys("First text", bump=5)
        load_index(dapp, droot)
        check("a rescan that changed no description leaves the descriptions file untouched",
              os.path.getmtime(dside()) == side_mtime)

        # EmulationStation rewrites a whole gamelist when it stops: a different row ORDER with the
        # same descriptions must not read as a change either.
        gl_d = os.path.join(dsys, "gamelist.xml")
        with open(gl_d, "w", encoding="utf-8") as f:
            f.write("<gameList><game><path>./B.rom</path><name>B</name></game>"
                    "<game><path>./A.rom</path><name>A</name><desc>First text</desc></game>"
                    "</gameList>")
        os.utime(gl_d, (time.time() + 7, time.time() + 7))
        load_index(dapp, droot)
        check("a reordered gamelist with the same descriptions leaves the descriptions file untouched",
              os.path.getmtime(dside()) == side_mtime)

        # a rescrape reaches the side file, and the superseded text never survives it
        write_dsys("Second text", bump=10)
        didx = load_index(dapp, droot)
        check("a changed description reaches the descriptions file and drops the in-process memo",
              game_desc(dapp, dbid("A")) == "Second text", game_desc(dapp, dbid("A")))
        write_dsys("", bump=15)
        load_index(dapp, droot)
        check("a description removed on the console leaves no stale text behind",
              game_desc(dapp, dbid("A")) == "")

        # a deleted side file forces a full rescan - never a half-empty rewrite
        os.remove(dside())
        write_dsys("Third text", bump=20)
        dcalls = []
        load_index(dapp, droot, lambda s, i, n: dcalls.append(s))
        check("a missing descriptions file forces a rescan of THAT system that rebuilds it",
              dcalls == ["dsys"] and os.path.isfile(dside())
              and game_desc(dapp, dbid("A")) == "Third text", dcalls)

        # a side file from another INDEX_VERSION degrades to no description, never a wrong one
        _atomic_write_json(dside(), {"version": INDEX_VERSION - 1,
                                     "descs": {"dsys/A.rom": "Wrong text"}})
        _DESCS.pop((dapp, "dsys"), None)  # written behind load_index's back: drop its memo by hand
        check("a side file from another version reads as no description",
              game_desc(dapp, dbid("A")) == "")

        # ---- the record slices (v8): one file per (system, genre) -------------------
        # The whole safety argument for this layout is that a slice read can never differ from
        # the full read, and that ANY doubt about a slice ends in a rescan rather than a shorter
        # list. Both are checked here on a fixture with three systems and overlapping genres.
        slroot = os.path.join(tmp, "slice-roms")
        slapp = os.path.join(tmp, "slice-app")
        os.makedirs(slapp)
        slgames = {"one": [("A", "Platformer"), ("B", "Puzzle"), ("C", "Platformer")],
                   "two": [("D", "Puzzle"), ("E", "")],
                   "three": [("F", "Platformer")]}

        def write_slsys(system, bump=0):
            d = os.path.join(slroot, system)
            if not os.path.isdir(d):
                os.makedirs(d)
            rows_ = []
            for stem, genre in slgames[system]:
                rom = os.path.join(d, stem + ".rom")
                with open(rom, "wb") as fh:
                    # over MIN_SYSTEM_BYTES: a 1-byte rom would be a system the console row
                    # hides, and the summary checks below would then be testing that filter
                    # instead of the sum.
                    fh.write(b"x" * 4096)
                # PINNED: a game record carries the rom's mtime, so rewriting the same rom a
                # second later changed the slice's bytes and the "rewrites NO slice file" check
                # below failed whenever the two writes fell either side of a second boundary.
                os.utime(rom, (1000000, 1000000))
                rows_.append("<game><path>./%s.rom</path><name>%s</name><genre>%s</genre></game>"
                             % (stem, stem, genre))
            gl = os.path.join(d, "gamelist.xml")
            with open(gl, "w", encoding="utf-8") as fh:
                fh.write("<gameList>%s</gameList>" % "".join(rows_))
            if bump:
                os.utime(gl, (time.time() + bump, time.time() + bump))

        for sname in slgames:
            write_slsys(sname)
        slfull = load_index(slapp, slroot)
        check("the slices carry every game the scan found",
              len(slfull["games"]) == 6, len(slfull["games"]))
        check("index.json holds no game record any more",
              "games" not in (_read_skeleton(slapp) or {"games": 1}))

        def slice_files():
            """{path: mtime} of every slice file under the app dir."""
            out = {}
            base = os.path.join(slapp, SLICES_DIR)
            for sname in os.listdir(base):
                for fn in _slice_names(os.path.join(base, sname)):
                    fp = os.path.join(base, sname, fn)
                    out[fp] = os.path.getmtime(fp)
            return out

        # 1 - a slice read is EXACTLY the full read's answer: same games, same fields, same order
        for sname in sorted(slgames):
            check("the slice read of %s is the full read's own list" % sname,
                  load_system(slapp, slroot, sname)
                  == [g for g in slfull["games"] if g["system"] == sname])
        for gname in ("Platformer", "Puzzle", "", "Nothing has this genre"):
            check("the slice read of genre %r is the full read's own list" % gname,
                  load_genre(slapp, slroot, gname)
                  == [g for g in slfull["games"] if g.get("genre") == gname])

        # 2 - only the CHANGED system's slices are rewritten. This is the 18 MB write: every
        # launch after a game moved one console's gamelist rewrote the whole index and the whole
        # descriptions file, and that is what made the first launch after playing 7.3 s.
        before = slice_files()
        for fp in before:
            os.utime(fp, (1000000, 1000000))
        before = slice_files()
        for fp in before:
            os.utime(fp, (1000000, 1000000))
        before = slice_files()
        write_slsys("two", bump=30)          # same games, gamelist.xml mtime moved
        refresh_index(slapp, slroot)
        after = slice_files()
        check("a gamelist whose games did not change rewrites NO slice file at all",
              after == before, sorted(fp for fp in after if before.get(fp) != after[fp]))

        # ...and when a game DID change, only that console's file moves. This is the 18 MB write:
        # every launch after a game rewrote the whole index and the whole descriptions file, and
        # that is what made the first launch after playing 7.3 s against 4.4 s.
        slgames["two"] = [("D", "Puzzle"), ("E", "Racing")]
        write_slsys("two", bump=35)
        refresh_index(slapp, slroot)
        after = slice_files()
        moved = sorted(fp for fp in after if before.get(fp) != after[fp])
        check("a changed game rewrites that console's slices and nobody else's",
              moved and all(os.sep + "two" + os.sep in fp for fp in moved), moved)
        check("the other consoles' slices were not touched at all",
              all(before[fp] == after[fp] for fp in before
                  if os.sep + "two" + os.sep not in fp))
        slgames["two"] = [("D", "Puzzle"), ("E", "")]
        write_slsys("two", bump=38)
        slfull = load_index(slapp, slroot)

        # 3 - a STALE slice (right file, wrong contents) is caught by the count in the skeleton
        slskel = _read_skeleton(slapp)
        slpath = os.path.join(_slice_dir(slapp, "one"), genre_file("Platformer"))
        _atomic_write_json(slpath, {"version": INDEX_VERSION, "system": "one",
                                    "genre": "Platformer", "games": []})
        check("a slice holding the wrong number of games reads as unusable",
              load_system(slapp, slroot, "one") is None
              and load_genre(slapp, slroot, "Platformer") is None)
        check("...and the full read rescans that system and rebuilds it",
              load_index(slapp, slroot)["games"] and load_system(slapp, slroot, "one")
              == [g for g in slfull["games"] if g["system"] == "one"])

        # 4 - a MISSING slice, and a CORRUPT one, both end in the full read rebuilding it
        os.remove(slpath)
        check("a missing slice reads as unusable, never as a shorter list",
              load_system(slapp, slroot, "one") is None)
        check("...and the full read puts it back",
              len(load_index(slapp, slroot)["games"]) == 6 and os.path.isfile(slpath))
        with open(slpath, "w", encoding="utf-8") as f:
            f.write("{not json at all")
        check("a corrupt slice reads as unusable rather than raising",
              load_system(slapp, slroot, "one") is None)
        check("...and the full read puts that one back too",
              len(load_index(slapp, slroot)["games"]) == 6)

        # 5 - the ways a slice read must refuse without even opening a file
        _atomic_write_json(os.path.join(slapp, "index.json"),
                           dict(slskel, version=INDEX_VERSION + 1))
        check("a skeleton from another version makes every slice read refuse",
              load_system(slapp, slroot, "one") is None
              and load_genre(slapp, slroot, "Platformer") is None)
        _atomic_write_json(os.path.join(slapp, "index.json"), dict(slskel, root=slroot + "-moved"))
        check("a skeleton written against another rom root makes every slice read refuse",
              load_system(slapp, slroot, "one") is None
              and load_genre(slapp, slroot, "Platformer") is None)
        load_index(slapp, slroot)
        check("an unknown console reads as unusable, never as an empty list",
              load_system(slapp, slroot, "nosuch") is None)
        slgames["four"] = [("G", "Puzzle")]
        write_slsys("four", bump=40)
        check("a console that appeared since the skeleton makes a GENRE read refuse",
              load_genre(slapp, slroot, "Puzzle") is None)
        check("...and the full read picks it up",
              len(load_index(slapp, slroot)["games"]) == 7)
        check("a genre read is whole again once every console is accounted for",
              load_genre(slapp, slroot, "Puzzle")
              == [g for g in load_index(slapp, slroot)["games"] if g.get("genre") == "Puzzle"])

        # 6 - the summary's numbers are the SUM of what the scan counted per system
        slsum = build_summary(_read_skeleton(slapp), {}, "x")
        slall = load_index(slapp, slroot)["games"]
        check("the summed genre counts equal the counted ones",
              slsum["genres"] == system_aggregates(slall)["genres"], slsum["genres"])
        check("the summed total equals the number of records", slsum["games"] == len(slall))

        # ---- v9: the writer carries its OWN change into the cache, and the flag index --------
        # Two things this section proves, both measured on the device 2026-09-15: the launch right
        # after a game cost 5,751 ms against 3,988 ms for a plain one, and the whole 1,680 ms
        # difference was `refresh_index` rescanning the console Row Stack had itself just written
        # to. And Favorites / Last played - the FIRST card of the Collections row - opened the full
        # read, 1,350 slice files for a few dozen flagged games.
        wroot = os.path.join(tmp, "wt-roms")
        wapp = os.path.join(tmp, "wt-app")
        os.makedirs(wapp)
        # (stem, genre, favourite, playcount, lastplayed) - the FIVE things a gamelist row
        # carries that Row Stack's own applier can move, so a cache it updated can be compared
        # field for field against a full rescan of the same file
        wgames = {"snes": [("SF2", "Fighting", True, 3, "20260101T000000"),
                           ("SMW", "Platformer", False, 0, ""),
                           ("Zelda", "Adventure", False, 0, "")],
                  "psx": [("T", "Fighting", False, 1, "20260102T000000"),
                          ("R", "Racing", False, 0, "")],
                  "gb": [("Z", "Puzzle", False, 0, "")]}

        def write_wsys(system, bump=0):
            """That system's gamelist.xml, with a <favorite> and a <playcount> on every row -
            the three tags Row Stack itself writes. Rom mtimes pinned for the same reason
            `write_slsys` pins them: a record carries one.

            -> the gamelist's mtime as it was BEFORE this write, which is exactly what the real
            applier stats and hands to `update_records`."""
            d = os.path.join(wroot, system)
            before = _gamelist_mtime(wroot, system)
            if not os.path.isdir(d):
                os.makedirs(d)
            rows_ = []
            for stem, genre, fav, play, last in wgames[system]:
                rom = os.path.join(d, stem + ".rom")
                with open(rom, "wb") as fh:
                    fh.write(b"x")
                os.utime(rom, (1000000, 1000000))
                rows_.append("<game><path>./%s.rom</path><name>%s</name><genre>%s</genre>"
                             "<favorite>%s</favorite><playcount>%d</playcount>%s</game>"
                             % (stem, stem, genre, "true" if fav else "false", play,
                                "<lastplayed>%s</lastplayed>" % last if last else ""))
            gl = os.path.join(d, "gamelist.xml")
            with open(gl, "w", encoding="utf-8") as fh:
                fh.write("<gameList>%s</gameList>" % "".join(rows_))
            if bump:
                os.utime(gl, (time.time() + bump, time.time() + bump))
            return before

        def nothing_to_rescan():
            """The systems the next launch would scan. THE measurement this whole section is
            about: an empty list is a launch that costs what a plain launch costs."""
            seen = []
            refresh_index(wapp, wroot, lambda name, i, n: seen.append(name))
            return seen

        for sname in wgames:
            write_wsys(sname)
        wfull = load_index(wapp, wroot)
        check("the write-through fixture is the library it says it is", len(wfull["games"]) == 6)

        def flag_ids(field, extra=()):
            got = load_flagged(wapp, wroot, field, extra)
            return None if got is None else sorted(g["id"] for g in got)

        def true_ids(keep):
            return sorted(g["id"] for g in load_index(wapp, wroot)["games"] if keep(g))

        # 7 - the flag index: the same list the full read gives, from a handful of files
        check("Favorites read through the flag index is the full read's own list",
              flag_ids("fav") == true_ids(lambda g: g.get("favorite") in (True, "true")),
              flag_ids("fav"))
        check("Last played read through the flag index is the full read's own list",
              flag_ids("play") == true_ids(lambda g: (g.get("playcount") or 0) > 0),
              flag_ids("play"))
        opened = []
        real_read_slice = _read_slice

        def counting_read_slice(app_dir_, system_, genre_, count_):
            opened.append((system_, genre_))
            return real_read_slice(app_dir_, system_, genre_, count_)

        globals()["_read_slice"] = counting_read_slice
        try:
            load_flagged(wapp, wroot, "fav")
        finally:
            globals()["_read_slice"] = real_read_slice
        check("Favorites opens ONLY the slice files its own games live in",
              opened == [("snes", "Fighting")], opened)

        # 8 - the flag index is IGNORED the moment the skeleton disagrees with it
        good_skeleton = _read_skeleton(wapp)
        tampered = _read_skeleton(wapp)
        tampered["systems"]["snes"]["favorites"] = 5   # the count no longer matches the list
        _atomic_write_json(os.path.join(wapp, "index.json"), tampered)
        check("a flag list that does not match the count beside it reads as unusable",
              load_flagged(wapp, wroot, "fav") is None)
        tampered = _read_skeleton(wapp)
        tampered["systems"]["snes"].pop("fav", None)   # a v8 summary: the counts, and no lists
        _atomic_write_json(os.path.join(wapp, "index.json"), tampered)
        check("a summary carrying the count and no list reads as unusable, never as 'none'",
              load_flagged(wapp, wroot, "fav") is None)
        _atomic_write_json(os.path.join(wapp, "index.json"), good_skeleton)
        wgames["md"] = [("Sonic", "Platformer", True, 2, "20260103T000000")]
        write_wsys("md")
        check("a console that appeared since the skeleton makes the flag read refuse",
              load_flagged(wapp, wroot, "fav") is None)
        load_index(wapp, wroot)
        check("...and once the full read has rebuilt the cache, its favourite is in the list",
              flag_ids("fav") == true_ids(lambda g: g.get("favorite") in (True, "true")))

        # 9 - the writer's own change: the launch after a game rescans NOTHING
        wgames["snes"][1] = ("SMW", "Platformer", True, 1, "20260915T101500")
        pre = write_wsys("snes", bump=90)            # Row Stack's applier wrote this gamelist
        check("the writer's own change lands in the cache",
              update_records(wapp, wroot, "snes",
                             {"snes/SMW.rom": {"favorite": True, "playcount": 1,
                                               "lastplayed": "20260915T101500"}}, pre) is True)
        check("a play written through the cache updater leaves the next launch NOTHING to rescan",
              nothing_to_rescan() == [])
        check("...and the record the console page reads is the one it wrote",
              [g for g in load_system(wapp, wroot, "snes")
               if g["id"] == "snes/SMW.rom"][0].get("favorite") is True)
        check("...and the landing screen's own numbers moved with it",
              (_read_skeleton(wapp)["systems"]["snes"]["favorites"],
               _read_skeleton(wapp)["systems"]["snes"]["played"]) == (2, 2))
        check("...and Last played lists it without any rescan at all",
              "snes/SMW.rom" in (flag_ids("play") or []))
        check("the cache the writer left is what a full rescan of the same card would build",
              sorted(load_index(wapp, wroot)["games"], key=lambda g: g["id"])
              == sorted(scan(wroot)["games"], key=lambda g: g["id"]))

        # 10 - a game whose genre changed MOVES between slice files
        gone_file = os.path.join(_slice_dir(wapp, "psx"), genre_file("Racing"))
        new_file = os.path.join(_slice_dir(wapp, "psx"), genre_file("Shooter"))
        wgames["psx"][1] = ("R", "Shooter", False, 0, "")
        pre = write_wsys("psx", bump=95)
        update_records(wapp, wroot, "psx", {"psx/R.rom": {"genre": "Shooter"}}, pre)
        check("a game whose genre changed moves between slice files",
              os.path.isfile(new_file) and not os.path.isfile(gone_file))
        check("...and both genre cards agree with it",
              [g["id"] for g in (load_genre(wapp, wroot, "Shooter") or [])] == ["psx/R.rom"]
              and load_genre(wapp, wroot, "Racing") == [])
        check("...with nothing left for the next launch to rescan", nothing_to_rescan() == [])

        # 11 - ANY doubt marks that console for a rescan; a wrong cache is never left behind
        check("an id the cache does not carry refuses the update",
              update_records(wapp, wroot, "gb", {"gb/NOSUCH.rom": {"favorite": True}},
                             _gamelist_mtime(wroot, "gb")) is False)
        check("...and the console it doubted, alone, is what the next launch rescans",
              nothing_to_rescan() == ["gb"])
        check("an update against a console the skeleton does not carry refuses",
              update_records(wapp, wroot, "nosuch", {"nosuch/X.rom": {"favorite": True}},
                             None) is False)

        # 12 - a write that cannot happen leaves a USABLE app: no exception, and the library still
        # reads whole - the rescan the failed update left owing is what repairs it
        wgames["snes"][0] = ("SF2", "Fighting", True, 9, "20260101T000000")
        pre = write_wsys("snes", bump=120)
        real_atomic = _atomic_write_json

        def full_card(path, data):
            raise OSError(28, "No space left on device")

        globals()["_atomic_write_json"] = full_card
        try:
            wrote = update_records(wapp, wroot, "snes", {"snes/SF2.rom": {"playcount": 9}}, pre)
        finally:
            globals()["_atomic_write_json"] = real_atomic
        check("a cache update that cannot be written refuses instead of raising", wrote is False)
        check("...and the library still reads whole, repaired by the rescan it left owing",
              sorted(load_index(wapp, wroot)["games"], key=lambda g: g["id"])
              == sorted(scan(wroot)["games"], key=lambda g: g["id"]))
        check("...and the flag index came back with it",
              flag_ids("play") == true_ids(lambda g: (g.get("playcount") or 0) > 0))

        # 13 - a STAGED star is on a game no gamelist calls a favourite, so it is in no flag list:
        # its console is read whole and the record comes back for the overlay to mark
        check("a staged star's record still reaches Favorites",
              "gb/Z.rom" in (flag_ids("fav", ("gb/Z.rom",)) or []))
        check("...and a staged id naming a console that is not on the card is simply skipped",
              flag_ids("fav", ("nosuch/X.rom",)) == flag_ids("fav"))

        # 13b - review2 LOW 3: the STAGED branch used to silently DROP a flag entry it could
        # not read, while the branch below it returns None for the same thing. A dropped entry
        # is a Favorites list one game short - the single thing this function promises never to
        # return. The tamper goes on the console the staged id names, and its count is moved with
        # it, so the read really reaches the staged branch instead of refusing earlier.
        fav_skeleton = _read_skeleton(wapp)
        for bad_entry in ("Fighting", ["Fighting"], ["Fighting", "gb/Z.rom", "extra"],
                          ["Fighting", "gb/NOSUCH.rom"]):
            broken = _read_skeleton(wapp)
            broken["systems"]["gb"]["fav"] = [bad_entry]
            broken["systems"]["gb"]["favorites"] = 1   # so the length check cannot refuse first
            _atomic_write_json(os.path.join(wapp, "index.json"), broken)
            check("a flag entry the STAGED read cannot use sends it to the full read, never to a "
                  "short Favorites (%r)" % (bad_entry,),
                  load_flagged(wapp, wroot, "fav", ("gb/Z.rom",)) is None)
            check("...and the non-staged read refuses the same entry (%r)" % (bad_entry,),
                  load_flagged(wapp, wroot, "fav") is None)
        _atomic_write_json(os.path.join(wapp, "index.json"), fav_skeleton)
        check("...and the good skeleton still reads through the flag index with a staged id",
              "gb/Z.rom" in (flag_ids("fav", ("gb/Z.rom",)) or []))

        # ---- summary.json: the landing screen's numbers, and the proof they are the SAME
        # numbers (2026-09-15). This file is only safe if a stale one can never be believed, so
        # every way it can go stale is checked here instead of being found on the owner's screen.
        import es_collections as coll_mod
        import rows as rows_mod

        sapp = os.path.join(tmp, "summary-app")
        sroot = os.path.join(tmp, "summary-roms")
        scoll = os.path.join(tmp, "summary-collections")
        os.makedirs(sapp)
        os.makedirs(scoll)
        for sname in ("snes", "psx", "gb"):
            os.makedirs(os.path.join(sroot, sname))
            with open(os.path.join(sroot, sname, "gamelist.xml"), "w", encoding="utf-8",
                      newline="\n") as f:
                f.write("<gameList/>\n")
        # several systems, several genres, two favourites (both spellings), two played games,
        # and one game with no genre at all
        sindex = {
            "systems": {"snes": {"count": 2, "bytes": 500000},
                        "psx": {"count": 1, "bytes": 9000000},
                        "gb": {"count": 1, "bytes": 40000}},
            "games": [
                {"id": "snes/SF2.zip", "system": "snes", "genre": "Fighting",
                 "favorite": "true", "playcount": 3},
                {"id": "snes/SMW.zip", "system": "snes", "genre": "Platformer", "playcount": 0},
                {"id": "psx/T.chd", "system": "psx", "genre": "Fighting", "favorite": True,
                 "playcount": 1},
                {"id": "gb/Z.gb", "system": "gb", "genre": "", "favorite": "", "playcount": 0},
            ],
        }
        # a collection whose SECOND line names a game that has been deleted since: counting the
        # file's lines would put 2 on the card, and the list behind it can only fill 1
        smembers = {"Party": [coll_mod.game_path(sroot, "snes/SF2.zip"),
                              coll_mod.game_path(sroot, "snes/GONE.zip")],
                    "Empty": []}
        scfg = os.path.join(scoll, "custom-Party.cfg")
        with open(scfg, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(smembers["Party"]) + "\n")
        spending = os.path.join(sapp, coll_mod.PENDING)

        def sskel():
            """The SKELETON `refresh_index` writes for `sindex`: per-system summaries carrying
            the aggregates `system_aggregates` counts at scan time, and not one game record.
            Building it from the same records the reference rows are built from is what makes
            the checks below a proof rather than two copies of the same arithmetic."""
            out = {"version": INDEX_VERSION, "root": sroot, "generated": 1, "empty": {},
                   "systems": {}}
            for sname_, ssum_ in sindex["systems"].items():
                rows_ = [g for g in sindex["games"] if g["system"] == sname_]
                out["systems"][sname_] = dict(ssum_, **system_aggregates(rows_))
            return out

        _atomic_write_json(os.path.join(sapp, "index.json"), sskel())

        def scounts():
            """`ui_rows.collection_counts`'s rule, on this fixture."""
            have = set(coll_mod.game_path(sroot, g["id"]) for g in sindex["games"])
            return dict((n, sum(1 for p in paths if p in have))
                        for n, paths in smembers.items())

        def sstamp():
            return summary_stamp(sapp, sroot, summary_watch(sapp, scoll, coll_mod.PENDING))

        def srebuild():
            write_summary(sapp, build_summary(sskel(), scounts(), sstamp()))

        built = build_summary(sskel(), scounts(), sstamp())
        write_summary(sapp, built)
        check("a summary is written beside the index and reads back unchanged",
              load_summary(sapp, sstamp()) == built)

        # THE check this whole file stands on: every number the landing screen draws, taken from
        # the summary, equals the number the full-index path produces. Anything else is a card
        # telling the owner something untrue, which is worse than the slow launch it removes.
        snames = sorted(smembers)
        got = load_summary(sapp, sstamp())
        check("the genre cards are identical",
              rows_mod.genre_rows(None, got["genres"]) == rows_mod.genre_rows(sindex))
        check("the console cards are identical",
              rows_mod.console_rows(None, got["systems"]) == rows_mod.console_rows(sindex))
        check("the collection cards are identical, deleted game and all",
              rows_mod.collection_rows(None, snames, {}, got["collections"],
                                       (got["favorites"], got["played"], got["games"]))
              == rows_mod.collection_rows(sindex, snames, {}, scounts()))
        check("a collection counts the games that are there, never its file's lines",
              got["collections"] == {"Party": 1, "Empty": 0}, got["collections"])
        check("favourites, played and the total are counted the way collection_rows counts them",
              (got["favorites"], got["played"], got["games"]) == (2, 2, 4),
              (got["favorites"], got["played"], got["games"]))
        hidden = dict(sskel())
        hidden["systems"]["easyrpg"] = {"count": 2, "bytes": 484, "genres": {"RPG": 2},
                                         "favorites": 1, "played": 1}
        hidden_sum = build_summary(hidden, scounts(), sstamp())
        check("a system the console row hides is not in All games, genres, favourites or played",
              hidden_sum["games"] == 4 and hidden_sum["favorites"] == 2
              and hidden_sum["played"] == 2 and hidden_sum["genres"].get("RPG", 0) == 0
              and hidden_sum["systems"]["easyrpg"]["count"] == 2,
              (hidden_sum["games"], hidden_sum["genres"]))
        check("a game with no genre never lands under a genre card",
              got["genres"] == {"Fighting": 2, "Platformer": 1, "": 1}, got["genres"])

        # every way it can go stale -> None, which means REBUILD, never "draw a zero"
        gl_s = os.path.join(sroot, "snes", "gamelist.xml")
        os.utime(gl_s, (time.time() + 60, time.time() + 60))
        check("a gamelist that moved (a game was played) makes the summary unusable",
              load_summary(sapp, sstamp()) is None)
        srebuild()
        check("...and rebuilding it makes it usable again",
              load_summary(sapp, sstamp()) is not None)

        _atomic_write_json(os.path.join(sapp, "index.json"), dict(sskel(), generated=99))
        check("an index.json rewritten by anything at all makes the summary unusable",
              load_summary(sapp, sstamp()) is None)
        srebuild()

        os.utime(scfg, (time.time() + 120, time.time() + 120))
        check("a collection file that moved makes the summary unusable",
              load_summary(sapp, sstamp()) is None)
        srebuild()

        with open(spending, "w", encoding="utf-8") as f:
            f.write('{"ops": []}')
        check("a staged collection change makes the summary unusable",
              load_summary(sapp, sstamp()) is None)
        os.remove(spending)
        srebuild()

        snew = os.path.join(scoll, "custom-New.cfg")
        with open(snew, "w", encoding="utf-8") as f:
            f.write("")
        check("a collection file that did not exist before makes the summary unusable",
              load_summary(sapp, sstamp()) is None)
        os.remove(snew)
        srebuild()

        spath = os.path.join(sapp, SUMMARY_NAME)
        with open(spath, "w", encoding="utf-8") as f:
            f.write("{not json at all")
        check("a corrupt summary reads as unusable, it does not raise",
              load_summary(sapp, sstamp()) is None)
        srebuild()

        _atomic_write_json(spath, dict(build_summary(sskel(), scounts(), sstamp()),
                                       version=SUMMARY_VERSION + 1))
        check("a summary from another version is rebuilt, never half-read",
              load_summary(sapp, sstamp()) is None)

        _atomic_write_json(spath, dict(build_summary(sskel(), scounts(), sstamp()), played="lots"))
        check("a summary whose shape is wrong is unusable rather than a crash in a frame",
              load_summary(sapp, sstamp()) is None)

        _atomic_write_json(spath, dict(build_summary(sskel(), scounts(), sstamp()),
                                       systems={"snes": {"count": "2"}}))
        check("a summary whose system counts are not numbers is unusable too",
              load_summary(sapp, sstamp()) is None)

        os.remove(spath)
        check("no summary at all reads as unusable", load_summary(sapp, sstamp()) is None)

        # ---- review.md findings 2, 3 and 6: the card is full, or a console will not read back.
        # Row Stack is the console's ONLY front-end, so neither may end in a traceback or in a
        # library shorter than the skeleton that comes with it.
        froot = os.path.join(tmp, "froms")
        fapp = os.path.join(tmp, "fapp")
        os.makedirs(fapp)
        for name, entries in (("nes", ("A.nes", "B.nes", "C.nes")), ("snes", ("D.sfc",))):
            d = os.path.join(froot, name)
            os.makedirs(d)
            xml = []
            for fn in entries:
                with open(os.path.join(d, fn), "wb") as f:
                    f.write(b"x")
                xml.append("<game><path>./%s</path><name>%s</name><genre>Action</genre></game>"
                           % (fn, fn))
            with open(os.path.join(d, "gamelist.xml"), "w", encoding="utf-8", newline="\n") as f:
                f.write("<gameList>%s</gameList>\n" % "".join(xml))

        legacy = os.path.join(fapp, DESCS_NAME)
        with open(legacy, "w", encoding="utf-8") as f:
            f.write("{}")

        real_write = _atomic_write_json
        globals()["_atomic_write_json"] = lambda path, data: (_ for _ in ()).throw(
            IOError(28, "No space left on device", path))
        try:
            fskel = refresh_index(fapp, froot)
            check("a write that fails does not stop the skeleton being built (finding 2)",
                  sum(v["count"] for v in fskel["systems"].values()) == 4, fskel.get("systems"))
            check("and the unwritable skeleton is not left on disk pretending to be a cache",
                  not os.path.isfile(os.path.join(fapp, "index.json")))
            check("no summary carries its scanned descriptions out of a failed write",
                  all("_descs" not in v for v in fskel["systems"].values()))
            check("the legacy descs.json is freed BEFORE the new files are asked for (finding 6)",
                  not os.path.isfile(legacy))
            ffull = load_index(fapp, froot)
            check("and the full read still returns every game on an unwritable card",
                  sorted(g["id"] for g in ffull["games"])
                  == ["nes/A.nes", "nes/B.nes", "nes/C.nes", "snes/D.sfc"],
                  sorted(g["id"] for g in ffull["games"]))
        finally:
            globals()["_atomic_write_json"] = real_write

        # a console whose slices never read back, three attempts running: the last resort must be
        # the TRUE library, never the short one the skeleton still counts (finding 3)
        real_read = read_system_slices
        globals()["read_system_slices"] = (
            lambda app_dir, summary, system: None if system == "nes"
            else real_read(app_dir, summary, system))
        try:
            gfull = load_index(fapp, froot)
            check("an unreadable console yields the FULL true list, never a short one (finding 3)",
                  sorted(g["id"] for g in gfull["games"])
                  == ["nes/A.nes", "nes/B.nes", "nes/C.nes", "snes/D.sfc"],
                  sorted(g["id"] for g in gfull["games"]))
            check("and its skeleton counts still match the records it returned",
                  sum(v["count"] for v in gfull["systems"].values()) == len(gfull["games"]))
        finally:
            globals()["read_system_slices"] = real_read
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [c for c in checks if not c[1]]
    for name, ok, detail in checks:
        if not ok:
            print("FAIL  %s  %s" % (name, detail))
    print("selftest %s  %d/%d" % ("PASS" if not failed else "FAIL", len(checks) - len(failed), len(checks)))
    return not failed


# ---------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--out")
    ap.add_argument("--progress", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return 0 if _selftest() else 1

    if not args.root or not args.out:
        ap.error("--root and --out are required (unless --selftest)")

    def cb(system, i, n):
        print("scanning %s (%d/%d)" % (system, i, n), file=sys.stderr)

    start = time.time()
    out_dir = os.path.dirname(os.path.abspath(args.out)) or "."
    # --out names the skeleton; the records land in `slices/` and the text in `descs/` beside it,
    # through the SAME writer the app uses, so the result is a directory the app can read
    data = refresh_index(out_dir, args.root, cb if args.progress else None)
    if os.path.abspath(args.out) != os.path.join(out_dir, "index.json"):
        _atomic_write_json(args.out, data)
    data = load_index(out_dir, args.root)
    elapsed = time.time() - start

    n_systems = len(data["systems"])
    n_games = len(data["games"])
    n_dups = len(data["duplicates"])
    total_bytes = sum(s["bytes"] for s in data["systems"].values())
    print("systems=%d games=%d dup_groups=%d bytes=%d (%s) elapsed=%.1fs" % (
        n_systems, n_games, n_dups, total_bytes, human_bytes(total_bytes), elapsed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
