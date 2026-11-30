# icons/ — the pictures on Row Stack's cards

The genre, collection and settings-section artwork: how it is made, what each picture depicts, and
the one tool that makes it. The console pictures are NOT ours — see the tripwire below.

## The method — generated pixel art

⚠ **The System row (`section-`) and the Genre row (`genre-`) are GENERATED REALISTIC RENDERS since
2026-09-28** (owner), in the look of the console pictures. Same verbs; `icons.py` switches prompt,
references and converter by itself. A GENRE is REDRAWN from its pixel picture in `gen/_pixel/` —
never re-described (§ 6b). Method: `art-direction.md` § 6.
⚠ **So are the Collections row's 25 OBJECTS and the Encyclopedia card (`ui-encyclopedia`) since
2026-09-28 — DESCRIBED** (subject sentence + `COLL_STYLE`, accepted collection tiles as the only
references; § 6c). ⚠ **And the 60 CHARACTERS since 2026-09-28** — described the same way with
`CHAR_REFS`, an `ALONE` clause, Kirby on green and Wario on cyan (`subjects.md` § Characters). ⚠ `build all` builds the ALL-GAMES card —
rebuilding every tile is `build --every`.

Owner ruling 2026-09-15: *"this generation will become the method."* An icon is described to an
image model, converted into a tile, and judged on the device. **Nobody hand-places pixels.** Every
hand-drawing idiom this project tried was rejected; the record is
`areas/gaming/vintage/r36h/memory/20260915-c-rowstack-icons-generated-not-drawn.md`.

```
python -X utf8 icons.py list           # every key, its subject, whether it has a tile
python -X utf8 icons.py prompt <key>   # the exact prompt, costs nothing
python -X utf8 icons.py gen <key>      # PAID: ONE image call
python -X utf8 icons.py build <key>    # free: convert the newest generated image into the tile
python -X utf8 icons.py build --every  # free: rebuild EVERY tile. ⚠ OWNER DECISION - it
                                       #   rewrites 54 approved pictures in one go
python -X utf8 icons.py spin <key>     # free: a spin sheet (the RETIRED cassette's)
python -X utf8 icons.py scene          # free: the loading RACE - landscape, runner sheet, layout
```

## Open — at exactly this moment

| Open | When |
|---|---|
| `art-direction.md` | **BEFORE making or changing any picture.** The method: the two-half prompt, how to write a subject sentence, what the conversion does and why each step is there, how to judge it |
| `subjects.md` | **BEFORE changing WHAT a picture depicts, and BEFORE paying for a new one.** Its **Candidates** section lists pictures already drawn and liked that are waiting for a slot — an image call spent redrawing one of those is money wasted. Its `Subject` column IS the prompt text `icons.py` sends. Also lists what was rejected, so nobody re-proposes a dead idea |
| `docs/art-direction-rulings.md` | When you need the owner's own words on a ruling, or the measurements behind the style |

## Tripwires

⚠ **`icons.py` is the ONLY thing that may write the `genre-`, `collection-`, `section-` and `ui-` tiles in `../assets/tiles/`; `../assets/make_tiles_from_theme.py` owns the `console-` ones.** Never hand-place a PNG there — every tile must be rebuildable from a tracked source. `icons.py` also writes outside that folder: `../assets/<prefix><key>-spin.png` (`spin`), and the loading race's `../assets/loading-land.png`, `loading-runners.png` and `loading-scene.json` (`scene`, via `loading_scene.py`).

⚠ **The loading screen is THE RACE since 2026-09-28** (owner: the cassette "carries vintage/retro but nothing about gaming"): four characters running comically over a scrolling course, composed LIVE from the clock by `../ui_theme.py` `loading_blits`, from the three files `icons.py scene` writes. Sources: `gen/loading-runner-<char>/` (one sheet of exaggerated poses PER character — a group sheet came back as one copied pose) and `gen/loading-landscape/`. The method, every failure and its fix: the generate-image capability's `references/animated-loops.md`; the run: `archives/gaming-records/rowstack-build/loading-scene-20260928/_index.md`. ⚠ The layout lives in `loading-scene.json` ONLY — never restate a number from it in code.

⚠ **RETIRED from the loading screen 2026-09-28, kept on disk: the cassette (`ui-tape`).** It was the only animated TILE, and it MUST stay FACE ON if ever reused. Its two reels are rotated frame by frame into `../assets/ui-tape-spin.png` so they spin while the console loads (owner ask 2026-09-16). A reel drawn at an angle is an ellipse, and rotating an ellipse in place wobbles instead of spinning — `icons.py spin` finds the hubs itself and REFUSES a tile whose two hubs differ much in size, on purpose. ⚠ Re-run `icons.py spin tape` after ANY rebuild of that tile (`build tape` or `build --every`), or the still picture and the animation drift apart.

⚠ **The console pictures are not icon work — they are built, not drawn.**
`../assets/tiles/console-*.png` comes from the EpicNoir EmulationStation theme on the handheld, or,
where the owner supplied a photograph, from `../assets/console-art-owner/<system>.<ext>` — which
WINS over the theme for that system (`console-fds` and `console-pokemonmini` since 2026-09-16, the
theme having no usable art for either). `../assets/make_tiles_from_theme.py` builds both. Never edit
or redraw a console tile: change its source and re-run that script.

⚠ **`FLAT_TILE_PREFIXES` in `../rows.py` must stay EMPTY.** Put `genre-`, `collection-` or
`section-` back into it and every picture under that prefix is multiplied by one flat skin colour at
draw time — full-colour art becomes a silhouette.

⚠ **`gen` costs money. ONE call per icon, never a speculative retry.** If the result is poor, fix
the SUBJECT SENTENCE in `subjects.md` and regenerate deliberately — do not re-roll hoping for luck.

⚠ **Never judge a picture on one skin, and never on the PC alone.** Row Stack has 21 skins; a fault
invisible on the dark default is obvious on `enamel` — the lightest surviving skin since `platinum`, `brushed`, `blossom`, `candy` and `silver` were deleted on 2026-09-16. Every artwork fault this program has had
passed a PC check and was found by the owner on the handheld.

⚠ **A new key is a code change first.** `icons.py` refuses a key `../rows.py` does not claim, on
purpose. Add it to `GENRES`, `COLLECTION_ICONS` or a `settings.py` section before generating it.
