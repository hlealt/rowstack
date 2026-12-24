#!/usr/bin/env python3
"""Two systemd changes that take waits off the R36H's start. Design: build/design.md, changes 4 and 6
(Issue r36h-loading-is-slow-at-power-on-and-when-entering-menus, owner form AC-2375). Run as root.

  oga-sleep  Drop-in /etc/systemd/system/oga_events.service.d/10-sleep-off-start.conf: ogage still starts
             3 s after its unit, but the unit counts as started at once, so multi-user.target no longer
             waits for the sleep.
  sd-early   arkos_sd.service: `After=multi-user.target` becomes `After=local-fs.target`, so the card
             daemon (which joins card 2, which Row Stack waits for) starts earlier. The unit file itself
             changes (systemd cannot remove an After= in a drop-in); the original is kept as
             arkos_sd.service.bak-bootunits at the first apply and never overwritten.

  boot_units.py                      dry run: the state of each change (stock, applied, other)
  boot_units.py --apply NAME         NAME is oga-sleep or sd-early
  boot_units.py --undo NAME
  boot_units.py --file-root DIR ...  work on the files under DIR instead of / (runs no systemctl)
  boot_units.py --selftest           the script's own tests, on temporary copies

After a change to the real system: the output of `systemd-analyze verify default.target` is taken once
before the change; then systemctl daemon-reload, `verify` on the unit, and `verify default.target` again. The
exit code of the boot-wide verify says nothing on systemd 242 (a cycle exits 0, the stock console exits 1), so
the text is read: it fails the change when it holds "ordering cycle" (any case) or a line that names the unit
and was not in the output before. A failure (or a time limit of 15 s reached, told as "could not verify", never
as a cycle) puts the unit back, reloads and verifies again; the last line says whether that second reload and
verify passed (exit 1) or failed (exit 2). A write or read error ends in a message saying which files were
created, changed or not changed, and a non-zero exit. An apply on a console whose output before the change
already reports an ordering cycle is refused, nothing changed (exit 1): verify could not tell a new cycle from
it. Nothing is restarted and nothing reboots: a change takes effect at the next boot. Anything that is neither stock nor applied (a unit that is not UTF-8, a key written
with spaces round `=` that adds to what the stock text holds) is refused, changing nothing. The dry run tells
when undo would be refused. An ArkOS update restores the stock units: run --apply again.
Exit codes:
  0  a dry run; the change already in the state asked (nothing changed); a change on --file-root; a change
     whose reload and verify passed; --selftest with every test passing.
  1  refused, nothing changed (a unit neither stock nor applied or unreadable, not root, the output before the
     change not taken or already reporting an ordering cycle); a write or read error (the message says which
     files changed); a change put back after a failed verify, the second reload and verify passing; an undo
     done whose verify then failed (the undo is kept); a --selftest test failing.
  2  COULD NOT PUT THE UNIT BACK after a failed verify (rollback by hand, below); the files put back but the
     second reload or verify failing; a command line argparse cannot read.
Python 3.7, stdlib only.
Rollback by hand (no script):  oga-sleep: rm /etc/systemd/system/oga_events.service.d/10-sleep-off-start.conf;
  sd-early: cp /etc/systemd/system/arkos_sd.service.bak-bootunits /etc/systemd/system/arkos_sd.service;
  then systemctl daemon-reload.
"""
import argparse
import collections
import contextlib
import errno
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

SYSTEMD = "/etc/systemd/system"
OGA_UNIT = SYSTEMD + "/oga_events.service"
OGA_DROPIN = OGA_UNIT + ".d/10-sleep-off-start.conf"
SD_UNIT = SYSTEMD + "/arkos_sd.service"
SD_BACKUP = SD_UNIT + ".bak-bootunits"
SD_OLD = "After=multi-user.target"
SD_NEW = "After=local-fs.target"


class Refused(Exception):
    """The change cannot be made (or undone) as asked: decided on what was read, before the write."""


def under(root, path):
    return os.path.join(root, path.lstrip("/"))


def read(path):
    """The file's text with line endings untouched, or None when it does not exist."""
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            return fh.read()
    except FileNotFoundError:
        return None
    except UnicodeDecodeError as e:
        raise Refused("%s is not valid UTF-8 (%s); this script does not read it" % (path, e))


def write_atomic(path, text, mode_from=None):
    """A NEW file renamed over the old one, never a rewrite in place (as boot_change.py does)."""
    tmp = path + ".tmp-bootunits"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        if mode_from:
            shutil.copymode(mode_from, tmp)
        else:
            os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


# ---- oga-sleep ----------------------------------------------------------------------------------

def oga_exec_command(unit_text):
    """The ExecStart= value of an oga_events unit that holds exactly what the drop-in assumes."""
    if unit_text is None:
        raise Refused("the unit file %s does not exist" % OGA_UNIT)
    if "\\\n" in unit_text:
        raise Refused("the unit uses line continuation, which this script does not read")
    lines = [line.strip() for line in unit_text.splitlines()]

    def keyed(key):  # systemd reads `Key = value` as `Key=value`: count both, accept only the stock text
        return [line for line in lines if re.match(key + r"\s*=", line)]

    pre, start, kinds = keyed("ExecStartPre"), keyed("ExecStart"), keyed("Type")
    if pre != ["ExecStartPre=/bin/sleep 3"]:
        raise Refused("need exactly one ExecStartPre=/bin/sleep 3 and no other ExecStartPre=; found %s" % pre)
    if len(start) != 1:
        raise Refused("need exactly one ExecStart=; found %d" % len(start))
    if kinds != ["Type=simple"]:
        raise Refused("need Type=simple; found %s" % (kinds or "no Type="))
    # Put inside a single-quoted sh -c string: only plain path characters, no quote, $, % or backslash.
    found = re.fullmatch(r"ExecStart=(/[A-Za-z0-9_./+-]*( [A-Za-z0-9_./=:+-]+)*)", start[0])
    if not found:
        raise Refused("need ExecStart= written without spaces round the =, with a plain path and plain "
                      "arguments; found %s" % start[0])
    return found.group(1)


