# R36H performance

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page says whether a system runs well on an R36H, what each thing that can make a system or one game faster changes, who applies it and where the applied change is written down, and what the boot and a running game cost. Use it when the owner says a system or a game is slow ("it's slow"), when he asks to make the console or one game faster, and before a game that exists on more than one system is deleted. The inputs are the console (which consoles exist is on the R36H state page), the system or the game, what the owner has already tried, and for every read on the console an SSH connection ([reaching an R36H](reaching-an-r36h.md)). When the console is not named, ask the owner which one. When the system or the game is missing, ask for it. When the console cannot be reached, answer from this page and the console's part of that state page, say that nothing was read on the console, and name the read that is owed.

The proof words (device-proven, PC-proven, unproven) are defined in the skill device expert, section "Proof words"; a fact on this page that carries none is unproven. Each measurement below names the console it was made on and its date. What a console is set to now (its governor values, its RetroArch values, whether Quick Mode is on) is on its part of the state page, not here.

Who does what on this page:

- **The agent** reads the console over SSH without asking. Starting no game and changing no file is a read.
- **The agent** changes something on the console (a setting file, a script) only after it has said what it will change and the owner has said yes (a rule of the skill device expert). A change of a setting file over SSH is written below only where a record shows it was done, or marked unproven where none does.
- **the owner** does what needs the console in his hands: a row of Rowstack's menu, a setting in an emulator's own menu while a game runs, and playing the game to judge whether it is faster.

## Does this system run well

The chip is a Rockchip RK3326 with four Cortex-A53 processor cores, Mali-G31 graphics and 1 GB of memory (unproven: no record names the source of this list; the memory as the console reports it is on [R36H hardware and software](r36h-hardware-and-software.md)). The system a game sits on decides whether it plays well far more than any setting does: no setting and no change of emulator moves a system from Tier 3 to Tier 1. The tiers are per system, never per game: a heavy game of a Tier 1 or Tier 2 system can still stutter. No per-game frame-rate figure is recorded.

| Tier | Systems | What it means | Proof |
|---|---|---|---|
| 1, full speed | nes, famicom, snes, sfc, megadrive, segacd, mastersystem, gamegear, gb, gbc, gba, nds (DraStic), pcengine, pcenginecd, atari2600, atari7800, atarilynx, fds, sg-1000, msx, amstradcpc, scummvm, dos | Runs at full speed, inside what the chip can do | Unproven as a speed: the emulator audit of 2 Sep 2026 placed these systems from earlier notes, not from a measurement |
| 2, plays | psx, dreamcast, neogeo, neogeocd, cps1, cps2, cps3, arcade, mame2003 | Reaches gameplay | psx, dreamcast and neogeo reached gameplay: device-proven (console 2, 2 Sep 2026). Dreamcast runs well: The owner played it and ruled so, device-proven (console 2, 8 Sep 2026); this replaces the earlier caution that heavier Dreamcast games were not guaranteed. neogeocd, cps1, cps2, cps3, arcade and mame2003: unproven, no record shows one of their games running |
| 3, at or past what the chip can do | n64, psp, 3do | Marginal whatever the settings | N64 games run: device-proven (console 2, 15 Sep 2026); their speed is unproven. PSP: its tier comes from the hardware (record of 8 Sep 2026), and its speed is unproven; which PSP games were seen running is on [Emulators on the R36H](r36h-emulators.md). "About half of the PSP library is unplayable": unproven, no record names its source. 3do: unproven |
| 4, does not run | saturn, atarijaguar | Fail to boot or crash | Device-proven failure (console 2, 8 Sep 2026); what failed and what is known of it is on [Emulators on the R36H](r36h-emulators.md), section "What failed" |

