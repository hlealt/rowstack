# Row Stack — build contract (iteration 1)

## Status - 2026-12-24: `architect/boot-merge` at `9490e96` - DEPLOYED to DUM and GABRIEL

The three rounds below, the albums work and the durable writes run on both consoles. Every program file is equal on the two; they differ only in `assets/splash/loading/` (one screen each: `nosei` on DUM, `ayutan-play` on GABRIEL), `skins/` and `skins/marks/`, and in `/boot/logo.bmp`. Both carry `sd-early` (`device-scripts/boot_units.py`); neither carries `oga-sleep`, which made no start sooner once `sd-early` is applied. The ArkOS 2.0 text shown after the power-on picture stays: the owner did not approve replacing it (24 Dec). Kernel start to the menu, median of three traced starts: DUM 17.17 s with the stock program and units, 12.21 s now; GABRIEL 17.72 s with `38139fc` and stock units, 12.31 s now. `app.py --selftest` exits 0 on both. Reports: the boot-speed Issue's `build/reports/trial-first-picture-dum.md` and `build/reports/first-picture-gabriel.md`. Not seen yet by the owner: what the panel shows from power-on to the menu, the volume and brightness keys, a start from the power button and a start without card 2. Not measured: whether loading a later picture stalls the animation, because the start loading screen shows its first picture until the menu on both consoles.

## Status - 2026-12-24: round 3 on `architect/boot-merge` - BUILT, NOT deployed

Report: the boot-speed Issue's `build/reports/round-3-settings-card.md`.
- **The first System card after a start no longer reads the whole library** (owner, form AC-2400; `build/reports/review-albums.md` finding 5): `ui_rows._load_section_items` hands `settings.refresh_themes` the per-system summaries (`App._load_skeleton`, `library.refresh_index`), not `self.index`. The Emulators card and Speed per console read only which consoles hold a game and each one's `played`, which the summaries hold; same rows, same order. Opening a card reads index.json (the skeleton) and stats each console's gamelist, every time; no slice file. PC, 16,000-record fixture: first card 0.11-0.14 s before, 0.007-0.008 s after; a later card +1.5 ms. Console gain UNVERIFIED. Check: `ui_rows._selftest_cards_read_no_record`.

## Status - 2026-12-24: round 2 on `architect/boot-merge` - BUILT, NOT deployed

