#!/usr/bin/env python3
"""Own BaRT's option list: make Wifi and Enable Remote Services work (repoint them AND stop BaRT's own
button translator around them), and apply the owner's menu rulings below. BaRT defects 3 and 4
(memory entry 20260915-i-the-bart-rescue-menu-was-broken-twice-over.md).

DEFECT 3 -- self-inflicted. BaRT hard-codes /opt/system/<script>. The 2026-09-08 Tools-menu
reorganisation moved Wifi.sh and Enable Remote Services.sh into Tools/Network/ and 351Files.sh into
Tools/Files/, so those three options ran nothing.

DEFECT 4 -- in the stock numbering, options 1, 2, 6 and 7 run `sudo kill -9 $(pidof boot_controls)` first; 3, 4 and 5 did
not. Wifi.sh kills every `gptokeyb` and starts its own, but boot_controls is a different program, so
two translators ran at once and every press typed twice - the owner could not type his Wi-Fi password
(2026-09-15; the first attempt, repointing WITHOUT this, broke his saved Wi-Fi). Each option now stops
boot_controls, runs its script, and restarts boot_controls exactly as options 6 and 7 do - the same
state the scripts are in when launched from the normal Tools menu, where no boot_controls runs.

OWNER RULINGS 2026-09-15 night, same menu:
- Retroarch REMOVED - entry, case block, and `isitrgui` (read only by it). It copied
  emulationstation.sh.ra over this script, silently undoing the boot change and every BaRT repair.
  RetroArch itself stays: it plays most games.
- 351Files REMOVED: it has no way out on this pad - the owner was stranded in it and needed a remote
  shutdown. Still in the Tools menu.
- "File Manager" ADDED: Tools/Files/File Manager.sh (DinguxCommander - two panels, Y opens its menu
  with Quit; it loads everything by absolute path, so BaRT's cwd does not matter). Owner-tested.
- RENUMBERED 1-8 in the stock order: 1 Emulationstation, 2 Wifi, 3 Enable Remote Services,
  4 File Manager, 5 Backup ArkOS Settings, 6 Restore ArkOS Settings, 7 Reboot, 8 Power Off.
  ⚠ After an ArkOS update restores the stock menu, 2 is Retroarch again - read the label.

Dry run by default: prints the diff, checks `bash -n`, writes nothing. --apply backs up to
<file>.bak-bartoptions-20260915 first. Refuses unless every anchor matches exactly once, and unless the
controls repair (defect 1) is present. Re-runnable. NEVER touches anything but the one file.
Run AFTER ANY ArkOS UPDATE, after fix_bart.py and boot_change.py.
"""
import argparse
import difflib
import os
import shutil
import subprocess
import tempfile

TAG = ".bak-bartoptions-20260915"
CONTROLS_FIX = '2>&1 > /dev/tty1 < /dev/tty1)'
START = '                                sudo ./boot_controls none $param_device &\n'
END = '                                ;;\n'


def case(tag, command):
    """A case arm in the shape of stock options 6 and 7: stop boot_controls, run, restart it."""
    return ('                          "%s") sudo kill -9 $(pidof boot_controls)\n'
            '                                %s\n' % (tag, command)) + START

