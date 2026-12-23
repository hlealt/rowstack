# Adding games

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

Result: a game goes from wherever it was found to the library on the PC, in its final container and under its system's naming convention, and from the library to the cards that place its system, with each stage checked.

Inputs: the game or batch, its system, and where it is now (a download, a file the owner holds, a card). When the system is not known, ask: a game's system decides its container, its folder and its cards. Read [card-safety](card-safety.md) before any card is touched, and running-game-library for how and where the tool runs.

## The executable sequence is in the tool

Run `game-library guide <trigger>` and follow the printed MUST sequence; it cannot drift from the verbs it names. This page is the reference behind it: where things live, what each stage needs, and what never to do. Every guide starts and ends with `game-library status`.

| Trigger | Run it when |
|---|---|
| `batch-done` | A download batch has finished, before anything leaves the inbox: verify the files are real games, stage them in their final container, the owner scrapes them in Skraper, `game-library merge <system>` folds them into the library |
| `card-in` | The owner says the card is plugged in: `copy <system>`, `verify <system>`, `marks` for keep and drop calls made on the console, eject: The owner's step, through Windows before he pulls the card (unproven) |
| `scrape-empty` | A scrape returned nothing for a system, or the same titles miss twice (scraping-pictures) |
| `handoff` | Work is leaving the session unfinished (keeping-the-device-records) |

**Switch:** before downloading, adding or copying a Switch game, read the Switch note: the emulator does not open the format most of them arrive in.

## The stages

A game moves `proposed → wanted → downloaded → staged → scraped → merged → placed`, with the exit `ruled off` and a loop back to `wanted` when a merged game's file is proven broken (broken-games). A stage is read from where the file sits, never stored as a status.

| Stage | Tool and command | Done looks like |
|---|---|---|
| `proposed` | A row of `lists/_proposals/<system>.md`; the owner rules on it. How the tool records that ruling is not documented consistently in the sources; ask him | He ruled it wanted or off |
| `wanted` | `game-library queue shopping-list` prints the download list | The title is on that list |
| `downloaded` | downloading-games; an ordered bulk fetch is `game-library fetch --manifest <file>` | The file sits in `inbox/<system>/` |
| `staged` | Compaction first (below), then `game-library guide batch-done`. `game-library verify --files inbox/<system> --deep` must pass before a batch stages | Only final containers sit in `staging/<system>/`, with no media yet, named by the system's convention; nothing is renamed after staging |
| `scraped` | Skraper (scraping-pictures) | The staged system folder carries media |
| `merged` | `game-library merge <system> --apply` (new games); `artwork` for copies of games the library already has. Both write in `staging/`, where the harness blocks an agent: the agent previews, and the owner runs the `--apply` from the agent's exact command (scraping-pictures, "Staging is clean before and after every session") | The file is in the library. Then `game-library inventory scan mirror`, and after it `game-library db scan-in --root mirror` (scan-in loads the snapshot and never reads the disk; it refuses when the disk holds a game file newer than the snapshot). `game-library audit <system>` shows no new shared on-screen name: merge refuses to create one |
| `placed` | `game-library copy <system> --card LABEL --apply`, the only copy-to-card path ([filling-a-card](filling-a-card.md)). The one exception is the RP6: reaching the RP6, section 6, says what an agent may write there by `adb`, and under which conditions. | `game-library verify --card LABEL` shows the file on that card and copy's `name_collision` count is 0 |
| `ruled off` | `game-library delete`, `db place`, `db reason set` | A `rulings` or `placement` row with `off` and a reason code; a ruling without a reason is refused |

The staging shape is portable: `<root>/<system>/`, final containers, `gamelist.xml` and `media/`. Skraper scrapes it where it sits, and every stage and convert verb takes `--root <path>`, so it runs on any folder of that shape. When the library itself is out of reach, the read-only lookups that still work are the downloader's `sources.json`, the genre standard (`genres/`), the card scans and `games.db`.

## Where things are

The library is `areas/gaming/vintage/library/` on the PC. Its game folders are git-ignored and exist only there.

| Folder | What | Rule |
|---|---|---|
| `easyroms/<system>/` | The library: one folder per system, with games, menu files and pictures. The source of truth every card is copied from | The tool's help calls it the mirror |
| `inbox/<system>/` | Every new download lands here, in the same system folder names as the library | Files move out and never copy; the system folder is removed when emptied |
| `staging/` | Shared with Skraper; the only folder it scans | Holds only what the current scrape needs (scraping-pictures) |
| `jogos/` | Raw manual downloads, untouched | Never listed whole |
| `tools/` | Skraper portable and `chdman` | — |
| `lists/`, `genres/` | The curated game lists and the genre standard | Tracked in git |

