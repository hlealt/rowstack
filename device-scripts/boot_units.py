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

After a change to the real system: systemctl daemon-reload, then systemd-analyze verify on the unit; an
ordering cycle or an error for that unit puts the unit back, reloads, and exits non-zero. Nothing is
restarted and nothing reboots: a change takes effect at the next boot. Anything that is neither stock nor
applied is refused, changing nothing. An ArkOS update restores the stock units: run --apply again.
Python 3.7, stdlib only.
Rollback by hand (no script):  oga-sleep: rm /etc/systemd/system/oga_events.service.d/10-sleep-off-start.conf;
  sd-early: cp /etc/systemd/system/arkos_sd.service.bak-bootunits /etc/systemd/system/arkos_sd.service;
  then systemctl daemon-reload.
"""
import argparse
import collections
import contextlib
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
    """The change cannot be made (or undone) as asked; nothing was written."""


def under(root, path):
    return os.path.join(root, path.lstrip("/"))


def read(path):
    """The file's text with line endings untouched, or None when it does not exist."""
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            return fh.read()
    except FileNotFoundError:
        return None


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
    pre = [line for line in lines if line.startswith("ExecStartPre=")]
    start = [line for line in lines if line.startswith("ExecStart=")]
    kinds = [line for line in lines if line.startswith("Type=")]
    if pre != ["ExecStartPre=/bin/sleep 3"]:
        raise Refused("need exactly one ExecStartPre=/bin/sleep 3 and no other ExecStartPre=; found %s" % pre)
    if len(start) != 1:
        raise Refused("need exactly one ExecStart=; found %d" % len(start))
    if kinds != ["Type=simple"]:
        raise Refused("need Type=simple; found %s" % (kinds or "no Type="))
    command = start[0][len("ExecStart="):]
    # Put inside a single-quoted sh -c string: only plain path characters, no quote, $, % or backslash.
    if not re.fullmatch(r"/[A-Za-z0-9_./+-]*( [A-Za-z0-9_./=:+-]+)*", command):
        raise Refused("ExecStart= is not a plain path with plain arguments: %s" % command)
    return command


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

def sd_count(text, line):
    return [l.rstrip("\r\n") for l in text.splitlines(True)].count(line)


def sd_edit(text, old, new):
    """The text with the one line `old` replaced by `new`, its line ending kept."""
    out = []
    for l in text.splitlines(True):
        bare = l.rstrip("\r\n")
        out.append(new + l[len(bare):] if bare == old else l)
    return "".join(out)


def sd_inspect(root):
    text = read(under(root, SD_UNIT))
    if text is None:
        return "other", "the unit file %s does not exist" % SD_UNIT
    old, new = sd_count(text, SD_OLD), sd_count(text, SD_NEW)
    if (old, new) == (1, 0):
        backup = read(under(root, SD_BACKUP))
        keep = ("the backup %s is already there and identical" % SD_BACKUP if backup == text
                else "the backup %s would be created" % SD_BACKUP if backup is None
                else "REFUSED when run: the backup %s exists and differs from this unit" % SD_BACKUP)
        return "stock", "apply would change %s -> %s in %s;\n%s" % (SD_OLD, SD_NEW, SD_UNIT, keep)
    if (old, new) == (0, 1):
        return "applied", "undo would restore %s from %s" % (SD_UNIT, SD_BACKUP)
    return "other", "%s holds %s %d time(s) and %s %d time(s); need exactly one of the two" % (
        SD_UNIT, SD_OLD, old, SD_NEW, new)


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
    unit, backup = under(root, SD_UNIT), under(root, SD_BACKUP)
    kept = read(backup)
    if kept is None:
        raise Refused("the backup %s does not exist" % SD_BACKUP)
    if sd_edit(kept, SD_OLD, SD_NEW) != read(unit):
        raise Refused("the unit is not the backup with its After= line changed, so the backup is not its "
                      "original; restore by hand")
    write_atomic(unit, kept, mode_from=unit)
    return "restored %s from %s (the backup is kept)" % (SD_UNIT, SD_BACKUP)


Change = collections.namedtuple("Change", "name unit inspect apply undo")
CHANGES = {
    "oga-sleep": Change("oga-sleep", "oga_events.service", oga_inspect, oga_apply, oga_undo),
    "sd-early": Change("sd-early", "arkos_sd.service", sd_inspect, sd_apply, sd_undo),
}


# ---- the real system ----------------------------------------------------------------------------

