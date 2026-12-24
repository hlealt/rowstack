"""delete_round.py - one JSM delete round on the console: delete the chosen drop-marked
games from /roms, append the round to deletions.jsonl, clear their marks.

The delete itself is game-library's engine (core/deletefs.py), not a second copy: on the
card it is deployed beside this file as tools/RowStack/core/; in the repository engine_path.py finds
the installation's game-library tool. Owner ruling 2026-09-11 lifted the original "no deletes
on the device" rule for this screen only. Python 3.7, stdlib only.
Never touches a game that was not passed in, a keep mark, or an unticked drop mark.
"""
import os
import time

import engine_path
engine_path.add_to_path()  # puts the game-library engine's core/ on sys.path

from core import backup as backup_core  # noqa: E402
from core import deletefs  # noqa: E402
from core import deletions  # noqa: E402
import library  # noqa: E402


def drop_candidates(games, marks):
    """Indexed games marked drop, by system then name."""
    out = [g for g in games if (marks.get(g["id"]) or {}).get("mark") == "drop"]
    return sorted(out, key=lambda g: (g["system"], (g.get("name") or "").casefold()))


def run_round(root, app_dir, marks, game_ids, progress=None):
    """Delete `game_ids` from `root`; returns the record it appended. A folder game is skipped -
    the engine removes files, not folders - and stays marked, like a game whose file is gone.

    `progress()` (the B-cancel, owner ruling 2026-09-14): called BETWEEN two games, never inside
    one; a truthy return stops the round there. The record then says `"cancelled": true` and
    lists the games never reached in `untouched` - their files, rows and marks are as they were.

    The engine makes one numbered copy of each game list it edits (`gamelist.xml.bak-delete.N`) and,
    asked to keep them, leaves them to this round: they are deleted once `verify_root` finds no
    problem (`copies_left` in the record names any that could not be), and kept, one `menu copy kept`
    line each in `problems`, when it finds one. A round whose engine call raised keeps every copy it
    had made (the engine hands their paths back): `error` carries the raise and `problems` one
    `menu copy kept` line for each copy, whatever `verify_root` finds. Only an OSError is caught
    here; any other error goes on, and the engine has already named each copy on stderr."""
    # a ScummVM game is `scummvm/<Folder>/<Folder>.scummvm`: deleting the token left the whole game
    # folder behind while the screen said "deleted" (review M6) - skip it, delete it on the PC
    skipped = [k for k in game_ids if os.path.isdir(os.path.join(root, k))
               or (k.lower().endswith(".scummvm") and k.count("/") >= 2)]
    # a ticked id whose EXACT file is gone is never handed to the engine: its filename fallback
    # would take a same-named copy in another folder, even one marked keep (review M12)
    missing = [k for k in game_ids if k not in skipped and not os.path.isfile(os.path.join(root, k))]
    keys = [k for k in game_ids if k not in skipped and k not in missing]
    plan = deletefs.plan_root("console", root, keys)
    error = ""
    copies = []  # what the engine made and left; the engine fills it when its call raises
    try:
        # with progress, the result is what was ACTUALLY deleted plus `untouched`, the games never reached
        plan = deletefs.apply_root("console", root, keys, True, plan=plan, on_item=progress,
                                   keep_copies=True, copies_made=copies)
        copies = plan["copies"]
    except OSError as exc:  # recorded, not raised: part of the round may already be gone
        error = str(exc)
    untouched = plan.get("untouched") or []
    absent = set(plan["absent"]) | set(missing)
    deleted = [k for k in keys if k not in absent and not os.path.exists(os.path.join(root, k))]
    problems = deletefs.verify_root("console", root, {k.partition("/")[0] for k in keys})
    copies_left = []
    if problems or error:
        problems.extend(backup_core.kept_line(c) for c in copies)
    else:
        copies_left = backup_core.discard(*copies)
    record = {
        "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "root": root,
        "deleted": deleted,
        "absent": sorted(absent),
        "skipped": skipped,
        "games": plan["games"],
        "companions": plan["companions"],
        "media": plan["media"],
        "rows": plan["rows"],
        "bytes": plan["bytes"],
        "error": error,
        "cancelled": bool(untouched),
        "untouched": untouched,
        "problems": problems,
        "copies_left": copies_left,
    }
    deletions.append(app_dir, record)
    library.remove_marks(app_dir, marks, deleted)
    return record


