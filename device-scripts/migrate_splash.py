#!/usr/bin/env python3
"""One-off (root): bring the live console to the splash/merge-wait design. Backups first, writes by rename."""
import os
import shutil
import subprocess

ES = "/usr/bin/emulationstation/emulationstation.sh"
SD = "/usr/local/bin/arkos_sd_daemon.sh"
TAG = ".bak-splash-20260915"


def sh(cmd):
    r = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print("$ %s\n%s" % (cmd, r.stdout.decode("utf-8", "replace").rstrip()))
    if r.returncode:
        raise SystemExit("FAILED rc=%d" % r.returncode)


def swap_in(path, text):
    if not os.path.exists(path + TAG):
        shutil.copy2(path, path + TAG)
    tmp = path + ".tmp-splash"
    with open(tmp, "w", newline="\n") as fh:
        fh.write(text)
    shutil.copystat(path, tmp)
    os.replace(tmp, path)


shutil.copy2(ES + ".bak-bootchange-20260915", "/tmp/rebuild.sh")
sh("python3 /tmp/boot_change.py --file /tmp/rebuild.sh --apply | tail -1")
sh("python3 /tmp/fix_bart_paths.py --file /tmp/rebuild.sh --apply | tail -1")
sh("bash -n /tmp/rebuild.sh && echo rebuild-syntax-ok")
swap_in(ES, open("/tmp/rebuild.sh").read())

OLD = ("                    # /run/bart-menu, never boot_controls: BaRT's options stop that while it stays up.\n"
       "                    if [ ! -e /run/bart-menu ]; then\n")
NEW = ("                    # /run/bart-menu, never boot_controls: BaRT's options stop that while it stays up.\n"
       "                    # /run/frontend-after-merge: the front-end waited for this merge before starting\n"
       "                    # (emulationstation.sh, boot_change.py), so it already shows card 2.\n"
       "                    if [ ! -e /run/bart-menu ] && [ ! -e /run/frontend-after-merge ]; then\n")
src = open(SD).read()
if NEW not in src:
    if src.count(OLD) != 1:
        raise SystemExit("REFUSING: daemon guard anchor found %d times" % src.count(OLD))
    swap_in(SD, src.replace(OLD, NEW))
sh("python3 /tmp/fix_bart.py | grep -E '===|ALREADY|patched|REFUS'")
sh("bash -n %s && echo daemon-syntax-ok" % SD)
sh("python3 /tmp/boot_splash.py --apply")
sh("python3 /tmp/boot_change.py | tail -1; python3 /tmp/fix_bart_paths.py | tail -1; python3 /tmp/fix_bart.py | grep -c ALREADY")
sh("md5sum %s %s; grep -n 'frontend-after-merge' %s" % (ES, SD, SD))
