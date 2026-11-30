"""Rebuild assets/tiles/console-*.png from console art. PC only, never deployed.

Owner 2026-09-14: the device was still drawing flat hand-drawn pictograms while the HTML prototype
showed real controller renders — "the carousel is not looking the way it looks in the screenshots".
It did not need new artwork: the console already ships a curated, consistent set inside the
`R36H-theme-epicnoir` theme (124 per-system controller renders, transparent PNG, one house style).
This copies them into the tile slots.

TWO SOURCES, owner art first (owner 2026-09-16: "for Famicom and Pokemon Mini, use the pictures I
downloaded"):
  assets/console-art-owner/<key>.<ext>   photographs the owner supplied, tracked in git. A key with
        a file here is built from it and the theme is NOT consulted. This exists because the theme
        cannot serve two systems: its `controllers/fds.png` is BYTE-IDENTICAL to `famicom.png`, so
        the Disk System would wear the Famicom pad, and there is no `pokemonmini.png` at all. Those
        two were hand-drawn 150x100 pictograms until the owner supplied photographs; nothing is
        hand-drawn any more and no tile is exempt from the build.
  areas/gaming/vintage/r36h/bulk/theme-art/epicnoir/controllers/  (in the vault, gitignored there, 28 MB, pulled over SSH;
        `bulk/theme-art/_index.md` beside it has the re-pull command and the name mapping)

OUTPUT  assets/tiles/console-<key>.png at 300x200 RGBA, fitted and centred, never distorted.
        300x200 is ~1.8x the ~163x109 a tile actually draws — ample, and it keeps the deploy
        under `console.py`'s 2 MB upload guard.

Re-run after any change to either source:  python -X utf8 assets/make_tiles_from_theme.py
"""
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
# the theme art stays in the vault with the console data: workbench/rowstack -> ../../areas/gaming/vintage/r36h/bulk
SRC = os.path.abspath(os.path.join(APP, "..", "..", "areas", "gaming", "vintage", "r36h", "bulk", "theme-art", "epicnoir", "controllers"))
OWNER = os.path.join(HERE, "console-art-owner")
DST = os.path.join(HERE, "tiles")
CANVAS = (300, 200)


def owner_art(key):
    """The owner-supplied photograph for a key, or None. Any image extension."""
    stem = key.replace("console-", "", 1)
    for name in sorted(os.listdir(OWNER)) if os.path.isdir(OWNER) else []:
        if os.path.splitext(name)[0] == stem:
            return os.path.join(OWNER, name)
    return None


def cut_out(path, tol=40):
    """Open an image as RGBA with its background cleared.

    Real alpha is trusted as-is. A flat-backdrop photo is cut by flood-filling inward from the
    border, NOT by colour-keying: the Pokemon mini's shell is translucent, so keying every white
    pixel punches holes through the console. Only background connected to the outside is cleared.
    """
    import numpy as np
    from PIL import Image, ImageFilter

    im = Image.open(path)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        if np.asarray(im)[:, :, 3].min() < 250:
            return im
    im = im.convert("RGB")
    a = np.asarray(im).astype(np.int16)
    h, w = a.shape[:2]
    bg = np.array([a[0, 0], a[0, w - 1], a[h - 1, 0], a[h - 1, w - 1]], dtype=np.int16).mean(axis=0)
    near = np.abs(a - bg).max(axis=2) <= tol

    outside = np.zeros((h, w), dtype=bool)
    q = deque()
    for y, x in ([(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)]
                 + [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)]):
        if near[y, x] and not outside[y, x]:
            outside[y, x] = True
            q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and near[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True
                q.append((ny, nx))

    alpha = Image.fromarray(np.where(outside, 0, 255).astype(np.uint8), "L")
    out = im.convert("RGBA")
    out.putalpha(alpha.filter(ImageFilter.GaussianBlur(0.6)))
    return out


def main():
    try:
        from PIL import Image
    except ImportError:
        print("needs Pillow (PC only; the device has no PIL)", file=sys.stderr)
        return 1
    if not os.path.isdir(SRC):
        print("theme art not on disk: %s\nre-pull it first — bulk/theme-art/_index.md" % SRC,
              file=sys.stderr)
        return 1

    sys.path.insert(0, APP)
    import rows

    done, owned, missing = [], [], []
    for key in sorted(set(c[4] for c in rows.CONSOLES)):
        src = owner_art(key)
        if src:
            im = cut_out(src)
            owned.append(key)
        else:
            src = os.path.join(SRC, key.replace("console-", "", 1) + ".png")
            if not os.path.exists(src):
                missing.append(key)
                continue
            im = Image.open(src).convert("RGBA")
            done.append(key)
        # Trim the source's own transparent margins FIRST. Without this we centre the source
        # CANVAS, not the artwork, and any piece drawn off-centre in its own file (several are,
        # they carry a drop shadow on one side) sits visibly off-centre in the tile - owner
        # 2026-09-14: "some consoles are not centralized in their cards".
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        im.thumbnail(CANVAS, Image.LANCZOS)          # fit, never distort
        canvas = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
        canvas.paste(im, ((CANVAS[0] - im.size[0]) // 2, (CANVAS[1] - im.size[1]) // 2), im)
        canvas.save(os.path.join(DST, key + ".png"), optimize=True)

    print("converted %d controller renders" % len(done))
    print("from owner photographs: %s" % (", ".join(owned) or "none"))
    print("no art at all: %s" % (", ".join(missing) or "none"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
