# R36H tools menu

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page explains the Tools menu of an R36H running ArkOS: how it is built, what its scripts are and what they cost, how to add or repair an entry, how to reorganise the menu, and how to install the descriptions that make each entry readable. Use it whenever the Tools entry on the systems carousel comes up. The inputs are the card (or the console over SSH, see [reaching an R36H](reaching-an-r36h.md)) and the entry in question. The proof words are defined in the section "Proof words" of device expert. This page was built from an audit that read a card over USB (console 2's card, 8 Sep 2026): unless a line says otherwise, a fact here is PC-proven (the code and its dependencies check out on disk), not device-proven. A script that a PC read approves can still fail on the console.

Read [card safety](card-safety.md) before anything touches a card. What a console's card holds, and the history of each script he kept or dropped, is on the R36H state page and in the memory notes it links (memory index).

## How the menu is built

- The **Options** entry on the EmulationStation systems carousel (the system-selection screen, not the Start-button menu) is the only script menu on this build. Its definition in `es_systems.cfg` is `<name>options</name>`, `<path>/opt/system/</path>`, `<extension>.sh .SH</extension>`. On a console that starts Rowstack, the same scripts are reached from Rowstack's System row ("Rowstack launches these scripts", below), and EmulationStation's carousel only through the rescue menu's option 1 ([R36H hardware and software](r36h-hardware-and-software.md)).
- `/opt/system/` is on the ext4 system partition, which Windows cannot write. It holds the stock ArkOS entries (Wifi, Password, Update, Network Info, remote services, file managers). **`/opt/system/Tools` is the card's `tools/` folder**, which is why everything below appears inside the "Tools" folder of that menu, and why it is writable from Windows.
- **Placement rule**: owner-built scripts (launchers such as `Reorganize Menu.sh`, `Encyclopedia.sh`, and any future owner-built launcher) live at the `tools/` folder root; community and stock scripts stay in the category folders. This was the owner's ruling, to keep his own tools one level up from everything else. Only a `.sh` directly in `tools/` appears in the menu as a loose entry.
- EmulationStation **recurses into subfolders** and shows each as an enterable folder. A script nested two levels down runs (device-proven, console 2, 8 Sep 2026, with `Gamma/`). A folder appears in the menu if and only if it contains a matching `.sh` beneath it: that is why a folder whose inner `.sh` files were renamed `.sh.hidden` no longer shows.
- ⚠ **`/roms` is exFAT** and stores no POSIX ownership. Never use `cp -p`, `cp -a` or anything that preserves ownership when the destination is the card: it exits non-zero after a perfectly good copy and can kill a script running under `set -e` (device-proven failure, console 2, 8 Sep 2026). Verify a copy by content (size and hash), never by `cp`'s exit alone (the trail).

## The controller rule for every script in `tools/`

A `.sh` in the card's `tools/` folder is launched with **no keyboard and no mouse**: the console has neither, and ArkOS does not map the gamepad to a text UI on its own. That is `gptokeyb`'s job, and the script must start it. **Every script placed there must end on a dismissable prompt the D-pad and A button can operate, and must return to the menu when it is dismissed.** A script that prints and exits leaves the screen dead, and a `dialog` box with no `gptokeyb` running leaves the owner stuck with only a power cycle to escape (device-proven failure, console 2, 4 Sep 2026: a script without the prompt stranded the owner on a dead screen). Read this rule before writing or editing any `.sh` in `tools/`. The working shape, copied from the vendor's own `System Info.sh`:

```bash
#!/bin/bash
[ "$(id -u)" -ne 0 ] && exec sudo -- "$0" "$@"
CURR_TTY="/dev/tty1"
export TERM=linux
sudo chmod 666 "$CURR_TTY" /dev/uinput
printf "\033c" > "$CURR_TTY"

# controller -> keyboard, so the dialog box can be answered
export SDL_GAMECONTROLLERCONFIG_FILE="/opt/inttools/gamecontrollerdb.txt"
pgrep -f gptokeyb | sudo xargs kill -9 2>/dev/null
/opt/inttools/gptokeyb -1 "<this-script-name>.sh" -c "/opt/inttools/keys.gptk" >/dev/null 2>&1 &

ExitMenu() { printf "\033c" > "$CURR_TTY"; printf "\e?25h" > "$CURR_TTY"
             pkill -f "gptokeyb -1 <this-script-name>.sh" || true; exit 0; }
trap ExitMenu EXIT

# ... the work ...

dialog --backtitle "<Title>" --msgbox "<result text>" 12 46 > "$CURR_TTY"
```

The points that are not optional: `sudo chmod 666 /dev/uinput` (gptokeyb writes to it); the `-1 "<script>.sh"` argument (it is how the matching `pkill` finds the process again); redirecting `dialog` to `/dev/tty1` (otherwise the box renders nowhere); and the `EXIT` trap (without it gptokeyb survives the script and keeps eating button presses in EmulationStation). A script satisfies the rule's intent by a different mechanism when it is a launcher that hands off to a native SDL program which reads the gamepad itself and owns its own exit. The record of 8 Sep 2026 names two: `PortMaster.sh` and `JSM.sh` (JSM was retired on 15 Sep 2026).

⚠ **Never leave a `dialog` on screen across an EmulationStation restart.** An action that restarts EmulationStation must end with plain text that needs no input ("Nothing to press. Do not power off.") and `exit 0`, which fires the EXIT trap while EmulationStation is still alive. A script that is a child of EmulationStation is killed when EmulationStation stops; a script that must keep working after the stop hands the work to `sudo systemd-run --no-block …`, a unit outside EmulationStation's process group. A `sync` before the stop makes the log reach the card.

## What each entry is

Verdicts and the history of removed entries are in the memory notes ([the audit); this is what each script does and what it costs.

| Entry | Origin | What it is |
|---|---|---|
| `ArkManager.sh` | community (@lcdyk) | CPU and GPU frequency, core toggles, ZRAM, USB-WiFi modeswitch, Bluetooth |
| `System Info.sh` | community (Jason) | Panel model, RAM, card space, ArkOS version |
| `ThemeMaster.sh` | community (JohnIrvine1433) | Launcher stub for the bundled ThemeMaster binary (EmulationStation themes). It finds its data folder relative to itself |
| `Enable Wifi.sh` and `Disable Wifi.sh` | stock ArkOS | `nmcli radio wifi on/off`, 4 lines each |
| `Gamma.sh` | owner-built | Launcher that makes the `Gamma/` calibration toolkit reachable. Its "Enable gamma correction" installs a systemd service, a persistent boot-time change, which is why that entry is labelled PERMANENT and the presets temporary. `Set Panel1.sh` and `Set Panel4.sh` restart `gamma-correction.service`: run before "Enable gamma correction" they fail silently because no service exists yet |
| `Ghost Loader.sh` | community (Jason) | Installs a daemon that saves per-theme EmulationStation settings and restores them on theme switch. Its watcher marks `es_settings.cfg` immutable mid-cycle; the script now unlocks it unconditionally at watcher startup |
| `ES Logo Changer.sh` | community | Swaps the EmulationStation boot splash SVG. Writes `/bin/emulationstation/resources/splash.svg`. It launches gptokeyb with a label that does not match its own filename: left alone deliberately, because its cleanup uses a broad `pgrep -f gptokeyb` |
| `Plymouth Theme Changer.sh` | community (Sucharek233) | Swaps the Linux boot splash theme. Writes `/usr/share/plymouth/themes/`. Its `ApplyTheme` refuses a theme bigger than the system partition's free space. A black boot screen after a theme can mean the `script` plugin is missing (read from the script), or the crash in the boot splash record of [R36H boot and screen](r36h-boot-and-screen.md); "Revert to default" undoes it |
| `ArkOS Dual SD Manager.sh` | community (jason3x, no-autosync mod by 1sTheCat) | Merges both SD cards into one library: installs `mergerfs` over the two cards' rom trees plus a service that polls every 10 s and rsyncs save-shaped files both ways. Its `rsync -rtu` resolves save conflicts by modification time on a console with no real-time clock. It hard-codes `SD1_PART=/dev/mmcblk0p3` and `SD2_PART=/dev/mmcblk1p1` (both right on an R36H: device-proven, console 2, 28 Nov 2026, the two cards joined on `/roms`). Install and fixes are in [setting up an R36H](setting-up-an-r36h.md). Rowstack's "Both cards as one" row runs it from `tools/Files/` |
| `Encyclopedia.sh` | owner-built | Launches the offline reader in `tools/Encyclopedia/` (R36H Encyclopedia) |
| Rowstack launcher | owner-built | The front-end ([Rowstack](../../README.md)) |

Five stock scripts that need care: `Backup ArkOS Settings.sh` deletes the previous backup before writing the new one, so a failed backup leaves you with neither. `Disable NDS Overlays.sh` prints "NDS Overlays have been Activated" when it has just switched them off; the code is right, the message is wrong. `DeviceType/R36H.sh` is this device: the other two DeviceType scripts are not, and picking one breaks the controls. `Switch to SD2 for Roms.sh` remounts and rewrites about 20 emulator configs and is one-way until its opposite is run. `Wifi-Toggle.sh` is not a simple toggle: switching Wi-Fi off with it blacklists the wireless driver at boot, its icon option patches every theme file and installs a background service, and a blacklisted driver makes the plain `Enable Wifi.sh` appear to do nothing.

- **No network on a console** makes the self-update paths of `ArkManager.sh`, `System Info.sh` and `ES Logo Changer.sh` fail safely (a dialog, not a hang).
- `Enable Remote Services.sh` starts Samba (`smbd`, `nmbd`), SSH and the web file browser for this boot only: the `systemctl enable` lines of `smbd`, `nmbd` and `ssh` are commented out, and the file browser is started as a command. The one change that persists is `systemctl enable NetworkManager-wait-online`; the script starts the services only when the console has a default route. `Disable Remote Services.sh` is its mirror (stop, `pkill filebrowser`, and only `NetworkManager-wait-online` disabled). Read from the saved copies (`bulk/config/roms/tools/Network/`, pulled from console 2 on 10 Sep 2026). No owner ruling makes remote access persist; turning it on after each reboot is in [reaching an R36H](reaching-an-r36h.md).
- `DeviceType/R35S or R36S.sh` copies `retroarch32/retroarch32.r36s` over `retroarch.cfg`, which does not match the `retroarch.<model>` naming every other DeviceType script uses: possibly a typo in the stock script.
- Two scripts write to the Linux system partition, not just to the card: `ES Logo Changer.sh` and `Plymouth Theme Changer.sh`. Neither touches BOOT, a `.dtb` or `boot.ini`, so neither is a flash-level brick risk, and both keep a restore copy.
- The self-replacing toggles (`Change LED to Red.sh`, `Set Launchimage to ascii or pic.sh`, `Set Launchimage to vid.sh`) work by copying their opposite out of `/usr/local/bin` and deleting themselves. Stock ArkOS hardcodes `/opt/system/` for both, so after a reorganisation each derives `HERE="$(cd "$(dirname "$0")" && pwd)"`, installs its sibling into its own folder and rewrites the sibling's `/opt/system/` references; without that, the first toggle reinstalls a stock copy and regresses.
- `PS1 - Generate m3u files` deletes every existing playlist first and builds one for every title, single-disc games included.

## Reorganising the menu: `Reorganize Menu.sh`

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

The tool groups the menu into six folders under `/roms/tools/`: `Network`, `Files`, `Themes`, `Screen`, `System`, `Games`. It moves both the card's scripts and the stock `/opt/system/` root scripts into them, so everything ends up on the card, PC-maintainable and reflash-safe, at the cost of one extra menu level (Options → Tools → Network → …). Its menu: 1) Preview (changes nothing), 2) Apply, 3) Undo last apply, 4) Install menu descriptions, 5) Organize the Advanced folder, then Exit. The script and a reorganised tree are saved in `areas/gaming/vintage/r36h/bulk/tools-tree-20261128/`.

**Run it in this order. Preview is not optional.**

1. **Preview on the console** (the owner, on the console's screen: `Reorganize Menu` → 1). It changes nothing, and it copies every `.sh` at the `/opt/system/` root to `/roms/tools/menu-reorg/inspect/` as `<name>.sh.txt` (the `.txt` keeps them out of the menu), because the root inventory is otherwise invisible from Windows.
2. **Card back to the PC** (the owner moves the card; the agent reads, then says what it will change in the script and waits for his yes). Read `menu-reorg/reorg-log.txt` and the `inspect/` folder. Extend the `CLASSIFY` table at the top of the script for every `UNCLASSIFIED` line, and grep the inspected scripts for relative self-location (`BASH_SOURCE`, `dirname "$0"`, `$(pwd)`): any script that finds its own folder that way breaks when moved and must be excluded or rewritten, the way `ThemeMaster.sh` was. The stock names in a classification table are guesses until the root inventory has been seen; anything unmatched is left in place and logged `UNCLASSIFIED`, never guessed into a folder.
3. **Apply on the console** (the owner puts the card back and runs `Reorganize Menu` → 2). It is re-runnable: after an ArkOS update restores stock scripts at the root, run it again and it sweeps only the new ones.

Safety: `set -Eeuo pipefail` plus an ERR trap that logs the failing line; it never overwrites (destination exists means SKIPPED); a cross-filesystem move is copy, size and md5 verify, then remove the source, and a mismatch keeps both and aborts; a preflight write-probes both filesystems; every action is recorded in `menu-reorg/manifest.tsv`, so Undo reverses exactly and refuses entirely if anything changed since. `ThemeMaster.sh` finds its data folder relative to itself, so Apply rewrites that one line to the absolute path (backed up, reversible) before moving it. `Gamma/` stops appearing as a menu folder because its inner `.sh` files are renamed `.sh.hidden`. `PortMaster/` is left entirely alone.

⚠ Every non-preview option sets `DRY=0` explicitly. An option added to the script without it runs in whatever mode the last choice left behind, and an Advanced organisation run that way moves nothing.

**The `Advanced/` folder is organised in place and must never be moved onto the card.** `Enable Quick Mode.sh` and `Screen - Switch to Original Screen Timings.sh` self-replace through hardcoded `/opt/system/Advanced/` paths; both NDS Overlay scripts branch on whether `/opt/system/Advanced/Switch to SD2 for Roms.sh` exists (so that file stays at the Advanced top level); and `Switch to SD2 for Roms.sh` runs `umount /opt/system/Tools`, which is the card itself. Menu action 5 takes `Advanced/` from 20 loose scripts to 6 loose plus 4 subfolders: `Reset Emulators/` (the 9 `Restore Default …` scripts plus `Restore ECWolf Joystick.sh`), `Controls/` (`Controller Tester.sh`, `Fix Global Hotkeys.sh`, `Reset EmulationStation Controls.sh`), and the existing `NDS Overlays/` and `Video Boot/`. `Restore ArkOS Settings.sh` must not be swept into `Reset Emulators/`, because it pairs with `Backup ArkOS Settings.sh`: the step uses explicit file lists, never a `Restore*` glob. The same step re-points three lines of `Switch to SD2 for Roms.sh` that name scripts the reorganisation moved into `Tools/Files/` (without it SD2 switching is silently broken).

**PortMaster's launcher.** A PortMaster update puts a launcher back at the tools root (on ArkOS PortMaster moves every extracted `.sh` to `tools_dir`). Whether the store's launcher belongs on the menu at all is the owner's choice, and the records hold two states: on 8 Sep 2026 the launcher was sorted into `Games/` (after an update, re-run `Reorganize Menu` → Apply to sort it back there); on 14 Sep 2026 he had both launchers (`Games/PortMaster.sh` and a copy at the tools root) deleted from his console's menu, the PortMaster folder and the ports kept. Unproven which holds for a console now: after a PortMaster update, ask him whether the launcher stays, then sort it or remove it. The folder `/roms/tools/PortMaster` itself must stay where it is: `Games/PortMaster.sh` resolves its data by the absolute path `/opt/system/Tools/PortMaster`, and moving the folder into `Games/` is the outage written up in [R36H ports](r36h-ports.md). A duplicate `PortMaster/PortMaster.sh` is byte-identical to the one in `Games/` and PortMaster's own code deletes it, so deleting it is safe.

## Menu descriptions

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

EmulationStation shows each script as if it were a game, so it can carry a description from a gamelist. For the `options` system that file is `/opt/system/gamelist.xml`, on the ext4 partition, so it cannot be written from Windows. The source of truth is `tools/menu-reorg/options-gamelist.xml` on the card (editable from the PC). An entry added to the source is invisible until the install runs.

**Install** with menu item 4 of `Reorganize Menu.sh`, or over SSH: `sudo cp /opt/system/gamelist.xml /opt/system/gamelist.xml.bak-<tag> && sudo systemctl stop emulationstation && sleep 4 && sudo cp /roms/tools/menu-reorg/options-gamelist.xml /opt/system/gamelist.xml && sudo chown ark:ark /opt/system/gamelist.xml && sudo systemctl start emulationstation` (device-proven, console 2, 9 Sep 2026, before the console started Rowstack). EmulationStation reads the file only at startup and writes its own in-memory copy back on exit, so installing while it runs achieves nothing: the file is pushed aside to `gamelist.xml.old` and replaced by EmulationStation's own version with no descriptions (device-proven failure, console 2, 8 Sep 2026). The screen goes black for a few seconds. The menu item hands a detached `systemd-run` unit the sequence stop, wait, copy, start, because the script is a child of EmulationStation and would be killed mid-way; the dialog appearing to fail at that moment is expected.

Two conditions must hold for a description to show, and one setting is the last lever:

1. **The entry needs an `<image>`.** EmulationStation picks its gamelist layout automatically: a system where no entry has an `<image>` gets the basic view, a plain list with no metadata panel, so `<desc>` has nowhere to render. A `desc` with no `image` renders nothing at all. PNGs do not create menu folders: only `.sh` does.
2. **The active theme must define `md_description`.** A theme without it silently blanks every menu description. Themes found with no `md_description` (PC-proven, read on the PC, 8 Sep 2026): `R36H-theme-freeplay`, `R36H-theme-nes-box`, `es-theme-nes-box`, `es-theme-CODY-FLUX`, `es-theme-carbon8`, `es-theme-lumin8`, `minun-ui`. Grep a new theme for `md_description` before proposing it, and read the active theme from `/home/ark/.emulationstation/es_settings.cfg` (ext4; it also holds the ScreenScraper password: read and edit it in place on the console and never copy it to the card).
3. The last lever, if descriptions still do not appear, is `GamelistViewStyle` in `es_settings.cfg`: set it from `automatic` to `detailed`. Diagnosis order: which theme is active, do the entries have `<image>` and do those icon files exist, then `GamelistViewStyle`.

**Descriptions are rendered into the image.** The description panel is small and scrolls, and the image box is about four times larger, so each entry's description is rendered into its image and `<desc>` is kept as the fallback. The canvas is 416x360 (`maxSize 0.65 x 0.75` of a 640x480 screen, 1:1 on the themes with the biggest box; other themes use 304x303, 320x288 or 256x216). The generators are in `areas/gaming/vintage/r36h/scripts/menu-images/`: `descimg.py` renders one PNG per gamelist entry straight from the gamelist's own `<name>` and `<desc>`, so the text has one source (`--gamelist`, `--out`, `--font`, and `--only <path>` to render one entry; it rewrites the gamelist only when an `<image>` path changed), and `icons.py` makes the older flat category icons. Output goes to `tools/menu-reorg/desc-img/`. Write each description from reading the script, not from its name, and state plainly when it deletes files or makes a change that survives a reboot. The priority for the room: what it does; the symptom that makes it the right tool; what it costs (exactly what is deleted or overwritten, and whether it is reversible); anything the name does not suggest.

## Adding a tool

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

**No script may be added to the card's `tools/` folder without a matching entry in `tools/menu-reorg/options-gamelist.xml` carrying `path`, `name`, `desc` and `image`**, the same four fields a game carries. A tool with neither is a bare filename on the carousel that nobody can identify. In the same change, on the card in the PC reader and after the owner's yes, the agent does steps 1 to 3:

1. Put the `.sh` in the right category folder under `tools/` (`Network`, `Files`, `Themes`, `Screen`, `System`, `Games`), or at the `tools/` root if it is an owner-built launcher.
2. Add a `<game>` block to `options-gamelist.xml` with the path as `./Tools/<Category>/<file>.sh`, a `name`, a `desc` written from reading the script, and an `<image>` element (any placeholder text; the next step overwrites it).
3. Run `python -X utf8 areas/gaming/vintage/r36h/scripts/menu-images/descimg.py`, which renders one card image per entry into `tools/menu-reorg/desc-img/` and rewrites every `<image>` path. It reads the card directly and is safe to re-run.
4. Install the descriptions on the console (above). ⚠ Editing the card changes nothing on the console by itself.
5. The `.sh` itself must satisfy the controller rule above.

## Rowstack launches these scripts

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

Rowstack's System row keeps this nested Tools menu exactly as it is. Anything that builds a command string for this menu must quote the path and must not trust a compound command's exit status: eight of these scripts have a space in their name (`Disable Wifi.sh` included), and one unquoted path in Rowstack's launcher broke every one of them while the app reported success (PC-proven, found in Rowstack's code on 14 Sep 2026). Rowstack's own carousel entry is a `<system>` block in `/etc/emulationstation/es_systems.cfg`, which an ArkOS update wipes (re-apply the block from Rowstack's own notes, which hold it whole: the carousel entry in Rowstack's `SPEC.md`, see [Rowstack](../../README.md); keep no copy of the file: the file as it was before is the same file with that block taken out). EmulationStation loaded the entry on 14 Sep 2026 and came back active, the entry placed right of Options in the system list (device-proven over SSH: `archives/gaming-records/rowstack-build/system-view-redesign/out/carousel-entry.md`); nobody saw it on the screen in that record: unproven on the screen. The stock SD-source scripts in `Advanced/` touch that file too: the hidden `Read from SD1 and SD2 for Roms` replaces the live file with `es_systems.cfg.dual`, so after an ArkOS update re-apply the block to `.dual` as well. `Switch to SD2 for Roms.sh` rewrites every `<path>/roms/` to `/roms2/` in place, which repoints the block at `/roms2/tools/RowStack/menu/`; whether the entry survives that is unproven.

## Themes and the menu

The facts of this section are from a batch of themes prepared on the PC and never selected on a console (8 Sep 2026): unproven on the device. A theme whose `theme.xml` is not at its own folder root is invisible to EmulationStation (no error: it never appears in UI Settings → Theme Set), so flatten a GitHub zipball's `repo-branch/` wrapper and check for a second level of nesting. A theme built for a 480x320 device is the wrong shape for the 640x480 4:3 panel and must be rejected, whatever it looks like in screenshots. Theme weight affects the menu only, never gameplay. Never `/MIR` or delete-sync the card's `themes/` folder against the mirror: the card deliberately holds files the mirror does not (ArkManager's WiFi-icon patch inside the original theme folders), which are on-device state and must never be copied back. Facts from the themes batch.
