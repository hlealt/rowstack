"""Disk walk, live es_systems.cfg reader, and the disk/config health checks."""
import functools
import html
import os
import re
import struct
import subprocess
import zlib
from xml.etree import ElementTree as ET

import library
import delete_round  # noqa: F401  (puts the engine's core/ on sys.path in the vault layout)
from core import companions

# Decoded PNG rows above this are not decoded: a 1.5 MB crafted file peaked at 3.0 GiB
# on a PC (audit 2026-09-12), and the handheld has 1 GB. Real covers are far below it.
PNG_MAX_RAW = 64 * 1024 * 1024

SAVE_EXTS = (".srm", ".sav", ".rtc")
DISC_EXTS = (".chd", ".cue", ".bin", ".iso", ".img", ".gdi", ".cdi")  # .gdi/.cdi: Dreamcast
DOS_FAMILY = ("dos", "msdos", "scummvm")
# ArkOS ships one `Scan_for_new_games.<system>` launcher in a few system folders: a menu
# script, never a game. Counted as one it made three empty stock folders read as "consoles
# switched off" at every run (owner 2026-10-07: the report shows problems only).
LAUNCHER_STUB = "scan_for_new_games."
RESERVED_TOP = frozenset({
    "bios", "themes", "tools", "bgmusic", "launchimages", "movies",
    "backup", "archive", "_es-export", "ports", "system.d", "videos", "vmu",
})
_DISC_TAG_RE = re.compile(
    r"[\s._-]*(?:\(|\[)?(?:disc|disk|cd|dvd)[\s._-]*[0-9]+"
    r"(?:\s*(?:of|/)\s*[0-9]+)?(?:\)|\])?\s*$",
    re.IGNORECASE,
)
def _norm_key(path):
    return html.unescape(path).replace("\\", "/").casefold()


@functools.lru_cache(maxsize=4096)
def _listdir(path):
    """One listing per directory per run - cleared by RunContext at run start. Without
    it every row re-listed its folders from scratch: 92,880 listings / 15 min over the
    real library on a desktop SSD (audit 2026-09-12), hours on the handheld."""
    return tuple(os.listdir(path))


def _resolve_on_disk(base, rel):
    cur = base
    for part in rel.replace("\\", "/").split("/"):
        if not part or part == ".":
            continue
        try:
            entries = _listdir(cur)
        except OSError:
            return None
        want = part.casefold()
        hit = None
        for entry in entries:
            if entry.casefold() == want:
                hit = entry
                break
        if hit is None:
            return None
        cur = os.path.join(cur, hit)
    return cur


def _is_save_name(name):
    ext = os.path.splitext(name)[1]
    low = ext.lower()
    if low in SAVE_EXTS:
        return True
    return low.startswith(".state")


def _is_dos_family(system):
    s = system.lower()
    if s in DOS_FAMILY:
        return True
    return s.startswith("scummvm")


# Core/emulator data folders that sit INSIDE a system folder and hold artwork, samples, hiscores
# or save data, never games. Kept here, not in library.MEDIA_DIRS: library.py takes no Health change
# (owner ruling D2). Measured 2026-09-09 on the console: without this the extension-drift check
# reported 1402 "issues", all of them these folders' files.
CORE_DATA_DIRS = {"mame2003-plus", "mame2010", "mame2003", "cartart", "snap", "ppsspp", "samples",
                  "hi", "nvram", "cfg", "titles", "flyers", "cabinets", "artwork"}


def _skip_dir_name(name):
    if name.startswith(".") or name.startswith("_"):
        return True
    low = name.lower()
    if low in library.MEDIA_DIRS or low in library.EMULATOR_DIRS or low in CORE_DATA_DIRS:
        return True
    return False


def _count_files(path):
    n = 0
    try:
        for dirpath, dirnames, filenames in os.walk(path):
            n += len(filenames)
    except OSError:
        return 0
    return n


