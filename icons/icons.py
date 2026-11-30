"""The Row Stack icon tool — generate a tile, convert it, check it.

ONE tool for the whole pipeline (owner ruling 2026-09-15: generated pixel art IS the method).
⚠ EXCEPT the System row (`section-` keys) and the Genre row (`genre-`), REALISTIC renders since
2026-09-28 (owner): same verbs, the console pictures as references, `real_tile` instead of the pixel
converter. A section is described (REAL_STYLE + its subject sentence); a genre is REDRAWN from its
pixel picture in `gen/_pixel/` (REDRAW + REDRAW_CHANGE) - its subject sentence is not sent.
⚠ And the Collections row's 25 OBJECTS + the Encyclopedia card, realistic since 2026-09-28: DESCRIBED
(COLL_STYLE + subject sentence), accepted collection tiles as references (COLL_REFS).
⚠ And the 60 CHARACTERS, realistic since 2026-09-28: subject + ALONE + COLL_STYLE, CHAR_REFS as
references; Kirby and Wario on their own chroma FIELDS (pink/purple cannot sit on magenta).

    python -X utf8 icons.py prompt <key>        # print the exact prompt, generate nothing
    python -X utf8 icons.py gen <key>           # PAID: one image call, saved under gen/<key>/
    python -X utf8 icons.py rekey <key>         # PAID: re-render the EXISTING picture onto a
                                                # magenta background, keeping the artwork identical
    python -X utf8 icons.py build <key>         # convert the newest generated image into the tile
    python -X utf8 icons.py build <key> --src X.jpg --out Y.png   # convert a VARIANT, touching no tile
    python -X utf8 icons.py build <key> --holes  # ALSO clear background ENCLOSED by the subject
                                                 # (net gaps, frame gaps). ⚠ eats white PARTS too
    python -X utf8 icons.py build <key> --holes --max-thick 40   # ...but only regions THINNER than
                                                 # 40 px, so a trapped sliver goes and a white
                                                 # square of the object stays
    python -X utf8 icons.py list               # every key, its subject, and whether it has a tile
    python -X utf8 icons.py holes               # which tiles MIGHT have enclosed background, to eyeball
    python -X utf8 icons.py scene               # the loading screen's race: landscape strip, runner
                                                # sheet and layout (`loading_scene.py`), free

`gen` then `build` is the normal path. They are separate on purpose: `gen` costs money and `build`
does not, so a conversion can be retuned without paying again.

The prompt is STYLE (below, one constant, identical for every icon) + the key's subject sentence,
read from `subjects.md`. That split is the owner's: the shared half must be the same for all of
them or the set does not hold together.

⚠ This tool WRITES `../assets/tiles/`. Nothing else may.
"""
import os
import re
import shutil
import subprocess
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
OUT = os.path.join(APP, "assets", "tiles")
GEN = os.path.join(HERE, "gen")
SUBJECTS = os.path.join(HERE, "subjects.md")
sys.path.insert(0, APP)

from rows import GENRES, COLLECTION_ICONS, CHARACTER_ICONS, DEFAULT_COLLECTION_ICON, slug  # noqa: E402

# `manage` is the Manage-collections CARD at the end of the Collections row (owner ruling
# 2026-09-16: it stops being a button and becomes a card, so it needs a picture). It is NOT
# pickable - it never goes in rows.COLLECTION_ICONS, which asserts exactly 20 pickable marks.
BUILTIN_COLLECTIONS = ("favorites", "played", "all", "manage", DEFAULT_COLLECTION_ICON)

# `ui-` is the fourth tile family: a picture that belongs to none of the genre, collection or System
# rows. Owner-agreed 2026-09-16 for the loading screen's hourglass, so every picture stays in one
# folder made by one tool. Add a key here only when the owner has asked for that picture.
# `encyclopedia`: the card of the Encyclopedia's own landing row (owner ruling E14, 2026-09-16).
UI_ICONS = ("tape", "encyclopedia")

TILE_W, TILE_H = 232, 154     # exactly what the card draws (ui_rows.TILE_ART_W / _H)
GRID_W = 116                  # grid pixels across; 2 screen pixels per grid pixel
COLOURS = 24                  # the palette cap - without it the result is a small photo
MARGIN = 4                    # screen pixels kept clear at the frame edge
# TWO tolerances, because one number cannot do both jobs and trying cost a round:
#  - FILL is TIGHT. A loose flood fill TUNNELS THROUGH pale parts of the object and hollows it out -
#    it ate the steel blades of `sword` and the terracotta body of `simulation` on 2026-09-15.
#  - FRINGE is LOOSE but BOUNDED to a few pixels deep, which is what removes the light halo the
#    tight fill leaves behind. Bounded depth is the whole trick: it cannot tunnel.
BG_TOLERANCE = 16             # flood fill: near-exact background only
FRINGE_TOLERANCE = 90         # halo cleanup: looser...
FRINGE_DEPTH = 6              # ...but never more than this many pixels in from the edge
# `build --holes` runs a SECOND, tighter pass that clears background the flood-fill cannot reach: a
# region ENCLOSED by the subject, like the gaps in a basketball net or between the ducks and their
# rail. Those come out as white patches on the card.
#
# ⚠ OPT-IN, never automatic. On a white background a WHITE PART of an object is indistinguishable
# from background: run with --holes on the chequered racing flag and it eats every white square.
# That happened. Which icons need it is recorded per icon in `subjects.md`.
ENCLOSED_TOLERANCE = 20
CHROMA_TOLERANCE = 40         # chroma pass: only NEAR-PURE magenta (sum of channel gaps <= 120)
SPILL_HUE_GAP = 20            # spill pass: an edge pixel this far in hue from what is inside it is foreign
                              # ⚠ 30 was too forgiving: the paw's wine-red specks (hue 344) sat 28
                              # away from the pad's own brown (hue 12) and survived
SPILL_HUE_ARC = 60            # ...and only pixels within this arc of magenta are candidates at all

