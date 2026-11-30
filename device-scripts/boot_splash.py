#!/usr/bin/env python3
"""Keep the Plymouth unicorn on screen through boot until Row Stack takes the display (owner ruling
2026-09-15 night: "the user sees the unicorn continuously through boot").

Masks plymouth-quit.service (and its alias plymouth.service) and plymouth-quit-wait.service, the stock units that close the splash
at ~10.6 s (and that multi-user.target waits for - leaving them unmasked while the splash stays up would
deadlock the card merge, which is After=multi-user.target). Whoever takes the display closes the splash
instead: Row Stack's app.py, BaRT and rescue EmulationStation (boot_change.py's edits). Also restores the
unicorn theme's stock quit callback if splash_experiment.py changed it (the "retain" approach failed).

Dry run by default. --apply masks and restores; --undo unmasks (the stock behaviour). Run AFTER ANY ArkOS
UPDATE, together with boot_change.py - ⚠ never apply this without boot_change.py's splash-closing edits
and the app.py that closes it, or EmulationStation/BaRT would find the display held by the splash.
"""
import argparse
import os
import shutil
import subprocess

# ⚠ plymouth.service is a stock ALIAS of plymouth-quit.service (/lib/systemd/system/plymouth.service ->
# plymouth-quit.service), and wifi_importer.service names it (`Before=plymouth.service`). Masking only
# plymouth-quit.service let systemd load the unit through the alias - the splash was still quit at 11.7 s
# (dmesg "Starting Terminate Plymouth Boot Screen", measured 2026-09-15 night). Mask BOTH names.
UNITS = ["plymouth-quit.service", "plymouth.service", "plymouth-quit-wait.service"]
THEME = "/usr/share/plymouth/themes/unicorn/unicorn.script"
THEME_BACKUP = THEME + ".bak-retain-20260915"


def state(unit):
    return subprocess.run(["systemctl", "is-enabled", unit], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT).stdout.decode().strip()


ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
group = ap.add_mutually_exclusive_group()
group.add_argument("--apply", action="store_true")
group.add_argument("--undo", action="store_true")
args = ap.parse_args()

for unit in UNITS:
    print("%-28s %s" % (unit, state(unit)))
if args.apply or args.undo:
    subprocess.run(["systemctl", "mask" if args.apply else "unmask"] + UNITS, check=True)
    for unit in UNITS:
        print("%-28s -> %s" % (unit, state(unit)))
# ⚠ THE RESTORE BELOW IS DISABLED (2026-09-15 night). It existed to undo splash_experiment.py's
# edit to the unicorn theme's quit callback. Since then the theme has been REPLACED ON PURPOSE: it
# now draws one full-screen picture (`splash.png`, chosen each launch by Row Stack's
# `pick_boot_splash`) instead of the 24-frame unicorn. Restoring the backup here would silently put
# the unicorn back on the next post-ArkOS-update run and nobody would connect the two.
# The stock theme is still on the console at `unicorn.script.bak-unicorn-20260915` if it is ever
# wanted back. To re-enable this restore, the new theme must be retired first.
RESTORE_STOCK_THEME = False
if RESTORE_STOCK_THEME and os.path.exists(THEME_BACKUP) and open(THEME_BACKUP).read() != open(THEME).read():
    if args.apply:
        shutil.copy2(THEME_BACKUP, THEME)
        print("theme quit callback restored to stock from", THEME_BACKUP)
    else:
        print("theme differs from its stock backup - --apply restores it")
if not (args.apply or args.undo):
    print("DRY RUN - nothing changed. --apply (as root) or --undo.")
