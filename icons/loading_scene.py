"""The loading screen's RACE - four characters running over a scrolling green-hill course.

Owner ruling 2026-09-28 (replaces the spinning cassette): a small animated scene, characters mixed
from many games, comical, looping like a GIF. Designed over three trials in
`archives/gaming-records/rowstack-build/loading-scene-20260928/_index.md`; the technique is written up for reuse in the
generate-image capability's `references/animated-loops.md`.

The MODEL drew the pictures (owner ruling: the model draws the motion), code only cuts them out,
lines them up and scrolls the landscape:
    gen/loading-runner-<char>/  one sheet per character: exaggerated comical run poses on magenta
    gen/loading-landscape/      a wide landscape, no characters

`icons.py scene` (free, no image calls) writes three files the screen reads - and nothing else:
    ../assets/loading-land.png      the landscape strip at screen scale, tiled with its mirror image
    ../assets/loading-runners.png   one ROW per runner, one CELL per pose, squash/stretch baked in
    ../assets/loading-scene.json    the layout: cell size, bands and speeds, runner x/phase, hops

The screen (`ui_theme.draw_loading`) composes a frame from the clock: two landscape bands at their
own offsets, then each runner's current cell lifted by its hop. Nothing is resampled on the device.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
GEN = os.path.join(HERE, "gen")
ASSETS = os.path.join(APP, "assets")

SCENE = (320, 240)            # the grid the art lives on; drawn x2 = 640x480 - FULL SCREEN (owner
                              # 2026-09-28; the approved trial was a 360x240 window, every number
                              # below was scaled up from it)
SCALE = 2
LAND_COLORS = 128             # the boot-splash scenes' density
RUNNER_COLORS = 40            # per runner, ONE palette over all its poses (per-pose palettes flicker)
GROUND_TOP = 0.68             # where the landscape's grass begins, measured on its source
HILLS_PX, GROUND_PX = 2, 6    # grid px per frame: the near ground moves faster (parallax)
FRAME_MS = 110                # owner-approved speed (trial 3)
ORDER = ("crash", "pacman", "mario", "sonic")                 # left to right
RUNNER_H = {"sonic": 70, "mario": 63, "pacman": 56, "crash": 74}
CX = {"crash": 55, "pacman": 124, "mario": 196, "sonic": 284}   # grid x of each runner's centre
PHASE = {"crash": 1, "pacman": 3, "mario": 0, "sonic": 2}      # out of step on purpose
HOP = (0, -6, -12, -4)                        # grid px per pose within a cycle of 4
SQUASH = {0: (1.12, 0.86), 2: (0.92, 1.1)}    # (x, y) on landing and at the top of the hop


def _image(d):
    return next(os.path.join(d, f) for f in sorted(os.listdir(d))
                if f.lower().endswith((".jpg", ".png", ".webp")))


def drop_lines(cell):
    """Clear what the model left of its PANEL FRAMES and GUTTERS inside a cut-out panel.

    ⚠ Two shapes, measured on the approved sheets: a flat band across a whole row or column (one
    sheet had a 24 px white gutter band along every panel top - and it counted in the runner's
    height, shrinking him), and thin frame lines. Bands are cleared PIXEL-WISE, never by deleting
    a whole piece: a runner touching the band is one connected piece with it, and deleting pieces
    deleted runners."""
    w, h = cell.size
    px = cell.load()

    def flat(p):
        return p[3] > 128 and (min(p[:3]) > 225 or max(p[:3]) < 45)

    for y in range(h):
        if sum(1 for x in range(w) if flat(px[x, y])) > 0.85 * w:
            for x in range(w):
                if flat(px[x, y]):
                    px[x, y] = (0, 0, 0, 0)
    for x in range(w):
        if sum(1 for y in range(h) if flat(px[x, y])) > 0.85 * h:
            for y in range(h):
                if flat(px[x, y]):
                    px[x, y] = (0, 0, 0, 0)
    seen = set()
    for y in range(h):
        for x in range(w):
            if px[x, y][3] <= 128 or (x, y) in seen:
                continue
            blob, stack = [], [(x, y)]
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop(); blob.append((cx, cy))
                for nx, ny in ((cx+1, cy), (cx-1, cy), (cx, cy+1), (cx, cy-1)):
                    if 0 <= nx < w and 0 <= ny < h and px[nx, ny][3] > 128 and (nx, ny) not in seen:
                        seen.add((nx, ny)); stack.append((nx, ny))
            xs = [p[0] for p in blob]; ys = [p[1] for p in blob]
            bw, bh = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
            if (bh <= 6 and bw > w / 4) or (bw <= 6 and bh > h / 4):
                for q in blob:
                    px[q] = (0, 0, 0, 0)
    return cell


def poses(key):
    """One runner's poses on the scene grid: cut the sheet into panels, key EACH panel on its own
    corner, clear frame leftovers, crop, scale ALL poses by one factor, one shared palette.

    ⚠ The sheet was asked for as 1 row of 4 and came back 4 x 2 for every runner - both rows are
    used (8 poses, two slightly different cycles). A second row shows as a flat line across the
    middle. ⚠ Keyed per PANEL: one sheet came back with a lighter purple top row than bottom."""
    from PIL import Image
    import icons
    im = Image.open(_image(os.path.join(GEN, "loading-runner-" + key))).convert("RGB")
    w, h = im.size
    mid = [im.getpixel((x, y)) for y in range(h // 2 - 12, h // 2 + 12) for x in range(0, w, 7)]
    rows = 2 if sum(1 for p in mid if min(p) > 225 or max(p) < 45) > 0.05 * len(mid) else 1
    cw, ch, G = w // 4, h // rows, 16
    crops = []
    for r in range(rows):
        for c in range(4):
            cell = drop_lines(icons.key_background(
                im.crop((c * cw + G, r * ch + G, (c + 1) * cw - G, (r + 1) * ch - G))))
            box = cell.getchannel("A").point(lambda a: 255 if a > 128 else 0).getbbox()
            crops.append(cell.crop(box))
    scale = RUNNER_H[key] / float(max(cr.height for cr in crops))
    smalls = [cr.resize((max(1, int(cr.width * scale)), max(1, int(cr.height * scale))), Image.BOX)
              for cr in crops]
    strip = Image.new("RGB", (sum(s.width for s in smalls), max(s.height for s in smalls)))
    x = 0
    for s in smalls:
        strip.paste(s.convert("RGB"), (x, 0)); x += s.width
    strip = strip.quantize(colors=RUNNER_COLORS, method=Image.MAXCOVERAGE,
                           dither=Image.NONE).convert("RGB")
    out, x = [], 0
    for s in smalls:
        cell = strip.crop((x, 0, x + s.width, s.height)).convert("RGBA")
        cell.putalpha(s.getchannel("A").point(lambda v: 255 if v > 128 else 0))
        out.append(cell); x += s.width
    return out


def landscape():
    """The landscape on the scene's grid height, followed by its MIRROR image: a picture and its
    mirror always join without a seam, so the scroll wraps with no seam hunting."""
    from PIL import Image, ImageOps
    im = Image.open(_image(os.path.join(GEN, "loading-landscape"))).convert("RGB")
    gh = SCENE[1]
    im = im.resize((int(im.width * gh / im.height), gh), Image.BOX)
    im = im.quantize(colors=LAND_COLORS, method=Image.MAXCOVERAGE, dither=Image.NONE).convert("RGB")
    tile = Image.new("RGB", (im.width * 2, gh))
    tile.paste(im, (0, 0)); tile.paste(ImageOps.mirror(im), (im.width, 0))
    return tile


def build():
    from PIL import Image
    land = landscape()
    runs = {k: poses(k) for k in ORDER}
    n_poses = len(runs[ORDER[0]])
    assert all(len(v) == n_poses for v in runs.values()), {k: len(v) for k, v in runs.items()}
    # bake squash/stretch in, at grid scale, then size ONE cell that fits every pose
    baked = {}
    for k in ORDER:
        baked[k] = []
        for n, c in enumerate(runs[k]):
            sx, sy = SQUASH.get(n % 4, (1.0, 1.0))
            baked[k].append(c.resize((max(1, int(c.width * sx)), max(1, int(c.height * sy))),
                                     Image.NEAREST))
    cw = max(c.width for v in baked.values() for c in v)
    chh = max(c.height for v in baked.values() for c in v)
    sheet = Image.new("RGBA", (cw * n_poses * SCALE, chh * len(ORDER) * SCALE), (0, 0, 0, 0))
    for r, k in enumerate(ORDER):
        for n, c in enumerate(baked[k]):
            # bottom-centred: the cell's bottom edge IS the runner's feet
            cell = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
            cell.paste(c, ((cw - c.width) // 2, chh - c.height), c)
            sheet.paste(cell.resize((cw * SCALE, chh * SCALE), Image.NEAREST),
                        (n * cw * SCALE, r * chh * SCALE))
    land.resize((land.width * SCALE, land.height * SCALE), Image.NEAREST).save(
        os.path.join(ASSETS, "loading-land.png"))
    sheet.save(os.path.join(ASSETS, "loading-runners.png"))
    split = int(SCENE[1] * GROUND_TOP) - 2
    layout = {
        "scene": [SCENE[0] * SCALE, SCENE[1] * SCALE],
        "frame_ms": FRAME_MS,
        "poses": n_poses,
        "cell": [cw * SCALE, chh * SCALE],
        "land_w": land.width * SCALE,
        # [top, height, px per frame] - hills slow, ground fast
        "bands": [[0, split * SCALE, HILLS_PX * SCALE],
                  [split * SCALE, (SCENE[1] - split) * SCALE, GROUND_PX * SCALE]],
        "feet_y": (int(SCENE[1] * GROUND_TOP) + 4) * SCALE,
        "hop": [v * SCALE for v in HOP],
        # centre x of each runner's slot, its sheet row, its phase
        "runners": [{"row": r, "cx": CX[k] * SCALE, "phase": PHASE[k]}
                    for r, k in enumerate(ORDER)],
    }
    with open(os.path.join(ASSETS, "loading-scene.json"), "w", encoding="utf-8") as f:
        json.dump(layout, f, indent=1)
    print("ok   loading-land.png %dx%d, loading-runners.png %dx%d (%d runners x %d poses), "
          "loading-scene.json" % (land.width * SCALE, land.height * SCALE, sheet.width,
                                  sheet.height, len(ORDER), n_poses))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    sys.exit(build())
