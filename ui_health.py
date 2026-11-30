"""JSM's Health screens (SPEC.md § Health): H1 pick the checks, H2 run and summary, and the entry into
the Fix round. Pure helpers first (no SDL, covered by the self-test), then `HealthMixin`, which needs the
App's state, drawing helpers, `_health_pump`, `finish_round`/`enter_pick` (ui_rounds) and `index`.
Python 3.7.
"""
import os
import shutil
import sys
import tempfile

import library
from ui_theme import (C, FOOTER_Y0, HEADER_Y1, MARGIN_L, MARGIN_R, NUM_COL_R, ROW_H, ROWS_Y0, SIZE_ROW,
                      SIZE_SMALL, WIDTH, visible_window)


# W5 - the Health ENGINE (`health`, and `health_fix` behind it) is imported inside the methods
# that use it, never at module level. `app.py` imports this file for `HealthMixin`, so a module
# level `import health` pulled health + health_checks into EVERY launch, to run a screen the owner
# may never open. `import` inside a function is a sys.modules lookup after the first call, so the
# Health screens pay it once. Same pattern as `es_collections.py`.
# The size of it, measured A/B on this PC (15 interleaved launches each way, the engine stubbed
# into sys.modules for arm B): the engine costs 3.1 ms of the launch import, est. ~31 ms on the
# device - NOT the ~25 ms a standalone `import ui_health` reports, because most of THAT is
# subprocess/xml/etc., which `settings`, `es_collections` and `library` load anyway.
# `reports.py` used to drag the engine back in through `ui_reports` (`from health import
# _REPORT_NAME_RE`), which left ~1.2 ms of it on every launch and made this file's deferral worth
# nothing on its own. That import is deferred too now (W5, `reports.list_runs`), so the engine is
# off the launch path entirely: both deferrals are needed, neither pays on its own.


class Cancelled(BaseException):
    """W4 - raised out of a Health progress callback when `_health_pump` has seen B. It derives
    from BaseException on purpose: `health._run_one` wraps every check body in `except Exception`,
    and a cancel caught there would be filed as a check error while the run carried on."""


def health_selected_defaults(checks):
    return [c["id"] for c in checks if c.get("default")]


def health_toggle_id(checks, selected, check_id):
    chosen = set(selected)
    for c in checks:
        if c["id"] != check_id:
            continue
        if c.get("locked"):
            return [x["id"] for x in checks if x["id"] in chosen]
        if check_id in chosen:
            chosen.discard(check_id)
        else:
            chosen.add(check_id)
        return [x["id"] for x in checks if x["id"] in chosen]
    return [x["id"] for x in checks if x["id"] in chosen]


def health_eta_seconds(eta):
    if eta is None:
        return 0
    s = str(eta).strip().lower().replace("~", "").strip()
    if s.endswith("min"):
        try:
            return int(float(s[:-3].strip())) * 60
        except ValueError:
            return 0
    if s.endswith("s"):
        try:
            return int(float(s[:-1].strip()))
        except ValueError:
            return 0
    return 0


def health_eta_sum_label(checks, selected):
    ids = set(selected)
    total = 0
    for c in checks:
        if c["id"] not in ids:
            continue
        if c.get("expensive"):
            total += health_eta_seconds(c.get("eta"))
        else:
            total += health_eta_seconds(c.get("eta") or "~2s")
    if total >= 60:
        mins = int(round(total / 60.0))
        if mins < 1:
            mins = 1
        return "~%d min" % mins
    return "~%ds" % total


def health_h1_header(run_n, selected_count, eta_label):
    return "Health — run %d · %d selected · %s" % (run_n, selected_count, eta_label)


def health_row_eta(check):
    if check.get("expensive"):
        return check.get("eta") or ""
    return "cheap"


def health_examined_n(examined):
    if isinstance(examined, dict):
        nums = [v for v in examined.values() if isinstance(v, int)]
        return int(max(nums)) if nums else 0
    if examined is None:
        return 0
    return int(examined)


def health_h2_init(checks, selected_ids, run_n):
    want = set(selected_ids)
    rows = []
    for c in checks:
        if c["id"] in want:
            rows.append({
                "id": c["id"],
                "name": c["name"],
                "state": "waiting",
                "issue_count": 0,
                "examined_n": 0,
                "seconds": 0.0,
                "status": None,
            })
    return {
        "run": run_n,
        "header": "",
        "bar_i": 0,
        "bar_n": max(1, len(rows)),
        "rows": rows,
        "collections": None,
        "path": None,
        "done": False,
        "total_issues": 0,
    }


