"""settings.py - the System row (Row Stack SPEC.md, owner ruling 2026-09-13: simple connections
only). Five sections shown like consoles: Network management, Performance, Library management,
File management, Tools. Reads and applies each item's state; never modifies a system component
beyond the exact device paths named in SECTIONS. Pure stdlib, Python 3.7.5 syntax only.

Owner ruling 2026-09-13 (overrides SPEC.md's older Wi-Fi design): Wi-Fi is a PLAIN On/Off switch
(nmcli radio wifi), never the three-state Off-at-boot picker, never Wifi-Toggle.sh, no "Restart
needed" cue and no blacklist. Any item whose read/apply could not be derived from a script this
seat could actually read is an "app" item that opens the existing script instead of a switch or
choice - see ../out/settings.md for exactly which items that applies to and why.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from xml.etree import ElementTree as ET

import es_collections
import labels
import library

# ---------------------------------------------------------------- data

# jsm items open one of JSM's own screens (App carries the mapping) instead of a shell script;
# their description text is copied from JSM's app.py HOME_HELP (library/dup/health/reports/delete).
_JSM_HELP = {
    "dup": "Games that sit on more than one system. Open a group to see every copy and tag the "
           "extras delete (L1) - keep the copy on the system that runs it best.",
    "delete": "Deletes the games tagged delete from the card, with their menu rows and pictures. "
              "No undo here, but the PC library keeps its copy. Ports are skipped. "
              "Use it once you have finished tagging.",
    "health": "Checks the cards for problems: menu rows pointing at missing files, missing "
              "pictures, non-game rows, half-written menu lists. Only reads and writes a report. "
              "Use it after copying games or when a menu looks wrong. Never press Fix on dead rows "
              "with a card out.",
    "reports": "Every past Health run, with what is new and what got fixed since the run before. "
               "Open a problem to get its games in the Library list, ready to tag, collect or play.",
}

def _nearest_read(value_cmd, candidates):
    """A `read` shell command for a `choice` built from only a few rungs (owner ruling R8/R12,
    2026-09-14: brightness and volume are five-step choices, not a slider), where the LIVE value
    almost never lands exactly on one of them - the console runs brightness at 32 today against
    rungs 8/32/64/112/160, and volume at 59% against rungs 0/25/50/75/100. `_read_spec` matches a
    `read` command's stdout to an exact entry of "values"; without this, a live value between two
    rungs matches none of them and the row shows nothing. `value_cmd` must print the raw current
    value (digits only) on stdout - the `case` guard turns an empty or non-numeric answer (the
    command missing off-device, the file absent) into a clean exit 1, so `_read_spec` sees "could
    not run" and returns None, the same "unknown, never a confident lie" contract every other read
    already follows; it never invents a fake rung."""
    return ('v=$(%s); case "$v" in \'\'|*[!0-9]*) exit 1;; esac; best=%s; bd=999999; '
            'for c in %s; do d=$((v-c)); [ $d -lt 0 ] && d=$((0-d)); '
            'if [ $d -lt $bd ]; then bd=$d; best=$c; fi; done; echo $best'
            % (value_cmd, candidates[0], " ".join(candidates)))


# The states each systemctl verb PRINTS, split into "yes" and a real "no". Everything else a
# verb can print - `activating`, `reloading`, `linked`, `bad`, or nothing at all - is unknown,
# and `_unit_read` below turns it into exit 2 so the row draws "?" instead of a flat "Off".
# The "yes" sets are exactly the states `systemctl -q <verb>` itself exits 0 for today, so no
# row changes what it says about a unit that is installed and answering.
_UNIT_STATES = {
    "is-active": ("active",
                  "inactive|failed|deactivating"),
    "is-enabled": ("enabled|enabled-runtime|static|indirect|generated|transient|alias",
                   "disabled|masked|masked-runtime"),
}


def _unit_read(verb, unit, absent=2):
    """A `read` command for a switch backed by a systemd unit, whose exit code is 0 ON, 1 a real
    OFF and anything else UNKNOWN - the three answers `_read_spec`'s bare-`read` form now needs
    (item C2, 2026-09-15).

    It keys on the WORD systemctl prints, NEVER on systemctl's own exit code, and that is the
    whole point: `is-enabled` exits 1 both for a unit that is genuinely disabled and for one that
    is not installed at all on older systemd, and 4 for the missing one on newer, so the code
    cannot tell "the answer is no" from "there is nothing here to ask". The printed states are
    documented and stable across every systemd in play. `-q` is dropped for the same reason - it
    suppresses exactly the word being read.

    The LoadState guard runs FIRST because `systemctl is-active` on a unit that does not exist
    prints `inactive`, which is indistinguishable from an installed unit that is simply stopped.
    Three rows hang on this today (`arkos_sd.service`, `firstboot`, `gamma-correction.service`);
    two more did until 2026-09-16, when `play-video.service` went with the "While it starts up"
    folder (R2.1) and `bluetooth` with the Bluetooth switch (R23.1). The 2026-09-15 sweep could not settle
    whether any of them is installed on this console at all - they are listed under "could not be
    verified" in archives/gaming-records/rowstack-build/rowstack-bugsweep-20260915/out/s4-bad-readings.md. That open question is
    now CLOSED: on 2026-09-16 all five were read over SSH from the owner's running console -

        arkos_sd.service          loaded, enabled   - reads correctly today
        firstboot.service         loaded, disabled  - reads correctly today
        play-video.service        loaded, disabled  - reads correctly today
        gamma-correction.service  LoadState=not-found, absent from `list-unit-files`
        bluetooth                 only `bluetooth.target` (static), no `bluetooth.service` - so
                                  "?" is the HONEST answer, there is no Bluetooth stack here

    Four of the five are right as they stand. Only gamma needed a change, and it is NOT made
    here - see `_unit_read_absent_off` below. An absent unit keeps drawing "?" instead of a
    confident "Off" for every other caller; `show -p LoadState` is used rather than `--value`
    because `--value` needs systemd 230+ while the `LoadState=` prefix has been printed by every
    version.

    `absent` is the exit code for a unit that is not loaded, and defaults to 2 (UNKNOWN).
    `_unit_read_absent_off` is the only caller that passes anything else."""
    yes, no = _UNIT_STATES[verb]
    return ("systemctl show -p LoadState %s 2>/dev/null | grep -q '=loaded$' || exit %d; "
            'case "$(systemctl %s %s 2>/dev/null)" in %s) exit 0;; %s) exit 1;; *) exit 2;; esac'
            % (shlex.quote(unit), absent, verb, shlex.quote(unit), yes, no))


def _unit_read_absent_off(verb, unit):
    """`_unit_read` for the one unit whose ABSENCE is the vendor's own encoding of "off": a unit
    that is not loaded exits 1 (a real OFF) instead of 2 (unknown).

    Used by the "Lift dark colours" (gamma) row ONLY. That row's own `off` command DELETES the
    unit file - /opt/system/Tools/Gamma/'Disable Gamma Correction.sh.hidden' reads, in full:

        sudo systemctl disable gamma-correction.service
        sudo rm -v /etc/systemd/system/gamma-correction.service
        ./gamma -s 1

    and its `on` command copies that unit file back in before enabling and starting it. So for
    THIS row "not installed" IS "off" - there is no third state left to be unsure about.
    Measured on the owner's console over SSH 2026-09-16: `systemctl show -p LoadState --value
    gamma-correction.service` printed `not-found` while the feature was plainly off, and the row
    drew "?" instead of "Off". That is the bug this exists to fix, and the reason this one row
    differs from its siblings - it is not an oversight.

    This must NOT spread: nothing deletes the unit on the way off for the other units
    `_unit_read` serves, so for them absence genuinely stays unknown."""
    return _unit_read(verb, unit, absent=1)



# Every command `_either` builds is run by the STAGED path (es_collections._apply_scripts, with
# EmulationStation already stopped by RowStack.sh) - `_run_item_cmd`'s `"stage": True` branch is
# _either's only consumer. Almost every stock ArkOS script it names ends on
# `sudo systemctl restart emulationstation`, and RowStack.sh ALREADY owns that restart: it stops
# EmulationStation, applies, and starts it again. Leaving the stock line in meant the script
# started EmulationStation back up in the MIDDLE of the apply - once per staged row, so a sitting
# that touched N rows paid N full 15-30 s restarts before it settled (2026-09-15: fourteen of
# them, the "EmulationStation reboots nonstop" the owner reported).
#
# So the line is DROPPED from the script body before it runs. The pattern is ANCHORED on purpose -
# it matches a whole line that is nothing but that command, and therefore does NOT touch
# `Enable Quick Mode.sh`'s `echo '  echo "sudo systemctl stop emulationstation" | tee …'` lines
# (which WRITE a generated script and must survive verbatim) nor a backgrounded
# `systemctl restart emulationstation &  # comment`. Verified against every script these rows
# name: the line is flat and last in all of them. (`DeviceType/*.sh` was on that list too, as
# the one place the line sat mid-block. Those three stopped running through `_either` on
# 2026-09-15, when the handheld-model row became a folder of press-and-answer `app` rows - they
# now run stock and unedited, restart line included, in front of the owner.)
_DROP_ES_RESTART = ("'/^[[:space:]]*(sudo[[:space:]]+)?systemctl[[:space:]]+"
                    "(restart|start|stop)[[:space:]]+emulationstation[[:space:]]*$/d'")


def _either(*paths):
    """A shell command that runs the FIRST of `paths` that exists, with EmulationStation's own
    restart lines stripped out of it (see `_DROP_ES_RESTART` above - that is why the script body
    is piped through `sed` instead of exec'd directly).

    Five of these settings are self-replacing pairs: running one installs its opposite and deletes
    itself, so only ONE half is on disk at a time and which half it is IS the current state. A
    command naming a fixed half therefore fails half the time with "not found". Every path is
    single-quoted because eight of these file names contain a space - the same unquoted-path bug
    that made the 2026-09-13 build report success while running nothing.

    ONE path is legal and means "this script, or fail loudly" - a row whose script has no
    self-replacing twin still routes through here so it gets the same restart-stripping."""
    tries = " ".join("'%s'" % p for p in paths)
    return ('for f in %s; do [ -f "$f" ] && exec bash -c "$(sed -E %s "$f")"; done; '
            'echo "no such script on this card" >&2; exit 1' % (tries, _DROP_ES_RESTART))


# The power actions, listed in the Start menu (owner ruling 2026-09-15 night: "shutdown, restart
# and sleep should be in the start button, not in the device menu" - it supersedes R13's place for them,
# the end of the Device card). `confirm: True`, not `danger: True` - none of these can hurt you or lose
# anything, they just should not fire on a stray A press. `cmd` (not `path`): there is no Tools-menu
# script behind any of them. EVERY row here writes the staged edits first (`RowStack.sh --save`): Row
# Stack has no Exit, and these are the deliberate ways to leave it.
# ORDER: lightest first (owner 2026-09-16). Restart Row Stack only replaces the front-end; Turn off and
# Restart take the whole console down with it.
# WARNING: the `--save` prefix is NOT belt-and-braces on the restart row, it is the only save that
# happens.
# RowStack.sh's after-app.py block that applies staged edits is inside `if pidof emulationstation`,
# i.e. it runs ONLY when Row Stack was opened from EmulationStation - as the front-end it never runs,
# and `systemctl restart` SIGTERMs the whole unit cgroup (RowStack.sh included) before those lines
# could be reached anyway. Without `--save` the edits would sit staged until the next launch's
# `save_staged` net picked them up.
POWER_ITEMS = [
    {"key": "restart_app", "name": "Restart Row Stack", "type": "app", "confirm": True,
     "cmd": "/roms/tools/RowStack.sh --save; systemctl restart emulationstation",
     "desc": "Restarts Row Stack only - the console stays on. Use it when the menu itself is "
             "acting up, or after a change that asks for a fresh start. It takes about 15 seconds "
             "and whatever is on the screen now is thrown away. Nothing else on the console "
             "restarts, so anything you are connected to from your computer stays connected."},
    {"key": "restart", "name": "Restart console", "type": "app", "confirm": True,
     "cmd": "/roms/tools/RowStack.sh --save; systemctl reboot",
     "desc": "Turns the console off and straight back on. Use it when the console is acting up and "
             "a fresh start might fix it. This is the one power action the power button cannot do "
             "for you."},
    {"key": "power_off", "name": "Shut down console", "type": "app", "confirm": True,
     "cmd": "/roms/tools/RowStack.sh --save; systemctl poweroff",
     "desc": "Turns the console off completely. Use it when you are done playing for a while. The "
             "power button on the console already does this too - reach for this row only when you "
             "would rather not find the button."},
    # No Sleep row (owner ruling D38, 2026-09-15, requirements S 21 R21.2): a SHORT press of the
    # console's power button already suspends it - the owner tested it on the handheld - so the row
    # was a second way to do what the button does. Turn off and Restart stay because the button
    # cannot do them.
]

# EmulationStation's per-game speed (the `%GOVERNOR%` its launch commands carry): the three values its
# own binary accepts, in the labels the old Performance row already used.
GOVERNOR_OPTS = ["Battery saving", "Automatic", "Full speed"]
GOVERNOR_VALUES = ["powersave", "ondemand", "performance"]

# ---- generated block: SECTIONS ----
# One reset-emulator row per emulator. Table, not nine hand-written dicts: the rows differ only in
# which emulator they name, and a table keeps the nine descriptions honest about what each one loses.
_RESETS = [
    ("reset_drastic", "Nintendo DS settings", "Restore Default Drastic Settings.sh",
     "Puts the Nintendo DS emulator back to how it came. Use it when you have changed its "
     "buttons or screen layout and cannot get them back. What you set is lost."),
    ("reset_gzdoom", "GZDoom settings", "Restore Default GZdoom Settings.sh",
     "Puts the newer Doom engine back to how it came. Use it when Doom stops behaving and you "
     "have been changing its options. What you set is lost."),
    ("reset_lzdoom", "LZDoom settings", "Restore Default LZdoom Settings.sh",
     "Puts the lighter Doom engine back to how it came. This is the one older Doom games use. "
     "What you set is lost."),
    ("reset_ppsspp", "PSP buttons", "Restore Default PPSSPP Controls.sh",
     "Throws away your PlayStation Portable button layout so it is built fresh next time. Use "
     "it when the PSP buttons are wrong and you cannot fix them. There is no copy kept."),
    ("reset_ra", "Main emulator settings", "Restore Default Retroarch Settings.sh",
     "Puts the emulator that runs most systems back to how it came. Use it when something you "
     "changed broke games across several systems at once."),
    ("reset_ra_core", "Main emulator, systems", "Restore Default Retroarch Core Settings.sh",
     "Puts back the per-system options of the emulator that runs most systems, leaving its "
     "general settings alone. Use it when only one system misbehaves."),
    ("reset_ra32", "Older emulator", "Restore Default Retroarch32 Settings.sh",
     "Same as the main emulator reset, for the older build a few systems still use. Use it when "
     "those systems break and the main reset changed nothing."),
    ("reset_ra32_core", "Older, per system", "Restore Default Retroarch32 Core Settings.sh",
     "Puts back the per-system options of that older build. Use it when one of the systems it "
     "runs misbehaves."),
]

