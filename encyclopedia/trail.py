"""trail.py - the Trail screen (X): where I have been (navigation.md § 6).

**Recently read**, newest first: A reopens the page at the EXACT (chapter, line) it was left at.

Reads and writes reading state ONLY through `prefs` (state.prefs); page titles come from
state.library. Imports no other screen module and no Row Stack module. Never writes a file itself.

Opening an entry does not open anything here: it sets `state.open = {"page_id", "chapter", "line"}`
and returns "reader" - app.py pushes the reader, which reads `state.open`.

    python -X utf8 trail.py --selftest
"""
import sys

import theme as T

VISIBLE_ROWS = 12                    # rows between header and footer at body line height
MACHINE_CHAPTERS = ("What it was", "Where it came from", "The hardware", "How it sold",
                    "The games that mattered", "How it ended", "The one thing nobody remembers")


def _get(state, key, default=None):
    """state is app.py's shared state: an object with attributes, or a dict. Both are accepted."""
    return state.get(key, default) if isinstance(state, dict) else getattr(state, key, default)


def _set(state, key, value):
    if isinstance(state, dict):
        state[key] = value
    else:
        setattr(state, key, value)


def chapter_name(page, chapter):
    chapters = (page or {}).get("chapters") or []
    if 0 <= chapter < len(chapters) and chapters[chapter].get("title"):
        return chapters[chapter]["title"]
    return MACHINE_CHAPTERS[chapter] if 0 <= chapter < len(MACHINE_CHAPTERS) else "part %d" % (chapter + 1)


def build_entries(prefs, library):
    """Recent {"page_id", "chapter", "line", "title", "detail"} entries, newest first.
    A page that no longer exists in the library is left out - it would be a dead end."""
    recent = []
    for pid in prefs.history():
        page = library.page(pid)
        if page is None:
            continue
        chapter, line = prefs.position(pid)
        n = len(page.get("chapters") or [])
        where = "%d/%d · %s" % (chapter + 1, n, chapter_name(page, chapter)) if n else chapter_name(page, chapter)
        recent.append({"page_id": pid, "chapter": chapter, "line": line,
                       "title": page.get("title", pid), "detail": where})
    return recent


