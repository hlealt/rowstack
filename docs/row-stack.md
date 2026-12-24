> Source: the hub reference page `row-stack.md`, at vault commit `f2a338a456`, blob `e6ed257ecd91`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root. `SPEC.md` is the build contract and the live status; this page is the durable facts. A fact is on one of the two: a check on 30 Nov 2026 found one heading in common and no block of text repeated (see `docs/index.md`). This page can lag the code: the example above, `INDEX_VERSION`, is the one found.

# Row Stack (the carousel replacement) — durable facts

## Search filter, and the Franchise filter's catalog path (2026-11-08, deployed over SSH, not yet seen by the owner)

Every games page's Filters sheet starts with **Search**: A opens the letter keyboard, the count `N of M games` updates under the key grid while typing, OK or Start applies; the match is a substring of the normalized name (accents, case, punctuation ignored). Record: `../rowstack/SPEC.md` top block; `archives/gaming-records/rowstack-build/search-filter-20261108/`.

- ⚠ **The catalog `franchises.json` is read from the PROGRAM folder (`asset_dir`), never from `data/`.** `App.franchises` read it through `app_dir` (the data folder since 2026-09-15), found nothing, and the Franchise filter offered only "Any" for seven weeks with no log line (`areas/gaming/vintage/r36h/memory/20261108-i-franchise-filter-read-its-catalog-from-the-data-folder.md`).
- ⚠ A filter offering only "Any" with no error means its source loaded EMPTY: check the path the program reads, not the one the deploy writes.
- ⚠ `franchises.load_catalog` hides an absent or broken catalog as `[]` (inherited, unchanged).

## The Type filter and the tag it reads (2026-10-06, on card 1, never run on the console)

Every games page has a **Type** filter, beside Played: Any / Commercial release / Hack / Fan
translation / Pirate / unlicensed / Homebrew / Prototype - one choice at a time, like every Row
Stack filter. Row Stack reads the value from the game's own row of the card's `gamelist.xml` —
`<gametype>hack</gametype>` (`translation`, `pirate`, `homebrew`, `prototype`); no tag = a
commercial release — into its index record (`gametype`; index version 11, so the first start after
the deploy rescans every console once). Row Stack never writes the tag: the library does, with
`game-library gametype apply --file <list> --card EASYROMS --card ROMS2 --apply` (cards in the PC reader;
the store's `games.kind` is the source, the mirror's menus carry the same tag, and `game-library copy`
brings a new game's row across with its tag). The list is
`../../library/build/hacks-tag-20261006/types.json`; what each value means, the precedence and what
is deliberately NOT a value: `../../library/reference/library-layout.md` § Game types.

- Row Stack's own menu writes keep the tag byte for byte (favourite, play history, Health's hide
  and remove-dead-row): PC selftest in `es_collections.py`.
- ⚠ **EmulationStation and Health's gamelist restore rewrite a whole menu file and may drop it.**
  EmulationStation runs only when opened from the BaRT rescue menu; whether this ArkOS build keeps
  a tag it does not know is UNPROVEN on the device. After either one, with the card in the reader:
  `game-library gametype status --card <LABEL>` (a lost tag reads `missing`), then the `apply` line above —
  it only puts back what is missing.
- ⚠ The two-minute test that settles it (owed, owner + card reader): open EmulationStation from the
  BaRT rescue menu, launch one hack, quit, shut down properly; card in the reader: `game-library gametype
  status --card <LABEL>`. `missing=0` = this ArkOS build keeps unknown tags. Record the answer here.
- Contract and status: `rowstack/SPEC.md`, top block. Trail: `../../library/memory/20261006-c-one-type-per-game-in-the-store-and-the-menu-row.md`.

## Rating order and inherited play dates (2026-09-29)

Rating sort on every games page now uses the exact numeric grade shown (best first, unrated last),
not the rounded five-star value used only by the Rating filter. The source change was deployed to
card 1; on-device `app.py --selftest` passed, and the service restarted active with an empty log.
The owner confirmed Rating sorting works on the handheld on 2026-09-29. The NES menu itself originally contained six `lastplayed`
values from 2019 and one from 2018, identical on the device and in the mirror. Row Stack read
those inherited values unchanged; the records did not establish who played the games. At the
owner's request, `game-library clear-play-dates --apply` removed all dates from active menus: 838 in
the local mirror and 499 across both R36H cards. On follow-up the owner asked to clear counts
too: `--include-counts` removed 836 local and 497 device `<playcount>` fields. A second scan
found zero of either field. Ratings and favourites remain; historical `_normalize` working copies
are outside the active-menu scope. The command stops Row Stack during the edit, invalidates
affected cache entries and restarts it. New plays write both fields again. Evidence:
`areas/gaming/vintage/r36h/memory/20260929-i-rating-sort-rounded-grades-and-nes-old-play-dates.md`,
`areas/gaming/vintage/r36h/memory/20260929-c-last-played-dates-cleared.md` and
`areas/gaming/vintage/r36h/memory/20260929-c-play-counts-cleared-and-sort-added.md`.

## Most played sort (2026-09-29)

The shared games page offers **Most played** in its Sort sheet for consoles, collections and
genres. It orders by numeric `playcount`, highest first, then title for ties. Missing or invalid
counts behave as zero, consistent with the Played filter. Immediately after the history reset,
all games tie at zero; the order becomes useful as new plays are recorded. The source was deployed
to card 1 after comparison with the installed file showed only this feature's changes. Local and
device `app.py --selftest` passed; the service is active with `NRestarts=0` and an empty log.
Owner screen confirmation remains pending.

> ✅ **Row Stack IS the console's front-end since 2026-09-15** — the console boots straight into it, EmulationStation never starts (rescue only, from BaRT option 1). A crash restarts it; three fast crashes open the blue BaRT menu. Design, owner rulings and proof: `areas/gaming/vintage/r36h/memory/20260915-c-the-console-boots-straight-into-row-stack.md`; the run: `docs/standalone-boot.md` § 11. What it changed inside Row Stack: § Standalone front-end, below.

> ✅ **`INDEX_VERSION` is 9 since 2026-09-15 late night** (was 7) — per-console cache load, write-through, save-at-game-end. Data layout, deploy contract and device numbers: § "Load only the list you entered" below and `areas/gaming/vintage/r36h/memory/20260915-c-row-stack-reads-only-the-list-you-entered.md`.

> ✅ **Network details is a native Row Stack pop-up since 2026-09-16** — no stock blue multi-screen
> flow. It opens in place like **About this console** and shows the same-Wi-Fi address, router, DNS,
> Remote access, Tailscale state and Tailscale address on one screen. Record:
> `areas/gaming/vintage/r36h/memory/20260916-c-network-details-native-popup.md`.

## Standalone front-end — what changed in Row Stack (2026-09-15 night, deployed, owner-proven)

- **No Exit.** The Start menu's Exit row is gone; leaving is Turn off / Restart. **Turn off, Restart and Sleep live in the Start menu** (moved off the Device card, owner ruling) behind the same Yes/No confirm the System row uses (`settings.POWER_ITEMS`, `ui_rows.handle_pending_confirm`).
- **Staged edits are written before every start and by Turn off / Restart** (`RowStack.sh` `save_staged` / `RowStack.sh --save`), only while EmulationStation is not running, capped at 60 s. Proven: two staged collections written at a start; a favorite written by Start › Restart.
- ⚠ **`es_collections.apply()` settles the pending file BEFORE any `script` op runs** — a script restarting the service this apply runs inside would otherwise replay the restart at every start.
- **`app.py` closes the Plymouth splash right before `init_sdl()`**; `RowStack.sh` writes no "Starting Row Stack..." text (it would flash between the unicorn and Row Stack's loading picture).
- ⚠⚠ **`pgrep -x emulationstation` never matches** — use `pidof emulationstation` (`RowStack.sh` does).
- ⚠⚠ **Deploy backups go to the PC, never beside the file on card 1** — 390 KB of on-card backups pushed card 1 under the `/roms` reserve and Row Stack could not create its log (`areas/gaming/vintage/r36h/memory/20260915-i-card-1-under-the-union-reserve-stopped-row-stack-starting.md`). Pre-change copies of this night: `archives/gaming-records/rowstack-build/rowstack-standalone-20260915/out/card1-rowstack-backups-20260915/`.
- ⚠ Pre-existing, not fixed: `_draw_section_confirm` draws "A choose · B cancel" half outside the panel for a four-line description; the games page of an own collection shows 6 of 8 control lines under its 8-row Start menu.
- **EmulationStation's per-game speed imported (2026-09-15 late night, deployed, owner-proven on the console):** Row Stack now sets the owner's governor itself at launch (the speed part of `perfmax`/`perfnorm`, without their loading picture or audio-config swap). Contract and file list: `../rowstack/SPEC.md` top status block; run record: `archives/gaming-records/rowstack-build/rowstack-speed-import-20260915/`.

## Load only the list you entered — per-console cache, v7 → v9 (2026-09-15 late night, deployed, owner-proven)

Run: `archives/gaming-records/rowstack-build/rowstack-slices-20260915/`. Contract and device table:
`../rowstack/SPEC.md` top status block. Memory entry:
`areas/gaming/vintage/r36h/memory/20260915-c-row-stack-reads-only-the-list-you-entered.md`.

- **v8 — the index is a skeleton, the records are slices.** `data/index.json` (~40 KB) holds only
  per-console counts, bytes, gamelist mtime and genre tallies. The records live one file per
  (console, genre) at `data/slices/<system>/g-<slug>.<md5>.json`; per-console descriptions at
  `data/descs/<system>.json`. One copy of the data serves both the console pages and the genre pages
  — entering a console reads that console's slice files, entering a genre reads that genre's slice
  file from every console. A slice is rewritten only when its bytes actually change (`_write_if_changed`),
  so playing one game rewrites one slice, not the console's whole set.
- **v9 — the writer updates its own cache; a flag index serves Favorites and Last played.**
  `es_collections._apply_game_ops` calls `library.update_records` right after each gamelist write, so
  the launch after a game rescans nothing instead of re-reading the console. The skeleton also carries,
  per console, which games are favourites and which are played (`fav`/`play` lists), built in the same
  pass as the counts beside them — `library.load_flagged` opens only those games' slice files. **All
  games, Health, the reports and the delete rounds still take the full read** (owner ruling — a flag
  can be on any console).
- **The save moved to the end of the game.** `App.launch` calls `App.save_staged` right after the
  emulator exits, running `RowStack.sh --save` (the same shell function the start-up net and the
  power rows use) behind the "Saving your game…" loading picture — `Popen` + a ~50 ms repaint/event-drain
  loop, its own 75 s cap. `RowStack.sh`'s save-before-every-start STAYS as the safety net for a crash,
  a flat battery or a kill mid-game, none of which reach `App.launch`'s call.
- ⚠ **Any doubt sends ONE console to a full rescan, never the whole card**: no skeleton, wrong root,
  an unknown console, slices that will not read back, an unknown game id, or a failed write all call
  `library.mark_stale` (an mtime of `-1`, which no real mtime can match).
- ⚠ **No copy of a gamelist is kept, however many games are played.** `_apply_game_ops` writes the
  list through a temporary file and `os.replace`, so the write lands whole or not at all; a copy
  beside it on every play would have refilled the same 100%-full-card trap as
  `areas/gaming/vintage/r36h/memory/20260915-i-card-1-under-the-union-reserve-stopped-row-stack-starting.md`.
- ⚠ **The launcher path check must look ABOVE the program folder too.** The live launcher is
  `/roms/tools/RowStack.sh`, one level above `tools/RowStack/` — see § "THE LIVE LAUNCHER" above. A
  self-test that opens `RowStack.sh` only beside `app.py` passes while the console's actual launcher
  goes unchecked.
- **Correctness gate, run twice (v8 and v9):** all 47 consoles, all 27 genres and all 77
  landing-screen numbers identical to a fresh `library.scan` of the card.
- **Left undone.** All games / Health / reports: ~1.9 s, owner-accepted regression. Favorites / Last
  played COUNTS lag a staged star by one launch (the list itself is right, via the existing staged-op
  overlay). `App.franchises` still full-reads.

Row Stack is the R36H's redesigned console-selection screen, built as a full-screen Python 3.7.5 +
PySDL2 program: four rows — Genres, Collections, **Consoles** (home, grouped by maker), System — plus
one games page with filters, sorts, tags and collections. Iteration 1 replaced the EmulationStation
carousel's JOB and launched from the Tools menu (owner ruling 2026-09-13); since 2026-09-15 it replaces
EmulationStation itself — the console boots into it (see the top of this page).

The design it implements: `archives/gaming-records/rowstack-build/system-view-redesign/design.md`. The contract, the live build status
and every decision: `rowstack/SPEC.md` — **open that first** before touching
the code.

## ⚠⚠ BEFORE adding, removing or wording ANYTHING in the System row

Open **`docs/menu-absorb-rulings.md`** first. It is the owner's own
judgement about which parts of the underlying console belong in Row Stack and how they must read,
quoted from what he actually said while using it, with what each ruling implies for cases he has
never been asked about. The code is recoverable from git; that page is not.

Its doctrine in one line: **bring a setting into Row Stack when he might change it and its state can
be read; bring it DIRECTLY when a command can set it without a dialog; delete it from the card when
he says he does not use it; and word it so someone who does not know how the console works can tell
what it does and when to reach for it.**

The eleven rulings it records, in short — each with his verbatim words on that page:

1. **"Delete" means the program comes off the card**, not just the row. Back it up to the Desktop
   first, unless he waives that for a specific item.
2. **A description says what it does and when to use it. Nothing else.** No file, folder, script,
   service or command name. A true statement that leaves "so what?" unanswered is a bad description.
3. **A label must carry meaning, not a degree.** "More" and "Most" shipped and could not be read.
4. **Use the common icon, not the word**, and let a row that LEAVES Row Stack look different from a
   folder that goes deeper.
5. **Break up a composite program and surface what is buried** — standing instruction, and he names
   performance as where it matters most. ⚠ Prefer LIFTING each setting's own command over forking
   the original, even though he permits the fork: a lifted command cannot be orphaned by an update.
6. **Toggles wherever a thing has two states.** The limit he need not be told: a stock script that
   opens its own dialog cannot be driven headlessly, so it becomes a row that SHOWS its state.
7. **Names must be true, not merely short.** He supplies the accuracy test himself and accepts "no,
   because" when the reason is a fact.
8. **Group a setting with the thing you do with it**, by subject rather than by kind.
9. **Few cards; sub-folders only at critical mass.** Only one card is fully on screen at a time.
10. **Cleanup is an objective in its own right.** Surface dead weight with what it is and what it
    costs; he rules quickly.
11. **He reasons about his own hardware.** When a deletion would break something he owns, give him
    the fact and let him rule — do not protect him from the decision.

That page also carries the CATALOGUE of what is still not surfaced and what each one would take.

⚠ **It also lists three "row types Row Stack does not have yet". One of those three is wrong:** a
picker whose options come from DISK already exists and is already in use — `_sync_tools_items()`
(`settings.py:647-660`) fills the "Every tool" folder from `/opt/system/Tools`, and
`_sync_theme_items()` (`settings.py:716-725`) fills the skin list the same way. Only two are
genuinely missing: an INFORMATION row (text, no action) and a CONFIRM step. The confirm step is the
one that matters — `danger: True` today only colours the row and adds a red chip
(`ui_rows.py:834, 917-918`); **pressing A on a dangerous row fires immediately**, even though that
run's `plan.md:58, 146, 212` said a confirm would be built.

### ⚠⚠ A SECOND rulings page now governs this row — read it too

**`docs/live/start-menu-rulings.md`** (2026-09-14) records twelve further
rulings, R1-R12, from absorbing EmulationStation's own START menu. **Two of them override what you
just read above**, so never act on the eleven without checking these:

- **R12 overrides ruling 9 (few cards).** The owner chose TWO new cards — "Screen and sound" and
  "Emulators" — having been shown that this costs him the most presses per trip. Eight cards is his
  decision, taken with the cost in front of him. Do not cite ruling 9 against it. Ruling 9 was about
  avoiding needless nesting, not a hard cap.
- **R9 reverses half of R2 (same session).** Row Stack's idle behaviour is dim then screen OFF; the
  owner then chose to leave EmulationStation's own screensaver ALONE rather than degrade Row Stack's
  to match a limitation of the program he is replacing.

Its own reusable doctrine, beyond the eleven: **the test for a row is how often he would change it,
not whether the old menu had it** (R4) — a set-once value is tuned once, recorded, and given no row.
And **Row Stack is not held back to the console's level** (R9): where the old system cannot do what
Row Stack can, Row Stack does it anyway and the old system is left as it is.

## Where it lives

- Source: `rowstack/` — a whole COPY of JSM taken 2026-09-13, then diverged
  (owner: "think of keeping this jsm copy as git history"). JSM (`archives/gaming-records/jsm/`) is FROZEN:
  nothing in it points here and it is never edited for Row Stack's sake. The run evidence that built it
  (design notes, mockup, seat prompts, per-run reports) stays at `archives/gaming-records/rowstack-build/system-view-redesign/`.
- On the card: code at `/roms/tools/RowStack/`, launcher `/roms/tools/RowStack.sh` at the tools ROOT
  (the owner-built-launcher rule, `reference/tools-menu.md`). Menu entry + description picture already
  prepared in `bulk/config/roms/tools/menu-reorg/options-gamelist.xml` +
  `desc-img/tools-rowstack-sh.png`.
- Deploy runbook: `archives/gaming-records/rowstack-build/system-view-redesign/out/deploy-runbook.md`.

## What it keeps from JSM, and what it replaced

Kept and reached from the System row's **Library management** section, IN-PROCESS (JSM itself never
needs launching): Library/Explorer, Duplicates, Delete tagged, Health, Reports. Deleted from the copy:
JSM's home menu, consoles list, games list, detail screen and its filter/sort panels — the games page
does all of that on one screen.

