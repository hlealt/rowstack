"""reader.py - the reading screen (navigation.md §§ 2, 3, 4 and 8).

One Reader per page on the app's stack. The page is a line of PARTS - its chapters, then Facts,
Gallery, Videos and Go deeper where the page has them - walked with L/R. Up/down scrolls whole
rows; left/right hops between the links on screen, in reading order; A follows the highlighted one.
Every chapter ends with "Mentioned here" and "Read next", so no chapter is a dead stop.

The body is laid out as ROWS of one fixed height. Pictures take a fixed number of rows decided
before any file is opened, so a slow or missing picture never moves a sentence.

Reading position (part, top row) is saved through `prefs`, DEBOUNCED: a write only after scrolling
has been still for SAVE_AFTER_S, or at once when the page is left (`flush`).

Shared state keys READ: "library" (Library), "prefs" (Prefs), "theme" (Theme, optional - the one
passed to draw is remembered). Keys WRITTEN before returning a screen name:
    "reader" + state["open_page"] = page id    follow a link: push a new Reader for that page
    "play"   + state["play"]      = card path  play an installed game
    "media"  + state["media"]     = (page id, "gallery"|"videos", entry index)
    "find", "trail"                            the Y and X screens
    "back"                                     B - pop. Never anything else.

Must never touch: Row Stack, or any file but through `prefs`. Imports no screen module.

    python -X utf8 reader.py --selftest
"""
import ctypes
import os
import sys
import time

import sdl_path
sdl_path.ensure()
import sdl2

import theme as T

PANELS = (("facts", "Facts"), ("gallery", "Gallery"), ("videos", "Videos"), ("deeper", "Go deeper"))
HERO_ROWS = 6            # rows reserved for a page's hero picture at the top of its first part
GALLERY_ROW_ROWS = 6     # 168 px at the default line height: a stable, portrait-shaped row
VIDEO_ROW_ROWS = 5       # 140 px at the default line height: a stable, landscape-shaped row
GALLERY_THUMB = (110, 150)
VIDEO_THUMB = (160, 120)
MEDIA_PAD = 8
MEDIA_GAP = 14
READ_NEXT = 3
SAVE_AFTER_S = 1.0       # scroll must be still this long before the position is written
BODY_H = T.HEIGHT - T.HEADER_H - T.FOOTER_H


def _row(text, size=T.SIZE_BODY, color="body", links=(), indent=0, media=None):
    return {"text": text, "size": size, "color": color, "links": list(links), "indent": indent,
            "image": None, "media": media}


