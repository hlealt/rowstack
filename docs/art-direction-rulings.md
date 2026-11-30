> Source: `archives/gaming-records/rowstack-build/rowstack-art-direction-20260914/owner-rulings.md` (its archive place), at vault commit `f2a338a456`, blob `0fac21b4d98d`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# Owner rulings — the genre / collection / section artwork rebuild (2026-09-14)

Every ruling the owner made in this run, in the order made. **Read this before changing anything
about the artwork or where it lives.** Rulings are settled; do not re-argue them, and do not let a
later document quietly contradict one.

## Why this run exists

The owner's words: the console pictures look designed, the genre and collection pictures *"are too
poor, they do not have a design feel, they don't look like anyone thought about them"* — and a
second, deeper complaint: *"mostly they have no meaning… for collections we don't even have a
direction. There's no reason for any of the icons that are there, so we have total freedom."*

So both the LOOK and the SUBJECT are open. Nothing about the current pictures is protected.

## The art rulings

| # | Ruling | What it forbids |
|---|---|---|
| 1 | **Full-colour rendered pictures**, matching the console tiles. The art no longer recolours with the skin. | Flat two-ink stencils; line icons; anything tinted at draw time |
| 2 | **Genres are a real object from the real world** — a physical thing you could photograph | Abstract signs: arrows, speech bubbles, generic glyphs |
| 3 | **No era restriction.** Any decade 1977–1999; pick whatever object marks the genre best | Forcing one era and accepting a strained object to keep it |
| 4 | **Clean, as-new condition** | Scuffs, yellowing, dust, any "aged" treatment |
| 5 | **The 20 collection pictures are enamel pins / vinyl stickers** — one shared material, symbols stay instantly readable | Making the 20 era objects like the genres |
| 6 | **The 6 settings sections are objects too**, not signs | Gears, sliders, wrenches |

## The delivery rulings (owner, later the same session)

| # | Ruling |
|---|---|
| 7 | A folder `rowstack/icons/` holds the icon work: the drawings, the art directives, and whatever documents help an agent design more icons later |
| 8 | That folder carries its own `CLAUDE.md` |
| 9 | `rowstack/` itself gets a `CLAUDE.md` — it had none |

**Agent adjustment accepted under ruling 7 (stated to the owner, not yet contradicted):** `icons/`
is the SOURCE home (editable drawings + directives + the renderer); `assets/tiles/` stays the
BUILT output the app loads. The app's tile path is hardcoded — `ui_rows.py:642` builds
`assets/tiles/<stem>.png` — so two art homes without a one-way rule between them drift silently.
⚠ **Never hand-place a picture in `assets/tiles/`; edit the source in `icons/` and run the
renderer.**

## Findings that constrain the work (measured, not opinion)

1. **The console tiles are NOT this project's artwork.** They are 124 controller renders copied out
   of the `R36H-theme-epicnoir` EmulationStation theme installed on the handheld
   (`../../bulk/theme-art/`, gitignored). That is the quality bar, and it is third-party work.
2. **The same theme's genre art is useless here** — checked, not assumed. Its `platformers`,
   `racing`, `fighting`, `puzzle`, `rpgs` pictures are dark cinematic backgrounds (an empty
   racetrack, a dark stadium); several have no subject at all and none survives at tile size.
3. ⚠⚠ **SUPERSEDED 2026-09-15 — this finding is FALSE now.** It read: *"No image-generating tool
   exists in this workspace… production is vector drawings… there is no other path; do not go
   looking for one."* That was true when measured and it stopped being true when
   `gemini-3.1-flash-image` appeared in the roster and the `generate-image` skill was installed.
   **Generation is now THE method** (owner ruling 2026-09-15) — see `../../icons/art-direction.md`
   and `areas/gaming/vintage/r36h/memory/20260915-c-rowstack-icons-generated-not-drawn.md`. Every art-direction
   decision recorded ABOVE this line was made under a constraint that no longer holds; read them as
   history, not as rules. ⚠ The general lesson: a capability absent today is not absent tomorrow —
   re-run `cast route --caps image` rather than trusting a recorded absence.
4. **Vector art can reach the bar.** The tier-3 SVG consoles already drawn on this project sit
   credibly beside EpicNoir's renders — softer proportions and no printed labels, same family.
5. **Measured house style of the 124 EpicNoir renders** — the spec states numbers because
   "desaturated ~10 %" was wrong:
   - Canvas 530 × 400; the subject fills ~87 % of width, ~70 % of height
   - Median saturation **0.03** — the bodies are essentially grey — but ~18 % of pixels are near
     fully saturated. The signature is **a neutral dark body with small areas of intense colour**
   - Half of every picture sits **below 20 % brightness**; the bright quartile carries the highlights
   - **No cast shadow, no floor reflection.** Every piece is a clean cut-out with a 2–4 px soft edge
