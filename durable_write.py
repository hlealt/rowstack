"""The ONE function that replaces a file with new content: `replace_file(path, data)`.

Every file Row Stack writes and reads back (the game list, es_settings.cfg, a collection file, the
pending ops, the index, marks, prefs, a report, the boot picture) goes through it. Nothing else in
this program may open a file for writing, rename over one, or `os.replace` one.

The order, which is the whole point:
  1. a temp file in the target's own folder, written whole;
  2. the temp file is flushed and `os.fsync`ed - its bytes are on the card BEFORE the old file goes;
  3. `os.replace` puts it over the target;
  4. the folder is opened and `os.fsync`ed - the new name is on the card too.

Without 2 a power cut right after 3 can bring the file back empty (the name moved, the bytes had not
reached the card); without 4 it can bring the old file back. A crash of the program alone never
needed either - the replace is whole-or-nothing for that.

Failure: the folder sync (step 4) is asked for "where the system allows" - FAT, exFAT and the
console's FUSE layer may refuse it - so an `OSError` there is not an error of the write: the file
was replaced. Any other failure removes the temp file, leaves the old file as it was and is raised.
"""
import os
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
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    _sync_folder(folder)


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
    import stat

    tmp = tempfile.mkdtemp(prefix="rowstack-durable-selftest-")
    real_fsync, real_replace = os.fsync, os.replace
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

        # -- a refused file sync or replace: the old content stays, no temp file, the error arrives
        for label, name, exc in (("file sync", "fsync", OSError(5, "disk error")),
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
                os.fsync, os.replace = real_fsync, real_replace
            with open(target, "rb") as f:
                assert f.read() == b"three", "a failed %s leaves the old content" % label
            assert leftovers() == [], (label, leftovers())
    finally:
        os.fsync, os.replace = real_fsync, real_replace
        shutil.rmtree(tmp, ignore_errors=True)
    print("durable_write selftest OK")
    return True


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 durable_write.py --selftest")
