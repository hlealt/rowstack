"""JSM's v2 game actions and popups (SPEC.md § v2): the L1 tag cycle, the L2 collections popup with the
R1/R2 quick collections, the filter's tag tick list, the letter picker, and the Select help overlay.

`PopupsMixin` needs the App's state/stack, `visible_games`, `set_notice`, `go_back`, `move_cursor`,
the drawing helpers, `marks`, `presets`, `save_prefs`, `root` and `app_dir`. Collections are only
STAGED here (`es_collections.stage`); they reach EmulationStation when JSM exits. Python 3.7.
"""
import os
import re
import time

import sdl2

import es_collections
import library
import rows
import settings
from ui_gpage import row_ink, search_value
from ui_theme import (C, FOOTER_Y0, HEADER_Y1, HEIGHT, PANEL_ROW_H, SIZE_ROW, SIZE_SMALL, SIZE_TITLE,
                      TAG_ICONS, WIDTH, lit_ink, picture_show, visible_window, wrap_pixels)

TEXT_KEYS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-&'.!")
TEXT_COLS = 10
TEXT_MAX = 32
# The four keys that are not a character (owner ask 2026-09-14: the keyboard had no way to choose
# upper or lower case and no visible way to say "done" - Start did it, which nothing on screen
# said). They sit in the grid's last row, so the D-pad reaches them like any letter.
# W3 (owner ruling 2026-09-14): a fifth action, EXIT - leave the keyboard and throw the typed
# text away. B erases ONE character, so getting out of a long typed string meant holding B down,
# and Start+Select (the only other way out) was deleted the same day: the screen was a trap.
TEXT_ACTIONS = ("case", "space", "del", "ok", "exit")
# `case` cycles these: Auto capitalises each word (what the keyboard always did), then locked
# upper, then locked lower. The label on the key IS the current mode.
TEXT_CASES = ("auto", "upper", "lower")
TEXT_CASE_LABELS = {"auto": "Aa", "upper": "AB", "lower": "ab"}
TEXT_ACTION_LABELS = {"space": "SPC", "del": "DEL", "ok": "OK", "exit": "EXIT"}
NEW_COLLECTION = "+ New collection…"
# The icon picker: rows.PICKABLE_ICONS (20 objects, then 60 character pictures) in pages of 20,
# laid out 5 across, 4 down. The cursor moves over the WHOLE list, so the D-pad flows from one page
# into the next; L1/R1 jump a page. The page shown is always the one holding the cursor.
ICON_COLS = 5
ICON_PAGE = 20
# The stick hotkeys (owner 2026-09-14). One press of a stick does ONE thing to the game under
# the cursor, and what that thing is comes out of prefs - so the owner can set "left stick tags
# this for deletion" or "right stick drops it in my Shooters list" and never open a popup again.
HOTKEY_BUTTONS = ("L3", "R3")
HOTKEY_LABELS = {"L3": "Left stick", "R3": "Right stick"}
FAVORITES_ROW = "Favorites"  # colls popup, top row (item 17: its tick box already says favourite or not)
TRIGGER_ON, TRIGGER_OFF = 16000, 8000
PANEL_W, PANEL_H = 460, 360
PANEL_ROWS = 11

# Item 27 — THE per-screen control list, one entry per screen, and the only one. The screens used to
# say the same things twice (a legend string composed in the draw function, plus these lines), which
# is exactly how the two drift; the footer now carries a single fixed hint and every control a screen
# has is written here. `app.py`'s selftest fails if a screen `draw()` can put up has no entry.
# Anything a legend said that was INFORMATION rather than a control (a lock, a count) moved into the
# screen itself — a header's right-hand text or a line under the list — not into this dict.
HELP = {
    "rows": [
        "Left / Right  move along the row (wraps)",
        "Up / Down  change row: Genres, Collections, Consoles, System",
        "L1 / R1  previous / next maker (Consoles row only)",
        "A  open the card under the cursor",
        "Start  this menu",
    ],
    "menu": [
        "Up / Down  move    A  choose    B or Start  close",
        "The right half is the buttons of the screen underneath.",
    ],
    "hotkey": [
        "What ONE press of that stick does to the game under the cursor.",
        "Up / Down  move    A  set it (A on 'Nothing' clears it)    B  back",
        "A tag press removes the tag again if the game already carries it.",
    ],
    "rows:manage_pick": [
        "Which collection to work on. Favorites, Last played and All games are",
        "EmulationStation's own and are not listed.",
        "Up / Down  move    A  open it (name, picture, remove)    B  back to the rows screen",
    ],
    "section": [
        "Up / Down  move (wraps)    Left / Right  change a value",
        "A  flip a switch, open an app, or step into a folder",
        "On an Emulators row A opens the list: ● is in use, one line says default",
        "B  back one folder, or back to the rows screen",
    ],
    # One line per entry: eleven wrapped lines no longer fit the panel (they ran over its bottom).
    "gpage": [
        "A  play the game    B  back",
        "D-pad  move · scroll the text",
        "L1 / R1  jump: letter / year / ten",
        "L2  next tag, then none",
        "R2  collections and favourite",
        "Y  filters",
        "X  sort",
        "Start  this menu",
        "Sticks  your two hotkeys",
        "Tags  delete · broken · rescrape",
        "Tags  image · description · category",
        "A tag shows as a coloured badge on the game; delete is the loud red one."
    ],
    "gfilters": [
        "D-pad up/down  move · left/right  change the value in place",
        "A  open every option for that field; A on 'Clear filters' resets them all",
        "A on Search  opens the letter keyboard: type part of a name, OK or Start applies it",
        "Y or B  close",
        "A page opened from a row keeps that row locked — a lock is not offered as a filter.",
    ],
    "gsort": [
        "D-pad up/down  move",
        "A  picks a sort and closes; A on 'Favorites on top' flips it without closing",
        "X or B  close",
    ],
    "gfilteropts": [
        "Every option for one filter field, the current one marked ●.",
        "D-pad up/down  move · L1/R1  a page at a time    A  pick it and close    B  close, unchanged",
    ],
    "consoles": ["Every system on the card, biggest first. A opens its games.",
                 "The red number is the space the games tagged delete would free."],
    "dup": ["The same game on more than one system. Tag the extra copies delete (L2)",
            "and keep the one on the faster system.",
            "D-pad up/down  move    A  show every copy of this game    B  back"],
    "health_h1": ["Pick the checks with A, Start runs them. Every run saves a report you",
                  "can browse later in Reports. Health only reads; Fix asks first.",
                  "D-pad up/down  move    A  turn a check on/off    Start  run    B  back"],
    "health_h2": ["The run's results. X fixes the three kinds Health can fix, after a confirm.",
                  "Never Fix dead rows with a card out: every row on that card reads as dead.",
                  "A  run again    X  fix what can be fixed    B  back to the check list"],
    "reports": ["Past Health runs, newest first. +new / −fixed compares with the run before.",
                "D-pad up/down  move    A  open the run's problems by kind    B  home"],
    "report_kinds": ["One row per kind of problem. A ▶ row opens the Library list, where",
                     "L1/L2/R1/R2 work; the others open a plain list.",
                     "D-pad up/down  move    A  open    B  back"],
    "report_items": ["Problems that are not a game on this card (files, folders, systems).",
                     "D-pad up/down  move    B  back"],
    "del_ask": ["Delete every game tagged delete, or choose from the list first.",
                "Deletes the game, its saves, artwork and menu row from the card —",
                "the PC library keeps its copy.",
                "D-pad up/down  move    A  choose this    B  back"],
    "pick": ["The tick list: only ticked rows are acted on.",
             "D-pad up/down  move    A  tick / untick    X  tick or untick all",
             "Start  go on with the ticked ones    B  back"],
    "confirm": ["The last stop before anything changes. Nothing has happened yet.",
                "A  go ahead    B  back, nothing changed"],
    "done": ["What the round actually did. A  back to the rows screen."],
    "filter": ["A changes or opens a field. Search and genre narrow the list; tag opens a",
               "tick list - several tags at once, a game shows when it carries any of them.",
               "'Clear all filters' at the bottom (or X) resets every field."],
    "tagfilter": ["Tick every tag you want to see; a game shows when it carries any ticked tag.",
                  "'no tag at all' shows untagged games. X clears, B goes back to the filter."],
    "colls": ["A puts the game in or out of a collection. X twice / Y twice = every game",
              "in the list. R1 or R2 on a row makes it that button's quick collection.",
              "Changes are saved when you turn off or restart the console.",
              "D-pad up/down  move    B  close"],
    "text": ["D-pad moves, A types, X space, B deletes (B on empty cancels), Start done.",
             "Last row: Aa/AB/ab sets the case, SPC space, DEL delete, OK done, EXIT leaves.",
             "EXIT throws the typed text away and saves nothing."],
    "colledit": ["A opens the row under the cursor: the name goes to the keyboard, the",
                 "picture to the picker. The new name is saved when you turn off or restart.",
                 "D-pad up/down  move    B or Start  close"],
    "icons": ["A picks the highlighted picture for this collection.",
              "D-pad moves    L1 / R1  previous / next page    B  back without changing it"],
    "saver": ["The Picture show. Select ends it and puts you back where you were.",
              "Left / Right: the picture before, or the next one. Other buttons do nothing.",
              "Select opens it from any screen - that is the only way in (owner ruling D50).",
              "The screen stays lit while it runs - it is for looking at, not for idling."],
    "album": ["One picture album, picture by picture, in order.",
              "Left / Right: the previous or next picture (it wraps round).",
              "B: back to the list of albums. Which albums Select shows is chosen there, with A.",
              "Albums are folders of pictures added from the computer."],
}