6. ⚠ **A stale document contradicts finding 5.** `archives/gaming-records/rowstack-build/system-view-redesign/artwork/_index.md`
   still tells agents to draw a baseline, a contact-shadow ellipse and a blurred floor reflection,
   and still reads as though tier 3 were the adopted path. The theme art superseded it and nobody
   updated it. It MUST be reconciled when the new directives land, or the next agent gets two
   specs that disagree.

## Test rig — already exists, do not build another

`python -X utf8 app.py --shot <out.png> --keys "DOWN,RIGHT" --theme <skin>` renders one real frame
of the real screen with any of the 21 skins. That is how a candidate picture is judged: in the
card, at real size, beside a console tile — never as a standalone drawing.

## Traps carried forward from this hub's memory (checked 2026-09-14, owner prompted)

Four memory entries from the same day record artwork faults already paid for on this program:
`20260914-c-rowstack-skin-inked-art-and-rounded-corners.md` (the two-ink system ruling 1 now
discards), plus three issue entries — `…-pictogram-mask-encoded-brightness-not-coverage.md`,
`…-second-icon-ink-kept-collapsing-onto-the-first.md`, `…-the-two-ink-masks-left-a-gap-where-they-met.md`.

Three things transfer to full-colour art:

1. ⚠ **A code change MUST ship with the new art.** `rows.py:158` sets
   `FLAT_TILE_PREFIXES = ("genre-", "collection-", "section-")` and `ui_rows.py:581` colour-mods
   every tile matching them — one skin colour multiplied over the whole picture. Those are exactly
   the three prefixes being converted. **Full-colour art dropped in without removing those prefixes
   renders as a flat silhouette.** The existing comment says why console art is exempt: "a multiply
   would destroy" its colours. That now applies to all 50 new pictures.
2. ⚠ **Never judge artwork on one skin.** Today's brightness fault was nearly invisible on the dark
   default and obvious on `platinum`. Every artwork judgement in this run renders on at least three:
   one near-black, `platinum` (near-white card), and a saturated one (`sonique` or `lcd`).
3. ⚠ **A PC render is not proof.** Every one of today's faults passed a PC check and was found by
   the owner on the handheld. The final ruling is made on the device.

**Consequence of ruling 1 the owner was told about:** going full-colour discards the skin-inked
two-mask system built earlier the same day through four consecutive failed attempts. Accepted —
matching the console row is worth more than art that follows the skin. Recorded so nobody
"restores" the mask pipeline for these three prefixes later thinking it was lost by accident.

## Review round 2 — the owner's review of the deployed set (2026-09-14 night)

The owner looked at all 50 on the handheld and rejected eleven. **The governing ruling is now
`icons/art-direction.md` § 3b: ONE IDEA PER PICTURE**, in the owner's words *"sometimes less is
more"* — with the explicit qualifier that this does NOT mean plainer: *"I'm not saying a lower
quality icon, I'm saying less things."*

### Subjects replaced (the object was wrong, not the drawing)

| key | Was | Now | Owner's reason |
|---|---|---|---|
| `platformer` | Pogo stick | **A big coiled spring** | Read as a car suspension part |
| `sports` | Referee's whistle | **A basketball through a hoop and net** | Generic grey barrel |
| `light-gun` | Orange light-gun pistol | **A shooting-gallery duck target** | Disliked; also removes the second gun from the row |
| `music-dance` | Two metronomes | **The vinyl records** (moved from `themes`) | Owner asked for the System row's records here. Metronomes kept at `icons/src/alt/` |
| `themes` (Look) | Vinyl records | **A paint-chip fan deck** | Needed a new subject once the records moved |
| `favorites` | A plain yellow star | **A star medal with a ribbon** | *"I don't like just a single yellow star"* — ⚠ this one failed for being too PLAIN, the opposite of § 3b |

### Simplified (subject kept, elements removed)

| key | Removed |
|---|---|
| `explore` | Far fewer ornaments on the brass key |
| `maze-single-screen` | Fewer walls, bigger ball |
| `puzzle` | The second small cube dropped entirely |
| `2d-shooters` | Wheels, propeller clutter, struts — it *"looks like a plane and a car"* |
| `played` | The return arrow — *"maybe just have the clock"* |

### Still open — the owner said more review is coming

`compilation-misc`, and the `lightning` and `clover` badges, were flagged as weak by the agent and
have NOT been ruled on. Do not redraw them unprompted.

⚠ **The lesson for the checker.** All fifty passed every automated check and eleven were still
wrong. The checks measure frame fill and rule breaches; they cannot measure whether a picture reads.
Never report a batch as good because `render.py` printed `ok`.
