---
tags: [r36h, gaming, index]
---

# rowstack — Row Stack, the consoles-carousel program (its own repository, with a private remote)

The redesigned EmulationStation consoles carousel, deployed to the card's `tools/RowStack/`.
Started 2026-09-13 as a copy of JSM (retired); diverges freely. Open `SPEC.md` FIRST — its
§ Status is the live handoff. There are SEVERAL, newest at the top, each kept for history and
marked where it has been superseded; read the top one, then as far down as you need. Run evidence (design rulings, build-seat briefs, reports) is archived at
`archives/gaming-records/rowstack-build/system-view-redesign/`.

| Item | What it is / when to open |
|---|---|
| `README.md` | The page GitHub shows; its pictures are in `docs/readme/` (made-up games, rendered on a computer) |
| `CLAUDE.md` | This repository's router — the rules and triggers for working on Row Stack. `AGENTS.md` points to it |
| `encyclopedia/` | The Encyclopedia: an offline, sourced history of game and home-computing machines, a separate program for the same handheld (its own `make_deploy.py`, `app.py`, `library.py`, `prefs.py`). Open `encyclopedia/CLAUDE.md` first. Its pictures and films (`encyclopedia/data/media/`) are heavy files |
| `.gitattributes` | Names the heavy files git keeps in Git LFS: `encyclopedia/data/media/` and the originals under `icons/gen/` (its tracked texts stay ordinary text) |
| `docs/r36h/`, `docs/make_r36h_guide.py` | The R36H guide, copies of the `device-expert` pages, and the script that writes them (`--check` says whether a copy is stale) |
| `docs/` | The facts and rulings kept with the program, from the old hub documents and the closed runs; `docs/index.md` names each page and its source. `docs/live/` holds four rulings pages that other pages cite |
| `device-scripts/` | What was run on the console on 2026-09-15 and the re-apply set after an ArkOS update (`device-scripts/_index.md`); `boot-splash/` holds the boot pictures byte for byte |
| `engine_path.py` | Where the game-library engine's `core/` is (beside the program, else `GAME_LIBRARY_HOME`, else the tool in the installation); used by `delete_round.py`, `es_collections.py`, `make_deploy.py`. `--selftest` |
| Run records | The program's run records are archived at `archives/gaming-records/rowstack-build/` (closed to agents; never browse it cold). Its current parts are in `docs/` and `device-scripts/` |
| `SPEC.md` | **Open FIRST, always.** The build contract and live status: what is deployed, what is OWED, known traps, the deploy recipe, proven vs unproven |
| `DESIGN.md` | The look and its rulings — colour tokens, layout, skin architecture |
| `SKINS.md` | How to build or adopt a skin — the how-to companion to `DESIGN.md` |
| `app.py` | Program entry point — full-screen PySDL2 app |
| `RowStack.sh` | Tools-menu launcher installed on the handheld |
| `library.py`, `rows.py`, `settings.py`, `prefs.py`, `marks.json` | Core data: scan `/roms` into the index, row/grouping logic, on-device settings and marks |
| `delete_round.py`, `health.py`, `health_checks.py`, `health_fix.py`, `clones.py` | Delete and Health engines — one round of delete or health-fix on the device |
| `reports.py`, `es_collections.py`, `franchises.py` + `franchises.json`, `labels.py` | Reports browser, EmulationStation custom collections, franchise catalog, on-screen wording |
| `ui_theme.py`, `ui_gpage.py`, `ui_popups.py`, `ui_reports.py`, `ui_health.py`, `ui_rounds.py`, `ui_rows.py` | Screen modules — mixins for `app.py`, one per screen area |
| `skins.py` | Loads the skin JSON off disk into the colour/surface roles, and `--check` validates every skin against the contrast floors (PC only) |
| `skins/` | The 11 LIVE skin definitions (`*.json`) + `fonts/` — read `SKINS.md` before adding one |
| `skins/_rejected/` | **The ten skins the owner turned down, kept on purpose as counter-examples** (his ruling, 2026-09-16). `skins.py` only reads `*.json` at the top of `skins/`, so a subfolder never loads. ⚠ NEVER move one back into `skins/` and NEVER edit one — copy it to a new name instead; the file is the record of a decision. Open `skins/_rejected/_index.md` before designing or judging a new skin |
| `assets/` | PC-only asset builders (`make_assets.py`, `make_icons.py`, `make_tiles.py`, `make_tiles_from_theme.py`) and their built output (`icons/`, `tiles/`; `tiles-pictograms/` was deleted 2026-09-16, R8.5). ⚠ `hero.png` and `loading.png` (the old unicorn sprite sheet) are decoded NOWHERE since 2026-09-16 — they sit on disk unused; removing them is a deploy-manifest change, not a file delete |
| `assets/loading-land.png`, `assets/loading-runners.png`, `assets/loading-scene.json` | **The loading screen — THE RACE** (owner-approved 2026-09-28): the landscape strip, the runners' pose sheet and the layout, composed live by `ui_theme.loading_blits`. Built by `icons/icons.py scene`; never hand-edit. The JSON is shipped by `make_deploy.py` (it packs PNG and JSON files at the assets root) |
| `assets/ui-tape-spin.png` | The RETIRED loading cassette's 12-cell sheet (2026-09-16 → 09-28). Decoded nowhere; kept on disk |
| `assets/splash/` | **The 200 pixel-art pictures** shown by the Start-menu **Picture show** (Select) and, one per boot, by the console's boot splash. ⚠ The boot splash runs before the card is mounted and reads its OWN copy under the Plymouth theme — `app.py`'s `pick_boot_splash` copies one across; this folder alone does not change what a boot shows |
| `assets/console-art-owner/` | **Tracked SOURCE photographs the owner supplied for console cards**, named `<system>.<ext>` after the theme's own file names (`fds.png`, `pokemonmini.jpg`). `make_tiles_from_theme.py` builds a card from here IN PREFERENCE to the theme art, cutting the backdrop away by flood-fill. Add a photo here to override any console's theme render — never hand-place the built PNG in `tiles/` |
| `albums.py` | **Picture albums** for Select's Picture show (2026-11-28): lists Standard (`assets/splash/`) and the album folders in `<data dir>/albums/`, the pool of pictures from the albums that are ON, the on/off toggle; each album's `loading/` loading screens - a `.gif`/`.png`, or a PNG-sequence folder (frames + `sequence.json`, `read_sequence`) - (full-screen = exactly 640x480, else a drifting icon) and their pool, THE RACE as fallback. Stdlib only, `--selftest`. Settings > Screen and sound > Picture albums; see `SPEC.md` top status |
| `boot_frame.py` | **The early picture** (2026-12-24): the next start's loading screen as one raw frame in the console's screen-buffer layout, `data/boot-frame.raw`, with its record `data/boot-frame.json` (which screen, its source files, the skin for THE RACE, the buffer layout). Drawn by `ui_theme`'s own loading-screen code into a software renderer after the menu shows and after a settings save, only when it would change; `RowStack.sh` copies it to `/dev/fb0` before Python starts; the start's loading screen is the recorded one while the albums allow it; `device-scripts/boot_logo.py` turns it into the power-on logo. Stdlib only at import, `--selftest` |
| `bench.py` | On-device performance probe |
| `make_deploy.py` | **PC-only. Builds the deploy tarball, and ENFORCES the two deploy rules in code rather than prose.** ⚠ It ships `RowStack.sh` to the card's `tools/` ROOT — that is the launcher both entry points actually run; a copy inside the program folder runs nothing and broke the console on 2026-09-15. It also never carries `menu/`, `skins/` or `data/`. Both rules are asserted, so the build FAILS rather than producing a decoy |
| `index.json`, `summary.json`, `data/` | **PC-run scratch, never the device's data.** Both are produced by running the program or `bench.py` on this desktop: a library scan cache and, under `data/`, a throwaway index + marks copy. The device's real data lives at `/roms/tools/RowStack/data/` (see `SPEC.md`) — a different folder from this vault-local `data/` despite the shared name. All three are gitignored — delete them freely, they regenerate. (`summary.json` joined them 2026-09-15: `app.py --selftest` and `archives/gaming-records/rowstack-build/splash-art-20260915/shot_loading.py` both leave one, and the hub checker flags any file this index does not name.) Do NOT confuse `data/marks.json` with the tracked `marks.json` beside it |
| `icons/` | **The home of all icon work** — the genre, collection and section pictures: the generation method, what each picture depicts, the generated images, and `icons.py`, the only thing that writes the `genre-`/`collection-`/`section-` tiles in `assets/tiles/` (the `console-` ones are `make_tiles_from_theme.py`'s). Open `icons/CLAUDE.md` before making or changing any picture. ⚠ The artwork is GENERATED pixel art since 2026-09-15 (the System and Genre rows: realistic renders since 2026-09-28); the hand-drawn era is gone |