SECTIONS = [
    {
        # Owner ask 2026-12-24: the albums leave Screen and sound for a card of their own, FIRST in
        # the row, so it is the card the cursor lands on when the System row is first reached.
        # Its rows: the Picture show's seconds, the loading screens (a folder, each one on or off
        # by itself, apart from the albums), then one row per album, filled at runtime by
        # ui_rows._album_items() from albums.list_albums(): A turns it on or off, → opens it.
        # Albums are folders of pixel-art PNGs put on the card under tools/RowStack/data/albums/<name>/.
        "key": "albums",
        "name": "Albums",
        "items": [
            {"key": "saver_seconds", "name": "Seconds per picture", "type": "seconds",
             "desc": "How long the Select button's picture show stays on each picture before the "
                     "next one. Left and right change it; the shortest is 2 seconds."},
            {"key": "loading_screens", "name": "Loading screens", "type": "folder",
             "items": [],
             "desc": "The pictures shown while a game or a page loads. Each one is on or off by "
                     "itself, so changing the albums below never changes them. With none on, the "
                     "built-in race shows."},
        ],
    },
    {
        "key": "network",
        "name": "Network",
        # ⚠ The two switches' "path" pairs are NOT run any more (owner ruling 2026-09-14: bypass
        # the stock scripts - see _apply_wifi / _apply_remote). They are still READ, by the
        # "Replaces:" line ui_rows draws. Deleting them blanks it.
        "items": [
            {"key": "wifi", "name": "Wi-Fi", "type": "switch",
             "path": ["./Tools/Network/Enable Wifi.sh", "./Tools/Network/Disable Wifi.sh"],
             "replaces": "Enable Wifi.sh / Disable Wifi.sh",
             "desc": "Connects the console to your home network, and turns on Remote access "
                     "(SSH) and Tailscale with it, so a computer can reach the console from the "
                     "same Wi-Fi or from anywhere. Off turns all three off and makes a charge "
                     "last longer."},
            # "Join a Wi-Fi network" until 2026-09-16 (R3.1): checked against the script it opens,
            # that name understated it - the tool also disconnects and forgets saved networks.
            {"key": "manage_networks", "name": "Manage Wi-Fi", "type": "app",
             "path": "./Tools/Network/Wifi.sh",
             "desc": "Joins a Wi-Fi network, or forgets one you no longer use. Use it the first "
                     "time you connect, when you are somewhere new, or to clear out networks you "
                     "have left behind."},
            {"key": "network_info", "name": "Network details", "type": "info",
             "lines": "network",
             "desc": "Shows the addresses this console answers to: one for the same Wi-Fi, and "
                     "one for Tailscale from anywhere. Use it when a computer needs to know "
                     "where to find the console."},
            # The two remote-access rows are a PAIR and their descriptions are written against each
            # other (owner ruling 2026-09-16): the only thing that separates them is WHERE the
            # other computer is, so each one names that first and neither can be read alone.
            {"key": "remote", "name": "Remote access (SSH)", "type": "switch",
             "path": ["./Tools/Network/Enable Remote Services.sh",
                      "./Tools/Network/Disable Remote Services.sh"],
             "replaces": "Enable Remote Services.sh / Disable Remote Services.sh",
             "desc": "Lets a computer on the SAME Wi-Fi as this console reach it. Turn it on when "
                     "you want to copy things across without taking the card out. It comes on by "
                     "itself whenever Wi-Fi connects."},
            {"key": "change_password", "name": "SSH password", "type": "app",
             "path": "./Tools/Network/Change Password.sh",
             "desc": "Opens a box to set a new password - the one a computer on the same Wi-Fi is "
                     "asked for when it reaches this console. Worth doing once, so it is not left "
                     "on the factory one."},
            {"key": "tailscale", "name": "Tailscale", "type": "switch",
             "desc": "Lets a computer on a DIFFERENT network reach this console - from another "
                     "house, another city, anywhere with internet. Turn it on when you are away "
                     "from home and something needs to reach the console. Both machines have to "
                     "be signed in to the same Tailscale account. It comes on by itself whenever "
                     "Wi-Fi connects."},
            {"key": "tailscale_account", "name": "Tailscale account", "type": "app",
             "path": "./Tools/Network/Tailscale.sh",
             "desc": "Shows the address this console answers to from anywhere, and whether it is "
                     "signed in. Use it to sign in the first time, when you are somewhere new, or "
                     "to sign out."},
            # The Bluetooth switch and the "Pair Bluetooth device" row were DELETED from this card
            # on 2026-09-16 (owner ruling D46, requirements § 23 R23.1). Neither could ever have
            # worked: verified on the console 2026-09-15, this handheld has no Bluetooth radio, no
            # bluetooth.service to switch on, and no bluetoothctl for the pairing script to call.
            # Menu only - nothing was removed from the card. ⚠ And nothing is to be removed from
            # the console either (R23.2): its one Bluetooth package, libbluetooth3, is a dependency
            # of network-manager, so uninstalling it costs the handheld its Wi-Fi.
        ],
    },
    {
        "key": "performance",
        "name": "Performance",
        "items": [
            # The speed a GAME runs at - EmulationStation's own per-game speed, imported faithfully
            # (owner ruling 2026-09-15): the same es_settings.cfg keys, resolved per console by
            # `game_governor()` and put in place around every launch. It used to write the live
            # governor immediately, which the next launch would have undone. "Graphics behaviour"
            # was removed for the same reason: this one speed sets the graphics chip too.
            {"key": "governor", "name": "Speed in games", "type": "choice",
             "opts": GOVERNOR_OPTS, "values": GOVERNOR_VALUES,
             "setting": "GlobalPerformanceGovernor",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value

             "desc": "How fast every game runs, unless its console has its own speed below. "
                     "Battery saving holds the console at a low fixed speed: the charge lasts "
                     "longest, demanding games can stutter. Automatic speeds up as a game needs "
                     "it. Full speed is smoothest and drains the battery fastest. Used from the "
                     "next game you start."},
            {"key": "gov_consoles", "name": "Speed per console", "type": "folder",
             "items": [],  # filled from disk by _sync_governor_items()
             "desc": "A console that needs a different speed from the rest - for example full "
                     "speed for Nintendo 64 while everything else saves battery."},
            {"key": "zram", "name": "Squeezed memory", "type": "switch",
             "read": "grep -q '^/dev/zram0' /proc/swaps",
             "on": "modprobe zram; echo 1 > /sys/block/zram0/reset; "
                   "awk '/MemTotal/ {print int($2*512)}' /proc/meminfo > /sys/block/zram0/disksize; "
                   "mkswap /dev/zram0 && swapon -p 5 /dev/zram0",
             "off": "swapoff /dev/zram0; echo 1 > /sys/block/zram0/reset",
             "desc": "Squeezes more working memory out of the console by compressing part of "
                     "it. Try it if a demanding game stutters. It switches off again when the "
                     "console is powered down."},
            # ⚠ These two read and write the kernel's own speed table. They can only LOWER the
            # speed: the processor already sits at 1512000, which IS the factory ceiling this
            # hardware reports, so nothing here is an overclock. Going beyond factory needs a
            # device-tree edit, which `reference/performance-levers.md` refuses outright.
            {"key": "cpu_max", "name": "Processor speed limit", "type": "choice",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value
             "opts": ["1.0 GHz", "1.2 GHz", "1.25 GHz", "1.3 GHz", "Full speed"],
             "values": ["1008000", "1200000", "1248000", "1296000", "1512000"],
             "read": "cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq",
             "set": ["sh -c 'echo %s > /sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq'" % v
                     for v in ("1008000", "1200000", "1248000", "1296000", "1512000")],
             "desc": "Caps how fast the processor is allowed to run. Lower it to make a charge "
                     "last longer and the console run cooler; it cannot go above full speed. "
                     "Goes back to full when the console is switched off."},
            {"key": "gpu_max", "name": "Graphics speed limit", "type": "choice",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value
             "opts": ["400 MHz", "480 MHz", "Full speed"],
             "values": ["400000000", "480000000", "520000000"],
             "read": "cat /sys/class/devfreq/ff400000.gpu/max_freq",
             "set": ["sh -c 'echo %s > /sys/class/devfreq/ff400000.gpu/max_freq'" % v
                     for v in ("400000000", "480000000", "520000000")],
             "desc": "Caps how fast the graphics chip is allowed to run. Lower it for longer "
                     "battery on simple games. Goes back to full when the console is switched "
                     "off."},
            {"key": "arkmanager", "name": "Speed tuning", "type": "app",
             "path": "./Tools/System/ArkManager.sh",
             "desc": "The rest of the speed controls, including turning processor cores off "
                     "and the adaptor that turns a USB socket into Wi-Fi. The settings worth "
                     "reaching often are already rows above this one."},
        ],
    },
    {
        # Owner ruling R12 (docs/live/start-menu-rulings.md): a new card, not a
        # folder under an existing one, knowingly over the six-card count from the earlier session.
        "key": "screen_sound",
        "name": "Screen and sound",
        "items": [
            # Five rungs, not a slider (ruling R8 - the same `choice` pattern as the CPU/GPU speed
            # rows above). The live value is almost never exactly one of the five - the console
            # runs brightness at 32 and volume at 59% today - so `read` snaps to the closest rung
            # via `_nearest_read` instead of the plain exact-match every other choice row uses.
            {"key": "brightness", "name": "Brightness", "type": "choice",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value
             "opts": ["Dim", "Low", "Medium", "High", "Brightest"],
             "values": ["8", "32", "64", "112", "160"],
             "read": _nearest_read("cat /sys/class/backlight/backlight/brightness",
                                    ["8", "32", "64", "112", "160"]),
             "set": ["sh -c 'echo %s > /sys/class/backlight/backlight/brightness'" % v
                     for v in ("8", "32", "64", "112", "160")],
             "desc": "How bright the screen is. Dim saves the most battery and suits a dark "
                     "room, Brightest is for daylight outdoors, and Low, Medium and High sit "
                     "evenly between them."},
            # The four picture rows that used to sit in the Device card's "Screen and light"
            # folder (owner ruling D40: FLAT - four more rows, no folder). Order is R22.3:
            # screen before sound, and the dangerous one ends the screen block because it
            # restarts the console with no warning. The front light colour stayed behind on
            # the Device card (D31) - it is part of the console's body, not of the picture.
            {"key": "gamma", "name": "Lift dark colours", "type": "switch",
             # absent-means-off, NOT the usual absent-means-unknown: this row's own `off` script
             # deletes the unit file. See `_unit_read_absent_off`.
             "read": _unit_read_absent_off("is-enabled", "gamma-correction.service"),
             "on": "'/opt/system/Tools/Gamma/Enable Gamma Correction.sh.hidden'",
             "off": "'/opt/system/Tools/Gamma/Disable Gamma Correction.sh.hidden'",
             "desc": "Brightens the darker parts of the picture, which this screen needs. "
                     "Turn it on if dark games look muddy. It stays on afterwards."},
            {"key": "gamma_tune", "name": "Fine-tune the picture", "type": "app",
             "path": "./Tools/Screen/Gamma.sh",
             "desc": "Steps through brightness and colour settings with test pictures to "
                     "judge by. Everything here goes back when the console is switched "
                     "off, so it is safe to play with."},
            {"key": "nds_overlay", "name": "DS screen frame", "type": "switch",
             "read": "test -d /roms/nds/bg",
             "on": "'/opt/system/Advanced/NDS Overlays/Enable NDS Overlays.sh'",
             "off": "'/opt/system/Advanced/NDS Overlays/Disable NDS Overlays.sh'",
             "desc": "Draws a decorative frame around the two Nintendo DS screens. Turn it "
                     "off if you would rather have the picture as large as it goes."},
            {"key": "screen_timings", "name": "Screen timing", "type": "app",
             "path": "./Advanced/Screen - Switch to Original Screen Timings.sh",
             "danger": True,
             "desc": "Switches between two ways of driving the screen. Try the other one "
                     "if you see tearing or flicker. The console restarts the moment you "
                     "press this, with no warning."},
            {"key": "volume", "name": "Volume", "type": "choice",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value
             "opts": ["Silent", "Quiet", "Medium", "Loud", "Loudest"],
             "values": ["0", "25", "50", "75", "100"],
             "read": _nearest_read(
                 "amixer -c 0 sget 'Playback' | awk -F'[][%]' '/%/{print $2; exit}'",
                 ["0", "25", "50", "75", "100"]),
             "set": ["amixer -c 0 sset 'Playback' " + v + "%"
                     for v in ("0", "25", "50", "75", "100")],
             "desc": "How loud the console is. Silent is no sound at all, Loudest is as loud "
                     "as it goes, and Quiet, Medium and Loud sit evenly between them."},
            {"key": "sound_output", "name": "Sound output", "type": "choice",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value
             "opts": ["Off", "Speaker", "Headphones", "Speaker and headphones"],
             "values": ["OFF", "SPK", "HP", "SPK_HP"],
             "read": "amixer -c 0 sget 'Playback Path' | awk -F \"'\" '/Item0:/{print $2}'",
             "set": ["amixer -c 0 sset 'Playback Path' " + v
                     for v in ("OFF", "SPK", "HP", "SPK_HP")],
             "desc": "Where sound comes out. Speaker is the console itself, Headphones a "
                     "pair plugged in, and Speaker and headphones is both at once. Off silences "
                     "everything - pick it only on purpose."},
        ],
    },
    {
        "key": "themes",
        "name": "Themes",
        # Owner ruling 2026-09-14: the skins are NOT nested - the section IS the list, every skin a
        # row, filled at runtime by _sync_theme_items(), so a skin dropped onto the card needs no
        # code change. Named "Look" until 2026-09-16, when R2.1 removed the one folder above the
        # skins and R2.2 made the name say what the card has always been: the list of skins.
        "items": [],
    },
    {
        # Owner ruling R12/R3 (docs/live/start-menu-rulings.md): its own card,
        # per-console only - never per-game. Rows are filled from disk at runtime by
        # _sync_emulator_items(), same pattern as the Themes card above; a console with
        # only one (emulator, core) combination has nothing to pick and gets no row.
        "key": "emulators",
        "name": "Emulators",
        "items": [],  # filled from disk by _sync_emulator_items()
    },
    {
        "key": "library",
        "name": "Library",
        "items": [
            {"key": "dup", "name": "See duplicates", "type": "app", "jsm": "dup",
             "desc": "Finds games you hold more than one copy of, across different systems. Use "
                     "it to pick the copy worth keeping and mark the rest to go."},
            {"key": "delete", "name": "Delete marked", "type": "app", "jsm": "delete",
             "danger": True,
             "desc": "Removes every game you marked to go, with its menu entry and picture. "
                     "There is no undo here, though your computer still holds its copy."},
            {"key": "health", "name": "Game lists health", "type": "app", "jsm": "health",
             "desc": "Looks for trouble in your game lists: entries pointing at games that are "
                     "gone, missing pictures, things that are not games. Use it after adding or "
                     "moving games, or when a list looks wrong."},
            {"key": "reports", "name": "Health reports", "type": "app", "jsm": "reports",
             "desc": "Every check you have run before, and what changed since the one before "
                     "it. Use it to see whether a problem actually got fixed."},
            {"key": "quick_mode", "name": "Boot from last game", "type": "switch",
             "path": "./Advanced/Enable Quick Mode.sh",
             "read": _unit_read("is-enabled", "firstboot"),
             # Only one half of the pair exists at a time - each installs its opposite and deletes
             # itself - so both directions run whichever file is there. Quoted: the names have spaces.
             "on": _either("/opt/system/Advanced/Enable Quick Mode.sh",
                           "/opt/system/Advanced/Disable Quick Mode.sh"),
             "off": _either("/opt/system/Advanced/Enable Quick Mode.sh",
                            "/opt/system/Advanced/Disable Quick Mode.sh"),
             "stage": True,
             "desc": "Powers on straight into the game you were last playing, instead of the "
                     "menu. Use it if you mostly play one thing. The console restarts when you "
                     "leave this screen."},
            {"key": "clear_played", "name": "Clear last played", "type": "app",
             "path": "./Advanced/Clear Last Played Collection.sh", "danger": True,
             "desc": "Forgets which games you have played and when, for every system at once. "
                     "Use it for a clean slate. It cannot be undone."},
        ],
    },
    {
        "key": "files",
        "name": "Files",
        "items": [
            {"key": "file_manager", "name": "File browser", "type": "app",
             "path": "./Tools/Files/File Manager.sh",
             "desc": "Looks through everything stored on the console and lets you copy, move or "
                     "delete it. Use it when you need to shift something by hand."},
            {"key": "351files", "name": "File browser 2", "type": "app",
             "path": "./Tools/Files/351Files.sh",
             "desc": "A second file browser that is quicker with the buttons and shows two "
                     "panels side by side. Use whichever you get on with."},
            # ONE switch, not the stock pair of rows (owner 2026-09-14: "doesn't it make sense
            # to make the usb stick an on/off button?"). It does: the state is genuinely readable
            # from the mount, and two rows for one thing was the worse answer. Both stock scripts
            # are non-interactive - they only print to the terminal - so their logic is lifted
            # here rather than launched, which keeps their output off the owner's screen and lets
            # a real failure ("target is busy") reach him as the row's own message.
            {"key": "usb", "name": "USB stick", "type": "switch",
             "read": "mountpoint -q /mnt/usbdrive",
             # _run_item_cmd reports the LAST line of stderr, so both failures a person can
             # actually cause are caught here and worded plainly. Without these the owner reads
             # the kernel's own text: "unknown filesystem type ''" for no stick at all, and
             # "target is busy" for a file browser still sitting in the folder.
             "on": "[ -b /dev/sda1 ] || { echo 'No USB stick is plugged in' >&2; exit 1; }; "
                   "mkdir -p /mnt/usbdrive; fs=$(lsblk -no FSTYPE /dev/sda1); "
                   "[ \"$fs\" = ntfs ] && fs=ntfs-3g; "
                   "case \"$fs\" in vfat|fat16|fat32|ntfs-3g) cs=',iocharset=iso8859-1';; "
                   "*) cs='';; esac; "
                   "mount -t \"$fs\" /dev/sda1 /mnt/usbdrive -o uid=1002,gid=1002$cs",
             # Already unmounted is SUCCESS, not a failure: without the first test, turning off
             # a stick that was never on reported "something is still using it", which is both
             # wrong and alarming.
             "off": "mountpoint -q /mnt/usbdrive || exit 0; "
                    "umount /mnt/usbdrive 2>/dev/null || { "
                    "echo 'Something is still using the stick - close the file browser first' "
                    ">&2; exit 1; }",
             "desc": "Makes a USB stick readable so you can copy things on or off it. Plug the "
                     "stick in, turn this on, then use a file browser above. Turn it off before "
                     "pulling the stick out, or the last thing you copied may not be there."},
            {"key": "sd", "name": "Memory cards", "type": "folder",
             "desc": "Which memory card your games are read from.",
             "items": [
                 {"key": "sd_merge", "name": "Both cards as one", "type": "app",
                  "path": "./Tools/Files/ArkOS Dual SD Manager.sh",
                  "read": _unit_read("is-active", "arkos_sd.service"),
                  "desc": "Shows the games on both memory cards as a single library, so you "
                          "never have to think about which card a game is on. This is how your "
                          "console is set up now."},
                 {"key": "sd_sync", "name": "Keep saves matched", "type": "app",
                  "path": "./Tools/Files/ArkOS Dual SD Manager.sh",
                  "read": "test -e /etc/arkos_sd_sync_enabled",
                  "blocked_by": {"key": "sd_merge", "when": False,
                                 "why": "Turn on both cards as one library first."},
                  "desc": "Keeps your saved games the same on both cards, so either card has "
                          "them. Only worth it if you swap cards between machines."},
                 {"key": "sd_source", "name": "Which card for games", "type": "app",
                  "path": "./Advanced/Switch to SD2 for Roms.sh", "danger": True,
                  "blocked_by": {"key": "sd_merge", "when": True,
                                 "why": "Both cards are shown as one library. Turn that off "
                                        "first - these two do the same job and fight."},
                  "desc": "Reads your games from the first card, the second, or both. Leave it "
                          "alone while both cards are shown as one library. Changing it "
                          "restarts the console and currently drops Row Stack off the home "
                          "screen until that is fixed."},
             ]},
            {"key": "psx_m3u", "name": "PlayStation discs", "type": "folder",
             "desc": "Makes a game that came on several discs show up as one entry.",
             "items": [
                 {"key": "psx_m3u_make", "name": "Group multi-disc games", "type": "app",
                  "path": "./Tools/Files/PS1 - Generate m3u files.sh",
                  "desc": "Joins a game's discs so it shows once in the list instead of once "
                          "per disc. Clear the old groupings first, or you get duplicates."},
                 {"key": "psx_m3u_clear", "name": "Undo the grouping", "type": "app",
                  "path": "./Tools/Files/PS1 - Delete m3u files.sh",
                  "desc": "Puts every disc back as its own entry. Use it before grouping them "
                          "again."},
             ]},
        ],
    },
    {
        "key": "device",
        "name": "Device",
        "items": [
            # Owner rulings D30 and D34-D36 (docs/cosmetics-requirements.md
            # § 20, R20.1/R20.2): an `info` row - a pop-up drawn by Row Stack itself - and NOT
            # an `app` row any more. It used to run the card's own "System Info.sh", which hands
            # the screen over to the console's plain text display and comes back, downloads a
            # panel database from the internet on every run, and reports NOTHING for either
            # memory card and "Unknown" for the system version: it asks for the cards at /roms
            # and /roms2, and on this console /roms is a MERGED VIEW of both cards (not a disk,
            # so it resolves to none) and nothing is mounted on /roms2 at all. about_lines()
            # reads the real mount points, /proc/meminfo, the thermal sensor and /etc/os-release
            # in Python instead. No battery line - it is already in the header (D30).
            {"key": "system_info", "name": "About this console", "type": "info",
             "desc": "Shows how full each memory card is, how much memory is free, how warm "
                     "the console is and which system it runs. Use it when you need to know "
                     "how much room is left."},
            {"key": "controls", "name": "Buttons and sticks", "type": "folder",
             "desc": "What the buttons do, and fixing them when they stop doing it.",
             "items": [
                 {"key": "controller_test", "name": "Test the buttons", "type": "app",
                  "path": "./Advanced/Controls/Controller Tester.sh",
                  "desc": "Lights up each button and stick as you press it. Use it to check "
                          "whether a button that feels dead really is."},
                 {"key": "fix_hotkeys", "name": "Repair shortcuts", "type": "app",
                  "path": "./Advanced/Controls/Fix Global Hotkeys.sh",
                  "desc": "Puts back the button combinations that quit a game or save your "
                          "place, when they stop responding."},
                 {"key": "ecwolf_stick", "name": "Wolfenstein stick", "type": "switch",
                  "read": "grep -q 'JoystickEnabled = 1' /home/ark/.config/ecwolf/ecwolf.cfg",
                  "on": "'/opt/system/Advanced/Reset Emulators/Restore ECWolf Joystick.sh'",
                  "off": "sed -i 's/JoystickEnabled = 1/JoystickEnabled = 0/' "
                         "/home/ark/.config/ecwolf/ecwolf.cfg",
                  "desc": "Lets you aim with the stick in Wolfenstein instead of only the pad."},
                 {"key": "ports_sdl", "name": "Graphics code", "type": "app",
                  "path": "./Advanced/Change Ports SDL.sh",
                  "desc": "Which version of the shared graphics code the rebuilt games use. "
                          "Change it only when one of those games refuses to start."},
             ]},
            # Owner ruling D31: the front light is a lone row on THIS card while the four
            # picture rows move to Screen and sound (R20.4) - "a lone row in the device. It's
            # not the screen, it's a light in the device." The "Screen and light" folder that
            # held all five is gone with them, flat onto that card (D40), so there is nothing
            # left to rename.
            {"key": "led", "name": "Front light colour", "type": "choice",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value
             "opts": ["Red", "Blue"], "values": ["1", "0"],
             "read": "cat /sys/class/gpio/gpio77/value",
             "set": [_either("/opt/system/Tools/Screen/Change LED to Red.sh",
                             "/opt/system/Tools/Screen/Change LED to Blue.sh")] * 2,
             "stage": True,
             "desc": "The colour of the small light on the front of the console. The "
                     "console restarts when you change it."},
            {"key": "change_time", "name": "Date and time", "type": "app",
             "path": "./Tools/System/Change Time.sh",
             "desc": "Sets the clock. This console forgets the time whenever it loses power, so "
                     "set it when dates look wrong."},
            # Owner ruling D41 with R22.1: "Updates and upkeep" held three rows. "Every tool on
            # the card" (D32) and "Tidy the tool menu" (D41) are both deleted, and a folder with
            # one row left in it is not a folder - so this row comes up onto the card, keeping
            # its wording and its danger flag.
            {"key": "update", "name": "Update the console", "type": "app",
             "path": "./Tools/System/Update.sh", "danger": True,
             "desc": "Fetches and installs a newer version of the console's software. "
                     "There is no going back, and it needs a working internet connection."},
            # A FOLDER of three press-and-answer rows since 2026-09-15 (owner ruling, item C1).
            # It was a staged `choice` until then and could never have worked: each of the three
            # `DeviceType/*.sh` opens its OWN "Are you sure you want to set device type to X?
            # Press A to continue" question on the console's text screen and then sits in a
            # `while true` waiting for that button - while a staged change is applied by a
            # detached job with EmulationStation stopped and NOTHING on screen, so nobody could
            # answer it. Every press bought a 120 s script timeout with the console's menu down.
            # SPEC.md's own rule, in its own words: "A stock script that opens its own dialog can
            # never be driven headlessly - it would hang on a button nobody can press. Those stay
            # `app` rows that SHOW their state."
            #
            # Three rows, not one, because an `app` row runs ONE fixed command and there are
            # three destinations. It is also how ArkOS itself presents them - `/opt/system/
            # DeviceType/` is a folder holding these same three scripts under these same three
            # names in the card's own Options menu (bulk/config/opt/system/gamelist.xml) - and
            # how `sd` and `psx_m3u` already read on the Files card. (It named `screen` and
            # `resets` as well until 2026-09-15; those two folders left this card - the picture
            # rows went flat onto Screen and sound, and the resets folder onto Emulators.)
            #
            # `path`, not `cmd`: `_full_path` maps an item path to `/opt/system/<rest>`, so the
            # `./Tools/` prefix is a convention and not a requirement - `quick_mode` and the
            # eight reset rows already point at `./Advanced/`. It is also the shape these three
            # NEED: `_script_cmd` is what hands the script /dev/tty1 and clears the screen after,
            # which IS the press-and-answer experience. Nothing strips their restart line either,
            # the way `_either` does for a staged row - a script that restarts EmulationStation
            # in front of the owner is the stock behaviour and is what this row now promises.
            #
            # Each row keeps ONE of the three `cmp -s` reads the old picker had, as a one-entry
            # `read_any` + `opts`, so the live model shows "In use" beside its name and the other
            # two claim NOTHING. Deliberately not a bool: "Off" beside R33S would read as a
            # switch the owner could flip here. The cost of the folder is that the Device card no
            # longer shows the model without opening it - a `folder` row draws only a chevron
            # (ui_rows.py `_draw_section_state`), and teaching it to show a state is a change in
            # a file this seat does not own.
            #
            # `danger` sits on the three rows and NOT on the folder: the confirm gate fires on
            # any flagged item whatever its type, so a folder carrying it would demand a
            # confirmation just to open a list.
            {"key": "device_model", "name": "Set device model", "type": "folder",
             "desc": "Which of the three handhelds this memory card is set up for. Open it to "
                     "see which one is in use now, and to change it if you ever move the card "
                     "into a different machine.",
             "items": [
                 {"key": "device_r36h", "name": "R36H", "type": "app", "danger": True,
                  "path": "./DeviceType/R36H.sh", "opts": ["In use"],
                  "read_any": ["cmp -s /usr/local/bin/ogage /usr/local/bin/ogage.351mp"],
                  "desc": "Sets the console up as an R36H, which is the machine you actually "
                          "have - so this is the one that should be in use. The console asks "
                          "you to confirm on its own screen and then restarts. Press it only "
                          "to undo one of the two below."},
                 {"key": "device_r35s_r36s", "name": "R35S or R36S", "type": "app",
                  "danger": True, "path": "./DeviceType/R35S or R36S.sh", "opts": ["In use"],
                  "read_any": ["cmp -s /usr/local/bin/ogage /usr/local/bin/ogage.r36s"],
                  "desc": "Sets the console up as an R35S or R36S, which is NOT the machine you "
                          "have. It swaps your buttons for another model's and throws away the "
                          "PSP button settings, so the buttons stop working until you set R36H "
                          "back. Only for moving this card into one of those machines."},
                 {"key": "device_r33s", "name": "R33S", "type": "app", "danger": True,
                  "path": "./DeviceType/R33S.sh", "opts": ["In use"],
                  "read_any": ["cmp -s /usr/local/bin/ogage /usr/local/bin/ogage.r33s"],
                  "desc": "Sets the console up as an R33S, which is NOT the machine you have. "
                          "It swaps your buttons and your DS and PSP settings for another "
                          "model's, so the buttons stop working until you set R36H back. Only "
                          "for moving this card into an R33S."},
             ]},
            # The three power rows left this card for the Start menu on 2026-09-15 - see POWER_ITEMS.
        ],
    },
]
# ---- end generated block ----


