---
type: index
tags:
  - r36h
  - gaming
  - index
---

# icons/ — Row Stack's card artwork: the method, the subjects, the tool

The genre, collection and settings-section pictures, made by generating pixel art (the System
and Genre rows: realistic renders since 2026-09-28) and converting it into tiles. `CLAUDE.md` beside this file is the router and carries the hazards; this index only says
what each file is.

⚠ The console pictures are NOT here and are not ours — they are EpicNoir theme art
(`../assets/make_tiles_from_theme.py`).

| Item | What it is / when to open |
|---|---|
| `CLAUDE.md` | The router and the hazards. Auto-loads for any agent working in this folder |
| `art-direction.md` | HOW an icon is made: the two-half prompt, writing a subject sentence, what the conversion does, how to judge it |
| `subjects.md` | WHAT each of the 54 pictures depicts — and its **Candidates** section: pictures already drawn and liked that have no slot yet (the hourglass). Read that section BEFORE paying for a new one — 20 genres, 24 collections plus the non-pickable cards (`manage` joined 2026-09-16), 8 sections, and 1 `ui-` picture that belongs to no row at all (the loading screen's hourglass). Its `Subject` column IS the prompt text — `icons.py` parses this file |
| `icons.py` | The ONE tool: `list`, `prompt`, `gen` (paid), `build`, `build --every` (rebuilds every tile — owner decision; never `build all`, which builds the All-games card), `spin` (a spin sheet — the retired cassette's), `scene` (the loading race, via `loading_scene.py`), `rekey`, `holes`. The only writer of `../assets/tiles/` |
| `loading_scene.py` | The loading screen's RACE (2026-09-28): cuts each runner's pose sheet, clears panel leftovers, one scale + one palette per runner, bakes squash/stretch, mirror-tiles the landscape, writes `../assets/loading-land.png`, `loading-runners.png`, `loading-scene.json`. Run through `icons.py scene` |
| `gen/` | One folder per key holding what the image model returned, plus the `prompt.md` of that run. Kept as the record of how each tile was made; regenerating overwrites nothing here |
