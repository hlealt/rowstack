"""Build the Row Stack deploy tarball: LF-normalised text, the exact card tree, nothing PC-only.

PC-only. Run it from anywhere; it locates the program folder from its own path.

    python -X utf8 make_deploy.py [OUT_DIR]

Writes `rowstack.tar.gz` + `rowstack.tar.gz.manifest` (sha256 per file) into OUT_DIR, default the
system temp folder. Unpack it on the device with `tar -xzf ... -C /mnt/sd1_internal/` per
`SPEC.md` § Deploying.

=============================== THE TWO RULES THIS FILE ENCODES ===============================

1. ⚠⚠ `RowStack.sh` goes to `tools/RowStack.sh` — the tools ROOT, NOT inside `tools/RowStack/`.
   That is the file both entry points actually run: the home-carousel ROM `menu/Row Stack.rowstack`
   does `exec /roms/tools/RowStack.sh`, and the Tools-menu gamelist entry is `./Tools/RowStack.sh`.
   A copy placed inside the program folder runs NOTHING. On 2026-09-15 a hand-rolled per-file deploy
   put the launcher there, the live one kept pointing at a deleted folder, and Row Stack would not
   start for hours (`areas/gaming/vintage/r36h/memory/20260915-i-the-launcher-that-runs-is-not-the-one-in-the-program-folder.md`).
   The rule predates that: `archives/gaming-records/rowstack-build/system-view-redesign/out/deploy-runbook.md` line 39 already said
   "tools/ ROOT ... never in a category folder".

2. ⚠⚠ The tar does NOT carry `menu/`, `skins/` or `data/`, and that is deliberate — they hold things
   the vault does not own (the carousel entry, the installed skins, and the owner's live index,
   marks and prefs). **Extract OVER the folder; NEVER `rm -rf` it first** or all three are destroyed.

=============================================================================================
"""
import hashlib
import io
import os
import sys
import tarfile
import tempfile

import engine_path

HERE = os.path.dirname(os.path.abspath(__file__))
# game-library's shared engine files, deployed beside the program as tools/RowStack/core/
CORE = os.path.join(engine_path.engine_home(), "core")

TEXT = (".py", ".sh", ".json")
# PC-only: this builder itself, and anything that only makes sense on a desktop.
SKIP_PY = ("make_deploy.py",)
# The engine files Row Stack imports directly. Every `core` module THEY import at TOP LEVEL (the
# imports that run when the file loads) is added by `core_closure()`. Imports inside a function are
# NOT followed: they are each file's own business, and some are guarded on purpose - companions.py
# imports `roots` inside a try and falls back to {} because "Row Stack deploys this ownership helper
# beside deletefs, without the PC registry"; shipping roots.py made that import succeed and crash on
# the console (its VAULT_ROOT needs the vault path).: on 2026-11-28 a fresh install failed
# its device selftest because `deletefs.py` had gained `from core import companions` and this list,
# hand-kept, did not carry it - the build "passed" and shipped a broken delete engine.
CORE_ROOTS = ("__init__.py", "gamelist.py", "backup.py", "deletefs.py", "deletions.py", "rowfix.py")


def core_closure(roots=CORE_ROOTS, core_dir=None):
    """CORE_ROOTS plus every `core` module they reach through `from core import x[, y]` or
    `import core.x` at the START of a line (top level), followed transitively. Fails the build on a
    module that does not exist."""
    import re
    core_dir = core_dir or CORE
    want, seen = list(roots), []
    pat = re.compile(r"^(?:from\s+core\s+import\s+([\w ,]+)|import\s+core\.(\w+))", re.M)
    while want:
        name = want.pop(0)
        if name in seen:
            continue
        path = os.path.join(core_dir, name)
        if not os.path.isfile(path):
            raise SystemExit("make_deploy: core module %s is imported but missing at %s" % (name, path))
        seen.append(name)
        for m in pat.finditer(open(path, encoding="utf-8").read()):
            for part in (m.group(1) or m.group(2) or "").split(","):
                mod = part.strip().split(" ")[0]   # "backup as backup_core" -> backup
                if mod and mod + ".py" not in seen:
                    want.append(mod + ".py")
    return tuple(seen)


