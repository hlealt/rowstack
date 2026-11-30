"""theme.py - the Encyclopedia's rendering substrate.

Colour tokens, fonts, pixel-accurate measuring and wrapping, the header and footer chrome, the
scroll indicator, and the one animation this program has (the push/pop slide).

READS Row Stack's `skins/*.json` for colours (and a skin's own face for the header). NEVER writes
there, never imports a Row Stack module (owner ruling N1). If the skins are missing the built-in
FALLBACK skin is used and the program still runs.

Screens never use a hex value: every colour at a call site is a semantic token name from TOKENS.

    python -X utf8 theme.py --selftest
"""
import ctypes
import json
import os
import re
import sys

import sdl_path
sdl_path.ensure()
import sdl2
import sdl2.sdlttf as ttf

WIDTH, HEIGHT = 640, 480
HEADER_H, FOOTER_H = 40, 32

# ---- type scale ------------------------------------------------------------------------------
# ⚠ Body text is NEVER smaller than 20px (navigation.md § 8). The selftest asserts it.
SIZE_BODY = 20
SIZE_HEADER = 22
SIZE_CAPTION = 18        # facts notes, gallery captions, index secondary lines - never prose
SIZE_FOOTER = 18
LINE_SPACING = 1.5       # body: 20px type -> 30px lines -> 13 lines between header and footer

# ---- the text column -------------------------------------------------------------------------
# Line length 50-60 characters is enforced by the COLUMN WIDTH, measured with the real face at
# start-up (Theme.text_w), not by a hard-coded pixel number: a different face keeps the rule.
PAD = 12                 # header/footer inner padding
SCROLL_GUTTER = 16       # right strip the scroll indicator lives in
MIN_MARGIN = 16
TARGET_CHARS = 58        # greedy wrapping lands a few chars under this on average
MOTION_MS = 180          # push/pop slide, inside the 150-200ms the design allows

# The reading face. DejaVu Sans ships with PortMaster on the device and on this PC; ENCYC_FONT
# overrides both. Skin faces (VT323, Bebas...) are display faces and are used for the header only.
READING_FONTS = ("/roms/tools/PortMaster/pylibs/resources/DejaVuSans.ttf",
                 os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "DejaVuSans.ttf"),
                 os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"))

HERE = os.path.dirname(os.path.abspath(__file__))
# The PC vault folder is `rowstack/`, the card folder is `tools/RowStack/` (Linux is case-sensitive).
# The third is Row Stack's own repository in the vault (workbench/rowstack, five folders up from here).
SKIN_DIRS = (os.path.join(HERE, "..", "rowstack", "skins"), os.path.join(HERE, "..", "RowStack", "skins"),
             os.path.join(HERE, *[".."] * 5, "workbench", "rowstack", "skins"))
PREFERRED_SKIN = "skin"  # Row Stack's own default look

# Used when no Row Stack skin loads. Warm dark, every pair well over 4.5:1.
FALLBACK_COLORS = {"bg": "#1E1B18", "surface": "#3C3936", "fg": "#DCDCDC", "muted": "#A8A39B",
                   "line": "#5A554E", "tag": "#E0A82E", "tag_blue": "#5FA8F0", "outline": "#C8C8C8"}

# Every semantic token: (candidate skin keys, EVERY ground it is drawn on). The first candidate that
# reads on all its grounds wins. Grounds are resolved first. A text token whose candidates all fail
# keeps its best one, and `contrast_failures` names it - it is never silently swapped for something
# unrelated. ⚠ A ground listed here must be every ground a screen really draws the token on: Find's
# selected rows put body, dim and link on the surface colour, and a pair missing from this table is a
# pair nobody checks (stencil's dim-on-surface shipped at 4.40:1 that way).
GROUNDS = {"background": "bg", "surface": "surface", "rule": "line"}
TEXT_TOKENS = (
    ("body", ("fg",), ("background", "surface")),
    ("dim", ("muted", "fg"), ("background", "surface")),
    ("link", ("tag_blue", "tag", "outline", "fg"), ("background", "surface")),
    ("header", ("fg", "outline", "tag"), ("surface",)),
    ("footer", ("muted", "fg"), ("surface",)),
    ("footer_key", ("tag", "tag_blue", "outline", "fg"), ("surface",)),
)
# Not in the table above because they are derived: a highlighted link is the link colour turned
# into a fill with the background as its ink, so its contrast IS the link's contrast.
TOKENS = tuple(GROUNDS) + tuple(t[0] for t in TEXT_TOKENS) + (
    "link_hi", "link_hi_bg", "header_bg", "footer_bg", "scroll_track", "scroll_thumb")
