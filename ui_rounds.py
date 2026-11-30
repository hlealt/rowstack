"""JSM's confirm-before-acting rounds (SPEC.md § Delete marked, § Health › Fix): the shared tick list →
confirm → done screens, the Delete tagged flow with its arcade-clone warning, and the post-round rescan.
`RoundsMixin` needs the App's state, index, marks, drawing helpers, `draw_busy`, `load` and
`_health_pump`; `fix_ticked` lives in ui_health. Python 3.7.
"""
import sys

import clones
import delete_round
import library
from ui_theme import C, NUM_COL_R, ROW_H, ROWS_Y0, SIZE_ROW, SIZE_SMALL, WIDTH, visible_window

DEL_ASK_ROWS = ("all", "choose", "cancel")


class RoundsMixin(object):
    # -- tick list -> confirm -> done, shared by Delete marked and Health fixes (owner rulings
    # 2026-09-11). Every item starts ticked; an unticked item is only left out of this round.
    # Items: {"id", "label", "sub", optional "bytes", plus the job's own payload}.
    def enter_pick(self, job, title, items, screen):
        st = self.state
        st["stack"].append(dict(st))
        st["pick_clones"] = {}
        st["job"] = job
        st["pick_title"] = title
        st["pick_items"] = items
        st["pick_ticked"] = set(i["id"] for i in items)
        st["cursor"]["pick"] = 0
        st["screen"] = screen

    def picked(self):
        st = self.state
        return [i for i in st["pick_items"] if i["id"] in st["pick_ticked"]]

    def handle_pick(self, name):
        st = self.state
        items = st["pick_items"]
        c = st["cursor"]["pick"]
        if name == "UP":
            self.move_cursor("pick", -1, len(items))
        elif name == "DOWN":
            self.move_cursor("pick", 1, len(items))
        elif name == "A" and items:
            st["pick_ticked"] ^= {items[c]["id"]}
        elif name == "X":
            st["pick_ticked"] = set() if st["pick_ticked"] else set(i["id"] for i in items)
        elif name == "B":
            self.go_back()

    def confirm_ticked(self):
        st = self.state
        if not st["pick_ticked"]:
            self.set_notice("Tick at least one first")
            return
        st["stack"].append(dict(st))
        st["screen"] = "confirm"

    def handle_confirm(self, name):
        if name == "A":
            if self.state["job"] == "delete":
                self.delete_ticked()
            else:
                self.fix_ticked()
        elif name == "B":
            self.go_back()

    def handle_done(self, name):
        if name in ("A", "B"):
            # "home" is a screen name nothing has drawn or handled since the rows screen replaced
            # the home menu: A or B on a finished round left the app on a blank screen with every
            # key dead, and W1's "paint only when something changed" would have frozen it there
            # for good. HELP["done"] has always promised the rows screen - go to it.
            self.enter_rows()

    def finish_round(self, record, systems):
        self.load(force=systems)  # rescan ONLY the consoles this round touched (owner ask 2026-09-11)
        st = self.state
        st["stack"] = []
        st["round_record"] = record
        st["screen"] = "done"
        # presses queued while the round blocked (A mashed on "Deleting...") must not act on the next
        # screen - one reached a second, unseen round on the unticked games (review M4). Drain them
        # the way a Health run does, which also keeps the held-button state true.
        if self.renderer is not None:
            self._health_pump()

    # -- delete marked (owner ruling 2026-09-11): the one place JSM deletes on the device.
    # Home -> ask (all / choose / cancel) -> [pick] -> confirm -> done.
    def enter_delete(self):
        games = delete_round.drop_candidates(self.index.get("games", []), self.marks["marks"])
        if not games:
            self.set_notice("No games tagged delete")
            return
        self.enter_pick("delete", "Choose what to delete",
                        [{"id": g["id"], "label": g["name"], "sub": g["system"], "bytes": g["bytes"]}
                         for g in games], "del_ask")
        self.state["cursor"]["del_ask"] = 0
        # owner ask 2026-09-11: a parent zip deleted while its clone stays may break the clone
        systems = {g["system"] for g in games} & set(clones.DATS)
        if systems:
            self.draw_busy("Checking arcade clones\u2026")
            all_games = self.index.get("games", [])
            self.state["pick_clones"] = clones.clones_on_card(
                all_games, clones.clone_maps(self.root, self.app_dir, systems))

    def parents_keeping_clones(self):
        """Ticked delete items whose clones stay on the card: {id: kept clone count}."""
        st = self.state
        found = st.get("pick_clones") or {}
        out = {}
        for item in self.picked():
            n = clones.kept_clones(item["id"], found, st["pick_ticked"])
            if n:
                out[item["id"]] = n
        return out

    def handle_del_ask(self, name):
        st = self.state
        if name == "UP":
            self.move_cursor_clamped("del_ask", -1, len(DEL_ASK_ROWS))
        elif name == "DOWN":
            self.move_cursor_clamped("del_ask", 1, len(DEL_ASK_ROWS))
        elif name == "B":
            self.go_back()
        elif name == "A":
            choice = DEL_ASK_ROWS[st["cursor"]["del_ask"]]
            if choice == "all":
                st["pick_ticked"] = set(i["id"] for i in st["pick_items"])
                st["stack"].append(dict(st))
                st["screen"] = "confirm"
            elif choice == "choose":
                st["stack"].append(dict(st))
                st["screen"] = "pick"
            else:
                self.go_back()

    def delete_ticked(self):
        ids = [i["id"] for i in self.picked()]
        busy = "Deleting %d games\u2026  B stops" % len(ids)
        self.draw_busy(busy)
        self.cancel = False     # only a B pressed from HERE on stops THIS round

        def pump():
            """Called by the round BETWEEN two games only (never inside one, never inside a
            gamelist rewrite): repaint, drain input, and tell the round whether B was seen."""
            self.tick_loading(busy)
            self._health_pump()
            return self.cancel

        record = delete_round.run_round(self.root, self.app_dir, self.marks, ids, progress=pump)
        if record["cancelled"]:
            self.cancel = False
            self.set_notice("Delete stopped \u2014 %d deleted, %d untouched" % (
                len(record["deleted"]), len(record["untouched"])))
        print("delete round: deleted=%d absent=%d skipped=%d error=%r problems=%d" % (
            len(record["deleted"]), len(record["absent"]), len(record["skipped"]), record["error"],
            len(record["problems"])), file=sys.stderr)
        for problem in record["problems"]:
            print("delete problem: %s" % problem, file=sys.stderr)
        self._marks_version += 1
        self.finish_round(record, {i.partition("/")[0] for i in ids})

    def draw_lines(self, lines, y):
        """(text, color) lines centred under the header - the confirm and done screens' body."""
        for text, color in lines:
            self.draw_centered(text, WIDTH // 2, y, SIZE_ROW, color)
            y += ROW_H

    def draw_del_ask(self):
        st = self.state
        items = st["pick_items"]
        size = library.human_bytes(sum(i["bytes"] for i in items))
        self.header("Delete tagged", "%d games \u00b7 %s" % (len(items), size))
        labels = {"all": "Delete all %d games (%s)" % (len(items), size),
                  "choose": "Choose games", "cancel": "Cancel"}
        y = ROWS_Y0 + ROW_H
        for i, key in enumerate(DEL_ASK_ROWS):
            color = self.row_highlight(y, i == st["cursor"]["del_ask"])
            self.draw_text(labels[key], 24, y + 5, SIZE_ROW, color)
            y += ROW_H
        self.draw_lines([("Deletes the game, its saves, artwork and menu row", C["muted"]),
                         ("from the card. The PC library keeps its copy.", C["muted"])], y + ROW_H)

    def draw_pick(self):
        st = self.state
        items = st["pick_items"]
        ticked = self.picked()
        right = "%d of %d ticked" % (len(ticked), len(items))
        if st["job"] == "delete":
            right += " \u00b7 " + library.human_bytes(sum(i["bytes"] for i in ticked))
        self.header(st["pick_title"], right)
        c = st["cursor"]["pick"]
        top, bottom = visible_window(c, len(items))
        y = ROWS_Y0
        for n in range(top, bottom):
            item = items[n]
            color = self.row_highlight(y, n == c)
            on = item["id"] in st["pick_ticked"]
            self.draw_text("\u2611" if on else "\u2610", 24, y + 5, SIZE_ROW, C["drop"] if on else C["muted"])
            suffix = "  %s" % item["sub"]
            kept = clones.kept_clones(item["id"], st.get("pick_clones") or {}, st["pick_ticked"])
            warn = ("  parent of %d kept clone%s" % (kept, "" if kept == 1 else "s")) if kept else ""
            suffix_w = self.measure(suffix + warn, SIZE_SMALL)
            label_max = (500 if "bytes" in item else NUM_COL_R) - 48 - suffix_w
            tw, _ = self.draw_text(self.clip_text(item["label"], SIZE_ROW, label_max), 48, y + 5, SIZE_ROW, color)
            sw, _ = self.draw_text(suffix, 48 + tw, y + 7, SIZE_SMALL, C["muted"])
            if warn:
                self.draw_text(warn, 48 + tw + sw, y + 7, SIZE_SMALL, C["drop"])
            if "bytes" in item:
                self.draw_right(library.human_bytes(item["bytes"]), NUM_COL_R, y + 5, SIZE_ROW, C["muted"])
            y += ROW_H
        self.draw_scrollbar(top, bottom - top, len(items))

    def draw_confirm(self):
        st = self.state
        ticked = self.picked()
        unticked = len(st["pick_items"]) - len(ticked)
        if st["job"] == "delete":
            self.header("Delete %d games?" % len(ticked))
            lines = [("%d games \u00b7 %s" % (len(ticked), library.human_bytes(sum(i["bytes"] for i in ticked))),
                      C["drop"]),
                     ("game files, saves, artwork and menu rows go", C["fg"]),
                     ("this cannot be undone on the console", C["fg"])]
            parents = self.parents_keeping_clones()
            if parents:
                lines.append(("%d parent%s of kept clones \u2014 those clones may stop working" % (
                    len(parents), "" if len(parents) == 1 else "s"), C["drop"]))
            if unticked:
                lines.append(("%d unticked \u2014 not deleted, still tagged" % unticked, C["muted"]))
            prompt = "A delete \u00b7 B back"
        else:
            # W5: the Health engine loads when a Health screen is actually used, never at launch.
            # This confirm screen is the one place in this file that names it, and it can only be
            # on the display after `ui_health` has already imported it. Same rule, same reason as
            # the note at the top of `ui_health.py`.
            import health_fix
            self.header("Fix %d issues?" % len(ticked))
            counts = {}
            for i in ticked:
                action = health_fix.FIX_ACTIONS[i["fix"]["kind"]]
                counts[action] = counts.get(action, 0) + 1
            lines = [(" \u00b7 ".join("%s %d" % kv for kv in sorted(counts.items())), C["drop"]),
                     ("each game list is backed up first (.bak-fix)", C["fg"]),
                     ("hidden rows leave the menu; nothing is deleted", C["fg"])]
            if unticked:
                lines.append(("%d unticked \u2014 left as they are" % unticked, C["muted"]))
            prompt = "A fix \u00b7 B back"
        # The two buttons of a destructive question belong ON the question, not in a footer that no
        # longer lists controls (item 27) \u2014 this is the one screen where not seeing them is unsafe.
        lines.append((prompt, C["fg"]))
        self.draw_lines(lines, ROWS_Y0 + 3 * ROW_H)

    def draw_done(self):
        st = self.state
        rec = st["round_record"]
        if st["job"] == "delete":
            self.header("Deleted %d games" % len(rec["deleted"]), "freed %s" % library.human_bytes(rec["bytes"]))
            lines = [("menu rows %d \u00b7 artwork %d \u00b7 saves & discs %d" % (
                rec["rows"], len(rec["media"]), len(rec["companions"])), C["fg"])]
            if rec["untouched"]:
                lines.append(("stopped with B — %d not deleted, still tagged" % len(rec["untouched"]),
                              C["drop"]))
            if rec["absent"]:
                lines.append(("%d not found \u2014 still tagged" % len(rec["absent"]), C["muted"]))
            if rec["skipped"]:
                lines.append(("%d folder games skipped \u2014 delete on the PC" % len(rec["skipped"]), C["muted"]))
            if rec["error"]:
                lines.append((self.clip_text("error: " + rec["error"], SIZE_ROW, WIDTH - 32), C["drop"]))
            if rec["problems"]:
                lines.append(("%d menu-file problems \u2014 see app.log" % len(rec["problems"]), C["drop"]))
            changed = bool(rec["deleted"])
        else:
            changed_n = len(rec["hidden"]) + len(rec["removed"]) + len(rec["restored"])
            self.header("Fixed %d issues" % changed_n)
            lines = [("hidden %d \u00b7 dead rows removed %d \u00b7 lists restored %d" % (
                len(rec["hidden"]), len(rec["removed"]), len(rec["restored"])), C["fg"])]
            if rec["unchanged"]:
                lines.append(("%d already fine \u2014 nothing to change" % len(rec["unchanged"]), C["muted"]))
            if rec["errors"]:
                lines.append(("%d errors \u2014 see app.log" % len(rec["errors"]), C["drop"]))
            changed = changed_n > 0
        if changed:
            lines.append(("EmulationStation restarts when you exit JSM", C["muted"]))
        lines.append(("A  back home", C["fg"]))  # the only way off this screen: say it on it
        self.draw_lines(lines, ROWS_Y0 + 2 * ROW_H)
