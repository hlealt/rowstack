"""JSM's Reports browser (SPEC.md § v2 › Reports): past Health runs -> problem kinds -> the Library
games screen (game-level kinds) or a plain list (every other kind). Reads reports only.

`ReportsMixin` needs the App's state/stack, `index`, `app_dir`, `enter_games`, `go_back`,
`move_cursor`, `set_notice` and the drawing helpers. Python 3.7.
"""
import os

import reports
from ui_theme import (C, MARGIN_L, MARGIN_R, NUM_COL_R, ROW_H, ROWS_Y0, SIZE_ROW, SIZE_SMALL, visible_window,
                      wrap_pixels)

KIND_ROWS_VISIBLE = 10  # leaves three lines under the list for what the highlighted kind means


class ReportsMixin(object):
    def report_kinds_cached(self, path):
        """findings_by_kind for a report, cached by file mtime (reports are 150-600 KB of JSON)."""
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            return None, None
        hit = self._report_cache.get(path)
        if hit and hit[0] == mtime:
            return hit[1], hit[2]
        data = reports.load(path)
        kinds = reports.findings_by_kind(data) if data else None
        stamp = (data or {}).get("device_time") or ""
        self._report_cache[path] = (mtime, kinds, stamp)
        return kinds, stamp

    def enter_reports(self):
        runs = reports.list_runs(os.path.join(self.app_dir, "reports"))
        if not runs:
            self.set_notice("No Health reports yet: run Health first")
            return
        self.draw_busy("Reading %d reports…" % len(runs))
        rows = []
        for i, (n, path) in enumerate(runs):
            # This loop IS the wait the busy screen above is covering - one JSON read per run, and
            # a card with many runs holds the main loop for seconds. The tick keeps the cassette
            # turning through it and costs one clock comparison per run.
            self.tick_loading("Reading %d reports…" % len(runs))
            kinds, stamp = self.report_kinds_cached(path)
            older = next((self.report_kinds_cached(p)[0] for _n, p in runs[i + 1:]
                          if self.report_kinds_cached(p)[0] is not None), None)
            total = sum(len(v) for v in kinds.values()) if kinds is not None else None
            rows.append({"run": n, "path": path, "kinds": kinds, "older": older, "date": stamp[:10],
                         "total": total, "delta": reports.delta_label(*reports.delta(kinds, older)) if kinds is not None else ""})
        st = self.state
        st["stack"].append(dict(st))
        st["report_rows"] = rows
        st["cursor"]["reports"] = 0
        st["screen"] = "reports"

    def handle_reports(self, name):
        st = self.state
        rows = st["report_rows"]
        c = st["cursor"]["reports"]
        if name == "UP":
            self.move_cursor("reports", -1, len(rows))
        elif name == "DOWN":
            self.move_cursor("reports", 1, len(rows))
        elif name == "B":
            self.go_back()
        elif name == "A":
            row = rows[c]
            if row["kinds"] is None:
                self.set_notice("health-%04d.json cannot be read" % row["run"])
                return
            st["stack"].append(dict(st))
            st["report_run"] = row["run"]
            st["kind_rows"] = reports.kind_rows(row["kinds"], row["older"], self.index.get("games", []))
            st["cursor"]["report_kinds"] = 0
            st["screen"] = "report_kinds"

    def handle_report_kinds(self, name):
        st = self.state
        rows = st["kind_rows"]
        c = st["cursor"]["report_kinds"]
        if name == "UP":
            self.move_cursor("report_kinds", -1, len(rows))
        elif name == "DOWN":
            self.move_cursor("report_kinds", 1, len(rows))
        elif name == "B":
            self.go_back()
        elif name == "A" and rows:
            row = rows[c]
            title = "Run %d · %s" % (st["report_run"], row["label"])
            if row["games"]:
                by_id = dict((g["id"], g) for g in self.index.get("games", []))
                gone = len([i for i in row["ids"] if i not in by_id])
                if gone:
                    title += " (%d no longer here)" % gone
                self.enter_games([by_id[i] for i in row["games"]], title, True)
            else:
                st["stack"].append(dict(st))
                st["items_title"] = title
                st["items"] = row["ids"]
                st["cursor"]["report_items"] = 0
                st["screen"] = "report_items"

    def handle_report_items(self, name):
        n = len(self.state["items"])
        if name == "UP":
            self.move_cursor("report_items", -1, n)
        elif name == "DOWN":
            self.move_cursor("report_items", 1, n)
        elif name == "B":
            self.go_back()

    def draw_reports(self):
        st = self.state
        rows = st["report_rows"]
        self.header("Reports", "%d runs" % len(rows))
        c = st["cursor"]["reports"]
        top, bottom = visible_window(c, len(rows))
        y = ROWS_Y0
        for i in range(top, bottom):
            row = rows[i]
            color = self.row_highlight(y, i == c)
            self.draw_text("Run %d" % row["run"], 24, y + 5, SIZE_ROW, color)
            self.draw_text(row["date"], 120, y + 8, SIZE_SMALL, C["muted"])
            self.draw_text(row["delta"], 230, y + 8, SIZE_SMALL, C["tag"])
            self.draw_right("unreadable" if row["total"] is None else "%d issues" % row["total"],
                            NUM_COL_R, y + 5, SIZE_ROW, C["drop"] if row["total"] is None else C["muted"])
            y += ROW_H
        self.draw_scrollbar(top, bottom - top, len(rows))

    def draw_report_kinds(self):
        st = self.state
        rows = st["kind_rows"]
        games = sum(1 for r in rows if r["games"])
        self.header("Report %d" % st["report_run"], "%d kinds · %d with games" % (len(rows), games))
        c = st["cursor"]["report_kinds"]
        top, bottom = visible_window(c, len(rows), KIND_ROWS_VISIBLE)
        y = ROWS_Y0
        for i in range(top, bottom):
            row = rows[i]
            color = self.row_highlight(y, i == c)
            self.draw_text("▶" if row["games"] else "•", 24, y + 5, SIZE_ROW, C["tag"] if row["games"] else C["muted"])
            self.draw_text(self.clip_text(row["label"], SIZE_ROW, 300), 48, y + 5, SIZE_ROW, color)
            delta = reports.delta_label(row["new"], row["fixed"])
            self.draw_right(delta, 500, y + 8, SIZE_SMALL, C["tag"])
            count = "%d games" % len(row["games"]) if row["games"] else "%d" % len(row["ids"])
            self.draw_right(count, NUM_COL_R, y + 5, SIZE_ROW, C["muted"])
            y += ROW_H
        # what the highlighted kind means, under the list (owner ask 2026-09-13)
        y = ROWS_Y0 + KIND_ROWS_VISIBLE * ROW_H + 10
        self.fill(MARGIN_L, y - 5, MARGIN_R - MARGIN_L, 1, C["line"])
        if rows:
            for line in wrap_pixels(rows[c]["help"], MARGIN_R - MARGIN_L, lambda s: self.measure(s, SIZE_SMALL))[:3]:
                self.draw_text(line, MARGIN_L, y, SIZE_SMALL, C["fg"])
                y += 22

    def draw_report_items(self):
        st = self.state
        items = st["items"]
        self.header(st["items_title"], "%d" % len(items))
        c = st["cursor"]["report_items"]
        top, bottom = visible_window(c, len(items))
        y = ROWS_Y0
        for i in range(top, bottom):
            color = self.row_highlight(y, i == c)
            self.draw_text(self.clip_text(items[i], SIZE_ROW, NUM_COL_R - 24), 24, y + 5, SIZE_ROW, color)
            y += ROW_H
        self.draw_scrollbar(top, bottom - top, len(items))
