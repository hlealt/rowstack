# R36H performance

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page answers two questions about an R36H: does a system run well on this hardware, and what can be changed to make the console faster. The inputs are the system or game that feels slow, and what the owner has already tried. Before anything else, ask whether the speed setting ("Speed in games") was on `performance` for that game: The owner may keep the global setting on `powersave` on purpose, for battery, and switch ad hoc. His rulings about his own settings are on the R36H state page; do not change them without asking.

The proof words are in [device expert](README.md#proof-words). Every lever below is on the device: it lives on the ext4 Linux partition, which Windows cannot read, so none of it can be done from the PC. Do it in the ArkOS menus with the console in hand, or over SSH ([reaching an R36H](reaching-an-r36h.md)). Never overclock the processor, and never edit the display or boot configuration (the `.dtb` file): a wrong edit is a console that will not display ([R36H boot and screen](r36h-boot-and-screen.md)).

## The ceiling: which systems run well

The RK3326 chip (4x Cortex-A53 at 1.3 GHz, Mali-G31, 1 GB RAM) is a fixed ceiling. Which system a game sits on decides whether it plays well, far more than any setting does. This is a ceiling, not a misconfiguration: no emulator swap and no setting moves a Tier 3 system into Tier 1, and changing emulators buys nothing. The systems that struggle (N64, PSP, Dreamcast, Saturn, 3DO, Jaguar) are at the hardware ceiling and already run the fastest realistic option; the systems that run fine have nothing to gain. Do not strip the vendor's per-game emulator pins.

| Tier | Systems | Reads as |
|---|---|---|
| 1, full speed | nes, famicom, snes, sfc, megadrive, segacd, mastersystem, gamegear, gb, gbc, gba, nds (DraStic, fine speed-wise), pcengine, pcenginecd, atari2600, atari7800, atarilynx, fds, sg-1000, msx, amstradcpc, scummvm, dos | Runs at full speed, comfortably inside the ceiling |
| 2, plays, works | psx, dreamcast, neogeo, neogeocd, cps1, cps2, cps3, arcade, mame2003 | Device-proven to reach gameplay in a first console test. Dreamcast runs well: The owner played it on the unit (a ruling that replaced an earlier "at the ceiling, heavier titles not guaranteed" hedge) |
| 3, at or past the ceiling | n64, psp, 3do | Marginal regardless of settings. About half of the PSP library is unplayable, and PSP was never actually run on this unit: its tier comes from the hardware spec |
| 4, does not run | saturn, atarijaguar | Fail to boot or crash on the R36H as recorded (the ruling about the owner's unit and the first console test it superseded are on the R36H system performance page). The mechanism is unknown: trying either again is a new investigation, never a silent reversal. Save files found for them prove the cores loaded the games, not that the games were playable |

- The tiers are per system, never per game: an individual heavy title can still stutter, and that is a per-game observation to record when it happens. No per-title frame-rate data exists except for a few N64 titles.
- Naomi 2 does not run: none of the three Flycast builds on the console knows any Naomi 2 game (`Unknown game vf4evo`), whatever their description says. Naomi games do run. GameCube, PS2, Wii and anything above them are impossible on this chip: no core exists.
- Evidence: the emulator audit (the trail) and the Saturn and Jaguar record.

### Before deleting a game that exists on more than one system

**Check this table before deleting or archiving any game that also exists on another system.** When the same game is owned on two systems, the copy on the faster tier is the one that keeps the console playable.

- Never drop a Tier 1 copy to keep a Tier 2 or Tier 3 copy of the same game, unless the owner rules that the slower version is the meaningfully better game (a CD soundtrack, full-motion video, extra content) and accepts the cost. Never drop the copy on the faster system to keep a slower one without an explicit owner ruling.
- Dropping a Tier 3 copy where a Tier 1 or Tier 2 copy exists is the safe direction, and the default.
- A Tier 4 system needs no per-game ruling: it does not run, so it leaves the card wholesale and stays in the library mirror wholesale. Its missing game-list rows must be set `DROPPED` too, not only its `HAVE` rows, or the downloader is still told to fetch games for a console that cannot play them.
- Record the tier reasoning in the ruling, not just the size saved.
- ⚠⚠ Applied literally, "drop the slow-system copy" is dangerous. A dry run of exactly that rule found it would have deleted the better version in roughly 80 of 129 proposed drops: "same title" is not "same game" (GBC, GB and GBA copies of N64, PS1 and Dreamcast titles are usually unrelated games, and title matching also pairs real games with pirate or hack carts). Get a same, port or different verdict per proposed drop first, and open the file when in doubt. The one exception is a DOS copy against a ScummVM copy of the same game, where engine choice is the owner's call, not size.

## The levers that work, in order

1. **Processor governor to `performance`.** The largest single lever, and free. The governor decides whether the processor runs at full speed or throttles down. Where: START menu → the governor setting; it can be set globally, per system or per game. Cost: battery life, and the console runs warmer. Revert: set it back to `ondemand`. ⚠ **Read `/usr/local/bin/perfmax`, never just the setting name.** EmulationStation runs `perfmax` at every game launch, and on this chip its `powersave` branch pins the CPU governor to `userspace` at 1,008,000 Hz and the GPU at 400,000,000 Hz, while the menu idles at governor `interactive` at 1,296,000 Hz. So with `powersave` every game runs at about 78% of the available processor speed, on purpose, for battery. The word in `es_settings.cfg` tells you nothing about the actual clocks; the numbers differ per chip. Only one per-system override exists in the sources: `n64.governor="performance"`.
2. **Rewind off.** Rewind records the state continuously and costs processor time on every frame, whether or not it is used. It affects every RetroArch system, which is all of them except N64, PSP and Nintendo DS. Where (verified on the device): RetroArch in-game menu (FN + X) → Settings → **Frame Throttle** → Rewind. There is no top-level "Rewind" entry in this build, and turning on "Show Advanced Settings" does not add one. Check it before assuming any gain: it was already off on the unit measured, so that lever is closed there.
3. **Threaded video on.** RetroArch → Settings → Video → Output → Threaded Video lets the video output run on another core. A small but steady gain on every RetroArch system. Cost: on some cores it can add a frame of input lag or cause tearing; if a game feels worse afterwards, that is this setting.
4. **N64 graphics plugin: the lighter one.** N64 only, and it is the plugin, not the emulator: N64 runs standalone mupen64plus, which draws through a graphics plugin. GLideN64 is the accurate one; `rice` and `gles2n64` are lighter and faster, at a visible quality cost (missing effects, wrong transparencies). Where: the N64 emulator's own settings, or per game through Edit Metadata (a card can pin games with `standalone-Glide64mk2` or `standalone-GlideN64` in the system's `gamelist.xml`). Worth doing only if a specific game is too slow. Revert: put the game back on GLideN64.
5. **A lighter EmulationStation theme, video previews off.** This affects menu responsiveness only (scrolling the game list), not gameplay. Video previews make the menu play a clip of the highlighted game, the heaviest thing the menu does. Where: START → UI Settings → Theme Set, and the video-preview toggle. It pairs with the PC-side picture shrink, `game-library shrink` (scraping pictures): smaller art is the other half of menu speed. ⚠ Run the shrink before the robocopy to the card: afterwards is not a correctness trap, but it writes and then overwrites the card, wasting hours and card wear on a slow bus.

**Already measured as nothing to gain; do not redo.** RetroArch's own settings need nothing: `rewind_enable=false`, `video_threaded=true`, `video_smooth=false`, `audio_driver=alsathread`, `menu_driver=rgui` were already set. `video_shader_enable=true` and `input_overlay_enable=true` look like costs but are not: the matching path keys (`video_shader`, `input_overlay`) are empty, so nothing is loaded. Check the path key, never the enable flag. Trimming gamelists is not a bottleneck. Deleting the roughly 90 empty system folders on a card is harmful: EmulationStation already hides empty systems, so the only gain is a marginal boot scan. Overclocking or editing the `.dtb` was refused: about 10% gain for a console that may not display. Never move Neo Geo off fbneo or fbalpha to `lr-geolith`: it looks like the modern upgrade but targets RK3566, not this chip's RK3326 (see the emulator audit above).

**Per-system emulator choice is not reachable from a file.** ArkOS stores the emulator and core pick per game in its gamelist row, set through the in-game Options menu, so N64, PSP and Dreamcast core changes are owner button work, not an SSH edit.

**PSP: `SkipBufferEffects` stays off.** `SkipBufferEffects=True` made three PSP games black-screen after their title screen. It is `False` globally in both `ppsspp.ini` and `ppsspp.ini.sdl`, by owner ruling. It is a correctness setting, not a speed lever: do not re-enable it to chase frames. ⚠ PPSSPP rewrites `ppsspp.ini` when it exits, so it can silently revert: re-check both files after any session where PPSSPP ran.

## The boot, measured

The boot measured 15.2 s total: 2.56 s kernel plus 12.65 s userspace. The critical path, where each step genuinely waits for the one before it: the SD card's filesystem check and mount (about 3.4 s); `NetworkManager`, which blocks `network.target` so nothing needing the network starts before it ends (2.015 s); and the rest of the way to `multi-user.target` (about 3.5 s, of which `oga_events`, the gamepad-hotkey daemon, is 3.02 s).

- ⚠ Never sum the boot timer's blame list: it ranks services that run in parallel, and adding them produces a total that never existed.
- ⚠ EmulationStation is not on this path. It has a service unit (`/etc/systemd/system/emulationstation.service`, enabled, `WantedBy=multi-user.target`, `Restart=on-failure`) and starts only once the chain has finished, and it writes no log file, so its own start (including the gamelist loading that is the slow part of reaching a playable carousel) is invisible to the boot measurement. "How long until I can play" is later than 15.2 s by an amount nobody has measured. A boot figure does not answer a carousel complaint.
- The only two removable-looking costs on the path are the card check and mount and `NetworkManager` blocking `network.target`. Both are small and neither has a safe lever. The splash-video service is already disabled and its video file does not exist.
- ⚠ Hiding systems from the carousel is unverified as a speed lever: nobody has measured what a shorter carousel saves. What would verify it is timing EmulationStation from its start to a usable carousel, with and without systems hidden.
- ⚠ **Editing `es_systems.cfg` to hide or remove systems would break Rowstack's launching.** Rowstack reads that file on every launch to build the emulator command for the game being started, so a system removed from it is a game Rowstack cannot start at all. This is a hard stop, not a trade-off.

## What costs processor during a game

Measured over SSH with a heavy N64 game running:

| | Share of one core | Memory |
|---|---|---|
| EmulationStation, sitting behind the game | 0.00% over 61 s (sleeping) | 241 MB (158 MB at the carousel, growing with use) |
| The game (`retroarch32`) | 52 to 61% | 219 to 228 MB |
| `batt_life_verbal_warning.py` before its fix | 100% | 8 MB |

- ⚠⚠ **EmulationStation does not slow games down.** Removing it frees about 240 MB of memory and cannot add a frame; free memory at the worst moment of the game was still 395 MB (the trail).
- ⚠⚠ **The spoken low-battery warning burned a full core.** In its custom-threshold branch the `time.sleep(30)` sat inside `if battery <= threshold`, so with the battery above the level it looped with no sleep. Adding the missing `else: time.sleep(30)` cut total system load while gaming from 42.7% to 14.6%. Back up first (`/usr/local/bin/batt_life_verbal_warning.py.bak-spinfix-<date>`); an ArkOS update may restore the bug. It does not appear to start at boot on this console, so do not assume the spoken warning is active. It stays out of Rowstack by owner ruling (the trail).
- ⚠ **Measure processor with an instantaneous `/proc/<pid>/stat` delta, never `ps %CPU`**: that column is a lifetime average and hides a process that is spinning right now.
- **Rowstack applies the owner's governor itself at launch.** Its `launch` calls `settings.set_speed(governor)` right before the emulator and `set_speed("ondemand")` right after, using the same `es_settings.cfg` keys EmulationStation used (`GlobalPerformanceGovernor` for "Speed in games", `<system>.governor` for "Speed per console"). It is the speed part only of `perfmax` and `perfnorm`: Rowstack skips their loading picture of about 2 s and their `.asoundrc` audio swap. Measured live while a game ran: an N64 game ran at `performance`, 1,512,000 kHz (CPU, GPU and memory all `performance`); a SNES game at `userspace`, pinned at 1,008,000 kHz; back at the menu, `ondemand`. At rest before the first game the governor is `interactive`, the ArkOS boot default, and after the first game it stays `ondemand`, the same end state EmulationStation left. See [Rowstack](../../README.md).
- **Rowstack's launch time.** Its data moved from one blob to per-(console, genre) slices with a write-through cache, and the save step moved from the next start to the moment a game ends. Measured on the device: starting with nothing played went from about 4.4 s to about 4.0 s, and starting right after a game from 7.3 s to about 4.0 s. The contract and device table are in Rowstack's `SPEC.md`.

The Encyclopedia's responsiveness fixes are on R36H Encyclopedia; the measurement run is recorded in `areas/gaming/vintage/r36h/encyclopedia/performance-media-status.md`.