## Data lives in Row Stack's OWN folder — moved off JSM's 2026-09-14 (owner ruling R16)

`RowStack.sh` launches with `--data "$APP/data"`, i.e. **`/roms/tools/RowStack/data/`**.
`index.json`, `descs.json`, `marks.json`, `prefs.json`, `deletions.jsonl`,
`collections-pending.json` and `reports/` all live there.

**It used to be `/roms/tools/JSM/`**, because Row Stack was forked from JSM and the PC `game-library` CLI
already read that path. JSM is now retired and deleted, so the data moved and `game-library` was taught
the new path in the same change — which is exactly what the old version of this section said was the
only safe way to do it.

⚠ **A `data/` SUBFOLDER, never the program folder root.** `rowstack/SPEC.md` § Deploying clears stale
program files with a `-maxdepth 1 -name '*.py' -delete` sweep; data one level down cannot be caught
by it. **`data/` joins `menu/` and `skins/` as a folder a deploy must NEVER delete.**

⚠ **Both sides move together or neither does.** `game-library`'s `marks_file` and its deletions reader
point at the same place. If only one side moves, the PC reads nothing and reports **no marks** —
silence that looks like a real answer rather than a failure. There is deliberately **no fallback** to
the old path, so a half-finished move breaks loudly.

⚠ **This also fixed a live defect.** `settings._app_dir()` used to return the PROGRAM folder while
the data sat in an unrelated one, so nothing could derive the data path — it silently degraded a
verification to "all 65 systems, alphabetical" during the 2026-09-14 deploy. `<program>/data` is
derivable, so the helper is now correct rather than merely unexercised.

The move runbook, for the device half:
`archives/gaming-records/rowstack-build/rowstack-start-menu-20260914/jsm-retirement.md`.

## ⚠ Three write paths that did not exist in JSM

