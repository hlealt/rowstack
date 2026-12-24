"""JSM's look (DESIGN.md): colour tokens, type scale, layout grid, and the party-theme drawing
primitives - glossy highlight bars, rainbow bands, sticker panels, the unicorn loading animation.

The palette is the Pi 3 "Jay's Party Station" theme (owner ask 2026-09-13). Every colour in the app
comes from `C`; every themed shape is drawn here. `ThemeMixin` needs the App's `renderer`, `fill`,
`draw_text`, `draw_centered`, `text` and `app_dir`. Python 3.7.
"""
import ctypes
import json
import math
import os
import random
import textwrap
import time

import sdl2
import sdl2.sdlimage as simg

import albums
import boot_frame

WIDTH, HEIGHT = 640, 480

# ---- type scale (DESIGN.md: 24/20/16 only) ---------------------------------
SIZE_TITLE = 24
# The card face on the type-led rows (Collections, System): those cards have no picture, the
# name IS the picture. A fourth size, because SDL_ttf 2.0.14 cannot resize an open font.
SIZE_CARD = 34
SIZE_ROW = 20
SIZE_SMALL = 16

# ---- colour tokens (DESIGN.md: the only colours in the app) ---------------
C = {
    "bg": (26, 11, 46, 255),          # party theme BackG #1A0B2E
    "surface": (45, 21, 84, 255),     # header / footer / panel body
    "fg": (255, 255, 255, 255),
    "muted": (201, 184, 240, 255),    # lavender secondary text
    "line": (72, 42, 120, 255),       # separators, scrollbar track
    "accent": (147, 51, 234, 255),    # highlight bar (glossed)
    "drop": (255, 90, 103, 255),      # delete tag, errors
    "tag": (255, 210, 63, 255),       # other tags, R1/R2 badges, scrollbar thumb
    "ok": (61, 189, 91, 255),         # ticked boxes
    "outline": (255, 255, 255, 255),  # sticker outline
    "gloss": (255, 255, 255, 56),     # sheen over the top of a bar
    "scrim": (10, 4, 20, 170),
    "tag_blue": (88, 160, 255, 255),   # the `rescrape` tag glyph, and nothing else
    "tag_pink": (255, 110, 199, 255),  # the `category` tag glyph, and nothing else
    # The games list is a readout in its own well, and a skin may ink it differently from the
    # rest of the chrome (owner 2026-09-14: Skin's list is green like the prototype's).
    # Defaults to `fg`, so a skin that says nothing looks exactly as it did.
    "list_ink": (255, 255, 255, 255),
    # A free surface colour for a skin's own recipes - a cursor plate, a lit face, a second
    # ground. It exists because Neon had to borrow `scrim` for its selected plate, which also
    # dims every modal: one colour doing two jobs (asked for 2026-09-14). Defaults to
    # `surface`, so a skin that ignores it sees nothing change.
    "plate": (45, 21, 84, 255),
    # ---- the three roles a skin may set for ART, all OPTIONAL (owner ruling 2026-09-14: "may") --
    # Alpha 0 is the sentinel for "this skin said nothing" - the draw site then picks the colour
    # from the ground the art actually sits on. That fallback is not a nicety: Platinum has LIGHT
    # unselected cards and a DARK selected card, so one fixed value is right on one and wrong on
    # the other. A skin that names a colour takes that on knowingly.
    "icon_ink": (0, 0, 0, 0),      # primary ink of a flat pictogram (genre / collection / section)
    "icon_accent": (0, 0, 0, 0),   # its second ink
    "art_shade": (0, 0, 0, 0),     # the halo that gives console ARTWORK an edge on the bare card
}
# Set-or-not for the three above. A colour IS a 4-tuple, so "did the skin name it" is its alpha.
SKIN_SET = lambda role: C[role][3] != 0

# Which role a skin's omitted one borrows from, per `SKINS.md` Roles. `row` is deliberately absent:
# it is documented as falling back to the program's own gloss bar, because a 18px row and a 324px
# card could never share one recipe.
SURFACE_PARENT = {"tab": "raised", "tab_on": "inset", "panel_title": "chassis"}

# The colours a pictogram's SECOND ink is chosen from when the skin names none. All six are roles a
# skin already authors, so the choice never leaves its own palette.
# ⚠ These are NOT the validator's distinctness set: `TAG_DISTINCT_KEYS` holds six colours 50 redmean
# apart and the two lists differ (this one has `accent` and no `muted`). So a winning candidate
# carries no guarantee of its own - the distinctness term in the score below is what provides it.
ACCENT_CANDIDATES = ("tag", "ok", "drop", "accent", "tag_blue", "tag_pink")

# Resolved pictogram inks per surface role, emptied by `set_theme`. See `ThemeMixin.icon_inks`.
_ICON_INKS = {}
# One icon per tag (owner ask 2026-09-13): a DIFFERENT glyph and colour each, so meaning never rests
# on colour alone. All six glyphs are in DejaVuSans (checked against the console's own font file).
TAG_ICONS = {
    "delete": ("✗", "drop"),
    "broken": ("⚠", "tag"),
    "rescrape": ("↻", "tag_blue"),
    "image": ("▣", "ok"),
    "description": ("¶", "muted"),
    "category": ("◆", "tag_pink"),
}
# ---- SURFACE RECIPES: how a skin draws a box, not just what colour it is -------------------
# Owner 2026-09-14: "I don't need the things for new colours. I want the new designs." A palette
# swap cannot make one skin bevelled and another glow - that is a surface's SHAPE, and it used to
# be hard-coded in the drawing calls. A skin supplies these too now.
#   fill   ("solid", role) | ("gradient", top_role, bottom_role) | ("none",)
#   edge   ("none",) | ("bevel", light_role, dark_role) | ("ring", role, px) | ("glow", role, px)
#   radius 0-12, corners knocked out against the ground colour
# Every colour is a ROLE NAME, never a literal, so the skin's palette drives its shapes. The
# defaults reproduce the pre-2026-09-14 look exactly: flat fill, a 2px tag ring on the selected
# tile, no radius - a skin that sets nothing is pixel-identical to before.
SURFACE_DEFAULTS = {
    "chassis":  {"fill": ("solid", "surface"), "edge": ("none",), "radius": 0},
    "raised":   {"fill": ("solid", "surface"), "edge": ("none",), "radius": 0},
    "inset":    {"fill": ("solid", "bg"), "edge": ("none",), "radius": 0},
    "selected": {"fill": ("solid", "surface"), "edge": ("ring", "tag", 2), "radius": 0},
    # The maker tabs have their own roles (owner 2026-09-14) so a skin can shape the tab strip
    # without moving every card with it. The defaults ARE raised/inset, so a skin that ignores
    # them looks exactly as it did.
    "tab": {"fill": ("solid", "surface"), "edge": ("none",), "radius": 0},
    "tab_on": {"fill": ("solid", "bg"), "edge": ("none",), "radius": 0},
    # Every highlighted ROW - a settings row, a menu row, a picker row, the games list. It was
    # a fixed gloss bar over `accent` that no skin could reach; the default below IS that bar,
    # so nothing changes until a skin says otherwise (owner 2026-09-14).
    "row": {"fill": ("gloss", "accent"), "edge": ("none",), "radius": 0},
    # The modal panel's title band. It borrowed `chassis`, and the titlebar and the band want
    # opposite corners (found by the Sonique pass).
    "panel_title": {"fill": ("solid", "surface"), "edge": ("none",), "radius": 0},
}
SURFACES = dict((k, dict(v)) for k, v in SURFACE_DEFAULTS.items())

# The active skin's typeface. app.py reads FONT["path"] and reopens its three sizes whenever this
# changes (owner 2026-09-14: a skin must be able to change the TYPE, not only the colours - a
# monospace at 16px reads nothing like DejaVu at 16px). None = the program default.
FONT = {"path": None}

# How a skin treats DISPLAY text (SIZE_ROW and up - never the 16px body, which would only get
# muddy). `shadow` is (role, dx, dy): a ghost of the same string drawn 1px away before the letter
# itself. Down-right in a dark role is embossed; down in a LIGHT role is engraved into metal,
# which is the Brushed direction's entire rule and was impossible until 2026-09-14.
TYPE = {"shadow": None, "glow": None}
RADIUS_MAX = 12          # bounded: each corner costs `radius` fills per box, per frame

BANDS = [(230, 57, 70, 255), (255, 210, 63, 255), (61, 189, 91, 255), (58, 134, 255, 255), (155, 93, 229, 255)]

# ---- themes (owner ask 2026-09-13, item 12): two complete token sets, colours only -------------
# party = today's palette verbatim; sober = the mockup's (`../mockup.html` :root, lines 6-20).
# bench/neogeo/vector-phosphor/nightlight = the four-model theme panel (`../out/theme-panel/`),
# plugged in verbatim by the synthesis seat (`../out/theme-synthesis.md`) after recomputing every
# contrast ratio and a tag-colour distinguishability check itself - none needed a nudge.
# Each theme is a flat dict carrying every key `C` has PLUS its own "bands" tuple (the rainbow
# rule); `set_theme` mutates `C`/`BANDS` in place rather than rebinding either, because every
# module does `from ui_theme import C` / `BANDS` at import time.
# ---- themes -------------------------------------------------------------------------------
# Owner ruling 2026-09-14: the six built-in themes (party, sober, bench, neogeo, vector-phosphor,
# nightlight) are DELETED. The looks are the skins in `skins/` and nothing else.
# `C` above IS the old party palette and it stays - not as a theme, but as the BASELINE every skin
# inherits from. A skin sets only what it changes. That is why deleting the themes costs nothing:
# the fallback was never the theme list, it was this dict.
BASE_THEME = dict(C, bands=tuple(BANDS), surfaces=dict(SURFACE_DEFAULTS), type={})
THEMES = {}                      # filled from disk by _load_disk_skins(), far below
THEME_NAMES = ()
THEME_LABELS = {}
PREFERRED_DEFAULT = "skin"       # the Winamp-classic skin; any skin will do if it is absent
DEFAULT_THEME = PREFERRED_DEFAULT   # re-pointed at a real skin by _load_disk_skins()
_current_theme = DEFAULT_THEME
SKIN_WORDMARK = {}               # the live skin's "wordmark" block (skins.py); empty = no own logo
WORDMARK_GAP = 6                 # pixels between a skin's mark and its text


def current_theme():
    return _current_theme


def set_theme(name):
    """Switches the active theme. MUTATES `C` and `BANDS` in place - never rebinds either dict/list -
    so every module that did `from ui_theme import C` (or BANDS) sees the change through the same
    object. An unknown name falls back to DEFAULT_THEME, like every other pref in this app."""
    global _current_theme
    # An unknown name (a deleted theme still in prefs.json, a skin file removed from the card)
    # falls back to the default skin, and to the baseline if nothing loaded - never a KeyError,
    # because this runs from a pref the owner cannot see or edit.
    theme = THEMES.get(name) or THEMES.get(DEFAULT_THEME) or BASE_THEME
    for key in C:
        C[key] = theme[key]
    BANDS[:] = theme["bands"]
    _ICON_INKS.clear()               # the inks are derived from C and the surfaces; both just moved
    FONT["path"] = theme.get("font")
    TYPE["shadow"] = (theme.get("type") or {}).get("shadow")
    TYPE["glow"] = (theme.get("type") or {}).get("glow")
    SKIN_WORDMARK.clear()            # the skin's own logo, or none (draw_wordmark falls back)
    SKIN_WORDMARK.update(theme.get("wordmark") or {})
    surf = theme.get("surfaces") or {}
    for role, parent in SURFACE_PARENT.items():
        # a role the skin left out borrows THAT SKIN's sibling before the program baseline
        if role not in surf and parent in surf:
            surf = dict(surf)
            surf[role] = surf[parent]
    for role in SURFACES:        # a theme defining none gets the defaults back
        SURFACES[role] = dict(surf.get(role) or SURFACE_DEFAULTS[role])
    _current_theme = name if name in THEMES else DEFAULT_THEME


def _luma(color):
    return 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]


WORDMARK = "ROW STACK"
CALM = 0.2               # how far a band colour is pulled toward its own grey before it is drawn
WORDMARK_SPACE = 7       # the gap the space in "ROW STACK" gets, per letter-drawn mark

# draw_wordmark's 9 calm()+readable() colours and wordmark_width's 9 measure() widths, cached
# until the skin actually changes one of the three things either depends on - see
# `_wordmark_cache_key()`. Both are keyed and cleared the same way but independently, since a
# caller may want only one of the two.
_WORDMARK_COLORS = {"key": None, "value": None}
_WORDMARK_WIDTHS = {"key": None, "value": None}


def _wordmark_cache_key():
    """(bands, surface colour, font path): the only things `set_theme()` can change that affect
    the wordmark - colour depends on the first two (`readable()` reads against the surface),
    width depends on the font. `set_theme()` is the one place any of the three move, so a stale
    entry is never read after a skin switch; a font reopen (app.py, right after `set_theme()`)
    always happens before the next frame draws, so the widths it changes are still fresh."""
    return (tuple(BANDS), C["surface"], FONT["path"])


def calm(color, amount=CALM):
    """A band colour with `amount` of its colourfulness taken out - same hue, same brightness
    order, less shout (owner 2026-09-14: "we can keep the fun colours... they're just too bright").
    Applied at DRAWING time, in the two places a band reaches the screen, so a skin still authors
    whatever bands it likes and nothing has to be edited in ten files."""
    grey = _luma(color)
    return tuple(int(round(c + (grey - c) * amount)) for c in color[:3]) + tuple(color[3:])