# The shared half of every prompt. Identical for all 52 icons - that is what makes them one set.
# ⚠ It asks for a black background and the model OFTEN IGNORES THAT and uses white; the background
# keyer samples the corners rather than assuming, so both work.
STYLE = (
    "A BEAUTIFUL piece of pixel ART, not a utility icon: give it character, considered "
    "composition, and rich but controlled detail, at the quality of a loved game's sprite work. "
    "16-bit era pixel art, in the style of a Game Boy Color or Super Nintendo game sprite: "
    "LARGE VISIBLE SQUARE PIXELS, chunky blocky pixel grid, limited palette of about 20 colours, "
    "hard-edged flat areas of colour. NO OUTLINE AROUND THE OBJECT AT ALL - no black border, no dark keyline, no contour of any kind: the form is defined ENTIRELY by shading and value contrast, the way a product render is, and the outermost pixels are the object's own lit or shaded colour. Hue-shifted shading "
    "with cool shadows and warm highlights, visible pixel stair-stepping on every diagonal. "
    "Absolutely no gradients, no anti-aliasing, no blur, no soft edges, no glow. "
    "Landscape 3:2 composition, the object centred and filling most of the frame. "
    "Plain solid BRIGHT MAGENTA background (pure #FF00FF), nothing else in the scene, no floor, no shadow. The object itself must contain NO magenta. "
    "No text, no letters, no numbers, no logos, no watermark."
)


# The System row's shared half (owner 2026-09-28, `archives/gaming-records/rowstack-build/realistic-icons-20260928/`): realistic
# renders in the look of the CONSOLE pictures, so the row fits all 11 skins the way they do.
# Straight-on camera and a neutral body with ONE accent are owner rulings, not taste.
REAL_STYLE = (
    "A clean, realistic 3D product render in the exact style of the attached reference images: "
    "smooth surfaces, soft even studio lighting from above, gentle glossy highlights, crisp smooth "
    "edges, NO outline, NO pixel art, NO texture noise, NO grain. The object is seen STRAIGHT ON "
    "with no tilt, the way the references are. Its body is a NEUTRAL colour (light grey, off-white "
    "or charcoal) with at most ONE small accent colour, like the references. Few, large, clearly "
    "readable parts; small details only as surface markings. Landscape 3:2 composition, the WHOLE "
    "object centred and filling most of the frame, standing alone. Plain solid flat BRIGHT MAGENTA "
    "background (pure #FF00FF) with no floor, no shadow, no scenery. The object contains NO "
    "magenta, NO pink and NO purple. No text, no letters, no numbers, no logos, no watermark. "
    "STYLE REFERENCES: the 3 attached images are console pictures from the same interface, given "
    "ONLY to show the rendering style. Do NOT copy their subjects, shapes or colours - draw only "
    "the subject described. (1) Game Boy: clean front view, neutral grey body, one pink accent, "
    "smooth studio shading. (2) Super Nintendo controller: soft gloss, light grey with one lilac "
    "accent. (3) Mega Drive controller: glossy black with strong clean highlights that read on any "
    "background."
)
REAL_REFS = ("console-gb", "console-snes", "console-megadrive")   # in REAL_STYLE's order

# The GENRE row is realistic too (owner 2026-09-28), but a genre is REDRAWN from its approved pixel
# picture (`gen/_pixel/genre-<key>.png`), never re-described: two worded attempts lost the racing
# flag's artistry - owner: "take the other one and make it realistic, not trying to rethink it".
# Every clause below was earned by a failed redraw; see art-direction.md § 6.
REDRAW = (
    "Redraw the FIRST attached image as a realistic render. Keep EXACTLY its subject, composition, "
    "angle, pose, shape, folds, proportions, colours AND MATERIALS - painted stays painted, wood "
    "stays wood, plastic stays plastic, never turned into polished metal or gold (g4 turned "
    "yellow painted tin ducks into brass) - do not rethink or redesign anything; only "
    "turn the pixel art into a smooth, realistic 3D render with real materials, soft studio light "
    "and natural shadows that are darker shades of the object's OWN colour (the pixel art tints its "
    "shadows violet - a pixel-art habit, not the object's colour: never copy it), "
    "and gentle highlights, NO pixels, NO outline. %s The other attached images show ONLY the "
    "rendering finish wanted - never copy their subjects. Plain solid flat BRIGHT MAGENTA background "
    "(pure #FF00FF) with no floor, no shadow, no scenery; the object contains NO magenta, NO pink "
    "and NO purple. No text, no letters, no numbers, no logos, no watermark."
)
REDRAW_CHANGE = {  # the ONE change a genre's redraw may make; absent = none
    "puzzle": "ONE change only: the stickers are fully SCRAMBLED - every face a random mix of red, "
    "blue, yellow, green, white and orange. The cube stays whole and neat, no layer turned.",
    "light-gun": "The ducks are flat YELLOW PAINTED TIN fairground targets - matte-to-satin "
    "paint on thin sheet metal, NOT brass, NOT gold, NOT polished metal.",
    "music-dance": "ONE change only: a clear bright rim of light runs along each record's outer "
    "edge and across its grooves, so the dark discs read on a near-black background (g1's black "
    "records almost vanished on dark cards).",
}


# The COLLECTIONS row's 25 objects and the Encyclopedia card are realistic too (owner 2026-09-28,
# `archives/gaming-records/rowstack-build/realistic-collections-20260928/`): DESCRIBED - subject sentence + COLL_STYLE - with
# accepted realistic collection tiles as the ONLY references (owner: "give only the prompt and other
# new icon images"); no pixel source, no console tiles. The 60 character pictures stay pixel art.
COLL_STYLE = (
    "A realistic 3D render in the exact finish of the attached images: real materials, soft studio "
    "light, natural shadows in darker shades of the object's own colour, gentle highlights, smooth "
    "edges, NO pixels, NO outline. The attached images show ONLY the finish wanted - never copy their "
    "subjects. The whole object centred, filling most of a landscape 3:2 frame, standing alone. Plain "
    "solid flat BRIGHT MAGENTA background (pure #FF00FF) with no floor, no shadow, no scenery; the "
    "object contains NO magenta, NO pink and NO purple. No text, no letters, no numbers, no logos, "
    "no watermark."
)
COLL_REFS = ("collection-favorites", "collection-played", "collection-trophy", "collection-crown",
             "collection-sword")