Never list a bulk folder whole; `game-library inventory` and `game-library status` say what is where.

## Compaction: the container each system enters staging in

A file enters `staging/` only in its system's final container; `merge` and `import` refuse any other. Check a file's health first: a zero-filled file passes a size or first-block test, so check the container's magic at byte 0 (`\0PBP`, `MComprHD` for CHD, the sync bytes of a 2352-byte bin), then convert, then verify.

| System | Container and tool | Trap |
|---|---|---|
| psx, dreamcast, segacd, saturn, pcenginecd, neogeocd | `.chd`: `game-library repack <system>`, with `chdman` under it (`chdman createcd -i x.cue -o x.chd`, then `chdman verify -i x.chd`, exit 0) | Skraper sees `.chd` only where its per-system extension list carries it. Never feed `chdman` a `.cdi` or a 2336-sector `.gdi`: extract to bin/cue first. Some PBP files cannot be converted by extraction: game-file-layout |
| psp | `.chd` for `.iso`; `.cso` stays | Never strip the `UPDATE` folder |
| dos | `.dosz`, one per game (packaging-dos-games) | A `.zip` is not in the console's DOS extension list and would not launch; Skraper needs `dosz` added to its DOS extension list |
| scummvm | One game folder | Several DOS-era games are packaged as ScummVM: they are `scummvm`, never `dos` |
| ports | One game folder, copied whole by hand | `merge` and `copy` do not sync ports; the identity is the folder, never filter by extension |
| naomi | `.zip`, plus a same-named disc folder for disc sets | The zip and its folder are one game for import, store, copy, verify and delete |
| atarijaguar | A loose dump | The reader reads no zip |
| arcade, mame2003, neogeo, cps1, cps2, cps3 | The `.zip` romset as shipped | The filename is the romset code the emulator expects; never rebuild a romset zip or split a clone from its parent or BIOS |
| n64 | `.zip` | A card that keeps n64 loose (its registry entry `keep_loose`) gets each game extracted from the library zip by `copy`; see filling-a-pi-3-card |
| Every other cartridge or tape system (nes, famicom, fds, snes, sfc, gb, gbc, gba, megadrive, sega32x, mastersystem, gamegear, sg-1000, pcengine, supergrafx, atari2600, 5200, 7800, lynx, coleco, intellivision, vectrex, msx, msx2, c64, vic20, amstradcpc, apple2, zxspectrum, ngp, ngpc, wonderswan, wonderswancolor, virtualboy, pokemonmini, gameandwatch) | `.zip`: `game-library repack <system>` | — |
| easyrpg | As shipped; no container ruling covers RPG Maker packages | Ask the owner |

`repack` opens a zstd zip (compression method 93) through 7-Zip. Python's `zipfile` cannot; `C:\Windows\System32\tar.exe -xf` reads it too. Extract nothing else: only Nintendo DS `.7z` (DraStic reads no archive) and Jaguar (raw `.j64`) are unpacked. Archive support is per core, not global.

## Naming each system's files

A file is staged under the convention its system uses, and nothing is renamed after staging (game-file-layout holds rule 5 and the on-screen names).

- Plain titles (rule 5) for most systems, including dos, whose plain titles ScreenScraper matches against `.dosz` names.
- Region tags kept (No-Intro or redump names): c64, fds, intellivision, msx, msx2, neogeocd, pcengine, pcenginecd, sfc, supergrafx, vic20, wonderswan, wonderswancolor.
- Romset codes, frozen: the arcade family.
- Folder games, identity is the folder name: ports.
- Mixed, no convention ruled: gamegear, gb, gbc, ngpc, saturn, sg-1000, virtualboy. Ask the owner which to follow.

These are the dominant conventions measured over the library; re-measure before relying on them for a system that grew.

## Rules for every stage

