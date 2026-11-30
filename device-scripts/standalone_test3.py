#!/usr/bin/env python3
"""Row Stack as the ONLY front-end, with the owner watching and pressing buttons.

90 seconds with EmulationStation stopped. Tests the two things the estimate priced
at zero: can Row Stack draw the screen alone, and does the gamepad still work when
Row Stack is not EmulationStation's child.

Samples memory/CPU while it runs, so we also learn what Row Stack costs standalone.
ALWAYS restarts EmulationStation, including on an exception.
"""
import subprocess
import time

APP = "/roms/tools/RowStack"
LAUNCHER = "/roms/tools/RowStack.sh"
RUN_SECONDS = 90


def sh(cmd, timeout=150):
    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        out = p.communicate(timeout=timeout)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        out = b"<timeout>"
    return p.returncode, out.decode("utf-8", "replace").strip()


def es_state():
    return sh("systemctl is-active emulationstation")[1]


def restore():
    print("\n-- RESTORING EMULATIONSTATION --")
    sh("sudo pkill -f 'app.py --root' ; sudo pkill -f RowStack.sh")
    time.sleep(2)
    sh("sudo systemctl start emulationstation")
    for _ in range(40):
        if es_state() == "active":
            break
        time.sleep(1)
    print("emulationstation: %s" % es_state())


def main():
    print("stopping EmulationStation - screen goes black briefly")
    sh("sudo systemctl stop emulationstation", timeout=90)
    time.sleep(4)
    print("emulationstation: %s" % es_state())
    print("free memory with it stopped: %s" % sh("free -m | sed -n 2p")[1])

    print("\n>>> LAUNCHING ROW STACK - PRESS BUTTONS, MOVE AROUND, OPEN A ROW <<<\n")
    sh("sudo systemd-run --no-block --unit=rowstack-standalone-test %s" % LAUNCHER)

    peak_rss = 0
    started = None
    for i in range(RUN_SECONDS // 5):
        time.sleep(5)
        pid = sh("pgrep -f 'app.py --root' | head -1")[1]
        if not pid:
            print("  t+%02ds  not running" % ((i + 1) * 5))
            continue
        if started is None:
            started = (i + 1) * 5
        rss = sh("awk '/VmRSS/{print $2}' /proc/%s/status 2>/dev/null" % pid)[1]
        state = sh("awk '/^State:/{print $2}' /proc/%s/status 2>/dev/null" % pid)[1]
        rss_i = int(rss) if rss.isdigit() else 0
        peak_rss = max(peak_rss, rss_i)
        print("  t+%02ds  pid %s  %6.1f MB  state %s" % ((i + 1) * 5, pid, rss_i / 1024.0, state))

    print("\n=== RESULT ===")
    if started is None:
        print("Row Stack NEVER started standalone.")
    else:
        print("Row Stack ran standalone. peak memory %.1f MB" % (peak_rss / 1024.0))
        print("(EmulationStation was using 241 MB during a game, for comparison)")

    print("\n--- app.log (last 25) ---")
    print(sh("sudo tail -25 %s/app.log" % APP)[1] or "(empty - it was still running)")


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:
        print("\n!! %s: %s" % (type(exc).__name__, exc))
    finally:
        restore()
        subprocess.call("sudo systemctl reset-failed rowstack-standalone-test 2>/dev/null",
                        shell=True)
