"""find.py - the Find screens (navigation.md § 5, reshaped by owner review 3): how the
Encyclopedia is FOUND.

Every screen here uses the GAME LIST layout (owner review 3): the titles on the LEFT, and ONE
detail box on the RIGHT for the row the cursor is on - its description, with the page's type and
year drawn as tag badges above it. The right box carries text only, never pictures.

One screen, four rows on its menu, chosen with up/down and entered with A:
  Consoles     the machines, with Compare machines as the list's first row; A on a machine
               drills into everything attached to it
  Timeline     every page with a timeline.start, in year order; left/right jumps a decade
  Surprise me  a random page, weighted towards what has not been read (navigation.md § 7)
  All pages    every title and aka name, alphabetical; left/right jumps A -> B -> C

Buttons are Row Stack's names ("UP", "DOWN", "LEFT", "RIGHT", "A", "B", ...), any case.
B inside a way-in returns to the Find menu (inside a machine's list: to the machine list);
B on the menu returns "back" - out of Find to wherever the reader was. B is never anything else.

The shared state (attribute object or dict) this screen reads:
  state.library   a library.Library, loaded
  state.prefs     a prefs.Prefs, optional - only Surprise me reads its history
and writes:
  state.find       this screen's own memory (way-in, cursors) - survives leaving Find
  state.open_page  the page id to open; set just before handle() returns "reader"

Never writes to disk, imports no other screen module, touches nothing of Row Stack.

    python -X utf8 find.py --selftest
"""
import random
import sys

try:
    from theme import WIDTH, HEIGHT, HEADER_H, FOOTER_H, SIZE_BODY, SIZE_CAPTION
except ImportError:          # theme needs PySDL2; the numbers are fixed by app-spec.md
    WIDTH, HEIGHT, HEADER_H, FOOTER_H, SIZE_BODY, SIZE_CAPTION = 640, 480, 40, 32, 20, 18

MENU = (("machine", "Consoles", "The machines, and everything attached to each"),
        ("years", "Timeline", "Every machine, company and person, by year"),
        ("surprise", "Surprise me", "A page you have not read yet"),
        ("az", "All pages", "Every page, alphabetical"))
TITLES = {k: t for k, t, _ in MENU}
TITLES["attached"] = "Consoles"

COMPARE_ROW = ("Compare machines", "The ten machines' facts, side by side")   # page None

# the game list layout: titles left, one text-only detail box right (owner review 3)
LIST_W = 336                 # the left pane, titles only - descriptions live in the detail box
LIST_X0 = 16
DETAIL_X, DETAIL_W = 352, WIDTH - 352 - 16
TOP_Y = HEADER_H + 6
BOTTOM_Y = HEIGHT - FOOTER_H - 6
ROW_H = 34                   # a title row: body size, one line
BADGE_H = 26
MARK_W = 34                  # right gutter of the list, for a year/letter group mark

TYPE_WORD = {"machine": "machine", "company": "company", "person": "person", "era": "era",
             "article": "article"}


def _get(state, name, default=None):
    return state.get(name, default) if isinstance(state, dict) else getattr(state, name, default)


def _set(state, name, value):
    if isinstance(state, dict):
        state[name] = value
    else:
        setattr(state, name, value)


def _year(page):
    y = (page.get("timeline") or {}).get("start")
    return y if isinstance(y, int) else None


def _tags(page):
    """The badge row for a page: its type, then its year when it has one."""
    out = []
    kind = page.get("type")
    if kind:
        out.append(TYPE_WORD.get(kind, kind))
    y = _year(page)
    if y is not None:
        out.append(str(y))
    return out


def _badge(theme, x, y, text):
    """A tag badge: the link colour as a fill, the background colour as its ink - a pair
    theme.py already contrast-checks (the keyboard's selected key uses the same one)."""
    w = theme.measure(text, SIZE_CAPTION) + 16
    theme.fill(x, y, w, BADGE_H, "link")
    theme.draw_text(text, x + 8, y + 3, SIZE_CAPTION, "link_hi")
    return w + 6