def trigger_event(value, was_held):
    """(pressed, released) for a trigger axis reading; hysteresis makes a held trigger one press."""
    if not was_held and value >= TRIGGER_ON:
        return True, False
    if was_held and value <= TRIGGER_OFF:
        return False, True
    return False, False


def smart_case(value, key, mode="auto"):
    """The character a key press types. `upper`/`lower` are the owner's explicit choice on the
    case key; `auto` is the old behaviour - a capital at the start of each word, lower case
    elsewhere. A key that is not a letter is unaffected by all three."""
    if not key.isalpha():
        return key
    if mode == "upper":
        return key.upper()
    if mode == "lower":
        return key.lower()
    return key.upper() if (not value or value.endswith(" ")) else key.lower()



def control_parts(line):
    """One HELP line -> [(buttons or None, what they do)]. A line pairs a button name with what it
    does, the two separated by TWO spaces, and may carry several pairs separated by three or more:
    "Up / Down  move    A  choose" is two pairs. A line with no such gap is prose and gets no box."""
    out = []
    for segment in re.split(r"\s{3,}", line.strip()):
        if not segment:
            continue
        bits = re.split(r"\s{2,}", segment, 1)
        out.append((bits[0], bits[1]) if len(bits) == 2 else (None, segment))
    return out


def hotkey_options(collection_names):
    """Every action a stick can be set to: nothing, one per tag, the favourites flag, then one per
    collection. The first element of each pair is what goes into prefs.json."""
    out = [(None, "Nothing")]
    # Worded exactly as `hotkey_label()` words the same value, so the option you pick here and the
    # value the Start menu shows afterwards read identically - they were "Tag: delete" and
    # "Delete tag" for a moment on 2026-09-16, which is two spellings of one thing.
    out += [("tag:" + t, t.capitalize() + " tag") for t in library.TAGS]
    out += [("favorites", "Favorites")]
    out += [("collection:" + n, "Collection: " + n) for n in collection_names]
    return out


# W2 - the screen saver (owner ruling 2026-09-14). EmulationStation's own screensaver cannot be
# triggered from Row Stack: it runs on ES's idle timer inside ES's own drawing loop, and Row Stack
# holds the screen as its child while ES is suspended (evidence: out/rows-chrome.md section b). So
# Row Stack draws its own - a black screen with the unicorn already on the sprite sheet drifting
# over it. The two periods are seconds for a full there-and-back on each axis; being different (and
# not multiples) is what keeps the path from retracing the same diagonal.
SAVER_PERIOD_X, SAVER_PERIOD_Y = 37.0, 53.0
# What drifts is the WORDMARK, not the unicorn (owner ruling 2026-09-14, second pass). The sprite
# sheet's frames are a "LOADING" card and the unicorn's arms wrap AROUND the progress bar, so no
# crop separates them: a colour-changing brick rode along beside the unicorn and read as a stuck
# console - the exact thing cropping the caption was meant to avoid. The wordmark is already drawn
# letter by letter in the live skin's own typeface and band colours, so this costs no asset, no
# keying and no new drawing code.
SAVER_DIM = 70           # black laid over the mark: enough to read as a saver, not so much that it
                         # looks like the blank screen the redraw flag once caused (owner, same day)


def saver_pos(t, span, period):
    """Where the sprite sits on ONE axis at `t` seconds: a triangle wave 0 -> span -> 0, so it
    drifts and turns around at each edge. Two multiplications and a modulo - no per-frame state,
    nothing cached, nothing to invalidate."""
    if span <= 0:
        return 0
    phase = (t % (2 * period)) / period
    return int(span * (phase if phase <= 1 else 2 - phase))


def hotkey_label(value):
    """What a stick is SET TO, as it reads in a right-hand value column. A tag reads "Delete tag",
    not "Tag: delete" (owner ruling 2026-09-16): the menu row already says "Left stick" on its own
    left, and a second colon made the whole line read as a sub-menu named after the stick."""
    if not value:
        return "not set"
    if value == "favorites":
        return "Favorites"
    kind, _, rest = value.partition(":")
    return (rest.capitalize() + " tag") if kind == "tag" else rest