def oga_dropin_text(command):
    return ("[Service]\nExecStartPre=\nExecStart=\n"
            "ExecStart=/bin/sh -c 'sleep 3; exec %s'\n" % command)


def oga_inspect(root):
    unit = read(under(root, OGA_UNIT))
    dropin = read(under(root, OGA_DROPIN))
    try:
        want = oga_dropin_text(oga_exec_command(unit))
    except Refused as e:
        return "other", "%s: %s" % ("the unit as found", e)
    if dropin == want:
        return "applied", "undo would remove %s (and its folder when empty)" % OGA_DROPIN
    if dropin is not None:
        return "other", "%s exists and differs from what apply writes (hand-edited, or the unit changed)" % OGA_DROPIN
    folder = under(root, os.path.dirname(OGA_DROPIN))
    foreign = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    if foreign:
        return "other", "%s holds other files, which could change ExecStart: %s" % (os.path.dirname(OGA_DROPIN), foreign)
    return "stock", "apply would write %s:\n%s" % (OGA_DROPIN, want.rstrip("\n"))


def oga_apply(root):
    path = under(root, OGA_DROPIN)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_atomic(path, oga_dropin_text(oga_exec_command(read(under(root, OGA_UNIT)))))
    return "wrote %s" % OGA_DROPIN


def oga_undo(root):
    path = under(root, OGA_DROPIN)
    os.remove(path)
    folder = os.path.dirname(path)
    if not os.listdir(folder):
        os.rmdir(folder)
    return "removed %s" % OGA_DROPIN


# ---- sd-early -----------------------------------------------------------------------------------

def sd_lines(text, target):
    """The After= lines for `target`, however they are spaced round the `=`."""
    bare = (l.rstrip("\r\n") for l in text.splitlines(True))
    return [l for l in bare if re.fullmatch(r"After\s*=\s*" + re.escape(target), l)]


def sd_edit(text, old, new):
    """The text with the one line `old` replaced by `new`, its line ending kept."""
    out = []
    for l in text.splitlines(True):
        bare = l.rstrip("\r\n")
        out.append(new + l[len(bare):] if bare == old else l)
    return "".join(out)


def sd_undo_plan(root):
    """The backup's text, which undo would restore; Refused when undo would not (the dry run asks too)."""
    kept = read(under(root, SD_BACKUP))
    if kept is None:
        raise Refused("the backup %s does not exist" % SD_BACKUP)
    if sd_edit(kept, SD_OLD, SD_NEW) != read(under(root, SD_UNIT)):
        raise Refused("the unit is not the backup with its After= line changed, so the backup is not its "
                      "original; restore by hand")
    return kept


def sd_inspect(root):
    text = read(under(root, SD_UNIT))
    if text is None:
        return "other", "the unit file %s does not exist" % SD_UNIT
    old, new = sd_lines(text, "multi-user.target"), sd_lines(text, "local-fs.target")
    if (old, new) == ([SD_OLD], []):
        backup = read(under(root, SD_BACKUP))
        keep = ("the backup %s is already there and identical" % SD_BACKUP if backup == text
                else "the backup %s would be created" % SD_BACKUP if backup is None
                else "REFUSED when run: the backup %s exists and differs from this unit" % SD_BACKUP)
        return "stock", "apply would change %s -> %s in %s;\n%s" % (SD_OLD, SD_NEW, SD_UNIT, keep)
    if (old, new) == ([], [SD_NEW]):
        try:
            sd_undo_plan(root)
            return "applied", "undo would restore %s from %s" % (SD_UNIT, SD_BACKUP)
        except Refused as e:
            return "applied", "undo would be REFUSED: %s" % e
    return "other", "%s holds %d After= line(s) for multi-user.target and %d for local-fs.target; need exactly " \
        "one of the two, written exactly as %s or %s" % (SD_UNIT, len(old), len(new), SD_OLD, SD_NEW)


def sd_apply(root):
    unit, backup = under(root, SD_UNIT), under(root, SD_BACKUP)
    text = read(unit)
    kept = read(backup)
    if kept is not None and kept != text:
        raise Refused("the backup %s exists and differs from the unit found; it is never overwritten. "
                      "If ArkOS changed the unit, check it, move the backup away, and run again" % SD_BACKUP)
    if kept is None:
        write_atomic(backup, text, mode_from=unit)
    write_atomic(unit, sd_edit(text, SD_OLD, SD_NEW), mode_from=unit)
    return "changed %s -> %s in %s; original kept as %s" % (SD_OLD, SD_NEW, SD_UNIT, SD_BACKUP)


def sd_undo(root):
    unit = under(root, SD_UNIT)
    write_atomic(unit, sd_undo_plan(root), mode_from=unit)
    return "restored %s from %s (the backup is kept)" % (SD_UNIT, SD_BACKUP)


Change = collections.namedtuple("Change", "name unit files inspect apply undo")  # files: all it may touch
CHANGES = {
    "oga-sleep": Change("oga-sleep", "oga_events.service", (os.path.dirname(OGA_DROPIN), OGA_DROPIN),
                        oga_inspect, oga_apply, oga_undo),
    "sd-early": Change("sd-early", "arkos_sd.service", (SD_UNIT, SD_BACKUP), sd_inspect, sd_apply, sd_undo),
}


# ---- the real system ----------------------------------------------------------------------------

# `systemd-analyze verify default.target` took 0.29 to 0.31 s on DUM (five runs, 24 Dec 2026): 15 s is 50 times
# that. daemon-reload was not measured (it changes state); its limit stays at the first build's 60 s.
VERIFY_LIMIT = 15
RELOAD_LIMIT = 60
OK, BAD, UNKNOWN = "ok", "bad", "unknown"  # a verify answer: fine, a problem found, or not able to say


