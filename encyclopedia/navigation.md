---
type: design
tags:
  - r36h
  - gaming
---

# The Encyclopedia's navigation — an app inside an app

**Owner ruling N6: the Encyclopedia's navigation has NOTHING to do with Row Stack's and must not
inherit it.** Row Stack is a *launcher*: horizontal rows of console cards, a carousel, built to get
you into a game in three presses. That model is wrong here, and copying it would be the easy mistake.

**Owner ruling N5 states the actual problem:** *"I want a lot of information, I don't want to restrain
that — the key is how this information is going to be FOUND."* Depth is not the problem. Findability
is. Everything below is designed against that one sentence.

## 1. What a reader is actually trying to do

Five tasks, and they need different machinery. Designing for only the first is how encyclopedias
become unreadable.

| # | The task | In the owner's words | What it needs |
|---|---|---|---|
| T1 | **Arrive from the machine I am playing** | "I just played Alex Kidd, how was the Master System created?" | ONE press from the console card. No menu, no search, no decision |
| T2 | **Follow a name I just read** | "…it says Tom Kalinske — who is that?" | Inline links inside the prose, followable without leaving the sentence |
| T3 | **Look something specific up** | "what was the Neo Geo's price?" | An index that works with almost no typing |
| T4 | **Browse with no goal** | "I'm bored, show me something" | Serendipity, and a timeline to wander |
| T5 | **Get back to where I was** | mid-flight, put it down, pick it up | Position memory and a visible trail |

T2 is what makes this an encyclopedia rather than 50 separate articles. T5 is what makes it usable on
a twelve-hour flight. Both are usually the first things cut, and neither is cut here.

## 2. The model: a reader with a stack, not a menu tree

The Encyclopedia is **one continuous document you move through**, not a hierarchy you descend and
climb. There is no "main menu" you return to. Every screen is a page of the book, every page can be
reached from any other, and the only structural state is a **back-stack**: everything you follow
pushes, B always pops.

Two orthogonal axes of movement, which is what lets deep content stay navigable:

- **Vertical (D-pad up/down) = reading.** Scroll the current chapter.
- **Horizontal (L/R shoulders) = the page's parts.** Move across the seven chapters, then the facts
  panel, then the gallery, then videos, then Go deeper. Depth is always FORWARD along one line, never
  a menu you open.

Consequence: the owner never has to know where he is in a tree, because there is no tree — there is a
line he walks and a stack he can always unwind.

## 3. The buttons

Every button means ONE thing, everywhere in the app, on every screen. This is the whole discipline.

| Button | Always means |
|---|---|
| **D-pad up/down** | Scroll the text |
| **D-pad left/right** | Hop between the LINKS visible on this screen (see § 4) |
| **L / R shoulders** | Previous / next part of this page (chapter 1…7 → Facts → Gallery → Videos → Go deeper) |
| **A** | Open the highlighted link — push onto the stack |
| **B** | Back — pop the stack. NEVER anything else. Held: back to the machine's page |
| **Y** | **Find** — the index (§ 5) |
| **X** | **Trail** — where I have been, and my bookmarks (§ 6) |
| **Select** | Bookmark this exact spot |
| **Start** | Contents of the page I am on — jump to any part |

⚠ **B is sacred.** The one rule that must never be bent: B is back, it is never "close", never
"cancel into something else", never a no-op. A reader who trusts B will go deep; a reader who does
not will stay on the surface. Row Stack itself learned this the hard way — a `Go back` that discarded
every sort choice is in its own defect history.

## 4. Inline links — the hard part, solved with the d-pad's spare axis

An encyclopedia is worthless if a name in the prose is not followable, and a d-pad has no pointer.
The solution uses the axis reading does not need:

- Names that have their own page are **underlined in the text** where they appear — people, companies,
  machines, games, and appendix articles.
- **Up/down scrolls; left/right steps between the links currently on screen**, highlighting one at a
  time. A is follow. There is no cursor to aim, and no mode to enter.
- When the highlighted link is a game **that is installed on the card**, the footer says so, and A
  offers to read about it or play it.
