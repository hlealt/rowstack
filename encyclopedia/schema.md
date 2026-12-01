---
type: spec
tags:
  - r36h
  - gaming
---

# The page format — what a writing seat produces and the app reads

One JSON file per page. **This is the contract between the writing seats and the app build**, so
neither waits on the other. Read `design.md` § 4 for what the chapters mean and `navigation.md` for
how they are moved through.

## Where the files live

| Side | Path |
|---|---|
| In the vault (source of truth, tracked) | `areas/gaming/vintage/r36h/encyclopedia/data/pages/<id>.json` |
| Media in the vault | `areas/gaming/vintage/r36h/encyclopedia/data/media/<id>/` |
| On the card, after deploy | `/roms/tools/Encyclopedia/data/` |

⚠ **Data goes in a `data/` SUBFOLDER of the program, never beside the program's `.py` files.** Row
Stack learned this: its deploy sweeps `*.py` at the program root, and anything at that level is at
risk. Same shape here, for the same reason.

## The file

```json
{
  "id": "megadrive",
  "type": "machine",
  "title": "Sega Mega Drive",
  "aka": ["Sega Genesis", "Mega Drive"],
  "summary": "One sentence. Shown in indexes and in link previews.",
  "hero": "media/megadrive/hero.jpg",

  "chapters": [
    { "id": "what-it-was", "title": "What it was", "body": "Prose with [[links]]." }
  ],

  "facts": [
    { "label": "Processor", "value": "Motorola 68000 at 7.6 MHz", "note": "plus a Zilog Z80 for sound", "sheet": "hardware#12" },
    { "label": "Units sold", "value": "disputed", "versions": [
        { "figure": "30.75 million worldwide", "who": "Sega", "when": "1996", "sheet": "market#41" },
        { "figure": "34 million worldwide", "who": "a later estimate", "when": "2015", "sheet": "market#42" } ] }
  ],

  "timeline": { "start": 1988, "end": 1997, "maker": "Sega", "region_first": "Japan" },

  "gallery": [
    { "file": "media/megadrive/ad-uk-1990.jpg", "caption": "What it is, in plain words.",
      "year": 1990, "territory": "United Kingdom", "credit": "who holds it", "source": "where it came from" }
  ],

  "videos": [
    { "file": "media/megadrive/tv-br-1991.mp4", "caption": "...", "year": 1991,
      "territory": "Brazil", "seconds": 31, "still": "media/megadrive/tv-br-1991.jpg",
      "credit": "...", "source": "..." }
  ],

  "deeper": ["article-blast-processing", "article-sega-scream"],
  "related": ["mastersystem", "snes", "person-tom-kalinske"],
  "sources": [ { "id": "market#41", "publication": "...", "url": "...", "date": "...", "ts": 8.3 } ]
}
```

## Rules

1. **`type`** is one of `machine`, `era`, `company`, `person`, `article`. Machine pages carry the seven
   chapters of `design.md` § 4 in that exact order and with those exact `id`s:
   `what-it-was`, `where-it-came-from`, `the-hardware`, `how-it-sold`, `the-games-that-mattered`,
   `how-it-ended`, `the-one-thing`.
2. **Links in `body` are `[[page-id]]` or `[[page-id|the words as they read]]`.** Nothing else is
   markup — no HTML, no bold, no headings inside a chapter body. The app renders plain wrapped text
   and underlines links. First mention of a thing per chapter is a link; later mentions are plain.
3. **A link MUST resolve** to a page id that exists, or the build fails. A dead link on a device with
   no network is a dead end with no way out.
4. **Every fact row carries `sheet`** — the seat file and claim number it came from
   (`hardware#12` = claim 12 of that machine's `hardware.md`). This is what makes the checking wave
   possible; a fact with no `sheet` is a fact nobody can verify and it does not ship. **Machine pages
   only** — person, company and article pages were researched directly, have no fact sheets, and cite
   `sources` instead; their disputed versions need `figure`, `who` and `when` (validator, 2026-09-16).
5. **A disputed figure uses `versions`, never a single `value`.** The app renders every version with
   who said it and when. **No writing seat may collapse a dispute.**
6. **`timeline`** is what the by-year index reads. Every machine, company and person page has one;
   `start` is required.
7. **Media files are relative paths inside the page's own media folder**, and every entry carries
   `credit` and `source`. Media with no credit does not ship.
8. **`videos` may be absent or empty** — ruling E12: the section is present where film exists and
   absent where it does not. No page waits on film.
8b. **`still` is a film's poster frame** and is optional but strongly wanted: where video playback
   is unavailable — which is the case on this device until the probe runs — the still, the caption and
   the length are the whole videos section. `media.py` falls back to the film's own name with `.jpg`
   or `.png` if `still` is absent.
9. **`deeper` is unbounded** (ruling N5). The appendix is where depth lives, and every article is
   reachable four ways per `navigation.md` § 5, so nothing is orphaned.

## Validation

`encyclopedia/validate.py` (to be written with the app) checks, and the build FAILS rather than
shipping a broken page:

- every `[[link]]` resolves to an existing page id;
- every machine page has exactly the seven chapters, in order, with the right ids;
- every fact row has a `sheet`;
- every gallery and video entry's file exists on disk and has `credit` and `source`;
- every page has a `timeline.start`;
- no chapter body contains markup other than `[[links]]`;
- body text wraps to 50-60 characters at the app's type size (a mechanical check, run with the
  renderer's own measurer, not by counting characters).