def sh(cmd, limit):
    """(exit code, output); the exit code is None when the command could not run or hit its time limit."""
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, errors="replace", timeout=limit)
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return None, "%s: no answer within %d s (time limit reached)\n" % (" ".join(cmd), limit)
    except OSError as e:
        return None, "%s: %s\n" % (cmd[0], e)


def boot_snapshot(run=sh):
    """(taken, text): the output of `systemd-analyze verify default.target`. Its exit code says nothing on
    systemd 242 (a cycle exits 0, the stock console exits 1 for a missing man page), so only the text is kept."""
    rc, out = run(["systemd-analyze", "verify", "default.target"], VERIFY_LIMIT)
    return rc is not None, out


def has_cycle(out):
    """True when a verify output reports an ordering cycle (any case)."""
    return "ordering cycle" in out.lower()


def verify_findings(unit, out, before=""):
    """Why `out` counts against the change: an ordering cycle (any case), or a line naming the unit that
    `before` (the output taken before the change) does not hold. Other units' stock noise passes."""
    seen = set(before.splitlines())
    why = ["it reports an ordering cycle"] if has_cycle(out) else []
    new = [line for line in out.splitlines() if unit in line and line not in seen]
    return why + ["a new line names %s: %s" % (unit, line) for line in new]


def reload_and_verify(unit, before, run=sh):
    """daemon-reload, `verify` on the unit, then `verify default.target` against `before`: (state, text)."""
    rc, out = run(["systemctl", "daemon-reload"], RELOAD_LIMIT)
    if rc is None:
        return UNKNOWN, "could not verify: systemctl daemon-reload did not finish:\n%s" % out
    if rc:
        return BAD, "systemctl daemon-reload failed (%d):\n%s" % (rc, out)
    own_rc, own = run(["systemd-analyze", "verify", SYSTEMD + "/" + unit], VERIFY_LIMIT)
    boot_rc, boot = run(["systemd-analyze", "verify", "default.target"], VERIFY_LIMIT)
    shown = "systemd-analyze verify %s (exit %s):\n%s" % (unit, own_rc, own or "(no output)\n")
    shown += "systemd-analyze verify default.target (exit %s; the text is read, not the exit):\n%s" % (
        boot_rc, boot or "(no output)\n")
    if own_rc is None or boot_rc is None:
        return UNKNOWN, shown + "could not verify: a time limit was reached (%d s).\n" % VERIFY_LIMIT
    why = (["verify %s exits %d" % (unit, own_rc)] if own_rc else []) + verify_findings(unit, own) \
        + verify_findings(unit, boot, before)
    return (BAD, shown + "against the change: %s\n" % "; ".join(why)) if why else (OK, shown)


# What a run on the real system needs: snapshot() -> (taken, text) before the change; verify(unit, before).
Real = collections.namedtuple("Real", "snapshot verify")
REAL = Real(boot_snapshot, reload_and_verify)


# ---- running one change ---------------------------------------------------------------------------

def indent(text):
    return "".join("    " + line + "\n" for line in text.splitlines())


def look(change, root):
    """change.inspect; a file that cannot be read is the state `other`, told, not raised."""
    try:
        return change.inspect(root)
    except (Refused, OSError) as e:
        return "other", "cannot read: %s" % e


def held(change, root):
    """What each file the change may touch holds now: its bytes, "folder", or None when it is not there."""
    now = {}
    for path in change.files:
        full = under(root, path)
        try:
            if os.path.isdir(full):
                now[path] = "folder"
            else:
                with open(full, "rb") as fh:
                    now[path] = fh.read()
        except FileNotFoundError:
            now[path] = None
        except OSError:
            now[path] = "unreadable"
    return now


def what_changed(old, new):
    """One line: which files were created, changed or removed since `old`, and which were not changed."""
    made = [p for p in new if old[p] is None and new[p] is not None]
    gone = [p for p in new if old[p] is not None and new[p] is None]
    altered = [p for p in new if old[p] is not None and new[p] is not None and old[p] != new[p]]
    same = [p for p in new if old[p] == new[p]]
    parts = [label + ": " + ", ".join(paths) for label, paths in
             (("created", made), ("changed", altered), ("removed", gone)) if paths]
    return "; ".join(parts + (["not changed: " + ", ".join(same)] if same else [])) if parts else "nothing changed"


def run_change(change, action, root, real, say):
    """Dry run when action is None; else apply or undo. `real` is None on a file root. Exit code."""
    kind, msg = look(change, root)
    say("%s: %s\n%s" % (change.name, kind, indent(msg)))
    if action is None:
        return 0
    if kind == "other":
        say("%s: REFUSED, found neither stock nor applied; nothing changed." % change.name)
        return 1
    if kind == ("applied" if action == "apply" else "stock"):
        say("%s: already %s; nothing changed." % (change.name, kind))
        return 0
    before_boot = ""
    if real:
        taken, before_boot = real.snapshot()
        if not taken:
            say("%s: could not take the output of `systemd-analyze verify default.target` before the change "
                "(%s); REFUSED, nothing changed." % (change.name, before_boot.strip()))
            return 1
        if action == "apply" and has_cycle(before_boot):
            # a cycle already there would count against any change and could not be told from a new one
            say(indent(before_boot))
            say("%s: `systemd-analyze verify default.target` already reports an ordering cycle before any change "
                "(above), so a verify after the change could not tell whether it adds one; REFUSED, nothing "
                "changed. Find that cycle first." % change.name)
            return 1
    do, back = (change.apply, change.undo) if action == "apply" else (change.undo, change.apply)
    old = held(change, root)
    try:
        say("%s: %s" % (change.name, do(root)))
    except (Refused, OSError) as e:
        say("%s: %s, %s. daemon-reload and verify were not run; nothing was restarted." % (
            change.name, "REFUSED" if isinstance(e, Refused) else "FAILED (%s)" % e, what_changed(old, held(change, root))))
        return 1
    if real is None:
        say("%s: files only (--file-root); no systemctl was run." % change.name)
        return 0
    state, out = real.verify(change.unit, before_boot)
    say(indent(out))
    if state == OK:
        say("%s: %s done; takes effect at the next boot; nothing was restarted." % (change.name, action))
        return 0
    problem = "verify reported an error or an ordering cycle" if state == BAD else "could not verify"
    if action == "undo":
        say("%s: undone, but %s for the restored unit (above)." % (change.name, problem))
        return 1
    try:
        say("%s: %s" % (change.name, back(root)))
    except (Refused, OSError) as e:
        say("%s: COULD NOT PUT THE UNIT BACK (%s); do the rollback by hand (commands at the top of the script)." % (change.name, e))
        return 2
    state, out = real.verify(change.unit, before_boot)
    say(indent(out))
    if state == OK:
        say("%s: %s; the unit is back as it was, reloaded, and verify passes. Exit non-zero." % (change.name, problem))
        return 1
    say("%s: %s; the files are back as they were, but the reload or verify failed again (above): the running "
        "systemd may still hold the changed unit. Run systemctl daemon-reload and check by hand. Exit 2." % (
            change.name, problem))
    return 2


