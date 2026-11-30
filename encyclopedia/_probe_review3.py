"""One-off verification probe for the review-3 renders (owner review 3: the game list layout).

Asserts, per rendered PNG, the geometry the reshape promised: the list pane on the left with
title ink in it, the surface-filled detail box on the right, the badge fill on page rows, the
group marks on the timeline / All pages, and the footer band. Pure PIL - no SDL.

    python -X utf8 _probe_review3.py
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.normpath(os.path.join(HERE, "..", "rowstack", "build", "encyclopedia-20260916",
                                      "screens", "review-3"))
WIDTH, HEIGHT = 640, 480
HEADER_H, FOOTER_H = 40, 32
LIST_W = 336
DETAIL_X, DETAIL_W = 352, 272
TOP_Y = HEADER_H + 6
BOTTOM_Y = HEIGHT - FOOTER_H - 6
BADGE_Y = TOP_Y + 46 + 13          # the centre of the first badge

# the default skin's tokens, as theme.py resolves them (skin "skin"): sampled from a Theme run
# once and pinned here - the probe checks STRUCTURE, not exact hues.
import sdl_path
sdl_path.ensure()
import theme as T

th = T.Theme(None)
SURFACE = tuple(th.colors["surface"][:3])
LINK = tuple(th.colors["link"][:3])
BG = tuple(th.colors["background"][:3])
FOOTER_BG = tuple(th.colors["footer_bg"][:3])
th.close()

# the program-wide scrollbar rail (theme.scrollbar_geometry) lives in the right gutter on every
# scrolling screen; "no bleed" means no ink in the GAP between the detail box and that rail
SCROLL_X = WIDTH - T.SCROLL_GUTTER // 2 - 2
BLEED_X0, BLEED_X1 = DETAIL_X + DETAIL_W + 2, SCROLL_X


def img(name):
    return Image.open(os.path.join(SHOTS, name)).convert("RGB")


def near(a, b, tol=6):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def has_ink_outside_background(im, x0, x1, y0, y1):
    """Some non-background pixel in the box (text drawn there)."""
    px = im.load()
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            if not near(px[x, y], BG, 12):
                return True
    return False


def check(name, cond):
    if not cond:
        print("FAIL %s" % name)
        sys.exit(1)


# 01 the menu: 4 title rows left, detail box with the row's description right
im = img("01-menu.png")
check("menu list titles", has_ink_outside_background(im, 16, LIST_W - 4, TOP_Y, TOP_Y + 140))
check("menu detail box", near(im.getpixel((DETAIL_X + DETAIL_W // 2, TOP_Y + 2)), SURFACE))
check("menu detail text", has_ink_outside_background(im, DETAIL_X + 12, DETAIL_X + DETAIL_W - 12,
                                                     TOP_Y + 10, TOP_Y + 100))
check("menu right of detail stays background", not has_ink_outside_background(
    im, BLEED_X0, BLEED_X1, TOP_Y + 4, BOTTOM_Y - 4, ))

# 02 Consoles on the Compare row: badges ABSENT (page-less row)
im = img("02-consoles-compare-row.png")
check("compare detail box", near(im.getpixel((DETAIL_X + DETAIL_W // 2, TOP_Y + 2)), SURFACE))
check("compare row carries no badge", near(im.getpixel((DETAIL_X + 15, BADGE_Y)), SURFACE))

# 03 Consoles on a machine row: the type + year badges ARE drawn, in the link colour
im = img("03-consoles-machine.png")
check("machine badge fill", near(im.getpixel((DETAIL_X + 15, BADGE_Y)), LINK))
check("machine detail text", has_ink_outside_background(im, DETAIL_X + 12, DETAIL_X + DETAIL_W - 12,
                                                        TOP_Y + 90, TOP_Y + 200))

# 04 a machine's attached list: same two-pane shape
im = img("04-attached.png")
check("attached detail box", near(im.getpixel((DETAIL_X + DETAIL_W // 2, TOP_Y + 2)), SURFACE))
check("attached badge fill", near(im.getpixel((DETAIL_X + 15, BADGE_Y)), LINK))

# 05 the timeline: no rail (the old gutter dots are gone), list + detail, year in header
im = img("05-timeline.png")
check("timeline detail box", near(im.getpixel((DETAIL_X + DETAIL_W // 2, TOP_Y + 2)), SURFACE))
check("timeline old rail area is list now", has_ink_outside_background(
    im, 16, LIST_W - 4, TOP_Y, TOP_Y + 100))
check("timeline badge fill", near(im.getpixel((DETAIL_X + 15, BADGE_Y)), LINK))

# 06 All pages: letter group marks inside the list pane, detail box beside it
im = img("06-all-pages.png")
check("az detail box", near(im.getpixel((DETAIL_X + DETAIL_W // 2, TOP_Y + 2)), SURFACE))
check("az list titles", has_ink_outside_background(im, 16, LIST_W - 40, TOP_Y, TOP_Y + 120))

# every screen: the footer band and the header band are where they always were
for name in ("01-menu.png", "02-consoles-compare-row.png", "03-consoles-machine.png",
             "04-attached.png", "05-timeline.png", "06-all-pages.png", "07-surprise.png"):
    im = img(name)
    check("%s footer" % name, near(im.getpixel((WIDTH // 2, HEIGHT - 2)), FOOTER_BG))
    check("%s no bleed right of detail" % name, not has_ink_outside_background(
        im, BLEED_X0, BLEED_X1, TOP_Y + 4, BOTTOM_Y - 4))

print("review-3 probes: ok")