- **Saturn and Jaguar.** Never reverse the Tier 4 entry without a new ruling of the owner; a new try is a new investigation, recorded as [Emulators on the R36H](r36h-emulators.md), section "What failed", says.
- **Naomi** games run: device-proven (console 2, 7 Oct 2026). **Naomi 2** games do not start: device-proven failure (console 2, 7 Oct 2026); why, and what it would take, is on [Emulators on the R36H](r36h-emulators.md), section "What failed".
- **GameCube, PS2 and Wii.** ArkOS's documentation lists GameCube for RK3566 devices only and has no entry for PS2 or Wii (unproven; source: the ArkOS wiki page "ArkOS Emulators and Ports information", https://github.com/christianhaitian/arkos/wiki/ArkOS-Emulators-and-Ports-information).

What ArkOS documents about systems on this chip, from the same wiki page (all unproven here):

- It documents no tier and no speed for Saturn, Jaguar, Dreamcast, PSP, N64 or Naomi on the RK3326. The tiers above come from the records, not from ArkOS.
- 3DO is "Best on the RK3566 devices such as the RG353M".
- For Neo Geo, the core lr-geolith is "best on rk3566 devices. Slow on rk3326 devices." (the owner's rule that Neo Geo never moves to it is on [Emulators on the R36H](r36h-emulators.md).)
- For N64, the standalone mupen64plus "will most likely have the best performance but is the least user friendly emulator".
- For PSX, turn off rewind and fast forward while playing, or "Performance may suffer greatly otherwise".

### Before deleting a game that exists on more than one system

When the same game is owned on two systems, the copy on the faster tier is the one that keeps the console playable. Before deleting or archiving any game that also exists on another system, the agent reads the tier of each copy in the table above and writes it into the proposal it puts to the owner, beside the size.

- Never drop a Tier 1 copy to keep a Tier 2 or Tier 3 copy of the same game, unless the owner rules that the slower version is the better game (a CD soundtrack, full-motion video, extra content) and accepts the cost. Never drop the copy on the faster system to keep a slower one without his explicit ruling.
- Dropping a Tier 3 copy where a Tier 1 or Tier 2 copy exists is the safe direction, and the default.
- A Tier 4 system needs no ruling per game: it does not run, so its games leave the card as a whole system and stay in the library mirror as a whole system. Set its missing game-list rows to `DROPPED` too, not only its `HAVE` rows, or the downloader is still told to fetch games for a console that cannot play them.
- Write the tier reasoning into the ruling, not only the size saved.
- ⚠⚠ Applied literally, "drop the slow-system copy" deletes the better version. A dry run of exactly that rule found it would have deleted the better version in about 80 of 129 proposed drops: the same title is not the same game (Game Boy, Game Boy Color and Game Boy Advance games named like N64, PlayStation and Dreamcast games are usually different games, and title matching also pairs real games with pirate or hack cartridges). Get a verdict of same game, port or different game for each proposed drop first, and open the file when in doubt. Between a DOS copy and a ScummVM copy of the same game, keep the ScummVM copy: The owner ruled on 8 Sep 2026 that ScummVM beats DOS.

## What makes it faster

The governor's keys in `es_settings.cfg`, ArkOS's scripts in `/usr/local/bin/` and RetroArch's `retroarch.cfg` live on the console's Linux (ext4) partition, which Windows cannot read, so they cannot be changed from the PC; the agent reads them over SSH, and the owner changes them with the console in hand or the agent changes them over SSH with his yes. The settings files of the standalone emulators are where [Emulators on the R36H](r36h-emulators.md), section "The standalone emulators", says. Run each read with `console.py run` as [reaching an R36H](reaching-an-r36h.md), section 3, "Run commands: `console.py`", shows. The read commands on this page name the files the records name; a command line that no record shows was run on a console is marked so.

Two things are never done: overclocking the processor, and editing the display or boot configuration (the `.dtb` file). An overclock was refused for about 10% more speed against a console that may not display; a wrong `.dtb` edit is a console that does not display ([R36H boot and screen](r36h-boot-and-screen.md)).

### The processor governor

**What it changes.** The governor decides whether the processor, the graphics chip and the memory controller run at full speed or slower to save battery. The setting is a word in `/home/ark/.emulationstation/es_settings.cfg`; what the word does on this chip is decided by ArkOS's script `/usr/local/bin/perfmax`. Read `perfmax` to learn what a value does; the word alone tells nothing about the clocks, and the numbers differ per chip. On the RK3326, `perfmax` with `powersave` sets the processor, the graphics chip and the memory controller to `userspace` and pins `usr_cpu_speed="1008000"`, `usr_gpu_speed="400000000"` and `usr_dmc_speed="528000000"`; with `ondemand` it writes `simple_ondemand`, `ondemand` and `dmc_ondemand`; another value is written as it is to all three (PC-proven: read on the PC in the saved copy of console 2's `perfmax`, `areas/gaming/vintage/r36h/bulk/config/usr/local/bin/perfmax`, pulled 28 Sep 2026). The clocks it gives are in section "The clock".

