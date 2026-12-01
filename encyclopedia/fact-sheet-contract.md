---
type: spec
tags:
  - r36h
  - gaming
---

# The fact-sheet contract — what a research seat returns

Read `design.md` § 5 first. This file is the exact output contract every Encyclopedia research seat
works to. It exists so the writing step can be held to "every number traces to a line on a sheet".

## The one rule

**A research seat never writes prose for the page.** It returns claims with sources. If a seat hands
back paragraphs that read like an encyclopedia entry, the seat has failed, however good the paragraphs
are — because nobody downstream can then tell which parts came from a source and which came from the
model's memory.

## Output shape

One Markdown file per seat, in the seat's output folder. Two required sections.

### Section 1 — Claims

A table. One row per claim. Nothing else.

| # | Claim | Source (address) | Publication | Date | Confidence |
|---|---|---|---|---|---|

- **Claim** — one fact, stated flatly. "Launched in Japan on 20 October 1985 as the Sega Mark III."
  Never two facts in one row.
- **Source (address)** — the actual web address the claim was read at. Not "Wikipedia" — the page.
- **Publication** — who published it, and what kind of source it is: a manufacturer document, a
  contemporary magazine, a later interview, an enthusiast database, an encyclopedia.
- **Date** — when the source was published, where it can be told. A 1987 magazine and a 2019 retro
  article are different kinds of evidence about 1987.
- **Confidence** — one of:
  - **firm** — a primary source, or two independent sources agreeing.
  - **single** — one source only, nothing contradicting it.
  - **disputed** — sources disagree. Goes in Section 2 as well.
  - **unverified** — widely repeated, no source traceable to anything primary. Most famous gaming
    anecdotes land here, and that is fine — it must simply be LABELLED, because the page will say
    "the story goes" instead of stating it as fact.

### Section 1b — Sources

Every source used, scored per the workspace research standard
(`resources/tools/rbtv/web/research/references/standards.md`): **AT** authority, **TR**
trustability, **TM** topic match, each 1-10, and **TS** their average. Apply the marketing-language
penalty to TR where the source's own writing is promotional.

| Source | Publication | AT | TR | TM | TS |
|---|---|---|---|---|---|

**TS below 6 may never support a claim.** Those go in a **Sources discarded** list below the table,
with their score and one line on why they were reached for at all. Multiple pages from one domain
count as ONE source unless they are distinct authored works.

**A figure a reader would quote — units sold, market share, launch price — wants TWO independent
sources.** Where only one exists, the claim stays `single` and says so; it is never promoted to
`firm` by repetition across sites that copy each other.

### Section 2 — Disputes

Every number or event the sources disagree on, with each version and who says it. **Never resolve a
dispute by picking the most common figure.** Units sold is disputed for almost every machine; the page
is more interesting when it says so.

| Subject | Version A (+ source) | Version B (+ source) | Notes |
|---|---|---|---|

### Section 3 — What could not be found

A short list of things the seat looked for and could not source. This is as valuable as the claims: it
tells the writer where the page must stay quiet, and it stops the next seat repeating a dead search.

## Sourcing standards

- **Prefer, in order:** manufacturer and contemporary primary material → magazines and press of the
  period → later interviews with named participants → specialist databases and preservation projects →
  general encyclopedias. A general encyclopedia is an acceptable source; it is just the weakest one,
  and a claim resting only on it is `single`, never `firm`.
- **A figure carries its date and its territory.** "Ten million units" is meaningless without "by
  1993" and "worldwide" or "in Brazil".
- **Money carries its year and currency**, and the seat gives the original figure, never a converted
  one — conversion happens at writing time, once, consistently.
- **Names in the original language where it matters**, with the English form beside them.
- **No claim from model memory.** If it was not read at an address in this run, it is not on the sheet.

## Seat split for a machine page

Five seats per machine, matching the chapter structure in `design.md` § 4:

| Seat | Covers | Feeds |
|---|---|---|
| **origin** | The company before the machine, who pushed for it internally, what it was answering, what it nearly was instead, the people involved by name | Chapters 2 and 7; the Person and Company pages |
| **hardware** | Processor, graphics, sound, memory, media, resolution and colour, peripherals, revisions and regional variants, the one genuinely unusual engineering decision | Chapter 3 and the whole facts panel |
| **market** | Launch prices by territory and date, units sold by territory with each figure's source, the competition, the price war, the territories where it won and lost. ⚠ For any machine with an unusual regional life — the Master System in Brazil is the strongest example in the whole Encyclopedia — that story is the seat's priority, not a footnote | Chapter 4 and the facts panel |
| **games** | The titles that mattered and WHY each mattered (not reviews), the exclusives, what the machine was known for, then how it ended: what replaced it, clones, the afterlife, the homebrew years | Chapters 5 and 6 |
| **pictures** | An INVENTORY, not files: what period material exists and where — advertisements in print and film, photographs of people playing, shops, magazine spreads, developers, factory and launch photographs. Each with its address, what it depicts, its year, and who holds the rights | The gallery; also settles whether film exists for this machine at all |

Seats run in parallel; they do not read each other's output. The writing step reads all five.

## Where output lands

`seats/<machine>/<seat-name>.md` inside this run folder, e.g. `seats/mastersystem/hardware.md`.