# The 60 CHARACTERS are realistic too (owner 2026-09-28, `archives/gaming-records/rowstack-build/realistic-characters-20260928/`):
# described like the objects, with the owner-picked references below ("all games, themes,
# platformer, sports and strategy"). ALONE was earned: without it the model copied the All-games
# cartridges behind Link and drew Fox three times.
CHAR_REFS = ("collection-all", "section-themes", "genre-platformer", "genre-sports", "genre-strategy")
ALONE = "Exactly ONE single figure, alone, nothing beside or behind it"
MAGENTA = (255, 0, 255)
# A pink or purple character cannot sit on magenta: real_tile strips those hues. Its own field
# instead, named in the prompt; the field colour must not appear bright in the character.
FIELDS = {"kirby": ("BRIGHT GREEN", (0, 255, 0)), "wario": ("BRIGHT CYAN", (0, 255, 255))}


def field(key):
    """(name, rgb) of a character's non-magenta chroma field, or None."""
    return FIELDS.get(key.rsplit("-", 1)[0]) if key in CHARACTER_ICONS else None


def described_collection(key):
    return (key in BUILTIN_COLLECTIONS or key in COLLECTION_ICONS or key in CHARACTER_ICONS
            or key == "encyclopedia")


def realistic(key):
    return prefix_for(key) in ("section-", "genre-") or described_collection(key)


def redraw_source(key):
    """The approved pixel picture a genre is redrawn from (4x, on magenta), or None."""
    p = os.path.join(GEN, "_pixel", "genre-%s.png" % key)
    return p if os.path.exists(p) else None


# Image-to-image: hand the model the picture it already made and ask for a FEW narrow changes.
#
# ⚠ This is also how an OWNER-APPROVED picture keeps its artwork. When black outlines were banned,
# 30 tiles were regenerated from scratch - which threw away the pictures the owner had already
# approved and rolled 30 new ones he had not. The originals were parked at `gen/_alt-<key>-outlined/`
# and restored; the outline comes OFF the approved picture instead of a new picture being rolled.
# Owner, 2026-09-15: "for those images, it would be better if you took the original image that I
# approved before those regenerated." This is how an
# APPROVED picture gets its background fixed WITHOUT being reinvented - a fresh `gen` rolls a new
# image and loses what the owner signed off. Measured on `explore`: edge-vs-interior gap 0.62 (a
# bright ring) became 0.15 (clean), with the chest itself unchanged.
REKEY_PROMPT = (
    "Redraw this EXACT pixel-art image, keeping the subject, its composition, its colours, its "
    "shading and its pixel grid EXACTLY as they are. Change only two things: (1) replace the "
    "background with plain solid BRIGHT MAGENTA (pure #FF00FF) filling every pixel that is not the "
    "object, and (2) remove any light or white rim, halo or outline that sits between the object "
    "and the background, so the object's own outermost pixels meet the magenta directly, and "
    "(3) remove any BLACK OUTLINE, dark keyline or contour drawn around the object, so its form is "
    "defined only by its own shading and the outermost pixels are the object's own lit or shaded "
    "colour. Do not restyle, do not redraw the subject, do not add or remove detail."
)


def sections():
    """The System row's keys, READ from settings.py - never listed here.

    Two sections were once added by another session and had no picture at all, because this list
    was hardcoded. Reading it means a new section surfaces as a refused key instead of silently
    never being drawn.
    """
    try:
        import settings
        return tuple(s["key"] for s in settings.SECTIONS)
    except Exception:
        return ("device", "files", "library", "network", "performance", "themes",
                "screen_sound", "emulators")


def prefix_for(key):
    """`genre-`, `collection-` or `section-` for a key the app knows; None otherwise."""
    if key in [slug(g) for g in GENRES]:
        return "genre-"
    if key in COLLECTION_ICONS or key in CHARACTER_ICONS or key in BUILTIN_COLLECTIONS:
        return "collection-"
    if key in sections():
        return "section-"
    if key in UI_ICONS:
        return "ui-"
    return None


def subjects():
    """{key: subject sentence} parsed from `subjects.md` - the human doc IS the data."""
    out = {}
    for line in open(SUBJECTS, encoding="utf-8"):
        m = re.match(r"\|\s*`([a-z0-9_-]+)`\s*\|\s*([^|]+?)\s*\|", line)
        if m:
            subject = re.sub(r"\*\*|\*|`", "", m.group(2)).strip()
            if subject and subject.lower() not in ("", "-"):
                out[m.group(1)] = subject
    return out


def prompt_for(key):
    if prefix_for(key) == "genre-":
        return REDRAW % REDRAW_CHANGE.get(key, "")
    subj = subjects().get(key)
    if not subj:
        return None
    if key in CHARACTER_ICONS:
        p = "%s. %s. %s" % (subj.rstrip("."), ALONE, COLL_STYLE)
        f = field(key)
        if f:
            p = p.replace("BRIGHT MAGENTA background (pure #FF00FF)",
                          "%s background (pure #%02X%02X%02X)" % ((f[0],) + f[1]))
            p = p.replace("NO magenta, NO pink and NO purple", "NO %s" % f[0].lower())
        return p
    if described_collection(key):
        return "%s. %s" % (subj.rstrip("."), COLL_STYLE)
    if realistic(key):
        return "%s. %s" % (subj.rstrip("."), REAL_STYLE)
    return "Pixel art icon of %s. %s" % (subj.rstrip("."), STYLE)


# ---- turning a generated picture into a tile ------------------------------------------------

