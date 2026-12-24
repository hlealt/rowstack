"""The ONE function that replaces a file with new content: `replace_file(path, data)`.

Through it go the files Row Stack's own code writes and later reads back: the game list,
es_settings.cfg, a collection file, the pending ops, the index and its slices, marks, prefs, the
clone-map cache, the health reports, the `--out` file of library.py, the boot picture, the early
picture's frame and its record (boot_frame.py: `boot-frame.raw`, 1.2 MB, and `boot-frame.json`).

Not through it, each for its own reason:
  - the engine's writes (`core/rowfix.py` and `core/deletefs.py`, called by health_fix.py and
    delete_round.py): they keep a numbered copy of the game list until the write is verified, which
    is the other model; that copy, not this function, is what makes them safe;
  - the system registers settings.py writes (the backlight, the CPU/GPU/memory governors, the zram and
    frequency-cap shell lines): a sysfs register is a number the kernel takes on write, not a file
    that can be replaced or synced;
  - the `sed -i` of the `ecwolf_stick` row (settings.py): a shell string run by the settings
    machinery; GNU sed renames its own temp file over the target without a sync;
  - the build artifacts of make_deploy.py (PC only, never shipped) and the shell and device scripts
    (RowStack.sh, device-scripts/), which are not this program's Python.

The order, which is the whole point:
  1. a temp file in the target's own folder, written whole;
  2. the temp file is flushed and `os.fsync`ed - its bytes are on the card BEFORE the old file goes;
  3. `os.replace` puts it over the target; when the target exists, the temp file first takes its
     permission bits, so replacing the content does not change who may read the file (a new file
     keeps the temp file's own mode, 0600). A file system that keeps no permission bits (FAT, exFAT
     under mergerfs) may refuse the `chmod`: the write stands, because the mount gives the new file
     the mode it gave the old one;
  4. the folder is opened and `os.fsync`ed - the new name is on the card too.

Without 2 a power cut right after 3 can bring the file back empty (the name moved, the bytes had not
reached the card); without 4 it can bring the old file back. A crash of the program alone never
needed either - the replace is whole-or-nothing for that.

Failure: the folder sync (step 4) and the mode copy (step 3) are asked for "where the system
allows" - FAT, exFAT and the console's FUSE layer may refuse them - so an `OSError` from either is not
an error of the write: the file was replaced. Any other failure (a target whose mode cannot be read
included) removes the temp file, leaves the old file as it was and is raised.
"""
import os
import stat
import tempfile


def replace_file(path, data):
    """`path` becomes exactly the bytes `data`, durably (see the module docstring). A text caller
    encodes first: that keeps the encoding (and its error handling) with the caller that knows it."""
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-rowstack-")
    try:
        with os.fdopen(fd, "wb") as f:
            # ONE write: many small writes each cross the console's mergerfs (FUSE) layer
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        _copy_mode(path, tmp)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    _sync_folder(folder)


def _copy_mode(path, tmp):
    """Step 3, first half: the temp file takes the permission bits of the file it will replace.
    A new file (no target) keeps mkstemp's mode. A target whose mode cannot be read fails the write.
    A file system that keeps no permission bits (FAT, exFAT under mergerfs) may refuse the chmod; the
    mount then gives the new file the same mode as the old one, so the refusal is not an error."""
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        return
    try:
        os.chmod(tmp, mode)
    except OSError:
        pass


def _sync_folder(folder):
    """Step 4. Where the system refuses to open or sync a folder the write stays as it is."""
    try:
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def _selftest():
    import shutil

    tmp = tempfile.mkdtemp(prefix="rowstack-durable-selftest-")
    real_fsync, real_replace, real_chmod, real_stat = os.fsync, os.replace, os.chmod, os.stat
    try:
        target = os.path.join(tmp, "f.txt")

        def leftovers():
            return sorted(n for n in os.listdir(tmp) if n != "f.txt")

        def refuse(exc):
            def _refuse(*_a, **_k):
                raise exc
            return _refuse

        # -- a new file and an existing one: exactly the bytes, nothing left beside it
        replace_file(target, b"one")
        with open(target, "rb") as f:
            assert f.read() == b"one", "a missing file is created"
        replace_file(target, b"two\n\xff")
        with open(target, "rb") as f:
            assert f.read() == b"two\n\xff", "an existing file is replaced, bytes untouched"
        assert leftovers() == [], leftovers()

        # -- a replaced file keeps its permission bits (who may read it does not change)
        for mode in (0o644, 0o600):
            os.chmod(target, mode)
            kept = stat.S_IMODE(os.stat(target).st_mode)
            replace_file(target, b"mode %o" % mode)
            assert stat.S_IMODE(os.stat(target).st_mode) == kept, \
                "a replaced file keeps its mode %o" % mode

        # -- a folder that refuses its sync (FAT, exFAT, FUSE): the write still stands, no error
        def sync_refusing_folders(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(22, "the folder cannot be synced")
            return real_fsync(fd)

        os.fsync = sync_refusing_folders
        try:
            replace_file(target, b"three")
        finally:
            os.fsync = real_fsync
        with open(target, "rb") as f:
            assert f.read() == b"three", "a refused folder sync does not fail the write"
        assert leftovers() == [], leftovers()

        # -- a refused file sync, mode read or replace: the old content stays, no temp file, the
        #    error arrives
        for label, name, exc in (("file sync", "fsync", OSError(5, "disk error")),
                                 ("mode read", "stat", PermissionError(13, "no")),
                                 ("replace", "replace", PermissionError(13, "no"))):
            setattr(os, name, refuse(exc))
            try:
                try:
                    replace_file(target, b"never")
                except OSError as raised:
                    assert raised is exc, (label, raised)
                else:
                    raise AssertionError("a failed %s must reach the caller" % label)
            finally:
                os.fsync, os.replace, os.chmod, os.stat = real_fsync, real_replace, real_chmod, real_stat
            with open(target, "rb") as f:
                assert f.read() == b"three", "a failed %s leaves the old content" % label
            assert leftovers() == [], (label, leftovers())

        # -- a mode copy the file system refuses (FAT and exFAT under mergerfs keep no permission
        #    bits, and the kernel may refuse the chmod): the write stands, as for the folder sync
        os.chmod = refuse(PermissionError(1, "not permitted"))
        try:
            replace_file(target, b"four")
        finally:
            os.chmod = real_chmod
        with open(target, "rb") as f:
            assert f.read() == b"four", "a refused mode copy does not fail the write"
        assert leftovers() == [], leftovers()
    finally:
        os.fsync, os.replace, os.chmod, os.stat = real_fsync, real_replace, real_chmod, real_stat
        shutil.rmtree(tmp, ignore_errors=True)
    print("durable_write selftest OK")
    return True


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 durable_write.py --selftest")
