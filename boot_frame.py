"""boot_frame.py - the early picture: the first frame of the next start's loading screen (or the still a
sequence names, THE STILL below), kept in the data folder as raw pixels in the console's own
screen-buffer layout (owner approval 2026-12-24, form AC-2375, change 1; design: the boot-speed Issue's
`build/design.md`).

Two files in the data folder (`<data>/`, on the console `/roms/tools/RowStack/data/`):

  boot-frame.raw   width x height pixels, 4 bytes each, rows top-down, no padding: exactly what
                   `/dev/fb0` takes (its size, stride and channel order are read from the device,
                   `read_layout`). `RowStack.sh` copies it to `/dev/fb0` before Python starts, when
                   its size equals the buffer's; `device-scripts/boot_logo.py` turns it into the
                   power-on logo.
  boot-frame.json  the record: which loading screen the frame shows (`screen`, an entry of
                   `albums.loading_pool`), the files it was made from with their sizes and times
                   (`sources`, the drawing code included), the skin and its background colour when the
                   frame depends on them (THE RACE only), the buffer layout (`fb`) and the frame
                   file's own size and time (`frame`), so a frame and record that do not belong
                   together are seen as stale. Every time is in whole 2-second steps (`TIME_STEP_NS`),
                   the card's own: a time the card rounded down still matches.

The frame is drawn by the program's own loading-screen code (`ui_theme.ThemeMixin.draw_loading`) into
a software renderer, never by a second renderer of the picture. `start_pick` makes the start's loading
screen the one the record names while that screen is still on the console (`albums.loading_pool`:
every loading screen on the console, whatever albums are on); `renew`, after the menu is up and after a
settings save, decides the next start's screen and rewrites the two files, each through
`durable_write.replace_file`, only when they would change. Nothing here may raise into the start path:
every public entry returns quietly on failure.

THE STILL (owner ask 2026-12-24). A sequence may name its still in `sequence.json` (`albums.py`): its
screen without anything that moves, so the frame painted before the program runs (a picture that cannot
turn) shows the logo without the ring of dots. When the next start's screen names one, the frame is
drawn from the still (`ui_theme`'s sequence code, the still as its one step; frame 1 when the still
cannot be read), and the still is among the record's `sources`. When any loading screen on the console
names a still, the next start's screen is one of those (`next_pick`), so a console with one such screen
writes its frame once and keeps it. The running program's loading screen still plays the frames.

Python 3.7, stdlib only at import (`device-scripts/boot_logo.py` imports it with no SDL). SDL and the
drawing code are imported only inside `_paint`, in the running program.

    python3 boot_frame.py --selftest
"""
import json
import os
import random
import shutil
import struct
import sys
import tempfile

import albums
import durable_write

FRAME_NAME = "boot-frame.raw"     # ⚠ RowStack.sh names it too: app.py's selftest checks the two agree
RECORD_NAME = "boot-frame.json"   # ⚠ and this one: the launcher paints only a frame that has its record
FB_SYS = "/sys/class/graphics/fb0"
FB_DEV = "/dev/fb0"
FBIOGET_VSCREENINFO = 0x4600      # linux/fb.h: struct fb_var_screeninfo, 160 bytes
VSCREENINFO_SIZE = 160
SIZE = albums.FULL_SCREEN         # what the program draws: 640x480
CHANNELS = "rgba"                 # fb_var_screeninfo's red, green, blue, transp, in that order
# The console's card (exFAT, kernel 4.4) keeps file times in 2-second steps: a file written at an odd
# second reads back one second earlier after a reboot. The record keeps and compares times in these steps.
TIME_STEP_NS = 2 * 10 ** 9


def paths(data_dir):
    """(frame file, record file) in the data folder."""
    return os.path.join(data_dir, FRAME_NAME), os.path.join(data_dir, RECORD_NAME)


# ---- the buffer's layout ----------------------------------------------------------------------