Report: the boot-speed Issue's `build/reports/round-2-builder.md`.
- **The albums review's corrections** (`build/reports/review-albums.md`, findings 1-4, 6, 7): the loading screen of a wait is started by `ui_theme.draw_loading` itself, the one painter, so a wait made of `tick_loading` calls alone shows the console's loading screen too (the copies in `App.draw_busy` and `tick_loading` are gone); `albums` loses `_tag`, `all_loading` and a loading entry's `name`, `album` and `id` (no reader), the album row its `loading` count; the seconds per picture have one default (`albums.SAVER_SECONDS_DEFAULT`, applied by `prefs.load`) and one cleaning (`albums.clean_seconds`); new checks for the System row's order, the Albums card's row order and its seconds steps, the Picture show's clock and a tick-only wait.
- **The start picture of a logo loading screen has no ring** (owner ask 2026-12-24, the boot-speed Issue): a sequence may name its still (`"still"`, the format below). `albums.read_sequence` takes the name from the `sequence.json` read it already does (nothing more is read at a start; `boot_frame.start_pick` is unchanged); `albums.readable_still` checks the file (a PNG of the frames' size) only when the start frame is drawn. `boot_frame.next_pick` picks among the screens that name a still when any does, after a start and after a save, so a console with one such screen writes its frame once and keeps it; `_paint` asks `ui_theme.open_loading_screen` for the still, drawn by the sequence code as its one step (frame 1 when it cannot be read); the still is among the record's `sources`. A record already on a console (DUM's, of THE RACE) is read and renewed. The generators of NOSCER PLAY (DUM) and AYUTAN PLAY (GABRIEL) in the gamer's work folder now also save `still.png` and write the key; neither picture is in this repository.
- **`device-scripts/boot_units.py`** (units verdict of repair 1, findings 3 and 5): an apply whose `verify default.target` output taken before the change already reports an ordering cycle is refused, nothing changed (exit 1), instead of being written, rolled back and ending at exit 2 with misleading advice; the docstring lists every exit code. The names and formats of what it leaves on a console (the backup beside `arkos_sd.service`, the drop-in) are unchanged: a console changed by the script at `4b749dd` reads as applied and is undone.
- **The Picture show** (owner ask 2026-12-24, Issue "Row Stack Picture show: Select alone ends it, left and right step through the pictures"): only Select ends it; every other button does nothing (the press that wakes a blanked screen is still swallowed first). Right shows another picture at once, chosen as the clock chooses (at random, never the one on screen); Left the one shown before, staying at the show's first; after a Left, Right and the clock go forward through the pictures already shown before drawing new ones. A press starts the picture's seconds again. With no picture installed Left and Right do nothing. The pictures shown are kept in the show's record (`ui_theme.picture_show`, in `state["saver_show"]`, made by `enter_saver`), so a new show starts empty; `ui_theme.saver_step` moves it, `saver_picture` draws it. Help text: `ui_popups.HELP["saver"]`.

## Status - 2026-12-24: the boot work joined with `main` (albums work, durable writes) - BUILT on branch `architect/boot-merge`, NOT deployed

Branch `architect/boot-merge`: `main` (09ee2be) merged into `architect/boot-speed` (4b749dd), then what each line needs from the other. Report: the boot-speed Issue's `build/reports/merge-builder.md`.
- **The early picture follows the albums work's rule**: `boot_frame.renew` and its drawing stand-in take the pool as `albums.loading_pool(album_list)`, every loading screen on the console whatever albums are on; the two parameters `loading_pool` no longer read are gone. The next start's frame is redrawn when the recorded screen is no longer on the console, not when another screen is added or removed (a start still picks the next start's screen at random from the pool, as before). A settings save's re-check keeps the recorded screen while it is in the album list; what redraws then is a skin change under THE RACE, a changed source file, or the recorded screen gone from a list the Albums card re-read (`forget_albums`).
- **Durable writes**: the frame (1.2 MB) and its record are written by `durable_write.replace_file` (synced to the card, then renamed, then the folder synced). `boot_frame`'s own write is gone (it imported `es_collections._write_bytes`, which `main` removed: at the bare merge every renewal failed). A failed frame write leaves no temporary file in the data folder.
- **A renewal that fails after the old files were removed leaves neither file**, also when the record's write fails after the frame's.
- **The launcher** paints only when `virtual_size` and `bits_per_pixel` are digits, read in base 10: other text there no longer reaches the arithmetic.
- `app.py --selftest`'s run of the launcher's paint lines fails when it finds no `RowStack.sh` (it passed without running), and runs the lines inside a group, where an expansion error would skip the line after them.
- ⚠ **Unproven**: everything on a console (Python 3.7.5 only parsed here, bash 5.0, the exFAT card's cost of the sync).

## Status - 2026-12-24: the early picture, a faster SDL import, the power-on logo script - BUILT on branch `architect/boot-speed`, NOT deployed; DUM runs only as scratch copies

Owner approval: form AC-2375 (changes 1, 2 and 3 of the boot-speed Issue's `build/design.md`).

- **The early picture** (`boot_frame.py`, new). The program keeps `data/boot-frame.raw`, the first frame of the next start's loading screen in the screen buffer's own layout (size, stride and channel order read from `/sys/class/graphics/fb0` and `FBIOGET_VSCREENINFO`; DUM: 640x480, 32 bits, R/G/B at bytes 2/1/0, no alpha, 1,228,800 bytes), and `data/boot-frame.json`, its record (screen, source files with sizes and times, skin for THE RACE, buffer layout, the frame's own size and time; every time in whole 2-second steps, because the console's exFAT card keeps them so and a frame written at an odd second read back one second earlier after a reboot; THE RACE's files are `ui_theme.ASSETS` and `LOADING_LAYOUT`). Drawn by `ui_theme`'s loading-screen code into a software renderer once the menu has settled (`App.run`) and after any `save_prefs`, rewritten only when it would change; both written by `durable_write.replace_file` (since the merge with `main`, below). Once the two are found stale, a renewal that does not complete (the draw fails or raises, a write fails) leaves neither file, so the launcher paints nothing rather than a screen the program will not show. A buffer the program cannot fill gets no frame and loses a stale one. The start's loading screen is the recorded one while it is still on the console (`ui_theme.start_loading_screen` → `boot_frame.start_pick`; since the merge every loading screen on the console is in the pool, whatever albums are on).
- **The launcher** (`RowStack.sh`) runs `plymouth quit` before every start while `plymouthd` runs (it moved out of `app.py`), clears tty1 as before, then `cat`s the frame to `/dev/fb0` only when its record `boot-frame.json` is beside it, the three sysfs numbers are digits (since the merge) and its size equals `virtual_size` x `bits_per_pixel` / 8. No interpreter starts for it, and nothing it fails on (a sysfs file, the open of `/dev/fb0`) prints. The paint lines sit between `# >>> early picture` and `# <<< early picture`: `app.py --selftest` cuts them out and runs them with bash against a temporary sysfs folder, data folder and target.
- **The SDL import** (`sdl_lookup.py`, new; `app.py` imports PySDL2 inside its `fast_sdl_lookup()`, before any other module imports `sdl2`): while PySDL2 imports, `ctypes.util.find_library` answers the SDL names at once when the library loads by its standard name (and PySDL2 takes SDL from the system search); the original is back afterwards. DUM: app.py's head 1.978 s → 0.475 s (median of 5), the same three library files.
- **The power-on logo** (`device-scripts/boot_logo.py`, new): `/boot/logo.bmp` from the frame, stock header kept; dry run, `--apply`, `--undo`. A failed write removes its temporary file (`logo.bmp.tmp-bootlogo`, `logo.bmp.arkos-original.tmp`); the screen size is `boot_frame.SIZE`. It joins the re-apply set after an ArkOS update, once Row Stack has started with this program so the frame exists (`device-scripts/_index.md`).
- **Checks**: PC `app.py --selftest` (new: `sdl_lookup._selftest`, `_selftest_boot_frame`, `_selftest_race_sources`, `_selftest_launcher_paint`, `boot_frame._selftest`), `sdl_lookup.py --selftest` (on the console with `PYTHONPATH=/roms/tools/PortMaster/exlibs`, since its last check imports PySDL2), `albums`, `prefs`, `settings`, `rows`, `engine_path`, `boot_frame.py --selftest`, `boot_logo.py --selftest`, `bash -n RowStack.sh`; on DUM in `/tmp` copies the same selftests on Python 3.7.5, the frame drawn from DUM's buffer layout, `boot_logo.py` dry run against the real `/boot`. Reports: the Issue's `build/reports/builder-program.md` and, for repair round 1, `build/reports/repair-1-builder-program.md`.
- ⚠ **Unproven**: the paint on the panel (nothing was written to `/dev/fb0`), the fbcon cursor over it, u-boot with the new logo, the 0.3-0.5 s draw after the menu on the card's exFAT data folder. `ui_theme.py`'s own selftest fails at `62b9f12` already (`ayutan-cogumelo` stray key `wordmark`), unchanged.

## Status - 2026-12-24 (SP): Albums card after the owner's first look - no loading-screen choice, Mixed Games, captions

Owner review of the card on GABRIEL (gamer thread, 24 Dec, audio): take out choosing loading screens, every loading screen is the one put on the device (with none chosen he saw THE RACE); Seconds per picture after the albums, set apart so the albums read as albums; Standard renamed Mixed Games; on an album row the dot only, no "on"; the album panel says only "Press → to look through this album"; the Start menu says Select opens the screen saver.
- `albums.loading_pool` = every loading screen on the console, [RACE] only with none (or a failed load); `loading_on_ids`, `toggle_loading`, `clean_loading` and the `loading` pref are gone. `STANDARD` = "Mixed Games"; `clean_on` reads a saved "Standard" as it; a data folder called either name is ignored.
- `settings`: the Albums card holds only Seconds per picture; `ui_rows` puts the album rows first, a "Photo albums" caption over them and a rule plus a "Screen saver" caption over Seconds per picture (window one row shorter on this card). `ui_popups.draw_menu` adds "Select  screen saver" under every screen's buttons.
- Fix of the same day: the first card opened after a start (Albums included) reads the whole library (`settings.refresh_themes(self.index)` in `_load_section_items`), and that wait ticked the loading screen through `tick_loading` without `start_loading_screen`, so it drew THE RACE while every `draw_busy` wait drew the album loading screen. `ui_theme.tick_loading` now starts the loading screen too. Device-proven on GABRIEL with logged draws and buttons pressed over SSH (DOWN DOWN DOWN A): before, the race; after, every frame `kind=full` (AYUTAN PLAY). Not owner-seen.
- PC: albums, prefs, settings, rows, ui_rows, ui_popups selftests OK; `app.py --selftest` OK with the glyph check skipped (fails at HEAD on the server); offscreen renders of the card and the Start menu (the PC font draws ● and → blank, the same glyph gap).

## Status - 2026-12-23 (SP): Albums card first in the System row, loading screens on by themselves, seconds per picture - DEPLOYED to GABRIEL, device selftests OK, screen not seen

Owner ask 2026-12-23 (gamer thread): the albums leave Screen and sound for their own System card, the first one the cursor lands on (then the old order), with a new picture; inside it the loading screens are apart from the albums, so changing albums never changes the loading screen; and a control for the seconds the Picture show holds each picture, minimum 2.
- `settings.SECTIONS`: new first card `albums` ("Albums"): `Seconds per picture` (type `seconds`, ←/→ or A, no wrap, `albums.SAVER_SECONDS` = 2, 3, 5, 8, 10, 15, 20, 30, 60; pref `saver_seconds`, default 10), `Loading screens` (folder, one `loading` row per loading screen of every album, A on/off), then the album rows (runtime, unchanged). The `albums` row of Screen and sound is gone.
- `albums.py`: each loading entry has `album` and `id` (`<album>/<file or folder>`); pref `loading` = list of ids, or absent = follow the albums that are on (every console before this change, so a deploy changes no loading screen); the first toggle saves the list. THE RACE still shows when none is on.
- Picture: `section-albums` (realistic render: an open light-grey photo album with four photos of game characters, Mario, Sonic, Link and Pikachu, r3; r1, a closed charcoal leather album, was rejected as off-style and deleted on his word; r2, the same album with landscape photos, was rejected for not being about games, parked at `icons/gen/_alt-albums-landscapes/`; `icons/subjects.md`, made with the installation's `gemini` tool because `cast` is not on the server, built with `icons.py build albums`).
- PC: `app.py --selftest` OK (with the glyph-fallback check skipped: it fails at HEAD too on the server, VT323 draws '✱' blank), `rows.py`, `albums`, `prefs`, `settings`, `ui_rows`, `ui_popups`, `engine_path` OK; offscreen renders of the System row, the card, the loading list and the seconds row. ⚠ `ui_theme.py` own check fails at HEAD too: "theme 'ayutan-cogumelo' has stray keys: {'wordmark'}" (from the per-skin logos), not fixed here.
- GABRIEL (over Tailscale): the six `.py` and the tile sent (sha256 verified; the device copies were equal to HEAD before), `__pycache__` cleared, albums/prefs/settings/rows selftests and `app.py --selftest` OK; loading pool unchanged (`Standard/ayutan-play`); `emulationstation` restarted, active, `NRestarts=0`, `app.log` empty. Not owner-seen on the handheld. DUM: not deployed.

## Status - 2026-12-24: per-skin logos and the Ayutan skins - DEPLOYED to GABRIEL, device selftests OK, screen not seen

Full `make_deploy.py` tarball extracted over `tools/RowStack` (data/ kept), plus the 22 repository skins with fonts and `skins/marks/`. On GABRIEL every skin's `wordmark` is rewritten at deploy time to AYUTAN PLAY with a per-skin icon and ink (table and script in the gamer agent's `work/ayutan-theme/`); the repository skins keep their own logos, so another console gets its own. Device: `app.py --selftest` OK, library 192/192, rows/settings/es_collections/prefs/labels/skins selftests OK, `emulationstation` restarted, `NRestarts=0`. Not owner-seen on the handheld. Transfer route: the tarball (12 MB) was served from the Pi 3 on the LAN and fetched by the console with `wget`, sha256-checked; nothing large went over SSH.

## Status - 2026-12-01: All games uses the console-row filter - DEPLOYED to a second console, self-tested there, screen not seen

`library._scan_system` skips a gamelist row whose file is not on the card (`INDEX_VERSION` 12). `build_summary` adds a system to All games, genres, favourites and played only when `rows._has_games` would list it (`SUMMARY_VERSION` 2, same `MIN_SYSTEM_BYTES` rule). Measured on a second console (cards joined, card 1 in front) after `systemctl restart emulationstation`: `summary.json` version 2, `games` 15395, visible consoles 15395, diff 0. easyrpg stays hidden (2 engine files, 484 bytes) and is no longer in the total. Ghost rows removed from card 2 gamelists only: `atari800` Pitfall! II, `nds` New Super Mario Bros. No game file deleted. `app.py --selftest` on the device: `selftest OK`. Not owner-seen on the handheld. Applied on a third console 2026-12-01 ~23:55 SP: files written to card 1, md5 equal to the vault, `library.py --selftest` 192/192, `app.py --selftest` OK, after `systemctl restart emulationstation` `summary.json` version 2, `games` 15395 = visible consoles 15395, no hidden system with a count; no gamelist edited. Not owner-seen there either.

## Status - 2026-11-28: a picture logo again - `assets/wordmark.png` (PARK GAMER), DEPLOYED to ONCA

Owner ask 2026-11-28 (`projects/game-christmas`): "change the logo in r36h" to `park-gamer-1-capa.png` (165x29 pixel art, from the owner's Downloads). `ui_theme.draw_wordmark` now draws `assets/wordmark.png` when the file exists (own size, NEAREST, centred in the 40 px header; also the Picture show's drifting mark) and the drawn per-letter wordmark otherwise (delete the file to return to it); `wordmark_width` follows; the texture reloads after `free_assets`. This partly reverses the 2026-09-14 ruling that replaced the fixed `logo.png` with a mark that follows the skin: ⚠ the logo does NOT follow the skin - PC renders: right on `park-capa` and on the default `skin`, but its cream "PARK" nearly vanishes on the light `jade` (per-skin logos would be the fix). `make_deploy.py` ships it (assets root PNGs). Deployed to ONCA with `ui_theme.py`; device `app.py --selftest` OK; PC backup `projects/game-christmas/build/rowstack-install/device-backup-1741/ui_theme.py.before-logo`.

## Status - 2026-11-28: Picture albums - DEPLOYED to ONCA (device selftests OK), NOT yet seen on the handheld

Owner ask (2026-11-28, session `projects/game-christmas`): choose which picture albums Select's Picture show draws from, several at once, and browse each album picture by picture. Owner rulings: albums are created **from the PC** (command or agent); they hold **pixel art**; the entry lives in **Settings**; Select stays the only way into the random show (D50 untouched).

- **Albums**: `albums.py` (new, stdlib, `--selftest`). **Standard** = `assets/splash/` (the 200 pictures, unchanged; the boot splash still reads only Standard). Any other album = a folder of PNGs in `<data dir>/albums/<Album name>/` - on the console **`/roms/tools/RowStack/data/albums/<Album name>/`**, the folder a deploy never ships into or deletes. An empty folder, or one named "Standard", is ignored.
- **Choice saved**: `prefs.json` key `albums` (list of the albums that are ON; default `["Standard"]`; `prefs.py` validates it). With none on, or none still present, the show falls back to Standard - never blank.
- **Select**: `ui_theme.saver_pool()` = random pictures from every album that is ON (`saver_picture` now loads full paths through the shared `load_picture`, NEAREST scaling kept).
- **Settings > Screen and sound > Picture albums** (a `folder` row: no new System card, no new card picture). Its rows are built each time it opens (`ui_rows._album_items`, the Themes pattern): name, `● on` and the picture count. **A** turns an album on/off (toast, saved at once); **→** opens the viewer.
- **Viewer**: screen `album` (`ui_rows.open_album / handle_album / draw_album`): the picture full screen, a top strip "Album · i / n" and "← → move  B back"; ←/→ wrap; B or Start back. Controls help: `ui_popups.HELP["album"]`.
- **Checks passed on the PC**: `app.py --selftest`, `rows.py`, `albums.py --selftest`, `prefs.py --selftest`; harness frames (`--root` = ONCA-SD1 in the reader): the entry, the list (Standard + a 3-picture test album), A toggling it on (prefs saved `["Standard", "Teste"]`), the viewer at 1/200 and 3/3. ⚠ `settings.py --selftest` was NOT in this check and failed (its pinned Screen and sound order lacked `albums`); found and fixed at the ONCA install the same day: after any change to Settings rows, run it on the PC. 🆕 Harness note: `app.py --shot --keys` with no `--root` renders an empty "All games" page; give it a real library (`--root D:/` with a card in the reader) and a throwaway `--data` folder (test albums in `<data>/albums/`); from home the System row is DOWN, not UP (`DOWN,RIGHT,RIGHT,A,UP` opens Screen and sound > Picture albums; older key paths in `build/` that start with UP now land on Collections).
- **Adding an album (agent or command)**: copy a folder of pixel-art PNGs (640x480, or 320x240, exactly half the screen, which doubles sharply: the owner's Park albums; that case not yet seen on the handheld) to `tools/RowStack/data/albums/<Album name>/` on card 1 (PC reader), or over SSH: `python -X utf8 areas/gaming/vintage/r36h/scripts/console.py put-many <manifest>` with lines `LOCAL<TAB>/roms/tools/RowStack/data/albums/<Album name>/<file>.png`. It appears the next time the Picture albums folder opens.
- ⚠ **Unproven**: device selftests OK on ONCA (deployed 2026-11-28, below); never seen on the handheld's screen: the console's text size and the strip over pictures with light tops are unseen on the device.
- **Same day, first install on a fresh console (ONCA, the owner's own unit, `projects/game-christmas`)**: deployed with every device selftest OK (app 'selftest OK', library 190/190, 12 modules). It found and fixed three defects the owner's long-lived console had hidden: (1) `make_deploy.py` now ships game-library core files by following their TOP-LEVEL `from core import` lines (`core_closure()`; it missed `companions.py`, which `deletefs.py` imports, and must not follow function-level imports: `companions.py` guards `roots` on purpose); (2) `app._default_font_path` falls back to ArkOS's `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` (an older PortMaster has no `pylibs/resources/`); (3) `settings.py`'s pinned Screen and sound order includes `albums`. A first install also needs `skins/*.json`, `skins/fonts/` and PortMaster's `exlibs` (unpacked from its `pylibs.zip`): the full recipe is `projects/game-christmas/device-processes/new-r36h-setup.md` § 5.

### Same day: albums house the loading screens - DEPLOYED to ONCA, NOT yet seen on the handheld; ⚠ ONCA's SDL_image is 2.0.4 (no IMG_LoadAnimation): GIFs show as stills there

Owner ask (2026-11-28): *"make it so that the albums house the loading screens (one or more). when more than one album or more than one screen are selected, the system chooses one randomly. loading screens can be a full screen gif or an icon floating over the screen in the back at the moment (in startup, all black.. when in pages, opens on top)"*.

- **Where**: the `loading/` subfolder of an album - on the console **`/roms/tools/RowStack/data/albums/<Album name>/loading/`**; Standard's is `assets/splash/loading/` (none shipped). `.gif` or `.png`. An album with only loading screens and no pictures is listed too.
- **Kind rule (ONE, read from the file's header, `albums.image_size`)**: EXACTLY **640x480 = full screen**; any other size = an **icon** that drifts on the saver wordmark's path (`ui_popups.saver_pos`, `SAVER_PERIOD_X/Y`) over black at startup (no page shown yet) or over the current page, which is redrawn under it every frame (`App.draw_page`, split out of `App.draw`; a page that raises mid-wait drops to black, never a crash).
- **Which one**: the same `albums` pref, no new setting. Pool = every loading screen of every album that is ON (`albums.loading_pool`). **THE RACE is the fallback only** (owner ruling 2026-11-28, option b, over the sub-agent's first build where Standard housed it): it shows only when no album that is on has a loading screen, so Standard can stay on for its pictures without putting THE RACE back into the draw. One pick each time a loading screen starts (`ui_theme.start_loading_screen`, called by `App.draw_busy`); a wait following a wait with no page between keeps its pick; `App.draw` (the page's paint) frees it (`end_loading_screen`, also at quit).
- **GIF playback**: `IMG_LoadAnimation` looked up as a symbol on the loaded SDL_image (`ui_theme._anim_api`, needs SDL_image 2.6+); absent = the FIRST frame as a still through `IMG_Load`; a file that will not load = THE RACE. One animation held as surfaces, only the frame on screen is a texture (NEAREST). Repainted on the race's tick (`LOADING_FRAME_MS`, ~9 a second) - caps GIF speed and drift smoothness (`ponytail:` note in `draw_loading`).
- **Settings**: the Picture albums description adds "N loading screens" (Standard: 0 unless files are added to `assets/splash/loading/`). The viewer stays pictures-only.
- **Checks passed on the PC**: `app.py --selftest` (new: race fallback, keep-on-consecutive-wait, free-on-page, re-pick over the page), `rows.py`, `albums.py --selftest` (kind rule, discovery, pool, fallback), `prefs.py --selftest`, `settings.py --selftest`, `ui_theme.py`, py3.7 syntax. PC renders (SDL_image 2.8 on the PC): a 64x64 GIF drifting over black at startup and over the Consoles page in-app; a 640x480 GIF animating full screen; the still fallback with `_anim_api` forced off; a corrupt GIF falling back to THE RACE.
- ⚠ **Unproven**: never seen on the handheld's screen (deployed and device-self-tested on ONCA, below). **ONCA's SDL_image, measured at deploy: 2.0.4** - below 2.6 every GIF shows as a still first frame (by design, not a fault); the PNG-sequence kind (next section) animates there. Unknown too: the cost of redrawing a heavy page (games page) under an icon at ~9 fps on the RK3326, GIF decode time and memory for a long full-screen GIF (all frames are decoded as 640x480 32-bit surfaces at once: ~1.2 MB a frame), and whether `SDL_SetTextureScaleMode` exists there (already relied on by the Picture show).

**Deployed to ONCA 2026-11-28** (over SSH, `10.0.50.50`): albums.py, app.py, ui_rows.py, ui_theme.py, ui_popups.py, settings.py, prefs.py, each sha256-verified; the device's previous copies are on the PC at `projects/game-christmas/build/rowstack-install/device-backup-1741/`.
- PC checks before sending: `app.py --selftest`, `rows.py`, `albums.py`, `prefs.py`, `settings.py --selftest` all OK. On the device (after clearing `__pycache__`): albums, prefs, settings, rows, labels, clones, franchises, skins, es_collections, health_fix, delete_round, reports selftests OK, library `PASS 190/190`, `app.py --selftest` 'selftest OK'.
- ⚠ **ONCA's SDL_image is 2.0.4: `IMG_LoadAnimation` is ABSENT** (the app's own symbol lookup fails), so every GIF loading screen shows as its first frame, a still, on this console.
- Row Stack restarted cleanly (`systemctl restart emulationstation`): running and stable after 60 s, `app.log` empty, no traceback. No album exists on the card yet (`data/albums/` absent). Still NOT seen by the owner on the handheld.

### Same day: PNG-sequence loading screens - so they ANIMATE on SDL_image 2.0.4 - DEPLOYED to ONCA, NOT yet seen on the handheld

- **Format (the owner's own files, `the-park-telas.zip`)**: a FOLDER in an album's `loading/` holding PNG frames + `sequence.json`: `{"size":[640,480],"loop":true,"sequence":[{"frame":"01.png","ms":1200}, ...]}`; a frame may repeat. Same kind rule, read from the FIRST frame's PNG header (640x480 = full screen, else icon). `loop: false` holds the last frame.
  - **`"still": "<file name>"`** (optional, owner ask 2026-12-24, added later; round 2 entry at the top): one more PNG of the folder, the same size as the frames, the screen without anything that moves. Only the saved start frame (`boot_frame`, painted before the program runs and made into the power-on logo) is drawn from it, so a logo screen's start picture has no ring that cannot turn; the running program's loading screen plays the frames as before. No key, a name with a folder part, or a still that is not a PNG of the frames' size (`albums.readable_still`): frame 1, as before. When any loading screen on the console names a still, the next start's screen is chosen among those that do.
- **Validation (`albums.read_sequence`)**: a folder whose `sequence.json` is missing or not valid JSON, has an empty sequence, a non-positive or non-integer `ms`, or names a frame that is not a PNG file directly in the folder (a name with a folder part or `..` is refused) is left out - never a crash. `x.gif` beside folder `x/` = two screens.
- **Playback (`ui_theme._open_loading_sequence`, `loading_step`)**: opening the screen loads only the first step's frame, as a NEAREST texture, and the first frame is drawn as soon as it is; each other DISTINCT frame is loaded the first time a step shows it, ONCE per opening, and held while the screen is up, destroyed by `end_loading_screen`; a later frame that fails to load leaves the frame on screen and is not tried again in that opening (a first frame that fails: THE RACE). The step on screen is always the one the time since the opening gives; frames timed by their `ms` on the existing loading tick (`LOADING_FRAME_MS`, ~9 repaints a second, so a 200 ms frame shows for 2-3 repaints). GIF support unchanged.
- **Albums**: the two Park screens are now sequence folders in `loading/` of 1-fotos, 2-galera, 3-jogos, 4-predio, on ONCA and in the vault (`../bulk/rowstack-albums/`); the two `.gif` files moved to each album's `gif-unused-20261128/` (both places), so each Park screen appears once.
- **Checks**: PC `app.py --selftest`, `rows.py`, `albums.py --selftest` (new: valid sequence with a repeated frame, invalid JSON, no JSON, missing frame, `../` frame, `ms` 0, empty sequence, gif + folder of the same name), `prefs`, `settings`, `ui_theme.py` (new: `loading_step`). On ONCA: albums, prefs, settings, rows, skins selftests OK, `app.py --selftest` 'selftest OK'; the real `_open_loading_sequence` + `_draw_loading_shot` run on ONCA's SDL_image 2.0.4 against a software renderer drew the right frame at each moment (01, 02, 01, 03, 01) and a correct 640x480 frame. Device backups: `projects/game-christmas/build/rowstack-install/device-backup-anim/`.
- ⚠ **Unproven**: the animation inside the running app on the handheld's screen (only an offscreen render ran on the device); not seen by the owner.

## Status - 2026-11-08: a Search row in the Filters sheet, and the Franchise filter repaired - deployed over SSH, self-tested on the console, OWNER-APPROVED on the handheld

Owner ask 2026-11-08 (Slack, dictated): type part of a game's name in the Filters sheet, with a live count while typing; and the Franchise filter offered only "Any".

| Change | Files | Record |
|---|---|---|
| **Search** is the first row of every games page's Filters sheet (Y). A on it opens the letter keyboard; the keyboard shows `N of M games` under the key grid while typing (every other current filter still applied); OK or Start applies, EXIT or B on an empty field leaves. Partial match on the normalized name (`franchises.normalize`: accents, case and punctuation ignored); "Any" = no search; Clear filters resets it; ←/→ on a row holding text clears it to Any. One filter pass, `ui_gpage.filter_games`, serves the page and the live count; normalized names cached per opened list | `ui_gpage.py`, `ui_popups.py`, `app.py` (`FILTER_DEFAULT` loses the dead JSM `search` key) | `archives/gaming-records/rowstack-build/search-filter-20261108/report.md` |
| **Franchise filter repaired.** `App.franchises` read the catalog from the DATA folder (`app_dir`); the catalog ships beside the program, and the two folders parted on 2026-09-15 (JSM retired, data moved), so the read found nothing and `load_catalog` returned `[]` without a word. Now read from the program folder (`asset_dir`); `_selftest_franchise_catalog` pins it | `app.py` | probe on the console 2026-11-08: catalog present in `tools/RowStack/` (261 franchises), ABSENT in `data/`, 254 franchises with members through the right path; `areas/gaming/vintage/r36h/memory/20261108-i-franchise-filter-read-its-catalog-from-the-data-folder.md` |

| **Filter option lists cached; L1/R1 page the options popup.** Owner, after the first look ("navigating through franchises takes a while"): the Filters screens rebuilt a filter's option list on every key press AND every drawn frame (`_opts_franchise` on All games: the set of ~15.5k ids + 254 intersections, measured 32 ms per call on the console; Console and Genre ~40 ms). `GamesPageMixin.gfilter_options` computes it once per list (keyed like `visible_games`, plus the franchise map's identity) and the sheet's ←/→, the popup's open, moves and draw all read it. The options popup also takes L1/R1 as a page (8 rows) at a time, clamped at the ends, with a help line | `ui_gpage.py`, `ui_popups.py` | second deploy of the day, same proof as below |

Proven (both deploys): PC selftests (`ui_gpage`, `ui_popups`, `franchises`, `prefs`, `library` 190/190, `rows`; `app.py --selftest` on the Linux PC stops at the glyph check for a font reason, same before and after); on the console `python3 app.py --selftest` → `selftest OK` (the glyph check passes there); the files sha256-equal to the vault after `console.py put-many`; `__pycache__` cleared; `sudo systemctl restart emulationstation` → active, `NRestarts=0`, empty `app.log`. Owner on the handheld: "It works" after the first deploy (Search and Franchise), "It's good" after the second (the cached option lists and L1/R1 paging), 2026-11-08. ⚠ Source NOT committed to git (the owner has not asked); commit with an explicit pathspec, the tree is shared. Pre-deploy device copies (= git HEAD at the time): `archives/gaming-records/rowstack-build/search-filter-20261108/device-backup/`. Unproven: the look of the count line on the panel and under skins other than the default; the speed of the first typed letter on All games (~16k names normalized once); whether the owner wants ←/→ to clear a typed search. ⚠ `franchises.load_catalog` still hides a missing or broken catalog as `[]` (inherited, not changed).

## Status - 2026-10-07: deployed over SSH, self-tested on the console, owner-approved on the handheld

What changed in the program that day, all on card 1 and all approved by the owner in person:

| Change | Files | Record |
|---|---|---|
| Naomi is a console (47 in `CONSOLES`) | `rows.py` | `areas/gaming/vintage/r36h/memory/20261007-i-naomi-was-invisible-and-naomi-2-does-not-run.md` |
| The six arcade consoles wear generated pictures (owner art wins over the theme) | `assets/console-art-owner/*.png`, `assets/tiles/console-{arcade,mame2003,cps1,cps2,cps3,naomi}.png` | `archives/gaming-records/rowstack-build/console-art-20261006/`, `areas/gaming/vintage/r36h/memory/20261007-c-arcade-console-pictures-are-generated.md` |
| The game type is the last line of a game's information list, with a wrench icon; a commercial release shows no line | `ui_gpage.py`, `assets/icons/type.png`, `assets/make_icons.py` | `../reference/row-stack.md` (2026-10-07 section) |
| Health reports problems only; the reserve it expects is 300 MB | `health_checks.py`, `health.py`, `labels.py`, `core/companions.py` (the library tool's file) | `areas/gaming/vintage/r36h/memory/20261007-c-health-report-shows-problems-only.md` |
| Delete treats a zip and its same-named disc folder as one game - first real run on the console (two Naomi games) | `core/deletefs.py`, `core/companions.py` | the Naomi entry above |

Proven: `app.py --selftest` and `health.py --selftest` (58/58) on the PC and on the console; every file compared with the vault before it was replaced and sha256-verified after; `emulationstation.service` NRestarts=0 after each restart. The Type filter of the status below ran on the console on 2026-10-06 and was approved ("Pirate / unlicensed" fits). Unproven: the new tiles and the type line under every skin (seen on the owner's skin only); whether EmulationStation keeps `<gametype>` when it rewrites a menu file (the test rewrote none).

## Status — a Type filter on every games page (2026-10-06, COPIED to card 1 in the PC reader, never run on the console)

Owner rulings 2026-10-06: every game has ONE **type**, stored in the same per-game metadata Row
Stack already reads, so a list can be filtered by it. The value is ONE tag in the game's own row of
`gamelist.xml`: `<gametype>VALUE</gametype>`; no tag = a commercial release. The library writes it
(`game-library gametype apply`, `.rbtv/mirror/tech/gaming/capabilities/tools/game-library/game-library.md`); Row Stack only reads it.
(The first design of the same day was a yes/no `<hack>true</hack>` mark; the owner widened it
before it ever ran on the console. No `<hack>` tag is left on the library copy or on a card.)

| Tag value | Shown as | Is |
|---|---|---|
| (no tag) | Commercial release | every other game - the owner's wording for the default |
| `hack` | Hack | another game changed by fans or pirates |
| `translation` | Fan translation | the same game, text translated by fans |
| `pirate` | Pirate / unlicensed | sold without a licence: written from scratch or copied; arcade bootleg boards |
| `homebrew` | Homebrew | a new game by hobbyists |
| `prototype` | Prototype | an unfinished or preview version from the original makers |

One value per game; when two apply the first in that order wins. ⚠ Cracked, trained or
copier-altered home-computer copies, multicarts and official broadcast or competition cartridges
are NOT values on purpose - they are commercial releases. A new value is an owner ruling first,
then `library.GAME_TYPES` here together with the library's `core/store.GAME_TYPES`.

| File | Change |
|---|---|
| `library.py` | `GAME_TYPES` (value, label) and `game_type()`; `_parse_gamelist` reads the tag into the record as `gametype` (`""` = commercial release; an unknown value reads as `""`, so every game is in exactly one type); both row-based scans carry it. `INDEX_VERSION` 9 → **11**: one full rescan at the first start after the deploy, so a card tagged before the deploy cannot keep an old cache (10 was the yes/no key, never run) |
| `ui_gpage.py` | `FILTERS` gains `("gametype", "Type", …)` after Played: Any, then the six labels above. SINGLE choice, like every Row Stack filter (none is multi-select) - "everything except hacks" is therefore not one pick. Same sheet, same ←/→ and A pop-up, same reset by Clear filters, same per-page memory (`gfilter`); no page locks it, so it is on console, genre, collection, All games and report pages alike. No counts beside the values: no filter shows any |
| `es_collections.py` | selftest only: a row carrying `<gametype>` and a scraper's `<hash>` is byte-identical after a favourite on, a play, and a favourite off, except the tag each one owns |

Gates on the PC: `app.py --selftest`, `library.py --selftest` (190/190), `es_collections.py
--selftest`, `ui_gpage.py --selftest` (one game of each type), `rows.py`, and
`ast.parse(feature_version=(3,7))` over all 24 files. ⚠ No PC frame of the Type option list was
taken - "Pirate / unlicensed" is the longest value; look at it on the console.

⚠ **What keeps the tag, and what can lose it.** Row Stack's own writes (favourite, play history —
`es_collections._apply_game_ops`, and Health's hide / remove-dead-row in `core/rowfix.py`) edit one
tag inside the row's own bytes and keep every other tag: selftested. Two things rewrite a whole menu
file and are NOT proven to keep it: Health's "restore a half-written gamelist" (it puts back an older
backup) and **EmulationStation**, which saves gamelists when it stops. EmulationStation no longer
starts at boot; it runs only when the owner opens it from the blue BaRT rescue menu. Whether this
ArkOS build keeps a tag it does not know when it rewrites a row is UNPROVEN (one played row in the
2026-09-09 card backup kept its `hash`/`md5`/`box` tags and its `id` attribute — one row, not proof).
The cure is the same in every case and costs nothing: `game-library gametype status --card <LABEL>` shows
a lost tag as `missing`, and `game-library gametype apply --file <list> --card <LABEL> --apply` puts it
back (a second run changes nothing). The R36H card procedure carries that step.

✅ ON CARD 1 since 2026-10-06, written with the card in the PC reader (not over SSH): `library.py`,
`ui_gpage.py`, `es_collections.py` - and `app.py`, `settings.py`, `health_fix.py`,
`assets/loading-scene.json` rewritten with Unix line endings (same content). All 406 shipped
program files equal the vault by sha256 (LF); `__pycache__` cleared; `data/`, `menu/`, `skins/`
untouched; the replaced copies are in
`projects/gaming-sweep/build/one-library-three-devices/build/card-session-20261005/final-rowstack-before-hack/`.
Both cards carry the tags (card 1: 662 rows, card 2: 680). ⚠ OWED ON THE CONSOLE: `app.py
--selftest`, the first start (one full rescan, index 9 → 11), and the owner's look at the filter.
⚠ `make_deploy.py` would also ship three root files that are NOT program files and were left alone:
the vault's PC-scratch `index.json` / `summary.json` (the card's own copies differ) and `marks.json`
(absent on the card), plus the PC-only `bench.py`.

## Status — Row Stack owns its writes; it never restarts EmulationStation again (2026-09-28, DEPLOYED to card 1, OWNER-PROVEN)

Row Stack already wrote favourites, play history and collections itself since the 2026-09-15
standalone boot (the 2026-09-14 task assumed otherwise). This build (commit `58f1a7173`, run
`archives/gaming-records/rowstack-build/rowstack-own-writes-20260928/`) deleted the last EmulationStation stop/apply/restart block in
`RowStack.sh` and the `.restart-es` flag, and added a `sync` after every save. All writes go through
`es_collections.apply` as `ark`: favourites and play history (`_apply_game_ops`), collections (write
loop, `enable_in_settings`, `_apply_deletes`), `setting` ops. The only EmulationStation reference left
is `save_staged`'s guard, which REFUSES a save while a rescue EmulationStation (BaRT option 1) runs —
Row Stack never stops, starts or restarts it in any path (owner ruling Q1a). ⚠ `systemctl restart
emulationstation` restarts the SERVICE of that name, which IS Row Stack. Deployed: six files,
sha256-verified; device selftest OK; `NRestarts=0`. ✅ Owner proof 2026-09-28: marked Game & Watch
"Banana" favourite, rebooted, still a favourite.

## Status — the System AND Genre rows are REALISTIC RENDERS (2026-09-28, DEPLOYED to card 1, not yet seen by the owner on the handheld)

Later the same day the 20 genre pictures followed: REDRAWN from their approved pixel pictures
(`icons/gen/_pixel/`), never re-described, so every object the owner approved is kept (method:
`icons/art-direction.md` § 6b). `real_tile` now pulls magenta out of every pixel, which also
cleared a purple cast from the 8 System tiles — 28 tiles pushed (sha256), safe restart,
`NRestarts=0`. Lesson: `areas/gaming/vintage/r36h/memory/20260928-c-genre-icons-redrawn-from-pixel-art.md`.

The eight System-row pictures (`assets/tiles/section-*.png`) are realistic renders in the look of
the console pictures, replacing the pixel art (owner ask: fit the app and its skins). New objects
for four: performance = rev counter, files = three floppies, device = generic wide handheld,
emulators = cartridge in an adapter. `icons/icons.py` builds them through its realistic path
(`realistic()`, `REAL_STYLE`, `real_tile`); no program code changed on the device. Deployed per
file (8 tiles, `console.py put-many`, sha256), `RowStack.sh --save` + restart, `NRestarts=0`. The
previous tiles are git HEAD. Run record: `archives/gaming-records/rowstack-build/realistic-icons-20260928/_index.md`; lesson:
`areas/gaming/vintage/r36h/memory/20260928-c-system-row-icons-are-realistic-renders.md`.

## Status — the loading screen is THE RACE (2026-09-28, DEPLOYED to card 1, not yet seen by the owner on the handheld)

The spinning cassette is replaced by four cartoon runners on a scrolling course (owner-approved on
the PC: *"love it"*), FULL SCREEN since a same-day follow-up (the trial was a 360x240 window; every
number in `icons/loading_scene.py` was scaled up, landscape strip now 2904x480). `ui_theme.draw_loading` composes each frame from the clock through
`loading_blits`, from `assets/loading-land.png` + `assets/loading-runners.png` + `assets/loading-scene.json`
(built by `icons/icons.py scene`). `ASSETS` = those two pictures. Self-checks: every blit in bounds
over a full strip width; every runner cycles all poses; the app's loading-drive tests record frames
per present. `make_deploy.py` now ships `.json` at the assets root. Deployed per file (`ui_theme.py`,
`app.py`, three assets; sha256), device selftest OK, safe restart, `NRestarts=0`. Pre-deploy copies:
`archives/gaming-records/rowstack-build/loading-scene-20260928/device-backup/`. Record: `archives/gaming-records/rowstack-build/loading-scene-20260928/_index.md`;
lesson: `areas/gaming/vintage/r36h/memory/20260928-c-the-loading-screen-is-a-race.md`.

## Status — 60 classic-character collection pictures (2026-09-27/28, DEPLOYED to card 1, not yet seen by the owner in the picker)

A collection's picture picker offers `rows.PICKABLE_ICONS` = the 20 object marks + `CHARACTER_ICONS`
(30 characters x `-play` / `-toy`), in pages of 20 (`ui_popups.ICON_PAGE`); the D-pad flows across
pages, L1/R1 jump one, the footer names the page. `app.py --selftest` checks R1/L1 paging. Tiles:
`assets/tiles/collection-<char>-<play|toy>.png`, built by `icons/icons.py` with `character_edge`.
Deployed per file with `console.py put-many` (3 `.py` + 60 tiles, sha256), device selftest OK,
`RowStack.sh --save` then restart, `NRestarts=0`; tiles re-pushed 09-28 after the owner reverted a
painted outline. Pre-deploy device `app.py`: `archives/gaming-records/rowstack-build/character-icons-20260927/device-backup/`. Run
record: `archives/gaming-records/rowstack-build/character-icons-20260927/_index.md`; lesson:
`areas/gaming/vintage/r36h/memory/20260927-c-classic-character-collection-pictures.md`.

## Status — the owner-dictated cosmetic pass BUILT: System row, Device card, Themes, Library, Start menu, loading cassette, selection outline (2026-09-15 night → 09-16, DEPLOYED to card 1 and OWNER-CONFIRMED on the handheld)

Run: `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/` — **COMPLETE**. `requirements.md` §§ 1-8 and §§ 20-28 are
built; §§ 27 and 28 are the record of the owner's live device-driven rulings that night, dictated
while he held the console. The "⚠ OWED, NOT BUILT" block further down this file describes this run
before it was built — it is history now, not work. Owner, on the handheld: "I have checked and it
looks good."

**Live on the console:**

| Surface | What it is now |
|---|---|
| System row | Network · Performance · Screen and sound · Themes · Emulators · Library · Files · Device |
| Device card | An in-program **"About this console"** pop-up reading the real mount points, memory, temperature and Ubuntu+kernel (no battery); screen rows moved to Screen and sound; "Reset an emulator" moved to Emulators; the settings-backup rows, the raw tool list and the tool-tidying row DELETED; `Set device model` last |
| Emulator picker | A opens a list; ● marks the one in force; "default" marks the default; the default is listed first |
| Every settings value row | **A opens its list AND ←/→ still steps it** |
| Look card | Renamed **Themes**; "While it starts up" deleted |
| Network card | "Manage Wi-Fi" |
| Library card | Six renames, including `Boot from last game` |
| Bluetooth | Both rows DELETED — this console has no radio, no service and no stack |
| Both console lists | Ordered by **USAGE** (distinct games played, `playcount > 0`), unplayed consoles alphabetical below |
| Start menu | No Picture show row (Select alone opens it); the two stick rows show their value in a right-hand column; power rows read `Restart Row Stack` · `Restart console` · `Shut down console` |
| Loading screen | **The spinning cassette alone** — no panel, no ring, no caption, no bar. 12 cells, 4 columns, 90 ms |
| Manage collections | **One ordinary card, NO BOX in either state.** Selected = a crisp opaque outline tracing the artwork's own silhouette, in the colour the skin CHANGES to on selection |
| Header band | Item name removed, title centred; inner screens titled; overlay screens no longer repeat "Row Stack"; the "Opens its own screen" and "Changes here" chips deleted ("Asks first" KEPT) |
| Games list | A **Played** filter (Any / Yes / No); unselected-card wash softened 140 → 60 |
| Skins | 11 kept; ten deleted and recovered into `skins/_rejected/` as counter-examples |
| Artwork | Pokémon Mini and Famicom Disk System pictures made from the owner's OWN photographs, via a NEW tracked third source `assets/console-art-owner/` |
| Lists | Hold UP/DOWN auto-repeats everywhere (0.40 s, then 0.07 s) |

**Fixed at the cause, not cosmetically:**

- **A press now carries WHICH button it was** (`PRESS_A`). A and RIGHT were previously
  indistinguishable, which is why a value row could have A-opens-a-list or ←/→-steps-it but never
  both. Now every settings value row has both.
- **The loading cassette actually turns.** `tick_loading` is one throttled repaint; `settings.apply`
  runs its subprocess on a worker thread via `settings._pump`, so the 25-120 s settings waits animate
  instead of freezing.
- **The deploy manifest listed assets-root files by a hard-coded name tuple** while subfolders were
  enumerated — so any NEW top-level asset was invisible to a deploy. Fixed at the cause.

⚠ **`Restart Row Stack` runs `RowStack.sh --save` FIRST, and the prefix is load-bearing.** A
`systemctl restart` does NOT reach the exit path that applies staged edits: the apply block is gated
on EmulationStation running — which it is not, since the standalone boot — and the cgroup is
SIGTERMed. Without the prefix, pending collection and settings edits sit unsaved across the restart.

⚠ **←/→ deliberately NEVER auto-repeat.** Sideways applies instantly, and Front light colour restarts
the console — a held key would restart it repeatedly.

⚠ This USAGE ordering of both console lists **SUPERSEDES ruling D1** (alphabetical).

### PROVEN vs UNPROVEN

**PROVEN:** everything in this block is deployed to card 1, every self-check passes ON THE DEVICE, and
the owner confirmed it by eye on the handheld.

**UNPROVEN:** nothing here is measured beyond that — no timing, memory or endurance numbers for the
cassette repaint, the worker-thread settings apply, or the usage-ordered lists; no second-machine or
second-card run; and the owner's confirmation is a look, not a row-by-row press of every renamed,
moved or deleted row.

### ⚠ Traps — do not rediscover these

1. **A red check is not broken code.** `ui_gpage.py` failed its own selftest and was reported as
   "abandoned broken work", which blocked a deploy. The FEATURE was correct; the CHECK was written
   against the v7 descriptions layout while the library had already moved to v8 per-system files.
   Read what a failing check asserts before believing what it says about the code.
2. **A colour-mod MULTIPLIES.** Colouring artwork multiplies the skin's colour by the artwork's own
   dark pixels, so a dark picture eats the cue. That is why three rounds of "the palette says it
   matches" produced an invisible selection. Outlines are built from a thresholded white MASK
   (`ui_rows.tile_mask`), never from a colour-mod.
3. **A soft halo is not a border.** `blit_halo` is a shade for photographic art; `blit_outline` is the
   crisp selection primitive. Three failed rounds tuned the wrong one.
4. **Card 1 is 98 % full, and remote access dies on every boot.** Check free space before writing, and
   expect to re-enable remote access from the Network card after each start.

## Status — Tailscale: a second remote-access route on the Network card (2026-09-16, DEPLOYED and device-verified, NOT owner-proven)

The owner travels with the handheld and runs agents on a cloud box that stays home. Remote access
(SSH) only ever reached the console from the SAME Wi-Fi — a property of every home and hotel network,
not of the console. Tailscale is the second route. Owner's ask: install it, put it on the Network card
with an on/off switch, and word the two so it is obvious which to reach for.

**Two rows added, mirroring the shape the SSH pair already has** (a switch for the connection, a
separate row for the credential — which is exactly what the owner asked for):

| Row | Type | Owns |
|---|---|---|
| `Tailscale` | switch | starts/stops the daemon, connects/disconnects |
| `Tailscale account` | app → `./Tools/Network/Tailscale.sh` | the address, sign in, sign out |

**Files changed:** `settings.py` only (the rows, `_tailscale_state` / `_read_tailscale` /
`tailscale_signed_in` / `_apply_tailscale`, the `read_state` branch, `_SWITCHES`, two selftest cases)
plus a NEW device script tracked at `../bulk/config/roms/tools/Network/Tailscale.sh`. No other module
touched.

**Three traps this build exists around — all three are live rules, not history:**

1. ⚠⚠ **`tailscale up` BLOCKS FOREVER while signed out**, waiting for a browser this screen does not
   have. `_apply_tailscale` starts the daemon, THEN checks `tailscale_signed_in()`, and refuses with
   words. Without that order the switch freezes Row Stack for the whole apply timeout.
2. ⚠⚠ **Tailscale is installed on the owner's Windows desktop too**, so this file's usual off-device
   safety does not hold: `nmcli` and `systemctl` do not exist there, but `tailscale` does. Without the
   `/opt/system` guard in `_tailscale_state` the handheld's row reported the DESKTOP's connection.
   Caught on the PC before deploy; a selftest asserts it. **Any future row backed by a program that
   also runs on Windows needs the same guard** — "the command does not exist off-device" is no longer
   a safe assumption.
3. ⚠ **A switch with no `path`** (this is the first) draws no "Replaces:" line and is applied entirely
   by its function. A new selftest asserts every switch is either in `_SWITCHES` or declares a script —
   a switch with neither is a dead row that looks like one merely refusing.

**Gates passed.** PC: `app.py --selftest`, `rows.py`, `settings.py --selftest`, and
`ast.parse(feature_version=(3,7))` for the console's Python 3.7.5. Device: `app.py --selftest` OK,
`bash -n Tailscale.sh` OK, all seven Network rows reading real state, Row Stack restarted with
`NRestarts=0` and an empty `app.log`. Both files `put-many`'d LF-normalised, sha256 verified, and
md5-compared against the vault afterwards — identical.

⚠ **NOT OWNER-PROVEN. Nobody has pressed either row.** The account script's whole sign-in path — link
fetch, dialog, connected read-back — has NEVER RUN, because the console has never signed in. Device
facts (paths, memory cost, per-boot rule, sign-in command): `../reference/connecting-to-tailscale.md`.
Entry: `areas/gaming/vintage/r36h/memory/20260916-c-tailscale-reaches-the-console-from-any-network.md`.

⚠⚠ **Two defects found AFTER that deploy, by source research (same day) — fixed, and DEPLOYED to
the console the same day (~11:45)**:

1. The switch ran a bare `tailscale up` when the sign-in state was UNREADABLE (`None`). Tailscale
   accepts a bare `up` only on a signed-in console. `_apply_tailscale` now refuses on `None` too
   ("Could not read Tailscale - try again"); a new settings selftest case pins all three states.
2. The sign-in screen ran `tailscale up --hostname=r36h`. On a signed-out console Tailscale refuses an
   `up` that leaves out a saved setting, and under `sudo` the saved `--operator=ark` counts as missing.
   `Tailscale.sh` now runs `tailscale up --hostname=r36h --operator=ark --accept-dns=false`.

Gates after the fix: PC `settings.py --selftest`, `app.py --selftest`, `rows.py`, the Python 3.7 parse
and `bash -n Tailscale.sh` all OK. Device, after the second deploy: `app.py --selftest` and
`settings.py --selftest` OK, `bash -n` OK, Row Stack restarted `NRestarts=0` with an empty `app.log`,
md5 of both files equal to the vault. Still NOT owner-proven: the sign-in has never been run. Entry:
`areas/gaming/vintage/r36h/memory/20260916-i-tailscale-up-refuses-unless-every-saved-setting-is-typed.md`.

## Status — "Load only the list you entered": per-console cache, index v7 → v9 (2026-09-15 late night, DEPLOYED and OWNER-PROVEN on all three)

Run: `archives/gaming-records/rowstack-build/rowstack-slices-20260915/`. Three deploys, each proven live on the console over SSH.

1. **Per-(console, genre) slices, v7 → v8.** `index.json` is now a 40 KB skeleton; the records live
   one file per (console, genre) under `data/slices/`, descriptions one file per console under
   `data/descs/`. 640 slice files on the card, 24 MB of `data/` total — one copy serves both the
   console pages and the genre pages.
2. **Write-through cache + flag index, v8 → v9.** Row Stack updates its own cache when it writes a
   play, instead of re-reading the console afterwards (device: 1,680 ms → 64 ms). The skeleton
   carries, per console, which games are favourites and which are played, built in the same pass as
   the counts beside them — so Favorites and Last played open only those games' files.
3. **The save moved to the END of the game.** `App.launch` runs `RowStack.sh --save` — the same shell
   function the start-up net and the power rows use — right after the game exits, behind the "Saving
   your game…" picture, `Popen` + a 50 ms repaint/drain loop, its own 75 s cap. `RowStack.sh`'s save
   at start STAYS as the safety net for a crash, a flat battery or a kill mid-game.

**Device numbers, before → after (measured over SSH):**

| | before | after |
|---|---|---|
| open a console | ~890 ms | **90 ms** |
| open a genre (Platformer) | ~890 ms | **243 ms** |
| Favorites (216) / Last played (66) | ~890 ms | **405 / 219 ms** |
| All games, Health, reports (full read) | ~890 ms | **1,942 ms — the one regression, owner-accepted** |
| start, nothing played | 4,411 / 4,407 / 4,377 ms | **3,975 / 4,017 / 3,987 ms** |
| start right after a game | 7,304 ms | **~4,000 ms** (the 1.72 s save now runs at game end) |
| catching the cache up after a play | 1,680 ms | **64 ms** |

**Correctness gate**, twice (v8 and v9): all 47 consoles, all 27 genres and all 77 landing-screen
numbers identical to a fresh `library.scan` of the card. ⚠ A console's slice read returns its games
grouped by genre rather than scan order; every screen sorts before drawing, so this is invisible —
verified as sets plus record-for-record equality.

**Left.** All games / Health / reports still pay the full read (1.9 s, owner-accepted). Favorites /
Last played COUNTS still lag a staged star by one launch (the LIST is right — overlaid). `App.franchises`
still full-reads. Durable facts, the write-through mechanism and the deploy traps found along the way:
`../reference/row-stack.md`. Memory entry:
`areas/gaming/vintage/r36h/memory/20260915-c-row-stack-reads-only-the-list-you-entered.md`.

The consoles carousel redesign (`archives/gaming-records/rowstack-build/system-view-redesign/design.md`, mockup `archives/gaming-records/rowstack-build/system-view-redesign/mockup.html` v22, owner-accepted 2026-09-13)
built as a full-screen Python + PySDL2 program for the R36H. **Started 2026-09-13 as a COPY of JSM**
(`../jsm/`, copied whole, `__pycache__` excluded). JSM itself is never edited and nothing
in JSM points here — treat the JSM folder as git history. This copy diverges freely and will replace JSM.

Owner rulings 2026-09-13 (this build): Python + PySDL2 (JSM's runtime); launched from the Tools menu
first (`RowStack.sh`, returns to EmulationStation on exit; ES replacement at boot is a later step);
everything in the mockup, switches included; no over-engineering — first console test as soon as it runs.

## ⚠ Trap — moving Row Stack's data while Row Stack is RUNNING crashes it

Seen for real on 2026-09-15: the owner had Row Stack open on the console while its data was being
moved out of JSM's folder. The running process still held the OLD `--data` path, so its next write
died:

```
library.load_marks -> _atomic_write_json -> tempfile.mkstemp(dir=...)
FileNotFoundError: '/roms/tools/JSM/.tmp-jayslib-....json'
```
and the app exited 1. **Nothing was lost** — the files had already been moved and verified, and
`marks.json`, `prefs.json` and all 10 reports were confirmed intact afterwards. But the owner saw the
program fall over.

**Before moving, renaming or deleting anything Row Stack reads, check nothing is running:**
`pgrep -af '[a]pp.py'`. A file move is invisible to a process that already resolved its paths.

## ~~⚠ OWED, NOT BUILT~~ — ✅ BUILT 2026-09-16. History, not work

⚠ **This block described the cosmetic pass BEFORE it was built, and its heading is kept struck
through rather than deleted so nobody hunts for a section that "went missing".** The run is CLOSED:
§§ 1-8 and 20-28 are built, deployed to card 1, self-tested on the device and owner-confirmed. The
live account is the top status block of this file. **Do not take work from here.**

The sentence below is still true for one reason only — the requirements remain the record of ~66
owner rulings (D1-D66) behind what is on the device today, several of which supersede each other
(⚠ **D1 and § 8 are VOID** — see the top block). Read it before changing a surface it settled; never
as a queue.

A full set of ruled requirements exists at
`docs/cosmetics-requirements.md`. **Read it before any menu, header or Device-card
work** — changing one of those surfaces without it means building something the owner has already
ruled against.

It covers the Emulators, Look/Themes, Network and Library cards, the header band, a skin contrast
fault, an ordering standard for every menu, the Device card rebuilt around an in-program info pop-up,
and the Start menu’s screen saver KEPT and repurposed as the **Picture show** — pixel artwork in a loop, opened by the Select button — and its Sleep row deleted. **Rulings D1-D10 and D30-D47 are settled;
only § 8 (the small spinning loading picture) is still open with the owner.**

⚠ The file was written by TWO sessions at once from the same dictation, so its section numbers jump:
§§ 1-8 are one thread, §§ 20-22 the other. **The HANDOFF block immediately above § 20 is the cold
start for building it** — device access, what was verified on the console, the declared gaps, and what
was already tried and rejected.

⚠ § 20 R20.7 knowingly OVERRIDES an owner ruling in
`archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/plan.md`. It is not a regression; the reason is in R20.7.

## Status — EmulationStation's per-game speed imported (2026-09-15 late night, DEPLOYED and OWNER-PROVEN)

Owner ruling: import EmulationStation's per-game speed faithfully, option (a) — Row Stack applies the
SPEED part of `perfmax`/`perfnorm` itself, WITHOUT their ~2 s loading picture at game start and exit
and WITHOUT their `.asoundrc` audio-config swap. Uses the SAME `es_settings.cfg` keys EmulationStation
already uses, so nothing about existing speed choices changes meaning.

| File | Change |
|---|---|
| `settings.py` | `GlobalPerformanceGovernor` (row "Speed in games") and per-`<system>.governor` (folder "Speed per console") read/write; `game_governor()` reads a STAGED pick first, then live; "Same as all games" removes the per-console key |
| `app.py` (`launch`) | `set_speed(governor)` right before the emulator, `set_speed("ondemand")` right after — never raises |
| `library.py` | supplies the resolved per-game governor to `launch` |
| `es_collections.py` | `_set_setting(value=None)` removes a key (was already true; documented as part of this import) |
| `ui_rows.py` | comment updated where the "Graphics behaviour" row used to sit |

Rulings: "Graphics behaviour" row REMOVED (game speed already sets the graphics chip; launch would
undo a manual pick). "Speed in games" no longer writes the live governor directly — it only sets the
staged default. The two speed-LIMIT rows are untouched (perfmax never touches `max_freq`). Values:
powersave / ondemand / performance; live values at write time were global powersave, n64 performance.

Reviewed: `archives/gaming-records/rowstack-build/rowstack-speed-import-20260915/out/review.md` — PASS, two LOW findings fixed
(`out/fix.md`).

✅ **DEPLOYED to card 1** (`out/deploy.md`): all 5 files md5-equal console↔vault, device selftests
pass, service restarted and running, no `Traceback`. Pre-change copies on the PC (never on the card):
`out/card1-backups-before-speed/`. A first attempt was BLOCKED at SSH ("console unreachable" — remote
access was off right after the owner played a game); he re-enabled it from Row Stack's Network card.

✅ **OWNER-PROVEN, measured live over SSH while the owner played:**

| Moment | processor governor / speed | graphics | memory |
|---|---|---|---|
| N64 game running (AeroGauge, parallel_n64) | `performance` — 1,512,000 kHz (top speed) | `performance` | `performance` |
| SNES game running (7th Saga, snes9x) | `userspace` — pinned 1,008,000 kHz | `userspace` | `userspace` |
| back at the menu | `ondemand` | `simple_ondemand` | `dmc_ondemand` |

Exactly what EmulationStation's `perfmax`/`perfnorm` did, minus their loading picture and `.asoundrc`
swap. ⚠ At rest BEFORE the first game the governor is `interactive` (the ArkOS boot default); the
restore writes `ondemand`, so after the first game it stays `ondemand` — same as EmulationStation,
not a regression.

**One defect found during the proof, fixed the same session:** Row Stack's own diagnostics never
reached `app.log` while it ran (retroarch's own output did). Cause: the console's Python 3.7.5 block-
buffers `stderr` to a file (4 KB); 3.9 made it line-buffered. Fixed at the cause: `main()` now calls
`sys.stderr.reconfigure(line_buffering=True)` in a `try/except AttributeError`. Deployed on its own
(md5 `6cc431ee423f601ab0648fbc8afacd6f`, device selftest OK, service restarted, no `Traceback`).

Disclosed, NOT fixed: ArkOS Quick Mode's resume reads a speed record perfmax writes to
`/dev/shm/*.state`; Row Stack does not write it. Quick Mode is OFF, so this does not fire today.

## Status — Row Stack IS the front-end: NO EXIT; saves at start and at Turn off / Restart; power rows in the Start menu; the unicorn through boot (2026-09-15 late night, DEPLOYED)

Part of the standalone boot change — design and owner rulings: `archives/gaming-records/rowstack-build/rowstack-standalone-20260915/d-boot-change-design.md`
§§ 3, 5. **Built and self-tested on the PC; the console was unreachable, so nothing below is on card 1.**

| File | Change |
|---|---|
| `ui_popups.py`, `app.py` | The Start menu's **Exit Row Stack row is gone** (owner: "the console boots on Row Stack and stops on Row Stack"); the main loop's `== "exit"` checks and the selftest's Exit steps went with it. Leaving is the System row's Turn off / Restart |
| `RowStack.sh` | `save_staged` writes `collections-pending.json` BEFORE every start and on `RowStack.sh --save`, only while EmulationStation is NOT running, as ark, capped at 60 s. The after-exit stop/apply/start block now runs only when EmulationStation IS running (Row Stack opened from BaRT option 1's EmulationStation) |
| `settings.py` | Turn off / Restart run `/roms/tools/RowStack.sh --save` before `systemctl poweroff/reboot` (owner ruling b). Sleep unchanged |
| `es_collections.py` | `apply()` settles the pending file BEFORE any `script` op runs — a script restarting the service this apply now runs inside would otherwise replay forever at every start. New selftest; proven to FAIL on the old order |
| `ui_popups.py`, `ui_rows.py`, `settings.py` | Nine on-screen texts that said "when you exit" now say "saved when you turn off or restart" |

| `settings.py`, `ui_popups.py`, `ui_rows.py`, `app.py` | **Turn off / Restart / Sleep moved from the Device card to the Start menu** (owner, same night: "shutdown, restart and sleep should be in the start button, not in the device menu" — supersedes R13's place for them). One list, `settings.POWER_ITEMS`; the menu raises the SAME Yes/No confirm the System row uses — `ui_rows.handle_pending_confirm` now serves both (⚠ not `handle_confirm`: that name is the delete round's, in `ui_rounds.py`). Selftest drives No-by-default, B-cancels, Yes-runs-the-command. PC shots: rows menu, games-page menu, confirm — all fit. ⚠ The games page of an OWN collection gets 8 rows (Surprise, Edit collection, 2 sticks, saver, 3 power) and its controls list then shows 6 of 8 lines — computed, not rendered (the PC has no own collection) |

| `app.py`, `RowStack.sh` | **The unicorn splash through boot:** `app.py` runs `plymouth quit` right before `init_sdl()` (the splash's quit units are masked on the console); `RowStack.sh` no longer echoes "Starting Row Stack...". Owner-seen: unicorn → Row Stack's loading page with no black gap |

✅ **ALL OF THE ABOVE IS DEPLOYED to card 1** and md5-equal to the vault (no-Exit batch ~16:10; power rows ~17:00; splash
~18:10), device selftests pass, owner-proven by restarts. Backups of the replaced files are on the PC, NOT on the card
(card 1 is full — see the trap below): `archives/gaming-records/rowstack-build/rowstack-standalone-20260915/out/card1-rowstack-backups-20260915/`.

⚠⚠ **Card 1 is 100 % full; the `/roms` reserve is 100 MB.** 390 KB of on-card deploy backups pushed it under the
then-1 GiB reserve and Row Stack could not create its log — three crashes, BaRT. Check `df -B1 /mnt/sd1_internal`
before writing to the card (`areas/gaming/vintage/r36h/memory/20260915-i-card-1-under-the-union-reserve-stopped-row-stack-starting.md`).

⚠ **`pgrep -x emulationstation` can NEVER match** — the kernel's process name holds 15 characters and the name
has 16. Use `pidof emulationstation`. ✅ PROVEN on the device 2026-09-15: `pidof` found it, `pgrep -x` did not.
⚠ Pre-existing, seen in the confirm shot: `_draw_section_confirm` draws "A choose · B cancel" at the panel's bottom
edge, half outside it, for a four-line description — the panel height formula leaves no room for that line.
⚠ **Deploy only together with, or after, the boot change is live** (`device-scripts/boot_change.py`): on
today's EmulationStation boot, a Row Stack with no Exit can only be left with Turn off / Restart.
⚠ The physical power button still skips the save — the edits then wait for the next start (by design).

## Status — ✅ OWNER-VERIFIED ON THE CONSOLE (2026-09-15 night). Read this block first.

**The owner has used it: "works, now the app is much much faster."** That is the first hands-on
confirmation of any of 2026-09-15's work, and it ends the "nobody has pressed a button" caveat that
every block below this one carries.

⚠ **Be precise about what that confirms.** He confirmed **the app launching, running, and being
much faster**. He did NOT press every row changed that day. Still unpressed, and still to be judged
by his hands:

- the three press-and-answer rows that replaced the "Which handheld this is" picker;
- the ten rows whose failed checks now draw `?` instead of a confident `Off`;
- the "working…" message on Brightness / Volume / Sound / the two speed limits;
- the blanked screen's behaviour after a game (quit a game that ran over 3 minutes — the screen
  must still be lit);
- the Emulators card naming real emulators instead of `?`.

**What is deployed and device-proven** (selftests + scripted probes, card 1 md5-identical to the
vault): everything in the three status blocks below this one. The backups of every file replaced
that day sit beside them as `*.bak-bugsweep-20260915`, `*.bak-followups-20260915` and
`*.bak-summary-20260915`.

**THE NEXT JOB, already ruled by the owner:** per-list slices — entering one console reads only that
console's records. The task in `../r36h-tasks.md` carries the measured slice sizes, the call sites,
the traps and the four approaches already tried and rejected. It is the last big speed item: a
launch with nothing changed is now 4.4 s, but **the first launch after playing a game is still
7.3 s** because the 18 MB rewrite is untouched.

⚠ **NOT COMMITTED TO GIT.** 548 files in this tree were modified by other sessions; any commit must
be scoped with `git commit -- <path>` and each file diffed first.

## Status — the artwork set finished: 48 pictures reference-made, all 52 rebuilt through a fixed keyer, DEPLOYED (2026-09-15 night)

**48 of the 52 pictures are now made with style references** — all 20 genres, 22 of 24 collections
(`played` and `skull` ARE the references), and 6 of 8 System sections (`themes` and `screen_sound`
keep their originals). Subjects changed along the way are recorded on their rows in
`icons/subjects.md`; the run is `archives/gaming-records/rowstack-build/icon-reference-test-20260915/_index.md`.

**The keyer was fixed after the owner reviewed the collections** — *"the borders are bad"*: the
chroma pass took any pink or lavender (54,674 px out of the gem's facets) and nothing removed the
magenta bleed sitting on dark edges (*"sparkles"*). `icons.py` now takes only near-pure magenta and
runs `clear_key_spill`, which judges a tinted edge pixel against the object colour INSIDE it, so
purple objects keep their edges and thin parts are never eroded. The per-icon `--despeckle` is gone.
Record: `areas/gaming/vintage/r36h/memory/20260915-i-the-keyer-ate-purple-and-left-sparkles-on-every-dark-edge.md`.

**ALL 52 tiles were rebuilt through the fixed keyer and the 49 that changed are on card 1** — md5
matches the vault for every one, `python3 app.py --selftest` → `selftest OK` on the handheld, `menu/`
and the 21 skins intact. ⚠ Row Stack shows new tiles only after it restarts (Start › Restart), and
the owner has not yet seen this set on the device.

## Status — 28 pictures regenerated with style references (2026-09-15 night, DEPLOYED to card 1)

Owner test: his fully-liked tiles sent to the image model as style references — `collection-played`
(clock) and `collection-skull`, joined by `genre-sports` and `collection-favorites` for the last
batch. He adopted 28 results: **all 20 genres**, collections `moon` and `favorites`, and six System
sections `emulators`, `network`, `performance`, `library`, `files`, `device`. Pushed per file in three
batches to `/mnt/sd1_internal/tools/RowStack/assets/tiles/`; md5 matches the vault for all 28; `python3
app.py --selftest` → `selftest OK` on the handheld after each batch; `menu/` and the 21 skins intact.
`icons.py build` gained opt-in `--despeckle` (dark magenta JPEG bleed on a dark edge; `racing` uses it).
⚠ Not restarted: Row Stack shows new tiles only after it restarts (Start › Restart). **The owner has
not yet seen them on the device.** Record: `archives/gaming-records/rowstack-build/icon-reference-test-20260915/_index.md`; method
notes: `icons/art-direction.md` § 2d.


**`summary.json` (4,276 bytes) in `data/` holds the landing screen's finished numbers** — count per
genre, count per console, favourites, played, the total, and how many games each collection still
has. `App.index` is now a lazy property over the single reader `App._load_records()`; `load()` no
longer parses the 8.13 MB index at launch, and `rows_data()` never touches the records at all.

| | Before | After |
|---|---|---|
| Launch, nothing changed | 5167 / 5163 / 5116 ms | **4411 / 4407 / 4377 ms** |
| Landing screen reads the records | every launch | **never** |
| Reading the summary instead | — | 0.044 s |

⚠ **Staleness is COMPUTED, never assumed.** The summary carries a stamp of everything its numbers
came from: `index.json`'s size and mtime, EVERY system's `gamelist.xml` mtime, every collection file
and the pending-ops file. Any mismatch, a missing or unreadable file, a wrong version or a wrong
shape → rebuild from the full index. **The only way a wrong number reaches a card is a stale summary
being believed, so every uncertainty resolves to a rebuild.** Proven on the owner's real 15,588
games: 78 of 78 numbers equal the records (`library.py --selftest` 99 → 117 checks).

⚠ **Take the stamp AFTER loading the records, never before** — loading them can rewrite
`index.json`, which changes the size and mtime the stamp is built from. The first build had it
backwards and wrote a summary that was stale on arrival, so the next launch rebuilt it again
(measured: 8005 ms then 4456 ms). Fixed; it settles in ONE launch now (7304, then 4377).

⚠ **NOT fixed, and it is the owner's real complaint:** the first launch after playing a game is
**7304 ms**, because `load_index` still rewrites all 8.13 MB + 10 MB when one gamelist moves. Owner
has ruled the next stage: **per-list slices** — entering one console reads only that console's
records (biggest console measured at 0.115 s; median 4 ms; biggest genre ~143 ms), which also
reduces that rewrite to the one console's slice. Both groupings stored is 15.64 MB of derived cache
against 42.3 GB free. Call sites for it: ONE console `ui_rows.py:304`, ONE genre `ui_rows.py:307`,
flags `ui_rows.py:381/384/391`; genuinely all records `app.py:704/863/1089`, `ui_reports.py:69/87`,
`ui_rounds.py:90/102`, `health.py:135`. ⚠ `ui_health.py:290` calls `library.load_index` directly and
is the one reader outside the new seam — route it through `App._load_records` or the seam is not
single.

✅ **OWNER-VERIFIED** — see the top status block for exactly what that covers. ⚠ Artwork and fonts were MEASURED and are
not the cost — see `archives/gaming-records/rowstack-build/rowstack-followups-20260915/startup-attribution.md` before optimising
anything here.

## Status — the follow-up batch and the first startup cut, DEPLOYED (2026-09-15 evening, card 1)

Owner ruled the whole sweep in one sitting and asked for all of it, below-bar items included. Run
record: `archives/gaming-records/rowstack-build/rowstack-followups-20260915/`. Four seats, one file each so they could not collide.

| Fixed | Where |
|---|---|
| "Which handheld this is" is a FOLDER of three press-and-answer rows, not a staged picker that waited on a button nobody could press | `settings.py` — and this closes rule 1's only violation |
| A row whose check FAILED said "Off". Exit 0 = on, exit 1 = a real off, anything else = "?" — and the five systemd rows key on the WORD systemctl prints, because `is-enabled` exits 1 for both "disabled" and "not installed" so no exit-code rule could ever have worked | `settings.py` `_read_spec` / `_unit_read` |
| Brightness/Volume/Sound/speed rows froze the picture for up to 120 s saying nothing | `ui_rows.py` — via the new `settings.blocks()`, because `stage` alone is NOT the test (the 39 Emulators rows carry no `stage` key and return instantly) |
| The busy screen presented ONE frame and could land on an unshown buffer | `App.draw_busy` — the root fix, so the five other callers in ui_gpage/ui_health/ui_rounds/ui_reports are fixed too |
| The blanked screen repainted at 60 fps and polled `nmcli`; header poll 5 s → 15 s, paired with `_CACHE_TTL` 20 s | `app.py` `frame`/`_refresh_status_flags` + `settings._CACHE_TTL` |
| Collection picker drew past the bottom of the screen; a latent `TypeError` in the home-screen draw | `ui_rows.py` |
| `app.py --selftest` never ran `ui_rows._selftest()` — every check in the file that draws the main screen was outside the project's own gate | `app.py` |

**Startup: 5749/5742/5815 ms → 5167/5163/5116 ms** (three runs each, `--shot`, same command), from
deleting a `settings.refresh_themes()` call on the landing screen whose only justification — "the
Themes card reads 0 items until entered" — is contradicted six lines below it, because a System
card shows no count at all. Cards are refreshed when one is OPENED, the only moment their items are
read. **And the loading picture now paints as soon as SDL is up (~2 s) instead of the owner facing a
black panel for the whole wait.**

⚠ **`--shot` CANNOT measure that early frame**: `shoot()` (`app.py`) calls `init_sdl`/`load`/
`enter_rows`/draw directly and never enters `run()`. Use it as the total-load regression gate only;
the early frame is proven by launching normally and watching.

⚠⚠ **The real 10-15 s is NOT in that 5.1 s and is NOT fixed.** `library.load_index` rewrites the
WHOLE `index.json` (8.13 MB — 1.01 s just to re-serialise, measured) and `descs.json` (10 MB)
whenever one console's `gamelist.xml` mtime moved — and Row Stack writes `<playcount>`/`<lastplayed>`
into a gamelist on every game it launches, so **the first launch after playing anything pays it**.
Task filed in `r36h-tasks.md` with the two approaches already measured and rejected.

⚠ **THREE findings of the morning sweep were disproven on the device** and must not be re-fixed:
`sd_merge` reads correctly, `ArkOS Dual SD Manager.sh` does not half-run, and adding `gptokeyb` to
`launch_script` would be HARMFUL. See `archives/gaming-records/rowstack-build/rowstack-bugsweep-20260915/findings.md` § 3b.

✅ **The owner has since used the app and confirmed it runs and is much faster** (top block); the individual rows below remain unpressed. Everything above is a
selftest or a scripted probe.

⚠ **Two things deliberately NOT done, both owner decisions:** the Device card no longer shows the
handheld model without opening the folder (restoring it means letting a `folder` row display a
state, which no folder does — a new convention), and "Every tool on the card" still lists Row
Stack's own launcher.

## Status — the settings-queue bugs FIXED and DEPLOYED (2026-09-15, card 1, owner has not pressed a button)

The owner reported that changing **Look › While it starts up › "Game start screen"** did nothing on
screen, and that leaving Row Stack afterwards put EmulationStation into a nonstop restart loop.
One chain, four defects — run record and the full sweep: `archives/gaming-records/rowstack-build/rowstack-bugsweep-20260915/findings.md`.

| Fixed | Where | Proof |
|---|---|---|
| A settings row queued a NEW change on every press (14 in one sitting) | `es_collections.stage()` — ops now keyed by `row` | device probe: 14 alternating presses → **0** queued ops; one real press → **1** |
| Each queued change ran a stock script ending in `systemctl restart emulationstation`, inside Row Stack's own stop/apply/start | `settings._either()` strips that line | on-device: every one of the 8 stock scripts these rows run loses exactly 1 line, keeps 0 ES-restart lines, and still `bash -n` parses; `Enable Quick Mode.sh`'s 9 generated `echo "sudo systemctl …"` lines survive untouched |
| The row never showed the value just picked (4 more rows shared this) | `settings._pending_row_op()` + `read_state` overlay | device probe: row reads back the staged value immediately |
| ←/→ on a value picker walked past the danger/confirm gate | `ui_rows.handle_section` → `_activate_section_item(item, direction)` | `app.py --selftest` on the device |
| The idle clock ran through a game, so quitting one longer than 3 min dropped him on a blank screen; and nothing restored the backlight on the way out | new `App.wake()`, called on input, after a game, after a Tools script, and in `run()`'s `finally` | `app.py --selftest` on the device |
| Deleting a collection and re-creating it under the same name destroyed the new file; renaming A→B→A destroyed A | `_delete_names(ops, after)` — `replay`'s end state is now the only authority | `es_collections.py --selftest`, two new cases |
| One skipped `setting` kept the WHOLE queue, replaying already-run scripts forever | `apply()` keeps only the skipped settings, via the new single writer `_rewrite_pending()` | `es_collections.py --selftest`, new case |
| All 39 Emulators rows drew "?" and the first press jumped to option 2 | `default_index` on the row + `_read_setting_index` | `settings.py --selftest` (the old test asserted the defect; corrected) |
| The "Game start screen" row itself | REMOVED (owner ruling) — see the perfmax correction below | — |

**Card 1 and the vault are md5-identical** for `settings.py`, `es_collections.py`, `ui_rows.py`,
`app.py` and `RowStack.sh`; `app.py`, `settings.py`, `es_collections.py` and `library.py` (99/99)
selftests all pass ON the device. Backups of the five replaced files are beside them as
`*.bak-bugsweep-20260915`.

✅ **The owner has since used the app** (top block); these individual rows remain unpressed. Everything above is a selftest
or a scripted probe, which this program's history says is not the same as used.

⚠ **`RowStack.sh` lines 23-24 were prose with no leading `#`** — bash ran them as commands on every
single launch. Fixed. `bash -n` passes either way, which is why nothing caught it.

## Status — JSM RETIRED, data moved, the layer cleanup DEPLOYED (2026-09-15, on card 1)

**JSM is deleted from the console** (owner ruling R16) and Row Stack now keeps its own data.

| Done on the device | Verified |
|---|---|
| `settings.py` + `RowStack.sh` deployed | md5 equal to the vault; `__pycache__` cleared |
| Row Stack's 8 data items moved `tools/JSM/` → `tools/RowStack/data/` | every item size-checked before and after; same-filesystem rename, proven by comparing `st_dev` |
| JSM's Tools-menu entry removed from `/opt/system/gamelist.xml` | `<game>` blocks balanced 60/60; string `JSM` now appears **0** times; Row Stack's entry intact |
| `tools/JSM/` and `tools/JSM.sh` deleted | both gone; `menu/`, `skins/`, `data/` all intact |
| `app.py --selftest` ON the device, after the deletion | `selftest OK` |
| Row Stack reads the moved data | **15,588 games, 47 systems, 2 marks** from `/mnt/sd1_internal/tools/RowStack/data`; owner presets (`L3: tag:delete`, `R3: favorites`) and all 10 Health reports survived |

⚠ **Write to `/mnt/sd1_internal/...`, NEVER `/roms/...`, for anything that creates a file.** `/roms`
is the mergerfs union and card 1 is full against `minfreespace=1G`, so a new file silently lands on
CARD 2. The retirement runbook originally said `/roms/` throughout; using it would have put Row
Stack's index on the other card. Same reason the move was a rename and not an 18 MB copy.

⚠ **The move plan's file list was incomplete and the "STOP if you see something unlisted" step is
what caught it** — `fixes.jsonl` (read by the PC CLI) and a backup of the owner's marks were both
missing from it and would have been deleted with JSM.

⚠ **Deliberately NOT deployed: `rows.py`.** The vault's copy differs from the card's, but that is
another session's uncommitted work, not this one's. Same partial-deploy discipline the artwork run
used.

✅ **Pre-existing defect found AND FIXED 2026-09-15:** `game-library rowstack-sync --ssh` could not run —
it did `import console` with `SCRIPTS` pointing at `library/scripts/`, but `console.py` lives at
`r36h/scripts/`. Byte-identical in the committed version, so it broke when the vintage tree was
reorganised, not with the rename. Fixed by loading `console.py` from its real location **by explicit
file path** rather than by inserting a folder onto the import path — the old approach silently
searched two places and is exactly how this hid for a session; the new one names the exact path it
looked at when the file is missing.

**This gave the end-to-end proof the move otherwise lacked:** `game-library rowstack-sync --ssh` now reads
`deletions.jsonl` and `fixes.jsonl` OFF THE LIVE CONSOLE at their new location — 1 delete round, 1
Health fix round, 51 rows hidden. **The PC and the console agree on the new path.** `game-library
selftest` 393/393 before and after.

⚠ A cross-hub dependency is now explicit in that file: the library hub's tool reaches into the r36h
device hub for `console.py`. That is the honest shape of it — duplicating the module into the library
hub would break the "extend, never re-invent" rule — but it is a real coupling, so **a future move of
`console.py` must update `CONSOLE_PY` in `verbs/rowstack_sync.py`.**

**The card and the vault now agree** on `app.py`, `settings.py`, `ui_rows.py`, `library.py` and
`RowStack.sh`. ⚠ **The owner still has not pressed a button on any of this session's work.**

## Status — the EmulationStation layer taken OUT of the System row (2026-09-14, vault only)

Owner ruling **R15** (`docs/live/start-menu-rulings.md`): **nothing whose only
effect is inside EmulationStation belongs in Row Stack**, because that program is being replaced.
The test for every row: *would this still change anything if EmulationStation were deleted?*
**Emulator and core choices STAY** — the emulators are separate programs and outlive it.

Two seats classified all ~67 rows (`archives/gaming-records/rowstack-build/rowstack-start-menu-20260914/emulationstation-layer-scan.md`,
which holds the verdict and evidence for every row, not just the removed ones).

**Removed — five rows:** `Power saving` (EmulationStation's own idle throttling) · `Menu style` ·
`Remember per style` · `Loading picture` (all three skinned or saved EmulationStation's own screens)
· `Redo menu buttons` (deleted EmulationStation's button map; Row Stack reads the controller directly
and never opens that file).

**Renamed:** the Look card's folder is now **"While it starts up"** — losing three of its six items
made "Console menus" untrue (ruling 7). It holds `Picture at power-on`, `Game start screen`,
`Video at power-on`.

**Rewired:** `Speed in games` writes `/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor`
directly, the same way `Graphics behaviour` already writes the GPU's. It no longer stores anything in
EmulationStation's config, so it survives.

⚠ **The two trap cases, because they look identical and answer oppositely:**
`Picture at power-on` is the **Plymouth OS boot splash** and STAYS. `Loading picture` was
**EmulationStation's own loading logo** and WENT. **Judge a row by what it writes, never by its name.**

⚠ **Not EmulationStation's, though they look it — all confirmed STAYING:** `Forget what you played`
(clears `lastplayed`/`playcount`, which **Row Stack itself writes and sorts by**), `Which card for
games` (mounts a physical card; also rewrites `es_systems.cfg`, which Row Stack reads directly),
`Game start screen` (swaps the `perfmax`/`perfnorm` launch shim), `Video at power-on` (a systemd boot
video), and the whole Emulators card.

⚠ **Four rows have never been audited by any run** and were left alone rather than guessed at:
`Join a Wi-Fi network`, `SSH password` (named `Change remote password` until 2026-09-16), `File browser`, `File browser 2`. The commands that
settle them are in the scan document.

⚠ **A selftest coupling was fixed at the cause.** Four assertions used the `Power saving` MENU row as
their subject for the `es_settings.cfg` staging path, so removing that row broke them. They now use a
local fixture row — same coverage, no dependence on a menu row existing. **Do not re-couple a test to
a row's existence.**

⚠⚠ **THE CARD IS BEHIND THE VAULT.** Card 1 was deployed BEFORE this cleanup, so it still shows all
five removed rows and the old folder name. **The next deploy must carry `settings.py`.** Remote
Services was off at the time of writing.

⚠⚠ **OPEN, and the likely explanation has now been RULED OUT — a real performance gap.**
`library.py` strips `sudo perfmax %GOVERNOR% %ROM%;`, `sudo perfnorm` and `nice -n -19` out of every
launch command (`library.py:588-590, 793-795`). EmulationStation runs all three; **Row Stack runs
none of them**, so a game started from Row Stack gets ordinary scheduling priority and none of
`perfmax`'s CPU/GPU/DMC boost.

**No reason is documented anywhere in this repo.** The obvious theory was that the priority raise
needs privileges Row Stack's launch path does not have — **measured on the device 2026-09-15 and
that is FALSE**: `nice -n -19 true` returns 0 both as root and as `ark` through the exact wrapper
Row Stack launches with (`sudo -n -u ark bash -lc`). So permissions are not the reason.

⚠⚠ **CORRECTION 2026-09-15: "none of perfmax's CPU/GPU/DMC boost" is BACKWARDS on this console,
and it is the premise the ruling below rests on.** `perfmax` is handed `%GOVERNOR%`, which is
EmulationStation's `GlobalPerformanceGovernor`, and that is set to **`powersave`** here (owner
ruling 2026-09-12, kept for battery life). `perfmax`'s `powersave` branch does not boost anything —
it switches the CPU, GPU and DMC to the `userspace` governor and PINS them, the CPU to
`usr_cpu_speed = 1008000` (1.008 GHz), **below** the 1512000 the chip already runs at. Restoring
`perfmax` as-is would therefore make Row Stack launches **slower**, not faster. Read
`/usr/local/bin/perfmax` lines 62-81 before ruling on this.

**Two further things ride on the same strip, and both are silently not happening today:**
- the owner's own `powersave` ruling reaches the chip through **nothing but `perfmax`**, so no game
  launched from Row Stack honours it;
- `n64.governor = performance`, the console's only per-system override, is read by `perfmax` alone
  and is dead on every Row Stack launch.

**And a third: `perfmax` is the only thing on this console that paints the game-start picture**
(lines 22-56 — the ascii/pic/video/gif modes the stock `Set Launchimage to ….sh` scripts switch
between by swapping `perfmax` itself). That is why the "Game start screen" row was REMOVED from the
Look card on 2026-09-15 (owner ruling): from Row Stack it could not change anything, whichever of
the three the owner picked, while its own text promised it would. Restoring the picture means
teaching Row Stack's launch path to paint it — not putting the row back.

The remaining likely cause is `%GOVERNOR%`: Row Stack had no value to substitute for it, so rather
than emit a broken token the whole `perfmax` call was dropped — and `perfnorm` with it, since
restoring without boosting is pointless.

⚠ **This is NOT a mechanical fix and was deliberately left alone.** Restoring `perfmax`/`perfnorm`
interacts with the Performance card's own rows: `perfmax` would override the owner's chosen
`Processor speed limit` and `Graphics speed limit` for the duration of a game, and `perfnorm` would
reset afterwards. That is arguably what those stock scripts are FOR, but it is a design decision and
it changes every game launch. **Needs an owner ruling and a before/after measurement on the device.**
`nice -n -19` alone is the smaller, more separable half.

## Status — the START menu absorbed (2026-09-14 NIGHT, DEPLOYED to card 1, nobody has pressed a button)

EmulationStation's own START menu is now inside the System row, which is **eight cards**. Run and
every owner ruling: `docs/live/start-menu-rulings.md`.
⚠⚠ **That page and `docs/menu-absorb-rulings.md` must BOTH be read before
adding, removing or wording anything in the System row** — the newer one overrides the older in two
places (R12 replaces the six-card limit; R9 reverses half of R2).

**What shipped:** a **Screen and sound** card (brightness / volume / speaker-headphone output, five
steps each); an **Emulators** card (per-console only, one row per console that has BOTH a real choice
and games); an idle timer that **dims at 60 s and turns the backlight fully off at 180 s**, waking on
any button and restoring the exact prior brightness; a **confirm step** before any flagged row acts;
and **Turn off / Restart / Sleep** at the end of the Device card.

**Deployed to card 1 over SSH — four files, per-file, never the tarball:**

| Pushed | Verified |
|---|---|
| `app.py`, `settings.py`, `ui_rows.py`, `library.py` | sha256 on upload, then md5 equal to the vault for all four; `__pycache__` cleared |
| — | On the device: `app.py --selftest` OK, `library.py` **99/99**, `settings.py` OK, `es_collections` OK, `prefs` OK, `labels` OK, `rows` OK |
| — | `menu/`, `skins/` (21) and `assets/tiles/` (156) all intact afterwards; carousel entry present; EmulationStation `NRestarts=0` |

The card's previous four files are backed up **on the card** at
`/mnt/sd1_internal/tools/RowStack/.bak-startmenu-20260914/`.

**Proven ON THE DEVICE (not just self-tested):** the Emulators card builds **38 rows** from the real
`es_systems.cfg` and the real index, ordered by the owner's own favourites — psx, n64, snes, gba,
psp, dreamcast, neogeo, gbc, cps2, nes. Screen and sound reads live state (Brightness `Low` = 32 of
160, Volume `Quiet` = 34 %, Sound output `Speaker and headphones`). The brightness round trip
32 → 8 → 32 restored exactly. The three power rows carry `confirm`, not `danger`.

⚠ **A defect that ONLY the device could find, and it is the lesson of this deploy.** `settings.py`'s
selftest asserted `/etc/emulationstation/es_systems.cfg` does not exist — true on the PC, false on the
handheld — so it passed on the PC and **failed on the device**. Fixed by forcing `JSM_ES_SYSTEMS` to
a path that cannot exist, so the "no config → no rows" contract is tested the same way on both.
**A selftest must CONTROL the condition it checks, never assert an ambient fact about the machine** —
SPEC's own deploy step runs these on the handheld.

⚠ **`_load_index_from_disk()` is TEST-ONLY; do not use it to verify this card.** It defaults to
`settings._app_dir()`, which resolves to `<program folder>/data` (fixed 2026-09-14 — the DATA move
below made this correct; before the move `_app_dir()` returned the program folder itself while DATA
lived in an unrelated folder, `/roms/tools/JSM/`, so the helper silently degraded the Emulators
card to all 65 systems in alphabetical order). Production is correct regardless because
`ui_rows.py` passes `app.py`'s already-loaded `self.index`, never this helper.

⚠ **Deliberately NOT deployed: the artwork.** `assets/tiles/` was untouched — the card keeps its
156 tiles from the artwork run. **The vault holds only 112**, so the card is AHEAD by 44 files;
a future whole-folder deploy from the vault would not carry them. Left alone, not reconciled.

**The one-time performance tune (R4) was applied in the same visit**, with EmulationStation stopped,
backup at `/home/ark/.emulationstation/es_settings.cfg.bak-perftune-20260914`:
`OptimizeVRAM`, `OptimizeVideo` and `ThreadedLoading` set to **true**; **`MaxVRAM` stays 150** (897 MB
RAM with no swap and no ZRAM — raising it trades a smoother carousel for a game killed at launch) and
`LogLevel` stays `disabled`. Reasons: that run's `read-first.md` § The one-time performance tune.

⚠ **UNVERIFIED and this is the whole gap: the owner has not pressed a single button on any of it.**
Watch first: the brightness rungs (8 / 32 / 64 / 112 / 160 — only 32 is a measured value), the idle
timings (60 s / 180 s, untried against real use), and whether the dim level 8 is still readable
rather than effectively off. Those three live at `settings.IDLE_DIM_SECONDS`,
`IDLE_BLANK_SECONDS` and `IDLE_DIM_BRIGHTNESS` — **no menu row was added for them on purpose.**

## Status — edges: chroma background + image-to-image (2026-09-15, BUILT, NOT YET DEPLOYED)

**DEPLOYED to card 1** (2026-09-15): 52 tiles, sampled md5s match the vault byte-for-byte,
`python3 app.py --selftest` → `selftest OK` on the handheld.

**The owner rejected the edges**: black borders on some tiles, white halos on others. Three causes,
two of them mine:

1. **My prompt asked for a white border.** When black outlines were banned I added *"keep a LIGHT
   RIM where the object meets the background"* — and the model obeyed on 10 of 52. Deleted.
2. **My converter left a halo.** The fringe erosion was capped at 6 source pixels against a
   measured 9–20 px anti-aliased transition, so the halo survived the ~11x downscale as a visible
   rim. Where it did bite it stripped the light transition and exposed dark pixels — which is how
   tiles that had NO border gained a black one.
3. **The source background was inconsistent** — the model used white sometimes and near-black
   other times, and on a dark background a dark object EDGE cannot be told from the background. An
   audit measured every tile: all HALO and ERODED cases sat on near-black, all white-background
   tiles were clean.

**The fix: a MAGENTA chroma background** (`STYLE`). Nothing in an object is magenta, so the fill can
be generous without tunnelling. Measured on one icon, near-black vs magenta: edge-vs-interior
0.07/0.35 (a ring) became 0.50/0.47 (clean).

⚠ **Owner ruling: keep the APPROVED artwork.** The 30 tiles regenerated when outlines were banned
were NEW pictures he had not approved. The originals were parked at `icons/gen/_alt-<key>-outlined/`
and RESTORED, then converted with `icons.py rekey` — image-to-image, which re-renders the existing
picture onto magenta without reinventing it. Owner: *"take the original image that I approved."*

⚠ **`rekey` does NOT remove a black outline** — it was asked to and kept every one across 30 tiles.
A FRESH generation obeys "no outline"; image-to-image does not. So outlines come off in the
converter (`strip_outline`), guarded to skip genuinely dark objects.

⚠ **`strip_outline` is depth 2, deliberately.** Depth 6 clears a thick keyline (the crown's gap went
0.70 → 0.08) but SPECKLES textured art — the asteroid, the maze and the catapult came back pitted.
**A shallow strip that leaves some keylines beats a deep one that damages the artwork.** Roughly 16
tiles still measure a dark edge; some are legitimate shading, some are residual keyline.

⚠ **Background is sampled from the WHOLE BORDER, not the corners**, plus a CHROMA PASS that clears
strongly-magenta pixels anywhere. A model sometimes frames a magenta field in white: corner
sampling then keyed the white and left a magenta rectangle behind the object (`fighting`), and
magenta showed through a frame's gaps (`strategy`).

⚠ **`fighting` refused magenta twice** and is keyed on white. Its gloves are red, so white keys
cleanly — but it is the one tile not on the chroma background.

## Status — the artwork method REPLACED: generated pixel art (2026-09-15, System row DEPLOYED)

⚠⚠ **Everything below this section about how icons are MADE is history.** Four hand-drawing idioms
were built and rejected by the owner; then an image model appeared in the roster and produced a
better set in eight calls. Owner ruling: *"this generation will become the method."*

**The whole icon pipeline is now `rowstack/icons/`** — open `icons/CLAUDE.md` before touching any
picture. One tool, `icons.py`, four verbs (`list`, `prompt`, `gen`, `build`). The prompt is a
`STYLE` constant identical for all 52 icons plus that key's subject sentence from `subjects.md`.

**DELETED on the owner's instruction:** the 43 hand-drawn SVGs, every rejected-idiom experiment,
and the two superseded tools (`render.py`, `fromgen.py`). Their record is one memory entry:
`areas/gaming/vintage/r36h/memory/20260915-c-rowstack-icons-generated-not-drawn.md`.

**Deployed to card 1 over SSH — the 8 System row pictures**, generated and converted: tile hashes
match the vault byte-for-byte, `python3 app.py --selftest` → `selftest OK` on the handheld.

⚠ **Tiles are now 232 x 154**, not 300 x 200 — exactly what the card draws, so nothing is resampled.

⚠ **`icons.py gen` is a PAID image call.** One per icon, never a speculative retry.

⚠ **NO OUTLINES — owner ruling 2026-09-15, after the first full set was on the device.** Owner:
*"some images have a black border, some do not… I would rather all of them not have one; the console
pictures don't have one, the depth is achieved through shading."* `STYLE` now forbids any outline,
keyline or contour and asks for a LIGHT RIM at the object's edge instead. Measured before the
change: 30 of 52 had a dark border; all 30 were regenerated, and the three the detector still flags
(`played`, `heart`, `dice`) are false positives — their dark edges are the object's own shaded side.
⚠ This trades away what guaranteed a silhouette on a near-black skin, so **every picture is now
checked on a dark AND a light card**; the three tested before the other 27 were spent held on both.

**`performance` and `puzzle` were the last two owed and are now done** (2026-09-15, after the
owner topped up the Google credits — the pair had been blocked on
`429 RESOURCE_EXHAUSTED: prepayment credits are depleted`). **All 52 pictures are now made to the
final rules: the artwork standard, no outlines, and the corrected converter.**

⚠ **The border detector cannot tell a keyline from a black OBJECT.** `performance` (a black
expansion module), `played` (a brass clock), `heart` and `dice` all measure as "bordered" and are
not — their dark edges are the object's own shaded side. Judge a flagged picture by looking at it
on a near-black AND a near-white card, never by the number alone; `performance` was checked that
way and holds on both.

⚠ **Converter defect found and fixed 2026-09-15** (`icons/icons.py`): background keying used ONE
tolerance for two opposite jobs. Loose enough to remove the halo, it tunnelled through pale object
parts and hollowed out `sword` (steel blades) and `simulation` (terracotta pot); tight enough not
to tunnel, it left a white fringe on everything. Now a TIGHT flood fill plus a BOUNDED fringe
erosion a few pixels deep. ⚠ The halo only became obvious after outlines were banned — the dark
outline had been absorbing the anti-aliased transition.

**ALL 52 PICTURES ARE NOW GENERATED AND DEPLOYED** (2026-09-15). 20 genres + 24 collections +
8 System sections, pushed over SSH in one archive: sampled md5s match the vault byte-for-byte and
`python3 app.py --selftest` → `selftest OK` on the handheld. The owner approved every row on screen
before the push.

Subjects that changed during the owner's review, each after seeing it on the device: `explore`
(key → treasure chest), `fighting` (arcade stick → boxing gloves, which removes the row's last
game controller), `strategy` (tank → siege catapult), `brawlers` (baseball bat → spiked club),
`platformer` (brick stack → pogo stick, because the stack read as the Rubik's cube), `3d-shooters`
(thin side-on gun → angled and foreshortened), `board-cards` (one flat domino → two, one upright),
`pinball` (a lone flipper → the whole playfield), `network` (telephone → satellite dish — the
GENERATED dish was accepted where two hand-drawn ones were rejected). Every replaced version is
kept under `icons/gen/_alt-*/`.

⚠ **Dead tiles remain on the card and in the vault**: 52 `*__acc.png` two-ink masks from the
retired skin-inked system, and 17 `collection-*.png` for keys nothing references any more. Nothing
loads them — `FLAT_TILE_PREFIXES` is empty and the keys are gone from `rows.py`. Removing them is
an owner decision, not agent cleanup.

## Status — the card artwork rebuilt (2026-09-14 NIGHT, DEPLOYED to card 1, nobody has pressed a button)

**All 50 genre, collection and System pictures are now full-colour rendered objects** drawn to match
the EpicNoir console renders, replacing the flat two-ink pictograms. Owner-approved from a six-piece
drawn test photographed in the real screen on three skins. Everything about this artwork — the
proven art direction, what each picture depicts, the SVG sources and the renderer — lives in
`icons/`; **open `icons/CLAUDE.md` before touching any picture.**

**Deployed to card 1 over SSH**, minimal push, verified on the device:

| Pushed | Verified |
|---|---|
| `rows.py` | md5 matches the vault; `rows selftest OK` on the device; device reports `FLAT_TILE_PREFIXES = ()` |
| 50 tile PNGs (940 KB tar, extracted over `assets/tiles/`) | tile count 150 → 156; sampled `genre-pinball.png` and `collection-skull.png` md5 match the vault byte-for-byte |
| — | `python3 app.py --selftest` → `selftest OK` on the handheld, `__pycache__` cleared |

⚠ **`FLAT_TILE_PREFIXES` is now EMPTY and must stay that way.** It used to name the three prefixes
whose tiles the skin colour-modded. Full-colour art multiplied by one skin colour becomes a flat
silhouette — the same reason `console-*` was always exempt.

⚠ **Six collection keys were RENAMED** (`hourglass`→`cassette`, `gamepad`→`sword`, `alien`→`ufo`,
`rocket`→`castle`, `key`→`clover`, `leaf`→`sunglasses`), each for a stated collision. A custom
collection saved against a retired key silently falls back to the default bookmark.

⚠ **This deploy was DELIBERATELY PARTIAL and that was correct.** At deploy time the vault also held
other sessions' undeployed changes to `ui_rows.py`, `settings.py`, `app.py` and `library.py`; none
were pushed. The artwork needs only `rows.py` plus the pictures, and the card's `ui_rows.py` draws a
non-flat tile through the same path the console renders already use.

⚠ **The section below ("card standardisation") is STALE where it says the card is BEHIND the vault
on `rows.py`/`ui_rows.py`/`settings.py`/`ui_theme.py` and must not be part-deployed.** Measured on
the device 2026-09-14 night: the card already had 150 tiles including the 52 accent masks and a
`ui_rows.py` that uses `is_flat_tile`, and its `ui_theme.py` md5 equals the vault's. A later session
had deployed that work. Read this section for the card's present state.

### Round 2 — the owner reviewed it on the device and 15 pictures changed (same night, DEPLOYED)

The owner looked at all 50 on the handheld and rejected eleven, then found more. **The governing
rule is now `icons/art-direction.md` § 3b, ONE IDEA PER PICTURE** — owner's words, *"sometimes less
is more"*, with the qualifier *"I'm not saying a lower quality icon, I'm saying less things."*

Subjects replaced: `platformer` (pogo stick → coiled spring), `sports` (whistle → basketball and
hoop), `light-gun` (orange pistol → shooting-gallery duck target), `music-dance` (metronomes → the
vinyl records, moved off `themes`), `themes` (records → paint-chip fan deck), `favorites` (plain
star → star medal on a ribbon), `library` (clamshell case → four fanned cartridges), `network`
(dish redrawn far simpler). Simplified in place: `explore`, `maze-single-screen`, `puzzle`,
`2d-shooters`, `played`. Rejected versions are kept at `icons/src/alt/`.

⚠⚠ **The System row has EIGHT sections, not six.** `screen_sound` and `emulators` were added by the
start-menu run and **had no picture at all** — found by the owner on the device, not by any check.
Root cause: the icon tool had the six section names typed into it. `icons/icons.py` now READS
`settings.SECTIONS`, so a new section surfaces as a refused key instead of silently never being
drawn. ⚠ Anyone adding a section still has to draw its picture.

⚠ **Owner-ruled exception to straight-on elevation:** `network`'s dish is drawn from the side/
diagonal, because head-on a dish is a circle and says nothing. That exception is written into
`icons/art-direction.md` § 4 and applies only where the straight-on view destroys the subject.

**Deployed to card 1 over SSH, verified:** 52 tiles extracted, section tiles 6 → 8, four sampled
md5s match the vault byte-for-byte, `python3 app.py --selftest` → `selftest OK` on the device,
`__pycache__` cleared. `rows.py` was NOT re-pushed — it did not change in this round.

⚠ **Still unruled, flagged as weak and NOT redrawn:** `compilation-misc` (three independent agents
called it unsolvable), the `lightning` and `clover` badges, and — agent's own assessment after the
redraw — `platformer` (the spring reads a little like a barbell), `2d-shooters` (the plane lost its
propeller and edges toward submarine) and `emulators` (same horizontal-module family as
`performance`, split only by palette). Do not redraw these unprompted; the owner is reviewing.

⚠ **UNVERIFIED: nobody has looked at round 2 on the handheld.** Every judgement is a PC render.
This program's whole artwork history says that is not proof.

⚠ **Not deleted, on purpose:** 16 orphaned tiles remain in the vault and on the card — the six
renamed badges' old files plus `collection-remove` and `collection-new`, and their eight `__acc`
masks. Nothing loads them. Removal is an owner decision, not agent cleanup.

## Status — the Options menu absorbed (2026-09-14 NIGHT, DEPLOYED to card 1, nobody has pressed a button)

⚠⚠ **BEFORE adding, removing or wording ANYTHING in the System row, read
`docs/menu-absorb-rulings.md`.** It is the owner's own judgement on what
belongs in Row Stack and how it must read, in his words, with what each ruling implies for cases he
has never been asked about, plus the catalogue of settings still not surfaced and the three row types
this program does not have yet. Everything else in this section is recoverable from git; that is not.

Run: `archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/` — `owner-rulings.md` first, `plan.md` is the card
layout, `schema.md` the item contract three seats built against, `out/` the five device audits.

**What it is.** The whole EmulationStation Options menu — `Tools/`, `Advanced/`, `DeviceType/` — is
now reachable inside the System row. 58 stock entries, ~69 rows, six cards (unchanged count). No
script was rewritten; each is launched exactly as EmulationStation launches it.

**The Tools CARD is gone.** Its raw folder browser survives as ONE row, `Device → Updates and
upkeep → Every tool on the card`, built by `tools_tree()` into real nested `items` so it descends
through the same folder mechanism as everything else. It is kept deliberately: Row Stack is one
program on a handheld with no keyboard, and when it will not draw the stock menu is the only way to
fix anything. `section-tools` tile deleted; `section-device` added.

**Three rules decide a row's type** (they are the whole design, `schema.md` states them):

1. A `switch` or `choice` ONLY where a script does exactly that one thing. A stock script that opens
   its own dialog can never be driven headlessly — it would hang on a button nobody can press. Those
   stay `app` rows that SHOW their state.
2. `"stage": True` whenever the command restarts EmulationStation. Row Stack is its child, so running
   one here kills Row Stack mid-flip. Four rows do: Quick Mode, both Video Boot, the LED pair and
   Set device model (named "Which handheld this is" until 2026-09-16). They ride the detached unit that already applies collection edits —
   **`RowStack.sh` needed NO change**, only `es_collections` learning the `"script"` op.
   ⚠ **Revised 2026-09-15.** That op is now `{"op": "script", "cmd", "label", "row", "value",
   "base"}`: `row` makes a row stage ONE op however often it is pressed, and `base` (where the row
   stood at the first press) lets a press that returns it to the start CANCEL the row instead of
   queueing a second run of a self-replacing toggle. Without `row` every press APPENDED — fourteen
   in one sitting on 2026-09-15, each one an EmulationStation restart on the way out, which is the
   "EmulationStation reboots nonstop" the owner reported. Without a readable staged value the row
   also went on showing the OLD one, which is WHY he pressed fourteen times.
   ⚠ And `_either` now runs the stock script with its own `sudo systemctl restart emulationstation`
   line REMOVED (anchored `sed`, so `Enable Quick Mode.sh`'s generated `echo "sudo systemctl …"`
   lines survive verbatim): `RowStack.sh` already owns that restart, and the stock line was starting
   EmulationStation back up in the MIDDLE of the apply.
   ✅ **`device_model` was rule 1's one violation and is FIXED (owner ruling 2026-09-15).**
   "Which handheld this is" was a staged picker whose `DeviceType/*.sh` scripts open their own
   "Press A to continue" dialog, so the apply waited on a button nobody could press — up to the
   120 s timeout with EmulationStation stopped. It is now a FOLDER of three `app` rows, one per
   model: the owner presses one, the script asks its question on the console's own text screen,
   and he answers it with the buttons. The live model shows "In use" beside its name.
   ⚠ The folder itself carries no `danger` flag on purpose — the confirm gate fires on any flagged
   item, so flagging the folder would demand a confirmation just to open a list. The three rows
   inside it keep theirs.
3. Self-replacing pairs run whichever half exists (`_either`). Only one is ever on disk, and which
   one it is IS the state; a command naming a fixed half fails half the time.

**New in `settings.py`:** `_sh()` + `_read_spec()` — an item DECLARES how to read itself
(`"read"`, or `"read_any"` for "which of these files is live"), replacing the hardcoded
`wifi`/`remote` if-chain, so a new row is pure data. `_run_item_cmd()` applies or stages and reads
back. `_find_item()` resolves a key anywhere in the tree. `NAME_BUDGET = 22` with a selftest guard.

**New in `ui_rows.py`:** `_load_section_items()` descends `section_path` into a row's own `items`
(matching on `rel or key`, so disk folders and declared folders both work); `blocked_reason()` mutes
a row and refuses A with the reason; an `app` row with a state draws it instead of `Opens ›`.

**Proven ON THE DEVICE 2026-09-14.** `settings.py --selftest` and `es_collections --selftest` pass
there. All 19 rows that declare a state were read on the console and every one matched an
independent measurement: handheld model R36H, two-card merge on, front light red, DS frame on,
Wolfenstein stick on, Quick Mode off, gamma off, boot video off. Zero unreadable.
Exclusivity proven in all three states (merge on → card-switching blocked; merge off → save
matching blocked; merge unknown → neither, because an unknown state must never block).

**Owner curation, same night, all deployed.** "Opens ›" replaced by an icon — the open-elsewhere
box+arrow for a row that LEAVES Row Stack, a plain chevron for a folder that goes deeper; both are
`fill` rects, never a font glyph (`ThemeMixin.draw_open_mark`). The "Replaces: <script>" line is gone
from the description panel: a description says what a row does and when to use it, never where it
came from. Rows moved and dropped per the owner; the Wi-Fi symbol program UNINSTALLED then deleted
from the card (its service stopped, disabled, unit and updater removed — the uninstall MUST precede
the delete or whatever it installed is stranded; measured first: zero themes were patched and the
driver was not blacklisted).

**ArkManager split WITHOUT forking it** (`archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/out/s5-arkmanager.md`).
Every setting in it is a plain 1-3 line sysfs write with no dependency on the script, so they were
LIFTED, not copied out of a modified file — which is why an ArkOS update cannot leave these rows
pointing at nothing. Direct rows now: Bluetooth (its OFF uses `disable --now`; the tool's own Power
OFF used `stop` and never undid its Power ON, so Bluetooth returned at the next boot), Squeezed
memory (the tool's size picker writes a shell variable and nothing else — this computes half of RAM),
Processor speed limit, Graphics speed limit, and Graphics behaviour, which the tool never exposed at
all. ⚠ NOT surfaced on purpose: the per-core processor toggles — all four cores share ONE policy so
the choice is cosmetic, and nothing stops it offlining core 0, which hangs the console until a hard
power cycle.

⚠⚠ **Neither speed row is an overclock, and `reference/performance-levers.md` § "Never overclock the
processor" still stands.** The processor already sits at `1512000`, which IS the factory ceiling the
hardware reports; the tool reads the kernel's own table and imposes no cap of its own. These rows can
only LOWER the speed, which is why they are named "speed limit". Going beyond factory needs a
device-tree edit, which that page refuses outright.

**The apply chain is PROVEN on the device**, not merely read: a full round trip through the generic
path — `Graphics behaviour` set to Battery saving (returned `now`, sysfs read back `powersave`), then
restored to Automatic (`now`, `simple_ondemand`). Every write path was unproven before this.

⚠ **A build seat flipped `es_collections.py` to CRLF**, which turned a 148-line change into a
1031-line whole-file diff that hides the real change from any reviewer, and broke the
md5-against-the-vault check this folder's deploys rely on. Caught by that check, normalised back to
LF, redeployed. **Check line endings on any file a sub-agent wrote before deploying or committing
it** — every `.py` in this folder is LF.

⚠ **UNVERIFIED: the owner has not used it.** Rendered on the PC and state-verified on the device is
not used. ⚠ **NOT COMMITTED** — three sessions hold uncommitted work in this folder.
⚠ **`Files → Memory cards → Which card for games` ships BLOCKED on purpose** until the carousel
task lands: both stock card-switching scripts overwrite `es_systems.cfg` with a copy holding zero
Row Stack blocks (`archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/out/f-sd-mode-wipes-carousel.md`).

---

## Status — read this first (2026-09-14 LATE — Remote services could not be turned back on, FIXED, one file OWED to the card)

> Scope: this session touched **`settings.py` only** (plus one paragraph of this file). It does not
> supersede the card-standardisation block below — that work is untouched and still current.

### This session, in one line

Remote services could not be turned back ON from Row Stack after the Wi-Fi radio had been cycled in
the same session; the cause was that the step meant to wait for the network **does not wait at
all**, and it is now replaced with a real one — but the message change made after the owner's
device test is **still only in the vault, not on the card**.

### The defect, and how to reproduce it

Owner repro, in ONE Row Stack session, without leaving the app:
Wi-Fi **off** → Remote services **off** → Wi-Fi **on** → Remote services **on** → refused, and
refused for the rest of the session. Quitting and relaunching Row Stack was never tried; the owner
recovered by using the stock Tools-menu **Enable Remote Services.sh** instead, which worked.

This is the SECOND time the owner hit it. The first was earlier on 2026-09-14 and was declared
fixed; the "fix" did not work, and its selftest asserted the defect as correct behaviour (below).

### Root cause

`_apply_remote(True)` refuses to start ssh/smbd/nmbd/filebrowser unless the console has a **default
route** (a working path to the router — `ip route` shows a `default` line). Right after the radio
comes back, the route is still seconds away: the console must scan, associate, and get an address
by DHCP.

The code was supposed to wait for that. The thing it used to wait with was
`systemctl start NetworkManager-wait-online`, **which is not a wait on a running console**. That
unit runs `nm-online -s`, and `-s` waits for NetworkManager's *startup* to complete — a state this
console reaches once at boot and never leaves. So the unit returns immediately, having waited for
nothing. The sequence was therefore: check for a route (none) → "wait" (0 seconds) → check again
(still none) → refuse. Every time, for the rest of that session.

The owner's workaround succeeded for the same reason the stock script appears to work: walking to
the Tools menu took long enough that the network had connected on its own. The stock script has the
identical hole — `Enable Remote Services.sh` starts that same unit and then asks the same question.
**Do not "fix" this by copying the stock script more faithfully.**

### ⚠⚠ Why the first fix passed its own selftest while the device stayed broken

The earlier round added the `systemctl start NetworkManager-wait-online` call AND a selftest
asserting that exactly that command is what runs when there is no route. The test encoded the false
belief instead of the behaviour, so it went green on the PC while the console was still broken.
**A faked-subprocess test can only ever prove which commands were issued, never that a command does
what its name suggests.** The replacement test asserts the opposite: that the unit is *not* used as
a wait, and it fails if anyone reintroduces it as one.

### What changed — all of it in `settings.py`

| Change | Where |
|---|---|
| New `_wait_for_route(timeout=_ROUTE_WAIT)` — polls `ip route` every 0.5 s until a default route appears or the budget runs out. Carries a ⚠ docstring saying why `NetworkManager-wait-online` must never be used as a wait again. | above `_apply_wifi` |
| `_ROUTE_WAIT = 25.0` — the budget, with the observed reconnect range (~5–12 s) in the comment | same place |
| The refusal path in `_apply_remote`: the fake wait and its double route check are GONE. Now — radio definitively off → refuse instantly; otherwise wait for a route, and refuse only if it never comes. | `_apply_remote`, the `if value:` branch |
| Two DISTINCT, ACTIONABLE messages (owner ask). Radio off → `"No network - turn Wi-Fi on first"`. No route after the wait → `"Not connected yet - wait 5s and try again"`. Both were one vague message before. | same branch |
| Selftest rewritten for the above, plus a real unit test of `_wait_for_route` (returns as soon as a route appears; a spent budget answers at once without sleeping) | `_selftest`, the items B1–B6 block |
| § Decisions item 9 of this file corrected — it documented the instant refusal as intended behaviour | `SPEC.md` |

`wifi_on()` is the radio check. It returns `True`/`False`/`None`, is served from the shared 5-second
state cache, and is invalidated on every switch flip — so straight after a Wi-Fi flip it is
accurate. `None` (off-device, or `nmcli` unreadable) never refuses: it falls through to the wait.

### Verification — what is proven and what is not

- **PC:** `python settings.py --selftest` passes (run after every edit, including the last one).
- **Device, by the owner:** Remote services **does** come back on now — "it works". This proves the
  `_wait_for_route` change was running on the card when he tested it.
- ⚠ **25 seconds was NOT enough on his first attempt.** He got the no-route error once, and the very
  next press succeeded. So a real reconnect on this console can exceed 25 s.
- ⚠ **UNVERIFIED — the message change has never run on the device.** It was written *after* his test.
- ⚠ **DECLARED GAP — this session never deployed anything and does not know how `settings.py` reached
  the card.** The owner tested new behaviour on the device, so a copy happened; by whom and by what
  route is unknown here. Assume the card holds the `_wait_for_route` version WITH THE OLD MESSAGE.

### Decisions, and what was ruled out

1. **Poll `ip route` rather than hunt for a system unit that really blocks.** NetworkManager has no
   unit that waits for connectivity on a running system; `nm-online` without `-s` waits for *general
   connectivity*, a different question that needs its own timeout anyway. Polling is the smaller and
   more honest mechanism.
2. **Keep the budget at 25 s and tell the owner to retry** rather than raise it after learning 25 s
   was short. **Owner ruling**, taken when this was surfaced to him: a shorter wait plus an
   instruction beats a longer frozen screen. The flip blocks the draw thread the whole time —
   `ui_rows._activate_section_item` paints one "Turning Remote services on…" frame and then the UI
   is frozen until the call returns. Raising the budget lengthens that freeze on every failure.
3. **Two messages, not one.** The radio being off and the route not being up yet are different
   problems with different remedies, and only the first can be answered instantly.
4. **Offered and NOT built:** moving the wait onto a background thread so the screen stays live.
   Surfaced to the owner, not requested. Everything else in this file already blocks the draw thread
   the same way, so this would be a new pattern rather than a consistency fix.

### Traps for whoever takes this next

1. ⚠ **Never reintroduce `systemctl start NetworkManager-wait-online` as a wait** — see above. The
   `systemctl enable` / `disable` of that same unit IS still correct and still runs: it is a
   boot-time setting, not a wait, and dropping it would change how the console boots.
2. ⚠ **`git status` lies about this folder** (line-ending noise — trap 7 in the block below).
   `settings.py` also carried other sessions' uncommitted work at the time of this session, so
   `git diff` on it shows far more than these changes. Scope any commit with
   `git commit -- <paths>` per the vault's shared-tree rule, and check what rides along.
3. A 25-second wait means a failed enable freezes the screen for 25 seconds. That is expected, not a
   hang. Do not "fix" it by shortening the budget without replacing it with something.
4. The toast clips text at roughly 70 characters (640 px screen, `draw_toast` → `clip_text`). Both
   messages are ~40 and fit; a longer one would be silently truncated.

### Next steps

1. **Push `settings.py` to the card** — single-file copy into `tools/RowStack/`, clear the stale
   `__pycache__`, then run `python3 settings.py --selftest` on the device. This is the only thing
   OWED. Without it the console still shows the old vague wording.
2. On the device, force the failure once (enable Remote services with Wi-Fi off, then again
   immediately after switching Wi-Fi on) and confirm both new messages read correctly on the 3.5"
   panel.
3. **Commit** `settings.py` and this file, scoping the commit to those paths.
4. If the no-route message keeps appearing on a first try, the budget — not the mechanism — is what
   to revisit: `_ROUTE_WAIT` in `settings.py`.

---

## Status — card standardisation (2026-09-14 EVENING, DEPLOYED)

### This session, in one line

Every card in all four rows was made the same shape, custom collections got pickable pictures, a
rename that reaches EmulationStation and a Manage button that is the one door to changing them, and
**all of that plus everything the tuning run had queued is ON THE CARD** and passing its selftests
there. A separate session has since started work the card does NOT have — see the warning below.

### ⚠ The card carries everything in THIS section — but the vault has since moved on again

The "TUNING RUN … NOT DEPLOYED" warning further down is **superseded** — that run's work shipped in
this session's deploy, because the deploy ships the whole folder. Read this section, then that one
for what the tuning run actually changed.

⚠⚠ **A DIFFERENT session was writing this folder while this handoff was being finished** (vault
mtimes 16:18–16:21 on `settings.py`, `ui_theme.py`, and `rows.py`+`ui_rows.py` in one batch — none
of them this session's). It is converting the FLAT pictograms to a two-ink, skin-tinted scheme:
`rows.FLAT_TILE_PREFIXES` / `ACC_SUFFIX` / `is_flat_tile`, with `ui_rows` blitting `<stem>.png`
and `<stem>__acc.png` as two single-ink masks so the SKIN chooses a pictogram's colours. It has
already generated accent masks for **all 52 flat tiles, including all 26 collection marks and all
6 System pictograms this session drew** — that work was built ON this session's art, not against
it, and the combined vault state passes `rows.py` and `app.py --selftest`.

**So the card is now BEHIND the vault on:** `rows.py`, `ui_rows.py`, `settings.py`, `ui_theme.py`,
and 52 `*__acc.png` tiles (vault 150 tiles, card 98).

⚠⚠ **The card is nevertheless INTERNALLY CONSISTENT and must not be part-deployed.** It runs this
session's `ui_rows.py`, which knows nothing of accent masks, against 98 single-ink tiles — correct
together. Pushing the vault's `ui_rows.py` WITHOUT the 52 masks would silently drop the second ink
from every genre, collection and System pictogram. Deploy that work as one batch, when its own
session says it is finished — or not at all until then.

⚠⚠ **The owner's FIRST launch after this deploy pays one FULL rescan** — `INDEX_VERSION` went 6 → 7
in the tuning run and this is the deploy that carries it. A long first start is EXPECTED, not a
fault. Do not debug it.

### What changed in the program (owner ask, verbatim intent)

The owner asked to "standardise the look and feel of the card between rows". Before, Consoles and
Genres drew a picture; Collections and System drew their NAME huge in place of one (the `type_led`
card). Now there is ONE card everywhere:

| Row | The card draws |
|---|---|
| Consoles | picture · name · year · count *(unchanged)* |
| Genres | picture · name · count *(unchanged)* |
| Collections | picture · name · count — the descriptor line is GONE |
| System | picture · name ONLY — "N items · M settings" is GONE ("the number of items and settings dont work here") |

Same picture well, same type size, same positions; a row with fewer facts stops early and never
moves its name up, so the names line up down the stack. `type_led` and the `code` glyph field are
deleted from the codebase — nothing sets or reads them any more.

**Collections also gained:**

- **20 pickable pictures** (`rows.COLLECTION_ICONS`) — heart, trophy, crown, flame, hourglass,
  gamepad, dice, skull, ghost, alien, rocket, bomb, lightning, gem, coin, key, robot, paw, moon,
  leaf. Chosen to collide with NOTHING already on screen: not the 20 genre pictograms, and not the
  star / clock / grid the three built-ins use (owner: "star is already taken by favorites"). The
  owner rejected mixing the genre pictures into the picker — **20 only, purpose-drawn**.
- **A count on custom collection cards** (they had none). Counted as games actually PRESENT, not
  lines in the `.cfg` — `ui_rows.collection_counts` intersects saved paths with the index, so the
  number matches what opening it lists.
- **An editor**: Name, Picture and **Remove this collection**, on screen `colledit`. Reached THREE
  ways, all landing on the same editor: the **Manage collections** card on the row, Start over a
  collection card, and Start inside that collection's games page.
- **NO action buttons at all — ONE ordinary card** (owner ruling **D49**, 2026-09-16). The row's
  last card is **Manage collections**, built like Favorites or a custom list: a picture
  (`assets/tiles/collection-manage.png`), its name, and a line under it. **New collection**
  is no longer on the row — it is the **Add collection** row, first in the menu Manage opens.
  ⚠ **It is DRAWN differently in one respect only (owner ruling D50, same day): it has NO BOX, in
  EITHER cursor state.** No face, no edge, no radius, no wash — picture and text straight on the
  page, same slot, same size, same place, same navigation, whether the cursor is on it or not.
  **Selection is carried on the icon and its lettering instead:** under the cursor the picture's own
  silhouette wears a CRISP, OPAQUE OUTLINE 3 px thick (`ui_theme.blit_outline`, drawn from the
  picture's white silhouette mask) in the colour this skin CHANGES to when a card is selected
  (`selected_cue()`), and the name and the line under it are inked in that same colour; away from
  the cursor all three are `muted`, and the picture dims to the same half strength every unselected
  card's picture has.
  ⚠⚠ **That outline is NOT the soft `blit_halo` shade console artwork wears, and painting it with
  that shade is what failed on the device THREE TIMES** (2026-09-16: "try glass — you see nothing...
  skin — no border"). A ramp ending near 8% opacity is a shadow, not a border, and no reach or
  colour makes it one. All eleven skins rendered and the outline pixels measured at 4.94–19.37:1
  against the page: `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-halo-v4/`. Not being a card is the cue;
  `card_floats(item)` in `ui_rows.py` is the single decision — it does NOT look at selection — and
  that module's selftest runs the real `_draw_tile` against a recorder to prove this card lays down
  no surface and no wash in either state while ordinary collection cards lay down both.
  There is no setting and no variant switch.
  ⚠ **A BOX IN ANY STATE IS REJECTED — twice, by the owner, on the device.** First a 2px `tag`
  ring: several skins ring their own cards (jade's `raised` and `selected` both carry
  `["ring", "line", 1]`), so a second ring read as one more card edge — "in the collections I still
  see the whole card, not just the icon". Then an INVERTED box (no box at rest, the full `selected`
  surface under the cursor), rejected the same day: *"It's not only no box at rest, it's no box
  ALWAYS. When it's selected, I don't know, you can highlight the icon, something, but no box."*
  **Never reintroduce a ring around the CARD, a rectangular outline, an underline bar or a plate
  behind the text** — each is a box by another name. The SILHOUETTE outline above is not one of
  them: it follows the picture's shape, and it is the owner's own "you can highlight the icon,
  something, but no box". An always-floating card with NO cue at all was rejected before either of
  them, because the cursor went invisible on it: the halo, the accent lettering and the artwork
  strength are what answer that, not a box. Full reasoning, per-skin contrast numbers and renders:
  `DESIGN.md` § Managing collections,
  `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-halo-v4/` (ALL ELEVEN skins × both cursor states,
  plus the measurement); the boxless card's own earlier renders are at `gaps/manage-nobox/`.
  ⚠ **This REVERSES the owner's own "see both at the same time" ruling of 2026-09-14.** Until then
  `manage` and `new` were half-height BUTTONS sharing ONE slot, stacked so both were visible at
  once. That shared slot is what made LEFT and RIGHT move the highlight UP and DOWN on this row
  alone ("this crazy step"), and ending it is the whole point of D49 — the reversal was put to the
  owner in those terms and he accepted the cost: making a collection is three presses now, not two.
  `slot_map`, `_draw_action_tile`, `_action_sign` and `ACTION_GAP` were deleted with it.
  **Do not rebuild the stacked buttons believing you are honouring the 2026-09-14 ruling.**
  ⚠ `manage` is NOT in `rows.COLLECTION_ICONS` — that tuple is the 20 marks a player can PICK and
  its length is asserted; the artwork key is claimed in `icons/icons.py`'s `BUILTIN_COLLECTIONS`.
  The old standalone **Remove collection** button had already gone on 2026-09-14: removing is a row
  inside the editor, behind its own confirm.
- ⚠ **The Manage menu ALWAYS opens, empty or not** (D49). It used to refuse with a toast — "make
  one with New collection" — which was safe only while that was a separate button. With Add
  collection living inside the menu, a refusal would make a FIRST collection impossible to create
  from this row. With no names it shows Add collection plus an explanatory line in their place.
- **Two fixes that came out of building it**, neither asked for, both kept:
  - Removing a collection now DELETES its picture from `prefs.json` (`coll_icons`). It did not
    before: the icon stayed keyed to a name nothing owned, and would have come back on any later
    collection that happened to take the same name.
  - The pick list reads `coll_members()` (the app's cache) instead of calling
    `es_collections.current()`, which re-read the collections folder off the SD card on EVERY
    press of that button. Found by a selftest, not by inspection.
- **Settled, do not re-open** (owner, 2026-09-14): the Remove row needs A twice — once on the row
  to raise the confirm, once on the confirm. It was offered as possibly laboured on a handheld and
  the owner answered "im ok with it". Arming the row itself is NOT wanted.
- **Creation is name THEN picture**: the keyboard's OK hands to the picker and the PICKER's A is
  what stages `create`. B on the picker returns to the keyboard with the name intact, staging
  nothing.

### Deployed — what, how, and the trap in the deploy path

**Deployed 2026-09-14 evening**, 89 files / 353 KB, extracted over `tools/RowStack` (never
deleting it). Asserted after: `menu/Row Stack.rowstack` present, 21 `skins/*.json`, tiles 66 → 98.
`/tmp/rowstack.tar.gz` removed. Device data was never at risk — `RowStack.sh` keeps index, marks,
prefs and staged edits in `tools/JSM`, a different folder.

**Two single-file pushes followed it, in this order** — the card is the tarball PLUS these:

| Pushed | Why | Verified |
|---|---|---|
| `settings.py` | the dead Theme-picker removal below | `settings selftest OK` on the device, stale `.pyc` cleared |
| `assets/tiles/collection-played.png` | the Last played mark redrawn (below) | md5 matches the vault copy |
| `rows.py`, `ui_rows.py`, `ui_popups.py`, `app.py` | Remove folded into Manage (above) | `rows.py` + `app.py --selftest` OK on the device, `__pycache__` cleared |

Anything that rebuilds the full tarball from the vault carries both already — they are not patches
held only on the card.

⚠ **`console.py put` REFUSES a file near 3 MB** ("a 3 MB burst dropped it off Wi-Fi until a button
reboot", measured 2026-09-09). The full tarball is 2.8 MB and was refused. The fix is a SLIM tar:
skip `assets/tiles/console-*`, `assets/tiles/genre-*`, `assets/hero.png`, `assets/loading.png` —
2.1 MB of art the card already has and this build does not touch — which brings it to 353 KB.
✅ **The builder now lives in the vault at `make_deploy.py`, beside this file** (rescued 2026-09-15;
it had existed only in a session scratchpad, with a SOURCE PATH stale since the program moved on
2026-09-14 - so it would have failed for the next person who reached for it). It finds the program
folder from its own path and **asserts the two deploy rules, failing the build rather than producing
a wrong tarball**: `RowStack.sh` at `tools/` ROOT not inside `RowStack/`, and `menu/` / `skins/` /
`data/` never carried. It also LF-normalises `.py`/`.sh`/`.json` and pulls the six `core/` files from
`.rbtv/mirror/tech/gaming/capabilities/tools/game-library/core/`. It EXCLUDES `menu/`, `__pycache__`,
`*.md`, `assets/make_*.py`, `bench.py`, and the four device-data files (`index.json`, `marks.json`,
`prefs.json`, `collections-pending.json`).

**Verified ON the device after deploy — all 14 modules:** `library` 91/91, `health_checks` 58/58,
and `prefs` · `labels` · `clones` · `franchises` · `skins` · `es_collections` · `settings` ·
`health_fix` · `delete_round` · `reports` · `rows` · `app.py --selftest` all OK. Same sweep passes
on the PC. Frame time on the PC harness: 0.90–1.30 ms across four skins (gate is under 3).

### `settings.py` — dead Theme-picker remains REMOVED (root cause, not a patch)

`settings.py --selftest` raised `NameError: theme_item` **on the device only**. Cause: the
2026-09-14 ruling replaced ONE theme picker item (`pref: "theme"` + a `values` list, applied
through `settings.apply`) with ONE ROW PER LOOK (`type: "theme"`, applied by
`ui_rows._activate_section_item` calling `App.set_theme` directly, because the change must mutate
the live palette and clear the text cache — which `settings.py` cannot reach). Four leftovers
stayed, none reachable: `apply()`'s `pref == "theme"` branch (the string `"pref"` appears NOWHERE
else in the codebase), `_save_theme_pref()`, `saved_theme()` (no caller at all — `prefs.py` owns
the `"theme"` key, exactly as `saved_theme`'s own warning comment had asked), and the selftest
block for them, whose last line named a fixture that no longer existed. It passed on the PC
because it sat behind `if mod is None:` — true only on a bare device run.

All four deleted (42 lines), plus `import prefs`, which the deletion left unused. Replaced by one
assertion of the contract that still holds: **`apply()` must REFUSE a theme row** rather than
report a success nothing performed. Fixed file pushed to the card and its stale `.pyc` cleared;
`settings selftest OK` there now.

### The Last played mark, redrawn (owner: "the last played icon is shitty")

The first version drew a circular arrow AROUND a separate clock circle: two rings of nearly the
same size crossing each other, the clock pushed off centre to make room, and a triangle floating
loose at the end of the arc — a tangle at card size. It is now ONE ring that is also the arrow: the
clock's own rim is the arc, with a single gap at the upper left, the hands inside it, and the
arrowhead capping the arc's end. Nothing overlaps anything.

⚠ **Two things about it that a redraw must not undo**, both found by LOOKING at the render:

1. The arrow points **anticlockwise** (leftwards over the top). Clockwise reads as refresh/redo,
   which is a different idea. The arrowhead is on the arc's TOP end, not the lower one.
2. The gap sits at the upper LEFT so the arc terminates at the TOP, where the tangent is
   horizontal. With the gap at the upper right the tangent is steep and the arrowhead looks like
   it is flying off the ring — that was the second attempt, and it was rejected on sight.

Source: `assets/make_tiles.py`, `COLLECTIONS["collection-played"]`, with the reasoning in its
comment. Regenerate with `python make_tiles.py --only collection-played`. Checked at real card size
(232×155) against its two neighbours — star, clock-with-back-arrow, grid read as one set.

### UNPROVEN — nobody has pressed a button

Everything above is selftest-verified and PC-rendered. **No human has used the new UI on the
handheld.** Specifically unproven, and worth being the first things tried:

- the whole card restandardisation ON the 3.5" panel (only PC renders at 640×480 were judged);
- **picking a picture, renaming a collection, and removing one** — the destructive/write paths.
  All three are now behind the **Manage collections** card (or Start over a collection), so one
  session exercises the lot: Manage → pick → Name / Picture / Remove this collection;
- whether the 20 marks read at card size on the real screen. ⚠ On LIGHT skins (`enamel` is the
  lightest surviving one since the 2026-09-15 deletions; the note was written against Candy) the marks'
  light-grey body sits on a pale well at low contrast. The genre pictograms have had the identical
  property all along, so this is consistent, not a regression — but it now applies to two more rows.

### Traps a fresh agent will hit

1. ⚠ **The 26 new PNGs are UNTRACKED in git.** `assets/tiles/` has only the 20 genre files tracked;
   the 46 console renders were never committed either. A deploy built **from this machine** carries
   them (the builder globs the folder), but a deploy built from a fresh clone elsewhere would ship
   cards with no pictures. Commit `assets/tiles/collection-*.png` and `section-*.png` with the code.
   That set includes the REDRAWN `collection-played.png` — committing the old one would put the
   tangle back for anyone deploying from a clean clone.
2. ⚠ **This deploy carried other sessions' uncommitted work.** The folder ships whole, so alongside
   this session's six files it took the uncommitted changes then sitting in `library.py` (+192),
   `settings.py` (+313), `ui_theme.py` (+124), `ui_health.py` (+201), `health_fix.py` (+93),
   `ui_gpage.py` (+47), `reports.py`, `ui_rounds.py`, `skins.py`, `RowStack.sh`. Untested beyond
   their selftests, which all pass on the card. The owner confirmed no other agent was running.
3. ⚠ **`archives/gaming-records/rowstack-build/system-view-redesign/mockup.html` NO LONGER EXISTS.** `assets/make_tiles.py` used
   to screenshot it; it now SKIPS that pass when the file is absent and draws everything it still
   generates (6 System pictograms, 26 collection marks) in the file itself, in the genre
   pictograms' own two-colour idiom (`_I` light, `_A` mint), at 300×200. Needs Playwright +
   Chromium on the PC; **the handheld cannot regenerate any of this art.**
4. ⚠ Renaming a collection that differs only in LETTER CASE ("party" → "Party") is safe on the
   device (case-sensitive filesystem) but would lose the collection on a case-insensitive one — the
   write and the delete would be the same file. Marked with a `ponytail:` comment in
   `es_collections.py` with its upgrade path. Not reachable on the R36H.
5. ⚠ `rename_collection` must move EVERYTHING keyed on the old name or a setting silently points at
   a collection that will not exist after the next exit: the picture (`coll_icons`), R1/R2 quick
   collections and L3/R3 stick hotkeys (`presets`), and the title + lock of every screen still on
   the stack (`_retitle_collection`). Snapshots are SHALLOW copies, so the lock dict must be
   REPLACED per snapshot, never edited in place.
6. `ui_popups.menu_rows()` has a local variable named `rows`, which SHADOWS the `rows` module now
   imported at the top of that file. Nothing in that function needs the module today; anything
   added there that does will break.
7. ⚠ **`git status` in this vault LIES about this folder.** `core.autocrlf` is `true`, so many
   rowstack files show as modified with a completely EMPTY diff — line-ending noise, not work in
   progress. Measured 2026-09-14: `health.py` was flagged modified and `git diff` showed nothing at
   all, while `library.py` and `settings.py` alongside it held real changes. Check `git diff` per
   file before believing the status list, and never judge "is there uncommitted work here" from the
   `M` flags alone.
8. ✅ CLEARED 2026-09-16 (D49). The action-button stacking maths, its hard-coded halves and the
   whole action-card path are GONE — one card, one slot, everywhere. There is no third-button
   question left to answer: a new entry on this row is an ordinary card like any other.
9. ✅ CLEARED 2026-09-16 (D49): `_draw_tile`'s dead action-card branch was deleted with
   `_draw_action_tile` itself. Still open: `_index.md` calls `bench.py` an "on-device performance
   probe"; it is a PC harness.

### Where the work lives

`rows.py` (card data + `COLLECTION_ICONS` + `collection_tile`), `ui_rows.py` (`collection_counts`,
the one card in `_draw_tile`, System items), `ui_popups.py` (`editable_collection`,
`rename_collection`, `_retitle_collection`, `enter_colledit`/`handle_colledit`/`draw_colledit`,
`enter_icons`/`handle_icons`/`draw_icons`, `create_collection`, `set_collection_icon`,
`draw_behind`), `es_collections.py` (the `collection_rename` op), `prefs.py` (`coll_icons`),
`app.py` (the `colledit` + `icons` screens in both dispatches, `self.coll_icons`),
`assets/make_tiles.py` (`SECTIONS`, `ICONS`, `--slim`-able output). The Start menu's control help
is keyed by screen in `ui_popups.HELP`: `rows:remove_pick` and `rows:remove_confirm` are gone and
`rows:manage_pick` replaced them. Design rules in `DESIGN.md`
§ 3 ("One card, four rows", "Collection marks"); the data and op contracts in this file under
§ rows.py and § Collections and favourites.

### Next steps

1. **Use it on the handheld** and look at the four rows — that is the only open question on the
   look.
2. Try **rename, picture-pick and remove** on a real collection — the Manage button is the door
   for all three — then exit Row Stack so
   EmulationStation restarts and applies them. Confirm the renamed collection appears under its new
   name in EmulationStation itself.
3. **Commit** the code and the new PNGs together (trap 1), scoping the commit with
   `git commit -- <paths>` per the vault's shared-tree rule.

---

## Status — the tuning run and before (2026-09-14, after the owner said "it works")

### TUNING RUN — the last thing that happened (2026-09-14 afternoon). ⚠⚠ NOT DEPLOYED

⚠⚠ **SUPERSEDED 2026-09-14 evening — this run IS on the card now.** It shipped in the
standardisation deploy (see the section above; the deploy ships the whole folder, so this run's
files went with it) and the full selftest sweep passes ON the device. The warning as written was:
"NOTHING from this run is on the card. The card is BEHIND the vault" — no longer true. What stays
true is the measurement caveat: every seat in that run was forbidden the device (no SSH, no
`../scripts/console.py`, no network), so **every figure below is PC-measured or PC-scaled, never
device-measured** — that has NOT changed, and none of those figures has been confirmed on the
handheld even now.
⚠ The full rescan this run's `INDEX_VERSION` 6 → 7 forces (item 13) is still OWED: it fires on the
owner's first launch after the evening deploy.

The run is `archives/gaming-records/rowstack-build/rowstack-tune-20260914/`: owner rulings and build order in `read-first.md` (now `docs/live/tuning-rulings.md`),
the consolidated triage in `TRIAGE.md`, one report per seat in `out/`. Six read-only
investigations, then three build waves.

**What it changed:**

| What | Where it is written up |
|---|---|
| **Start+Select is GONE everywhere** (owner ruling 3). It was never one press: the FIRST of the two ran its screen's ordinary Start action — on the keyboard that COMMITTED the typed value to disk. The Start menu is the only exit | `out/exit-loading.md` § a; `out/impl-app.md` A8 |
| **B cancels a running Health scan and a running fix round** — a cancelled scan writes nothing at all, a cancelled fix round stops only where stopping is safe. The keyboard gained a fifth action key, **EXIT**, which leaves without saving | `out/impl-wave2.md` W3, W4; `out/impl-wave3.md` X2; item 11b below |
| **The Start menu gained a Screen saver row** — Row Stack's OWN saver (owner ruling 4), because EmulationStation's cannot be reached from here | `out/rows-chrome.md` § b; `out/impl-wave2.md` W2 |
| **The top-buttons strip now draws on all four rows**, each showing its own entries' labels (owner ruling 1). The static caption line is deleted | `out/impl-rows.md` C1; `DESIGN.md` § 3 |
| **The program redraws only when something changed** — item 12 below, and the trap that comes with it | `out/perf-frame.md` row 3; `out/impl-wave2.md` W1 |
| **Scraped descriptions left the index** into `descs.json` beside it (owner ruling 5); `INDEX_VERSION` 6 → 7 | `out/impl-library.md`; § Games page data |
| **Both stock ArkOS network scripts are bypassed** — Row Stack does the work itself (owner ruling 6). ⚠ Read decision 9 before touching `settings.py` | `out/services.md`; `out/impl-settings.md`; decision 9 |
| Startup: `import sdl2.ext` replaced by a local shim (**125 ms of import time removed, PC-measured**; est. ~1.4 s device, UNVERIFIED), each font file read ONCE for its four sizes (3.6 → 0.9 MB of card reads), the franchise map built on first use, `hero.png` (loaded every launch, drawn nowhere) dropped from `ASSETS` | `out/perf-startup.md`; `out/impl-app.md` A5–A7; `out/impl-theme.md` D4 |
| Per frame: the ellipsis trim, the wrapped description, the wordmark, the tab strip and the row track are all memoised — **20 clipped list rows went 2.91 → ~0.00 ms/frame on the PC** (≈ 29 → 0 ms device, scaled) | `out/perf-frame.md`; `out/impl-app.md` A1–A4; `out/impl-theme.md` D3, D5 |
| Defects fixed: the missing `gloss` branch in two of the three ground resolvers (the shipped default row recipe is glossed, so every skin was exposed), the header's band 0 never drawing, an unfocused button label at **1.52:1 → 9.12:1**, and a finished delete/fix round landing on a screen nothing draws | `TRIAGE.md` § 1 B2/B6/B13; `out/impl-theme.md` D1–D2; `out/impl-rows.md` C2; `out/impl-wave2.md` |

**What is measured, and what is NOT:**

- **Measured, on the PC only:** every µs and ms figure above and in `DESIGN.md` § 5. The PC is
  ~10× the handheld, so a device figure quoted from them is a SCALED ESTIMATE and says so.
- **Device-measured, and only these:** the warm index reopen (1.45 s / 1.54 s), the 18 MB index
  rewrite (2.0 s), and the full scan (25.8 s / 28.8–29.5 s / 47.3 s across three runs). They are
  the baselines this run's index work is claimed against, not results of it (`out/perf-prior.md`).
- **NOT verified at all:** every command in the new Wi-Fi and Remote-services routines — they were
  checked as a recorded command list, never executed, because `/opt/system` does not exist on the
  PC (`out/impl-settings.md` § UNVERIFIED). Also unproven: `TTF_OpenFontRW` against the device's
  older SDL_ttf (a wrong buffer lifetime is silent corruption, not an error), the one-off full
  rescan's real cost, and every new screen on the real 3.5" panel.
- **Deliberately not done:** the head/body index split and per-system writes (owner ruled: side
  file only, revisit after a device measurement); a B-cancel for the DELETE round, which needs
  `delete_round.py` and the shared `core/deletefs.py` (task in `../r36h-tasks.md`).

### ROUND 3 — the round before it (2026-09-14 morning, deployed to card 1)

Four owner reports off the first real use of the round-2 build, and a fifth defect he found while
checking the fix. All five are BUILT, DEPLOYED and device-selftested; `app.py`, `ui_gpage.py` and
`ui_popups.py` on card 1 are md5-identical to this folder.

| What he said | What it was | Where it is written up |
|---|---|---|
| "in any game list, sort by filesize" | not a defect — built. "Biggest" in the Sort sheet, off the index's `bytes` | item 10b below |
| the add/remove-collection keyboard has no caps toggle and no confirm | built; there is only ONE keyboard in the app, so it served both callers | item 11b below |
| "a small rectangle beside the battery, it flashes sometimes" | the pulsing restart-pending mark `✱` drawn as an empty box | item 11c below + `areas/gaming/vintage/r36h/memory/20260914-i-skin-fonts-drew-symbols-as-empty-boxes.md` |
| "the icon that indicates which one is chosen is broken" | the SAME defect — `●` as an empty box | as above |
| "the sorting is not working — nothing happens when I select an option" | `go_back` restored a shallow snapshot; **no sort had ever worked** | item 11d below + `areas/gaming/vintage/r36h/memory/20260914-i-go-back-discarded-every-sort-choice.md` |

⚠ **What is NOT proven:** the owner has used the SORT fix and nothing else from this round. The
keyboard's four new action keys, the three case modes and the symbol fallback are device-selftested
and PC-harness-rendered only. That is the whole gap — nothing else from round 3 is in flight, no
task was deferred, and `hub.py check r36h` reports 0 findings.

⚠ **Deploying one file** (what this round used, not the tarball): `python -X utf8
scripts/console.py put <file> /roms/tools/RowStack/<file>` from the hub root, one file at a time,
then `rm -rf __pycache__` and `python3 app.py --selftest` on the device. From git-bash on Windows,
`export MSYS_NO_PATHCONV=1` FIRST or the `/roms/...` argument is rewritten to a `C:\...` path and
the put fails with a confusing `sha256sum: No such file or directory`.


### Latest — 2026-09-14, the LOOK session. Deployed and self-tested on the card after every change

**`python3 app.py --selftest` passes ON the device** (that is the acceptance gate for every deploy
here). **`SKINS.md` in this folder is the how-to for building a skin** (schema, quality bar, verification,
dispatch protocol). **`DESIGN.md`**: the chassis/skin system, where the look
came from, every owner ruling, and the errors made getting here. Read it before changing anything
visual. The request-by-request audit of the session is `archives/gaming-records/rowstack-build/system-view-redesign/conversation-audit.md`; the skin ruling
and the deliberate NOT-building list are `archives/gaming-records/rowstack-build/system-view-redesign/skin-system.md`.

**What a fresh agent needs to know, in the order it bites:**

1. **Geometry.** `ROWS_Y0/ROWS_Y1 = 48/438`, `ROWS_VISIBLE = 13`, `STATUS_H = 18`,
   `FOOTER_Y0 = HEIGHT - STATUS_H` (still the name for "bottom of the content area"). The header
   carries only the wordmark, the title — CENTRED on the screen since R5.2/D7, and with the maker ·
   name crumb REMOVED by R5.1, both 2026-09-15 — and the status marks; the position
   counter is drawn in the bottom strip by `header()` itself, so every screen gets it from its one
   existing call. Cards are `TILE_FULL_W = 260` with everything derived from it in `ui_rows.py`.
   ⚠ The old rule "the largest tile that still shows a FULL neighbour either side" is GONE on
   purpose — that cap kept the art at 163px. Neighbours are partly off-screen now, and the strip is
   drawn once more on each side so the row WRAPS on screen (`track_offset`, which always centres
   the selection; one card per slot since D49, 2026-09-16).
2. **Buttons.** Start opens the Row Stack menu (exit · **screen saver** · the two stick hotkeys ·
   the controls of the screen underneath) on every screen except the health run, the delete
   confirmation and the keyboard, where Start is their own confirm. **Select does nothing.**
   ⚠ **Start+Select is DELETED** (owner ruling 2026-09-14) and must never come back — the comment
   at `app.py:826` says why. Until then this file claimed it was "the backstop and the only way out
   of a running health scan": **that was false, and had been false since the scan was written.**
   `_health_pump` drained input during a scan but dispatched nothing, so NOTHING stopped a running
   scan (`archives/gaming-records/rowstack-build/rowstack-tune-20260914/out/exit-loading.md` § a). What is true now: **B cancels
   a running Health SCAN and a running FIX round.** A cancelled scan writes nothing at all — no
   `index.json`, no `reports/` entry, no report number spent. A cancelled fix round stops only at
   one of its two SAFE points (between two items of the first loop, between two `(system, kind)`
   groups of the second) and **never inside a gamelist rewrite**, so every gamelist it touched is
   fully written, what it already did is recorded in `fixes.jsonl` with `"cancelled": true`, and
   the findings it never reached are untouched — the next Health run simply finds them again.
   ⚠ **The DELETE round is still NOT cancellable** (decision 7). The Start menu is the ONLY exit,
   on every screen.
   L3/R3 apply the owner's chosen action (a tag, Favorites, or a collection) to the game under the
   cursor, and undo it on a second press; they are set from the Start menu and stored in
   `prefs.json` beside the R1/R2 presets.
3. **Contrast is a rule, not a judgement.** Text on a filled row takes `ui_gpage.row_ink()` /
   `ink_on(ground)`. ⚠ Four separate sites had drawn a bare `fg` on an `accent` fill and were
   unreadable on skins whose accent sits near their fg. A band drawn as TEXT also passes through
   `ui_theme.readable()`; every band drawn at all passes through `calm()`.
3b. **The skin set is 11** (2026-09-16). It was 21: the first ten were finished on 2026-09-14, then eleven more
   (jade, slate, heirloom, lcd, silver, shell, enamel, filament, blossom, platinum, cobalt) were
   built and deployed by per-file `console.py put` into
   `/mnt/sd1_internal/tools/RowStack/skins/` — **one file at a time, NOT the tarball**, because no
   `.py` changed, which also sidesteps the extraction step that destroyed `menu/` once.
   `menu/Row Stack.rowstack` was asserted present afterwards and `python3 app.py --selftest` printed
   `selftest OK` on the device. ⚠ **On 2026-09-15 the owner had five deleted on the PC — `blossom`,
   `brushed`, `candy`, `platinum`, `silver` — then on 2026-09-16 two more, `heirloom` and `lcd`,
   and three more the same day, `shell`, `slate` and `lift`** — leaving **11** (cartridge, cobalt,
   enamel, filament, glass, jade, neon, phosphor, skin, sonique, stencil); the card copies are the
   owner's own step. All ten were recovered into `skins/_rejected/` as counter-examples and do NOT
   load (`skins/_rejected/_index.md`).
   Card 1 carried **21 skins and 11 fonts** at that deploy. Each defines all four surface
   recipes in its own material; `skins.py --check` reports 11 loaded / 0 refused, `app.py
   --selftest` passes on the device, and every skin's Consoles row benches under 3 ms.
   ⚠ **That 3 ms budget covers the CONSOLES ROW ONLY** — see item 12 for what `bench.py` does and
   does not gate.
   `DESIGN.md` § 8 lists what each one is. ⚠ **Two of the eleven ship with a known cosmetic
   defect** — `filament`'s live tab label is gold against its magenta-only rule, `jade`'s live tab
   is lit instead of pressed in (task in `r36h-tasks.md`). ⚠ **Seventeen ENGINE findings from that
   pass are OPEN** in `docs/live/engine-findings.md` — read it before editing
   `ui_theme.py`, `ui_rows.py`, `ui_gpage.py` or `app.py`. ⚠ Up/Down do NOT wrap any more: the stack stops at Genres and at System
   (`clamp_row`), while Left/Right still wrap inside a row.
4. **Skins own shape and type, not just colour**: `colors`, `bands`, `font`, and `surfaces`
   (`fill`/`edge`/`radius` per role) — `chassis`, `raised`, `inset`, `selected`. The titlebar, the
   maker tabs, the card art wells, the games-page panels and every selection go through
   `surface()`, so a skin reaches the whole chassis. 11 skins ship in `skins/`; a skin failing the
   contrast floors is dropped at startup with its reason in `ui_theme.SKIN_PROBLEMS`.
5. **The wordmark is drawn, not blitted** — "ROW STACK" in the skin's typeface, one band per
   letter. `assets/logo.png` is deleted; `ASSETS` no longer names it.
6. **Battery**: `settings.battery()` reads `/sys/class/power_supply/battery/{capacity,status}` and
   never raises; the header draws it as a plain percentage, `drop` red at 15% or less. Refreshed on
   the same `STATUS_REFRESH_SECONDS` throttle as Wi-Fi.
7. **Data**: `easyrpg` is hidden by `rows.MIN_SYSTEM_BYTES` (a system whose entire contents are
   under 4 KB holds no games); `gameandwatch` is in `CONSOLES`, which now has 46 entries.

8. **Marks are DRAWN, never set in a font** — the battery, the Wi-Fi bars, the +/− buttons,
   the favourite star, the delete X and the attention eye are all rects. ⚠ Seven of the ten
   typefaces carry no ★, and the star drew as an empty box until this was fixed.
9. **A tagged game is flagged in the LIST**, in front of its name: an X for `delete`, an eye for
   the other five, in that tag's colour. The detail column carries a quiet badge above the console
   badge. Nintendo's badge red is `#C8102E` so it never reads as the delete colour.
10. **Sort and filter by rating** (`rating_stars()` turns the gamelist's 0-1 float into 0-5 stars;
   unrated sorts after every rated game and filters as its own option). No rescan was needed.
10b. **Sort by file size** ("Biggest", `_SORT_KEYS["size"]` on the index's `bytes`). Biggest first,
   because the reason to sort by size is to find what is eating the card (owner ask 2026-09-14).
11b. **The keyboard has a case key and an OK key** (owner ask 2026-09-14). The letter picker is the
   ONE keyboard in the app - Search and Add collection (inside the Manage menu, D49) both open it, and Remove collection has no
   keyboard at all (it is a pick list). Its last grid row is four ACTION keys, reached by the D-pad
   like any letter: `Aa`/`AB`/`ab` cycles auto / locked-upper / locked-lower (auto is what it always
   did: a capital at each word start), then `SPC`, `DEL`, `OK`. The letters on screen are drawn in
   the case they will actually type. Start still confirms and B still deletes; nothing on screen
   said so before. ⚠ **There is now a FIFTH action key, `EXIT`** (`TEXT_ACTIONS`,
   `ui_popups.py:26`), added 2026-09-14 with Start+Select: it calls `go_back()` and NOTHING else,
   so the typed value dies with the snapshot and `finish_text` — the only path that reaches
   `es_collections.stage()` and writes `collections-pending.json` — never runs. It exists because B
   erases one character at a time, so without it a long typed string had no way out once
   Start+Select was gone: the screen was a trap.
11d. **⚠ `go_back` restores a SNAPSHOT, so a choice made on a pushed screen is lost unless it is
   named in `App.CARRIED_BACK`** (2026-09-14). Every sheet does `stack.append(dict(st))` on the way
   in and `go_back` puts that dict back on the way out. It is a SHALLOW copy: a nested container
   edited in place (`gfilter`) survived, a plain value (`gsort`, `fav_top`) did not — so **sorting
   never worked at all** from the day the sheet was built, while filtering worked by accident. The
   fix carries those keys across the restore. Any new cross-screen choice MUST be added to that
   tuple. ⚠ A check that OPENS a sheet and cancels cannot catch this class — it has to choose an
   option, close the sheet, and assert the list actually moved.
11c. **⚠ A skin typeface can draw only its own characters — the app's symbols come from DejaVu**
   (2026-09-14). Nine of the ten skin fonts carry NONE of `✱ ● ★ ☑ ☐ ▶ ▼ ◉ ⚠ ✗ ↻ ▣`,
   so SDL_ttf drew an empty rectangle wherever the UI used one: the header's pulsing attention mark
   read as a small flashing rectangle beside the battery, and the chosen-option dot in every filter
   sheet was a box. `App._open_symbol_fonts` keeps DejaVu open BESIDE the skin font and
   `text()`/`measure()` split each string into runs by which font provides the character, then
   stitch the run surfaces on a shared baseline - letters keep the skin's face, symbols always draw.
   `_selftest_glyph_fallback` renders every symbol under every skin font and fails on a blank one.
   ⚠ It follows that adding a NEW symbol to the UI needs no font work, but adding a skin whose font
   cannot open at all still falls back to DejaVu for everything (`_open_fonts`).
11. **`list_ink`** is the fifteenth colour role — the games list's own ink, defaulting to THAT
   SKIN's `fg`. Skin inks its list green, like the prototype.
12. **⚠⚠ THE PERFORMANCE CONTRACT: the program paints ONLY when something changed** (2026-09-14).
   `self.dirty` is the flag. The main loop (`app.py:1116`) runs `frame()` only while it is set, and
   `frame()` clears it before it draws. It is armed in FOUR places and no others: the first
   statement of `handle()` (`app.py:823` — every key on every screen, before any dispatch, so no
   screen handler can forget it), `set_notice()` and the toast's own expiry, a status mark that
   actually MOVED (Wi-Fi, restart-pending, battery, charging), and the window event.
   **The trap: anything new that moves ON ITS OWN — a timer, an animation, progressive loading —
   MUST arm `self.dirty` itself, or its screen silently freezes. There is no watchdog.** The two
   genuinely animated states are named in ONE place, `app.py:1111`: the screen saver's drifting
   unicorn and the pulsing restart mark. Add a third and it goes there.
   ⚠ **What `bench.py` gates, and what it does not.** `bench()` calls `enter_rows()`, which hard-
   resets the cursor to row 2, so its `rows` number is the **CONSOLES row only** — Genres,
   Collections and System are not benched at all, before or after the strip was added to them. It
   also prints a `games` and a `menu` number, but **no budget is stated for either**, and it
   measures whatever fixture it is handed, never the owner's 15,600-game library. So the two
   biggest per-frame costs ever found here — the 20-row ellipsis trim and the description wrap,
   both on the GAMES page — were gated by nothing. Read "under 3 ms" as the Consoles row, never as
   the app.
13. **Descriptions live BESIDE the index, not in it** (owner ruling 2026-09-14) — see § Games page
   data. `INDEX_VERSION` is **7**; the bump forces ONE full rescan on the first launch after the
   deploy, behind the unicorn loading screen, then every launch is the warm path again.

**Deploying a small change**: `scripts/console.py put <file> /mnt/sd1_internal/tools/RowStack/<file>`
per file, then `python3 app.py --selftest` on the device. A full deploy is the three-part tarball
recipe in § Deploy — and ⚠⚠ NEVER `rm -rf` the app folder.

**Owed / unverified:**

- The owner has now had hands on it, but only on the sort sheet — that is how round 3's `go_back`
  defect was found. Everything else here was rendered by the PC harness
  (`app.py --shot ... --theme <skin>`) and self-tested on the device, which is not the same as used.
- `python3 skins.py --check` runs on the PC only (the device has no system-wide SDL binding outside
  the launcher's environment). The startup gate still protects the device.
- Directions A and B ship as palettes plus edges; their structural ideas are not built.
- From the peer session's handover: the Row Stack settings audit on the console, including putting
  `GlobalPerformanceGovernor` back to `powersave`, is NOT done — the owner stopped the check. The
  live CPU governor reads `interactive`, ArkOS's normal setting.

### ⚠⚠ OWNERSHIP: the peer session `sm` owns the fixes (owner ruling 2026-09-14 01:35)

Two sessions were deploying to this card and clobbered each other. The session that built rounds 1
and 2 deployed at 01:30 (`rm -rf` + untar, which would have destroyed anything already there); `sm`
redeployed after it. **The card is `sm`'s now**; the other session is off the console. `sm` was sent
a full briefing — the collision, the traps, and the owed work.

✅ **RESOLVED 2026-09-14 01:37 — "it's not launching" was the carousel entry, not the code.**
`es_systems.cfg` points the `rowstack` system at `/roms/tools/RowStack/menu/`; the 01:30 `rm -rf`
deploy destroyed that folder and the tar never carried it back. An empty system launches nothing and
writes NO log line — which is why `app.log` never moved. Restored `menu/Row Stack.rowstack` (41 B)
and `menu/gamelist.xml` (566 B) from `archives/gaming-records/rowstack-build/system-view-redesign/seats/carousel-entry/`, md5-identical; restarted
EmulationStation, which rescanned and rewrote the gamelist itself (609 B, `.old` kept). ES `active`,
`NRestarts=0`, no pending-file loop. The deploy recipe in § Deploy is fixed at the cause.
⚠ The card's `app.log` still reads `exit=0` at 01:31:09 — that was a REAL, clean run from the Tools
menu, not a crash. The Tools → Row Stack path was never broken; only the home-carousel entry was.

✅ Both seats survived: `consoles-sub` is in `rows.py` (`_tile`, item 25) and `controls-menu` is in
`app.py`/`ui_theme.py` (`TOAST`, R3) — verified in the vault, which is what `sm` edited on top of.
✅ **DEPLOYED 2026-09-14 01:39 with the corrected recipe.** 120 files, 661 KB, LF-normalised.
`menu/` was EXCLUDED from the tar on purpose — EmulationStation had rewritten `menu/gamelist.xml`
(566 → 609 B) when it claimed the system, and shipping ours would have clobbered it. Asserted after
extracting: `menu/` intact at 609 B, all ten `skins/*.json` present, card 1 still 1.1 G free.
Verified ON the device: `app.py --selftest` exits 0, the picker listed **16** at the time (6 built-in + 10 skins; the six built-ins
were deleted later that day, so it lists 10), `SKIN_PROBLEMS` empty, and `set_theme("phosphor")` drives `C["bg"]` to `(0,0,0,255)`.
Builder: `make_deploy.py` (in this folder since 2026-09-15; was scratchpad-only) — excludes `menu/`, `__pycache__`, `*.md` and the PC-only
`assets/make_*.py`, and asserts `skins/*.json` is in the tar before writing it.
⚠ `sm` is building `skins.py` — colours read off disk into `ui_theme`'s existing `C` roles, keeping
`THEME_NAMES`/`THEME_LABELS`. It EXTENDS the theme system rather than replacing it. A skin loaded
from disk must face the same contrast floors `ui_theme`'s selftest asserts, or text can go invisible.

### ⚠ What is OWED right now

1. ~~The card is behind the vault~~ — **DEPLOYED 2026-09-14 01:30.** Card 1 carries 115 files + 77
   tiles + 6 icons + `RowStack.sh`; `app.py --selftest` prints `selftest OK` on the device's Python
   3.7.5, and `library` (79/79), `rows`, `settings`, `es_collections`, `prefs`, `labels` all pass from
   the card layout. Warm index reopen measured twice on the device: **1.45 s / 1.54 s**, 47 systems,
   15,588 games — no rescan, matching the JSM baseline. The vault and the card are in step.
2. **The settings audit never finished** (`archives/gaming-records/rowstack-build/system-view-redesign/out/settings-audit.md` was never written; its partial
   findings are in `archives/gaming-records/rowstack-build/system-view-redesign/out/settings-audit.log`, its still-accurate brief is
   `archives/gaming-records/rowstack-build/system-view-redesign/seats/settings-audit/seat.md`). It proved link 2 of the chain — the strings Row Stack writes for
   Power saver mode and the governor (`disabled`/`default`/`enhanced`/`instant`,
   `powersave`/`ondemand`/`performance`) are exactly what the console's own config holds and exactly
   what `perfmax` branches on, so there is no vocabulary mismatch. It lost the device before proving
   the value takes effect. ⚠ It changes settings to test them — whoever resumes it MUST restore
   `GlobalPerformanceGovernor` to `powersave` (owner ruling, 2026-09-12) and confirm by reading it
   back. Task: *Finish the Row Stack settings audit on the console* (`r36h-tasks.md`).
3. **SSH does not survive a reboot.** Remote Services is per boot: the owner runs Tools → Network →
   Enable Remote Services on the device, and the PC must be on `WiFi_HI`
   (`procedures/console-ssh.md`). It was up for this deploy.

### What the program is

The consoles carousel redesigned as four rows — Genres, Collections, **Consoles** (home, grouped by
maker), System — plus one games page with filters, sorts, tags and collections. Built as a whole COPY
of JSM taken 2026-09-13 and diverged since (owner: "think of keeping this jsm copy as git history").
**`../jsm/` is FROZEN**: nothing in it points here and it is never edited for Row
Stack's sake. JSM's Library, Duplicates, Delete tagged, Health and Reports screens survive inside Row
Stack and open IN-PROCESS from the System row, so JSM itself never needs launching.

Design it implements: `archives/gaming-records/rowstack-build/system-view-redesign/design.md` (owner-accepted on mockup v22). Durable facts and traps:
`../reference/row-stack.md` — **open that too before touching anything.**

### Where everything is

| | |
|---|---|
| Source | `rowstack/` (this folder) |
| On the card | code `/roms/tools/RowStack/`, launcher `/roms/tools/RowStack.sh` at the tools ROOT |
| Data (index, tags, collections, staged edits) | `/roms/tools/RowStack/data/` — a subfolder of the program, on purpose, see below |
| Carousel entry | one `<system>` block in `/etc/emulationstation/es_systems.cfg` + a one-file folder on the card. Details and the one-line restore: `archives/gaming-records/rowstack-build/system-view-redesign/out/carousel-entry.md` |
| Menu entry (Tools) | `bulk/config/roms/tools/menu-reorg/options-gamelist.xml` -> `./Tools/RowStack.sh`, picture `desc-img/tools-rowstack-sh.png` |
| Build evidence | `archives/gaming-records/rowstack-build/system-view-redesign/seats/<seat>/seat.md` (one per seat, routed with `cast route`, launched with `cast seat`), reports `archives/gaming-records/rowstack-build/system-view-redesign/out/<seat>.md`, screenshots `archives/gaming-records/rowstack-build/system-view-redesign/out/shot-*.png`, theme panel `archives/gaming-records/rowstack-build/system-view-redesign/out/theme-panel/` |
| Deploy runbook | `archives/gaming-records/rowstack-build/system-view-redesign/out/deploy-runbook.md` |

### The five things most likely to bite a fresh agent

1. **`--data /roms/tools/RowStack/data` is deliberate** (moved off `tools/JSM/` 2026-09-14 so JSM
   can be deleted — runbook: `archives/gaming-records/rowstack-build/rowstack-start-menu-20260914/jsm-retirement.md`). The PC
   `game-library` CLI must read this folder's `marks.json` and `deletions.jsonl` by exact path for tags
   made on the console to still reach the PC — a SEPARATE seat is updating that hard-coded path;
   until both sides land, the paths mismatch and marks stop reaching the PC. ⚠ Opening the OLD JSM
   app after Row Stack makes both rescan (`INDEX_VERSION` **7** here vs 5 in the frozen JSM — it was
   6 vs 5 until 2026-09-14). Retire JSM's menu entry rather than alternating. ⚠ Row Stack now writes
   a SECOND file into the data folder, `descs.json` (item 13) — JSM neither writes nor reads it, and
   ignores it.
2. **Nothing may raise out of `es_collections.apply`'s per-entry loop.** An escaping exception leaves
   `collections-pending.json` on disk and the launcher then stops and restarts EmulationStation on
   EVERY later exit — a permanent ~20 s black-screen loop with nothing on screen to explain it. Same
   for any path that returns without removing an unusable pending file.
3. **A theme MUTATES `C` and `BANDS` in place and must never rebind them** — every module did
   `from ui_theme import C`. Six themes ship (`party`, `sober`/Mockup, `bench`, `neogeo`,
   `vector-phosphor`, `nightlight`); a theme changes COLOURS ONLY, and the artwork is drawn for a dark
   tile face, so a light theme would erase it. After a change, `clear_text_cache()`.
4. **Artwork is drawn at size, never upscaled.** The owner rejected the first Collections row on sight
   because it blew a font glyph up. Tiles and icons are PNGs generated on the PC by
   `assets/make_tiles.py` / `make_icons.py` — neither is ever deployed.
5. **Build a shell command by quoting every path.** Eight of the Tools scripts have a space in the
   name; one unquoted `%s` broke all of them at once, and a compound command's exit status belongs to
   its LAST command, so `check=True` never fired and the app said "Applied" for four months of nothing.

### ⚠⚠ BEFORE YOU DEPLOY: the launcher that RUNS is `tools/RowStack.sh`, NOT the copy in this folder

Both entry points — the home carousel (`menu/Row Stack.rowstack` → `exec /roms/tools/RowStack.sh`)
and the Tools-menu gamelist entry (`./Tools/RowStack.sh`) — run
**`/mnt/sd1_internal/tools/RowStack.sh`**, one level ABOVE the program folder.

- Deploying `RowStack.sh` into `tools/RowStack/` changes **nothing that runs**. It broke the console
  for hours on 2026-09-15.
- ✅ **The TARBALL gets this right and always has** — `make_deploy.py` ships the launcher to
  `tools/RowStack.sh` and now ASSERTS it, failing the build if that ever changes. **A tar deploy
  cannot create the decoy.** (An earlier note here claimed it could; that was wrong.)
- ⚠ **The decoy comes from a HAND-ROLLED per-file deploy** that copies the vault's folder layout
  literally — `console.py put rowstack/RowStack.sh -> tools/RowStack/RowStack.sh`. That is exactly how
  it happened. **When pushing files one by one, the launcher's destination is `tools/RowStack.sh`.**
- ⚠ **Neither standard check catches a stale launcher.** `app.py --selftest` never invokes it, and an
  md5 match against the vault only proves the bytes reached the file you wrote to. **After changing
  the launcher, read `app.log`** — `RowStack.sh` keeps one previous run at `app.log.1`.

### Deploying

Everything is one tarball, unpacked on the device. The proven recipe:

1. `python -X utf8 make_deploy.py [OUT_DIR]` — in THIS folder since 2026-09-15 (it used to live
   only in a session scratchpad). ⚠ **The full tarball is ~3.4 MB and `console.py put` REFUSES
   anything over 2 MB**, so a tar deploy needs the card in the PC reader, or the slim variant above.
   For a handful of changed files, a per-file `console.py put` is the normal path - and then
   **`RowStack.sh`'s destination is `tools/RowStack.sh`, NOT inside the program folder.**
   It LF-normalises every text file, includes
   `assets/tiles/` and `assets/icons/` and the six `core/` engine files, excludes the PC-only
   `assets/make_*.py`, writes `rowstack.tar.gz` + a sha256 manifest. (If the scratchpad is gone, the
   file list is § Files below plus `archives/gaming-records/rowstack-build/system-view-redesign/out/deploy-runbook.md`.)
2. `copy` it to a short Windows path, then
   `MSYS_NO_PATHCONV=1 python -X utf8 ../scripts/console.py put "<that path>" /tmp/rowstack.tar.gz`
3. ⚠⚠ **NEVER `rm -rf /mnt/sd1_internal/tools/RowStack`.** That folder holds three things the tar
   does NOT carry, and deleting it destroys them silently:
   - `data/` — the device's live index, tags, collections and staged edits (`RowStack.sh`'s
     `--data`, moved here 2026-09-14 off `tools/JSM/` so JSM can be deleted). The `find ... -maxdepth
     1 -name '*.py' -delete` sweep below can never reach a subfolder, which is exactly why `data/`
     lives in one — but a whole-folder delete or a careless recursive extract still would. Losing
     it loses every tag and mark the console holds.
   - `menu/` — the home-carousel entry's ROM folder (`menu/Row Stack.rowstack` + its `gamelist.xml`).
     `es_systems.cfg` points the `rowstack` system at it. Delete it and the carousel entry becomes an
     EMPTY system: selecting Row Stack does nothing and writes NO log line. **This is exactly what
     "it's not launching" was on 2026-09-14** — the 01:30 deploy wiped it; `sm` restored it from
     `archives/gaming-records/rowstack-build/system-view-redesign/seats/carousel-entry/_Row Stack.rowstack` + `_gamelist.xml` (41 and 566 bytes, md5-verified)
     and restarted EmulationStation, which rescanned and rewrote the gamelist itself.
   - `skins/` — the pluggable skins (`archives/gaming-records/rowstack-build/system-view-redesign/skin-system.md`). Same failure: `skins.py` deploys with the
     `*.py` glob, the folder it reads does not, so the picker silently shows only the built-ins.

   Extract OVER the folder instead, so untracked subfolders survive:
   `console.py run "tar -xzf /tmp/rowstack.tar.gz -C /mnt/sd1_internal/ && echo EXTRACTED"`
   To clear stale `.py` files, delete only those: `find /mnt/sd1_internal/tools/RowStack -maxdepth 1 -name '*.py' -delete` BEFORE the untar — never the directory.

   **After every deploy, assert both survived** or the next launch is a mystery:
   `ls '/mnt/sd1_internal/tools/RowStack/menu/Row Stack.rowstack' /mnt/sd1_internal/tools/RowStack/skins/*.json`
4. Verify on the device: `python3 app.py --selftest` -> `selftest OK`, plus the bare selftests of
   `library.py`, `rows.py`, `settings.py`, `es_collections.py`, `prefs.py`, `labels.py`.
   ⚠ A UI module run BARE on the device fails `No module named 'sdl2'` — that is CORRECT: PySDL2 lives
   in PortMaster's `exlibs` and only `app.py` puts it on `sys.path`.

⚠ Hazards, every one of them measured here: write to `/mnt/sd1_internal/...`, **never** through the
`/roms` union (card 1 is 100 % full — 1.1 GB free against mergerfs `minfreespace=1G` — so new files
would silently land on card 2). A REMOTE POSIX path needs `MSYS_NO_PATHCONV=1`; a LOCAL path must be a
real Windows path, never `/tmp/...` (`.artifacts/tooling-caveats.md`). Never run anything that touches
Wi-Fi or remote services — SSH dies with it. Never deploy while another seat is on the device.

### What is PROVEN, and what is not

**Proven on the device:** it runs on the console's own Python 3.7.5 (`app.py --selftest` passes from the
card layout); the System row reads REAL state (Wi-Fi, Remote services, Power saver, governor); the warm
index reopen is back at the JSM baseline (1.31 s, `rescanned=[]`); no system's `gamelist.xml` exists on
both cards, so a `favorite`/`played` write is never ambiguous; the carousel entry loads and
EmulationStation comes back with `NRestarts=0`. **The owner has used it and said "it works".**

**Not proven, and only the owner's hands can:** the Wi-Fi and Remote-services switches (flipping either
ends the SSH session every round has run over); the header's Wi-Fi and pulsing-restart marks (they read
device state the PC does not have); removing a REAL collection (the destructive path — worth being the
first thing tried); the right stick opening the controls menu (R3 IS mapped in the pad's database, but
no button has been pressed); and everything from the two undeployed seats.

⚠ **All eleven new skins were judged ONLY on PC renders at 640×480 — nobody has seen them on the
real 3.5" panel.** They load on the device and pass the gates there, but every visual decision was
made on a monitor, so **daylight legibility on the handheld's own screen — quality-bar item 7 of
`SKINS.md` § 4 — is unverified for all eleven. This is the single biggest open item on the look**:
the next thing worth asking the owner is which of them survive daylight in his hands. Two of them are
also live on the card **breaking their own stated rule** — `filament` draws a gold label on the live
maker tab against its magenta-only rule, and `jade` LIGHTS its live tab instead of pressing it in.
Both are skin-file fixes inside their own `tab_on` recipe, neither is an engine limit, and the task
is filed in `r36h-tasks.md`.

## Round 2 — owner feedback after the first console launch (2026-09-13 night)

Sixteen items, split so no two seats touch the same file. Seat files: `archives/gaming-records/rowstack-build/system-view-redesign/seats/<seat>/seat.md`,
reports `archives/gaming-records/rowstack-build/system-view-redesign/out/<seat>.md`.

| # | Owner said | Seat | Files |
|---|---|---|---|
| 1 | A cool description picture in the menu, like JSM's | `menupic` | `scripts/menu-images/descimg.py`, the card gamelist |
| 2 | It scans folders that hold nothing (movies), and the scan got slower | `data` | `library.py` |
| 3 | Collections-row icons are too small for the card | `rows-ui` | `ui_rows.py` |
| 4 | A "new collection" card at BOTH ends of the Collections row; Favorites still selected on arrival | `data` | `rows.py` |
| 5 | Drop the ★ before "Favorites on top" in Sort by | `gpage` | `ui_gpage.py` |
| 6 | Shrink a long game title instead of wrapping it — gain the line, give it to the picture | `gpage` | `ui_gpage.py` |
| 7 | Ratings are out of 10 — show `2.0`, not `2.0/10` | `gpage` | `ui_gpage.py` |
| 8 | A better players icon than the triangle | `gpage` | `ui_gpage.py`, `assets/icons/` |
| 9 | A on a filter opens a popup listing every option (left/right still works) | `gpage` | `ui_gpage.py` |
| 10 | Make the row cards a little larger — there is room | `rows-ui` | `ui_rows.py` |
| 11 | **BUG:** Wi-Fi said "Applied" but stayed on (dongle still flashing); same for Remote services. Plus: a discreet Wi-Fi icon in the header | `settings` (bug) + `theme` (header icon) | `settings.py` / `app.py` |
| 12 | A themes manager in the System row: **party** (current) and **sober** (the mockup's look). Colours only | `theme` + `settings` | `ui_theme.py`, `app.py` / `settings.py` |
| 13 | A change that needs a restart pulses an icon in the header (rainbow in the party theme) | `theme` | `ui_theme.py`, `app.py` |
| 14 | Remove Explorer from Library management (it IS the tool) | `settings` | `settings.py` |
| 15 | Systems with no games are listed (atari800, easyrpg) | `data` | `library.py`, `rows.py` |
| 16 | Side task: can this be an entry on the HOME carousel? | `carousel` | research only |
| 17 | No ★ before Favorites in the add-to-collection popup either | `gpage` | `ui_popups.py` |
| 18 | Collections row card 0 is **Remove collection**, the LAST card is **New collection**; the row wraps so the two sit side by side | `data` + `rows-ui` + `collections` | `rows.py` / `ui_rows.py` / `es_collections.py` |
| 19 | **Every carousel wraps** — horizontal rows, the vertical row stack, and every list | `rows-ui` (+ any list that still clamps) | `ui_rows.py`, others as found |

### Shared contracts for round 2 (write against these; do not wait for the other seat)

- **Themes.** `ui_theme.THEMES = {"party": {...}, "sober": {...}}` — each a full token set with the same
  keys `C` has today. `ui_theme.set_theme(name)` MUTATES the module-level `C` dict in place and never
  rebinds it (every module did `from ui_theme import C`, so a rebind would leave them on the old dict);
  it also mutates `BANDS` in place. `ui_theme.current_theme()` returns the name. After a change the app
  MUST call `clear_text_cache()` (text textures are cached per colour). Tile and asset PNGs are NOT
  recoloured — the theme changes colours only, which is what the owner asked for. Persisted by
  `prefs.py` under the key `"theme"`.
- **Header status.** `App.header()` draws, at the right of the band before the counts: a discreet Wi-Fi
  glyph while Wi-Fi is on, and a PULSING marker while something is waiting on the user
  (`ui_theme.draw_attention`, rainbow in party, solid accent in sober). Sources:
  `settings.wifi_on()` -> bool|None and `settings.pending_restart(app_dir)` -> bool. ⚠ Both are read at
  most every 5 s into `App.status_flags`, never per frame — `nmcli` per frame would stall the UI.
- **Metadata icons.** Small PNGs at `assets/icons/<name>.png` (`grade`, `genre`, `year`, `players`,
  `size`, `played`), ~16 px, white on transparent, tinted at draw time; generated by
  `assets/make_icons.py` (PC only, never deployed). They replace the six text glyphs.
- **rows.py.** `console_rows(index)` SKIPS any system whose game count is 0. `collection_rows(index,
  custom_names, icons, counts)` returns, in order: Favorites · Last played · All games · each custom ·
  **`manage`**. `rows.COLLECTIONS_HOME_INDEX` = 0 (Favorites), where the cursor starts.
  ⚠ Since **D49** (2026-09-16) `manage` is an ORDINARY card (`tile` = `collection-manage`) and
  there is no `new` card and no action card of any kind: New collection became the **Add
  collection** row inside Manage's menu, and `ui_rows.slot_map` — which used to give a run of
  adjacent action cards one shared slot so they stacked — was deleted. This REVERSES the owner's
  2026-09-14 "both visible at once" ruling, deliberately: the shared slot was what made left/right
  move the highlight up and down.
  `icons` is `{name: icon key}` (from `prefs.json`) and `counts` is `{name: games actually present}`
  — `ui_rows.collection_counts` builds it by intersecting each collection's saved paths with the
  index, because a `custom-<name>.cfg` can still name a game that has been deleted since.
  Every card is `{"key", "name", "tile", "count", "count_line"}`: a picture, a name and a count, the
  same shape a Genres card has. ⚠ **The descriptor line is GONE** (owner 2026-09-14) — "Your starred
  games", "Newest first", "Every system" and "Collection" are not drawn and not in the dicts, and
  neither is the old `code` glyph field, which nothing ever read.
- **The 20 collection marks.** `rows.COLLECTION_ICONS` names them and `rows.collection_tile(key)`
  maps one to `assets/tiles/collection-<key>.png`; an unknown key falls back to `collection-custom`.
  The owner picks one per collection in the icon picker (screen `icons`), and the choice is kept in
  `prefs.json` under `coll_icons`, keyed by collection name — NEVER in the collection file, which is
  EmulationStation's and holds one game path per line.
- **Wrap everywhere (owner ruling 2026-09-13: "all caroussels wrap around").** Left/right in every row,
  **up/down between rows** (System ↓ wraps to Genres, Genres ↑ wraps to System — this is a CHANGE; the
  rows used to clamp at both ends), the maker jump, and every list and sheet in the app. Anything that
  clamps a cursor at an end is now a defect unless a confirm screen deliberately pins it.
- **Deleting a collection** is destructive, so it is staged like every other EmulationStation write and
  applied with ES stopped: `{"op": "collection_delete", "name": "<collection>"}`. `es_collections.apply`
  removes that collection's `custom-<name>.cfg` and drops the name from `CollectionSystemsCustom` in
  `es_settings.cfg`, reporting what it removed and skipping (never raising on) one that is already gone.
  ⚠ `Favorites` and `Last played` are EmulationStation's own automatic collections and can NEVER be
  deleted — the UI must not offer them.

## Files (this folder deploys by copy to `/roms/tools/RowStack/` on the card)

On the card, `/roms/tools/RowStack/data/` holds the live device data (`index.json`, `descs.json`,
`marks.json`, `deletions.jsonl`, `prefs.json`, `collections-pending.json`, `reports/`) — never part
of this deploy (§ Deploying), never part of this vault folder's file list below.

Everything JSM ships (`../jsm/SPEC.md` § Files) PLUS:

| File | Seat | Job |
|---|---|---|
| `rows.py` | tiles | The four rows' contents as data: `CONSOLES` (folder → maker, name, year, tile key; the 45 systems of the mockup, maker order Nintendo → Sega → Sony → NEC → SNK → Atari → Arcade → Other consoles → Computers → PC & Ports, oldest first inside a maker), `GENRES` (the 20 categories), `console_rows(index)`, `genre_rows()`, `collection_rows(index, custom_names)`, `maker_groups(rows)`. Pure stdlib, no SDL. |
| `assets/tiles/<key>.png` | tiles | One 150×100 transparent PNG per console, genre and System section, rendered from the mockup's SVG drawings by `assets/make_tiles.py` (PC only, Playwright; NOT deployed). |
| `settings.py` | settings | The System row: `SECTIONS` (the five sections, their items, descriptions from the Tools-menu gamelist), `read_state(item)`, `apply(item, value, app_dir)`, `open_command(item)`, `tools_menu(path)` (the nested Tools browser). Pure stdlib. |
| `ui_rows.py` | ui-rows | `RowsMixin`: the `rows` screen (tile carousel, maker tabs, dots, hints) and the `section` screen (settings list + description panel, the nested Tools browser). |
| `ui_gpage.py` | ui-gpage | `GamesPageMixin`: the `gpage` screen (title list + detail) and its `gfilters` / `gsort` sheets. The collections sheet is JSM's existing `colls` popup (`ui_popups.py`) with a Favorites row added. |
| `RowStack.sh` | manager | `JSM.sh` with the app folder renamed and the pending-apply step extended to settings and favourites. |

Python 3.7.5 rules, stdlib-only rules, one `--selftest` per file, `# ponytail:` on ceilings — unchanged
from JSM's SPEC. `JSM_*` environment variables keep their names (same code).

## Screens and state (`app.py`)

`state["screen"]` values: the JSM ones minus `home`, `consoles`, `games`, `detail`, `filter`, `sort`,
`choose`, `tagfilter` (deleted — replaced below); plus:

| Screen | Enter | State fields |
|---|---|---|
| `rows` | app start; B from `section` / `gpage` | `row` (0 Genres, 1 Collections, 2 Consoles = home, 3 System), `row_idx` [4 ints], `row_dir` (-1/+1 last vertical move, for the slide) |
| `section` | A on a System tile | `section` (key), `section_path` (list of folders for the nested Tools browser, [] = the section's own list), cursor `section` |
| `gpage` | A on a console / genre / collection tile; `enter_games()` from Duplicates and Reports | `games_list`, `games_title`, `lock` ({"console": folder} / {"genre": name} / {"collection": name} / {}), `gfilter` (dict key → value, "Any" = off), `gsort` ("az" / "newest" / "added" / "played"), `fav_top` (bool), `desc_scroll`, cursor `gpage` |
| `gfilters` | Y on gpage | cursor `gfilters`; rows = the filters whose key is not in `lock`, windowed at `GFILTERS_ROWS_VISIBLE` (8), then a pinned `Clear filters` |
| `gsort` | X on gpage | cursor `gsort`; rows = the four sorts, then `★ Favorites on top` |

`enter_games(games, title, show_system)` keeps its signature (Duplicates, Reports and `open_library_list`
call it) and opens `gpage` with `lock = {}`.

### Buttons (design § Controls; supersede JSM's on these screens)

| Screen | Buttons |
|---|---|
| rows | ←/→ move in the row (wraps) · ↑/↓ change row (no wrap: row 0 and 3 are ends) · L1/R1 previous/next maker (Consoles row only, wraps) · A open · Start the Row Stack menu · Select nothing (it exited until 2026-09-13; that binding is gone) |
| section | ↑/↓ move (wraps) · A = flip a switch / open an app / enter a folder · ←/→ = previous/next choice value (choice items only) · B back |
| gpage | ↑/↓ move (wraps) · ←/→ scroll the description · L1/R1 jump (letter for A–Z, year for Newest, ±10 otherwise) · Y filters · X sort · L2 cycle tag · R2 collections popup · A play (`launch`) · B back · Start the Row Stack menu, whose first row here is "Surprise me" (Start did that directly until 2026-09-14) · Select nothing |
| gfilters | ↑/↓ · ←/→ change the value in place · A on `Clear filters` resets · Y or B close |
| gsort | ↑/↓ · A picks a sort and closes; A on Favorites-on-top flips it without closing · X or B close |

Keyboard on the PC (`KEY_MAP`): unchanged — arrows, Enter=A, Backspace=B, x, y, q=L1, w=R1, e=L2, r=R2,
Escape=Select, Space=Start.

### Games page data

- Game records come from `index.json` as in JSM. Two fields ADDED by this copy's `library.py`:
  `favorite` (bool, from `<favorite>true</favorite>`) and `mtime` (int, the game
  file's modification time — the "Recently added" stand-in; ⚠ card file dates are unreliable on this
  console, design § Games page › Sort).
- **`INDEX_VERSION` is 9** (`library.py:34`; 7 until 2026-09-15 night, when the slices-and-flags run
  in `archives/gaming-records/rowstack-build/rowstack-slices-20260915/` bumped it twice more — see the top status block for what 8 and
  9 changed). **The scraped `desc` is no
  longer in the index**: it is written to `descs.json` beside it, `{"version", "descs": {game id:
  text}}`, and read on demand by `library.game_desc(app_dir, game)` — the games page's one caller
  (`ui_gpage.py:359`). Why: descriptions were about half the index — measured at 9.7 M characters,
  48.2 % of a 20.6 M-character fixture built from the card's own gamelists (the earlier 52.7 %
  figure was against a smaller index; use 48.2 %) — and the landing screen never touches them,
  while EmulationStation touches a gamelist EVERY time a game is played, which forces the whole
  index to be rewritten. On that fixture: index 19.7 → 10.2 MB, warm reopen 91 → 55 ms PC,
  after-playing launch 272 → 186 ms PC. The device baselines this is claimed against are the
  1.45 s read and the 2.0 s rewrite. ⚠ The side file is rewritten ONLY when a per-system `desc_sig`
  moves, so a play never rewrites it. ⚠ A missing or wrong-version `descs.json` forces a full
  rescan that rebuilds both — an incremental scan could never rebuild a complete one.
  ⚠ The FIRST description of a session reads the whole ~9.5 MB file (~0.4–0.8 s device, ESTIMATED,
  never measured there) and the games page draws a description on every frame, so that cost lands
  on the first games page, not on a deliberate panel open. `ponytail:` note and the upgrade path
  (a per-game offset and a seek) are at `library.py:804`. Full record:
  `archives/gaming-records/rowstack-build/rowstack-tune-20260914/out/impl-library.md`.
- Filters (`ui_gpage.FILTERS`, in this order, as of 2026-11-08): search (the typed text, or Any; A opens the letter keyboard) · collection (Any / Favorites / Last played / each custom
  collection) · console · genre · franchise (`self.franchises`, JSM's matcher, catalog read from the program folder) · tag (Any / All tags / each
  of `library.TAGS`) · played (Any / Yes / No - `playcount > 0`, the same contract
  `library.system_aggregates` states; the date `lastplayed` is deliberately not consulted) · gametype "Type" (Any / Commercial release / Hack / Fan translation / Pirate / unlicensed / Homebrew / Prototype - the record's `gametype`, read from the row's `<gametype>` tag; no tag = Commercial release) · rating · players (Any / 1 only / 2+ / 3+ / 4+; from the max of the `players` string) · released
  (Any / 1970s … 2010s, from `year`). The page's `lock` key is fixed and not offered. Option lists are computed once per list (`gfilter_options`); the options popup pages with L1/R1.
- Sorts: `az` (name casefold; ties by id), `newest` (year desc, unknown last), `added` (mtime desc),
  `played` (lastplayed desc, never-played last). Default `az`; the "Last played" collection opens on `played`.
  `fav_top` puts favourites first under any sort.
- Metadata column beside the 288×216 picture (4:3), plain lines with one small glyph each: grade
  (`rating`×10 as x.x/10), genre, year, players (range only), size (`library.human_bytes`), last played
  (dd/mm/yy) when present. Above them, the tag (glyph + name in `TAG_ICONS` colour, own line) and the
  collections (bookmark glyph + name, teal, wrapping). Description below, scrolled by ←/→, thin indicator.
- Header on gpage: JSM wordmark + the page title; right side: `N games · <sort>` (★ before the sort when
  fav_top), and a filter count when any filter is on.

### Collections and favourites

- **Editing a collection** (owner 2026-09-14). Start over a custom collection — either its games page
  or its card on the Collections row — carries an **Edit collection** row (`ui_popups.editable_collection`
  decides; EmulationStation's own three are never editable). It opens the `colledit` screen: **Name**
  (the same letter picker, purpose `"rename"`) and **Picture** (the `icons` screen, the 20 marks).
- **Renaming** stages `{"op": "collection_rename", "name": "<old>", "to": "<new>"}`. It is a create plus
  a delete and reuses both halves of `apply`: `replay` moves the member list onto the new name so the
  write loop writes `custom-<new>.cfg` and `enable_in_settings` turns it on, and `_delete_names` reports
  the OLD name so `_apply_deletes` removes `custom-<old>.cfg` and drops it from
  `CollectionSystemsCustom`. Deletes run LAST in `apply`, so the new file exists before the old one goes.
  **EmulationStation is renamed with us** — it reads the same folder — which is the point of renaming the
  file rather than aliasing the name inside Row Stack. ⚠ `rename_collection` must also move everything
  else keyed on the old name: the picture (`coll_icons`), the R1/R2 quick collections and the L3/R3 stick
  hotkeys (`presets`), and the title and lock of every screen still on the stack (`_retitle_collection`)
  — miss one and a setting points at a collection that will not exist after the next exit.
- **Creating** is name THEN picture (owner 2026-09-14): the keyboard's OK hands over to the icon picker,
  and the picker's A is what stages `create`. B on the picker returns to the keyboard with the typed name
  intact and stages nothing.

- R2 opens JSM's `colls` popup for the highlighted game. Its rows gain **Favorites** at the top: A flips the
  game's `favorite` in memory and STAGES it (`es_collections.stage(app_dir, [{"op": "favorite", "game":
  id, "on": bool}])`); the apply step (with EmulationStation stopped, run by `RowStack.sh`) writes
  `<favorite>` into that system's `gamelist.xml` through `core/gamelist.py` (no copy of the list is kept: the write is `durable_write.replace_file` - temp file synced, renamed over, folder synced - and re-parsed).
- The Collections row shows ★ Favorites, Last played, All games, then every custom collection
  (`es_collections.current(app_dir)` names), then the `+ Your collections` ghost tile when there is none.

### System row (`settings.py`)

Eight cards, in row order (owner, 2026-09-16): Network, Performance, Screen and sound, Themes,
Emulators, Library, Files, Device. The order IS the order the cards are declared in `SECTIONS`, and
the selftest asserts the key list - there is no separate ordering table.
Item shape: `{"key", "name", "type": "switch"|"choice"|"app", "opts": [...] (choice), "desc": str,
"replaces": str, "danger": bool, "restart": bool, "pick": bool (choice: A opens the options as a
list; ←/→ still step the value - D60)}`.

- `read_state(item)` → bool (switch) / index into `opts` (choice) / `None` when unknown (the UI shows
  `?`). Reads the LIVE state on the device (nmcli, systemctl, mount, the modprobe blacklist,
  `es_settings.cfg`); on the PC (no `/opt/system`) returns `None` for everything, never raises.
- `apply(item, value, app_dir)` → `"now"` (applied immediately), `"staged"` (written to the pending file,
  applied by `RowStack.sh` with EmulationStation stopped: PowerSaverMode, GlobalPerformanceGovernor),
  `"restart"` (takes effect at the next boot: the Wi-Fi "Off at boot" boundary), or an error string.
- `open_command(item)` → the shell command that runs an `app` item exactly as EmulationStation's
  `options` system does (`es_systems.cfg`: `sudo chmod 666 /dev/tty1; <script> 2>&1 > /dev/tty1; printf
  "\033c" >> /dev/tty1`), for `App.launch_script()` (SDL torn down and re-initialised around it, like
  `launch`). JSM's five Library items open JSM's own screens instead (`"jsm": "dup"|"delete"|"health"|
  "reports"|"explorer"`).
- `tools_menu(path)` → the items of a folder under `/opt/system/Tools/` (folders first, then `.sh`
  files; names and descriptions from `/opt/system/gamelist.xml`, path-matched) for the Tools tile, nested
  as today.
- Wi-Fi is ONE choice with three chained states: `Off at boot` (driver blacklisted at boot) / `Off`
  (driver loaded, radio off) / `On`. A change that crosses the `Off at boot` boundary relative to the
  running state shows the rainbow **Restart needed** cue.

### Attention standard

Anything waiting on the user pulses in the rainbow (`draw_bands` colours, `ui_theme.BANDS`); red
(`C["drop"]`) only for danger ("Asks first" - it was "Deletes files" until 2026-09-14, which was untrue on the rows that reboot, wipe play history or reset an emulator; every danger row now goes through the confirm gate, so the chip states what pressing A does and the colour carries the risk). One helper, `ThemeMixin.draw_attention(text, x, y)`.

## Decisions (this build)

1. One games page everywhere: JSM's list + detail + filter/sort panels are deleted; Duplicates and
   Reports open `gpage`. (Fewest screens; the design's page already shows list and detail together.)
2. **The data files moved to `/roms/tools/RowStack/data/` (2026-09-14, out of `tools/JSM/` so JSM
   can be deleted)** — `RowStack.sh` launches with `--data /roms/tools/RowStack/data`, a SUBFOLDER
   of the program folder, never the program root: SPEC.md § Deploying clears `*.py` at the program
   root on every deploy, and a subfolder can never be caught by that sweep. The PC `game-library` CLI
   must read this folder's `marks.json` and `deletions.jsonl` by that exact path (`game-library marks`,
   `delete`, `jsm-sync`) for a tag made on the console to still reach the PC — a separate seat is
   updating that hard-coded path (`.rbtv/mirror/tech/gaming/capabilities/tools/game-library/`); until both sides land, a tag
   made here does not reach the PC. Move runbook: `archives/gaming-records/rowstack-build/rowstack-start-menu-20260914/jsm-retirement.md`.
   ⚠ Opening the OLD JSM app after Row Stack forces a full rescan each way (`INDEX_VERSION` 7 vs 5
   since 2026-09-14; 6 vs 5 before) — no cost in normal use, because Row Stack opens JSM's Library,
   Duplicates, Health and Reports screens IN-PROCESS and JSM itself never needs launching.
3. Tile pictures are the mockup's own drawings, rasterised once on the PC (deterministic, theme-free).
4. The Tools tile opens an in-app browser of `/opt/system/Tools/` (nested as today); scripts run through
   the same command EmulationStation uses.
5. PC screenshot harness: `python app.py --root <mirror> --shot out.png --keys "DOWN,A"` renders the
   screen after a key sequence to a PNG, so the look is checked on the PC before a console deploy.
6. A play records itself through a staged `played` op (playcount + lastplayed), applied with
   EmulationStation stopped like the `favorite` and `setting` ops — never a live gamelist write. Without
   it the "Last played" sort, collection and metadata line go stale for every game played from this app.

### Owner rulings of 2026-09-14 (the tuning run) — each with the consequence it carries

7. **Start+Select is removed everywhere; the Start menu is the only exit; long-running work cancels
   with B.** Consequence: no screen may be left with no way out, so every modal and every
   long-running screen needs its own cancel BEFORE a combo is taken away — that is why the keyboard
   gained `EXIT` (item 11b) and the Health scan and fix round gained B (item 2). ⚠ The B-cancel
   of the DELETE round is NOT built: `ui_rounds.delete_ticked` hands the whole key list to
   `deletefs.apply_root` in one call, so there is no safe point between two games without a
   per-key callback in `.rbtv/mirror/tech/gaming/capabilities/tools/game-library/core/deletefs.py` (deployed as `tools/RowStack/core/`)
   plus a partial record in `run_round`. Captured as a task in `../r36h-tasks.md`, deliberately not
   done here.
8. **The screensaver is Row Stack's OWN.** The system's cannot be triggered from here, and this is
   settled, not pending: EmulationStation's screensaver is a feature INSIDE EmulationStation,
   driven by its own idle timer inside its own drawing loop, with no binary, script, service,
   signal or socket anywhere in the captured card config — and Row Stack runs as EmulationStation's
   CHILD, holding the screen while EmulationStation sits suspended, so the only thing that could
   ever start it is not running. Evidence:
   `archives/gaming-records/rowstack-build/rowstack-tune-20260914/out/rows-chrome.md` § (b). Consequence: the Start menu's
   **Screen saver** row opens a Row Stack screen (`saver`) — a black screen with the unicorn from
   the EXISTING sprite sheet drifting on it, ANY button wakes it (until 2026-12-24; since then only
   Select ends the Picture show), `go_back()` puts the screen
   underneath back untouched. No idle timer, no new asset. ⚠ Do not re-investigate triggering ES's
   own; it has been searched exhaustively.
9. **⚠⚠ Row Stack no longer calls the stock ArkOS Wi-Fi / Remote Services scripts — it does the
   work itself.** `_apply_wifi` runs `nmcli radio wifi on|off`; `_apply_remote` reproduces both
   stock scripts line for line (`systemctl enable/disable NetworkManager-wait-online`,
   `timedatectl set-ntp`, `smbd`, `nmbd`, `ssh.service`, `filebrowser`, `pkill filebrowser`) minus
   `systemctl start NetworkManager-wait-online` and the dead `sleep`s. ⚠ That dropped step is
   NOT a wait — it runs `nm-online -s`, which waits for NetworkManager's boot-time STARTUP to
   finish, a state the console reaches once and never leaves, so on a running system it returns
   instantly. Believing otherwise cost two rounds: an ENABLE with no default route was refused
   with no real wait, which made Remote services impossible to turn back on after the radio was
   cycled (owner repro: Wi-Fi off → Remote off → Wi-Fi on → Remote on fails, for the rest of the
   session). `_wait_for_route` now polls `ip route` for up to 25 s and IS the wait; the radio
   being off is still refused instantly, by its own message. **THE COST THE OWNER EXPLICITLY ACCEPTED, and the single most important new trap in
   this file: Row Stack now OWNS behaviour ArkOS owns — `ssh` · `smbd` · `nmbd` · `filebrowser` ·
   `timedatectl`/ntp — and will SILENTLY DIVERGE if a system update changes those scripts.**
   Nothing detects the drift; the two `_apply_*` docstrings naming the script and the date are the
   only marker. If Remote services or Wi-Fi ever behaves unlike the stock Tools-menu entry, compare
   `settings.py` against `../../library/easyroms/tools/Enable Wifi.sh` and
   `../bulk/config/roms/tools/Network/Enable Remote Services.sh` FIRST. ⚠ The switch items' `"path"`
   pairs are no longer executed but are still READ — `describe()` takes the row descriptions from
   `/opt/system/gamelist.xml` by that path and `ui_rows` draws a `Replaces:` line from it; deleting
   them blanks both. ⚠ ssh's `systemctl enable` stays undone, matching the stock script's
   commented-out line: **Remote services is still PER BOOT**, as `../procedures/console-ssh.md` says.
10. **Descriptions live in a side file; the full head/body index split was considered and NOT
   approved.** Ruled: move `desc` out to `descs.json` only (item 13, § Games page data), and
   revisit the rest after a device measurement. NOT built, on purpose: splitting the index into a
   small head (system names + counts) and a games body, and writing only the systems that changed.
   Both would take more off the 1.45 s read and the 2.0 s rewrite, and both change the cache
   contract — the reason to wait is that no figure from this run is device-measured.

## Open

- The buttons on JSM's legacy screens reached from Library management (Health, Reports lists) are JSM's;
  the games page follows the design (L2 tag, R2 collections). Reconciled by decision 1 for game lists.
- "Recently added" uses the file mtime — unreliable on the card by design note; stated in the sheet.
- **Play counts.** EmulationStation is not the launcher here, so a game played from this app records
  itself through the staged `played` op (§ Decisions 6), never by a live gamelist write. ⚠ The console
  has no real-time clock: the `lastplayed` stamp is only as good as the device clock — ES's own stamps
  carry the same limit, so this is not made worse, and it is not fixed here.
- **Wi-Fi and the System row** were cut to simple connections by the owner (§ Status). The "Off at boot"
  state, the driver blacklist and the "Restart needed" rainbow cue are NOT built; the attention standard
  itself stands for later use.
