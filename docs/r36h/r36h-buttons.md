# R36H buttons

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page says what the R36H's buttons do: the hotkey combinations of RetroArch and of the standalone emulators, how to quit a game, save states and brightness, button remaps, and what the power and restart buttons do. Use it whenever a button combination comes up, or when a button seems wrong in a game. There is no input beyond the question: the console's ArkOS build matters, so read it in the records (the R36H state page) and ask the owner which build is on the card if it is not there.

The proof words are defined in the section "Proof words" of device expert; a fact on this page that carries none is unproven. Most combinations below come from outside sources and have not been tried on a console: the test that settles them is the owner's (below).

## Which combinations reach a game

Most combinations are RetroArch's hotkeys, so they reach a game only when RetroArch runs it. A standalone emulator reads none of RetroArch's settings and none of its hotkeys, and has its own keys (below). Which emulator runs a system or a game is in [Emulators on the R36H](r36h-emulators.md). Inside a PortMaster port the combinations also mostly do not apply (see [R36H ports](r36h-ports.md)).

## The FN button

On ArkOS the small **FN** button is a modifier: it does nothing alone, it changes what another button means. The FN rows come from the list's sources (below); the column "Proof" names the sources that were read and that state the row.

| Combo | Does | Proof |
|---|---|---|
| FN + Start | Quit the running game | Unproven, one source: 2bluebox. **One press**, not two |
| FN + X | Open the RetroArch quick menu | Device-proven (console 2, 8 Sep 2026), with one limit: The owner opened RetroArch's in-game menu on console 2 that day with the console in hand, and the record of that day writes the combination as FN + X, but it does not describe the press itself, so the row stays in the owner's test (below). Sources: 2bluebox; Tech Tactician gives FN alone, or Select + X |
| FN + R1 | Save state | Unproven, one source: 2bluebox |
| FN + L1 | Load state | Unproven, one source: 2bluebox |
| FN + B | Reset or restart the game | Unproven, one source: 2bluebox |
| FN + R2 | Fast forward | Unproven, one source: 2bluebox |
| FN + L2 | Rewind | Unproven, one source: 2bluebox |
| FN + Power | Screenshot | Unproven, one source: 2bluebox |
| FN + D-pad Right / Left | Next / previous save slot | Unproven, one source: 2bluebox |
| FN + Y | FPS counter overlay | Unproven, one source: 2bluebox |
| FN + Volume Up / Down | Screen brightness up / down | Unproven, two sources: 2bluebox and Tech Tactician, both say the volume rocker, not the D-pad |
| Select + Start | Quit the game: the fallback exit, and the one PortMaster ports use | Device-proven (console 2, 2 Sep 2026): it quit games on several systems, and one game would not quit with it |

Sources counted: 2bluebox, from which the list was built and which the research of 23 Dec 2026 did not read again; Tech Tactician, read again on 23 Dec 2026, which of these rows states only FN + Volume Up / Down; `r36swiki.com` is not counted, because its page was not read when the list was built (section "Sources"). Hotkeys differ per ArkOS build: the sources cover the R36S and R36H ArkOS family in general, not the exact MultiPanel build.

If a game will not quit with Select + Start, read which emulator runs it ([Emulators on the R36H](r36h-emulators.md)): a standalone emulator has its own exit (below); under RetroArch, try FN + Start. This is a possible answer, not a proven one: The owner solved the one recorded case on 2 Sep 2026, and how is not recorded.

### Four claims no source backs

A list of combos once held four claims no source backs. Do not act on them until tested:

- **FN + Y is the screenshot.** Every source says FN + Y is the FPS counter; the screenshot is FN + Power.
- **FN + A pauses.** No source has this combo at all.
- **FN + Up / Down is brightness.** Sources say FN + Volume Up / Down. The D-pad version may exist on some builds; it is unverified on ArkOS 2.0 MultiPanel.
- **Holding FN is fast forward, and FN + Start twice quits.** Fast forward is FN + R2 (one build documents Select + FN held), and exit is a single FN + Start.

