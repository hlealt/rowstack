# R36H buttons

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page says what the R36H's buttons do: the FN-key combos, how to quit a game, save states and brightness, and what the power and restart buttons do. Use it whenever a button combination comes up. There is no input beyond the question: the console's ArkOS build matters, so ask which build is on the card if it is not known.

Nothing here has been tested on the device except where a row says so. The proof words are in [device expert](README.md#proof-words). The column "Confirmed" below says how solid each row is.

## The FN button

On ArkOS the small **FN** button is a modifier: it does nothing alone, it changes what another button means. Most combos are RetroArch's, so they work only on systems that run a RetroArch core. **N64 (mupen64plus), PSP (PPSSPP) and Nintendo DS (DraStic) are standalone emulators and ignore every one of them** (the emulator audit). Inside a PortMaster port they also mostly do not apply (see [R36H ports](r36h-ports.md)).

| Combo | Does | Confirmed |
|---|---|---|
| FN + Start | Quit the running game | Two independent sources. **One press**, not two |
| FN + X | Open the RetroArch quick menu | Two independent sources |
| FN + R1 | Save state | Two independent sources |
| FN + L1 | Load state | Two independent sources |
| FN + B | Reset or restart the game | One source |
| FN + R2 | Fast forward | One source |
| FN + L2 | Rewind | One source |
| FN + Power | Screenshot | One source |
| FN + D-pad Right / Left | Next / previous save slot | One source |
| FN + Y | FPS counter overlay | One source |
| FN + Volume Up / Down | Screen brightness up / down | Two sources, both say the volume rocker, not the D-pad |
| Select + Start | Quit the game: the fallback exit, and the one PortMaster ports use | Seen on the device (used by the owner) |

Treat the one-source rows as likely but unproven, and settle them with a five-minute test on the console. Hotkeys differ per ArkOS build: the sources cover the R36S and R36H ArkOS family in general, not the exact MultiPanel build.

If a game will not quit with Select + Start: if the system is N64, PSP or DS, no RetroArch hotkey reaches it; on anything else, FN + Start is the ArkOS-native exit and Select + Start is only a RetroArch config binding that a core can be missing. (This is a possible answer to an old open question, not a proven one.)

### Four claims no source backs

A list of combos once held four claims no source backs. Do not act on them until tested:

- **FN + Y is the screenshot.** Every source says FN + Y is the FPS counter; the screenshot is FN + Power.
- **FN + A pauses.** No source has this combo at all.
- **FN + Up / Down is brightness.** Sources say FN + Volume Up / Down. The D-pad version may exist on some builds; it is unverified on ArkOS 2.0 MultiPanel.
- **Holding FN is fast forward, and FN + Start twice quits.** Fast forward is FN + R2 (one build documents Select + FN held), and exit is a single FN + Start.

## Quick Menu versus Settings

The **Quick Menu** (FN + X, opened in a game) holds settings for the one running game and its emulator core. **Settings**, RetroArch's own top-level menu, holds settings that apply everywhere. Looking for a global setting inside Quick Menu, or a per-game core option inside Settings, means never finding it. One case: "Threaded Video" (a global Settings toggle) was confused with "Angrylion's threaded sync level" (an N64-only core option, reached only from Quick Menu while an N64 game is running, specific to the Angrylion renderer): a different setting in a different menu. N64, PSP and Nintendo DS run standalone emulators and ignore RetroArch and both of these menus entirely: nothing set in either reaches them.

## The power and restart buttons

- `/sys/power/state` reads `freeze mem disk`: suspend to RAM is supported.
- ⚠ **The physical power button already powers off and suspends.** `/usr/local/bin/oga_events.py` (the `oga_events.service` evdev listener) watches the power key and runs `systemctl poweroff` or `systemctl suspend` itself. `/etc/systemd/logind.conf` sets `HandlePowerKey=ignore` precisely so that daemon owns it. A "Power off" or "Sleep" menu row would duplicate a button the owner already presses. Reboot is the only power action the button does not cover.
- `oga_events` (buttons, FN hotkeys, the power button) does not need EmulationStation: `oga_events.service` has `After=emulationstation.service`, which is ordering only, and `Requires`, `BindsTo` and `PartOf` are empty (read with `systemctl show oga_events` over SSH). Disabling EmulationStation does not kill the buttons.
- ⚠⚠ **The physical restart button is a hardware reset line.** No software can remap, delay or guard it. With input listened to on every device at once (`event0` `rk8xx_pwrkey`, `event2` the gamepad, `event3` `odroidgo3-keys`), one press rebooted the console and no input event was emitted on any of them. A "press two buttons to restart" guard is therefore impossible, and every press is a hard cut: no clean shutdown and no game-list flush, the same class as an earlier loss of 3,678 game-list rows. The clean alternative is Rowstack's Start menu → **Restart console** (with a Yes/No confirm): it writes Rowstack's staged edits (`RowStack.sh --save`) and then runs `systemctl reboot`.
- `/usr/local/bin/auto_suspend.py` exists on the card but is not a service and is not running (`systemctl is-active auto_suspend` prints `inactive`, there is no unit file, and `pgrep` finds nothing). It does not compete with Rowstack's own idle dim and blank.
- Brightness: `/sys/class/backlight/backlight/brightness`, an integer 0 to 160, needs no `sudo` (the file is `root:video` mode `rw-rw-r--` and the user `ark` is in group `video`). Write `0` and the backlight really turns off; the original value writes straight back. Volume is the ALSA control `Playback` on card 0 (0 to 237, accepts `N%`) and persists by itself. See [R36H hardware and software](r36h-hardware-and-software.md) for the other measured knobs.

## Sources

The combos come from `https://2bluebox.com/pages/r36s-hotkeys-guide-arkos-shortcuts` (the fullest list), `https://techtactician.com/r36s-handheld-hotkeys-shortcuts-tricks/` (brightness and fast forward) and `https://r36swiki.com/wiki-hotkeys.html` (its page timed out when the list was built and was not read).