MIN_CONTRAST = 4.5


# ---- colour maths ----------------------------------------------------------------------------

def parse_hex(value):
    """'#RRGGBB' or '#RRGGBBAA' -> (r, g, b, a)."""
    h = value.lstrip("#")
    if len(h) not in (6, 8) or not re.fullmatch(r"[0-9a-fA-F]+", h):
        raise ValueError("not a colour: %r" % value)
    parts = [int(h[i:i + 2], 16) for i in range(0, len(h), 2)]
    return tuple(parts) if len(parts) == 4 else tuple(parts) + (255,)


def relative_luminance(rgb):
    """WCAG 2.x relative luminance of an sRGB colour."""
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def resolve_tokens(skin_colors, fallbacks=None):
    """A skin's raw `colors` dict -> {semantic token: (r, g, b, a)}. Missing keys borrow the
    fallback skin's, so a sparse skin still yields every token. Pass a list as `fallbacks` to learn
    which tokens could not use their first-choice colour: (token, wanted key, used key, the wanted
    key's worst ratio) is appended for each."""
    raw = dict(FALLBACK_COLORS)
    raw.update(skin_colors or {})
    rgb = {k: parse_hex(v) for k, v in raw.items() if isinstance(v, str) and v.startswith("#")}
    out = {tok: rgb[key] for tok, key in GROUNDS.items()}
    for tok, candidates, grounds in TEXT_TOKENS:
        worst = lambda key: min(contrast(rgb[key], out[g]) for g in grounds)
        keys = [c for c in candidates if c in rgb]
        readable = [k for k in keys if worst(k) >= MIN_CONTRAST]
        used = readable[0] if readable else max(keys, key=worst)
        out[tok] = rgb[used]
        if fallbacks is not None and used != keys[0]:
            fallbacks.append((tok, keys[0], used, round(worst(keys[0]), 2)))
    out["link_hi"] = out["background"]
    out["link_hi_bg"] = out["link"]
    out["header_bg"] = out["surface"]
    out["footer_bg"] = out["surface"]
    out["scroll_track"] = out["rule"]
    out["scroll_thumb"] = out["dim"]
    return out


def contrast_failures(tokens):
    """[(token, ratio)] for every text token under MIN_CONTRAST on a ground it is drawn on."""
    pairs = [(t, g) for t, _, grounds in TEXT_TOKENS for g in grounds] + [("link_hi", "link_hi_bg")]
    return [(t, round(contrast(tokens[t], tokens[g]), 2)) for t, g in pairs
            if contrast(tokens[t], tokens[g]) < MIN_CONTRAST]


def find_skins_dir():
    env = os.environ.get("ENCYC_SKINS")
    for d in ((env,) if env else ()) + SKIN_DIRS:
        if d and os.path.isdir(d):
            return os.path.normpath(d)
    return None


def load_skins(skins_dir=None):
    """{name: (tokens, header_font_path_or_None)} for every readable `*.json` in the skins folder
    (not `_rejected/`), plus {name: reason} for every skin that did not make it."""
    skins, problems = {}, {}
    skins_dir = skins_dir or find_skins_dir()
    if not skins_dir or not os.path.isdir(skins_dir):
        return skins, problems
    for fname in sorted(os.listdir(skins_dir)):
        if not fname.endswith(".json"):
            continue
        name = fname[:-5]
        try:
            with open(os.path.join(skins_dir, fname), encoding="utf-8") as fh:
                raw = json.load(fh)
            tokens = resolve_tokens(raw.get("colors"))
        except (OSError, ValueError, AttributeError) as exc:
            problems[name] = "unreadable file: %s" % exc
            continue
        failures = contrast_failures(tokens)
        if failures:
            problems[name] = "contrast under %.1f:1: %s" % (MIN_CONTRAST, failures)
            continue
        font = raw.get("font")
        fpath = os.path.join(skins_dir, "fonts", font) if font else None
        skins[name] = (tokens, fpath if fpath and os.path.isfile(fpath) else None)
    return skins, problems


