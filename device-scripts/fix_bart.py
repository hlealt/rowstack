#!/usr/bin/env python3
"""Repair the stock BaRT rescue menu. Two independent stock ArkOS defects.

DEFECT 1 -- the menu's controls can never work.
  emulationstation.service runs with StandardInput=null, and BaRT's `dialog` reads
  its keystrokes from stdin. boot_controls turns the gamepad into a /dev/uinput
  virtual keyboard, whose keys land on the console tty -- which dialog never reads.
  Fix: make that one dialog read from /dev/tty1. Only inside the BaRT branch; the
  normal-boot `else` branch is untouched.

DEFECT 2 -- EmulationStation lands on top of the menu.
  arkos_sd_daemon.sh merges card 2 at boot, then `systemctl restart emulationstation`,
  which kills the service -- BaRT included -- and relaunches with B no longer held.
  Fix: skip that restart while /run/bart-menu exists - the marker BaRT keeps for as long as it
  is up (set by boot_change.py's edit; without that edit it never exists and nothing is skipped).
  ⚠ The first version keyed on `pgrep -x boot_controls`, and BaRT's own options stop
  boot_controls while the menu stays up: pressing option 4 in the first seconds after power-on
  let the restart through and dropped the owner into Row Stack (2026-09-15).
  IS_MERGED is re-read from the real mount table every loop, so the skipped restart
  never retries, and EmulationStation started from BaRT afterwards sees the merge.

Backs up each file, refuses unless each anchor appears exactly once, and proves the
result parses with `bash -n` before it is written. Re-runnable: detects prior fix.
"""
import os
import shutil
import subprocess
import tempfile

TAG = ".bak-bartfix-20260915"

PATCHES = [
    {
        "file": "/usr/bin/emulationstation/emulationstation.sh",
        "old": '          choices=$("${selection[@]}" "${options[@]}" 2>&1 > /dev/tty1)\n',
        "new": '          choices=$("${selection[@]}" "${options[@]}" 2>&1 > /dev/tty1 < /dev/tty1)\n',
        "why": "BaRT dialog reads keys from the console (defect 1)",
    },
    {
        "file": "/usr/local/bin/arkos_sd_daemon.sh",
        "old": (
            '                if [ "$ES_RESTARTED_FOR_SD2" -eq 0 ]; then\n'
            '                    systemctl restart emulationstation\n'
            '                    ES_RESTARTED_FOR_SD2=1\n'
            '                fi\n'
        ),
        "new": (
            '                if [ "$ES_RESTARTED_FOR_SD2" -eq 0 ]; then\n'
            '                    # Never restart while the BaRT rescue menu is up: the restart kills it.\n'
            '                    # EmulationStation started from BaRT afterwards sees this merge anyway.\n'
            '                    # /run/bart-menu, never boot_controls: BaRT\'s options stop that while it stays up.\n'
            '                    # /run/frontend-after-merge: the front-end waited for this merge before starting\n'
            '                    # (emulationstation.sh, boot_change.py), so it already shows card 2.\n'
            '                    if [ ! -e /run/bart-menu ] && [ ! -e /run/frontend-after-merge ]; then\n'
            '                        systemctl restart emulationstation\n'
            '                    fi\n'
            '                    ES_RESTARTED_FOR_SD2=1\n'
            '                fi\n'
        ),
        "why": "SD daemon does not kill BaRT (defect 2), nor restart a front-end that waited for the merge",
    },
    {
        "file": "/usr/local/bin/arkos_sd_daemon.sh",
        "old": (
            '        # Reset restart flag when SD2 is gone\n'
            '        ES_RESTARTED_FOR_SD2=0\n'
        ),
        "new": (
            '        # Reset restart flag when SD2 is gone\n'
            '        ES_RESTARTED_FOR_SD2=0\n'
            '        rm -f /run/frontend-after-merge   # the front-end no longer holds card 2: re-inserting must restart it\n'
        ),
        "why": "card 2 pulled out: forget that the front-end saw its merge",
    },
]


def bash_ok(text):
    tmp = tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False)
    tmp.write(text)
    tmp.close()
    r = subprocess.run(["bash", "-n", tmp.name], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode == 0, r.stdout.decode("utf-8", "replace")


for p in PATCHES:
    path = p["file"]
    print("=== %s ===\n    %s" % (path, p["why"]))
    src = open(path, "r").read()

    if p["new"] in src:
        print("    ALREADY FIXED - skipping")
        continue
    n = src.count(p["old"])
    if n != 1:
        print("    REFUSING: anchor found %d times (need exactly 1). File left untouched." % n)
        raise SystemExit(2)

    ok, err = bash_ok(src)
    if not ok:
        print("    REFUSING: the ORIGINAL already fails bash -n: %s" % err)
        raise SystemExit(3)

    patched = src.replace(p["old"], p["new"])
    ok, err = bash_ok(patched)
    if not ok:
        print("    REFUSING: patched file fails bash -n: %s" % err)
        raise SystemExit(4)

    backup = path + TAG
    if not os.path.exists(backup):
        shutil.copy2(path, backup)
    # A NEW file renamed over the old one, never a rewrite in place: both files are bash scripts that
    # are RUNNING (the front-end, the SD daemon), and bash reads a script as it executes.
    tmp = path + ".tmp-bartfix"
    with open(tmp, "w") as fh:
        fh.write(patched)
    shutil.copystat(path, tmp)
    os.replace(tmp, path)
    print("    backup  %s" % backup)
    print("    patched, bash -n OK")
    print(subprocess.run(["diff", backup, path], stdout=subprocess.PIPE).stdout.decode())

print("ALL PATCHES APPLIED")