# ---------------------------------------------------------------- descriptions

_GAMELIST_CACHE = None
_GAMELIST_CACHE_PATH = None


def _gamelist_path():
    """JSM_TOOLS_GAMELIST (a PC copy) REPLACES the device path, like JSM_ES_SETTINGS does for
    es_settings.cfg - so a selftest or a PC run can point at a fixture."""
    return os.environ.get("JSM_TOOLS_GAMELIST") or "/opt/system/gamelist.xml"


def _load_gamelist(path=None):
    """{game path: (name, desc)} for /opt/system/gamelist.xml, loaded once and cached; a missing
    or unparsable file returns {} rather than raising."""
    global _GAMELIST_CACHE, _GAMELIST_CACHE_PATH
    path = path or _gamelist_path()
    if _GAMELIST_CACHE is not None and _GAMELIST_CACHE_PATH == path:
        return _GAMELIST_CACHE
    data = {}
    try:
        with open(path, "rb") as f:
            raw = f.read()
        root_el = ET.fromstring(raw)
        for game in root_el.iter("game"):
            p = (game.findtext("path") or "").strip()
            if not p:
                continue
            data[p] = ((game.findtext("name") or "").strip(), (game.findtext("desc") or "").strip())
    except (OSError, ET.ParseError):
        data = {}
    _GAMELIST_CACHE = data
    _GAMELIST_CACHE_PATH = path
    return data


def describe(item, gamelist=None):
    """The description shown beside a settings-list item: an item's own "desc" wins (the Theme
    picker replaces no script, so no gamelist entry describes it); a jsm item's text comes from
    _JSM_HELP; an app/switch/choice item's from the Tools-menu gamelist, by path (the first path
    of a merged pair that has an entry); missing entirely -> ""."""
    if item.get("desc"):
        return item["desc"]
    jsm = item.get("jsm")
    if jsm:
        return _JSM_HELP.get(jsm, "")
    path = item.get("path")
    if not path:
        return ""
    gl = gamelist if gamelist is not None else _load_gamelist()
    paths = path if isinstance(path, list) else [path]
    for p in paths:
        entry = gl.get(p)
        if entry:
            return entry[1]
    return ""


# ---------------------------------------------------------------- state

def _settings_path():
    """JSM_ES_SETTINGS (a PC copy) REPLACES the device path (same override health_checks.py uses)."""
    return os.environ.get("JSM_ES_SETTINGS") or "/home/ark/.emulationstation/es_settings.cfg"


# ⚠ PAIRED WITH `app.STATUS_REFRESH_SECONDS` (15 s), AND THE TWO MUST NEVER BE EQUAL - this
# one MUST stay comfortably the LARGER. They were both 5.0 until 2026-09-15, so the header's
# status poll expired this cache on exactly the beat it ran and never once hit it: `wifi_on()`
# costs 0.105 s measured on the device and forked an `nmcli` process every 5 seconds forever,
# blanked screen included. Equal numbers are a 100 % miss rate, not a small inefficiency, so do
# not "tidy" these two back together - raise this one if the poll interval ever goes up.
_CACHE_TTL = 20.0
_STATE_CACHE = {}  # key -> (monotonic seconds, answer). Both switch reads AND wifi_on().


def _cached(key, read):
    """`read()`'s answer, at most one call per `_CACHE_TTL` seconds (item B4). Opening Network
    management reads BOTH switches and the header polls Wi-Fi again, so an uncached read is three
    processes for one screen. Only a real answer is cached: `read()` raising caches nothing, so a
    transient failure is retried at once rather than remembered for `_CACHE_TTL` seconds.

    INVALIDATED by `_invalidate(key)`, which `_run_switch` calls after every flip and before its
    read-back - so the "did it actually work?" check can never be served a pre-flip answer. That
    invalidation, not the TTL, is what keeps the two cached rows honest: Wi-Fi and Remote access
    are the only keys here and both are applied through `_run_switch`, so every change Row Stack
    itself makes clears its own entry. Nothing else on this console moves the radio or ssh while
    Row Stack has the screen, which is why the TTL can be long enough to be worth having."""
    now = time.monotonic()
    when, value = _STATE_CACHE.get(key, (0.0, None))
    if value is not None and now - when < _CACHE_TTL:
        return value
    value = read()
    _STATE_CACHE[key] = (now, value)
    return value


def _invalidate(key):
    _STATE_CACHE.pop(key, None)


def forget_states():
    """Drop every cached switch read. Called when a script row returns: the script ran outside Row
    Stack and may have moved any row's real state (the Tailscale account screen connects Tailscale,
    Manage Wi-Fi joins a network), so no answer read before it can be trusted."""
    _STATE_CACHE.clear()


def _read_wifi():
    def read():
        out = subprocess.check_output(["nmcli", "radio", "wifi"], timeout=5)
        return out.decode("utf-8", "replace").strip().lower() == "enabled"
    return _cached("wifi", read)