# ---- the script's own tests ---------------------------------------------------------------------

STOCK_OGA = (
    "[Unit]\nDescription=odroidgo2 evdev listener\nAfter=emulationstation.service\n\n"
    "[Service]\nExecStartPre=/bin/sleep 3\nExecStart=/usr/local/bin/ogage\nType=simple\nRestart=always\n"
    "RestartSec=1\n\n[Install]\nWantedBy=multi-user.target\n")
STOCK_SD = (
    "[Unit]\nDescription=ArkOs Dual SD\nAfter=multi-user.target\n\n"
    "[Service]\nType=simple\nExecStart=/usr/local/bin/arkos_sd_daemon.sh\nRestart=always\nUser=root\n\n"
    "[Install]\nWantedBy=multi-user.target\n")
DROPIN_TEXT = ("[Service]\nExecStartPre=\nExecStart=\n"
               "ExecStart=/bin/sh -c 'sleep 3; exec /usr/local/bin/ogage'\n")


@contextlib.contextmanager
def scratch(oga=STOCK_OGA, sd=STOCK_SD):
    """A temporary file root holding the two units; deleted when the test ends, pass or fail."""
    root = tempfile.mkdtemp(prefix="boot_units_selftest_")
    try:
        os.makedirs(under(root, SYSTEMD))
        for path, text in ((OGA_UNIT, oga), (SD_UNIT, sd)):
            if text is not None:
                with open(under(root, path), "w", newline="") as fh:
                    fh.write(text)
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def tree(root):
    """Every file and folder under root with its bytes: the whole state a change can touch."""
    found = {}
    for here, dirs, files in os.walk(root):
        for name in dirs:
            found[os.path.relpath(os.path.join(here, name), root) + "/"] = None
        for name in files:
            path = os.path.join(here, name)
            with open(path, "rb") as fh:
                found[os.path.relpath(path, root)] = fh.read()
    return found


def cli(root, *args):
    """main() on a file root: (exit code, everything it said)."""
    said = []
    code = main(["--file-root", root] + list(args), say=said.append)
    return code, "\n".join(said)


def expect(cond, what):
    if not cond:
        raise AssertionError(what)


def t_dry_run_on_stock():
    with scratch() as root:
        before = tree(root)
        code, out = cli(root)
        expect(code == 0, "dry run exit %d" % code)
        expect(out.count(": stock") == 2, "both changes should be stock:\n" + out)
        expect("10-sleep-off-start.conf" in out and "After=local-fs.target" in out, "no plan shown:\n" + out)
        expect(tree(root) == before, "a dry run changed files")


def t_oga_apply_twice_undo_twice():
    with scratch() as root:
        before = tree(root)
        expect(cli(root, "--apply", "oga-sleep")[0] == 0, "apply failed")
        t = tree(root)
        expect(t["etc/systemd/system/oga_events.service.d/10-sleep-off-start.conf"] == DROPIN_TEXT.encode(),
               "drop-in text wrong")
        expect(t["etc/systemd/system/oga_events.service"] == STOCK_OGA.encode(), "the unit itself changed")
        expect(not any("tmp-bootunits" in k for k in t), "temporary file left")
        code, out = cli(root, "--apply", "oga-sleep")
        expect(code == 0 and "already applied" in out and tree(root) == t, "second apply changed something")
        code, out = cli(root)
        expect(": applied" in out, "dry run does not see it applied:\n" + out)
        expect(cli(root, "--undo", "oga-sleep")[0] == 0, "undo failed")
        expect(tree(root) == before, "after undo the files are not byte for byte the stock ones")
        code, out = cli(root, "--undo", "oga-sleep")
        expect(code == 0 and "already stock" in out and tree(root) == before, "second undo changed something")


def t_oga_path_comes_from_the_unit():
    with scratch(oga=STOCK_OGA.replace("/usr/local/bin/ogage", "/opt/bin/ogage2 -q")) as root:
        expect(cli(root, "--apply", "oga-sleep")[0] == 0, "apply failed")
        with open(under(root, OGA_DROPIN)) as fh:
            expect("exec /opt/bin/ogage2 -q'" in fh.read(), "ExecStart path not taken from the unit")


