# R36H ports

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page installs and repairs PortMaster ports on an R36H: games that are the original game's code recompiled for ARM Linux, or an open-source engine, running natively on ArkOS (nothing is emulated). The inputs are the port wanted and whether the console has a network. PortMaster is the installer and catalogue: it downloads the port zip, unpacks it into `ports/`, pulls any shared runtime and writes the gamelist entry. The ranked list of ports to install is `areas/gaming/vintage/library/lists/ports.md`, tagged `[free]` (needs nothing but the download) or `[needs game files]`; its Status column is machine-refreshed, so do not hand-edit it.

**`ports/` has its own owner.** Nobody else touches a card's `ports/` folder or the library mirror's `ports` folder, and the library's write tools skip it; read-only readers opt in explicitly and never write. A deletion of a port on the console is refused by Rowstack, and the mark is applied on the PC. The ports session in turn never touches the game-system folders. `game-library copy` refuses the `ports` system: ports travel with the card 1 setup ([setting up an R36H](setting-up-an-r36h.md)). The ports tree is mirrored in the library like everything else, laid out exactly as on the card ([backup and restore](r36h-backup-and-restore.md)).

Read [card safety](card-safety.md) before touching a card. The proof words are defined in the section "Proof words" of device expert; a fact on this page that carries none is unproven. Ports launch and play: The owner confirmed it on the console after an offline install through `autoinstall/` with the runtimes staged by hand (device-proven, console 2, 2 Sep 2026; the record). Which ports a console has installed now is in the records (the R36H state page).

## What the hardware allows

| R36H spec | Consequence |
|---|---|
| RK3326, 4x Cortex-A53, Mali-G31 (its clock is in [R36H performance](r36h-performance.md)) | Doom, Build and Quake-era engines and 2D games run at full speed. GTA III-class games and OpenMW are choppy to unplayable |
| 1 GB RAM | Big FNA and Mono games (Stardew, Celeste) fit but are tight, with slow first launches |
| 640x480 screen | Ports render at 640x480; text-heavy strategy ports (OpenTTD, Wesnoth) are cramped but usable |
| No touchscreen | Mouse-driven ports use the analog stick as a mouse (gptokeyb) |
| aarch64 | Every current PortMaster port targets aarch64: architecture is never the blocker |

The consequences in this table are unproven. The ports recorded running on a console are X-Moto and Minecraft Java, the second slowly (device-proven, console 2, 2 Sep 2026).

GameCube cannot be run, and no port changes that: Dolphin targets a modern multi-core phone chip or a PC, and this device has an RK3326 with 1 GB of RAM. The practical ceiling is PS1, Nintendo DS and Dreamcast plus the ports. `ClassiCube`, the only catalogue port with "cube" in its name, is a Minecraft Classic remake and unrelated.

## Is a port in the catalogue? Check the index

`portmaster.games` renders its list in JavaScript, so fetching that page returns an empty shell, and an agent that reads it wrongly concludes a port is absent (X-Moto was once reported "not in the catalogue" and is there). The authoritative list is one JSON file of about 3.7 MB, no authentication: `https://raw.githubusercontent.com/PortsMaster/PortMaster-Info/main/ports.json`. Keys are zip names (`xmoto.zip`); each entry carries `attr.title`, `attr.rtr` (ready to run, no game files needed), `attr.reqs` (hardware needs such as `analog_2`, `!lowres`), `attr.avail` (the device list: **this device is `r36s`**), `attr.inst_md` (the real, long install instructions; the short `attr.inst` is often only a pointer), `attr.genres`, `rating`, and `source.url` plus `source.md5` for a direct, verifiable download. 1350 of the 1413 ports were listed for `r36s`. Filter on `attr.avail` first, then on `attr.rtr` to separate "installs and plays" from "needs game files you must own".

## Where PortMaster lives

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

⚠⚠ **`tools/PortMaster/` wins over `ports/PortMaster/`, and it wins on the folder existing, not on the folder being usable.** Every port launcher and `PortMaster.sh` carry this block:

