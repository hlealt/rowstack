#!/usr/bin/env python3
"""Set the merged /roms folder's free-space reserve to 300 MB (owner ruling 2026-10-07; it was
100 MB since the owner ruling of 2026-09-15 night, and 1 GB in stock ArkOS).

WHY: mergerfs refuses to CREATE a file on a card with less than `minfreespace` free. Card 1 sat
~30 KB above the 1 GB line; 390 KB of backups pushed it under, and Row Stack - whose data folder
exists only on card 1 - could not even create its log: three instant deaths, BaRT. 516 KB of
headroom was then not enough for Row Stack's 8.5 MB index rewrite. 100 MB gave ~900 MB of room;
the owner raised it to 300 MB on 2026-10-07, with 13 GB free on card 1. The cost he accepted: a
card can fill closer to full than stock allows. Health warns when a card has under 1 GB free.

Does two things: (1) patches the one mergerfs mount line in /usr/local/bin/arkos_sd_daemon.sh so
every later boot mounts with 300M; (2) with --apply, sets the running mount's value through
mergerfs' control file (`setfattr ... /roms/.mergerfs`), so no reboot is needed. Dry run by
default. Backup <file>.bak-reserve-20261007; the mount line must match once, whatever value it holds; `bash -n` before writing; a new
file renamed over the old (the daemon is a running bash script). Re-runnable.
Run AFTER ANY ArkOS UPDATE, which restores the stock 1G.
"""
import argparse
import os
import re
import shutil
import subprocess

PATH = "/usr/local/bin/arkos_sd_daemon.sh"
TAG = ".bak-reserve-20261007"
OLD = re.compile(r"category\.create=epff,minfreespace=\w+,fsname=mergerfs")
NEW = "category.create=epff,minfreespace=300M,fsname=mergerfs"
LIVE = str(300 * 1024 * 1024)
CONTROL = "/roms/.mergerfs"


def run(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode().strip()


ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--apply", action="store_true")
args = ap.parse_args()

src = open(PATH).read()
if NEW in src:
    print("script: already 300M")
else:
    found = OLD.findall(src)
    if len(found) != 1:
        raise SystemExit("REFUSING: mount line found %d times in %s" % (len(found), PATH))
    out = src.replace(found[0], NEW)
    tmp = PATH + ".tmp-reserve"
    with open(tmp, "w") as fh:
        fh.write(out)
    if subprocess.run(["bash", "-n", tmp]).returncode:
        os.remove(tmp)
        raise SystemExit("REFUSING: patched script fails bash -n")
    if not args.apply:
        os.remove(tmp)
        print("script: would change %s -> 300M (dry run)" % found[0].split(",")[1])
    else:
        if not os.path.exists(PATH + TAG):
            shutil.copy2(PATH, PATH + TAG)
        shutil.copystat(PATH, tmp)
        os.replace(tmp, PATH)
        print("script: patched, backup %s" % (PATH + TAG))

print("live before: %s" % run(["getfattr", "--only-values", "-n", "user.mergerfs.minfreespace", CONTROL]))
if args.apply:
    run(["setfattr", "-n", "user.mergerfs.minfreespace", "-v", LIVE, CONTROL])
    print("live after:  %s" % run(["getfattr", "--only-values", "-n", "user.mergerfs.minfreespace", CONTROL]))
else:
    print("DRY RUN - nothing written. Re-run with --apply (as root).")