def _top_dirs(root):
    names = []
    try:
        entries = sorted(os.listdir(root))
    except OSError:
        return names
    for name in entries:
        full = os.path.join(root, name)
        if os.path.isdir(full):
            names.append(name)
    return names


def _is_reserved_top(name):
    return name.lower() in RESERVED_TOP


def _system_dirs(root, ext_map=None):
    """Game systems = existing top-level dirs named as /roms/<folder>/ in es_systems.cfg.
    If the config could not be read, folders that contain gamelist.xml and are not reserved.
    """
    tops = _top_dirs(root)
    if ext_map:
        return [
            name for name in tops
            if name in ext_map and not _is_reserved_top(name)
        ]
    names = []
    for name in tops:
        if name.startswith(".") or name.startswith("_"):
            continue
        if _is_reserved_top(name):
            continue
        if os.path.isfile(os.path.join(root, name, "gamelist.xml")):
            names.append(name)
    return names


def _es_settings_candidates(root):
    """JSM_ES_SETTINGS (a PC copy) REPLACES the device path: falling back to the device file when the
    override is broken read the console's real settings in place of the named file (2026-09-13)."""
    env = os.environ.get("JSM_ES_SETTINGS")
    return [env] if env else ["/home/ark/.emulationstation/es_settings.cfg"]


# The es_systems.cfg / es_settings.cfg parsing lives in library.py (the index filters unlisted
# files by accepted extension); these names are re-exported for Health's existing callers.
_parse_es_root = library._parse_es_root
_parse_es_bytes = library._parse_es_bytes
accepted_extensions = library.accepted_extensions


def _read_es_systems(root):
    return accepted_extensions(root)


def _empty_sys():
    return {
        "accepted": [],
        "other_ext": {},
        "zero_byte": [],
        "saves": [],
        "m3u": [],
        "pure_zip": [],
        "files": [],
        "reserved_skipped": 0,
    }


def walk_disk(root, ext_map, progress=None):
    """One recursive walk of every system dir. Skip reserved dirs and media/."""
    if ext_map is None:
        ext_map = {}
    systems = _system_dirs(root, ext_map)
    n = len(systems)
    out = {}
    for i, system in enumerate(systems):
        if progress:
            progress({
                "phase": "walk",
                "i": i,
                "n": n,
                "label": "Scanning %s" % system,
            })
        system_dir = os.path.join(root, system)
        accepted_set = ext_map.get(system) or set()
        bucket = _empty_sys()
        try:
            walker = os.walk(system_dir)
        except OSError:
            out[system] = bucket
            continue
        for dirpath, dirnames, filenames in walker:
            keep = []
            for d in dirnames:
                if _skip_dir_name(d):
                    bucket["reserved_skipped"] += _count_files(
                        os.path.join(dirpath, d)
                    )
                else:
                    keep.append(d)
            dirnames[:] = keep
            for name in filenames:
                if name.startswith(".") or name.startswith("_"):
                    continue
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, system_dir).replace("\\", "/")
                bucket["files"].append(rel)
                if library.MISC_ROOT_RE.match(name) or name.lower().startswith(LAUNCHER_STUB):
                    continue
                try:
                    size = os.stat(full).st_size
                except OSError:
                    size = -1
                ext = os.path.splitext(name)[1]
                is_pure = name.lower().endswith(".pure.zip")
                is_m3u = ext.lower() == ".m3u"
                is_save = _is_save_name(name)
                if is_save:
                    stem = os.path.splitext(name)[0]
                    bucket["saves"].append({
                        "rel": rel,
                        "stem": stem,
                        "ext": ext,
                    })
                if is_pure:
                    bucket["pure_zip"].append(rel)
                if is_m3u:
                    discs = library._m3u_disc_names(full)
                    bucket["m3u"].append({"rel": rel, "discs": discs})
                if ext in accepted_set and not is_save:
                    rec = {"rel": rel, "size": size, "ext": ext, "name": name}
                    bucket["accepted"].append(rec)
                    if size == 0:
                        bucket["zero_byte"].append(rel)
                elif not (is_save or companions.is_side_file(name)
                          or companions.disc_owner(full) is not None):
                    # a hiscore, a memory-card image or the disc image inside an arcade game's own
                    # folder belongs to a game: it is not a "file the menu never shows"
                    bucket["other_ext"][ext] = bucket["other_ext"].get(ext, 0) + 1
        out[system] = bucket
    if progress and systems:
        progress({
            "phase": "walk",
            "i": n,
            "n": n,
            "label": "Scanning done",
        })
    return out