def _read_remote():
    def read():
        proc = subprocess.run(["systemctl", "is-active", "ssh.service"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
        return proc.stdout.decode("utf-8", "replace").strip() == "active"
    return _cached("remote", read)


_OFF_DEVICE = "off-device"   # not the console at all - every answer here is UNKNOWN, never "off"
_DAEMON_DOWN = "daemon-down"


def _tailscale_state():
    """`BackendState` from the daemon, plus two sentinels for the cases it cannot report.

    ⚠ **The `/opt/system` guard is load-bearing here in a way it is not for Wi-Fi.** Every other
    device read in this file is PC-safe by accident - `nmcli` and `systemctl` simply do not exist
    on the owner's Windows desktop, so the read raises and the row draws `?`. Tailscale DOES exist
    there (`C:\\Program Files\\Tailscale`), so without this guard the console's row would read and
    report the DESKTOP's connection: a confident, wrong answer about the wrong machine.

    The four device answers are probed, not guessed (2026-09-16): daemon stopped prints NOTHING on
    stdout and exits 1; daemon up but never signed in is `NeedsLogin`; signed in and switched off
    is `Stopped`; connected is `Running`."""
    if not os.path.isdir("/opt/system"):
        return _OFF_DEVICE
    proc = subprocess.run(["tailscale", "status", "--json"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=8)
    out = proc.stdout.decode("utf-8", "replace").strip()
    if not out:
        return _DAEMON_DOWN
    return json.loads(out).get("BackendState")


def _read_tailscale():
    """True only while the console is actually ON the private network. A stopped daemon reads
    False - it is off, and drawing `?` there would tell the owner nothing - but OFF-DEVICE reads
    None, because "not the console" is unknown, not off."""
    def read():
        state = _tailscale_state()
        return None if state == _OFF_DEVICE else state == "Running"
    return _cached("tailscale", read)


def tailscale_signed_in():
    """True once this console holds a Tailscale login (which survives reboots), False while it has
    never signed in or has signed out, None when that cannot be known - daemon down, off-device, or
    unreadable.

    ⚠ `_apply_tailscale` MUST check this before `tailscale up`: run while signed out, that command
    prints a sign-in link and then BLOCKS until somebody opens it in a browser - inside Row Stack
    that is a frozen switch for the whole apply timeout, on a screen with no browser to answer it.
    It checks only AFTER starting the daemon, so `_DAEMON_DOWN` can never be the answer it acts on."""
    try:
        state = _tailscale_state()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if state in (_OFF_DEVICE, _DAEMON_DOWN) or state is None:
        return None
    return state != "NeedsLogin"



BACKLIGHT_PATH = "/sys/class/backlight/backlight/brightness"  # 0-160, root:video rw-rw-r--,
# `ark` is in group video (udev rule) - no sudo needed, verified on-device 2026-09-14.

# Idle-screen thresholds (app.py's main loop reads these; no row binds to them yet - a future
# "Screen timeout" row in the System row's Display section reads/writes these two names the same
# way every other item in SECTIONS does, per _read_spec()/_run_item_cmd() above).
IDLE_DIM_SECONDS = 60      # no input for this long -> dim the backlight
IDLE_BLANK_SECONDS = 180   # no input for this long -> backlight OFF (0), verified on-device: writes
# 0, `actual_brightness`/`bl_power` both read 0, and the original value comes back clean (owner
# correction 2026-09-14 - NOT the drawn saver screen, whose drifting wordmark repaints every
# frame and burns exactly the CPU/battery this idle timer exists to stop).
IDLE_DIM_BRIGHTNESS = 8    # backlight value while dimmed (device range 0-160, owner runs it at 32)


def read_brightness():
    """Current backlight value (int), or None off-device / unreadable. Same shape as battery()."""
    try:
        with open(BACKLIGHT_PATH) as fh:
            return int(fh.read().strip())
    except (IOError, OSError, ValueError):
        return None


def write_brightness(value):
    """Best-effort backlight write; a silent no-op off-device. Never raises - called from the
    idle path in app.py's main loop, where an exception would take the whole app down."""
    try:
        with open(BACKLIGHT_PATH, "w") as fh:
            fh.write(str(int(value)))
    except (IOError, OSError, ValueError):
        pass


def battery():
    """(percent, charging) from sysfs, or (None, False) off-device. Never raises: this is called
    from the draw loop's status refresh, where an exception would take the whole app down."""
    try:
        with open("/sys/class/power_supply/battery/capacity") as fh:
            pct = int(fh.read().strip())
    except (IOError, OSError, ValueError):
        return None, False
    charging = False
    try:
        with open("/sys/class/power_supply/battery/status") as fh:
            charging = fh.read().strip().lower() in ("charging", "full")
    except (IOError, OSError):
        pass
    return max(0, min(100, pct)), charging

def wifi_on():
    """True / False / None (unknown, or not on the device) - the header's discreet Wi-Fi glyph
    (SPEC.md Round 2 § Header status). At most ONE `nmcli` process per call, and none at all
    within `_CACHE_TTL` seconds of the last READ OF THE RADIO BY ANYONE - the cache moved into
    `_read_wifi` (item B4), so the header poll and the Wi-Fi row now share one process."""
    if not os.path.isdir("/opt/system"):
        return None
    try:
        return _read_wifi()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def pending_restart(app_dir):
    """True while a staged change is waiting for the apply RowStack.sh runs at the next start or
    game end - i.e. collections-pending.json exists and holds at least one op. The name stays
    (RowStack.sh never restarts EmulationStation any more, owner ruling 2026-09-28) because it is
    what drives the header's attention mark. Pure file read, no subprocess; a missing or corrupt
    file is False (es_collections._load_pending never raises)."""
    return bool(es_collections._load_pending(app_dir))


def _ui_theme():
    """ui_theme, or None when the themes contract is not reachable. Imported lazily and never at
    module level: it is a UI module, and a bare `python3 settings.py --selftest` on the device has
    no PySDL2 on sys.path (only app.py puts PortMaster's exlibs there, SPEC.md § Status). A build
    whose ui_theme predates SPEC.md Round 2 § Themes counts as absent - the picker then reads
    unknown and refuses honestly, instead of raising out of read_state()."""
    try:
        import ui_theme
    except ImportError:
        return None
    if not (hasattr(ui_theme, "current_theme") and hasattr(ui_theme, "set_theme")
            and hasattr(ui_theme, "THEME_NAMES") and hasattr(ui_theme, "THEME_LABELS")):
        return None
    _sync_theme_items(ui_theme)
    return ui_theme


def refresh_themes(index=None):
    """Rebuild the Look, Emulators and Performance sections now. Call before reading their items:
    the skin rows are built from ui_theme at runtime, the per-console emulator and speed choices
    are read off the card the same way - and nothing else would have triggered any of the three
    builds before the screen opens.

    `index` is the app's already-loaded library index (app.py's `self.index`, filled by
    `library.load_index()` at startup) - threaded through to `_sync_emulator_items()` so it never
    re-parses index.json itself. Measured on the device 2026-09-14: that file is 8.5 MB and
    `json.load()` alone took 0.878 s, paid on every System-row open via this function. None (the
    default) is for callers with no loaded index, e.g. `--selftest` - the emulator card then
    degrades to unfiltered/alphabetical, never a guess."""
    mod = _ui_theme()
    if mod is not None:
        _sync_theme_items(mod)
    _sync_emulator_items(index)
    _sync_governor_items(index)


def _find_item(key, items=None):
    """The item dict with this key, anywhere in the tree, or None. Nested folders mean an item is
    no longer reachable by scanning one section's list - the blocked-row check needs to resolve a
    sibling by key, and the selftest needs to find any row by name."""
    for item in (SECTIONS if items is None else items):
        if items is None:
            found = _find_item(key, item.get("items") or [])
            if found is not None:
                return found
            continue
        if item.get("key") == key:
            return item
        found = _find_item(key, item.get("items") or [])
        if found is not None:
            return found
    return None


def _emulator_options():
    """library.emulator_options() over the device's es_systems.cfg - {} off-device / missing /
    unparsable, never raises. JSM_ES_SYSTEMS overrides the path (the same override library.py's
    own candidate list reads, kept in lockstep rather than a second env var); the stock path is
    the one app.py's ES_SYSTEMS_CFG already names. library.py does the actual parsing and the
    per-system emulator/core precedence - this is only the file-open library.emulator_options()
    itself does not do, so the card never duplicates that parser."""
    path = os.environ.get("JSM_ES_SYSTEMS") or "/etc/emulationstation/es_systems.cfg"
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return {}
    return library.emulator_options(raw)


def _systems_with_games(index):
    """The set of systems `index["systems"]` already records as holding >=1 game - library.py's
    own indexer already computed this the last time Row Stack scanned (`index["systems"]` holds
    only systems with a game; a zero-game system lives in `index["empty"]` instead, never in
    "systems" - see library.py's `_index()`).

    `index` is the already-loaded dict (app.py's `self.index`, or `_load_index_from_disk()` in a
    test) - this function does no I/O of its own; that is what lets `_sync_emulator_items()` be
    called from the draw thread with zero re-parsing.

    None (never a set) when `index` is not a dict or has no usable "systems" key - "unknown", not
    "no games anywhere": the caller must not read an absent index as a reason to hide every row,
    only a present one naming a system as absent as a reason to hide that row."""
    if not isinstance(index, dict):
        return None
    systems = index.get("systems")
    return set(systems) if isinstance(systems, dict) else None


def _load_index_from_disk(app_dir):
    """TEST-ONLY. Reads `app_dir`'s index.json straight as ONE json.load - never through
    library.load_index(), which would re-stat every system's gamelist.xml and rescan whatever
    changed (that recompute is app.py's job at its own load time, not a settings screen's or a
    selftest's). Returns the index dict, or None when the file is missing, corrupt, or unusable.

    Production code never calls this: `_sync_emulator_items()` takes the already-loaded index
    from app.py's `self.index` instead (threaded through `refresh_themes()`). This helper exists
    only so `settings.py --selftest` can exercise `_sync_emulator_items()` / `_systems_with_games()`
    against a fixture on disk without a running App."""
    path = os.path.join(app_dir, "index.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _system_play_counts(index):
    """{system: how many of its games have been PLAYED} - the skeleton's own `played` number,
    already counted by library.system_aggregates() at scan time and free to read here.

    ⚠ This is the program's ONE definition of played, `playcount > 0`, and there must never be a
    second: it is what the landing screen shows for that console and what the Played filter
    lists, so the console ranked top of these cards is the console whose number the owner can
    already see. Counting total PLAYS instead would mean walking all 15,588 records and inventing
    a number shown nowhere else. {} when `index` is not usable, which makes every system a tie and
    falls through to the name - never an arbitrary order."""
    systems = index.get("systems") if isinstance(index, dict) else None
    if not isinstance(systems, dict):
        return {}
    return {s: (info or {}).get("played", 0) for s, info in systems.items()}


def _consoles_most_used_first(systems, index):
    """`systems` that hold a game on this device, MOST USED FIRST - and the ones never played
    alphabetically by their readable name, below all the used ones.

    Owner ruling 2026-09-16, verbatim: *"rank per usage, and those with zero uses rank
    alphabetically"*, and, asked which cards it governs, *"apply that to both"*. So this is the
    ONE order for BOTH the Performance card's Speed per console folder and the Emulators card.

    ⚠ It SUPERSEDES two earlier orders, and neither may be restored from reading the documents
    that still describe them. (1) Decision **D1** of `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/
    requirements.md` (R1.3/R1.4) put the Emulators card in strict alphabetical order by readable
    name and was built and deployed hours earlier the same day - **D1 is VOID**, replaced by the
    owner after seeing both cards side by side. (2) `archives/gaming-records/rowstack-build/rowstack-start-menu-20260914/
    read-first.md` § 2 ordered Speed per console by FAVOURITES then game count; favourites are no
    longer part of the order at all.

    Usage is the played-game count (`_system_play_counts`), never the game count: a console
    holding 400 games nobody has started is not a used console, and ordering by library size is
    exactly what the owner was ruling against. The earlier reading of the thin play data - "only
    21 systems have any play count at all" - is not an argument against this order but the reason
    the second half of it matters: most consoles tie on zero, and those are the ones that must
    land in a fixed, readable A-Z order rather than an arbitrary one.

    ONE sort key does all three rules: `-played` puts every used console above every unused one
    (zero is the largest of the negatives) and ranks the used ones by how much they were used;
    the readable name breaks ties among the used ones AND orders the whole zero block; the folder
    id is the last tiebreak, so two consoles sharing a readable name still order the same way
    every run. Sorting the zero block on the READABLE name is the point of the rule - *Amstrad
    GX4000* belongs under A, never `gx4000` under g."""
    with_games = _systems_with_games(index)
    played = _system_play_counts(index)
    return sorted((s for s in systems if with_games is None or s in with_games),
                  key=lambda s: (-played.get(s, 0), labels.system_name(s).lower(), s))


def _sync_governor_items(index=None):
    """Fills Performance › Speed per console: one row per console that holds a game and whose
    es_systems.cfg <command> is actually governed (carries %GOVERNOR% - "governed" from
    library.emulator_options(), review.md finding 1: a console like love2d that EmulationStation
    never wraps in a speed governor gets no row here, never a speed Row Stack would set for nothing).
    Same contract as `_sync_emulator_items()`: off-device or an unreadable es_systems.cfg -> no rows,
    never an exception."""
    folder = _find_item("gov_consoles")
    if folder is None:
        return
    options = _emulator_options()
    rows = [{"key": "gov_%s" % system, "name": labels.system_name(system), "type": "choice",
             "pick": True,   # D60: A opens the list of options, ←/→ still step the value
             "opts": ["Same as all games"] + GOVERNOR_OPTS, "values": [None] + GOVERNOR_VALUES,
             "setting": "%s.governor" % system, "default_index": 0,
             "desc": "How fast this console's games run. Same as all games follows the Speed in "
                     "games row. Used from the next game you start."}
            for system in _consoles_most_used_first(options, index)
            if options.get(system, {}).get("governed")]
    if folder["items"] != rows:
        folder["items"] = rows


def game_governor(system, app_dir=None):
    """The speed a game of `system` must run at - EmulationStation's `%GOVERNOR%`: the console's own
    `<system>.governor`, else `GlobalPerformanceGovernor`, a staged choice winning over the file (so a
    pick is used from the very next game, not after a restart). None when neither resolves to one of
    GOVERNOR_VALUES - the caller then leaves the speed alone rather than guess. A settings read must
    never stop a game (review.md finding 2): an unreadable or non-UTF-8 es_settings.cfg is treated as
    "no file" (text stays None), same as `read_state`'s own (OSError, ValueError) guard."""
    text = None
    path = _settings_path()
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except (OSError, ValueError):
            text = None
    for name in ("%s.governor" % system, "GlobalPerformanceGovernor"):
        value = _pending_value(name, app_dir)
        if value is _NOT_STAGED and text is not None:
            m = re.search(r'name="%s" value="([^"]*)"' % re.escape(name), text)
            value = m.group(1) if m else None
        if value in GOVERNOR_VALUES:
            return value
    return None


# The speed half of /usr/local/bin/perfmax + perfnorm (their RK3326 branch, read on the device
# 2026-09-15), WITHOUT their 2-second loading picture and audio-config swap - owner ruling that night.
_SPEED_GPU = "/sys/devices/platform/ff400000.gpu/devfreq/ff400000.gpu/"
_SPEED_CPU = "/sys/devices/system/cpu/cpufreq/policy0/"
_SPEED_DMC = "/sys/devices/platform/dmc/devfreq/dmc/"


def speed_writes(governor):
    """[(sysfs path, value)] in perfmax's own order for `governor`. "powersave" is perfmax's userspace
    branch - graphics 400 MHz, processor 1.008 GHz, memory 528 MHz, all fixed; "ondemand" is also what
    perfnorm puts back after every game; any other value is written to all three as it is."""
    if governor == "powersave":
        return [(_SPEED_GPU + "governor", "userspace"), (_SPEED_GPU + "userspace/set_freq", "400000000"),
                (_SPEED_CPU + "scaling_governor", "userspace"), (_SPEED_CPU + "scaling_setspeed", "1008000"),
                (_SPEED_DMC + "governor", "userspace"), (_SPEED_DMC + "userspace/set_freq", "528000000")]
    if governor == "ondemand":
        return [(_SPEED_GPU + "governor", "simple_ondemand"), (_SPEED_CPU + "scaling_governor", "ondemand"),
                (_SPEED_DMC + "governor", "dmc_ondemand")]
    return [(_SPEED_GPU + "governor", governor), (_SPEED_CPU + "scaling_governor", governor),
            (_SPEED_DMC + "governor", governor)]


def set_speed(governor):
    """Writes `speed_writes(governor)` (Row Stack runs as root). Returns each failure as "path: error"
    and never raises: a speed that could not be set must not stop the game - perfmax ignores its own
    write errors too. On the PC every path is absent, so every write fails harmlessly."""
    failed = []
    for path, value in speed_writes(governor):
        try:
            with open(path, "w") as f:
                f.write(value)
        except OSError as exc:
            failed.append("%s: %s" % (path, exc))
    return failed


# The one folder that sits BELOW the consoles on the Emulators card (owner ruling R20.5: "the
# part to reset an emulator should go to the emulators"; R22.4 puts it last, under the
# alphabetical console list, because it belongs to no single console and all eight rows inside it
# are dangerous). It is declared HERE and not in SECTIONS for the same reason as _ES_LOOK below:
# _sync_emulator_items() REPLACES that card's items on every sync, so a folder written into the
# card's declaration is wiped on the first run and the owner never sees it.
_RESETS_FOLDER = {
    "key": "resets", "name": "Reset an emulator", "type": "folder",
    "desc": "Undoes settings you changed inside one emulator, when you cannot get "
            "them back by hand.",
    "items": [
        {"key": key, "name": name, "type": "app", "danger": True,
         "path": "./Advanced/Reset Emulators/" + script, "desc": desc}
        for key, name, script, desc in _RESETS
    ]}


def _sync_emulator_items(index=None):
    """Fills the Emulators card (R3: per-console only) from es_systems.cfg + es_settings.cfg, one
    row per console that (1) genuinely has more than one (emulator, core) combination - a system
    with exactly one has nothing to pick - AND (2) actually holds a game on this device today,
    per the already-computed index (owner measurement 2026-09-14: 127 systems declared, 65
    with a real choice, only 39 of those holding games - EmulationStation itself hides a system
    with no games, so a row for one of the other 26 offers a choice the owner could never see the
    effect of). Never re-scans the card to answer (2) - see _systems_with_games(); when the index
    is unavailable the games filter is skipped rather than guessed, so an unreadable cache hides
    nothing it should not.

    Rows are named with the console's READABLE name (labels.system_name: *Nintendo 64*, not `n64`).
    ⚠ They are ordered MOST USED FIRST, unplayed consoles alphabetically below them - the shared
    `_consoles_most_used_first()`, the same order the Performance card's Speed per console folder
    uses (owner ruling 2026-09-16: *"apply that to both"*). **This card was strictly alphabetical
    until that ruling, by decision D1 of `docs/cosmetics-requirements.md`
    (R1.3/R1.4) - D1 is VOID.** § 1 of that document still describes the alphabetical order; do
    not restore it from reading it. A console with no readable name falls back to its folder id.

    Off-device / missing / unparsable es_systems.cfg -> no console rows (the resets folder still
    lands), never an exception - same contract as _sync_theme_items(). Option labels keep the
    real emulator and core names (owner ruling 7) - never a made-up friendly name, which is why
    every row carries `pick: True`: those names are unreadable in a row's value slot, so the
    choice is made in a pop-up list instead (R1.1, drawn by ui_rows._draw_section_pick). The
    options stay in es_systems.cfg's own order, so the console's default is the FIRST line of
    that list with no sorting at all (R7.1) - never re-order them here."""
    section = next((s for s in SECTIONS if s["key"] == "emulators"), None)
    if section is None:
        return
    options = _emulator_options()
    rows = []
    for system in _consoles_most_used_first(options, index):
        info = options[system]
        pairs = [(name, core) for name, cores in info["emulators"] for core in (cores or [""])]
        if len(pairs) < 2:
            continue
        opts = ["%s (%s)" % (name, core) if core else name for name, core in pairs]
        rows.append({
            "key": "emu_%s" % system, "name": labels.system_name(system), "type": "choice",
            "opts": opts, "values": pairs,
            "setting": ("%s.emulator" % system, "%s.core" % system),
            # R1.1 + D60: A on this row opens a POP-UP LIST of the options; ←/→ still step the
            # value, and the row keeps its `‹ ›` marks. `pick: True` is the only thing that says
            # so, and since D60 (2026-09-16) EVERY choice row in the program carries it - the
            # owner wants to see the options before scrolling, most of all on the rows that write
            # to the hardware the instant a sideways press lands. The Emulators rows were first,
            # because the real emulator names (owner ruling 7 keeps them exact,
            # `standalone-Glide64mk2 (glide64mk2)`) are far too long to read in the value slot.
            "pick": True,
            # EmulationStation runs the FIRST emulator/core es_systems.cfg lists until someone
            # picks another, and it writes nothing into es_settings.cfg until then - so `pairs[0]`
            # IS this row's state while the names are absent. `_read_setting_index` reads it.
            "default_index": 0,
            "desc": "Which program plays this console's games. Change it if a game runs badly "
                    "or will not start at all - a different one can run other games worse, or "
                    "not at all. It takes effect once you turn off or restart the console; "
                    "games launch on today's choice until then.",
        })
    # R22.4: the resets folder is the LAST row, below the console list - appended here rather than
    # declared in SECTIONS, because the assignment below replaces the card's items wholesale. It
    # is appended even when there are no console rows at all (off-device, or an unreadable
    # es_systems.cfg): it reads nothing from that file and must not vanish with it.
    rows.append(_RESETS_FOLDER)
    if section["items"] != rows:
        section["items"] = rows


# "Every tool on the card" and the disk walk that filled it were DELETED on 2026-09-15 (owner
# ruling D32, requirements § 20 R20.7), striking his own 2026-09-14 ruling that kept the row as an
# escape hatch: the console now falls back to the BaRT boot menu after three Row Stack crashes,
# and BaRT's first option starts EmulationStation, which carries the stock tool menu. The spare
# key survives the deletion. `_sync_tools_items()`, `tools_tree()`, `tools_menu()` and `_has_sh()`
# went with the row - nothing else called them.



# The "While it starts up" folder that used to sit ABOVE the skins here was DELETED on 2026-09-16
# (owner ruling D4, requirements § 2 R2.1): both its rows went with it - the power-on picture
# launcher and the power-on video switch. Menu only: nothing was uninstalled from the card, the
# boot splash and the boot video keep working exactly as they did, and the picture launcher is
# still reachable from the stock menus. The card is now nothing but skins, which is what its
# rename to "Themes" (R2.2) says it is.


def _sync_theme_items(mod):
    """Rebuild the Themes section from ui_theme, so skins on the card appear with no code change.
    Every row is a skin: nothing else lives on this card since R2.1."""
    rows = [{"key": name, "name": mod.THEME_LABELS.get(name, name), "type": "theme",
             "desc": "Row Stack's own colours and shapes. A: use this one."}
            for name in mod.THEME_NAMES]
    for section in SECTIONS:
        if section["key"] == "themes" and section["items"] != rows:
            section["items"] = rows


def _theme_index(item):
    """True when this theme row is the one in force, None when the UI is not loaded (bare device
    run). ui_theme.current_theme() is the single source - never the saved pref, which can lag a
    change the owner just made."""
    mod = _ui_theme()
    if mod is None:
        return None
    return mod.current_theme() == item["key"]


def _app_dir():
    """The DATA folder - where es_collections.py stages collections-pending.json. This is
    `<program folder>/data`, matching what RowStack.sh passes as --data (SPEC.md § Files);
    it is NOT the program folder itself. Only a caller that omits app_dir falls back here -
    production code (ui_rows.py) always passes app.app_dir explicitly."""
    return os.path.join(os.path.dirname(os.path.abspath(es_collections.__file__)), "data")


_NOT_STAGED = object()


def _pending_value(setting, app_dir=None):
    """The last value staged for `setting` in collections-pending.json, or `_NOT_STAGED`. A staged
    choice is not on disk until RowStack.sh writes it, so without this the row keeps showing the OLD
    value and the owner cannot tell the press registered. A staged value of None is real - "remove
    this key" (a console's speed back to "same as all games") - hence the sentinel, never None."""
    value = _NOT_STAGED
    for op in es_collections._load_pending(app_dir or _app_dir()):
        if op.get("op") == "setting" and op.get("name") == setting:
            value = op.get("value")
    return value


def _pending_row_op(row_key, app_dir=None):
    """The op currently staged for this settings ROW, or None.

    The sibling of `_pending_value` for every row that is applied by running a script instead of
    by writing a name into es_settings.cfg - the LED colour and Resume from last game. (Video at
    power-on was a third until 2026-09-16, when R2.1 took it off the menu.) ("Set device model" was the fourth until 2026-09-15, when it became a folder
    of `app` rows - see its comment in SECTIONS for why it could never be staged.) `_pending_value` could never answer for those: it matches on
    `op == "setting"`, and a script op carries no name/value at all, so the row went on reading
    the console's disk and went on showing the OLD value however many times the owner pressed it.
    That is what made him press fourteen times (2026-09-15).

    `es_collections.stage()` keeps at most ONE op per row, so the first match is the answer."""
    if not row_key:
        return None
    for op in es_collections._load_pending(app_dir or _app_dir()):
        if op.get("row") == row_key:
            return op
    return None


def _read_setting_index(item, app_dir=None):
    """The index into item["values"]/["opts"] for item["setting"]'s value(s) - the pending one
    when a choice is staged (the way es_collections.current() overlays pending collection ops),
    else the one(s) in es_settings.cfg. None when the file, the row or the value is not found.

    item["setting"] is usually a single es_settings.cfg name and "values" a list of plain
    strings. The Emulators card (R3) extends this minimally: a choice there is really an
    (emulator, core) PAIR, because EmulationStation stores them as two separate keys
    (`<system>.emulator` / `<system>.core`). For that case item["setting"] is a (name, name)
    tuple and "values" a list of same-shaped value tuples, one per option; each name is read the
    same way (pending first, else the file) and the two answers are matched as one tuple. A
    single unresolved name fails the whole row - "unknown, never a confident lie", same contract
    every other read follows."""
    names = item["setting"]
    single = isinstance(names, str)
    if single:
        names = (names,)
    text = None
    path = _settings_path()
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    current = []
    for name in names:
        value = _pending_value(name, app_dir)
        if value is None:
            return item.get("default_index")     # staged removal: the key's default, like an absent one
        if value is _NOT_STAGED:
            if text is None:
                return None          # the file itself is unreadable: genuinely unknown
            m = re.search(r'name="%s" value="([^"]*)"' % re.escape(name), text)
            if not m:
                # es_settings.cfg is SPARSE - EmulationStation writes only what has been changed
                # away from its default, so a name MISSING from a file we could read is not
                # unknown, it is the default. A row that knows its own default says so
                # (`default_index`); one that does not still answers "unknown".
                # This is the whole Emulators card: it holds no `<sys>.emulator`/`<sys>.core`
                # until one is picked, so all 39 rows drew "?" while the true answer - the first
                # emulator es_systems.cfg lists, which is the one EmulationStation uses - was
                # already in `item["values"]`.
                return item.get("default_index")
            value = m.group(1)
        current.append(value)
    key = current[0] if single else tuple(current)
    try:
        return item["values"].index(key)
    except ValueError:
        return None


# The name column of a settings row, in characters, before ui_rows truncates with an ellipsis.
NAME_BUDGET = 22

_READ_TIMEOUT = 8


def _sh(cmd):
    """(returncode, stdout) for one shell command, or (None, "") when it could not run at all.
    Everything the System row reads off the device goes through here: a unit's state, a file's
    contents, whether a folder exists, whether two files match. One helper instead of a branch
    per setting is what lets a new row be pure data."""
    try:
        proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, _err = proc.communicate(timeout=_READ_TIMEOUT)
        return proc.returncode, (out or b"").decode("utf-8", "replace").strip()
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except OSError:
            pass
        return None, ""
    except (OSError, ValueError):
        return None, ""


def _read_spec(item):
    """An item's live state from its own declared read, or None when it declares none, when the
    command could not run, or when the answer matches nothing we know.

    Three forms, in the order they are tried:
      "read_any": [cmd, ...]  -> the INDEX of the first command that exits 0. For a setting whose
                                 state is "which of these files is the live one" (the handheld
                                 model, the loading picture), where each command is one `cmp`.
      "read" + "values"       -> the index of the line the command printed, within "values".
      "read"                  -> exit 0 ON, exit 1 a real OFF, ANY other code unknown. The
                                 plain switch case (item C2, 2026-09-15).

    None is never treated as off: an unknown state draws "?" rather than a confident lie, which is
    what a hardcoded per-key reader could not express."""
    any_cmds = item.get("read_any")
    if any_cmds:
        for idx, cmd in enumerate(any_cmds):
            rc, _out = _sh(cmd)
            if rc == 0:
                return idx
        return None
    cmd = item.get("read")
    if not cmd:
        return None
    rc, out = _sh(cmd)
    if rc is None:
        return None
    values = item.get("values")
    if values:
        try:
            return values.index(out)
        except ValueError:
            return None
    # `return rc == 0` was the one place this file broke its own contract two paragraphs above
    # (bugsweep 2026-09-15, finding F1): it folded "the command ran and the answer is no" in
    # with "the command could not answer at all" - a systemd unit that is not installed, a
    # config file that was never written, `command not found` (127) - and drew a flat,
    # confident "Off" for every one of them. Ten rows read this way.
    #
    # Exit 1 is the POSIX convention for "the test ran and it is false", and it is what every
    # command these rows actually use returns for a real no: `test -e` / `test -d`, `grep -q`
    # (which reserves 2 for "could not read the file" - verified on GNU grep 3.0),
    # `mountpoint -q`, and `_unit_read` by construction. Everything else - 2, 127, a timeout -
    # is a command that could not answer, and draws "?".
    #
    # A future row whose command says "no" with some other code would draw "?" until someone
    # wraps it the way `_unit_read` wraps systemctl. That is the safe direction to be wrong in,
    # and the selftest refuses a bare `read` that calls systemctl unwrapped.
    if rc == 0:
        return True
    return False if rc == 1 else None


def read_state(item, app_dir=None):
    """bool (switch) / index into opts (choice) / None (unknown, or an app item). Never raises -
    a non-UTF-8 byte in es_settings.cfg raises UnicodeDecodeError, which IS a ValueError; a host
    with no /opt/system (the PC) returns None for everything the DEVICE owns. The Theme picker is
    not one of those - it is answered before that guard, on the PC too."""
    if item.get("type") == "theme":
        return _theme_index(item)
    if not os.path.isdir("/opt/system"):
        return None
    # A staged row shows what the owner PICKED, not what the console still holds - the change is
    # real, it just does not land until RowStack.sh applies it with EmulationStation stopped. The
    # es_settings.cfg-backed rows get this from `_read_setting_index`; every script-backed row
    # gets it here. Without it the row silently ignored every press (2026-09-15).
    staged = _pending_row_op(item.get("key"), app_dir)
    if staged is not None:
        return staged.get("value")
    try:
        if item["type"] == "switch":
            if item["key"] == "wifi":
                return _read_wifi()
            if item["key"] == "remote":
                return _read_remote()
            if item["key"] == "tailscale":
                return _read_tailscale()
            return _read_spec(item)
        if item["type"] == "choice" and item.get("setting"):
            return _read_setting_index(item, app_dir)
        # Every other type - choice backed by a script, and "app": an app row with a spec shows
        # its state as text beside "Opens", which is the whole reason a spec is legal on an app.
        return _read_spec(item)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return None


# ------------------------------------------------------- About this console (the pop-up, R20.1)

# ⚠ THE REAL MEMORY CARDS, not /roms. On this console /roms is a mergerfs UNION - one merged view
# stitched from both cards - and /roms2 is an empty leftover with nothing mounted on it. The stock
# "System Info.sh" asks for the cards at /roms and /roms2, resolves neither to a disk, and so
# reports NOTHING for both: that is the broken screen this pop-up replaces (R20.2, verified on the
# device 2026-09-15). The merged figure is kept as a third line (owner ruling D35) because it is
# the one that governs whether Row Stack can write at all.
_CARD1 = "/mnt/sd1_internal"
_CARD2 = "/mnt/sd2_external"
_CARDS_MERGED = "/roms"


def _gb(n):
    """Bytes in the owner's words: "6.1 GB" while it is small enough to matter, "229 GB" above."""
    g = n / float(1024 ** 3)
    return ("%.1f GB" % g) if g < 10 else ("%d GB" % round(g))


def _storage_line(path):
    """"229 GB, 98% full, 6.1 GB free" - or None where the path is not there, which is every PC
    run and would be a card that is not in the console."""
    try:
        total, used, free = shutil.disk_usage(path)
    except OSError:
        return None
    pct = int(round(100.0 * used / total)) if total else 0
    return "%s, %d%% full, %s free" % (_gb(total), pct, _gb(free))


def _read_text(path):
    """A small file's text, or None. Never raises - every one of these is absent on the PC."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def _memory_line(text=None):
    """"897 MB in total, 637 MB free" from /proc/meminfo, or None off-device. `text` is the file's
    contents, for the selftest - production passes nothing and it reads the real file."""
    text = _read_text("/proc/meminfo") if text is None else text
    if not text:
        return None
    found = {}
    for line in text.splitlines():
        name, _, rest = line.partition(":")
        if name in ("MemTotal", "MemAvailable"):
            digits = rest.strip().split(" ")[0]
            if digits.isdigit():
                found[name] = int(digits) // 1024          # kB -> MB
    if "MemTotal" not in found or "MemAvailable" not in found:
        return None
    return "%d MB in total, %d MB free" % (found["MemTotal"], found["MemAvailable"])


def _temperature_line():
    """"52.1 °C" - the sensor reads thousandths of a degree."""
    text = (_read_text("/sys/class/thermal/thermal_zone0/temp") or "").strip()
    try:
        return "%.1f °C" % (int(text) / 1000.0)
    except ValueError:
        return None


def _system_line():
    """"Ubuntu 19.10, system 4.4.189". The console's own ArkOS version file is ABSENT on this
    machine, which is why the stock screen prints "Unknown"; owner ruling D36 shows what IS
    readable instead."""
    name = None
    for line in (_read_text("/etc/os-release") or "").splitlines():
        if line.startswith("PRETTY_NAME="):
            name = line.split("=", 1)[1].strip().strip('"')
            break
    kernel = (_read_text("/proc/sys/kernel/osrelease") or "").strip()
    if name and kernel:
        return "%s, system %s" % (name, kernel)
    return name or kernel or None


def _handheld_line():
    """Which of the three handhelds the card is set up for - read through the SAME three checks
    the "Set device model" rows already carry, so there is one source for that fact and a
    change to those rows can never leave this line saying something else.

    ⚠ `is not None`, NEVER a truth test. `read_state()` returns an INDEX for these rows (its own
    contract: bool / index into opts / None), and the row that matches returns index 0 - which is
    falsy. A truth test here threw the right answer away and the line read "Cannot be read" on the
    device while the PC could not show it, because the PC returns None for everything and the loop
    fell through either way (found on the console 2026-09-15)."""
    folder = _find_item("device_model")
    for item in (folder or {}).get("items") or []:
        if read_state(item) is not None:
            return item["name"]
    return None


def about_lines():
    """The pop-up's contents (owner ruling D30): storage, memory, temperature, system version and
    which handheld - and deliberately NO battery, which the header already shows. A line whose
    source cannot be read says so rather than guessing, and NOTHING here shells out to the stock
    "System Info.sh": reading these files in Python is what makes the pop-up instant and what
    fixes the two figures that screen gets wrong."""
    return [(label, value or "Cannot be read") for label, value in (
        ("Card 1", _storage_line(_CARD1)),
        ("Card 2", _storage_line(_CARD2)),
        ("Both cards", _storage_line(_CARDS_MERGED)),
        ("Memory", _memory_line()),
        ("Temperature", _temperature_line()),
        ("System", _system_line()),
        ("Handheld", _handheld_line()),
    )]


def _device_output(cmd, timeout=5):
    """One short console-only command's stdout, or None off-device / unreadable.

    The /opt/system guard is deliberate: the desktop has its own network and, now, its own
    Tailscale install, so a missing guard would report the PC as if it were the handheld."""
    if not os.path.isdir("/opt/system"):
        return None
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    text = out.decode("utf-8", "replace").strip()
    return text or None


def _wifi_name():
    text = _device_output(["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"])
    if not text:
        return None
    for line in text.splitlines():
        active, _, ssid = line.partition(":")
        if active.lower() == "yes":
            return ssid.replace("\\:", ":") or None
    return None


def _same_wifi_address():
    text = _device_output(["ip", "-4", "-o", "addr", "show", "scope", "global"])
    if not text:
        return None
    for line in text.splitlines():
        parts = line.split()
        if "inet" in parts:
            addr = parts[parts.index("inet") + 1].split("/", 1)[0]
            if not addr.startswith("100."):
                return addr
    return None


def _default_gateway():
    text = _device_output(["ip", "route", "show", "default"])
    if not text:
        return None
    parts = text.split()
    return parts[parts.index("via") + 1] if "via" in parts else None


def _dns_servers():
    if not os.path.isdir("/opt/system"):
        return None
    text = _read_text("/etc/resolv.conf")
    if not text:
        return None
    servers = []
    for line in text.splitlines():
        bits = line.split()
        if len(bits) >= 2 and bits[0] == "nameserver":
            servers.append(bits[1])
    return ", ".join(servers[:2]) or None


def _tailscale_address():
    return _device_output(["tailscale", "ip", "-4"], timeout=8)


def _state_word(value):
    return "On" if value is True else ("Off" if value is False else "Cannot be read")


def _network_lines_uncached():
    tailscale_on = read_state(_find_item("tailscale") or {})
    signed_in = tailscale_signed_in()
    if signed_in is True:
        tailscale_account = "Signed in"
    elif signed_in is False:
        tailscale_account = "Not signed in"
    else:
        tailscale_account = "Cannot be read"
    return [(label, value or "Cannot be read") for label, value in (
        ("Wi-Fi", _state_word(wifi_on())),
        ("Network name", _wifi_name()),
        ("Same Wi-Fi address", _same_wifi_address()),
        ("Router", _default_gateway()),
        ("DNS", _dns_servers()),
        ("Remote access", _state_word(read_state(_find_item("remote") or {}))),
        ("Tailscale", "%s, %s" % (_state_word(tailscale_on), tailscale_account)),
        ("Tailscale address", _tailscale_address()),
    )]


def network_lines():
    """The Network details pop-up: same-Wi-Fi route, remote-access state, and Tailscale route.

    It replaces the stock blue Network Info screen for the owner's actual question: what address a
    computer should use, and which switch must be on. Lines whose source cannot answer say so; they
    never borrow the desktop's network state. The result is cached for the same short window as the
    switches, because this pop-up draws every frame and these facts shell out."""
    return _cached("network_lines", _network_lines_uncached)


def info_lines(item):
    """Rows of facts for an `info` item. The row names the reader so the pop-up drawing stays
    generic while the source of each fact stays in settings.py beside the row declaration."""
    if item.get("lines") == "network":
        return network_lines()
    return about_lines()


# ---------------------------------------------------------------- apply / launch

def _full_path(path):
    """`./Tools/<Category>/<X>.sh` (an item's path) -> its absolute /opt/system path."""
    return "/opt/system/" + (path[2:] if path.startswith("./") else path.lstrip("/"))


def _script_cmd(path):
    """The exact command EmulationStation's `options` system uses to run a Tools-menu script,
    for an item's own path (`./Tools/<Category>/<X>.sh`).

    ⚠ The path is shell-QUOTED. Eight of the scripts these items name have a SPACE in their file
    name ("Enable Wifi.sh", "Change Password.sh", "File Manager.sh", "USB Drive Mount.sh"...); an
    unquoted one splits at the space and /bin/sh runs a command that does not exist - proven on
    the device 2026-09-13: `/bin/sh: 1: /opt/system/Tools/Network/Disable: not found`, rc 127.
    That is where the "said Applied, nothing happened" bug was born (../out/settings2.md)."""
    return ('sudo chmod 666 /dev/tty1; %s 2>&1 > /dev/tty1; printf "\\033c" >> /dev/tty1'
            % shlex.quote(_full_path(path)))


def open_command(item):
    """The shell command for an `app` item (App.launch_script() runs it); None for every other
    item, and for a jsm item (JSM opens its own screen instead).

    Two shapes: `cmd` is a plain command run exactly as given (Row Stack already runs as root -
    see `_sudo()` above - so no `sudo` prefix and no tty dance is needed); it is for a row with no
    Tools-menu script behind it at all, e.g. the power rows (`systemctl poweroff/reboot`).
    `path` is the older shape, a Tools-menu `.sh` wrapped by `_script_cmd()` for its tty
    redirect/quoting. `cmd` wins when both are present, but no row declares both."""
    if item.get("type") != "app" or item.get("jsm"):
        return None
    cmd = item.get("cmd")
    if cmd:
        return cmd
    path = item.get("path")
    if not path or isinstance(path, list):
        return None
    return _script_cmd(path)


# Item B6: the per-command budget, replacing the single 60 s cap the whole stock script shared.
# It cannot kill a slow-but-working run: the two things that made 60 s tight are gone - the
# `systemctl start NetworkManager-wait-online` step and the trailing `sleep 5`. What is left is
# one nmcli, or three daemons starting off the SD card, and each of those now gets the whole 30 s
# to itself. Waiting for the network is `_wait_for_route`'s own budget, not this one.
_TIMEOUT = 30


def _sudo(cmd):
    """`cmd` prefixed with `sudo -n`, exactly as every line inside the stock scripts is. Row Stack
    already runs as root (RowStack.sh runs app.py under sudo), where this costs ~0.1 s and changes
    nothing - and it is what keeps the switches working if it ever does not. Needed because as
    user `ark` NetworkManager refuses `nmcli radio wifi on|off`
    (org.freedesktop.NetworkManager.enable-disable-wifi:no, polkitd inactive - device 2026-09-13)."""
    return ["sudo", "-n"] + cmd


def _run(cmd):
    """One command, root, `_TIMEOUT` seconds. None when it worked, else the sentence the owner
    sees on the red toast - the command's own last words, which are the actionable part.
    Never raises: every caller is on the draw thread.

    Output may safely be a PIPE here (the old wrapper needed a temp file) because nothing this
    runs forks and stays alive holding it - `filebrowser` and `timedatectl` go through `_spawn`."""
    try:
        proc = subprocess.run(_sudo(cmd), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "%s took more than %d seconds" % (" ".join(cmd[:3]), _TIMEOUT)
    except OSError as exc:
        return "%s could not run: %s" % (" ".join(cmd[:3]), exc)
    if proc.returncode != 0:
        text = proc.stdout.decode("utf-8", "replace").strip().replace("\n", " ")[-200:]
        return "%s failed: %s" % (" ".join(cmd[:3]), text or "(no output)")
    return None


def _spawn(cmd):
    """Starts `cmd` and never waits for it - the stock scripts' trailing `&`. All three streams go
    to /dev/null and `start_new_session` detaches it, so `filebrowser` survives Row Stack exiting
    and cannot hold our pipe open until the timeout (the trap the old temp-file wrapper existed
    for). ponytail: the child is never reaped, so one zombie per flip lives until Row Stack exits
    - collect them with a SIGCHLD handler if Row Stack ever becomes long-running."""
    try:
        subprocess.Popen(_sudo(cmd), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def _has_default_route():
    """True when `ip route` shows a default gateway - the same question the stock enable script
    asks (GW=$(ip route | awk /default/ ...)) AFTER it has already spent 30-60 s. Item B3 asks it
    FIRST instead. Unreadable -> True: a missing or broken `ip` must never block a flip that would
    have worked."""
    try:
        out = subprocess.check_output(["ip", "route"], stderr=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return True
    for line in out.decode("utf-8", "replace").splitlines():
        if line.strip().startswith("default"):
            return True
    return False


_ROUTE_WAIT = 25.0    # scan + associate + DHCP after the radio comes back; ~5-12 s observed


def _wait_for_route(timeout=_ROUTE_WAIT):
    """True as soon as `ip route` shows a default gateway, polling for up to `timeout` seconds.
    Costs nothing when the console is already connected - the first look answers.

    ⚠ NEVER replace this with `systemctl start NetworkManager-wait-online`, which is what the
    stock script uses and what this file used until 2026-09-14. That unit runs `nm-online -s`,
    which waits for NetworkManager's STARTUP to finish - a state this console reaches once at
    boot and never leaves - so on a running system it returns immediately and waits for nothing.
    That no-op wait IS the defect the owner hit twice: turn Wi-Fi off, turn Remote services off,
    turn Wi-Fi back on, and the radio is up while the association and DHCP are still seconds
    away. The check found no route, the "wait" did nothing, the re-check found no route, and
    Remote services could not be turned on again for the rest of the session."""
    deadline = time.monotonic() + timeout
    while True:
        if _has_default_route():
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.5)


def _apply_wifi(value):
    """Item B1 - replaces "Enable Wifi.sh" / "Disable Wifi.sh" (owner ruling 2026-09-14: bypass
    the stock scripts; Row Stack now OWNS the radio and will not follow a system update that
    changes them). Those scripts are this one command plus `clear`, a write to /dev/tty1 and
    `sleep 2` - three steps for a text screen Row Stack never shows."""
    fail = _run(["nmcli", "radio", "wifi", "on" if value else "off"])
    return [fail] if fail else []


def _apply_remote(value):
    """Item B2 - replaces "Enable Remote Services.sh" / "Disable Remote Services.sh" (owner ruling
    2026-09-14: bypass the stock scripts). Row Stack now OWNS starting and stopping ssh, smbd,
    nmbd, filebrowser and NTP on this console, and will silently diverge if a system update
    changes those two scripts. Returns the sentences for the steps that failed.

    Same work as the scripts, in the same order, minus three things that only served their tty1
    text screen: `systemctl start NetworkManager-wait-online` (not a wait at all on a running
    console - see `_wait_for_route`, which does the waiting the stock script only appears to do),
    the trailing `sleep 5`, and the disable script's `sleep 2`. `systemctl enable/disable
    NetworkManager-wait-online` IS kept: it is a boot-time setting, not a wait, and dropping it
    would change how this console boots.

    ssh's `systemctl enable` is COMMENTED OUT in the stock script and stays undone here, by
    choice: Remote services is PER BOOT on this console and the hub says so (r36h/CLAUDE.md,
    procedures/console-ssh.md - "Enable Remote Services is per boot"). Enabling it would leave
    ssh listening after every reboot, which nobody asked for and which every note about this
    console would then be wrong about."""
    fails = []
    if value:
        # "the radio is off" and "the route is not up YET" are different answers and only the
        # first one is instant. wifi_on() is None off-device or unreadable - never refuse on it.
        # Each message says what to DO, because both are recoverable: the owner hit the second one
        # once on 2026-09-14 (reconnecting took longer than _ROUTE_WAIT) and the very next press
        # worked. Owner ruling: a short wait plus "try again" beats a longer frozen screen.
        if wifi_on() is False:
            return ["No network - turn Wi-Fi on first"]
        if not _wait_for_route():
            return ["Not connected yet - wait 5s and try again"]
        fails.append(_run(["systemctl", "enable", "NetworkManager-wait-online"]))
        _spawn(["timedatectl", "set-ntp", "1"])          # the script's `&`: never waited on
        fails.append(_run(["systemctl", "start", "smbd"]))
        fails.append(_run(["systemctl", "start", "nmbd"]))
        fails.append(_run(["systemctl", "start", "ssh.service"]))
        _spawn(["filebrowser", "-a", "0.0.0.0", "-p", "80",
                "-d", "/home/ark/.config/filebrowser.db", "-r", "/"])
    else:
        fails.append(_run(["systemctl", "disable", "NetworkManager-wait-online"]))
        fails.append(_run(["systemctl", "stop", "NetworkManager-wait-online"]))
        fails.append(_run(["timedatectl", "set-ntp", "0"]))
        fails.append(_run(["systemctl", "stop", "smbd"]))
        fails.append(_run(["systemctl", "stop", "nmbd"]))
        fails.append(_run(["systemctl", "stop", "ssh.service"]))
        _run(["pkill", "filebrowser"])   # rc 1 just means none was running - the normal case
    return [f for f in fails if f]


def _apply_tailscale(value):
    """The private-network switch (2026-09-16). Remote access (SSH) only reaches this console from
    the SAME Wi-Fi; this one puts it on the owner's own private network so a machine somewhere else
    entirely - his cloud box while travelling - can reach it from any Wi-Fi it happens to be on.

    Deliberately NOT `systemctl enable`d, matching Remote access: both are per boot, and the whole
    hub says so. The LOGIN is what persists across reboots (`/var/lib/tailscale`), so every switch-on
    after the first needs no browser.

    The two guards are the same ones Remote access carries, for the same reason: turning this on
    without a network cannot work, and the two failures are different answers. The third guard is
    this switch's own - see `tailscale_signed_in`."""
    if value:
        if wifi_on() is False:
            return ["No network - turn Wi-Fi on first"]
        if not _wait_for_route():
            return ["Not connected yet - wait 5s and try again"]
        fail = _run(["systemctl", "start", "tailscaled"])
        if fail:
            return [fail]
        # A BARE `tailscale up` is only accepted on a SIGNED-IN console: Tailscale's own
        # checkForAccidentalSettingReverts (cmd/tailscale/cli/up.go, v1.102.4) refuses it otherwise.
        # So "unknown" must refuse too, never fall through (build/tailscale-connect-20260916/out/q3).
        signed_in = tailscale_signed_in()
        if signed_in is False:
            return ["Sign in first - see Tailscale account"]
        if signed_in is None:
            return ["Could not read Tailscale - try again"]
        fails = [_run(["tailscale", "up"])]
    else:
        # `down` leaves the login in place so the next switch-on is instant; stopping the daemon
        # after it is what actually gives the memory back.
        fails = [_run(["tailscale", "down"]), _run(["systemctl", "stop", "tailscaled"])]
    return [f for f in fails if f]


_SWITCHES = {"wifi": _apply_wifi, "remote": _apply_remote, "tailscale": _apply_tailscale}

_UNREAD = object()   # "apply() attached no state", which is not the same as "state is unknown"


class Result(str):
    """What apply() returns: the string it has ALWAYS returned, carrying the state the switch was
    read back as (item B5) so the caller needs no second `nmcli`/`systemctl`. An unchanged caller
    sees a plain str - `== "now"`, `in ("staged", "restart")` and set_notice(result) all hold.
    Read the state with `state_after()`, never with a bare attribute: "no state attached" and
    "state is None (unknown)" are different answers and only `state_after` tells them apart."""

    def __new__(cls, text, state=_UNREAD):
        obj = str.__new__(cls, text)
        obj.state = state
        return obj


def state_after(result, item, app_dir=None):
    """The item's state after apply() - from the read apply() ALREADY did where it made one, else
    a fresh read_state(). Item B5: callers use this INSTEAD of a second read_state(), which is how
    one flip stops costing three state reads."""
    state = getattr(result, "state", _UNREAD)
    return read_state(item, app_dir) if state is _UNREAD else state


def _run_switch(item, value):
    """Flips a switch and reports what ACTUALLY happened: "now" only when read_state() afterwards
    comes back as the value asked for, an error string otherwise. Read-back-and-verify is the
    whole point - a prior round's bug was the toggle saying "Applied" while doing nothing.

    Every step runs even when an earlier one failed, the way the stock scripts did (no `set -e`);
    the read-back is what decides, and a step that failed is still reported - "ssh is up but smbd
    failed" is a red toast, because Remote services means all of it."""
    apply_fn = _SWITCHES.get(item.get("key"))
    if apply_fn is None:
        return Result("error: switch %r has no apply" % item.get("key"))
    try:
        fails = apply_fn(value)
    finally:
        # Before the read-back, always: a cached pre-flip answer would make the verify a lie.
        _invalidate(item["key"])
    state = read_state(item)
    if state is not None and bool(state) != bool(value):
        return Result("error: %s is still %s%s" % (
            item["name"], "on" if state else "off",
            (": " + fails[0]) if fails else ""), state)
    if fails:
        return Result("error: %s" % fails[0], state)
    return Result("now", state)


_APPLY_TIMEOUT = 120


def _run_item_cmd(item, cmd, value, app_dir):
    """Runs (or stages) the command a switch or picker declared, and reports what ACTUALLY
    happened - never "Applied" for a command that did nothing.

    `"stage": True` means the command RESTARTS EmulationStation. Row Stack is EmulationStation's
    own child, so running one of those here kills Row Stack halfway through: the flip would be
    half-applied and the owner would be dropped onto a dead screen. Those are handed to the same
    detached unit that already applies collection edits at exit, with EmulationStation stopped -
    so RowStack.sh needs no change at all, only es_collections learning the op.

    A command that runs here is read back the way _run_switch does, because a stock script that
    fails still exits 0 often enough that its own status cannot be trusted."""
    if item.get("stage"):
        # The op is keyed by the ROW (`row`), so a second press REPLACES the first instead of
        # queueing a second script run - es_collections.stage() owns that rule and says why.
        #
        # `base` is where this row stood on disk when the sitting began: taken from the op already
        # staged if there is one, read from the console only for the first press. When the owner
        # walks the value back to `base` the op is staged with NO `cmd`, which CANCELS the row.
        # That is what makes the self-replacing pairs behave: the LED colour and Resume from last game
        # run the SAME toggle script in both directions (only one half of the pair is on disk at a
        # time - see `_either`), so "Red -> Blue -> Red" must end up running it ZERO times, not
        # twice. Comparing against `base` is the only way to know that; the command alone cannot.
        key = item.get("key")
        prior = _pending_row_op(key, app_dir)
        base = prior.get("base") if prior else _read_spec(item)
        op = {"op": "script", "row": key, "value": value, "base": base,
              "label": item.get("name", "")}
        changes = base is None or value != base
        if changes:
            op["cmd"] = cmd
        es_collections.stage(app_dir, [op])
        # "now" for a cancel, and it is not a fudge: the console is ALREADY at the value he just
        # picked and nothing is left to do, so "Applied" is the true answer. Saying "applies when
        # you exit" there would promise a restart that will never happen - the same kind of lie
        # this whole change is removing.
        return Result("staged" if changes else "now", value)
    try:
        proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        _out, err = proc.communicate(timeout=_APPLY_TIMEOUT)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except OSError:
            pass
        return Result("error: %s took too long" % item.get("name", item.get("key")))
    except (OSError, ValueError) as exc:
        return Result("error: %s" % exc)
    state = _read_spec(item)
    if state is not None and state != value:
        detail = (err or b"").decode("utf-8", "replace").strip().splitlines()
        return Result("error: %s did not change%s" % (
            item.get("name", item.get("key")), (": " + detail[-1]) if detail else ""), state)
    if rc != 0:
        detail = (err or b"").decode("utf-8", "replace").strip().splitlines()
        return Result("error: %s" % (detail[-1] if detail else "command failed"), state)
    return Result("now", state)


def _pump(fn, progress):
    """`fn()`'s answer, with `progress` called over and over ON THIS THREAD while it runs.

    ⚠ WHY it exists. `apply()` shells out and waits - up to _APPLY_TIMEOUT (120 s) for a picker,
    _TIMEOUT (30 s) per command plus _ROUTE_WAIT (25 s) for the Wi-Fi switch. The UI calls it from
    the DRAW thread, so for the whole of that wait nothing repaints, and the loading screen's
    cassette (ui_theme.draw_loading) stops turning: its cell comes off the wall clock and only a
    repaint shows a new one. A still cassette is exactly what the owner reported as "a picture,
    not a GIF" (2026-09-16). The work was never the problem - the missing repaint was.

    The work goes to the worker thread and the PAINTING stays here, never the other way round:
    SDL's renderer belongs to the thread that made it, so `progress` (the UI's `tick_loading`)
    must run on the caller's own thread. `fn` itself touches no SDL - it runs subprocesses and
    writes small files - and only ever one at a time, because this thread is parked in `join`
    until it finishes, so nothing inside `apply()` becomes concurrent with anything.

    `progress=None` runs `fn` right here, no thread at all: `--selftest` and any future non-UI
    caller get the old single-threaded path unchanged. Whatever `fn` returns is returned, and
    whatever it raises is re-raised HERE, on the caller's thread - so a caller's try/except sees
    exactly what it saw before this existed."""
    if progress is None:
        return fn()
    box = {}

    def run():
        try:
            box["value"] = fn()
        except BaseException as exc:            # noqa: BLE001 - re-raised below, never swallowed
            box["error"] = exc

    worker = threading.Thread(target=run)
    worker.daemon = True                        # Python 3.7.5: the setter, not the constructor arg
    worker.start()
    while worker.is_alive():
        progress()
        # The slice is the pace of the OFFER, not of the spin: `tick_loading` repaints only when
        # the clock has reached the next frame (every LOADING_FRAME_MS), so 30 ms offers each
        # frame several chances to be caught on time and costs a comparison for each miss.
        worker.join(0.03)
    if "error" in box:
        raise box["error"]
    return box["value"]


def apply(item, value, app_dir, progress=None):
    """"now" (a switch flipped and read back as asked, or the theme changed), "staged" (a
    Performance choice, applied by RowStack.sh with EmulationStation stopped), or an error
    string. Never raises, and NEVER reports success for a command that failed.
    ⚠ After a theme change the caller must call ui_theme.clear_text_cache() (SPEC.md Round 2).
    ⚠ A switch returns a `Result` - a str that also carries the state it read back (item B5). The
    caller must get the item's new state from `state_after(result, item, app_dir)` instead of its
    own second read_state(); every other return is a plain str and state_after falls back to a
    read for it, so ONE call site covers all of them.

    ⚠ `progress` is a no-argument callable the UI passes in (`tick_loading`), called repeatedly on
    the CALLER's thread for as long as this blocks - the busy screen's cassette keeps turning
    instead of freezing for the length of the wait. It is a callback rather than an import on
    purpose: this file must stay importable with no PySDL2 (`python3 settings.py --selftest` runs
    bare on the console), so it can never reach ui_theme itself. Left out, everything below runs
    on the caller's thread exactly as it always did. It changes WHAT IS PAINTED during the wait
    and nothing else: not the work, not the timeouts, not the return shape, not the errors."""
    return _pump(lambda: _apply(item, value, app_dir), progress)


def _apply(item, value, app_dir):
    """`apply()`'s actual work - see it for what every return means. Split out only so `_pump`
    has one thing to run; it is called from nowhere else."""
    try:
        if item["type"] == "switch":
            if item.get("key") in _SWITCHES:
                return _run_switch(item, value)
            cmd = item.get("on" if value else "off")
            if cmd:
                return _run_item_cmd(item, cmd, value, app_dir)
        if item["type"] == "choice":
            if item.get("setting"):
                names = item["setting"]
                new_value = item["values"][value]
                if isinstance(names, str):
                    ops = [{"op": "setting", "name": names, "value": new_value}]
                else:
                    # Emulators card (R3): one choice, two es_settings.cfg keys. es_collections
                    # already stages and applies an arbitrary LIST of "setting" ops from one
                    # stage() call - _apply_settings() loops every op named "setting" with no
                    # limit of one per batch - so writing both keys is staging two ops in the
                    # same call, not a new op kind. Nothing in es_collections.py changes.
                    ops = [{"op": "setting", "name": n, "value": v}
                           for n, v in zip(names, new_value)]
                es_collections.stage(app_dir, ops)
                return "staged"
            cmds = item.get("set")
            if cmds:
                return _run_item_cmd(item, cmds[value], value, app_dir)
    except Exception as exc:  # noqa: BLE001 - reported to the UI, never crashes it
        return str(exc)
    return "error: item %r has no apply" % item.get("key")


def blocks(item):
    """True when `apply(item, …)` will SHELL OUT and make the caller wait, so the UI must put
    something on screen before it calls. Lives here, beside `apply()`, because it answers a
    question only `apply()`'s own dispatch can answer - and it must be read straight off that
    dispatch, in the same order, or the two drift.

    A `choice` with `setting` stages es_settings.cfg keys and returns at once (the Emulators card,
    39 rows on the device). A `choice` with `set` goes to `_run_item_cmd`, which also returns at
    once when the row is `"stage": True` (Front light colour) and otherwise runs the command under
    `_APPLY_TIMEOUT` - 120 seconds - which is the only case worth a busy screen. A `switch` that
    is not one of the two built-ins is the same story.

    ⚠ `item.get("stage")` alone is NOT the test. The Emulators rows carry no `stage` key at all
    and would have flashed a busy screen on every press while doing nothing slow (found when this
    was first written in ui_rows.py, 2026-09-15, before it was moved here)."""
    kind = item.get("type")
    if kind not in ("switch", "choice"):
        return False
    if item.get("key") in _SWITCHES:
        return True                      # wifi/remote: real daemons, seconds of waiting
    if item.get("setting"):
        return False
    cmd = item.get("set") or item.get("on") or item.get("off")
    return bool(cmd) and not item.get("stage")


# ---------------------------------------------------------------- selftest

def _selftest():
    tmp = tempfile.mkdtemp(prefix="settings-selftest-")
    try:
        # -- fake options gamelist (Tools-menu descriptions)
        gl_path = os.path.join(tmp, "gamelist.xml")
        with open(gl_path, "wb") as f:
            f.write(b'<?xml version="1.0"?>\n<gameList>\n'
                    b'<game><path>./Tools/Network/Wifi.sh</path><name>Wifi</name>'
                    b'<desc>Full Wi-Fi manager.</desc></game>\n'
                    b'</gameList>\n')

        # -- About this console (R20.1): the numbers the pop-up shows. Every source file is
        # absent on the PC, so the reader must degrade to a spoken "cannot be read" on every line
        # and never raise - and the sizes must read the way the owner reads them.
        assert _gb(6.1 * 1024 ** 3) == "6.1 GB" and _gb(229 * 1024 ** 3) == "229 GB"
        meminfo = "MemTotal:         918916 kB\nMemFree: 1 kB\nMemAvailable:     652876 kB\n"
        assert _memory_line(meminfo) == "897 MB in total, 637 MB free", _memory_line(meminfo)
        assert _memory_line("MemTotal:  918916 kB\n") is None, "half an answer is not an answer"
        assert _memory_line("") is None
        about = about_lines()
        assert [label for label, _ in about] == [
            "Card 1", "Card 2", "Both cards", "Memory", "Temperature", "System", "Handheld"], about
        assert all(value for _, value in about), "a line never comes back blank"
        network = [s for s in SECTIONS if s["key"] == "network"][0]
        assert [i["key"] for i in network["items"][:3]] == [
            "wifi", "manage_networks", "network_info"], network
        network_info = _find_item("network_info")
        assert network_info["type"] == "info" and network_info["lines"] == "network", network_info
        net = network_lines()
        assert [label for label, _ in net] == [
            "Wi-Fi", "Network name", "Same Wi-Fi address", "Router", "DNS",
            "Remote access", "Tailscale", "Tailscale address"], net
        assert all(value for _, value in net), "a network line never comes back blank"

        wifi_item = {"key": "manage_networks", "name": "Manage networks", "type": "app",
                     "path": "./Tools/Network/Wifi.sh"}
        gl = _load_gamelist(gl_path)
        assert describe(wifi_item, gamelist=gl) == "Full Wi-Fi manager.", describe(wifi_item, gamelist=gl)
        assert describe({"key": "x", "type": "app", "path": "./nope.sh"}, gamelist=gl) == ""
        jsm_item = {"key": "dup", "type": "app", "jsm": "dup"}
        assert describe(jsm_item) == _JSM_HELP["dup"]
        assert _load_gamelist(gl_path) is _load_gamelist(gl_path), "cached, not reparsed"

        # -- Explorer is gone from Library, and the four screens Row Stack owns still lead the
        # card. Owner curation 2026-09-14, after seeing the built menu: "Carry on from a save"
        # (Session Recall) and "Get more games" (PortMaster) were dropped as rows, and "Resume
        # from last game" moved here OUT of Performance - it sits beside the play history because
        # both are about what you played, not about how fast the console runs.
        lib = [s for s in SECTIONS if s["key"] == "library"][0]
        assert [i["key"] for i in lib["items"]] == [
            "dup", "delete", "health", "reports", "quick_mode", "clear_played"], lib
        # -- and the words on them, dictated by the owner 2026-09-15 (R4.1, decisions D5/D6): the
        # six read as three pairs - find copies then delete them, check the lists then read the
        # checks, resume the last game then forget it. R7.2: this order must NOT be "tidied".
        assert [i["name"] for i in lib["items"]] == [
            "See duplicates", "Delete marked", "Game lists health", "Health reports",
            "Boot from last game", "Clear last played"], lib
        # Those two programs are still ON the card and still on the stock Options menu - only
        # their Row Stack rows went. PortMaster especially: `ports/` belongs to another open task.
        assert _find_item("portmaster") is None and _find_item("session_recall") is None
        # The Wi-Fi symbol row went with its program (owner: "delete entirely, remove the program
        # from card"). Its uninstall MUST run before the file goes - the patch it applies to every
        # theme, and its background service, are undoable only by the script itself.
        assert _find_item("wifi_icon") is None

        # -- Files, owner order 2026-09-14: the memory cards sit beside the USB rows, because both
        # answer "where are my files", and the disc grouping is the odd one out below them.
        files = [s for s in SECTIONS if s["key"] == "files"][0]
        assert [i["key"] for i in files["items"]] == [
            "file_manager", "351files", "usb", "sd", "psx_m3u"], files
        assert "explorer" not in _JSM_HELP, "the dropped item's help text went with it"

        # -- the eight cards, in ROW ORDER, and the Tools CARD is gone (owner ruling 2026-09-14:
        # every tool is distributed). The order is the owner's own, dictated 2026-09-16: "network,
        # performance, screen and sound, themes, emulators, library, files, and device". Screen and
        # sound and Emulators came up out of the tail and Device went last. The declarations in
        # SECTIONS are IN this order - that list is the only source of it - so this assertion is
        # what stops the order drifting back when a card is edited.
        # 2026-12-24 (owner): Albums came out of Screen and sound as the FIRST card, the one the
        # cursor lands on in the System row; the rest keep the 2026-09-16 order.
        assert [s["key"] for s in SECTIONS] == [
            "albums", "network", "performance", "screen_sound", "themes",
            "emulators", "library", "files", "device"], SECTIONS
        # This asserted the OPPOSITE until 2026-09-15 ("the raw tool list must stay reachable").
        # Owner ruling D32 (requirements § 20 R20.7) deletes the row and strikes his own
        # 2026-09-14 escape-hatch ruling: BaRT, the boot menu three crashes fall back to, starts
        # EmulationStation, which carries the stock tool menu. Kept pointing the other way rather
        # than deleted, so nobody restores the row believing it was lost by accident.
        assert _find_item("tools") is None, "the raw tool list is deleted (owner ruling D32)"
        assert _find_item("reorganize") is None, "the tool-menu tidying row went with it (D41)"
        assert _find_item("maintenance") is None, (
            "one row left is not a folder - Update the console came up onto the card (R22.1)")
        assert _find_item("backup") is None and _find_item("backup_make") is None, (
            "the settings-backup rows are deleted (D33) - the scripts stay on the card")

        # -- Device and Screen and sound, final row order (R22.2 / R22.3). The four picture rows
        # moved off Device and the front light stayed behind (D31/D40), Reset an emulator went to
        # the Emulators card (R20.5), and "Set device model" is last (R20.3).
        device = [s for s in SECTIONS if s["key"] == "device"][0]
        assert [i["key"] for i in device["items"]] == [
            "system_info", "controls", "led", "change_time", "update", "device_model"], device
        assert _find_item("screen") is None, "the Screen and light folder is gone, flat (D40)"
        scr = [s for s in SECTIONS if s["key"] == "screen_sound"][0]
        assert [i["key"] for i in scr["items"]] == [
            "brightness", "gamma", "gamma_tune", "nds_overlay", "screen_timings",
            "volume", "sound_output"], scr
        assert _find_item("albums") is None, "Picture albums moved to its own card (owner, 2026-12-24)"
        # Eight rows is the cap (ui_rows.SECTION_ROWS_VISIBLE); a ninth scrolls with no scrollbar.
        assert len(scr["items"]) <= 8, "Screen and sound would scroll silently"

        # -- EVERY row carries owner-facing words. The owner's rule (build contract schema.md):
        # what it does and when to use it, never the file name. A row with no desc is the defect
        # this asserts against - the old gamelist text is mechanics-first and is not a fallback
        # any more for a row we declare ourselves.
        def _walk(items):
            for it in items:
                yield it
                for sub in _walk(it.get("items") or []):
                    yield sub
        declared = [i for s in SECTIONS for i in _walk(s["items"])]
        # The "tool:" exemption that used to stand here went with the raw tool list on 2026-09-15
        # (D32): those disk-read rows were the only ones that could reach this walk without words
        # of our own, so every declared row now carries a description with no exception at all.
        missing = [i.get("key") for i in declared if not (i.get("desc") or i.get("jsm"))]
        assert not missing, "rows with no description: %r" % missing

        # -- the name column truncates at NAME_BUDGET characters and then draws an ellipsis. A
        # longer name reads as "Both cards as one libr..." on the handheld, which is worse than a
        # short one: the row loses the very word that told them apart. Measured off the rendered
        # 640x480 screen 2026-09-14, when 27 of the absorbed rows were over it. The description
        # panel carries the detail, so a row name never needs to.
        for item in declared:
            assert len(item["name"]) <= NAME_BUDGET, (item["name"], len(item["name"]))

        # -- a blocked row names a real sibling, or the block can never resolve and the row is
        # dead on screen with no way to find out why.
        for item in declared:
            blk = item.get("blocked_by")
            if blk:
                assert _find_item(blk["key"]) is not None, item
                assert blk.get("why"), item

        # -- a switch or picker driven by a script must declare how to READ itself back, or
        # apply() can never tell "it worked" from "it silently did nothing" - the exact bug the
        # 2026-09-13 build shipped.
        for item in declared:
            if item.get("on") or item.get("off") or item.get("set"):
                assert item.get("read") or item.get("read_any"), item

        # -- read_state: never raises, and returns the shape its item type promises. Assert the
        # CONTRACT per item type, never the host: on a PC these are all None, on the console the
        # switches and choices carry real state (the host-specific version of this test failed on
        # the device 2026-09-13 with Wi-Fi reading True).
        for section in SECTIONS:
            for item in _walk(section["items"]):
                state = read_state(item)
                if item["type"] in ("app", "folder"):
                    # An app row MAY now carry a state - that is what shows "On"/"Off" beside
                    # "Opens" for a setting whose own script is a dialog we cannot drive.
                    assert state is None or isinstance(state, (bool, int)), item
                elif item["type"] == "switch":
                    assert state is None or isinstance(state, bool), item
                else:
                    assert state is None or (isinstance(state, int)
                                             and 0 <= state < len(item["opts"])), item

        # -- a switch declares EITHER its own apply function or a script to run. One that declares
        # neither is a dead row: `_run_switch` answers "switch 'x' has no apply" and nothing on the
        # console moves, which looks exactly like a switch that is merely refusing.
        for item in declared:
            if item["type"] == "switch":
                assert (item.get("key") in _SWITCHES
                        or item.get("on") or item.get("off") or item.get("path")), item

        # -- OFF-DEVICE IS UNKNOWN, NEVER A READING OF THIS PC. Tailscale is the one device program
        # that is ALSO installed on the owner's Windows desktop, so its read is the only one here
        # that cannot rely on "the command does not exist off the console" to stay honest - without
        # the `/opt/system` guard in `_tailscale_state` this row reported the DESKTOP's connection
        # in a menu about the handheld (caught on the PC 2026-09-16, before any deploy).
        if not os.path.isdir("/opt/system"):
            assert _tailscale_state() == _OFF_DEVICE
            assert tailscale_signed_in() is None
            assert read_state(_find_item("tailscale")) is None

        # -- a bare `tailscale up` runs ONLY on a SIGNED-IN console. Tailscale refuses it otherwise,
        # and the first build let an UNREADABLE sign-in state (None) fall through to it
        # (build/tailscale-connect-20260916/out/q3-device-side.md § 1). Stubbed: no device needed.
        g = globals()
        kept = {k: g[k] for k in ("wifi_on", "_wait_for_route", "_run", "tailscale_signed_in")}
        try:
            ran = []
            g["wifi_on"], g["_wait_for_route"] = (lambda: True), (lambda *a, **k: True)
            g["_run"] = lambda cmd: ran.append(cmd)
            for signed_in, up_expected in ((None, False), (False, False), (True, True)):
                del ran[:]
                g["tailscale_signed_in"] = lambda s=signed_in: s
                fails = _apply_tailscale(True)
                assert any(c[:2] == ["tailscale", "up"] for c in ran) == up_expected, (signed_in, ran)
                assert bool(fails) != up_expected, (signed_in, fails)
        finally:
            g.update(kept)

        # -- item C2: a bare `read` answers THREE ways, never two. `return rc == 0` made exit 0
        # mean ON and EVERY other code mean OFF, so a systemd unit that is not installed (F1), a
        # config file that was never written (`grep -q` exits 2) and a missing binary (127) all
        # drew a flat, confident "Off" on ten rows. `_sh` is stubbed because the real read shells
        # out to the console.
        kept_sh = _sh
        try:
            for rc, want in ((0, True), (1, False), (2, None), (127, None), (None, None)):
                globals()["_sh"] = lambda cmd, _rc=rc: (_rc, "")
                assert _read_spec({"read": "x"}) is want, (rc, want)
            # the other two read shapes are untouched - they already honoured the contract
            globals()["_sh"] = lambda cmd: (0, "b")
            assert _read_spec({"read": "x", "values": ["a", "b"]}) == 1
            globals()["_sh"] = lambda cmd: (1, "")
            assert _read_spec({"read_any": ["x"]}) is None
        finally:
            globals()["_sh"] = kept_sh

        # -- and the rule that keeps it true: a bare `read` must say "no" with exit 1. systemctl
        # does not - `is-enabled` exits 1 for a disabled unit AND for one that is not installed,
        # so a row calling it raw is back to guessing. Those five go through `_unit_read`, which
        # reads the printed STATE and re-exits 0/1/2. The hand-listed `_ES_LOOK` rows that used to
        # be walked alongside `declared` went with that folder on 2026-09-16 (R2.1); every row
        # this rule covers is now declared in SECTIONS and reached by the walk above.
        for item in declared:
            read = item.get("read")
            if read and not item.get("values"):
                assert "systemctl" not in read or "LoadState" in read, (
                    "bare `read` calls systemctl unwrapped - use _unit_read()", item)
        unit_cmd = _unit_read("is-enabled", "play-video.service")
        assert "LoadState" in unit_cmd and "exit 2" in unit_cmd, unit_cmd
        assert "systemctl -q" not in unit_cmd, (
            "systemctl -q would suppress the very word this read exists to read")

        # -- and the ONE row that breaks that rule on purpose: "Lift dark colours" (gamma). Its
        # `off` script deletes the unit file, so an absent unit is the vendor's way of saying OFF
        # (see `_unit_read_absent_off`). Measured on the console 2026-09-16: LoadState=not-found
        # while the feature was off, and the row drew "?". Absent must exit 1, not 2.
        gamma_cmd = _find_item("gamma")["read"]
        absent_branch, rest = gamma_cmd.split("; ", 1)
        assert absent_branch.endswith("|| exit 1"), (
            "gamma must read an absent unit as Off, not as '?'", gamma_cmd)
        # everything after that branch is byte-identical to the generic reader, so present+enabled
        # still exits 0 (On), present+disabled exits 1 (Off), any other word exits 2 ("?")
        generic = _unit_read("is-enabled", "gamma-correction.service")
        assert generic.endswith("; " + rest) and "|| exit 2" in generic, (gamma_cmd, generic)
        assert "|| exit 2" in _unit_read("is-enabled", "play-video.service"), (
            "absence stays UNKNOWN for every unit that is not deleted on the way off")

        # -- item C1: "Set device model" is a FOLDER of three press-and-answer rows and is
        # NOT staged. Its three scripts each open their own "Press A to continue" question on the
        # console's text screen, which a detached apply with EmulationStation stopped and nothing
        # drawn can never answer - it just waits out the 120 s timeout with the menu down.
        dm = _find_item("device_model")
        assert dm["type"] == "folder" and not dm.get("stage") and not dm.get("set"), dm
        models = dm["items"]
        assert [m["key"] for m in models] == [
            "device_r36h", "device_r35s_r36s", "device_r33s"], models
        for m in models:
            assert m["type"] == "app" and m.get("danger"), m
            # one `cmp -s` per row, so the live model reads "In use" and the other two say
            # nothing - the three reads the old picker had, still doing their job
            assert len(m["read_any"]) == 1 and m["opts"] == ["In use"], m
            assert _full_path(m["path"]) .startswith("/opt/system/DeviceType/"), m
            assert open_command(m), "a press must produce a command to run"
        assert not dm.get("danger"), "danger on the folder would confirm-gate opening a list"

        # -- _handheld_line() must accept index 0. Each model row carries ONE option ("In use"),
        # so the row that matches reads back as index 0 - falsy. A truth test here silently
        # discarded the right answer and the About pop-up printed "Cannot be read" on the console
        # while the PC could not show it (every read is None off-device, so the loop fell through
        # either way). This check fakes the read so the PC catches it next time.
        _real_read_state = read_state
        try:
            globals()["read_state"] = lambda item, app_dir=None: (
                0 if item["key"] == "device_r36h" else None)
            assert _handheld_line() == "R36H", (
                "index 0 is a MATCH, not a miss - test read_state() with `is not None`")
            globals()["read_state"] = lambda item, app_dir=None: None
            assert _handheld_line() is None, "nothing matching still reads as unknown"
        finally:
            globals()["read_state"] = _real_read_state

        # -- item 12: the Theme picker. `values` must stay ui_theme's own order; the state is
        # whatever ui_theme says NOW, and None when the UI is not importable (bare device run).
        # Owner 2026-09-14: the Themes section IS the list - one row per look, no nesting and no
        # side-scroll picker. Its rows come from ui_theme at runtime.
        themes_section = [s for s in SECTIONS if s["key"] == "themes"][0]
        assert themes_section["name"] == "Themes", (
            "R2.2: the card is named Themes, not Look, since 2026-09-16")
        mod = _ui_theme()
        if mod is not None:
            rows = themes_section["items"]
            assert rows, "the Themes section must not be empty once ui_theme is importable"
            # NOTHING but skins: the "While it starts up" folder that used to sit above them was
            # deleted by R2.1, and the card's name now says exactly what it holds.
            assert [r["key"] for r in rows] == list(mod.THEME_NAMES), rows
            assert all(r["type"] == "theme" for r in rows)
            assert [r["name"] for r in rows] == [mod.THEME_LABELS[k] for k in mod.THEME_NAMES], (
                "the list shows real labels, never raw keys")
            in_force = [r for r in rows if read_state(r)]
            assert len(in_force) == 1 and in_force[0]["key"] == mod.current_theme(), (
                "exactly one row reads as the theme in force")
        else:
            assert themes_section["items"] == [] or all(
                read_state(r) is None for r in themes_section["items"])

        # -- wifi_on()/pending_restart(): the shapes the header polls, and one process per call
        assert wifi_on() in (True, False, None)
        assert wifi_on() in (True, False, None), "a second call is served from the 5 s cache"

        # -- the choice-parsing logic itself, against a fake es_settings.cfg
        app_dir = os.path.join(tmp, "app")  # an empty app dir: nothing staged to overlay yet
        os.makedirs(app_dir)
        settings_path = os.path.join(tmp, "es_settings.cfg")
        with open(settings_path, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0"?>\n<config>\n'
                    '<string name="PowerSaverMode" value="enhanced" />\n'
                    '<string name="ThemeSet" value="x" />\n</config>\n')
        os.environ["JSM_ES_SETTINGS"] = settings_path
        try:
            # A local fixture, not a menu row: power_saver was removed from the menu (R15 - it only
            # ever eased EmulationStation's own menus off, nothing else reads the key). The
            # es_settings.cfg staging/reading/pending-overlay path needs a "setting"-carrying row to
            # exercise it, decoupled from whether that row still exists in the menu.
            power_item = {"key": "power_saver", "type": "choice",
                          "opts": ["Never", "Normal", "Sooner", "Right away"],
                          "values": ["disabled", "default", "enhanced", "instant"],
                          "setting": "PowerSaverMode"}
            governor_item = _find_item("governor")
            assert governor_item["setting"] == "GlobalPerformanceGovernor", "the game speed is the ES key"
            assert "set" not in governor_item and "read" not in governor_item, (
                "Speed in games must never write the live governor - the next launch would undo it")
            assert _find_item("gpu_gov") is None, "Graphics behaviour is gone - the game speed sets the GPU"
            assert _read_setting_index(power_item, app_dir) == 2, "enhanced is opts[2]"
            assert _read_setting_index(governor_item, app_dir) is None, "GlobalPerformanceGovernor absent"

            # -- game_governor: the console's own key, else the global one, a staged pick first
            assert game_governor("n64", app_dir) is None, "nothing set anywhere: leave the speed alone"
            with open(settings_path, "w", encoding="utf-8") as f:
                f.write('<?xml version="1.0"?>\n<config>\n'
                        '<string name="GlobalPerformanceGovernor" value="powersave" />\n'
                        '<string name="n64.governor" value="performance" />\n</config>\n')
            assert game_governor("n64", app_dir) == "performance", "the console's own speed wins"
            assert game_governor("snes", app_dir) == "powersave", "no key of its own: the global speed"
            n64_row = {"key": "gov_n64", "type": "choice", "opts": ["Same"] + GOVERNOR_OPTS,
                       "values": [None] + GOVERNOR_VALUES, "setting": "n64.governor", "default_index": 0}
            assert _read_setting_index(n64_row, app_dir) == 3, "file says performance"
            assert apply(n64_row, 0, app_dir) == "staged"
            assert game_governor("n64", app_dir) == "powersave", "staged 'same as all games' is used at once"
            assert _read_setting_index(n64_row, app_dir) == 0, "and the row reads it back"
            assert apply(governor_item, 1, app_dir) == "staged"
            assert game_governor("snes", app_dir) == "ondemand", "a staged global pick is used at once"
            es_collections.apply(app_dir, tmp, os.path.join(tmp, "coll-none"), settings_path)
            with open(settings_path, encoding="utf-8") as f:
                applied = f.read()
            assert "n64.governor" not in applied and 'value="ondemand"' in applied, applied
            assert game_governor("n64", app_dir) == "ondemand", "after the save, the file answers the same"

            # a settings read must never stop a game (review.md finding 2): a non-UTF-8
            # es_settings.cfg is an unreadable file, not a crash - treated as "no file".
            with open(settings_path, "wb") as f:
                f.write(b"\xff\xfe garbage")
            assert game_governor("n64", app_dir) is None, (
                "non-UTF-8 es_settings.cfg must not raise - treated as no file")
            with open(settings_path, "w", encoding="utf-8") as f:
                f.write('<?xml version="1.0"?>\n<config>\n'
                        '<string name="GlobalPerformanceGovernor" value="ondemand" />\n</config>\n')

            # -- set_speed: perfmax's writes, exactly - powersave is the fixed userspace speeds
            assert speed_writes("powersave") == [
                (_SPEED_GPU + "governor", "userspace"), (_SPEED_GPU + "userspace/set_freq", "400000000"),
                (_SPEED_CPU + "scaling_governor", "userspace"), (_SPEED_CPU + "scaling_setspeed", "1008000"),
                (_SPEED_DMC + "governor", "userspace"), (_SPEED_DMC + "userspace/set_freq", "528000000")]
            assert [v for _p, v in speed_writes("ondemand")] == ["simple_ondemand", "ondemand", "dmc_ondemand"]
            assert [v for _p, v in speed_writes("performance")] == ["performance"] * 3
            if not os.path.isdir("/sys/devices/platform/dmc"):
                assert len(set_speed("performance")) == 3, "off-device every write fails - and nothing raises"
        finally:
            del os.environ["JSM_ES_SETTINGS"]

        # -- Emulators card (R3): with no es_systems.cfg to read, the card degrades to empty and
        #    never raises (same contract as Tools/Look). FORCE that condition rather than assume
        #    it: this selftest must pass ON THE DEVICE too (SPEC.md's deploy step runs it there),
        #    and the device DOES have /etc/emulationstation/es_systems.cfg - so asserting the file
        #    is absent passed on the PC and failed on the handheld. JSM_ES_SYSTEMS overrides the
        #    path outright with no fallback, so a path that cannot exist is the deterministic way.
        # -- THE ORDER, owner ruling 2026-09-16 ("rank per usage, and those with zero uses rank
        #    alphabetically" / "apply that to both"). Checked on the shared helper itself, because
        #    BOTH cards - Emulators and Performance > Speed per console - are just this function
        #    plus their own row shapes, and a rule checked once cannot drift between two copies.
        #    All three halves of the ruling are here, on one fixture:
        #      1. genesis has 10 games and 3 of them played; gx4000 has 400 and none played -
        #         so a PLAYED console outranks an unplayed one however big the unplayed library
        #         is. Game count is not usage, which is the whole point of the ruling.
        #      2. snes ties genesis at 3 played, so the READABLE name breaks it: Genesis, then
        #         Super Nintendo - stable, never arbitrary.
        #      3. the never-played ones come last, in READABLE-name order: *Amstrad GX4000*
        #         before *NES* although the folder id `gx4000` sorts after `nes`. That inversion
        #         is why the fixture uses gx4000 at all.
        order_index = {"systems": {"gx4000": {"count": 400, "played": 0},
                                   "nes": {"count": 20, "played": 0},
                                   "genesis": {"count": 10, "played": 3},
                                   "snes": {"count": 300, "played": 3},
                                   "n64": {"count": 80, "played": 9}},
                       "empty": {}, "games": []}
        assert _consoles_most_used_first(
            ["gx4000", "nes", "genesis", "snes", "n64"], order_index) == [
            "n64", "genesis", "snes", "gx4000", "nes"], (
            "most used first (n64's 9 played leads), ties by readable name (Genesis before "
            "Super Nintendo), never-played last in readable-name order (Amstrad GX4000 before "
            "NES)", _consoles_most_used_first(["gx4000", "nes", "genesis", "snes", "n64"],
                                              order_index))
        # ⚠ VOID: decision D1 of docs/cosmetics-requirements.md ordered the
        #    Emulators card alphabetically and this is the line that would catch a restore of it -
        #    alphabetical by readable name would read Amstrad GX4000, Genesis, NES, Nintendo 64,
        #    Super Nintendo, which is not what the owner ruled on 2026-09-16.
        assert _consoles_most_used_first(["gx4000", "nes", "genesis", "snes", "n64"],
                                         order_index)[0] == "n64", "usage leads, not the alphabet"
        # an index that cannot be read makes every console a tie, so the whole list is the
        # alphabetical block - degraded, never arbitrary
        assert _consoles_most_used_first(["snes", "gx4000", "genesis"], None) == [
            "gx4000", "genesis", "snes"], "no index -> one zero block, readable-name order"

        emu_section = [s for s in SECTIONS if s["key"] == "emulators"][0]
        _prior_sys = os.environ.get("JSM_ES_SYSTEMS")
        os.environ["JSM_ES_SYSTEMS"] = os.path.join(tmp, "no-such-es_systems.cfg")
        try:
            _sync_emulator_items(_load_index_from_disk(app_dir))
            # R20.5/R22.4: the resets folder is appended by the sync itself and is the LAST row,
            # so it is present even with nothing to read. This asserted `== []` until 2026-09-15.
            assert [r["key"] for r in emu_section["items"]] == ["resets"], (
                "no es_systems.cfg -> no console rows, and the resets folder still lands")
        finally:
            if _prior_sys is None:
                del os.environ["JSM_ES_SYSTEMS"]
            else:
                os.environ["JSM_ES_SYSTEMS"] = _prior_sys

        # -- a fake es_systems.cfg: "nes" has exactly one (emulator, core) combination (no row -
        #    nothing to pick); "snes" and "genesis" each have three real combinations across two
        #    emulators. Names are kept verbatim (owner ruling 7) - no made-up friendly label.
        fake_systems = os.path.join(tmp, "es_systems.cfg")
        with open(fake_systems, "wb") as f:
            f.write(b'<?xml version="1.0"?>\n<systemList>\n'
                    b'<system><name>nes</name><path>/roms/nes</path><emulators>'
                    b'<emulator name="fceumm"><cores><core>fceumm</core></cores></emulator>'
                    b'</emulators></system>\n'
                    b'<system><name>snes</name><path>/roms/snes</path><emulators>'
                    b'<emulator name="snes9x"><cores><core>snes9x</core></cores></emulator>'
                    b'<emulator name="RetroArch"><cores>'
                    b'<core>snes9x_libretro</core><core>bsnes_libretro</core>'
                    b'</cores></emulator></emulators></system>\n'
                    b'<system><name>genesis</name><path>/roms/genesis</path><emulators>'
                    b'<emulator name="picodrive"><cores><core>picodrive</core></cores></emulator>'
                    b'<emulator name="RetroArch"><cores><core>genesis_plus_gx</core></cores></emulator>'
                    b'</emulators></system>\n'
                    # "gx4000" reads as "Amstrad GX4000": its folder id sorts AFTER genesis
                    # and its readable name BEFORE it, which is what proves the sort key is
                    # the name the owner reads and not the folder id (R1.3/D2).
                    b'<system><name>gx4000</name><path>/roms/gx4000</path><emulators>'
                    b'<emulator name="caprice32"><cores><core>cap32</core></cores></emulator>'
                    b'<emulator name="RetroArch"><cores><core>crocods</core></cores></emulator>'
                    b'</emulators></system>\n'
                    b'</systemList>\n')
        os.environ["JSM_ES_SYSTEMS"] = fake_systems
        os.environ["JSM_ES_SETTINGS"] = settings_path  # has no snes.* keys: both start unresolved
        try:
            # -- no index.json yet in this app_dir: "has games" is UNKNOWN, so the games filter
            #    is skipped rather than guessed - an unreadable cache must hide nothing on its own.
            assert not os.path.isfile(os.path.join(app_dir, "index.json"))
            _sync_emulator_items(_load_index_from_disk(app_dir))
            rows = emu_section["items"]
            assert [r["key"] for r in rows] == [
                "emu_gx4000", "emu_genesis", "emu_snes", "resets"], (
                "no index.json -> unknown games state -> the games filter never hides a row. "
                "Nothing is played here, so every console is in the zero block and the block is "
                "ordered by READABLE name: Amstrad GX4000 leads although `gx4000` is the last "
                "folder id (owner 2026-09-16; this is NOT D1's alphabetical card - see the "
                "usage fixture above, where a played console jumps the queue); resets last "
                "(R22.4)", rows)
            assert [r["name"] for r in rows[:-1]] == [
                "Amstrad GX4000", "Genesis", "Super Nintendo"], (
                "R1.4: a row is named for the console, never for its folder", rows)

            # -- the owner's measured case (2026-09-14): a console CAN have a real choice and
            #    still hold no games on this device - EmulationStation itself hides such a
            #    console, so a row for it offers a choice whose effect the owner could never see.
            #    index.json already answers this (library.py's own "systems"/"empty" split); read
            #    it, never re-scan the card to recompute it.
            with open(os.path.join(app_dir, "index.json"), "w", encoding="utf-8") as f:
                json.dump({"systems": {"snes": {"count": 340}},
                           "empty": {"genesis": {"count": 0}}, "games": []}, f)
            _sync_emulator_items(_load_index_from_disk(app_dir))
            rows = emu_section["items"]
            assert [r["key"] for r in rows] == ["emu_snes", "resets"], (
                "genesis has a real choice but no games on this device - no row; the resets "
                "folder is last whatever the console list holds (R22.4)", rows)
            snes_row = rows[0]
            assert snes_row["name"] == "Super Nintendo" and snes_row["type"] == "choice", (
                "R1.4: the readable console name, never the folder id", snes_row)
            assert snes_row["opts"] == [
                "snes9x (snes9x)", "RetroArch (snes9x_libretro)", "RetroArch (bsnes_libretro)"
            ], snes_row["opts"]
            assert snes_row["values"] == [
                ("snes9x", "snes9x"), ("RetroArch", "snes9x_libretro"), ("RetroArch", "bsnes_libretro")
            ], snes_row["values"]
            assert snes_row["setting"] == ("snes.emulator", "snes.core")
            assert snes_row["desc"], "every row needs a description (selftest B)"

            # -- R1.1 (2026-09-16): every console row is a POP-UP LIST. `pick` is the only thing
            #    that says so, and ui_rows.py reads nothing else to decide - a row that lost it
            #    would silently go back to side-scrolling through 34-character emulator names in
            #    a 140px slot, which is the fault the pop-up exists to fix.
            assert snes_row["pick"] is True, ("R1.1: an Emulators row opens a list", snes_row)
            #    ...and R7.1: the options keep es_systems.cfg's own order, so the console's
            #    DEFAULT is the first line of that list. `default_index` and position 0 must agree,
            #    or the pop-up marks one line "default" and the console runs another.
            assert snes_row["default_index"] == 0, (
                "R7.1: the default is the FIRST option - never sort this list", snes_row)
            #    ...and since D60 (2026-09-16) EVERY choice row is a pop-up picker, not the
            #    Emulators rows alone: the owner wants to see the options before scrolling, and
            #    five of these nine write to the hardware on the sideways press itself. Two-option
            #    rows are NOT exempt - `led` (Front light colour) has two options and restarts the
            #    console, which is exactly where seeing them first matters most. A row that lost
            #    `pick` would silently go back to changing the machine with the options unseen.
            for key in ("brightness", "volume", "sound_output", "governor",
                        "cpu_max", "gpu_max", "led"):
                live = _find_item(key)
                assert live is not None and live.get("pick") is True, (
                    "D60: every choice row opens its options as a list", key)

            # -- neither snes.emulator nor snes.core is in the fixture, and that is NOT unknown:
            #    es_settings.cfg is SPARSE, so a name missing from a file we could read means the
            #    console is on EmulationStation's default, which for an emulator is the FIRST one
            #    es_systems.cfg lists. This assertion used to demand None and was asserting a
            #    defect: all 39 rows of the Emulators card drew "?" for a state that was already
            #    in `values`, and ui_rows then treated the "?" as index 0, so the owner's first
            #    press jumped to option TWO and option one could not be reached in one press.
            assert _read_setting_index(snes_row, app_dir) == 0,                 "absent from a readable sparse file -> the row's own default_index"
            #    An es_settings.cfg that is not there at all IS unknown, and still says so.
            kept_es = os.environ.get("JSM_ES_SETTINGS")
            os.environ["JSM_ES_SETTINGS"] = os.path.join(app_dir, "no-such-es_settings.cfg")
            try:
                assert _read_setting_index(snes_row, app_dir) is None,                     "no es_settings.cfg to read -> None, never a lie"
            finally:
                if kept_es is None:
                    del os.environ["JSM_ES_SETTINGS"]
                else:
                    os.environ["JSM_ES_SETTINGS"] = kept_es

            # -- ordering (R1.3/D1, owner 2026-09-15): favourites no longer move this card.
            #    genesis has twice snes's favourites and still sits where its NAME puts it -
            #    favourites order NEITHER card since the owner's 2026-09-16 ruling, which made
            #    played-game counts the only usage key and sent everything unplayed to an
            #    alphabetical block. Both consoles are unplayed here, so both are in that block.
            with open(os.path.join(app_dir, "index.json"), "w", encoding="utf-8") as f:
                json.dump({"systems": {"snes": {"count": 340}, "genesis": {"count": 50}},
                           "empty": {},
                           "games": [{"system": "genesis", "favorite": True},
                                     {"system": "genesis", "favorite": True},
                                     {"system": "snes", "favorite": True},
                                     {"system": "snes", "favorite": False}]}, f)
            _sync_emulator_items(_load_index_from_disk(app_dir))
            rows = emu_section["items"]
            assert [r["key"] for r in rows] == ["emu_genesis", "emu_snes", "resets"], (
                "favourites are not the key any more: genesis has 2 against snes's 1, and with "
                "neither console PLAYED both sit in the zero block, ordered by readable name "
                "(owner 2026-09-16 replaced the favourites order outright); resets last "
                "(R22.4)", rows)

            # -- nor does the game count: genesis (50) against snes (5) leaves the order alone,
            #    because neither figure is a key on this card any more (R1.3)
            with open(os.path.join(app_dir, "index.json"), "w", encoding="utf-8") as f:
                json.dump({"systems": {"snes": {"count": 5}, "genesis": {"count": 50}},
                           "empty": {}, "games": []}, f)
            _sync_emulator_items(_load_index_from_disk(app_dir))
            rows = emu_section["items"]
            assert [r["key"] for r in rows] == ["emu_genesis", "emu_snes", "resets"], (
                "game count is NOT usage: snes's 5 against genesis's 50 changes nothing, because "
                "neither has been played and the zero block goes by readable name - Genesis "
                "before Super Nintendo; resets folder last (R22.4)", rows)

            # -- and the ruling END TO END on this card, not just on the helper above: snes has
            #    been PLAYED (4 of its 5 games) while gx4000's 400 and genesis's 50 have never
            #    been started, so Super Nintendo leads a card whose alphabet would have put it
            #    last, and the two unplayed ones follow in readable-name order. This is the row
            #    order the owner actually sees, and the check that fails if the Emulators card is
            #    ever repointed back at an alphabetical sort (D1, void since 2026-09-16).
            with open(os.path.join(app_dir, "index.json"), "w", encoding="utf-8") as f:
                json.dump({"systems": {"snes": {"count": 5, "played": 4},
                                       "genesis": {"count": 50, "played": 0},
                                       "gx4000": {"count": 400, "played": 0}},
                           "empty": {}, "games": []}, f)
            _sync_emulator_items(_load_index_from_disk(app_dir))
            rows = emu_section["items"]
            assert [r["key"] for r in rows] == [
                "emu_snes", "emu_gx4000", "emu_genesis", "resets"], (
                "the console he has played leads however small its library, and the never-played "
                "ones follow by readable name (Amstrad GX4000, Genesis); resets last (R22.4)",
                rows)

            # -- a corrupt index.json is the same as no index.json: unknown, never a guess
            with open(os.path.join(app_dir, "index.json"), "w", encoding="utf-8") as f:
                f.write("{not json")
            assert _load_index_from_disk(app_dir) is None, "corrupt cache -> unknown, not empty"
            assert _systems_with_games(_load_index_from_disk(app_dir)) is None, (
                "corrupt cache -> unknown, not empty")
        finally:
            del os.environ["JSM_ES_SYSTEMS"]
            del os.environ["JSM_ES_SETTINGS"]
            try:
                os.remove(os.path.join(app_dir, "index.json"))
            except OSError:
                pass

        # -- a non-UTF-8 byte in es_settings.cfg never escapes read_state (UnicodeDecodeError IS a
        #    ValueError). /opt/system is forced on, since this PC has none and would return early.
        bad_settings = os.path.join(tmp, "bad_es_settings.cfg")
        with open(bad_settings, "wb") as f:
            f.write(b'<config>\n<string name="PowerSaverMode" value="\xff" />\n</config>\n')
        os.environ["JSM_ES_SETTINGS"] = bad_settings
        real_isdir = os.path.isdir
        os.path.isdir = lambda p: True if p == "/opt/system" else real_isdir(p)
        try:
            assert read_state(power_item, app_dir=app_dir) is None, "read_state never raises"
        finally:
            os.path.isdir = real_isdir
            del os.environ["JSM_ES_SETTINGS"]

        # -- open_command: the exact ES-launch shell string, for app items only
        cmd = open_command(wifi_item)
        assert cmd == ('sudo chmod 666 /dev/tty1; /opt/system/Tools/Network/Wifi.sh '
                        '2>&1 > /dev/tty1; printf "\\033c" >> /dev/tty1'), cmd
        assert open_command(jsm_item) is None, "a jsm item opens no shell command"
        switch_item = {"key": "wifi", "type": "switch",
                       "path": ["./Tools/Network/Enable Wifi.sh", "./Tools/Network/Disable Wifi.sh"]}
        assert open_command(switch_item) is None, "a switch opens no shell command"
        # the bug of item 11: a path with a space MUST come out quoted, or /bin/sh splits it and
        # runs "/opt/system/Tools/Network/Disable" - which does not exist (rc 127, silently)
        spaced = open_command({"key": "cp", "type": "app", "path": "./Tools/Network/Change Password.sh"})
        assert "'/opt/system/Tools/Network/Change Password.sh'" in spaced, spaced
        assert _full_path("./Tools/Files/351Files.sh") == "/opt/system/Tools/Files/351Files.sh"

        # -- pending_restart: nothing staged yet in this app dir
        assert pending_restart(app_dir) is False, "no pending file -> nothing waiting"

        # -- apply: a Performance choice stages a setting op (deterministic, no subprocess)
        assert apply(power_item, 3, app_dir) == "staged"
        assert pending_restart(app_dir) is True, "a staged op waits for the next apply"
        with open(os.path.join(app_dir, es_collections.PENDING), encoding="utf-8") as f:
            pending = json.load(f)
        assert pending["ops"] == [{"op": "setting", "name": "PowerSaverMode", "value": "instant"}], pending

        # -- the staged value is what the row reads back, though es_settings.cfg still says
        #    "enhanced" until RowStack.sh applies it with EmulationStation stopped
        os.environ["JSM_ES_SETTINGS"] = settings_path
        try:
            assert _read_setting_index(power_item, app_dir) == 3, "instant is opts[3], staged"
        finally:
            del os.environ["JSM_ES_SETTINGS"]

        # -- a SCRIPT-backed staged row: one op per row, keyed by the row, carrying the value the
        #    owner picked and the value the console started at. Before 2026-09-15 this op carried
        #    only a command, so (a) every press appended another one - fourteen of them in one
        #    sitting, each restarting EmulationStation on the way out - and (b) nothing could read
        #    the staged value back, so the row went on showing the OLD one however often he
        #    pressed it. `_read_spec` is stubbed because the real read shells out to the console.
        kept_spec = _read_spec
        try:
            globals()["_read_spec"] = lambda item: 0      # the console starts on option 0
            es_collections._remove_pending(app_dir)
            # A stand-in row, not a real one: what is under test is the row-keyed op, and no
            # surviving staged row has three options ("Set device model" was the fixture
            # until 2026-09-15, when item C1 turned it into a folder of `app` rows).
            row = {"key": "staged_fixture", "name": "Staged fixture", "type": "choice",
                   "opts": ["one", "two", "three"], "stage": True}
            assert _run_item_cmd(row, "true", 1, app_dir) == "staged"
            assert _run_item_cmd(row, "true", 2, app_dir) == "staged"
            ops = es_collections._load_pending(app_dir)
            assert len(ops) == 1 and ops[0]["row"] == "staged_fixture", ("two presses, ONE op", ops)
            assert ops[0]["value"] == 2 and ops[0]["base"] == 0, ops
            assert _pending_row_op("staged_fixture", app_dir)["value"] == 2, "the row reads it back"

            # walking it back to where it started cancels the row outright - it must NOT stage a
            # run that would put the console back where it already is. This is what makes the
            # self-replacing pairs behave: both their directions run the SAME toggle script.
            result = _run_item_cmd(row, "true", 0, app_dir)
            assert result == "now", ("nothing left to apply, so nothing is promised", result)
            assert _pending_row_op("staged_fixture", app_dir) is None, (
                es_collections._load_pending(app_dir))
            assert pending_restart(app_dir) is False, "and no apply is owed"
        finally:
            globals()["_read_spec"] = kept_spec

        # -- _either strips EmulationStation's own restart out of the stock script it runs.
        #    RowStack.sh already stops and starts EmulationStation around the whole apply; leaving
        #    the stock line in made the script start it again mid-apply, once per staged row.
        one = _either("/opt/system/Tools/Screen/Change LED to Blue.sh")
        assert "sed -E" in one and "emulationstation" in one, one
        assert 'exec bash -c "$(sed' in one, one

        # -- apply(): the Emulators card's choice stages BOTH es_settings.cfg keys from one call,
        #    through the unmodified es_collections.stage()/"setting" op - never a second, parallel
        #    write path. _apply_settings() already loops every "setting" op in a batch with no
        #    limit of one per stage() call, so two ops for one row needs no change to
        #    es_collections.py at all.
        os.environ["JSM_ES_SYSTEMS"] = fake_systems
        try:
            assert apply(snes_row, 2, app_dir) == "staged"
        finally:
            del os.environ["JSM_ES_SYSTEMS"]
        with open(os.path.join(app_dir, es_collections.PENDING), encoding="utf-8") as f:
            pending_emu = json.load(f)
        staged_emu = sorted(
            (op["name"], op["value"]) for op in pending_emu["ops"]
            if op.get("name") in ("snes.emulator", "snes.core"))
        assert staged_emu == [
            ("snes.core", "bsnes_libretro"), ("snes.emulator", "RetroArch")], pending_emu

        # -- the staged pair reads back at once, though es_settings.cfg itself is untouched until
        #    RowStack.sh applies it with EmulationStation stopped
        os.environ["JSM_ES_SETTINGS"] = settings_path
        try:
            assert _read_setting_index(snes_row, app_dir) == 2, "the staged pair, read back"
        finally:
            del os.environ["JSM_ES_SETTINGS"]

        # -- a theme row never goes through apply(). The UI calls App.set_theme() with the row's
        # key (ui_rows._activate_section_item), because changing the look mutates the live palette
        # and clears the text cache - neither of which this module can reach - and prefs.py owns
        # the saved "theme" key. apply() must therefore REFUSE a theme row rather than report a
        # success nothing performed. ⚠ This runs on the device too, where ui_theme will not
        # import: the old assertion here was guarded by `if mod is None` and referenced a fixture
        # that no longer existed, so it passed on the PC for a year and raised NameError the first
        # time anyone ran this selftest on the card (2026-09-14).
        theme_row = {"key": "skin", "name": "Skin", "type": "theme"}
        assert apply(theme_row, 1, app_dir).startswith("error:"), "apply() never applies a theme"

        # -- items B1-B6: the switches no longer run the stock scripts, so the ONLY thing that can
        # silently drift is the command list itself. Record it with fakes - no nmcli, no systemctl,
        # nothing touched on this PC - and assert it against the two scripts line by line.
        real_run, real_spawn, real_route = _run, _spawn, _has_default_route
        real_wait, real_wifi = _wait_for_route, wifi_on
        ran = []
        globals()["_run"] = lambda cmd: ran.append(("run", " ".join(cmd))) or None
        globals()["_spawn"] = lambda cmd: ran.append(("spawn", " ".join(cmd)))
        globals()["_has_default_route"] = lambda: True
        globals()["_wait_for_route"] = lambda: True
        globals()["wifi_on"] = lambda: True     # never the device's real radio in a selftest
        try:
            del ran[:]
            assert _apply_wifi(True) == [] and _apply_remote(True) == []
            assert ran == [
                ("run", "nmcli radio wifi on"),
                ("run", "systemctl enable NetworkManager-wait-online"),
                ("spawn", "timedatectl set-ntp 1"),
                ("run", "systemctl start smbd"),
                ("run", "systemctl start nmbd"),
                ("run", "systemctl start ssh.service"),
                ("spawn", "filebrowser -a 0.0.0.0 -p 80 -d /home/ark/.config/filebrowser.db -r /"),
            ], ran
            del ran[:]
            assert _apply_wifi(False) == [] and _apply_remote(False) == []
            assert ran == [
                ("run", "nmcli radio wifi off"),
                ("run", "systemctl disable NetworkManager-wait-online"),
                ("run", "systemctl stop NetworkManager-wait-online"),
                ("run", "timedatectl set-ntp 0"),
                ("run", "systemctl stop smbd"),
                ("run", "systemctl stop nmbd"),
                ("run", "systemctl stop ssh.service"),
                ("run", "pkill filebrowser"),
            ], ran
            # item B3, CORRECTED TWICE. The radio being OFF is refused at once and by name.
            globals()["wifi_on"] = lambda: False
            del ran[:]
            assert _apply_remote(True) == ["No network - turn Wi-Fi on first"]
            assert ran == [], "a refusal runs nothing"
            # The radio being ON with no route is a DIFFERENT answer: wait, and only then refuse.
            # This is the 2026-09-14 defect. Its first fix asserted the opposite of the truth -
            # that `systemctl start NetworkManager-wait-online` waits for the network - so the
            # selftest passed while the device stayed broken (owner re-hit it 2026-09-14: Wi-Fi
            # off, Remote off, Wi-Fi on, and Remote services would not come back). The unit runs
            # `nm-online -s`, which waits for NM's boot-time startup, not for connectivity.
            globals()["wifi_on"] = lambda: True
            globals()["_wait_for_route"] = lambda: False
            del ran[:]
            assert _apply_remote(True) == ["Not connected yet - wait 5s and try again"]
            assert ("run", "systemctl start NetworkManager-wait-online") not in ran, (
                "that unit is not a wait - it must never be used as one again")
            # ...and when the wait WORKS, the flip goes ahead instead of refusing.
            globals()["_wait_for_route"] = lambda: True
            del ran[:]
            assert _apply_remote(True) == []
            assert ("run", "systemctl start ssh.service") in ran, ran
            del ran[:]
            globals()["wifi_on"] = lambda: False
            assert _apply_remote(False) == [] and ran, "turning it OFF never needs a network"
            globals()["wifi_on"] = lambda: True
            # a failing step is reported, and the steps after it still run (no `set -e`)
            globals()["_run"] = lambda cmd: ("boom" if cmd[:2] == ["systemctl", "start"] else None)
            assert _apply_remote(True) == ["boom", "boom", "boom"], "every failure, every step run"
        finally:
            globals()["_run"], globals()["_spawn"] = real_run, real_spawn
            globals()["_has_default_route"] = real_route
            globals()["_wait_for_route"], globals()["wifi_on"] = real_wait, real_wifi
        assert _sudo(["nmcli"]) == ["sudo", "-n", "nmcli"], "root-only commands stay root-only"

        # -- _wait_for_route really polls: it returns as soon as a route appears, and gives up.
        try:
            looks = []
            def _route_on_third():
                looks.append(1)
                return len(looks) >= 3
            globals()["_has_default_route"] = _route_on_third
            assert _wait_for_route(5.0) is True and len(looks) == 3, looks
            globals()["_has_default_route"] = lambda: False
            started = time.monotonic()
            assert _wait_for_route(0.0) is False, "a spent budget answers at once"
            assert time.monotonic() - started < 1.0, "and does not sleep past it"
        finally:
            globals()["_has_default_route"] = real_route

        # -- item B5: apply()'s Result is still a plain string to an unchanged caller, and carries
        # the state _run_switch already read so the caller needs no second nmcli/systemctl.
        ok = Result("now", True)
        assert ok == "now" and isinstance(ok, str) and "%s" % ok == "now"
        assert Result("staged") in ("staged", "restart")
        switch = {"key": "wifi", "name": "Wi-Fi", "type": "switch",
                  "path": ["./Tools/Network/Enable Wifi.sh", "./Tools/Network/Disable Wifi.sh"]}
        assert state_after(ok, switch) is True, "the carried state is used, no second read"
        assert state_after(Result("error: x", None), switch) is None, (
            "a carried None means UNKNOWN and must not trigger a re-read")
        assert state_after("staged", jsm_item) is None, (
            "a plain str carries nothing: state_after falls back to read_state, never the sentinel")
        if mod is not None:
            row = [r for r in themes_section["items"] if r["key"] == mod.current_theme()][0]
            assert state_after("now", row) is True, "the fallback really is a read_state() call"

        # -- item B4: the switch reads are cached, and _invalidate() is what makes the read-back
        # after a flip honest. A cache that outlived a flip would report the PRE-flip state.
        calls = {"n": 0}

        def counted():
            calls["n"] += 1
            return True
        _invalidate("probe")
        assert _cached("probe", counted) is True and calls["n"] == 1
        assert _cached("probe", counted) is True and calls["n"] == 1, "served from the cache"
        _invalidate("probe")
        assert _cached("probe", counted) is True and calls["n"] == 2, "invalidated -> read again"
        _invalidate("probe")

        assert es_collections._selftest()
        print("settings selftest OK")
    finally:
        shutil.rmtree(tmp)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return 0 if _selftest() else 1
    ap.error("--selftest")


if __name__ == "__main__":
    sys.exit(main())