CORE_FILES = core_closure()


def build(out_dir):
    entries = []  # (arcname, bytes)

    for name in sorted(os.listdir(HERE)):
        full = os.path.join(HERE, name)
        if not os.path.isfile(full) or name.endswith(".md"):
            continue  # SPEC/DESIGN/SKINS are vault docs, not card files
        if name in SKIP_PY:
            continue
        if name == "RowStack.sh":
            # RULE 1 — the tools ROOT, never inside the program folder.
            entries.append(("tools/RowStack.sh", open(full, "rb").read()))
            continue
        if name.endswith((".py", ".json")):
            entries.append(("tools/RowStack/" + name, open(full, "rb").read()))

    # EVERY .png at the assets root, listed - never a hard-coded name tuple. It WAS
    # ("logo.png", "hero.png", "loading.png"), which silently omitted `ui-tape-spin.png` (the
    # loading cassette's animation sheet, added 2026-09-16) and still named `logo.png`, which no
    # longer exists. A deploy that ships the still picture but not its animation leaves the loading
    # screen with no sheet to play. The subfolders below were always listed; the root now matches.
    # `.json` too since 2026-09-28: the loading race's layout (`loading-scene.json`) sits beside
    # its two pictures, and without it the screen draws a blank page.
    for name in sorted(os.listdir(os.path.join(HERE, "assets"))):
        p = os.path.join(HERE, "assets", name)
        if name.endswith((".png", ".json")) and os.path.isfile(p):
            entries.append(("tools/RowStack/assets/" + name, open(p, "rb").read()))

    # the PNGs only - never the PC-only assets/make_*.py that generate them
    for sub in ("tiles", "icons", "splash"):
        sdir = os.path.join(HERE, "assets", sub)
        if not os.path.isdir(sdir):
            continue
        for name in sorted(os.listdir(sdir)):
            if name.endswith(".png"):
                entries.append(("tools/RowStack/assets/%s/%s" % (sub, name),
                                open(os.path.join(sdir, name), "rb").read()))

    for name in CORE_FILES:
        entries.append(("tools/RowStack/core/" + name,
                        open(os.path.join(CORE, name), "rb").read()))

    # LF-normalise every text file (a CRLF .sh is "bad interpreter" on the console)
    crlf, norm = [], []
    for arc, data in entries:
        if arc.endswith(TEXT) and b"\r\n" in data:
            crlf.append(arc)
            data = data.replace(b"\r\n", b"\n")
        norm.append((arc, data))

    out = os.path.join(out_dir, "rowstack.tar.gz")
    with tarfile.open(out, "w:gz") as tf:
        for arc, data in norm:
            ti = tarfile.TarInfo(arc)
            ti.size = len(data)
            ti.mode = 0o755 if arc.endswith(".sh") else 0o644
            ti.mtime = 0
            tf.addfile(ti, io.BytesIO(data))

    manifest = {arc: hashlib.sha256(d).hexdigest() for arc, d in norm}
    io.open(out + ".manifest", "w", encoding="utf-8").write(
        "\n".join("%s  %s" % (h, a) for a, h in sorted(manifest.items())) + "\n")

    launcher = [a for a, _ in norm if a.endswith("RowStack.sh")]
    assert launcher == ["tools/RowStack.sh"], \
        "RULE 1 broken - the launcher must ship to the tools ROOT, got %r" % launcher
    assert not any(a.startswith(("tools/RowStack/menu/", "tools/RowStack/skins/",
                                 "tools/RowStack/data/")) for a, _ in norm), \
        "RULE 2 broken - the tar must not carry menu/, skins/ or data/"

    print("files:", len(norm))
    print("CRLF normalised:", crlf or "none")
    print("launcher ->", launcher[0], "(tools ROOT, per RULE 1)")
    print("tarball:", out, os.path.getsize(out), "bytes")
    print("py files:", sum(1 for a, _ in norm if a.endswith(".py")))
    print("tiles:", sum(1 for a, _ in norm if "/tiles/" in a),
          " icons:", sum(1 for a, _ in norm if "/icons/" in a),
          " splash:", sum(1 for a, _ in norm if "/splash/" in a))
    return out


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else tempfile.gettempdir()
    build(target)
