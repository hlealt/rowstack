---
type: reference
tags: [r36h, gaming, rowstack]
---

# Art direction — how a Row Stack icon is made

**The method is GENERATED PIXEL ART.** Owner ruling 2026-09-15: *"this generation will become the
method."*

⚠ **EXCEPT the System and Genre rows, GENERATED REALISTIC RENDERS since 2026-09-28** (owner) — the
same generate-then-convert method, a different prompt and converter. § 6 is their whole method;
§§ 1-5 below are the pixel method the collection rows still use.

An icon is made by describing the object to an image model, converting what comes back into a tile,
and looking at it on the device. Nobody hand-places pixels any more. Every hand-drawing idiom this
project tried — smooth vector illustration, hard-bevelled flat art, hand-written pixel art — was
rejected by the owner, and the record of why is one memory entry:
`areas/gaming/vintage/r36h/memory/20260915-c-rowstack-icons-generated-not-drawn.md`.

---

## 1. The prompt is two halves, and only one of them changes

```
"Pixel art icon of " + <subject> + ". " + STYLE
```

| Half | Where it lives | Changes per icon? |
|---|---|---|
| **STYLE** — the idiom, palette, edges, composition, background, prohibitions | the `STYLE` constant in `icons.py` | **NO. Identical for all 52.** That is what makes them one set |
| **Subject** — the object, its materials, colours and pose | that key's row in `subjects.md` | Yes — it is the only thing that varies |

Print any icon's full prompt without spending anything:

```
python -X utf8 icons.py prompt <key>
```

⚠ **Never pass a one-off prompt by hand.** If a subject needs changing, change `subjects.md`, so
the next person regenerates the same picture instead of a different one.

---

## 1a. NO OUTLINES — owner ruling 2026-09-15

> *"Some images have a black border, some do not. I would rather all of them not have one… the
> console pictures don't have one, the depth is achieved through shading."*

**No black border, no dark keyline, no contour.** Form comes from shading and value contrast, the
way the 46 EpicNoir console renders beside them do it. `STYLE` says so explicitly, and asks for a
LIGHT RIM where the object meets the background instead.

⚠ **The risk this trades away, and the check it forces.** The dark outline was what guaranteed a
silhouette on a near-black skin. Without it, a dark-bodied object can dissolve into a dark card —
a fault this project has already paid for once. **Every picture must therefore be checked on a dark
AND a light skin**, not just looked at on the contact sheet.

Measured when the ruling was made: 30 of 52 pictures had a dark border, 22 did not — and the
pictures the owner had praised most (`themes`, `pinball`, `puzzle`, `coin`) were already in the
borderless group.

---

## 1b. The standard — owner ruling 2026-09-15

> *"We're not generating icons, we're generating beautiful pixel arts that we're going to use as
> icons."*

Every picture is judged as a piece of art on its own, not as a functional glyph that merely reads.
The four System pictures generated first were rejected for exactly this — nothing was wrong with
WHAT they depicted, they simply lacked care. The `STYLE` constant now opens by asking for art.

**In practice this lands in the SUBJECT sentence.** A sparse sentence produces a competent,
lifeless object; a sentence that names the angle, the light, the materials and one telling detail
produces something worth looking at. Compare:

| Sparse | Rich |
|---|---|
| "a 3.5 inch floppy disk seen face on" | "a 3.5 inch floppy disk at a slight angle, cobalt blue shell with a brushed metal shutter, a cream label, the write-protect tab open, a soft highlight along its top edge" |

---

## 2. Writing a subject sentence

The sentence is a **description an illustrator could work from** — not a label. "A desk telephone"
gives a generic result; *"a chunky vintage desk telephone, the handset resting on its cradle, with
a round rotary dial on the front and a short thick coiled cord"* gives the one on the device.

Name, in this order: **the object, its material, its colours, its pose.**

Rules that survive from every earlier round, because they are about the SUBJECT and not the medium:

- **ONE IDEA PER PICTURE.** Owner: *"sometimes less is more."* ⚠ This does NOT mean plainer — a
  plain flat star was rejected for being too plain and became a star medal.