def _need_cfg(ctx):
    ext_map, path = ctx.es_systems
    if path is None:
        raise RuntimeError(
            "es_systems.cfg not found (tried JSM_ES_SYSTEMS, "
            "/etc/emulationstation/es_systems.cfg, <root>/_es-export/es_systems.cfg)"
        )
    return ext_map


def _row_rel(row):
    ident = row["id"]
    system = row["system"]
    prefix = system + "/"
    if ident.startswith(prefix):
        return ident[len(prefix):]
    return ident


def _norm_stem(stem):
    s = stem
    while True:
        nxt = _DISC_TAG_RE.sub("", s)
        if nxt == s:
            break
        s = nxt
    return s.strip(" ._-\t")


def check_visibility(ctx):
    _need_cfg(ctx)
    walk = ctx.walk
    findings = []
    n_accepted = 0
    n_reserved = 0
    rows_by_sys = {}
    for row in ctx.rows:
        rows_by_sys.setdefault(row["system"], []).append(row)

    for system, bucket in walk.items():
        n_accepted += len(bucket["accepted"])
        n_reserved += bucket["reserved_skipped"]
        file_keys = set(_norm_key(rel) for rel in bucket["files"])
        row_keys = set()
        for row in rows_by_sys.get(system, []):
            row_keys.add(_norm_key(_row_rel(row)))

        m3u_disc_keys = set()
        m3u_stems = set()
        for item in bucket["m3u"]:
            m3u_dir = os.path.dirname(item["rel"])
            m3u_stems.add(_norm_stem(os.path.splitext(os.path.basename(item["rel"]))[0]))
            for disc in item["discs"]:
                disc_rel = disc
                if m3u_dir and m3u_dir != ".":
                    disc_rel = m3u_dir + "/" + disc
                disc_rel = disc_rel.replace("\\", "/")
                m3u_disc_keys.add(_norm_key(disc_rel))
                if _norm_key(disc_rel) not in file_keys:
                    findings.append({
                        "kind": "m3u-missing-disc",
                        "id": system + "/" + item["rel"],
                    })

        pure_keys = set(_norm_key(rel) for rel in bucket["pure_zip"])
        for rec in bucket["accepted"]:
            rel = rec["rel"]
            key = _norm_key(rel)
            if key in pure_keys and _is_dos_family(system):
                findings.append({
                    "kind": "save-listed-as-game",
                    "id": system + "/" + rel,
                })
                continue
            if key in m3u_disc_keys:
                continue
            if key not in row_keys:
                findings.append({
                    "kind": "unlisted-file",
                    "id": system + "/" + rel,
                })

        system_dir = os.path.join(ctx.root, system)
        for row in rows_by_sys.get(system, []):
            rel = _row_rel(row)
            if _norm_key(rel) in file_keys:
                continue
            if _resolve_on_disk(system_dir, rel) is None:
                findings.append({
                    "kind": "dead-row",
                    "id": row["id"],
                })

        groups = {}
        for rec in bucket["accepted"]:
            ext_l = rec["ext"].lower()
            if ext_l not in DISC_EXTS:
                continue
            stem = os.path.splitext(rec["name"])[0]
            norm = _norm_stem(stem)
            groups.setdefault(norm, set()).add(stem)
        for norm, stems in groups.items():
            if len(stems) < 2:
                continue
            if norm in m3u_stems:
                continue
            findings.append({
                "kind": "multidisc-without-m3u",
                "id": system + "/" + norm,
            })

    return {
        "examined": {
            "systems": len(walk),
            "dirs_ignored": max(0, len(_top_dirs(ctx.root)) - len(walk)),
            "accepted_files": n_accepted,
            "gamelist_game_rows": len(ctx.rows),
            "reserved_skipped": n_reserved,
        },
        "findings": findings,
    }


