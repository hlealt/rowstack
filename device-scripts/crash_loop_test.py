#!/usr/bin/env python3
"""Trigger the boot change's 3-crash switch into BaRT (../d-boot-change-design.md § 4), on purpose.

Kills Row Stack's python once it has run 60 s (a death that RESETS the loop's crash count, so the
test starts from zero whatever happened before), then three times within seconds of each restart.
The third young death must leave /run/bart-menu and re-run emulationstation.sh into
the BaRT menu: this script then reports boot_controls running and no Row Stack. The owner must be
watching the screen - the menu waits for the D-pad. Run as ark over SSH: `console.py py`.
Touches nothing but Row Stack's process.
"""
import subprocess
import time

APP = "python3 /roms/tools/RowStack/app.py"


def pid_and_age():
    out = subprocess.run(["ps", "-eo", "pid,etimes,args"], stdout=subprocess.PIPE).stdout.decode()
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and parts[2].startswith(APP):
            return int(parts[0]), int(parts[1])
    return None, None


def wait_for_app(timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        pid, age = pid_and_age()
        if pid:
            return pid, age
        time.sleep(0.5)
    return None, None


def kill(pid):
    subprocess.run(["sudo", "kill", str(pid)])


pid, age = wait_for_app()
if not pid:
    raise SystemExit("REFUSING: Row Stack is not running - nothing to test")
if age < 61:
    print("waiting %d s so the first kill resets the crash count" % (61 - age))
    time.sleep(61 - age)
print("reset kill: pid %d" % pid)
kill(pid)

for n in (1, 2, 3):
    time.sleep(1)
    pid, age = wait_for_app()
    if not pid:
        raise SystemExit("Row Stack did not come back before young death %d" % n)
    print("young death %d: pid %d (age %d s)" % (n, pid, age))
    kill(pid)

time.sleep(6)
bc = subprocess.run(["pgrep", "-x", "boot_controls"], stdout=subprocess.PIPE).stdout.decode().split()
pid, _ = pid_and_age()
print("boot_controls running: %s" % (bool(bc)))
print("Row Stack running: %s" % (bool(pid)))
print("PASS - BaRT is up, the owner should see the blue menu" if bc and not pid else "FAIL")
