"""Reads JSM Health reports for the Reports browser (SPEC.md § v2 › Reports).

Lists `reports/health-NNNN.json`, groups a report's findings by kind, resolves game-level kinds to
index games, and diffs a run against the next-older report. Reads only - never writes a report.
Python 3.7, stdlib only.
"""
import json
import os
import shutil
import sys
import tempfile

import labels
import library

# W5 - the Health ENGINE is NOT imported at module level. `app.py` imports `ui_reports`, which
# imports this file, at every launch; a module-level `from health import _REPORT_NAME_RE` pulled
# health + health_checks in with it, to read a name pattern for a screen the owner may never open.
# Measured A/B on this PC (15 interleaved launches each way): that one import was the 1.2 ms of
# engine time still left on the launch path after `ui_health.py` deferred its own (est. ~12 ms on
# the device). `import` inside a function is a sys.modules lookup after the first call, so the
# Reports browser pays it once. The regex stays in `health.py` - ONE copy, imported from there.


def list_runs(reports_dir):
    """[(run number, path)] newest first; an unlistable folder is no reports."""
    from health import _REPORT_NAME_RE   # W5: deferred, see the note above
    try:
        names = os.listdir(reports_dir)
    except OSError:
        return []
    runs = []
    for name in names:
        match = _REPORT_NAME_RE.match(name)
        if match:
            runs.append((int(match.group(1)), os.path.join(reports_dir, name)))
    return sorted(runs, reverse=True)


def load(path):
    """The report dict, or None when it cannot be read or parsed."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def findings_by_kind(report):
    """{kind: sorted unique ids} across every check in the report."""
    out = {}
    for check in (report.get("checks") or {}).values():
        for item in check.get("findings") or []:
            if item.get("kind") and item.get("id") is not None:
                out.setdefault(item["kind"], set()).add(str(item["id"]))
    return dict((k, sorted(v)) for k, v in out.items())


def delta(kinds, older_kinds):
    """(new, fixed) finding counts vs the older run; (None, None) when there is no older run."""
    if older_kinds is None:
        return None, None
    now = set((k, i) for k, ids in kinds.items() for i in ids)
    before = set((k, i) for k, ids in older_kinds.items() for i in ids)
    return len(now - before), len(before - now)


def with_duplicates(ids, games):
    """`ids` plus every other game on the same system with the same normalized title. Health's
    dup-title finding names only the first copy of each group (health.check_dup_title), so the
    browser looks the rest up by the same key; old reports gain the missing copies too."""
    key = lambda g: (g["system"], library.normalize_title(g.get("name") or ""))  # noqa: E731
    wanted = set(ids)
    keys = set(key(g) for g in games if g["id"] in wanted)
    return sorted(g["id"] for g in games if g["id"] in wanted or (key(g) in keys and key(g)[1]))


def kind_rows(kinds, older_kinds, games):
    """[{kind, label, help, ids, games, new, fixed}]: game-level kinds (any id is an index game) first,
    each group by count descending. `games` = the index games; a row's `games` = its ids that are games
    on this card (for dup-title, every copy)."""
    game_ids = set(g["id"] for g in games)
    rows = []
    for kind, ids in kinds.items():
        older = set((older_kinds or {}).get(kind) or [])
        here = [i for i in ids if i in game_ids]
        rows.append({
            "kind": kind,
            "label": labels.kind_title(kind),
            "help": labels.kind_help(kind),
            "ids": ids,
            "games": with_duplicates(here, games) if kind == "dup-title" else here,
            "new": None if older_kinds is None else len(set(ids) - older),
            "fixed": None if older_kinds is None else len(older - set(ids)),
        })
    return sorted(rows, key=lambda r: (not r["games"], -len(r["ids"]), r["kind"]))


def delta_label(new, fixed):
    return "" if new is None else "+%d new −%d fixed" % (new, fixed)


def _selftest():
    tmp = tempfile.mkdtemp(prefix="jsm-reports-selftest-")
    try:
        def write(n, checks):
            with open(os.path.join(tmp, "health-%04d.json" % n), "w", encoding="utf-8") as f:
                json.dump({"run": n, "device_time": "2026-09-13T10:00:00", "checks": checks}, f)
        write(1, {"no-image": {"findings": [{"kind": "no-image", "id": "snes/A.zip"},
                                            {"kind": "no-image", "id": "snes/B.zip"}]}})
        write(2, {"no-image": {"findings": [{"kind": "no-image", "id": "snes/B.zip"},
                                            {"kind": "no-image", "id": "snes/C.zip"},
                                            {"kind": "no-image", "id": "snes/C.zip"}]},
                  "extension-drift": {"findings": [{"kind": "ext-unused", "id": "3do/.BIN"}]}})
        with open(os.path.join(tmp, "health-0003.json"), "w") as f:
            f.write("{broken")
        open(os.path.join(tmp, "notes.txt"), "w").close()

        runs = list_runs(tmp)
        assert [n for n, _ in runs] == [3, 2, 1], runs
        assert list_runs(os.path.join(tmp, "missing")) == []
        assert load(runs[0][1]) is None, "a corrupt report reads as None"

        k2 = findings_by_kind(load(runs[1][1]))
        k1 = findings_by_kind(load(runs[2][1]))
        assert k2 == {"no-image": ["snes/B.zip", "snes/C.zip"], "ext-unused": ["3do/.BIN"]}, k2
        assert delta(k2, k1) == (2, 1), "C and the ext finding are new, A is fixed"
        assert delta(k1, None) == (None, None)

        rows = kind_rows(k2, k1, [{"id": "snes/B.zip", "system": "snes", "name": "B"}])
        assert [r["kind"] for r in rows] == ["no-image", "ext-unused"], "game-level kinds first"
        assert rows[0]["games"] == ["snes/B.zip"] and (rows[0]["new"], rows[0]["fixed"]) == (1, 1)
        assert rows[1]["games"] == [] and rows[1]["label"] == "File types nobody uses" and rows[1]["help"]

        # dup-title names one copy per group; the browser shows every copy, same system only
        games = [{"id": "snes/Contra (USA).zip", "system": "snes", "name": "Contra III (USA)"},
                 {"id": "snes/Library/Contra.zip", "system": "snes", "name": "Contra III"},
                 {"id": "nes/Contra.zip", "system": "nes", "name": "Contra III"},
                 {"id": "snes/Other.zip", "system": "snes", "name": "Other"}]
        dup = kind_rows({"dup-title": ["snes/Contra (USA).zip"]}, None, games)[0]
        assert dup["games"] == ["snes/Contra (USA).zip", "snes/Library/Contra.zip"], dup["games"]
        assert dup["label"] == "Same game listed twice"
        assert delta_label(None, None) == "" and delta_label(2, 1) == "+2 new −1 fixed"

        # W5: the Health engine must stay off this module's import path - a module-level import
        # would bind the name here, and `app.py` -> `ui_reports` -> this file runs at every launch.
        assert "health" not in globals() and "_REPORT_NAME_RE" not in globals(),             "the Health engine must not be imported at module level"
    finally:
        shutil.rmtree(tmp)
    print("reports selftest OK")
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 reports.py --selftest")