def check_extension_drift(ctx):
    ext_map = _need_cfg(ctx)
    walk = ctx.walk
    findings = []
    n_ext = 0
    for system, bucket in walk.items():
        configured = ext_map.get(system) or set()
        # a DOS/ScummVM game is a FOLDER of engine data (.SAN, .LFL, .EMC ...) plus the one
        # launcher token the menu accepts - the data is never "not accepted", it is the game.
        # 775 real files on the mirror read as junk before this (audit 2026-09-12), the same
        # carve-out check_visibility already applies.
        folder_game = _is_dos_family(system)
        for ext, count in bucket["other_ext"].items():
            if not ext:
                continue
            n_ext += 1
            if ext not in configured and not folder_game:
                findings.append({
                    "kind": "ext-not-accepted",
                    "id": system + "/" + (ext if ext.startswith(".") else "." + ext),
                    "count": count,
                })
    return {
        "examined": {
            "systems": len(walk),
            "other_extensions": n_ext,
        },
        "findings": findings,
    }


def check_zero_byte(ctx):
    _need_cfg(ctx)
    walk = ctx.walk
    findings = []
    n = 0
    for system, bucket in walk.items():
        n += len(bucket["accepted"])
        for rel in bucket["zero_byte"]:
            # a ScummVM launcher token (scummvm/menu.scummvm) is a legitimately empty
            # file the menu runs - the only zero-byte finding on the real library
            if rel.lower().endswith(".scummvm"):
                continue
            findings.append({
                "kind": "zero-byte",
                "id": system + "/" + rel,
            })
    return {
        "examined": {"accepted_files": n},
        "findings": findings,
    }