def readable(color, ground, floor=3.0, toward=None):
    """`color` pulled toward `toward` (the foreground by default) until it reaches `floor` contrast
    against `ground`.

    The wordmark is drawn FROM THE SKIN's band colours, and a skin is free to pick bands that all
    but vanish on its own header - Phosphor's darkest greens did exactly that. This keeps the mark
    the skin's colours while guaranteeing it can be read.

    ⚠ The foreground is the wrong direction whenever the ground is on the SAME side of the scale
    as it. Platinum's palette is all dark (it is built for a light page) and its selected card is
    dark too, so pulling its colours toward a near-black `fg` walked every one of them further into
    the ground. Pass `toward=ink_on(ground)` to walk whichever way actually gains contrast."""
    target = toward or C["fg"]
    out = tuple(color[:3]) + (255,)
    for _ in range(6):
        if contrast_ratio(out, ground) >= floor:
            break
        out = tuple(int(round(c + (target[i] - c) * 0.3)) for i, c in enumerate(out[:3])) + (255,)
    return out


def lit_ink(wanted, ground, floor=4.5):
    """A LIT label on a surface: the skin's own colour where it reads on that ground, and the best
    contrasting ink where it cannot.

    `readable()` alone only pulls toward the FOREGROUND, which walks the colour the wrong way on a
    light face - a skin that wants a bright tab key with dark lettering could never get readable
    text out of it (found by the Glass pass, 2026-09-14)."""
    out = readable(wanted, ground, floor)
    return out if contrast_ratio(out, ground) >= floor else ink_on(ground)


