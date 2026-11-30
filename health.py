"""health.py - JSM Health checks. Read-only library audit, stdlib, Python 3.7.5.
Importable on the PC (no sdl2) and runnable:
    python health.py --root <root> [--app-dir DIR] [--all | --checks id,id]
    python health.py --selftest
"""
import argparse
import os
import re
import sys
import tempfile
import time

import es_collections
import health_checks
import library
from health_checks import (
    accepted_extensions,
    check_blank_picture,
    check_extension_drift,
    check_orphan_saves,
    check_system_counts,
    check_union_space,
    check_unticked_systems,
    check_visibility,
    check_zero_byte,
    walk_disk,
    _flag_true,
    _listdir,
    _norm_key,
    _read_es_systems,
    _resolve_on_disk,
    _system_dirs,
)

REPORTS_KEEP = 10
CLOCK_NOTE = "device clock unreliable (~3h fast) — order runs by 'run', never by time"
_REPORT_NAME_RE = re.compile(r"^health-(\d{4,})\.json$")  # 4+ digits: run 10000 must still count
NONGAME_MARKER = "zzz(notgame)"


def _favorite_true(value):
    return str(value or "").strip().lower() in ("true", "1", "yes")


class RunContext(object):
    def __init__(self, root, index, progress=None):
        self.root = root
        self.index = index
        self.progress = progress
        self.systems = library._list_systems(root)
        self.parse_ok = {}
        # systems whose gamelist exists but could not be OPENED this run (permission,
        # a flaky read through the union) - unknown, and never "half-written"
        self.read_failed = set()
        _listdir.cache_clear()  # directory listings are per run: files change between runs
        self.rows = self._load_rows()
        self._walk = None
        self._es_systems = None

    def _load_rows(self):
        rows = []
        for system in self.systems:
            gl_path = os.path.join(self.root, system, "gamelist.xml")
            parsed = library._parse_gamelist(gl_path)
            if parsed is None:
                self.parse_ok[system] = False
                if os.path.isfile(gl_path):
                    try:
                        with open(gl_path, "rb") as fh:
                            fh.read(1)
                    except OSError:
                        self.read_failed.add(system)
                continue
            self.parse_ok[system] = True
            # one parse per gamelist: favorite/hidden come from the same row library.py
            # produced. A second full read per system (the old _activity_extras) cost a
            # file read on the card and could silently disagree with the first.
            for row in parsed:
                rows.append({
                    "system": system,
                    "id": system + "/" + row["path"],
                    "name": row["name"],
                    "desc": row["desc"],
                    "image": row["image"],
                    "playcount": row["playcount"],
                    "lastplayed": row["lastplayed"],
                    "favorite": row["favorite"],
                    "hidden": "true" if row["hidden"] else "",
                })
        return rows

    @property
    def walk(self):
        if self._walk is None:
            ext_map, _path = self.es_systems
            self._walk = walk_disk(self.root, ext_map, progress=self.progress)
        return self._walk

    @property
    def es_systems(self):
        if self._es_systems is None:
            self._es_systems = _read_es_systems(self.root)
        return self._es_systems


def _reject_zero_op(result):
    """A check that returned NO examined block did not run - refuse it so the report
    says error (unknown), not "0 issues". An examined block whose counts are honestly
    zero is a valid answer: 9 of 15 checks errored on an empty-but-valid card while
    this also refused all-zero counts (audit 2026-09-12, item 7)."""
    findings = result.get("findings") or []
    examined = result.get("examined")
    if not findings and not examined:
        raise ValueError("zero-op result refused")


def check_no_image(ctx):
    # a hidden row is off the menu (a boot file, an extra disc): its missing picture is no fault
    bad = [row["id"] for row in ctx.rows if not row["image"] and not row["hidden"]]
    return {
        "examined": {"gamelist_game_rows": len(ctx.rows)},
        "findings": [{"kind": "no-image", "id": i} for i in bad],
    }


def check_no_desc(ctx):
    bad = [row["id"] for row in ctx.rows if not row["desc"] and not row["hidden"]]
    return {
        "examined": {"gamelist_game_rows": len(ctx.rows)},
        "findings": [{"kind": "no-desc", "id": i} for i in bad],
    }


def check_dead_image(ctx):
    by_id = {}
    for game in ctx.index.get("games") or []:
        by_id[game["id"]] = game
    findings = []
    for row in ctx.rows:
        if not row["image"]:
            continue
        # never trust the index's cached has_image: it is rebuilt only when the gamelist
        # changes, so a picture deleted over SSH or replaced by a rename stayed "present"
        # (audit 2026-09-12, item 8). Exact-case stat first - one syscall on the common
        # path - then the case-insensitive resolve for exFAT-drifted names.
        full = os.path.join(ctx.root, row["system"], *row["image"].split("/"))
        if not os.path.isfile(full):
            full = _resolve_on_disk(os.path.join(ctx.root, row["system"]), row["image"])
        if full is None:
            findings.append({"kind": "dead-image-missing", "id": row["id"]})
            continue
        try:
            size = os.stat(full).st_size
        except OSError:
            findings.append({"kind": "dead-image-missing", "id": row["id"]})
            continue
        if size == 0:
            findings.append({"kind": "dead-image-empty", "id": row["id"]})
    return {
        "examined": {"gamelist_game_rows": len(ctx.rows)},
        "findings": findings,
    }


def check_nongame(ctx):
    bad = []
    for row in ctx.rows:
        if NONGAME_MARKER in (row["name"] or "").casefold() and not _flag_true(row["hidden"]):
            bad.append(row["id"])
    return {
        "examined": {"gamelist_game_rows": len(ctx.rows)},
        "findings": [{"kind": "nongame", "id": i} for i in bad],
    }