def sh(cmd):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=60)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, "%s: %s\n" % (cmd[0], e)


def reload_and_verify(unit):
    """daemon-reload, then systemd-analyze verify on the unit: (ok, the output to show)."""
    rc, out = sh(["systemctl", "daemon-reload"])
    if rc:
        return False, "systemctl daemon-reload failed (%d):\n%s" % (rc, out)
    rc, out = sh(["systemd-analyze", "verify", SYSTEMD + "/" + unit])
    # Other units' own warnings are printed too (DUM's stock output has three): only an ordering cycle,
    # a non-zero exit or a line naming this unit counts against the change.
    bad = rc != 0 or "ordering cycle" in out.lower() or any(unit in line for line in out.splitlines())
    return (not bad), "systemd-analyze verify %s (exit %d):\n%s" % (unit, rc, out or "(no output)\n")


# ---- running one change ---------------------------------------------------------------------------

def indent(text):
    return "".join("    " + line + "\n" for line in text.splitlines())


def run_change(change, action, root, verify, say):
    """Dry run when action is None; else apply or undo. `verify` is None on a file root. Exit code."""
    kind, msg = change.inspect(root)
    say("%s: %s\n%s" % (change.name, kind, indent(msg)))
    if action is None:
        return 0
    if kind == "other":
        say("%s: REFUSED, found neither stock nor applied; nothing changed." % change.name)
        return 1
    if kind == ("applied" if action == "apply" else "stock"):
        say("%s: already %s; nothing changed." % (change.name, kind))
        return 0
    do, back = (change.apply, change.undo) if action == "apply" else (change.undo, change.apply)
    try:
        say("%s: %s" % (change.name, do(root)))
    except Refused as e:
        say("%s: REFUSED, %s; nothing changed." % (change.name, e))
        return 1
    if verify is None:
        say("%s: files only (--file-root); no systemctl was run." % change.name)
        return 0
    ok, out = verify(change.unit)
    say(indent(out))
    if ok:
        say("%s: %s done; takes effect at the next boot; nothing was restarted." % (change.name, action))
        return 0
    if action == "undo":
        say("%s: undone, but verify reports a problem with the restored unit (above)." % change.name)
        return 1
    try:
        say("%s: %s" % (change.name, back(root)))
    except (Refused, OSError) as e:
        say("%s: COULD NOT PUT THE UNIT BACK (%s); do the rollback by hand (commands at the top of the script)." % (change.name, e))
        return 2
    ok, out = verify(change.unit)
    say(indent(out))
    say("%s: verify reported an error or ordering cycle; the unit is back as it was, reloaded. Exit non-zero."
        % change.name)
    return 1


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


def t_verify_failure_puts_the_unit_back():
    for name in CHANGES:
        with scratch() as root:
            before = tree(root)
            calls = []

            def verify(unit):
                calls.append(unit)
                return (len(calls) > 1), "Found ordering cycle on %s\n" % unit

            said = []
            code = run_change(CHANGES[name], "apply", root, verify, said.append)
            expect(code == 1, "%s: exit %d after a failed verify" % (name, code))
            expect(len(calls) == 2, "%s: no second reload after the rollback" % name)
            after = tree(root)
            if name == "oga-sleep":  # the drop-in and its folder are gone: the tree is the stock one
                expect(after == before, "oga-sleep: the unit was not put back")
            else:  # the unit is byte for byte stock again; the backup is kept
                expect(after["etc/systemd/system/arkos_sd.service"] == STOCK_SD.encode(),
                       "sd-early: the unit was not put back")
                expect(after["etc/systemd/system/arkos_sd.service.bak-bootunits"] == STOCK_SD.encode(),
                       "sd-early: the backup is gone")
            expect("back as it was" in "\n".join(said), "%s: the rollback was not said" % name)


def t_verify_ok_keeps_the_change():
    with scratch() as root:
        said = []
        code = run_change(CHANGES["oga-sleep"], "apply", root, lambda unit: (True, "x\n"), said.append)
        expect(code == 0 and os.path.exists(under(root, OGA_DROPIN)), "a passing verify undid the change")
        expect("next boot" in "\n".join(said), "the next-boot note is missing")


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
    verify = None if args.file_root else reload_and_verify
    todo = [CHANGES[args.apply or args.undo]] if action else list(CHANGES.values())
    return max(run_change(c, action, root, verify, say) for c in todo)


if __name__ == "__main__":
    sys.exit(main())
