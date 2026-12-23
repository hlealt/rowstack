"""health_fix.py - one JSM Health fix round on the console: apply the ticked fixes from a Health
report, append the round to fixes.jsonl, flag an EmulationStation restart.

Three fixes only (owner ruling 2026-09-11): hide a not-a-game row, remove a row whose file is
gone, restore a half-written gamelist. The edits are game-library's core/rowfix.py (deployed beside
this file as tools/RowStack/core/, found by engine_path.py in the repository). Every other
Health finding stays report-only. Python 3.7, stdlib only.
"""
import os
import time

import delete_round  # noqa: F401  (puts the engine's core/ on sys.path through engine_path.py)
from core import deletions
from core import rowfix

# finding kind -> what the fix screen calls it. Only these kinds are ever fixed.
FIX_ACTIONS = {"nongame": "hide", "dead-row": "remove row", "gamelist-halfstate": "restore list"}


def fix_items(report):
    """The fixable findings of a Health report, one per (kind, id) - `dead-row` comes from two
    checks - in report order: [{"kind", "target"}]. `target` is `<system>/<path>` for a row,
    the system folder for a gamelist."""
    items, seen = [], set()
    for check in (report.get("checks") or {}).values():
        for finding in check.get("findings") or []:
            key = (finding.get("kind"), finding.get("id"))
            if key[0] in FIX_ACTIONS and key[1] and key not in seen:
                seen.add(key)
                items.append({"kind": key[0], "target": key[1]})
    return items


def _safe_point(progress, record):
    """W4 - the round's cancel check, called ONLY where stopping is safe. `progress()` raises
    (`ui_health.Cancelled`, which derives from BaseException) when B has been pressed; the raise is
    turned into a flag HERE so the round still finishes its bookkeeping - the record of what it had
    already done is appended and the restart flag is set - instead of unwinding out of run_round.
    A real fault inside the callback is re-raised: it is a bug, not a cancel."""
    if record["cancelled"]:
        return True         # stop means stop: the second loop never starts after the first broke
    if progress is None:
        return False
    try:
        progress()
    except Exception:       # noqa: BLE001 - a fault in the callback is a fault
        raise
    except BaseException:   # noqa: BLE001 - ui_health.Cancelled, and only that
        record["cancelled"] = True
        return True
    return False


def run_round(root, app_dir, items, progress=None):
    """Apply `items` (fix_items entries) to `root`; returns the record it appended. A fix that
    raises is recorded in `errors` and the rest of the round still runs.

    W4 - `progress()` is called at the round's two SAFE points: between two items of the first loop
    (which only sorts rows into groups and restores whole gamelists, one call each) and between two
    (system, kind) groups of the second. It is NEVER called inside `rowfix.hide_rows` /
    `remove_dead_rows`, which rewrite a gamelist in place - a gamelist torn in half is data loss.
    A cancelled round therefore leaves every gamelist it touched fully written, everything it had
    already done recorded in `fixes.jsonl` with `"cancelled": true`, and the untouched findings
    exactly as they were - the next Health run simply finds them again.

    Each rewrite makes a numbered copy of the game list (`gamelist.xml.bak-fix.N`) and rowfix deletes it
    once the rewritten list parses; a copy it could not delete is named in the record's `copies_left`
    (a fix that raised leaves its copy, and its error is in `errors`)."""
    copies_left = []
    record = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "root": root,
              "hidden": [], "removed": [], "restored": [], "unchanged": [], "errors": [],
              "copies_left": copies_left, "cancelled": False}
    rows = {}
    for item in items:
        if _safe_point(progress, record):
            break
        if item["kind"] == "gamelist-halfstate":
            try:
                used = rowfix.restore_gamelist(os.path.join(root, item["target"]), copies_left)
            except Exception as exc:  # noqa: BLE001 - recorded, the round goes on
                record["errors"].append("%s: %s" % (item["target"], exc))
                continue
            if used:
                record["restored"].append({"system": item["target"], "from": used})
            else:
                record["unchanged"].append(item["target"])
        else:
            system, _, rel = item["target"].partition("/")
            rows.setdefault((system, item["kind"]), []).append(rel)
    for (system, kind), rels in sorted(rows.items()):
        if _safe_point(progress, record):
            break
        fix = rowfix.hide_rows if kind == "nongame" else rowfix.remove_dead_rows
        try:
            done = fix(os.path.join(root, system), rels, copies_left)
        except Exception as exc:  # noqa: BLE001
            record["errors"].append("%s %s: %s" % (system, FIX_ACTIONS[kind], exc))
            continue
        changed = {d.lower() for d in done}
        record["hidden" if kind == "nongame" else "removed"].extend(system + "/" + d for d in done)
        record["unchanged"].extend(system + "/" + r for r in rels if r.lower() not in changed)
    deletions.append(app_dir, record, deletions.FIXES_NAME)
    return record