def check_dup_title(ctx):
    groups = {}
    for row in ctx.rows:
        key = (row["system"], library.normalize_title(row["name"] or ""))
        if not key[1]:
            continue
        groups.setdefault(key, []).append(row)
    findings = []
    for _key, group in groups.items():
        if len(group) > 1:
            ids = sorted(r["id"] for r in group)
            findings.append({"kind": "dup-title", "id": ids[0]})
    return {
        "examined": {"gamelist_game_rows": len(ctx.rows)},
        "findings": findings,
    }


def check_gamelist_halfstate(ctx):
    findings = []
    ext_map, _path = ctx.es_systems
    names = _system_dirs(ctx.root, ext_map)
    n = len(names)
    for name in names:
        full = os.path.join(ctx.root, name)
        gl = os.path.join(full, "gamelist.xml")
        has_gl = os.path.isfile(gl)
        backup = (
            os.path.isfile(os.path.join(full, "gamelist.backup.xml"))
            or os.path.isfile(os.path.join(full, "gamelist.xml.old"))
        )
        if not backup:
            continue
        if not has_gl:
            findings.append({"kind": "gamelist-halfstate", "id": name})
            continue
        if name in ctx.read_failed:
            # could not be OPENED this run - unknown, not half-written. Reporting it as
            # halfstate offered a restore (default-ticked) for a healthy file whose read
            # merely blipped (audit 2026-09-12, item 6).
            continue
        ok = ctx.parse_ok.get(name)
        if ok is None:
            parsed = library._parse_gamelist(gl)
            ok = parsed is not None
        if not ok:
            findings.append({"kind": "gamelist-halfstate", "id": name})
    return {
        "examined": {"system_dirs": n},
        "findings": findings,
    }


def check_activity_fields(ctx):
    per = {}
    n_pc = 0
    n_lp = 0
    n_fav = 0
    for row in ctx.rows:
        system = row["system"]
        if system not in per:
            per[system] = {"rows": 0, "playcount": 0, "lastplayed": 0, "favorite": 0}
        per[system]["rows"] += 1
        if row["playcount"]:
            per[system]["playcount"] += 1
            n_pc += 1
        if row["lastplayed"]:
            per[system]["lastplayed"] += 1
            n_lp += 1
        if _favorite_true(row["favorite"]):
            per[system]["favorite"] += 1
            n_fav += 1
    return {
        "examined": {
            "gamelist_game_rows": len(ctx.rows),
            "playcount": n_pc,
            "lastplayed": n_lp,
            "favorite": n_fav,
            "systems": per,
        },
        "findings": [],
        "issue_count": 0,
    }


CHECKS = [
    {"id": "visibility", "name": "Disk vs menu", "default": True, "expensive": False,
     "eta": "~30-120s", "needs_walk": True, "fn": check_visibility},
    {"id": "no-image", "name": "No picture", "default": True, "expensive": False,
     "eta": "~2s", "needs_walk": False, "fn": check_no_image},
    {"id": "no-desc", "name": "No description", "default": True, "expensive": False,
     "eta": "~2s", "needs_walk": False, "fn": check_no_desc},
    {"id": "dead-image", "name": "Dead picture link", "default": True, "expensive": False,
     "eta": "~2s", "needs_walk": False, "fn": check_dead_image},
    {"id": "nongame", "name": "Not-a-game row", "default": True, "expensive": False,
     "eta": "~1s", "needs_walk": False, "fn": check_nongame},
    {"id": "dup-title", "name": "Same title, same system", "default": True, "expensive": False,
     "eta": "~2s", "needs_walk": False, "fn": check_dup_title},
    {"id": "gamelist-halfstate", "name": "Half-written gamelist", "default": True,
     "expensive": False, "eta": "~5s", "needs_walk": False, "fn": check_gamelist_halfstate},
    {"id": "extension-drift", "name": "Files the menu can never accept", "default": True,
     "expensive": False, "eta": "free on walk", "needs_walk": True, "fn": check_extension_drift},
    {"id": "zero-byte", "name": "Empty game file", "default": True, "expensive": False,
     "eta": "free on walk", "needs_walk": True, "fn": check_zero_byte},
    {"id": "orphan-saves", "name": "Orphaned saves", "default": True, "expensive": False,
     "eta": "free on walk", "needs_walk": True, "fn": check_orphan_saves},
    {"id": "activity-fields", "name": "Play history coverage", "default": True,
     "expensive": False, "eta": "~1s", "needs_walk": False, "fn": check_activity_fields},
    {"id": "system-counts", "name": "What the menu will show", "default": True,
     "expensive": False, "eta": "free on walk", "needs_walk": True, "fn": check_system_counts},
    {"id": "unticked-systems", "name": "Systems off the carousel", "default": True,
     "expensive": False, "eta": "free on walk", "needs_walk": True, "fn": check_unticked_systems},
    {"id": "union-space", "name": "Union free space", "default": True,
     "expensive": False, "eta": "~1s", "needs_walk": False, "fn": check_union_space},
    {"id": "blank-picture", "name": "Blank artwork", "default": False, "expensive": True,
     "eta": "~4-45 min (unmeasured)", "needs_walk": False, "fn": check_blank_picture},
]


