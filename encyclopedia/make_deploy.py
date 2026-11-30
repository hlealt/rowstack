"""Build the Encyclopedia deploy tarball. PC-only.

    python -X utf8 make_deploy.py [OUT_DIR]      writes encyclopedia.tar.gz + .manifest (default: temp)
    python -X utf8 make_deploy.py --selftest

Unpack OVER the tools folder on the card (`tar -xzf encyclopedia.tar.gz -C /mnt/sd1_internal/`, the
same place Row Stack's tarball goes). NEVER `rm -rf tools/Encyclopedia` first: `data/prefs.json`
there is the owner's reading positions and history, and the tar does not carry it.

=============================== THE RULES THIS FILE ENCODES ===============================

1. VALIDATE FIRST. `validate.validate` runs over the pages with theme.py's REAL column (Theme.text_w
   at SIZE_BODY, from `validate.load_measurer` - the one place both this builder and validate.py's
   command line get it). Any error -> nothing is written and the build exits 1.
2. `run.sh` ships as `tools/Encyclopedia.sh` - the tools ROOT, never inside the program folder.
3. A WHITELIST, never a sweep: the program's .py files (minus the PC-only builder and validator),
   `data/pages/*.json`, and every media file whose name does not start with `_` (the fetcher's
   `_misses.json` / `_pending-media.json`). Never `__pycache__`, `prefs.json`, logs or scratch.
4. Text files are LF-normalised (a CRLF .sh is "bad interpreter" on the console).
5. NEVER PACK A GIT LFS POINTER. Without git's heavy-file storage a media file is a small text pointer
   (first line `version https://git-lfs.github.com/spec/`): `check` reports each one and the build is refused.
"""
import hashlib
import io
import os
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PC_ONLY = ("make_deploy.py", "validate.py", "_probe_review3.py")
PROGRAM = "tools/Encyclopedia/"
LAUNCHER = "tools/Encyclopedia.sh"
LFS_POINTER = b"version https://git-lfs.github.com/spec/"


def check(data_dir):
    """validate.py's errors for data_dir, measured with theme.py's own column, its notes printed; and one error for
    each media file `entries` would pack that is a Git LFS pointer (rule 5)."""
    import validate
    th, measurer = validate.load_measurer()
    notes = [] if th else [measurer]
    try:
        errors = validate.validate(data_dir, *(measurer if th else (None, None, None)), notes=notes)
    finally:
        for n in notes:
            print("NOTE " + n)
        if th:
            th.close()
    return errors + ["%s is a Git LFS pointer, not the file" % arc for arc, blob in entries(os.path.dirname(data_dir))
                     if "/data/media/" in arc and blob.startswith(LFS_POINTER)]


def entries(here):
    """[(arcname, bytes)] - the whitelist, rule 3."""
    out = []
    for name in sorted(os.listdir(here)):
        full = os.path.join(here, name)
        if name.endswith(".py") and name not in PC_ONLY and os.path.isfile(full):
            out.append((PROGRAM + name, full))
    out.append((LAUNCHER, os.path.join(here, "run.sh")))
    data = os.path.join(here, "data")
    for name in sorted(os.listdir(data)):
        if name.endswith(".json") and name != "prefs.json" and not name.startswith(("_", ".")):
            out.append((PROGRAM + "data/" + name, os.path.join(data, name)))
    for name in sorted(os.listdir(os.path.join(data, "pages"))):
        if name.endswith(".json"):
            out.append((PROGRAM + "data/pages/" + name, os.path.join(data, "pages", name)))
    media = os.path.join(data, "media")
    for root, dirs, files in os.walk(media):
        dirs[:] = sorted(d for d in dirs if not d.startswith(("_", ".", "__pycache__")))
        for name in sorted(files):
            if not name.startswith(("_", ".")):
                rel = os.path.relpath(os.path.join(root, name), data).replace(os.sep, "/")
                out.append((PROGRAM + "data/" + rel, os.path.join(root, name)))
    result = []
    for arc, path in out:
        with open(path, "rb") as f:
            blob = f.read()
        if arc.endswith((".py", ".sh", ".json")):
            blob = blob.replace(b"\r\n", b"\n")
        result.append((arc, blob))
    return result


