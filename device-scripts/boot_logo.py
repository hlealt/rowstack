#!/usr/bin/env python3
"""Show the console's loading screen at power-on instead of the ArkOS mascot: rebuild /boot/logo.bmp
(the picture u-boot shows before the kernel) from Row Stack's early-picture frame (owner approval
2026-12-24, form AC-2375, change 3; design: the boot-speed Issue's `build/design.md`).

The new file is the current logo's 54-byte header, kept byte for byte, then the frame's pixels as
24-bit rows in the order that header says (bottom-up for a positive height). The frame is
`<data>/boot-frame.raw`, written by the program (`boot_frame.py`, imported from the program folder:
its file names, its layout read from the device and its channel conversion; nothing is re-implemented
here). Same size as the stock file (921,654 bytes), so u-boot reads the same shape.

Refuses, changing nothing, when: the frame or its record is missing; the screen buffer cannot be read
or is not the layout the record names; the frame's size is not the buffer's; the buffer is not
640x480; the current logo's header is not the 54 bytes this was written for (ArkOS's 640x480 24-bit
BMP); /boot lacks room for the backup and the new file.

Dry run by default: prints what it would do and the md5 of the current logo, the backup (if any) and
the file it would write. --apply keeps the original as logo.bmp.arkos-original at the first apply only
(never overwritten), writes the new file beside the old one and renames it over, syncs, reads it back
and prints its size and md5. --undo restores the backup the same way and keeps the backup file.
--selftest runs its tests in a temporary folder.

Run as root on the console: sudo python3 boot_logo.py [--apply | --undo]
⚠ An ArkOS update restores the stock logo, and the logo does not follow a later change of loading
screen: run this again after either (and after Row Stack has renewed its frame, once the menu showed).
"""
import argparse
import contextlib
import hashlib
import os
import shutil
import sys
import tempfile

PROGRAM = "/roms/tools/RowStack"
DATA = PROGRAM + "/data"
BOOT = "/boot"
LOGO = "logo.bmp"
BACKUP = LOGO + ".arkos-original"
TMP = LOGO + ".tmp-bootlogo"
# The stock header read on DUM, 24 Dec 2026: 921,654 bytes, 640x480, 1 plane, 24 bits, no compression,
# 921,600 bytes of pixels, 3780 pixels a metre.
HEADER = bytes.fromhex(
    "424d36100e0000000000360000002800000080020000e00100000100180000000000"
    "00100e00c40e0000c40e00000000000000000000")
BMP_BGR = {"b": 0, "g": 1, "r": 2}     # a 24-bit BMP pixel: blue, green, red


class Refused(Exception):
    """A reason this script changes nothing."""


def md5(data):
    return hashlib.md5(data).hexdigest()


def read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def bmp_pixels(frame, channels, header):
    """The frame (4-byte pixels, rows top-down, channel c at byte channels[c]) as the 24-bit rows a BMP
    with `header` holds: bottom-up when its height is positive, each row padded to 4 bytes."""
    w = int.from_bytes(header[18:22], "little", signed=True)
    h = int.from_bytes(header[22:26], "little", signed=True)
    rgb = boot_frame.convert(frame, channels, BMP_BGR, 4, 3)
    row, pad = w * 3, b"\0" * ((4 - w * 3 % 4) % 4)
    order = range(abs(h) - 1, -1, -1) if h > 0 else range(abs(h))
    return b"".join(rgb[y * row:(y + 1) * row] + pad for y in order)


