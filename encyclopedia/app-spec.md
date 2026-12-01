---
type: spec
tags:
  - r36h
  - gaming
---

# The Encyclopedia program — build contract

The program that renders the pages and implements `navigation.md`. Read `navigation.md` FIRST (it is
the design), then `schema.md` (the data), then this (the build).

⚠ **Owner ruling N1: NOTHING in Row Stack is edited.** This program imports no Row Stack module and
writes to no Row Stack file. It READS two things and only reads them: Row Stack's skin JSON files for
colour tokens, and the card's game index to know which games are installed. If either is absent the
program still runs, with a built-in fallback skin and no game links.

## Where it lives

`workbench/rowstack/encyclopedia/` — its own program folder inside Rowstack's repository, beside
Rowstack's own files (the program moved here from the vault's `r36h/encyclopedia/`, decision 40, 30 Nov 2026).

## Runtime

Python 3 + PySDL2, full screen 640×480, the same runtime Row Stack already proves on this device.
Runs on the PC for development (`app.py --selftest`, `app.py --shot`) exactly as Row Stack does.

## Files, and who owns what

One job per file. A seat owns its file and does not edit another's.

| File | Owns |
|---|---|
| `theme.py` | Colour tokens, fonts, text measurement and pixel-accurate wrapping, the header/footer chrome, the scroll indicator |
| `library.py` | Loading `data/pages/*.json`, resolving `[[links]]`, and building the four indexes (by machine, by year, by person, A-Z) |
| `reader.py` | The reading screen: chapters, scrolling, inline link hopping, "Mentioned here", "Read next" |
| `find.py` | The Find screens: four ways in (Consoles with Compare machines as its first row, Timeline, Surprise me, All pages), all in the game list layout — titles left, text-only detail box right with type+year tag badges (navigation.md § 14) |
| `trail.py` | Recent pages, bookmarks, and per-page reading positions |
| `media.py` | The gallery viewer and the video section |
| `prefs.py` | Reading state on disk: positions, bookmarks, history. Atomic writes |
| `app.py` | The main loop, the page stack, input routing, and screen switching |
| `validate.py` | The `schema.md` validator. PC-only; the deploy build FAILS if it fails |

## The interfaces the seats must hold to

These are fixed so the files can be built in parallel. A seat that needs a change asks; it does not
change one unilaterally.

```python
# theme.py
WIDTH, HEIGHT = 640, 480
HEADER_H, FOOTER_H = 40, 32
class Theme:
    def measure(self, text, size) -> int          # pixel width
    def wrap(self, text, width_px, size) -> list  # lines, pixel-accurate
    def draw_text(self, text, x, y, size, color)
    def draw_header(self, left, right)            # "MEGA DRIVE" | "3/7 · The hardware"
    def draw_footer(self, hints)                  # [("A","open"), ("B","back"), ...]
    def draw_scrollbar(self, top, visible, total)

# library.py
class Library:
    def load(self, data_dir)                      # all pages, once, at start
    def page(self, page_id) -> Page | None
    def links_in(self, body) -> list              # [(start, end, page_id, text)]
    def index_machines(self) -> list
    def index_years(self) -> list                 # [(year, [entries])] for the timeline
    def index_people(self) -> list
    def index_az(self) -> list
    def search(self, text) -> list
    def installed(self, game_title) -> str | None # card path, or None

# prefs.py
class Prefs:
    def position(self, page_id) -> tuple          # (chapter_index, scroll_line)
    def set_position(self, page_id, chapter, line)
    def bookmarks(self) -> list
    def add_bookmark(self, page_id, chapter, line, label)
    def history(self) -> list
    def push_history(self, page_id)

# every screen module
class Screen:
    def draw(self, theme, state)
    def handle(self, button, state) -> str | None  # a screen name, "back", or None
```

## What must be true when a seat calls its file done

- `python -X utf8 <file> --selftest` passes, with real assertions, not a smoke test.
- No file imports another screen module. Screens talk through `app.py` and the shared state only.
- No network, no writes outside `data/` and the prefs file, no subprocess except the video player.
- Text drawing goes through `theme.wrap` — no module counts characters to guess a line break.

## The rules from `navigation.md` the build must not quietly break

1. **B is back, everywhere, always.** No screen may repurpose it.
2. **Body text is never smaller than 20px.**
3. **Up/down scrolls; left/right hops links; L/R move parts.** No screen may swap these.
4. **Every screen draws a footer saying what can be pressed.** No memorised shortcuts.
5. **Reading position is remembered per page, permanently**, and restored on reopen.
6. **A picture never moves text.** Space is reserved before the image loads.
7. **Contrast at least 4.5:1** for body text in every skin, asserted by `theme.py --selftest`.
8. **Motion: a push slides in from the right, a pop slides out right, 150-200ms. Nothing else moves.**

## Video — the honest position

**Playback itself was proven by the owner's own hands (2026-09-16: films play), but no key
answered while one played.** Fixed 2026-09-17 per `navigation.md` § 13: this program keeps its
input layer alive while the player owns the display, and translates the canonical buttons itself
— B stops the film (terminates the player; works on any player), A pauses/resumes, ◀/▶ seek
10 s and L/R 60 s (mpv only, over `--input-ipc-server`; a seek shows mpv's elapsed-vs-total
bar). mpv is preferred over ffplay for its command pipe; a mpv that starts but fails restarts
the film once in ffplay, and ffplay answers B alone. **Button control during playback remains
UNPROVEN on the device** (PC selftests cover the whole chain with a real child process).

If no player is found at all, the video section still exists and shows each film's still frame,
its caption and its length, with one line saying playback is not available on this device. The
section is never a dead screen, and no page depends on film playing.

## The one-line change that is PREPARED, NOT APPLIED

Ruling E10 gives the Encyclopedia its own row on Row Stack's landing screen. Ruling N1 forbids editing
Row Stack tonight. So the build produces `row-stack-wiring.md`: the exact change, the exact file, the
exact line, what it does, and how to undo it — for the owner to apply or refuse. **It is not applied,
and Row Stack's source is not touched.**