def check_orphan_saves(ctx):
    _need_cfg(ctx)
    walk = ctx.walk
    findings = []
    n_saves = 0
    for system, bucket in walk.items():
        accepted_stems = set()
        for rec in bucket["accepted"]:
            accepted_stems.add(os.path.splitext(rec["name"])[0].casefold())
        for rec in bucket["saves"]:
            n_saves += 1
            stem = rec["stem"]
            if stem.casefold() in accepted_stems:
                continue
            findings.append({
                "kind": "orphan-save",
                "id": system + "/" + rec["rel"],
            })
        # a DOSBox Pure save is `<Game>.pure.zip` beside `<Game>.dosz` - the walk already
        # buckets them, but this check never read the bucket (audit 2026-09-12): delete the
        # .dosz and the save was invisible as an orphan
        for rel in bucket["pure_zip"]:
            n_saves += 1
            stem = os.path.basename(rel)[:-len(".pure.zip")]
            if stem.casefold() in accepted_stems:
                continue
            findings.append({
                "kind": "orphan-save",
                "id": system + "/" + rel,
            })
    return {
        "examined": {"saves": n_saves},
        "findings": findings,
    }


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def png_visible_share(path):
    """Alpha>0 share of every 8th pixel. None = skip (interlaced/bad/non-png/too big).
    Colour types 0/2 (no alpha channel) count as fully opaque. A paletted image (3)
    reads its tRNS chunk - ~11% of the library's covers are paletted with tRNS and
    were always "opaque" before (audit 2026-09-12); without tRNS it is opaque.
    """
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    pos = 8
    ihdr = None
    trns = None
    idat = []
    n = len(data)
    while pos + 8 <= n:
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        end = pos + 8 + length
        if end + 4 > n:
            return None
        chunk = data[pos + 8:end]
        pos = end + 4
        if tag == b"IHDR":
            ihdr = chunk
        elif tag == b"IDAT":
            idat.append(chunk)
        elif tag == b"tRNS":
            trns = chunk
        elif tag == b"IEND":
            break
    if ihdr is None or len(ihdr) < 13:
        return None
    width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
        ">IIBBBBB", ihdr[:13]
    )
    if interlace:
        return None
    if color_type in (0, 2):
        return 1.0
    if color_type == 3 and trns is None:
        return 1.0
    if bit_depth != 8 or color_type not in (3, 4, 6):
        return None
    bpp = {3: 1, 4: 2, 6: 4}[color_type]
    stride = width * bpp
    need = height * (1 + stride)
    # cap BEFORE inflating: the header alone can promise gigabytes from a 1.5 MB file
    if need > PNG_MAX_RAW:
        return None
    try:
        raw = zlib.decompressobj().decompress(b"".join(idat), need)
    except zlib.error:
        return None
    rows = []
    off = 0
    prev = bytearray(stride)
    if len(raw) < need:
        return None
    for _y in range(height):
        ftype = raw[off]
        off += 1
        cur = bytearray(raw[off:off + stride])
        off += stride
        if ftype == 1:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + left) & 255
        elif ftype == 2:
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 255
        elif ftype == 3:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((left + prev[i]) // 2)) & 255
        elif ftype == 4:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                up = prev[i]
                ul = prev[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + _paeth(left, up, ul)) & 255
        elif ftype != 0:
            return None
        rows.append(cur)
        prev = cur
    alphas = []
    if color_type == 3:
        # palette index -> tRNS alpha; an index past the chunk's end is opaque (PNG spec)
        for cur in rows:
            for x in range(width):
                idx = cur[x]
                alphas.append(trns[idx] if idx < len(trns) else 255)
    else:
        a_off = 3 if color_type == 6 else 1
        for cur in rows:
            for x in range(width):
                alphas.append(cur[x * bpp + a_off])
    if not alphas:
        return 1.0
    sampled = alphas[0::8]
    if not sampled:
        return 1.0
    vis = 0
    for a in sampled:
        if a > 0:
            vis += 1
    return vis / float(len(sampled))


def check_blank_picture(ctx):
    findings = []
    n = 0
    skipped = 0
    skipped_non_png = 0
    rows = []
    for row in ctx.rows:
        image = row.get("image") or ""
        if not image:
            continue
        full = _resolve_on_disk(os.path.join(ctx.root, row["system"]), image)
        if full is None or not os.path.isfile(full):
            continue
        rows.append((row, full))
    total = len(rows)
    progress = ctx.progress
    for i, (row, full) in enumerate(rows):
        if progress and i > 0 and i % 200 == 0:
            progress({
                "phase": "check",
                "id": "blank-picture",
                "state": "running",
                "i": i,
                "n": total,
            })
        n += 1
        ext = os.path.splitext(full)[1].lower()
        if ext != ".png":
            skipped_non_png += 1
            continue
        try:
            share = png_visible_share(full)
        except Exception:  # one bad cover is skipped, never the whole 4-45 min run
            share = None
        if share is None:
            skipped += 1
            continue
        if share < 0.10:
            findings.append({
                "kind": "blank-picture",
                "id": row["id"],
            })
    return {
        "examined": {
            "images": n,
            "skipped": skipped,
            "skipped_non_png": skipped_non_png,
        },
        "findings": findings,
    }


_GIB = 1073741824
# the /roms free-space reserve the owner set (2026-10-07; device script mergerfs_reserve.py)
RESERVE = 300 * 1024 * 1024
_TRUE = ("true", "1", "yes")


def _flag_true(value):
    return str(value or "").strip().lower() in _TRUE


def _split_sys_list(value):
    parts = re.split(r"[,;]", value or "")
    out = []
    for part in parts:
        token = part.strip()
        if token:
            out.append(token)
    return out


def _es_aliases(ctx):
    cached = getattr(ctx, "_es_aliases", None)
    if cached is not None:
        return cached
    aliases = {}
    _ext_map, path = ctx.es_systems
    if path and os.path.isfile(path):
        try:
            with open(path, "rb") as f:
                raw = f.read()
            _ext_map2, aliases = _parse_es_bytes(raw)
        except (OSError, ET.ParseError):
            aliases = {}
    ctx._es_aliases = aliases
    return aliases


def _read_displayed_systems(ctx, known_folders):
    """Return {"ticked", "path", "theme", "attr", "error"} for es_settings.cfg.

    ticked is None when no displayed-systems list could be resolved; "error"
    then carries the reason and is never None - a skip always says why.
    """
    cached = getattr(ctx, "_displayed_systems", None)
    if cached is not None:
        return cached
    known = set(known_folders or [])
    aliases = _es_aliases(ctx)
    result = {
        "ticked": None, "path": None, "theme": None, "attr": None,
        "error": "es_settings.cfg not found (tried JSM_ES_SETTINGS, "
                 "/home/ark/.emulationstation/es_settings.cfg)",
    }
    for cand in _es_settings_candidates(ctx.root):
        if not cand or not os.path.isfile(cand):
            continue
        try:
            with open(cand, "rb") as f:
                raw = f.read()
        except OSError as exc:
            result = dict(result, path=cand,
                          error="%s not readable: %s" % (cand, exc))
            continue
        try:
            root_el = _parse_es_root(raw)
        except ET.ParseError as exc:
            result = dict(result, path=cand,
                          error="%s not parseable: %s" % (cand, exc))
            continue
        theme = None
        best = None
        for el in list(root_el.iter("string")) + list(root_el.iter("bool")):
            name = el.get("name") or ""
            value = el.get("value") or ""
            if name == "ThemeSet":
                theme = value
                continue
            tokens = _split_sys_list(value)
            if not tokens:
                continue
            resolved = []
            for token in tokens:
                folder = aliases.get(token, token if token in known else None)
                if folder:
                    resolved.append(folder)
            if not resolved:
                continue
            inverted = ("hidden" in name.lower()
                        or "disabled" in name.lower()
                        or "unselected" in name.lower())
            score = len(resolved)
            if best is None or score > best[0]:
                best = (score, name, resolved, inverted)
        ticked = None
        attr = None
        if best is not None:
            _score, attr, resolved, inverted = best
            if inverted:
                ticked = set(known)
                for folder in resolved:
                    ticked.discard(folder)
            else:
                ticked = set(resolved)
        result = {
            "ticked": ticked, "path": cand, "theme": theme, "attr": attr,
            "error": None if ticked is not None else
                     "no displayed-systems list found in %s" % cand,
        }
        break
    ctx._displayed_systems = result
    return result


def _row_on_disk(ctx, system, rel, file_keys):
    if _norm_key(rel) in file_keys:
        return True
    return _resolve_on_disk(os.path.join(ctx.root, system), rel) is not None


def check_system_counts(ctx):
    ext_map = _need_cfg(ctx)
    walk = ctx.walk
    # a menu file that could not be read or parsed has UNKNOWN rows, never zero: this
    # check's numbers are a published contract PC agents act on, and "rows: 0, status ok"
    # for a torn gamelist told them the menu shows every file by name (audit 2026-09-12).
    # SPEC: status "error" means unknown. Raising is what _run_one turns into that.
    unreadable = sorted(s for s in walk if ctx.parse_ok.get(s) is False)
    if unreadable:
        raise RuntimeError("gamelist.xml unreadable or unparseable: " + ", ".join(unreadable))
    known = list(walk.keys())
    ticked = _read_displayed_systems(ctx, known)["ticked"]
    rows_by_sys = {}
    for row in ctx.rows:
        rows_by_sys.setdefault(row["system"], []).append(row)

    findings = []
    per_system = {}
    n_files = 0
    n_rows = 0
    n_shown = 0
    for system, bucket in walk.items():
        accepted = bucket["accepted"]
        files_n = len(accepted)
        rows = rows_by_sys.get(system, [])
        rows_n = len(rows)
        file_keys = set(_norm_key(rel) for rel in bucket["files"])
        row_keys = set(_norm_key(_row_rel(row)) for row in rows)
        accepted_set = ext_map.get(system) or set()
        system_ticked = None if ticked is None else (system in ticked)
        hidden_n = 0
        shown_n = 0
        for row in rows:
            rel = _row_rel(row)
            on_disk = _row_on_disk(ctx, system, rel, file_keys)
            ext = os.path.splitext(rel)[1]
            ext_ok = ext in accepted_set
            hidden = _flag_true(row.get("hidden"))
            if hidden:
                hidden_n += 1
            if not on_disk:
                findings.append({
                    "kind": "dead-row",
                    "id": row["id"],
                    "detail": "path does not resolve on disk",
                })
                continue
            if not ext_ok:
                findings.append({
                    "kind": "ext-not-listed",
                    "id": row["id"],
                    "detail": "extension %s not in es_systems.cfg" % ext,
                })
                continue
            if hidden:
                # hidden on purpose (an extra disc, a system file): counted in `hidden_rows`,
                # never a finding
                continue
            if system_ticked is False:
                continue
            shown_n += 1
        if system_ticked is False:
            if files_n:
                findings.append({
                    "kind": "system-unticked",
                    "id": system,
                    "detail": "system is not in the displayed-systems list",
                })
            shown_unrowed = 0
            shown_n = 0
        else:
            shown_unrowed = 0
            for rec in accepted:
                if _norm_key(rec["rel"]) not in row_keys:
                    shown_unrowed += 1
        n_files += files_n
        n_rows += rows_n
        n_shown += shown_n
        per_system[system] = {
            "files": files_n,
            "rows": rows_n,
            "shown": shown_n,
            "shown_unrowed": shown_unrowed,
            "hidden_rows": hidden_n,
            "system_ticked": system_ticked,
        }
    return {
        "examined": {
            "systems": len(walk),
            "files": n_files,
            "rows": n_rows,
            "shown": n_shown,
            "per_system": per_system,
        },
        "findings": findings,
    }


def check_unticked_systems(ctx):
    _need_cfg(ctx)
    walk = ctx.walk
    on_disk = []
    for system, bucket in walk.items():
        if len(bucket["accepted"]) >= 1:
            on_disk.append(system)
    info = _read_displayed_systems(ctx, on_disk)
    ticked = info["ticked"]
    if ticked is None:
        return {
            "status": "skipped",
            "examined": {
                "systems_on_disk": len(on_disk),
                "systems_ticked": 0,
                "setting_read": info["path"],
                "reason": info["error"],
                "theme": info["theme"],
                "attribute": info["attr"],
            },
            "findings": [],
        }
    findings = []
    for system in on_disk:
        if system not in ticked:
            findings.append({
                "kind": "system-unticked",
                "id": system,
                "detail": "on disk with accepted files but not displayed",
            })
    return {
        "examined": {
            "systems_on_disk": len(on_disk),
            "systems_ticked": len(ticked),
            "setting_read": info["path"],
            "theme": info["theme"],
            "attribute": info["attr"],
        },
        "findings": findings,
    }


MOUNTS_PATH = "/proc/mounts"  # module-level so the self-test can point union-space at a fixture


def _read_proc_mounts():
    mounts = []
    with open(MOUNTS_PATH, "r") as f:
        for line in f:
            bits = line.split()
            if len(bits) < 3:
                continue
            mounts.append({
                "device": bits[0],
                "mount": bits[1],
                "fstype": bits[2],
            })
    return mounts


def _branch_order_from_ps():
    try:
        out = subprocess.check_output(
            ["ps", "-eo", "args"],
            stderr=subprocess.STDOUT,
        )
    except (OSError, subprocess.CalledProcessError):
        return []
    text = out.decode("utf-8", "replace")
    for line in text.splitlines():
        if "mergerfs" not in line:
            continue
        if "grep" in line:
            continue
        for part in line.split():
            if ":" in part and ("/mnt/" in part or part.startswith("/")):
                return [p for p in part.split(":") if p]
    return []


def _read_minfreespace(root):
    """mergerfs's minfreespace in bytes from its control file, or None. Read with os.getxattr: the
    `getfattr` program is ABSENT on this ArkOS image, which made every console report carry
    minfreespace-unread (2026-09-13). os.getxattr is Linux-only; elsewhere it reads as None."""
    try:
        raw = os.getxattr(os.path.join(root, ".mergerfs"), "user.mergerfs.minfreespace")
    except (OSError, AttributeError):
        return None
    try:
        return int(raw.decode("utf-8", "replace").strip().strip('"'))
    except ValueError:
        return None


def check_union_space(ctx):
    mounts_path = MOUNTS_PATH
    empty = {
        "mounts": [],
        "branch_order": [],
        "minfreespace": None,
        "free_bytes": {},
    }
    if not os.path.isfile(mounts_path):
        empty["reason"] = "no union on this host"
        return {"status": "skipped", "examined": empty, "findings": []}
    try:
        mounts = _read_proc_mounts()
    except OSError:
        empty["reason"] = "no union on this host"
        return {"status": "skipped", "examined": empty, "findings": []}
    has_union = False
    interesting = []
    for item in mounts:
        fstype = item["fstype"]
        mount = item["mount"]
        if "mergerfs" in fstype or mount == "/roms" or mount.startswith("/mnt/sd"):
            interesting.append(item)
        if "mergerfs" in fstype:
            has_union = True
    if not has_union:
        empty["mounts"] = interesting
        empty["reason"] = "no union on this host"
        return {"status": "skipped", "examined": empty, "findings": []}
    branch_order = _branch_order_from_ps()
    minfree = _read_minfreespace(ctx.root)
    free_bytes = {}
    findings = []
    for branch in branch_order:
        try:
            st = os.statvfs(branch)
        except (OSError, AttributeError) as exc:
            # a branch that cannot be measured is a pulled or dead card, never "fine":
            # silently skipping it let a card-out run report the union healthy while
            # every row pointing at that card read as dead (audit 2026-09-12, item 1)
            findings.append({
                "kind": "branch-unmeasured",
                "id": branch,
                "detail": "statvfs failed: %s" % exc,
            })
            continue
        free = int(st.f_bavail) * int(st.f_frsize)
        free_bytes[branch] = free
        if free < _GIB:
            findings.append({
                "kind": "branch-below-1gib",
                "id": branch,
                "detail": "free bytes %s" % free,
            })
    if minfree is None:
        # the setting that blocked every new save on 2026-09-09 - unread is not "ok"
        findings.append({
            "kind": "minfreespace-unread",
            "id": "minfreespace",
            "detail": "user.mergerfs.minfreespace could not be read from <root>/.mergerfs",
        })
    elif minfree != RESERVE:
        findings.append({
            "kind": "minfreespace-not-300mb",
            "id": "minfreespace",
            "detail": "user.mergerfs.minfreespace=%s" % minfree,
        })
    return {
        "examined": {
            "mounts": interesting,
            "branch_order": branch_order,
            "minfreespace": minfree,
            "free_bytes": free_bytes,
        },
        "findings": findings,
    }
