#!/usr/bin/env python3
"""Stop batt_life_verbal_warning.py spinning a full core.

Root cause: in the custom-threshold branch the `time.sleep(30)` sits INSIDE
`if capacity <= threshold:`. When capacity is ABOVE the threshold -- the normal
case -- that branch does nothing and falls straight back to `while True:` with
no sleep, so the loop spins at 100% of one core forever.

Every other branch of the script sleeps correctly; only this path was missed.
Fix: give it the same `else: time.sleep(30)` the stock `else` branch already has.

Backs the file up, verifies the result compiles, and refuses rather than guessing
if the source does not look exactly as expected.
"""
import filecmp
import os
import py_compile
import shutil
import subprocess
import tempfile

TARGET = "/usr/local/bin/batt_life_verbal_warning.py"
BACKUP = TARGET + ".bak-spinfix-20260915"

ANCHOR = (
    '        if os.path.exists(custom_threshold):\n'
    '            if int(open(batt_life, "r").read()) <= int(open(custom_threshold, "r").read()):\n'
    '                    if custom_warning1 == 0:\n'
    '                       os.system("sudo speak_bat_life.sh \'Warning, your battery level is at \'")\n'
    '                       custom_warning1 = 1\n'
    '                    time.sleep(30)\n'
)
REPLACEMENT = ANCHOR + (
    '            else:\n'
    '                    time.sleep(30)\n'
)

with open(TARGET, "r") as fh:
    src = fh.read()

if REPLACEMENT in src:   # stock trailing else has identical text -- match the FULL block
    print("ALREADY FIXED - nothing to do")
    raise SystemExit(0)

n = src.count(ANCHOR)
if n != 1:
    print("REFUSING: anchor found %d times, expected exactly 1." % n)
    print("The file is not what this fix was written against. Nothing changed.")
    raise SystemExit(2)

if not os.path.exists(BACKUP):
    shutil.copy2(TARGET, BACKUP)
    print("backup: %s" % BACKUP)
else:
    print("backup already present: %s" % BACKUP)

patched = src.replace(ANCHOR, REPLACEMENT)

# prove it parses BEFORE it goes live -- a syntax error here is a dead warning daemon
tmp = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False)
tmp.write(patched)
tmp.close()
try:
    py_compile.compile(tmp.name, doraise=True)
except py_compile.PyCompileError as exc:
    print("REFUSING: patched file does not compile: %s" % exc)
    raise SystemExit(3)
print("patched source compiles OK")

with open(TARGET, "w") as fh:
    fh.write(patched)
os.unlink(tmp.name)

print("written. diff against backup:")
print(subprocess.run(["diff", BACKUP, TARGET], stdout=subprocess.PIPE
                     ).stdout.decode("utf-8", "replace") or "(no diff?!)")
print("identical to backup: %s" % filecmp.cmp(BACKUP, TARGET, shallow=False))