```
if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi
source $controlfolder/control.txt
```

The test is `-d` (the directory exists), never `-f control.txt`. On this device `/opt/system/Tools` is the card's `tools/` folder. So any `tools/PortMaster/`, stale, partial or completely empty, captures every port on the card, and every one of them dies on that `source` line: instant exit, back to the menu, with the log in `tools/PortMaster/log.txt`. PortMaster also creates that folder itself: its `harbourmaster` component writes settings to `<tools>/PortMaster/config` with the tools directory hardcoded (`HM_DEFAULT_TOOLS_DIR: /roms/tools`). An install placed in `ports/` therefore manufactures an empty `tools/PortMaster/` on its first successful run and breaks every port at the next boot (device-proven failure, console 2, 2 Sep 2026; the trail).

**The complete install belongs in `tools/PortMaster/`, and never split across the two folders.** `ports/PortMaster/` must not be recreated: one program, one folder. A stale or partial copy found in `tools/` is replaced in place with the current release, not moved to `ports/`. A genuinely obsolete one is deleted with its launcher `tools/PortMaster.sh`, not parked under another name: PortMaster's releases (`PortsMaster/PortMaster-GUI`) give it again if it is ever needed, and the runtimes of its `libs/` are downloaded again as "Installing a port", (c), says. A delete on a card is the owner's step, from the exact command the agent hands him ([card safety](card-safety.md), "An agent cannot delete on a card root"). Never patch the resolution order in the scripts: the next PortMaster update restores it. The symptom seen when the tools folder held only settings was `PortMaster.sh: line 35: .../utils/pmsplash.txt: No such file or directory` and `line 175: ./pugwash: No such file or directory`.

A console can carry two launcher entries, both a copy of the same script and both correct: `tools/PortMaster.sh` (in the Tools menu) and `ports/PortMaster.sh` (in the Ports menu). Each resolves the control folder itself. Which launchers a console carries is in the records; before putting a launcher back on a console that has none, ask the owner: on 14 Sep 2026 he had both of the store's launchers in console 2's Tools menu (`Games/PortMaster.sh` and a copy at the tools root) deleted, with the PortMaster folder and the ports kept ([R36H tools menu](r36h-tools-menu.md), "PortMaster's launcher", holds both states the records give). To put one back in the Ports menu, the agent, after his yes, copies `tools/PortMaster/PortMaster.sh` to `ports/PortMaster.sh` (PC-proven, 2 Sep 2026: the script `cd`s to its control folder before doing anything, so it behaves identically from either location). Do not replace it with a wrapper. A PortMaster update puts a launcher back at the tools root; see [R36H tools menu](r36h-tools-menu.md).

**Check the version first.** Compare `tools/PortMaster/version` with the latest tag at `PortsMaster/PortMaster-GUI`. A stale PortMaster fails silently against port zips pulled from the current index (device-proven failure, console 2, 2 Sep 2026: PortMaster 8.7.1 of August 2024 installed none of 17 zips from the 2026 index).

## Installing a port