**What ArkOS documents** (unproven; source: the ArkOS wiki's FAQ for the RG351MP, which has the same RK3326 chip, https://github.com/christianhaitian/arkos/wiki/Frequently-Asked-Questions---RG351MP):

- From the ArkOS release of 22 Dec 2023, the governors are `performance` (locks the highest frequency, most battery use and heat), `ondemand` (varies with the load) and `powersave` (locks a step above the lowest frequency: best battery life, possible lag with overlays and shaders). The default for all systems and games is `performance`.
- It is set in three places of EmulationStation's menu: for all games, Start → Advanced Settings → Default Emulator Governor; for one system, Start → Emulator Settings → the system → governor; for one game, Select on the game → Edit This Game's Metadata → governor, then save. A game's setting beats its system's, and a system's beats the global one.
- On a console that starts Rowstack, these EmulationStation menus run only after the rescue menu's option 1, until the next reboot ([R36H hardware and software](r36h-hardware-and-software.md), section "The rescue menu"); use Rowstack's rows below.

**What Rowstack does with it.** Rowstack starts each game itself and does not run `perfmax`. Its `launch` sets the governor right before the emulator starts and sets `ondemand` right after it exits, writing the same three values `perfmax` writes for the processor, the graphics chip and the memory controller (device-proven, console 2, 15 Sep 2026: the reads in the last point of the list below). It reads the same keys of `es_settings.cfg` that EmulationStation used:

- `GlobalPerformanceGovernor`, shown as the row "Speed in games" of Rowstack's System row: the value for every game whose system has no value of its own.
- `<system>.governor` (for example `n64.governor`), shown in the folder "Speed per console". The folder lists only the systems "whose launch command actually carries a per-system governor override" (the words of the record of 15 Sep 2026); a system with no `<system>.governor` key runs at the global value. "Same as all games" removes the system's key.
- The values offered are `powersave`, `ondemand` and `performance` (Rowstack's `SPEC.md`). A pick is staged, and Rowstack reads a staged pick first, then the system's key, then the global value. Rowstack's order has no step for a governor set per game, so a per-game governor set in EmulationStation has no recorded effect under Rowstack.
- Seen while the owner played, device-proven (console 2, 15 Sep 2026) (the record): an N64 game with `n64.governor` at `performance` ran at `performance`, 1,512,000 kHz, with the graphics chip and the memory controller at `performance`; a SNES game under the global `powersave` ran at `userspace`, pinned at 1,008,000 kHz; back at Rowstack's menu the three read `ondemand`, `simple_ondemand` and `dmc_ondemand`. Before the first game after a boot the processor's governor reads `interactive` (ArkOS's boot value); after the first game it stays `ondemand` until the next boot. This is the end state EmulationStation also left, not a fault.
- Rowstack drops two things `perfmax` also did: its loading picture of about 2 s and its swap of the `.asoundrc` audio file (Rowstack's code, which leaves `perfmax` out of every launch command, `library.py`; records of 15 Sep 2026: unproven on a console).

**the owner's ruling.** On 11 and 12 Sep 2026 the owner ruled, for console 2, to keep the global value at `powersave` for battery life and to switch to `performance` himself, per game or per session, when he wants it; he sets the value himself, and no agent changes it, tunes it or presents it again as an open question without a new ruling (the record). His own words are not recorded. It is not recorded whether the ruling covers another console: before proposing a governor change on another console, ask him whether it holds there.

**Read it** (the agent, no question needed; the command lines were written from the records and no record shows them run):

```text
grep -i governor /home/ark/.emulationstation/es_settings.cfg
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
```

The first gives the global and per-system values; `es_settings.cfg` holds only values changed from their default ([R36H hardware and software](r36h-hardware-and-software.md)), and what Rowstack uses when `GlobalPerformanceGovernor` is absent is not recorded. The second, read while a game runs, gives the governor in use; the graphics and memory governors are under `/sys/class/devfreq/*/governor` (device-proven, console 2, 15 Sep 2026: read there while the owner played).

**Apply it.** the owner picks the value in "Speed in games" or "Speed per console" with the console in hand; the next game started uses it. A change of these keys over SSH under Rowstack is not recorded. Cost: battery life and heat (unproven; source: the ArkOS FAQ above). Revert: put back the value read before the change. Proof of a change: read the governor while the game runs, as above.

### The clock

The figures the records hold, each a reading on console 2:

- `powersave` pins the processor at 1,008,000 kHz while a game runs: device-proven (console 2, 12 Sep 2026, and again 15 Sep 2026).
- At EmulationStation's menu the processor idled at `interactive`, 1,296,000 kHz: device-proven (console 2, 12 Sep 2026). The record of that day called `powersave` "about 22%" of the available speed given away, measured against 1,296,000.
- `performance` reached 1,512,000 kHz, the top speed: device-proven (console 2, 15 Sep 2026). Against that top, 1,008,000 is a third lower (1008/1512 = 0.667, computed).
- The processor already sits at its factory top clock, so Rowstack's two "speed limit" rows (`max_freq`) can only lower it (Rowstack's code, `settings.py`, which gives 1,512,000 kHz as the factory ceiling the hardware reports: unproven on a console). `perfmax` never touches them (PC-proven: the saved copy of console 2's `perfmax` writes no `max_freq`). Overclocking stays refused (above).

To read the clocks the console offers, the records propose `cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_frequencies` and `cpuinfo_max_freq` in the same folder; no record shows them run.

### RetroArch's settings for speed

These act only on games that run under RetroArch; which systems do is on [Emulators on the R36H](r36h-emulators.md). The settings are in `/home/ark/.config/retroarch/retroarch.cfg` (PC-proven: console 2's saved copy, pulled 10 Sep 2026), and in RetroArch's own menu, opened in a game (the buttons are on [R36H buttons](r36h-buttons.md), which also says which menu holds global settings and which holds one game's settings). Where the RetroArch started as `retroarch32` keeps its settings is not recorded.

| Setting | Wanted for speed | Where the owner sets it | What the records show |
|---|---|---|---|
| Rewind | Off: `rewind_enable = "false"` | RetroArch's in-game menu (its hotkey and its proof: [R36H buttons](r36h-buttons.md)) → Settings → **Frame Throttle** → Rewind. There is no top-level "Rewind" entry, and turning on "Show Advanced Settings" does not add one | The menu path: device-proven (console 2, 8 Sep 2026). Rewind costs processor time on every frame whether or not it is used (unproven as a figure: never measured). ArkOS advises turning rewind and fast forward off for PSX (unproven, wiki above) |
| Threaded video | On: `video_threaded = "true"` | RetroArch → Settings → Video → Output → Threaded Video | The owner turned it on: device-proven (console 2, 8 Sep 2026). A small but steady gain (unproven, never measured). It can add a frame of input lag or tearing on some cores (unproven): if a game feels worse afterwards, try it off for that game |
| Shader | None loaded: the path key `video_shader` empty | | `video_shader_enable = "true"` with an empty `video_shader` loads nothing. Check the path key, never the enable flag: device-proven (console 2, 12 Sep 2026) |
| Overlay | None loaded: `input_overlay = ""` | | As the shader: `input_overlay_enable = "true"` with `input_overlay = ""` loads nothing, device-proven (console 2, 12 Sep 2026). ArkOS says `powersave` can lag with overlays and shaders (unproven, wiki above) |

Read the values before proposing any of these, because a console may already have them: `grep -E 'rewind_enable|video_threaded|video_shader|input_overlay' /home/ark/.config/retroarch/retroarch.cfg` (written from the records; no record shows this line run). The owner's menu is the recorded way. Revert: switch the setting back.

**By file, over SSH: the agent** (unproven: no record shows this edit made on a console). After the owner's yes, with no game running: take the copy of [reaching an R36H](reaching-an-r36h.md), section 5, "The copy before a write"; change the key the table names in `/home/ark/.config/retroarch/retroarch.cfg`; read it back with the `grep` above; the owner starts a game; once the game has ended, the agent reads the key again. Whether RetroArch writes the file again when it exits is not recorded: console 2's saved `retroarch.cfg` (pulled 10 Sep 2026) holds `config_save_on_exit = "false"` (PC-proven as a file read), and no record shows what RetroArch does with it on a console. Which file `retroarch32` reads is not recorded either ([Emulators on the R36H](r36h-emulators.md) says where that stands).

### A standalone emulator's settings for speed

A standalone emulator reads none of RetroArch's settings. Which systems run one is on [Emulators on the R36H](r36h-emulators.md), with their settings files; only the settings that change speed are here.

**N64: mupen64plus.** Which emulator N64 games start on is not settled; the two records and the read that settles it are on [Emulators on the R36H](r36h-emulators.md). Before tuning an N64 game, the agent reads which emulator runs it while it plays (the read is on that page). The settings below act only under the standalone mupen64plus.

- `R4300Emulator = 2`, the dynamic recompiler, is the fastest of the three modes and nothing is to be gained there. It is read in both of mupen64plus's settings files (PC-proven: the card's copy, 2 Sep 2026, and the saved copy of console 2's system file); the files, and which one is read, are on [Emulators on the R36H](r36h-emulators.md).
- The graphics plugin: GLideN64 is the accurate one; Rice and gles2n64 are lighter and faster, at a visible cost in quality (missing effects, wrong transparencies). Unproven: from the emulator audit, never measured. A lighter plugin is worth trying only when one N64 game is too slow. The plugins are chosen as separate emulator entries (`standalone-Rice`, `standalone-Glide64mk2`, `standalone-GlideN64`), so the change is made as [Emulators on the R36H](r36h-emulators.md) says. Revert: put the game back on GLideN64.

**PSP: PPSSPP.**

- ⚠ `SkipBufferEffects` is not a speed lever: never turn it on for speed. Its value, the owner's ruling of 3 Sep 2026 and the black screen it causes are on [Emulators on the R36H](r36h-emulators.md), section "The standalone emulators".
- PPSSPP's settings files, which one it reads, and how it rewrites them are on the same page. Read every one of them before a change, and say which file a change went to.
- The other speed settings recorded in `ppsspp.ini`: `FrameSkip`, `AutoFrameSkip`, `FrameSkipType`, `RenderingMode`, `InflightFrames`, `HardwareTransform`, `SoftwareSkinning`, `TextureBackoffCache`, `DisableRangeCulling`, `CPUCore`, `FastMemoryAccess`, `IOTimingMethod`, `ForceLagSync`, `GraphicsBackend` (PC-proven: each is a key of console 2's saved system-partition `ppsspp.ini`, pulled 28 Sep 2026). What each changes on this console is not recorded, and none was changed to test speed. Change one at a time, with the owner's yes, and only when a game is too slow.
- A setting for one game goes in PPSSPP's per-game file, which [Emulators on the R36H](r36h-emulators.md) describes with what is proven of it. How PPSSPP's menu is opened is on [R36H buttons](r36h-buttons.md).

**Nintendo DS: DraStic.** No setting of DraStic for speed is recorded.

### Quick Mode

ArkOS's Quick Mode is turned on by `/usr/local/bin/Enable Quick Mode.sh`. Its resume reads a speed record that `perfmax` writes in `/dev/shm/` (`governor_settings.state` and `userspace_speed_settings.state`, written only when `/usr/local/bin/quickmode.sh` exists: PC-proven, read on the PC in the saved copy of console 2's `perfmax`, `areas/gaming/vintage/r36h/bulk/config/usr/local/bin/perfmax`, pulled 28 Sep 2026). Rowstack does not run `perfmax`, so it does not write that record, and a game resumed by Quick Mode does not know which governor it wants (Rowstack's code, in which no file writes to `/dev/shm/`; record of 15 Sep 2026: unproven on a console). This gap is known and not fixed. Quick Mode made nothing faster in any record.

- Read whether Quick Mode is on (the records propose `ls /dev/shm/*.state` and `ls /usr/local/bin/quickmode.sh`; no record shows them run), and write the answer in the console's part of the state page.
- When the owner wants Quick Mode on a console that starts Rowstack, the gap must first be fixed in Rowstack ([Rowstack](../../README.md)); turning it on is his decision.

### The menu: pictures and the theme

These act on how fast the menu scrolls, not on how fast a game runs.

- **Smaller pictures.** Large box art is decoded into the console's memory each time the menu scrolls past it (unproven: the record of 2 Sep 2026 reasons it from the size of the pictures, and no record establishes it on a console). The library's verb `game-library shrink` caps the pictures' size on the PC before they go to a card; how and when to run it is on scraping pictures. Its effect on Rowstack's menu speed is unproven.
- **A lighter EmulationStation theme and video previews off.** Video previews make EmulationStation's menu play a clip of the highlighted game, the heaviest thing that menu does (unproven: no record establishes it). The setting is START → UI Settings → Theme Set, and the video-preview toggle, in EmulationStation, which a console that starts Rowstack runs only after the rescue menu's option 1 ([R36H hardware and software](r36h-hardware-and-software.md), section "The rescue menu"); it is not recorded whether it changes anything on a console whose menu is Rowstack.

### Another emulator or core

Changing the emulator or the core of a system buys no speed: the systems that struggle (N64, PSP, Saturn, 3DO, Jaguar) are already on the fastest realistic option, and the ones that run well have nothing to gain (the emulator audit and the owner's ruling closing the question, 2 Sep 2026; unproven as a measurement). Which emulator and core run a system, the per-game choices to keep, and how a choice is changed are on [Emulators on the R36H](r36h-emulators.md).

### Measured as nothing to gain

Do not propose these again without new evidence:

- Trimming game lists: not a bottleneck; the largest list read on the card was 1.9 MB (PC-proven, 2 Sep 2026).
- Deleting the empty system folders of a card: harmful. EmulationStation already hides empty systems (device-proven, console 2, 12 Sep 2026: 65 declared systems with empty folders did not show), so the only gain would be a marginal scan at boot.
- Removing EmulationStation to speed games: it uses no processor while a game runs (section "What costs processor during a game").
- Overclocking and editing the `.dtb`: refused (above).

## Tuning one game

Use this order for one game that the owner finds slow. It goes from the cheapest step to the dearest, and each step changes one thing; the agent may skip a step that does not apply to the game's emulator, and may stop as soon as the owner says the game plays well.

1. **Read before proposing.** The agent reads, without asking: the governor values and, while the owner plays the game, the governor in use (section "The processor governor"); which emulator and core run the game ([Emulators on the R36H](r36h-emulators.md)); and an instantaneous per-process processor sample while the game runs (section "What costs processor during a game"), because a background program can cost more than the game. Ask the owner what he has already tried.
2. **A program that spins.** When the sample shows another process taking a large share of a core, deal with it first (the battery warning below is the recorded case).
3. **The governor of the game's system.** When the game runs at `powersave`, say so: The owner may set its system to `performance` in "Speed per console", or the global value in "Speed in games". Respect his ruling on the global value (section "The processor governor").
4. **RetroArch's settings**, for a game under RetroArch: rewind off, threaded video on, no shader and no overlay loaded. The owner sets them in RetroArch's menu, or the agent edits `retroarch.cfg` by file (section "RetroArch's settings for speed"; unproven).
5. **The standalone emulator's settings**, for a game under one: the lighter N64 plugin for that game, or one PPSSPP setting at a time for a PSP game, preferably in a file for that game only.
6. **Stop at the tier.** When nothing above helps, the system is at what the chip can do (section "Does this system run well"). A heavy game that stutters on a Tier 1 or Tier 2 system is an observation about that game: record it.

Where each result is written, as keeping the device records says:

- What is set now on the console (a governor value, a RetroArch or PPSSPP value, Quick Mode on or off): the console's part of the R36H state page, rewritten.
- What was tried on a game and its result, a slow game observed, a setting that made no difference: a memory entry in `areas/gaming/vintage/r36h/memory/` (index: the memory index), with the console and the date.
- What holds for any R36H (how something is done, and its proof with its proof word, the console and the date): written into this page.

## The boot, measured

The boot measured 15.2 s: 2.56 s of kernel and 12.65 s of userspace, with the system's own boot timer, on 14 Sep 2026, when the console still started EmulationStation: device-proven (console 2, 14 Sep 2026) (the record). The critical path, where each step waits for the one before it:

1. the SD card's file system check and mount, about 3.4 s;
2. `NetworkManager`, 2.015 s, which blocks `network.target`, so nothing that needs the network starts before it ends;
3. about 3.5 s more to `multi-user.target`, of which `oga_events`, the gamepad-hotkey program, is 3.02 s.

- ⚠ Never add up the boot timer's blame list: it ranks services that run in parallel, and their sum is a total that never existed.
- ⚠ The front-end is not on this path. `/etc/systemd/system/emulationstation.service` (enabled, `WantedBy=multi-user.target`, `Restart=on-failure`) starts only after the chain above has finished, and it writes no log file (device-proven, console 2, 14 Sep 2026), so the front-end's own start, with its loading of the game lists, is not inside the 15.2 s. "How long until I can play" is later than the boot figure, and a boot figure does not answer a complaint about the menu. On a console that starts Rowstack, the same service starts Rowstack; the boot chain is on [R36H hardware and software](r36h-hardware-and-software.md), and a boot measured up to Rowstack is below.
- The only two costs on the path that look removable are the card check and mount and `NetworkManager` blocking `network.target`. Both are small and neither has a safe lever. The splash-video service was disabled and its video file absent (device-proven, console 2, 14 Sep 2026): do not propose them as a saving.
- ⚠ Hiding systems from EmulationStation's carousel is unproven as a speed lever: nobody has measured what a shorter carousel saves. What would show it: timing EmulationStation from its start to a usable carousel, with and without systems hidden.
- ⚠⚠ Never remove a system from `es_systems.cfg` to speed the menu. The rule for editing that file is in [R36H hardware and software](r36h-hardware-and-software.md).

A boot up to Rowstack, traced on 15 Sep 2026 with `boot_trace.py` (in `workbench/rowstack/device-scripts/`; it logs the console's uptime, `/proc/uptime`, at each change): splash up 4.5 s, `emulationstation.sh` 11.1 s, cards merged 14.4 s, `RowStack.sh` 14.8 s, `app.py` 15.1 s, splash closed by `app.py` 18.1 s: device-proven (console 2, 15 Sep 2026) (the record). It does not measure what the 15.2 s measures: the 15.2 s is the boot timer's time to `multi-user.target` on 14 Sep 2026, while the console still started EmulationStation, and stops before the front-end; this trace, on 15 Sep 2026, after the console was changed to boot Rowstack, follows the boot on through the start-up script and the card merge to the moment Rowstack's `app.py` closes the splash.

Rowstack's own start, device-proven (console 2, 15 Sep 2026), after its data was split per system and genre and its save step moved to the end of a game: starting with nothing played went from about 4.4 s to about 4.0 s, and starting right after a game from 7.3 s to about 4.0 s. Opening a system takes about 90 ms; All games, Health and the reports take 1,942 ms, a slowdown the owner accepted. The contract and the full table are in Rowstack's `SPEC.md` ([Rowstack](../../README.md)).

## What costs processor during a game

Measured over SSH with the owner playing Mario Kart 64 under `retroarch32`, device-proven (console 2, 15 Sep 2026):

| | Share of one core | Memory |
|---|---|---|
| EmulationStation, behind the game | 0.00% over 61 s (sleeping) | 241 MB (158 MB at the carousel; it grows with use) |
| The game (`retroarch32`) | 52 to 61% | 219 to 228 MB |
| `batt_life_verbal_warning.py` before its fix | 100% | 8 MB |

- ⚠⚠ **EmulationStation does not slow games down.** Removing it frees about 240 MB of memory and cannot add a frame; free memory at the worst moment of the game was still 395 MB (device-proven, console 2, 15 Sep 2026; the record).
- ⚠ **Measure processor with an instantaneous `/proc/<pid>/stat` delta, never `ps %CPU`**: that column is an average over the process's life and hides a process that is spinning now. When sampling Rowstack, match `python3 app.py`, not its `sudo` wrapper. The sampler used is `cpu_hogs.py` in `workbench/rowstack/device-scripts/`.
- ⚠⚠ **The spoken low-battery warning can take a full core.** In ArkOS's `/usr/local/bin/batt_life_verbal_warning.py`, the branch for a custom warning level has its `time.sleep(30)` inside `if battery <= threshold`, so while the battery is above the level the script loops with no sleep. The branch runs whenever `/home/ark/.config/.CUSTOM_BATT_LIFE_WARNING` exists (both device-proven, console 2, 15 Sep 2026: the script and the file were read on the console). EmulationStation writes that file when a custom warning level is set (unproven: the record states it and dates the file to the day the owner set the level, without saying how it was seen). Adding the missing `else: time.sleep(30)` cut the whole system's load while gaming from 42.7% to 14.6%: device-proven (console 2, 15 Sep 2026) (the record).
  - Check it (the agent, no question needed): `grep -A1 'time.sleep(30)' /usr/local/bin/batt_life_verbal_warning.py`, after any ArkOS update, because an update may restore the stock file. ⚠ The stock file already ends with an `else: time.sleep(30)` of the same text, so a check must match the whole patched block, not one line (device-proven, console 2, 15 Sep 2026: a first fix refused itself because its check matched that line).
  - Fix it (the agent over SSH, after the owner's yes): run `fix_batt.py` from `workbench/rowstack/device-scripts/`, which copies the file first to `/usr/local/bin/batt_life_verbal_warning.py.bak-spinfix-20260915` when that backup does not exist yet, refuses unless its anchor matches once, and writes as soon as it runs (it has no dry run); how the device scripts are sent and run is on [setting up an R36H](setting-up-an-r36h.md).
  - What starts the script is not known: after a clean boot it was not running (device-proven, console 2, 15 Sep 2026), so do not assume the spoken warning is active. By the owner's ruling of 15 Sep 2026 it stays out of Rowstack.

The Encyclopedia's responsiveness fixes are on R36H Encyclopedia; their measurement run is recorded in `workbench/rowstack/encyclopedia/performance-media-status.md`.

## Not measured

The owner asked on 2 Dec 2026 to review the consoles' speed: "ah, tbm vou querer revisar a performance dos dispositivos, principalmente de loading ao ligar o dispositivo, entrar em menus, etc.." (the Issue). The records do not answer it:

- **Loading at power-on.** No record measures the time from power-on to a usable Rowstack menu on a console whose two cards hold a full library; the figures above were measured on one console with fewer games (console 2, 14 and 15 Sep 2026). Which consoles exist, and what their cards hold, is on the R36H state page.
- **Entering a menu.** No record measures Rowstack's screens on a console with a full library; whether the size of the library drives the delay is unproven.
- **The loading animations**, which the owner sees stutter: they are Rowstack's ([Rowstack](../../README.md)); no record measures them.
- **Other open questions:** how long EmulationStation took from its start to a usable carousel; what hiding systems saves; whether the card check at boot grows with how full the card is; the speed of PSP games; the frame rate of any game; where `retroarch32` keeps its settings; what starts the battery warning script.

To measure one of these, the agent says before the test what it answers and what result would change the plan, and records the result as section "Tuning one game" says.