def t_oga_refusals():
    two_start = STOCK_OGA.replace("Type=simple\n", "Type=simple\nExecStart=/bin/true\n")
    no_sleep = STOCK_OGA.replace("ExecStartPre=/bin/sleep 3\n", "")
    other_pre = STOCK_OGA.replace("ExecStartPre=/bin/sleep 3\n", "ExecStartPre=/bin/sleep 3\nExecStartPre=/bin/true\n")
    sleep_5 = STOCK_OGA.replace("sleep 3", "sleep 5")
    forking = STOCK_OGA.replace("Type=simple", "Type=forking")
    quoted = STOCK_OGA.replace("/usr/local/bin/ogage", "/usr/local/bin/og'age")
    cases = {"two ExecStart": two_start, "no sleep": no_sleep, "another ExecStartPre": other_pre,
             "sleep 5": sleep_5, "Type=forking": forking, "quote in the path": quoted,
             "no unit file": None}
    for why, text in cases.items():
        with scratch(oga=text) as root:
            before = tree(root)
            code, out = cli(root, "--apply", "oga-sleep")
            expect(code != 0 and "REFUSED" in out, "%s: not refused (exit %d):\n%s" % (why, code, out))
            expect(tree(root) == before, "%s: files changed by a refusal" % why)


def t_oga_hand_edited_dropin():
    with scratch() as root:
        os.makedirs(os.path.dirname(under(root, OGA_DROPIN)))
        with open(under(root, OGA_DROPIN), "w") as fh:
            fh.write(DROPIN_TEXT.replace("sleep 3", "sleep 1"))
        before = tree(root)
        for action in ("--apply", "--undo"):
            code, out = cli(root, action, "oga-sleep")
            expect(code != 0 and "REFUSED" in out, "hand-edited drop-in, %s: exit %d:\n%s" % (action, code, out))
            expect(tree(root) == before, "hand-edited drop-in changed by " + action)
    with scratch() as root:  # another drop-in file beside ours: unknown, so refused, and undo keeps its folder
        other = under(root, OGA_UNIT + ".d/20-other.conf")
        os.makedirs(os.path.dirname(other))
        with open(other, "w") as fh:
            fh.write("[Service]\nRestart=no\n")
        code, out = cli(root, "--apply", "oga-sleep")
        expect(code != 0 and "20-other.conf" in out, "a foreign drop-in was not refused:\n" + out)


def t_sd_apply_twice_undo_twice():
    with scratch() as root:
        expect(cli(root, "--apply", "sd-early")[0] == 0, "apply failed")
        t = tree(root)
        expect(t["etc/systemd/system/arkos_sd.service"] == STOCK_SD.replace(SD_OLD, SD_NEW).encode(),
               "unit text wrong")
        expect(t["etc/systemd/system/arkos_sd.service.bak-bootunits"] == STOCK_SD.encode(), "backup wrong")
        expect(not any("tmp-bootunits" in k for k in t), "temporary file left")
        code, out = cli(root, "--apply", "sd-early")
        expect(code == 0 and "already applied" in out and tree(root) == t, "second apply changed something")
        expect(cli(root, "--undo", "sd-early")[0] == 0, "undo failed")
        t2 = tree(root)
        expect(t2["etc/systemd/system/arkos_sd.service"] == STOCK_SD.encode(), "undo is not byte for byte stock")
        expect("etc/systemd/system/arkos_sd.service.bak-bootunits" in t2, "undo removed the backup")
        code, out = cli(root, "--undo", "sd-early")
        expect(code == 0 and "already stock" in out and tree(root) == t2, "second undo changed something")
        expect(cli(root, "--apply", "sd-early")[0] == 0, "apply after undo failed")
        expect(tree(root) == t, "apply after undo is not the first apply's result")


def t_sd_backup_never_overwritten():
    with scratch() as root:
        cli(root, "--apply", "sd-early")
        cli(root, "--undo", "sd-early")
        backup = under(root, SD_BACKUP)
        with open(backup, "rb") as fh:
            kept = fh.read()
        with open(under(root, SD_UNIT), "a") as fh:  # the stock unit changed after the backup was taken
            fh.write("# a later ArkOS comment\n")
        before = tree(root)
        code, out = cli(root, "--apply", "sd-early")
        expect(code != 0 and "REFUSED" in out and "backup" in out, "stale backup not refused:\n" + out)
        expect(tree(root) == before, "a refused apply changed files")
        with open(backup, "rb") as fh:
            expect(fh.read() == kept, "the backup was overwritten")


def t_sd_refusals():
    cases = {"another After=": STOCK_SD.replace(SD_OLD, "After=network.target"),
             "After= twice": STOCK_SD.replace(SD_OLD + "\n", SD_OLD + "\n" + SD_OLD + "\n"),
             "no After= at all": STOCK_SD.replace(SD_OLD + "\n", ""),
             "both lines": STOCK_SD.replace(SD_OLD, SD_OLD + "\n" + SD_NEW),
             "no unit file": None}
    for why, text in cases.items():
        with scratch(sd=text) as root:
            before = tree(root)
            code, out = cli(root, "--apply", "sd-early")
            expect(code != 0 and "REFUSED" in out, "%s: not refused (exit %d):\n%s" % (why, code, out))
            expect(tree(root) == before, "%s: files changed by a refusal" % why)
    with scratch() as root:  # applied, but the backup is not the unit's original: undo must not restore it
        cli(root, "--apply", "sd-early")
        with open(under(root, SD_BACKUP), "a") as fh:
            fh.write("# edited backup\n")
        before = tree(root)
        code, out = cli(root, "--undo", "sd-early")
        expect(code != 0 and "REFUSED" in out and tree(root) == before, "undo with a bad backup:\n" + out)
    with scratch() as root:  # applied, no backup at all
        cli(root, "--apply", "sd-early")
        os.remove(under(root, SD_BACKUP))
        code, out = cli(root, "--undo", "sd-early")
        expect(code != 0 and "REFUSED" in out, "undo without a backup:\n" + out)