class PopupsMixin(object):
    # -- shared: the list a bulk action applies to, and the press-twice guard --
    def shown_games(self):
        return self.visible_games() if self.state.get("games_list") is not None else []

    def bulk_armed(self, button, row):
        """True on the second press of `button` on the same row; the first press arms it."""
        st = self.state
        if st.get("pop_armed") == (button, row):
            st["pop_armed"] = None
            return True
        st["pop_armed"] = (button, row)
        return False

    def enter_popup(self, screen, game):
        st = self.state
        under = st["screen"]
        st["stack"].append(dict(st))
        st["pop_under"] = under
        st["pop_game"] = game
        st["pop_armed"] = None
        st["cursor"][screen] = 0
        st["screen"] = screen

    def draw_under(self):
        self.draw_gpage(dim=True)

    # -- L1: one tag per game, each press moves to the next (owner ruling 2026-09-13) --
    def cycle_tag(self, game):
        self.marks, tag = library.cycle_tag(self.app_dir, self.marks, game["id"])
        self._marks_version += 1
        self.set_notice("Tag: %s" % tag if tag else "Tag cleared", C["drop"] if tag == "delete" else None)

    # -- filter › tag: tick any number of tags; the list shows games carrying ANY of them --
    def handle_tagfilter(self, name):
        st = self.state
        options = library.TAGS + ("untagged",)
        c = st["cursor"]["tagfilter"]
        chosen = st["filter"]["tag"]
        if name == "UP":
            self.move_cursor("tagfilter", -1, len(options))
        elif name == "DOWN":
            self.move_cursor("tagfilter", 1, len(options))
        elif name == "A":
            st["filter"]["tag"] = [t for t in options if (t in chosen) != (t == options[c])]
        elif name == "X":
            st["filter"]["tag"] = []
        elif name == "B":
            self.save_prefs()
            self.go_back()

    def draw_tagfilter(self):
        st = self.state
        options = library.TAGS + ("untagged",)
        x, y0 = self.draw_sticker_panel(PANEL_W, len(options) * PANEL_ROW_H + 70, "Show games tagged")
        y = y0 + 56
        for i, tag in enumerate(options):
            label = "no tag at all" if tag == "untagged" else "%s  %s" % (TAG_ICONS[tag][0], tag)
            self.panel_row(x, y, i == st["cursor"]["tagfilter"], tag in st["filter"]["tag"], label,
                           C[TAG_ICONS[tag][1]] if tag in TAG_ICONS else C["tag"])
            y += PANEL_ROW_H

    def panel_row(self, x, y, active, ticked, label, tick_color):
        if active:
            self.surface("row", x, y, PANEL_W, PANEL_ROW_H)
        self.draw_text("☑" if ticked else "☐", x + 12, y + 1, SIZE_ROW,
                       row_ink(active, tick_color if ticked else C["muted"]))
        self.draw_text(self.clip_text(label, SIZE_ROW, PANEL_W - 140), x + 40, y + 1, SIZE_ROW, row_ink(active, C["fg"]))

    # -- L2 collections, R1/R2 quick collections --
    def coll_members(self):
        if self._coll_cache is None:
            self._coll_cache = es_collections.current(self.app_dir)
        return self._coll_cache

    def coll_rows(self):
        return [FAVORITES_ROW] + sorted(self.coll_members(), key=lambda n: n.casefold()) + [NEW_COLLECTION]

    def _sorted_coll_names(self):
        """Collection names sorted once per `_coll_version` bump, not once per game per frame -
        `game_collections` used to re-sort every collection name for every game on screen, every
        frame (out/perf-frame.md). Invalidated with the version marker every membership/creation
        change already bumps (`set_membership`, the Favorites/A-button toggles, new-collection) -
        no new marker needed."""
        version = self._coll_version
        if getattr(self, "_coll_sorted_version", None) != version:
            self._coll_sorted_cache = sorted(self.coll_members(), key=lambda n: n.casefold())
            self._coll_sorted_version = version
        return self._coll_sorted_cache

    def game_collections(self, game):
        path = es_collections.game_path(self.root, game["id"])
        members = self.coll_members()
        return [n for n in self._sorted_coll_names() if path in members[n]]

    def set_membership(self, name, games, on):
        ops = es_collections.membership_ops(
            self.coll_members(), name, [es_collections.game_path(self.root, g["id"]) for g in games], on)
        if ops:
            es_collections.stage(self.app_dir, ops)
            self._coll_cache = None
            self._coll_version += 1
        return len(ops)

    def toggle_membership(self, name, game):
        on = es_collections.game_path(self.root, game["id"]) not in self.coll_members().get(name, [])
        self.set_membership(name, [game], on)
        self.set_notice("%s %s" % ("Added to" if on else "Removed from", name))

    def quick_collection(self, button, game):
        name = self.presets.get(button)
        if not name:
            self.set_notice("No %s collection yet: press L2, then %s on a collection" % (button, button))
        elif name not in self.coll_members():
            self.set_notice("%s collection '%s' is gone: set it again in L2" % (button, name))
        else:
            self.toggle_membership(name, game)

    def handle_colls(self, name):
        st = self.state
        rows = self.coll_rows()
        c = min(st["cursor"]["colls"], len(rows) - 1)
        row = rows[c]
        if name == "UP":
            self.move_cursor("colls", -1, len(rows))
        elif name == "DOWN":
            self.move_cursor("colls", 1, len(rows))
        elif name == "A":
            if row == NEW_COLLECTION:
                self.enter_text("newcoll", "")
            elif row == FAVORITES_ROW:
                game = st["pop_game"]
                game["favorite"] = not game.get("favorite")
                es_collections.stage(self.app_dir, [
                    {"op": "favorite", "game": game["id"], "on": game["favorite"]}])
                self._coll_version += 1
                self.set_notice("Favorited" if game["favorite"] else "Unfavorited")
            else:
                self.toggle_membership(row, st["pop_game"])
        elif name in ("X", "Y") and row not in (NEW_COLLECTION, FAVORITES_ROW):
            shown = self.shown_games()
            if not self.bulk_armed(name, c):
                self.set_notice("%s again: %s all %d shown %s '%s'" % (
                    name, "add" if name == "X" else "remove", len(shown), "to" if name == "X" else "from", row))
                return
            n = self.set_membership(row, shown, name == "X")
            self.set_notice("%d games %s '%s'" % (n, "added to" if name == "X" else "removed from", row))
        elif name in ("R1", "R2") and row not in (NEW_COLLECTION, FAVORITES_ROW):
            self.presets[name] = None if self.presets.get(name) == row else row
            self.save_prefs()
            self.set_notice("%s: %s" % (name, self.presets[name] or "no collection"))
        elif name == "B":
            self.go_back()
        if name not in ("X", "Y"):
            st["pop_armed"] = None

    def draw_colls(self):
        st = self.state
        self.draw_under()
        game = st["pop_game"]
        rows = self.coll_rows()
        members = self.coll_members()
        path = es_collections.game_path(self.root, game["id"])
        x, y0 = self.draw_sticker_panel(PANEL_W, PANEL_H, "Collections")
        self.draw_text(self.clip_text(game["name"], SIZE_SMALL, PANEL_W - 180), x + 172, y0 + 12, SIZE_SMALL, C["muted"])
        c = min(st["cursor"]["colls"], len(rows) - 1)
        top, bottom = visible_window(c, len(rows), PANEL_ROWS)
        y = y0 + 56
        for i in range(top, bottom):
            row = rows[i]
            active = i == c
            if row == NEW_COLLECTION:
                if active:
                    self.surface("row", x, y, PANEL_W, PANEL_ROW_H)
                self.draw_text(row, x + 40, y + 1, SIZE_ROW, row_ink(active, C["tag"]))
            elif row == FAVORITES_ROW:
                self.panel_row(x, y, active, bool(game.get("favorite")), row, C["tag"])
            else:
                self.panel_row(x, y, active, path in members[row], row, C["ok"])
                badge = " ".join(b for b in ("R1", "R2") if self.presets.get(b) == row)
                right = "%s  %d" % (badge, len(members[row])) if badge else str(len(members[row]))
                self.draw_right(right, x + PANEL_W - 12, y + 3, SIZE_SMALL,
                                row_ink(active, C["tag"] if badge else C["muted"]))
            y += PANEL_ROW_H

    # -- letter picker: search text and new collection names --
    def enter_text(self, purpose, value):
        st = self.state
        st["stack"].append(dict(st))
        st["text_purpose"] = purpose
        st["text_value"] = value
        st["cursor"]["text"] = 0
        st.setdefault("text_case", "auto")
        st["screen"] = "text"

    def text_key(self, i):
        """Grid slot `i` -> the character it types, or ("action", name) for the last row's four."""
        if i < len(TEXT_KEYS):
            return TEXT_KEYS[i]
        return ("action", TEXT_ACTIONS[i - len(TEXT_KEYS)])

    def type_char(self, ch):
        st = self.state
        if len(st["text_value"]) < TEXT_MAX:
            st["text_value"] += smart_case(st["text_value"], ch, st.get("text_case", "auto"))

    def type_space(self):
        st = self.state
        if st["text_value"] and not st["text_value"].endswith(" ") and len(st["text_value"]) < TEXT_MAX:
            st["text_value"] += " "

    def handle_text(self, name):
        st = self.state
        c = st["cursor"]["text"]
        n = len(TEXT_KEYS) + len(TEXT_ACTIONS)
        if name == "LEFT":
            st["cursor"]["text"] = max(0, c - 1)
        elif name == "RIGHT":
            st["cursor"]["text"] = min(n - 1, c + 1)
        elif name == "UP" and c >= TEXT_COLS:
            st["cursor"]["text"] = c - TEXT_COLS
        elif name == "DOWN" and c // TEXT_COLS < (n - 1) // TEXT_COLS:
            st["cursor"]["text"] = min(n - 1, c + TEXT_COLS)
        elif name == "A":
            key = self.text_key(c)
            if key == ("action", "case"):
                cases = TEXT_CASES
                st["text_case"] = cases[(cases.index(st.get("text_case", "auto")) + 1) % len(cases)]
            elif key == ("action", "space"):
                self.type_space()
            elif key == ("action", "del"):
                st["text_value"] = st["text_value"][:-1]
            elif key == ("action", "ok"):
                self.finish_text()
            elif key == ("action", "exit"):
                # W3: go_back() restores the snapshot enter_text pushed, so the typed value goes
                # with it. Nothing is staged: finish_text (and its es_collections.stage) is the
                # ONLY path to disk, and this branch does not touch it.
                self.go_back()
            else:
                self.type_char(key)
        elif name == "X":
            self.type_space()
        elif name == "B":
            if st["text_value"]:
                st["text_value"] = st["text_value"][:-1]
            else:
                self.go_back()
        elif name == "START":
            self.finish_text()

    def finish_text(self):
        st = self.state
        value = st["text_value"].strip()
        purpose = st["text_purpose"]
        if purpose == "search":
            # the Search row of a games page's Filters sheet (ui_gpage.FILTERS): go_back lands on
            # that sheet, and `gfilter` is the page's own choice (CARRIED_BACK) - never saved to prefs
            self.go_back()
            st = self.state
            st["gfilter"]["search"] = search_value(value)
            st["cursor"]["gpage"] = 0
            st["desc_scroll"] = 0
            return
        existing = self.coll_members()
        if purpose == "rename":
            # renaming to the name it already has is not an error, it is a no-op
            if value == st.get("coll_edit"):
                self.go_back()
                return
            if not es_collections.valid_name(value, existing):
                self.set_notice("Name taken, empty, or has / \\" if value else "Type a name first")
                return
            self.rename_collection(st["coll_edit"], value)
            self.go_back()
            self.set_notice("Renamed to '%s' (saved when you turn off or restart)" % value)
            return
        if not es_collections.valid_name(value, existing):
            self.set_notice("Name taken, empty, or has / \\" if value else "Type a name first")
            return
        # Name first, THEN the picture (owner 2026-09-14): the picker is what actually creates the
        # collection, so B on it comes back HERE with the typed name still on screen.
        self.enter_icons(value, "create")

    def draw_behind(self):
        """Draws the screen this modal is sitting on. `draw_games` was JSM's name for it and no
        longer exists in this copy (it is `draw_gpage` now) - and these panels are also reachable
        from the rows screen, which has no games page behind it at all. A panel opened from the
        keyboard (the icon picker, during New collection) looks PAST it: the keyboard is itself a
        panel, so drawing it here would stack two frames and two scrims."""
        behind = [s for s in self.state["stack"] if s["screen"] not in ("text", "menu", "colledit")]
        if behind and behind[-1]["screen"] == "rows":
            self.draw_rows()
        else:
            self.draw_gpage(dim=True)

    def draw_text_picker(self):
        st = self.state
        self.draw_behind()
        purpose = st["text_purpose"]
        titles = {"search": "Search", "rename": "Rename collection"}
        x, y0 = self.draw_sticker_panel(PANEL_W + 60, PANEL_H, titles.get(purpose, "New collection"))
        w = PANEL_W + 60
        # a sunken field, so it takes the skin's `inset` corners like every other well
        self.rounded_rect(x + 16, y0 + 58, w - 32, 34, C["bg"],
                          radius=self.role_shape("inset")[0])
        self.draw_text(st["text_value"] + "_", x + 24, y0 + 63, SIZE_ROW, C["fg"])
        cell = (w - 32) // TEXT_COLS
        mode = st.get("text_case", "auto")
        for i in range(len(TEXT_KEYS) + len(TEXT_ACTIONS)):
            cx = x + 16 + (i % TEXT_COLS) * cell
            cy = y0 + 106 + (i // TEXT_COLS) * 40
            active = i == st["cursor"]["text"]
            key = self.text_key(i)
            if isinstance(key, tuple):
                action = key[1]
                label = TEXT_CASE_LABELS[mode] if action == "case" else TEXT_ACTION_LABELS[action]
                size, ink = SIZE_SMALL, C["tag"]
            else:
                # the key shows the letter it will actually type, so the case mode is visible
                # before the first press, not only after it
                label, size, ink = (key.lower() if mode == "lower" else key), SIZE_ROW, C["fg"]
            if active:
                self.surface("row", cx + 2, cy, cell - 4, 34)
            self.draw_centered(label, cx + cell // 2, cy + (6 if size == SIZE_ROW else 9), size,
                               row_ink(active, ink))
        if purpose == "search":
            # the live count (owner ask 2026-11-08), in the panel's empty band under the key grid:
            # the 14 px between the field and the first key row cannot hold a line
            grid_rows = (len(TEXT_KEYS) + len(TEXT_ACTIONS) + TEXT_COLS - 1) // TEXT_COLS
            self.draw_text("%d of %d games" % (self.search_count(st["text_value"]), len(st["games_list"])),
                           x + 24, y0 + 106 + grid_rows * 40 + 6, SIZE_SMALL, C["muted"])

    # -- the controls menu: Start on any screen, item 27 (Select opens the Picture show instead,
    # owner ruling D39, 2026-09-15) --
    # -- Start: the Row Stack menu (owner 2026-09-14) --------------------------------------
    def enter_menu(self):
        st = self.state
        st["stack"].append(dict(st))
        st["menu_under"] = st["screen"]
        st["cursor"]["menu"] = 0
        st["screen"] = "menu"

    def menu_rows(self):
        """[(key, label, value)] for the menu. `value` is the right-hand column a SETTINGS row
        carries - only the two stick rows have one; every other row's is "" and nothing is drawn at
        the right. "Surprise me" exists only over a games page - it is the job Start used to do
        there, and it would do nothing anywhere else."""
        rows = []
        if self.state.get("menu_under") == "gpage":
            rows.append(("surprise", "Surprise me \u2014 a random game", ""))
        if self.editable_collection():
            rows.append(("editcoll", "Edit collection \u2014 name, picture, remove", ""))
        # A stick row is a SETTING: its name on the left, what it is set to on the right - the
        # shape every settings card row already has (owner ruling 2026-09-16). It used to be one
        # string, "Left stick: Tag: delete", which read as a sub-menu called "Left stick" holding
        # something called "Tag", not as a setting with a current value.
        for button in HOTKEY_BUTTONS:
            rows.append(("set:" + button, HOTKEY_LABELS[button],
                         hotkey_label(self.presets.get(button))))
        # No Picture show row (owner ruling D50, 2026-09-16): the show is reached by SELECT alone,
        # from every screen. The screen and all its machinery stay - only this row went.
        # No Exit row (owner ruling 2026-09-15): the console boots on Row Stack and stops on it -
        # leaving is Turn off or Restart, which live HERE (owner ruling the same night), each behind
        # the same Yes/No confirm the System row uses. Restart Row Stack joined them 2026-09-16 and
        # comes first - it is the lightest of the three, the console stays on.
        rows.extend(("power:" + item["key"], item["name"], "") for item in settings.POWER_ITEMS)
        return rows

    def handle_menu(self, name):
        st = self.state
        if self.handle_pending_confirm(name):
            return
        rows = self.menu_rows()
        c = min(st["cursor"]["menu"], len(rows) - 1)
        if name == "UP":
            self.move_cursor("menu", -1, len(rows))
        elif name == "DOWN":
            self.move_cursor("menu", 1, len(rows))
        elif name == "A":
            key = rows[c][0]
            if key == "surprise":
                self.go_back()
                self.gpage_surprise()
            elif key == "editcoll":
                name = self.editable_collection()
                self.go_back()        # close the menu first: the editor replaces it, not stacks
                if name:
                    self.enter_colledit(name)
            elif key.startswith("set:"):
                self.enter_hotkey(key[4:])
            elif key.startswith("power:"):
                self._activate_section_item(
                    next(i for i in settings.POWER_ITEMS if "power:" + i["key"] == key))
        # B and Start close; SELECT no longer does (owner ruling D39, 2026-09-15) - it opens the
        # Picture show from every screen, this menu included, and `App.handle` takes it first.
        elif name in ("B", "START"):
            self.go_back()

    def draw_menu(self):
        st = self.state
        under = st.get("menu_under") or "rows"
        self.header("")
        if st.get("section_confirm"):
            self._draw_section_confirm(st["section_confirm"])
            return
        panel_h = FOOTER_Y0 - HEADER_Y1 - 16
        x, y0 = self.draw_sticker_panel(WIDTH - 40, panel_h, "Menu")
        inner_w = WIDTH - 40 - 16
        rows = self.menu_rows()
        c = min(st["cursor"]["menu"], len(rows) - 1)
        y = y0 + 52
        for i, row in enumerate(rows):
            active = i == c
            if active:
                self.surface("row", x + 8, y, inner_w, PANEL_ROW_H)
            label, value = row[1], row[2]
            # The value is drawn first so the name can be clipped against what is left of the row:
            # a long collection name never lands on top of "Right stick".
            value_w = self.draw_right(value, x + inner_w - 4, y + 3, SIZE_SMALL,
                                      row_ink(active, C["muted"])) if value else -16
            self.draw_text(self.clip_text(label, SIZE_ROW, inner_w - 40 - value_w), x + 20, y + 1,
                           SIZE_ROW, row_ink(active, C["fg"]))
            y += PANEL_ROW_H + 4
        # The controls sit BELOW the menu, behind their own rule and heading (owner 2026-09-14:
        # beside it, they read as an explanation OF the menu). Two columns, because the games
        # page's list does not fit in one.
        y += 8
        self.fill(x + 8, y, inner_w, 1, C["line"])
        # R6.1: raw `tag` on the panel body is 1.70:1 on slate - the ink is picked against the
        # ground it is drawn on, like every other label.
        self.draw_text("Buttons on the screen behind this menu", x + 10, y + 8, SIZE_SMALL,
                       lit_ink(C["tag"], self.surface_ground("raised"), 3.0))
        y += 32
        pairs = []
        for line in HELP.get(under, []):
            pairs.extend(control_parts(line))
        # owner 2026-12-24: Select opens the screen saver from every screen, so every menu says so
        if not any(b and b.startswith("Select") for b, _w in pairs):
            pairs.append(("Select", "screen saver"))
        limit = y0 + panel_h - 20
        per_col = max(1, (limit - y) // 22)
        # One column while the list fits in one - full width, nothing clipped. The games page's
        # list is the only one that needs two, and its lines are short enough for half a panel.
        col_w = inner_w // 2 if len(pairs) > per_col else inner_w
        for i, pair in enumerate(pairs[:per_col * 2]):
            cx = x + 10 + (col_w if i >= per_col else 0)
            self.draw_control_pair(cx, y + (i % per_col) * 22, col_w - 12, pair)

    # -- the collection editor and the icon picker (owner 2026-09-14) ---------------------
    def editable_collection(self):
        """The custom collection the owner is looking at, or None: the one a games page was opened
        from, or the Collections card under the cursor on the rows screen. EmulationStation's own
        three (Favorites, Last played, All games) are never editable - they have no file of ours to
        rename and their pictures are fixed."""
        st = self.state
        under = st.get("menu_under") or st.get("screen")
        name = None
        if under == "gpage":
            name = (st.get("lock") or {}).get("collection")
        elif under == "rows" and hasattr(self, "rows_data"):
            data = self.rows_data()
            rdata = data[st["row"]]
            items = rdata["items"]
            if rdata["key"] == "collections" and items:
                item = items[min(st["row_idx"][st["row"]], len(items) - 1)]
                if item["key"].startswith("custom:"):
                    name = item["name"]
        if not name or name.casefold() in es_collections.AUTO_COLLECTIONS:
            return None
        return name

    def rename_collection(self, old, new):
        """Stages the rename and moves everything else that was keyed on the OLD name: the picture,
        the two quick-collection buttons, the two stick hotkeys, and the title and lock of every
        screen still on the stack. Missing any one of them leaves a setting pointing at a
        collection that will not exist after the next exit."""
        es_collections.stage(self.app_dir, [{"op": "collection_rename", "name": old, "to": new}])
        self._coll_cache = None
        self._coll_version = getattr(self, "_coll_version", 0) + 1
        icons = getattr(self, "coll_icons", None)
        if icons is not None and old in icons:
            icons[new] = icons.pop(old)
        for button, value in list(getattr(self, "presets", {}).items()):
            if value == old:                             # R1/R2 hold a bare collection name
                self.presets[button] = new
            elif value == "collection:" + old:           # the sticks hold "collection:<name>"
                self.presets[button] = "collection:" + new
        self.save_prefs()
        self._retitle_collection(old, new)

    def _retitle_collection(self, old, new):
        """Every screen still on the stack is holding the old name - a games page's title and its
        collection lock, the editor's own subject. Without this, backing out of a renamed
        collection lands on a page titled after a collection that no longer exists."""
        def fix(state):
            if state.get("coll_edit") == old:
                state["coll_edit"] = new
            if state.get("games_title") == old:
                state["games_title"] = new
            lock = state.get("lock")
            # a NEW dict, never an in-place edit: a snapshot is a shallow copy, so several of them
            # share this one lock object and editing it would rewrite screens that never had it
            if isinstance(lock, dict) and lock.get("collection") == old:
                state["lock"] = dict(lock, collection=new)
        fix(self.state)
        for snapshot in self.state["stack"]:
            fix(snapshot)

    def enter_colledit(self, name):
        st = self.state
        st["stack"].append(dict(st))
        st["coll_edit"] = name
        st["cursor"]["colledit"] = 0
        st["screen"] = "colledit"

    def colledit_rows(self):
        """[(key, label, the value to draw)]. The picture row's value is None - the row draws the
        mark itself, because naming it ("gamepad") tells the owner nothing they can check.

        Removing lives HERE, not on a button of its own (owner ruling 2026-09-14): it is one of the
        things you do to a collection you have already picked, beside renaming it and changing its
        picture."""
        name = self.state.get("coll_edit") or ""
        return [("name", "Name", name), ("icon", "Picture", None),
                ("remove", "Remove this collection", None)]

    def handle_colledit(self, name):
        st = self.state
        # the confirm is a state OF this screen, not a screen of its own: the editor is reached
        # three ways (the Manage card, Start on a collection card, Start inside the collection) and
        # a sub-state travels with it, where a new screen would have needed its own way back out of
        # each one.
        if st.get("coll_confirm"):
            if name == "A":
                self.remove_collection(st["coll_edit"])
            elif name in ("B", "START"):
                st["coll_confirm"] = False
            return
        items = self.colledit_rows()
        if name == "UP":
            self.move_cursor("colledit", -1, len(items))
        elif name == "DOWN":
            self.move_cursor("colledit", 1, len(items))
        elif name == "A":
            key = items[min(st["cursor"]["colledit"], len(items) - 1)][0]
            if key == "name":
                self.enter_text("rename", st["coll_edit"])
            elif key == "icon":
                self.enter_icons(st["coll_edit"], "pick")
            else:
                st["coll_confirm"] = True
        elif name == "B":
            self.go_back()

    def remove_collection(self, name):
        """Stages the delete and leaves the editor - and any games page BEHIND it that was showing
        this collection, which would otherwise be a list titled after something that no longer
        exists. The games themselves are untouched; only the collection goes."""
        es_collections.stage(self.app_dir, [{"op": "collection_delete", "name": name}])
        self._coll_cache = None
        self._coll_version = getattr(self, "_coll_version", 0) + 1
        icons = getattr(self, "coll_icons", None)
        if icons is not None and name in icons:
            del icons[name]                      # its picture has nothing left to belong to
            self.save_prefs()
        self.state["coll_confirm"] = False
        # back to the rows screen: every other screen on the stack that named this collection is
        # now stale. go_back() on an empty stack lands on the rows screen by itself.
        while self.state["screen"] != "rows" and self.state["stack"]:
            self.go_back()
        if self.state["screen"] != "rows":
            self.enter_rows()
        self.set_notice("'%s' removed when you turn off or restart" % name)

    def draw_colledit(self):
        st = self.state
        self.draw_behind()
        self.header("")
        name = st.get("coll_edit", "")
        if st.get("coll_confirm"):
            x, y0 = self.draw_sticker_panel(PANEL_W + 60, 196, "Remove '%s'?" % name)
            lines = [("The collection goes; its games are untouched", C["drop"]),
                     ("removed when you turn off or restart", C["muted"]),
                     ("", C["muted"]),
                     ("A remove   \u00b7   B keep it", C["fg"])]
            y = y0 + 58
            for text, ink in lines:
                if text:
                    self.draw_text(text, x + 20, y, SIZE_ROW, ink)
                y += 30
            return
        w = PANEL_W + 60
        x, y0 = self.draw_sticker_panel(w, 286, "Edit '%s'" % name)
        inner_w = w - 16
        c = st["cursor"]["colledit"]
        y = y0 + 58
        row_h = max(PANEL_ROW_H, 56)      # the picture row is taller than a line of text
        for i, (key, label, value) in enumerate(self.colledit_rows()):
            active = i == c
            if active:
                self.surface("row", x + 8, y, inner_w, row_h)
            self.draw_text(label, x + 20, y + (row_h - SIZE_ROW) // 2 - 2, SIZE_ROW,
                           row_ink(active, C["drop"] if key == "remove" else C["muted"]))
            if value is not None:
                self.draw_text(self.clip_text(value, SIZE_ROW, inner_w - 160), x + 130,
                               y + (row_h - SIZE_ROW) // 2 - 2, SIZE_ROW, row_ink(active, C["fg"]))
            elif key == "icon":
                icon = getattr(self, "coll_icons", {}).get(name)
                tex = self.tile_texture(rows.collection_tile(icon))
                if tex:
                    pic_h = row_h - 8
                    sdl2.SDL_SetTextureAlphaMod(tex, 255)
                    sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None,
                                        sdl2.SDL_Rect(x + 130, y + 4, pic_h * 3 // 2, pic_h))
            y += row_h + 6
        self.draw_text("The new name is saved when you turn off or restart",
                       x + 20, y + 10, SIZE_SMALL, C["muted"])

    def enter_icons(self, name, purpose):
        """`purpose` is "pick" (change an existing collection's picture) or "create" (the last step
        of making one - A is what stages it)."""
        st = self.state
        st["stack"].append(dict(st))
        st["icon_coll"] = name
        st["icon_purpose"] = purpose
        current = getattr(self, "coll_icons", {}).get(name)
        keys = rows.PICKABLE_ICONS
        st["cursor"]["icons"] = keys.index(current) if current in keys else 0
        st["screen"] = "icons"

    def handle_icons(self, name):
        st = self.state
        keys = rows.PICKABLE_ICONS
        c = st["cursor"]["icons"]
        n = len(keys)
        if name == "LEFT":
            st["cursor"]["icons"] = (c - 1) % n
        elif name == "RIGHT":
            st["cursor"]["icons"] = (c + 1) % n
        elif name == "UP":
            st["cursor"]["icons"] = (c - ICON_COLS) % n
        elif name == "DOWN":
            st["cursor"]["icons"] = (c + ICON_COLS) % n
        elif name in ("L1", "R1"):
            st["cursor"]["icons"] = (c + (ICON_PAGE if name == "R1" else -ICON_PAGE)) % n
        elif name == "A":
            coll, icon = st["icon_coll"], keys[c]
            if st.get("icon_purpose") == "create":
                self.create_collection(coll, icon)
            else:
                self.set_collection_icon(coll, icon)
                self.go_back()
        elif name == "B":
            self.go_back()

    def set_collection_icon(self, name, icon):
        icons = getattr(self, "coll_icons", None)
        if icons is None:
            return
        icons[name] = icon
        self.save_prefs()

    def create_collection(self, name, icon):
        """The last step of New collection: stage it, remember its picture, and leave BOTH the
        picker and the keyboard behind - the flow started on the row or the games page, which is
        where it ends."""
        st = self.state
        # opened from a game's popup, the new collection gets that game (JSM's own behaviour);
        # opened from the Collections row's `new` card there is no game and it starts empty
        game = st.get("pop_game")
        ops = [{"op": "create", "name": name}]
        if game:
            ops.append({"op": "add", "name": name,
                        "path": es_collections.game_path(self.root, game["id"])})
        es_collections.stage(self.app_dir, ops)
        self._coll_cache = None
        self._coll_version = getattr(self, "_coll_version", 0) + 1
        self.set_collection_icon(name, icon)
        self.go_back()          # out of the picker
        self.go_back()          # out of the keyboard that opened it
        self.set_notice("Created '%s'%s (saved when you turn off or restart)"
                        % (name, " with this game" if game else ""))

    def draw_icons(self):
        st = self.state
        keys = rows.PICKABLE_ICONS
        c = st["cursor"]["icons"]
        first = c - c % ICON_PAGE
        self.draw_behind()
        self.header("")
        w = PANEL_W + 100
        x, y0 = self.draw_sticker_panel(w, 330, "Picture for '%s'" % st.get("icon_coll", ""))
        cell_w = (w - 32) // ICON_COLS
        cell_h = 62
        for i, key in enumerate(keys[first:first + ICON_PAGE], first):
            cx = x + 16 + (i % ICON_COLS) * cell_w
            cy = y0 + 54 + (i % ICON_PAGE // ICON_COLS) * cell_h
            self.surface("selected" if i == c else "raised", cx + 2, cy, cell_w - 4, cell_h - 6)
            tex = self.tile_texture(rows.collection_tile(key))
            if tex:
                pic_h = cell_h - 12
                pic_w = pic_h * 3 // 2
                sdl2.SDL_SetTextureAlphaMod(tex, 255 if i == c else 150)
                sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None,
                                    sdl2.SDL_Rect(cx + (cell_w - pic_w) // 2, cy + 1, pic_w, pic_h))
        pages = (len(keys) + ICON_PAGE - 1) // ICON_PAGE
        self.draw_text("Page %d of %d · L1/R1 page · A picks it · B keeps the one it has"
                       % (first // ICON_PAGE + 1, pages), x + 16,
                       y0 + 54 + 4 * cell_h + 4, SIZE_SMALL, C["muted"])

    def draw_control_pair(self, x, y, w, pair):
        """One button and what it does. The button name gets a small filled box of its own - that
        box is the whole point (owner 2026-09-14: "so people can easier identify the control they
        may be looking for"). A line with no button (plain advice) just runs the full width."""
        keys, text = pair
        tx = x
        if keys:
            box_w = min(w // 2, self.measure(keys, SIZE_SMALL) + 12)
            # a keycap: the skin's `inset` corners, like every other sunken box
            rad = self.role_shape("inset")[0]
            self.rounded_rect(x, y, box_w, 19, C["bg"], radius=rad)
            self.rounded_rect(x, y, box_w, 19, C["line"], radius=rad, px=1)
            self.draw_text(self.clip_text(keys, SIZE_SMALL, box_w - 10), x + 5, y + 1, SIZE_SMALL,
                           C["tag"])
            tx = x + box_w + 8
        self.draw_text(self.clip_text(text, SIZE_SMALL, w - (tx - x)), tx, y + 1, SIZE_SMALL,
                       C["muted"])

    # -- the stick hotkeys: pick the action once, then one press does it -------------------
    def enter_hotkey(self, button):
        st = self.state
        st["stack"].append(dict(st))
        st["hotkey_button"] = button
        st["cursor"]["hotkey"] = 0
        st["screen"] = "hotkey"

    def hotkey_rows(self):
        return hotkey_options(sorted(self.coll_members()))

    def handle_hotkey(self, name):
        st = self.state
        rows = self.hotkey_rows()
        c = min(st["cursor"]["hotkey"], len(rows) - 1)
        if name == "UP":
            self.move_cursor("hotkey", -1, len(rows))
        elif name == "DOWN":
            self.move_cursor("hotkey", 1, len(rows))
        elif name == "A":
            button = st.get("hotkey_button") or HOTKEY_BUTTONS[0]
            self.presets[button] = rows[c][0]
            self.save_prefs()
            self.set_notice("%s: %s" % (HOTKEY_LABELS[button], hotkey_label(rows[c][0])))
            self.go_back()
        # SELECT is not a close here either (owner ruling D39, 2026-09-15): it opens the Picture
        # show everywhere, and `App.handle` acts on it before this handler sees it.
        elif name in ("B", "START"):
            self.go_back()

    def draw_hotkey(self):
        st = self.state
        button = st.get("hotkey_button") or HOTKEY_BUTTONS[0]
        current = self.presets.get(button)
        rows = self.hotkey_rows()
        c = min(st["cursor"]["hotkey"], len(rows) - 1)
        # R5.3 said this header shows the chopped title (e.g. "Volume"). The owner ruled
        # 2026-09-16 to blank it instead, like the three R5.4 overlays: the panel right below
        # captions itself with the SAME HOTKEY_LABELS[button] string, so a title here printed
        # the same words twice, stacked - against R5.3's own goal of one header design.
        # Deliberate deviation from R5.3's text. Do not "restore" it to match the requirement.
        self.header("")
        x, y0 = self.draw_sticker_panel(PANEL_W, PANEL_H, HOTKEY_LABELS[button])
        self.draw_text("one press, on the game under the cursor", x + 12, y0 + 46, SIZE_SMALL,
                       C["muted"])
        top, bottom = visible_window(c, len(rows), PANEL_ROWS - 1)
        y = y0 + 72
        for i in range(top, bottom):
            value, label = rows[i]
            self.panel_row(x, y, i == c, value == current, label, C["ok"])
            y += PANEL_ROW_H

    def apply_hotkey(self, button):
        """One press of a stick. Every branch ends in a notice: a hotkey that silently did nothing
        is indistinguishable from a broken button."""
        value = self.presets.get(button)
        label = HOTKEY_LABELS.get(button, button)
        if not value:
            self.set_notice("%s does nothing yet \u2014 press Start to set it" % label)
            return
        game = self.current_game()
        if game is None:
            self.set_notice("%s works on a game \u2014 open a list first" % label)
            return
        if value == "favorites":
            game["favorite"] = not game.get("favorite")
            es_collections.stage(self.app_dir, [
                {"op": "favorite", "game": game["id"], "on": game["favorite"]}])
            self._coll_version += 1
            self.set_notice("Favorited" if game["favorite"] else "Unfavorited")
            return
        kind, _, rest = value.partition(":")
        if kind == "tag":
            self.marks, tag = library.set_tag(self.app_dir, self.marks, game["id"], rest)
            self._marks_version += 1
            self.set_notice(("Tagged %s" % rest) if tag else "Tag cleared",
                            C["drop"] if tag == "delete" else None)
        elif kind == "collection":
            if rest not in self.coll_members():
                self.set_notice("'%s' is gone \u2014 set %s again in Start" % (rest, label))
            else:
                self.toggle_membership(rest, game)


    # -- W2: the screen saver --
    def enter_saver(self):
        st = self.state
        st["stack"].append(dict(st))
        st["saver_t0"] = time.time()
        st["saver_show"] = picture_show()      # what this show has shown: nothing yet
        st["screen"] = "saver"

    def draw_saver(self):
        """A black screen with the ROW STACK wordmark drifting across it. No header, no other text:
        a dark panel is the whole point. `app.handle()` ends it on Select alone (owner ask 2026-12-24;
        Left and Right step through the pictures) and `go_back()` puts the screen underneath back
        exactly as it was.

        It drifted the sprite sheet's unicorn until 2026-09-14. The unicorn's arms wrap around the
        sheet's progress bar, so no crop separated them and a colour-changing brick rode along
        beside it (owner ruling: drop the unicorn here). The mark is drawn by `draw_wordmark`, which
        already renders it per letter in the live skin's typeface and band colours - so the saver
        follows every skin for free, and there is no asset to load, key or free."""
        self.fill(0, 0, WIDTH, HEIGHT, (0, 0, 0, 255))
        now = time.time()
        t = now - (self.state.get("saver_t0") or 0)
        # Owner ruling 2026-09-15: the splash pictures live HERE too. This screen was on its way out
        # until they gave it a reason to exist — it is the one surface with time to show a set,
        # where the loading screen has about six seconds and gets exactly one picture.
        # The wordmark is NOT drawn over a picture: the art is the point and a drifting mark on top
        # of it is clutter. With no pictures installed the mark still drifts, unchanged.
        if self.saver_picture(self.state["saver_show"], now):
            return
        w = self.wordmark_width()
        h = self.text("R", SIZE_TITLE, C["fg"])[2]      # the mark's own line height, cached
        x = saver_pos(t, WIDTH - w, SAVER_PERIOD_X)
        y = saver_pos(t, HEIGHT - h, SAVER_PERIOD_Y)
        self.draw_wordmark(x, y)
        # one translucent black rectangle sinks it into the screen. `fill` already blends
        # (SDL_BLENDMODE_BLEND is set once in init_sdl), so this costs one rect and no shared state.
        self.fill(x, y, w, h, (0, 0, 0, SAVER_DIM))


class _FakeKeyboard(PopupsMixin):
    """Just enough App for the keyboard's own handler: state, and a `finish_text` that records."""

    def __init__(self):
        self.state = {"stack": [], "cursor": {"text": 0}, "text_value": "", "text_purpose": "newcoll",
                      "text_case": "auto", "screen": "text"}
        self.finished = None

    def finish_text(self):
        self.finished = self.state["text_value"]

    def go_back(self):
        self.state["screen"] = "rows"


def _selftest_keyboard():
    """The letter picker is the ONE keyboard in the app (search and New collection both open it),
    so its four action keys are checked here rather than per caller. Owner ask 2026-09-14: it had
    no way to choose upper or lower case and no visible way to say done."""
    k = _FakeKeyboard()
    first_action = len(TEXT_KEYS)
    for name in ("A", "A"):                      # A, A -> "Aa" auto-cases the second letter
        k.handle_text(name)
    assert k.state["text_value"] == "Aa", k.state["text_value"]
    k.state["cursor"]["text"] = first_action     # the case key
    k.handle_text("A")
    assert k.state["text_case"] == "upper"
    k.state["cursor"]["text"] = 0
    k.handle_text("A")
    assert k.state["text_value"] == "AaA", "locked upper types a capital mid-word"
    k.state["cursor"]["text"] = first_action
    k.handle_text("A")
    assert k.state["text_case"] == "lower"
    k.state["cursor"]["text"] = 0
    k.handle_text("A")
    assert k.state["text_value"] == "AaAa", "locked lower types a small letter at the start"
    k.state["cursor"]["text"] = first_action
    k.handle_text("A")                           # the third press cycles back to auto
    assert k.state["text_case"] == "auto"
    k.state["cursor"]["text"] = first_action + 1  # SPC
    k.handle_text("A")
    assert k.state["text_value"] == "AaAa "
    k.state["cursor"]["text"] = first_action + 2  # DEL
    k.handle_text("A")
    assert k.state["text_value"] == "AaAa"
    k.state["cursor"]["text"] = first_action + 3  # OK
    k.handle_text("A")
    assert k.finished == "AaAa", k.finished
    # the D-pad must be able to REACH the action row, and must not walk past the last key
    # W3: the fifth action leaves WITHOUT committing - finish_text (the only path that stages
    # anything to disk) must not run, and the typed value dies with the pushed snapshot.
    k2 = _FakeKeyboard()
    k2.state["text_value"] = "Discard me"
    k2.state["cursor"]["text"] = len(TEXT_KEYS) + TEXT_ACTIONS.index("exit")
    k2.handle_text("A")
    assert k2.finished is None, "EXIT must never commit the typed value"
    assert k2.state["screen"] == "rows", "...and it leaves the keyboard"

    k.state["cursor"]["text"] = 0
    for _ in range(60):
        k.handle_text("RIGHT")
    assert k.state["cursor"]["text"] == len(TEXT_KEYS) + len(TEXT_ACTIONS) - 1
    k.handle_text("DOWN")
    assert k.state["cursor"]["text"] == len(TEXT_KEYS) + len(TEXT_ACTIONS) - 1, "no row below the last"
    k.handle_text("UP")
    assert k.state["cursor"]["text"] == len(TEXT_KEYS) + len(TEXT_ACTIONS) - 1 - TEXT_COLS


def _selftest_keyboard_search():
    """The Search row of a games page's Filters sheet (owner ask 2026-11-08), through the real
    handlers: A on the row opens THIS keyboard over the sheet, the live count is the filtered
    length, OK lands the text in the page's `gfilter`, EXIT leaves it untouched."""
    import ui_gpage

    class _FakeSearch(PopupsMixin, ui_gpage.GamesPageMixin):
        def __init__(self, games):
            self.state = {"stack": [], "cursor": {"gpage": 0, "gfilters": 0, "text": 0}, "screen": "rows"}
            self._marks_version = self._coll_version = self._list_gen = 0

        def go_back(self):
            # app.py's go_back: restore the pushed snapshot, carrying the page's filter choice
            prev = self.state["stack"].pop()
            prev["gfilter"] = self.state["gfilter"]
            self.state = prev

    def type_text(k, text):
        for ch in text:
            if ch == " ":
                k.handle_text("X")
                continue
            k.state["cursor"]["text"] = TEXT_KEYS.index(ch)
            k.handle_text("A")

    games = [{"id": "a", "name": "Sonic the Hedgehog 2"}, {"id": "b", "name": "Sonic Wings"},
             {"id": "c", "name": "Super Mario World"}]
    k = _FakeSearch(games)
    k.open_gpage(games, "All games", {})
    k.handle_gpage("Y")
    assert k.state["screen"] == "gfilters" and k.gfilters_rows()[0][0] == "search"
    k.handle_gfilters("A")
    assert k.state["screen"] == "text" and k.state["text_purpose"] == "search"
    assert k.state["text_value"] == "", "Any opens an empty field"
    assert k.state["games_list"] is games and k.state["gfilter"]["search"] == "Any", \
        "the keyboard's state is the sheet's snapshot: the page's list and filters are on it"
    assert k.search_count("") == 3
    type_text(k, "SON")
    assert k.state["text_value"] == "Son"
    calls = []
    real_filter = ui_gpage.filter_games
    ui_gpage.filter_games = lambda *a: calls.append(1) or real_filter(*a)
    try:
        live = [k.search_count(k.state["text_value"]) for _ in range(3)]
    finally:
        ui_gpage.filter_games = real_filter
    assert live == [2, 2, 2] and len(calls) == 1, ("one count per typed value, not per frame", calls)
    k.state["cursor"]["text"] = len(TEXT_KEYS) + TEXT_ACTIONS.index("ok")
    k.handle_text("A")
    assert k.state["screen"] == "gfilters" and k.state["gfilter"]["search"] == "Son"
    assert len(k.visible_games()) == live[0], "the live count is what the page then shows"
    k.handle_gfilters("A")
    assert k.state["text_value"] == "Son", "A on a set Search reopens it with its text"
    type_text(k, "IC W")
    assert k.search_count(k.state["text_value"]) == 1
    k.state["cursor"]["text"] = len(TEXT_KEYS) + TEXT_ACTIONS.index("exit")
    k.handle_text("A")
    assert k.state["screen"] == "gfilters" and k.state["gfilter"]["search"] == "Son", \
        "EXIT leaves the filter as it was"
    k.handle_gfilters("A")
    k.state["text_value"] = ""
    k.handle_text("START")
    assert k.state["gfilter"]["search"] == "Any", "an emptied field applied with Start clears Search"


def _selftest():
    assert control_parts("A  play the game    B  back") == [("A", "play the game"), ("B", "back")]
    assert control_parts("Left / Right  move along the row") == [("Left / Right", "move along the row")]
    assert control_parts("A lock is not offered as a filter.") == [
        (None, "A lock is not offered as a filter.")], "prose keeps its box-less row"

    assert trigger_event(20000, False) == (True, False)
    assert trigger_event(12000, True) == (False, False), "between the thresholds: no change"
    assert trigger_event(12000, False) == (False, False)
    assert trigger_event(3000, True) == (False, True)
    assert smart_case("", "s") == "S" and smart_case("S", "T") == "t" and smart_case("Street ", "F") == "F"
    assert smart_case("Mario", "3") == "3"
    assert smart_case("Street ", "f", "lower") == "f" and smart_case("Mario", "f", "upper") == "F"
    assert smart_case("Mario", "3", "upper") == "3", "the case key never touches a digit"
    assert len(TEXT_KEYS) == len(set(TEXT_KEYS))
    _selftest_keyboard()
    _selftest_keyboard_search()

    # W2: the screen saver's drift is a POSITION read off the clock - a triangle wave that turns
    # around at each edge - so no frame recomputes anything and nothing can drift off-screen.
    assert saver_pos(0, 490, 37.0) == 0
    assert saver_pos(37.0, 490, 37.0) == 490, "one period out: at the far edge"
    assert saver_pos(74.0, 490, 37.0) == 0, "two periods: back where it started"
    assert 0 < saver_pos(18.5, 490, 37.0) < 490, "...and somewhere in between on the way"
    assert all(0 <= saver_pos(t / 3.0, 490, 37.0) <= 490 for t in range(900)), "never off-screen"
    assert saver_pos(10.0, 0, 37.0) == 0, "a sprite as wide as the screen has nowhere to drift"

    # -- D6: game_collections' sorted name list is cached per `_coll_version`, not per call --
    class _FakeColl(PopupsMixin):
        def __init__(self):
            self.root = "/roms"
            self._coll_version = 0
            self._members = {"Beta": ["/roms/g1"], "Alpha": ["/roms/g1", "/roms/g2"]}

        def coll_members(self):
            return self._members

    fc = _FakeColl()
    assert fc.game_collections({"id": "g1"}) == ["Alpha", "Beta"]
    assert fc.game_collections({"id": "g2"}) == ["Alpha"]
    names_a = fc._sorted_coll_names()
    assert fc._sorted_coll_names() is names_a, "same _coll_version: must not re-sort"
    fc._coll_version += 1
    names_b = fc._sorted_coll_names()
    assert names_b is not names_a and names_b == names_a, "a version bump must re-sort"
    # -- the Start menu's two stick rows are SETTINGS: a name and a current value (owner ruling
    # 2026-09-16). The power rows are ACTIONS and carry no value. Nothing else guards which rows
    # get a right-hand column, and a value that crept onto Turn off would read as a setting.
    assert hotkey_label(None) == "not set"
    assert hotkey_label("favorites") == "Favorites"
    assert hotkey_label("tag:delete") == "Delete tag", "no second colon in a value column"
    assert hotkey_label("collection:Mario") == "Mario"

    class _FakeMenu(PopupsMixin):
        def __init__(self):
            self.state = {"menu_under": "rows"}
            self.presets = {"L3": "tag:delete"}

        def editable_collection(self):
            return None

    mrows = _FakeMenu().menu_rows()
    assert [r[0] for r in mrows] == ["set:L3", "set:R3", "power:restart_app", "power:restart",
                                     "power:power_off"]
    assert [(r[1], r[2]) for r in mrows] == [
        ("Left stick", "Delete tag"),        # set: reads as a setting with its value
        ("Right stick", "not set"),          # unset: still a value, never a blank
        ("Restart Row Stack", ""),           # an action: no value column at all
        ("Restart console", ""),
        ("Shut down console", "")], mrows
    # Every power row NAMES what it acts on (owner ruling 2026-09-16, second pass): the order is
    # Restart Row Stack / Restart console / Shut down console - lightest first, and no row is a
    # bare verb. "Restart" alone next to "Restart Row Stack" was the exact ambiguity this fixes.
    assert [r[1] for r in mrows[2:]] == ["Restart Row Stack", "Restart console",
                                        "Shut down console"], mrows
    assert all(" " in r[1] for r in mrows[2:]), "no power row is a bare verb"

    # item 27: HELP is now the ONE per-screen control list (ui_rows.ROWS_HELP folded in here, and
    # every legend string the footer used to compose). app.py's selftest checks the full coverage
    # against draw()'s own screen list; this only proves the entries survive an edit to this file.
    for key in ("rows", "section", "gpage", "gfilters", "gsort", "gfilteropts", "tagfilter", "colls",
                "text", "saver", "reports", "report_kinds", "report_items", "dup", "del_ask", "pick",
                "confirm", "done", "health_h1", "health_h2"):
        assert HELP[key], key
    print("ui_popups selftest OK")
    return True


if __name__ == "__main__":
    import sys
    sys.exit(0 if _selftest() else 1)