def _srgb_channel(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def relative_luminance(color):
    """WCAG 2.x relative luminance (sRGB linearised, 0.2126/0.7152/0.0722 weights)."""
    r, g, b = (_srgb_channel(c) for c in color[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(c1, c2):
    """WCAG 2.x contrast ratio between two RGB(A) colors, 1..21."""
    l1, l2 = relative_luminance(c1), relative_luminance(c2)
    lighter, darker = (l1, l2) if l1 >= l2 else (l2, l1)
    return (lighter + 0.05) / (darker + 0.05)


def _color_distance(c1, c2):
    """Redmean perceptual RGB distance (compuphase.com "Colour metric"): weights the R and B
    terms by the pair's average red channel, which tracks human perception far better than a
    plain Euclidean/weighted-sum distance for a couple of extra multiplications."""
    r1, g1, b1 = c1[:3]
    r2, g2, b2 = c2[:3]
    rmean = (r1 + r2) / 2.0
    dr, dg, db = r1 - r2, g1 - g2, b1 - b2
    return ((2 + rmean / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rmean) / 256) * db * db) ** 0.5


# Minimum redmean distance between any two of the six tag colours. ~25 is the commonly cited
# just-noticeable-difference for this metric; 50 (2x JND) is used here because these are 16-20px
# glyphs glanced at, not a side-by-side swatch comparison.
DISTINCT_MIN = 50


def _seen_on(color, ground):
    """How well `color` is SEEN on `ground`, as a multiple of "just enough" - 1.0 is the threshold.

    A filled pictogram is not text. Text needs luminance contrast, because a letterform is thin and
    the eye resolves it by lightness alone; a basketball the size of a card is equally well served
    by being a different COLOUR. So either axis qualifies, and the score is the better of the two.

    Without this the rule collapses on a skin whose card is bright AND saturated: Sonique's selected
    card is a vivid mint, no colour in its palette clears 3:1 on it, and scoring luminance alone
    dragged both inks to near-black - two dark shapes that read as one colour (owner-reported
    2026-09-14, "too little contrast between colors themselves").

    The hue bar is deliberately twice the glyph bar (`DISTINCT_MIN`): those 50 redmean separate two
    small marks glanced at, and this is a shape that fills a card."""
    return max(contrast_ratio(color, ground) / 3.0,
               _color_distance(color, ground) / (2.0 * DISTINCT_MIN))


def pick_ink(bg_color, dark, light):
    """Whichever of `dark`/`light` actually contrasts better against `bg_color`."""
    return dark if contrast_ratio(dark, bg_color) >= contrast_ratio(light, bg_color) else light


def ink_on(bg_color):
    """C['bg'] or C['fg'], whichever contrasts better against `bg_color` - so a themed accent
    fill (dark purple in party, light amber in sober) keeps legible overlaid text without a
    dedicated per-theme ink token (`SPEC.md` § Round 2: "themes only change colors").

    ⚠ This measured contrast, until 2026-09-14, with `_luma(bg) > 140 -> C['bg']`. That is not
    "whichever contrasts better" - it silently assumed C['bg'] is the DARKER token, which is true
    of every built-in theme and false of any LIGHT skin. On a light skin it returned the light
    background as ink and printed light-on-light: the brushed-aluminium skin came out at 1.55:1.
    Comparing the two ratios gives the identical answer for all six built-ins and the right one
    for light skins (owner ruling 2026-09-14, `../skin-system.md`)."""
    return pick_ink(bg_color, C["bg"], C["fg"])


TAG_DISTINCT_KEYS = ("drop", "tag", "tag_blue", "ok", "muted", "tag_pink")


ART_HALO_REACH = 3
"""How far the plain artwork shadow spreads - `blit_halo`, i.e. every console tile. The fixed 3/2/1
it has always drawn, named rather than buried in the loop."""

CUE_OUTLINE_PX = 3
"""How thick the boxless card's SELECTION OUTLINE is - `blit_outline`, the crisp one.

⚠ This is not a halo reach and it must never become one. The Manage card's cue was a soft halo -
`blit_halo` at a falling alpha ramp - for three rounds, and the owner could not see it on the
device in any of them ("glass - you see nothing... skin - no border"). A gradient that ends at 8%
opacity is a SHADOW; it cannot be made to read as a border by spreading it further, which is what
the reach knob (`HALO_REACH_FLOOR`, deleted 2026-09-16) was tuning. Three solid pixels at full
alpha read at the skin's own ink contrast; seven soft ones read at nothing."""


def _edge_list(rec):
    """A surface recipe's edge entries as a list - one spec and a list of specs both arrive here,
    and `("none",)` and malformed entries are dropped."""
    edge = rec.get("edge") or ()
    edges = edge if (edge and isinstance(edge[0], (list, tuple))) else (edge,)
    return [e for e in edges if e and len(e) > 1 and e[0] != "none"]


def _surface_roles(rec):
    """Every palette role a surface recipe paints with, fill and edge together."""
    fill = rec.get("fill") or ()
    out = set(x for x in fill[1:] if isinstance(x, str)) if (fill and fill[0] != "none") else set()
    for one in _edge_list(rec):
        out.update(x for x in one[1:] if isinstance(x, str))
    return out


def selected_cue():
    """The palette role that carries "this card is SELECTED" on the LIVE skin.

    The one card that draws no box - Manage collections (D50, 2026-09-16) - OUTLINES its icon
    instead (`blit_outline`), and that outline has to read as the SAME signal as the boxes beside
    it.

    ⚠ It returned `(role, reach)` until 2026-09-16 evening, the reach being how far to spread a
    soft halo. The spread was the wrong answer to the wrong question - see `CUE_OUTLINE_PX` - so
    the second half is gone rather than left unread.

    ⚠ THE COLOUR IS NOT "the selected edge" - that was this function's rule for one day and the
    owner falsified it on the device (2026-09-16): "in the light screens such as jade and enamel
    the border on the selected card remains black, almost unchanged, but the CARD COLOUR itself
    changes... in jade the glow would be black - it should be green". He is right, and neither
    channel is universally the answer: jade signals selection in its FILL (`ok`, green) while its
    edge glow is the same near-black `outline` it already wore unselected; neon signals it in its
    EDGE (`accent`, pink) while its fill goes to a near-black `plate`. It was `tag` before that,
    which was wrong a third way.

    So follow WHAT CHANGES. Collect the roles the `selected` recipe paints with - the fill's
    dominant role plus every edge role - drop any the `raised` (unselected) recipe already paints
    with, and of what is left take the one that reads best against the PAGE, which is the ground
    this halo is actually drawn on. A skin that expresses nothing falls back to `tag`.

    A gradient contributes BOTH its roles - it is painted top-to-bottom between the two and both are
    really on the card - and the contrast test then picks whichever of them can actually be drawn on
    this page. That matters on enamel, whose selected face runs `gradient accent -> tag`: the gold
    `accent` (#F9D35F) is the loud end but sits at 1.35:1 on enamel's light-grey page, i.e. it can
    only be drawn by walking it dark, while the gradient's own other end `tag` (#6B4A05) is that
    same gold already dark enough to read. Both land in nearly the same place (#68562D walked
    versus #6B4A05 taken), so the rule takes the one that needs no walking."""
    sel = SURFACES.get("selected") or SURFACE_DEFAULTS["selected"]
    rest = SURFACES.get("raised") or SURFACE_DEFAULTS["raised"]
    edges = _edge_list(sel)
    fill = sel.get("fill") or ()
    names = ([n for n in fill[1:] if isinstance(n, str)] if (fill and fill[0] != "none") else [])
    names += [e[1] for e in edges]
    spent = _surface_roles(rest)
    usable = [n for n in names if n in C and n not in spent]
    if not usable:
        return "tag"
    return max(usable, key=lambda n: contrast_ratio(C[n], C["bg"]))


def theme_ground(role):
    """The colour the LIVE skin's surface `role` ends up looking like. `surface_ground()` is the
    same answer for code that has the renderer; this is for the plain functions that do not."""
    rec = SURFACES.get(role) or SURFACE_DEFAULTS.get(role) or SURFACE_DEFAULTS["raised"]
    fill = rec.get("fill") or ("solid", "surface")
    if fill[0] in ("solid", "gloss", "striped"):
        return C.get(fill[1], C["surface"])
    if fill[0] == "gradient":
        top, bot = C.get(fill[1], C["surface"]), C.get(fill[2], C["surface"])
        return tuple((top[i] + bot[i]) // 2 for i in range(3)) + (255,)
    return C["bg"]


def _theme_ground(theme, role):
    """The colour a theme's surface ROLE ends up looking like, judged without the live renderer -
    the gate has to measure ink against the ground it will really sit on.

    ⚠ `list_ink` was measured against `bg` until 2026-09-14, which is the PAGE, not the well the
    games list is drawn in. A skin that lightens its `inset` well for the console art (the art is
    mostly dark - see SKINS.md) was then forced to keep a light list ink that would be unreadable
    on its own well (found by the Stencil pass).

    ⚠ Had no `gloss` branch until this pass: the SHIPPED default `row` recipe is
    `("gloss", "accent")`, so this fell through to `theme["bg"]` - the PAGE colour, not the row's
    own face - for every skin that left `row` alone. `theme_ground()` above already had the
    branch; this copy (and `ThemeMixin.surface_ground()`) did not."""
    rec = (theme.get("surfaces") or {}).get(role) or SURFACE_DEFAULTS.get(role) or {}
    fill = rec.get("fill") or SURFACE_DEFAULTS["inset"]["fill"]
    kind = fill[0]
    if kind in ("solid", "striped", "gloss"):
        return theme.get(fill[1], theme["bg"])
    if kind == "gradient":
        top, bot = theme.get(fill[1], theme["bg"]), theme.get(fill[2], theme["bg"])
        return tuple((top[i] + bot[i]) // 2 for i in range(3)) + (255,)
    return theme["bg"]


# R6.2 / owner ruling D9 (`docs/cosmetics-requirements.md`): the five inks that
# R6.1 routes through the contrast helpers, so the gate covers them too. Each row is (token, the
# surface role it is drawn on, what the owner sees). `muted` on a card is listed on BOTH card
# grounds for the same reason `icon_ink` is: one token has to clear the unselected card and the
# selected one alike.
ROUTED_INKS = (
    ("muted", ("inset",), "the action button's sign and sub-line, unfocused"),
    ("tag", ("inset",), "the Manage collections button's sign and ring, focused"),
    ("ok", ("inset",), "the New collection button's sign and ring, focused"),
    ("muted", ("raised", "selected"), "the 'no picture' label on a card"),
    ("muted", ("panel_title",), "the count at the right of a panel's title band"),
)
ROUTED_INK_FLOOR = 3.0
_ROUTED_GROUND_NAMES = {"inset": "the button's well", "raised": "the unselected card",
                        "selected": "the selected card", "panel_title": "the panel's title band"}


def _theme_lit_ink(theme, wanted, ground, floor):
    """What `lit_ink(wanted, ground, floor)` would actually DRAW for a theme that is not the live
    one - the gate has to measure the pixel that lands, not the raw token.

    It is `lit_ink` with the live palette's two ends passed in explicitly: `readable()` pulls
    toward the foreground, and `ink_on()`'s fallback is the better of bg/fg."""
    out = readable(wanted, ground, floor, toward=theme["fg"])
    if contrast_ratio(out, ground) >= floor:
        return out
    return pick_ink(ground, theme["bg"], theme["fg"])


def theme_contrast_failures(theme):
    """Every way `theme` is unreadable, as human sentences. Empty list = it passes.

    The floors live here, in ONE place, so a skin dropped into `skins/` is held to exactly the
    same standard as a theme written into THEMES - `_selftest` and `skins.py --check` both call
    this rather than each carrying its own copy (owner ruling 2026-09-14, `../skin-system.md`)."""
    out = []
    # ink_on() picks the ink at draw time, so check the ink it would actually pick - via the
    # same function, against THIS theme's tokens rather than the live C.
    accent_ink = pick_ink(theme["accent"], theme["bg"], theme["fg"])
    for fg, bg, fg_label, bg_label, floor in (
        (theme["fg"], theme["bg"], "fg", "bg", 7.0),
        (theme["muted"], theme["bg"], "muted", "bg", 4.5),
        (accent_ink, theme["accent"], "ink_on(accent)", "accent", 4.5),
        (theme["fg"], theme["surface"], "fg", "surface", 7.0),
        (theme["list_ink"], _theme_ground(theme, "inset"), "list_ink", "the games list well", 4.5),
    ):
        ratio = contrast_ratio(fg, bg)
        if ratio < floor:
            out.append("%s on %s is %.2f:1, needs >= %.1f:1" % (fg_label, bg_label, ratio, floor))

    # The art roles are optional, so they are gated only when the skin actually named one - an
    # unset role is picked per-card at draw time against that card's own ground and cannot fail.
    # A named one is checked against BOTH card grounds, because a pictogram is drawn on the
    # unselected card and the selected one alike and a single value has to clear both.
    for role, floor in (("icon_ink", 4.5), ("art_shade", 3.0)):
        if theme.get(role, (0, 0, 0, 0))[3] == 0:
            continue
        for card in ("raised", "selected"):
            ratio = contrast_ratio(theme[role], _theme_ground(theme, card))
            if ratio < floor:
                out.append("%s on the %s card is %.2f:1, needs >= %.1f:1"
                           % (role, card, ratio, floor))
    # `icon_accent` is judged by the same either/or rule the automatic pick uses - it is a filled
    # detail, so a different COLOUR serves as well as a different lightness. Holding a hand-set
    # accent to a stricter bar than the one the program applies to itself would refuse skins for
    # looking exactly like the default.
    if theme.get("icon_accent", (0, 0, 0, 0))[3] != 0:
        for card in ("raised", "selected"):
            seen = _seen_on(theme["icon_accent"], _theme_ground(theme, card))
            if seen < 1.0:
                out.append("icon_accent is not seen on the %s card (%.2f of the threshold, and it "
                           "is neither light enough nor a different enough colour)" % (card, seen))

    # The five R6.1 spots. A skin passes where the helper can still find a readable ink on that
    # ground; it fails only where the palette cannot produce one at all - a card face that sits
    # between the skin's own `fg` and `bg`, where no fallback is left. ⚠ This check assumes the
    # drawing code routes these five through `lit_ink`/`ink_on`; drawn raw, the ink on screen is
    # the token itself and this gate will NOT catch it (R6.1 is the fix, this is its guard).
    for token, roles, where in ROUTED_INKS:
        for role in roles:
            ground = _theme_ground(theme, role)
            ink = _theme_lit_ink(theme, theme[token], ground, ROUTED_INK_FLOOR)
            ratio = contrast_ratio(ink, ground)
            if ratio < ROUTED_INK_FLOOR:
                out.append("%s on %s (%s) can only reach %.2f:1, needs >= %.1f:1"
                           % (token, _ROUTED_GROUND_NAMES.get(role, role), where, ratio,
                              ROUTED_INK_FLOOR))

    for i, ka in enumerate(TAG_DISTINCT_KEYS):
        for kb in TAG_DISTINCT_KEYS[i + 1:]:
            dist = _color_distance(theme[ka], theme[kb])
            if dist < DISTINCT_MIN:
                out.append("tag colours %s and %s are only %.1f apart (need >= %d)"
                           % (ka, kb, dist, DISTINCT_MIN))
    return out


# ---- pluggable skins (owner ruling 2026-09-14, `../skin-system.md`) --------------------------
# The six themes above ship in the program. Anything in `skins/*.json` joins them at import, so
# the owner adds a look by copying a file onto the card - no code change, no registry.
# A skin that is malformed, or that fails the floors above, is DROPPED with a reason rather than
# shipped unreadable: these will be pasted in from real Winamp skins and some will not survive
# a 3.5" panel. `skins.py --check` prints the verdict for every file on disk.
SKIN_PROBLEMS = []


def _load_disk_skins():
    """Load `skins/*.json` into THEMES. Since 2026-09-14 this is the ONLY source of looks.

    A skin that is malformed, or that fails the WCAG floors, is DROPPED with a reason rather than
    shipped unreadable - the owner pastes palettes out of real Winamp skins and some do not survive
    a 3.5" panel. If NOTHING loads (no `skins/` on the card, every file broken) the app still runs:
    one "default" entry built from the baseline keeps the picker and set_theme alive."""
    global THEME_NAMES, DEFAULT_THEME
    loaded, labels, problems = {}, {}, []
    try:
        import skins as _skins
        loaded, labels, problems = _skins.load_skins(BASE_THEME)
    except ImportError:
        pass
    SKIN_PROBLEMS.extend(problems)

    added = []
    for name in sorted(loaded):
        failures = theme_contrast_failures(loaded[name])
        if failures:
            SKIN_PROBLEMS.append((name, "unreadable: " + "; ".join(failures)))
            continue
        THEMES[name] = loaded[name]
        THEME_LABELS[name] = labels[name]
        added.append(name)

    if not added:                    # nothing on disk: the app must still have one working look
        THEMES["default"] = dict(BASE_THEME)
        THEME_LABELS["default"] = "Default"
        added = ["default"]
    THEME_NAMES = tuple(added)
    DEFAULT_THEME = PREFERRED_DEFAULT if PREFERRED_DEFAULT in THEMES else THEME_NAMES[0]


_load_disk_skins()

# ---- layout grid (DESIGN.md, 8px rhythm) -----------------------------------
# ⚠ THE FOOTER BAND IS GONE (owner 2026-09-14). Item 27 moved the controls into the menu but left
# the band behind carrying one line that only said how to OPEN that menu - 32 of 480 rows spent on a
# signpost. `FOOTER_Y0` survives as the name for "bottom of the content area" (~20 sites and
# ui_rows.TRACK_Y1 derive from it); it is simply HEIGHT now, so everything grew into the space.
HEADER_Y0, HEADER_Y1 = 0, 40
ROWS_Y0, ROWS_Y1 = 48, 438
ROW_H = 30
ROWS_VISIBLE = 13
# The band is still gone. What sits at the bottom now is an 18px STATUS STRIP - no fill, no rule,
# just the position counter on the background (owner 2026-09-14: "put that number somewhere else,
# maybe in the bottom... so that the header remains only for Wi-Fi and battery"). Net against the
# original 32px band: 14px more content AND the header freed of the counter.
STATUS_H = 18
FOOTER_Y0 = HEIGHT - STATUS_H       # bottom of the CONTENT area; was 448 with the band
MARGIN_L, MARGIN_R = 16, 624
SCROLL_X0, SCROLL_X1 = 620, 624
NUM_COL_R = 616  # right edge of a row's rightmost number column — MUST stay left of SCROLL_X0
PANEL_ROW_H = 24
DETAIL_ART_Y = 56
DETAIL_LINE_H = int(SIZE_SMALL * 1.5)

# Toast (item 28): a small centred plate in the dead strip between the deepest content and the
# footer band. Content tops out at y=413 (the rows screen's tiles, the tallest thing drawn) and a
# modal panel's body ends at 424, so nothing a notice can be ABOUT — a list row, a tile, a panel
# row — lives here; the cursor row of every list sits mid-screen, far above it.
TOAST_H = 26
TOAST_BOTTOM = FOOTER_Y0 - 6

# The loading screen - THE RACE (owner ruling 2026-09-28, replacing the spinning cassette of
# 2026-09-16, which "carries vintage/retro but nothing about gaming"): four characters running
# comically over a scrolling green-hill course, FULL SCREEN (owner, same day - the approved trial
# was a 360x240 window), nothing else. Designed in `archives/gaming-records/rowstack-build/loading-scene-20260928/_index.md`.
# It is COMPOSED LIVE from the clock, not played from a sheet of finished frames: a seamless scroll
# would need hundreds of frames. Two pictures and one layout, all written by `icons/icons.py scene`
# (`icons/loading_scene.py`) - the layout lives in the JSON, never restated here:
LOADING_LAND = "loading-land"         # the landscape strip, tiled with its mirror image
LOADING_RUNNERS = "loading-runners"   # one row per runner, one cell per pose, squash baked in
LOADING_LAYOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets",
                              "loading-scene.json")
try:
    with open(LOADING_LAYOUT, encoding="utf-8") as _fh:
        SCENE = json.load(_fh)
except (OSError, ValueError):
    SCENE = None          # a missing layout draws a plain page - it must never stop the program
LOADING_FRAMES = SCENE["poses"] if SCENE else 8          # the runners' cycle, in frames
LOADING_FRAME_MS = SCENE["frame_ms"] if SCENE else 110   # owner-approved speed (trial 3)
# Everything decoded into a texture at launch. A name is a path under `assets/`, so the spin sheet
# comes straight out of `assets/` rather than being copied to a second home.
# "hero" (70 KB), "loading" (the 307 KB unicorn sprite sheet) and, since 2026-09-16, the hourglass
# tile are decoded nowhere any more; the files stay on disk - deleting them is a deploy-manifest
# change for another wave. The still cassette is not decoded either: every frame comes off the
# sheet, and decoding the still as well would be the same picture twice.
ASSETS = (LOADING_LAND, LOADING_RUNNERS)


def asset_png(asset_dir, name):
    """The file of the texture `name` of ASSETS: `load_assets` opens it, `boot_frame` records it."""
    return os.path.join(asset_dir, "assets", name + ".png")


class _IMGAnimation(ctypes.Structure):
    """SDL_image's IMG_Animation (2.6+): w, h, count, frames (SDL_Surface**), delays (int*, ms)."""
    _fields_ = [("w", ctypes.c_int), ("h", ctypes.c_int), ("count", ctypes.c_int),
                ("frames", ctypes.POINTER(ctypes.POINTER(sdl2.SDL_Surface))),
                ("delays", ctypes.POINTER(ctypes.c_int))]


def _anim_api():
    """(IMG_LoadAnimation, IMG_FreeAnimation) straight off the loaded SDL_image library, or None
    when it predates 2.6 - the console's version is unknown (2026-11-28). Looked up by symbol, NOT
    through PySDL2's wrapper: an older PySDL2 has no wrapper at all, and a newer one over an old
    library has one that raises. `lib[name]` makes a fresh function object, so the types set here
    never touch PySDL2's own binding."""
    lib = getattr(getattr(simg, "dll", None), "_dll", None)
    try:
        load, free = lib["IMG_LoadAnimation"], lib["IMG_FreeAnimation"]
    except (AttributeError, TypeError):
        return None
    load.restype, load.argtypes = ctypes.POINTER(_IMGAnimation), [ctypes.c_char_p]
    free.restype, free.argtypes = None, [ctypes.POINTER(_IMGAnimation)]
    return load, free


def visible_window(cursor, count, rows_visible=ROWS_VISIBLE):
    """First/last+1 row index to draw, keeping the cursor inside the window
    and never scrolling past the ends."""
    if count <= 0:
        return 0, 0
    top = max(0, min(cursor - rows_visible // 2, max(0, count - rows_visible)))
    return top, min(count, top + rows_visible)


def wrap_pixels(text, width_px, measure):
    """Word-wrap `text` so every line's pixel width (per `measure(line)`) fits
    width_px. Shrinks textwrap's character width until it fits.
    # ponytail: at most ~12 shrink iterations per call; callers wrap short texts on a keypress
    # or a frame (help, home help) — fine at this size.
    """
    if not text:
        return []
    n = 60
    lines = textwrap.wrap(text, width=n) or [text]
    while n > 4:
        if all(measure(l) <= width_px for l in lines):
            return lines
        n -= 4
        lines = textwrap.wrap(text, width=n) or [text]
    return lines


def loading_step(delays, elapsed_ms, loop=True):
    """Index of the frame on screen `elapsed_ms` into an animation whose frames last `delays` ms:
    wraps when `loop`, otherwise holds the last frame."""
    total = sum(delays)
    if elapsed_ms >= total and not loop:
        return len(delays) - 1
    ms, i = elapsed_ms % total, 0
    while ms >= delays[i]:
        ms -= delays[i]
        i += 1
    return i


def loading_frame(now, frames=LOADING_FRAMES, ms=LOADING_FRAME_MS):
    """Which pose of the runners' cycle is on screen at wall-clock `now` (seconds), wrapping at
    the last one. `tick_loading` repaints when this changes."""
    return int(now * 1000 / ms) % frames


def loading_blits(n, scene=None):
    """Every blit of race frame `n` (an UNWRAPPED frame count, so the scroll never jumps back):
    [(asset, x, y, (sx, sy, sw, sh))], back to front, all 1:1 - nothing is resampled.

    The landscape comes first as two bands, the hills scrolling slower than the ground (parallax);
    a band whose window runs off the end of the strip is drawn in two pieces, which is how the
    strip wraps. Then each runner's current pose, bottom on the grass, lifted by its hop. A pure
    function of `n`, so the selftest checks the picture's arithmetic without SDL."""
    L = scene or SCENE
    if not L:
        return []
    sw, sh = L["scene"]
    x0, y0 = (WIDTH - sw) // 2, (HEIGHT - sh) // 2
    out = []
    for top, height, speed in L["bands"]:
        off = (n * speed) % L["land_w"]
        first = min(sw, L["land_w"] - off)
        out.append((LOADING_LAND, x0, y0 + top, (off, top, first, height)))
        if first < sw:
            out.append((LOADING_LAND, x0 + first, y0 + top, (0, top, sw - first, height)))
    cw, ch = L["cell"]
    for r in L["runners"]:
        pose = (n + r["phase"]) % L["poses"]
        hop = L["hop"][pose % len(L["hop"])]
        out.append((LOADING_RUNNERS, x0 + r["cx"] - cw // 2, y0 + L["feet_y"] - ch + hop,
                    (pose * cw, r["row"] * ch, cw, ch)))
    return out


def open_loading_screen(screen, pick, still=False):
    """Put `pick` (an entry of `albums.loading_pool`) up as `screen`'s loading screen, the clock at its
    first frame: `start_loading_screen`'s choice, and `boot_frame`'s frame of the next start's, which
    asks for a sequence's `still` (`_open_loading_sequence`). The background of an ICON is fixed here:
    black when no page has been shown yet, otherwise the page."""
    shot = screen._open_loading_shot(pick["path"], still) if pick["path"] else None
    shot = shot or {"frames": None}           # THE RACE, also when a file fails to load
    shot.update(kind=pick["kind"] if shot["frames"] else "race", t0=time.time(),
                behind=bool(getattr(screen, "_page_shown", False)))
    screen._loading_shot = shot


def picture_show():
    """A new Picture show's record (`PopupsMixin.enter_saver`): `shown`, the pictures shown in this
    show, in order; `at`, the one on screen; `t0`, when its seconds started (None: at the next frame);
    `loaded`, the picture in the "saver" texture. Kept for this show only: a new show starts empty."""
    # shortcut: `shown` grows by one reference a picture shown (about 40,000 a day at 2 s, under 1 MB); cap it if a show is ever left running for weeks
    return {"shown": [], "at": -1, "t0": None, "loaded": None}


def rainbow_segments(x, w, count=len(BANDS)):
    """[(x, w, band index)] splitting a width into equal band-coloured segments, no gaps."""
    out = []
    for i in range(count):
        x0 = x + w * i // count
        x1 = x + w * (i + 1) // count
        if x1 > x0:
            out.append((x0, x1 - x0, i))
    return out


class ThemeMixin(object):
    textures = None

    def load_assets(self):
        """Loads assets/*.png; a missing or unloadable one draws its plain fallback, never fails."""
        self.textures = {}
        for name in ASSETS:
            path = asset_png(getattr(self, "asset_dir", self.app_dir), name)
            tex = simg.IMG_LoadTexture(self.renderer.sdlrenderer, path.encode("utf-8")) if os.path.isfile(path) else None
            if tex:
                w, h = ctypes.c_int(0), ctypes.c_int(0)
                sdl2.SDL_QueryTexture(tex, None, None, ctypes.byref(w), ctypes.byref(h))
                self.textures[name] = (tex, w.value, h.value)

    def splash_dir(self):
        return os.path.join(getattr(self, "asset_dir", self.app_dir), "assets", "splash")

    def splash_names(self):
        """The splash folder's file names, listed ONCE per run.

        One source for the listing: the loading screen picks from it at launch and the screen saver
        cycles through it. Two listdirs would be two chances to disagree about what is installed."""
        if getattr(self, "_splash_names", None) is None:
            try:
                self._splash_names = sorted(n for n in os.listdir(self.splash_dir())
                                            if n.lower().endswith(".png"))
            except OSError:
                self._splash_names = []
        return self._splash_names

    def album_list(self):
        """Every picture album (albums.py): Standard (this splash folder) first, then each folder
        under `<app dir>/albums/`. Listed once per run, like `splash_names`; `forget_albums()`
        drops the cache."""
        if getattr(self, "_album_list", None) is None:
            self._album_list = albums.list_albums(self.app_dir, self.splash_dir())
        return self._album_list

    def forget_albums(self):
        self._album_list = None
        self._saver_pool = None

    def saver_pool(self):
        """Full paths of the Picture show's pictures: every album that is ON (owner ask
        2026-11-28), Standard when none is. Cached; `forget_albums()` after a change."""
        if getattr(self, "_saver_pool", None) is None:
            self._saver_pool = albums.pool(self.album_list(), getattr(self, "albums_on", albums.DEFAULT_ON))
        return self._saver_pool

    def saver_picture(self, show, now):
        """Draw the Picture show's picture on screen, `show` its record (`picture_show`). The clock
        moves it on (`saver_step`) every `saver_seconds` (the pref), counted
        from when the picture came up, by the clock or by a press. False when no picture is
        installed, which leaves the saver on its drifting wordmark.

        Per frame it does the same few steps however many pictures are installed or were shown: a
        time test, a list read, a name test and the blit; a picture is decoded only when it changes.

        ONE texture is held at a time and replaced on the swap — never all of them. The set runs to
        ~80 pictures and holding them all would be ~25 MB of texture memory on a handheld, to show
        one at a time. A 20 KB decode every few seconds is the cheaper side of that trade by far.

        ⚠ NEAREST scaling, set PER TEXTURE and it must be: `app.py` sets
        SDL_HINT_RENDER_SCALE_QUALITY to "linear" for the whole program, and that hint is read
        when a texture is CREATED, so it cannot be flipped around one load. Under linear the 2x
        doubling comes out soft and stops looking like pixel art."""
        if not self.saver_pool():
            return False
        if not show["shown"] or (show["t0"] is not None and now - show["t0"] >= self.saver_seconds):
            self.saver_step(show, 1)
        if show["t0"] is None:
            show["t0"] = now
        name = show["shown"][show["at"]]
        if name != show["loaded"]:
            show["loaded"] = name
            self.load_picture("saver", name)    # `name` is a full path since the albums
        return self.blit("saver", 0, 0, None, (WIDTH, HEIGHT))

    def saver_step(self, show, direction):
        """Move the Picture show `show`. -1 (Left): the picture shown before it,
        staying at this show's first. +1 (Right, or the clock): the next of the pictures already shown
        after a Left, else a new one at random from `saver_pool`, never the one on screen. The
        picture's seconds start again at the next frame. Nothing when no picture is installed."""
        names = self.saver_pool()
        if not names:
            return
        shown, at = show["shown"], show["at"]
        if direction < 0:
            show["at"] = max(0, at - 1) if shown else at
        elif at + 1 < len(shown):
            show["at"] = at + 1
        else:
            choices = [n for n in names if not shown or n != shown[at]] or names
            shown.append(random.choice(choices))
            show["at"] = len(shown) - 1
        show["t0"] = None

    def load_picture(self, slot, path):
        """Load one pixel-art picture into texture `slot`, replacing what was there: NEAREST scaling
        set on the texture (see `saver_picture`). Shared by the Picture show and the album viewer."""
        old = (self.textures or {}).pop(slot, None)
        if old:
            sdl2.SDL_DestroyTexture(old[0])
        item = self.nearest_texture(path)
        if item:
            self.textures[slot] = item
        return bool(item)

    def nearest_texture(self, path):
        """(texture, w, h) of the picture file at `path`, NEAREST scaling set on the texture (see
        `saver_picture`), or None when it does not load. The one way a pixel-art picture becomes a
        texture: `load_picture` and the PNG-sequence loading screens."""
        tex = simg.IMG_LoadTexture(self.renderer.sdlrenderer, path.encode("utf-8"))
        if not tex:
            return None
        sdl2.SDL_SetTextureScaleMode(tex, sdl2.SDL_ScaleModeNearest)
        w, h = ctypes.c_int(0), ctypes.c_int(0)
        sdl2.SDL_QueryTexture(tex, None, None, ctypes.byref(w), ctypes.byref(h))
        return tex, w.value, h.value

    # -- album loading screens (owner ask 2026-11-28; the kind rule is in albums.py) --
    def start_loading_screen(self):
        """Pick THE loading screen of this wait, at random from every loading screen on the console
        (`albums.loading_pool`; THE RACE when none has one). Called by `draw_loading` before every
        painted frame, so every wait has one, however it began (`App.draw_busy` or a bare
        `tick_loading`); a frame of a wait already up, or a wait that follows another with no page
        drawn between them, keeps the one already up, so a multi-step wait never swaps pictures
        halfway. `end_loading_screen` (App.draw) frees it.

        The background of an ICON is fixed here: black when no page has been shown yet (startup),
        otherwise the current page, redrawn under it on every frame."""
        if getattr(self, "_loading_shot", None) is not None:
            return
        pool = albums.loading_pool(self.album_list())
        # at a start, the screen the early picture already shows while it is still on the console (boot_frame)
        pick = None if getattr(self, "_page_shown", False) else boot_frame.start_pick(getattr(self, "app_dir", None), pool)
        open_loading_screen(self, pick or random.choice(pool))

    def _open_loading_shot(self, path, still=False):
        """{"frames": [SDL_Surface*], "delays": [ms], "free": fn} or None. The animation through
        IMG_LoadAnimation when this SDL_image has it (2.6+); otherwise the file's FIRST frame as a
        still through IMG_Load - an older library never crashes, it just stands still. ONE
        animation held at a time, as surfaces; only the frame on screen is a texture. `still`: a
        sequence's own still in place of its frames (`_open_loading_sequence`)."""
        if os.path.isdir(path):
            return self._open_loading_sequence(path, still)
        p = path.encode("utf-8")
        api = _anim_api()
        if api:
            anim = api[0](p)
            if anim:
                a = anim.contents
                if a.count > 0:
                    return {"frames": [a.frames[i] for i in range(a.count)],
                            "delays": [a.delays[i] if a.delays[i] > 0 else 100 for i in range(a.count)],
                            "free": lambda: api[1](anim)}
                api[1](anim)
        surf = simg.IMG_Load(p)
        if not surf:
            return None
        return {"frames": [surf], "delays": [100], "free": lambda: sdl2.SDL_FreeSurface(surf)}

    def _open_loading_sequence(self, path, still=False):
        """A PNG-sequence folder (albums.read_sequence; the animation for SDL_image < 2.6, ONCA's
        2.0.4) as a shot of NEAREST textures (`_sequence_shot`): only the first step's picture is
        loaded here, so the wait's first frame is drawn as soon as it is; every texture made is held
        while this screen is up and destroyed by `end_loading_screen`. None = THE RACE.

        `still` (the start frame only, `boot_frame._paint`): the sequence's still as its one step,
        when it names one that can be read (`albums.readable_still`) and loads; otherwise the frames,
        as without the key. The running program never asks for it."""
        seq = albums.read_sequence(path)
        if not seq:
            return None
        one = albums.readable_still(seq) if still else None
        if one:
            shot = self._sequence_shot([(one, seq["steps"][0][1])], seq["loop"])
            if shot:
                return shot
        return self._sequence_shot(seq["steps"], seq["loop"])

    def _sequence_shot(self, steps, loop):
        """The shot of a PNG sequence's `steps` [(frame path, ms)] with the first step's picture
        loaded, or None when that one fails to load. `texs` maps each picture tried in this opening to
        its texture, or to None when it failed (`_sequence_frame` loads the others); `on` is the
        picture on screen."""
        first = self.nearest_texture(steps[0][0])
        if not first:
            return None
        texs = {steps[0][0]: first}

        def free():
            for item in texs.values():
                if item:
                    sdl2.SDL_DestroyTexture(item[0])
        return {"frames": [f for f, _ms in steps], "delays": [ms for _f, ms in steps],
                "loop": loop, "texs": texs, "on": steps[0][0], "free": free}

    def _sequence_frame(self, shot, i):
        """(texture, w, h) to draw for step `i` of a PNG-sequence shot. Its picture is loaded the first
        time a step shows it; one that fails is not tried again in this opening, and the picture
        already on screen stays."""
        frame, texs = shot["frames"][i], shot["texs"]
        if frame not in texs:
            texs[frame] = self.nearest_texture(frame)
        if texs[frame]:
            shot["on"] = frame
        return texs[shot["on"]]

    def _draw_loading_shot(self, shot):
        """One frame of an album loading screen: the GIF frame for this moment, full screen or
        drifting as an icon on the saver wordmark's path (`ui_popups.saver_pos`)."""
        from ui_popups import SAVER_PERIOD_X, SAVER_PERIOD_Y, saver_pos   # ui_popups imports this module
        t = time.time() - shot["t0"]
        i = loading_step(shot["delays"], int(t * 1000), shot.get("loop", True))
        if "texs" in shot:                      # a PNG sequence
            tex, w, h = self._sequence_frame(shot, i)
        elif shot.get("tex_i") != i:
            if shot.get("tex"):
                sdl2.SDL_DestroyTexture(shot["tex"])
            tex = sdl2.SDL_CreateTextureFromSurface(self.renderer.sdlrenderer, shot["frames"][i])
            if tex:
                sdl2.SDL_SetTextureScaleMode(tex, sdl2.SDL_ScaleModeNearest)   # see `saver_picture`
            shot["tex"], shot["tex_i"] = tex, i
        if "texs" not in shot:
            tex, w, h = shot["tex"], shot["frames"][i].contents.w, shot["frames"][i].contents.h
        if shot["kind"] == "full":
            self.renderer.clear((0, 0, 0, 255))
            x, y = 0, 0
        else:
            if shot["behind"]:
                try:
                    self.draw_page()            # the page stays visible behind the icon
                except Exception:               # a page caught mid-change: black, never a crash
                    shot["behind"] = False
            if not shot["behind"]:
                self.renderer.clear((0, 0, 0, 255))
            x, y = saver_pos(t, WIDTH - w, SAVER_PERIOD_X), saver_pos(t, HEIGHT - h, SAVER_PERIOD_Y)
        if tex:
            sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None, sdl2.SDL_Rect(x, y, w, h))

    def end_loading_screen(self):
        """The wait is over: free the loading screen's texture and animation (App.draw, quit)."""
        shot, self._loading_shot = getattr(self, "_loading_shot", None), None
        if shot and shot.get("tex"):
            sdl2.SDL_DestroyTexture(shot["tex"])
        if shot and shot.get("free"):
            shot["free"]()

    def free_assets(self):
        for tex, _w, _h in (self.textures or {}).values():
            sdl2.SDL_DestroyTexture(tex)
        self.textures = {}

    def blit_art(self, tex, rect, color=None, alpha=255):
        """One texture into `rect`, optionally multiplied by `color`.

        Colour and alpha are set PER BLIT, never stored on the cached texture: a texture cache
        outlives a skin change, and a colour baked into it does not."""
        if color is None:
            sdl2.SDL_SetTextureColorMod(tex, 255, 255, 255)
        else:
            sdl2.SDL_SetTextureColorMod(tex, color[0], color[1], color[2])
        sdl2.SDL_SetTextureAlphaMod(tex, alpha)
        sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None, rect)

    def blit_outline(self, tex, rect, color, alpha=255, thick=CUE_OUTLINE_PX):
        """`tex` blitted around itself at FULL alpha in `color` - a crisp, opaque outline that
        traces the artwork's own silhouette, `thick` pixels wide. The sticker outline.

        ⚠ This is NOT `blit_halo` and must never be merged with it. `blit_halo` is a SHADOW: its
        alpha ramp falls to ~8% at the outer edge, which is right for giving photographic console
        artwork an edge on a card and is what every other caller wants. The boxless Manage card
        needs a BORDER - the same visual weight as the 1-2px ring a skin draws round an ordinary
        card - and a falling ramp cannot become a hard edge by any choice of reach or colour. Three
        rounds of tuning the ramp all passed their own checks and all were invisible on the device
        (owner, 2026-09-16: "glass - you see nothing... in skin the borders of the cards are
        YELLOW, and I see no yellow around the icon").

        The renderer can only blit and fill rectangles, so the hard edge comes from a DILATION: the
        texture is copied at every offset inside a disc of radius `thick`, each copy at full
        `alpha`. Overlapping copies composite to opaque, so the result is the silhouette grown by
        `thick` pixels in solid colour, with the artwork's own anti-aliasing as its only softness.
        `alpha` is passed below 255 for the RESTING card only, which dims with its artwork.

        ⚠ `tex` MUST be a SILHOUETTE MASK - a solid-white, hard-alpha copy of the picture
        (`ui_rows.tile_mask`), never the picture itself. A colour-mod multiplies, so tinting real
        artwork yields colour x artwork and the pictures' own edges are dark: the first v4 attempt
        passed the picture here and drew a dim brown-magenta rim where the skin's colour belonged.
        White x colour is the colour, exactly, which is what makes this opaque."""
        if not tex:
            return
        sdl2.SDL_SetTextureColorMod(tex, color[0], color[1], color[2])
        sdl2.SDL_SetTextureAlphaMod(tex, alpha)
        t = max(1, int(thick))
        for dx in range(-t, t + 1):
            for dy in range(-t, t + 1):
                if (dx or dy) and dx * dx + dy * dy <= t * t:
                    sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None,
                                        sdl2.SDL_Rect(rect.x + dx, rect.y + dy, rect.w, rect.h))

    def blit_halo(self, tex, rect, color, alpha):
        """`tex` blitted around itself at falling alpha in `color` - a SHADOW that follows the
        artwork's own silhouette rather than a box around it, spreading `ART_HALO_REACH` pixels.

        This is what replaces the framed well behind console artwork: the artwork is photographic
        and cannot be recoloured, so the card gives it an edge instead of a frame. Same mechanism
        the skin's lit lettering already uses (`draw_text`'s glow).

        ⚠ Every caller is a console tile. Do NOT reach for this to mark a SELECTION - a soft ramp
        is invisible as a border on a 3.5" panel, proven three times on the device; that is
        `blit_outline` above. This took a `reach` argument for one day so the Manage card could
        spread it further, which did not work and is gone.

        The alpha ramp is `alpha // (ring * 2)`, so the innermost ring stays at half strength and
        the outermost falls to roughly the 8% the skin's own box `glow` ends on (`_edge`'s glow
        branch: the outer of its four rings is 1/12 of the colour's alpha)."""
        sdl2.SDL_SetTextureColorMod(tex, color[0], color[1], color[2])
        for ring in range(ART_HALO_REACH, 0, -1):
            sdl2.SDL_SetTextureAlphaMod(tex, max(14, alpha // (ring * 2)))
            for dx, dy in ((-ring, 0), (ring, 0), (0, -ring), (0, ring),
                           (-ring, -ring), (ring, -ring), (-ring, ring), (ring, ring)):
                sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None,
                                    sdl2.SDL_Rect(rect.x + dx, rect.y + dy, rect.w, rect.h))

    def blit(self, name, x, y, src=None, size=None):
        """Draws a loaded asset (or a src rect of it) at x,y; False when the asset is absent."""
        item = (self.textures or {}).get(name)
        if not item:
            return False
        tex, w, h = item
        sx, sy, sw, sh = src or (0, 0, w, h)
        dw, dh = size or (sw, sh)
        sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, sdl2.SDL_Rect(sx, sy, sw, sh), sdl2.SDL_Rect(x, y, dw, dh))
        return True

    def draw_gloss_bar(self, x, y, w, h, color):
        """A solid bar with a white sheen over its top 45% and a 1 px bright top edge.

        It takes `row`'s corners: this IS the program's own highlighted-row look, and a skin that
        rounds its rows wants the toast plate rounded with them."""
        rad = self.role_shape("row")[0]
        insets = self._insets(h, rad)
        self._band(x, y, w, h, 0, h, color, insets)
        self._band(x, y, w, h, 0, max(1, h * 45 // 100), C["gloss"], insets)
        self._band(x, y, w, h, 0, 1, C["gloss"], insets)

    # ---- the surface primitive (owner 2026-09-14: skins change SHAPE, not just colour) ------
    def _role(self, name):
        palette = getattr(self, "_palette", None) or C
        return palette.get(name, palette.get("surface", C["surface"]))

    _SPANS = {}
    _INSETS = {}

    def _corner_spans(self, r):
        """[(row, inset)] for one quarter-circle of radius r. Cached: there are thirteen possible
        radii and this used to run its square roots for every box, every frame."""
        out = ThemeMixin._SPANS.get(r)
        if out is None:
            out = []
            for i in range(r):
                dy = r - i - 0.5
                inset = int(round(r - math.sqrt(max(0.0, r * r - dy * dy))))
                if inset > 0:
                    out.append((i, inset))
            out = tuple(out)
            ThemeMixin._SPANS[r] = out
        return out

    @staticmethod
    def _corners(radius):
        """`radius` as four corners (tl, tr, br, bl). A skin may give one number for all four or a
        list of four - a tab rounded only on its top is [6, 6, 0, 0] (owner 2026-09-14)."""
        if isinstance(radius, (list, tuple)):
            vals = list(radius) + [0] * (4 - len(radius))
        else:
            vals = [radius] * 4
        return [max(0, min(RADIUS_MAX, int(v or 0))) for v in vals[:4]]

    def _insets(self, h, corners):
        """{row: (left inset, right inset)} for the rows a corner touches - at most 12 at each end.

        Only these rows are ever drawn one at a time; everything between them is whole rectangles.
        That is what keeps a rounded box the same price as a square one (owner 2026-09-14: the
        first clipping version walked every row of every box and made the app unusable)."""
        # A corner can never be deeper than half the box, or the two ends meet and the shape
        # collapses - a card's 12px radius on a 20px row is not a rounded row, it is a lozenge.
        corners = tuple(min(int(v), h // 2) for v in corners)
        key = (h, corners)
        cached = ThemeMixin._INSETS.get(key)
        if cached is not None:
            return cached
        tl, tr, br, bl = corners
        rows = {}
        for r, side, top in ((tl, 0, True), (tr, 1, True), (br, 1, False), (bl, 0, False)):
            for row, inset in self._corner_spans(r):
                row_key = row if top else h - 1 - row
                pair = list(rows.get(row_key, (0, 0)))
                pair[side] = max(pair[side], inset)
                rows[row_key] = tuple(pair)
        ThemeMixin._INSETS[key] = rows
        return rows

    def _band(self, x, y, w, h, y0, y1, color, insets):
        """Fill rows y0..y1 of the box with one colour: a single rect where no corner reaches, and
        one rect per row only inside a corner zone."""
        row = y0
        run = None
        while row < y1:
            li, ri = insets.get(row, (0, 0))
            if (li, ri) == (0, 0):
                if run is None:
                    run = row
            else:
                if run is not None:
                    self.fill(x, y + run, w, row - run, color)
                    run = None
                if w - li - ri > 0:
                    self.fill(x + li, y + row, w - li - ri, 1, color)
            row += 1
        if run is not None:
            self.fill(x, y + run, w, y1 - run, color)

    def _draw_edge(self, edge, x, y, w, h, insets):
        """One edge spec, following the box's own outline. `surface()` accepts a LIST of these,
        because a neon tube is a bright ring AND a glow, and a glass panel is a bevel AND a lit top
        cap (owner 2026-09-14).

        With no corners this is the constant handful of rectangles it always was; with corners,
        only the corner rows cost a fill each."""
        kind = edge[0]
        px = max(1, int(edge[2])) if len(edge) > 2 and kind in ("cap", "underline", "ring") else 1

        if kind in ("ring", "bevel", "cap", "underline"):
            if kind == "ring":
                color = self._role(edge[1])
                top_c = bot_c = left_c = right_c = color
            elif kind == "bevel":
                light, dark = self._role(edge[1]), self._role(edge[2])
                top_c = left_c = light
                bot_c = right_c = dark
                px = 1
            else:
                color = self._role(edge[1])
                top_c = color if kind == "cap" else None
                bot_c = color if kind == "underline" else None
                left_c = right_c = None

            if top_c is not None:
                self._band(x, y, w, h, 0, min(px, h), top_c, insets)
            if bot_c is not None:
                self._band(x, y, w, h, max(0, h - px), h, bot_c, insets)
            if left_c is None and right_c is None:
                return
            self._ring_sides(x, y, w, h, px, left_c, right_c, insets)

        elif kind == "glow":
            # No runtime blur exists, so a glow is concentric rings at falling alpha drawn OUTSIDE
            # the box. Each ring follows the box's own curve, GROWN by its reach - drawn as four
            # raw rects it put a square plate behind every rounded card and tab, and left a dark
            # wedge at the card's bottom-right where the arc and the square could not meet.
            color, reach = self._role(edge[1]), max(1, min(12, int(edge[2])))
            corners = getattr(self, "_edge_corners", (0, 0, 0, 0))
            for i in range(4, 0, -1):
                grow = reach * i // 4
                if grow <= 0:
                    continue
                a = max(8, int(color[3] * (5 - i) / 12.0))
                c = (color[0], color[1], color[2], a)
                gh = h + 2 * grow
                gi = self._insets(gh, tuple((v + grow if v else 0) for v in corners))
                self._ring(x - grow, y - grow, w + 2 * grow, gh, grow, c, gi)
        elif kind == "inner":
            # ...and the same bloom INSIDE the box - lit glass, a struck tube. Four rectangles per
            # ring, exactly like `glow`: the first version walked every row and cost ~4,000 fills
            # on one card (owner 2026-09-14).
            color, reach = self._role(edge[1]), max(1, min(12, int(edge[2])))
            for i in range(4, 0, -1):
                band = max(1, reach * i // 4)
                a = max(8, int(color[3] * (5 - i) / 12.0))
                c = (color[0], color[1], color[2], a)
                if 2 * band >= h or 2 * band >= w:
                    continue
                self._ring(x, y, w, h, band, c, insets)

    def _ring_sides(self, x, y, w, h, px, left_c, right_c, insets):
        """The left and right edges of a box between its top and bottom bars: one tall rect where
        the box is straight, a pixel per row inside a corner zone."""
        if not insets:
            # A square box has no corner rows: take the two tall rects and skip the walk entirely.
            # Without this every square box pays a per-row Python loop for corners it does not have.
            self._side_bars(x, y, w, px, h - px, px, left_c, right_c, 0, 0)
            return
        row, run = px, None
        while row < h - px:
            li, ri = insets.get(row, (0, 0))
            if (li, ri) == (0, 0):
                if run is None:
                    run = row
            else:
                if run is not None:
                    self._side_bars(x, y, w, run, row, px, left_c, right_c, 0, 0)
                    run = None
                self._side_bars(x, y, w, row, row + 1, px, left_c, right_c, li, ri)
            row += 1
        if run is not None:
            self._side_bars(x, y, w, run, h - px, px, left_c, right_c, 0, 0)

    def _ring(self, x, y, w, h, px, color, insets):
        """A ring of thickness `px` in one colour, following the box's corner curve."""
        self._band(x, y, w, h, 0, min(px, h), color, insets)
        self._band(x, y, w, h, max(0, h - px), h, color, insets)
        self._ring_sides(x, y, w, h, px, color, color, insets)

    def _side_bars(self, x, y, w, r0, r1, px, left_c, right_c, li, ri):
        """The left and right edges of rows r0..r1, inset by li/ri."""
        if r1 <= r0:
            return
        if left_c is not None:
            self.fill(x + li, y + r0, px, r1 - r0, left_c)
        if right_c is not None:
            self.fill(x + w - ri - px, y + r0, px, r1 - r0, right_c)

    def surface(self, role, x, y, w, h, ground=None, theme=None):
        """Draw one box the way the ACTIVE SKIN says to. Rectangles and alpha only - no blur, no
        assets - because that is all this renderer has, and it covers every direction built so far
        (`SKINS.md` is the authoring reference; `../skin-system.md` is the ruling).

            fill    ("solid", role) | ("gradient", top, bottom) | ("gloss", role)
                    | ("striped", base, line, period[, "grain"]) | ("none",)
            edge    one spec, or a LIST of specs: ("none",) ("bevel", light, dark)
                    ("ring", role, px) ("glow", role, reach) ("inner", role, reach)
                    ("cap", role[, px]) ("underline", role[, px])
            radius  0-12, or [tl, tr, br, bl]

        A rounded box is CLIPPED: only its corner rows are drawn one at a time, so an edge follows
        the curve and a square box still costs what it always did. `ground` is unused and kept only
        so existing callers do not break.

        `theme` draws the box the way THAT look would - its palette and its recipes - without
        switching the live one. The skin picker's preview needs exactly that, and used to carry its
        own miniature copy of this function to get it (which is why it previewed every rounded skin
        as square).
        """
        prev_palette = getattr(self, "_palette", None)
        self._palette = theme
        try:
            self._surface(role, x, y, w, h, theme)
        finally:
            self._palette = prev_palette

    def _surface(self, role, x, y, w, h, theme):
        surfaces = (theme.get("surfaces") if theme else None) or SURFACES
        rec = surfaces.get(role) or SURFACE_DEFAULTS.get(role) or SURFACE_DEFAULTS["raised"]
        fill = rec.get("fill") or ("solid", "surface")
        edge = rec.get("edge") or ("none",)
        corners = self._corners(rec.get("radius") or 0)
        insets = self._insets(h, corners)
        self._edge_corners = corners    # `glow` grows this box's curve; it cannot re-derive it

        kind = fill[0]
        if kind == "solid":
            self._band(x, y, w, h, 0, h, self._role(fill[1]), insets)
        elif kind == "gloss":
            # the program's own highlighted-row look, as a recipe: a solid face under a white sheen
            # over its top 45% and a 1px bright top edge (this is what `draw_gloss_bar` drew).
            self._band(x, y, w, h, 0, h, self._role(fill[1]), insets)
            self._band(x, y, w, h, 0, max(1, h * 45 // 100), C["gloss"], insets)
        elif kind == "gradient":
            top, bot = self._role(fill[1]), self._role(fill[2])
            steps = max(1, min(h, 24))      # 24 bands is smooth at 305px and costs 24 fills
            for i in range(steps):
                y0, y1 = h * i // steps, h * (i + 1) // steps
                if y1 > y0:
                    t = i / float(max(1, steps - 1))
                    self._band(x, y, w, h, y0, y1,
                               tuple(int(top[c] + (bot[c] - top[c]) * t) for c in range(4)), insets)
        elif kind == "striped":
            # Alternating 1px lines: brushed metal, a CRT's scanline, a pinstripe, a weave, grain.
            # "grain" makes the spacing irregular, which is what stops wood moiring against the
            # text rows (asked for by the Cartridge pass, 2026-09-14).
            base, line = self._role(fill[1]), self._role(fill[2])
            period = max(2, min(8, int(fill[3]) if len(fill) > 3 else 3))
            grain = len(fill) > 4 and str(fill[4]) == "grain"
            self._band(x, y, w, h, 0, h, base, insets)
            row, step = 0, period
            while row < h:
                self._band(x, y, w, h, row, row + 1, line, insets)
                row += step
                if grain:
                    step = max(2, period + ((row * 7) % 3) - 1)

        edges = edge if (edge and isinstance(edge[0], (list, tuple))) else (edge,)
        for one in edges:
            if one and one[0] != "none":
                self._draw_edge(one, x, y, w, h, insets)

    def rounded_rect(self, x, y, w, h, color, radius=0, px=0):
        """A filled (`px=0`) or ringed (`px>0`) rect in one colour, following `radius`.

        `surface()` draws the boxes the SKIN names a role for and takes its radius from that role.
        This is for the shapes it does not - a colour strip across a card's top, a badge, a switch,
        a focus bar. Without it each of those was a plain rect, and a rounded skin showed a square
        corner wherever one sat (owner 2026-09-14: "this breaks the round border smooth feel").

        `radius` is one number or `[tl, tr, br, bl]`, same as a skin's."""
        if w <= 0 or h <= 0:
            return
        insets = self._insets(h, self._corners(radius))
        if px > 0:
            self._ring(x, y, w, h, min(px, h), color, insets)
        else:
            self._band(x, y, w, h, 0, h, color, insets)

    def role_shape(self, role):
        """`(corner radii, outline thickness)` of a `role` box - what a caller needs to draw INSIDE
        one without painting over its own outline or squaring off its curve."""
        rec = SURFACES.get(role) or SURFACE_DEFAULTS["raised"]
        edge = rec.get("edge") or ("none",)
        edges = edge if (edge and isinstance(edge[0], (list, tuple))) else (edge,)
        px = 0
        for one in edges:
            if not one:
                continue
            if one[0] in ("ring", "cap"):
                px = max(px, max(1, int(one[2])) if len(one) > 2 else 1)
            elif one[0] == "bevel":
                px = max(px, 1)
        return self._corners(rec.get("radius") or 0), px

    def draw_bands(self, x, y, w, h, radius=0):
        """The theme's rainbow: horizontal stripes top to bottom, h split over the band colours.

        `h * i // n` boundaries always shorted the LOW-INDEX bands first: at h=4, n=5 (the header
        rule under the titlebar, `app.py`'s `header()`) band 0 got height 0 every frame and only
        bands 1-4 ever drew. `divmod` hands the leftover rows to the first `h % n` bands instead,
        so band 0 draws whenever there is any row to give it, and the heights still sum to
        exactly `h`."""
        n = len(BANDS)
        base, extra = divmod(h, n)
        insets = self._insets(h, self._corners(radius))
        row = 0
        for i, color in enumerate(BANDS):
            band_h = base + (1 if i < extra else 0)
            if band_h > 0:
                self._band(x, y, w, h, row, row + band_h, calm(color), insets)
            row += band_h

    def draw_rainbow_fill(self, x, y, w, h):
        """A progress fill: band colours left to right, glossed."""
        for sx, sw, i in rainbow_segments(x, w):
            self.fill(sx, y, sw, h, BANDS[i])
        self.fill(x, y, w, max(1, h * 45 // 100), C["gloss"])

    def draw_progress(self, x, y, w, h, frac):
        rad = self.role_shape("inset")[0]
        self.rounded_rect(x - 2, y - 2, w + 4, h + 4, C["outline"], radius=rad)
        self.rounded_rect(x, y, w, h, C["surface"], radius=rad)
        frac = max(0.0, min(1.0, frac))
        if frac > 0:
            self.draw_rainbow_fill(x, y, int(w * frac), h)

    def draw_sticker_panel(self, w, h, title, center=False):
        """A modal panel: scrim, white outline, surface body, title over a thin rainbow rule.
        The scrim and the panel stay BELOW the header, which stays lit on every screen.
        Returns the panel's top-left (x, y).

        `center` is forwarded to `draw_panel_at` and nothing else - every modal in the app comes
        through here, so the default stays `False` and only the two callers the owner ruled on
        (R5.4) pass it."""
        self.fill(0, HEADER_Y1, WIDTH, HEIGHT - HEADER_Y1, C["scrim"])
        x, y0 = (WIDTH - w) // 2, HEADER_Y1 + max(4, (FOOTER_Y0 - HEADER_Y1 - h) // 2)
        return self.draw_panel_at(x, y0, w, h, title, center=center)

    def draw_panel_at(self, x, y0, w, h, title, right_text=None, center=False):
        """The panel body every panel in the app shares - the sticker frame, the skin's body and
        title band, the title, and the rainbow rule under it. The CALLER places it and draws the
        scrim, because a modal is centred and the game sheet is pinned to the right; everything
        below that is identical, and used to be written twice. Returns the top-left (x, y).

        `center` centres the caption in its title band instead of setting it at the standard left
        offset. ⚠ ELEVEN panels share this function and the owner ruled on exactly two of them
        (R5.4: the collection editor and the picture picker), so it is an opt-in argument and its
        default NEVER moves - flipping the default recaptions the game sheet, the tag filter, the
        Start menu, the confirm box and the rest along with them."""
        # The sticker frame is a square rect, so a skin that rounds its panel showed dark square
        # marks at each corner (found by the Candy pass, 2026-09-14). A rounded panel carries its
        # own edge instead - the frame is for the square, sticker-like looks it was drawn for.
        if not any(self._corners((SURFACES.get("raised") or {}).get("radius") or 0)) \
                and not any(self._corners((SURFACES.get("panel_title") or {}).get("radius") or 0)):
            self.fill(x - 3, y0 - 3, w + 6, h + 6, C["outline"])
        # Body and title band go through the SKIN, like the rest of the chrome: they were a flat
        # `surface` fill under a fixed white wash, which no look could touch, so every modal read
        # greyer than the skin around it (found by the Glass pass, 2026-09-14).
        self.surface("raised", x, y0, w, h)
        self.surface("panel_title", x, y0, w, 40)
        band = self.surface_ground("panel_title")
        if center:
            self.draw_centered(title, x + w // 2, y0 + 7, SIZE_TITLE, ink_on(band))
        else:
            self.draw_text(title, x + 12, y0 + 7, SIZE_TITLE, ink_on(band))
        if right_text:
            # R6.1: the count was drawn in the RAW `muted` token while the caption beside it went
            # through the helpers - 1.24:1 on heirloom, where the title band fills from `muted`
            # itself. Same guard as every other small label on a themed surface.
            self.draw_right(right_text, x + w - 12, y0 + 11, SIZE_SMALL,
                            lit_ink(C["muted"], band, 4.5))
        self.draw_bands(x, y0 + 40, w, 5)
        return x, y0

    def icon_inks(self, role):
        """(primary ink, second ink) for a flat pictogram drawn on a `role` surface, cached.

        The answer depends only on the skin and the surface, and the search below walks six
        candidate colours - without the cache that ran once per card per frame, five times over on
        the carousel alone."""
        hit = _ICON_INKS.get(role)
        if hit is not None:
            return hit
        out = self._icon_inks(role)
        _ICON_INKS[role] = out
        return out

    def _icon_inks(self, role):
        """(primary ink, second ink) for a flat pictogram drawn on a `role` surface.

        A skin that names `icon_ink` / `icon_accent` gets exactly those. A skin that names neither
        gets what the card's own ground demands, which flips by itself between a light unselected
        card and a dark selected one - the case a single fixed colour cannot cover."""
        ground = self.surface_ground(role)
        ink = C["icon_ink"] if SKIN_SET("icon_ink") else ink_on(ground)
        if SKIN_SET("icon_accent"):
            return ink, C["icon_accent"]
        # The second ink has TWO jobs and the second one is the one that gets forgotten: it must
        # read on the card, AND it must not read as the first ink. Picking `accent` was wrong on
        # both counts - `accent` is what most skins fill their SELECTED card with, so the one
        # colour guaranteed to vanish there was the one being chosen (mint dashes on a mint card,
        # owner-reported 2026-09-14).
        #
        # So score every colour the skin already owns on both axes, normalised so 1.0 is the
        # threshold in each, and take the best of the two worst cases. That is deliberately the
        # most DISTINCT readable colour, never the most saturated: the accent runs to 59 % of the
        # pixels on some marks, and maximising vividness there turns a pictogram into a blob
        # beside a photograph of a real console.
        # ⚠ Score the colour that would actually be DRAWN, not the raw token. `lit_ink` pulls an
        # unreadable colour toward the ink until it clears the floor, and on a light skin that pull
        # can land it exactly ON the primary ink - scoring the token first picked two identical
        # inks on Platinum and LCD (caught here, 2026-09-14).
        # The most DISTINCT colour that still reads on the card - not the most balanced one.
        # Scoring `min(seen, apart)` and taking the best of those picked a safe mid-grey on
        # Platinum and an olive on LCD over colours that were also fine and far louder; the owner's
        # ask was punch ("too little contrast between colors themselves"), and punch is the `apart`
        # term. `best` is only the consolation prize for a skin where nothing qualifies.
        best, best_score, punchiest, punchiest_apart = None, -1.0, None, -1.0
        for key in ACCENT_CANDIDATES:
            cand = C[key]
            if _seen_on(cand, ground) < 1.0:      # a SCORE, not a flag: 1.0 is "just enough"
                # toward the ink, never blindly toward `fg`: on a skin whose palette sits on the
                # same side of the scale as its card, `fg` walks the colour INTO the ground.
                cand = readable(cand, ground, 3.0, toward=ink)
            seen, apart = _seen_on(cand, ground), _color_distance(cand, ink)
            if seen >= 1.0 and apart >= DISTINCT_MIN and apart > punchiest_apart:
                punchiest, punchiest_apart = cand, apart
            score = min(seen, apart / float(DISTINCT_MIN))
            if score > best_score:
                best, best_score = cand, score
        return ink, punchiest or best

    def art_halo(self, role):
        """The colour console ARTWORK is haloed in on a `role` surface.

        Artwork cannot be recoloured - it is photographic - so the card gives it an edge instead of
        a frame. Unset resolves to the ink the ground demands, which is a LIGHT halo on a dark skin:
        the artwork set is dark-heavy (29 of 46 tiles carry most of their ink below luminance 40),
        so without this the dark skins are where removing the well would have hurt.

        ⚠ Every caller of this draws its art ON a card. The one card that draws no card - Manage
        collections (D50, 2026-09-16) - does NOT come here: its halo IS its selection cue and is
        picked in `ui_rows._draw_tile` from `selected_cue()` - the colour this skin CHANGES to when
        a card is selected, at that skin's own spread - under the cursor, and from `muted` at rest,
        against the page. This one keeps `ART_HALO_REACH`, the plain 3px artwork edge. An
        optional `ground` override lived here for one hour on 2026-09-16 for that caller and is
        deleted with it; do not add one back for a halo that is not on a surface."""
        return C["art_shade"] if SKIN_SET("art_shade") else ink_on(self.surface_ground(role))

    def surface_ground(self, role):
        """The colour a surface recipe ends up looking like - what text drawn ON it must contrast
        with. A gradient is judged by its bottom half, a `none` fill by the page behind it.

        ⚠ Had no `gloss` branch until this pass, so it fell through to `C["bg"]` (the page, not
        the surface) for the default `row` recipe (`("gloss", "accent")`) - this is the function
        that picks ink for the cursor card, both tab states, the art/list well and the modal
        title band, so every one of those read against the wrong ground on any skin that never
        touched `row` (found 2026-09-14, `out/perf-frame.md`)."""
        rec = SURFACES.get(role) or SURFACE_DEFAULTS["raised"]
        fill = rec.get("fill") or ("solid", "surface")
        if fill[0] in ("solid", "striped", "gloss"):
            return self._role(fill[1])             # gloss's sheen is a wash OVER this, not the ink ground
        if fill[0] == "gradient":
            # the MIDPOINT, not the bottom: text sits across the whole box, and judging a
            # dark-to-bright face by its bottom colour picks the wrong ink for its top half
            # (found by the Neon pass, 2026-09-14)
            top, bot = self._role(fill[1]), self._role(fill[2])
            return tuple((top[i] + bot[i]) // 2 for i in range(3)) + (255,)
        return C["bg"]

    def _wordmark_colors(self):
        """Per-glyph draw colour for WORDMARK, cached (see `_wordmark_cache_key()`). Used to run
        `calm()`+`readable()` for all 9 constant glyphs every frame (out/perf-frame.md)."""
        key = _wordmark_cache_key()
        if _WORDMARK_COLORS["key"] != key:
            _WORDMARK_COLORS["value"] = [readable(calm(BANDS[i % len(BANDS)]), C["surface"])
                                         for i in range(len(WORDMARK))]
            _WORDMARK_COLORS["key"] = key
        return _WORDMARK_COLORS["value"]

    def _wordmark_widths(self):
        """Per-glyph pixel width for WORDMARK at SIZE_TITLE, cached the same way. Used to run
        `self.measure()` on all 9 glyphs every time a screen needed the mark's total width."""
        key = _wordmark_cache_key()
        if _WORDMARK_WIDTHS["key"] != key:
            _WORDMARK_WIDTHS["value"] = [WORDMARK_SPACE if ch == " " else self.measure(ch, SIZE_TITLE)
                                         for ch in WORDMARK]
            _WORDMARK_WIDTHS["key"] = key
        return _WORDMARK_WIDTHS["value"]

    def draw_wordmark(self, x, y):
        """The app's name, drawn from the LIVE skin: its typeface, its band colours, one band per
        letter, each calmed. Returns its width so the header can put the screen title after it.

        It used to be `assets/logo.png` - a fixed rainbow bitmap, identical in all ten looks, and
        still reading JSM long after the app became Row Stack (owner 2026-09-14).

        Owner ask 2026-11-28 (projects/game-christmas): a picture logo again - when
        `assets/wordmark.png` exists it is drawn INSTEAD, at its own size, NEAREST-scaled (pixel
        art), vertically centred in the header's 40 px. Delete the file and the drawn mark returns."""
        if SKIN_WORDMARK:
            return self._draw_skin_wordmark(x, y)
        img = self._wordmark_image()
        if img:
            h = img[2]
            self.blit("wordmark_img", x, max(0, (HEADER_Y1 - h) // 2) if y < HEADER_Y1 else y)
            return img[1]
        cx = x
        colors = self._wordmark_colors()
        for i, ch in enumerate(WORDMARK):
            if ch == " ":
                cx += WORDMARK_SPACE
                continue
            cx += self.draw_text(ch, cx, y, SIZE_TITLE, colors[i])[0]
        return cx - x

    def wordmark_width(self):
        """What `draw_wordmark` will take, without drawing it - the screens that place text after
        the mark need the width before the frame starts (it changes with the skin's typeface)."""
        if SKIN_WORDMARK:
            return self._draw_skin_wordmark(0, 0, measure_only=True)
        img = self._wordmark_image()
        if img:
            return img[1]
        return sum(self._wordmark_widths())

    def _skin_mark(self):
        """(texture, w, h) of the live skin's wordmark mark, loaded when the skin changes; None when
        the skin names none, it will not load, or SDL is not up."""
        path = SKIN_WORDMARK.get("mark")
        if not path or getattr(self, "renderer", None) is None:
            return None
        img = (getattr(self, "textures", None) or {}).get("wordmark_skin")
        if img and getattr(self, "_skin_mark_path", None) == path:
            return img
        if getattr(self, "_skin_mark_failed", None) == path:
            return None
        if self.load_picture("wordmark_skin", path):
            sdl2.SDL_SetTextureScaleMode(self.textures["wordmark_skin"][0], sdl2.SDL_ScaleModeLinear)
            self._skin_mark_path = path
            return self.textures["wordmark_skin"]
        self._skin_mark_failed = path
        return None

    def _draw_skin_wordmark(self, x, y, measure_only=False):
        """The skin's own logo (owner ask 2026-12-23): its mark, a white PNG tinted with
        `mark_ink`, then its text in `text_ink`, both centred in the header. Returns the width."""
        cx = x
        mark = self._skin_mark()
        if mark:
            tex, w, h = mark
            if not measure_only:
                ink = SKIN_WORDMARK.get("mark_ink") or C["fg"]
                my = max(0, (HEADER_Y1 - h) // 2) if y < HEADER_Y1 else y
                self.blit_art(tex, sdl2.SDL_Rect(cx, my, w, h), ink)
            cx += w
        text = SKIN_WORDMARK.get("text")
        if text:
            if mark:
                cx += WORDMARK_GAP
            if measure_only:
                cx += self.measure(text, SIZE_TITLE)
            else:
                cx += self.draw_text(text, cx, y, SIZE_TITLE, SKIN_WORDMARK.get("text_ink") or C["fg"])[0]
        return cx - x

    def _wordmark_image(self):
        """(texture, w, h) of `assets/wordmark.png`, loaded once; None when the file is absent or will
        not load (then the drawn wordmark is used). Needs a renderer: None before SDL is up."""
        img = (getattr(self, "textures", None) or {}).get("wordmark_img")
        if img or getattr(self, "_wordmark_img_absent", False):
            return img                   # loaded, or known absent; `free_assets` drops the texture
        if getattr(self, "renderer", None) is None:
            return None
        path = os.path.join(getattr(self, "asset_dir", self.app_dir), "assets", "wordmark.png")
        if os.path.isfile(path) and self.load_picture("wordmark_img", path):
            return self.textures["wordmark_img"]
        self._wordmark_img_absent = True   # no file, or it will not load: the drawn mark for this run
        return None

    # A five-pointed star as SPANS, not a glyph: nine rows of (x, width) on a 9-wide grid. Most of
    # the ten skins ship a typeface with no U+2605, so the favourite mark drew as an empty box
    # (owner 2026-09-14). Rects always draw.
    STAR_ROWS = ((4, 1), (3, 3), (3, 3), (0, 9), (1, 7), (2, 5), (1, 3), (5, 3), (0, 2), (7, 2))

    def draw_x_mark(self, x, y, color):
        """A drawn X, 9x9 - the delete mark in a games list. Returns its width."""
        for i in range(9):
            self.fill(x + i, y + i, 2, 1, color)
            self.fill(x + 8 - i, y + i, 2, 1, color)
        return 12

    # An open eye - a lens with a pupil - for a game marked for ATTENTION (broken, rescrape,
    # image, description, category). Owner 2026-09-14: a diamond reads as something GOOD, and
    # these tags all mean "look at this". Spans on an 11x6 grid, drawn like every other mark.
    EYE_ROWS = ((0, ((3, 5),)),
                (1, ((1, 2), (8, 2))),
                (2, ((0, 1), (4, 3), (10, 1))),
                (3, ((0, 1), (4, 3), (10, 1))),
                (4, ((1, 2), (8, 2))),
                (5, ((3, 5),)))

    def draw_eye_mark(self, x, y, color):
        """A drawn eye, 11x6 - any tag that is not delete. Returns its width."""
        for row, spans in self.EYE_ROWS:
            for sx, sw in spans:
                self.fill(x + sx, y + row, sw, 1, color)
        return 14

    def draw_star_mark(self, x, y, color):
        """The favourite star, 9x10, drawn. Returns its width so text can follow it."""
        rows = ((0, (4, 1)), (1, (3, 3)), (2, (3, 3)), (3, (0, 9)), (4, (1, 7)), (5, (2, 5)),
                (6, (1, 3)), (6, (5, 3)), (7, (0, 2)), (7, (7, 2)))
        for row, (sx, sw) in rows:
            self.fill(x + sx, y + row, sw, 1, color)
        return 11

    def draw_wifi_mark(self, x, y):
        """A discreet Wi-Fi glyph: three ascending bars, muted - built from `fill` rects so no
        font glyph is needed (item 11: "discreet"). ~13px wide, ~10px tall."""
        bar_w, gap, base_h, step = 3, 2, 4, 3
        for i in range(3):
            h = base_h + i * step
            self.fill(x + i * (bar_w + gap), y + (base_h + 2 * step - h), bar_w, h, C["muted"])

    def draw_open_mark(self, x, y, color):
        """The "this leaves Row Stack and opens its own program" icon: a small open-cornered box
        with an arrow going out of its top right - the mark every desktop and phone uses for
        "opens elsewhere". 11x11, returns its width.

        Built from `fill` rects, NEVER a font glyph, for the same reason `draw_wifi_mark` is: a
        skin font that lacks the character draws an empty box instead, which is exactly the defect
        of 2026-09-14 (`areas/gaming/vintage/r36h/memory/20260914-i-skin-fonts-drew-symbols-as-empty-boxes.md`). Rects are
        in every skin.

        The box is deliberately OPEN at the top right, so the arrow reads as leaving it rather than
        sitting inside it. Owner 2026-09-14: the words "Opens" had to go, the icon says it."""
        # box: left, bottom, right (short - stops below the gap), top (short - stops before it)
        self.fill(x, y + 2, 1, 9, color)
        self.fill(x, y + 10, 9, 1, color)
        self.fill(x + 8, y + 6, 1, 5, color)
        self.fill(x, y + 2, 5, 1, color)
        # the arrow out of the corner: a 4-step diagonal, then the two barbs of its head
        for i in range(4):
            self.fill(x + 4 + i, y + 5 - i, 1, 1, color)
        self.fill(x + 7, y + 0, 4, 1, color)
        self.fill(x + 10, y + 0, 1, 4, color)
        return 11

    def draw_battery_mark(self, x, y, pct, charging=False):
        """The battery reading: just the number and a percent sign, no box, no outline (owner
        2026-09-14: "it's a black square with a green number behind... no need for the black
        background"). White while it is fine, `drop` when it is not. Returns its width."""
        text = "%d%%" % (pct if pct is not None else 0)
        low = pct is not None and pct <= 15 and not charging
        return self.draw_text(text, x, y, SIZE_SMALL, C["drop"] if low else C["fg"])[0]

    def draw_attention(self, text, x, y):
        """A small label that PULSES (opacity on a ~1.2s sine) - rainbow-cycling through BANDS in
        the party theme, a solid `accent` in sober (item 13: "act on this", never red - red stays
        reserved for danger). Alpha is applied via texture alpha-mod, not baked into the cached
        text texture, so the pulse does not mint a new cache entry every frame.
        # ponytail: alpha-mod is set on the shared (text, size, color) texture each call; safe as
        # long as this exact glyph/colour pair is never drawn elsewhere via plain draw_text.
        """
        now = time.time()
        frac = (math.sin(now * (2 * math.pi / 1.2)) + 1) / 2  # 0..1 breathing
        alpha = int(90 + 165 * frac)
        if current_theme() == "party":
            band = BANDS[int(now / 1.2 * len(BANDS)) % len(BANDS)]
            color = (band[0], band[1], band[2], 255)
        else:
            color = C["accent"]
        tex, w, h = self.text(text, SIZE_SMALL, color)
        sdl2.SDL_SetTextureAlphaMod(tex, alpha)
        r = sdl2.SDL_Rect(x, y, w, h)
        sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None, r)
        return w, h

    def draw_toast(self, text, danger=False):
        """Item 28: transient feedback ("Applied") as a small plate over the screen instead of
        footer text — the mockup's `.toast` (dark ink on a light plate) in this app's vocabulary.
        A danger notice gets the `drop` plate AND a ⚠, so the warning never rests on colour alone
        (`color-not-only`). Drawn last, over anything, including a modal panel."""
        label = ("⚠  " + text) if danger else text
        plate = C["drop"] if danger else C["fg"]
        w = min(WIDTH - 32, self.measure(label, SIZE_SMALL) + 36)
        x, y = (WIDTH - w) // 2, TOAST_BOTTOM - TOAST_H
        self.fill(x - 3, y - 3, w + 6, TOAST_H + 6, C["scrim"])
        self.draw_gloss_bar(x, y, w, TOAST_H, plate)
        self.draw_centered(self.clip_text(label, SIZE_SMALL, w - 24), WIDTH // 2, y + 5, SIZE_SMALL,
                           ink_on(plate))

    def draw_loading(self, text=None, frac=None):
        """Busy screen: THE RACE, alone (owner ruling 2026-09-28 - see LOADING_LAND above). One
        element, as the cassette before it was: no panel, no caption, no progress bar.

        `text` and `frac` are still accepted and DRAWN NOWHERE: every caller (`app.py`'s
        `draw_busy`) says what it is waiting for, and dropping the arguments would only push the
        same nothing-to-draw into a dozen call sites in files other sessions own.

        Composed from the clock by `loading_blits` - two landscape bands and four runner cells,
        each blitted 1:1 (this renderer's scaling is linear and would soften the pixel art).

        The wait's loading screen is started here, the one painter (`start_loading_screen`: at
        once when one is already up), so no caller has to remember it."""
        self.start_loading_screen()
        # ONE read of the clock per painted frame: `tick_loading` compares against this
        n = int(time.time() * 1000 / LOADING_FRAME_MS)
        self._loading_frame = n % LOADING_FRAMES
        shot = self._loading_shot
        if shot["kind"] != "race":
            # an album's loading screen (2026-11-28), on the same LOADING_FRAME_MS repaint as
            # the race. ponytail: ~9 repaints a second caps a GIF's speed and the icon's drift;
            # a faster tick gate if a GIF ever needs more.
            self._draw_loading_shot(shot)
            self.renderer.present()
            return
        self.renderer.clear(C["bg"])
        for name, x, y, src in loading_blits(n):
            self.blit(name, x, y, src)
        self.renderer.present()

    def tick_loading(self, text=None, frac=None):
        """Keep the loading screen TURNING while a blocking call holds the main loop. THE one
        mechanism: every yield point in the program calls this and nothing does its own.

        ⚠ WHY it exists (owner 2026-09-16: "the cassette from loading, I see it as a picture, not
        as a GIF"). `draw_loading` picks its cell from the wall clock, but nothing repainted on
        the clock: `App.draw_busy` paints its SETTLE_FRAMES back to back in the same microsecond,
        so all of them show the SAME cell, and then the blocking work runs with no repaint at all.
        The frame picker was right and the drive was missing.

        It repaints ONLY when the clock has reached the next cell, so a caller may call it as
        often as it likes - a tight loop costs one comparison per turn, and work that yields
        faster than 90 ms no longer pays for a frame nobody can see. A caller in a loop that
        blocks calls this; a caller putting the screen UP for the first time still calls
        `draw_busy`, which fills every buffer (SETTLE_FRAMES) before the wait begins."""
        if getattr(self, "renderer", None) is None:
            return
        if loading_frame(time.time()) != getattr(self, "_loading_frame", None):
            self.draw_loading(text, frac)


def _selftest():
    """Checked by the synthesis seat, not by the panel: every theme in THEMES gets the exact
    key set, RGBA 4-tuples of 0-255 ints, a 5-colour bands, the four WCAG contrast floors, and
    six mutually distinguishable tag colours (see DISTINCT_MIN)."""
    c_keys = set(C)

    for name, theme in THEMES.items():
        keys = set(theme)
        assert keys - {"bands", "surfaces", "font", "type"} == c_keys, (
            "theme %r key set mismatch: %r" % (name, keys ^ (c_keys | {"bands", "surfaces", "font", "type"})))
        assert len(theme["bands"]) == 5, "theme %r needs exactly 5 bands, has %d" % (name, len(theme["bands"]))
        for key, value in theme.items():
            if key in ("surfaces", "font", "type"):
                continue         # recipes/typeface/shadow-glow are role names and numbers, not colours
            colors = value if key == "bands" else (value,)
            for color in colors:
                assert len(color) == 4 and all(isinstance(n, int) and 0 <= n <= 255 for n in color), \
                    "theme %r token %r is not an RGBA 4-tuple of 0-255 ints: %r" % (name, key, color)

        # One shared floor check (`theme_contrast_failures`) so a disk skin is held to exactly
        # the same standard as a built-in - the floors must not drift into two copies.
        failures = theme_contrast_failures(theme)
        assert not failures, "theme %r: %s" % (name, "; ".join(failures))

    print("ui_theme _selftest OK (%d themes)" % len(THEMES))


if __name__ == "__main__":
    # The race (2026-09-28): the pose advances once per LOADING_FRAME_MS and wraps at the cycle.
    _ms = LOADING_FRAME_MS / 1000.0
    assert [loading_frame(t) for t in (0, _ms * 0.99, _ms, _ms * LOADING_FRAMES,
                                        _ms * (LOADING_FRAMES + 1))] == [0, 0, 1, 0, 1]
    # Album animations (2026-11-28): each frame for its own ms, wrapping, or holding the last.
    _d = [1200, 700, 1200, 200]
    assert [loading_step(_d, m) for m in (0, 1199, 1200, 1900, 3099, 3100, 3300, 4500)] == \
        [0, 0, 1, 2, 2, 3, 0, 1], "frames by their ms, looping"
    assert loading_step(_d, 5000, loop=False) == 3 and loading_step(_d, 1300, loop=False) == 1
    # Every blit reads INSIDE its picture and lands INSIDE the scene - at every frame of a long
    # run, so a band that wraps off the strip's end is checked too.
    assert SCENE, "assets/loading-scene.json is missing - run `icons/icons.py scene`"
    _sizes = {}
    for _name in ASSETS:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets",
                               _name + ".png"), "rb") as _fh:
            _h = _fh.read(24)
        _sizes[_name] = (int.from_bytes(_h[16:20], "big"), int.from_bytes(_h[20:24], "big"))
    _sx0, _sy0 = (WIDTH - SCENE["scene"][0]) // 2, (HEIGHT - SCENE["scene"][1]) // 2
    for _n in range(0, SCENE["land_w"] + 50):
        _bl = loading_blits(_n)
        _land = [b for b in _bl if b[0] == LOADING_LAND]
        assert sum(b[3][2] for b in _land) == SCENE["scene"][0] * len(SCENE["bands"]), \
            ("the landscape bands must cover the scene's full width at frame %d" % _n)
        for _name, _x, _y, (_a, _b, _w, _hh) in _bl:
            _W, _H = _sizes[_name]
            assert 0 <= _a and _a + _w <= _W and 0 <= _b and _b + _hh <= _H, (_n, _name, _a, _b)
            assert _sx0 <= _x and _x + _w <= _sx0 + SCENE["scene"][0], ("off the scene", _n, _name)
    # the runners actually MOVE: over one cycle each shows every one of its poses
    for _r in range(len(SCENE["runners"])):
        _cells = {loading_blits(_n)[-len(SCENE["runners"]) + _r][3][0]
                  for _n in range(LOADING_FRAMES)}
        assert len(_cells) == LOADING_FRAMES, ("runner %d must cycle all its poses" % _r, _cells)
    segs = rainbow_segments(10, 101)
    assert segs[0][0] == 10 and sum(w for _x, w, _i in segs) == 101 and [i for _x, _w, i in segs] == [0, 1, 2, 3, 4]
    narrow = rainbow_segments(0, 3)
    assert all(w > 0 for _x, w, _i in narrow) and sum(w for _x, w, _i in narrow) == 3, "narrower than the bands: no gaps"
    assert NUM_COL_R < SCROLL_X0

    # item 28: the toast sits in the strip below the deepest content and above the footer band
    assert TOAST_BOTTOM <= HEIGHT, "the toast must stay on screen"
    assert TOAST_BOTTOM - TOAST_H >= 414, "the toast must clear the tallest content (tiles end at 413)"

    # themes: the six built-ins were DELETED 2026-09-14; every look now comes off disk.
    for _name in THEMES:
        # ponytail: "type" (shadow/glow) was missing from this exclusion set - any skin using it
        # (e.g. "blossom") failed here on an unrelated run; found while verifying this seat's own
        # changes, fixed inline (mechanical, one line, matches the "font"/"surfaces" precedent).
        extra = set(THEMES[_name]) - set(C) - {"bands", "surfaces", "font", "type"}
        assert not extra, "theme %r has stray keys: %r" % (_name, extra)
        assert set(C) - set(THEMES[_name]) == set(), "theme %r is missing colour roles" % _name
    assert THEMES, "there must always be at least one look — _load_disk_skins guarantees it"
    assert set(THEME_NAMES) == set(THEMES), "every theme must be reachable from the picker"
    assert set(THEME_LABELS) == set(THEMES), "every theme needs a picker label"
    assert DEFAULT_THEME in THEMES, "the default must exist"
    assert current_theme() in THEMES
    for _gone in ("party", "sober", "bench", "neogeo", "vector-phosphor", "nightlight"):
        assert _gone not in THEMES, "%r was deleted by owner ruling and must not come back" % _gone

    c_id, bands_id = id(C), id(BANDS)
    _first, _second = THEME_NAMES[0], THEME_NAMES[-1]
    set_theme(_first)
    first_bg = C["bg"]
    set_theme(_second)
    assert id(C) == c_id and id(BANDS) == bands_id, "set_theme must mutate, never rebind"
    assert C["bg"] == THEMES[_second]["bg"], "a module holding the same dict sees it"
    assert current_theme() == _second
    # surfaces travel with the theme and reset to the defaults for a theme that defines none
    assert set(SURFACES) == set(SURFACE_DEFAULTS)
    for _role in SURFACES:
        assert "fill" in SURFACES[_role] and "edge" in SURFACES[_role], _role

    # selected_cue: FOLLOW WHAT CHANGES between the unselected and the selected recipe, fill or
    # edge, and of what changed take whatever reads best on the page. The old rule ("always the
    # edge") is falsified below on purpose - it is what shipped for one day and what the owner
    # caught on the device, so the case that broke it is now a permanent check.
    _saved_sel, _saved_rest = dict(SURFACES["selected"]), dict(SURFACES["raised"])
    # jade's shape: the edge glow is the SAME near-black the unselected card already wears, and the
    # face is what turns green. An edge-first rule returns the near-black; this must return `ok`.
    SURFACES["raised"] = {"fill": ("gradient", "plate", "surface"),
                          "edge": [["ring", "line", 1], ["underline", "outline", 1]]}
    SURFACES["selected"] = {"fill": ("gradient", "ok", "outline"),
                            "edge": [["glow", "outline", 4], ["ring", "line", 1]]}
    assert selected_cue() == "ok", (
        "an edge that did not change is not the cue - the face that did is", selected_cue())
    # neon's shape: the opposite. The face goes to a near-black `plate` and the EDGE carries the
    # pink, so a fill-first rule would be just as wrong.
    SURFACES["raised"] = {"fill": ("gradient", "surface", "bg"), "edge": ("ring", "line", 1)}
    SURFACES["selected"] = {"fill": ("solid", "plate"),
                            "edge": [["ring", "accent", 1], ["glow", "accent", 7]]}
    assert selected_cue() == "accent", ("where the edge is what changes, the edge IS the cue",
                                        selected_cue())
    # ⚠ the skin's own declared WIDTH is deliberately not read. A skin that marks selection with a
    # flat 1px ring (enamel, filament, skin, stencil) would hand the icon a 1px cue, and the cue is
    # drawn at `CUE_OUTLINE_PX` on every skin instead - a silhouette has no unbroken perimeter to
    # trade on, so it needs its own weight. The knob that DID follow the skin's width was the soft
    # halo's reach, and spreading that haze further is exactly what failed three times.
    SURFACES["raised"] = {"fill": ("solid", "surface"), "edge": ("none",)}
    SURFACES["selected"] = {"fill": ("solid", "surface"), "edge": ("ring", "ok", 1)}
    assert selected_cue() == "ok", ("a ring-only skin still names its cue colour", selected_cue())
    assert CUE_OUTLINE_PX >= 2, "a 1px outline is what the owner could not see on the device"
    # nothing changes, nothing is declared, or every changed role is unknown -> `tag`, what the
    # Manage halo wore before 2026-09-16: never raises, never draws nothing.
    for _bad in ({}, {"edge": ("none",)}, {"edge": []}, {"edge": [["ring", "no-such-role", 1]]},
                 {"fill": ("solid", "surface"), "edge": ("ring", "ok", 1)}):
        SURFACES["raised"] = {"fill": ("solid", "surface"), "edge": ("ring", "ok", 1)}
        SURFACES["selected"] = dict(_bad)
        assert selected_cue() == "tag", ("a skin that expresses no change falls back to tag",
                                         _bad)
    SURFACES["raised"] = _saved_rest
    SURFACES["selected"] = _saved_sel
    # A name that no longer exists — a deleted built-in still saved in prefs.json, a skin file the
    # owner removed from the card — must land on the default, never raise.
    set_theme("party")
    assert current_theme() == DEFAULT_THEME and C["bg"] == THEMES[DEFAULT_THEME]["bg"], (
        "a deleted theme name falls back to the default skin")
    set_theme("does-not-exist")
    assert current_theme() == DEFAULT_THEME, "unknown name falls back to default"

    # ink_on picks by MEASURED contrast, not a brightness threshold, so it is right on light skins
    assert ink_on(C["bg"]) == C["fg"], "ink on the ground is the foreground"
    assert pick_ink((255, 255, 255, 255), (0, 0, 0, 255), (255, 255, 255, 255)) == (0, 0, 0, 255)
    assert pick_ink((0, 0, 0, 255), (0, 0, 0, 255), (255, 255, 255, 255)) == (255, 255, 255, 255)

    # D2: draw_bands must fill the strip exactly, and give every band a row whenever h >= the
    # band count - `h * i // n` used to zero band 0 whenever h < the band count (the 4px header
    # rule under the titlebar, app.py's header(), with 5 bands).
    class _FillRecorder(ThemeMixin):
        def __init__(self):
            self.calls = []

        def fill(self, x, y, w, h, color):
            self.calls.append((x, y, w, h, color))

    rec = _FillRecorder()
    rec.draw_bands(0, 100, 50, 5)
    assert len(rec.calls) == 5 and sum(c[3] for c in rec.calls) == 5, "h == n: one row each, no gaps"
    assert [c[1] for c in rec.calls] == [100, 101, 102, 103, 104]

    rec.calls = []
    rec.draw_bands(0, 200, 60, 4)
    assert sum(c[3] for c in rec.calls) == 4, "the strip must still be exactly filled"
    assert len(rec.calls) == 4, "band 0 must draw now (h < band count still drops exactly one band)"

    # D1: a gloss surface (the shipped default `row` recipe) must be judged against its OWN
    # face - theme_ground/_theme_ground/surface_ground used to fall through to bg (the page).
    _saved_row = dict(SURFACES["row"])
    SURFACES["row"] = dict(SURFACE_DEFAULTS["row"])
    assert theme_ground("row") == C["accent"], "theme_ground already had the gloss branch"
    assert rec.surface_ground("row") == C["accent"], "surface_ground needed the gloss branch"
    SURFACES["row"] = _saved_row
    assert _theme_ground(BASE_THEME, "row") == BASE_THEME["accent"], "_theme_ground needed it too"

    # D4, rewritten 2026-09-28: the loading screen decodes the race's two pictures and nothing
    # else (hero.png, the unicorn sheet, the hourglass and the cassette's spin sheet all stay on
    # disk, decoded nowhere). `blit()` has two call sites: the loading screen and the screen saver.
    assert ASSETS == (LOADING_LAND, LOADING_RUNNERS), ASSETS

    # R6.2: the five routed inks are gated on the colour that LANDS, not the raw token - the
    # drawing code pulls an unreadable token toward the ink and falls back to the better of
    # fg/bg, so a skin whose token fails there is fine and must not be refused. The gate still
    # bites where the palette has no readable ink for that ground at all: a face sitting at the
    # geometric midpoint of a skin's own two ends leaves both fallbacks at ~2.6:1.
    _mid = (81, 81, 81, 255)
    assert contrast_ratio(_theme_lit_ink({"fg": (149, 149, 149, 255), "bg": (0, 0, 0, 255)},
                                         _mid, _mid, ROUTED_INK_FLOOR), _mid) < ROUTED_INK_FLOOR, (
        "a palette with no readable ink for that ground must still fail the gate")
    assert contrast_ratio(_theme_lit_ink({"fg": (255, 255, 255, 255), "bg": (0, 0, 0, 255)},
                                         _mid, _mid, ROUTED_INK_FLOOR), _mid) >= ROUTED_INK_FLOOR, (
        "an unreadable TOKEN is not a failure - the helper's fallback is what gets drawn")

    # D3: the wordmark's colours/widths are cached until the (bands, surface, font) key moves.
    rec.measure = lambda s, size: len(s) * 7   # a stub App/renderer: no real font here
    colors_a = rec._wordmark_colors()
    assert rec._wordmark_colors() is colors_a, "same skin: must not recompute"
    widths_a = rec._wordmark_widths()
    assert rec._wordmark_widths() is widths_a, "same skin: must not recompute"
    _other = _second if current_theme() != _second else _first
    set_theme(_other)
    assert rec._wordmark_colors() is not colors_a, "a skin switch must move the cache key"
    assert rec._wordmark_widths() is not widths_a, "a skin switch must move the cache key"

    _selftest()
    print("ui_theme selftest OK")
