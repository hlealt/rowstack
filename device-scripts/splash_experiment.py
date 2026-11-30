#!/usr/bin/env python3
"""The live screen test behind the "unicorn through boot" design (2026-09-15 night), run as root with
the owner watching. Answers, on THIS console's display, the two questions no file can:
  1. does `plymouth quit --retain-splash` leave the unicorn on screen after the splash daemon exits?
  2. after that, is text on tty1 still visible (BaRT's menu is text) - and if not, does forcing the
     console back to text mode (KDSETMODE KD_TEXT) bring it back?

Phases, each printed with the tty1 console mode (0 = text, 1 = graphics):
  A 8 s  animated unicorn        B 6 s  after quit --retain-splash (frozen unicorn?)
  C 6 s  a text line written      D 6 s  text written after forcing KD_TEXT      E Row Stack back
Side effects: stops and restarts the front-end service; edits the unicorn theme's quit callback so it
no longer hides the sprite (backup .bak-retain-20260915; that edit IS the design, so it stays unless the
test fails - then restore the backup). Never run without the owner at the screen.
"""
import fcntl
import os
import shutil
import subprocess
import time

THEME = "/usr/share/plymouth/themes/unicorn/unicorn.script"
KDGETMODE, KDSETMODE, KD_TEXT = 0x4B3B, 0x4B3A, 0


def mode():
    fd = os.open("/dev/tty1", os.O_RDWR)
    try:
        return fcntl.ioctl(fd, KDGETMODE, b"\0\0\0\0")[0]
    finally:
        os.close(fd)


def sh(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        return "rc=%d %s" % (r.returncode, r.stdout.decode("utf-8", "replace").strip())
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def phase(name, seconds):
    print("%s  tty1 mode=%d  (%ds)" % (name, mode(), seconds), flush=True)
    time.sleep(seconds)


src = open(THEME).read()
if "sprite.SetOpacity(0);" in src:
    if not os.path.exists(THEME + ".bak-retain-20260915"):
        shutil.copy2(THEME, THEME + ".bak-retain-20260915")
    open(THEME, "w").write(src.replace(
        "    sprite.SetOpacity(0);\n",
        "    # Keep the unicorn: `plymouth quit --retain-splash` leaves this frame on screen until Row Stack's\n"
        "    # own loading unicorn replaces it (owner ruling 2026-09-15 night). Hiding it here left black.\n"))
print("theme quit callback:", "keeps sprite" if "SetOpacity(0)" not in open(THEME).read() else "STILL HIDES")

print("stop front-end:", sh("systemctl stop emulationstation", 30))
time.sleep(2)
with open("/dev/tty1", "w") as tty:
    tty.write("\033c")      # the text screen still holds "Starting Row Stack..." from the last launch
print("start mode=%d" % mode())
print("plymouthd:", sh("plymouthd --mode=boot"))
print("show-splash:", sh("plymouth show-splash"))
phase("A animated unicorn", 10)
print("quit --retain-splash:", sh("plymouth quit --retain-splash"))
time.sleep(1)
print("plymouthd still running:", sh("pidof plymouthd"))
phase("B after retain quit", 15)
with open("/dev/tty1", "w") as tty:
    tty.write("".join("  TEXT TEST C  -  line %02d  -  can you read this?\n" % n for n in range(1, 21)))
phase("C text written", 15)
fd = os.open("/dev/tty1", os.O_RDWR)
fcntl.ioctl(fd, KDSETMODE, KD_TEXT)
os.close(fd)
with open("/dev/tty1", "w") as tty:
    tty.write("\033c\n\n\n\n     TEXT TEST D - after forcing text mode\n")
phase("D text after KD_TEXT", 10)
print("start front-end:", sh("systemctl start emulationstation", 30))
time.sleep(12)
print("Row Stack running:", sh("pgrep -f '[p]ython3 /roms/tools/RowStack/app.py' | head -1"))
print("final mode=%d" % mode())