## What ArkOS and an R36S guide document

All of this is unproven on an R36H; each item names its source.

**RetroArch, with Select as the hotkey** (the ArkOS wiki, "Frequently Asked Questions - RG351MP", written for the RG351MP, which has the R36H's chip, RK3326): Select + X, or L1 + R1 + Start + Select, opens the in-game menu; Select + R1 saves the state; Select + L1 loads it; Select + A pauses; Select + B resets; Select + Start exits to EmulationStation. On the RG351MP the global hotkey is R3: R3 with D-pad up / down or volume up / down changes brightness, R3 with Power shuts down safely, and a short Power press sleeps.

**RetroArch on the R36S image** (Tech Tactician's R36S hotkeys guide, tested on ArkOS-R3XS 2.0 (11072025)): save and load state Select + R1 and Select + L1; quit Select + Start pressed twice; fast forward Select + FN held, or Select + L3; brightness FN + volume up / down; quick menu FN, or Select + X. The same guide says the dArkOSRE-R36 build uses other keys (Select + B and Select + A for state, quit with one press).

**The standalone emulators** (the ArkOS wiki, "Frequently Asked Questions - RG351MP"; PPSSPP also from "Frequently Asked Questions - RG351P"):

- mupen64plus: Select + Start exits; Select + R1 saves the state; Select + L1 loads it; Select + A pauses or resumes. Its controls are not reconfigured in the menu. From the update of 09/27/2024 a `controls` folder with `Sample.ini` appears in the n64 games folder after a first run, for a default or per-game control scheme (the ArkOS wiki, "ArkOS Emulators and Ports information").
- PPSSPP on RK3326 devices: L2 opens the PPSSPP menu, L3 loads a state, R3 saves a state; exit through its menu or Select + Start. On RK3566 devices R3 opens the menu instead, so the menu key depends on the device.
- DraStic: R2 swaps the upper and lower screens; L2 swaps dual and single screen; the right stick moves the stylus; R3 taps; L3 opens the DraStic menu; exit through that menu.
- Mednafen-based emulators: Select + R1 and Select + L1 save and load; Select + R2 fast forwards; Select + Start exits.

## The disagreement, and the owner's test

As it stands: the FN rows of this page against the Select combinations that the ArkOS wiki and the R36S guide document. The two agree only on Select + Start as an exit (and the guide says it is pressed twice). The guide, read again on 23 Dec 2026, does not state FN + Start, FN + R1 or FN + L1. Which combinations hold on a console is settled only by a test that the owner does with his hands. The agent asks him for it when a combination matters and this page has no device-proven row for it on that console's build:

1. The agent names the console, a game that RetroArch runs on it ([Emulators on the R36H](r36h-emulators.md)) and the combinations to press, the exits last because they end the game: Select + X and FN + X; Select + R1 then Select + L1, and FN + R1 then FN + L1; Select + B and FN + B; FN + Volume Up and Down; FN + Start; Select + Start once, then twice. For a standalone emulator, it names a game that emulator runs and its keys above.
2. The owner presses each on the console and says what happened.
3. The agent writes what holds for any R36H (a combination and what it does, with its proof word: device-proven or device-proven failure, the console, the date and the build) into this page; what is true of that one console (its build, its settings) goes to that console's part of the R36H state page; the trial and its result go to a memory entry, as keeping the device records says.

## A button that seems wrong in a game

Before calling a button wrong, read the game's own controls in its manual. In ActRaiser, A and X alone do nothing: Y swings the sword, B jumps, and Up + A or Up + X casts a spell; its controls were normal, and a live capture of the input events taken while it ran recorded the presses (device-proven, console 2, 29 Sep 2026; the record; the capture's command is not recorded).

RetroArch keeps a button remap per core as `/home/ark/.config/retroarch/config/remaps/<core>/<name>.rmp`, for example `remaps/ParaLLEl N64/ParaLLEl N64.rmp` and `remaps/Flycast/Flycast.rmp` (device-proven, console 2, 10 Sep 2026: the configuration pull read them on the console). A remap applies only to a game that RetroArch runs with that core. Which remaps a console holds is in its configuration pull; the rule for input configurations, and how remaps are backed up and restored, are in [R36H backup and restore](r36h-backup-and-restore.md).

## Quick Menu versus Settings

The **Quick Menu** (FN + X or Select + X, see above; opened in a game) holds settings for the one running game and its emulator core. **Settings**, RetroArch's own top-level menu, holds settings that apply everywhere. Looking for a global setting inside Quick Menu, or a per-game core option inside Settings, means never finding it. One case: "Threaded Video" (a global Settings toggle) was confused with "Angrylion's threaded sync level" (an N64-only core option, reached only from Quick Menu while an N64 game runs under RetroArch, specific to the Angrylion renderer): a different setting in a different menu. A game run by a standalone emulator ignores RetroArch and both of these menus entirely: nothing set in either reaches it.

## The power and restart buttons

- `/sys/power/state` reads `freeze mem disk`: suspend to RAM is supported (device-proven, console 2, 14 Sep 2026).
- ⚠ **The physical power button already powers off and suspends** (device-proven, console 2, 14 Sep 2026). `/usr/local/bin/oga_events.py` (the `oga_events.service` evdev listener) watches the power key and runs `systemctl poweroff` or `systemctl suspend` itself. `/etc/systemd/logind.conf` sets `HandlePowerKey=ignore` precisely so that daemon owns it. A "Power off" or "Sleep" menu row would duplicate a button the owner already presses. Reboot is the only power action the button does not cover.
- `oga_events` (buttons, FN hotkeys, the power button) does not need EmulationStation: `oga_events.service` has `After=emulationstation.service`, which is ordering only, and `Requires`, `BindsTo` and `PartOf` are empty (read with `systemctl show oga_events` over SSH; device-proven, console 2, 15 Sep 2026). Disabling EmulationStation does not kill the buttons.
- ⚠⚠ **The physical restart button is a hardware reset line** (device-proven, console 2, 27 Sep 2026). No software can remap, delay or guard it. With input listened to on every device at once (`event0` `rk8xx_pwrkey`, `event2` the gamepad, `event3` `odroidgo3-keys`), one press rebooted the console and no input event was emitted on any of them. A "press two buttons to restart" guard is therefore impossible, and every press is a hard cut: no clean shutdown and no game-list flush, the same class as a game-list loss seen on 9 Sep 2026 (device-proven failure, console 2). The clean alternative is Rowstack's Start menu → **Restart console** (with a Yes/No confirm): it writes Rowstack's staged edits (`RowStack.sh --save`) and then runs `systemctl reboot` (unproven: Rowstack's `settings.py`, `POWER_ITEMS`).
- `/usr/local/bin/auto_suspend.py` exists on the card but is not a service: there is no unit file, `systemctl is-active auto_suspend` prints `inactive`, and `pgrep` finds nothing (device-proven, console 2, 14 Sep 2026; read it again on another console). It does not compete with Rowstack's own idle dim and blank.
- Brightness and volume can also be set over SSH, with no `sudo`: the files, the controls and their ranges are in [R36H hardware and software](r36h-hardware-and-software.md).

## Sources

The FN list comes from `https://2bluebox.com/pages/r36s-hotkeys-guide-arkos-shortcuts` (the fullest list), `https://techtactician.com/r36s-handheld-hotkeys-shortcuts-tricks/` (brightness and fast forward) and `https://r36swiki.com/wiki-hotkeys.html` (its page timed out when the list was built and was not read). The section "What ArkOS and an R36S guide document" comes from the research of 23 Dec 2026, which read `https://github.com/christianhaitian/arkos/wiki/Frequently-Asked-Questions---RG351MP`, `https://github.com/christianhaitian/arkos/wiki/Frequently-Asked-Questions---RG351P`, `https://github.com/christianhaitian/arkos/wiki/ArkOS-Emulators-and-Ports-information` and `https://techtactician.com/r36s-handheld-hotkeys-shortcuts-tricks/`.