def _selftest():
    import contextlib
    import io
    import json
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="jsm-delete-selftest-")
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        psx = os.path.join(root, "psx")
        os.makedirs(os.path.join(psx, "media", "mix"))
        os.makedirs(os.path.join(root, "scummvm", "Police Quest"))
        os.makedirs(os.path.join(root, "scummvm", "Loom"))
        os.makedirs(os.path.join(psx, "Library"))
        for rel in ("scummvm/Loom/Loom.scummvm", "scummvm/Loom/000.LFL", "psx/Twin.chd"):
            with open(os.path.join(root, rel), "w") as fh:
                fh.write("x")
        os.makedirs(app_dir)
        for rel in ("Gone.chd", "Gone.srm", "Unticked.chd", "Kept.chd", "media/mix/Gone.png"):
            with open(os.path.join(psx, rel), "w") as fh:
                fh.write("x")
        with open(os.path.join(psx, "gamelist.xml"), "wb") as fh:
            fh.write(b'<?xml version="1.0"?>\n<gameList>\n'
                     b'  <game><path>./Gone.chd</path><image>./media/mix/Gone.png</image></game>\n'
                     b'  <game><path>./Unticked.chd</path></game>\n'
                     b'  <game><path>./Kept.chd</path></game>\n</gameList>\n')
        marks = {"marks": {"psx/Gone.chd": {"mark": "drop"}, "psx/Unticked.chd": {"mark": "drop"},
                           "psx/Kept.chd": {"mark": "keep"}, "psx/Missing.chd": {"mark": "drop"},
                           "scummvm/Police Quest": {"mark": "drop"}}}
        games = [{"id": k, "system": k.partition("/")[0], "name": k} for k in marks["marks"]]
        assert [g["id"] for g in drop_candidates(games, marks["marks"])] == [
            "psx/Gone.chd", "psx/Missing.chd", "psx/Unticked.chd", "scummvm/Police Quest"]

        rec = run_round(root, app_dir, marks, ["psx/Gone.chd", "psx/Missing.chd", "scummvm/Police Quest",
                                               "scummvm/Loom/Loom.scummvm", "psx/Library/Twin.chd"])
        assert rec["deleted"] == ["psx/Gone.chd"], rec
        assert rec["absent"] == ["psx/Library/Twin.chd", "psx/Missing.chd"], rec
        assert rec["skipped"] == ["scummvm/Police Quest", "scummvm/Loom/Loom.scummvm"], rec
        assert os.path.isfile(os.path.join(root, "scummvm", "Loom", "Loom.scummvm")), "folder game untouched"
        assert os.path.isfile(os.path.join(psx, "Twin.chd")), "a missing ticked file never takes its same-named copy"
        assert (rec["rows"], len(rec["media"]), len(rec["companions"]), rec["error"], rec["problems"],
                rec["copies_left"]) == (1, 1, 1, "", [], []), rec
        assert sorted(os.listdir(psx)) == ["Kept.chd", "Library", "Twin.chd", "Unticked.chd", "gamelist.xml",
                                           "media"], "a round that ended well leaves no .bak-delete copy"
        with open(os.path.join(app_dir, "marks.json"), encoding="utf-8") as fh:
            left = json.load(fh)["marks"]
        assert sorted(left) == ["psx/Kept.chd", "psx/Missing.chd", "psx/Unticked.chd",
                                "scummvm/Police Quest"], "only the deleted game loses its mark"
        with open(os.path.join(app_dir, deletions.NAME), encoding="utf-8") as fh:
            records, bad = deletions.parse(fh.read())
        assert records == [rec] and bad == []
        assert not os.path.exists(os.path.join(app_dir, ".restart-es")), \
            "a delete round never writes a restart flag (RowStack.sh never restarts EmulationStation)"
        assert rec["cancelled"] is False and rec["untouched"] == []

        # B during the round (owner ruling 2026-09-14): it stops BETWEEN two games - the first is
        # gone, the second keeps its file, its row and its mark, and the record says partial
        calls = []
        rec = run_round(root, app_dir, marks, ["psx/Unticked.chd", "psx/Kept.chd"],
                        progress=lambda: calls.append(1) or len(calls) > 1)
        assert rec["deleted"] == ["psx/Unticked.chd"] and rec["untouched"] == ["psx/Kept.chd"], rec
        assert rec["cancelled"] is True and rec["problems"] == [] and rec["copies_left"] == [], rec
        assert not [f for f in os.listdir(psx) if ".bak-delete." in f], "a cancelled round with no problem deletes its copy"
        assert os.path.isfile(os.path.join(psx, "Kept.chd"))
        with open(os.path.join(psx, "gamelist.xml"), "rb") as fh:
            assert b"./Kept.chd" in fh.read(), "the unreached game keeps its row"
        with open(os.path.join(app_dir, "marks.json"), encoding="utf-8") as fh:
            assert "psx/Kept.chd" in json.load(fh)["marks"], "...and its mark"
        with open(os.path.join(app_dir, deletions.NAME), encoding="utf-8") as fh:
            assert deletions.parse(fh.read())[0][-1]["cancelled"] is True

        # verify_root finds a problem (a dead row the round did not make: Ghost.sfc has no file):
        # the copy stays, holds the list as it was before the round, and the record names it
        snes = os.path.join(root, "snes")
        os.makedirs(snes)
        with open(os.path.join(snes, "Del.sfc"), "w") as fh:
            fh.write("x")
        snes_list = (b'<?xml version="1.0"?>\n<gameList>\n  <game><path>./Del.sfc</path></game>\n'
                     b'  <game><path>./Ghost.sfc</path></game>\n</gameList>\n')
        with open(os.path.join(snes, "gamelist.xml"), "wb") as fh:
            fh.write(snes_list)
        rec = run_round(root, app_dir, marks, ["snes/Del.sfc"])
        kept = os.path.join(snes, "gamelist.xml.bak-delete.1")
        assert rec["deleted"] == ["snes/Del.sfc"] and rec["error"] == "", rec
        assert any("dead row: ./Ghost.sfc" in p for p in rec["problems"]), rec["problems"]
        assert "menu copy kept: %s" % kept in rec["problems"] and rec["copies_left"] == [], rec["problems"]
        with open(kept, "rb") as fh:
            assert fh.read() == snes_list, "the kept copy holds the list as it was before the round"
        with open(os.path.join(app_dir, deletions.NAME), encoding="utf-8") as fh:
            assert deletions.parse(fh.read())[0][-1]["problems"] == rec["problems"], "the record names the copy"

        # a copy that cannot be deleted (a folder takes its place between two games): the round is
        # still a success, and the record carries the line under copies_left
        nes = os.path.join(root, "nes")
        os.makedirs(nes)
        for name in ("A.nes", "B.nes"):
            with open(os.path.join(nes, name), "w") as fh:
                fh.write("x")
        with open(os.path.join(nes, "gamelist.xml"), "wb") as fh:
            fh.write(b'<?xml version="1.0"?>\n<gameList>\n  <game><path>./A.nes</path></game>\n'
                     b'  <game><path>./B.nes</path></game>\n</gameList>\n')
        stuck = os.path.join(nes, "gamelist.xml.bak-delete.1")
        seen = []

        def block_copy():
            seen.append(1)
            if len(seen) == 2:  # before the second game: the first one made the copy
                os.remove(stuck)
                os.mkdir(stuck)
            return False

        rec = run_round(root, app_dir, marks, ["nes/A.nes", "nes/B.nes"], progress=block_copy)
        assert rec["deleted"] == ["nes/A.nes", "nes/B.nes"] and rec["error"] == "" and rec["problems"] == [], rec
        assert len(rec["copies_left"]) == 1 and stuck in rec["copies_left"][0], rec["copies_left"]

        # the engine's call raises after it made the copy (the card is pulled at the write): the copy
        # stays on disk, the record carries the error and names the copy in `problems`, none is deleted
        gba = os.path.join(root, "gba")
        os.makedirs(gba)
        for name in ("C.gba", "D.gba"):
            with open(os.path.join(gba, name), "w") as fh:
                fh.write("x")
        with open(os.path.join(gba, "gamelist.xml"), "wb") as fh:
            fh.write(b'<?xml version="1.0"?>\n<gameList>\n  <game><path>./C.gba</path></game>\n'
                     b'  <game><path>./D.gba</path></game>\n</gameList>\n')
        real_write = deletefs.gamelist_core.write

        def failing_write(path, data):
            raise OSError("card pulled")
        deletefs.gamelist_core.write = failing_write
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                rec = run_round(root, app_dir, marks, ["gba/C.gba"])
        finally:
            deletefs.gamelist_core.write = real_write
        copy = os.path.join(gba, "gamelist.xml.bak-delete.1")
        # shortcut: an engine without ADVICE passes too; once the vault and both consoles have core/backup.py with ADVICE, compare with backup_core.kept_lines([copy])
        advice = getattr(backup_core, "ADVICE", None)
        assert err.getvalue() == backup_core.kept_line(copy) + "\n" + (advice + "\n" if advice else ""), err.getvalue()
        assert rec["error"] == "card pulled" and rec["deleted"] == [], rec
        assert rec["problems"] == ["menu copy kept: %s" % copy] and rec["copies_left"] == [], rec
        assert os.path.isfile(copy), "the copy the record names is not on disk"
        print("delete_round selftest OK")
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    _selftest()