def byte_index(bit_offset, byteorder=None):
    """The byte of a 4-byte pixel that holds the 8-bit channel at `bit_offset` of the pixel value
    (fb_bitfield.offset): the pixel is one native 32-bit word."""
    i = bit_offset // 8
    return i if (byteorder or sys.byteorder) == "little" else 3 - i


def layout_from(w, h, bpp, stride, vinfo, byteorder=None):
    """The layout dict, or None when the buffer is not 32 bits a pixel with 8-bit red, green and blue
    (and an 8-bit or absent alpha) on whole bytes. `vinfo` is the raw fb_var_screeninfo."""
    if bpp != 32 or len(vinfo) < 80:
        return None
    fields = struct.unpack_from("=12I", vinfo, 32)
    channels = {}
    for n, c in enumerate(CHANNELS):
        offset, length, msb_right = fields[n * 3:n * 3 + 3]
        if c == "a" and length == 0:
            continue
        if length != 8 or offset % 8 or offset > 24 or msb_right:
            return None
        channels[c] = byte_index(offset, byteorder)
    if len(set(channels.values())) != len(channels):
        return None
    return {"w": w, "h": h, "bpp": bpp, "stride": stride, "channels": channels}


def frame_bytes(layout):
    return layout["w"] * layout["h"] * layout["bpp"] // 8


def usable(layout):
    """True when the program can fill the whole buffer with one frame: the layout was read, it is the
    size the program draws and its rows carry no padding."""
    return bool(layout) and (layout["w"], layout["h"]) == SIZE and layout["stride"] == layout["w"] * 4


def read_layout(sys_dir=FB_SYS, dev=FB_DEV):
    """The screen buffer's layout read from the device: the size and bits from the same sysfs files
    `RowStack.sh` reads, the channel order from FBIOGET_VSCREENINFO (a read-only ioctl). None when any
    of it cannot be read (no buffer, no permission, not Linux) or the layout is not one `layout_from`
    accepts."""
    try:
        import fcntl
        with open(os.path.join(sys_dir, "virtual_size")) as fh:
            w, h = (int(v) for v in fh.read().split(","))
        with open(os.path.join(sys_dir, "bits_per_pixel")) as fh:
            bpp = int(fh.read())
        with open(os.path.join(sys_dir, "stride")) as fh:
            stride = int(fh.read())
        fd = os.open(dev, os.O_RDONLY)
        try:
            vinfo = fcntl.ioctl(fd, FBIOGET_VSCREENINFO, bytes(VSCREENINFO_SIZE))
        finally:
            os.close(fd)
    except (OSError, ValueError, ImportError):
        return None
    return layout_from(w, h, bpp, stride, vinfo)


def convert(pixels, src, dst, src_step=4, dst_step=4):
    """`pixels` (whole pixels of `src_step` bytes, channel c at byte src[c]) re-laid as pixels of
    `dst_step` bytes with channel c at byte dst[c]. A channel `dst` does not name is dropped; a byte no
    channel fills is 0. One slice copy per channel: about 10 ms for a 640x480 frame on the console's
    processor class, against seconds for a loop over pixels."""
    n = len(pixels) // src_step
    out = bytearray(n * dst_step)
    for c, i in dst.items():
        out[i::dst_step] = pixels[src[c]::src_step]
    return bytes(out)


# ---- the record ---------------------------------------------------------------------------------

def sources(pick, asset_dir, theme):
    """The files the frame of `pick` is made from: the drawing code (`theme`, the `ui_theme` module,
    and this file), then the picture's own files (the race's pictures and layout as `theme` reads them;
    a still or GIF; a sequence's `sequence.json`, first frame and the still it names)."""
    out = [os.path.abspath(theme.__file__), os.path.abspath(__file__)]
    path = pick.get("path")
    if not path:
        return out + [theme.asset_png(asset_dir, n) for n in theme.ASSETS] + [theme.LOADING_LAYOUT]
    if os.path.isdir(path):
        seq = albums.read_sequence(path)
        return out + [os.path.join(path, "sequence.json")] + \
            ([seq["steps"][0][0]] + ([seq["still"]] if seq["still"] else []) if seq else [])
    return out + [path]