- Every chapter ends with **"Mentioned here"** — the same links as a short list — so nothing is missed
  by a reader who scrolled past the highlight.

⚠ Links are capped at a sane density: a paragraph where every third word is underlined is unreadable.
First mention of a thing per chapter is a link; later mentions are plain text.

## 5. Find (Y) — the answer to "how will this be found"

**Reshaped by the menu-reshape review (§ 14).** Four ways in, chosen with up/down, entered with A —
and every one of them, the Find menu included, uses the **game list layout**: the titles on the LEFT,
one text-only detail box on the RIGHT for the row the cursor is on (its description, with the page's
type and year drawn as tag badges above it — § 14, M2/M4).

| Way in | What it is | Why it earns its place |
|---|---|---|
| **Consoles** | The ten machines with **Compare machines as the list's first row**; A on a machine drills into everything attached to it | T1's destination, reachable when you did not come from a console card, and the comparison's home (M3) |
| **Timeline** | Every page with a year, in year order; left/right jumps a decade | The owner asked for this unprompted. It is also the best browse surface in the app, and it is free: it reads the facts panels |
| **Surprise me** | A random page, weighted towards what has not been read (§ 7) | The "I'm bored" path, promoted from a Find-screen footnote to a top-level row (M1) |
| **All pages** | Every page in the encyclopedia, alphabetical; left/right jumps A→B→C | The exhaustive fallback. Left/right jumps letters so a 400-entry list is never scrolled |

**Person and Search are REMOVED as menu entries (M1).** The on-screen keyboard is gone with them —
an on-screen keyboard driven by a d-pad was the worst input device ever built and the owner cut the
whole route. Nothing else changed about findability: people are still reachable by year, by the
machine they are attached to, alphabetically, and through inline links.

**This is what makes the unlimited appendix work.** An appendix article is never orphaned: it is
reachable by year, by the machine it belongs to, and alphabetically — and every page is reachable
through inline links from the prose. Depth does not have to be rationed.

## 6. Trail (X) — where I have been

Two lists on one screen:

- **Recently read**, newest first, each entry returning to the *exact* position it was left at.
- **Bookmarks**, added with Select, with the sentence they point at shown as the label.

**Every page remembers its own reading position, permanently.** Reopening the Mega Drive's hardware
chapter three days later returns to the paragraph it was left on, not to the top. On a twelve-hour
flight with interruptions, this is the difference between a book and a pile of pages.

## 7. Serendipity — the "I'm bored" path

- **Surprise me**, on the Find screen and on the Encyclopedia's own landing row: opens a random
  article, weighted towards what has not been read.
- **"Read next"** at the end of every chapter: three suggestions drawn from what that chapter linked
  to, so finishing a chapter offers somewhere to go rather than a dead end.

## 8. The screen at 640×480

A 3.5-inch screen read at arm's length in a dim cabin. The layout is severe on purpose.

```
┌────────────────────────────────────────────┐
│ MEGA DRIVE            3/7 · The hardware   │  header, fixed, 40px
├────────────────────────────────────────────┤
│                                            │
│  The Motorola 68000 at its heart was       │
│  not a games processor at all. It was      │  body, ~22px type,
│  the chip inside the Apple Macintosh       │  1.5 line height,
│  and the Sun workstation, and Sega         │  ~50-56 chars/line,
│  bought it because it was cheap by         │  ~13 lines visible
│  1988 and because Yu Suzuki's arcade       │
│  boards already ran on one.                │  ▓ scroll position
│                                            │  ░ on the right edge
│  ...                                       │
│                                            │
├────────────────────────────────────────────┤
│ ◀L  ▶R chapter   A open   B back   Y find  │  footer, contextual, 32px
└────────────────────────────────────────────┘
```

Rules the build must hold to:

- **Body text is never smaller than 20px.** Long-form reading on a small screen fails on type size
  before it fails on anything else. Fewer words per screen is the correct trade.
- **Line length 50-60 characters.** Margins exist to enforce it, not to decorate.
- **The header always answers "where am I"** — machine name, and part N of M with its name.
- **The footer always answers "what can I press"**, and changes per screen. No memorised shortcuts.
- **Contrast at least 4.5:1 for body text**, verified, in every skin. The Encyclopedia reads Row
  Stack's existing skin files for its colours so the two programs look like one family — but it shares
  no navigation code and writes nothing back.