def key_background(im, tol=BG_TOLERANCE, holes=False, max_thick=None):
    """Flood-fill transparency in from the border, so interior areas of that colour survive.

    The reference colour is the MEDIAN of the four corners, so it works whether the model put the
    subject on black, white or anything else. Six of the first eight came back on white.
    """
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    # ⚠ Sample the WHOLE border, not the four corners. A model sometimes leaves a thin white margin
    # around a magenta field; corner sampling then keys the margin and leaves a magenta rectangle
    # behind the object, which is exactly what happened to `fighting` on 2026-09-15.
    from collections import Counter
    ring = Counter()
    for x in range(w):
        for y in (0, 1, 2, h - 3, h - 2, h - 1):
            ring[px[x, y][:3]] += 1
    for y in range(h):
        for x in (0, 1, 2, w - 3, w - 2, w - 1):
            ring[px[x, y][:3]] += 1
    # quantise so near-identical JPEG values group together, then take the most common band
    band = Counter()
    for c, n in ring.items():
        band[tuple(v // 16 for v in c)] += n
    top = band.most_common(1)[0][0]
    members = [c for c in ring if tuple(v // 16 for v in c) == top]
    bg = tuple(sum(c[i] for c in members) // len(members) for i in range(3))
    seen = bytearray(w * h)
    q = deque()
    for x in range(w):
        q.append((x, 0)); q.append((x, h - 1))
    for y in range(h):
        q.append((0, y)); q.append((w - 1, y))
    while q:
        x, y = q.popleft()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y * w + x]:
            continue
        r, g, b, _ = px[x, y]
        if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > tol * 3:
            continue
        seen[y * w + x] = 1
        px[x, y] = (0, 0, 0, 0)
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    # bounded fringe erosion: peel the anti-aliased halo the tight fill leaves, a pixel at a time
    for _ in range(FRINGE_DEPTH):
        doomed = []
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if not a:
                    continue
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > FRINGE_TOLERANCE * 3:
                    continue
                if any(px[nx, ny][3] == 0
                       for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1))
                       if 0 <= nx < w and 0 <= ny < h):
                    doomed.append((x, y))
        if not doomed:
            break
        for x, y in doomed:
            px[x, y] = (0, 0, 0, 0)

    # CHROMA PASS: magenta is the keying colour and the prompt forbids it inside the object, so a
    # NEAR-PURE magenta pixel is background wherever it sits - no connectivity needed. This catches
    # what the border fill cannot: a magenta field left behind when the model framed it in white
    # (`fighting`), and magenta showing through a frame's gaps (`strategy`, a trophy's handles).
    # ⚠ NEAR-PURE, measured from #FF00FF. It used to take anything with r>150, b>150, g<110 - which
    # is lavender and pink too - and punched 54,674 px out of the purple gem's facets (2026-09-15).
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and (255 - r) + g + (255 - b) <= CHROMA_TOLERANCE * 3:
                px[x, y] = (0, 0, 0, 0)

    if holes:
        # Component-aware, so a THICKNESS cap can separate the two cases that look identical to a
        # per-pixel test: the racing flag's white SQUARES are 70-126 px across and must survive,
        # while the sliver of background trapped between its pole and its edge is a few px thick.
        # `max_thick=None` clears every enclosed region (nets, frames); a number clears only
        # regions thinner than that.
        cleared = bytearray(w * h)
        for y0 in range(h):
            for x0 in range(w):
                i0 = y0 * w + x0
                if cleared[i0]:
                    continue
                r, g, b, a = px[x0, y0]
                if not a or abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > ENCLOSED_TOLERANCE * 3:
                    cleared[i0] = 1
                    continue
                comp, stack = [], [(x0, y0)]
                cleared[i0] = 1
                while stack:
                    x, y = stack.pop()
                    comp.append((x, y))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < w and 0 <= ny < h and not cleared[ny * w + nx]:
                            rr, gg, bb, aa = px[nx, ny]
                            if aa and abs(rr - bg[0]) + abs(gg - bg[1]) + abs(bb - bg[2]) <= ENCLOSED_TOLERANCE * 3:
                                cleared[ny * w + nx] = 1
                                stack.append((nx, ny))
                if max_thick is not None:
                    xs = [p[0] for p in comp]; ys = [p[1] for p in comp]
                    if min(max(xs) - min(xs) + 1, max(ys) - min(ys) + 1) > max_thick:
                        continue          # too thick to be a trapped sliver - it is part of the object
                for x, y in comp:
                    px[x, y] = (0, 0, 0, 0)
    return im


def quantize(im, colours=COLOURS):
    """Cut to a real limited palette, and make the alpha hard - pixel art has no soft edge.

    ⚠ The palette is NOT the reason a small coloured part vanishes. Measured 2026-09-16 on the
    unicorn, whose golden horn came out pink: 15,336 gold pixels in the raw, 210 after the downscale,
    ZERO after this step. Building the palette from the OPAQUE pixels only was tried and changed
    almost nothing (mean saturation moved by under 0.03 either way across seven tiles, up on some and
    down on others) - after keying, the background is ONE uniform colour, so it costs a single
    palette entry, not a share of the palette proportional to its area. Raising `colours` to 40 did
    not give the horn an entry either. A part that small simply does not earn a bucket: the fix is a
    THICKER part in the drawing, not a change here.
    """
    from PIL import Image
    alpha = im.split()[3]
    flat = im.convert("RGB").quantize(colors=colours, method=Image.MEDIANCUT, dither=Image.NONE)
    out = flat.convert("RGBA")
    out.putalpha(alpha.point(lambda a: 255 if a > 128 else 0))
    return out


def clear_key_spill(small, passes=2):
    """Clear magenta SPILL left on the object's edge, judged against what is INSIDE the edge.

    JPEG bleeds the magenta key into the object's outline, leaving a band of magenta-tinted pixels
    that no earlier step can catch: they are far from bright magenta in RGB (the fill and the fringe
    measure distance), and far from pure magenta (the chroma pass). The owner saw them as "sparkles"
    sticking out of the heart, the trophy, the horseshoe, the sunglasses and the racing flag's pole.

    The test is LOCAL, and that is the whole trick. An edge pixel is spill when its hue does not
    match the pixels one and two steps INSIDE it - the object's real colour. Comparing it with its
    side-by-side neighbours fails, because the spill band vouches for itself; comparing it with a
    fixed hue range fails, because a PURPLE object (cassette, gem) lives in that range.

    ⚠ A pixel with nothing inside it - a pole, a spark, a thin handle - is KEPT. Eroding those was
    the failure mode of every wider rule tried (2026-09-15).
    """
    import colorsys
    px = small.load(); w, h = small.size

    def hsv(p):
        return colorsys.rgb_to_hsv(p[0] / 255.0, p[1] / 255.0, p[2] / 255.0)

    def hue_gap(a, b):
        d = abs(a - b) % 360
        return min(d, 360 - d)

    def tinted(p):
        # ⚠ WIDE on purpose: any hue within SPILL_HUE_ARC of magenta counts as a candidate, because
        # the bleed lands anywhere from blue-purple to wine-red (the paw's specks measured hue 344,
        # just outside a window centred tighter). It is the INSIDE comparison below that decides -
        # a red object's red edge matches red and stays.
        hue, sat, _ = hsv(p)
        return ((p[0] + p[2]) / 2.0 - p[1] >= 20 and sat >= 0.2
                and hue_gap(hue * 360, 300) <= SPILL_HUE_ARC)

    for _ in range(passes):
        dist = [0 if px[i % w, i // w][3] < 128 else -1 for i in range(w * h)]
        q = deque(i for i, d in enumerate(dist) if d == 0)
        while q:
            i = q.popleft(); x, y = i % w, i // w
            for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if 0 <= nx < w and 0 <= ny < h and dist[ny * w + nx] < 0:
                    dist[ny * w + nx] = dist[i] + 1
                    q.append(ny * w + nx)
        doomed = []
        for y in range(h):
            for x in range(w):
                if dist[y * w + x] != 1 or not tinted(px[x, y]):
                    continue
                mine = hsv(px[x, y])[0] * 360
                inside = [px[nx, ny] for ny in range(max(0, y - 2), min(h, y + 3))
                          for nx in range(max(0, x - 2), min(w, x + 3))
                          if dist[ny * w + nx] in (2, 3)]
                if not inside:
                    continue          # thin part: nothing inside to compare against, so keep it
                alike = sum(1 for p in inside
                            if hsv(p)[1] >= 0.2 and hue_gap(hsv(p)[0] * 360, mine) <= SPILL_HUE_GAP)
                if alike * 2 < len(inside):
                    doomed.append((x, y))
        if not doomed:
            break
        for x, y in doomed:
            px[x, y] = (0, 0, 0, 0)
    return small


def strip_outline(tile, max_depth=2):
    """Erode a DARK ring at the object's edge - the black keyline the model draws anyway.

    Owner ruling: no black borders. A fresh generation obeys "no outline"; image-to-image does NOT
    (asking it to remove one from an approved picture was tried on 30 tiles and it kept them all).
    So the outline comes off here, deterministically.

    ⚠ DEPTH 2, and it was briefly 6. Depth 6 does clear a thick keyline (the crown's edge gap went
    0.70 -> 0.08) but it SPECKLES textured objects: each pass eats more dark pixels, so an asteroid's
    craters, a maze's walls and a catapult's timbers came back pitted. A shallow strip that leaves
    some keylines is better than a deep one that damages the artwork.

    ⚠ GUARDED: only runs when the object's INTERIOR is substantially lighter than its edge. A
    genuinely dark object - a black expansion module, a vinyl record - has dark edges because it IS
    dark, and eroding those would eat the subject rather than a keyline.

    ⚠ It REPAINTS, it does not delete. Deleting the keyline moved the object's own SILHOUETTE
    inwards, and because the test is per pixel (dark AND touching transparency) it bit unevenly
    along a diagonal - which is what the owner saw as "very rough edges" on the screwdriver
    (2026-09-16). Each doomed pixel now takes the colour of the lightest opaque neighbour that is
    not itself keyline, the same "look at what is really there beside it" idea as clear_key_spill.
    A pixel with no such neighbour (a lone dark speck) is still cleared.
    """
    import colorsys
    px = tile.load(); w, h = tile.size
    def val(p):
        return colorsys.rgb_to_hsv(p[0] / 255.0, p[1] / 255.0, p[2] / 255.0)[2]
    inner = [val(px[x, y]) for y in range(h) for x in range(w) if px[x, y][3] > 128]
    if not inner:
        return tile
    inner.sort()
    if inner[len(inner) // 2] < 0.35:          # the object itself is dark - leave its edges alone
        return tile
    for _ in range(max_depth):
        doomed = [(x, y) for y in range(h) for x in range(w)
                  if px[x, y][3] > 128 and val(px[x, y]) < 0.22
                  and any(px[nx, ny][3] == 0 for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1))
                          if 0 <= nx < w and 0 <= ny < h)]
        if not doomed:
            break
        # REPAINT, never delete: take the lightest opaque non-keyline neighbour's colour. Deleting
        # is what chewed the silhouette - see the docstring's third warning.
        repaint = {}
        for x, y in doomed:
            near = [px[nx, ny] for nx, ny in ((x+1, y), (x-1, y), (x, y+1), (x, y-1),
                                              (x+1, y+1), (x-1, y-1), (x+1, y-1), (x-1, y+1))
                    if 0 <= nx < w and 0 <= ny < h
                    and px[nx, ny][3] > 128 and val(px[nx, ny]) >= 0.22]
            repaint[(x, y)] = max(near, key=val) if near else (0, 0, 0, 0)
        for xy, c in repaint.items():
            px[xy] = c
    return tile


def despeckle(tile, min_px=12):
    """Clear stray specks: opaque islands under `min_px` tile pixels (3 grid pixels at 2x)."""
    px = tile.load(); w, h = tile.size
    seen = set()
    for y in range(h):
        for x in range(w):
            if px[x, y][3] == 0 or (x, y) in seen:
                continue
            blob, stack = [], [(x, y)]
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop(); blob.append((cx, cy))
                for nx, ny in ((cx+1, cy), (cx-1, cy), (cx, cy+1), (cx, cy-1)):
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny][3]:
                        seen.add((nx, ny)); stack.append((nx, ny))
            if len(blob) < min_px:
                for b in blob:
                    px[b] = (0, 0, 0, 0)
    return tile


def character_edge(tile):
    """The CHARACTER marks' edge (owner 2026-09-27/28): the model draws characters with a THICK,
    patchy dark outline, so the objects' one-grid-pixel `strip_outline` left a ragged rim (*"all
    the edges look a bit weird"*). Stripped TWO grid pixels deep instead, then stray specks cleared.

    ⚠ An even tinted outline painted all round (option C of
    `archives/gaming-records/rowstack-build/character-icons-20260927/r3/edges-abc.png`) shipped first and was REVERTED the next
    day - owner, on the handheld: *"they appear to have the black border that other icons don't
    have"*. Border-free matches the rest of the set; never paint an outline back on.
    """
    return despeckle(strip_outline(tile, max_depth=4))


def to_tile(im, grid_w=GRID_W, outline=False):
    """Crop to the subject, rebuild it on a clean pixel grid, centre it in the tile.

    It resamples TWICE on purpose: DOWN with a box filter, which averages each of the model's big
    blocks into one grid pixel and is what recovers a clean grid; then UP with NEAREST, which keeps
    the edges hard. Resizing straight to 232x154 blurs every edge and it stops being pixel art.
    """
    from PIL import Image
    box = im.split()[3].getbbox()
    if not box:
        raise SystemExit("nothing left after keying the background")
    im = im.crop(box)
    grid_h = max(1, int(round(grid_w * im.height / float(im.width))))
    max_gh = (TILE_H - 2 * MARGIN) // 2
    if grid_h > max_gh:
        grid_h = max_gh
        grid_w = max(1, int(round(grid_h * im.width / float(im.height))))
    small = clear_key_spill(quantize(im.resize((grid_w, grid_h), Image.BOX)))
    big = small.resize((grid_w * 2, grid_h * 2), Image.NEAREST)
    if big.width > TILE_W - 2 * MARGIN:
        scale = (TILE_W - 2 * MARGIN) / float(big.width)
        gw, gh = max(1, int(grid_w * scale)), max(1, int(grid_h * scale))
        big = clear_key_spill(quantize(small.resize((gw, gh), Image.BOX))).resize(
            (gw * 2, gh * 2), Image.NEAREST)
    tile = Image.new("RGBA", (TILE_W, TILE_H), (0, 0, 0, 0))
    tile.paste(big, ((TILE_W - big.width) // 2, (TILE_H - big.height) // 2), big)
    return character_edge(tile) if outline else strip_outline(tile)


def real_tile(path, key_rgb=MAGENTA):
    """A realistic render -> tile: magenta keyed out EVERYWHERE (soft over a band, then pulled out
    of the edge), cropped, fitted and centred. No pixel grid, no palette.

    Everywhere, not a border flood fill: that left magenta in enclosed holes (the TV's handle, the
    modem cord's loops). And the magenta is pulled out of EVERY pixel, not only the soft edge: the
    model lights a dark object as if the backdrop reflected on it, deep inside it (a Rubik's cube's
    black body: 12,002 tinted pixels; an edge band of 7 px cleared 56 %, all pixels 100 %).
    Safe only because REAL_STYLE and REDRAW ban magenta, pink and purple: min(R, B) > G is that hue.
    Another field (`FIELDS`: Kirby green, Wario cyan) is pulled out of the soft EDGE only - a
    whole-image green pull would grey Kirby's dark-green toy base."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.int16)
    k = np.array(key_rgb)
    on = k > 127
    alpha = np.clip((np.abs(a - k).max(axis=2) - 60) * 255 // 80, 0, 255)
    over = np.clip(a[:, :, on].min(axis=2) - a[:, :, ~on].max(axis=2), 0, None)
    if tuple(key_rgb) != MAGENTA:
        over[alpha == 255] = 0
    a[:, :, on] -= over[:, :, None]
    alpha[alpha < 16] = 0
    im = Image.fromarray(np.dstack([a, alpha]).clip(0, 255).astype(np.uint8), "RGBA")
    im = im.crop(im.getbbox())
    im.thumbnail((TILE_W, TILE_H), Image.LANCZOS)
    tile = Image.new("RGBA", (TILE_W, TILE_H), (0, 0, 0, 0))
    tile.alpha_composite(im, ((TILE_W - im.width) // 2, (TILE_H - im.height) // 2))
    return tile


def real_refs(keys=REAL_REFS, bg=MAGENTA):
    """REAL_REFS (or COLL_REFS) flattened onto the magenta the prompt asks for, kept in gen/_refs/ (never in a
    key's own folder, where newest_generated would pick one up as the picture)."""
    from PIL import Image
    d = os.path.join(GEN, "_refs")
    os.makedirs(d, exist_ok=True)
    out = []
    for k in keys:
        im = Image.open(os.path.join(OUT, k + ".png")).convert("RGBA")
        flat = Image.new("RGBA", im.size, tuple(bg) + (255,))
        flat.alpha_composite(im)
        out.append(os.path.join(d, "ref-%s%s.png" % (k, "" if tuple(bg) == MAGENTA else "-%02x%02x%02x" % tuple(bg))))
        flat.convert("RGB").save(out[-1])
    return out


def make_tile(key, src, **opts):
    """The one place that picks the converter: realistic for the System and Genre rows, pixel for the rest."""
    from PIL import Image
    if realistic(key):
        return real_tile(src, field(key)[1] if field(key) else MAGENTA)
    return to_tile(key_background(Image.open(src), **opts), outline=key in CHARACTER_ICONS)


def newest_generated(key):
    d = os.path.join(GEN, key)
    if not os.path.isdir(d):
        return None
    imgs = [os.path.join(d, f) for f in os.listdir(d)
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]
    return max(imgs, key=os.path.getmtime) if imgs else None


# ---- verbs ------------------------------------------------------------------------------------

def cmd_prompt(key):
    p = prompt_for(key)
    if not p:
        print("no subject for %r in subjects.md" % key)
        return 1
    print(p)
    return 0


def cmd_gen(key):
    if prefix_for(key) is None:
        print("REFUSED %s - no row in rows.py claims this key" % key)
        return 1
    p = prompt_for(key)
    if not p:
        print("no subject for %r in subjects.md" % key)
        return 1
    d = os.path.join(GEN, key)
    os.makedirs(d, exist_ok=True)
    # ⚠ `cast` must be RESOLVED, not called by bare name: on Windows it is a .CMD shim and
    # subprocess cannot exec it directly - a bare "cast" raises FileNotFoundError.
    cast = shutil.which("cast")
    if not cast:
        print("cast is not on PATH")
        return 1
    # The image model is resolved, never hardcoded - the roster is owner data.
    model = subprocess.run([cast, "route", "--caps", "image"], capture_output=True, text=True)
    import json
    m = json.loads(model.stdout).get("model")
    if not m:
        print("no image model available:", model.stdout.strip())
        return 1
    print("generating %s with %s ..." % (key, m))
    cmd = [cast, "api", m, "1", "-p", p, "--output-folder", d, "--image"]
    if prefix_for(key) == "genre-":
        if not redraw_source(key):
            print("REFUSED %s - no pixel picture to redraw at gen/_pixel/genre-%s.png" % (key, key))
            return 1
        cmd += ["--input-image", redraw_source(key)]   # FIRST: REDRAW says so
    refs = CHAR_REFS if key in CHARACTER_ICONS else COLL_REFS if described_collection(key) else REAL_REFS
    for ref in real_refs(refs, field(key)[1] if field(key) else MAGENTA) if realistic(key) else ():
        cmd += ["--input-image", ref]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout.strip()[-200:] or r.stderr.strip()[-200:])
    return 0 if newest_generated(key) else 1


def _flag(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def cmd_rekey(key):
    """Re-render an existing picture onto magenta, keeping the artwork. PAID: one call."""
    import json
    if prefix_for(key) is None:
        print("REFUSED %s - no row in rows.py claims this key" % key)
        return 1
    if realistic(key):
        print("REFUSED %s - rekey's prompt is pixel art; this row is realistic" % key)
        return 1
    src = newest_generated(key)
    if not src:
        print("no generated image for %s" % key)
        return 1
    cast = shutil.which("cast")
    if not cast:
        print("cast is not on PATH")
        return 1
    m = json.loads(subprocess.run([cast, "route", "--caps", "image"],
                                  capture_output=True, text=True).stdout).get("model")
    if not m:
        print("no image model available")
        return 1
    d = os.path.join(GEN, key)
    # ⚠ cast OVERWRITES image-1.jpg rather than adding a file, so "did a new file appear" is the
    # wrong test - it reported NO NEW FILE on six successful runs. Check the mtime and, decisively,
    # whether the background actually came back magenta.
    was = os.path.getmtime(src)
    r = subprocess.run([cast, "api", m, "1", "-p", REKEY_PROMPT, "--output-folder", d,
                        "--image", "--input-image", src], capture_output=True, text=True)
    now = newest_generated(key)
    from PIL import Image
    c = Image.open(now).convert("RGB").getpixel((0, 0))
    magenta = c[0] > 200 and c[2] > 200 and c[1] < 110
    ok = os.path.getmtime(now) > was and magenta
    print("%-16s %-18s corner %-15s %s" % (key, r.stdout.strip()[-16:], str(c),
                                           "ok" if ok else "CHECK - not magenta"))
    return 0 if ok else 1


def build_opts(key):
    """That key's keying flags, READ from its `subjects.md` row - never a second list in here.

    The verdicts live in the prose ("BUILD WITH `--holes`", "`--holes --max-thick 40`") because a
    human decided each one by looking; parsing them means `build --every` can never forget one, and
    there is still exactly ONE place that says which icon needs what.
    """
    for line in open(SUBJECTS, encoding="utf-8"):
        if not line.startswith("| `") or line.split("`")[1] != key:
            continue
        if "--holes" not in line:
            return {}
        mt = re.search(r"--max-thick (\d+)", line)
        return {"holes": True, "max_thick": int(mt.group(1)) if mt else None}
    return {}


SPIN_FRAMES = 12          # one tooth-to-tooth turn; 30 degrees a frame
SPIN_PAD = 4              # px of the tape ring taken with the hub, so its edge turns too


def find_hubs(tile):
    """The two round reel hubs in a face-on cassette: [(cx, cy, r), ...], left to right.

    Found, never hard-coded: a redrawn cassette moves them, and a silently stale coordinate would
    rotate a patch of shell instead of a reel. The hubs are the pale, unsaturated discs; the paper
    LABEL is pale too, so rows where nearly the whole width is pale are excluded as label.
    """
    import colorsys
    px = tile.load()
    w, h = tile.size

    def pale(x, y):
        c = px[x, y]
        if c[3] < 128:
            return False
        hh, ss, vv = colorsys.rgb_to_hsv(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)
        return vv > 0.75 and ss < 0.30

    band = [y for y in range(h) if 0 < sum(pale(x, y) for x in range(w)) < w * 0.55]
    pts = [(x, y) for y in band for x in range(w) if pale(x, y)]
    if not pts:
        raise SystemExit("no reel hubs found in the tile - is it drawn face on?")
    hubs = []
    for half in (lambda x: x < w // 2, lambda x: x >= w // 2):
        g = [p for p in pts if half(p[0])]
        if not g:
            raise SystemExit("only one reel hub found - a cassette needs two")
        xs = [p[0] for p in g]
        ys = [p[1] for p in g]
        hubs.append((sum(xs) // len(xs), sum(ys) // len(ys),
                     max(max(xs) - min(xs), max(ys) - min(ys)) // 2))
    if abs(hubs[0][2] - hubs[1][2]) > max(hubs[0][2], hubs[1][2]) // 3:
        raise SystemExit("the two hubs are very different sizes (%d and %d px) - is it face on? "
                         "an angled reel is an ellipse and cannot be spun" % (hubs[0][2], hubs[1][2]))
    return hubs


def cmd_spin(key):
    """Turn a tile's two reel hubs into a sprite sheet that SPINS. Free - no image call.

    The console's renderer cannot rotate a texture while it draws, so the spin is PRE-RENDERED, the
    way the retired unicorn loading animation was (`../assets/loading.png`, 24 frames at 140 ms).
    Only the hubs rotate; the shell, the label and the window stay still.

    Owner ask 2026-09-16: "if we could make a cassette tape, and make their gears spin, that would
    be awesome."
    """
    from PIL import Image, ImageDraw
    pre = prefix_for(key)
    if pre is None:
        print("REFUSED %s - no row in rows.py claims this key" % key)
        return 1
    tile = Image.open(os.path.join(OUT, pre + key + ".png")).convert("RGBA")
    hubs = find_hubs(tile)
    frames = []
    for i in range(SPIN_FRAMES):
        out = tile.copy()
        for cx, cy, r in hubs:
            r += SPIN_PAD
            box = (cx - r, cy - r, cx + r, cy + r)
            disc = tile.crop(box).rotate(360.0 * i / SPIN_FRAMES, resample=Image.NEAREST)
            mask = Image.new("L", disc.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, disc.size[0] - 1, disc.size[1] - 1), fill=255)
            # a pixel that rotated in from outside the tile is transparent - never paste it opaque
            mask = Image.composite(mask, Image.new("L", mask.size, 0),
                                   disc.split()[3].point(lambda a: 255 if a > 128 else 0))
            out.paste(disc, box, mask)
        frames.append(out)
    cols = 4
    rows = -(-SPIN_FRAMES // cols)
    sheet = Image.new("RGBA", (tile.width * cols, tile.height * rows), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(f, ((i % cols) * tile.width, (i // cols) * tile.height))
    dst = os.path.join(os.path.dirname(OUT), pre + key + "-spin.png")
    sheet.save(dst)
    print("ok   %s  %d frames of %dx%d, %d cols  hubs %s  -> %s"
          % (key, SPIN_FRAMES, tile.width, tile.height, cols,
             " ".join("(%d,%d,r%d)" % hb for hb in hubs), os.path.basename(dst)))
    return 0


def cmd_build_all():
    """Rebuild EVERY tile from its kept source - free, no image calls. Flags come from subjects.md.

    Exists because a converter change touches all 52 at once and rebuilding them by hand is how a
    per-icon flag gets dropped. It writes the live tiles, so it is an OWNER decision to run it: the
    pictures on the card were approved as they are.
    """
    done, skipped = [], []
    for pre, keys in (("genre-", [slug(g) for g in GENRES]),
                      ("collection-", list(BUILTIN_COLLECTIONS) + list(COLLECTION_ICONS)
                       + list(CHARACTER_ICONS)),
                      ("section-", list(sections())),
                      ("ui-", list(UI_ICONS))):
        for key in keys:
            src = newest_generated(key)
            if not src:
                skipped.append(key)
                continue
            opts = build_opts(key)
            make_tile(key, src, **opts).save(os.path.join(OUT, pre + key + ".png"))
            done.append((key, opts))
    for key, opts in done:
        print("ok   %-18s %s" % (key, " ".join(sorted(opts)) or "-"))
    if skipped:
        print("")
        print("SKIPPED (no kept source): %s" % ", ".join(skipped))
    print("")
    print("%d rebuilt, %d skipped" % (len(done), len(skipped)))
    return 0


def cmd_build(key):
    pre = prefix_for(key)
    if pre is None:
        print("REFUSED %s - no row in rows.py claims this key" % key)
        return 1
    # --src/--out exist so a VARIANT can be judged without overwriting the live tile: the whole
    # reason a picture gets replaced is that someone compared two of them.
    src = _flag("--src") or newest_generated(key)
    if not src:
        print("no generated image for %s - run `icons.py gen %s` first" % (key, key))
        return 1
    mt = _flag("--max-thick")
    tile = make_tile(key, src, holes="--holes" in sys.argv, max_thick=int(mt) if mt else None)
    dst = _flag("--out") or os.path.join(OUT, pre + key + ".png")
    tile.save(dst)
    box = tile.split()[3].getbbox()
    print("ok   %-16s fills %.2f w / %.2f h, %d colours  <- %s" % (
        key, (box[2] - box[0]) / float(TILE_W), (box[3] - box[1]) / float(TILE_H),
        len(set(tile.convert("RGB").getdata())), os.path.basename(src)))
    return 0


def cmd_holes():
    """List tiles whose pixels change when --holes is applied, so a human can eyeball them.

    It CANNOT decide for you, and must not: the same test flags a basketball net's gaps (real
    enclosed background, clear it) and a chequered flag's white squares (a real part of the object,
    never clear it). It only says "look at these". Verdicts go in `subjects.md` per icon.
    """
    from PIL import Image
    rows = []
    for key in sorted(os.listdir(GEN)):
        if key.startswith("_") or prefix_for(key) is None:
            continue
        src = newest_generated(key)
        if not src:
            continue
        plain = to_tile(key_background(Image.open(src), holes=False))
        holed = to_tile(key_background(Image.open(src), holes=True))
        a = sum(1 for v in plain.split()[3].getdata() if v > 128)
        b = sum(1 for v in holed.split()[3].getdata() if v > 128)
        if a and 100.0 * (a - b) / a > 1.0:
            rows.append((100.0 * (a - b) / a, key))
    for pct, key in sorted(rows, reverse=True):
        print("%5.1f%%  %s" % (pct, key))
    print(chr(10) + "%d to eyeball. Build each both ways and LOOK - the check cannot tell "
          "an enclosed gap from a white part of the object. Record the verdict in "
          "subjects.md." % len(rows))
    return 0


def cmd_list():
    subs = subjects()
    rows = [("genre-", [slug(g) for g in GENRES]),
            ("collection-", list(BUILTIN_COLLECTIONS) + list(COLLECTION_ICONS)
             + list(CHARACTER_ICONS)),
            ("section-", list(sections())),
            ("ui-", list(UI_ICONS))]
    for pre, keys in rows:
        print("\n== %s" % pre.rstrip("-"))
        for k in keys:
            has_tile = os.path.exists(os.path.join(OUT, pre + k + ".png"))
            has_gen = bool(newest_generated(k))
            print("  %-18s %s %s  %s" % (
                k, "tile" if has_tile else "----", "gen" if has_gen else "---",
                subs.get(k, "(NO SUBJECT in subjects.md)")[:70]))
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    verb = sys.argv[1]
    key = sys.argv[2] if len(sys.argv) > 2 else None
    if verb == "list":
        return cmd_list()
    if verb == "holes":
        return cmd_holes()
    # A FLAG, never the word "all": `all` is also a collection KEY (the All-games card), and
    # `build all` rebuilding every tile is how an agent building that one card rewrote 54 approved
    # pictures on 2026-09-28 (archives/gaming-records/rowstack-build/realistic-collections-20260928/_index.md).
    if verb == "build" and key == "--every":
        return cmd_build_all()
    if verb == "spin":
        return cmd_spin(key) if key else (print("spin needs a key"), 2)[1]
    if verb == "scene":
        import loading_scene
        return loading_scene.build()
    if not key:
        print("%s needs a key" % verb)
        return 2
    return {"prompt": cmd_prompt, "gen": cmd_gen, "build": cmd_build, "rekey": cmd_rekey}.get(
        verb, lambda k: (print("unknown verb %r" % verb), 2)[1])(key)


if __name__ == "__main__":
    sys.exit(main())
