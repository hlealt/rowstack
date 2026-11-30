# encyclopedia/ — the Encyclopedia program (router)

An offline, sourced history of game and home-computing machines, read on the R36H handheld. A
full-screen Python + PySDL2 program deployed to the card's `tools/Encyclopedia/`. Built 2026-09-16 in
one unattended night run. **Everything about this program lives in this folder** (this hub's rule: a
deployed program owns its folder). English only.

`_index.md` beside this file lists every file here. This file says WHEN to open which, and carries the
hazards that must fire before you act, not after.

## ⚠ Status — DEPLOYED ON SD1, OWNER-HELD FOR READING AND FILMS; FILM BUTTONS (2026-09-17) RIDE WITH THE PARALLEL DEPLOY

The program is on SD1 (`EASYROMS`) at `tools/Encyclopedia/`, launcher `tools/Encyclopedia.sh`,
entered from Row Stack's card 0 in Consoles. The owner has opened and navigated it repeatedly
(responsiveness fixes owner-verified 2026-09-16, `performance-media-status.md`)
and films play on the handheld — which is how the 2026-09-17 finding came: no key answered
during a film. The button fix (`navigation.md` § 13, `video-controls-status.md`) is
PC-proven and rides with the parallel session's deploy (owner ruling 2026-09-17 — its push is
from the files of this folder, which carry both change-sets). Until the film buttons are on the card
and he has paused a film by hand, film button control is unverified. *A PC render is not proof.*

## Open — at exactly this moment

Until they are beside this file, the first five files below are in `areas/gaming/vintage/r36h/rowstack/build/encyclopedia-20260916/` of the vault, and the two status notes are `build/performance-media-20260916/status.md` and `build/video-controls-20260917/status.md` here.

| Open | When |
|---|---|
| `status.md` | **ALWAYS FIRST.** The live status and handoff: what is done, what is owed, what is unverified, every owner ruling (E1-E12, N1-N7) and every flaw found while building |
| `navigation.md` | BEFORE changing ANY screen, button or movement. The navigation is a DESIGN, not an accident — Row Stack's carousel was deliberately rejected (owner ruling N6) |
| `schema.md` | BEFORE writing, editing or generating any page JSON |
| `fact-sheet-contract.md` | BEFORE launching or judging any research seat for new content |
| `app-spec.md` | BEFORE editing any module — the interfaces the eight modules hold to |
| `row-stack-wiring.md` | When the question is how this gets launched from Row Stack. The final placement is card 0 in Consoles; owner handheld proof is still owed |
| `areas/gaming/vintage/r36h/r36h-tasks.md` | Open work. Use the `sb-task` skill, never hand-edit |

## Tripwires — fire before you act

⚠⚠ **NEVER edit, move or delete anything of Row Stack's own** — everything in this repository outside this folder. Row Stack is the console's entire
front end and the console boots straight into it; a mistake there means the owner lands in the blue
BaRT rescue menu at every power-on. This program READS Row Stack's skins and game index and writes to
neither. That separation is owner ruling N1 and it is the reason this folder exists.

⚠ **B is back, everywhere, always.** No screen may repurpose it. A reader who trusts B goes deep; one
who does not stays on the surface. This is the single rule the whole navigation rests on.

⚠ **Body text is never smaller than 20px**, and every colour pair is contrast-checked at 4.5:1 in all
11 skins. `theme.py --selftest` asserts both. A skin whose pair fails gets a passing colour swapped in
automatically — do not "fix" that by lowering the floor.

⚠ **A dead `[[link]]` is a dead end on a device with no network.** `validate.py` fails the build on
one, and `make_deploy.py` runs it first. Never add a link to a page that does not exist yet, and never
silence the validator to get a package out.

⚠ **Never resolve a disputed figure.** Units sold disagree between sources for almost every machine.
A page SAYS the sources disagree and gives each with who published it. Collapsing a dispute is the
worst defect this content can carry, because it looks authoritative.

⚠ **Card 1 has been under its reserve before and it stopped Row Stack starting.** `prefs.py` survives
a failed write by keeping state in memory, but check free space before deploying media.

⚠ **The console's Python does not see PortMaster's SDL library by default.** Every SDL entry module
must call `sdl_path.ensure()` before `import sdl2`, and deploy packages must include `sdl_path.py`.
Desktop selftests with `pysdl2-dll` do not prove the console import path.

⚠ **Top-level `data/*.json` files are deploy inputs too, not only `data/pages/*.json`.**
`compare.py` needs `data/compare.json`; a package missing it can pass startup and then fail only when
the owner opens Compare machines.

⚠ **Video button control on the device is UNPROVEN.** Films play (owner-proven 2026-09-16), and
since 2026-09-17 the buttons answer while one plays (`navigation.md` § 13): B stops the film, A
pauses, ◀/▶ seek 10 s, L/R 60 s — mpv preferred for its command pipe, ffplay answering B alone.
The no-player screen still renders honestly (still frame, caption, length). Do not call the
button chain owner-proven until he has paused a film by hand.

## Checks that must pass before you call a change done

```
python -X utf8 app.py --selftest        # the whole program, including B-pops and position restore
python -X utf8 theme.py --selftest      # contrast in every skin, wrapping, 20px floor
python -X utf8 validate.py              # every page against schema.md
python -X utf8 app.py --page megadrive --shot shot.png    # a real frame, not blank
```

> `AGENTS.md` here is a pointer to this file. This `CLAUDE.md` file is the source of truth.