def media_row_geometry(theme, kind, y, line_h):
    """(row rectangle, thumbnail rectangle, text x, text width) for a fixed media-list row."""
    rows = GALLERY_ROW_ROWS if kind == "gallery" else VIDEO_ROW_ROWS
    thumb_w, thumb_h = GALLERY_THUMB if kind == "gallery" else VIDEO_THUMB
    row_h = rows * line_h
    row = (theme.text_x, y, theme.text_w, row_h - 2)
    thumb = (theme.text_x + MEDIA_PAD, y + (row_h - thumb_h) // 2, thumb_w, thumb_h)
    text_x = thumb[0] + thumb_w + MEDIA_GAP
    text_w = theme.text_x + theme.text_w - MEDIA_PAD - text_x
    return row, thumb, text_x, text_w


class Reader(object):
    def __init__(self, page_id, clock=time.monotonic):
        self.page_id = page_id
        self.clock = clock
        self.part, self.top, self.hi = 0, 0, None
        self.parts, self.rows, self.links = [], [], []
        self.media_index, self.media_starts = 0, []
        self.overlay = None      # ["contents", index] or ["choice", index, link, game path]
        self.flash = None
        self._failed_game_target = None
        self._pending = None     # clock time of the last unsaved move
        self._theme = self._lib = self._prefs = self._request_redraw = self.page = None
        self._tex = {}

    # ------------------------------------------------------------------ opening
    def open(self, state):
        """Lays the page out and restores its saved reading position, once; later calls do nothing.
        Needs `state["theme"]`, `state["library"]` and `state["prefs"]`; without a theme it waits.
        Records the page in the reading history. Call it before moving the reader by hand (as
        app.py does to put a trail entry back at its exact spot), so the move clamps to real rows."""
        theme = state.get("theme") or self._theme
        if self.page is not None or theme is None:
            return
        self._theme, self._lib, self._prefs = theme, state["library"], state["prefs"]
        self._request_redraw = state.get("request_redraw")
        self.page = self._lib.page(self.page_id) or {"id": self.page_id, "title": self.page_id,
                                                     "summary": "This page is not on the card."}
        self.parts = self._parts(self.page)
        part, line = self._prefs.position(self.page_id)
        self.part = min(part, len(self.parts) - 1)
        self._build()
        self.top = min(line, self.max_top())
        self._prefs.push_history(self.page_id)

    @staticmethod
    def _parts(page):
        parts = [("chapter", i, ch.get("title") or "") for i, ch in enumerate(page.get("chapters") or [])]
        parts += [(key, None, title) for key, title in PANELS if page.get(key)]
        return parts or [("summary", None, "Summary")]

    # ------------------------------------------------------------------ layout
    def visible(self):
        return BODY_H // self._theme.line_h()

    def max_top(self):
        return max(0, len(self.rows) - self.visible())

    def _text(self, text, size=T.SIZE_BODY, color="body", link=None, indent=0):
        th = self._theme
        for s, e in th.wrap_spans(text or "", th.text_w - indent, size):
            line = text[s:e]
            self.rows.append(_row(line, size, color, [(0, len(line), link)] if link is not None else (), indent))

    def _gap(self, n=1):
        self.rows.extend(_row("") for _ in range(n))

    def _picture(self, rel, n):
        # The space is reserved here, from the entry alone; the file is only opened when drawn.
        self.rows.append(dict(_row(""), image=(rel, n)))
        self._gap(n - 1)

    def _link(self, target):
        self.links.append(target)
        return len(self.links) - 1

    def _build(self):
        self.rows, self.links, self.hi = [], [], None
        self.media_index, self.media_starts = 0, []
        kind, idx, _ = self.parts[self.part]
        page, lib = self.page, self._lib
        if self.part == 0 and page.get("hero"):
            self._picture(page["hero"], HERO_ROWS)
        if kind == "chapter":
            self._build_chapter(page["chapters"][idx].get("body") or "")
        elif kind == "summary":
            self._text(page.get("summary") or "")
        elif kind == "facts":
            self._text("Compare machines", link=self._link(("screen", "compare", "Compare machines")))
            self.hi = 0
            self._gap()
            for f in page["facts"]:
                self._text(f.get("label") or "", color="dim")
                for v in f.get("versions") or []:
                    self._text(v.get("figure") or "", indent=20)
                    self._text(", ".join(x for x in (v.get("who"), v.get("when")) if x),
                               T.SIZE_CAPTION, "dim", indent=20)
                if not f.get("versions"):
                    self._text(f.get("value") or "", indent=20)
                    if f.get("note"):
                        self._text(f["note"], T.SIZE_CAPTION, "dim", indent=20)
                self._gap()
        elif kind in ("gallery", "videos"):
            row_rows = GALLERY_ROW_ROWS if kind == "gallery" else VIDEO_ROW_ROWS
            for i, entry in enumerate(page[kind]):
                self.media_starts.append(len(self.rows))
                self.rows.append(_row("", media=(kind, i, entry)))
                self._gap(row_rows - 1)
        elif kind == "deeper":
            for pid in page["deeper"]:
                p = lib.page(pid)
                if p:
                    self._text(p.get("title") or pid, link=self._link(("page", pid, p.get("title") or pid)))
                    self._text(p.get("summary") or "", T.SIZE_CAPTION, "dim")
                    self._gap()

    def _build_chapter(self, body):
        th, lib = self._theme, self._lib
        plain, spans = lib.render(body)
        live = [(s, e, self._link(("page", pid, text))) for s, e, pid, text in spans if lib.page(pid)]
        linked = list(dict.fromkeys(self.links[i][1] for _, _, i in live))
        for s, e in th.wrap_spans(plain, th.text_w, T.SIZE_BODY):
            pieces = [(max(s, ls) - s, min(e, le) - s, i) for ls, le, i in live if ls < e and le > s]
            self.rows.append(_row(plain[s:e], links=pieces))
            # A blank row between paragraphs. Without it the chapters read as one unbroken block on a
            # 3.5-inch screen: `wrap_spans` starts a new LINE at a newline but adds no space, so the
            # last line of one paragraph and the first of the next are indistinguishable.
            if plain[e:e + 1] == "\n" and e + 1 < len(plain):
                self._gap()
        if linked:
            self._gap()
            self._text("Mentioned here", color="dim")
            for pid in linked:
                title = lib.page(pid).get("title") or pid
                self._text(title, link=self._link(("page", pid, title)), indent=20)
        self._gap()
        self._text("Read next", color="dim")
        nxt = self.read_next(linked)
        for pid in nxt:
            p = lib.page(pid)
            self._text(p.get("title") or pid, link=self._link(("page", pid, p.get("title") or pid)), indent=20)
            if p.get("summary"):
                self.rows.append(_row(th.fit(p["summary"], th.text_w - 20, T.SIZE_CAPTION), T.SIZE_CAPTION, "dim", indent=20))
        if not nxt:   # never a dead stop: the next part, or Find
            if self.part + 1 < len(self.parts):
                title = self.parts[self.part + 1][2]
                self._text("Next: " + title, link=self._link(("part", self.part + 1, title)), indent=20)
            else:
                self._text("Find something else", link=self._link(("screen", "find", "Find")), indent=20)

    def read_next(self, linked):
        """Up to READ_NEXT page ids drawn from what the chapter linked to: the linked pages'
        own related/deeper first, then the linked pages, then this page's deeper/related. Never
        this page; unread pages before read ones."""
        lib, page = self._lib, self.page
        cands = []
        for pid in linked:
            p = lib.page(pid) or {}
            cands += (p.get("related") or []) + (p.get("deeper") or [])
        cands += linked + (page.get("deeper") or []) + (page.get("related") or [])
        cands = [c for c in dict.fromkeys(cands) if c != self.page_id and lib.page(c)]
        read = set(self._prefs.history())
        return sorted(cands, key=lambda c: c in read)[:READ_NEXT]

    # ------------------------------------------------------------------ what is on screen
    def screen_links(self):
        """Link indexes with a piece on screen, in reading order, each once."""
        out = []
        for row in self.rows[self.top:self.top + self.visible()]:
            for _, _, i in sorted(row["links"]):
                if i not in out:
                    out.append(i)
        return out

    def header(self):
        kind, idx, title = self.parts[self.part]
        n = sum(1 for p in self.parts if p[0] == "chapter")
        right = "%d/%d · %s" % (idx + 1, n, title) if kind == "chapter" else title
        return (self.page.get("title") or self.page_id).upper(), self.flash or right

    def hints(self):
        if self.overlay:
            return [("B", "back"), ("A", "go" if self.overlay[0] == "contents" else "choose")]
        kind = self.parts[self.part][0]
        if kind in ("gallery", "videos"):
            action = "large" if kind == "gallery" else "play"
            return [("B", "back"), ("A", action), ("L/R", "part"),
                    ("Y", "find"), ("X", "trail")]
        hints = [("B", "back"), ("L/R", "part")]
        if self.hi is not None:
            target = self.links[self.hi]
            status, path = self._game(target) if target[0] == "page" else ("ready", None)
            if self.flash == "Checking games - press A again" and status != "loading":
                self.flash = ("Game found - press A again" if path else
                              "Checked - press A again" if status == "ready" else
                              "Game check failed - press A again")
            if status == "loading":
                hints.append(("A", "checking games"))
            elif status == "failed":
                hints.append(("A", "game check failed"))
            elif path:
                hints.append(("A", "read or play · on card"))
            else:
                hints.append(("A", {"media": "view" if target[1] == "gallery" else "play"}.get(target[0], "open")))
        if self.screen_links():
            hints.append(("←→", "links"))
        return hints + [("Y", "find"), ("X", "trail"), ("START", "contents")]

    def _game(self, target):
        names = [target[2], (self._lib.page(target[1]) or {}).get("title") or ""]
        for name in dict.fromkeys(names):
            status, path = self._lib.installed_status(name, self._request_redraw)
            if status != "ready" or path:
                return status, path
        return "ready", None

    # ------------------------------------------------------------------ input
    def handle(self, button, state):
        self.open(state)
        self.flash = None
        if self.overlay:
            return self._handle_overlay(button, state)
        if button == "b":
            self.flush()
            return "back"
        kind = self.parts[self.part][0]
        if kind in ("gallery", "videos"):
            if button in ("up", "down"):
                self._move_media(1 if button == "down" else -1)
                return None
            if button in ("left", "right"):
                return None
            if button == "a" and self.media_starts:
                self.flush()
                state["media"] = (self.page_id, kind, self.media_index)
                if kind == "videos":
                    state["media_autoplay"] = True
                return "media"
        if button in ("up", "down"):
            top = min(max(0, self.top + (1 if button == "down" else -1)), self.max_top())
            if top != self.top:
                self.top, self._pending = top, self.clock()
                if self.hi not in self.screen_links():
                    self.hi = None
        elif button in ("left", "right"):
            on = self.screen_links()
            if on:
                old = self.hi
                if self.hi not in on:
                    self.hi = on[0] if button == "right" else on[-1]
                else:
                    k = on.index(self.hi) + (1 if button == "right" else -1)
                    self.hi = on[min(max(0, k), len(on) - 1)]
                if self.hi != old:
                    self._failed_game_target = None
        elif button in ("l", "r"):
            self.go_part(self.part + (1 if button == "r" else -1))
        elif button == "a" and self.hi is not None:
            return self._activate(self.links[self.hi], state)
        elif button == "y":
            self.flush()
            return "find"
        elif button == "x":
            self.flush()
            return "trail"
        elif button == "start":
            self.overlay = ["contents", self.part]
        return None

    def _move_media(self, delta):
        if not self.media_starts:
            return
        index = min(max(0, self.media_index + delta), len(self.media_starts) - 1)
        if index != self.media_index:
            self.media_index = index
            self.top = min(self.media_starts[index], self.max_top())
            self._pending = self.clock()

    def go_part(self, part):
        if 0 <= part < len(self.parts) and part != self.part:
            self.part, self.top, self._pending = part, 0, self.clock()
            self._build()

    def _activate(self, target, state):
        if target[0] == "part":
            self.go_part(target[1])
            return None
        if target[0] == "screen":
            self.flush()
            return target[1]
        if target[0] == "media":
            self.flush()
            state["media"] = (self.page_id, target[1], target[2])
            return "media"
        status, path = self._game(target)
        if status == "loading":
            self.flash = "Checking games - press A again"
            return None
        if status == "failed" and self._failed_game_target != target:
            self._failed_game_target = target
            self.flash = "Game check failed - A reads page"
            return None
        self._failed_game_target = None
        if path:
            self.overlay = ["choice", 0, target, path]
            return None
        self.flush()
        state["open_page"] = target[1]
        return "reader"

    def _handle_overlay(self, button, state):
        options = len(self.parts) if self.overlay[0] == "contents" else 2
        if button == "b":
            self.overlay = None
        elif button in ("up", "down"):
            self.overlay[1] = min(max(0, self.overlay[1] + (1 if button == "down" else -1)), options - 1)
        elif button == "a":
            overlay, self.overlay = self.overlay, None
            if overlay[0] == "contents":
                self.go_part(overlay[1])
            elif overlay[1] == 0:
                self.flush()
                state["open_page"] = overlay[2][1]
                return "reader"
            else:
                self.flush()
                state["play"] = overlay[3]
                return "play"
        return None

    # ------------------------------------------------------------------ saving
    def tick(self):
        if self._pending is not None and self.clock() - self._pending >= SAVE_AFTER_S:
            self.flush()

    def flush(self):
        """Write the position now if it moved. The app MUST call this when it drops the screen
        by any route other than handle() returning."""
        if self._pending is not None:
            self._pending = None
            self._prefs.set_position(self.page_id, self.part, self.top)

    # ------------------------------------------------------------------ drawing
    def draw(self, theme, state):
        self._theme = theme
        self.open(state)
        self.tick()
        if self._prefs.take_write_error():      # once: the card refused a write (card 1 is full)
            self.flash = "Card write failed - place not saved"
        lh, vis = theme.line_h(), self.visible()
        y0 = T.HEADER_H + (BODY_H - vis * lh) // 2
        theme.fill(0, 0, T.WIDTH, T.HEIGHT, "background")
        lookback = max(HERO_ROWS, GALLERY_ROW_ROWS, VIDEO_ROW_ROWS)
        for i in range(max(0, self.top - lookback), min(len(self.rows), self.top + vis)):
            row, y = self.rows[i], y0 + (i - self.top) * lh
            if row["media"]:
                self._draw_media_row(theme, row["media"], y, lh)
            elif row["image"]:
                self._draw_picture(theme, row["image"], y, lh)
            elif row["text"] and i >= self.top:
                self._draw_row(theme, row, y, lh)
        if self.overlay:
            self._draw_overlay(theme, lh)
        theme.draw_header(*self.header())
        theme.draw_footer(self.hints())
        theme.draw_scrollbar(self.top, vis, len(self.rows))

    def _draw_media_row(self, theme, media, y, lh):
        kind, index, entry = media
        row, thumb, text_x, text_w = media_row_geometry(theme, kind, y, lh)
        if index == self.media_index:
            theme.fill(*row, color="surface")
        rel = entry.get("file") if kind == "gallery" else entry.get("still")
        path = os.path.join(getattr(self._lib, "data_dir", ""), rel or "")
        drawn = self._draw_picture_box(theme, rel, thumb)
        if kind == "videos" and (not rel or not os.path.isfile(path) or not drawn):
            self._draw_film_placeholder(theme, thumb)
        elif not drawn:
            self._draw_empty_picture(theme, thumb)

        line_h = theme.line_h(T.SIZE_CAPTION)
        for offset, (line, color) in enumerate(self._media_text_lines(theme, kind, entry, text_w)):
            theme.draw_text(line, text_x, thumb[1] + offset * line_h, T.SIZE_CAPTION, color)

    @staticmethod
    def _media_text_lines(theme, kind, entry, width):
        caption = entry.get("caption") or entry.get("file") or ""
        cap_max = 3 if kind == "gallery" else 2
        lines = theme.wrap(caption, width, T.SIZE_CAPTION)
        if len(lines) > cap_max:
            lines = lines[:cap_max - 1] + [theme.fit(" ".join(lines[cap_max - 1:]), width, T.SIZE_CAPTION)]
        out = [(line, "body") for line in lines[:cap_max]]
        seconds = "%d s" % entry["seconds"] if entry.get("seconds") is not None else None
        meta = " · ".join(str(x) for x in (entry.get("year"), entry.get("territory"),
                                             seconds if kind == "videos" else None) if x)
        if meta:
            out.append((theme.fit(meta, width, T.SIZE_CAPTION), "dim"))
        if entry.get("credit"):
            out.append((theme.fit(entry["credit"], width, T.SIZE_CAPTION), "dim"))
        return out

    @staticmethod
    def _draw_empty_picture(theme, box):
        x, y, w, h = box
        theme.fill(x, y, w, h, "surface")
        for rect in ((x, y, w, 1), (x, y + h - 1, w, 1), (x, y, 1, h), (x + w - 1, y, 1, h)):
            theme.fill(*rect, color="rule")

    def _draw_film_placeholder(self, theme, box):
        self._draw_empty_picture(theme, box)
        x, y, w, h = box
        theme.fill(x + 8, y + 8, w - 16, 3, "rule")
        theme.fill(x + 8, y + h - 11, w - 16, 3, "rule")
        label = "FILM"
        theme.draw_text(label, x + (w - theme.measure(label, T.SIZE_CAPTION)) // 2,
                        y + (h - theme.line_h(T.SIZE_CAPTION)) // 2,
                        T.SIZE_CAPTION, "dim")

    def _draw_row(self, theme, row, y, lh):
        text, size = row["text"], row["size"]
        x, ty = theme.text_x + row["indent"], y + (lh - int(size * 1.2)) // 2
        at = 0
        for s, e, i in sorted(row["links"]) + [(len(text), len(text), None)]:
            theme.draw_text(text[at:s], x + theme.measure(text[:at], size), ty, size, row["color"])
            if i is not None:
                lx, w = x + theme.measure(text[:s], size), theme.measure(text[s:e], size)
                if i == self.hi:
                    theme.fill(lx - 2, y + 1, w + 4, lh - 2, "link_hi_bg")
                    theme.draw_text(text[s:e], lx, ty, size, "link_hi")
                else:
                    theme.draw_text(text[s:e], lx, ty, size, "link")
                    theme.fill(lx, ty + int(size * 1.2), w, 2, "link")
            at = e

    def _draw_picture(self, theme, image, y, lh):
        rel, n = image
        bx, bw, bh = theme.text_x, theme.text_w, n * lh - 8
        return self._draw_picture_box(theme, rel, (bx, y, bw, bh))

    def _draw_picture_box(self, theme, rel, box):
        bx, by, bw, bh = box
        theme.fill(bx, by, bw, bh, "surface")
        tex = self._texture(theme, rel)
        if not tex:
            return False
        w, h = ctypes.c_int(), ctypes.c_int()
        sdl2.SDL_QueryTexture(tex, None, None, ctypes.byref(w), ctypes.byref(h))
        scale = min(bw / float(max(1, w.value)), bh / float(max(1, h.value)))
        dw, dh = int(w.value * scale), int(h.value * scale)
        sdl2.SDL_RenderCopy(theme.renderer, tex, None,
                            sdl2.SDL_Rect(bx + (bw - dw) // 2 + theme.origin_x,
                                          by + (bh - dh) // 2, dw, dh))
        return True

    def _texture(self, theme, rel):
        if rel not in self._tex:
            self._tex[rel] = None
            path = os.path.join(getattr(self._lib, "data_dir", ""), rel or "")
            if theme.renderer and rel and os.path.isfile(path):
                try:
                    import sdl2.sdlimage as img
                    self._tex[rel] = img.IMG_LoadTexture(theme.renderer, path.encode("utf-8")) or None
                except Exception:      # no SDL2_image: the reserved frame stays empty
                    pass
        return self._tex[rel]

    def _draw_overlay(self, theme, lh):
        if self.overlay[0] == "contents":
            options = [t for _, _, t in self.parts]
        else:
            options = ["Read about " + self.overlay[2][2], "Play it"]
        h = min(len(options), self.visible() - 2) * lh + 16
        y = T.HEADER_H + (BODY_H - h) // 2
        theme.fill(theme.text_x - 12, y, theme.text_w + 24, h, "surface")
        first = max(0, self.overlay[1] - (self.visible() - 3))
        for k, opt in enumerate(options[first:first + self.visible() - 2]):
            oy = y + 8 + k * lh
            text = theme.fit(opt, theme.text_w, T.SIZE_BODY)
            if first + k == self.overlay[1]:
                theme.fill(theme.text_x - 4, oy, theme.text_w + 8, lh, "link_hi_bg")
                theme.draw_text(text, theme.text_x, oy + 3, T.SIZE_BODY, "link_hi")
            else:
                theme.draw_text(text, theme.text_x, oy + 3, T.SIZE_BODY, "header")

    def close(self):
        self.flush()
        for tex in self._tex.values():
            if tex:
                sdl2.SDL_DestroyTexture(tex)
        self._tex.clear()


# ---------------------------------------------------------------------- selftest
def _selftest():
    import tempfile
    import threading
    import library
    import prefs as prefs_mod

    long_link = "[[p2|a deliberately long linked phrase that cannot possibly fit on one line of the reading column]]"
    sentence = "The machine sold in many places and failed in some others for reasons told here. "
    pages = {
        "m": {"id": "m", "type": "machine", "title": "Test Machine", "summary": "s", "hero": "media/m/hero.jpg",
              "chapters": [
                  {"id": "what-it-was", "title": "What it was",
                   "body": "Built by [[p1]] with " + long_link + " and later [[g1|Alex Kidd]]. [[p1|Again]]."},
                  {"id": "where-it-came-from", "title": "Where it came from", "body": "No links at all here."},
                  {"id": "the-hardware", "title": "The hardware",
                   "body": sentence * 12 + "Near the end [[p1]] appears. " + sentence * 12},
                  {"id": "how-it-sold", "title": "How it sold", "body": "x"},
                  {"id": "the-games-that-mattered", "title": "The games that mattered", "body": "x"},
                  {"id": "how-it-ended", "title": "How it ended", "body": "x"},
                  {"id": "the-one-thing", "title": "The one thing nobody remembers", "body": "x"}],
              "facts": [{"label": "Units", "value": "disputed", "sheet": "m#1",
                         "versions": [{"figure": "1 million", "who": "maker", "when": "1990", "sheet": "m#2"}]}],
              "gallery": [{"file": "media/m/missing.png", "caption": "An advert", "year": 1990,
                           "territory": "UK", "credit": "c", "source": "s"},
                          {"file": "media/m/other.png", "caption": "Another advert", "year": 1991,
                           "territory": "Brazil", "credit": "d", "source": "s"}],
              "videos": [{"file": "media/m/film.mp4", "caption": "A television advertisement",
                          "year": 1990, "territory": "US", "seconds": 31,
                          "still": "media/m/missing-still.png", "credit": "c", "source": "s"},
                         {"file": "media/m/film-2.mp4", "caption": "A film with no still",
                          "seconds": 75, "credit": "d", "source": "s"}],
              "deeper": ["a1"], "related": ["p1"]},
        "p1": {"id": "p1", "type": "person", "title": "Person One", "summary": "A person", "related": ["r1", "r2"]},
        "p2": {"id": "p2", "type": "person", "title": "Person Two", "summary": "Another", "deeper": ["r3"]},
        "g1": {"id": "g1", "type": "article", "title": "Alex Kidd in Miracle World", "summary": "A game"},
        "a1": {"id": "a1", "type": "article", "title": "Article", "summary": "Deep"},
        "r1": {"id": "r1", "type": "article", "title": "R1"}, "r2": {"id": "r2", "type": "article", "title": "R2"},
        "r3": {"id": "r3", "type": "article", "title": "R3"},
        "lonely": {"id": "lonely", "type": "article", "title": "Lonely",
                   "chapters": [{"id": "c", "title": "Only", "body": "Nothing links anywhere."}]},
    }
    with tempfile.TemporaryDirectory() as tmp:
        lib = library.Library(rowstack_data=os.path.join(tmp, "none"))
        lib.pages, lib.data_dir = pages, tmp
        lib._games = {library._norm_title("Alex Kidd in Miracle World"): "/roms/mastersystem/alex.sms"}
        lib._games_state = "ready"
        th = T.Theme(None)
        now = [100.0]
        clock = lambda: now[0]
        ppath = os.path.join(tmp, "prefs.json")
        pr = prefs_mod.Prefs(ppath)
        writes = []
        real_set = pr.set_position
        pr.set_position = lambda *a: (writes.append(a), real_set(*a))
        state = {"library": lib, "prefs": pr, "theme": th}

        r = Reader("m", clock)
        r.handle("noop", state)
        vis = r.visible()
        assert vis == 13, vis

        # parts: 7 chapters, then Facts, Gallery, Videos, Go deeper - L/R walk the line, clamped
        assert [p[0] for p in r.parts] == ["chapter"] * 7 + ["facts", "gallery", "videos", "deeper"], r.parts
        for _ in range(20):
            r.handle("r", state)
        assert r.part == 10 and r.parts[r.part][0] == "deeper" and r.header()[1] == "Go deeper"
        assert [t for t in r.links] == [("page", "a1", "Article")]
        for _ in range(8):
            r.handle("l", state)
        assert r.part == 2 and r.header() == ("TEST MACHINE", "3/7 · The hardware"), r.header()
        r.handle("l", state), r.handle("l", state), r.handle("l", state)
        assert r.part == 0 and r.top == 0

        # a picture's space is reserved from the entry, whether or not the file exists
        assert all(not row["text"] for row in r.rows[:HERO_ROWS]) and r.rows[0]["image"] == ("media/m/hero.jpg", HERO_ROWS)
        assert r.rows[HERO_ROWS]["text"].startswith("Built by")
        r.go_part(8)
        assert r.rows[0]["media"][:2] == ("gallery", 0)
        assert r.rows[GALLERY_ROW_ROWS]["media"][:2] == ("gallery", 1)
        assert r.links == [], "gallery captions must be plain text, not links"
        grow, gthumb, gtext_x, _ = media_row_geometry(th, "gallery", T.HEADER_H, th.line_h())
        assert gthumb[0] + gthumb[2] < gtext_x, "gallery thumbnail must sit left of its caption"
        assert gthumb[2:] == GALLERY_THUMB and grow[3] == GALLERY_ROW_ROWS * th.line_h() - 2
        r.handle("down", state)
        assert r.media_index == 1 and r.top == min(GALLERY_ROW_ROWS, r.max_top())
        assert r.handle("a", state) == "media"
        assert state.pop("media") == ("m", "gallery", 1) and r.media_index == 1
        r.go_part(9)
        _, vthumb, vtext_x, _ = media_row_geometry(th, "videos", T.HEADER_H, th.line_h())
        assert vthumb[0] + vthumb[2] < vtext_x and vthumb[2:] == VIDEO_THUMB
        r.handle("down", state)
        assert r.handle("a", state) == "media" and state.pop("media") == ("m", "videos", 1)
        assert state.pop("media_autoplay") is True
        r.go_part(0)

        # every row fits its column, measured in pixels
        for part in range(len(r.parts)):
            r.go_part(part)
            for row in r.rows:
                assert th.measure(row["text"], row["size"]) <= th.text_w - row["indent"], row
        r.go_part(0)

        # the long link wraps over two rows and is still ONE hop
        rows_with_p2 = [k for k, row in enumerate(r.rows) if any(r.links[i][1] == "p2" and i == 1 for _, _, i in row["links"])]
        assert len(rows_with_p2) >= 2, rows_with_p2
        # link pieces cover exactly the words shown
        for row in r.rows:
            for s, e, i in row["links"]:
                if r.links[i][0] == "page" and r.links[i][2] and row["indent"] == 0:
                    assert row["text"][s:e] in r.links[i][2], (row["text"][s:e], r.links[i])

        # hopping: right visits every on-screen link once, in reading order, then stops; left walks back
        on = r.screen_links()
        seen = []
        for _ in range(len(on) + 3):
            r.handle("right", state)
            if r.hi not in seen:
                seen.append(r.hi)
        assert seen == on and r.hi == on[-1], (seen, on)
        ids = [r.links[i][1] for i in on]
        assert ids[:4] == ["p1", "p2", "g1", "p1"], ids          # body links, in the order they read
        firsts = [min((k, s) for k, row in enumerate(r.rows) for s, _, j in row["links"] if j == i) for i in on]
        assert firsts == sorted(firsts), firsts
        for _ in range(len(on) + 3):
            r.handle("left", state)
        assert r.hi == on[0]

        # Installed-game availability is lazy and non-blocking. RIGHT may start one blocked scan;
        # A and B still answer, completion only asks the app to redraw, and never activates a link.
        slow = library.Library(rowstack_data="unused")
        slow.pages, slow.data_dir = pages, tmp
        scan_started, release_scan, scan_done = threading.Event(), threading.Event(), threading.Event()
        scans, redraws = [0], [0]

        def blocked_scan():
            scans[0] += 1
            scan_started.set()
            assert release_scan.wait(2), "reader scan was not released"
            return {library._norm_title("Alex Kidd in Miracle World"): "/roms/mastersystem/alex.sms"}

        def redraw():
            redraws[0] += 1
            scan_done.set()

        slow._read_rowstack_games = blocked_scan
        slow_state = {"library": slow, "prefs": pr, "theme": th, "request_redraw": redraw}
        pending = Reader("m", clock)
        pending.handle("noop", slow_state)
        pending.go_part(0)
        pending.handle("right", slow_state)
        assert pending.links[pending.hi][1] == "p1"
        assert ("A", "checking games") in pending.hints()
        assert scan_started.wait(2) and scans == [1]
        assert pending.handle("a", slow_state) is None and pending.flash == "Checking games - press A again"
        assert "open_page" not in slow_state and pending.overlay is None
        assert pending.handle("b", slow_state) == "back"
        release_scan.set()
        assert scan_done.wait(2) and redraws == [1] and scans == [1]
        assert "open_page" not in slow_state and pending.overlay is None  # completion never auto-opens

        missing = Reader("m", clock)
        missing.handle("noop", slow_state)
        missing.go_part(0)
        missing.handle("right", slow_state)
        assert missing.handle("a", slow_state) == "reader" and slow_state.pop("open_page") == "p1"

        fallback = Reader("m", clock)
        fallback.handle("noop", slow_state)
        fallback.go_part(0)
        fallback.hi = next(i for i, target in enumerate(fallback.links) if target[1] == "g1")
        assert ("A", "read or play · on card") in fallback.hints()  # display text misses; page title matches
        assert fallback.handle("a", slow_state) is None and fallback.overlay[3].endswith("alex.sms")

        broken = library.Library(rowstack_data="unused")
        broken.pages, broken.data_dir = pages, tmp
        broken_done = threading.Event()
        broken._read_rowstack_games = lambda: (_ for _ in ()).throw(RuntimeError("fixture failure"))
        broken_state = {"library": broken, "prefs": pr, "theme": th,
                        "request_redraw": broken_done.set}
        failed_reader = Reader("m", clock)
        failed_reader.handle("noop", broken_state)
        failed_reader.go_part(0)
        failed_reader.handle("right", broken_state)
        assert ("A", "checking games") in failed_reader.hints()
        assert broken_done.wait(2)
        assert ("A", "game check failed") in failed_reader.hints()
        assert failed_reader.handle("a", broken_state) is None and "failed" in failed_reader.flash.lower()
        assert failed_reader.handle("a", broken_state) == "reader"
        assert broken_state.pop("open_page") == "p1"

        # chapter end: Mentioned here (unique, in order) then Read next (from linked pages' neighbours)
        texts = [row["text"] for row in r.rows]
        m_at, n_at = texts.index("Mentioned here"), texts.index("Read next")
        assert m_at < n_at and texts[m_at + 1:m_at + 4] == ["Person One", "Person Two", "Alex Kidd in Miracle World"]
        assert r.read_next(["p1", "p2", "g1"]) == ["r1", "r2", "r3"]
        pr.push_history("r1")
        assert r.read_next(["p1", "p2", "g1"]) == ["r2", "r3", "p1"]          # unread first: read r1 drops out
        assert "m" not in r.read_next(["p1"]) and len(r.read_next(["p1", "p2", "g1"])) == READ_NEXT
        # a chapter with no links still ends in somewhere to go
        r.go_part(1)
        assert [t[1] for t in r.links] == ["a1", "p1"], r.links     # this page's deeper, then related
        lonely = Reader("lonely", clock)
        lonely.handle("noop", state)
        assert lonely.links == [("screen", "find", "Find")]
        lonely.handle("down", state), lonely.handle("right", state)
        assert lonely.handle("a", state) == "find"

        # scrolling stops at the end and at the top; a part that fits does not scroll
        r.go_part(2)
        assert len(r.rows) > vis * 2
        for _ in range(1000):
            r.handle("down", state)
        assert r.top == len(r.rows) - vis and r.rows[-1] in r.rows[r.top:r.top + vis]
        r.handle("down", state)
        assert r.top == len(r.rows) - vis
        for _ in range(1000):
            r.handle("up", state)
        assert r.top == 0
        r.go_part(3)
        r.handle("down", state)
        assert r.top == 0 and r.max_top() == 0

        # a highlight scrolled off screen is dropped
        r.go_part(2)
        link_row = next(k for k, row in enumerate(r.rows) if row["links"])
        r.top = link_row - 3
        r.handle("right", state)
        assert r.hi is not None
        for _ in range(vis):
            r.handle("down", state)
        assert r.hi is None

        # position: debounced - no write while scrolling, one write once still, restored exactly
        r.go_part(3), r.go_part(2)
        now[0] += 10
        r.tick()
        del writes[:]
        for _ in range(7):
            r.handle("down", state)
            now[0] += 0.1
            r.tick()
        assert writes == [], writes
        now[0] += SAVE_AFTER_S
        r.tick()
        assert writes == [("m", 2, 7)], writes
        r.tick()
        assert len(writes) == 1
        again = Reader("m", clock)
        again.handle("noop", {"library": lib, "prefs": prefs_mod.Prefs(ppath), "theme": th})
        assert (again.part, again.top) == (2, 7), (again.part, again.top)
        # leaving flushes at once, no wait
        r.handle("down", state)
        assert r.handle("b", state) == "back" and writes[-1] == ("m", 2, 8)

        # Facts starts with the comparison table entry, selected and activatable with A.
        r = Reader("m", clock)
        r.handle("noop", state)
        r.go_part(7)
        assert r.rows[0]["text"] == "Compare machines" and r.hi == 0
        assert r.handle("a", state) == "compare"

        # A: plain link pushes; installed game offers read-or-play; B in the offer only closes it
        r = Reader("m", clock)
        r.handle("noop", state)
        r.go_part(0)
        r.handle("right", state)
        assert r.handle("a", state) == "reader" and state.pop("open_page") == "p1"
        r.handle("right", state), r.handle("right", state)
        assert r.links[r.hi][1] == "g1" and ("A", "read or play · on card") in r.hints()
        assert r.handle("a", state) is None and r.overlay[0] == "choice"
        assert r.handle("b", state) is None and r.overlay is None
        r.handle("a", state), r.handle("down", state)
        assert r.handle("a", state) == "play" and state.pop("play") == "/roms/mastersystem/alex.sms"
        r.handle("a", state)
        assert r.handle("a", state) == "reader" and state.pop("open_page") == "g1"
        # Start: contents jumps to a part; Select is unused; Y/X keep their global meanings.
        r.handle("start", state)
        for _ in range(8):
            r.handle("down", state)
        assert r.handle("a", state) is None and r.part == 8
        r.handle("right", state)
        assert r.handle("a", state) == "media" and state.pop("media") == ("m", "gallery", 0)
        before_select = (r.part, r.top, r.hi, r.overlay)
        assert r.handle("select", state) is None and (r.part, r.top, r.hi, r.overlay) == before_select
        assert all(h[0] != "SEL" for h in r.hints())
        assert r.handle("y", state) == "find" and r.handle("x", state) == "trail"
        assert all(h[0] == "B" and h[1] == "back" for h in [r.hints()[0]])

        # drawing on a software renderer: the highlighted link is filled with link_hi_bg
        surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, T.WIDTH, T.HEIGHT, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
        ren = sdl2.SDL_CreateSoftwareRenderer(surf)
        dt = T.Theme(ren)
        d = Reader("m", clock)
        dstate = {"library": lib, "prefs": pr}
        d.draw(dt, dstate)
        d.go_part(0)
        d.handle("right", dstate)
        d.draw(dt, dstate)
        k = next(k for k, row in enumerate(d.rows) if any(i == d.hi for _, _, i in row["links"]))
        s = next(s for s, _, i in d.rows[k]["links"] if i == d.hi)
        lh = dt.line_h()
        y = T.HEADER_H + (BODY_H - d.visible() * lh) // 2 + (k - d.top) * lh + 2
        x = dt.text_x + dt.measure(d.rows[k]["text"][:s], T.SIZE_BODY)
        buf = (ctypes.c_uint8 * (4 * T.WIDTH * T.HEIGHT))()
        sdl2.SDL_RenderReadPixels(ren, sdl2.SDL_Rect(0, 0, T.WIDTH, T.HEIGHT), sdl2.SDL_PIXELFORMAT_RGBA32, buf, T.WIDTH * 4)
        px = tuple(buf[(y * T.WIDTH + x - 1) * 4:(y * T.WIDTH + x - 1) * 4 + 3])
        assert all(abs(a - b) <= 3 for a, b in zip(px, dt.colors["link_hi_bg"])), (px, dt.colors["link_hi_bg"])

        # Gallery rows use a highlighted row background and body-coloured captions; Videos reserve
        # the same 160x120 box even when `still` is absent, drawing a neutral film frame in it.
        d.go_part(8)
        assert d._media_text_lines(dt, "gallery", pages["m"]["gallery"][0], 400)[0][1] == "body"
        d.draw(dt, dstate)
        y0 = T.HEADER_H + (BODY_H - d.visible() * lh) // 2
        grow, _, _, _ = media_row_geometry(dt, "gallery", y0, lh)
        sdl2.SDL_RenderReadPixels(ren, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, T.WIDTH * 4)
        gp = tuple(buf[((grow[1] + 2) * T.WIDTH + grow[0] + 2) * 4:
                       ((grow[1] + 2) * T.WIDTH + grow[0] + 2) * 4 + 3])
        assert all(abs(a - b) <= 3 for a, b in zip(gp, dt.colors["surface"])), gp

        d.go_part(9)
        d.handle("down", dstate)                 # second film: no `still` field at all
        d.draw(dt, dstate)
        _, vthumb, _, _ = media_row_geometry(dt, "videos", y0 + VIDEO_ROW_ROWS * lh, lh)
        sdl2.SDL_RenderReadPixels(ren, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, T.WIDTH * 4)
        vp = tuple(buf[(vthumb[1] * T.WIDTH + vthumb[0]) * 4:
                       (vthumb[1] * T.WIDTH + vthumb[0]) * 4 + 3])
        assert all(abs(a - b) <= 3 for a, b in zip(vp, dt.colors["rule"])), (vp, dt.colors["rule"])
        d.handle("start", dstate)
        d.draw(dt, dstate)                     # the contents overlay draws without error
        # a card that refuses writes: the reader keeps going and says so ONCE, in the header
        blocker = os.path.join(tmp, "a-file")
        open(blocker, "w").close()
        full = {"library": lib, "prefs": prefs_mod.Prefs(os.path.join(blocker, "prefs.json"))}
        f = Reader("m", clock)
        f.draw(dt, full)                       # opening writes history: that write fails
        assert "not saved" in f.header()[1], f.header()
        f.handle("down", full)
        f.draw(dt, full)
        assert "not saved" not in f.header()[1]
        f.close()
        d.close(), dt.close(), th.close()
        sdl2.SDL_DestroyRenderer(ren)
        sdl2.SDL_FreeSurface(surf)
    print("reader selftest: ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