def t_crlf_unit_kept():
    crlf = STOCK_SD.replace("\n", "\r\n")
    with scratch(sd=crlf) as root:
        cli(root, "--apply", "sd-early")
        expect(tree(root)["etc/systemd/system/arkos_sd.service"] == crlf.replace(SD_OLD, SD_NEW).encode(),
               "CRLF unit not edited line for line")
        cli(root, "--undo", "sd-early")
        expect(tree(root)["etc/systemd/system/arkos_sd.service"] == crlf.encode(), "CRLF unit not restored")


def fake_real(states, before_ok=True):
    """A Real whose verify answers `states` in turn (the second answer follows a rollback); and its calls."""
    calls = []

    def verify(unit, base):
        calls.append(unit)
        return states[min(len(calls), len(states)) - 1], "verify output %d\n" % len(calls)

    return Real(lambda: (before_ok, "before\n"), verify), calls


def fake_run(replies):
    """A stand-in for sh(): `replies` maps daemon-reload, a unit name or default.target to (rc, text);
    rc None is a time limit reached."""
    def run(cmd, limit):
        return replies[cmd[-1].rsplit("/", 1)[-1]]
    return run


NOISE = ("File /lib/systemd/system/systemd-udevd.service:26 configures an IP firewall (IPAddressDeny=any)\n"
         "/etc/systemd/system/firstboot.service:1: Assignment outside of section. Ignoring.\n"
         "graphical.target: Command 'man systemd.special(7)' failed with code 1\n")
OGA = "oga_events.service"


def t_boot_verify_reads_the_text():
    clean = {"daemon-reload": (0, ""), OGA: (0, ""), "default.target": (1, NOISE)}
    named = "/etc/systemd/system/oga_events.service.d/10-sleep-off-start.conf:2: Unknown key name 'X'\n"
    cases = [  # (what, replies, the output before, the expected state)
        ("clean", clean, NOISE, OK),
        ("stock noise only, exit 1", clean, NOISE, OK),
        ("a cycle, exit 0", dict(clean, **{"default.target": (0, NOISE + "Found ordering cycle on a.service/start\n")}),
         NOISE, BAD),
        ("a cycle in other case", dict(clean, **{"default.target": (1, NOISE + "systemd[1]: ORDERING Cycle found\n")}),
         NOISE, BAD),
        ("a new line naming the unit", dict(clean, **{"default.target": (1, NOISE + named)}), NOISE, BAD),
        ("a line naming the unit that was there before", dict(clean, **{"default.target": (1, NOISE + named)}),
         NOISE + named, OK),
        ("a new line naming another unit", dict(clean, **{"default.target": (1, NOISE + "other.service:1: odd\n")}),
         NOISE, OK),
        ("the unit's own verify fails", dict(clean, **{OGA: (1, "x\n")}), NOISE, BAD),
        ("time limit on default.target", dict(clean, **{"default.target": (None, "timed out\n")}), NOISE, UNKNOWN),
        ("time limit on the unit's verify", dict(clean, **{OGA: (None, "timed out\n")}), NOISE, UNKNOWN),
        ("time limit on the reload", dict(clean, **{"daemon-reload": (None, "timed out\n")}), NOISE, UNKNOWN),
    ]
    for what, replies, before, want in cases:
        state, out = reload_and_verify(OGA, before, fake_run(replies))
        expect(state == want, "%s: state %r, wanted %r:\n%s" % (what, state, want, out))
    ok, text = boot_snapshot(fake_run({"default.target": (None, "timed out\n")}))
    expect(not ok, "a snapshot that timed out was taken as taken")
    ok, text = boot_snapshot(fake_run({"default.target": (1, NOISE)}))
    expect(ok and text == NOISE, "the snapshot is not the output")


def t_boot_cycle_with_exit_0_puts_the_unit_back():
    for name, unit in (("oga-sleep", OGA), ("sd-early", "arkos_sd.service")):
        with scratch() as root:
            before = tree(root)
            cyc = {"daemon-reload": (0, ""), unit: (0, ""), "default.target": (1, NOISE)}
            seen = []

            def in_place():  # the drop-in is there, or the unit holds the new After=
                return os.path.exists(under(root, OGA_DROPIN)) or SD_NEW in read(under(root, SD_UNIT))

            def run(cmd, limit):  # the cycle is there only while the change is in place
                if cmd[-1].endswith("default.target") and in_place():
                    seen.append(1)
                    return 0, NOISE + "Found ordering cycle on a.service/start\n"
                return cyc[cmd[-1].rsplit("/", 1)[-1]]

            said = []
            real = Real(lambda: boot_snapshot(run), lambda u, b: reload_and_verify(u, b, run))
            code = run_change(CHANGES[name], "apply", root, real, said.append)
            expect(seen and code == 1, "%s: exit %d with a cycle printed at exit 0" % (name, code))
            expect(tree(root)["etc/systemd/system/" + unit] == (STOCK_OGA if name == "oga-sleep" else STOCK_SD).encode(),
                   "%s: the unit was not put back" % name)
            expect("verify passes" in said[-1], "%s: last line: %s" % (name, said[-1]))


def t_boot_time_limit_is_could_not_verify():
    with scratch() as root:
        before = tree(root)
        replies = {"daemon-reload": (0, ""), OGA: (0, ""), "default.target": (None, "timed out after 15 s\n")}

        def run(cmd, limit):  # no limit hit before the change; the limit is hit after it
            if cmd[-1].endswith("default.target") and tree(root) == before:
                return 1, NOISE
            return replies[cmd[-1].rsplit("/", 1)[-1]]

        said = []
        real = Real(lambda: boot_snapshot(run), lambda u, b: reload_and_verify(u, b, run))
        code = run_change(CHANGES["oga-sleep"], "apply", root, real, said.append)
        text = "\n".join(said)
        expect(code == 1 and tree(root) == before, "exit %d; the unit is not back" % code)
        expect("could not verify" in text.lower() and "cycle" not in text.lower(),
               "a time limit was not reported as could not verify, or was called a cycle:\n" + text)


