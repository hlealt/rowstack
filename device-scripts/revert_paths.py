#!/usr/bin/env python3
"""Make BaRT options 3, 4 and 5 run NOTHING again -- the safe state.

Repointing them (fix_bart_paths.py) made them reachable, which exposed a fourth
defect: unlike options 6 and 7, they never stop BaRT's own gamepad translator
(boot_controls) before launching a script that starts its own. Two translators ->
every press doubled, stray apostrophes -> the owner's saved Wi-Fi profile destroyed
on 2026-09-15. Until that is fixed properly, those options must not run anything.

Restores the backup taken immediately BEFORE the path edit. That file still carries
the controls repair (defect 1); the SD-daemon repair (defect 2) is a different file
and is untouched. Verifies all of that instead of assuming it.
"""
import hashlib
import shutil
import subprocess

LIVE = "/usr/bin/emulationstation/emulationstation.sh"
SAFE = LIVE + ".bak-bartpaths-20260915"
KEEP = LIVE + ".bak-bartpaths-applied-20260915"   # the repointed version, kept for the proper fix


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


safe = open(SAFE).read()
checks = {
    "controls repair present (defect 1)": "2>&1 > /dev/tty1 < /dev/tty1)" in safe,
    "option 3 back on its dead path": '"3)") /opt/system/Wifi.sh\n' in safe,
    "option 4 back on its dead path": '"4)") /opt/system/Enable\\ Remote\\ Services.sh' in safe,
    "option 5 back on its dead path": '"5)") /opt/system/351Files.sh' in safe,
}
for name, ok in checks.items():
    print("  %-40s %s" % (name, "yes" if ok else "NO"))
if not all(checks.values()):
    print("REFUSING: the backup is not the expected safe state. Nothing changed.")
    raise SystemExit(2)

r = subprocess.run(["bash", "-n", SAFE], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
if r.returncode:
    print("REFUSING: backup fails bash -n: %s" % r.stdout.decode())
    raise SystemExit(3)

shutil.copy2(LIVE, KEEP)
shutil.copy2(SAFE, LIVE)
print("\nrestored  %s" % LIVE)
print("kept the repointed version as %s" % KEEP)
print("live md5 %s == safe md5 %s : %s" % (md5(LIVE), md5(SAFE), md5(LIVE) == md5(SAFE)))

daemon = open("/usr/local/bin/arkos_sd_daemon.sh").read()
print("SD-daemon repair still present (defect 2): %s"
      % ("pgrep -x boot_controls" in daemon))
