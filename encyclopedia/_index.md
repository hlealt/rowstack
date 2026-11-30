---
type: index
tags:
  - r36h
  - gaming
---

# encyclopedia/ — the Encyclopedia, an offline history of games and computing

A full-screen Python + PySDL2 program for the R36H handheld: a sourced history of the machines,
the people and the companies, carried on the card and read with no network. Built 2026-09-16.
**It is a separate program from Row Stack and shares no code with it** — it reads Row Stack's skins
and game index, and writes to neither.

**Open `CLAUDE.md` first** — this folder's router and its hazards. The design, the owner's rulings and
the original design live with `../rowstack/build/encyclopedia-20260916/status.md`.
For current deployed status and handoff, open `build/performance-media-20260916/status.md`:
both navigation fixes and complete bookmark removal are owner-verified; startup remains ~5 s.
Films play on the device; the buttons that answer during playback (2026-09-17) are
`../rowstack/build/encyclopedia-20260916/navigation.md` § 13 — see `build/video-controls-20260917/`.
| File / folder | What it is / when to open it |
|---|---|
| `CLAUDE.md` | This folder's router and rules. `AGENTS.md` is its byte-identical Codex mirror — editing one means copying it over the other in the SAME change |
| `app.py` | Entry point: the main loop, the page stack, input routing. `--selftest`, `--shot FILE`, `--keys`, `--page`, `--skin`, `--data` |
| `sdl_path.py` | Console import-path shim. Every SDL module calls it before `import sdl2` so PortMaster's `/roms/tools/PortMaster/exlibs` is visible on the handheld |
| `theme.py` | Colours, fonts, pixel-accurate wrapping, header, footer, scrollbar, the push/pop slide. Reads Row Stack's skins READ-ONLY, with a built-in fallback |
| `library.py` | Loads pages, resolves links, caches machine relationships until reload; lazy background installed-game lookup with explicit loading/ready/failed status |
| `prefs.py` | Reading positions and recent history. Atomic writes; survives a full card |
| `reader.py` | The reading screen — the screen that matters. Chapters, scrolling, inline link hopping |
| `find.py` | The Find screens: four ways in (Consoles with Compare machines as its first row, Timeline, Surprise me, All pages), all in the game list layout — titles left, text-only detail box right with type+year tag badges (navigation.md § 14) |
| `compare.py` | Compare machines: side-by-side facts, reading labels from `data/compare.json` |
| `trail.py`, `media.py` | Recent reading history; the gallery and the videos section. While a film plays its buttons reach the player (`../rowstack/build/encyclopedia-20260916/navigation.md` § 13): B stop, A pause, ◀/▶ and L/R seek |
| `validate.py` | The page-format validator. **The deploy FAILS rather than ship a broken page** |
| `_probe_review3.py` | The parallel session's one-off probe of the review-3 renders (game-list layout geometry, pure PIL); theirs to finish, absorb or delete — indexed only to keep the hub check honest |
| `_probe_review3.py` | One-off render probe for the menu-reshape screens (`../rowstack/build/encyclopedia-20260916/screens/review-3/`). Re-run it whenever those renders are regenerated: it asserts the game-list geometry (list pane left, detail box right, badges on page rows, scroll rail exempted) on every PNG |
| `make_deploy.py` | Builds the deploy package; runs `validate.py` first |
| `run.sh` | The launcher. ⚠ It ships to the card's `tools/` ROOT, never inside the program folder |
| `row-stack-wiring.md` | Launch path from card 0 in Consoles; owner has opened the app repeatedly, but separate placement-aesthetics approval is unrecorded |
| `data/compare.json` | The Compare machines row labels and fields; deployed beside `data/pages/` |
| `data/pages/` | The encyclopedia itself: one JSON per page. Format: `../rowstack/build/encyclopedia-20260916/schema.md` |
| `data/media/` | Period pictures and films, one folder per page |
| `build/` | Program investigation records; responsiveness and media investigation |