- **A picture never pushes text around.** Pictures sit at fixed positions in the flow with their space
  reserved, so a slow load never moves the sentence being read.
- **Motion is minimal and directional**: a page pushed onto the stack slides in from the right, a pop
  slides back out to the right. 150-200ms. Nothing else animates. Movement is there to say which way
  the stack went, never to decorate.

## 9. What this deliberately does NOT do

- **No carousel.** That is Row Stack's model and it is for launching, not reading.
- **No main menu.** There is nothing to return "up" to; there is only back.
- **No tree view of the appendix.** Four index routes beat one hierarchy nobody can hold in their head.
- **No touch-style affordances** — no drag, no swipe, no long-press menus. Buttons only, one meaning
  each.
- **No reading-progress gamification.** He asked to read on a flight, not to be scored.

## 10. Where it lives and how it is launched

Following this hub's own convention that a deployed program gets its own folder at the hub root
(`rowstack/`, `jsm/`), the Encyclopedia is **`areas/gaming/vintage/r36h/encyclopedia/`** — its own
program, its own folder, its own run records.

⚠ **Owner ruling N1: nothing in Row Stack is edited tonight.** The Encyclopedia is a separate
PySDL2 program. It READS Row Stack's skin JSON for colour tokens and it READS the card's game index to
know which games are installed; it writes to neither, and it imports no Row Stack module. The
landing-screen row that launches it (ruling E10) is prepared as a documented one-line change for the
owner to approve — it is NOT applied.

## 11. Owner review 1 — rulings (2026-09-16, from the first screenshot set)

| # | Ruling |
|---|---|
| R1 | **Gallery = a list, picture on the LEFT, text on the RIGHT, in line.** The thumbnail may be small because most items are portrait magazine pages and ads; caption, year, territory and credit sit beside it. **A on a row opens the picture LARGE** (full screen, fit to 640x480). The old layout — a short full-width box that shrank a portrait ad to ~70px — is retired. |
| R2 | **Videos get thumbnails** (the `still` poster frame). Same idea as the gallery, but the owner noted video thumbnails are LANDSCAPE, not portrait, so the layout is allowed to differ: a wider thumbnail box on the left, text on the right. A film with no `still` shows a neutral film-frame placeholder of the same size, never an empty gap. |
| R3 | **A comparison table of the machines.** Rows = facts, columns = machines. **The first row (machine names with their console pictures) and the first column (fact names) are FROZEN**; the d-pad moves through the cells and the frozen headers stay put. It should be beautiful — the console pictures already exist (`rowstack/assets/tiles/console-<id>.png`, read-only). |

⚠ **The trap in R3, found before building:** the ten machine pages carry **241 distinct fact labels**
across ~370 facts — "Colours" vs "Colours on screen", "Main memory" vs "Working memory", "Launch,
Japan" vs "Launch price, Japan". A table built straight from labels would be almost empty. So the
table reads a fixed set of CANONICAL rows through an alias map (`data/compare.json`), and every cell
value comes from a fact that already exists on the page — **the table never introduces a fact**. An
unmapped cell shows "—", meaning "not on the page", never a guess. A disputed fact shows its first
version plus a disputed marker, and A on the cell shows every version with who said it.

Control rules for the table: d-pad moves one cell; L/R jump a screen of columns; A opens the cell's
detail (value, note, sources, disputed versions); B back. Reached from Find ("Compare machines") and
from any machine's Facts part.

## 12. Owner review 2 — rulings (2026-09-16)

