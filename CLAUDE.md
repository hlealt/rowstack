# rowstack — Row Stack, the program (router)

The redesigned console-selection screen for the R36H handheld: a full-screen PySDL2 program
deployed to the card's `tools/RowStack/`. Started 2026-09-13 as a copy of the retired JSM program and
diverges freely. English only.

**This is its own git repository** (`workbench/rowstack/`) with a public remote, `origin`
(`https://github.com/hlealt/rowstack.git`; the tech module plan's entry `Rowstack's remote`). Nothing in this file
authorizes publishing it. It lived in the vault at
`areas/gaming/vintage/r36h/rowstack/` until 30 Nov 2026; the vault keeps that history, this repository
starts with one commit. Its run records are archived at `archives/gaming-records/rowstack-build/`
(closed to agents); what is still current from them is in `docs/` and `device-scripts/`. A path
that starts `areas/` or `archives/` is in the vault, from the installation root, two levels above
this folder; every other path is from this repository's root.

The game-library tool's engine (`core/`) is found by `engine_path.py`: `core/` beside the program (the
console), else the environment variable `GAME_LIBRARY_HOME` (the folder that holds `core/`), else the tool
in the installation (`.rbtv/mirror/tech/gaming/capabilities/tools/game-library`).

`_index.md` beside this file lists every file here. This file says WHEN to open which, and carries
the hazards that must fire before you act, not after.

## ✅ FINISHED — the cosmetic pass is DONE (2026-09-16)

**The run `rowstack-cosmetics-20260915` is CLOSED** (its folder is archived at
`archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/`). Every requirement in its §§ 1-8 and 20-28 is
built, deployed to card 1, self-tested on the device and confirmed by the owner on the handheld
(*"I have checked and it looks good"*). **Nothing in it is live work — never pick a task up
from it.**

Closed is not dead. It stays the place to look **BEFORE changing anything it touched**: its
requirements, now `docs/cosmetics-requirements.md`, are the record of ~66 owner rulings (D1-D66), several of which
supersede each other; the investigations and renders the owner judged by (`gaps/`) are in the archive folder. Open it at that
trigger — never browse it cold.

⚠ **Two rulings in it are VOID and will mislead anyone reading top-to-bottom:**

- **D1 — the Emulators card ordered alphabetically — is VOID.** BOTH console lists are ordered by
  USAGE, with the unplayed consoles alphabetical below.
- **§ 8's hourglass, and R8.1 / R8.2 / R8.4, are VOID.** The loading screen is a spinning cassette,
  ALONE — no panel, no ring.

## Open — at exactly this moment

| Open | When |
|---|---|
| `SPEC.md` | **ALWAYS FIRST.** The build contract and the live status: what is deployed, what is OWED, what is proven versus unproven, known traps, the deploy recipe. ⚠ There are SEVERAL status sections, newest at the top — read the top one, then as far down as you need |
| `DESIGN.md` | BEFORE changing the look — colour tokens, layout, the skin architecture and its rulings |
| `SKINS.md` | BEFORE adding or adopting a skin. ⚠ `python -X utf8 skins.py --check` validates every skin against the contrast floors; run it after any skin or token change |
| `icons/CLAUDE.md` | **BEFORE making, changing or judging any genre, collection or section picture.** The artwork is GENERATED pixel art since 2026-09-15 — the System, Genre and Collections rows (characters excepted) and the Encyclopedia card realistic renders since 2026-09-28 — and has its own folder, method and tool. ⚠ `icons.py gen` is a PAID image call |
| `docs/standalone-boot.md` | **BEFORE touching how the console boots, BaRT, the unicorn splash, or anything that starts, restarts or stops Row Stack** — and before a rewrite in another language. ✅ **The console BOOTS STRAIGHT INTO ROW STACK since 2026-09-15** (owner-proven): read its § 11 FIRST — the device results, every owner ruling, the stock files changed on the console, and the device scripts that re-apply them after an ArkOS update (`device-scripts/_index.md`). |
| `docs/cosmetics-requirements.md` | BEFORE changing any colour, wording, ordering, icon, loading screen or menu row the cosmetic pass settled — the ~66 owner rulings behind what is on the device today. ✅ **That run is CLOSED** (see the section above, including its two VOID rulings): a record to consult, never a queue to work from |
| `encyclopedia/status.md` | **BEFORE any work on the Encyclopedia** — the offline, sourced history of gaming and computing that is read on the handheld. ✅ The Encyclopedia is DEPLOYED ON SD1 (`encyclopedia/CLAUDE.md`, Status; the earlier line here, "designed, not built", was stale). Its document: twelve owner rulings, the seven-chapter machine page, and the Master System researched into 625 sourced claims. ⚠ Its sibling `fact-sheet-contract.md` governs every research seat — a seat that returns PROSE has failed. ⚠ Never resolve a disputed number; the ten traps are in `status.md` |
| `archives/gaming-records/rowstack-build/_index.md` | ONLY when `SPEC.md`, a task or a memory entry points at a run. Never browse it cold. The archive is closed to agents: what was still current from it is in `docs/` and `device-scripts/` |
| `docs/` | The facts and rulings kept with the program: `row-stack.md` (the durable facts), `game-manager.md` (the parts of the retired JSM still used), the four pages in `docs/live/`, the three rulings pages above. `docs/index.md` lists each with its source |
| `docs/r36h/README.md` | When the question is about the console itself (set up, flash and boot, ArkOS, cards, games, SSH, ports, buttons, speed, backup) and you do NOT have the `device-expert` skill. With that skill, skip this folder: it holds the same pages. Generated by `docs/make_r36h_guide.py`; never edit it by hand, change the skill's page and run the script |
| `docs/menu-absorb-rulings.md` | BEFORE adding, removing or wording ANYTHING in the System row — the owner's own judgement on what belongs in Row Stack |
| `docs/art-direction-rulings.md` | BEFORE changing anything about the card artwork or where icon work lives |
| `docs/row-stack.md` | For the hub's view of this program — how it relates to JSM, the card layout it writes into, and the deploy contract (moved from `areas/gaming/vintage/r36h/reference/`) |
| `docs/game-manager.md` | When the question is about the Health and delete engines, the reports and the collections that came from JSM (the retired program) |
| `areas/gaming/vintage/r36h/r36h-tasks.md` | Open work. Use the `sb-task` skill, never hand-edit |

## Tripwires — fire before you act

⚠ **The device's real data lives at `/roms/tools/RowStack/data/`, a subfolder of the program, not
beside it and not at the program root.** The subfolder is deliberate — SPEC.md § Deploying sweeps
`*.py` at the program root on every deploy, and a subfolder can never be caught by that. The PC
`game-library` CLI reads those files. `index.json` and `data/` in THIS folder are PC-run scratch,
gitignored, and are NOT the device's data — never confuse `data/marks.json` with the tracked
`marks.json` beside it.

⚠ **Writes to a game's `setting`, `favorite` or `played` state are STAGED and applied only with
EmulationStation STOPPED.** Nothing added to that applier may raise out of the per-entry loop — one
exception there abandons the rest of the batch mid-write.

⚠ **Row Stack IS the front-end — there is nothing under it.** The console boots into it; a crash restarts
it, three fast crashes open the blue BaRT menu; it has NO Exit (leaving is the Start menu's Turn off /
Restart). A change that stops it from starting leaves the owner in BaRT at every power-on — run
`app.py --selftest` on the device AND restart the service with remote access on before calling a deploy done.

⚠ **"Card 1 is 100 % full" was the state of the unit given away** (corrected 30 Nov 2026; the current fill of the owner's own card 1 is unverified). The rule it taught stands: keep deploy backups on the PC, never beside the file on the card — 390 KB of them
pushed card 1 under the `/roms` reserve and Row Stack could not create its log
(`areas/gaming/vintage/r36h/memory/20260915-i-card-1-under-the-union-reserve-stopped-row-stack-starting.md`).

⚠ **A PC render is not proof.** Every artwork and layout fault this program has had passed a PC
check and was found by the owner on the device. `app.py --shot --keys --theme` photographs a real
frame on the PC; that is evidence, not proof. Name what is unverified.

⚠ **Other sessions may work in this repository.** Re-read before editing after a rejection, and
never run a whole-tree `git stash`, `git restore` or `git checkout` without a pathspec. Commit here, in this repository, with
`git -C workbench/rowstack`; commits are pushed to `origin`, fast-forward only (never forced).

⚠ **Before any Tools-menu shell script**, read the device page (`areas/gaming/vintage/r36h/reference/device.md`, or the device expert's `r36h-tools-menu` page once the module holds it): every one must end on a
controller-dismissable prompt, or the owner is stranded on a dead screen.

## Where pictures and games go

**Albums** (the pictures of Select's Picture show).
- Mixed Games (called Standard until 2026-12-24) is `assets/splash/` in this repository. Any other album is a folder of PNGs, `<data dir>/albums/<Album name>/`; on card 1 that is `tools/RowStack/data/albums/<Album name>/`, which a deploy never ships into or deletes.
- The pictures are 640x480, or 320x240 (half the screen, which doubles sharply; that case is not yet seen on the handheld).
- Which albums are on is the `albums` pref, `["Mixed Games"]` by default (a saved `"Standard"` reads as Mixed Games); the card is System > Albums, the first System card, since 2026-12-24: the albums under a "Photo albums" caption, then Seconds per picture under "Screen saver".

**Loading screens.**
- They go in the `loading/` subfolder of an album; Mixed Games' is `assets/splash/loading/`, with none shipped.
- A file is a `.png` or a `.gif`, or a folder of PNG frames with a `sequence.json` (a sequence). Exactly 640x480 is full screen; any other size is an icon that drifts.
- A GIF shows as its first frame, a still, where `IMG_LoadAnimation` is absent (ONCA's SDL_image 2.0.4, the console `SPEC.md` names).
- Every loading screen on the console is used, whatever albums are on; there is nothing to choose (owner, 2026-12-24: one loading screen per console, the one put on it). THE RACE shows only when the console has no loading screen file, or the one picked fails to load. A saved `loading` pref is ignored and dropped at the next save.

**Games.**
- On the PC the library is `easyroms/<system>/`, and every new download lands in `inbox/<system>/`. In a system's folder in the library a game sits at the root or in `Library/`.
- `game-library` is the only tool that writes game files to a card. A write to a card or a handheld follows `docs/r36h/card-safety.md`; this section states no rule of its own.
- Not stated by the sources read: whether any game file goes into this repository, and the path for adding an album over SSH (`SPEC.md` gives one under `/roms`, and also says never to create a file under `/roms`).

## Checks that must pass before you call a change done

```
python -X utf8 app.py --selftest        # the whole program
python -X utf8 rows.py                  # row and tile-naming rules
python3 engine_path.py --selftest       # the engine lookup
python3 durable_write.py --selftest   # the one function that replaces a file
python -X utf8 skins.py --check         # only after a skin or token change
python -X utf8 icons/icons.py list      # only after an artwork change
```
