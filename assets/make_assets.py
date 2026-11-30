"""Builds JSM's party-theme images (SPEC.md § v2 › Theme) on the PC with Pillow. Not deployed.

Sources (owner ask 2026-09-13): the Pi 3 "Jay's Party Station" unicorn
(`areas/gaming/vintage/pi-3/build/multiplayer-menus-20260911/mpfav-art/work/hero.png`, absent from the vault on 30 Nov 2026) and the owner's
unicorn loading GIF (`--gif`, default `C:\\Users\\henri\\Downloads\\alfa-alfatheunicorn.gif`).
Writes, beside this file: `logo.png` (the JSM wordmark), `hero.png` (home screen unicorn),
`loading.png` (a sprite sheet of SHEET_FRAMES GIF frames, SHEET_COLS per row, FRAME_PX square) and prints each size.
Overwrites only those three files.

    python make_assets.py [--gif PATH]
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
# workbench/rowstack/assets -> the installation root is three levels up; the Pi 3 unicorn lives in the vintage gaming area
VAULT_GAMING = os.path.normpath(os.path.join(HERE, "..", "..", "..", "areas", "gaming", "vintage"))
HERO_SRC = os.path.join(VAULT_GAMING, "pi-3", "build", "multiplayer-menus-20260911", "mpfav-art", "work", "hero.png")
BANDS = [(230, 57, 70), (255, 210, 63), (61, 189, 91), (58, 134, 255), (155, 93, 229)]
FONT = r"C:\Windows\Fonts\ariblk.ttf"
SHEET_FRAMES = 24   # every other GIF frame: 48 -> 24, played at 140 ms (the GIF's own 70 ms x 2)
SHEET_COLS = 8      # 8 x 3 grid = 1200x450: well under any mobile GPU's texture size limit
FRAME_PX = 150
HERO_H = 210
LOGO_H = 34


def rainbow(size):
    """Horizontal rainbow bands top to bottom, the Pi theme's band colours."""
    w, h = size
    im = Image.new("RGBA", size)
    d = ImageDraw.Draw(im)
    for i, c in enumerate(BANDS):
        d.rectangle([0, h * i // len(BANDS), w, h * (i + 1) // len(BANDS)], fill=c + (255,))
    return im


def gloss(im):
    """A soft white sheen over the top 45% of the opaque pixels."""
    w, h = im.size
    sheen = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sheen).rectangle([0, 0, w, int(h * 0.45)], fill=90)
    sheen = sheen.filter(ImageFilter.GaussianBlur(h * 0.06))
    white = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    mask = Image.composite(sheen, Image.new("L", (w, h), 0), im.split()[3])
    return Image.composite(white, im, mask)


def make_logo(path):
    logo_image(LOGO_H).save(path, optimize=True)


def logo_image(height):
    """The JSM wordmark: rainbow letters, glossed, in a thick white sticker outline, `height` px tall.
    Also used by `scripts/menu-images/descimg.py` for the Tools-menu picture."""
    font = ImageFont.truetype(FONT, 96)
    text = "JSM"
    box = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=font, stroke_width=10)
    w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
    shape = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shape).text((4 - box[0], 4 - box[1]), text, font=font, fill=255)
    outline = Image.new("L", (w, h), 0)
    ImageDraw.Draw(outline).text((4 - box[0], 4 - box[1]), text, font=font, fill=255, stroke_width=10, stroke_fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), outline)
    fill = rainbow((w, h))
    fill.putalpha(shape)
    out = Image.alpha_composite(out, gloss(fill))
    return out.resize((max(1, w * height // h), height), Image.LANCZOS)


def make_hero(path):
    hero_image(HERO_H).save(path, optimize=True)


def hero_image(height):
    """The Pi party unicorn, cropped to its content, `height` px tall (also used by descimg.py)."""
    im = Image.open(HERO_SRC).convert("RGBA")
    im = im.crop(im.getbbox())
    return im.resize((im.width * height // im.height, height), Image.LANCZOS)


def make_loading(gif, path):
    src = Image.open(gif)
    step = max(1, src.n_frames // SHEET_FRAMES)
    rows = -(-SHEET_FRAMES // SHEET_COLS)
    sheet = Image.new("RGBA", (FRAME_PX * SHEET_COLS, FRAME_PX * rows), (0, 0, 0, 0))
    # the GIF is black line art on transparency - invisible on the dark theme, so each frame sits on
    # a white rounded "sticker" card, the Pi party art's own outline style
    card = Image.new("RGBA", (FRAME_PX, FRAME_PX), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([2, 2, FRAME_PX - 3, FRAME_PX - 3], radius=22,
                                           fill=(255, 255, 255, 255), outline=BANDS[4] + (255,), width=4)
    frames = []
    for i in range(SHEET_FRAMES):
        src.seek(min(i * step, src.n_frames - 1))
        frames.append(src.convert("RGBA"))
    # ONE crop box for every frame (the union of their content): a per-frame crop made the unicorn jump
    boxes = [f.getbbox() for f in frames if f.getbbox()]
    union = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    for i, full in enumerate(frames):
        art = full.crop(union)
        scale = (FRAME_PX - 24) / float(max(art.size))
        art = art.resize((int(art.width * scale), int(art.height * scale)), Image.LANCZOS)
        frame = card.copy()
        frame.alpha_composite(art, ((FRAME_PX - art.width) // 2, (FRAME_PX - art.height) // 2))
        sheet.paste(frame, (i % SHEET_COLS * FRAME_PX, i // SHEET_COLS * FRAME_PX), frame)
    sheet.save(path, optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gif", default=r"C:\Users\henri\Downloads\alfa-alfatheunicorn.gif")
    args = ap.parse_args()
    for name, build in (("logo.png", make_logo), ("hero.png", make_hero),
                        ("loading.png", lambda p: make_loading(args.gif, p))):
        out = os.path.join(HERE, name)
        build(out)
        with Image.open(out) as im:
            print("%-12s %4dx%-4d %6d KB" % (name, im.width, im.height, os.path.getsize(out) // 1024))


if __name__ == "__main__":
    main()
