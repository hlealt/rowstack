# Emulators on the R36H

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page says, system by system, which emulators and cores an R36H offers, which one starts a game, which BIOS files a system needs and where they go; where the choice of emulator and core is stored and how it is read and changed; the standalone emulators; what already failed; the order of checks when an emulated game does not start; and what a system with no games yet needs before it shows in Rowstack and starts. Use it when the owner asks which emulator or core runs a system or a game, asks to change it, says a game does not start, or wants a system the console does not show yet. The inputs are the system's folder name (the folder under `/roms`, for example `n64`), the game's file name when the question is about one game, and a shell on the running console over SSH ([reaching an R36H](reaching-an-r36h.md)). When the system or the game is not named, ask the owner which one he means. When the console cannot be reached, answer from the table below and say that the console's own files were not read; name the step the owner must do (turn on remote access, as [reaching an R36H](reaching-an-r36h.md) says).

The proof words are defined in device expert, section "Proof words"; a fact on this page that carries none is unproven. What one console holds now (its cards, its games, what is installed, the last test) is in the R36H state page and the memory index, not here. Speed and tuning are in [R36H performance](r36h-performance.md), button combinations and hotkeys in [R36H buttons](r36h-buttons.md), ports in [R36H ports](r36h-ports.md), and putting games on a card in [filling a card](filling-a-card.md).

Who does what on this page:

- **The agent** reads the console over SSH without asking: files, folders, logs and running programs.
- **The agent** changes a file on the console (a gamelist, `es_settings.cfg`) only after it has said which file, which line and which value it will change, and the owner has said yes. This is the skill's rule and an exact step.
- **the owner** does what needs hands: a menu on the console's screen, starting a game from Rowstack and saying what the screen shows, holding a button at power-on, moving a card.

## Where the choice is stored

Three places decide which emulator and core start a game. They are read in this order, and the first one that holds a value wins:

| Order | Place | What it holds | Read it over SSH |
|---|---|---|---|
| 1, per game | The tags `<emulator>` and `<core>` inside the game's `<game>` entry, in the system's `gamelist.xml` (`/roms/<folder>/gamelist.xml`) | A pin for that one game | Command 1 below prints each pin with the `<path>` line of its game above it. No output: no game of that system is pinned |
| 2, per system | The keys `<system>.emulator` and `<system>.core` in `/home/ark/.emulationstation/es_settings.cfg`, as lines of the form `<string name="psx.emulator" value="retroarch" />` and `<string name="psx.core" value="duckstation" />` | The choice for the whole system | Command 2 below. No line for the system: it has no per-system choice |
| 3, the system's default | The first `<core>` of the first `<emulator>` in the system's block of `/etc/emulationstation/es_systems.cfg` | What starts when nothing above is set | The command of the next section |

Command 1:

```
grep -n -E '<path>|<emulator>|<core>' /roms/<folder>/gamelist.xml | grep -B1 -E '<emulator>|<core>'
```

Command 2:

```
grep -F -e .emulator -e .core /home/ark/.emulationstation/es_settings.cfg
```

