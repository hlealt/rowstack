#!/usr/bin/env python3
"""Make the console boot straight into Row Stack, keeping the BaRT rescue menu. Design and owner
rulings: ../d-boot-change-design.md.

Three anchored patches to /usr/bin/emulationstation/emulationstation.sh (the script
emulationstation.service runs):
  1. BaRT opens when B is held OR /run/bart-menu exists, and (re)sets that marker on entry: it means
     "BaRT is the front-end" for as long as the menu is up. fix_bart.py's SD-daemon guard reads it.
  2. BaRT option 1 removes it and leaves /run/frontend-emulationstation, so its re-run opens
     EmulationStation.
  3. The normal branch loops /roms/tools/RowStack.sh unless /run/frontend-emulationstation exists.
     Row Stack has no Exit, so every end is a crash: 3 in a row, each within 60 s of starting, set
     /run/bart-menu and re-run this script into BaRT. The stock EmulationStation loop is untouched.
/run is tmpfs, so a reboot clears both markers.

Dry run by default: prints the diff and checks `bash -n`, writes nothing. --apply backs up to
<file>.bak-bootchange-20260915 first. Refuses unless every anchor matches exactly once. Re-runnable:
an already-patched file is reported and left alone. NEVER touches anything but the one file.
Run AFTER ANY ArkOS UPDATE (or BaRT option 2), which restores the stock file.
Rollback: sudo cp <file>.bak-bootchange-20260915 <file>
"""
import argparse
import difflib
import os
import shutil
import subprocess
import tempfile

TAG = ".bak-bootchange-20260915"

PATCHES = [
    (
        "BaRT also opens on Row Stack's crash marker",
        'evtest --query /dev/input/event$event_num $event_type $event_btn\n'
        'if [ "$?" -eq "10" ]; then\n',
        'evtest --query /dev/input/event$event_num $event_type $event_btn\n'
        'held=$?\n'
        '# /run/bart-menu means "BaRT is the front-end": set on entry (B held, or Row Stack\'s crash loop below\n'
        '# left it), removed only by option 1. arkos_sd_daemon.sh skips its boot restart while it exists -\n'
        '# boot_controls is no proxy for that: every option below stops it while this menu stays up.\n'
        'if [ "$held" -eq "10" ] || [ -f /run/bart-menu ]; then\n'
        '  sudo touch /run/bart-menu\n',
    ),
    (
        "BaRT closes the boot splash and forces text mode",
        '  #sudo systemctl start plymouth-quit\n'
        '  sudo /bin/plymouth hide-splash\n',
        '  # The unicorn splash stays up through boot (plymouth-quit is masked - boot_splash.py): close it,\n'
        '  # then force the console to text mode - a splash that ends without restoring it leaves the screen\n'
        '  # in graphics mode, where this text menu is drawn but never shown (measured 2026-09-15).\n'
        '  sudo /bin/plymouth quit\n'
        '  sudo python3 -c \'import fcntl, os; fcntl.ioctl(os.open("/dev/tty1", os.O_RDWR), 0x4B3A, 0)\'\n',
    ),
    (
        "BaRT option 1 opens EmulationStation, not Row Stack",
        '                          "1)") sudo kill -9 $(pidof boot_controls)\n'
        '                                printf "\\033c" > /dev/tty1\n'
        '                                sudo systemctl restart oga_events &\n'
        '                                /usr/bin/emulationstation/emulationstation.sh\n',
        '                          "1)") sudo kill -9 $(pidof boot_controls)\n'
        '                                printf "\\033c" > /dev/tty1\n'
        '                                sudo systemctl restart oga_events &\n'
        '                                sudo rm -f /run/bart-menu\n'
        '                                sudo touch /run/frontend-emulationstation\n'
        '                                /usr/bin/emulationstation/emulationstation.sh\n',
    ),
    (
        "normal boot runs Row Stack; 3 quick crashes -> BaRT",
        'else\n'
        '  esdir="$(dirname $0)"\n'
        '  while true; do\n',
        'else\n'
        '  esdir="$(dirname $0)"\n'
        '  # Card 2 inserted: wait (at most 60 s; 15 s until 2026-11-28) for arkos_sd_daemon.sh to merge it into\n'
        '  # /roms and bind /opt/system/Tools, so the front-end starts ONCE with every game. The marker makes\n'
        '  # the daemon skip the restart it would otherwise do to show card 2 (owner ruling 2026-09-15 night).\n'
        '  if [ -b /dev/mmcblk1p1 ]; then\n'
        '    for i in $(seq 120); do\n'   # 60 s: ONCA (fresh card) merged in ~33 s and Row Stack started twice (2026-11-28)
        '      if grep -q " /opt/system/Tools fuse.mergerfs " /proc/mounts; then sudo touch /run/frontend-after-merge; break; fi\n'
        '      sleep 0.5\n'
        '    done\n'
        '  fi\n'
        '  # Row Stack is the front-end (owner ruling 2026-09-15). EmulationStation runs only after BaRT\n'
        '  # option 1 left /run/frontend-emulationstation. Row Stack has no Exit, so every end is a crash:\n'
        '  # 3 in a row, each within 60 s of starting, open BaRT instead of a crash loop.\n'
        '  if [ ! -f /run/frontend-emulationstation ]; then\n'
        '    crashes=0\n'
        '    while true; do\n'
        '      started=$(cut -d. -f1 /proc/uptime)\n'
        '      /roms/tools/RowStack.sh\n'
        '      if [ $(( $(cut -d. -f1 /proc/uptime) - started )) -lt 60 ]; then crashes=$((crashes+1)); else crashes=0; fi\n'
        '      if [ "$crashes" -ge 3 ]; then\n'
        '        sudo touch /run/bart-menu\n'
        '        exec "$0"\n'
        '      fi\n'
        '    done\n'
        '  fi\n'
        '  sudo /bin/plymouth quit   # EmulationStation needs the display the splash holds (Row Stack closes it itself)\n'
        '  while true; do\n',
    ),
]