def _selftest():
    import json
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="jsm-fix-selftest-")
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        os.makedirs(os.path.join(root, "psx"))
        os.makedirs(os.path.join(root, "snes"))
        os.makedirs(app_dir)
        with open(os.path.join(root, "psx", "Tool.chd"), "w") as fh:
            fh.write("x")
        with open(os.path.join(root, "psx", "gamelist.xml"), "wb") as fh:
            fh.write(b"<gameList>\n<game><path>./Tool.chd</path><name>Tool ZZZ(notgame)</name></game>\n"
                     b"<game><path>./Gone.chd</path></game>\n</gameList>\n")
        with open(os.path.join(root, "snes", "gamelist.xml.old"), "wb") as fh:
            fh.write(b"<gameList><game><path>./A.sfc</path></game></gameList>")
        with open(os.path.join(root, "psx", "gamelist.xml"), "rb") as fh:
            psx_list = fh.read()        # the untouched list, re-laid for each cancel case below
        report = {"checks": {
            "nongame": {"findings": [{"kind": "nongame", "id": "psx/Tool.chd"}]},
            "visibility": {"findings": [{"kind": "dead-row", "id": "psx/Gone.chd"},
                                        {"kind": "unlisted-file", "id": "psx/X.chd"}]},
            "system-counts": {"findings": [{"kind": "dead-row", "id": "psx/Gone.chd"}]},
            "gamelist-halfstate": {"findings": [{"kind": "gamelist-halfstate", "id": "snes"}]},
            "no-image": {"findings": [{"kind": "no-image", "id": "psx/Tool.chd"}]}}}
        items = fix_items(report)
        assert items == [{"kind": "nongame", "target": "psx/Tool.chd"},
                         {"kind": "dead-row", "target": "psx/Gone.chd"},
                         {"kind": "gamelist-halfstate", "target": "snes"}], items
        rec = run_round(root, app_dir, items)
        assert (rec["hidden"], rec["removed"], rec["restored"], rec["errors"]) == (
            ["psx/Tool.chd"], ["psx/Gone.chd"], [{"system": "snes", "from": "gamelist.xml.old"}], []), rec
        assert os.path.isfile(os.path.join(root, "snes", "gamelist.xml"))
        assert rec["copies_left"] == [], rec
        assert not [f for d in ("psx", "snes") for f in os.listdir(os.path.join(root, d)) if ".bak-fix." in f], \
            "a fix that ended well leaves no .bak-fix copy"
        with open(os.path.join(app_dir, deletions.FIXES_NAME), encoding="utf-8") as fh:
            assert [json.loads(line) for line in fh] == [rec]
        assert not os.path.exists(os.path.join(app_dir, ".restart-es")), \
            "a fix round never writes a restart flag (RowStack.sh never restarts EmulationStation)"
        again = run_round(root, app_dir, items)
        assert again["hidden"] == again["removed"] == again["restored"] == [] and len(again["unchanged"]) == 3, again
        assert again["cancelled"] is False

        # W4: B during a fix round stops it at the next safe point. Checked on a FRESH root, with
        # the cancel raised on the very first safe point (before item one), which is the case that
        # must leave the card exactly as it was.
        class _Cancelled(BaseException):        # what ui_health.Cancelled is, for this test
            pass

        root2, app2 = os.path.join(tmp, "roms2"), os.path.join(tmp, "app2")
        shutil.copytree(os.path.join(tmp, "roms"), root2)
        os.makedirs(app2)
        with open(os.path.join(root2, "psx", "gamelist.xml"), "wb") as fh:
            fh.write(psx_list)
        calls = []

        def cancel_now():
            calls.append(1)
            raise _Cancelled()

        rec = run_round(root2, app2, items, progress=cancel_now)
        assert rec["cancelled"] is True, rec
        assert (rec["hidden"], rec["removed"], rec["restored"]) == ([], [], []), rec
        assert len(calls) == 1, "the second loop never starts once the first has been stopped"
        with open(os.path.join(root2, "psx", "gamelist.xml"), "rb") as fh:
            assert fh.read() == psx_list, "a cancelled round never leaves a half-written gamelist"
        with open(os.path.join(app2, deletions.FIXES_NAME), encoding="utf-8") as fh:
            assert [json.loads(line) for line in fh] == [rec], "it still records what it did"

        # ...and a cancel on the SECOND safe point keeps what the first loop already finished
        root3, app3 = os.path.join(tmp, "roms3"), os.path.join(tmp, "app3")
        shutil.copytree(os.path.join(tmp, "roms"), root3)
        os.makedirs(app3)
        with open(os.path.join(root3, "psx", "gamelist.xml"), "wb") as fh:
            fh.write(psx_list)
        os.remove(os.path.join(root3, "snes", "gamelist.xml"))
        pumps = [0]

        def cancel_at_4():
            pumps[0] += 1
            if pumps[0] >= 4:       # three items, then the first (system, kind) group
                raise _Cancelled()

        rec3 = run_round(root3, app3, items, progress=cancel_at_4)
        assert rec3["cancelled"] is True and rec3["restored"] == [{"system": "snes", "from": "gamelist.xml.old"}], rec3
        assert (rec3["hidden"], rec3["removed"]) == ([], []), "the row groups were never applied"
        assert not os.path.exists(os.path.join(app3, ".restart-es")), \
            "the restore DID change the card, but still no restart flag is ever written"

        # a copy rowfix could not delete comes back in the record, from every one of the three fixes
        # (the engine's discard is wrapped: it deletes each copy, then reports one line per copy, as
        # backup.discard does for a copy that stays)
        from core import backup as backup_core
        real_discard = backup_core.discard
        backup_core.discard = lambda *copies: real_discard(*copies) + ["copy not deleted: %s" % c for c in copies if c]
        try:
            root4, app4 = os.path.join(tmp, "roms4"), os.path.join(tmp, "app4")
            os.makedirs(os.path.join(root4, "psx"))
            os.makedirs(os.path.join(root4, "snes"))
            os.makedirs(app4)
            with open(os.path.join(root4, "psx", "Tool.chd"), "w") as fh:
                fh.write("x")
            with open(os.path.join(root4, "psx", "gamelist.xml"), "wb") as fh:
                fh.write(psx_list)
            with open(os.path.join(root4, "snes", "gamelist.xml.old"), "wb") as fh:
                fh.write(b"<gameList><game><path>./A.sfc</path></game></gameList>")
            with open(os.path.join(root4, "snes", "gamelist.xml"), "wb") as fh:
                fh.write(b"<gameList><game><path>./half")
            rec4 = run_round(root4, app4, items)
        finally:
            backup_core.discard = real_discard
        assert (len(rec4["hidden"]), len(rec4["removed"]), len(rec4["restored"])) == (1, 1, 1), rec4
        assert [line.rpartition("/")[2] for line in rec4["copies_left"]] == [
            "gamelist.xml.bak-fix.1", "gamelist.xml.bak-fix.1", "gamelist.xml.bak-fix.1"], rec4  # hide, remove, restore
        assert all(line.startswith("copy not deleted: " + root4) for line in rec4["copies_left"]), rec4
        with open(os.path.join(app4, deletions.FIXES_NAME), encoding="utf-8") as fh:
            assert json.loads(fh.readline())["copies_left"] == rec4["copies_left"], "the record carries them"

        # a fault in the callback is a bug, not a cancel: it comes straight back out
        try:
            run_round(root3, app3, items, progress=lambda: 1 / 0)
        except ZeroDivisionError:
            pass
        else:
            raise AssertionError("a callback fault must not be swallowed as a cancel")
        print("health_fix selftest OK")
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    _selftest()