class TrailScreen(object):
    """One cursor walks recently read pages. Up/down move. A opens. B is back - always."""

    def __init__(self):
        self.cursor = 0
        self.top = 0

    def _entries(self, state):
        return build_entries(_get(state, "prefs"), _get(state, "library"))

    def rows(self, state):
        """The flat display list: ("head", text) | ("empty", text) | ("item", entry). Pure."""
        recent = self._entries(state)
        out = [("head", "Recently read")]
        out += [("item", e) for e in recent] or [("empty", "Nothing read yet.")]
        return out, len(recent)

    def handle(self, button, state):
        b = str(button).upper()
        if b == "B":
            return "back"
        items = self._entries(state)
        if not items:
            return None
        self.cursor = min(self.cursor, len(items) - 1)
        if b == "UP":
            self.cursor = max(0, self.cursor - 1)
        elif b == "DOWN":
            self.cursor = min(len(items) - 1, self.cursor + 1)
        elif b == "A":
            e = items[self.cursor]
            _set(state, "open", {"page_id": e["page_id"], "chapter": e["chapter"], "line": e["line"]})
            return "reader"
        return None

    def draw(self, theme, state):
        rows, n_recent = self.rows(state)
        theme.fill(0, 0, T.WIDTH, T.HEIGHT, "background")
        theme.draw_header("TRAIL", "%d recent" % n_recent)
        # the row index (into `rows`) of the cursor's entry
        item_rows = [i for i, r in enumerate(rows) if r[0] == "item"]
        if item_rows:
            self.cursor = min(self.cursor, len(item_rows) - 1)
            sel = item_rows[self.cursor]
            if sel < self.top:
                self.top = max(0, sel - 1)          # keep the section heading above in view
            elif sel >= self.top + VISIBLE_ROWS:
                self.top = sel - VISIBLE_ROWS + 1
        self.top = min(self.top, max(0, len(rows) - VISIBLE_ROWS))
        lh = theme.line_h(T.SIZE_BODY)
        x, w = theme.text_x, theme.text_w
        y = T.HEADER_H + 8
        for i in range(self.top, min(len(rows), self.top + VISIBLE_ROWS)):
            kind, val = rows[i]
            if kind == "head":
                theme.draw_text(val.upper(), x, y + 4, T.SIZE_CAPTION, "dim")
                theme.fill(x, y + lh - 2, w, 1, "rule")
            elif kind == "empty":
                theme.draw_text(theme.fit(val, w, T.SIZE_BODY), x, y, T.SIZE_BODY, "dim")
            else:
                selected = item_rows and i == item_rows[self.cursor]
                ink = "link_hi" if selected else "body"
                if selected:
                    theme.fill(x - 6, y, w + 12, lh, "link_hi_bg")
                title = theme.fit(val["title"], w * 3 // 5, T.SIZE_BODY)
                tw = theme.draw_text(title, x, y + 2, T.SIZE_BODY, ink)
                room = w - tw - 16
                if room > 40:
                    detail = theme.fit(val["detail"], room, T.SIZE_CAPTION)
                    theme.draw_text(detail, x + w - theme.measure(detail, T.SIZE_CAPTION), y + 4,
                                    T.SIZE_CAPTION, ink if selected else "dim")
            y += lh
        theme.draw_scrollbar(self.top, VISIBLE_ROWS, len(rows))
        hints = [("B", "back")]
        if item_rows:
            hints.append(("A", "open"))
        theme.draw_footer(hints)


Screen = TrailScreen


# ---- selftest ----------------------------------------------------------------------------------

def _selftest():
    import os
    import tempfile
    import types
    import ctypes
    import sdl2
    from prefs import Prefs

    class FakeLibrary(object):
        pages = {
            "megadrive": {"id": "megadrive", "title": "Sega Mega Drive",
                          "chapters": [{"id": c, "title": t} for c, t in zip("abcdefg", MACHINE_CHAPTERS)]},
            "snes": {"id": "snes", "title": "Super Nintendo", "chapters": []},
        }

        def page(self, pid):
            return self.pages.get(pid)

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "prefs.json")
        prefs = Prefs(path)
        state = types.SimpleNamespace(prefs=prefs, library=FakeLibrary(), open=None)
        scr = TrailScreen()

        # empty trail: B still back, A does nothing, nothing crashes
        assert scr.handle("B", state) == "back"
        assert scr.handle("A", state) is None and state.open is None
        rows, nr = scr.rows(state)
        assert nr == 0 and [k for k, _ in rows] == ["head", "empty"]

        # reading leaves exact positions; newest first
        prefs.push_history("snes");      prefs.set_position("snes", 0, 4)
        prefs.push_history("megadrive"); prefs.set_position("megadrive", 2, 17)
        prefs.push_history("gone-page")  # a page the library no longer has: never listed
        recent = build_entries(prefs, state.library)
        assert [e["page_id"] for e in recent] == ["megadrive", "snes"], recent
        assert recent[0]["detail"] == "3/7 · The hardware", recent[0]["detail"]

        # the trail restores the EXACT position
        scr = TrailScreen()
        assert scr.handle("A", state) == "reader"
        assert state.open == {"page_id": "megadrive", "chapter": 2, "line": 17}, state.open
        scr.handle("DOWN", state)
        assert scr.handle("a", state) == "reader" and state.open == {"page_id": "snes", "chapter": 0, "line": 4}
        prefs.set_position("megadrive", 5, 3)            # read on: the trail follows the new spot
        scr.handle("UP", state); scr.handle("UP", state)
        scr.handle("A", state)
        assert state.open == {"page_id": "megadrive", "chapter": 5, "line": 3}, state.open

        state2 = {"prefs": Prefs(path), "library": FakeLibrary()}   # dict state works too
        recent2 = build_entries(state2["prefs"], state2["library"])
        assert [e["page_id"] for e in recent2] == ["megadrive", "snes"]
        scr2 = TrailScreen()
        assert scr2.handle("A", state2) == "reader"
        assert state2["open"] == {"page_id": "megadrive", "chapter": 5, "line": 3}
        # cursor clamps at both ends
        for _ in range(10):
            scr2.handle("DOWN", state2)
        scr2.handle("A", state2)
        assert state2["open"] == {"page_id": "snes", "chapter": 0, "line": 4}
        assert scr2.handle("B", state2) == "back"

        # draws on a real software renderer with more than one screen of real recent entries
        for i in range(15):
            pid = "recent-%02d" % i
            FakeLibrary.pages[pid] = {"id": pid, "title": "Recent page %02d" % i, "chapters": []}
            state2["prefs"].push_history(pid)
            state2["prefs"].set_position(pid, 0, i)
        surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, T.WIDTH, T.HEIGHT, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
        ren = sdl2.SDL_CreateSoftwareRenderer(surf)
        th = T.Theme(ren)
        scr3 = TrailScreen()
        scr3.draw(th, state2)
        for _ in range(40):
            scr3.handle("DOWN", state2)
        scr3.draw(th, state2)
        rows, _ = scr3.rows(state2)
        item_rows = [i for i, r in enumerate(rows) if r[0] == "item"]
        assert scr3.top <= item_rows[scr3.cursor] < scr3.top + VISIBLE_ROWS, "selection scrolled off screen"
        assert T.HEADER_H + 8 + VISIBLE_ROWS * th.line_h() <= T.HEIGHT - T.FOOTER_H
        buf = (ctypes.c_uint8 * (4 * T.WIDTH * T.HEIGHT))()
        sdl2.SDL_RenderReadPixels(ren, sdl2.SDL_Rect(0, 0, T.WIDTH, T.HEIGHT), sdl2.SDL_PIXELFORMAT_RGBA32, buf, T.WIDTH * 4)
        i = ((T.HEIGHT - 2) * T.WIDTH + T.WIDTH // 2) * 4
        assert all(abs(buf[i + k] - th.colors["footer_bg"][k]) <= 3 for k in range(3)), "footer not drawn"
        th.close()
        sdl2.SDL_DestroyRenderer(ren)
        sdl2.SDL_FreeSurface(surf)
    print("trail.py selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