# ---- motion (the only animation in the program) ----------------------------------------------

def ease_out(t):
    """Cubic ease-out, clamped to 0..1: fast start, soft landing."""
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def slide_x(kind, elapsed_ms, duration_ms=MOTION_MS):
    """(x, done) for the MOVING page of a stack transition. The page underneath is drawn at 0.
    kind "push": the new page slides IN from the right (x goes WIDTH -> 0).
    kind "pop":  the old page slides OUT to the right (x goes 0 -> WIDTH).
    Draw the moving page with `theme.origin_x = x`."""
    if kind not in ("push", "pop"):
        raise ValueError(kind)
    p = ease_out(elapsed_ms / float(duration_ms))
    x = int(round(WIDTH * (1 - p))) if kind == "push" else int(round(WIDTH * p))
    return x, elapsed_ms >= duration_ms


def scrollbar_geometry(top, visible, total):
    """((x, y, w, h) track, (x, y, w, h) thumb) or None when everything fits."""
    if total <= visible or visible <= 0:
        return None
    x, w = WIDTH - SCROLL_GUTTER // 2 - 2, 4
    y0 = HEADER_H + 6
    track_h = HEIGHT - FOOTER_H - 6 - y0
    thumb_h = max(16, track_h * visible // total)
    top = min(max(0, top), total - visible)
    thumb_y = y0 + (track_h - thumb_h) * top // (total - visible)
    return (x, y0, w, track_h), (x, thumb_y, w, thumb_h)


# ---- the Theme ---------------------------------------------------------------------------------

class Theme(object):
    """Fonts, colours and drawing. `renderer` is an SDL_Renderer pointer (or anything with
    `.sdlrenderer`); None gives a measure-only Theme (the validator and selftests use that)."""

    def __init__(self, renderer=None, skin=None, skins_dir=None):
        self.renderer = getattr(renderer, "sdlrenderer", renderer)
        self.origin_x = 0            # every draw is shifted by this; the slide sets it
        if not ttf.TTF_WasInit() and ttf.TTF_Init() != 0:
            raise RuntimeError("SDL2_ttf init failed")
        self.skins, self.skin_problems = load_skins(skins_dir)
        name = skin if skin in self.skins else PREFERRED_SKIN if PREFERRED_SKIN in self.skins else (
            sorted(self.skins)[0] if self.skins else None)
        self.skin = name or "fallback"
        self.colors, head = self.skins[name] if name else (resolve_tokens({}), None)
        env = os.environ.get("ENCYC_FONT")
        reading = next((p for p in ((env,) if env else ()) + READING_FONTS if p and os.path.isfile(p)), None)
        if not reading:
            raise RuntimeError("no reading font found (set ENCYC_FONT)")
        self.faces = {"read": reading, "head": head or reading}
        self._fonts, self._measures, self._tex = {}, {}, {}
        if not self._font("read", SIZE_BODY):
            raise RuntimeError("reading font will not open: %s" % reading)
        if not self._font("head", SIZE_HEADER):
            self.faces["head"] = reading
        # The column: as wide as TARGET_CHARS of ordinary prose in this face, never wider than
        # the screen allows, centred in the space left of the scroll gutter.
        room = WIDTH - SCROLL_GUTTER - 2 * MIN_MARGIN
        self.text_w = min(room, self.measure(_REFERENCE[:TARGET_CHARS], SIZE_BODY))
        self.text_x = (WIDTH - SCROLL_GUTTER - self.text_w) // 2

    # -- fonts and measuring --
    def _font(self, face, size):
        key = (self.faces[face], size)
        if key not in self._fonts:
            self._fonts[key] = ttf.TTF_OpenFont(key[0].encode("utf-8"), size) or None
        return self._fonts[key]

    def measure(self, text, size, face="read"):
        """Pixel width of `text` in the real face."""
        if not text:
            return 0
        key = (face, size, text)
        w = self._measures.get(key)
        if w is None:
            cw, ch = ctypes.c_int(0), ctypes.c_int(0)
            ttf.TTF_SizeUTF8(self._font(face, size), text.encode("utf-8"), ctypes.byref(cw), ctypes.byref(ch))
            w = cw.value
            if len(self._measures) > 8192:   # ponytail: flush-all bound, LRU if churn shows up
                self._measures.clear()
            self._measures[key] = w
        return w

    def line_h(self, size=SIZE_BODY):
        return int(round(size * LINE_SPACING))

    def wrap_spans(self, text, width_px, size, face="read"):
        """[(start, end)] into `text`, one per line, greedy and pixel-accurate: a line holds as
        many words as MEASURE within width_px. `text[start:end]` is exactly the line, so a caller
        maps link offsets onto lines without re-counting anything. A newline starts a new line; an
        empty paragraph is an empty line; a single word wider than the column is cut."""
        if not text:
            return []
        fits = lambda s, e: self.measure(text[s:e], size, face) <= width_px
        out, pos = [], 0
        for para in text.split("\n"):
            start = end = None
            for m in re.finditer(r"\S+", para):
                ws, we = m.start() + pos, m.end() + pos
                if start is not None and fits(start, we):
                    end = we
                    continue
                if start is not None:
                    out.append((start, end))
                start, end = ws, we
                while end - start > 1 and not fits(start, end):
                    lo, hi = 1, end - start - 1          # longest prefix that fits, at least 1 char
                    while lo < hi:
                        mid = (lo + hi + 1) // 2
                        lo, hi = (mid, hi) if fits(start, start + mid) else (lo, mid - 1)
                    out.append((start, start + lo))
                    start += lo
            out.append((start, end) if start is not None else (pos, pos))
            pos += len(para) + 1
        return out

    def wrap(self, text, width_px, size, face="read"):
        """Lines, pixel-accurate. See wrap_spans."""
        return [text[s:e] for s, e in self.wrap_spans(text, width_px, size, face)]

    def fit(self, text, width_px, size, face="read"):
        """`text`, cut with an ellipsis if it is wider than width_px."""
        if self.measure(text, size, face) <= width_px:
            return text
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            lo, hi = (mid, hi) if self.measure(text[:mid].rstrip() + "\u2026", size, face) <= width_px else (lo, mid - 1)
        return text[:lo].rstrip() + "\u2026"

    # -- layout (pure, testable without a screen) --
    def header_layout(self, left, right):
        """(left text as drawn, left x, right x): right is never cut, left gives way."""
        right_x = WIDTH - PAD - self.measure(right, SIZE_CAPTION)
        face = "head" if self._covers("head", left) else "read"
        return self.fit(left, right_x - 2 * PAD, SIZE_HEADER, face), face, right_x

    def footer_layout(self, hints):
        """[(key_x, key, meaning_x, meaning, key_color)] packed left to right inside the footer.
        A hint is (key, meaning) or (key, meaning, key_color) - the third element colours the key, so
        the footer can carry a colour legend (Compare's disputed mark) beside the buttons. Tightens the
        gap between pairs before it drops any; if it must drop, it drops from the END, so a screen
        lists its hints most-important first (B back first)."""
        items = []
        for gap in (20, 12):
            items, x = [], PAD
            for hint in hints:
                key, meaning = hint[0], hint[1]
                kw, mw = self.measure(key, SIZE_FOOTER), self.measure(meaning, SIZE_FOOTER)
                if x + kw + 6 + mw > WIDTH - PAD:
                    break
                items.append((x, key, x + kw + 6, meaning, hint[2] if len(hint) > 2 else "footer_key"))
                x += kw + 6 + mw + gap
            if len(items) == len(hints):
                break
        return items

    def _covers(self, face, text):
        if self.faces[face] == self.faces["read"]:
            return True
        font = self._font(face, SIZE_HEADER)
        return all(ord(c) < 128 or (ord(c) <= 0xFFFF and ttf.TTF_GlyphIsProvided(font, ord(c))) for c in text)

    # -- drawing --
    def _ink(self, color):
        return self.colors[color] if isinstance(color, str) else tuple(color)

    def fill(self, x, y, w, h, color):
        c = self._ink(color)
        sdl2.SDL_SetRenderDrawColor(self.renderer, c[0], c[1], c[2], c[3] if len(c) > 3 else 255)
        sdl2.SDL_RenderFillRect(self.renderer, sdl2.SDL_Rect(x + self.origin_x, y, w, h))

    def draw_text(self, text, x, y, size, color, face="read"):
        """Draws one line; returns its width. `color` is a token name."""
        if not text:
            return 0
        c = self._ink(color)
        key = (face, size, text, c)
        entry = self._tex.get(key)
        if entry is None:
            surf = ttf.TTF_RenderUTF8_Blended(self._font(face, size), text.encode("utf-8"),
                                              sdl2.SDL_Color(c[0], c[1], c[2], 255))
            if not surf:
                return 0
            w, h = surf.contents.w, surf.contents.h
            tex = sdl2.SDL_CreateTextureFromSurface(self.renderer, surf)
            sdl2.SDL_FreeSurface(surf)
            if len(self._tex) >= 512:          # ponytail: flush-all bound, LRU if a page thrashes it
                self.free_textures()
            entry = self._tex[key] = (tex, w, h)
        tex, w, h = entry
        sdl2.SDL_RenderCopy(self.renderer, tex, None, sdl2.SDL_Rect(x + self.origin_x, y, w, h))
        return w

    def draw_header(self, left, right):
        """Page name left, "3/7 · The hardware" right. Always answers "where am I"."""
        self.fill(0, 0, WIDTH, HEADER_H, "header_bg")
        self.fill(0, HEADER_H - 1, WIDTH, 1, "rule")
        text, face, right_x = self.header_layout(left, right)
        self.draw_text(text, PAD, (HEADER_H - ttf.TTF_FontHeight(self._font(face, SIZE_HEADER))) // 2,
                       SIZE_HEADER, "header", face)
        self.draw_text(right, right_x, (HEADER_H - ttf.TTF_FontHeight(self._font("read", SIZE_CAPTION))) // 2,
                       SIZE_CAPTION, "header")

    def draw_footer(self, hints):
        """[("A", "open"), ("B", "back"), ...]. Always answers "what can I press"."""
        y0 = HEIGHT - FOOTER_H
        self.fill(0, y0, WIDTH, FOOTER_H, "footer_bg")
        self.fill(0, y0, WIDTH, 1, "rule")
        ty = y0 + (FOOTER_H - ttf.TTF_FontHeight(self._font("read", SIZE_FOOTER))) // 2
        for kx, key, mx, meaning, key_color in self.footer_layout(hints):
            self.draw_text(key, kx, ty, SIZE_FOOTER, key_color)
            self.draw_text(meaning, mx, ty, SIZE_FOOTER, "footer")

    def draw_scrollbar(self, top, visible, total):
        """Right-edge position indicator, in lines. Nothing is drawn when it all fits."""
        geo = scrollbar_geometry(top, visible, total)
        if geo:
            self.fill(*geo[0], color="scroll_track")
            self.fill(*geo[1], color="scroll_thumb")

    def free_textures(self):
        for tex, _, _ in self._tex.values():
            sdl2.SDL_DestroyTexture(tex)
        self._tex.clear()

    def close(self):
        """Call BEFORE TTF_Quit / SDL_Quit."""
        self.free_textures()
        for f in self._fonts.values():
            if f:
                ttf.TTF_CloseFont(f)
        self._fonts.clear()


# A plain English paragraph: the ruler the text column is sized with and the selftest reads.
_REFERENCE = ("The Motorola 68000 at its heart was not a games processor at all. It was the chip "
              "inside the Apple Macintosh and the Sun workstation, and Sega bought it because it was "
              "cheap by 1988 and because Yu Suzuki's arcade boards already ran on one. The console "
              "sold slowly in Japan, where the Famicom and the PC Engine held the market, but in "
              "North America a new chief executive cut the price, bundled Sonic the Hedgehog with "
              "every machine, and turned a distant second place into a fight that lasted five years.")


# ---- selftest ----------------------------------------------------------------------------------

def _selftest():
    # type scale: the hard rule
    assert SIZE_BODY >= 20, "body text is %dpx; the design floor is 20px" % SIZE_BODY
    assert HEADER_H == 40 and FOOTER_H == 32
    assert (HEIGHT - HEADER_H - FOOTER_H) // int(round(SIZE_BODY * LINE_SPACING)) >= 12

    # colour maths against known WCAG values
    assert parse_hex("#FF000080") == (255, 0, 0, 128) and parse_hex("0a0B0c") == (10, 11, 12, 255)
    for bad in ("#12345", "#GG0000", ""):
        try:
            parse_hex(bad)
            raise AssertionError("parsed %r" % bad)
        except ValueError:
            pass
    assert abs(contrast((0, 0, 0), (255, 255, 255)) - 21.0) < 1e-9
    assert abs(contrast((119, 119, 119), (255, 255, 255)) - 4.48) < 0.01    # the classic just-fail grey
    assert contrast((118, 118, 118), (255, 255, 255)) >= 4.5
    # a token whose first candidate fails falls through to one that reads
    toks = resolve_tokens({"bg": "#000000", "muted": "#101010", "fg": "#FFFFFF"})
    assert toks["dim"] == (255, 255, 255, 255)
    assert contrast_failures(resolve_tokens({"bg": "#000000", "fg": "#222222"}))[0][0] == "body"
    # dim reads on the background but NOT on the surface: it must fall back, and say so
    fb = []
    toks = resolve_tokens({"bg": "#000000", "surface": "#303030", "muted": "#909090", "fg": "#FFFFFF"}, fb)
    assert contrast(parse_hex("#909090"), toks["background"]) >= MIN_CONTRAST
    assert toks["dim"] == (255, 255, 255, 255) and ("dim", "muted", "fg", 4.13) in fb, fb
    assert not contrast_failures(toks)
    assert ("dim", 4.13) in contrast_failures(dict(toks, dim=parse_hex("#909090")))   # the pair IS checked

    # contrast in EVERY skin found (and the fallback): computed, and the failing skin named
    assert not contrast_failures(resolve_tokens({})), "fallback skin fails contrast"
    skins_dir = find_skins_dir()
    assert skins_dir, "Row Stack skins folder not found from %s" % HERE
    names = sorted(f[:-5] for f in os.listdir(skins_dir) if f.endswith(".json"))
    assert names, "no skins in %s" % skins_dir
    bad, swapped = [], []
    for name in names:
        fb = []
        with open(os.path.join(skins_dir, name + ".json"), encoding="utf-8") as fh:
            tokens = resolve_tokens(json.load(fh).get("colors"), fb)
        if contrast_failures(tokens):
            bad.append("%s (failing %s)" % (name, contrast_failures(tokens)))
        swapped += ["%s %s %s->%s (%s was %.2f:1)" % (name, t, want, used, want, r) for t, want, used, r in fb]
    assert not bad, "skins under %.1f:1: %s" % (MIN_CONTRAST, "; ".join(bad))
    th = Theme(None)
    assert th.skin == PREFERRED_SKIN and not th.skin_problems, th.skin_problems
    assert set(th.colors) == set(TOKENS)
    assert Theme(None, skins_dir=os.path.join(HERE, "no-such-dir")).skin == "fallback"

    # wrap: pixel-accurate, greedy, exact substrings
    w, size = th.text_w, SIZE_BODY
    lines = th.wrap(_REFERENCE, w, size)
    assert len(lines) > 3
    for line in lines:
        assert th.measure(line, size) <= w, "line wider than column: %r" % line
    assert " ".join(lines) == _REFERENCE, "wrap lost or changed text"
    words = _REFERENCE.split()
    i = 0
    for line in lines[:-1]:
        i += len(line.split())
        assert th.measure(line + " " + words[i], size) > w, "greedy wrap left room: %r" % line
    mean = sum(len(l) for l in lines[:-1]) / float(len(lines) - 1)
    assert 50 <= mean <= 60, "body lines average %.1f chars; the design wants 50-60 (face %s, column %dpx)" % (
        mean, th.faces["read"], w)
    assert th.text_x >= MIN_MARGIN and th.text_x + w <= WIDTH - SCROLL_GUTTER - MIN_MARGIN + 1
    # characters are NOT the unit: same count, very different glyph widths, different line counts
    narrow, wide = " ".join(["iiii"] * 60), " ".join(["WWWW"] * 60)
    assert len(th.wrap(wide, w, size)) >= 2 * len(th.wrap(narrow, w, size))
    # spans index the original string, extra whitespace and all
    txt = "alpha  beta\n\ngamma"
    spans = th.wrap_spans(txt, w, size)
    assert [txt[s:e] for s, e in spans] == ["alpha  beta", "", "gamma"] and spans[2] == (13, 18)
    assert th.wrap("", w, size) == []
    long_word = "x" * 200
    cut = th.wrap(long_word, 100, size)
    assert "".join(cut) == long_word and len(cut) > 1 and all(th.measure(l, size) <= 100 for l in cut)
    assert th.wrap("W", 1, size) == ["W"]               # never loops on a glyph wider than the column

    # header: right side intact, left side gives way with an ellipsis
    text, face, right_x = th.header_layout("A MACHINE NAME FAR TOO LONG FOR ANY HEADER AT ALL " * 3,"3/7 \u00b7 The hardware")
    assert text.endswith("\u2026") and PAD + th.measure(text, SIZE_HEADER, face) <= right_x - PAD
    assert right_x + th.measure("3/7 \u00b7 The hardware", SIZE_CAPTION) == WIDTH - PAD
    assert th.header_layout("MEGA DRIVE", "3/7")[0] == "MEGA DRIVE"

    # footer: fits, keeps order, drops from the end only when it must
    short = [("L/R", "chapter"), ("A", "open"), ("B", "back"), ("Y", "find")]
    lay = th.footer_layout(short)
    assert [k for _, k, _, _, _ in lay] == ["L/R", "A", "B", "Y"]
    assert all(mx + th.measure(m, SIZE_FOOTER) <= WIDTH - PAD for _, _, mx, m, _ in lay)
    assert all(lay[i][2] + th.measure(lay[i][3], SIZE_FOOTER) < lay[i + 1][0] for i in range(len(lay) - 1))
    assert all(c == "footer_key" for *_, c in lay)            # plain hints keep the key colour
    legend = th.footer_layout([("B", "back"), ("■", "disputed", "link")])
    assert legend[1][1] == "■" and legend[1][4] == "link"  # a colour legend keeps its colour
    many = [("B", "back")] + [("K%d" % i, "a meaning") for i in range(12)]
    lay = th.footer_layout(many)
    assert 1 < len(lay) < len(many) and lay[0][1] == "B"
    assert lay[-1][2] + th.measure(lay[-1][3], SIZE_FOOTER) <= WIDTH - PAD

    # scrollbar geometry
    assert scrollbar_geometry(0, 13, 13) is None and scrollbar_geometry(0, 13, 5) is None
    track, thumb = scrollbar_geometry(0, 13, 130)
    assert thumb[1] == track[1] and abs(thumb[3] - track[3] // 10) <= 1
    track, thumb = scrollbar_geometry(117, 13, 130)
    assert thumb[1] + thumb[3] == track[1] + track[3]
    assert scrollbar_geometry(999, 13, 130) == scrollbar_geometry(117, 13, 130)
    assert scrollbar_geometry(0, 1, 10000)[1][3] == 16
    assert track[0] + track[2] <= WIDTH and track[0] >= th.text_x + th.text_w

    # motion
    assert 150 <= MOTION_MS <= 200
    assert ease_out(0) == 0 and ease_out(1) == 1 and ease_out(2) == 1 and ease_out(0.5) > 0.5
    assert slide_x("push", 0) == (WIDTH, False) and slide_x("push", MOTION_MS) == (0, True)
    assert slide_x("pop", 0) == (0, False) and slide_x("pop", MOTION_MS) == (WIDTH, True)
    xs = [slide_x("push", t)[0] for t in range(0, MOTION_MS + 1, 10)]
    assert all(a >= b for a, b in zip(xs, xs[1:])) and xs[0] > xs[1]
    ys = [slide_x("pop", t)[0] for t in range(0, MOTION_MS + 1, 10)]
    assert all(a <= b for a, b in zip(ys, ys[1:]))

    # drawing, on a real (software) renderer
    surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
    ren = sdl2.SDL_CreateSoftwareRenderer(surf)
    assert ren, "software renderer failed"
    dt = Theme(ren, skin="cobalt")
    assert dt.skin == "cobalt" and dt.faces["head"].endswith("Cabin-Bold.ttf")
    buf = (ctypes.c_uint8 * (4 * WIDTH * HEIGHT))()

    def pixel(x, y):
        sdl2.SDL_RenderReadPixels(ren, sdl2.SDL_Rect(0, 0, WIDTH, HEIGHT), sdl2.SDL_PIXELFORMAT_RGBA32, buf, WIDTH * 4)
        i = (y * WIDTH + x) * 4
        return tuple(buf[i:i + 3])

    near = lambda a, b: all(abs(p - q) <= 3 for p, q in zip(a, b))
    dt.fill(0, 0, WIDTH, HEIGHT, "background")
    dt.draw_header("MEGA DRIVE", "3/7 \u00b7 The hardware")
    dt.draw_footer(short)
    assert near(pixel(WIDTH // 2, 1), dt.colors["header_bg"])
    assert near(pixel(WIDTH // 2, HEADER_H - 1), dt.colors["rule"])
    assert near(pixel(WIDTH // 2, HEIGHT - 2), dt.colors["footer_bg"])
    assert near(pixel(WIDTH // 2, HEIGHT // 2), dt.colors["background"])
    header_ink = [pixel(x, HEADER_H // 2) for x in range(PAD, PAD + 60)]
    assert any(near(p, dt.colors["header"]) for p in header_ink), "header text not drawn"
    dt.draw_text("\u2588", 100, 100, SIZE_BODY, "body")       # a full block: solid ink
    assert near(pixel(105, 112), dt.colors["body"])
    dt.draw_scrollbar(0, 13, 130)
    (tx, ty, _, _), (_, _, _, thh) = scrollbar_geometry(0, 13, 130)
    assert near(pixel(tx + 1, ty + 2), dt.colors["scroll_thumb"])
    assert near(pixel(tx + 1, ty + thh + 4), dt.colors["scroll_track"])
    dt.origin_x = WIDTH // 2                                  # the slide shifts every draw
    dt.fill(0, 200, WIDTH, 10, "link")
    dt.origin_x = 0
    assert near(pixel(WIDTH // 2 - 2, 205), dt.colors["background"])
    assert near(pixel(WIDTH // 2 + 2, 205), dt.colors["link"])
    dt.close()
    th.close()
    sdl2.SDL_DestroyRenderer(ren)
    sdl2.SDL_FreeSurface(surf)
    print("theme.py selftest OK - %d skins, column %dpx, %.1f chars/line, face %s"
          % (len(names), w, mean, os.path.basename(th.faces["read"])))
    print("colour fallbacks (first-choice colour under %.1f:1, replaced): %s"
          % (MIN_CONTRAST, "; ".join(swapped) or "none"))


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
