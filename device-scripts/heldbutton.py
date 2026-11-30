#!/usr/bin/env python3
"""Reproduce the rescue menu's own button check, while the owner HOLDS a button.

The boot script runs exactly:   evtest --query /dev/input/event2 EV_KEY BTN_SOUTH
and opens BaRT when that exits 10 (= held down). That query reads the key STATE via
ioctl, so it works even while EmulationStation has the gamepad open -- unlike reading
events, which attempt 1 proved it swallows.

Polls all four face buttons for 15 s and reports which were ever seen held.
"""
import subprocess
import time

DEV = "/dev/input/event2"
SECONDS = 15
BUTTONS = ["BTN_SOUTH", "BTN_EAST", "BTN_NORTH", "BTN_WEST"]

held = {b: 0 for b in BUTTONS}
polls = 0
end = time.time() + SECONDS
while time.time() < end:
    for b in BUTTONS:
        rc = subprocess.call(["evtest", "--query", DEV, "EV_KEY", b],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if rc == 10:
            held[b] += 1
    polls += 1
    time.sleep(0.25)

print("polled %d times over %d s" % (polls, SECONDS))
for b in BUTTONS:
    mark = "HELD" if held[b] else "-"
    tag = "   <-- the rescue menu opens on THIS one" if b == "BTN_SOUTH" and held[b] else ""
    print("  %-10s %-5s (%d of %d polls)%s" % (b, mark, held[b], polls, tag))

if held["BTN_SOUTH"]:
    print("\nRESULT: the button you were holding IS the rescue-menu button.")
elif any(held.values()):
    print("\nRESULT: you held a button, but NOT the rescue-menu one. Try another.")
else:
    print("\nRESULT: no face button was held during the window.")