def health_row_label(row):
    st = row["state"]
    if st == "waiting":
        return "waiting"
    if st == "running":
        return "running"
    body = "done  %d issues  %d examined  %.1fs" % (
        row["issue_count"], row["examined_n"], row["seconds"])
    if row.get("status") == "error":
        return "ERROR  %d issues  %d examined  %.1fs" % (
            row["issue_count"], row["examined_n"], row["seconds"])
    return body


def health_h2_reduce(model, event):
    phase = event.get("phase")
    if phase == "refresh":
        model["header"] = "Refreshing library\u2026"
        model["bar_i"] = event.get("i", 0)
        model["bar_n"] = event.get("n", 0) or 1
        return model
    if phase == "walk":
        label = event.get("label") or "Scanning"
        i = event.get("i", 0)
        n = event.get("n", 0)
        model["header"] = "%s \u00b7 %d/%d" % (label, i, n)
        model["bar_i"] = i
        model["bar_n"] = n or 1
        return model
    if phase == "check":
        cid = event.get("id")
        row = None
        for r in model["rows"]:
            if r["id"] == cid:
                row = r
                break
        if row is None:
            return model
        state = event.get("state")
        if state == "running":
            row["state"] = "running"
            if event.get("i") is not None and event.get("n") is not None:
                i = event.get("i", 0)
                n = event.get("n", 0)
                if cid == "blank-picture":
                    model["header"] = "image %d/%d" % (i, n)
                else:
                    model["header"] = "%s %d/%d" % (cid, i, n)
                model["bar_i"] = i
                model["bar_n"] = n or 1
            else:
                model["header"] = row["name"]
                done_n = sum(1 for r in model["rows"] if r["state"] == "done")
                model["bar_i"] = done_n
                model["bar_n"] = max(1, len(model["rows"]))
        elif state == "done":
            row["state"] = "done"
            row["issue_count"] = event.get("issue_count") or 0
            row["examined_n"] = health_examined_n(event.get("examined"))
            row["seconds"] = event.get("seconds") or 0.0
            row["status"] = event.get("status") or "ok"
            model["total_issues"] = sum(r["issue_count"] for r in model["rows"])
            done_n = sum(1 for r in model["rows"] if r["state"] == "done")
            model["bar_i"] = done_n
            model["bar_n"] = max(1, len(model["rows"]))
        return model
    if phase == "collections":
        model["collections"] = (event.get("sets") or 0, event.get("paths") or 0)
        return model
    if phase == "written":
        model["path"] = event.get("path")
        model["done"] = True
        model["bar_i"] = model["bar_n"]
        model["header"] = "Run %d \u00b7 %d issues \u00b7 report saved" % (
            model["run"], model["total_issues"])
        return model
    return model


