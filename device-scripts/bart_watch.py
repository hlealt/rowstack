#!/usr/bin/env python3
"""Record what happens while the owner uses the BaRT menu, surviving a Wi-Fi drop.

Polls twice a second for DURATION seconds (argv[1], default 300) and appends a line to
/run/bart-watch.log whenever the watched state changes: the service's main-process start time (a
change = the front-end was restarted), and which of boot_controls / dialog / Wifi.sh / osk /
Enable Remote Services / gptokeyb / Row Stack are running. Start it detached so an SSH drop cannot
kill it: `sudo systemd-run --unit bart-watch python3 /tmp/bart_watch.py 300`. Read-only apart from
its own log in /run (tmpfs, gone at reboot).
"""
import os
import subprocess
import sys
import time

LOG = "/run/bart-watch.log"
WATCH = [("boot_controls", "boot_controls"), ("dialog", "dialog --backtitle"),
         ("Wifi.sh", "Network/Wifi.sh"), ("osk", "osk"), ("remote", "Enable Remote Services"),
         ("gptokeyb", "gptokeyb"), ("rowstack", "RowStack/app.py")]


def state():
    main = subprocess.run(["systemctl", "show", "emulationstation", "-p", "ExecMainStartTimestampMonotonic",
                           "--value"], stdout=subprocess.PIPE).stdout.decode().strip()
    running = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            args = open("/proc/%s/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        running += [name for name, needle in WATCH if needle in args and "bart_watch" not in args]
    return "es_main=%s running=%s" % (main, ",".join(sorted(set(running))) or "-")


end = time.time() + (int(sys.argv[1]) if len(sys.argv) > 1 else 300)
last = None
while time.time() < end:
    now = state()
    if now != last:
        up = float(open("/proc/uptime").read().split()[0])
        with open(LOG, "a") as fh:
            fh.write("%8.1f s  %s\n" % (up, now))
        last = now
    time.sleep(0.5)
