#!/usr/bin/env python3
"""Who is ACTUALLY using the processor right now, measured as a delta.

`ps %CPU` is an average over each process's whole lifetime, so a process that
spun once looks busy forever and a process spinning right now can look idle.
This samples /proc twice and reports the difference -- the real instantaneous cost.
"""
import os
import time

INTERVAL = 6.0


def clk():
    try:
        return os.sysconf("SC_CLK_TCK")
    except Exception:
        return 100


TICKS = clk()


def snapshot():
    out = {}
    for pid in [d for d in os.listdir("/proc") if d.isdigit()]:
        try:
            with open("/proc/%s/stat" % pid, "rb") as fh:
                raw = fh.read().decode("utf-8", "replace")
            # comm can contain spaces and parens -- split on the LAST ')'
            rest = raw[raw.rfind(")") + 2:].split()
            comm = raw[raw.find("(") + 1:raw.rfind(")")]
            utime, stime = int(rest[11]), int(rest[12])
            rss_pages = int(rest[21])
            with open("/proc/%s/cmdline" % pid, "rb") as fh:
                cmd = fh.read().replace(b"\x00", b" ").decode("utf-8", "replace").strip()
            out[pid] = (utime + stime, comm, cmd or comm, rss_pages * 4096 // 1024)
        except Exception:
            continue
    return out


a = snapshot()
time.sleep(INTERVAL)
b = snapshot()

rows = []
for pid, (ticks_b, comm, cmd, rss_kb) in b.items():
    if pid not in a:
        continue
    delta = ticks_b - a[pid][0]
    if delta <= 0:
        continue
    pct = (delta / float(TICKS)) / INTERVAL * 100.0
    rows.append((pct, pid, rss_kb, cmd[:76]))

rows.sort(reverse=True)
ncpu = os.sysconf("SC_NPROCESSORS_ONLN")
print("instantaneous processor use over %.0f s  (%d cores -> %d%% = one full core)"
      % (INTERVAL, ncpu, 100))
print("%-7s %8s %10s  %s" % ("pid", "%of1core", "rss_kb", "command"))
for pct, pid, rss_kb, cmd in rows[:14]:
    print("%-7s %8.1f %10d  %s" % (pid, pct, rss_kb, cmd))

busy = sum(r[0] for r in rows)
print("\ntotal busy: %.1f%% of one core (%.1f%% of all %d cores)"
      % (busy, busy / ncpu, ncpu))