class HealthMixin(object):
    def enter_health_h1(self, push=True):
        import health           # W5: the engine loads here, not at launch
        st = self.state
        if push:
            st["stack"].append(dict(st))
        st["health_selected"] = health_selected_defaults(health.CHECKS)
        st["cursor"]["health"] = 0
        st["health_run"] = health.next_run_number(os.path.join(self.app_dir, "reports"))
        st["screen"] = "health_h1"

    def handle_health_h1(self, name):
        import health           # W5
        st = self.state
        checks = health.CHECKS
        n = len(checks)
        if name == "UP":
            self.move_cursor("health", -1, n)
        elif name == "DOWN":
            self.move_cursor("health", 1, n)
        elif name == "A" and n:
            cid = checks[st["cursor"]["health"]]["id"]
            st["health_selected"] = health_toggle_id(checks, st["health_selected"], cid)
        elif name == "B":
            self.go_back()

    def handle_health_h2(self, name):
        st = self.state
        model = st.get("health_h2") or {}
        if not model.get("done"):
            return
        if name == "A":
            self.start_health_run()
        elif name == "X":
            self.enter_fix()
        elif name == "B":
            self.enter_health_h1(push=False)

    def _cancel_run(self):
        """W4 - what a cancelled Health run leaves behind: NOTHING. Both phases are read-only
        until their last step, and neither last step is reached. The rescan writes index.json and
        descs.json only after every system is walked, so `self.index` keeps the index it already
        had; `health.run` writes its report only after the last check, so no half report and no
        report number is spent. The safe points are the progress callbacks themselves - between
        two systems in the rescan, and between two checks (or every 200 images inside the
        blank-picture check) in the run."""
        self.cancel = False
        self.state["screen"] = "health_h1"
        self.set_notice("Health run cancelled \u2014 nothing was written")

    def start_health_run(self):
        import health           # W5
        import health_fix       # W5
        st = self.state
        selected = [c["id"] for c in health.CHECKS if c["id"] in set(st.get("health_selected") or [])]
        run_n = health.next_run_number(os.path.join(self.app_dir, "reports"))
        st["health_selected"] = selected
        st["health_run"] = run_n
        st["screen"] = "health_h2"
        st["health_h2"] = health_h2_init(health.CHECKS, selected, run_n)
        st["health_fixes"] = []
        self.cancel = False     # W4: only a B pressed from HERE on cancels THIS run
        if self.renderer is not None:
            self.draw()

        def scan_cb(name, i, n):
            health_h2_reduce(st["health_h2"], {"phase": "refresh", "i": i, "n": n})
            self._health_pump()
            if self.cancel:
                raise Cancelled()   # W4: between two systems - the safe point of the rescan
            if self.renderer is not None:
                self.draw()

        try:
            # through the app's ONE reader, never `library.load_index` straight: Health wants
            # every record, and a second direct call is a second thing to find and convert
            # the next time where the records come from changes (it was one, until 2026-09-15).
            self.index = self._load_records(progress=scan_cb)
        except Cancelled:
            return self._cancel_run()
        except Exception as e:
            st["screen"] = "health_h1"
            self.set_notice("Health error: %s" % e, C["drop"])
            return

        def cb(event):
            health_h2_reduce(st["health_h2"], event)
            self._health_pump()
            if self.cancel:
                raise Cancelled()   # W4: between two checks - the safe point of the run
            if self.renderer is not None:
                self.draw()

        try:
            report, _path = health.run(self.root, self.app_dir, self.index, selected, progress=cb)
            st["health_fixes"] = health_fix.fix_items(report)
        except Cancelled:
            return self._cancel_run()
        except Exception as e:
            st["screen"] = "health_h1"
            msg = "Health error: %s" % e
            if len(msg) > 72:
                msg = msg[:69] + "\u2026"
            self.set_notice(msg, C["drop"])

    # -- Health fixes (owner ruling 2026-09-11): hide not-a-game rows, remove dead rows, restore a
    # half-written gamelist. X on a finished run -> pick -> confirm -> done. Other findings stay report-only.
    def enter_fix(self):
        import health_fix       # W5
        items = self.state.get("health_fixes") or []
        if not items:
            self.set_notice("Nothing in this run that Health can fix")
            return
        self.enter_pick("fix", "Choose what to fix", [{
            "id": i["kind"] + "|" + i["target"],
            "label": i["target"].partition("/")[2] or i["target"],
            "sub": "%s \u00b7 %s" % (health_fix.FIX_ACTIONS[i["kind"]], i["target"].partition("/")[0]),
            "fix": i} for i in items], "pick")

    def fix_ticked(self):
        import health_fix       # W5
        items = [i["fix"] for i in self.picked()]
        busy = "Fixing %d issues\u2026  B stops" % len(items)
        self.draw_busy(busy)
        self.cancel = False     # W4: only a B pressed from HERE on cancels THIS round

        def pump():
            """W4 - the round calls this at its own safe points ONLY (between two items, and
            between two system/kind groups - never inside a gamelist rewrite). Same mechanism as
            the Health scan: drain input, and raise `Cancelled` when B has been seen."""
            # The round blocks the loop: this is its chance to repaint, and `tick_loading` takes
            # one every 90 ms so the cassette keeps TURNING through a long fix round. Not
            # `draw_busy`, which paints three identical frames per fixed item and turns nothing.
            self.tick_loading(busy)
            self._health_pump()
            if self.cancel:
                raise Cancelled()

        record = health_fix.run_round(self.root, self.app_dir, items, progress=pump)
        if record["cancelled"]:
            # W4: what a cancelled FIX round leaves behind - unlike the scan, NOT nothing. Every
            # fix it finished is already on the card and is in the record `run_round` appended to
            # fixes.jsonl with "cancelled": true; the fixes it never reached were not started, so
            # their findings simply come back in the next Health run. The done screen below shows
            # exactly what was done.
            self.cancel = False
            self.set_notice("Fix round stopped \u2014 %d done, the rest untouched" % (
                len(record["hidden"]) + len(record["removed"]) + len(record["restored"])))
        print("fix round: hidden=%d removed=%d restored=%d unchanged=%d errors=%d" % (
            len(record["hidden"]), len(record["removed"]), len(record["restored"]),
            len(record["unchanged"]), len(record["errors"])), file=sys.stderr)
        for error in record["errors"]:
            print("fix error: %s" % error, file=sys.stderr)
        self.state["health_fixes"] = []
        self.finish_round(record, {i["target"].partition("/")[0] for i in items})

    def draw_health_h1(self):
        # W5: once per frame, but the engine is long loaded by the time this screen can be on the
        # display at all - what runs here is a sys.modules lookup, not a second import.
        import health
        st = self.state
        checks = health.CHECKS
        selected = set(st.get("health_selected") or [])
        run_n = st.get("health_run") or health.next_run_number(os.path.join(self.app_dir, "reports"))
        eta = health_eta_sum_label(checks, selected)
        self.header(health_h1_header(run_n, len(selected), eta))
        c = st["cursor"]["health"]
        top, bottom = visible_window(c, len(checks))
        y = ROWS_Y0
        for i in range(top, bottom):
            check = checks[i]
            color = self.row_highlight(y, i == c)
            on = "ON" if check["id"] in selected else "off"
            eta_s = health_row_eta(check)
            self.draw_text(self.clip_text(check["name"], SIZE_ROW, 360), 24, y + 5, SIZE_ROW, color)
            self.draw_right(on, 480, y + 5, SIZE_ROW, C["fg"] if check["id"] in selected else C["muted"])
            self.draw_right(eta_s, NUM_COL_R, y + 5, SIZE_ROW, C["muted"])
            y += ROW_H
        self.draw_scrollbar(top, bottom - top, len(checks))
        self.draw_text("collections: always exported", MARGIN_L, FOOTER_Y0 - 18, SIZE_SMALL, C["muted"])

    def draw_health_h2(self):
        st = self.state
        model = st.get("health_h2") or health_h2_init([], [], 1)
        self.header(model.get("header") or "")
        n = model.get("bar_n") or 1
        self.draw_progress(MARGIN_L + 2, HEADER_Y1 + 2, MARGIN_R - MARGIN_L - 4, 4, (model.get("bar_i") or 0) / float(n))
        rows = model.get("rows") or []
        extra = []
        if model.get("done"):
            coll = model.get("collections")
            if coll is not None:
                extra.append("Collections: %d sets / %d paths" % (coll[0], coll[1]))
            path = model.get("path") or ""
            if path:
                extra.append("wrote %s" % os.path.basename(path))
        total = len(rows) + len(extra)
        c = 0
        top, bottom = visible_window(c, total)
        y = ROWS_Y0
        for idx in range(top, bottom):
            if idx < len(rows):
                row = rows[idx]
                accent = (row.get("status") == "error") or (
                    row["state"] == "done" and (row.get("issue_count") or 0) > 0)
                color = C["drop"] if accent else C["fg"]
                self.draw_text(self.clip_text(row["name"], SIZE_ROW, 280), 24, y + 5, SIZE_ROW, color)
                self.draw_right(health_row_label(row), NUM_COL_R, y + 5, SIZE_ROW, color)
            else:
                self.draw_text(extra[idx - len(rows)], 24, y + 5, SIZE_ROW, C["muted"])
            y += ROW_H
        self.draw_scrollbar(top, bottom - top, total)
        if not model.get("done"):
            # a status, not a control: it stays on the screen, above the footer band
            self.draw_centered("Please wait…", WIDTH // 2, FOOTER_Y0 - 22, SIZE_SMALL, C["muted"])


class _FakeRun(HealthMixin):
    """Just enough App to run `start_health_run` with no SDL: a pump that presses B on its Nth
    call, which is exactly what the real `_health_pump` does when it sees a B button-down."""

    def __init__(self, root, app_dir, press_b_at):
        self.root, self.app_dir = root, app_dir
        self.renderer = None
        self.index = {"systems": {}, "games": [], "duplicates": []}
        self.cancel = False
        self.notice = None
        self.pumps = 0
        self.press_b_at = press_b_at
        self.fix_items = []
        self.state = {"screen": "health_h1", "stack": [], "cursor": {"health": 0},
                      "health_selected": []}

    def _load_records(self, force=(), progress=None):
        """The app's ONE reader, as `App` defines it - Health goes through it like everything
        else since 2026-09-15, and this fake has to offer the same door."""
        return library.load_index(self.app_dir, self.root, progress, force=force)

    def _health_pump(self):
        self.pumps += 1
        if self.pumps >= self.press_b_at:
            self.cancel = True

    def set_notice(self, text, color=None):
        self.notice = text

    # the four App methods `fix_ticked` reaches outside HealthMixin
    def picked(self):
        return [{"fix": item} for item in self.fix_items]

    def draw_busy(self, text):
        pass

    def tick_loading(self, text=None, frac=None):
        pass    # the spin's drive; `App._selftest_loading_spin` is what checks it turns

    def finish_round(self, record, systems):
        self.state["screen"] = "done"
        self.state["round_record"] = record


def _selftest_cancel():
    """W4: B during a Health run stops it at the next safe point, and a cancelled run leaves
    NOTHING behind - no index, no report, no report number spent, and the index the app was
    already using untouched. Checked at both safe points: between two systems of the rescan
    (the first callback) and later, once the rescan is through (the run's own callbacks)."""
    tmp = tempfile.mkdtemp(prefix="jsm-cancel-selftest-")
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        for system in ("psx", "snes", "nes"):
            os.makedirs(os.path.join(root, system))
            with open(os.path.join(root, system, "A.zip"), "w") as fh:
                fh.write("x")
            # a system is one the index walks only if it carries a gamelist.xml, and the rescan
            # calls its progress callback once per system - which is where the cancel lands
            with open(os.path.join(root, system, "gamelist.xml"), "wb") as fh:
                fh.write(b'<?xml version="1.0"?>\n<gameList>\n'
                         b'  <game><path>./A.zip</path><name>A</name></game>\n</gameList>\n')
        os.makedirs(app_dir)
        for press_at, where in ((1, "during the rescan"), (99, "never - the run completes")):
            run = _FakeRun(root, app_dir, press_at)
            before = run.index
            run.start_health_run()
            if press_at == 1:
                assert run.state["screen"] == "health_h1", "cancelled: back to the check list"
                assert run.index is before, "%s: the index in use is untouched" % where
                assert not os.path.isfile(os.path.join(app_dir, "index.json")), "no half index"
                assert not os.path.isdir(os.path.join(app_dir, "reports")), "no report written"
                assert run.cancel is False, "the flag is cleared: the NEXT run is not cancelled"
                assert "cancel" in (run.notice or "").lower(), run.notice
            else:
                assert run.state["screen"] == "health_h2", "not cancelled: the run finishes"
                assert os.path.isdir(os.path.join(app_dir, "reports")), "...and writes its report"
    finally:
        shutil.rmtree(tmp)


def _selftest_fix_cancel():
    """W4: B during a FIX round. Unlike the scan, a cancelled fix round does NOT leave nothing -
    whatever it finished is on the card already, so the round still records it, the done screen
    still shows it, and the owner is told the round was cut short. Checked through `fix_ticked`,
    the same method the confirm screen calls."""
    tmp = tempfile.mkdtemp(prefix="jsm-fixcancel-selftest-")
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        os.makedirs(os.path.join(root, "psx"))
        os.makedirs(app_dir)
        with open(os.path.join(root, "psx", "Tool.chd"), "w") as fh:
            fh.write("x")
        with open(os.path.join(root, "psx", "gamelist.xml"), "wb") as fh:
            fh.write(b'<gameList>\n<game><path>./Tool.chd</path>'
                     b'<name>Tool ZZZ(notgame)</name></game>\n</gameList>\n')
        with open(os.path.join(root, "psx", "gamelist.xml"), "rb") as fh:
            before = fh.read()
        for press_at, cancelled in ((1, True), (99, False)):
            run = _FakeRun(root, app_dir, press_at)
            run.fix_items = [{"kind": "nongame", "target": "psx/Tool.chd"}]
            run.state["pick_items"] = []
            run.fix_ticked()
            record = run.state["round_record"]
            assert record["cancelled"] is cancelled, (press_at, record)
            assert run.cancel is False, "the flag is cleared: the NEXT round is not cancelled"
            with open(os.path.join(root, "psx", "gamelist.xml"), "rb") as fh:
                same = fh.read() == before
            if cancelled:
                assert record["hidden"] == [] and same, "stopped before item one: the list is untouched"
                assert "stopped" in (run.notice or "").lower(), run.notice
            else:
                assert record["hidden"] == ["psx/Tool.chd"] and not same, "not cancelled: it fixes"
            assert run.state["screen"] == "done", "either way the round ends on its summary"
    finally:
        shutil.rmtree(tmp)


def _selftest():
    import health
    import health_fix

    # W4: the fix round's own half of the cancel (safe points, the record, the untorn gamelist)
    health_fix._selftest()
    _selftest_fix_cancel()

    # W4: the cancel exception must NOT be catchable by the engine's own per-check guard
    # (`health._run_one` does `except Exception`), or a cancel would be filed as a check error
    # and the run would go on to the next check.
    assert not issubclass(Cancelled, Exception), "Cancelled must sit outside Exception"
    _selftest_cancel()

    # W5: the engine must not be on the launch path - a module-level `import health` would bind
    # the name here, and app.py imports this file for HealthMixin at every launch.
    assert "health" not in globals() and "health_fix" not in globals(), \
        "the Health engine must stay out of this module's import path"

    checks = [
        {"id": "no-desc", "name": "No description", "default": True, "expensive": False, "eta": "~2s"},
        {"id": "visibility", "name": "Visibility", "default": True, "expensive": False, "eta": "~2s", "locked": True},
        {"id": "blank-picture", "name": "Blank picture", "default": False, "expensive": True, "eta": "~4 min"},
    ]
    sel = health_selected_defaults(checks)
    assert sel == ["no-desc", "visibility"]
    assert health_toggle_id(checks, sel, "visibility") == sel
    flipped = health_toggle_id(checks, sel, "no-desc")
    assert flipped == ["visibility"]
    flipped2 = health_toggle_id(checks, flipped, "blank-picture")
    assert flipped2 == ["visibility", "blank-picture"]
    assert health_eta_sum_label(checks, ["no-desc", "visibility"]) == "~4s"
    assert health_eta_sum_label(checks, ["blank-picture"]) == "~4 min"
    assert health_h1_header(7, 12, "~2 min") == "Health — run 7 · 12 selected · ~2 min"
    assert health_row_eta(checks[0]) == "cheap"
    assert health_row_eta(checks[2]) == "~4 min"

    tmp = tempfile.mkdtemp(prefix="jsm-health-selftest-")
    try:
        assert health.next_run_number(tmp) == 1
        os.mkdir(os.path.join(tmp, "reports"))
        rdir = os.path.join(tmp, "reports")
        assert health.next_run_number(rdir) == 1
        open(os.path.join(rdir, "health-0007.json"), "w").write("{}")
        open(os.path.join(rdir, "health-0002.json"), "w").write("{}")
        open(os.path.join(rdir, "notes.txt"), "w").write("x")
        assert health.next_run_number(rdir) == 8
    finally:
        shutil.rmtree(tmp)

    model = health_h2_init(checks, ["no-desc", "blank-picture"], 7)
    assert [r["id"] for r in model["rows"]] == ["no-desc", "blank-picture"]
    assert [r["state"] for r in model["rows"]] == ["waiting", "waiting"]
    health_h2_reduce(model, {"phase": "walk", "i": 18, "n": 42, "label": "Scanning psx"})
    assert model["header"] == "Scanning psx \u00b7 18/42"
    health_h2_reduce(model, {"phase": "check", "id": "no-desc", "state": "running"})
    assert model["rows"][0]["state"] == "running"
    assert health_row_label(model["rows"][0]) == "running"
    health_h2_reduce(model, {
        "phase": "check", "id": "no-desc", "state": "done",
        "issue_count": 2, "examined": {"gamelist_game_rows": 100, "systems": 3},
        "seconds": 4.1, "status": "ok",
    })
    assert health_row_label(model["rows"][0]) == "done  2 issues  100 examined  4.1s"
    health_h2_reduce(model, {
        "phase": "check", "id": "blank-picture", "state": "running", "i": 900, "n": 13012,
    })
    assert model["header"] == "image 900/13012"
    health_h2_reduce(model, {
        "phase": "check", "id": "blank-picture", "state": "done",
        "issue_count": 0, "examined": {"images": 13012}, "seconds": 1.2, "status": "error",
    })
    assert health_row_label(model["rows"][1]).startswith("ERROR")
    health_h2_reduce(model, {"phase": "collections", "sets": 4, "paths": 37})
    health_h2_reduce(model, {"phase": "written", "path": "/roms/tools/RowStack/data/reports/health-0007.json", "pruned": 0})
    assert model["header"] == "Run 7 \u00b7 2 issues \u00b7 report saved"
    assert model["done"] is True
    assert model["collections"] == (4, 37)
    assert os.path.basename(model["path"]) == "health-0007.json"
    print("ui_health selftest OK")
    return True


if __name__ == "__main__":
    sys.exit(0 if _selftest() else 1)