def t_no_snapshot_no_change():
    with scratch() as root:
        before = tree(root)
        said = []
        real, calls = fake_real([OK], before_ok=False)
        code = run_change(CHANGES["oga-sleep"], "apply", root, real, said.append)
        expect(code != 0 and tree(root) == before and not calls, "a change was made without the output before it")
        expect("nothing changed" in "\n".join(said), "the refusal does not say nothing changed")


def t_a_cycle_before_the_change_changes_nothing():
    cycle = NOISE + "Found ordering cycle on local-fs.target/start\n"
    for name, unit in (("oga-sleep", OGA), ("sd-early", "arkos_sd.service")):
        with scratch() as root:
            before, calls, said = tree(root), [], []

            def run(cmd, limit):  # the cycle is on this console before any change, and stays
                calls.append(cmd[-1])
                return {"daemon-reload": (0, ""), unit: (0, ""), "default.target": (0, cycle)}[cmd[-1].rsplit("/", 1)[-1]]

            real = Real(lambda: boot_snapshot(run), lambda u, b: reload_and_verify(u, b, run))
            code = run_change(CHANGES[name], "apply", root, real, said.append)
            text = "\n".join(said)
            expect(code == 1 and tree(root) == before, "%s: exit %d; files changed: %s" % (name, code, tree(root) != before))
            expect(calls == ["default.target"], "%s: reload or verify ran after the snapshot: %r" % (name, calls))
            expect("ordering cycle" in text and "nothing changed" in said[-1] and "hold the changed unit" not in text,
                   "%s: the refusal does not say why, or misleads:\n%s" % (name, text))


def t_rollback_last_line_uses_the_second_verify():
    for second in (BAD, UNKNOWN):
        for name in CHANGES:
            with scratch() as root:
                before = tree(root)
                real, calls = fake_real([BAD, second])
                said = []
                code = run_change(CHANGES[name], "apply", root, real, said.append)
                last = said[-1]
                expect(code == 2, "%s/%s: exit %d when the second verify failed" % (name, second, code))
                expect(len(calls) == 2, "%s: %d verifies" % (name, len(calls)))
                expect("files are back" in last and "reload or verify failed" in last,
                       "%s/%s: the last line is not the truth:\n%s" % (name, second, last))
                expect("verify passes" not in last and "reloaded and verified" not in last,
                       "%s: false claim:\n%s" % (name, last))
                if name == "oga-sleep":
                    expect(tree(root) == before, "the files are not back")


def t_verify_failure_puts_the_unit_back():
    for name in CHANGES:
        for first in (BAD, UNKNOWN):
            with scratch() as root:
                before = tree(root)
                real, calls = fake_real([first, OK])
                said = []
                code = run_change(CHANGES[name], "apply", root, real, said.append)
                expect(code == 1, "%s: exit %d after a failed verify" % (name, code))
                expect(len(calls) == 2, "%s: no second reload after the rollback" % name)
                expect("back as it was" in said[-1] and "verify passes" in said[-1],
                       "%s: the last line: %s" % (name, said[-1]))
                after = tree(root)
                if name == "oga-sleep":  # the drop-in and its folder are gone: the tree is the stock one
                    expect(after == before, "oga-sleep: the unit was not put back")
                else:  # the unit is byte for byte stock again; the backup is kept
                    expect(after["etc/systemd/system/arkos_sd.service"] == STOCK_SD.encode(),
                           "sd-early: the unit was not put back")
                    expect(after["etc/systemd/system/arkos_sd.service.bak-bootunits"] == STOCK_SD.encode(),
                           "sd-early: the backup is gone")


def t_verify_ok_keeps_the_change():
    with scratch() as root:
        said = []
        real, calls = fake_real([OK])
        code = run_change(CHANGES["oga-sleep"], "apply", root, real, said.append)
        expect(code == 0 and os.path.exists(under(root, OGA_DROPIN)), "a passing verify undid the change")
        expect("next boot" in "\n".join(said), "the next-boot note is missing")


def t_spaces_round_equals_are_counted():
    start = "Type=simple\n"
    oga = {"a second ExecStart written with spaces": STOCK_OGA.replace(start, start + "ExecStart = /x\n"),
           "a second ExecStartPre written with spaces": STOCK_OGA.replace(start, start + "ExecStartPre = /bin/true\n"),
           "the sleep written with spaces": STOCK_OGA.replace("ExecStartPre=", "ExecStartPre = "),
           "ExecStart written with spaces": STOCK_OGA.replace("ExecStart=", "ExecStart = "),
           "Type written with spaces": STOCK_OGA.replace("Type=", "Type = ")}
    sd = {"a second After written with spaces": STOCK_SD.replace(SD_OLD + "\n", SD_OLD + "\nAfter = multi-user.target\n"),
          "After written with spaces only": STOCK_SD.replace(SD_OLD, "After = multi-user.target")}
    for name, cases in (("oga-sleep", oga), ("sd-early", sd)):
        for why, text in cases.items():
            with scratch(**{"oga" if name == "oga-sleep" else "sd": text}) as root:
                before = tree(root)
                code, out = cli(root, "--apply", name)
                expect(code != 0 and "REFUSED" in out, "%s: not refused (exit %d):\n%s" % (why, code, out))
                expect(tree(root) == before, "%s: files changed by a refusal" % why)


def t_a_unit_that_is_not_utf8():
    for name, path, stock in (("oga-sleep", OGA_UNIT, STOCK_OGA), ("sd-early", SD_UNIT, STOCK_SD)):
        with scratch() as root:
            with open(under(root, path), "ab") as fh:
                fh.write(b"# \xff\n")
            before = tree(root)
            code, out = cli(root)  # the dry run goes on to the other change
            expect(code == 0 and "UTF-8" in out and out.count(": other") == 1 and out.count(": stock") == 1,
                   "%s: the dry run:\n%s" % (name, out))
            code, out = cli(root, "--apply", name)
            expect(code != 0 and "UTF-8" in out and "nothing changed" in out, "%s: apply (exit %d):\n%s" % (name, code, out))
            expect(tree(root) == before, "%s: files changed" % name)