All three are STAGED into `collections-pending.json` and applied by `es_collections.py --apply`
through the ONE shell function `save_staged` (`RowStack.sh`), which refuses while EmulationStation is
running (the rescue path's only live scenario) and otherwise runs as `ark`. Three triggers call it:
the moment a game ends (behind the "Saving your game…" picture), the three power rows (each prefixed
with `RowStack.sh --save`), and the safety net at every start. Row Stack itself never stops, starts or
restarts EmulationStation to do this (owner ruling 2026-09-28, `archives/gaming-records/rowstack-build/rowstack-own-writes-20260928/design.md`):

| op | writes | why |
|---|---|---|
| `setting` | one `<string>` line of `es_settings.cfg` | the System row's Power saver / governor pickers |
| `favorite` | `<favorite>` on one gamelist row | ★ Favorites from the collections popup |
| `played` | `<playcount>` + `<lastplayed>` on one gamelist row | **EmulationStation is not the launcher here** — without this, everything played from Row Stack would stay stale in the Last played sort, collection and metadata line |

⚠ The console has NO real-time clock, so a `lastplayed` stamp is only as good as the device clock —
EmulationStation's own stamps carry the same limit. Not a Row Stack defect, and not fixed here.

⚠ `es_settings.cfg` holds the ScreenScraper login in clear text. The `setting` op edits ONE attribute's
bytes and backs the file up once before its first write; never rewrite that file wholesale.

## ⚠ Traps found by the pre-deploy review (2026-09-13, `areas/gaming/vintage/r36h/memory/20260913-c-rowstack-built-from-the-design.md`)

An Opus 5 review of the new write paths found ten defects before any console run; all were fixed and
each carries a selftest case. The three that would have cost data:

1. **A gamelist write that was an in-place truncate** — a power cut or a full card mid-write left a
   truncated menu file and every game of that system vanished from the carousel. Writes are now
   temp-file + `os.replace`, and the bytes are parsed BEFORE they reach the card and re-parsed after.
2. **An uncaught `ValueError` from a duplicate `<path>`** left `collections-pending.json` on disk, and
   the launcher then stopped and restarted EmulationStation on EVERY later exit — a permanent ~20 s
   black-screen loop with nothing on screen explaining it. Per-entry `try/except` now reports the game
   as missing instead.
3. **A pending file yielding no ops was never removed** — same permanent loop.

⚠ **Any future op added to `es_collections.apply` must not be able to raise out of the per-entry loop**,
or the loop above comes back.

## Console-proven 2026-09-13 (deployed over SSH the same evening)

- **It runs on the device's Python 3.7.5.** `python3 app.py --selftest` on the console → `selftest OK`
  (with `ui_health`, `ui_popups` inline); `library.py` 68/68, `rows`, `settings`, `es_collections`,
  `prefs`, `labels` all OK from the card layout. ⚠ A UI module run BARE on the device fails with
  `No module named 'sdl2'` — that is correct, not a defect: PySDL2 lives in PortMaster's `exlibs` and
  only `app.py` puts it on `sys.path`. Test through `app.py --selftest`.
- **Deployed to card 1 (`/mnt/sd1_internal`), 101 files + `RowStack.sh` at the tools root**, as one
  LF-normalised tar unpacked on the device. The menu entry is live: `/opt/system/gamelist.xml` carries
  61 entries including `./Tools/RowStack.sh` with its description and picture (backup
  `gamelist.xml.bak-rowstack`).
- **The System row reads REAL state on the device** — the design's open question ("a switch must SHOW
  the real current state") is answered for all four live rows: Wi-Fi `True`, Remote services `True`,
  Power saver mode `Enhanced`, governor `Power save`. Every `app` row reads `None` by design.
- ⚠ **`settings.py`'s selftest asserted PC behaviour** ("no `/opt/system` → every read is None") and
  FAILED on the device on first run. Fixed to assert the CONTRACT per item type, not the host. Any new
  host-dependent test must do the same.

## ✅ The mergerfs question — SETTLED on the device 2026-09-13

`/roms` is `mergerfs … /mnt/sd1_internal:/mnt/sd2_external` with `category.create=epff` (existing path,
first found) and `minfreespace=1G`. Measured on the real cards: **no system's `gamelist.xml` exists on
both cards.** 7 systems live only on card 2 (`amstradcpc`, `apple2`, `dos`, `msx`, `msx2`, `neogeocd`,
`scummvm`) and none of them has even a folder on card 1; every other system is card-1 only. So a
`favorite` / `played` write goes to the one card that holds that system — no shadow copy, nothing to go
stale on the other card. Re-measure if a system is ever copied to both.

⚠ **Card 1 was 100 % full at deploy time (228 GB of 229 GB, 1.1 GB free) and mergerfs `minfreespace` was
1 GB.** Drop below that and new files land on card 2 when their folder exists there — and for a card-1-only
folder like Row Stack's `data/`, **cannot be created at all** (it happened 2026-09-15: Row Stack failed to start).
**The reserve is 100 MB since 2026-09-15** (owner ruling); card 1 is still 100 % used.
(`areas/gaming/vintage/r36h/memory/20260915-i-card-1-under-the-union-reserve-stopped-row-stack-starting.md`) Card 2 had 42 GB free.

## Round 2 — what the owner changed after using it (2026-09-14)

24 feedback items, built by 18 seats plus a four-model theme design panel. Item table and contracts:
`rowstack/SPEC.md` § Round 2; evidence per item:
`archives/gaming-records/rowstack-build/system-view-redesign/out/integrate2.md`; the trail:
`areas/gaming/vintage/r36h/memory/20260914-c-rowstack-round2-owner-feedback.md`.

What changed that a future agent needs to know:

- **Six themes**, not one look: `party` (the JSM palette), `sober` (renamed **Mockup** — reworked
  against side-by-side renders of `archives/gaming-records/rowstack-build/system-view-redesign/mockup.html`), plus `bench`, `neogeo`,
  `vector-phosphor` and `nightlight` from the design panel. `ui_theme.THEMES` / `THEME_NAMES` /
  `THEME_LABELS`; `set_theme(name)` MUTATES `C` and `BANDS` in place and must NEVER rebind them (every
  module did `from ui_theme import C`). Picked from the System row's **Look** section, saved in
  `prefs.json`. ⚠ A theme changes colours ONLY — the console, genre, collection and section artwork is
  fixed and is drawn for a dark tile face, so a light theme would erase it.
- **Every carousel wraps**, including the vertical row stack (System ↓ → Genres). `App.move_cursor`
  wraps; `move_cursor_clamped` is the exception kept for a confirm screen.
- **Artwork, not glyphs.** The Collections row and the six game-metadata lines use drawn PNGs like the
  console tiles (`assets/tiles/collection-*.png`, `assets/icons/*.png`), generated on the PC by
  `assets/make_tiles.py` / `make_icons.py` — neither is ever deployed. ⚠ The owner rejected the first
  attempt on sight because it scaled a small font glyph up: draw at size, never upscale.
- **Collections row:** `Remove collection` is card 0, `New collection` is the last card, and the row
  wraps so they are neighbours; the cursor starts on Favorites (`rows.COLLECTIONS_HOME_INDEX`).
  Deleting is the staged `{"op": "collection_delete"}` op, applied with EmulationStation stopped;
  ⚠ `Favorites` and `Last played` are EmulationStation's own and can never be deleted.
- **`human_bytes` prints whole numbers for KB and MB**, decimals only for GB (owner, 2026-09-14).
- **Empty systems never appear and never cost scan time** — but they are recorded in `index["empty"]`
  with their mtimes. ⚠ Do NOT simply drop them: dropping them made every launch see them as NEW and
  rescan the whole library, which is exactly the regression the owner reported.

### ⚠ The Wi-Fi bug, and the class of bug it belongs to

`settings.py` built its shell command by interpolating the script path UNQUOTED, so every Tools script
whose name contains a space — eight of them — split at the space and never ran. `Disable Wifi.sh` did
nothing while the app said "Applied", because the command string is a `a; b; c` compound whose exit
status belongs to the trailing `printf`, so `check=True` could never fire. Fixed at the cause (quote
the path, read the state back). ⚠ Any future shell string built here quotes every path, and never
trusts a compound command's exit status.

### It IS on the home carousel (done 2026-09-14, owner confirmed "it works")

Row Stack has its own entry immediately to the right of **Options**, reached in two presses instead of
three. EmulationStation is NOT replaced — it is still the home screen. Route (a) of
`archives/gaming-records/rowstack-build/system-view-redesign/out/carousel.md`, executed: one `<system>` block in
`/etc/emulationstation/es_systems.cfg` (`<name>rowstack</name>`, its own private extension, the
`options` system's `<command>` verbatim because `RowStack.sh` owns tty1 itself) plus a one-file folder
on the card with its own `gamelist.xml` carrying `path`/`name`/`desc`/`image`.

⚠ **An ArkOS update replaces `/etc/emulationstation/es_systems.cfg` and the entry disappears.** The
block and the re-apply steps are recorded in `archives/gaming-records/rowstack-build/system-view-redesign/out/carousel-entry.md`, with
the backup at `/etc/emulationstation/es_systems.cfg.bak-carousel` and a one-line restore command.
⚠ EmulationStation rewrites a gamelist when it STOPS (`SaveGamelistsMode = "on exit"`), so that
folder's `gamelist.xml` is edited only with EmulationStation down — the same rule as the Tools menu.

EmulationStation has no launch-on-select, so a carousel entry always opens a list first: two presses is
the floor by this route. Landing ON the entry at boot is a separate, untouched lever
(`StartupSystem` in `es_settings.cfg`) — not set, because it changes where the carousel opens every
time. Booting straight into Row Stack instead of EmulationStation is the real end-state and is NOT
done: a crash would leave no menu to escape to.

### Controls and feedback (2026-09-14)

The button legend no longer fills the footer: the **right stick (R3)** opens a controls menu on any
screen, Select still opens it as a second way in, and the footer keeps one quiet line naming the way in.
R3 and L3 ARE mapped for this pad in `/roms/tools/PortMaster/gamecontrollerdb.txt` (the database
`RowStack.sh` exports) — ⚠ verified in the file, never pressed. "Applied" and every other transient
message is now a TOAST drawn over the screen instead of footer text.

## The LOOK: one chassis, ten skins (2026-09-14, `areas/gaming/vintage/r36h/memory/20260914-c-rowstack-look-chassis-and-skins.md`)

**The design record is `rowstack/DESIGN.md`** — the system, where every
direction came from, all the owner rulings, and the errors made getting there. Read it before
changing anything visual. `rowstack/SPEC.md` § Status is the state;
`archives/gaming-records/rowstack-build/system-view-redesign/conversation-audit.md` is the request-by-request sheet;
`archives/gaming-records/rowstack-build/system-view-redesign/skin-system.md` is the ruling and the NOT-building list. (Both moved
with the program on 2026-09-14: `rowstack/` left `archives/gaming-records/rowstack-build/system-view-redesign/` for the hub root, and
these two pointers were written for the old parent.)

- **The program owns the geometry; a skin owns the appearance.** A skin is ONE json file in
  `skins/` with three optional blocks: `colors` (14 roles + `bands`), `font` (a file in
  `skins/fonts/`), `surfaces` (`fill`/`edge`/`radius` per role). Four roles carry the look:
  `chassis`, `raised`, `inset`, `selected`. Drop a file on the card and it appears in the picker.
- **Ten skins shipped in this pass** — skin, glass, brushed, candy, sonique, phosphor, stencil, neon,
  lift, cartridge. ⚠ The set is **21** since eleven more landed later the same day (§ The skin set is
  21, below). The six earlier themes (party, sober, bench, neogeo, vector-phosphor, nightlight) are
  DELETED. A skin failing the contrast floors is dropped at startup, listed in
  `ui_theme.SKIN_PROBLEMS`.
- **Buttons (2026-09-14):** Start opens the Row Stack menu (exit · **screen saver** · the two stick
  hotkeys · the controls of the screen underneath); **Select does nothing**; ⚠ **Start+Select is
  GONE** — deleted the same day, and it never aborted a health scan either (§ The tuning run below);
  **B** cancels a running Health scan or fix round; **L3/R3 are the owner's hotkeys** — one press applies a
  tag, Favorites or a collection to the game under the cursor, a second press undoes it, and the
  setting lives in `prefs.json` beside the R1/R2 presets.
- **Card art is the device's own theme art** (`assets/make_tiles_from_theme.py` over
  `bulk/theme-art/`). Collections and System carry no picture: the name IS the card.
- **All ten skins define all four surface recipes** (2026-09-14, one Opus agent per skin, each
  translating its own prototype CSS): device-proven, none refused, every font opens on the device.
  What each one is: `rowstack/DESIGN.md` § 8.
- **Up/Down do NOT wrap** (owner 2026-09-14, reversing the round-2 "every carousel wraps" ruling):
  the stack stops at Genres and at System (`ui_rows.clamp_row`); Left/Right still wrap inside a row.
- ⚠ **A box may be both rounded AND edged** since the corner knock-out moved after the edge. A
  well's corners knock out against the CARD's ground, not the page — pass `ground=` when a surface
  sits inside another.
- **Marks are DRAWN, never set in a font** (2026-09-14): the battery, the Wi-Fi bars, the +/−
  buttons, the favourite star, the delete X, the attention eye. ⚠ Seven of the ten typefaces carry
  no ★ — the star drew as an empty box until it was drawn instead.
- **A tagged game is flagged in the LIST**, in front of its name (X for delete, eye for the other
  five, in that tag's colour); the detail column carries a quiet badge. Nintendo's badge red is
  `#C8102E` so the two reds never read as one.
- **Rating** sorts and filters on the games page (`ui_gpage.rating_stars`, 0-5 from the gamelist's
  0-1 float). Unrated sorts after every rated game; it is its own filter option. No rescan needed.
- **`list_ink`** is the fifteenth colour role, the games list's own ink, defaulting to THAT skin's
  `fg` — never the baseline's, or a light skin prints white on white.
- ⚠ **A per-row draw loop is fatal on this device, and `renderer.fill()` is expensive.** One frame
  of the Consoles row must stay near 1 ms on the PC harness (the handheld is ~10× slower). On
  2026-09-14 drawing every box row by row took `skin` to 23.8 ms and `neon` to 113 ms — "very,
  very slow… unusable". Only a rounded box's CORNER ZONES may be drawn per row; everything else is
  whole rectangles. `app.fill()` must keep calling SDL directly (SetRenderDrawColor +
  RenderFillRect with one reused rect): PySDL2's wrapper builds a Color and validates every channel
  on every call.
- ⚠ **Text on a filled row NEVER takes a bare `fg`** — `ui_gpage.row_ink()` / `ink_on(ground)` is
  the one copy of that rule. Four sites had the bug and were unreadable on skins whose accent sits
  near their foreground; `ink_on` itself assumed `bg` is the darker token until this date, which is
  why light skins rendered at 1.55:1.
- ⚠ **`assets/make_tiles.py` must never write `console-*.png`** — it would replace the theme
  photographs with the old mockup silhouettes. It refuses those names; keep it that way.
- ⚠ **A skin recipe may not carry a hex literal.** A recipe needing a colour the palette lacks means
  the palette needs a new ROLE, agreed with the owner.
- ⚠ **Matching the prototype is not a reason to keep something**: the LCD readout strip was built
  from its CSS and removed the same day for repeating what the tab row and the card already said.

## The skin set is ELEVEN (2026-09-16) — it was 21, and ten were REJECTED, not deleted

⚠ **The live set is 11: `cartridge`, `cobalt`, `enamel`, `filament`, `glass`, `jade`, `neon`,
`phosphor`, `skin`, `sonique`, `stencil`.** The other ten (`blossom`, `brushed`, `candy`,
`heirloom`, `lcd`, `lift`, `platinum`, `shell`, `silver`, `slate`) were cut over three owner rounds
on 2026-09-16 (ruling D53) and moved to **`skins/_rejected/`**, deliberately kept — owner: *"leave
them on folder, but mark somewhere that those are the ones that I don't like. So whenever I'm gonna
build skins in the future, I have examples of what I like and what I don't like."* They stay out of
the picker because `skins.py` keeps only `*.json` from the skins folder itself, so a subfolder is
skipped; `skins.py --check` reports **11 loaded, 0 refused**. ⚠ **Any check, render or sweep that
says "all skins" means ELEVEN** — see the outline section at the end of this page for what happened
when a round rendered only four or five of them.

⚠ The section below is the 2026-09-14 record of how the set reached 21 and is kept for its per-skin
descriptions; read its counts through the ruling above.

### How the set reached 21 (2026-09-14, `areas/gaming/vintage/r36h/memory/20260914-c-rowstack-eleven-more-skins.md`)

Eleven more skins were built the same day, one agent each against `SKINS.md`, and deployed to card 1:
`jade` (a machined plate anodised jade — polished and coloured, never engraved), `slate` (a pale-green
LCD readout well is what separates it from `skin`), `heirloom` (parchment is the light role, navy the
ground), `lcd` (flat fills, square corners, no bloom; the live tab is a DARK segment on a lit field),
`silver` (hard 1px bevels, a saturated navy title band), `shell` (matte — depth from bevel and radius
only), `enamel` (white enamel carrying three markings and nothing else), `filament` (matte black, one
element lit at a time), `blossom` (pink on pink, depth by value alone), `platinum` (a lavender cast
and a pinstriped fill), `cobalt` (cream, never white, is the ink on cobalt). What each one is:
`rowstack/DESIGN.md` § 8.

- **One new font ships:** `ZillaSlab.ttf` (268 KB, OFL), used by `heirloom`. ⚠ `skins/fonts/` is
  shared by 21 skins — never delete a file from it; a skin whose font is missing is refused at startup.
- **Gates at deploy:** `skins.py --check` 21 loaded / 0 refused, `app.py --selftest` OK on the PC and
  ON the device, `bench.py` 0.28–0.41 ms on the Consoles row against the 3 ms budget.
- **Deployed by one `console.py put` per file** into `/mnt/sd1_internal/tools/RowStack/skins/` — the
  right recipe when ONLY skins changed; the chunked tarball is for a whole set. `menu/Row
  Stack.rowstack` was verified present afterwards.
- ⚠ **Two known cosmetic defects are live on the device:** `filament` draws a GOLD label on the live
  maker tab although its rule is magenta-only, and `jade` LIGHTS its live tab instead of pressing it
  in. Both are single-skin-file fixes, not engine limits. Owed work: `r36h-tasks.md`.
- ⚠ **Seventeen ENGINE findings from this pass are OPEN and live in one file** —
  `docs/live/engine-findings.md`, each with its class (hard bug or
  vocabulary gap), the skins it hit, the measured on-screen effect and a suggested fix. **Read it
  before editing `ui_theme.py`, `ui_rows.py`, `ui_gpage.py` or `app.py`.** Four of them hit every skin
  at once: `surface_ground()` and `_theme_ground()` have no `gloss` branch and fall through to the
  page colour (and the default `row` recipe IS glossed); `ui_rows.py:451` calls `readable()` where
  `lit_ink()` belongs (measured 1.52:1 vs 9.12:1); the unselected-card veil is hard-coded to `C["bg"]`
  at alpha 140; unselected-card art is blitted at a fixed 50 % alpha.
- ⚠ **`SKINS.md` § 3.5 says `selected` is the cursor CARD and nothing else; `ui_gpage.py:567` also
  draws the ~20px games-list cursor row with it.** One recipe serves both sizes today — do not trust
  the document alone on this role (ENGINE-FINDINGS #3).

## Round 3 — owner feedback, 2026-09-14 morning (`areas/gaming/vintage/r36h/memory/20260914-i-skin-fonts-drew-symbols-as-empty-boxes.md`)

- **Games lists sort by file size** — "Biggest" in the Sort sheet, biggest first, reading the index's
  `bytes`. The reason to sort by size is to find what is eating the card.
- **The keyboard got a case key and an OK key.** There is exactly ONE keyboard in the app: the letter
  picker, opened by both Search and New collection (Remove collection has no keyboard — it is a pick
  list). Its last grid row is **five** action keys reached by the D-pad like any letter:
  `Aa`/`AB`/`ab` cycles auto / locked-upper / locked-lower, then `SPC`, `DEL`, `OK`, `EXIT`. The
  letters are drawn in the case they will type. Start and B still do confirm and delete as before.
  ⚠ `EXIT` (added 2026-09-14) is the keyboard's only quick way out and it throws the typed text
  away — B still erases one character at a time. It exists because Start+Select, which used to be
  the escape, was deleted; without it that screen is a trap on a long typed string.
- ⚠ **A choice made on a pushed screen is discarded unless `App.CARRIED_BACK` names it.** Every
  sheet snapshots the whole state on the way in and `go_back` restores that snapshot on the way out;
  the snapshot is a shallow copy, so a nested container edited in place survived and a plain value
  did not. **Sorting never worked at all** because of this — the sheet opened, the option took, and
  `go_back` put the old sort straight back — while filtering worked by accident of the shared dict.
  `gsort`, `fav_top` and `gfilter` are now carried across the restore deliberately; add any new
  cross-screen choice to that tuple.
- ⚠ **A test that opens a sheet and cancels proves nothing about it.** The old check did exactly
  that and passed for weeks over a feature that did not work. Choose the option, close the sheet,
  assert the list moved.
- ⚠ **A skin typeface can draw only its own characters — the app's symbols come from DejaVu.** Nine of
  the ten skin fonts carry NONE of `✱ ● ★ ☑ ☐ ▶ ▼ ◉ ⚠ ✗ ↻ ▣`, and SDL_ttf draws a missing glyph as
  an empty rectangle, silently. That is what the owner saw as "a small rectangle beside the battery
  that flashes sometimes" (the pulsing attention mark, `✱`) and as the broken chosen-option marker in
  every filter sheet (`●`). `App._open_symbol_fonts` keeps DejaVu open beside the skin font;
  `text()` and `measure()` split each string into runs by which font provides the character and stitch
  the run surfaces on a shared baseline. Letters keep the skin's face, symbols always draw, and adding
  a new symbol to the UI needs no font work.
- ⚠ **A missing glyph never raises and never logs**, so "it ran" proves nothing about a symbol.
  `app.py`'s `_selftest_glyph_fallback` renders every symbol under every face in `skins/fonts/` and
  fails on a blank one; it uses surfaces only, so it runs on the console over SSH.
- The older rule still holds and is no longer the only defence: the battery, Wi-Fi bars, +/- buttons,
  favourite star, delete X and attention eye are DRAWN as rects, not set in a font.

## The tuning run — 2026-09-14 (`areas/gaming/vintage/r36h/memory/20260914-c-rowstack-tuning-run.md`)

Six read-only investigation seats, then three build waves, then a per-file deploy to card 1. The run
record is `archives/gaming-records/rowstack-build/rowstack-tune-20260914/` (`read-first.md`, now `docs/live/tuning-rulings.md`, is its live document: the nine owner
rulings, the device evidence and the round-2 defect table). What a future agent MUST know:

### ⚠ The redraw contract, and the trap under it

Row Stack no longer paints every frame: the main loop paints only when something has moved. The flag
is armed as the FIRST statement of the one input funnel (so no screen handler can forget it), by a
new toast and by the toast's expiry, by the throttled Wi-Fi/battery/restart read when a value
actually changes, by the window, and every pass while the screen saver or the pulsing restart mark is
live. It is cleared in exactly ONE place.

- ⚠ **One paint is not enough on this panel.** It cycles between several buffers, so a single paint
  fills only one of them and the display can show a buffer nobody drew — the owner got a black screen
  until he pressed a button. **`SETTLE_FRAMES = 3`**: every arming paints three consecutive frames.
  Do not lower it, and do not add a paint path that bypasses the counter
  (`areas/gaming/vintage/r36h/memory/20260914-i-one-paint-left-the-panel-black.md`).
- ⚠ **Anything that moves on its own must arm the flag — there is no watchdog.** The two animated
  states are named in ONE place in the main loop. A future screen that changes itself on a timer will
  simply freeze.
- ⚠ **The PC harness cannot see this class of defect.** A full selftest, all 21 screens armed and
  real SDL frames drawn all passed while the handheld showed black.

### ⚠ The switches no longer call the stock ArkOS scripts (owner rulings 6 and 7)

Row Stack performs the Wi-Fi and Remote-services work DIRECTLY — the radio command for Wi-Fi, and for
Remote services the stock script's own lines reproduced one by one, minus the blocking network wait
and the two `sleep`s that existed to let someone read a text screen Row Stack never shows.

⚠ **The accepted cost, stated to the owner twice: Row Stack now OWNS behaviour ArkOS owns — `ssh` ·
`smbd` · `nmbd` · `filebrowser` · `timedatectl` (NTP) — and diverges SILENTLY if a system update
changes either stock script.** Nothing detects the drift; the two apply-routine docstrings in
`rowstack/settings.py` are the only marker. The manager recommended the split (direct Wi-Fi, stock
script for Remote services) and was overridden twice.

- ⚠ **Before deleting a wait, find out what question the wait makes answerable.** Dropping
  `NetworkManager-wait-online` while keeping the default-route check it existed to make truthful is
  exactly how Remote services could not be turned back on
  (`areas/gaming/vintage/r36h/memory/20260914-i-dropping-the-network-wait-broke-remote-services.md`). The code now asks first
  and waits only when the answer is no — free when already connected, which IS the win.
- Remote services stays PER BOOT: ssh's own `systemctl enable` is deliberately left undone, matching
  the stock script.
- ⚠ **Never flip Wi-Fi or Remote services over SSH** — it kills the session. Those two switches are
  tested from the handheld's own screen, by the owner. ⚠ **The Tailscale switch added 2026-09-16 is
  the THIRD one with this property** and it is worse: flipping it off over a Tailscale-routed session
  cuts the very link carrying the command.

### The Network card gained a second remote-access route (2026-09-16)

Row Stack's Network card now carries SEVEN rows, and the two remote-access pairs are deliberately
parallel — a switch for the connection, a separate row for the credential:

| Row | Type | Reaches the console from |
|---|---|---|
| `Remote access (SSH)` | switch | the **SAME** Wi-Fi |
| `SSH password` | app | (its credential) |
| `Tailscale` | switch | a **DIFFERENT** network — anywhere with internet |
| `Tailscale account` | app | (its credential: sign in / sign out / show the address) |

⚠ **Their descriptions are a PAIR and neither can be read alone** — the only thing separating the
two routes is WHERE the other computer is, so each description names that first. Rewording one
without the other re-opens the question the owner asked this change to close. The `SSH password`
description was rescoped in the same change: it used to say the password covers "any of the ways
above", which silently swallowed Tailscale, and Tailscale has no password.

⚠ **`Tailscale` is a switch with no `path`** — it is applied entirely by `_apply_tailscale` and has
no stock script behind it, so it draws no "Replaces:" line. A selftest now asserts that every switch
either appears in `_SWITCHES` or declares a script; a switch with neither is a dead row that looks
like one merely refusing.

Device facts (paths, memory cost, the per-boot rule, the sign-in command, every trap) live in
`connecting-to-tailscale.md`. Entries:
`areas/gaming/vintage/r36h/memory/20260916-c-tailscale-reaches-the-console-from-any-network.md`,
`areas/gaming/vintage/r36h/memory/20260916-i-tailscale-up-refuses-unless-every-saved-setting-is-typed.md`.

⚠⚠ **A settings card reads its rows ONCE, when it opens** — a script row (the Tailscale account screen,
Manage Wi-Fi) can move any row's real state, so since 2026-09-16 `_perform_section_item` drops the read
cache (`settings.forget_states()`) and re-reads the whole card when a script returns (only when a card is
on screen — the Start menu's power rows share that dispatch). Before it, the Tailscale switch read Off after
a successful sign-in (`areas/gaming/vintage/r36h/memory/20260916-i-script-rows-left-the-card-states-stale.md`).
⚠⚠ **Diff the CONSOLE's copy before deploying a Row Stack file** — on 2026-09-16 the vault's `ui_rows.py`
and `app.py` held another session's Encyclopedia changes; that fix shipped as the console's own
`ui_rows.py` plus one hunk. The later Encyclopedia placement correction used the same rule and patched
the console's current files, not the vault files blind.

⚠ **The switch refuses on an UNREADABLE sign-in state too, not only on "signed out"** — a bare
`tailscale up` is accepted only on a signed-in console, and the first build let `None` fall through
to it. A settings selftest case pins all three states.

### ⚠ `INDEX_VERSION` was 9 when this page was last edited; `library.py` says 11 on 30 Nov 2026 (this page lags the code) — see "Load only the list you entered" below for the current layout

The section immediately below (7, "descriptions live in a side file") is the 2026-09-14 record of the
7→7 side-file split and is now HISTORY: `index.json` itself moved from one blob to a skeleton at v8,
and gained a write-through cache and a flag index at v9. Read § "Load only the list you entered —
per-console cache, v7 → v9" further down this page for the layout that is actually on the card.

### ⚠ `INDEX_VERSION` was 7, and descriptions live in a side file (2026-09-14, superseded by v8/v9 below)

Scraped descriptions are out of `index.json` and in `descs.json` beside it, keyed by game id, read on
demand. Each system's summary carries a signature over its games' descriptions, so the side file is
rewritten ONLY when a description actually moved — playing a game never touches it. A missing side
file forces a full rescan that rebuilds it.

- ⚠ **Reading a game record's own `desc` key returns nothing on a v7 index, silently.** Use the
  library's `game_desc` accessor.
- ⚠ **The FIRST description read of a session pulls the whole ~10 MB side file** (estimated
  0.4-0.8 s on the device, never measured).
- Device-measured on the owner's card, 2026-09-14: `index.json` **18,039,114 → 8,522,365 bytes**,
  read+parse **1.272/1.333/1.317 s → 0.930/0.874/0.870 s** (about 0.44 s off every launch),
  descriptions **9,299,684 chars (51.6 % of the file) → 0**, 15,588 games / 47 systems unchanged.
  ⚠ Total bytes on the card went UP about 0.5 MB — the side file repeats each game's id as a key.
  That is the trade: +0.5 MB of card space for 0.44 s a launch.

### Controls: Start+Select is gone, B cancels, the keyboard can be left

- **Start+Select does nothing, anywhere** (owner ruling). It was never one atomic input: the FIRST of
  the two buttons ran its screen's ordinary Start action on the way out — on the text keyboard that
  COMMITTED what was typed to disk, on the Health checklist it started a real scan. The Start menu is
  the only exit.
- ⚠ **It never aborted a health scan either**, although the documents claimed it did: the input pump
  drained keys during a run and dispatched none of them. **B** now cancels a running Health scan
  (leaves nothing behind: no index, no report, no spent report number) and a running **fix round**
  (keeps every fix it had already finished — a cancel lands only between whole items — and records
  the round as cancelled).
- ⚠ **The DELETE round still cannot be cancelled.** It hands its whole key list to the delete engine
  in one call, so nothing can see a button press. Owed work, filed as a task.

### The tab strip is on all four rows

Genres, Collections and System now carry the same top button strip as Consoles — maker-grouped on
Consoles, one button per entry elsewhere, the same sliding-window scroll that keeps the current entry
visible, the same button surfaces. The old static caption line is deleted.

⚠ **No per-frame number exists for the three new rows**: the bench harness resets to the Consoles row
and cannot reach them. Its ~3 ms budget covers Consoles only.

### The Start-menu screen saver is Row Stack's OWN

⚠ **EmulationStation's screensaver cannot be triggered from Row Stack, and the reason is structural.**
It is an ES-internal feature driven by ES's own idle timer inside ES's own render loop; no script,
binary, service unit, signal or socket for it exists anywhere in the captured card config; and Row
Stack runs as ES's CHILD holding the screen while ES sits suspended — the loop that would run it is
not executing. Do not go looking for a lever again.

So Row Stack draws its own (owner rulings 4 and 8): a black screen with the **ROW STACK wordmark**
drifting on a triangle wave, periods 37 s and 53 s so the path does not retrace, reached from the
Start menu, woken by any button (until 2026-12-24; since then only Select ends the Picture show: Left and Right step through the pictures), and no new asset. ⚠ **It no longer has 'no idle timer' — one was added 2026-09-14** (owner ruling R2), but it does NOT enter this screen: idle DIMS the backlight at 60 s and turns it fully OFF at 180 s, because the owner chose a dark screen over drawn artwork on battery grounds. This screen keeps its manual Start-menu path only. ⚠ The unicorn was tried there and
dropped — the sprite sheet's unicorn rides a colour-changing progress bar its arms wrap around, so no
crop separates them; the unicorn still appears wherever something is LOADING.

### ⚠ `app.log` is rotated, not truncated

`RowStack.sh` kept the log with a single `>`, which truncated it on every launch — so the owner's
next launch erased the failed run and the log held only `exit=0`. The previous run is now kept as
`app.log.1`. ⚠ **On any console failure, read `app.log.1` (and `app.log`) BEFORE launching again** —
the failed run survives exactly ONE further launch
(`areas/gaming/vintage/r36h/memory/20260914-i-rowstack-sh-truncated-its-own-log.md`).

### ✅ The `ports` cold-scan cost is SETTLED (owner ruling 9)

`ports` costs **12.45 s of a cold scan for 14 games** (device-measured: 16,194 files in 1,491
directories, 2.9 GB on card 1) — about 20 % of the scan, and the owner's "folders that have no game".
⚠ **Do NOT try to skip the recursive sizing of the port folders.** It was tried and reverted: `ports`
is a FOLDER-game system, its folders ARE the entries Row Stack shows, and their measured sizes are
what the "Biggest" sort reads — the engine's own selftest caught the loss. The owner ruled to accept
the cost: settled, not deferred (`areas/gaming/vintage/r36h/memory/20260914-i-ports-scan-shortcut-was-not-lossless.md`).

### ⚠ Comparing the vault against the card ALWAYS shows false mismatches on Windows

`core.autocrlf` is **true** in this vault, so git rewrites every `.py` in the WORKING TREE with
Windows line endings on checkout, while the card's copies are LF. A raw byte or md5 comparison
therefore reports differences that do not exist: on 2026-09-14 it flagged `labels.py`, `prefs.py`
and `ui_reports.py` as changed when all three were content-identical to the card.

- **Compare LF-NORMALISED, always**: hash `open(p,'rb').read().replace(b'
', b'
')`.
- **Normalising the working tree does NOT stick** — git puts CRLF back. Do not "fix" the files.
- **Normalise at UPLOAD instead.** The tarball recipe already does; a per-file `console.py put`
  sends raw bytes, so LF-normalise before the put or a Windows-line-ending `.sh` reaches the device
  (a shell script with CRLF does not run on Linux — `RowStack.sh` is the one that matters).
- `bench.py` is deliberately NOT on the card: it is a PC-only harness. Its absence is not drift.


## The LOOK redesign — art follows the skin, rounded skins are rounded everywhere (2026-09-14)

Run: `archives/gaming-records/rowstack-build/rowstack-design-20260914/` (`synthesis.md`, now `docs/live/look-design.md`, § 8 and § 9 are the live sections). Entries:
`areas/gaming/vintage/r36h/memory/20260914-c-rowstack-skin-inked-art-and-rounded-corners.md`,
`areas/gaming/vintage/r36h/memory/20260914-i-pictogram-mask-encoded-brightness-not-coverage.md`,
`areas/gaming/vintage/r36h/memory/20260914-i-second-icon-ink-kept-collapsing-onto-the-first.md`.

**Three optional skin roles, all OVERRIDES.** `icon_ink` and `icon_accent` are a flat pictogram's
two inks; `art_shade` is the halo that gives console ARTWORK an edge now that the framed well is
gone. The sentinel for "this skin said nothing" is **alpha 0**, and the colour is then resolved per
card from the ground that card shows. That fallback is load-bearing, not a nicety: `platinum` has
LIGHT unselected cards and a DARK selected card, so one fixed value is right on one and wrong on the
other. No existing skin file needed editing.

**A flat pictogram is TWO single-ink masks** — `<stem>.png` and `<stem>__acc.png`, both pure white
with the shape in ALPHA, painted per blit by one colour-mod each. `console-*` is photographic and is
NEVER recoloured; it gets the halo instead. Naming rules live in `rows.py` (`FLAT_TILE_PREFIXES`,
`ACC_SUFFIX`, `is_flat_tile`) because that is where every tile stem is built. Tiles on the card:
98 → 150.

**`rounded_rect(x, y, w, h, color, radius, px)`** is the primitive that never existed; every
hand-rolled square in the app was a caller that wanted a rounded shape and had no way to ask for one
(`surface()` takes its radius from a ROLE). Shapes with no role of their own borrow the radius of
the role they sit in or on — **so setting `row`'s radius is what rounds the badges.** Deleted as
dead in the same change: `knock_top_corners` (the per-site band-aid it replaced) and
`surface_ground_at` (only the deleted artwork well called it).

**Also fixed in that run:** `glow`/`inner` follow the box's curve instead of drawing four square
rects; a radius is clamped to half its box; an omitted `tab`/`tab_on`/`panel_title` borrows THAT
SKIN's parent (`SURFACE_PARENT`) as `SKINS.md` had always claimed; the game sheet and the modal
panel became one `draw_panel_at` (the sheet had never gone through the skin at all); the skin picker
previews with the real `surface(..., theme=)` instead of a hand-written miniature that ignored
radius; `make_tiles.py`'s stale mockup path, and the silent skip that hid it.

⚠ **A mask for a colour-mod is WHITE with its shape in ALPHA.** `assets/make_icons.py` is the
reference implementation and says so in its own docstring. The first build wrote each pixel's
BRIGHTNESS into the mask's colour instead, which flattened every anti-aliased edge to a mid-tone at
full opacity and turned the artwork's third ink into a solid smear.

⚠ **The third ink `#171b27` in the source art is the ABSENCE of ink, not a colour.** It is a detail
stroke drawn ON the light shape — a basketball's seams, a book's text lines, a trigger guard. It
lands at alpha 0 so the card shows through, and that is what makes it invert with the skin. 8 of the
20 genre tiles use it: sports, story-adventures, brawlers, strategy, simulation, party-quiz,
explore, light-gun.

⚠ **Judging a two-ink pictogram only on a DARK skin hides a whole class of fault** — a dark smear is
nearly the card colour there. Check `platinum` (light) and `sonique`/`lcd` (saturated) too.

⚠ **The two masks together MUST reproduce the source tile's own alpha**, and that is the ONLY test
that separates a genuine semi-transparent edge from a leak. A pixel on a boundary BETWEEN the two
inks is a blend of both, not "whichever it is nearer" — classifying it into one mask leaves the
other empty there, the pair sums to less than solid, and the card shows through as a thin serrated
dark line (owner-reported on `rpg` and `explore`; measured on 36 of 52 tiles, down to 36/255 on
`explore`). `make_tiles._unmix` solves each pixel for how much of each ink it holds instead.
⚠ Do not measure this as "partial coverage next to both inks" — the shape's own outline runs along
an ink boundary often enough to make that test lie (it reported 17 false positives).
⚠ **The two mask faults mask each other**: brightness-in-RGB keeps every boundary opaque (no leak,
wrong tone), coverage-with-classification gets the tone right and leaks. Check the seams AND the
outer edges. Entry: `areas/gaming/vintage/r36h/memory/20260914-i-the-two-ink-masks-left-a-gap-where-they-met.md`.

⚠ **`accent` is the worst possible default for anything drawn ON a selected card** — most skins fill
that card with it. Picking it for the second ink put mint dashes on a mint card.

⚠ **Score the colour that will actually be DRAWN, never the token you started from.** A readability
pull can land a candidate exactly on the colour you were trying to differ from (it produced two
identical inks on `platinum` and `lcd`).

⚠ **`readable()` walks toward `fg` unless given `toward=`**, and `fg` is the wrong direction whenever
the ground sits on the same side of the scale (`platinum`, `lcd`, `silver` — dark palettes built for
a light page, with a dark selected card). `lit_ink()` still has the old behaviour and its documented
fallback; its other callers still inherit the wrong-direction pull.

⚠ **`_seen_on` returns a SCORE, never a boolean** — it never returns 0, so `if not _seen_on(...)` is
always False. Compare against 1.0. A filled pictogram is judged by luminance contrast **or** colour
distance, because a shape the size of a card reads by hue where text cannot.

**Cost.** The Consoles carousel is unchanged (0.20–0.35 ms on PC). ⚠ The modal/menu screens on the
two glow-heavy skins roughly DOUBLED — `lift` 0.46 → ~1.05 ms, `sonique` 0.63 → ~0.93 ms — which is
the rounded glow doing real work on a large panel. The dial is the glow's ring count.

⚠ **The games-list cursor row still draws with the `selected` CARD recipe rather than `row`.** That
is an owner ruling from earlier the same day, and it is what makes `lift` expensive — not a defect
to "fix" without asking.

## The Options menu absorbed into the System row (2026-09-14, `archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/`)

The whole EmulationStation Options menu — `Tools/`, `Advanced/`, `DeviceType/` — is reachable inside
Row Stack. 58 stock entries across six cards (the count did NOT grow). No script was rewritten.

**The Tools CARD is gone.** Its raw browser is one row: `Device → Updates and upkeep → Every tool on
the card`, built by `settings.tools_tree()` into real nested `items`. ⚠ **Do not delete it as dead
weight** — it is the escape hatch when Row Stack will not draw, and it is how a tool a future ArkOS
update drops in stays reachable with no code change. `section-tools` tile deleted, `section-device`
added.

⚠ **Three rules decide whether a row is a switch or a launcher. Breaking any of them hangs the app
or strands the owner.**

1. **A `switch` or `choice` ONLY where a script does exactly that one thing.** Most stock scripts
   open their own `dialog` menu; driven headlessly they wait forever for a button nobody can press.
   Those stay `app` rows that SHOW their state — which is why `read`/`read_any` is legal on an `app`.
2. **`"stage": True` whenever the command restarts EmulationStation.** Row Stack is EmulationStation's
   own child, so running one in process kills Row Stack halfway through the flip. Five do it:
   Quick Mode, both Video Boot scripts, the LED pair, the launch-image trio. They ride the SAME
   detached unit that already applies collection edits — `RowStack.sh` needed NO change, only
   `es_collections` learning `{"op": "script", "cmd", "label"}`, which runs LAST in `apply()` because
   a restart mid-apply would leave the rest of the batch unwritten.
3. **Self-replacing pairs run whichever half exists** (`settings._either`). Only one half is ever on
   disk and WHICH ONE IS the state; a command naming a fixed half fails half the time.

**How a row declares its state** (`settings._read_spec`): `"read"` — exit 0 means on, or, with
`"values"`, the printed line's index; `"read_any"` — the index of the first command that exits 0,
for "which of these files is the live one". None is never treated as off: an unknown state draws `?`.
This replaced a hardcoded `wifi`/`remote` if-chain, so a new row is now pure data.

⚠ **A advances a value picker; it used to do nothing.** Until 2026-09-14 a `choice` row moved only
on ←/→ and `_activate_section_item` had no `choice` branch, so the owner's first real use of the
System row ended in "I can't change it". A is the one button that acts everywhere else on that
screen, so it acts here too. Any new row type needs the same question asked of it: what does A do?

⚠ **A picker's labels must carry a unit or a plain meaning, never a bare degree.** "Off / Normal /
More / Most" shipped and the owner could not tell what "More" meant. Ordinal words only work when
the axis is named; prefer words that say WHEN or WHAT happens ("Never / Normal / Sooner / Right
away"), and have the description name every value.

⚠ **`settings.NAME_BUDGET` is 22 characters and a selftest enforces it.** The name column truncates
past that — "Both cards as one libr…" loses the word that told the row apart. 27 of the planned names
were over it; caught by RENDERING the screen, not by reading the code.

**Mutual exclusion** (`ui_rows.blocked_reason`, item field `blocked_by`): a row is muted and A
refuses with the reason. ⚠ An UNKNOWN gate state blocks NOTHING — a row blocked for a reason that
cannot be read strands the owner with no way to find out why.

**Read on the device 2026-09-14, all 19 state-declaring rows, every one matching an independent
measurement:** handheld model R36H, two-card merge on, front light red, DS frame on, Wolfenstein
stick on, Quick Mode off, gamma off, boot video off, Ghost Loader off, zram off, USB unplugged.
Zero unreadable.

⚠ **`Files → Memory cards → Which card for games` ships BLOCKED on purpose.** Both stock
card-switching scripts overwrite `/etc/emulationstation/es_systems.cfg` with a copy holding ZERO Row
Stack blocks, so using either drops Row Stack off the home carousel — from the stock Options menu
too, with or without Row Stack. Task filed; measurement in
`archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/out/f-sd-mode-wipes-carousel.md`.

⚠ **Descriptions are owner-facing and are NOT the gamelist's.** Every row carries its own `desc`:
what it does, then when to reach for it, naming no file, folder, script or service (owner rule,
2026-09-14). `settings.describe()` prefers an item's own `desc`, so the September gamelist text —
written from reading the scripts, mechanics first — now only ever shows for the raw tool rows.

## UNVERIFIED — still needs the owner's hands on the console

The owner HAS used Row Stack on the device (2026-09-14): it launches, the black-screen fix works, the
screen saver works, and Remote services went off→on from Row Stack. Card 1 and the vault are
md5-identical for every `.py` and `RowStack.sh`. What is still unproven:

- **The Wi-Fi switch's direct path**, and every switch behaviour beyond the two or three flips
  actually performed. Every Wi-Fi/Remote command was verified on the PC only as a recorded command
  list — `/opt/system` does not exist there.
- **`app.log.1`** has never been read back; the rotation is on the card but its effect is unseen.
- **L2/R2** (which arrive as trigger AXES, not buttons) and the R3/L3 hotkeys — mapped in the
  controller database, never pressed.
- **Removing a real collection** — the destructive staged path, never run. Worth being the first
  thing tried.
- **The whole 2026-09-14 LOOK redesign** (section above). Every screen was rendered by the PC
  harness and `app.py --selftest` passes ON the device, which is not the same as used. Specifically
  unproven on the console: the console-artwork halo at three rings (the one setting the owner said
  to judge on the device), the two-mask pictogram tint after the coverage fix, and the doubled frame
  cost on `lift`'s modal screens.
- **The three new rows' frame cost**, and the one-font-buffer change (its failure mode, SDL_ttf
  reading freed memory, is silent corruption rather than a clean error).
- **The first description read's real cost** on the device, and the 25.8–47.3 s cold-scan range,
  which remains three unreconciled measurements and has never been controlled-tested.
- Whether the active theme renders the Tools-menu description at all (three of the themes on this
  card define no `md_description`).

## ⚠ The launcher ignored the console's own emulator choice — fixed 2026-09-14

(`areas/gaming/vintage/r36h/memory/20260914-i-row-stack-launcher-ignored-the-per-console-emulator-choice.md`)

**Row Stack launches games itself — it is NOT a front-end for EmulationStation's launcher**
(`app.py:730-750`; the comment at `app.py:755` says so outright). That means **any setting which
changes how a game runs must be read by Row Stack explicitly, or it silently does not apply.** Ask,
before adding such a setting, what reads it at launch time.

It was already broken when found, unreported: `launch_command` used only a per-GAME gamelist
override and otherwise the first `<core>` listed in `es_systems.cfg`. It never read the owner's
per-CONSOLE choice, so a console switched in EmulationStation's menu ran one emulator there and a
different one from Row Stack, with nothing on screen to say so.

- ⚠ **The per-console choice lives in `es_settings.cfg` as `<system>.emulator` and `<system>.core`**
  — NOT in `es_systems.cfg`, NOT in the gamelist. The gamelist holds only the per-game override.
  (Same per-system key pattern as the `n64.governor` line already in that file.)
- ⚠ **THREE sources decide which emulator runs a game.** Precedence, narrowest first: per-game
  override, then per-console setting, then the first core listed. **Change it in ONE place only —
  `_resolve_emulator_core` in `library.py`** — never by adding a conditional at a call site.
- A per-console value naming an emulator absent from that system's `<emulators>` block is ignored,
  never trusted, so a stale setting degrades instead of making a game unlaunchable.
- `emulator_options(...)` in `library.py` is the read-only helper for an Emulators card: per system,
  the selectable emulators and which is in effect.
- ⚠ **`settings.py` imports `library.py`.** The five-line `es_settings.cfg` regex read is
  DELIBERATELY duplicated in `library.py` rather than imported — importing back would be circular.
  Do not "fix" the duplication without resolving that cycle first.
- Verified `python library.py --selftest` → PASS 99/99 (89 before), including a check that a bad
  emulator name degrades rather than crashing.

## ⚠ Moving Row Stack's data while Row Stack is RUNNING crashes it

(`areas/gaming/vintage/r36h/memory/20260915-i-row-stack-crashed-when-its-data-moved-underneath-it.md`)

Seen for real on 2026-09-15: the owner had Row Stack open while its data was moved out of JSM's
folder. The running process still held the OLD `--data` path, so its next write died -
`_atomic_write_json` creates its temp file IN the target directory, and that directory no longer
existed - and the app exited 1. **Nothing was lost** (the files had already been moved and verified),
but the program fell over in front of him.

- ⚠ **Before moving, renaming or deleting ANYTHING Row Stack reads, check nothing is running:**
  `pgrep -af '[a]pp.py'`. Use the bracket form - a plain `pgrep -f` over SSH matches its own shell.
- **A file move is invisible to a process that already resolved its paths.** True of any on-device
  migration, not just this one.

## The two rulings that govern what may be IN the System row

- **R15** (`areas/gaming/vintage/r36h/memory/20260914-c-the-emulationstation-layer-taken-out-of-the-system-row.md`) - nothing
  whose only effect is inside EmulationStation belongs here; emulator settings do, because the
  emulators outlive it. Five rows were removed under it. **The per-row verdict for every row that
  STAYS is already written** at
  `archives/gaming-records/rowstack-build/rowstack-start-menu-20260914/emulationstation-layer-scan.md` - read it instead
  of re-deriving. ⚠ Judge a row by what it WRITES, never by its name: `Picture at power-on` is the OS
  boot splash and stays; `Loading picture` was EmulationStation's own logo and went.
- **R16** (`areas/gaming/vintage/r36h/memory/20260915-c-jsm-retired-and-row-stack-owns-its-data.md`) - JSM is retired and Row
  Stack SUBSTITUTES it, data and tooling alike.

## ⚠⚠ THE LIVE LAUNCHER IS `tools/RowStack.sh` — one level ABOVE the program folder

(`areas/gaming/vintage/r36h/memory/20260915-i-the-launcher-that-runs-is-not-the-one-in-the-program-folder.md`)

Both entry points run **`/roms/tools/RowStack.sh`**: the home-carousel ROM
`menu/Row Stack.rowstack` is a two-liner doing `exec /roms/tools/RowStack.sh`, and the Tools-menu
gamelist entry is `<path>./Tools/RowStack.sh</path>`.

- ⚠ **A copy inside the program folder (`tools/RowStack/RowStack.sh`) runs NOTHING.** Deploying the
  launcher there changes nothing. It was deleted from the card on 2026-09-15.
- ✅ **The tarball is NOT how it gets there** — `rowstack/make_deploy.py` ships the launcher to
  `tools/RowStack.sh` and asserts it, so the build fails rather than producing a decoy. It comes from
  a **hand-rolled per-file deploy** that mirrors the vault's folder layout literally. When pushing
  files one at a time, the launcher goes to `tools/RowStack.sh`.
- ⚠ **This broke the console for hours on 2026-09-15** — the JSM data-move fix went to the decoy, so
  the live launcher kept pointing at the deleted folder and Row Stack died on every launch.
- ⚠ **Neither of the usual deploy checks catches it.** `app.py --selftest` never invokes the
  launcher, and an md5 match against the vault only proves the bytes you wrote arrived at the file you
  wrote them to. **After changing the launcher, read `app.log`** (previous run kept as `app.log.1`).

## The card artwork is GENERATED pixel art (owner ruling 2026-09-15)

Row Stack's 52 genre, collection and System pictures are made by describing each object to an image
model and converting the result into a tile — **not hand-drawn**. Four hand-drawing idioms were
built and rejected by the owner first; the whole record is
`areas/gaming/vintage/r36h/memory/20260915-c-rowstack-icons-generated-not-drawn.md`.

**Everything about the artwork lives in `../rowstack/icons/`** — open its `CLAUDE.md` before making
or changing any picture. One tool: `icons.py list | prompt <key> | gen <key> | build <key>`.

⚠ **`icons.py gen` is a PAID image call.** One per icon, never a speculative retry. A poor result
is fixed by rewriting that key's subject sentence in `icons/subjects.md` and regenerating
deliberately.

⚠ **`icons.py` is the ONLY thing that may write `rowstack/assets/tiles/`.** The console pictures in
that folder are third-party EpicNoir theme art and are never edited.

⚠ **`FLAT_TILE_PREFIXES` in `rowstack/rows.py` must stay EMPTY.** Any prefix in it makes every tile
under that prefix get multiplied by one flat skin colour at draw time, turning full-colour art into
a silhouette.

⚠ **Tiles are 232 × 154**, exactly what the card draws, so nothing is resampled. Art at any other
size is squashed on screen and stops looking like pixel art.

### Icon edges — the traps (2026-09-15)

Full record: `areas/gaming/vintage/r36h/memory/20260915-i-icon-edges-halos-keylines-and-two-self-inflicted-causes.md`.

⚠ **Icons are generated on a MAGENTA (#FF00FF) chroma background.** Black and white backgrounds were
both tried and both fail: on a dark background a dark object edge cannot be told from the
background, so keying either leaves a halo or tunnels through pale parts of the object and hollows
it out. Nothing in an object is magenta, so the fill can be generous.

⚠ **Never regenerate an owner-approved picture to satisfy a new rule.** Park the original under
`icons/gen/_alt-<key>-*/` and use `icons.py rekey` (image-to-image), which re-renders it without
reinventing it. 30 approved pictures were lost this way once and restored from parked copies.

⚠ **`rekey` will NOT remove a black outline** — proven across 30 tiles. Only a fresh `gen` obeys
"no outline", at the cost of a new picture. Outlines are stripped in the converter instead.

⚠ **Read `STYLE` before blaming the model for a bad edge.** White borders on 10 tiles came from a
"keep a light rim" line the prompt itself contained.

⚠ **A numeric edge test cannot tell a keyline from a dark OBJECT.** Look at any flagged tile on a
near-black AND a near-white card before acting on the number.

### Style references — owner test (2026-09-15)

Full record: `areas/gaming/vintage/r36h/memory/20260915-c-icon-style-references-clock-and-skull.md`.

⚠ **References: send ONLY tiles the owner likes without reservation** — his list is `collection-played`,
`collection-skull`, `genre-sports`, `collection-favorites` (the last two added 2026-09-15 night) — and NEVER the picture being recreated. Eight annotated tiles did worse than
those two.

⚠ **References do not stop outlines** — all six raw images still came back outlined, even when
generated fresh from scratch. The converter strips them.

⚠ **Pictures made WITH references are marked on their row in `icons/subjects.md`** (48 of 52 by the end of 2026-09-15: all 20 genres, 22 of 24 collections — `played` and `skull` ARE the references — and 6 of 8 System sections; `themes` and `screen_sound` keep their originals).

⚠ **The keyer decontaminates edges on its own since 2026-09-15 night** (`clear_key_spill`): a tinted
edge pixel goes only when its hue does not match the object INSIDE it, so purple objects keep their
edges and thin parts are never eroded. The chroma pass takes NEAR-PURE magenta only — the loose test
punched 54,674 px out of the gem. No per-icon flag; `--despeckle` is gone
(`areas/gaming/vintage/r36h/memory/20260915-i-the-keyer-ate-purple-and-left-sparkles-on-every-dark-edge.md`).

⚠ **"Cropped" is usually not a crop** — the converter cannot cut and the console draws tiles with
14/26 px air. A sheet packing tiles edge to edge, or a model drawing that ENDS abruptly (the dish's
stump mount), reads as cut. Fix a stump in the subject sentence. `icons.py prompt` does not
reproduce them; their exact prompt is in `icons/gen/<key>/prompt.md`.

## The BOOT splash and the screen saver show generated pixel art (2026-09-15)

81 generated pictures. **The boot splash (Plymouth) is the one the owner asked for** — it draws one
full-screen 640x480 picture, a different one every boot. The SCREEN SAVER cycles the whole set at
10 s each, from `assets/splash/` at native 320x240. ⚠ **SUPERSEDED 2026-09-16 — the loading screen
is no longer the unicorn; it is the SPINNING CASSETTE, alone.** `draw_loading` and the `LOADING_*`
constants belong to the cosmetics run — see § The loading screen at the end of this page. This
paragraph's point still stands for the splash and the screen saver, which are a different loader
sharing no file with Row Stack's own loading picture.

Built by `archives/gaming-records/rowstack-build/splash-art-20260915/run.py` (`gen` is paid, `build` and `install` are free — the
`icons/icons.py` split). Owner-proven on a real boot. Full record:
`archives/gaming-records/rowstack-build/splash-art-20260915/read-first.md`; trail:
`areas/gaming/vintage/r36h/memory/20260915-c-generated-pixel-art-replaces-the-unicorn.md`.

⚠⚠ **A STATIC Plymouth sprite is painted over and never repaints** — the first theme flashed for
well under a second at boot and at shutdown while plymouthd ran to 20 s and every quit unit stayed
masked. The theme holds TWO frames of the SAME picture and alternates them to force the redraw, the
way the stock 24-frame unicorn did as a side effect. Never simplify it to one frame and an empty
refresh callback.

⚠⚠ **The boot splash's pictures MUST be on the ROOT partition** (`/usr/share/plymouth/themes/unicorn/pics/`,
81 files, 5.2 M). Plymouth runs long before the `/roms` union is mounted and cannot read the card.
`app.py` `pick_boot_splash` copies one over `splash.png` each launch, choosing the NEXT boot's
picture — in Python, where it is testable without a reboot.

⚠ **`device-scripts/boot_splash.py` would silently undo the theme** — its stock-theme restore is now
disabled behind `RESTORE_STOCK_THEME = False`. It runs after every ArkOS update.

⚠ **A scene needs ~128 colours, not the icons' 24** — at 48 the wall colour starves every
character's identity (Scorpion went tan, Link grey, Samus lost her red).

⚠ **NEAREST scale mode is set PER TEXTURE on the saver's picture, and must be.** `app.py:315` sets
SDL_HINT_RENDER_SCALE_QUALITY to "linear" for the whole program; that hint is read when a texture is
CREATED, so it cannot be flipped around one load.

⚠ **Describe characters by APPEARANCE, never by name** when generating: 81 generations, one refusal,
and that one was a character described as *squashed* with a seatbelt across his face.

⚠ **`console.py put` refuses anything over 2 MB and the full tarball is 7.3 MB.** Send the pictures
as their own archives; extract OVER the folder, then assert `menu/`, `skins/*.json` and `data/`
survived.

---

# The cosmetics run — durable facts and traps (2026-09-16, run CLOSED)

The run `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/` built §§ 1-8 and 20-28 of its
`requirements.md` (~66 rulings, D1-D66), deployed to card 1, self-tested on the console and was
confirmed by the owner — *"I have checked and it looks good."* Everything below is a durable fact or
a trap from it. ⚠ **Two rulings inside `requirements.md` will mislead a top-to-bottom reader: D1
(Emulators card alphabetical) is VOID — both console lists order by USAGE, unplayed alphabetical
below; and § 8's hourglass with R8.1/R8.2/R8.4 is VOID — the loading screen is the spinning cassette
alone.** ⚠ § 28's "Still OPEN" item 1 (the frozen settings busy screen) is ALSO stale — it is fixed
and deployed; `SPEC.md` and the run's `_index.md` are the newer writing and the code agrees with
them.

## Selection on a boxless card — the outline primitive (`areas/gaming/vintage/r36h/memory/20260916-i-four-rounds-of-an-invisible-selection-cue.md`)

**Manage collections draws no box in either state** — owner ruling D63: *"it's not only no box at
rest, it's no box ALWAYS."* `ui_rows.card_floats(item)` is the single decision, a predicate on the
card, not on selection. With no box to ring, the cursor is shown on the picture.

- ⚠⚠ **A colour-mod MULTIPLIES — NEVER colour-mod artwork to make a coloured shape from it.**
  `SDL_SetTextureColorMod` gives colour × picture, so a bright skin colour lands as mud wherever the
  art is dark (`filament`'s magenta came out `#601133`). Build the shape from
  `ui_rows.tile_mask(stem)` — a solid-white silhouette whose alpha is **thresholded at 64/255, never
  copied** — and colour-mod THAT: white × colour is the colour, exactly.
- ⚠⚠ **A soft halo can never be tuned into a border.** `ui_theme.blit_halo`'s ramp is
  `alpha // (ring * 2)`, so its outer ring fades to ~8 % opacity: that is a SHADOW, and neither its
  reach nor its colour changes what it is. **Three solid pixels at full alpha read at the skin's own
  ink contrast; seven soft ones read at nothing.** Marking a SELECTION is
  `ui_theme.blit_outline(tex, rect, color, alpha=255, thick=CUE_OUTLINE_PX)` — 3 px, full alpha,
  dilated over a disc. `blit_halo` is still worn by every console tile and must not be reached for
  here; its one-day `reach` argument, `HALO_REACH_FLOOR` and `selected_edge_role()` are deleted.
- ⚠ **The outline is a flat 3 px on every skin and does NOT read the skin's declared edge width.**
  Four skins mark selection with a 1px ring, and a ring reads because it runs unbroken around a
  card's whole perimeter — a silhouette has no perimeter to trade on.
- **General law, three rounds tuned the wrong thing before anyone looked at a rendered frame: if two
  rounds of tuning have not moved a visual fault, the PRIMITIVE is wrong, not the value.**

### ⚠⚠ Render ALL ELEVEN skins, and measure the PAINTED PIXELS — never the palette

The palette says what was ASKED FOR; only the pixels say what LANDED. Rounds 1-3 rendered four then
five skins, and **glass, phosphor and skin — three of the skins the owner then tested and failed —
had never been rendered at all.** The method that works, in
`gaps/manage-halo-v4/render.py`: render the frame twice through the real `App.handle()`/`App.draw()`
with the primitive monkeypatched to a no-op the second time, and diff them — **the pixels that
differ ARE what the primitive painted, exactly**, with no mask maths and no guessing. Report the
MEDIAN contrast of those pixels (a maximum can be one lucky pixel; a mean is dragged down by the
outline's own outermost pixel) plus the share at or above 4.5:1. Result: 1600 painted pixels per
skin, 100 % at or above 4.5:1, medians `jade` 4.94:1 (the lowest — and the owner's live skin) to
`phosphor` 19.37:1. The v3 soft halo measured 1.05-2.39:1 with under 9 % above the bar.

⚠ **A falling luminance ratio can be the improvement.** On `enamel` the "before" pair scored a
flattering redmean of 113 while both inks were near-black and differed only in DARKNESS; the "after"
pair sits at nearly the same lightness and differs in HUE, which is what the eye reads.

⚠ **The cue is measured, not SEEN — nobody has looked at it on the handheld.** Listed under
UNVERIFIED above.

## The loading screen is THE RACE since 2026-09-28 (`areas/gaming/vintage/r36h/memory/20260928-c-the-loading-screen-is-a-race.md`)

Four cartoon characters running comically over a scrolling green-hill course, FULL SCREEN (640×480;
owner, same day — the approved trial was a 360×240 window), nothing else. Composed LIVE from the clock: `ui_theme.loading_blits(n)` →
two landscape bands (hills slower than ground) + each runner's pose cell lifted by its hop, from
`assets/loading-land.png`, `assets/loading-runners.png` and `assets/loading-scene.json`, all written
by `icons/icons.py scene`. 8 poses at 110 ms. The repaint drive below applies unchanged.

- ⚠ The layout lives ONLY in `loading-scene.json`, and `make_deploy.py` must ship it (it packed only
  `.png` at the assets root until 2026-09-28 - a tarball deploy would have drawn a blank page).
- ⚠ Rebuilding the pictures: `icons.py scene` (free). New poses: one image call PER runner, every
  pose named and exaggerated - the method and its failures are the generate-image capability's
  `references/animated-loops.md`.
- The cassette below is RETIRED (kept on disk, decoded nowhere); its section stays for the repaint
  lesson, which is general.

## (Retired 2026-09-28) The loading screen was the spinning cassette, alone (`areas/gaming/vintage/r36h/memory/20260916-i-the-loading-animation-had-no-drive.md`)

Owner ruling D61: no panel, no ring, no caption, no progress bar — the cassette and nothing else,
which voids R8.1/R8.2/R8.4 and retires the hourglass. `ui_theme.LOADING_SHEET = "ui-tape-spin"`, 12
frames in 4 columns, 232×154 per cell, 90 ms each — a full turn is about a second. ⚠ The renderer
cannot rotate a texture, so the rotation is BAKED into the sheet's cells and drawn 1:1; re-run
`icons.py spin tape` after any rebuild of that tile, and keep the cassette FACE ON (an angled reel is
an ellipse and wobbles).

- ⚠⚠ **A clock-driven animation only moves when something REPAINTS it.** `ui_theme.loading_frame()`
  reads the wall clock and was correct all along — the DRIVE was missing: `App.draw_busy` paints its
  `SETTLE_FRAMES = 3` frames inside one microsecond, so all three land on the same cell. Before
  suspecting the artwork, the sheet or the frame time (all three were verified correct here), ask
  what is calling the painter and how often. The fix is `ui_theme.tick_loading()`, a throttled
  repaint any caller may call freely — **not a sleep, not a per-site special case.**
- ⚠⚠ **A long blocking call needs a YIELD POINT, not a faster painter.** `settings.apply()` blocks
  up to 120 s in `communicate()`. `settings._pump(fn, progress)` runs the work on a daemon thread and
  keeps the PAINTING on the caller's thread — **SDL's renderer belongs to the thread that created
  it** — joining 0.03 s between offers. `progress=None` keeps the old single-threaded path.
- ⚠⚠ **Check the owner's most-used path explicitly, by COUNTING CALL SITES.** The first fix wired the
  repaint into `app.py`, `ui_health.py`, `ui_reports.py` and `ui_theme.py` — and `ui_rows.py`, the
  settings path, had **zero**, so the 25-120 s waits he actually looks at still froze. "It animates
  now" from one screen is not a check; a grep for the call name across every module is.
- ⚠ **`settings.py` must stay importable with NO PySDL2** — it runs bare on the device — so UI
  feedback reaches it as a CALLBACK passed in from the UI layer, never as an import.
- ⚠ A **staging** picker (the 39 Emulators rows) passes `progress=None` on purpose: it returns in a
  blink with the settings list on screen, and a tick there would paint the cassette over it for one
  frame.
- ⚠ **Confirm an asset is actually DEPLOYED before taking the owner's verdict on it.** He rejected
  this screen twice while looking at a FALLBACK — the splash pictures had never shipped, so the
  screen he judged was never the screen that was built.

## Restart Row Stack — the save prefix is load-bearing (`areas/gaming/vintage/r36h/memory/20260916-i-a-service-restart-never-reaches-the-save-on-exit.md`)

The Start menu's first power row runs, as one string:
`/roms/tools/RowStack.sh --save; systemctl restart emulationstation`.

- ⚠⚠ **`systemctl restart emulationstation` NEVER runs anything after `app.py` in `RowStack.sh`** —
  the restart SIGTERMs the whole cgroup. Any command that restarts the service MUST run
  `RowStack.sh --save` first, or every staged collection, favourite, played count and setting made
  in that session is lost without a word.
- ✅ **The after-`app.py` apply block that used to be gated on `pidof emulationstation` is DELETED
  (2026-09-28, owner ruling Q1a)** — Row Stack never stops, starts or restarts EmulationStation
  again, including from the rescue path. `save_staged`'s `pidof emulationstation` guard is the only
  place that name still appears in `RowStack.sh`; it only REFUSES a save while a rescue
  EmulationStation runs.
- ⚠ **Use `pidof emulationstation`, never `pgrep -x`** — the name is 16 characters and the kernel's
  stored command name holds 15.
- **No power row may be a bare verb.** The three read **Restart Row Stack**, **Restart console**,
  **Shut down console** — lightest first, each behind a Yes/No confirm defaulting to No. A check in
  `ui_popups.py` enforces the wording and the order; `app.py --selftest` asserts the command string
  and that this row can never take the console down.

## Deploying — never list files by name (`areas/gaming/vintage/r36h/memory/20260916-i-the-deploy-manifest-listed-root-assets-by-name.md`)

- ⚠⚠ **A deploy manifest must never list files by name.** `make_deploy.py` listed the assets ROOT by
  a hard-coded tuple — `("logo.png", "hero.png", "loading.png")` — while every SUBFOLDER was
  enumerated, so a new top-level asset was invisible to a deploy and a deleted one lingered as a
  ghost entry. It silently omitted `assets/ui-tape-spin.png`, the loading animation's sheet, whose
  absence leaves the loading screen with nothing at all to draw. Fixed by enumerating the root the
  way the subfolders always were.
- ⚠⚠ **After adding any file the program loads at launch, build a real tarball and READ ITS FILE
  LIST.** Nothing else catches an omission — the program runs fine on the PC, where the file is
  simply there. There is no automated completeness check.
- ⚠ **Two methods for one folder inside one function is the tell.** The remaining instance is the
  subfolder tuple `("tiles", "icons", "splash")`, so `assets/console-art-owner/` is not enumerated —
  probably correct, since it holds the owner's source photographs (PC-side input to the tile
  converter, not device assets), but nothing in the file says which. Check it before adding a fourth
  art folder.

## ⚠⚠ A red check is not broken code (`areas/gaming/vintage/r36h/memory/20260916-i-a-red-check-is-not-broken-code.md`)

`ui_gpage.py` failed its own selftest and was reported to the owner as **another session's abandoned
BROKEN work**, which blocked his Played filter from deploying. **The FEATURE was correct; the CHECK
was stale** — its fixture was written against the v7 single `descs.json` while the library had moved
to v8 per-system files (`descs/<system>.json`, cache keyed `(app_dir, system)` via
`library.game_desc`). It cost a deploy.

- ⚠⚠ **READ WHY a check is red before calling the code broken.** A failing selftest says the test
  and the code disagree; it does not say which is wrong.
- ⚠⚠ **Never declare another session's file broken or abandoned from a red check alone** — that is a
  judgement about a peer's work on the weakest possible evidence, and it blocks whatever ships in
  that file.
- ⚠ **When a data layout changes, the FIXTURES are part of the blast radius.** Grep the old shape,
  not just the old call.
- ⚠ **`ui_gpage._selftest()` is NOT run by `app.py --selftest`** (which calls only `ui_health`,
  `ui_popups` and `ui_rows`). Run `python ui_gpage.py` by hand after touching the games page — the
  program's own rule, a few lines above, is *"A check nothing runs is not a check"*, and the file
  that just cost a deploy is in exactly that position. Surfaced, not fixed.

## The character collection pictures (`areas/gaming/vintage/r36h/memory/20260927-c-classic-character-collection-pictures.md`)

Deployed to card 1 on 2026-09-27/28: 30 classic game characters, TWO pictures each (`<char>-play`
playing a game, `<char>-toy` a toy figurine in its signature move) in `rows.py` `CHARACTER_ICONS`,
after the 20 objects. The picture picker (`ui_popups.py`) shows `PICKABLE_ICONS` in pages of 20;
the D-pad flows across pages, L1/R1 jump one. Same tile size and grid as every other picture.

- ⚠ Character keys build with `icons.py` `character_edge` (strip two grid pixels deep + clear
  specks), NEVER a painted outline — the owner reverted an even tinted outline on the handheld as a
  black border the other icons lack.
- ⚠ Never add a character to `COLLECTION_ICONS` — it asserts exactly 20 (page 1, the objects).
- ⚠ A PINK character keys out on magenta (Kirby: green field, blue base); a BLACK one vanishes on
  dark skins (Mr. Game & Watch: LCD grey).
- ⚠ `icons.py prompt` does not reproduce them — `icons/gen/<key>/prompt.md` does (made with three
  benchmark references by `archives/gaming-records/rowstack-build/character-icons-20260927/run.py`).
- ⚠ `cast route --caps image` → `zero_candidates` meant `GEMINI_API_KEY` missing from `rbtv.json`'s
  `env_file` (`.rbtv/config/.env`); the PC's Python 3.14 needed `pip install --user pysdl2 pysdl2-dll`
  before `app.py --selftest`.

## The System and Genre rows are REALISTIC RENDERS since 2026-09-28 (`areas/gaming/vintage/r36h/memory/20260928-c-system-row-icons-are-realistic-renders.md`, `areas/gaming/vintage/r36h/memory/20260928-c-genre-icons-redrawn-from-pixel-art.md`)

The GENRE row followed the same day: each genre REDRAWN from its approved pixel picture
(`icons/gen/_pixel/genre-<key>.png`, `icons.py` `REDRAW` + at most one `REDRAW_CHANGE`) — never
re-described. The Collections row stays pixel art.

- ⚠ Re-describing an approved picture in words loses it (the racing flag, twice) — REDRAW it.
- ⚠ A redraw keeps colours but may swap MATERIALS (painted tin ducks → brass) and copies the pixel
  art's VIOLET shadows unless told not to — both are in `REDRAW` now.
- ⚠ The pictures under `icons/gen/` are heavy files of git (`.gitattributes`), the redraw sources in `gen/_pixel/`
  included: on a machine without the heavy-file storage each is a small pointer file, and there copy the sources back from the committed run folder
  (`archives/gaming-records/rowstack-build/realistic-icons-20260928/g<N>/pixel-<key>.png`) before `gen` on a genre.
- ⚠ The model lights a DARK object with the magenta backdrop's reflection deep inside it —
  `real_tile` despills EVERY pixel (it also cleared 180-1,044 tinted pixels per System tile).

Deployed to card 1 on 2026-09-28: the eight `section-` pictures are realistic product renders in the
look of the console pictures (neutral body + one accent, straight-on, clean render), not pixel art.
`icons/icons.py` switches style (`REAL_STYLE`), references (console tiles) and converter
(`real_tile`) for every `section-` key by itself; method in `rowstack/icons/art-direction.md` § 6.
The genre and collection rows stay pixel art.

- ⚠ `real_tile` keys magenta out EVERYWHERE (a border flood fill left it in the TV handle and the
  cord loops) — safe only because `REAL_STYLE` bans magenta, pink and purple from the object.
- ⚠ At card size: edge-on objects become stripes, blank or symbol labels read as boxes or app
  icons, a symmetric fan reads as a colour picker — show the object's FACE.
- ⚠ A realistic tile is ~35-50 KB (pixel: ~4-8 KB) — check card 1's free space before a bulk push.
- ⚠ `console.py` from Git Bash needs `MSYS_NO_PATHCONV=1`, or `/mnt/...` becomes a Windows path.

The COLLECTIONS row's 25 object pictures and the Encyclopedia card followed later that day (`areas/gaming/vintage/r36h/memory/20260928-c-collection-icons-described-not-redrawn.md`):
DESCRIBED — subject sentence + `COLL_STYLE`, the live favorites/played/trophy/crown/sword tiles as the
only references (owner method); nine were redrawn first. The 60 CHARACTER pictures followed the same
day (`archives/gaming-records/rowstack-build/realistic-characters-20260928/`): subject + an `ALONE` clause + `COLL_STYLE`, the All games,
Themes, Platformer, Sports and Strategy tiles as references; ⚠ Kirby renders on green and Wario on cyan
(`icons.py` `FIELDS`) — the magenta key strips pink and purple from every pixel. Deployed to card 1
2026-09-28 (`areas/gaming/vintage/r36h/memory/20260928-c-character-icons-are-realistic-renders.md`).
- ⚠ A character prompt needs the `ALONE` clause — without it the model copies a reference or multiplies the figure (`areas/gaming/vintage/r36h/memory/20260928-c-character-icons-are-realistic-renders.md`).
- ⚠ The All-games reference can still be copied behind a figure; drop `collection-all` for that key rather than re-rolling (`ulala-toy`; same entry).
- ⚠ Check every raw image's background before `build`: ~1 in 20 comes back on a grey studio backdrop and becomes a rectangle tile (same entry).
⚠ NOT on the card yet (task in `r36h-tasks.md`).

- ⚠ `icons.py build all` builds the ALL-GAMES card; rebuilding every tile is `build --every` (the old
  spelling rewrote 54 approved pictures when that card was built) (`areas/gaming/vintage/r36h/memory/20260928-c-collection-icons-described-not-redrawn.md`).
- ⚠ Purple/pink objects are recoloured, never kept — the magenta key strips them (`areas/gaming/vintage/r36h/memory/20260928-c-collection-icons-described-not-redrawn.md`).
- ⚠ A see-through part becomes a hole the card shows through — ask every part solid (`areas/gaming/vintage/r36h/memory/20260928-c-collection-icons-described-not-redrawn.md`).
- ⚠ Dark object → HAIRLINE edge highlight, never a thick rim (`areas/gaming/vintage/r36h/memory/20260928-c-collection-icons-described-not-redrawn.md`).
- ⚠ ~1 image call in 7 returns text and no image: rerun that one key, it is not a bad result (`areas/gaming/vintage/r36h/memory/20260928-c-collection-icons-described-not-redrawn.md`).

## The Encyclopedia — a sourced history read on the handheld (built and copied to SD1 2026-09-16)

A Row Stack feature the owner asked for: an offline encyclopedia of gaming and home-computing history
carried on the card. It is its own Python + PySDL2 program at `tools/Encyclopedia/`, launched by
`tools/Encyclopedia.sh`, and opened from card 0 of Row Stack's Consoles row. The SD1 card copy passed
`tools/Encyclopedia/app.py --selftest`; after the card-0 correction over SSH, the console's
`tools/RowStack/app.py --selftest` also passed and Row Stack restarted with an empty log. **Owner has
since opened the app repeatedly and verified responsive machine lists and first article RIGHT;
bookmarks were explicitly removed and confirmed gone.** Startup remains ~5 s; media playback and
separate placement-aesthetics acceptance are unverified. Current handoff and recovery:
`encyclopedia/performance-media-status.md` — open it FIRST. Original design:
`archives/gaming-records/rowstack-build/encyclopedia-20260916/design.md`; later placement and bookmark rulings supersede it. Trails:
`areas/gaming/vintage/r36h/memory/20260916-c-encyclopedia-designed-and-master-system-researched.md`,
`areas/gaming/vintage/r36h/memory/20260916-c-encyclopedia-deploy-card-copy.md`.

Durable facts this established:

- Every machine page is **seven fixed chapters** (What it was / Where it came from / The hardware /
  How it sold / The games that mattered / How it ended / The one thing nobody remembers) plus a
  structured facts panel, a gallery, a videos section where film exists, and a demand-driven appendix.
- **Scope is the medium, not the card** — machines with no games on the card get pages too.
- Final owner-corrected placement is **floating card 0 in Consoles**, with the row initially selecting
  card 1, the first real console. The earlier own-row proposal is superseded; no System card was added.
- Period pictures are **committed to the vault repo** — verified PRIVATE on 2026-09-16 — **once, in
  final form**; processing iterations stay out of git.
- Storage is not a constraint: the card had 38.9 GiB free at the 2026-09-03 scan; the whole
  Encyclopedia's text is ~1 MB and a full picture set under 300 MB.

⚠ **Research comes BEFORE writing, always.** A research sub-agent returns a fact sheet — one line per
claim with its address, publication, date and confidence — and **never prose**; a seat that returns
readable paragraphs has FAILED, because nobody downstream can then tell sourced fact from model memory.
The contract is that run's `fact-sheet-contract.md`.

⚠ **Never resolve a disputed number.** Master System worldwide units are 13m / ~19m / ~20.8m depending
on the source, and Wikipedia's own regional list contradicts its own headline. The page says the
sources disagree.

⚠ **Sega Retro, ConsoleMods and Time Extension are bot-walled to agents.** Sega Retro is both the best
Sega part-number database and the largest advertisement archive; its absence weakened three of the five
Master System sheets (the games sheet landed at 11 firm claims out of 111). A HUMAN browser gets in.

⚠ **`cast route` sends open-access research to `opencode/grok-4.6`, which is out of credits** — every
seat dies in under a second with `personal-team-blocked:spending-limit`. The routed alternate
`claude/opus-5` works but is the expensive model; it must not become the silent default for the ~50
machines still to come.

⚠ **Every SDL entry module must call `sdl_path.ensure()` before `import sdl2`.** The console's Python
does not see PortMaster's `/roms/tools/PortMaster/exlibs` on its own; PC selftests with `pysdl2-dll`
do not prove the handheld import path.

⚠ **A special card inside the Consoles row is still a Consoles-row item.** The tab strip groups every
Consoles item through `rows.maker_groups()`, so the Encyclopedia card at position 0 must carry
`maker: Encyclopedia`; without it Row Stack crashes at draw with `KeyError: 'maker'` and the
three-crash guard leaves the console in BaRT (`areas/gaming/vintage/r36h/memory/20260916-i-encyclopedia-card-zero-needed-maker.md`).

⚠ **Deploy packages must include top-level `data/*.json`, not only `data/pages/*.json`.**
`compare.py` needs `data/compare.json`; a package missing it starts, then fails only when Compare
machines opens.

⚠ **Video playback on the device is still unproven.** The videos section can render a still frame and
caption without a player; do not call film playback working until the owner has seen it.

## Arcade console pictures, the Health report, a console's two entry tickets (2026-10-07)

- ⚠ **A console shows in Row Stack only when its folder holds a `gamelist.xml`** (`library._list_systems`), and has a name, a maker group and a picture only when `rows.py` `CONSOLES` has its row (47 rows; Naomi added 2026-10-07). Files without a menu file are invisible here and visible in EmulationStation (`areas/gaming/vintage/r36h/memory/20261007-i-naomi-was-invisible-and-naomi-2-does-not-run.md`).
- **The six arcade console pictures are GENERATED owner art** in `rowstack/assets/console-art-owner/` (arcade, mame2003, cps1, cps2, cps3, naomi): the top half of a plain one-colour cabinet, the brand's real logo, coloured controls - the form the owner chose. Method, the one-off script and every rejected trial: `archives/gaming-records/rowstack-build/console-art-20261006/`; reasons and traps: `areas/gaming/vintage/r36h/memory/20261007-c-arcade-console-pictures-are-generated.md`. ⚠ Cut-out tolerance 80, never 130. ⚠ `make_tiles_from_theme.py` rebuilds every console tile - check `git status assets/tiles`.
- **Health reports problems only** (owner ruling 2026-10-07): no `ext-unused`, no `hidden` findings, no side files, no launcher stubs, no missing picture or description on a hidden row; the reserve it expects is 300 MB (`health_checks.RESERVE`). `health_checks.py` imports `core/companions.py` - deploy that file with it. ⚠ By hand, `health.py --app-dir <program folder>` writes `reports/` beside the program (`areas/gaming/vintage/r36h/memory/20261007-c-health-report-shows-problems-only.md`).
- **The game type is the last line of a game's information list** (right of its picture) in every list, with the wrench icon `assets/icons/type.png` (`ui_gpage.gpage_metadata_lines`; `assets/make_icons.py` draws seven icons). A commercial release shows no line. Owner-approved 2026-10-07.