**(a) On the device, over Wi-Fi.** The console reaches a network through a USB Wi-Fi adapter of the TL-WN725N class (an RTL8188-family chip) in the data-capable USB-C port ([R36H hardware and software](r36h-hardware-and-software.md) has the chipset rules and the proof). USB tethering from an Android phone failed: the interface is detected as a "wired connection" but never receives an address (device-proven failure, console 2, 2 Sep 2026). Whether PortMaster opens its own catalogue over the network has not been recorded, so method (a) is available but unproven. The owner does these steps on the console, with the agent saying what to press: join the Wi-Fi (EmulationStation's `Start` → `Network Settings`, which a console that starts Rowstack runs only after the rescue menu's option 1, or the rescue menu's option 2 Wifi: both in [R36H hardware and software](r36h-hardware-and-software.md), section "The rescue menu"); open PortMaster from a launcher (above) and let it start (the first run downloads the port index); update PortMaster first (`Options` → `Update PortMaster`); browse, filtering by **Ready to Run** versus ports needing original game files; confirm the download. PortMaster fetches the port zip plus any declared runtime, unpacks to `ports/<portname>/`, drops `<Port Name>.sh` in `ports/` and refreshes the gamelist.

**(b) Offline, from the PC.** The agent says what it will copy and, after the owner's yes, writes to the card in the PC reader; the owner moves the card and launches PortMaster on the console.
- **Autoinstall (preferred, keeps permissions and metadata correct):** download the port zip, drop it untouched into `tools/PortMaster/autoinstall/` (or `ports/autoinstall/`, which the launcher also scans), then launch PortMaster on the device: it installs everything there and empties the folder (device-proven, console 2, 2 Sep 2026: 16 of 17 zips installed).
- **Manual unzip (works, sometimes wrong permissions):** unzip into the card's `ports/`. The result must be `ports/<Port Name>.sh` beside `ports/<portname>/`: `.sh` at the root, data folder next to it. If the `.sh` ends up inside the folder, nothing appears in the menu.

**(c) Runtimes offline**, needed when the device has no network, because a port that needs a shared runtime cannot install it. The agent stages the runtime first, on the card in the PC reader, after the owner's yes:
1. Read which runtimes each port declares: `attr.runtime` per port in `ports.json`. Absent or empty means self-contained, and it installs offline as it is.
2. Download `runtimes.all.aarch64.zip` from the `PortsMaster/PortMaster-New` releases (about 1.8 GB; its md5 is published in `runtimes_zips.json` in the same release) and verify it.
3. Extract only the needed `.squashfs` members straight into `tools/PortMaster/libs/`, writing a `<name>.squashfs.md5` sidecar beside each.

The ports installed this way ran (device-proven, console 2, 2 Sep 2026).

⚠ Do not drop the 1.8 GB zip into `autoinstall/`: the launcher handles `runtimes*.zip`, but the device would unzip 1.8 GB from a slow card to obtain 45 runtimes when 5 are wanted. Every port ships its own `libs/` inside its folder; the only shared runtimes live in `tools/PortMaster/libs/` (for example the mono squashfs for Stardew, Celeste and other FNA/XNA games, and the `frt_*` Godot runtimes). ⚠ Runtimes staged by hand are not tracked by PortMaster's own bookkeeping: if PortMaster is ever reinstalled or reset, check they survived before assuming a port broke.

When PortMaster offers to overwrite game data you placed before it ran (a Steam `valve` folder, a Minecraft folder, a PokeMMO client with its ROMs), **answer NO every time**: it replaces the ARM64 native libraries with Windows ones.

## Game files

PortMaster never distributes commercial game data: supply it from a copy you own. Legal sources in order of convenience: GOG (DRM-free; extract with innoextract or install), Steam (`steamapps/common/<Game>/`; some ports need a specific branch or the Linux depot), itch.io and Epic (DRM-free builds), and shareware or freeware releases (the Doom shareware WAD, Freedoom, Tyrian 2000, the Diablo shareware MPQ; several ports bundle these). The agent copies the data the owner supplies, after his yes; the destination is always `ports/<portname>/`, sometimes a named subfolder inside it:

| Game | Port folder | Put files in | What exactly |
|---|---|---|---|
| Stardew Valley | `ports/stardewvalley/` | `gamedata/` | The whole retail install (`Stardew Valley.exe` or `StardewValley.exe`, `Content/`, DLLs). It must be the Compatibility branch (1.5.6): Steam Properties → Betas, or the GOG beta channel. The 1.6 port is separate: `ports/stardewvalleymainline/`, Windows Steam files, mods in `Mods/` |
| Half-Life | `ports/Half-Life/` | `valve/` | The complete Steam `valve` folder; the launcher checks `Half-Life/valve/halflife.wad`. Opposing Force goes to `gearbox/` and Blue Shift to `bshift/`; the port writes their extra `.sh` launchers on first run |
| Doom, Doom II, Freedoom | `ports/doomengines/` | `iwads/` | `DOOM.WAD`, `DOOM2.WAD` and so on. Ready to Run as it is (it ships the Doom shareware WAD and `FREEDOOM1.WAD` and `FREEDOOM2.WAD`). Mods (`.pk3`) go in `mods/`; each game is described by `doomfiles/*.doom` (for example `IWAD=iwads/DOOM.WAD`). Engines: GZDoom 4.14.2 and 4.11.3, Crispy Doom 7.0.0, picked with L1/R1 in the launcher |
| Diablo (DevilutionX) | `ports/devilutionx/` | port folder root, no subfolder | `DIABDAT.MPQ` from the CD or the GOG installer. Hellfire also needs `hellfire.mpq`, `hfmonk.mpq`, `hfmusic.mpq` and `hfvoice.mpq`. Do not delete `gamecontrollerdb.txt` (the pad stops working). The shareware MPQ is bundled, so it runs before anything is added |
| Duke Nukem 3D | `ports/rednukem-dn3d-atomic/` | `gamedata/` | `duke3d.grp` and `duke.rts` from the Atomic Edition (Steam or GOG). Older documents mention `ports/rednukem/gamedata`; the current script uses the `-dn3d-atomic` folder |
| Undertale | `ports/undertale/` | `assets/` | The contents of the folder that holds all the `.ogg` files (Windows `\Undertale`; Linux `Undertale/assets`). It needs `assets/data.win` (a Linux `game.unx` is renamed automatically). The first launch repacks into `undertale.port` and deletes `assets/` |
| Celeste | `ports/celeste/` | `gamedata/` | A DRM-free install (itch.io Linux build or Epic Windows build): `Celeste.exe` plus `Content/`. The first launch spends minutes recompressing textures (not a hang). Celeste Classic is a separate, fully free port needing nothing |
| Balatro | `ports/balatro/` | port folder root | `Balatro.exe` from Steam (or `Balatro.love` from the macOS app bundle). The first launch patches into `Balatro_pm` and asks layout and performance questions |
| PokeMMO | `ports/pokemmo/` | port folder root plus `roms/` | `PokeMMO.exe` and `data/` from the official portable client (`pokemmo.com/en/downloads/portable`). Then Pokémon ROMs in `roms/`: FireRed (Kanto), Emerald (Hoenn), Black or White (Unova), **Platinum** for Sinnoh (Diamond does not work), HeartGold or SoulSilver for Johto. Whether it detects a newly added Platinum or SoulSilver ROM is untested here; the likely cause of a rejection is a decrypted-versus-encrypted dump mismatch, not the filename |
| Minecraft Java Edition | `ports/minecraftjava/` | port folder root | The whole `.minecraft` folder from the PC's `%appdata%`. Only versions 1.7.10 and 1.12.2 work, Vanilla or Forge; 1.7.10 Vanilla is fastest. It runs slowly; its own video settings at the render distance "Tiny" made it playable (device-proven, console 2, 2 Sep 2026). Run that version once on the PC first so the files generate, then answer NO to every overwrite prompt when copying |

Ready to Run, with nothing to copy: Cave Story (NXEngine), OpenTTD, OpenTyrian, Celeste Classic, Freedoom (through `doomengines`) and the Diablo shareware (through `devilutionx`). A few ports need a runtime: for example Mindustry needs `zulu17.54.21-ca-jre17.0.13-linux`, Hammerwatch needs `weston_pkg_0.2` and `mono-6.12.0.122-aarch64`, and Crop and Claw 2 needs `weston_pkg_0.2` and `godot_4.6.3`; read `attr.runtime` for the port you want.

First ports to try, all free and comfortable on the RK3326: **Cave Story** (PortMaster → search → install; Ready to Run; make the menu show the new port, as in the last paragraph of this page; launch), **Doom Engines** (install it; optionally copy an owned `DOOM.WAD` into `ports/doomengines/iwads/`; pick the engine with L1/R1 and the WAD in the launcher), and **OpenTTD** (install it; right stick moves the mouse, and if it is too fast edit the mouse-speed line in `ports/openttd/OpenTTD.sh`).

## Controls

Most ports are keyboard and mouse PC games. PortMaster bridges input with **gptokeyb** (gamepad to keyboard), launched by each port's `.sh` with a `.gptk` mapping file in the port folder. Defaults, unless a port overrides them:

| Input | Does |
|---|---|
| D-pad, left stick | arrow keys, WASD |
| A B X Y | `x` `z` `c` `a` |
| L1, R1 | shift, home/end |
| Right stick | mouse movement (mouse-mode ports) |
| Start + Select | kill the port and return to the front-end: the universal escape hatch |
| Back or Guide as a hotkey | plus A/B/X/Y/L/R for eight extra bindings, per port |

A port's real controls are on PortMaster's info screen or in a text file in the port folder (`README.md`, `<portname>.md` or the `.gptk` file). ArkOS reserves **FN** for system combos, and these mostly do not apply inside a port ([R36H buttons](r36h-buttons.md)). Quitting a port is **Start + Select** through gptokeyb, not FN + Start. If a port swallows Start + Select too, the only way out is the power button. Ports that expect a second analog stick are awkward on this device.

## When PortMaster or a port does not work

**PortMaster itself: the diagnostic ladder.** Run these in order; each tells you which of three failures you have.

| # | Check | Reading |
|---|---|---|
| 0 | Does `tools/PortMaster/control.txt` exist? | The first check, and the one that explains a total blackout in which every port fails, stock ones included. Missing means the folder is capturing everything and giving it nothing |
| 1 | Where did a `log.txt` appear? `tools/PortMaster/log.txt` is the live one | The one that gets written is the install that actually ran. A log under a folder with no `pugwash` beside it means the resolution captured a shell, not an install |
| 2 | Does `tools/PortMaster/log.txt` exist at all? | The menu program runs as `./pugwash 2>&1 \| tee -a ./log.txt`, so the file appears the moment the menu starts, even if it dies instantly. Present means the menu ran; absent means the script exited before the menu |
| 3 | Did `ports/autoinstall/` get created? | Only the 2026-era launcher makes that folder; its presence proves the current launcher ran |
| 4 | How many zips are left in `tools/PortMaster/autoinstall/`? | This, not the on-screen message, is whether the installs worked. Each is deleted on success |
| 5 | `tools/PortMaster/version` against the latest tag at `PortsMaster/PortMaster-GUI` | A stale PortMaster fails silently against zips from the current index |

Do not read "No internet connection present so exiting" as an install failure: it fires on the gateway check at the end of the autoinstall pass. Skipping to a fix without the ladder cost two boot cycles (device-proven failure, console 2, 2 Sep 2026; the trail).

**A port.** *Black screen, then straight back to the menu* is almost always missing or misplaced game files: check the files are in `ports/<portname>/<subfolder>/` exactly as specified (not one level too deep), the folder-name case (the card's filesystem is case-insensitive from Windows but the port script is not), and the `.sh` at the root of `ports/` with the data folder beside it. *Read the log:* every port writes `ports/<portname>/log.txt` on each launch, and its last lines name the missing file or library. *Missing libraries:* each port carries its own `libs/`; absence means the manual unzip went wrong, so reinstall through `autoinstall/`. *Performance on the RK3326:* turn off shader, CRT and bloom options, drop resolution scaling to 1x, prefer the older engine build where offered (GZDoom 4.11.3 over 4.14.2), and expect FNA and Mono games to stutter for the first minute while they build the shader and texture cache. *A new port not appearing:* EmulationStation rereads `ports/gamelist.xml` only at startup, so `Start` → `Quit` → `Restart EmulationStation`, or `Options` → rescan and update game lists. On a console that starts Rowstack, these EmulationStation menus run only after the rescue menu's option 1 ([R36H hardware and software](r36h-hardware-and-software.md), section "The rescue menu"), and how a new port shows in Rowstack is not recorded: the agent asks the owner to restart Rowstack from its Start menu's row **Restart Row Stack** ([reaching an R36H](reaching-an-r36h.md), section 7, "Traps") and to say whether the port shows, and records his answer as keeping the device records says.