- Rowstack starts the games itself; it is not a front-end that hands games to EmulationStation. Its launcher applies this order, and it ignores a per-system value that names an emulator absent from the system's block of `es_systems.cfg`, so a wrong value falls back to place 3 and the game still starts. That this is EmulationStation's own last step too is unproven. Record: the launcher entry of 14 Sep 2026. The order is PC-proven (Rowstack's code and its self-tests, 14 Sep 2026); no record shows a pinned game started from Rowstack on a console. That the EmulationStation program knows the keys `.emulator` and `.core` is device-proven (console 2, 14 Sep 2026, `strings` of the program).
- Rowstack builds a game's start command from the system's `<command>` in `es_systems.cfg`, with `%EMULATOR%` and `%CORE%` taken from the three places, and reads that file at every launch. It leaves out the `perfmax` and `perfnorm` steps of the command and sets the processor speed itself ([R36H performance](r36h-performance.md)). PC-proven (Rowstack's code, records of 14 and 15 Sep 2026).
- The key uses the system's `<name>` in `es_systems.cfg`; the gamelist sits in the folder of its `<path>`. Three names differ from their folders: `ppsspp` (folder `psp`), `msdos` (folder `dos`), `jaguar` (folder `atarijaguar`), and the name `snes` is declared twice, for the folders `sufami` and `snes` (PC-proven: console 2's saved file). That the key of these systems uses the `<name>` (`ppsspp.core`, not `psp.core`), and which of the two `snes` blocks a `snes.emulator` key reaches, is unproven.
- A system folder that exists on both cards shows only card 1's `gamelist.xml` through `/roms` ([R36H hardware and software](r36h-hardware-and-software.md) says why). Reading through `/roms` shows what Rowstack sees. To know which card holds the gamelist you would change: `ls -l /mnt/sd1_internal/<folder>/gamelist.xml /mnt/sd2_external/<folder>/gamelist.xml`. On a console with one card, `/roms` is that card ([reaching an R36H](reaching-an-r36h.md), section 4, "Read the console's view first", says how to tell).

Run each command over SSH as [reaching an R36H](reaching-an-r36h.md) says: in an interactive `ssh ark@<address>` session. `console.py run "<command>"` takes one simple command per argument (the same page, section 3): command 2 above fits it; a command of this page that holds a `|`, as command 1 does, is run in the interactive session. A file name that holds an apostrophe needs other quoting. The read commands of this page were tested on the saved copies of console 2's files (PC-proven); none has yet been run on a console in this form.

### What a console offers for a system

The console's own `es_systems.cfg` is the source: the table below is console 2's, and another console, or the same console after an ArkOS update, can differ. Print one system's block by its name:

`sed -n '/<name>n64<\/name>/,/<\/system>/p' /etc/emulationstation/es_systems.cfg`

Find the name from the folder first when you know only the folder: `grep -B2 -E '<path>/roms/<folder>/?</path>' /etc/emulationstation/es_systems.cfg` prints the `<name>` line two lines above the path.

Read the block this way (what each point says the block holds is read in console 2's saved file, PC-proven; which entry starts a game is in the section above):

- Each `<emulator name="...">` is one emulator the console offers; the `<core>` lines under it are its cores, in order. The first `<core>` of the first `<emulator>` is the default (place 3). An emulator with no `<core>` line is chosen alone (the N64 `standalone-*` entries, PSP's `standalone`).
- A system with no `<emulators>` block has one command that names its emulator and core directly (for example `nds`, `mame2003`, `jaguar` in the folder `atarijaguar`): it offers no choice.
- `<extension>` lists the file endings the system accepts; a file with another ending does not show. Systems that look alike differ: `atarilynx` lists `.zip`, while `jaguar` (folder `atarijaguar`) lists no `.zip` (PC-proven: console 2's saved file).
- In `<command>`, `%EMULATOR%` and `%CORE%` are filled from the three places. RetroArch cores are loaded from `/home/ark/.config/<emulator>/cores/<core>_libretro.so` (PC-proven: the `<command>` lines of console 2's saved `es_systems.cfg`, saved 28 Sep 2026). Several systems start through a script in `/usr/local/bin/` (`n64.sh`, `dreamcast.sh`, `naomi.sh`, `saturn.sh`, `ppsspp.sh`, `scummvm.sh`, `drastic.sh`); what a standalone choice runs is in that script. None of these scripts has been read: read one with `cat /usr/local/bin/<script>` when the question needs it.
- Whether a core file is installed: `ls /home/ark/.config/retroarch/cores/ /home/ark/.config/retroarch32/cores/`. The configuration pull of [R36H backup and restore](r36h-backup-and-restore.md) also lists the RetroArch core files in its `versions.txt`.

Read the file with `sed`, `grep` or a regular expression, never with an XML parser: [R36H hardware and software](r36h-hardware-and-software.md) says why the file is not valid XML.

## System by system

One row per system that had games on console 2 or on the cards prepared for the gift consoles. For a system that is not here, read its block on the console as the section above says.

- **Offered** is the system's block in console 2's saved `es_systems.cfg`, saved on 28 Sep 2026, at revision `eec623dfa6`, read with `git show eec623dfa6:areas/gaming/vintage/r36h/bulk/config/etc/emulationstation/es_systems.cfg` (a later configuration pull of another console writes over the working copy at that path: [R36H backup and restore](r36h-backup-and-restore.md)), emulator then its cores, in file order. PC-proven as a file read, of console 2. `mednafen (4 modes)` stands for the emulator `mednafen` with the four cores `norecord-aspect`, `norecord-full`, `record-aspect`, `record-full`. "One command" means no choice list.
- **ArkOS default** and **BIOS** come from the ArkOS wiki page ArkOS Emulators and Ports information, which describes every ArkOS device and has no R36H section: unproven. "Not researched" means that page was not read for the system. The wiki says every BIOS file goes in the `bios` folder of the games card, `/roms/bios`, unless the entry says otherwise. console 2's saved RetroArch settings (`retroarch.cfg`, saved 10 Sep 2026) set `system_directory = "/roms/bios"` (PC-proven as a file read). Where `retroarch32` looks is not recorded.
- **Seen on a console** is what the records show started, or failed to start, there; **Proof** gives its proof word.
- How the BIOS files reach the card: [setting up an R36H](setting-up-an-r36h.md), the copy of the `bios` folder. Which BIOS files a card holds now: `ls -la /roms/bios`.

| Folder (system name) | Offered | Seen on a console | ArkOS default | BIOS and where it goes | Proof |
|---|---|---|---|---|---|
| `nes` | retroarch: nestopia, fceumm, quicknes; mednafen (4 modes) | None recorded | lr-nestopia | None | Unproven: no run recorded |
| `famicom` | retroarch: nestopia, fceumm | None recorded | Not researched | Not recorded | Unproven |
| `fds` (`famicom disk system`) | retroarch: nestopia, fceumm, quicknes; mednafen (4 modes) | None recorded | Not researched | Not recorded | Unproven |
| `snes` | retroarch: snes9x, snes9x2005, snes9x2010, chimerasnes, mednafen_supafaust; retroarch32: snes9x2002, snes9x2005; mednafen (4 modes) | 7th Saga on `snes9x`, started from Rowstack (15 Sep 2026); ActRaiser played by the owner, core not recorded (29 Sep 2026) | lr-snes9x | None | Device-proven (console 2, 15 Sep 2026 and 29 Sep 2026) |
| `sfc` | As `snes` | None recorded | lr-snes9x | None | Unproven |
| `gb` | retroarch: gambatte, mgba_rumble, sameboy, DoubleCherryGB, tgbdual, vbam, bsnes; mednafen (4 modes) | None recorded | lr-gambatte | `gb_bios.bin`, optional | Unproven |
| `gbc` | As `gb` | None recorded | lr-gambatte | `gbc_bios.bin`, optional | Unproven |
| `gba` | retroarch: mgba_rumble, mgba, vbam, vba_next, gpsp; retroarch32: gpsp; mednafen (4 modes) | None recorded | lr-mgba | `gba_bios.bin`, required for `gpsp` only; `gb_bios.bin`, `gbc_bios.bin`, `sgb_bios.bin` optional | Unproven |
| `virtualboy` | retroarch: mednafen_vb; mednafen (4 modes) | None recorded | Not researched | Not recorded | Unproven |
| `gameandwatch` | One command: retroarch, `gw` | None recorded | Not researched | Not recorded | Unproven |
| `pokemonmini` | One command: retroarch, `pokemini` | None recorded | Not researched | Not recorded | Unproven |
| `sg-1000` | One command: retroarch, `genesis_plus_gx` | None recorded | Not researched | Not recorded | Unproven |
| `mastersystem` | retroarch: genesis_plus_gx, genesis_plus_gx_EX, genesis_plus_gx_wide, picodrive, gearsystem, smsplus; retroarch32: picodrive; mednafen (4 modes) | None recorded | lr-genesis_plus_gx | `bios_E.sms`, `bios_U.sms`, `bios_J.sms`, optional | Unproven |
| `megadrive` | retroarch: genesis_plus_gx, genesis_plus_gx_EX, genesis_plus_gx_wide, picodrive; retroarch32: genesis_plus_gx_wide, picodrive; mednafen (4 modes) | No game seen running. console 2's stock card carried per-game pins from the vendor, `retroarch32` with `picodrive`, some naming the emulator with no core (read on the PC, 2 Sep 2026) | lr-genesis_plus_gx | `bios_MD.bin`, optional | Run: unproven. Pins: PC-proven (console 2's card, 2 Sep 2026) |
| `gamegear` | retroarch: genesis_plus_gx, genesis_plus_gx_EX, gearsystem, smsplus, picodrive; mednafen (4 modes) | None recorded | Not researched | Not recorded | Unproven |
| `sega32x` | retroarch: picodrive; retroarch32: picodrive | None recorded | Not researched | Not recorded | Unproven |
| `segacd` | retroarch: genesis_plus_gx, genesis_plus_gx_EX, genesis_plus_gx_wide, picodrive; retroarch32: picodrive | None recorded | lr-genesis_plus_gx | `bios_CD_U.bin`, `bios_CD_E.bin`, `bios_CD_J.bin` | Unproven |
| `atari2600` | retroarch: stella2014, stella | None recorded | Not researched | Not recorded | Unproven |
| `atari5200` | retroarch: a5200, atari800 | None recorded | Not researched | Not recorded | Unproven |
| `atari7800` | One command: retroarch, `prosystem` | None recorded | Not researched | Not recorded | Unproven |
| `atarilynx` | retroarch32: handy; retroarch: handy, mednafen_lynx; mednafen (4 modes) | None recorded | Not researched | Not recorded | Unproven |
| `coleco` | retroarch32: coolcv; retroarch: bluemsx, gearcoleco | None recorded | Not researched | Not recorded | Unproven |
| `intellivision` | One command: retroarch32, `freeintv` | None recorded | Not researched | Not recorded | Unproven |
| `vectrex` | One command: retroarch, `vecx` | None recorded | Not researched | Not recorded | Unproven |
| `pcengine` | retroarch: mednafen_pce_fast, mednafen_supergrafx, mednafen_pce; mednafen (4 modes) | PC Engine booted in the first console test, core not recorded (2 Sep 2026) | lr-mednafen-pce-fast | None for cards (HuCard) | Device-proven (console 2, 2 Sep 2026) |
| `pcenginecd` | As `pcengine` | No game recorded as started. Discs in zstd-compressed `.chd` were never launched | Not researched | `syscard3.pce` | Unproven |
| `supergrafx` | retroarch: mednafen_supergrafx, mednafen_pce; mednafen (4 modes) | Reported working by the owner, core not recorded (3 Sep 2026) | Not researched | `syscard3.pce` for CD games | Device-proven (console 2, 3 Sep 2026) |
| `psx` | retroarch32: pcsx_rearmed_rumble, pcsx_rearmed; retroarch: duckstation, swanstation; standalone-duckstation | PlayStation booted in the first console test (2 Sep 2026); Tekken 3 ran under RetroArch (9 to 10 Sep 2026). Cores not recorded. console 2's saved `es_settings.cfg` (28 Sep 2026) held `psx.emulator` `retroarch` and `psx.core` `duckstation` | lr-pcsx-rearmed | `psxonpsp660.bin` (reported best), `scph101.bin`, `scph7001.bin`, `scph5501.bin`, `scph1001.bin` | Runs: device-proven (console 2, 2 Sep 2026 and 9 to 10 Sep 2026). The saved keys: PC-proven as a file read |
| `n64` | retroarch32: parallel_n64; retroarch: parallel_n64, mupen64plus_next, mupen64plus; standalone-Rice; standalone-Glide64mk2; standalone-GlideN64 (through `n64.sh`) | Not settled, two records: the emulator audit of 2 Sep 2026 says N64 runs the standalone mupen64plus, and counts four `standalone-*` pins in 210 games of console 2's card. Two entries of 15 Sep 2026 show Mario Kart 64 running under `retroarch32` with `parallel_n64` (started from EmulationStation) and AeroGauge under `parallel_n64` (started from Rowstack); `retroarch32` with `parallel_n64` is also the first entry of the block | Standalone mupen64plus | None | The two games of 15 Sep 2026: device-proven (console 2). Which emulator N64 games start on: unproven, until a read on a console (section "When a game does not start", check 5) settles it |
| `nds` | One command: `drastic.sh` (DraStic, standalone) | None recorded | DraStic, standalone | `nds_bios_arm7.bin`, `nds_bios_arm9.bin`, `nds_firmware.bin`, optional | Unproven |
| `psp` (`ppsspp`) | standalone; retroarch (no core listed); standalone-2021 (through `ppsspp.sh`) | Space Invaders Extreme and SOCOM Fireteam Bravo, both `.chd`, launched and played; three games that went black after their title screen run since the fix of section PPSSPP (3 Sep 2026). A record of 8 Sep 2026 says PSP has never been run on the console | PPSSPP standalone (other choices: ppsspp-go standalone, lr-ppsspp) | None; `lr-ppsspp` needs its assets archive in `/roms/bios/PPSSPP` | The games of 3 Sep 2026: device-proven (console 2). The two records disagree |
| `dreamcast` | retroarch32: flycast32_rumble, flycast_xtreme, reicast_xtreme; retroarch: flycast_rumble, flycast; retrorun32: flycast32_rumble, flycast_xtreme, reicast_xtreme; retrorun: flycast_rumble, flycast; standalone (through `dreamcast.sh`) | Dreamcast booted in the first console test, core not recorded (2 Sep 2026); the owner played it later (date not recorded) | lr-flycast | `dc_boot.bin`, `dc_flash.bin`, in a folder `dc` inside `bios`: `/roms/bios/dc/` | Device-proven (console 2, 2 Sep 2026) |
| `naomi` | retroarch: flycast; retrorun: flycast; retroarch32: flycast32_rumble, flycast_xtreme, reicast_xtreme; retrorun32: flycast32_rumble, flycast_xtreme, reicast_xtreme; standalone (through `naomi.sh`) | `jambo` loaded under retroarch with `flycast`, started from the shell; the owner confirmed the Naomi games work (7 Oct 2026). Naomi 2 games do not start (section "What failed") | lr-flycast | `naomi.zip`, in `/roms/bios/dc/`; under RetroArch the BIOS region must be set to Japan or the games do not load | Device-proven (console 2, 7 Oct 2026) |
| `neogeo` | retroarch: fbneo, km_fbneo_xtreme_amped, fbalpha2012, mame2003_plus, geolith | Neo Geo booted in the first console test, core not recorded (2 Sep 2026). console 2's stock card carried vendor pins, mostly `fbalpha2012`, also `km_fbneo_xtreme_amped` and `mame2003_plus` (read on the PC, 2 Sep 2026). Never move it to `geolith` (section "Changing the choice") | lr-fbneo | `neogeo.zip` (`aes.zip` for `geolith`); the wiki advises a copy in both `/roms/bios` and `/roms/neogeo`. `neogeo.zip` and `pgm.zip` are BIOS archives, not games | Run: device-proven (console 2, 2 Sep 2026). Pins: PC-proven |
| `neogeocd` | retroarch: neocd, fbneo, km_fbneo_xtreme_amped | None recorded | Not researched | Not recorded | Unproven |
| `cps1` | retroarch: fbneo, km_fbneo_xtreme_amped, fbalpha2012, mame2003_plus; retroarch32: fbalpha2016, fbalpha2018 | No game seen running. console 2's stock card carried vendor pins `retroarch32` with `fbalpha2018` (read on the PC, 2 Sep 2026) | The wiki has no CPS entry; its Arcade entry names lr-fbneo | Audio samples in `/roms/bios/fbneo/samples` (Arcade entry) | Run: unproven. Pins: PC-proven |
| `cps2` | As `cps1` | None recorded | As `cps1` | As `cps1` | Unproven |
| `cps3` | As `cps1` | None recorded | As `cps1` | As `cps1` | Unproven |
| `arcade` | retroarch: fbneo, km_fbneo_xtreme_amped, fbalpha2012, mame2003_plus, mame; retroarch32: fbalpha2016, fbalpha2018 | None recorded | lr-fbneo | `pgm.zip` for PGM games only; samples in `/roms/bios/fbneo/samples`; the `mame` core needs a MAME 0.266 set | Unproven |
| `mame2003` | One command: retroarch, `mame2003_plus` | No game seen running. console 2's stock card carried one vendor pin, value not recorded | lr-mame2003-plus | Samples in `/roms/bios/mame2003-plus/samples` | Unproven |
| `dos` (`msdos`) | retroarch: dosbox_pure, dosbox | MegaRace 1 does not load and MegaRace 2's controls were wrong (section "What failed"). `.zip` was removed from the system's `<extension>` over SSH so that DOSBox Pure's `.pure.zip` saves stop showing as games, and the change survived a reboot (9 Sep 2026) | lr-dosbox_pure | None | Device-proven failure (console 2, reported by 4 Sep 2026). The extension change: device-proven (console 2, 9 Sep 2026). How DOS games are packaged and set per game: packaging DOS games |
| `scummvm` | standalone; retroarch: scummvm (through `scummvm.sh`) | None recorded | ScummVM standalone | None | Unproven |
| `msx` | retroarch: bluemsx, fmsx; openmsx | None recorded | Not researched | Not recorded | Unproven |
| `msx2` | As `msx` | None recorded | Not researched | Not recorded | Unproven |
| `ngp` | retroarch: mednafen_ngp, race; mednafen (4 modes) | None recorded | Not researched | Not recorded | Unproven |
| `ngpc` | As `ngp` | None recorded | Not researched | Not recorded | Unproven |
| `wonderswan` | retroarch: mednafen_wswan; mednafen (4 modes) | None recorded | Not researched | Not recorded | Unproven |
| `wonderswancolor` | As `wonderswan` | None recorded | Not researched | Not recorded | Unproven |
| `saturn` | retroarch32: yabasanshiro, yabause; retrorun32: yabasanshiro; retroarch: yabause, yabasanshiro; retrorun: yabasanshiro; standalone-bios; standalone-nobios (through `saturn.sh`) | Fails to start or crashes (section "What failed") | lr-yabasanshiro | `saturn_bios.bin`, optional | Device-proven failure (console 2, 8 Sep 2026) |
| `atarijaguar` (`jaguar`) | One command: retroarch, `virtualjaguar` | Fails to start or crashes; its games in `.zip` did not show, because the system lists no `.zip` (section "What failed") | lr-virtualjaguar | None | Device-proven failure (console 2, 8 Sep 2026) |
| `apple2` | linapple; retroarch: applewin, mess; applewin: scanlines, no-scanlines | Two test games in `.a2r` did not launch (section "What failed") | Not researched | Not recorded | Device-proven failure (console 2, 9 to 10 Sep 2026) |

Ports are not in this table: [R36H ports](r36h-ports.md).

## Changing the choice

The owner ruled on 2 Sep 2026, after an audit of the emulator of every system, that the emulator question is closed: swapping emulators buys no speed on this console, and the vendor's per-game pins stay (the emulator audit). So:

- Do not change an emulator or a core to make a system faster; speed is [R36H performance](r36h-performance.md).
- Change a pin only when a named game misbehaves, and do not strip the vendor's pins (`picodrive` and `fbalpha2012` are the lighter emulators on this chip, which makes the pins look like deliberate speed choices).
- Never move Neo Geo off `fbneo` or `fbalpha` to `geolith`: it targets the RK3566 chip, not the R36H's RK3326.
- Change the choice with the gamelist tags or the per-system keys, never by reordering `es_systems.cfg`. The rule for editing that file is in [R36H hardware and software](r36h-hardware-and-software.md).
- Pick a value the console offers: an emulator named in the system's block and, for an emulator that lists cores, one of its cores, written exactly as the block writes it. A core must also be installed (section "What a console offers for a system").

### By file, over SSH: the agent

Do these steps in this order; steps 1, 2, 3 and 7 are exact, the way of editing in step 5 is a technique you may adapt.

1. **Read** the three places for the system and the game, and the system's block (section "Where the choice is stored"). For a per-game change, find which card holds the live gamelist.
2. **Say the change and wait for the owner's yes**: the file, the game or the system, the old value and the new one.
3. **Per system only: stop the front-end** with `sudo systemctl stop emulationstation` (on a console that starts Rowstack this stops Rowstack, and the screen goes black). Rowstack writes the edits staged in its menus (its settings, the Emulators card's picks among them, favourites, play counts and collections) into `es_settings.cfg`, the rows of the games concerned in their gamelists, and the collection files in `/home/ark/.emulationstation/collections/`; it writes them when a game ends, from its three power rows, and at its next start before its menu opens. Once the service has stopped, read whether `/roms/tools/RowStack/data/collections-pending.json` exists. When it exists, edits are still staged, and a staged pick for the same system would replace the line you edit. Then start the service again with `sudo systemctl start emulationstation`: its start script writes the staged edits before the menu opens, and the write removes the file. Wait until `ls /roms/tools/RowStack/data/collections-pending.json` finds no file, stop the service again, and read the system's lines of `es_settings.cfg` again (step 1). When the file is still there after the start, do not edit: tell the owner that edits are staged and wait for him. (Rowstack's code, `RowStack.sh` and `es_collections.py`: unproven on a console.)
4. **Keep a copy on the PC**, as [reaching an R36H](reaching-an-r36h.md), section 5, "The copy before a write", says: `python -X utf8 areas/gaming/vintage/r36h/scripts/console.py get <file on the console> <path on the PC>`. For a per-system change, take it after step 3. The result is checked once the owner has started the game with the new choice (step 7).
5. **Edit only the lines that change.**
   - Per game: in the game's `<game>` entry of `/mnt/sd1_internal/<folder>/gamelist.xml` or `/mnt/sd2_external/<folder>/gamelist.xml` (never under `/roms`), add, change or remove the `<emulator>` and `<core>` lines, for example `<emulator>retroarch32</emulator>` and `<core>picodrive</core>`. A standalone choice that lists no core takes `<emulator>` alone (for example `<emulator>standalone-GlideN64</emulator>`). Edit the text; do not rewrite the file with an XML library, because the gamelists keep apostrophes and quotes literal and escape only `& < >`. Then check that the file still parses, with the command of [reaching an R36H](reaching-an-r36h.md), section 5, "What you can do from here".
   - Per system: in `/home/ark/.emulationstation/es_settings.cfg`, change the `value` of the system's `.emulator` and `.core` lines, or add the two lines in the same form when they are absent. EmulationStation writes only the settings that differ from its defaults, so an absent key is normal (device-proven, console 2, 14 Sep 2026). Then `sudo systemctl start emulationstation`. That an ArkOS update keeps `es_settings.cfg` is not recorded.
6. **Read the change back** with the read command of step 1.
7. **Have the owner start the game** from Rowstack and say what the screen shows; while it runs, read which program runs (section "When a game does not start", check 5). Rowstack's launcher reads `es_settings.cfg` when it builds a game's start command, so a per-system change applies from the next start (PC-proven, Rowstack's code, 14 Sep 2026). Rowstack rewrites gamelists while it runs: it writes the staged rows of step 3 when a game ends, from its three power rows and at its next start, each time reading the gamelist from the card and replacing only the rows of the games concerned, and its delete round and its Health fix round rewrite the gamelists they touch (PC-proven: Rowstack's code, `RowStack.sh`, `app.py`, `es_collections.py`, `delete_round.py`, `health_fix.py`; unproven on a console). EmulationStation, when it runs, rewrites the gamelists when it exits ([R36H hardware and software](r36h-hardware-and-software.md)).
8. **Record** the change as keeping the device records says.

### By menu: The owner

- **Rowstack's Emulators card, per system.** Rowstack has an Emulators card with one row for each system that offers a choice and holds games; a pick is staged and written as the keys `<system>.emulator` and `<system>.core` of `es_settings.cfg` when Rowstack next saves its staged edits: when a game ends, from each of its three power rows, and at its next start (what the save writes is in section "By file, over SSH: the agent", step 3; Rowstack's code, unproven on a console). After a pick, read the keys over SSH once a game has ended or the console is back. It is per system only: per-game choice in Rowstack was ruled out by the owner (ruling R3, recorded on 14 Sep 2026). The records place the card among Rowstack's System cards but give no menu path. PC-proven (Rowstack's code and self-tests, 14 to 16 Sep 2026); no record shows a pick made on the console and a game started with it: unproven on a console.
- **EmulationStation's menus.** On a console that starts Rowstack, EmulationStation runs only after the rescue menu's option 1, until the next reboot; how to open the rescue menu is in [R36H hardware and software](r36h-hardware-and-software.md), section "The rescue menu". In EmulationStation, ArkOS documents two paths (RG351MP FAQ, RGB30 FAQ, Retro Game Corps, ArkOS starter guide; unproven on an R36H). For a whole system: Start, Emulator Settings, the system, then the emulator (retroarch, retroarch32 or standalone where offered) and the core. For one game: highlight the game, Select, A, Edit This Game's Metadata, set Emulator and Core, then save. The EmulationStation program holds the screen that writes the per-system keys (`GuiMenu::openSystemEmulatorSettings`, device-proven by `strings`, console 2, 14 Sep 2026); that Edit This Game's Metadata writes the `<emulator>` and `<core>` tags of the gamelist is unproven. The owner reboots afterwards to come back to Rowstack.

## The standalone emulators

A standalone emulator reads none of RetroArch's settings and none of its hotkeys (the emulator audit); its hotkeys are in [R36H buttons](r36h-buttons.md), and the settings that only make it faster are in [R36H performance](r36h-performance.md). The configuration pull of [R36H backup and restore](r36h-backup-and-restore.md) saves the settings files named below.

Rowstack's save of its staged edits (section "By file, over SSH: the agent", step 3) writes none of these files itself; it also runs the stock ArkOS scripts two settings rows stage (**Boot from last game**, which turns Quick Mode on, and **Front light colour**), and what those write is not recorded (Rowstack's code, unproven on a console). No record says the front-end must be stopped to edit one. PPSSPP rewrites `ppsspp.ini` when it exits (section PPSSPP), so edit that file while no PSP game runs. Whether mupen64plus and DraStic rewrite their files when they exit is not recorded.

### mupen64plus (N64)

- **Offered** as `standalone-Rice`, `standalone-Glide64mk2` and `standalone-GlideN64` in the `n64` block, started through `/usr/local/bin/n64.sh` (PC-proven: console 2's saved file). The three names are graphics plugins of mupen64plus.
- **Settings files**: `/home/ark/.config/mupen64plus/mupen64plus.cfg` on the system partition and `/roms/bios/mupen64plus.cfg` on the card. console 2's two saved copies (10 Sep 2026) differ (PC-proven), and which one the emulator reads is unproven. The card also held `/roms/bios/Glide64mk2.ini` and the folder `/roms/bios/GLupeN64/` (console 2's card, read on the PC, 2 Sep 2026: PC-proven). The ArkOS wiki says that, since its update of 27 Sep 2024, a first run leaves a `controls` folder with `Sample.ini` in the `n64` games folder, for a default or per-game control scheme (unproven: ArkOS Emulators and Ports information).
- **What it needs to start**: no BIOS (ArkOS wiki, unproven), a pin or a choice that names one of the three entries, and `n64.sh`, which has not been read.
- **Unproven**: how many N64 games start on it rather than on RetroArch (the `n64` row of the table).

### PPSSPP (PSP)

- **Offered** as `standalone` (the default) and `standalone-2021`, beside `retroarch` with no core listed, in the block named `ppsspp` (folder `psp`), started through `/usr/local/bin/ppsspp.sh` (PC-proven: console 2's saved file).
- **Settings files**, in two places, and which one PPSSPP reads is unproven:
  - On the card, `/roms/psp/ppsspp/PSP/SYSTEM/ppsspp.ini` and `ppsspp.ini.sdl`. They were byte-identical (PC-proven: console 2's card read on the PC, 3 Sep 2026), and the fix below was made in both on 3 Sep 2026.
  - On the system partition, `/home/ark/.config/ppsspp/PSP/SYSTEM/ppsspp.ini`. console 2's copy saved on 28 Sep 2026 holds `SkipBufferEffects = True` (PC-proven as a file read).
  - Whether the two paths are one file through a link is not recorded. Read both before you change either: `ls -la /home/ark/.config/ppsspp; grep -n SkipBufferEffects /home/ark/.config/ppsspp/PSP/SYSTEM/ppsspp.ini* /roms/psp/ppsspp/PSP/SYSTEM/ppsspp.ini*`.
  - A per-game file `<disc serial>_ppsspp.ini` in the same `PSP/SYSTEM/` folder overrides the global file for one game, and PPSSPP's in-game menu creates it. `UCUS98737_ppsspp.ini` sat there on console 2's card (PC-proven: read on the PC, 3 Sep 2026); that a per-game file is used is unproven.
- **What it needs to start**: no BIOS (ArkOS wiki, unproven). `SkipBufferEffects = False`: with `True`, three games drew their title screen, accepted START, then stayed black (Metal Slug Anthology, Metal Slug XX, Soul Calibur Broken Destiny). Set to `False` in both card files on 3 Sep 2026, all three ran when the owner started them (device-proven, console 2, 3 Sep 2026). The owner ruled on 3 Sep 2026 that `SkipBufferEffects = False` stays as the global setting, for every PSP game and not only the three, and is not narrowed to a per-game file: no PSP game gets that speed shortcut, a cost he accepted. ⚠ PPSSPP rewrites `ppsspp.ini` when it exits, so the value can return: when a PSP game goes black after its title screen, read `SkipBufferEffects` in every file above first.
- PPSSPP reads `.chd` and `.cso` discs (device-proven, console 2, 3 Sep 2026): a PSP disc does not need converting.

### DraStic (Nintendo DS)

- **Offered** as the only command of `nds`, `/usr/local/bin/drastic.sh` (PC-proven: console 2's saved file).
- **Settings file**: `/opt/drastic/config/drastic.cfg` (PC-proven: the copy saved from console 2 on 10 Sep 2026). The Tools menu entry "Restore Default Drastic Settings" overwrites it ([R36H backup and restore](r36h-backup-and-restore.md), [R36H tools menu](r36h-tools-menu.md)).
- **What it needs to start**: the BIOS files `nds_bios_arm7.bin`, `nds_bios_arm9.bin`, `nds_firmware.bin` are optional (ArkOS wiki, unproven).
- **Unproven**: no DS game is recorded as started.

### ScummVM

- **Offered** as `standalone`, the default, beside `retroarch` with the core `scummvm`, started through `/usr/local/bin/scummvm.sh` (PC-proven: console 2's saved file). Needs no BIOS (ArkOS wiki, unproven).
- **Unproven**: no ScummVM game is recorded as started on a console; the game Woodruff was put on a card and never launched. How a ScummVM game is packaged: packaging DOS games.

### Other standalone entries

console 2's saved file offers these standalone entries beside RetroArch, and no record shows one in use (unproven): `standalone-duckstation` (`psx`), `standalone` Flycast for `dreamcast` and `naomi` (through `dreamcast.sh` and `naomi.sh`), `standalone-bios` and `standalone-nobios` for `saturn` (through `saturn.sh`), `linapple` and `applewin` for `apple2`, `openmsx` for `msx` and `msx2`, and `mednafen` for many cartridge systems. Their settings files are not recorded.

## What failed

| System | What failed | Proof | What is known |
|---|---|---|---|
| `saturn`, `atarijaguar` | Games fail to start or crash, as the owner reported and ruled on 8 Sep 2026 | Device-proven failure (console 2, 8 Sep 2026), reported by the owner, never reproduced by an agent | It supersedes a first console test of 2 Sep 2026 that recorded Saturn as booting and playing. The mechanism is unknown. Save files found for both prove the cores loaded games, not that the games played. Jaguar has one core, `virtualjaguar`; for Saturn, `yabasanshiro` against `yabause` was judged not to help (audit research, unproven). A new try is a new investigation: record which titles were tried (the record) |
| `atarijaguar` | Games in `.zip` did not show at all | Device-proven failure (console 2, 4 Sep 2026) | The system's `<extension>` lists no `.zip`; a system with no file it recognises is hidden with no error |
| `naomi` (Naomi 2) | `initd` and `vf4evo` do not start. Started from the shell with RetroArch's log, `vf4evo` prints `Unknown game vf4evo`, then `Cannot load ... error 22` | Device-proven failure (console 2, 7 Oct 2026) | `strings` on the three Flycast builds on the console (retroarch `flycast` and `flycast_rumble`, retroarch32 `flycast`, dated 2024-05) finds no Naomi 2 game, although their `.info` text claims Naomi 2: read the binary or the log, not the `.info`. A Naomi 2 game needs a newer Flycast; whether this chip runs one is unproven. A disc-based Naomi game is a small `.zip` (its key) plus a folder of the same name with the disc: a small `.zip` is not a broken file (the record) |
| `psp` | Three games black after their title screen | Device-proven failure and fix (console 2, 3 Sep 2026) | Cause `SkipBufferEffects = True` (section PPSSPP). Not the files: both `.cso` and `.chd` were on both sides of the failure, and a header check of every `.chd` found none broken. A game that draws its own title screen is reading its disc, so look at the emulator's settings, not at the file: do not download it again or convert it |
| `dreamcast`, `psx`, `pcenginecd` | Discs in zstd-compressed `.chd` | Unproven | Never launched on a console; whether the cores read them is not known |
| `apple2` | Two test games in `.a2r` did not launch | Device-proven failure (console 2, 9 to 10 Sep 2026) | The cause is not recorded |
| `dos` | MegaRace 1 does not load; MegaRace 2's controls were wrong | Device-proven failure (console 2, reported by 4 Sep 2026) | Cause unknown; "the CD is never mounted" was disproved. Both games' `dosbox.conf` were rewritten (`joysticktype=none`, an `[autoexec]` calling `IAFIX.BAT`) and a stored `PADMAP.DBP` deleted on 4 Sep 2026; never tested again on a console (unproven) |
| `dos`, `scummvm` | A set of DOS games replaced in the library, and ScummVM's Woodruff, were never launched | Unproven | Only checked on the PC |

Two failures that look like a game that does not start belong to other pages: new saves that fail silently while RetroArch leaves `RetroArch-recovery-<time>` files is the card union's free-space reserve ([R36H hardware and software](r36h-hardware-and-software.md), save files); a port that exits at once is in [R36H ports](r36h-ports.md).

## When a game does not start

Read the console before naming a cause or proposing a change (the skill's rule). Ask the owner first what the screen shows: the system or the game is missing from Rowstack's list, the screen goes black, the console comes back to the list, or a message appears. Do the checks in this order and stop at the first one that explains the failure. Each check is a read the agent does over SSH unless it says the owner; the checks are techniques, and you may add a read that fits the case.

1. **The system or the game is missing from Rowstack's list.** Go to the section "A system that has no games yet": a folder with no `gamelist.xml`, or a file whose ending the system's `<extension>` does not list, does not show. A game on card 2 can be hidden by an empty `gamelist.xml` of the same system on card 1 ([R36H hardware and software](r36h-hardware-and-software.md) gives the read and the fix).
2. **The file is there and whole.** `ls -la '/roms/<folder>/<file>'` shows whether Linux can read it ([reaching an R36H](reaching-an-r36h.md), section 4, "Read the console's view first", has more reads). A game that reaches its own title screen is reading its file: go to check 6. To compare a file with the library's copy, use the byte-compare step of [filling a card](filling-a-card.md) (it needs the card in the PC's reader: The owner moves it). Some games are more than one file: a disc-based Naomi game is a `.zip` plus a folder of the same name.
3. **Which emulator and core will start it.** Read the three places (section "Where the choice is stored"). Check that the emulator is in the system's block and that the core file is installed: `ls /home/ark/.config/<emulator>/cores/<core>_libretro.so`. Rowstack's launcher ignores a per-system key that names an emulator absent from the block, or a core its emulator does not list: the game then starts on the block's first emulator, or on the first core of the chosen emulator. A per-game pin it uses as written, unchecked. (Rowstack's code, `_resolve_emulator_core` in `library.py`; the ignored per-system emulator is PC-proven by its self-tests, 14 Sep 2026.) What the console does with a pin that names something it does not offer, or with a core file that is not installed, is not recorded: correct the value (section "Changing the choice") and have the owner start the game.
4. **The BIOS.** Compare the system's row of the table with `ls -la /roms/bios` (and `/roms/bios/dc` for `dreamcast` and `naomi`). A missing required file is a cause; an optional one is not.
5. **What the launch leaves behind.**
   - Rowstack's log is `/roms/tools/RowStack/app.log` (device-proven, console 1, 30 Nov 2026: read after a first start), and the run before it is `app.log.1`. Read both before the owner starts Rowstack again: a run's log survives only one more start (record of 14 Sep 2026; `app.log.1` has not yet been read back on a console, unproven). Rowstack writes a `launch:` line before a game and a `launch exit` line after it; these lines were made to reach the log on 15 Sep 2026 and are not recorded as read back on a console (unproven). Read the end of the log with `tail -n 40 /roms/tools/RowStack/app.log`.
   - While the owner has the game running, read which program runs: `ps -eo args | grep '[r]etroarch'`, with the standalone's name in place of `retroarch` for a standalone. This read has not yet been run on a console (unproven); it also settles which emulator an N64 game starts on.
   - The kernel's messages after a crash: `dmesg | tail -40` (unproven what a crash leaves there).
   - RetroArch writes no log file as console 2's saved settings stand (`log_to_file = "false"`; the folder would be `~/.config/retroarch/logs`; PC-proven as a file read). To see RetroArch's messages, start the game from the shell with its verbose switch, while the owner watches the screen and says what it shows: `/usr/local/bin/retroarch -v -L /home/ark/.config/retroarch/cores/<core>_libretro.so '/roms/<folder>/<file>'` (for `retroarch32`, put `retroarch32` in both places). This is how the Naomi 2 failure was read (device-proven, console 2, 7 Oct 2026). The owner quits the game as [R36H buttons](r36h-buttons.md) says.
   - EmulationStation's own log exists only while EmulationStation runs ([reaching an R36H](reaching-an-r36h.md), section 5, "What you can do from here").
6. **The emulator's settings.** For a standalone emulator, read its settings file (section "The standalone emulators"): a PSP game black after its title screen is `SkipBufferEffects` first.
7. **The same game with another core.** Pin the game to another emulator or core the block offers, by the steps of section "Changing the choice" (the agent, after the owner's yes), and have the owner start it again. When it starts there, the first core does not run that game; keep the pin only if the owner wants it, and record which core runs the game.

When the cause is found, record the symptom and its cause as keeping the device records says.

## A system that has no games yet

For a system to show in Rowstack and start, all of these must hold. The agent reads each over SSH; what needs a change follows the section "Changing the choice" (the agent states the change and waits for the owner's yes) or the page named.

1. **A block for the system in the console's `es_systems.cfg`.** Rowstack builds the start command from it, so a system without one cannot start. Find it by its folder (section "What a console offers for a system"). When the console has no block for the system, stop and tell the owner: no record says how to add one.
2. **The folder** under `/roms`, named as the block's `<path>`, wholly on one card (the owner's ruling that each system lives wholly on one card is in [R36H hardware and software](r36h-hardware-and-software.md)).
3. **Game files with an ending the block's `<extension>` lists.** A system with no file it recognises is hidden with no error (device-proven failure, console 2, 4 Sep 2026: Jaguar's `.zip` games).
4. **A `gamelist.xml` in the folder.** Rowstack lists a system only when its folder holds a `gamelist.xml`, while EmulationStation shows the folder without one (device-proven failure, console 2, 7 Oct 2026: six Naomi games copied to card 1 did not show in Rowstack). The library tool's `copy` writes no `gamelist.xml` for a system the library has no menu file for. The Naomi fix: The owner scraped the games with Skraper, the library tool's `merge` made the library's menu file and pictures (`gameboy merge naomi --apply` in the record of 7 Oct 2026; today's verb is `game-library merge <system>`, scraping pictures), and the menu file and pictures then went to card 1 over SSH. How a menu file and pictures reach a card is in [filling a card](filling-a-card.md).
5. **Rowstack's entry for the system.** Rowstack takes a system's name, maker group and picture from `CONSOLES` in its `rows.py`. Naomi had no entry and one was added (7 Oct 2026). Rowstack is changed in its repository ([Rowstack](../../README.md)). Whether a system with no entry there shows at all is not recorded.
6. **The BIOS** the system's row of the table calls required, in `/roms/bios`.
7. **The emulator**: the core file in `/home/ark/.config/<emulator>/cores/`, or the system's script in `/usr/local/bin/`.
8. **Not hidden.** EmulationStation hides the systems named in the key `HiddenSystems` of `es_settings.cfg` (the key is in console 2's saved `es_settings.cfg`, 28 Sep 2026: PC-proven as a file read). Whether Rowstack reads that key is not recorded.

The games reach the card as [filling a card](filling-a-card.md) says. Then the owner opens the system in Rowstack and starts one game, and the agent reads Rowstack's log (section "When a game does not start", check 5). Record the result as keeping the device records says.