def bash_ok(text):
    fd, tmp = tempfile.mkstemp(suffix=".sh")
    with os.fdopen(fd, "w", newline="\n") as fh:
        fh.write(text)
    try:
        r = subprocess.run(["bash", "-n", tmp], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return r.returncode == 0, r.stdout.decode("utf-8", "replace")
    finally:
        os.remove(tmp)


def patch(src):
    """The patched text, or raises SystemExit naming the anchor that did not match once."""
    out = src
    for why, old, new in PATCHES:
        if new in out:
            print("  already applied: %s" % why)
            continue
        n = out.count(old)
        if n != 1:
            raise SystemExit("REFUSING: anchor for '%s' found %d times (need 1). Nothing written." % (why, n))
        out = out.replace(old, new)
        print("  patched: %s" % why)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--file", default="/usr/bin/emulationstation/emulationstation.sh")
    ap.add_argument("--apply", action="store_true", help="back up, then write (default: dry run)")
    args = ap.parse_args()

    with open(args.file, "r", newline="") as fh:
        src = fh.read()
    if "\r" in src:
        raise SystemExit("REFUSING: the file has CR characters - not the LF script this was written for.")
    ok, err = bash_ok(src)
    if not ok:
        raise SystemExit("REFUSING: the ORIGINAL already fails bash -n: %s" % err)

    out = patch(src)
    if out == src:
        print("NOTHING TO DO - every patch is already in.")
        return
    ok, err = bash_ok(out)
    if not ok:
        raise SystemExit("REFUSING: the patched file fails bash -n: %s" % err)
    print("bash -n OK")
    print("".join(difflib.unified_diff(src.splitlines(True), out.splitlines(True), "before", "after")))

    if not args.apply:
        print("DRY RUN - nothing written. Re-run with --apply.")
        return
    backup = args.file + TAG
    if not os.path.exists(backup):
        shutil.copy2(args.file, backup)
    # A NEW file renamed over the old one, never a rewrite in place: bash reads a script as it runs,
    # and the front-end is running from this very file - an in-place rewrite shifts every byte after
    # the edit under the live process, which then executes garbage when its program exits.
    tmp = args.file + ".tmp-bootchange"
    with open(tmp, "w", newline="\n") as fh:
        fh.write(out)
    shutil.copystat(args.file, tmp)
    os.replace(tmp, args.file)
    print("backup  %s\nwritten %s" % (backup, args.file))


if __name__ == "__main__":
    main()