# (old, new) in order, each applied to the result of the one before. An empty `new` deletes `old`.
# Every `new` carries the FINAL tags (owner ruling 2026-09-15 night: stock order, numbered 1-8), so an
# already-patched file is recognised by its new text and a re-run changes nothing.
EDITS = [
    ("isitrgui=$(cat ~/.config/retroarch/retroarch.cfg | grep 'menu_driver = \"rgui\"')\n\n", ""),
    ('                  "1)" "Emulationstation"\n'
     '                  "2)" "Retroarch"\n'
     '                  "3)" "Wifi"\n'
     '                  "4)" "Enable Remote Services"\n'
     '                  "5)" "351Files"\n'
     '                  "6)" "Backup ArkOS Settings"\n'
     '                  "7)" "Restore ArkOS Settings"\n'
     '                  "8)" "Reboot"\n'
     '                  "9)" "Power Off"\n',
     '                  "1)" "Emulationstation"\n'
     '                  "2)" "Wifi"\n'
     '                  "3)" "Enable Remote Services"\n'
     '                  "4)" "File Manager"\n'
     '                  "5)" "Backup ArkOS Settings"\n'
     '                  "6)" "Restore ArkOS Settings"\n'
     '                  "7)" "Reboot"\n'
     '                  "8)" "Power Off"\n'),
    (r"""                          "2)") if [ ! -z "$isitrgui" ]; then
                                  if [ ! -f "~/.config/.setxmb" ]; then
                                    sed -i '/menu_driver = \"rgui\"/s//menu_driver = \"xmb\"/g' /home/ark/.config/retroarch/retroarch.cfg
                                    sed -i '/xmb_menu_color_theme = \"4\"/s//xmb_menu_color_theme = \"8\"/g' /home/ark/.config/retroarch/retroarch.cfg
                                    touch ~/.config/.setxmb
                                  fi
                                fi
                                sudo kill -9 $(pidof boot_controls)
                                sudo cp -f /usr/bin/emulationstation/emulationstation.sh.ra /usr/bin/emulationstation/emulationstation.sh
                                sed -i '/input_exit_emulator_btn/s//;input_exit_emulator_btn/g' /home/ark/.config/retroarch/retroarch.cfg
                                printf "\033c" > /dev/tty1
                                sudo systemctl restart oga_events &
                                /usr/bin/emulationstation/emulationstation.sh
                                exit
                                ;;
""", ""),
    ('                          "3)") /opt/system/Wifi.sh\n',
     case("2)", "/opt/system/Tools/Network/Wifi.sh")),
    ('                          "4)") /opt/system/Enable\\ Remote\\ Services.sh 2>&1 > /dev/tty1\n',
     case("3)", "/opt/system/Tools/Network/Enable\\ Remote\\ Services.sh 2>&1 > /dev/tty1")),
    ('                          "5)") /opt/system/351Files.sh 2>&1 > /dev/tty1\n' + END,
     case("4)", "/opt/system/Tools/Files/File\\ Manager.sh 2>&1 > /dev/tty1") + END),
    ('                          "6)") sudo kill -9 $(pidof boot_controls)\n'
     '                                /opt/system/Advanced/"Backup',
     '                          "5)") sudo kill -9 $(pidof boot_controls)\n'
     '                                /opt/system/Advanced/"Backup'),
    ('                          "7)") sudo kill -9 $(pidof boot_controls)\n'
     '                                /opt/system/Advanced/"Restore',
     '                          "6)") sudo kill -9 $(pidof boot_controls)\n'
     '                                /opt/system/Advanced/"Restore'),
    ('                          "8)") sudo reboot\n', '                          "7)") sudo reboot\n'),
    ('                          "9)") sudo shutdown now\n', '                          "8)") sudo shutdown now\n'),
]
TARGETS = ["/opt/system/Tools/Network/Wifi.sh", "/opt/system/Tools/Network/Enable Remote Services.sh",
           "/opt/system/Tools/Files/File Manager.sh"]


def bash_ok(text):
    fd, tmp = tempfile.mkstemp(suffix=".sh")
    with os.fdopen(fd, "w", newline="\n") as fh:
        fh.write(text)
    try:
        r = subprocess.run(["bash", "-n", tmp], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return r.returncode == 0, r.stdout.decode("utf-8", "replace")
    finally:
        os.remove(tmp)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--file", default="/usr/bin/emulationstation/emulationstation.sh")
    ap.add_argument("--apply", action="store_true", help="back up, then write (default: dry run)")
    args = ap.parse_args()

    with open(args.file, "r", newline="") as fh:
        src = fh.read()
    if CONTROLS_FIX not in src:
        raise SystemExit("REFUSING: the controls repair (fix_bart.py) is not present - wrong file state.")
    out = src
    for old, new in EDITS:
        if (new in out) if new else (old not in out):
            continue          # already applied
        n = out.count(old)
        if n != 1:
            raise SystemExit("REFUSING: anchor found %d times: %r. Nothing written." % (n, old[:120]))
        out = out.replace(old, new)
    if out == src:
        print("NOTHING TO DO - the BaRT options are already fixed.")
        return
    ok, err = bash_ok(out)
    if not ok:
        raise SystemExit("REFUSING: the patched file fails bash -n: %s" % err)
    print("bash -n OK")
    print("".join(difflib.unified_diff(src.splitlines(True), out.splitlines(True), "before", "after")))
    for target in TARGETS:
        print("%-8s %s" % ("EXISTS" if os.path.exists(target) else "MISSING", target))

    if not args.apply:
        print("DRY RUN - nothing written. Re-run with --apply.")
        return
    backup = args.file + TAG
    if not os.path.exists(backup):
        shutil.copy2(args.file, backup)
    # A NEW file renamed over the old one, never a rewrite in place: bash reads a script as it runs,
    # and the front-end is running from this very file - an in-place rewrite shifts every byte after
    # the edit under the live process, which then executes garbage when its program exits.
    tmp = args.file + ".tmp-bartoptions"
    with open(tmp, "w", newline="\n") as fh:
        fh.write(out)
    shutil.copystat(args.file, tmp)
    os.replace(tmp, args.file)
    print("backup  %s\nwritten %s" % (backup, args.file))


if __name__ == "__main__":
    main()
