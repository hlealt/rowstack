> Source: the hub reference page `game-manager.md`, at vault commit `f2a338a456`, blob `d2245e8b878c`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# The parts of the JSM game manager that Row Stack still uses

JSM ("Jay System Manager") is RETIRED (owner ruling R16, 2026-09-14: "JSM is totally obsolete. I'm not going to
use it anymore."). Row Stack replaced it and kept its engines: Health, Fix, the delete round, the scan
and the index, the reports, the tags and the collections. This page keeps the parts of the old hub page that
describe code in this repository; a `tools/JSM/...` path in it is HISTORICAL, never a live location. The
live paths are in `docs/row-stack.md` and `SPEC.md`.

Decided once, 30 Nov 2026 (rule: keep a part when a program here still implements what it describes; checked by
`grep` of the symbol in this repository): kept, the sections below. Left out (stay in the vault with the retired
JSM folder, `areas/gaming/vintage/r36h/reference/game-manager.md` until techmod-archive moves it): "Where it lives" (the JSM
layout), "Console-proven 2026-09-09" (a JSM run log) and, from "v2", the party theme, the Tools-menu picture and the
note about the 2026-09-13 path break of `delete_round.py` (now `engine_path.py`).

## Runtime recipe (proven on-device, reusable for any future full-screen Tools-menu app)

PortMaster's bundled `exlibs` (PySDL2) + `/usr/lib` SDL2 + DejaVuSans font, launched via
`sudo --preserve-env=SDL_GAMECONTROLLERCONFIG_FILE,PYSDL2_DLL_PATH python3 app.py`, then
`systemctl restart oga_events`. No `gptokeyb` — SDL reads the pad itself. Console screen is KMSDRM
640x480@78; the pad reports as `GO-Super Gamepad`, fully mapped
(`areas/gaming/vintage/r36h/memory/20260904-c-jays-library-on-device-game-manager.md`).


## ATTENTION

1. **Never compare the mirror when the console reads the card.** Every count in
   `archives/gaming-records/r36h-build/health-check/plan/judgements/judge.md` (107 systems, 15,372 gamelist rows, etc.) was
   measured against `C:/Users/henri/Documents/second-brain/areas/gaming/library/easyroms/` (the mirror), never the card. Treat that
   run as proof the CODE works, not as a prediction of what the console's own report will say.
2. **`library.py` gets NO code change for Health, ever** (owner ruling D2). Health runs its own
   separate disk walk and gamelist pass inside `health.py`/`health_checks.py`; a count mismatch
   between Health and `library.py` is not a `library.py` bug and must not be "fixed" there.
   `INDEX_VERSION` in `library.py` is never bumped for a Health change.
3. **`blank-picture`'s duration is UNMEASURED on the real device.** It ships in v1, OFF by default,
   with only an estimate; the estimate is not to be trusted for planning a console session until it
   is ticked once on the console and `SPEC.md` is corrected with the real number.
4. **`Export Collections.sh` stays on the card until Health's own collections export is proven
   there.** Deleting it before a successful on-console Health export leaves the owner with no working
   collections export at all.
5. **A report check with `"status": "error"` means UNKNOWN, never zero.** Any PC-side reader of a
   `health-NNNN.json` must not treat a non-`"ok"` check as "0 issues found".

Items 6-16 below are from the original Jay's Library build, before the JSM/Health rebrand
(`areas/gaming/vintage/r36h/memory/20260904-c-jays-library-on-device-game-manager.md`):

6. **Two events per press.** On this pad each press fires a named `SDL_CONTROLLERBUTTONDOWN` AND a
   raw `SDL_JOYBUTTONDOWN`. Handle one kind only, or every "press A then B" logic sees A, A, B, B.
7. **Python on the device is 3.7.5.** No walrus, no `dict |`, no `removeprefix`. Check edits with
   `ast.parse(src, feature_version=(3,7))` before deploying; a syntax error only shows in the app's
   own log after a blank flash on the console.
8. **`keys.gptk` binds only A/Start, B, Select, L1/R1 and the D-pad** — in a `dialog` script X, Y,
   L2, R2 do nothing.
9. **Deploy needs LF.** Files written by Windows tools carry CRLF; strip `\r` on the card copy
   before the first run, or a CRLF `.sh` fails with `bad interpreter`.
10. **`sdl2.ext.init(controller=True)` is not enough — OPEN the pad.** Loop `SDL_NumJoysticks()`,
    `SDL_IsGameController(i)`, `SDL_GameControllerOpen(i)`, or no `SDL_CONTROLLERBUTTON*` event
    ever arrives and the screen looks frozen with no error in the log.
11. **Never key a cache on `id()` of a transient object.** CPython reuses a freed object's address
    at once; a key built from `id(list)` matches the NEXT list and serves stale results. Use a
    counter or a real identity.
12. **Tear SDL down in reverse order, explicitly.** Destroy textures, close fonts,
    `renderer.destroy()`, `window.close()`, then `TTF_Quit`/`IMG_Quit`/`SDL_Quit`. Leaving the
    PySDL2 wrappers to the garbage collector after `SDL_Quit` segfaults on the device (`exit=139`,
    invisible on screen).
13. **`es_settings.cfg` carries the ScreenScraper login in clear text.** Never copy it to the games
    partition or the vault; `es_systems.cfg` (commands only) is the file a launcher needs.
14. **Match `es_systems.cfg` blocks by `<path>`, not `<name>`** — the `dos` folder is
    `<name>msdos`, and `snes` is the name of both `/roms/snes/` and `/roms/sufami/`.
15. **`/etc/emulationstation/es_systems.cfg` is NOT valid XML** — a bare `&` (`2>&1`) in the
    `tools` block. Escape bare ampersands before `ElementTree.fromstring`, or parse block by
    block; a strict parse silently loses all 126 systems.
16. **The card is worked by several sessions at once** — a scan count that shifts by a couple of
    games between runs is another session's delete, not an indexer bug.
17. **`game-library delete` clears applied drop marks (since 2026-09-11).** After a run it removes a
    `drop` entry from `tools/JSM/marks.json` on every MOUNTED handheld card (`known_labels`) once that
    game is on no mounted handheld card; keeps never change, and the preview prints
    `marks.json: drop marks cleared=N`. ⚠ An UNPLUGGED card is not checked — a copy there does not hold
    the mark back (`areas/gaming/vintage/r36h/memory/20260911-i-marks-file-kept-applied-drops-and-archive-instructions.md`).
18. ⚠ **`marks.json`'s `_instructions` is owned by `library.py` `MARKS_INSTRUCTIONS`.** Since
    2026-09-11 `load_marks` rewrites an existing file whose text differs, marks untouched — change the
    constant and deploy, never hand-edit the card file's text (same entry).


## Delete marked — deleting on the console (2026-09-11, `areas/gaming/vintage/r36h/memory/20260911-c-jsm-delete-marked-on-device-and-jsm-sync.md`)

- Home › `Delete marked`: delete all drop-marked games, or choose (all ticked; X unticks all) → confirm. An unticked game keeps its mark. Contract: `jsm/SPEC.md` § Delete marked.
- The delete is game-library's engine, `.rbtv/mirror/tech/gaming/capabilities/tools/game-library/core/deletefs.py`, deployed to `tools/JSM/core/` with `gamelist.py`, `backup.py`, `deletions.py`. Each round appends one line to `tools/JSM/deletions.jsonl`; `game-library rowstack-sync` (and `copy`, automatically) adds the deleted games to the discard ledger for sd1,sd2 — the mirror keeps them.
- ⚠ Re-deploy `tools/JSM/core/` after any change to the game-library core files it holds (`gamelist`, `backup`, `deletefs`, `deletions`, `rowfix`), or the console runs an older engine than the PC.
- ⚠ `deletefs.py` runs on python 3.7.5 — stdlib only, no import beyond `core.gamelist`/`core.backup`.
- ⚠ `copy.run()`'s `jsm_sync.sync_card()` call is what stops a copy re-adding console-deleted games; never remove it.
- ⚠ `absent` and `skipped` (folder) games stay marked after a round by design; only `deleted` ids lose their mark.
- Saves and emulator folders are no longer JSM games (fixed 2026-09-11, `INDEX_VERSION` 3 — § Scan speed below); before that fix 73 of them could be marked and deleted.
- Console-proven 2026-09-10 23:30: the screens and a real delete through the mergerfs union (n64 Resident Evil 2 — file off both cards, row gone, 0 dead rows, mark cleared, record written). The engine also runs under the device's python 3.7 (`verify_root` over SSH).
- ⚠ `app.log` stays EMPTY while JSM runs — python 3.7 block-buffers a redirected stderr, so the `delete round:` lines appear only after exit. An empty log mid-session is not a failed round; read `deletions.jsonl`.
- Console-proven 2026-09-10 23:33: `JSM.sh` restarts EmulationStation after the app exits and removes `.restart-es`; the deleted row stayed out (ES did not rewrite `n64/gamelist.xml`).
- ⚠ Unobserved edge: a game PLAYED in the same EmulationStation session and then deleted in JSM may be written back by ES's exit-save as a dead row (it would not show; `game-library audit` finds it).


## Adversarial review before deploy (2026-09-11, `areas/gaming/vintage/r36h/memory/20260911-i-jsm-review-found-data-loss-paths-before-deploy.md`)

- Run `build/jsm-verify-20260911/` (4 waves, Grok 4.6 + Opus 5): 12 must-fix defects confirmed on real mirror shapes, all fixed, re-verified GO by both models. The fixed build went to card 1 the same day (PC reader), byte-equal, self-checks passing from the card layout.
- ⚠ ES's `ShowHiddenGames` is not set in the backed-up `es_settings.cfg` — whether hidden rows stay out of the menu is the build default, unobserved; check `arcade/pgm.zip` on the console before relying on Health's hide fix.
- ⚠ A green selftest proves only its fixtures' shapes — destructive changes are tested on real rows: same-named root/`Library/` pairs, plain rows, shared art, hidden rows, `.m3u` + disc rows, ScummVM token files.
- ⚠ Delete removes a row only by the EXACT path of a file the plan found (owner ruling, M1); art a surviving row references is never deleted (M3, 2,292 shared files); the media regex is `<(\w+)>([^<]*)</\1>` (M2).
- ⚠ Hidden rows are not JSM games (`INDEX_VERSION` 4, M5) — Disc 2 of a set and BIOS zips are hidden rows.
- ⚠ Delete skips a nested `scummvm/<Folder>/<x>.scummvm` key (M6) and sends a ticked id whose exact file is missing to `absent` (M12); input queued during a round is drained (M4).
- ⚠ Restore never uses a backup with fewer complete rows than the half-written list (M7).
- ⚠ `game-library copy` reads the console's deletion record from EVERY plugged handheld card, skips a dropped playlist's discs and disc rows, and warns when no plugged card holds the record (M8, M9, R1). A torn record line no longer swallows the next round and is reported (M10).
- ⚠ Console deletions are ledgered for every handheld card named by `game-library.json` `known_labels` (sd1, sd2, sd3) — never by adding sd3 to `lists.DEVICE_ROOTS`, which would pull sd3's card snapshot into the game lists (M11).
- Arcade parents with a clone kept on the card are FLAGGED in the delete list and confirm screen (`clones.py`, `areas/gaming/vintage/r36h/memory/20260911-c-jsm-flags-arcade-parents-with-kept-clones.md`): 45 on card 1 (mame2003 39, neogeo 6). The card's `mame2003.dat` held 33 inserted blank lines and failed strict parsing; REPAIRED on the mirror and card 1 2026-09-11 (`../../library/memory/20260911-i-mame2003-dat-had-33-inserted-blank-lines.md`, backups `.bak-fix-20260911`); DATs are still read tag by tag so a damaged one keeps its readable pairs. ⚠ The Pi 3 uses Recalbox's own `arcade/libretro/mame2003*.dat` (healthy) — a fix to the R36H copy never reaches it. ⚠ Parent/clone is per emulator: FinalBurn Neo lists `ssf2t` as its own game, MAME 2003 as a clone of `ssf2` — one DAT per system's default core, never shared.
- UNPROVEN, needs the console: arcade parent/clone breakage after deleting a parent (flagged, never tested); ES honouring `<hidden>`; ES exit-save re-adding a played-then-deleted row; power cut mid-round; concurrent `games.db` writes.


## Health fixes (2026-09-11, `areas/gaming/vintage/r36h/memory/20260911-c-jsm-health-fixes-three-issues.md`)

- After a Health run, `X Fix N` opens the shared tick list for exactly three finding kinds: hide `ZZZ(notgame)` rows, remove dead rows, restore a half-written gamelist (`jsm/SPEC.md` § Health › Fix). The edits are `.rbtv/mirror/tech/gaming/capabilities/tools/game-library/core/rowfix.py`; each round goes to `tools/JSM/fixes.jsonl`; `game-library rowstack-sync` reports the counts.
- Every other finding stays report-only: pictures and descriptions need a PC scrape, duplicates need the owner, the empty-file finding was a ScummVM menu file, settings-type findings touch owner rulings (Health run 5 table in the memory entry).
- ⚠ Dead rows are dropped only by `rowfix.remove_dead_rows` (exact path, disk re-checked at fix time); `deletefs.apply_root` removes rows only for files a delete plan FOUND, so it is not a dead-row tool.
- ⚠ A half-written gamelist is restored from `gamelist.xml.old` before `gamelist.backup.xml` — the Skraper backup predates the console's play history.
- ⚠ Adding a fourth fix kind is an owner ruling (`health_fix.FIX_ACTIONS`), not a code change.
- Deployed to card 1 2026-09-11 (PC reader) after the review's GO; UNVERIFIED on the console: never run there yet.


## v2 — tags, collections, Reports, party theme (2026-09-13, `areas/gaming/vintage/r36h/memory/20260913-c-jsm-v2-tags-collections-reports-theme.md`)

- Contract: `jsm/SPEC.md` § v2; plan and rulings: `build/game-manager/jsm-v2.md`. New files `reports.py`, `es_collections.py`, `prefs.py`, `ui_theme.py`, `ui_popups.py`, `ui_reports.py`, `assets/` (built by `assets/make_assets.py`, not deployed). Deployed to card 1 over SSH 2026-09-13; every self-test passes on the console except Health's 4 environment-bound ones.
- Buttons on the games/detail screens: L1 steps the game's ONE tag (none → delete → broken → rescrape → image → description → category → none; owner ruling 2026-09-13, the first build's tick popup was a misread of the ask) · L2 collections popup · R1/R2 quick collection (preset set in L2) · Start = Surprise me · Select = help on every screen but home.
- **Tags live in `marks.json`.** `delete` IS `"mark": "drop"` (so `game-library marks`/`delete` and Delete tagged read it unchanged); the other tags are a `tags` list beside it. `keep` is RETIRED in JSM (owner 2026-09-13); the old keep records stay and `game-library` still honours them.
- ⚠ **JSM never writes an EmulationStation file while EmulationStation runs.** Collection edits are staged in `tools/JSM/collections-pending.json`; `JSM.sh` hands the apply to a detached `systemd-run` unit (stop ES → `sudo -u ark python3 es_collections.py --apply` → start ES), because stopping ES kills `JSM.sh` itself (it is a child of ES) — `reference/tools-menu.md` § the same kill.
- ⚠ A custom collection only appears in the menu when named in `es_settings.cfg` `CollectionSystemsCustom`; that setting was ABSENT on card 1 (the 2026-09-04 `bad md` collection file exists but is not enabled). `--apply` creates or extends that one setting and never touches another line; `es_settings.cfg` holds the ScreenScraper login, so never rewrite it wholesale.
- Proven over SSH 2026-09-13: a staged collection is written and enabled with ES stopped, ES starts, and a later `systemctl stop emulationstation` did NOT rewrite the collection file or the setting (a marker line survived). UNVERIFIED: that the collection shows in the menu (owner's eyes).
- L2/R2: the pad maps them as buttons `b6`/`b7` in `gamecontrollerdb.txt`; SDL's controller layer delivers them as trigger AXES, so JSM reads `SDL_CONTROLLERAXISMOTION` with hysteresis. UNVERIFIED by a press on the console.
- Reports read every `reports/health-NNNN.json` (10 kept): 0.6 s for all ten on the console. Game-level kinds open the Library games screen; ids no longer on the card are counted, never shown.
- **Franchises** (built later 2026-09-13, not yet deployed): `franchises.json` is ONE curated catalog for every card (261 franchises, `match`/`exclude` phrases), matched against game NAMES by `franchises.py` at each load — no per-card file. Review sheet `build/game-manager/franchise-review.md`. ⚠ A short or common phrase matches unrelated titles ("of Doom", "Mystic Defender", "Rabbit Rampage", "Sonic Wings" = Aero Fighters): every new phrase needs its matches read before shipping, and a false hit is fixed with an `exclude` phrase.
- Owner console check 2026-09-13: every item of the v2 checklist works. Fixes the same evening (deployed, console self-tests pass): the filter's tag field is a tick popup (several tags, any matches); `labels.py` gives systems and report kinds proper names plus a one-line explanation under the kinds list; a "Same game listed twice" report opens EVERY copy (run 12 on card 1: 113 findings → 233 games). ⚠ A Health `dup-title` finding names only the FIRST copy of its group — anything reading reports must expand it (`reports.with_duplicates`).
- Franchises as native collections (owner D3) need no code: filter by franchise, then L2 › X twice on a collection.
- `app.py` split 2026-09-13: Health screens → `ui_health.py`, delete/fix rounds → `ui_rounds.py`; one report-number function, `health.next_run_number`.
- ⚠ `JSM_ES_SETTINGS` REPLACES the device `es_settings.cfg` path (it used to fall back to the device file, so a broken override silently read the console's real settings). Health reads mergerfs `minfreespace` with `os.getxattr` — `getfattr` is not on this ArkOS image. The Health self-test isolates the collections folder (`JSM_COLLECTIONS_DIR`) and the mount list (`health_checks.MOUNTS_PATH`); its 4 console-only failures are gone on the PC, console proof pending.


## Ports are indexed, read-only (2026-09-12, `areas/gaming/vintage/r36h/memory/20260912-c-jsm-ports-indexed-as-folder-games.md`)

- JSM's index sees `ports/` as a **folder-game system**: one game is the top-level FOLDER, id `ports/<Folder>`, weighing the folder plus its launcher `.sh`. 22 ports / 2.7 GB on the mirror were invisible before. Same identity `game-library`'s `verify`/`inventory` use, so a mark travels between console and PC.
- Six ports on the mirror have NO gamelist row and so appear in no menu (Quake, Doom, Wolfenstein 3D, Prince of Persia, Out Run, The Powder Toy); JSM now lists them. `Out Run` (5.9 KB) and `The Powder Toy` (14 B) look like incomplete installs — unverified, owner's call.
- ⚠ **Health still skips ports and must keep doing so.** `_list_systems` (Health's walk) is unchanged; only `_index_systems` opts in. A ports row's `<path>` is device-absolute, so Health's dead-row check would read live rows as dead and its Fix would offer to strip them.
- ⚠ **Deleting a port on the console is refused by design** — `delete_round.run_round` skips a directory id. A drop mark on a port stays marked and is applied on the PC with `game-library marks`; `ports/` is still owned by the PortMaster task.
- Contract: `jsm/SPEC.md` § index.json (`INDEX_VERSION` 5 — the first launch after deploy rescans everything once). UNVERIFIED on the console: never run there yet.


## Health audit fixes (2026-09-12, `areas/gaming/vintage/r36h/memory/20260912-c-jsm-health-audit-and-fixes.md`; run `build/jsm-health-audit-20260912/out/FINDINGS.md`)

A ten-lane swarm plus a four-model verifying panel audited the Health CHECKS and runner (the fixes had
been reviewed on 2026-09-11; the checks never had). Fixed in `jsm/` the same day,
PC-verified on the real mirror, UNVERIFIED on the console:

- ⚠ **OWNER RULE — never press Health › Fix on `dead-row` or `gamelist-halfstate` with an SD card unplugged, or after a run whose report carries `branch-unmeasured`.** With a card out, every menu row pointing at a file on that card reads as dead and Fix arrives pre-ticked; the ROMs survive but the scraped names, play counts and artwork links are stripped. No code can make that safe — it is a rule.
- `union-space` now emits `branch-unmeasured` for a branch whose free space cannot be read (a pulled card) and `minfreespace-unread` when the mergerfs setting cannot be read — before, both were silently skipped under `status: ok`. ⚠ Whether `getfattr` exists on the ArkOS image is UNKNOWN: run `which getfattr` over SSH; if absent, every report will carry `minfreespace-unread` until it is installed or the read is replaced.
- `extension-drift` no longer reports the engine data inside a DOS/ScummVM game folder (`_is_dos_family`, the carve-out `visibility` already used) — 775 real files on the mirror read as junk. `zero-byte` skips a `.scummvm` launcher token (`scummvm/menu.scummvm`, the only real hit).
- `system-counts` returns `status: error` naming the system when any gamelist could not be read or parsed — it published `rows: 0, status: ok` for a torn file. A gamelist that cannot be OPENED (`RunContext.read_failed`) is never `gamelist-halfstate`; only an unparseable one with a backup beside it is.
- A gamelist header naming an unknown XML encoding (`LookupError`) is caught in `library._parse_gamelist`, `accepted_extensions` and `_activity_extras` — one such file killed the app with no report and no browse screen.
- `dead-image` reads the disk for every row (exact-case stat, then the case-insensitive resolve) instead of trusting the index's cached `has_image`, which only refreshes when the gamelist changes. Found 9 real dead pictures on the mirror the cache hid.
- `_reject_zero_op` refuses only a check that returned NO examined block; all-zero counts (an empty card, a pre-scrape library) are a valid `ok` — 9 of 15 checks errored on a valid empty library before.
- `blank-picture` (still OFF by default): directory listings are cached per run (`_listdir`, 92,880 listings → a few hundred), decoding is refused above `PNG_MAX_RAW` (64 MB of rows — a 1.5 MB crafted PNG promised 3 GiB), paletted covers read their `tRNS` transparency (~11 % of covers were always "opaque"), and one bad cover is skipped rather than aborting the run. ⚠ Its on-device duration is still unmeasured.
- NOT changed, panel-refuted: extension case-sensitivity (the device cfg lists both `.bin` and `.BIN`; zero files depend on case).
- Second pass, same day (owner: "even the deferred, if they are improvements"): the duplicate gamelist parse is GONE — `library._parse_gamelist` now carries `favorite`, so Health reads favourite/hidden from the one parse (one file read per system less on the card, and no second read that could disagree with the first); `orphan-saves` reads the walk's `pure_zip` bucket, so a DOSBox Pure `<Game>.pure.zip` whose `.dosz` is gone is an orphan; `DISC_EXTS` gains `.gdi`/`.cdi` (Dreamcast sets without a playlist are grouped); `_REPORT_NAME_RE` accepts 4+ digits and `_write_report` reserves its number with an exclusive create, so two runs at once never overwrite one report; the collections export lists each `custom-*.cfg` once across both folders and reports `unreadable_dirs`. `shown` investigated: no PC code reads the report's `shown` (`game-library status` computes its own) — the SPEC's split (`shown` = rows, `shown + shown_unrowed` = the carousel) stands, no rename. 58 health self-checks.
- NOT changed, owner-deferred: the `snes`/`sufami` alias collapse — `sufami` holds no files and the fix re-keys the settings parser.


## Scan speed and what counts as a game (2026-09-11, `areas/gaming/vintage/r36h/memory/20260911-c-jsm-scan-hides-non-games-and-rescans-only-changed.md`)

- Measured on the console (warm cache, 51 systems / 16,492 entries): full scan **21.7 s** — 35 % in 46k `stat` calls (game size + picture size per game), 23 % gamelist XML parsing; mame2003 2.8 s, megadrive 2.2 s. The index is 18 MB, 9.5 MB of it descriptions.
- `load_index` rescans only changed systems (gamelist mtime), new ones and `force=`; after a delete JSM forces just the deleted games' systems. Measured: n64-only 4.1 s, mame2003-only 5.6 s; reopen unchanged 1.35 s; full 20.4 s.
- ⚠ **Never `json.dump` a big file straight onto the card on the console** — every small chunk crosses mergerfs (FUSE): 8.4 s vs 2.0 s for one `f.write(json.dumps(...))` on the 18 MB index. `library._atomic_write_json` does the single write.
- An unlisted file is a JSM game only if its extension is in the system's `es_systems.cfg` list; unlisted folders are never games (`INDEX_VERSION` 3 — the first launch after the deploy rescans everything once). 73 entries hidden on the console (emulator folders like `mame2003/samples`, `.srm`, Dreamcast `.A1.bin`, `.zip.pre-dosz`, `desktop.ini`).
- ⚠ The `es_systems.cfg` parsers (`accepted_extensions`, `_parse_es_bytes`, `_parse_es_root`) now live in `library.py`; `health_checks.py` re-exports them. Ruling D2 still stands — no `library.py` change made FOR Health; these moved for the index.
- Not done, measured options: skip the per-game picture `stat` (~3 s off a full scan, loses the 0-byte-picture check); drop descriptions from the index (~1.4 s per load+write; the detail screen would read them from the gamelist).


## Diagnose checks (task 90)

JSM Health adds three default checks a PC agent reads from `tools/JSM/reports/health-NNNN.json` after an SSH pull (no card swap). `system-counts` is the contract id: `examined.per_system[folder]` carries `files` (accepted-extension game files), `rows` (gamelist `<game>` rows), `shown` (rows EmulationStation will list), `shown_unrowed` (accepted files with no row, shown by filename), `hidden_rows`. Seat `three-root-check` reads `shown` from this id only. `unticked-systems` names folders that have accepted files but are off the displayed-systems list. `union-space` reports mergerfs mounts, branch order, `minfreespace`, and free bytes per branch (skipped on a PC host). A check with `"status": "error"` is UNKNOWN, never zero.

