#!/usr/bin/env python3
"""Record the boot hand-off, second by second, on a console that keeps no journal.

Runs as a oneshot-style service from early boot (installed by `--install`, removed by `--remove`) and, for
DURATION seconds, appends to /run/boot-trace.log a line with the uptime whenever the watched state changes:
the Plymouth splash daemon alive, emulationstation.sh / RowStack.sh / Row Stack's app.py / EmulationStation
running, card 2's /opt/system/Tools merge mounted, and the /run markers. Read it after boot with
`cat /run/boot-trace.log` (tmpfs: gone at the next reboot). Read-only apart from that log and, with
--install/--remove, its own unit file. Built 2026-09-15 night to find why the black gap between the unicorn
splash and Row Stack lasted 5-10 s instead of ~1 s.
"""
import os
import subprocess
import sys
import time

UNIT = "/etc/systemd/system/boot-trace.service"
SELF = "/home/ark/boot_trace.py"
LOG = "/run/boot-trace.log"
WATCH = [("plymouthd", "plymouthd"), ("es.sh", "emulationstation/emulationstation.sh"),
         ("RowStack.sh", "tools/RowStack.sh"), ("app.py", "RowStack/app.py"),
         ("ES-binary", "emulationstation/emulationstation "), ("arkos_sd", "arkos_sd_daemon.sh")]
MARKERS = ["/run/frontend-after-merge", "/run/bart-menu", "/run/frontend-emulationstation"]


def snapshot():
    running = set()
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            args = open("/proc/%s/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if "boot_trace" in args:
            continue
        running.update(name for name, needle in WATCH if needle in args + " ")
    try:
        merged = " /opt/system/Tools fuse.mergerfs " in open("/proc/mounts").read()
    except OSError:
        merged = False
    marks = [os.path.basename(m) for m in MARKERS if os.path.exists(m)]
    return "run=%s tools_merged=%s marks=%s" % (",".join(sorted(running)) or "-", merged, ",".join(marks) or "-")


def trace(duration):
    end = time.time() + duration
    last = None
    while time.time() < end:
        now = snapshot()
        if now != last:
            with open(LOG, "a") as fh:
                fh.write("%7.2f  %s\n" % (float(open("/proc/uptime").read().split()[0]), now))
            last = now
        time.sleep(0.1)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--install"]:
        with open(UNIT, "w") as fh:
            fh.write("[Unit]\nDescription=Boot hand-off trace (temporary)\nDefaultDependencies=no\n"
                     "After=local-fs.target\n\n[Service]\nType=simple\nExecStart=/usr/bin/python3 %s 90\n\n"
                     "[Install]\nWantedBy=sysinit.target\n" % SELF)
        subprocess.run(["systemctl", "daemon-reload"], check=True)
        subprocess.run(["systemctl", "enable", "boot-trace.service"], check=True)
        print("installed; it records the next boot to", LOG)
    elif sys.argv[1:2] == ["--remove"]:
        subprocess.run(["systemctl", "disable", "boot-trace.service"])
        if os.path.exists(UNIT):
            os.remove(UNIT)
        subprocess.run(["systemctl", "daemon-reload"])
        print("removed")
    else:
        trace(int(sys.argv[1]) if len(sys.argv) > 1 else 90)