def letter_of(label):
    c = (label or "#").lstrip()[:1].upper()
    return c if c.isalpha() else "#"


def jump(keys, cursor, direction):
    """Index of the first row of the next (+1) or previous (-1) group, where `keys[i]` is the
    group a row belongs to (a letter, a decade) and rows arrive grouped in order. At either end
    the cursor stays put."""
    if not keys:
        return 0
    starts = [i for i, k in enumerate(keys) if i == 0 or k != keys[i - 1]]
    here = max(i for i in starts if i <= cursor)
    if direction > 0:
        later = [i for i in starts if i > here]
        return later[0] if later else cursor
    earlier = [i for i in starts if i < here]
    return earlier[-1] if earlier else here


class FindScreen(object):
    """The Find screen. Stateless itself: everything it remembers lives in state.find."""

    # -- the rows of each way in: pure, testable without a screen --
    def rows(self, state, mode, mem):
        """[(title, description, page_or_None, group_key)] for a list mode. page None marks the
        Compare machines row, which opens the comparison instead of a page."""
        lib = _get(state, "library")
        if mode == "machine":
            out = [(COMPARE_ROW[0], COMPARE_ROW[1], None, None)]
            return out + [(m.get("title") or m["id"], m.get("summary") or "", m, None)
                          for m, _ in lib.index_machines()]
        if mode == "attached":
            for m, attached in lib.index_machines():
                if m["id"] == mem.get("machine"):
                    own = [(m.get("title") or m["id"], "The machine's own page", m, None)]
                    return own + [(p.get("title") or p["id"], p.get("summary") or "", p, None)
                                  for p in attached]
            return []
        if mode == "years":
            return [(p.get("title") or p["id"], p.get("summary") or "", p, y)
                    for y, pages in lib.index_years() for p in pages]
        if mode == "az":
            return [(label, "" if label == p.get("title") else "see " + (p.get("title") or p["id"]),
                     p, letter_of(label)) for label, p in lib.index_az()]
        return []

    def _mem(self, state):
        mem = _get(state, "find")
        if not isinstance(mem, dict):
            mem = {"mode": "menu", "cursor": {}}
            _set(state, "find", mem)
        return mem

    # -- input --
    def handle(self, button, state):
        b = (button or "").upper()
        mem = self._mem(state)
        mode = mem["mode"]
        if b == "B":
            if mode == "menu":
                return "back"
            mem["mode"] = "machine" if mode == "attached" else "menu"
            return None
        if mode == "menu":
            return self._handle_menu(b, state, mem)
        return self._handle_list(b, state, mem, mode)

    def _handle_menu(self, b, state, mem):
        cur = mem["cursor"].get("menu", 0)
        if b in ("UP", "DOWN"):
            mem["cursor"]["menu"] = (cur + (1 if b == "DOWN" else -1)) % len(MENU)
        elif b == "A":
            key = MENU[cur][0]
            if key == "surprise":
                page = self.surprise(state)
                return self._open(state, page) if page else None
            mem["mode"] = key
        return None

    def _handle_list(self, b, state, mem, mode):
        rows = self.rows(state, mode, mem)
        ckey = mode if mode != "attached" else "attached:%s" % mem.get("machine")
        cur = min(mem["cursor"].get(ckey, 0), max(0, len(rows) - 1))
        if b == "UP":
            cur = max(0, cur - 1)
        elif b == "DOWN":
            cur = min(max(0, len(rows) - 1), cur + 1)
        elif b in ("LEFT", "RIGHT") and mode in ("years", "az"):
            keys = [r[3] // 10 if mode == "years" else r[3] for r in rows]
            cur = jump(keys, cur, 1 if b == "RIGHT" else -1)
        elif b == "A" and rows:
            page = rows[cur][2]
            if page is None:                      # the Compare machines row
                mem["cursor"][ckey] = cur
                return "compare"
            if mode == "machine":
                mem["machine"] = page["id"]
                mem["mode"] = "attached"
            else:
                mem["cursor"][ckey] = cur
                return self._open(state, page)
        mem["cursor"][ckey] = cur
        return None

    def surprise(self, state, rng=random):
        """A random page, from the unread ones while any are left."""
        lib = _get(state, "library")
        prefs = _get(state, "prefs")
        read = set(prefs.history()) if prefs else set()
        ids = sorted(lib.pages)
        unread = [i for i in ids if i not in read]
        return lib.page(rng.choice(unread or ids)) if ids else None

    def _open(self, state, page):
        _set(state, "open_page", page["id"])
        return "reader"

    # -- drawing --
    def hints(self, state):
        mem = self._mem(state)
        mode = mem["mode"]
        if mode == "menu":
            return [("B", "back"), ("A", "choose")]
        if mode == "machine":
            return [("B", "find"), ("A", "open")]
        if mode == "attached":
            return [("B", "consoles"), ("A", "open")]
        out = [("B", "find"), ("A", "open")]
        if mode == "years":
            out.append(("↔", "decade"))
        elif mode == "az":
            out.append(("↔", "letter"))
        return out

    def draw(self, theme, state):
        mem = self._mem(state)
        mode = mem["mode"]
        theme.fill(0, 0, WIDTH, HEIGHT, "background")
        if mode == "menu":
            rows = [(title, desc, None, None) for _, title, desc in MENU]
            ckey = "menu"
        else:
            rows = self.rows(state, mode, mem)
            ckey = mode if mode != "attached" else "attached:%s" % mem.get("machine")
        cur = min(mem["cursor"].get(ckey, 0), max(0, len(rows) - 1))
        right = self._draw_paned(theme, rows, cur, mode)
        left = "FIND" if mode == "menu" else "FIND · " + TITLES[mode]
        theme.draw_header(left, right)
        theme.draw_footer(self.hints(state))

    def _window(self, cur, total, visible):
        return max(0, min(cur - visible // 2, total - visible))

    def _draw_paned(self, theme, rows, cur, mode):
        """The game list layout: titles left (with the selected row's detail box right)."""
        visible = (BOTTOM_Y - TOP_Y) // ROW_H
        top = self._window(cur, len(rows), visible)
        if not rows:
            theme.draw_text("Nothing here yet.", LIST_X0, TOP_Y + 12, SIZE_BODY, "dim")
            return ""
        grouped = mode in ("years", "az")
        for i in range(top, min(len(rows), top + visible)):
            primary, _, page, group = rows[i]
            y = TOP_Y + (i - top) * ROW_H
            if i == cur:
                theme.fill(0, y, LIST_W, ROW_H - 2, "surface")
                if mode == "menu":
                    theme.fill(0, y, 4, ROW_H - 2, "link")
            if grouped and (i == top or rows[i - 1][3] != group):
                mark = str(group) if mode == "years" else group
                theme.draw_text(mark, LIST_W - 12 - theme.measure(mark, SIZE_CAPTION), y + 8,
                                SIZE_CAPTION, "dim")
            w = LIST_W - LIST_X0 - 12 - (MARK_W if grouped else 0)
            theme.draw_text(theme.fit(primary, w, SIZE_BODY), LIST_X0, y + 6, SIZE_BODY,
                            "link" if i == cur else "body")
        theme.draw_scrollbar(top, visible, len(rows))
        self._draw_detail(theme, rows[cur])
        if mode == "years":
            return str(rows[cur][3])
        if mode == "az":
            return rows[cur][3]
        return "%d/%d" % (cur + 1, len(rows))

    def _draw_detail(self, theme, row):
        """The right-hand box: the selected row's title, its tag badges, its description."""
        primary, secondary, page, _ = row
        theme.fill(DETAIL_X, TOP_Y, DETAIL_W, BOTTOM_Y - TOP_Y, "surface")
        tx, tw = DETAIL_X + 12, DETAIL_W - 24
        theme.draw_text(theme.fit(primary, tw, SIZE_BODY), tx, TOP_Y + 10, SIZE_BODY, "body")
        y = TOP_Y + 46
        if page is not None:
            x = tx
            for tag in _tags(page):
                x = _badge(theme, x, y, tag)
            y += BADGE_H + 12
        line_h = theme.line_h(SIZE_BODY)
        for line in theme.wrap(secondary or "", tw, SIZE_BODY):
            if y + line_h > BOTTOM_Y:
                break
            theme.draw_text(line, tx, y, SIZE_BODY, "dim")
            y += line_h


# ---------------------------------------------------------------------- selftest
def _selftest():
    import json
    import os
    import tempfile

    from library import Library

    here = os.path.dirname(os.path.abspath(__file__))

    class State(object):
        pass

    def press(scr, st, *buttons):
        out = None
        for b in buttons:
            out = scr.handle(b, st)
        return out

    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "pages"))
        pages = [
            {"id": "sg1000", "type": "machine", "title": "SG-1000", "timeline": {"start": 1983},
             "related": ["article-card-slot"], "chapters": []},
            {"id": "mastersystem", "type": "machine", "title": "Master System", "aka": ["Sega Mark III"],
             "timeline": {"start": 1985}, "deeper": ["article-blast"],
             "chapters": [{"id": "what-it-was", "title": "What it was",
                           "body": "Built by [[person-nakayama|Nakayama]]'s company with a zanzibar chip."}]},
            {"id": "megadrive", "type": "machine", "title": "Mega Drive", "aka": ["Genesis"],
             "timeline": {"start": 1988}, "chapters": []},
            {"id": "dreamcast", "type": "machine", "title": "Dreamcast", "timeline": {"start": 1998},
             "chapters": []},
            {"id": "company-sega", "type": "company", "title": "Sega", "timeline": {"start": 1960},
             "chapters": [{"id": "x", "title": "x", "body": "Made the [[megadrive]]."}]},
            {"id": "person-nakayama", "type": "person", "title": "Hayao Nakayama",
             "summary": "Ran Sega", "timeline": {"start": 1932}, "chapters": []},
            {"id": "person-kalinske", "type": "person", "title": "Tom Kalinske", "timeline": {"start": 1944},
             "related": ["megadrive"], "chapters": []},
            {"id": "article-card-slot", "type": "article", "title": "The card slot",
             "timeline": {"start": 1983}, "chapters": []},
            {"id": "article-blast", "type": "article", "title": "Blast processing",
             "timeline": {"start": 1990}, "chapters": []},
            {"id": "article-bits", "type": "article", "title": "Bit wars", "timeline": {"start": 1991},
             "chapters": [{"id": "y", "title": "y", "body": "Fought over the [[dreamcast]]."}]},
        ]
        for p in pages:
            with open(os.path.join(tmp, "pages", p["id"] + ".json"), "w", encoding="utf-8") as f:
                json.dump(p, f)
        lib = Library(rowstack_data=os.path.join(tmp, "none")).load(tmp)
        assert len(lib.pages) == len(pages)
        all_ids = set(lib.pages)

        st = State()
        st.library = lib
        scr = FindScreen()
        mem = scr._mem(st)

        # nothing orphaned: A-Z and the timeline each reach every page; the machine drill-downs
        # reach every page attached to or pointing at a machine
        assert {r[2]["id"] for r in scr.rows(st, "az", mem)} == all_ids
        assert {r[2]["id"] for r in scr.rows(st, "years", mem)} == all_ids
        via_machine = set()
        for m in scr.rows(st, "machine", mem):
            if m[2] is not None:
                mem["machine"] = m[2]["id"]
                via_machine |= {r[2]["id"] for r in scr.rows(st, "attached", mem)}
        # nakayama is only linked FROM a machine, so the All pages and Timeline routes hold him
        assert via_machine == all_ids - {"person-nakayama"}, all_ids ^ via_machine

        # the menu: four rows in the ruled order; B on it leaves Find; up wraps
        assert [k for k, _, _ in MENU] == ["machine", "years", "surprise", "az"]
        assert press(scr, st, "B") == "back"
        assert press(scr, st, "UP") is None and mem["cursor"]["menu"] == len(MENU) - 1

        # Consoles: Compare machines is the first row; A on it opens the comparison
        mem["cursor"]["menu"] = 0
        press(scr, st, "A")
        assert mem["mode"] == "machine"
        assert [r[2]["id"] if r[2] else None for r in scr.rows(st, "machine", mem)] == \
            [None, "sg1000", "mastersystem", "megadrive", "dreamcast"]
        assert press(scr, st, "A") == "compare" and mem["mode"] == "machine"

        # by machine: A drills in (own page first); B to the machine list, then the menu
        press(scr, st, "DOWN", "DOWN", "A")
        assert mem["mode"] == "attached" and mem["machine"] == "mastersystem"
        attached = [r[2]["id"] for r in scr.rows(st, "attached", mem)]
        assert attached[0] == "mastersystem" and "article-blast" in attached
        assert press(scr, st, "DOWN", "A") == "reader" and st.open_page == attached[1]
        assert press(scr, st, "B") is None and mem["mode"] == "machine"
        assert press(scr, st, "B") is None and mem["mode"] == "menu"
        assert press(scr, st, "B") == "back"

        # the timeline: in year order, decade jumps land on the FIRST entry of a real decade
        mem["cursor"]["menu"] = 1
        press(scr, st, "A")
        assert mem["mode"] == "years"
        yrows = scr.rows(st, "years", mem)
        years = [r[3] for r in yrows]
        assert years == sorted(years) and years[0] == 1932 and 1933 not in years   # empty years collapse
        decades = []
        for _ in range(8):
            press(scr, st, "RIGHT")
            c = mem["cursor"]["years"]
            assert c == 0 or years[c - 1] // 10 != years[c] // 10, (c, years[c])   # first of its decade
            decades.append(years[c])
        assert decades == [1944, 1960, 1983, 1990, 1990, 1990, 1990, 1990], decades
        press(scr, st, "DOWN")                                # 1991, mid-decade
        assert years[mem["cursor"]["years"]] == 1991
        press(scr, st, "LEFT")
        assert years[mem["cursor"]["years"]] == 1983          # previous decade's first entry
        press(scr, st, "LEFT", "LEFT", "LEFT", "LEFT")
        assert mem["cursor"]["years"] == 0                     # stops at the start, never wraps
        # A opens the page, B goes back to the menu and keeps the cursor
        assert press(scr, st, "A") == "reader" and st.open_page == yrows[0][2]["id"]
        mem["mode"] = "years"
        assert press(scr, st, "B") is None and mem["mode"] == "menu"

        # All pages: aka names are rows; letter jumps land on the first row of the letter
        mem["cursor"]["menu"] = 3
        press(scr, st, "A")
        assert mem["mode"] == "az"
        az = scr.rows(st, "az", mem)
        letters = [r[3] for r in az]
        assert [r[0] for r in az] == sorted((r[0] for r in az), key=str.casefold)
        assert "Genesis" in [r[0] for r in az]
        assert [r[1] for r in az if r[0] == "Genesis"] == ["see Mega Drive"]      # the aka description
        for _ in range(len(set(letters)) + 2):
            before = mem["cursor"].get("az", 0)
            press(scr, st, "RIGHT")
            c = mem["cursor"]["az"]
            assert c == before or (letters[c] != letters[before] and letters.index(letters[c]) == c)
        assert letters[mem["cursor"]["az"]] == letters[-1]
        press(scr, st, "UP")                                   # mid-letter or previous letter
        c0 = mem["cursor"]["az"]
        press(scr, st, "LEFT")
        c = mem["cursor"]["az"]
        assert c == 0 or (letters.index(letters[c]) == c and letters[c] < letters[c0]), (c, c0)
        assert [letters[i] for i in range(len(letters)) if i == 0 or letters[i] != letters[i - 1]] == \
            sorted(set(letters))
        assert press(scr, st, "A") == "reader"
        press(scr, st, "B")
        assert mem["mode"] == "menu"

        # surprise me: unread first; everything read -> any page; menu A opens a reader
        class P(object):
            def __init__(self, h):
                self.h = h

            def history(self):
                return list(self.h)

        st.prefs = P(sorted(all_ids - {"article-bits"}))
        for seed in range(20):
            assert scr.surprise(st, random.Random(seed))["id"] == "article-bits"
        st.prefs = P(sorted(all_ids))
        assert scr.surprise(st, random.Random(1))["id"] in all_ids
        mem["cursor"]["menu"] = 2
        assert press(scr, st, "A") == "reader" and st.open_page in all_ids

        # a dict state works the same
        dst = {"library": lib}
        assert scr.handle("b", dst) == "back" and isinstance(dst["find"], dict)

        # every mode draws on a real renderer with a footer that offers B, the detail box
        # beside the list, and badges on page rows but not on the Compare machines row
        try:
            import ctypes
            import sdl2
            from theme import Theme
        except ImportError:
            print("find selftest: logic ok (PySDL2 missing - drawing not tested)")
            return
        surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
        ren = sdl2.SDL_CreateSoftwareRenderer(surf)
        th = Theme(ren)
        buf = (ctypes.c_uint8 * (4 * WIDTH * HEIGHT))()

        def pixel(x, y):
            sdl2.SDL_RenderReadPixels(ren, sdl2.SDL_Rect(0, 0, WIDTH, HEIGHT),
                                      sdl2.SDL_PIXELFORMAT_RGBA32, buf, WIDTH * 4)
            i = (y * WIDTH + x) * 4
            return tuple(buf[i:i + 3])

        near = lambda a, b: all(abs(p - q) <= 3 for p, q in zip(a, b))
        mem["machine"] = "mastersystem"
        for mode in ("menu", "machine", "attached", "years", "az"):
            mem["mode"] = mode
            hints = scr.hints(st)
            assert hints[0][0] == "B", (mode, hints)
            scr.draw(th, st)
            assert near(pixel(WIDTH // 2, HEIGHT - 2), th.colors["footer_bg"]), mode
            assert near(pixel(DETAIL_X + DETAIL_W // 2, TOP_Y + 2), th.colors["surface"]), mode
            assert near(pixel(DETAIL_X + DETAIL_W // 2, BOTTOM_Y - 2), th.colors["surface"]), mode
        mem["mode"] = "machine"
        mem["cursor"]["machine"] = 0
        scr.draw(th, st)
        badge_y = TOP_Y + 46 + BADGE_H // 2
        assert near(pixel(DETAIL_X + 15, badge_y), th.colors["surface"]), "compare row carries no badge"
        mem["cursor"]["machine"] = 2                      # Master System: type + year badges
        scr.draw(th, st)
        assert near(pixel(DETAIL_X + 15, badge_y), th.colors["link"]), "page row draws its type badge"
        th.close()
        sdl2.SDL_DestroyRenderer(ren)
        sdl2.SDL_FreeSurface(surf)

    # the shipped fixture pages: nothing orphaned in All pages or on the timeline
    real = Library(rowstack_data=os.path.join(here, "no-such")).load(os.path.join(here, "data"))
    st = State()
    st.library = real
    mem = scr._mem(st)
    assert {r[2]["id"] for r in scr.rows(st, "az", mem)} == set(real.pages)
    assert {r[2]["id"] for r in scr.rows(st, "years", mem)} == {
        i for i, p in real.pages.items() if _year(p) is not None}
    print("find selftest: ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
