"""Rasterises the mockup's tile drawings (`archives/gaming-records/rowstack-build/system-view-redesign/mockup.html`: the genre
pictograms and the five System-section pictograms, all SVG), plus a handful drawn straight in this
file (the six Collections cards, item 24; the System row's "Look"/theme-picker section, settings.py
key "themes"), into 150x100 transparent PNGs in `tiles/`, one file per tile, named as `rows.py` and
`settings.py` expect: `console-<folder>.png`, `genre-<slug>.png`, `section-<key>.png`,
`collection-<key>.png`. PC only (Playwright + Chromium; `python -m playwright install chromium`
once). Never deployed; overwrites only `tiles/*.png`; touches nothing in the mockup.

    python make_tiles.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))       # the tile-naming rules live with the tile names
from rows import ACC_SUFFIX, FLAT_TILE_PREFIXES   # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402  (PC only; `--masks` needs only PIL)
# the page stayed with its run evidence, which the vault archives at archives/gaming-records/rowstack-build/
MOCKUP = os.path.join(HERE, "..", "..", "..", "archives", "gaming-records", "rowstack-build", "system-view-redesign", "mockup.html")
OUT = os.path.join(HERE, "tiles")
# 300x200: the card draws art 244 wide (ui_rows.TILE_ART_W), and 150x100 art was being blown
# up 1.6x - soft edges next to the console photographs, which are 300x200 (owner 2026-09-14).
W, H = 300, 200

# item 24: Collections row art, drawn in the mockup's own genre-pictogram idiom (viewBox 0 0 120 80,
# the two-colour I/A scheme from mockup.html's `const I=...,A=...`) so the six read as one set with
# the genre tiles. Built here in Python, not pulled from the mockup page, since the collections cards
# have no JS-side art array to read.
_I, _A = "#d7dbe8", "#7fd1b9"
_D = "#171b27"      # the interior dark the mockup's own art uses (`mockup.html` const BG)


def _rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _unmix(c, I, A, D):
    """How much of `I` and of `A` the colour `c` holds, treating `D` as nothing.

    `c` is modelled as `wI*I + wA*A + wD*D` with the three weights summing to 1 - which, after
    substituting `wD = 1 - wI - wA`, is three equations (one per channel) in two unknowns. Solved by
    least squares, so an anti-aliased pixel halfway between the two inks comes back as 0.5/0.5 and
    the two masks still add up to a solid pixel.

    Returns weights clamped to the simplex: each in 0..1, and never summing past 1.
    """
    u = [I[i] - D[i] for i in range(3)]
    v = [A[i] - D[i] for i in range(3)]
    b = [c[i] - D[i] for i in range(3)]
    dot = lambda p, q: p[0] * q[0] + p[1] * q[1] + p[2] * q[2]
    uu, uv, vv = dot(u, u), dot(u, v), dot(v, v)
    det = uu * vv - uv * uv
    if det == 0:                      # the two inks are the same colour; nothing to separate
        return (max(0.0, min(1.0, dot(u, b) / float(uu or 1))), 0.0)
    wi = (dot(u, b) * vv - dot(v, b) * uv) / float(det)
    wa = (dot(v, b) * uu - dot(u, b) * uv) / float(det)
    wi, wa = max(0.0, min(1.0, wi)), max(0.0, min(1.0, wa))
    total = wi + wa
    if total > 1.0:                   # clamping can push the pair past solid; scale back onto it
        wi, wa = wi / total, wa / total
    return wi, wa


def write_masks(path):
    """Split the flat pictogram at `path` into the two single-ink masks the card draws it from.

    `<stem>.png` is REWRITTEN as the primary-ink mask and `<stem><ACC_SUFFIX>.png` written beside
    it as the second.

    A mask is WHITE, and carries its shape in ALPHA - the same contract `make_icons.py` already
    writes the six metadata icons to ("plain white so ui_gpage.py can tint them per theme at draw
    time"). That is forced by how the colour is applied: SDL's colour-mod MULTIPLIES, so white
    becomes the skin's ink exactly and alpha is the only channel left to say how much ink a pixel
    gets. Writing a pixel's brightness into the mask's colour instead is what broke the first
    version - every anti-aliased edge came out a flat mid-tone at full opacity rather than a blend,
    and the third ink `_D` became a solid 12 %-brightness smear.

    ⚠ **The two masks together MUST reproduce the source tile's own alpha.** A pixel is not "one of
    the inks, fading to nothing" - along a boundary between the two inks it is a BLEND OF BOTH, and
    assigning it to whichever it is nearer leaves the other mask empty there. The pair then adds up
    to less than a solid pixel and the card shows through the seam as a thin, serrated dark line
    (owner-reported 2026-09-14 on `rpg` and `explore`; measured afterwards on 36 of the 52 tiles,
    down to 36/255 total coverage on `explore`). So every pixel is UNMIXED into how much of each
    reference colour it holds, rather than classified as one of them.

    `_D` is not a third colour a skin could choose: in the source art it is a detail stroke drawn
    ON the light shape - a ball's seams, a book's text lines, a trigger guard. Here it is the
    ABSENCE of ink, so it falls out of the coverage formula at alpha 0 and the card shows through
    it. That is what makes it invert with the skin: a dark seam on a light skin, a light one on a
    dark skin.

    A tile that is ALREADY a mask - every opaque pixel on the grey axis - is left alone, so running
    this twice cannot flatten a tile's accent away.
    """
    from PIL import Image                      # PC only, like the rest of this file

    im = Image.open(path).convert("RGBA")
    src = im.load()
    w, h = im.size
    if all(src[x, y][3] == 0 or src[x, y][0] == src[x, y][1] == src[x, y][2]
           for y in range(h) for x in range(w)):
        return False                           # already split; nothing to take apart
    ink, acc = Image.new("RGBA", (w, h), (0, 0, 0, 0)), Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pi, pa = ink.load(), acc.load()
    I, A, D = _rgb(_I), _rgb(_A), _rgb(_D)
    has_acc = False
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            if a == 0:
                continue
            c = (r, g, b)
            wi, wa = _unmix(c, I, A, D)
            oi, oa = int(round(a * wi)), int(round(a * wa))
            if oi > 0:
                pi[x, y] = (255, 255, 255, oi)
            if oa > 0:
                pa[x, y] = (255, 255, 255, oa)
                has_acc = True
    ink.save(path)
    side = path[:-4] + ACC_SUFFIX + ".png"
    if has_acc:
        acc.save(side)
    elif os.path.isfile(side):
        os.remove(side)                        # this tile no longer has a second ink
    return True


def _rect(x, y, w, h, f, rx=0):
    return '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (x, y, w, h, rx, f)


def _stroke_rect(x, y, w, h, s, sw=5, rx=6):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="none" stroke="%s" '
            'stroke-width="%s"/>') % (x, y, w, h, rx, s, sw)


def _circle(cx, cy, r, f):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (cx, cy, r, f)


def _stroke_circle(cx, cy, r, s, sw=3):
    return '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (cx, cy, r, s, sw)


def _path(d, f):
    return '<path d="%s" fill="%s"/>' % (d, f)


def _stroke_path(d, s, w=3):
    return ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" '
            'stroke-linejoin="round"/>') % (d, s, w)



def _poly(points, f):
    return '<polygon points="%s" fill="%s"/>' % (points, f)


def _line(x1, y1, x2, y2, s, w=4):
    return ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round"/>') % (x1, y1, x2, y2, s, w)


def _ellipse(cx, cy, rx, ry, f):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/>' % (cx, cy, rx, ry, f)



def _group(transform, inner):
    return '<g transform="%s">%s</g>' % (transform, inner)


def _svg(inner):
    return '<svg viewBox="0 0 120 80" aria-hidden="true">%s</svg>' % inner


_STAR = ("M60 10 L67.64 31.48 L90.44 32.11 L72.36 46.02 L78.81 67.89 L60 55 L41.19 67.89 "
         "L47.64 46.02 L29.56 32.11 L52.36 31.49 Z")

COLLECTIONS = {
    # a solid five-point star, drawn as a real polygon (not a font glyph) - item 24's own complaint
    "collection-favorites": _svg(_path(_STAR, _I) + _circle(52, 24, 3, _A)),
    # ONE ring that is also the arrow, with the dial inside it. The old mark drew a circular arrow
    # AROUND a separate clock circle: two rings of nearly the same size crossing each other, the
    # clock pushed off centre, and a triangle floating loose at the end of the arc - a tangle at
    # card size (owner 2026-09-14: "the last played icon is shitty"). Here the clock's own rim is
    # the arc, it has ONE gap at the top, and the arrowhead caps the arc's top-RIGHT end pointing
    # LEFT: anticlockwise, the "back in time" direction. Pointing it the other way reads as
    # refresh/redo, a different idea entirely.
    "collection-played": _svg(
        _stroke_path("M37.9 24.5 A27 27 0 1 0 64.7 13.4", _I, 8) +
        _path("M44.0 9.8 L64.2 4.7 L61.2 21.4 Z", _I) +
        _stroke_path("M60 40 L60 26", _A, 6) + _stroke_path("M60 40 L72 46", _A, 6) +
        _circle(60, 40, 4.5, _A)),
    # a 2x2 stack/grid of cards, one accented
    "collection-all": _svg(_rect(24, 12, 32, 24, _I, 3) + _rect(64, 12, 32, 24, _I, 3) +
                            _rect(24, 44, 32, 24, _I, 3) + _rect(64, 44, 32, 24, _A, 3)),
    # a card outline with a bookmark ribbon - a tagged/custom collection
    "collection-custom": _svg(_stroke_rect(18, 14, 84, 54, _I) +
                               _path("M48 14 L72 14 L72 40 L60 30 L48 40 Z", _A)),
    # a card outline with a plus - make a new collection
    "collection-new": _svg(_stroke_rect(18, 14, 84, 54, _I) + _rect(54, 20, 12, 42, _A, 2) +
                            _rect(39, 35, 42, 12, _A, 2)),
    # a card outline with a minus - remove a collection
    "collection-remove": _svg(_stroke_rect(18, 14, 84, 54, _I) + _rect(39, 35, 42, 12, _A, 2)),
}

# The System row's six section pictograms. They used to be screenshotted out of mockup.html; that
# file is gone, so they are drawn here like the collection set - same viewBox, same two colours, so
# a System card and a Genres card read as one family (owner 2026-09-14: standardise the cards).
SECTIONS = {
    # the handheld itself, seen face on: body, screen, d-pad, two buttons. It replaced the crossed
    # wrench of the retired Tools card (menu-absorb run 2026-09-14) - this card is not "tools", it
    # is the machine, and the picture says so at a glance on a 3.5" screen.
    "section-device": _svg(
        _rect(14, 18, 92, 46, _I, 12) +
        _rect(44, 26, 32, 30, _A, 3) +
        _rect(23, 38, 18, 6, _A, 2) + _rect(29, 32, 6, 18, _A, 2) +
        _circle(88, 34, 5, _A) + _circle(96, 47, 5, _A)),
    # three arcs and a dot - a wi-fi mark
    "section-network": _svg(
        _stroke_path("M24 34 A52 52 0 0 1 96 34", _I, 9) +
        _stroke_path("M38 48 A32 32 0 0 1 82 48", _I, 9) +
        _stroke_path("M50 60 A14 14 0 0 1 70 60", _A, 9) + _circle(60, 70, 5, _A)),
    # a speedometer arc with a bolt through it
    "section-performance": _svg(
        _stroke_path("M22 62 A40 40 0 0 1 98 62", _I, 9) +
        _path("M66 14 L48 44 L60 44 L54 70 L76 38 L63 38 Z", _A)),
    # books standing on a shelf, one accented
    "section-library": _svg(
        _rect(26, 20, 11, 42, _I, 2) + _rect(40, 26, 11, 36, _I, 2) +
        _rect(54, 16, 11, 46, _A, 2) + _rect(68, 24, 11, 38, _I, 2) +
        _rect(82, 20, 11, 42, _I, 2) + _rect(22, 64, 76, 6, _I, 3)),
    # a folder with a memory card tucked into it
    "section-files": _svg(
        _path("M18 20 H48 L55 28 H102 V62 H18 Z", _I) +
        _rect(70, 40, 24, 28, _A, 3) + _rect(75, 45, 4, 9, _I, 1) + _rect(82, 45, 4, 9, _I, 1) +
        _rect(89, 45, 4, 9, _I, 1)),
    # a disc half filled, half outlined - appearance
    "section-themes": _svg(_stroke_circle(60, 40, 28, _I, 4) +
                           _path("M60 12 A28 28 0 0 1 60 68 Z", _I) +
                           _circle(50, 26, 4, _A)),
}

# The 20 pictures a custom collection can wear (rows.COLLECTION_ICONS names the same keys, in the
# same order the picker shows them). Drawn to collide with NOTHING already on screen: not the star,
# clock or grid the three built-in collections use, and not one of the twenty genre pictograms
# (owner 2026-09-14: "star is already taken by favorites").
ICONS = {
    "heart": _svg(_path("M60 68 C26 48 20 34 29 25 C38 16 53 19 60 30 C67 19 82 16 91 25 "
                        "C100 34 94 48 60 68 Z", _I) + _path("M40 28 C35 30 34 35 36 40", _A)
                  + _stroke_path("M40 28 C35 30 34 35 36 40", _A, 4)),
    "trophy": _svg(_path("M42 12 H78 V34 A18 18 0 0 1 42 34 Z", _I) +
                   _stroke_path("M42 18 H30 A10 10 0 0 0 42 32", _I, 5) +
                   _stroke_path("M78 18 H90 A10 10 0 0 1 78 32", _I, 5) +
                   _rect(55, 50, 10, 10, _I, 1) + _rect(42, 60, 36, 9, _A, 2)),
    "crown": _svg(_path("M24 58 L18 22 L38 36 L60 14 L82 36 L102 22 L96 58 Z", _I) +
                  _rect(24, 60, 72, 9, _A, 2)),
    "flame": _svg(_path("M60 10 C74 28 90 34 86 50 C83 63 72 70 60 70 C48 70 37 63 34 50 "
                        "C31 36 44 34 48 22 C52 32 56 30 60 10 Z", _I) +
                  _path("M60 40 C67 48 70 52 68 58 C66 64 62 66 58 65 C53 64 51 59 53 54 "
                        "C55 49 59 47 60 40 Z", _A)),
    "hourglass": _svg(_rect(32, 12, 56, 8, _I, 2) + _rect(32, 60, 56, 8, _I, 2) +
                      _path("M38 20 H82 L64 40 L82 60 H38 L56 40 Z", _I) +
                      _path("M60 40 L74 55 H46 Z", _A)),
    "gamepad": _svg(_path("M34 28 H86 A22 22 0 0 1 86 66 H34 A22 22 0 0 1 34 28 Z", _I) +
                    _rect(40, 42, 20, 7, _A, 2) + _rect(46, 36, 8, 19, _A, 2) +
                    _circle(78, 42, 6, _A) + _circle(88, 52, 6, _A)),
    "dice": _svg(_stroke_rect(30, 14, 56, 56, _I, 6, 10) + _circle(46, 30, 6, _A) +
                 _circle(70, 30, 6, _A) + _circle(58, 42, 6, _A) + _circle(46, 54, 6, _A) +
                 _circle(70, 54, 6, _A)),
    "skull": _svg(_path("M60 10 C82 10 94 25 94 42 C94 53 88 58 84 61 L84 70 H36 L36 61 "
                        "C32 58 26 53 26 42 C26 25 38 10 60 10 Z", _I) +
                  _circle(46, 40, 8, _A) + _circle(74, 40, 8, _A) +
                  _rect(54, 52, 12, 8, _A, 2)),
    "ghost": _svg(_path("M28 70 V38 A32 32 0 0 1 92 38 V70 L80 60 L70 70 L60 60 L50 70 L40 60 Z", _I)
                  + _circle(48, 38, 6, _A) + _circle(72, 38, 6, _A)),
    "alien": _svg(_path("M60 10 C84 10 96 26 96 42 C96 60 78 72 60 72 C42 72 24 60 24 42 "
                        "C24 26 36 10 60 10 Z", _I) +
                  _path("M38 34 C48 34 54 42 50 50 C44 50 36 44 38 34 Z", _A) +
                  _path("M82 34 C72 34 66 42 70 50 C76 50 84 44 82 34 Z", _A)),
    "rocket": _svg(_path("M60 8 C74 22 80 38 80 54 H40 C40 38 46 22 60 8 Z", _I) +
                   _path("M40 40 L26 58 L40 56 Z", _I) + _path("M80 40 L94 58 L80 56 Z", _I) +
                   _circle(60, 34, 9, _A) + _path("M50 58 H70 L64 72 H56 Z", _A)),
    "bomb": _svg(_circle(54, 48, 26, _I) + _rect(62, 14, 12, 12, _I, 2) +
                 _stroke_path("M72 16 C84 6 94 10 96 20", _A, 5) + _circle(98, 22, 6, _A)),
    "lightning": _svg(_path("M70 6 L34 46 L54 46 L46 74 L86 32 L64 32 Z", _A) +
                      _stroke_path("M70 6 L34 46 L54 46 L46 74 L86 32 L64 32 Z", _I, 5)),
    "gem": _svg(_path("M38 14 H82 L102 36 L60 72 L18 36 Z", _I) +
                _path("M38 14 L46 36 L60 72 L74 36 L82 14", _A) +
                _stroke_path("M38 14 L46 36 L60 72 L74 36 L82 14 M18 36 H102", _A, 4)),
    "coin": _svg(_ellipse(60, 56, 30, 12, _I) + _rect(30, 40, 60, 16, _I) +
                 _ellipse(60, 40, 30, 12, _I) + _ellipse(60, 40, 17, 6, _A)),
    "key": _svg(_stroke_circle(38, 34, 18, _I, 9) + _rect(50, 42, 52, 9, _I, 2) +
                _rect(84, 48, 8, 16, _A, 2) + _rect(68, 48, 8, 12, _A, 2)),
    "robot": _svg(_stroke_rect(28, 22, 64, 46, _I, 6, 10) + _circle(46, 42, 7, _A) +
                  _circle(74, 42, 7, _A) + _rect(52, 56, 16, 6, _A, 2) +
                  _rect(56, 6, 8, 14, _I, 2) + _circle(60, 6, 6, _A)),
    "paw": _svg(_ellipse(60, 56, 25, 18, _I) + _ellipse(28, 34, 9, 12, _A) +
                _ellipse(48, 22, 9, 13, _A) + _ellipse(72, 22, 9, 13, _A) +
                _ellipse(92, 34, 9, 12, _A)),
    "moon": _svg(_path("M72 6 A34 34 0 1 0 72 74 A46 46 0 1 1 72 6 Z", _I) +
                 _circle(90, 24, 5, _A) + _circle(99, 44, 4, _A)),
    "leaf": _svg(_path("M96 10 C56 10 24 28 24 54 C24 64 30 70 38 70 C66 70 96 46 96 10 Z", _I) +
                 _stroke_path("M92 16 C66 26 48 44 38 68", _A, 5)),
}

# mockup console name -> the card's system folder (rows.CONSOLES carries the same pairs)
FOLDERS = {
    "NES": "nes", "Famicom": "famicom", "Disk System": "fds", "Game Boy": "gb",
    "Super Nintendo": "snes", "Super Famicom": "sfc", "Virtual Boy": "virtualboy",
    "Nintendo 64": "n64", "Game Boy Color": "gbc", "Pokémon mini": "pokemonmini",
    "Game Boy Advance": "gba", "SG-1000": "sg-1000", "Master System": "mastersystem",
    "Mega Drive": "megadrive", "Game Gear": "gamegear", "Sega CD": "segacd", "32X": "sega32x",
    "Dreamcast": "dreamcast", "PlayStation": "psx", "PSP": "psp", "PC Engine": "pcengine",
    "PC Engine CD": "pcenginecd", "SuperGrafx": "supergrafx", "Neo Geo": "neogeo",
    "Neo Geo CD": "neogeocd", "Neo Geo Pocket": "ngp", "NGP Color": "ngpc",
    "Atari 2600": "atari2600", "Atari 5200": "atari5200", "Atari 7800": "atari7800",
    "Lynx": "atarilynx", "Arcade": "arcade", "MAME 2003": "mame2003", "CPS-1": "cps1",
    "CPS-2": "cps2", "CPS-3": "cps3", "Intellivision": "intellivision", "ColecoVision": "coleco",
    "Vectrex": "vectrex", "WonderSwan": "wonderswan", "WonderSwan Color": "wonderswancolor",
    "MSX": "msx", "MSX2": "msx2", "ScummVM": "scummvm", "Ports": "ports",
}

# the page's own arrays -> [[file stem, svg markup]]
COLLECT = """() => {
  const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  return [].concat(
    consoles.map(c => ["console:" + c.name, c.art]),
    genres.map(g => ["genre-" + slug(g.name), g.art]),
    tools.map(t => ["section-" + t.section.key.toLowerCase(), t.art]));
}"""

# one bare svg on a transparent page, sized to the tile
SHOW = """([svg, w, h]) => {
  document.documentElement.style.background = "transparent";
  document.body.style.background = "transparent";
  document.body.innerHTML = '<div id="tile" style="position:fixed;left:0;top:0">' + svg + "</div>";
  const el = document.querySelector("#tile svg");
  el.setAttribute("width", w); el.setAttribute("height", h);
  el.style.cssText = "display:block;width:" + w + "px;height:" + h + "px";
}"""


def main():
    """`python make_tiles.py [--only <prefix>]` - the prefix limits the run to one family of tiles
    (`genre-`, `collection-`, `section-`), so a change to one does not rewrite all of them.

    The console cards are NOT built here - they come from the device's own theme
    (`make_tiles_from_theme.py`). Everything this file writes is a flat pictogram, so every tile it
    writes is split into its two single-ink masks on the way out (`write_masks`).

    The mockup page is REQUIRED whenever genre or section tiles are in scope: it is the only source
    for them. It used to be skipped when missing, which turned a stale path into a run that quietly
    built two thirds of the tiles and reported a lower count with no error."""
    if "--masks" in sys.argv[1:]:
        import glob
        n = sum(1 for pre in FLAT_TILE_PREFIXES
                for f in sorted(glob.glob(os.path.join(OUT, pre + "*.png")))
                if ACC_SUFFIX not in f and write_masks(f))
        print("%d tiles split into masks in %s" % (n, OUT))
        return n or 1

    only = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--only" else None
    need_mockup = only is None or only.startswith(("genre-", "section-"))
    if need_mockup and not os.path.isfile(MOCKUP):
        raise SystemExit("the genre/section tiles are drawn from a page that is not there:\n  %s\n"
                         "pass --only collection- to build just the tiles drawn in this file."
                         % os.path.abspath(MOCKUP))
    os.makedirs(OUT, exist_ok=True)
    drawn = dict(COLLECTIONS)
    drawn.update(SECTIONS)
    # the 20 pickable marks are collection art like any other: same `collection-` prefix, so
    # `rows.py` names one with the icon key alone and `ui_rows.tile_texture` finds it unchanged.
    drawn.update(("collection-" + key, svg) for key, svg in ICONS.items())
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        n = 0
        if need_mockup:
            page.goto("file:///" + os.path.abspath(MOCKUP).replace("\\", "/"))
            page.wait_for_load_state("networkidle")  # the Party & quiz "?" uses the page's web font
            for stem, svg in page.evaluate(COLLECT):
                if stem.startswith("console:"):
                    # NEVER regenerated here: the console cards show the real pictures from the
                    # device's own theme now (assets/make_tiles_from_theme.py owns
                    # `console-*.png`, owner ruling 2026-09-14).
                    continue
                assert re.match(r"^[a-z]+-[a-z0-9-]+$", stem), stem
                if only and not stem.startswith(only):
                    continue
                page.evaluate(SHOW, [svg, W, H])
                page.query_selector("#tile svg").screenshot(
                    path=os.path.join(OUT, stem + ".png"), omit_background=True)
                write_masks(os.path.join(OUT, stem + ".png"))
                n += 1
        else:
            page.goto("about:blank")
        for stem, svg in sorted(drawn.items()):
            if only and not stem.startswith(only):
                continue
            page.evaluate(SHOW, [svg, W, H])
            page.query_selector("#tile svg").screenshot(path=os.path.join(OUT, stem + ".png"),
                                                        omit_background=True)
            write_masks(os.path.join(OUT, stem + ".png"))
            n += 1
        browser.close()
    print("%d tiles in %s" % (n, OUT))
    return n


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