- **One game, one copy, one system folder.** A game already in the library is never downloaded, staged, merged or copied again. Check recursively: `Library/` is a live bucket, and a top-level listing alone sees a small part of a system. Compare on a normalised name (strip `(...)` and `[...]`, lowercase, drop punctuation and a leading "the" or "a"), because library names drift from download names. Match staged user downloads by content (CRC32 of the inner ROM for compressible formats; exact byte size for n64 and snes); a same-title file with a different checksum is a different region or revision, so surface it to the owner instead of merging it.
- **The inbox and staging are waiting rooms: files move through them, never copy.** Download → `inbox/`: write. `inbox/` → `staging/`: move. `staging/` → library: move. Library → card: copy, the one copy in the chain, because the library keeps everything. Both folders end every batch empty (staging apart from the `_keep.zip` marker of each system folder). The one narrow exception is a scrape-alias copy that stands for a library file (`scrape-empty`), which is deleted by name after its pictures are mapped back. Never delete a directory under `staging/`, and never remove a file from `inbox/` that you did not place there.
- **Library first, card second.** Run the stage on the library, then copy to the cards that place the system. Convert a container (PBP to CHD, CDI to CHD) on the library first, then sync it to every card that carries the system; never convert on a card.
- **Preview first.** Every verb only previews until `--apply`. After `normalize`, preview again; it must report zero renames, archives and orphans, and if not, apply again.
- **Never `normalize` a system that holds multi-disc games or a system already scraped.** (Recorded for `normalize-system.py`, the script that `normalize` absorbed; preview first and read what it would archive.) It strips `(Disc N)` and archives disc 2 as a duplicate, and it reverses hand fixes to its title-caser; any rename after a scrape orphans the artwork. Never run it on `bios`, `ports`, `themes`, `tools`, `dos` or `scummvm`. Never rename arcade zips, and never delete-sync a card (robocopy `/MIR`).
- **A dedupe is read, not trusted.** Re-run the preview and read which file it would archive, not only the totals; a one-day-old count already had the wrong survivor. Byte-identical files do not say which copy to keep when two folders hold one platform (`nes` and `famicom`): name the curated folder from the list file's header before dropping either. A same-stem file with another ROM extension (`.sfc`/`.smc`, `.nes`/`.unf`, `.md`/`.gen`) is a second dump, not a save. Hash through wrapper archives. A clean verification proves a dedupe ran correctly, never that it kept the right copy.
- **The drop ledger wins.** The `off` rulings in `games.db` say which games must not be on which card; `copy` skips such a game (counted `discarded`) and `verify` counts it `dropped_from_card`. The lists' `DROPPED` cell is only the download state, so record a drop in the ledger when it is ruled (`game-library inventory discard add`, with `--roots` naming the root), or carry a list across with `inventory titles import` then `titles sync-discards --apply`. A drop ruled only in a list protects nothing. A replacement for a deleted game arrives as a new game: the old record keeps its `wanted` ruling, and `copy` does not skip the new file.
- **Placement rule: `game-library placement` says which systems belong on each card (`full`, `partial` or `off`), and the store wins over any table written in a page.** `copy` refuses a system that is `off` for the target card, and nothing overrides it.
- **A per-card `off` is a drop only on the card that places the console; decide by `placement`, never by reason code.** Many `off` rulings are placement artefacts ("console lives on card 2"), and they carry the same reason code as genuine drops.
- **Multi-disc games.** `game-library discs` pairs two discs only when the text after `(Disc N)` is identical; a per-disc label makes each disc a single. Name an incoming disc to match its sibling before import (in the inbox) and rename the sibling on every root that holds it. `import` routes a disc of a curated-list game to the system root beside its sibling.
- **Card-only games are imported, never deleted from the card.** `verify --card` lists them as `to_import`, which is name-based: check the ROM identity (`game-library dupes --rom <system> --root <LABEL>`) before importing, because library dedupe leftovers on a card read as card-only. `import <system> --from-card LABEL` brings them in, preview first.

## Lists after a change

`game-library lists --apply` refreshes the machine-owned columns of the lists from the library, never from a card, so a list says what the library holds. A list and a card legitimately differ:

| Difference | Why |
|---|---|
| A system is absent from a card but present on another | It lives on the other card by design |
| A row reads `DROPPED` | The game is ruled `off` on the library and no library file exists. Never re-fetch. The cell is derived and reads `HAVE` again once a file is linked to the title |
| A row reads `MISSING` but the game is on the console | The library lacks a copy the card has: a gap in the library, not a list bug |
| `Match in library` ends `· rejected` | The matcher's guess was refused; the row stays `MISSING` (`lists/_FORMAT.md`) |
| `Duplicate` ends `· different game` | Two unrelated games sharing a title: never drop one to save space |

`lists` skips `ports`.

## A success line is not proof

Four write paths once reported success while writing nothing or the wrong thing. After any copy, rename or merge, confirm the file is on the card, the row exists and the row's path resolves; verify per title, not per run. Timestamps are meaningless between a card and the PC, because the handheld's clock runs ahead, so any comparison that reaches for the modification time is wrong: compare size, then content. "The menu file parses" and "the menu file works" are different checks: parse every menu file, and resolve every row to a file on disk. After the first copy into a system folder that had no menu file, check the destination menu file.