| # | Ruling |
|---|---|
| R4 | **The comparison table gets a legend for the disputed corner mark.** Built into the table's otherwise empty top-left corner cell, so it costs no table space. |
| R5 | **Footer hints for plain d-pad movement are removed** — move, scroll, row, cell, choose, key, film, picture. Owner: the d-pad movements are obvious. **A d-pad hint stays only where left/right does something the reader could not guess.** Applied as: reader `←→ links` (hopping between links); timeline `↔ decade`; A-Z `↔ letter`; search keyboard `↓ results`. Button hints (A, B, L/R, Y, X, SEL, START) are unchanged. |
| R6 | **Compare's `↔ more machines` hint removed too** (owner, review 3). **The legend was enlarged**: the owner looked at the review-3 screenshot and did not see it — it was dim caption-size text in the corner. It is now body-coloured, body-sized, `■ = disputed` with a larger mark. Lesson: a legend a reviewer misses on a PC screenshot will be missed on a 3.5-inch screen. |
| R7 | **The disputed-mark legend lives in the FOOTER**, after the button hints, as a blue `■ disputed` — not in the table corner (owner, review 4: the footer is already the legend). `theme.draw_footer` now takes an optional third element per hint, the colour of its key, so a colour legend sits in the same row as the buttons. The corner cell is just "FACT" again. |

## 13. While a film plays — the player screen's buttons (owner ask, 2026-09-17)

The owner played a film on the handheld and no key answered: he could not pause, could not leave,
had to watch it to the end. The film is therefore a screen like any other, and it must answer
buttons. The Encyclopedia keeps its input layer alive while the player owns the display and
translates every press itself; the reader never meets a screen with no way out.

| Button | While the film plays |
|---|---|
| **B** | Stop the film and come back (B is still back) |
| **A** | Pause / resume |
| **◀ / ▶** | Seek 10 seconds back / forward |
| **L / R** | Seek 60 seconds back / forward |

How it works, and its honest edges:

- **mpv is the preferred player** because it accepts commands while it plays (a control pipe
  mpv itself opens). Pause, seeks and any feedback travel that way; **a seek also shows mpv's
  own position bar — elapsed against total — on screen**, which is the exposed total-vs-elapsed.
- **B needs nothing from the player**: it terminates it. On any player, even one with no
  command channel, B ends the film.
- **ffplay answers B alone** — it has no command channel, so pause and seek do nothing there.
- **A mpv that starts but fails restarts the film once in ffplay** — a controllable player is
  never traded for a working one; the film always plays.
- The rest of the navigation sleeps while the film plays: no pushes, no Find, no Trail. The
  film is one screen deep, B leaves it, exactly like every other screen.

## 14. The menu reshape — owner rulings (2026-09-17)

Dictated by the owner as four instructions to the building session; the code cites them as
"owner review 3" (`find.py` docstring, `screens/review-3/`). Recorded here after the fact because
that session crashed before writing them down. Everything below is BUILT and PC-verified
(`find.py --selftest`, `app.py --selftest`, the `_probe_review3.py` render probe).

| # | Ruling |
|---|---|
| M1 | **The Find menu is four rows, in this order: Consoles (was "By machine"), Timeline, Surprise Me, All pages (was "A-Z").** The **Person** and **Search** entries are REMOVED from the console — no person index, no on-screen keyboard. |
| M2 | **Every menu uses the game list layout** — Row Stack's list shape: titles on the left, ONE detail box on the right. The right box carries **text only, never pictures**: the description that used to sit directly beneath each title in the list now lives in that box, for the row the cursor is on. |
| M3 | **Compare machines moved DOWN into Consoles** — it is the FIRST row of the Consoles list (it was reached straight from the old first menu). Every level that descends from Consoles — the machine list, a machine's attached-pages list, down to opening pages — uses the same game list format (M2). |
| M4 | **Metadata tags in the right-hand box**: the page's type word (machine / company / person / era / article) and its year drawn as tag badges ABOVE the description. The tags sit ALONGSIDE the existing type labels — they do not replace them. The page-less Compare row carries no badges. |

Verification note: the reshape session left its own render probe (`encyclopedia/_probe_review3.py`)
failing on the scrollbar — the probe's "nothing right of the detail box" check swallowed the
program-wide scroll rail that every scrolling screen draws in the right gutter. The probe's window
was narrowed to the real gap between the detail box and the rail (fixed 2026-09-17); the layout
itself was correct. Renders: `screens/review-3/01-menu.png` … `07-surprise.png`, regenerated from
the final code.