def _export_collections(ctx, report, progress):
    dirs = [es_collections.collections_dir(), os.path.join(ctx.root, "_es-export")]
    report["sources"]["collections_dirs_tried"] = dirs
    # one reader for Health and the JSM popup; a name in BOTH folders is listed once (audit 2026-09-12),
    # and a folder that exists but cannot be listed is reported, never read as "no collections"
    sets, n_files, n_lines, unreadable = es_collections.read_sets(dirs)
    report["collections"] = {
        "examined": {"files": n_files, "lines": n_lines, "unreadable_dirs": unreadable},
        "sets": sets,
    }
    if progress:
        n_paths = sum(len(item["paths"]) for item in sets)
        progress({"phase": "collections", "sets": len(sets), "paths": n_paths})


def next_run_number(reports_dir):
    highest = 0
    if not os.path.isdir(reports_dir):
        return 1
    try:
        names = os.listdir(reports_dir)
    except OSError:
        return 1
    for name in names:
        match = _REPORT_NAME_RE.match(name)
        if match:
            n = int(match.group(1))
            if n > highest:
                highest = n
    return highest + 1


def _prune_reports(reports_dir, keep=REPORTS_KEEP):
    items = []
    try:
        names = os.listdir(reports_dir)
    except OSError:
        return 0
    for name in names:
        match = _REPORT_NAME_RE.match(name)
        if match:
            items.append((int(match.group(1)), name))
    items.sort()
    pruned = 0
    while len(items) > keep:
        _n, name = items.pop(0)
        try:
            os.remove(os.path.join(reports_dir, name))
            pruned += 1
        except OSError:
            pass
    return pruned


def _write_report(app_dir, report):
    reports_dir = os.path.join(app_dir, "reports")
    if not os.path.isdir(reports_dir):
        os.makedirs(reports_dir)
    n = next_run_number(reports_dir)
    # reserve the number with an exclusive create: two runs at once (console + SSH)
    # both computed highest+1 and the second silently overwrote the first's report
    while True:
        path = os.path.join(reports_dir, "health-%04d.json" % n)
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            n += 1
    report["run"] = n
    library._atomic_write_json(path, report)
    pruned = _prune_reports(reports_dir)
    return path, pruned


def _dedupe_findings(findings):
    seen = set()
    out = []
    for item in findings:
        key = (item.get("kind"), item.get("id"))
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _run_one(check, ctx, report, progress):
    cid = check["id"]
    if progress:
        progress({"phase": "check", "id": cid, "state": "running"})
    t0 = time.time()
    status = "ok"
    findings = []
    examined = {}
    issue_count = 0
    try:
        result = check["fn"](ctx)
        _reject_zero_op(result)
        findings = _dedupe_findings(sorted(
            result.get("findings") or [],
            key=lambda item: (item.get("kind"), item.get("id")),
        ))
        examined = result.get("examined") or {}
        status = result.get("status") or "ok"
        if status not in ("ok", "skipped"):
            status = "ok"
        if "issue_count" in result:
            issue_count = result["issue_count"]
        else:
            issue_count = len(findings)
    except Exception as exc:
        status = "error"
        report["errors"].append({"id": cid, "message": str(exc)})
        findings = []
        examined = {}
        issue_count = 0
    seconds = time.time() - t0
    report["checks"][cid] = {
        "status": status,
        "examined": examined,
        "issue_count": issue_count,
        "findings": findings,
        "seconds": seconds,
    }
    if progress:
        progress({
            "phase": "check",
            "id": cid,
            "state": "done",
            "issue_count": issue_count,
            "examined": examined,
            "seconds": seconds,
            "status": status,
        })


def run(root, app_dir, index, selected_ids, progress=None):
    """Runs the selected checks in CHECKS order, always exports collections last, writes
    <app_dir>/reports/health-NNNN.json atomically, prunes to REPORTS_KEEP, returns (report, path).
    `index` is library.load_index(...)'s dict (already loaded by the app).
    progress(event) is called synchronously (the app redraws inside it).
    Never raises for a check failure: the check gets status "error", its message goes to report["errors"].
    """
    t0 = time.time()
    selected_set = set(selected_ids or [])
    ctx = RunContext(root, index, progress)
    _ext_map, cfg_path = ctx.es_systems
    report = {
        "schema": 1,
        "tool": "JSM Health",
        "run": 0,
        "device_time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "clock_note": CLOCK_NOTE,
        "elapsed_seconds": 0,
        "sources": {
            "root": root,
            "es_systems_cfg": cfg_path,
            "collections_dirs_tried": [],
            "index_generated": index.get("generated") if index else None,
        },
        "selected": [],
        "skipped": {},
        "checks": {},
        "collections": {"examined": {"files": 0, "lines": 0}, "sets": []},
        "errors": [],
    }
    for check in CHECKS:
        if check["id"] not in selected_set:
            report["skipped"][check["id"]] = "not selected"
    need_walk = False
    for check in CHECKS:
        if check["id"] in selected_set and check.get("needs_walk"):
            need_walk = True
            break
    if need_walk:
        ctx.walk
    for check in CHECKS:
        if check["id"] not in selected_set:
            continue
        report["selected"].append(check["id"])
        _run_one(check, ctx, report, progress)
    _export_collections(ctx, report, progress)
    report["elapsed_seconds"] = time.time() - t0
    path, pruned = _write_report(app_dir, report)
    if progress:
        progress({"phase": "written", "path": path, "pruned": pruned})
    return report, path