- **No text, no logos, no licensed characters.** They vanish at this size and they are somebody's
  property. `STYLE` already forbids them; do not undo it in a subject.
  ⚠ **ONE owner-made exception: the CHARACTER marks** (`-play` / `-toy` keys, 2026-09-27) are
  licensed game characters on purpose — realistic renders since 2026-09-28, like the objects. Their rules
  live in `subjects.md` § Characters; the object marks keep every rule here.
- **No two pictures in the same row share a silhouette.** The player flicks past them.
- ⚠⚠ **AN OBJECT WITH FEW PARTS CANNOT BE DRAWN WITH CARE — count its parts before you write the sentence.** The owner's standard is § 1b (*"we're generating beautiful pixel arts"*), and it is the SUBJECT that decides whether that is reachable. Every picture he loves has many parts: the clock has bells, feet, a bezel, hands and hour marks; the star medal has a ribbon, a set gem and a scalloped edge; the pogo stick has a spring, footpegs and handlebars. The satellite dish had three (bowl, mount, horn) and was rejected across THREE attempts before he named why — *"it lacks care, it does not look like art, I don't feel like looking at it as I do to the others"*. ⚠ A "lacks care" verdict is NOT answered with more colour: that was tried on the dish and lost. It is answered with more OBJECT, or a different object.
- ⚠⚠ **Name a see-through material as TINTED AND OPAQUE, or the background keys out INSIDE it.** The first hourglass said "clear glass"; the model painted the magenta field straight through the bulbs and the converter removed it, leaving PINK PATCHES inside the glass. Glass, gems, screens and water all need a stated colour and an explicit "not see-through". (`gem` and `cassette` survive because they are named as solid purple objects.)
- ⚠⚠ **NEVER name anything BEHIND the object — not a panel, not a backing, not a surface.** `STYLE` forbids scenery, but a subject sentence overrides it: *"cream plastic behind"* made the model fill the ENTIRE frame with cream, so there was no magenta to key and the tile came back a full-bleed RECTANGLE rather than an object (`spindle`, 2026-09-16). Describe the object and its own materials only.
- ⚠⚠ **Anything SMALL on a SHADOWED face does not survive this pipeline.** The first router asked for four tiny status lamps along its front edge; the model drew that face in shadow and not one lamp rendered, leaving a colourless box. Put a small telling detail on the LIT face and make it LARGE. Same failure as `robot`, whose details were *"too small to grab"*.
- ⚠⚠ **Every TECHNOLOGY subject is period-locked to the cartridge era.** A machine, a device or a medium must be one that existed alongside the consoles. Non-technology subjects (a Rubik's cube, boxing gloves, a skull) are exempt — they belong to no era, which is why they never jar. Owner ruling 2026-09-16, on a Wi-Fi router drawn for `network`: *"this is a Wi-Fi router. There was no Wi-Fi. Everything resembles a much older age."* ⚠ The word "retro" in a sentence does NOT do this work — it produced that exact anachronism. Name the period object. Full record on the `network` row of `subjects.md`.
- **Genre pictures are not game controllers** — the Consoles row is already 46 of them. `fighting`
  is the one exception.

---

## 2b. The MAGENTA background — why, and why it is not negotiable

`STYLE` asks for a **plain solid magenta (#FF00FF) background** and states the object must contain
no magenta. That is a chroma key, and it exists because everything else failed:

The model used to be asked for black, and **often ignored it and used white instead**. A single
keying tolerance cannot serve both. On a dark background a dark object EDGE is indistinguishable
from the background, so the keyer either left a light halo or tunnelled through pale parts of the
object and hollowed it out — it ate the steel blades of `sword` and the terracotta body of
`simulation`. An audit of all 52 measured the pattern exactly: **every halo and erosion case sat on
a near-black background; every white-background tile was clean.**

Measured on one icon, near-black vs magenta: edge-vs-interior **0.07 / 0.35** (a visible ring)
became **0.50 / 0.47** (clean), with zero magenta-tinted survivors.

⚠ **There is deliberately NO "light rim" instruction in `STYLE`.** One was added when black
outlines were banned — *"keep a LIGHT RIM where the object meets the background"* — and the model
did exactly that on **10 of 52** tiles, which the owner reported as white borders. **Asking for a
rim is asking for a border.**

⚠ **`fighting` refused magenta twice** and is keyed on white. Its gloves are red, so white keys
cleanly. Not every subject will accept the chroma colour; check the corner and accept white when the
object is far from white.

---

## 2c. `rekey` — changing a picture WITHOUT reinventing it

`icons.py rekey <key>` is image-to-image: it hands the model the picture it already made and asks
for narrow changes (magenta background, no rim, no outline). **This is how an owner-approved picture
survives a rule change.**

⚠ **The failure it exists to prevent:** when black outlines were banned, 30 tiles were regenerated
from scratch — which threw away 30 pictures the owner had approved and rolled 30 new ones he had
not. Owner: *"take the original image that I approved."* The originals were parked at
`gen/_alt-<key>-outlined/` and restored. **Before regenerating anything the owner has approved,
park the original and prefer `rekey`.**

⚠ **`rekey` will NOT remove a black outline.** It was asked to across all 30 and kept every one. A
FRESH `gen` obeys "no outline"; image-to-image does not. So outlines come off in the converter — see
§ 3 — and that is a deliberate division of labour, not an oversight.

---

## 2d. Style references — tested, not yet the method (owner test 2026-09-15)

Attaching tiles the owner likes as reference images, with his reason for each, was tested on
batches of three to six keys and he adopted the results; each adopted key is marked on its row in
`subjects.md`. Record:
`archives/gaming-records/rowstack-build/icon-reference-test-20260915/_index.md` and
`areas/gaming/vintage/r36h/memory/20260915-c-icon-style-references-clock-and-skull.md`.

### The benchmark set — SIX tiles, owner-ruled 2026-09-15

**These are the owner's own favourites, and they are the reference images to reach for whenever an
icon is being created.** He named them for exactly this purpose: *"write down those icons that I
told you — those are my favorites, for benchmarks, for whenever creating those icons, use those as
benchmarks."*

| Key | What the picture is | How he ranked it |
|---|---|---|
| `collection-played` | a round brass alarm clock, cream enamel dial, bold dark hands and hour marks, two bells on top | **liked most** |
| `collection-favorites` | a gold star medal hanging from a short striped ribbon | **liked most** |
| `collection-skull` | a bone-white human skull seen face on, with dark eye sockets | *"I also like the skull very much"* |
| `genre-platformer` | a bright red and yellow pogo stick at an angle, thick coiled spring, footpegs, handlebars | *"and the pogo stick"* |
| `genre-fighting` | a pair of red leather boxing gloves with white laces | named as a reference, not a favourite |
| `genre-sports` | an orange basketball dropping through a hoop and its white net | named as a reference, not a favourite |

⚠ **NOT all six every time — pick what suits the picture being made.** Owner ruling, same breath:
*"the agents do not necessarily have to use all of them; they can adapt on each situation they
need."* Choose the ones whose material, weight or shape is closest to what is being drawn — the clock
for anything metal and round, the gloves for anything leather, the pogo stick for anything long and
sprung. This REPLACES the earlier fixed list of four (`collection-played`, `collection-skull`,
`genre-sports`, `collection-favorites`), which every reference batch before 2026-09-15 used whole.

- ⚠ **Only tiles the owner likes WITHOUT reservation are on this list, and only the OWNER adds to
  it.** Eight tiles carrying "like this, not that" comments did measurably worse than a short clean
  set — do not pad it.
- ⚠ **Never attach the picture being recreated.**
- ⚠ **It does not stop outlines** — every raw image still came back outlined.
- `icons.py gen` does NOT send references. Making it do so for every icon is an open owner decision.

---

## 3. Making one

```
python -X utf8 icons.py gen <key>      # PAID: one image call. NEVER a speculative retry
python -X utf8 icons.py build <key>    # free: convert the newest generated image into the tile
python -X utf8 icons.py build --every  # free: rebuild EVERY tile from its kept source
```

⚠ **`build --every` (it was `build all` until 2026-09-28 - renamed because `all` is also a collection key, and building that key rebuilt every tile) is an OWNER decision, never an agent's.** It is free — no image calls — but it rewrites every approved picture at once, which is exactly what you want after a CONVERTER change and exactly what you must not do casually. Its per-icon keying flags are READ from `subjects.md` (`build_opts`), so the prose verdicts there are the one source and no flag can be forgotten: add "BUILD WITH `--holes`" to a row and `build --every` obeys it. Run it, then diff the tiles against a copy taken first — `build/tiles-before-<reason>-<date>/` is where those copies go, on the PC, NEVER beside the file on the card (card 1 is 100 % full).

They are separate because `gen` costs money and `build` does not — a conversion can be retuned
without paying again. `icons.py list` shows every key, its subject, and whether it has a tile.

**What `build` does, and why each step is there:**

| Step | Why |
|---|---|
| Sample the background from the WHOLE BORDER | ⚠ NOT the four corners. A model sometimes leaves a thin white margin around the magenta field; corner sampling then keys the margin and leaves a **magenta rectangle** behind the object. That is exactly what happened to `fighting` |
| Key the background — TWO tolerances, never one | ⚠ One number cannot do both jobs and trying cost a round. The FLOOD FILL is TIGHT (near-exact background only): a loose fill TUNNELS THROUGH pale parts of an object and hollows it out — it ate the steel blades of `sword` and the terracotta body of `simulation` on 2026-09-15. Then a BOUNDED FRINGE EROSION, looser but never more than a few pixels deep, peels the light halo the tight fill leaves behind. Bounded depth is the whole trick: it cannot tunnel. ⚠ The halo got much more visible once outlines were banned — the dark outline used to absorb the anti-aliased transition |
| (superseded row) | ⚠ The prompt asks for black and **the model often ignores that and uses white** — six of the first eight came back on white. The keyer SAMPLES the corners rather than assuming, and flood-fills inward from the border |
| ⚠ Enclosed background needs `--holes`, and it is OPT-IN | A region the border fill cannot reach — the gaps in a basketball net, in a catapult's frame, between ducks and their rail — stays as a solid patch. `build --holes` clears it. **It cannot be the default**: on a white background a white PART of an object is indistinguishable from background, and `--holes` on the chequered racing flag eats every white square. That happened. `--max-thick N` narrows it to regions THINNER than N, which is how the racing flag keeps its white squares while losing the sliver trapped against its pole. Run `icons.py holes` to list candidates, build each both ways, LOOK, and record the verdict in `subjects.md` |
| Spill pass on the pixel grid (`clear_key_spill`) — ALWAYS on | JPEG bleeds the magenta key into a DARK outline, leaving a tinted band at the edge that no earlier step catches: it is far from bright magenta in RGB (what the fill and the fringe measure) and far from pure magenta (what the chroma pass takes). The owner saw them as **"sparkles"** on the heart, trophy, horseshoe, sunglasses and the racing flag's pole. The pass compares each tinted edge pixel with the pixels one and two steps INSIDE it — the object's real colour — so a purple `gem` or `cassette` keeps its edge while a brown rim loses its purple specks. ⚠ A pixel with nothing inside it (a pole, a spark, a thin handle) is KEPT; eroding those was the failure of every wider rule tried |
| Crop to the subject | The model leaves uneven margins |
| Resize DOWN with a box filter, then UP with nearest | This is what rebuilds a clean pixel grid. Resizing straight to 232 × 154 blurs every edge and it stops being pixel art |
| Strip a dark OUTLINE (`strip_outline`) | ⚠ **It REPAINTS, it never deletes** (2026-09-16). Setting a dark edge pixel transparent removes the OBJECT's outermost pixel, not a keyline outside it, so the silhouette moves inwards — and because the test is per pixel, a long diagonal is bitten unevenly and comes back ragged. The owner saw it on the screwdriver: *"when the background was removed, it was left with very rough edges."* Each doomed pixel now takes the colour of its lightest opaque neighbour (`areas/gaming/vintage/r36h/memory/20260916-i-strip-outline-deleted-the-silhouette.md`). ⚠ **Judge any converter change on a THIN DIAGONAL subject** — a blobby object hides every one of these faults. ⚠ **DEPTH 2 IS SETTLED — owner ruling 2026-09-16, do not re-open it.** After the strip was changed to repaint rather than delete, depth 2 and depth 6 were built side by side on the three subjects depth 6 had pitted (`2d-shooters`, `maze-single-screen`, `strategy`) plus the thick-keyline case (`crown`). The owner looked and ruled: *"depth changes nothing. I saw the image, it's ruled, no change."* The repaint removed the speckling risk AND the reason to go deeper at the same time — repainting an edge pixel from its neighbour already dissolves the keyline, so extra passes find almost nothing left to do. ⚠ **Depth 2, and it was briefly 6.** Depth 6 clears a thick keyline (the crown's edge gap went 0.70 → 0.08) but it SPECKLES textured artwork — the asteroid, the maze and the catapult came back pitted. **A shallow strip that leaves some keylines beats a deep one that damages the art.** GUARDED: it skips objects whose interior is dark (a black module, a vinyl record) because their edges are dark for an honest reason. ~16 tiles still measure a dark edge; some is legitimate shading, some residual keyline. Going deeper is an OWNER trade, not an agent one |
| Chroma pass | Clears NEAR-PURE magenta pixels ANYWHERE, no connectivity needed. ⚠ It used to take any pink or lavender (r>150, b>150, g<110) and punched 54,674 pixels out of the purple `gem`'s facets; the bar is now measured from #FF00FF (`CHROMA_TOLERANCE`) — magenta is the key colour and the prompt forbids it in the object. Catches what a border fill cannot: a magenta field left behind when the model framed it in white (`fighting`), and magenta showing through a frame's gaps (`strategy`) |
| Cut to 24 colours | Without it the result is a small photo, not pixel art — a generated JPEG arrives with thousands of near-duplicate colours |
| Centre in 232 × 154 with a 4 px margin | 232 × 154 is exactly what the card draws, so the tile lands 1:1 with no resampling |

---

## 4. Judging it

⚠ **A PC render is not proof.** Every artwork fault this program has had passed a PC check and was
found by the owner on the handheld.

⚠⚠ **THE CARD DOES NOT DRAW A TILE AS YOU MADE IT — know this before reading any verdict.**
Measured in `../ui_rows.py` (2026-09-16):

| Card | What happens to the artwork |
|---|---|
| Under the cursor (`active`) | Drawn at FULL strength. No fade, no wash |
| Every other card | Artwork alpha 128 (`alpha = 255 if active else 128`) AND the whole card filled with the page colour at `UNSELECTED_WASH` of 255 (`if not active: self.fill(...)`). ⚠ That constant was **140 (55 %) until 2026-09-16 and is now 60 (23.5 %)** — the owner softened it after reporting that his cards looked flat |

Both are deliberate — they are how the cursor reads, and the owner ruled 2026-09-16 to keep them.
The consequence for ART DIRECTION: a verdict on ONE picture he was pointing at was formed at full
strength and is sound, while a COMPARISON verdict — *"it feels too basic compared to all of the
others"*, *"it reads quieter than its neighbours"* — was formed against neighbours that were faded
AND washed. Two rulings in `subjects.md` were of that second kind.

✅ **Both were RE-CHECKED at the new wash value on 2026-09-16 and neither needs reversing.**
`network`'s note (*"reads quieter than its neighbours"*) is MOOT — that picture is a dial-up modem
now, a different object entirely. `lightning`'s (*"too basic compared to all of the others"*) STANDS:
rendered beside the skull, the clock and the fire at BOTH wash values, the softer wash lifts every
neighbour equally, so the comparison that produced the verdict is unchanged in kind — and it had
already been answered by redrawing the bolt as a neon sign, which the owner kept.

⚠ The rule still holds for FUTURE rulings: when a subject row records a COMPARISON rather than a
judgement of one picture, say so on the row, so it can be re-checked if the wash moves again.
⚠ The contact sheets in `archives/gaming-records/rowstack-build/icon-reference-test-20260915/` show tiles at FULL strength on a
plain ground, so they are not what the device shows either.

Row Stack has 21 skins — some cards near-black, some near-white, some saturated. Check before
believing a change:

```
python -X utf8 ../app.py --shot out.png --keys "DOWN" --theme enamel
```

⚠ **The light skin to check against is `enamel`** (the lightest surviving skin, page #DCDAD4). It was `platinum` until 2026-09-15, when `platinum`, `brushed`, `blossom`, `candy` and `silver` were deleted on the owner's instruction — that took FOUR of the five lightest skins at once, `brushed` among them, which `../DESIGN.md` still calls "the one LIGHT skin". If `enamel` ever goes too, MEASURE the survivors before naming a replacement — the live set is 11 and holds no lighter neutral (`lcd`, lighter still but a yellow-green LCD field, was deleted in the second round, 2026-09-16, and sits in `../skins/_rejected/`).

---

## 5. Hazards

⚠ **`icons.py` is the ONLY thing that may write `../assets/tiles/`.** Never hand-place a PNG there.

⚠ **A new key is a code change first.** `icons.py` refuses a key that `../rows.py` does not claim,
on purpose. Add it to `GENRES`, `COLLECTION_ICONS`, or a section in `settings.py` before generating
it — and know that a saved collection pointing at a retired key falls back to the default mark.

⚠ **`FLAT_TILE_PREFIXES` in `../rows.py` must stay EMPTY.** Put `genre-`, `collection-` or
`section-` back into it and every picture under that prefix is multiplied by one flat skin colour
at draw time — full-colour art becomes a silhouette.

---

## 6. The System row — realistic renders (owner ruling 2026-09-28)

**Why.** The owner was bothered by the System icons and asked for realistic art "like the consoles
pictures are", designed to FIT the app, not just prettier. Measured on the PC in all 11 skins
(`archives/gaming-records/rowstack-build/realistic-icons-20260928/`): the console pictures fit every card colour because of four
things, and the pixel System icons broke all four:

1. **A neutral body** (light grey, off-white, charcoal) with ONE small accent. Warm beige and red
   objects melted into the gold and brown cards.
2. **A straight-on camera** (front or top-down), not a three-quarter view.
3. **A clean product-render finish**: soft studio light, gentle gloss, smooth edges, no outline.
4. **A big simple silhouette**: few large parts, small details only as surface markings.

Each row is its own screen, so a realistic System row never shares a screen with the pixel genre
and collection cards.

**How `icons.py` does it** — automatic for every `section-` key (`realistic()`):

| Step | Pixel rows | System row |
|---|---|---|
| Style half | `STYLE` | `REAL_STYLE` (the four points above + magenta background + no text) |
| References | none | `REAL_REFS`: the Game Boy, SNES and Mega Drive console tiles, flattened on magenta into `gen/_refs/` and sent with every `gen` |
| Converter | `key_background` + `to_tile` (pixel grid, 24 colours) | `real_tile`: magenta keyed out EVERYWHERE with a soft band, magenta pulled out of the edge, cropped, fitted with LANCZOS |
| `rekey` | yes | REFUSED (its prompt is pixel art) |

⚠ **The key is global, not a border flood fill.** A flood fill left magenta showing through
enclosed holes — the TV's handle, the loops of the modem's coiled cord. Keying everywhere is safe
ONLY because `REAL_STYLE` bans magenta, pink and purple from the object: a System subject must
never name those colours.

⚠ **What the rounds taught** (five rounds, 13 paid calls, every sentence in `subjects.md`):
- A symmetric composition turns a paint fan into a colour picker — say "fanned UNEVENLY, NOT a
  symmetric half circle".
- Blank labels make cartridges read as grey boxes, and flat symbols (a mountain) read as app icons
  or a "photos" icon — painted game box art makes them cartridges of GAMES.
- Anything seen edge-on (floppies standing in a box) becomes thin stripes at card size — show the
  object's recognisable FACE.
- An object shaped like a known console picture (a vertical handheld) duplicates the Consoles row —
  make it different on purpose (the Device handheld is WIDER THAN TALL).

⚠ **Judge it the same way as pixel art**: in the app on several skins including `enamel`, and on
the handheld. The run's `run.py` renders real app frames with trial tiles swapped into a
throwaway copy of the tile folder, so a candidate can be judged in the app without touching the
live tiles.

### 6b. The Genre row — REDRAWN, never re-described (owner 2026-09-28)

The genre objects were approved one by one over many pixel rounds, so the realistic genre row keeps
them. Five things were learned in six rounds (`archives/gaming-records/rowstack-build/realistic-icons-20260928/_index.md` § Genres):

1. **Re-describing an approved picture in words loses it.** Two worded racing flags came back flat,
   then busy (*"both are awful ... take the other one and make it realistic, not trying to rethink
   it"*). `icons.py gen <genre>` therefore sends the pixel picture (`gen/_pixel/genre-<key>.png`,
   the old tile 4x NEAREST on magenta) FIRST, with `REDRAW`: keep everything, change only the finish.
2. **Straight-on is a System-row rule, not a genre rule.** The flag drawn straight on "lacks depth".
3. **Name the MATERIALS, not just the colours.** Yellow painted tin ducks came back polished brass.
4. **Do not copy the pixel art's violet shadows.** The pixel `STYLE` asks for cool hue-shifted
   shadows (measured: 10-14 % violet pixels on the gloves, buzzer and flower pot); `REDRAW` asks for
   darker tones of the object's own colour.
5. **At most ONE change per redraw**, in `REDRAW_CHANGE`: scrambled cube stickers, painted-tin ducks,
   a rim light so black records read on dark cards.

⚠ The purple cast: the model lights a DARK object as if the magenta backdrop reflected on it, deep
inside the object — `real_tile` pulls magenta out of every pixel (safe: the prompts ban
magenta/pink/purple). It also cleared 180-1,044 tinted pixels from each System tile.
⚠ The pictures under `icons/gen/`, `gen/_pixel/` included, are heavy files of git (`.gitattributes`): on a machine without the heavy-file storage each is a small pointer file, and there copy the
redraw sources back from the committed run folder, `archives/gaming-records/rowstack-build/realistic-icons-20260928/g<N>/pixel-<key>.png`
(the round per genre is in that folder's `_index.md`), before `gen` on a genre.
⚠ The exact prompt a live genre was made with is `gen/<key>/prompt.md` (earlier rounds sent
shorter `REDRAW` wording); `icons.py prompt <key>` prints the CURRENT one.

### 6c. The Collections row's objects + the Encyclopedia card — DESCRIBED (owner 2026-09-28)

Run: `archives/gaming-records/rowstack-build/realistic-collections-20260928/_index.md`; record: `areas/gaming/vintage/r36h/memory/20260928-c-collection-icons-described-not-redrawn.md`.
Nine were redrawn (§ 6b); then the owner ruled on the flame and heart: *"don't give the previous image as
reference, give only the prompt and other new icon images"* — and the worded versions won. So for the
25 objects + `encyclopedia`, `icons.py` sends `<subject>. COLL_STYLE` with `COLL_REFS` (the live
favorites, played, trophy, crown and sword tiles) — no pixel source, no console tiles. The 60 characters
followed the same day (`<subject>. ALONE. COLL_STYLE` with `CHAR_REFS`; Kirby on green, Wario on cyan;
run `archives/gaming-records/rowstack-build/realistic-characters-20260928/`, record `areas/gaming/vintage/r36h/memory/20260928-c-character-icons-are-realistic-renders.md`:
`ALONE` is required, the All-games reference is sometimes copied, check every background). What the rounds taught:

1. **No purple, pink or magenta in the object** — the key removes them. Recolour the subject
   (cassette → smoky-black, gem → emerald, unicorn mane → sky-blue); asking harder does not help.
2. **Every part SOLID.** A see-through part (the cassette's spool hubs) becomes a hole the card shows
   through. Check: transparent pixels NOT connected to the tile border should be ~0 or a real opening.
3. **A dark object gets a HAIRLINE edge highlight** — "a clear bright rim of light" came back thick.
4. **Say the shape's CLASSIC form and what it must NOT become** — the lightning came back as a Z letter,
   the moon twice as a cheese wedge, the realistic unicorn's stubby horn as a spike (kept by the owner).
5. **A failed delivery is not a bad result.** ~1 call in 7 returns text and no image; set the text aside
   and run that key again. `cast api` writes `image-1.jpg` every time — move the previous one aside first.

