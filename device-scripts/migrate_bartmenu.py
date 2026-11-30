#!/usr/bin/env python3
"""One-off (run as root): move the live BaRT-is-up signal from boot_controls to /run/bart-menu.
Rebuilds emulationstation.sh from its pre-boot-change backup through the updated scripts, swaps the
new guard into arkos_sd_daemon.sh, both by rename (the scripts are running). Backups first."""
import os
import shutil
import subprocess

ES = "/usr/bin/emulationstation/emulationstation.sh"
SD = "/usr/local/bin/arkos_sd_daemon.sh"
TAG = ".bak-bartmenu-20260915"


def sh(cmd):
    r = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = r.stdout.decode("utf-8", "replace")
    print("$ %s\n%s" % (cmd, out), end="")
    if r.returncode:
        raise SystemExit("FAILED rc=%d" % r.returncode)
    return out


def swap_in(path, text):
    if not os.path.exists(path + TAG):
        shutil.copy2(path, path + TAG)
    tmp = path + ".tmp-bartmenu"
    with open(tmp, "w", newline="\n") as fh:
        fh.write(text)
    shutil.copystat(path, tmp)
    os.replace(tmp, path)


shutil.copy2(ES + ".bak-bootchange-20260915", "/tmp/rebuild.sh")
sh("python3 /tmp/boot_change.py --file /tmp/rebuild.sh --apply | tail -1")
sh("python3 /tmp/fix_bart_paths.py --file /tmp/rebuild.sh --apply | tail -1")
sh("bash -n /tmp/rebuild.sh && echo rebuild-syntax-ok")
subprocess.run(["diff", ES, "/tmp/rebuild.sh"])
swap_in(ES, open("/tmp/rebuild.sh").read())

OLD = "                    if ! pgrep -x boot_controls >/dev/null 2>&1; then\n"
NEW = ("                    # /run/bart-menu, never boot_controls: BaRT's options stop that while it stays up.\n"
       "                    if [ ! -e /run/bart-menu ]; then\n")
src = open(SD).read()
if NEW not in src:
    if src.count(OLD) != 1:
        raise SystemExit("REFUSING: daemon guard anchor found %d times" % src.count(OLD))
    swap_in(SD, src.replace(OLD, NEW))
sh("bash -n %s && echo daemon-syntax-ok" % SD)
sh("md5sum %s %s; ls -la %s %s" % (ES, SD, ES, SD))