def _cli_progress(event):
    phase = event.get("phase")
    if phase == "walk":
        print("walk  %s  %s/%s" % (event.get("label"), event.get("i"), event.get("n")))
    elif phase == "check" and event.get("state") == "running" and "i" in event:
        print("check  %s  %s/%s" % (event.get("id"), event.get("i"), event.get("n")))
    elif phase == "check" and event.get("state") == "done":
        print("%s  issue_count=%s  examined=%s  seconds=%.3f  status=%s" % (
            event["id"], event["issue_count"], event["examined"],
            event["seconds"], event["status"]))
    elif phase == "collections":
        print("collections  sets=%s  paths=%s" % (event["sets"], event["paths"]))
    elif phase == "written":
        print("wrote %s  pruned=%s" % (event["path"], event["pruned"]))


def _selftest():
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    tmp = tempfile.mkdtemp(prefix="jsm-health-selftest-")
    old_es_sys = os.environ.get("JSM_ES_SYSTEMS")
    old_es_set = os.environ.get("JSM_ES_SETTINGS")
    old_coll = os.environ.get("JSM_COLLECTIONS_DIR")
    old_mounts = health_checks.MOUNTS_PATH
    try:
        root = os.path.join(tmp, "roms")
        app_dir = os.path.join(tmp, "app")
        os.makedirs(app_dir)
        # fixtures, never the host's own files: on the console the real collections folder and the
        # real mergerfs mount made four checks here fail (2026-09-12/13)
        os.makedirs(os.path.join(tmp, "no-collections"))
        os.environ["JSM_COLLECTIONS_DIR"] = os.path.join(tmp, "no-collections")
        health_checks.MOUNTS_PATH = os.path.join(tmp, "mounts")
        with open(health_checks.MOUNTS_PATH, "w") as f:
            f.write("/dev/mmcblk0p3 /mnt/sd1_internal exfat rw 0 0\n")
        nes = os.path.join(root, "nes")
        snes = os.path.join(root, "snes")
        half = os.path.join(root, "halfsys")
        media = os.path.join(nes, "media")
        export = os.path.join(root, "_es-export")
        os.makedirs(media)
        os.makedirs(snes)
        os.makedirs(half)
        os.makedirs(export)

        with open(os.path.join(media, "ok.png"), "wb") as f:
            f.write(b"PNG")
        with open(os.path.join(media, "empty.png"), "wb") as f:
            pass
        with open(os.path.join(nes, "a & b.zip"), "wb") as f:
            f.write(b"AB")
        with open(os.path.join(nes, "sonic-a.zip"), "wb") as f:
            f.write(b"SA")
        with open(os.path.join(nes, "sonic-b.zip"), "wb") as f:
            f.write(b"SB")
        with open(os.path.join(nes, "gone.zip"), "wb") as f:
            f.write(b"G")
        with open(os.path.join(nes, "emptyimg.zip"), "wb") as f:
            f.write(b"E")
        with open(os.path.join(nes, "nongame.zip"), "wb") as f:
            f.write(b"N")
        with open(os.path.join(snes, "sonic.zip"), "wb") as f:
            f.write(b"S")

        theme_dir = os.path.join(root, "themes", "x")
        os.makedirs(theme_dir)
        with open(os.path.join(theme_dir, "test.m3u"), "w", encoding="utf-8", newline="\n") as f:
            f.write("art.jpg\nmore.jpg\n")
        ports = os.path.join(root, "ports")
        os.makedirs(ports)
        with open(os.path.join(ports, "Cave.sh"), "wb") as f:
            f.write(b"SH")

        nested = os.path.join(nes, "Library", "Added")
        os.makedirs(nested)
        with open(os.path.join(nested, "deep.zip"), "wb") as f:
            f.write(b"DEEP")
        with open(os.path.join(nes, "Game.m3u"), "w", encoding="utf-8", newline="\n") as f:
            f.write("Game (Disc 1).chd\nGame (Disc 2).chd\n")
        with open(os.path.join(nes, "Game (Disc 1).chd"), "wb") as f:
            f.write(b"D1")
        with open(os.path.join(nes, "Game (Disc 2).chd"), "wb") as f:
            f.write(b"D2")
        dos = os.path.join(root, "dos")
        os.makedirs(dos)
        with open(os.path.join(dos, "Foo.pure.zip"), "wb") as f:
            f.write(b"SAVE")
        with open(os.path.join(dos, "gamelist.xml"), "wb") as f:
            f.write(b"<gameList></gameList>\n")
        jag = os.path.join(root, "atarijaguar")
        os.makedirs(jag)
        with open(os.path.join(jag, "hidden.zip"), "wb") as f:
            f.write(b"JAG")
        with open(os.path.join(jag, "gamelist.xml"), "wb") as f:
            f.write(b"<gameList></gameList>\n")
        with open(os.path.join(nes, "emptygame.zip"), "wb") as f:
            pass
        with open(os.path.join(nes, "Lost.srm"), "wb") as f:
            f.write(b"SRM")
        with open(os.path.join(nes, "Bros.nes"), "wb") as f:
            f.write(b"B1")
        with open(os.path.join(nes, "Bros. 2.nes"), "wb") as f:
            f.write(b"B2")
        with open(os.path.join(nes, "Bros.srm"), "wb") as f:
            f.write(b"BS")
        with open(os.path.join(nes, "blank.zip"), "wb") as f:
            f.write(b"BL")
        with open(os.path.join(nes, "opaque.zip"), "wb") as f:
            f.write(b"OP")
        with open(os.path.join(nes, "hideme.zip"), "wb") as f:
            f.write(b"HD")
        with open(os.path.join(nes, "wrong.7z"), "wb") as f:
            f.write(b"W7")

        import struct as _st
        import zlib as _zl

        def _write_png(path, pixels, w, h):
            raw = b""
            for y in range(h):
                raw += b"\x00"
                for x in range(w):
                    raw += _st.pack("BBBB", *pixels[y * w + x])
            compressed = _zl.compress(raw, 9)

            def chunk(tag, data):
                crc = _zl.crc32(tag + data) & 0xffffffff
                return _st.pack(">I", len(data)) + tag + data + _st.pack(">I", crc)

            ihdr = _st.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
            blob = (
                b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", compressed)
                + chunk(b"IEND", b"")
            )
            with open(path, "wb") as f:
                f.write(blob)

        pix_blank = [(0, 0, 0, 0)] * 16
        pix_blank[1] = (255, 0, 0, 255)
        _write_png(os.path.join(media, "blank.png"), pix_blank, 4, 4)
        pix_op = [(10, 20, 30, 255)] * 16
        _write_png(os.path.join(media, "opaque.png"), pix_op, 4, 4)

        with open(os.path.join(export, "es_systems.cfg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(
                "<?xml version='1.0'?>\n<systemList>\n"
                "<system><name>nes</name><path>/roms/nes/</path>"
                "<extension>.nes .NES .zip .ZIP .m3u .chd</extension>"
                "<command>x</command></system>\n"
                "<system><name>snes</name><path>/roms/snes/</path>"
                "<extension>.zip .ZIP</extension><command>x</command></system>\n"
                "<system><name>msdos</name><path>/roms/dos/</path>"
                "<extension>.zip .ZIP .dosz</extension><command>x</command></system>\n"
                "<system><name>jaguar</name><path>/roms/atarijaguar/</path>"
                "<extension>.j64 .J64</extension><command>x</command></system>\n"
                "<system><name>halfsys</name><path>/roms/halfsys/</path>"
                "<extension>.zip</extension><command>x</command></system>\n"
                "<system><name>ports</name><path>/roms/ports/</path>"
                "<extension>.sh .SH</extension><command>x</command></system>\n"
                "</systemList>\n"
            )

        gamelist_nes = (
            b"\xef\xbb\xbf<?xml version='1.0'?>\r\n<gameList>\r\n"
            b"  <game><path>./A &amp; B.zip</path><name>Amp Game</name>"
            b"<image>./media/ok.png</image><desc>yes</desc>"
            b"<playcount>3</playcount><lastplayed>20260908T120000</lastplayed>"
            b"<favorite>true</favorite></game>\r\n"
            b"  <game><path>./sonic-a.zip</path><name>Sonic</name>"
            b"<image>./media/ok.png</image><desc>yes</desc></game>\r\n"
            b"  <game><path>./sonic-b.zip</path><name>Sonic</name>"
            b"<image>./media/ok.png</image><desc>yes</desc></game>\r\n"
            b"  <game><path>./gone.zip</path><name>Gone Pic</name>"
            b"<image>./media/missing.png</image><desc>yes</desc></game>\r\n"
            b"  <game><path>./emptyimg.zip</path><name>Empty Pic</name>"
            b"<image>./media/empty.png</image><desc>yes</desc></game>\r\n"
            b"  <game><path>./nongame.zip</path><name>ZZZ(notgame): filler</name></game>\r\n"
            b"  <game><path>./Game.m3u</path><name>Multi</name><desc>yes</desc></game>\r\n"
            b"  <game><path>./blank.zip</path><name>Blank Art</name>"
            b"<image>./media/blank.png</image><desc>yes</desc></game>\r\n"
            b"  <game><path>./opaque.zip</path><name>Opaque Art</name>"
            b"<image>./media/opaque.png</image><desc>yes</desc></game>\r\n"
            b"  <game><path>./hideme.zip</path><name>ZZZ(notgame) Hidden Row</name>"
            b"<desc>yes</desc><hidden>true</hidden></game>\r\n"
            b"  <game><path>./no-such.zip</path><name>Dead Row</name>"
            b"<desc>yes</desc></game>\r\n"
            b"  <game><path>./wrong.7z</path><name>Bad Ext</name>"
            b"<desc>yes</desc></game>\r\n"
            b"</gameList>\r\n"
        )
        with open(os.path.join(nes, "gamelist.xml"), "wb") as f:
            f.write(gamelist_nes)
        with open(os.path.join(snes, "gamelist.xml"), "wb") as f:
            f.write(
                b"<gameList>\n"
                b"  <game><path>./sonic.zip</path><name>Sonic</name>"
                b"<desc>yes</desc></game>\n"
                b"</gameList>\n"
            )
        with open(os.path.join(half, "gamelist.backup.xml"), "wb") as f:
            f.write(b"<gameList></gameList>\n")
        with open(os.path.join(export, "custom-bad md.cfg"), "w", encoding="utf-8", newline="\n") as f:
            f.write("/roms/dos/Doom.dosz\n\n/roms/megadrive/Sonic & Knuckles.zip\n")

        settings_path = os.path.join(tmp, "es_settings.cfg")
        with open(settings_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(
                "<?xml version='1.0'?>\n<config>\n"
                "<string name=\"ThemeSet\" value=\"art-book-next\"/>\n"
                "<string name=\"SystemShown\" value=\"nes,dos,halfsys,atarijaguar\"/>\n"
                "</config>\n"
            )
        os.environ["JSM_ES_SYSTEMS"] = os.path.join(export, "es_systems.cfg")
        os.environ["JSM_ES_SETTINGS"] = settings_path

        index = library.load_index(app_dir, root)
        ctx = RunContext(root, index)
        ids = [row["id"] for row in ctx.rows]
        check("BOM+CRLF gamelist parses", "nes/A & B.zip" in ids, ids)

        amp = None
        for row in ctx.rows:
            if row["id"] == "nes/A & B.zip":
                amp = row
                break
        disk_hit = None
        for entry in os.listdir(nes):
            if _norm_key(entry) == _norm_key("A & B.zip"):
                disk_hit = entry
                break
        check("ampersand path unescaped", amp is not None)
        check("unescape then casefold matches disk",
              amp is not None and disk_hit is not None
              and _norm_key(os.path.basename(amp["id"])) == _norm_key(disk_hit),
              disk_hit)

        selected = [c["id"] for c in CHECKS]
        report, _path = run(root, app_dir, index, selected)

        dead = report["checks"]["dead-image"]["findings"]
        dead_kinds = sorted((item["kind"], item["id"]) for item in dead)
        check("dead-image splits missing vs 0-byte",
              ("dead-image-empty", "nes/emptyimg.zip") in dead_kinds
              and ("dead-image-missing", "nes/gone.zip") in dead_kinds,
              dead_kinds)

        nongame_ids = [item["id"] for item in report["checks"]["nongame"]["findings"]]
        check("ZZZ(notgame) found", "nes/nongame.zip" in nongame_ids, nongame_ids)
        check("hidden ZZZ(notgame) row not reported (already out of the menu)",
              "nes/hideme.zip" not in nongame_ids, nongame_ids)

        dups = report["checks"]["dup-title"]["findings"]
        check("two same-title rows in one system -> one dup-title",
              len(dups) == 1 and dups[0]["kind"] == "dup-title", dups)
        check("same title in two systems -> no extra dup-title",
              len(dups) == 1, dups)

        half_ids = [item["id"] for item in report["checks"]["gamelist-halfstate"]["findings"]]
        check("backup-only system dir is gamelist-halfstate",
              "halfsys" in half_ids, half_ids)

        sets = report["collections"]["sets"]
        check("custom-bad md.cfg is one set with verbatim lines",
              len(sets) == 1
              and sets[0]["name"] == "bad md"
              and sets[0]["source_file"] == "custom-bad md.cfg"
              and sets[0]["paths"] == [
                  "/roms/dos/Doom.dosz",
                  "/roms/megadrive/Sonic & Knuckles.zip",
              ],
              sets)

        raised = False
        try:
            _reject_zero_op({"findings": [], "examined": {}})
        except ValueError:
            raised = True
        check("zero findings with empty examined raises ValueError", raised)
        raised_sc = False
        try:
            _reject_zero_op({
                "findings": [],
                "examined": {
                    "systems": 0, "files": 0, "rows": 0, "shown": 0,
                    "per_system": {},
                },
            })
        except ValueError:
            raised_sc = True
        # an honestly-empty library is a valid "ok, 0 issues", never an error (audit item 7)
        check("all-zero examined counts are accepted by _reject_zero_op", not raised_sc)

        # -- audit 2026-09-12 follow-ups -------------------------------------------
        # a DOSBox Pure save (<Game>.pure.zip) whose .dosz is gone is an orphan
        pure_root = os.path.join(tmp, "pure", "roms")
        os.makedirs(os.path.join(pure_root, "dos"))
        for rel in ("Kept.dosz", "Kept.pure.zip", "Gone.pure.zip"):
            with open(os.path.join(pure_root, "dos", rel), "w") as f:
                f.write("x")
        pure_walk = walk_disk(pure_root, {"dos": {".dosz"}})

        class _Ctx(object):
            walk = pure_walk
            es_systems = ({"dos": {".dosz"}}, "fake")
        orphan_ids = [f["id"] for f in check_orphan_saves(_Ctx())["findings"]]
        check("DOSBox Pure save without its .dosz is an orphan; one with it is not",
              orphan_ids == ["dos/Gone.pure.zip"], orphan_ids)

        # a 5-digit run number is still a report: counted, pruned, never overwritten
        five_dir = os.path.join(tmp, "five", "reports")
        os.makedirs(five_dir)
        with open(os.path.join(five_dir, "health-10000.json"), "w") as f:
            f.write("{}")
        check("run 10000 counts toward the next run number", next_run_number(five_dir) == 10001)
        # a report name already taken (a concurrent run) is skipped, never overwritten
        with open(os.path.join(five_dir, "health-10001.json"), "w") as f:
            f.write("taken")
        p1, _ = _write_report(os.path.join(tmp, "five"), {"checks": {}, "errors": []})
        with open(os.path.join(five_dir, "health-10001.json")) as f:
            still = f.read()
        check("an existing report is never overwritten by the next run",
              os.path.basename(p1) == "health-10002.json" and still == "taken", p1)

        # the same collection in both collection folders is exported once
        coll_root = os.path.join(tmp, "coll")
        os.makedirs(os.path.join(coll_root, "_es-export"))
        with open(os.path.join(coll_root, "_es-export", "custom-best.cfg"), "w") as f:
            f.write("a\nb\n")

        class _CCtx(object):
            root = coll_root
        coll_report = {"sources": {}}
        _export_collections(_CCtx(), coll_report, None)
        names = [s["source_file"] for s in coll_report["collections"]["sets"]]
        check("collections carry an unreadable_dirs list and no duplicate names",
              names == ["custom-best.cfg"]
              and coll_report["collections"]["examined"]["unreadable_dirs"] == [], coll_report)

        prune_dir = os.path.join(tmp, "prune", "reports")
        os.makedirs(prune_dir)
        for n in range(1, 13):
            path = os.path.join(prune_dir, "health-%04d.json" % n)
            with open(path, "w", encoding="utf-8") as f:
                f.write("{}")
            if n <= 2:
                os.utime(path, (time.time() + 3600, time.time() + 3600))
            else:
                os.utime(path, (1, 1))
        pruned = _prune_reports(prune_dir)
        left = sorted(os.listdir(prune_dir))
        check("writing 12 reports leaves 10, lowest two gone regardless of mtimes",
              pruned == 2 and left == ["health-%04d.json" % n for n in range(3, 13)],
              (pruned, left))
        check("next counter is highest+1", next_run_number(prune_dir) == 13,
              next_run_number(prune_dir))

        check("activity-fields issue_count is 0",
              report["checks"]["activity-fields"]["issue_count"] == 0
              and report["checks"]["activity-fields"]["status"] == "ok",
              report["checks"]["activity-fields"])
        check("activity-fields examined is not empty",
              report["checks"]["activity-fields"]["examined"].get("gamelist_game_rows", 0) > 0)

        vis = report["checks"]["visibility"]
        vis_ids = [(item["kind"], item["id"]) for item in vis["findings"]]
        check("visibility status ok", vis["status"] == "ok", vis.get("status"))
        check("unlisted file two folders deep",
              ("unlisted-file", "nes/Library/Added/deep.zip") in vis_ids, vis_ids)
        disc_unlisted = [
            item for item in vis["findings"]
            if item["kind"] == "unlisted-file" and "Disc" in item["id"]
        ]
        check("m3u discs are not unlisted", disc_unlisted == [], disc_unlisted)
        check("dos Foo.pure.zip is save-listed-as-game",
              ("save-listed-as-game", "dos/Foo.pure.zip") in vis_ids, vis_ids)
        theme_hits = [item for item in vis["findings"] if "themes/" in item.get("id", "")]
        check("themes playlist is not a visibility finding", theme_hits == [], theme_hits)
        check("examined.systems is config-named folders that exist",
              vis["examined"].get("systems") == 5, vis["examined"])
        check("examined.dirs_ignored counts skipped top-level dirs",
              vis["examined"].get("dirs_ignored", 0) >= 1, vis["examined"])
        port_hits = [item for item in vis["findings"] if "ports/" in item.get("id", "")]
        check("ports is not a visibility finding", port_hits == [], port_hits)
        check("config-named ports is not a system",
              "ports" not in _system_dirs(root, accepted_extensions(root)[0]),
              _system_dirs(root, accepted_extensions(root)[0]))
        check("examined.dirs_ignored counts reserved ports",
              vis["examined"].get("dirs_ignored", 0) >= 3, vis["examined"])

        bare = os.path.join(tmp, "bare-root")
        os.makedirs(os.path.join(bare, "nes"))
        os.makedirs(os.path.join(bare, "themes"))
        with open(os.path.join(bare, "nes", "gamelist.xml"), "wb") as f:
            f.write(b"<gameList></gameList>\n")
        bare_sys = _system_dirs(bare, {})
        check("config-less: folder with gamelist.xml is a system",
              "nes" in bare_sys, bare_sys)
        check("config-less: themes is not a system",
              "themes" not in bare_sys, bare_sys)

        def _dup_fn(_ctx):
            return {
                "examined": {"n": 1},
                "findings": [
                    {"kind": "k", "id": "a"},
                    {"kind": "k", "id": "a"},
                    {"kind": "k", "id": "b"},
                ],
            }

        dup_report = {"errors": [], "checks": {}}
        _run_one({"id": "dup-test", "fn": _dup_fn}, ctx, dup_report, None)
        dup_findings = dup_report["checks"]["dup-test"]["findings"]
        check("wrapper de-dups the same (kind, id)",
              len(dup_findings) == 2
              and dup_report["checks"]["dup-test"]["issue_count"] == 2,
              dup_findings)

        drift = report["checks"]["extension-drift"]
        drift_ids = [(item["kind"], item["id"]) for item in drift["findings"]]
        check("jaguar .zip is ext-not-accepted",
              ("ext-not-accepted", "atarijaguar/.zip") in drift_ids, drift_ids)

        zero_ids = [item["id"] for item in report["checks"]["zero-byte"]["findings"]]
        check("0-byte game file is zero-byte", "nes/emptygame.zip" in zero_ids, zero_ids)

        orphan_ids = [item["id"] for item in report["checks"]["orphan-saves"]["findings"]]
        check("orphan .srm found", "nes/Lost.srm" in orphan_ids, orphan_ids)
        check("Bros.srm is companion of Bros.nes not Bros. 2.nes",
              "nes/Bros.srm" not in orphan_ids, orphan_ids)

        blank = report["checks"]["blank-picture"]
        blank_ids = [item["id"] for item in blank["findings"]]
        check("15/16 transparent png is blank-picture",
              "nes/blank.zip" in blank_ids, blank_ids)
        check("opaque png is not blank-picture",
              "nes/opaque.zip" not in blank_ids, blank_ids)
        check("CHECKS catalog order starts with visibility",
              CHECKS[0]["id"] == "visibility")

        sc = report["checks"]["system-counts"]
        sc_kinds = [(item["kind"], item["id"]) for item in sc["findings"]]
        nes_ps = (sc.get("examined") or {}).get("per_system", {}).get("nes") or {}
        pinned = {"files", "rows", "shown", "shown_unrowed", "hidden_rows"}
        check("system-counts status ok", sc.get("status") == "ok", sc.get("status"))
        check("system-counts nes pinned keys",
              pinned <= set(nes_ps), nes_ps)
        check("system-counts dead-row",
              ("dead-row", "nes/no-such.zip") in sc_kinds, sc_kinds)
        check("system-counts hidden row is counted, never a finding",
              nes_ps.get("hidden_rows") and "hidden" not in [k for k, _i in sc_kinds], (nes_ps, sc_kinds))
        check("system-counts ext-not-listed",
              ("ext-not-listed", "nes/wrong.7z") in sc_kinds, sc_kinds)
        check("system-counts system-unticked snes",
              ("system-unticked", "snes") in sc_kinds, sc_kinds)
        check("system-counts shown_unrowed counts unrowed files",
              nes_ps.get("shown_unrowed", 0) >= 1, nes_ps)
        check("system-counts hidden_rows",
              nes_ps.get("hidden_rows", 0) >= 1, nes_ps)
        snes_ps = (sc.get("examined") or {}).get("per_system", {}).get("snes") or {}
        check("system-counts snes shown is 0 when unticked",
              snes_ps.get("shown") == 0, snes_ps)

        ut = report["checks"]["unticked-systems"]
        ut_ids = [item["id"] for item in ut["findings"]]
        check("unticked-systems status ok", ut.get("status") == "ok", ut.get("status"))
        check("unticked-systems snes", "snes" in ut_ids, ut_ids)
        check("unticked-systems setting_read",
              ut.get("examined", {}).get("setting_read") == settings_path,
              ut.get("examined"))

        us = report["checks"]["union-space"]
        check("union-space skipped on this host",
              us.get("status") == "skipped"
              and "no union" in (us.get("examined") or {}).get("reason", ""),
              us)

        # ArkOS writes es_settings.cfg ROOTLESS - an <?xml?> declaration then
        # sibling elements, no wrapping root (device run 4, 2026-09-10).
        frag_path = os.path.join(tmp, "es_settings_fragment.cfg")
        with open(frag_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(
                '<?xml version="1.0"?>\n'
                '<string name="ThemeSet" value="art-book-next" />\n'
                '<bool name="ShowHiddenFiles" value="false" />\n'
                '<string name="SystemShown" value="nes,dos,halfsys,atarijaguar" />\n'
                '<string name="HiddenSystems" value="snes" />\n'
            )
        os.environ["JSM_ES_SETTINGS"] = frag_path
        frag_ctx = RunContext(root, index)
        frag_sc = check_system_counts(frag_ctx)
        frag_ut = check_unticked_systems(frag_ctx)
        frag_ps = frag_sc["examined"]["per_system"]
        check("unticked-systems runs on a rootless es_settings.cfg",
              frag_ut.get("status") != "skipped", frag_ut.get("examined"))
        check("unticked-systems snes from the rootless fixture",
              [item["id"] for item in frag_ut["findings"]] == ["snes"],
              frag_ut["findings"])
        check("system-counts system_ticked true from the rootless fixture",
              (frag_ps.get("nes") or {}).get("system_ticked") is True,
              frag_ps.get("nes"))
        check("system-counts system_ticked false from the rootless fixture",
              (frag_ps.get("snes") or {}).get("system_ticked") is False,
              frag_ps.get("snes"))

        bad_path = os.path.join(tmp, "es_settings_bad.cfg")
        with open(bad_path, "w", encoding="utf-8", newline="\n") as f:
            f.write('<?xml version="1.0"?>\n<string name="ThemeSet" value="x"\n')
        os.environ["JSM_ES_SETTINGS"] = bad_path
        bad_ut = check_unticked_systems(RunContext(root, index))
        check("unticked-systems names the parse error, never a bare skip",
              bad_ut.get("status") == "skipped"
              and "not parseable" in ((bad_ut.get("examined") or {}).get("reason") or ""),
              bad_ut.get("examined"))
    finally:
        if old_es_sys is None:
            os.environ.pop("JSM_ES_SYSTEMS", None)
        else:
            os.environ["JSM_ES_SYSTEMS"] = old_es_sys
        if old_es_set is None:
            os.environ.pop("JSM_ES_SETTINGS", None)
        else:
            os.environ["JSM_ES_SETTINGS"] = old_es_set
        if old_coll is None:
            os.environ.pop("JSM_COLLECTIONS_DIR", None)
        else:
            os.environ["JSM_COLLECTIONS_DIR"] = old_coll
        health_checks.MOUNTS_PATH = old_mounts
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    n_pass = sum(1 for _n, ok, _d in checks if ok)
    n_fail = sum(1 for _n, ok, _d in checks if not ok)
    for name, ok, detail in checks:
        if not ok:
            print("FAIL  %s  %r" % (name, detail))
    for needle in ("system-counts", "unticked-systems", "union-space"):
        n = sum(1 for name, ok, _d in checks if needle in name and ok)
        print("selftest fixture %s: %d passed" % (needle, n))
    print("selftest: %d passed, %d failed" % (n_pass, n_fail))
    return n_fail == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--app-dir", dest="app_dir",
                    default=os.path.dirname(os.path.abspath(__file__)))
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true")
    group.add_argument("--checks")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return 0 if _selftest() else 1
    if not args.root:
        ap.error("--root is required (unless --selftest)")

    if args.all:
        selected = [c["id"] for c in CHECKS]
    elif args.checks:
        selected = [p.strip() for p in args.checks.split(",") if p.strip()]
    else:
        selected = [c["id"] for c in CHECKS if c["default"]]

    index = library.load_index(args.app_dir, args.root)
    run(args.root, args.app_dir, index, selected, progress=_cli_progress)
    return 0


if __name__ == "__main__":
    sys.exit(main())
