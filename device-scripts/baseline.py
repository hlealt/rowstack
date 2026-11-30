#!/usr/bin/env python3
"""Snapshot every gamelist on the console: path, size, md5, <game> row count.

Run before and after anything that stops EmulationStation, then diff the two.
Read-only: touches nothing, writes nothing on the device.
"""
import glob
import hashlib
import os
import sys

rows = []
total = 0
for path in sorted(glob.glob("/roms/*/gamelist.xml")):
    try:
        with open(path, "rb") as fh:
            blob = fh.read()
    except Exception as exc:                      # unreadable is a fact, not a crash
        rows.append((path, -1, "UNREADABLE:%s" % exc, -1))
        continue
    count = blob.count(b"<game")
    total += count
    rows.append((path, len(blob), hashlib.md5(blob).hexdigest(), count))

print("SNAPSHOT lists=%d total_game_rows=%d" % (len(rows), total))
for path, size, digest, count in rows:
    print("%-46s %10s %32s %6s" % (path, size, digest, count))
print("END total_game_rows=%d" % total)