def plan(boot_dir, data_dir, layout, free=None):
    """The new logo's bytes, or raises Refused. `layout` is the screen buffer's (boot_frame.read_layout);
    `free` the bytes free on /boot (statvfs when None)."""
    frame_path, record_path = boot_frame.paths(data_dir)
    frame, record = read(frame_path), boot_frame.read_record(record_path)
    if frame is None or record is None:
        raise Refused("no frame or no record in %s: let Row Stack show its menu once" % data_dir)
    if not layout:
        raise Refused("the screen buffer's layout cannot be read (not 32 bits with 8-bit channels?)")
    if record.get("fb") != layout:
        raise Refused("the frame was made for another buffer layout: %r, the buffer is %r" % (record.get("fb"), layout))
    if len(frame) != boot_frame.frame_bytes(layout):
        raise Refused("the frame is %d bytes, the buffer %d" % (len(frame), boot_frame.frame_bytes(layout)))
    if not boot_frame.usable(layout):
        raise Refused("the frame is %dx%d with %d-byte rows, not %dx%d without padding"
                      % (layout["w"], layout["h"], layout["stride"], boot_frame.SIZE[0], boot_frame.SIZE[1]))
    logo = read(os.path.join(boot_dir, LOGO))
    if logo is None or logo[:54] != HEADER:
        raise Refused("%s's header is not the 54 bytes this was written for: %s"
                      % (LOGO, logo[:54].hex() if logo else "no file"))
    new = logo[:54] + bmp_pixels(frame, layout["channels"], logo[:54])
    if free is None:
        st = os.statvfs(boot_dir)
        free = st.f_bavail * st.f_frsize
    block = os.statvfs(boot_dir).f_frsize
    need = -(-len(new) // block) * block
    if not os.path.exists(os.path.join(boot_dir, BACKUP)):
        need += -(-len(logo) // block) * block
    if free < need:
        raise Refused("/boot has %d bytes free, the backup and the new file need %d" % (free, need))
    return new


@contextlib.contextmanager
def discard_on_error(tmp):
    """Around a write to `tmp` that ends in its rename: when anything fails before the rename, `tmp` is
    removed before the error goes on, so /boot keeps no half-written file."""
    try:
        yield
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def replace(boot_dir, data):
    """`data` written beside the logo, renamed over it, synced, then read back: (size, md5) read."""
    tmp, dst = os.path.join(boot_dir, TMP), os.path.join(boot_dir, LOGO)
    with discard_on_error(tmp):
        with open(tmp, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, dst)
    os.sync()
    back = read(dst)
    if back != data:
        raise SystemExit("ERROR: %s reads back %s bytes, md5 %s - not what was written (%d, %s)"
                         % (dst, len(back or b""), md5(back or b""), len(data), md5(data)))
    return len(back), md5(back)


def keep_backup(boot_dir):
    """The original kept as logo.bmp.arkos-original at the first apply (by rename of a full copy);
    never overwritten. -> True when it was written now."""
    backup = os.path.join(boot_dir, BACKUP)
    if os.path.exists(backup):
        return False
    tmp = backup + ".tmp"
    with discard_on_error(tmp):
        shutil.copyfile(os.path.join(boot_dir, LOGO), tmp)
        with open(tmp, "rb+") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp, backup)
    os.sync()
    return True


def report(label, path):
    data = read(path)
    print("  %-9s %s  %s" % (label, path, ("%d bytes, md5 %s" % (len(data), md5(data))) if data is not None else "absent"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    act = ap.add_mutually_exclusive_group()
    act.add_argument("--apply", action="store_true", help="back up (first time only), then write")
    act.add_argument("--undo", action="store_true", help="put the backup back; the backup stays")
    act.add_argument("--selftest", action="store_true")
    ap.add_argument("--program", default=PROGRAM, help="Row Stack's program folder (boot_frame.py)")
    ap.add_argument("--data", default=DATA, help="Row Stack's data folder (the frame and its record)")
    ap.add_argument("--boot", default=BOOT, help="the boot partition")
    args = ap.parse_args(argv)
    load_boot_frame(args.program)
    if args.selftest:
        return 0 if _selftest() else 1
    logo, backup = os.path.join(args.boot, LOGO), os.path.join(args.boot, BACKUP)
    print("now:")
    report("logo", logo)
    report("backup", backup)

    if args.undo:
        data = read(backup)
        if data is None:
            print("REFUSED: no backup %s - nothing to put back. Nothing changed." % backup)
            return 1
        print("would put back: %s (%d bytes, md5 %s)" % (backup, len(data), md5(data)))
        size, digest = replace(args.boot, data)
        print("written %s: read back %d bytes, md5 %s; the backup stays" % (logo, size, digest))
        return 0

    try:
        new = plan(args.boot, args.data, boot_frame.read_layout())
    except Refused as why:
        print("REFUSED: %s. Nothing changed." % why)
        return 1
    print("would write: %s (%d bytes, md5 %s) from %s" % (logo, len(new), md5(new), boot_frame.paths(args.data)[0]))
    if not os.path.exists(backup):
        print("would keep the original as %s first" % backup)
    if not args.apply:
        print("DRY RUN - nothing written. Re-run with --apply.")
        return 0
    if keep_backup(args.boot):
        report("backup", backup)
    size, digest = replace(args.boot, new)
    print("written %s: read back %d bytes, md5 %s" % (logo, size, digest))
    return 0


boot_frame = None


def load_boot_frame(program):
    """The program's own boot_frame module, from its folder (the console's /roms/tools/RowStack, or
    this repository's root when run from here)."""
    global boot_frame
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for folder in (program, here):
        if os.path.isfile(os.path.join(folder, "boot_frame.py")):
            sys.path.insert(0, folder)
            import boot_frame as module
            boot_frame = module
            return
    raise SystemExit("REFUSED: no boot_frame.py in %s - is Row Stack installed?" % program)


def _selftest():
    tmp = tempfile.mkdtemp(prefix="rowstack-bootlogo-")
    try:
        boot, data = os.path.join(tmp, "boot"), os.path.join(tmp, "data")
        os.makedirs(boot)
        os.makedirs(data)
        w, h = boot_frame.SIZE
        xrgb = {"w": w, "h": h, "bpp": 32, "stride": w * 4, "channels": {"r": 2, "g": 1, "b": 0}}
        stock = HEADER + bytes(range(256)) * (w * h * 3 // 256)
        frame = bytearray(w * h * 4)
        corners = {(0, 0): (255, 0, 0), (w - 1, 0): (0, 255, 0), (0, h - 1): (0, 0, 255), (w - 1, h - 1): (1, 2, 3)}
        for (x, y), (r, g, b) in corners.items():
            frame[(y * w + x) * 4:(y * w + x) * 4 + 4] = bytes([b, g, r, 0])
        frame_path, record_path = boot_frame.paths(data)

        def setup(logo=stock, with_frame=True, with_record=True, fb=xrgb, frame_len=None):
            for p in (frame_path, record_path, os.path.join(boot, LOGO)):
                if os.path.exists(p):
                    os.remove(p)
            if logo is not None:
                with open(os.path.join(boot, LOGO), "wb") as fh:
                    fh.write(logo)
            if with_frame:
                with open(frame_path, "wb") as fh:
                    fh.write(bytes(frame[:frame_len]) if frame_len else bytes(frame))
            if with_record:
                with open(record_path, "w") as fh:
                    fh.write('{"fb": %s}' % __import__("json").dumps(fb))

        def refused(expect, layout=xrgb, free=10 ** 9):
            try:
                plan(boot, data, layout, free)
            except Refused as why:
                assert expect in str(why), (expect, str(why))
                return True
            raise AssertionError("not refused: " + expect)

        # -- the conversion: header kept, rows bottom-up, each corner at its BMP offset
        setup()
        new = plan(boot, data, xrgb, 10 ** 9)
        assert len(new) == len(stock) == 921654 and new[:54] == HEADER, len(new)
        row = w * 3
        for (x, y), (r, g, b) in corners.items():
            i = 54 + (h - 1 - y) * row + x * 3
            assert new[i:i + 3] == bytes([b, g, r]), ((x, y), new[i:i + 3])
        assert new[54:57] == bytes([255, 0, 0]), "the BMP's first pixel is the frame's bottom-left (blue)"
        top_down = HEADER[:22] + (-h).to_bytes(4, "little", signed=True) + HEADER[26:]
        assert bmp_pixels(bytes(frame), xrgb["channels"], top_down)[:3] == bytes([0, 0, 255]), \
            "a negative height keeps the rows top-down (red first)"

        # -- every refusal
        setup(with_frame=False)
        refused("no frame or no record")
        setup(with_record=False)
        refused("no frame or no record")
        setup()
        refused("cannot be read", layout=None)
        setup(fb=dict(xrgb, channels={"r": 0, "g": 1, "b": 2}))
        refused("another buffer layout")
        setup(frame_len=1000)
        refused("the frame is 1000 bytes")
        half = dict(xrgb, w=320, h=240, stride=1280)
        setup(fb=half, frame_len=320 * 240 * 4)
        refused("not 640x480", layout=half)
        padded = dict(xrgb, stride=2600)
        setup(fb=padded, frame_len=640 * 480 * 4)
        refused("not 640x480", layout=padded)
        setup(logo=b"BM" + bytes(52) + bytes(100))
        refused("header is not the 54 bytes")
        setup(logo=None)
        refused("no file")
        setup()
        refused("bytes free", free=1000000)
        assert plan(boot, data, xrgb, 2000000), "room for both: planned"
        with open(os.path.join(boot, BACKUP), "wb") as fh:
            fh.write(stock)
        assert plan(boot, data, xrgb, 1000000), "the backup is already there: room for the new file only"
        os.remove(os.path.join(boot, BACKUP))

        # -- apply, apply again, undo: through main(), as the console runs it
        layout_of = boot_frame.read_layout
        boot_frame.read_layout = lambda: xrgb
        try:
            args = ["--program", os.path.dirname(boot_frame.__file__), "--data", data, "--boot", boot]
            setup()
            assert main(args) == 0 and read(os.path.join(boot, LOGO)) == stock, "a dry run writes nothing"
            assert not os.path.exists(os.path.join(boot, BACKUP))
            assert main(args + ["--apply"]) == 0
            assert read(os.path.join(boot, LOGO)) == new and read(os.path.join(boot, BACKUP)) == stock
            assert not os.path.exists(os.path.join(boot, TMP)), "the temporary file was renamed over"
            assert main(args + ["--apply"]) == 0 and read(os.path.join(boot, BACKUP)) == stock, \
                "a second apply never overwrites the backup"
            assert main(args + ["--undo"]) == 0
            assert read(os.path.join(boot, LOGO)) == stock and read(os.path.join(boot, BACKUP)) == stock, \
                "undo puts the original back and keeps the backup"
            os.remove(os.path.join(boot, BACKUP))
            assert main(args + ["--undo"]) == 1, "no backup: undo refuses"
            setup(logo=b"BM" + bytes(60))
            assert main(args + ["--apply"]) == 1 and read(os.path.join(boot, LOGO)) == b"BM" + bytes(60), \
                "a refusal changes nothing"
            assert not os.path.exists(os.path.join(boot, BACKUP))

            # -- a write that fails removes its temporary file before the error leaves: the backup's
            # copy (first apply), then the new logo (the backup already there)
            real_fsync = os.fsync

            def full(fd):
                raise OSError(28, "No space left on device")
            for with_backup in (False, True):
                setup()
                if with_backup:
                    shutil.copyfile(os.path.join(boot, LOGO), os.path.join(boot, BACKUP))
                os.fsync = full
                try:
                    main(args + ["--apply"])
                    raise AssertionError("the failed write was reported as done")
                except OSError:
                    pass
                finally:
                    os.fsync = real_fsync
                assert sorted(os.listdir(boot)) == sorted([LOGO] + [BACKUP] * with_backup), os.listdir(boot)
                assert read(os.path.join(boot, LOGO)) == stock, "the logo is as it was"
                if with_backup:
                    os.remove(os.path.join(boot, BACKUP))
        finally:
            boot_frame.read_layout = layout_of

        # -- the screen size is the program's (boot_frame.SIZE), not a literal of this script
        size_of = boot_frame.SIZE
        boot_frame.SIZE = (320, 240)
        try:
            setup()
            refused("not 320x240")
        finally:
            boot_frame.SIZE = size_of
    finally:
        shutil.rmtree(tmp)
    print("boot_logo selftest OK")
    return True


if __name__ == "__main__":
    sys.exit(main())