def build(out_dir, here=HERE):
    """The tarball's path, or None when validation failed (nothing written)."""
    errors = check(os.path.join(here, "data"))
    if errors:
        for e in errors:
            print("ERROR " + e)
        print("BUILD REFUSED - %d validation error(s); nothing written" % len(errors))
        return None
    files = entries(here)
    arcs = [a for a, _ in files]
    assert arcs.count(LAUNCHER) == 1 and not any(a.endswith(".sh") and a != LAUNCHER for a in arcs), arcs
    assert not any("__pycache__" in a or a.endswith(("prefs.json", ".pyc", ".log", ".tmp")) for a in arcs), arcs
    out = os.path.join(out_dir, "encyclopedia.tar.gz")
    with tarfile.open(out, "w:gz") as tf:
        for arc, blob in files:
            ti = tarfile.TarInfo(arc)
            ti.size, ti.mtime = len(blob), 0
            ti.mode = 0o755 if arc.endswith(".sh") else 0o644
            tf.addfile(ti, io.BytesIO(blob))
    with io.open(out + ".manifest", "w", encoding="utf-8", newline="\n") as f:
        f.write("".join("%s  %s\n" % (hashlib.sha256(b).hexdigest(), a) for a, b in sorted(files)))
    print("validated: 0 errors")
    print("files: %d (py %d, pages %d, media %d)" % (len(files), sum(a.endswith(".py") for a in arcs),
          sum("/data/pages/" in a for a in arcs), sum("/data/media/" in a for a in arcs)))
    print("launcher -> %s (tools ROOT)" % LAUNCHER)
    print("tarball: %s %d bytes" % (out, os.path.getsize(out)))
    return out


def _selftest():
    import json
    import shutil
    import theme
    tmp = tempfile.mkdtemp(prefix="encyc-deploy-")
    try:
        prog = os.path.join(tmp, "encyclopedia")
        os.makedirs(os.path.join(prog, "data", "pages"))
        os.makedirs(os.path.join(prog, "data", "media", "a1"))
        os.makedirs(os.path.join(prog, "__pycache__"))
        os.makedirs(os.path.join(prog, "scratch"))
        for name in ("app.py", "theme.py", "validate.py", "make_deploy.py"):
            with open(os.path.join(prog, name), "wb") as f:
                f.write(b"x = 1\r\n")
        for junk in ("__pycache__/app.cpython-312.pyc", "scratch/notes.json", "data/prefs.json",
                     "data/media/a1/_misses.json", "data/media/a1/_pending-media.json", "app.log"):
            open(os.path.join(prog, *junk.split("/")), "wb").close()
        with open(os.path.join(prog, "run.sh"), "wb") as f:
            f.write(b"#!/bin/bash\r\necho hi\r\n")
        open(os.path.join(prog, "data", "media", "a1", "pic.jpg"), "wb").write(b"\xff\xd8jpeg")
        page = {"id": "a1", "type": "article", "title": "A1", "summary": "s", "timeline": {"start": 1990},
                "chapters": [{"id": "c", "title": "C", "body": theme._REFERENCE * 2}],
                "gallery": [{"file": "media/a1/pic.jpg", "caption": "c", "credit": "c", "source": "s"}]}
        with open(os.path.join(prog, "data", "pages", "a1.json"), "w", encoding="utf-8") as f:
            json.dump(page, f)
        with open(os.path.join(prog, "data", "compare.json"), "w", encoding="utf-8") as f:
            json.dump({"rows": []}, f)
        out_dir = os.path.join(tmp, "out")
        os.makedirs(out_dir)

        out = build(out_dir, prog)
        assert out and os.path.isfile(out + ".manifest")
        with tarfile.open(out) as tf:
            names = sorted(tf.getnames())
            sh = tf.extractfile(LAUNCHER).read()
            py = tf.extractfile(PROGRAM + "app.py").read()
            mode = tf.getmember(LAUNCHER).mode
        assert names == sorted([LAUNCHER, PROGRAM + "app.py", PROGRAM + "theme.py",
                                PROGRAM + "data/compare.json",
                                PROGRAM + "data/pages/a1.json", PROGRAM + "data/media/a1/pic.jpg"]), names
        assert b"\r" not in sh and b"\r" not in py and mode == 0o755

        # a media file that is a Git LFS pointer (a machine without the heavy-file storage): refused, nothing written
        os.remove(out)
        os.remove(out + ".manifest")
        pic = os.path.join(prog, "data", "media", "a1", "pic.jpg")
        with open(pic, "wb") as f:
            f.write(b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"0" * 64 + b"\nsize 6\n")
        assert build(out_dir, prog) is None and not os.path.exists(out) and not os.path.exists(out + ".manifest")
        with open(pic, "wb") as f:
            f.write(b"\xff\xd8jpeg")

        # a broken page: the build refuses and writes nothing
        page["chapters"][0]["body"] += " See [[no-such-page]]."
        with open(os.path.join(prog, "data", "pages", "a1.json"), "w", encoding="utf-8") as f:
            json.dump(page, f)
        assert build(out_dir, prog) is None and not os.path.exists(out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("make_deploy selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        sys.exit(0 if build(sys.argv[1] if len(sys.argv) > 1 else tempfile.gettempdir()) else 1)