@contextlib.contextmanager
def replace_fails_for(path):
    """os.replace raises OSError when its target is `path`; every other call goes through, so tests that
    run at the same time are not affected (their paths differ). Used by one test only."""
    real = os.replace

    def replace(src, dst, *args, **kwargs):
        if dst == path:
            raise OSError(errno.EIO, "injected: the rename failed", dst)
        return real(src, dst, *args, **kwargs)

    os.replace = replace
    try:
        yield
    finally:
        os.replace = real


def t_a_write_error_is_told_not_raised():
    with scratch() as root:  # sd-early: the backup is written, then the rename of the unit fails
        unit = under(root, SD_UNIT)
        before = tree(root)
        real, calls = fake_real([OK])
        said = []
        with replace_fails_for(unit):
            code = run_change(CHANGES["sd-early"], "apply", root, real, said.append)
        text = "\n".join(said)
        t = tree(root)
        expect(code != 0, "exit 0 after a write error")
        expect(t["etc/systemd/system/arkos_sd.service"] == STOCK_SD.encode() and not any("tmp-bootunits" in k for k in t),
               "the unit is not stock or a temporary file is left")
        expect(t["etc/systemd/system/arkos_sd.service.bak-bootunits"] == STOCK_SD.encode(), "the backup was not written")
        expect("FAILED" in text and "created" in text and "arkos_sd.service.bak-bootunits" in text
               and "not changed" in text and "daemon-reload and verify were not run" in text, "the message does not say what was done:\n" + text)
        expect(not calls, "verify ran after a write error")
        expect(cli(root, "--apply", "sd-early")[0] == 0, "apply after the error did not work")
    with scratch() as root:  # oga-sleep: the rename of the drop-in fails; the new folder is told
        said = []
        with replace_fails_for(under(root, OGA_DROPIN)):
            code = run_change(CHANGES["oga-sleep"], "apply", root, None, said.append)
        text = "\n".join(said)
        expect(code != 0 and "FAILED" in text and "10-sleep-off-start.conf" in text and "not changed" in text,
               "oga-sleep write error (exit %d):\n%s" % (code, text))
        expect(not os.path.exists(under(root, OGA_DROPIN)), "a drop-in was left")


def t_sd_dry_run_tells_the_truth_about_undo():
    with scratch() as root:
        cli(root, "--apply", "sd-early")
        code, out = cli(root)
        expect("undo would restore" in out and "REFUSED" not in out, "intact backup:\n" + out)
        with open(under(root, SD_BACKUP), "a") as fh:
            fh.write("# edited backup\n")
        code, out = cli(root)
        expect("undo would restore" not in out and "undo would be REFUSED" in out, "edited backup:\n" + out)
        expect(cli(root, "--undo", "sd-early")[0] != 0, "undo was not refused")
        os.remove(under(root, SD_BACKUP))
        code, out = cli(root)
        expect("undo would restore" not in out and "undo would be REFUSED" in out and "does not exist" in out,
               "no backup:\n" + out)


def t_real_system_needs_root():
    if os.geteuid() == 0:
        return  # as root this would touch the real units; the guard is checked only where it cannot
    said = []
    code = main(["--apply", "oga-sleep"], say=said.append)
    expect(code != 0 and "root" in "\n".join(said), "a non-root apply of the real units was not refused")


def t_bad_arguments():
    for argv in (["--apply", "nope"], ["--apply", "oga-sleep", "--undo", "sd-early"], ["--file-root"]):
        try:
            with contextlib.redirect_stderr(io.StringIO()):  # argparse prints its usage there
                main(argv, say=lambda text: None)
        except SystemExit as e:
            expect(e.code not in (0, None), "%s: exit %r" % (argv, e.code))
        else:
            raise AssertionError("%s: accepted" % argv)


TESTS = [t for name, t in sorted(globals().items()) if name.startswith("t_") and callable(t)]


def selftest(say):
    def one(test):
        try:
            test()
            return test.__name__, None
        except Exception as e:  # a failed test must be reported, not stop the others
            return test.__name__, "%s: %s" % (type(e).__name__, e)

    with ThreadPoolExecutor(max_workers=4) as pool:  # each test makes its own file root
        results = list(pool.map(one, TESTS))
    for name, err in results:
        say("%s %s%s" % ("ok  " if err is None else "FAIL", name, "" if err is None else "\n    " + err))
    failed = sum(1 for _, err in results if err)
    say("selftest: %d tests, %d failed" % (len(results), failed))
    return 1 if failed else 0


# ---- command line -------------------------------------------------------------------------------

def main(argv=None, say=print):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 epilog="Without --apply, --undo or --selftest: a dry run that changes nothing.")
    what = ap.add_mutually_exclusive_group()
    what.add_argument("--apply", metavar="NAME", choices=sorted(CHANGES), help="oga-sleep or sd-early")
    what.add_argument("--undo", metavar="NAME", choices=sorted(CHANGES), help="oga-sleep or sd-early")
    what.add_argument("--selftest", action="store_true", help="run the script's tests on temporary copies")
    ap.add_argument("--file-root", metavar="DIR", help="work on the files under DIR instead of / (no systemctl)")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest(say)
    root = args.file_root or "/"
    action = "apply" if args.apply else "undo" if args.undo else None
    if action and not args.file_root and os.geteuid() != 0:
        say("REFUSED: changing the real units needs root (run with sudo); nothing changed.")
        return 1
    real = None if args.file_root else REAL
    todo = [CHANGES[args.apply or args.undo]] if action else list(CHANGES.values())
    return max(run_change(c, action, root, real, say) for c in todo)


if __name__ == "__main__":
    sys.exit(main())
