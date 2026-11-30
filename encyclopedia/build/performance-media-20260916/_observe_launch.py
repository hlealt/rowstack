"""One-run launch observer; history, not application code.

Read gamepad button events without grabbing/injecting input and sample the named
parent's process descendants. No application files, settings or display changes.
Run through console.py as root to read /proc and the supplied input device.
Idle CPU is only an observation: it is NOT proof that the screen is visible.
"""
import argparse
import json
import os
import select
import struct
import time


def process_table():
    table = {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % name) as handle:
                raw = handle.read()
            end = raw.rfind(")")
            fields = raw[end + 2:].split()
            table[int(name)] = {
                "name": raw[raw.find("(") + 1:end],
                "state": fields[0], "ppid": int(fields[1]),
                "cpu_ticks": int(fields[11]) + int(fields[12]),
                "start_ticks": int(fields[19]),
            }
        except (OSError, ValueError, IndexError):
            # /proc entries may disappear between enumeration and read.
            continue
    return table


def descendants(table, parent):
    selected = {parent}
    while True:
        extra = {pid for pid, row in table.items() if row["ppid"] in selected}
        if extra <= selected:
            return selected
        selected |= extra


def resources(pid):
    root = "/proc/%d" % pid
    try:
        with open(root + "/cmdline", "rb") as handle:
            encyclopedia = b"/Encyclopedia/app.py" in handle.read()
        # This console's kernel omits wchan; optional metadata must not hide
        # successful command-line detection or other process observations.
        try:
            with open(root + "/wchan") as handle:
                wait = handle.read().strip()
        except OSError:
            wait = None
        with open(root + "/maps") as handle:
            loaded = sorted({line.split()[-1].rsplit("/", 1)[-1]
                             for line in handle if "libSDL" in line})
        devices = []
        for name in os.listdir(root + "/fd"):
            try:
                target = os.readlink(root + "/fd/" + name)
                if target.startswith(("/dev/dri/", "/dev/input/", "/dev/mali")):
                    devices.append(target)
            except OSError:
                continue
        return {"encyclopedia": encyclopedia, "wait": wait,
                "sdl": loaded, "devices": sorted(set(devices))}
    except OSError:
        return {"unreadable_or_exited": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-pid", type=int, required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--seconds", type=float, default=90)
    args = parser.parse_args()
    if not 0 < args.seconds <= 180:
        parser.error("duration must be greater than zero and at most 180 seconds")
    event = struct.Struct("llHHi")
    start = time.monotonic()

    def emit(kind, **values):
        values.update(kind=kind, elapsed=round(time.monotonic() - start, 4))
        print(json.dumps(values, sort_keys=True), flush=True)

    fd = os.open(args.input, os.O_RDONLY | os.O_NONBLOCK)
    previous = {}
    next_sample = 0
    seen_app_at = None
    emit("ready", parent_pid=args.parent_pid, input=args.input,
         clock_ticks=os.sysconf("SC_CLK_TCK"), event_bytes=event.size)
    try:
        while time.monotonic() - start < args.seconds:
            ready, _, _ = select.select([fd], [], [], 0.05)
            if ready:
                raw = os.read(fd, event.size * 64)
                for offset in range(0, len(raw), event.size):
                    if len(raw) - offset < event.size:
                        raise RuntimeError("partial input event")
                    _, _, kind, code, value = event.unpack_from(raw, offset)
                    if kind == 1:
                        emit("button", code=code, value=value)
            now = time.monotonic()
            if now < next_sample:
                continue
            next_sample = now + 0.1
            table = process_table()
            if args.parent_pid not in table:
                emit("parent_missing")
                break
            current = {}
            for pid in sorted(descendants(table, args.parent_pid)):
                if pid not in table:
                    continue
                row = dict(table[pid], **resources(pid))
                current[pid] = row
                if row != previous.get(pid):
                    emit("process", pid=pid, **row)
                if row.get("encyclopedia") and seen_app_at is None:
                    seen_app_at = now
            for pid in previous.keys() - current.keys():
                emit("process_gone", pid=pid)
            previous = current
            if seen_app_at is not None and now - seen_app_at > 15:
                emit("post_launch_window_complete")
                break
    finally:
        os.close(fd)
        emit("finished")


if __name__ == "__main__":
    main()