def stat_of(path):
    """[path, size, mtime in whole TIME_STEP_NS steps], with None for both when the file is missing."""
    try:
        st = os.stat(path)
        return [path, st.st_size, st.st_mtime_ns // TIME_STEP_NS]
    except OSError:
        return [path, None, None]


def record_for(pick, files, skin, bg, layout):
    """The record a frame of `pick` made now would carry (without its `frame` entry). The skin and its
    background count only for THE RACE: an album's screen is drawn over black at a start."""
    race = pick.get("kind") == "race"
    return {"screen": {"path": pick.get("path"), "kind": pick.get("kind")},
            "sources": [stat_of(p) for p in files],
            "skin": skin if race else None, "bg": list(bg) if race else None,
            "fb": layout}


def read_record(record_path):
    """The record on the card, or None when it is missing or unreadable."""
    try:
        with open(record_path, "rb") as fh:
            rec = json.loads(fh.read().decode("utf-8"))
    except (OSError, ValueError):
        return None
    return rec if isinstance(rec, dict) else None


def is_current(old, want, frame_stat):
    """True when the record on the card equals the one a new frame would carry and still describes the
    frame file beside it (its size and time). A crash between the two renames is caught here."""
    return (isinstance(old, dict) and dict((k, v) for k, v in old.items() if k != "frame") == want
            and old.get("frame") == frame_stat[1:] and frame_stat[1] == frame_bytes(want["fb"]))


def in_pool(rec, pool):
    """The entry of `pool` the record names (same path and kind), or None."""
    screen = rec.get("screen") if isinstance(rec, dict) else None
    if not isinstance(screen, dict):
        return None
    for entry in pool:
        if entry.get("path") == screen.get("path") and entry.get("kind") == screen.get("kind"):
            return entry
    return None


def start_pick(data_dir, pool):
    """The start's loading screen: the entry of `pool` the record names, so the program shows what the
    early picture showed; None (the caller picks as before) when there is no record or its screen is no
    longer on the console. One small file read; never raises."""
    try:
        return in_pool(read_record(paths(data_dir)[1]), pool) if data_dir else None
    except Exception:
        return None


def next_pick(old, pool, repick):
    """The next start's loading screen, among the screens that name a still when any does (an entry's
    `still`, `albums._loading`), else the whole pool. After a start (`repick`): one of those at random,
    which is the only one when there is one. After a settings save: the recorded one while it is still
    one of those, otherwise one at random."""
    pool = [e for e in pool if e.get("still")] or pool
    kept = None if repick else in_pool(old, pool)
    return kept or random.choice(pool)


# ---- writing ------------------------------------------------------------------------------------

def _remove(*names):
    for p in names:
        try:
            os.remove(p)
        except OSError:
            pass


def renew(app, repick, layout=None):
    """Bring the frame and record in the data folder up to date for the next start. `repick` after a
    start, not after a settings save (`next_pick`). `layout` is the device's (`read_layout`) unless given.

    -> "kept" (nothing changed: no drawing, no write), "written", "removed" (the buffer cannot take a
    frame: a stale one is deleted), or "failed" (logged). Once the frame is found not current, a
    renewal that does not complete leaves neither file, so the launcher paints nothing rather than a
    screen the program will not show; a failure before that leaves the files as they were.
    Never raises: the menu is already up and an error here must not take it down."""
    stale = None          # the two files, once found not current and removed
    try:
        layout = layout or read_layout()
        frame_path, record_path = paths(app.app_dir)
        if not usable(layout):
            _remove(record_path, frame_path)
            return "removed"
        import ui_theme
        pool = albums.loading_pool(app.album_list())
        old = read_record(record_path)
        pick = next_pick(old, pool, repick)
        files = sources(pick, getattr(app, "asset_dir", app.app_dir), ui_theme)
        want = record_for(pick, files, getattr(app, "theme", None), ui_theme.C["bg"], layout)
        if is_current(old, want, stat_of(frame_path)):
            return "kept"
        # both go first: a draw or a write that fails leaves no picture, which is the start as before
        _remove(record_path, frame_path)
        stale = (record_path, frame_path)
        # shortcut: drawn and written on the main loop's turn, 0.33 s (THE RACE) to 0.53 s (an 8-frame sequence) on DUM, only when the next start's screen changes; move it to idle slices or a thread if a press in that moment is felt late
        pixels = _paint(app, pick)
        if pixels is None:
            raise RuntimeError("SDL could not make the drawing surface")
        # SDL's ARGB8888 is one native 32-bit word a pixel: its channels sit where the same bit
        # offsets put them in the buffer's word
        src = dict((c, byte_index(o)) for c, o in zip(CHANNELS, (16, 8, 0, 24)))
        durable_write.replace_file(frame_path, convert(pixels, src, layout["channels"]))
        want["frame"] = stat_of(frame_path)[1:]
        durable_write.replace_file(record_path, json.dumps(want, sort_keys=True).encode("utf-8"))
        return "written"
    except Exception as exc:
        if stale:
            _remove(*stale)       # a frame written before its record's write failed goes too
        sys.stderr.write("Row Stack: the early picture was not renewed: %r\n" % (exc,))
        return "failed"


def _paint(app, pick):
    """The first frame of `pick` at a start (a sequence's still when it names one that can be read), as
    SDL ARGB8888 bytes (top-down, no padding), drawn by
    the program's own loading-screen code into a software renderer over a memory surface: nothing
    reaches the panel, and the program's own renderer, textures and loading screen are not touched.
    None when SDL cannot make the surface."""
    import ctypes
    import sdl2
    import ui_theme

    class _Painter(ui_theme.ThemeMixin):
        """The loading-screen half of the App, alone: its own renderer and textures, the app's albums,
        and no page shown yet, so an icon drifts over black as it does at a start."""

    w, h = SIZE
    surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, w, h, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    if not surf:
        return None
    soft = sdl2.SDL_CreateSoftwareRenderer(surf)
    if not soft:
        sdl2.SDL_FreeSurface(surf)
        return None
    p = _Painter()
    p.app_dir, p.asset_dir = app.app_dir, getattr(app, "asset_dir", app.app_dir)
    p._album_list, p._page_shown = app.album_list(), False
    # the App's own renderer class around the software renderer (its __init__ makes a window's)
    p.renderer = object.__new__(type(app.renderer))
    p.renderer.sdlrenderer = soft
    try:
        p.load_assets()
        ui_theme.open_loading_screen(p, pick, still=True)     # a sequence's still, when it names one
        p.draw_loading()
        pitch = surf.contents.pitch
        raw = ctypes.string_at(surf.contents.pixels, pitch * h)
        return raw if pitch == w * 4 else b"".join(raw[y * pitch:y * pitch + w * 4] for y in range(h))
    finally:
        p.end_loading_screen()
        p.free_assets()
        sdl2.SDL_DestroyRenderer(soft)
        sdl2.SDL_FreeSurface(surf)


# ---- selftest (stdlib only; the drawing path is checked by app.py --selftest) -------------------

def _vinfo(r, g, b, a, bpp=32):
    """A fake fb_var_screeninfo: 640x480 and the four (offset, length) bitfields."""
    head = struct.pack("=8I", 640, 480, 640, 480, 0, 0, bpp, 0)
    bits = b"".join(struct.pack("=3I", off, ln, 0) for off, ln in (r, g, b, a))
    return head + bits + bytes(VSCREENINFO_SIZE - 80)


def _selftest_two_second_times(tmp, pick, art, layout):
    """The card keeps file times in 2-second steps (exFAT on DUM, kernel 4.4): a frame and a source
    written at an odd second read back one second earlier after a reboot and must still be kept; a time
    that moved by 2 s or more is a change."""
    frame = paths(tmp)[0]
    with open(frame, "wb") as fh:
        fh.write(bytes(frame_bytes(layout)))
    odd = 1798082311 * 10 ** 9 + 444434921                 # 03:18:31.44 UTC, an odd second
    even = 1798082310 * 10 ** 9                            # what the card gives back after a reboot
    os.utime(art, ns=(odd, odd))
    os.utime(frame, ns=(odd, odd))
    want = record_for(pick, [art], None, (0, 0, 0, 255), layout)
    on_card = json.loads(json.dumps(dict(want, frame=stat_of(frame)[1:])))
    os.utime(art, ns=(even, even))
    os.utime(frame, ns=(even, even))
    assert is_current(on_card, record_for(pick, [art], None, (0, 0, 0, 255), layout), stat_of(frame)), \
        "the frame and its source read back at the even second below: kept"
    for path, moved in ((frame, even + 2 * 10 ** 9), (art, even + 2 * 10 ** 9), (art, odd - 2 * 10 ** 9)):
        os.utime(path, ns=(moved, moved))
        assert not is_current(on_card, record_for(pick, [art], None, (0, 0, 0, 255), layout), stat_of(frame)), \
            ("a time 2 s or more away: stale", path, moved)
        os.utime(path, ns=(even, even))
    os.remove(frame)


def _selftest():
    # -- the buffer's layout from the device's bitfields
    xrgb = layout_from(640, 480, 32, 2560, _vinfo((16, 8), (8, 8), (0, 8), (0, 0)), "little")
    assert xrgb["channels"] == {"r": 2, "g": 1, "b": 0} and usable(xrgb), xrgb
    abgr = layout_from(640, 480, 32, 2560, _vinfo((0, 8), (8, 8), (16, 8), (24, 8)), "little")
    assert abgr["channels"] == {"r": 0, "g": 1, "b": 2, "a": 3}, abgr
    assert layout_from(640, 480, 32, 2560, _vinfo((16, 8), (8, 8), (0, 8), (0, 0)), "big")["channels"] == \
        {"r": 1, "g": 2, "b": 3}, "a big-endian word puts the low byte last"
    assert layout_from(640, 480, 16, 1280, _vinfo((11, 5), (5, 6), (0, 5), (0, 0), 16)) is None, "16-bit: no frame"
    assert layout_from(640, 480, 32, 2560, _vinfo((20, 10), (10, 10), (0, 10), (30, 2))) is None, "10-bit: no frame"
    assert layout_from(640, 480, 32, 2560, _vinfo((16, 8), (16, 8), (0, 8), (0, 0))) is None, "two channels on one byte"
    assert not usable(dict(xrgb, h=960)) and not usable(dict(xrgb, w=320, stride=1280)), "another size: no frame"
    assert not usable(dict(xrgb, stride=2600)) and not usable(None), "padded rows or no buffer: no frame"
    assert frame_bytes(xrgb) == 1228800

    # -- the byte layout of a known 2x1 picture: red then blue, from SDL's ARGB8888 on a little-endian word
    src = {"b": 0, "g": 1, "r": 2, "a": 3}
    picture = bytes([0, 0, 255, 255, 255, 0, 0, 255])
    assert convert(picture, src, xrgb["channels"]) == bytes([0, 0, 255, 0, 255, 0, 0, 0]), "XRGB: B G R x"
    assert convert(picture, src, abgr["channels"]) == bytes([255, 0, 0, 255, 0, 0, 255, 255]), "ABGR: R G B A"
    assert convert(picture, src, {"b": 0, "g": 1, "r": 2}, 4, 3) == bytes([0, 0, 255, 255, 0, 0]), "24-bit BGR"

    tmp = tempfile.mkdtemp(prefix="rowstack-bootframe-")
    try:
        # -- the record: stale and not stale
        art = os.path.join(tmp, "loading", "full.png")
        os.makedirs(os.path.dirname(art))
        with open(art, "wb") as fh:
            fh.write(b"x" * 10)
        full = {"path": art, "kind": "full"}
        race = dict(albums.RACE)
        frame, rec_path = paths(tmp)
        with open(frame, "wb") as fh:
            fh.write(bytes(frame_bytes(xrgb)))
        want = record_for(full, [art], "noscer", (1, 2, 3, 255), xrgb)
        assert want["skin"] is None and want["bg"] is None, "an album screen is drawn over black: no skin"
        assert record_for(race, [], "noscer", (1, 2, 3, 255), xrgb)["skin"] == "noscer", "THE RACE wears the skin"
        on_card = json.loads(json.dumps(dict(want, frame=stat_of(frame)[1:])))     # the JSON round trip
        assert is_current(on_card, want, stat_of(frame)), "nothing changed: kept"
        assert not is_current(None, want, stat_of(frame)), "no record: renew"
        os.utime(art, ns=(1, 1))
        assert not is_current(on_card, record_for(full, [art], "noscer", (1, 2, 3, 255), xrgb), stat_of(frame)), \
            "a source file's time changed: renew"
        assert not is_current(on_card, record_for(full, [art], "noscer", (1, 2, 3, 255), abgr), stat_of(frame)), \
            "the buffer's channel order changed: renew"
        rwant = record_for(race, [], "noscer", (1, 2, 3, 255), xrgb)
        rcard = dict(rwant, frame=stat_of(frame)[1:])
        assert is_current(rcard, rwant, stat_of(frame))
        assert not is_current(rcard, record_for(race, [], "jade", (9, 9, 9, 255), xrgb), stat_of(frame)), \
            "THE RACE under another skin: renew"
        os.utime(frame, ns=(2, 2))
        assert not is_current(rcard, rwant, stat_of(frame)), \
            "a frame of the right size the record did not see written (a crash between the renames): renew"
        with open(frame, "wb") as fh:
            fh.write(b"short")
        assert not is_current(rcard, rwant, stat_of(frame)), "a frame of another size or time: renew"
        os.remove(frame)
        assert not is_current(rcard, rwant, stat_of(frame)), "no frame file: renew"
        _selftest_two_second_times(tmp, full, art, xrgb)

        # -- the start's screen: the record's while in the pool, else the caller's random pick
        other = {"path": os.path.join(tmp, "loading", "coin.gif"), "kind": "icon", "id": "A/coin.gif"}
        with open(rec_path, "w") as fh:
            json.dump(rcard, fh)
        assert start_pick(tmp, [race]) is race, "record still in the pool: its screen"
        with open(rec_path, "w") as fh:
            json.dump(dict(rcard, screen={"path": other["path"], "kind": "icon"}), fh)
        assert start_pick(tmp, [full, dict(other)]) == other, "an entry with more keys (main's albums) still matches"
        assert start_pick(tmp, [full]) is None, "record no longer in the pool: pick as before"
        os.remove(rec_path)
        assert start_pick(tmp, [full]) is None, "no record: pick as before"
        with open(rec_path, "w") as fh:
            fh.write("{broken")
        assert start_pick(tmp, [full]) is None and start_pick(None, [full]) is None, "never raises"

        # -- the next start's screen
        rec = {"screen": {"path": art, "kind": "full"}}
        assert next_pick(rec, [full], True) is full, "a pool of one: that one"
        assert next_pick(rec, [other, full], False) is full, "a settings save keeps the recorded one while in the pool"
        assert next_pick(rec, [other], False) is other, "and picks again when it is no longer there"
        assert {id(next_pick(rec, [other, full], True)) for _ in range(64)} == {id(other), id(full)}, \
            "after a start, a random one of the pool"

        # -- sources: the drawing code first, then the picture's own files (THE RACE's: app.py's
        # _selftest_race_sources, with the real ui_theme)
        theme = type("theme", (), {"__file__": os.path.join(tmp, "ui_theme.py")})
        assert sources(full, tmp, theme) == [theme.__file__, os.path.abspath(__file__), art]
    finally:
        shutil.rmtree(tmp)
    print("boot_frame selftest OK")
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 boot_frame.py --selftest")
