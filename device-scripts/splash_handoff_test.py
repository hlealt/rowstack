#!/usr/bin/env python3
"""Live test of the boot hand-off from the Plymouth unicorn to Row Stack, without rebooting (run as root,
owner at the screen). Simulates the moment of boot the design depends on: the splash animating while
the front-end starts, and Row Stack's app.py closing the splash right before SDL takes the display.

Stops the front-end, clears tty1, starts plymouthd + show-splash, waits 8 s, starts the front-end, then
polls every 0.1 s and prints when the splash daemon exited and when app.py appeared, relative to the
front-end start. A pass: the splash lives until app.py is up (~2 s of import), then Row Stack draws.
"""
import subprocess
import time


def sh(cmd, timeout=20):
    return subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=timeout).stdout.decode("utf-8", "replace").strip()


def running(pattern):
    return subprocess.run(["pgrep", "-f", pattern], stdout=subprocess.DEVNULL).returncode == 0


sh("systemctl stop emulationstation", 30)
time.sleep(2)
with open("/dev/tty1", "w") as tty:
    tty.write("\033c")
sh("plymouthd --mode=boot")
sh("plymouth show-splash")
print("splash up, animating for 8 s", flush=True)
time.sleep(8)
t0 = time.time()
subprocess.Popen(["systemctl", "start", "emulationstation"])
app_at = splash_gone_at = None
while time.time() - t0 < 40 and (app_at is None or splash_gone_at is None):
    if app_at is None and running("[p]ython3 /roms/tools/RowStack/app.py"):
        app_at = time.time() - t0
    if splash_gone_at is None and not running("[p]lymouthd"):
        splash_gone_at = time.time() - t0
    time.sleep(0.1)
print("app.py process at   %s s" % ("%.1f" % app_at if app_at is not None else "never"))
print("splash exited at    %s s" % ("%.1f" % splash_gone_at if splash_gone_at is not None else "never"))
time.sleep(10)
print("Row Stack running:", running("[p]ython3 /roms/tools/RowStack/app.py"))
print("PASS" if app_at is not None and splash_gone_at is not None and splash_gone_at >= app_at else "CHECK")
