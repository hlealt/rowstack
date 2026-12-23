# Making skins for Row Stack — the complete reference

**Point an agent at this file and name the skins you want.** That is the whole interface:

> "Read `SKINS.md` in the Row Stack folder and build me skins for a 1970s wood-veneer receiver, a
> Y2K liquid-chrome player, and a Game Boy Pocket."

One agent per skin. This file carries everything that agent needs: the schema, what every value
actually draws on screen, the quality bar, the verification loop, the traps that have already cost
a day, and the exact dispatch protocol for building several at once. **It does not end in a
deploy** — the last step is to ASK the owner whether to put them on the device.

⚠ **BEFORE proposing or designing a new skin, open `skins/_rejected/_index.md`.** It holds the
ten skins the owner turned down — `blossom`, `brushed`, `candy`, `platinum` and `silver`
(round 1, 2026-09-15), then `heirloom` and `lcd` (round 2, 2026-09-16), then `shell`, `slate` and
`lift` (round 3, the same day) — kept deliberately as counter-examples at his request: the live 11
are what he accepted, those ten are what he did not. They do not load (the
loader reads only `skins/*.json`, never a subfolder) and must never be moved back or edited.
⚠ He gave NO reason for rejecting them; the measured pattern and what is NOT known are both
recorded there — do not infer taste from it without asking him. ⚠ `lcd` was the only skin whose
CARD was darker than its PAGE — the live 11 hold no inverted skin, so a change to card grounds,
washes or selection cues is tested by COPYING `skins/_rejected/lcd.json` to a scratch name in
`skins/`, never by reasoning about the inversion (`DESIGN.md` § 8). ⚠ `lift` was the only skin that
shipped a working soft dark halo under its cards — same treatment, § 3.5 below.

---

## 0. Read these first, in this order

| Open | Why |
|---|---|
| `../../../CLAUDE.md` | The R36H hub's rules — the router for this whole device. **This file does not replace it.** |
| `../../../../CLAUDE.md` | The vintage-world conventions above the hub (state/memory/reference discipline, the parallel-session rules, the commit rules) |
| `DESIGN.md` (this folder) | The design record: the chassis/skin system, where the ten shipped looks came from, every owner ruling, and the errors already made |
| `SPEC.md` § Status (this folder) | What the program is and what is deployed right now |
| `skins/skin.json` | The worked example. Read it beside § 3 below until every line makes sense |
| `ui_theme.py` → `surface()` | **The renderer.** It is exactly what a skin can do; nothing outside it exists |

⚠ **The owner is the authority on the look.** This file records his rulings; it does not license
new ones. If a skin needs something the vocabulary lacks, say so and stop — do not invent a key.

---

## 1. The lesson this file exists to pass on

The first ten skins were **palettes**. Each one set colours and stopped. On the device the owner
looked at them beside the one that had been finished properly and said, in his own words:

> "The ones I asked you to review look much, much better and are much more detailed than the ones I
> did not… the buttons that indicate the consoles, and the card of the consoles where you can see
> the border of the images. There was a lot more work done."

He had named the exact difference, and it was not colour:

1. **The maker tabs read as real buttons** — raised faces, the live one pressed *in*.
2. **The card art is bounded, not floating** — when he said it, the console picture sat in a
   framed, recessed well. That well is GONE (owner ruling 2026-09-14): the art sits on the card's
   own face and the skin gives it its edge instead — photographic artwork is haloed in `art_shade`,
   a flat pictogram is painted in `icon_ink`/`icon_accent`. Same job, new mechanism (§ 3.7).

The tabs come from the `surfaces` block; the art's edge comes from the three art roles. A skin that
omits both gets flat fills and unedged art, and that is what "unfinished" looks like. **The palette
is a third of the job.** The other two thirds are the surface recipes and the typeface.

---

## 2. What a skin is

One JSON file in `skins/`. The file name is the skin's key; `label` is what the picker shows. Drop
it on the card, it appears; delete it, it is gone. No code change, no registry, no version field.

```json
{
  "label": "Veneer",
  "colors":   { "bg": "#2B1A0C", "fg": "#F3E7D3", "...": "..." },
  "bands":    ["#C8892F", "#8C5A2B", "#D9B36A", "#6E4B22", "#A8452B"],
  "font":     "Cabin-Bold.ttf",
  "type":     { "shadow": ["bg", 1, 1] },
  "surfaces": { "chassis": {}, "raised": {}, "inset": {}, "selected": {},
                "tab": {}, "tab_on": {}, "row": {}, "panel_title": {} }
}
```

**Every key is optional.** Anything left out falls back to the baseline, so the smallest valid skin
is one colour — and a bad skin can only ever look wrong, never work wrong.

⚠ **Every colour inside a `surfaces` recipe is a ROLE NAME, never a hex literal.** That is what
makes a skin's own palette drive its shapes. A recipe that needs a colour the palette does not have
means the palette needs a new **role**, which is an owner ruling, not a hex code smuggled into a
recipe.

---

## 3. The schema, and what each value actually draws

### 3.1 `colors` — nineteen roles

Ordered by how much of the screen they own. The right column is where you will actually see it.

| Role | Drawn as |
|---|---|
| `bg` | The page behind everything. Also the default fill of an `inset` well |
| `surface` | The default fill of the titlebar and of every raised panel |
| `fg` | Primary text: card names, screen titles, the game title |
| `muted` | Secondary text everywhere, the Wi-Fi bars, an unselected card's text |
| `line` | Separators, the scrollbar track, the settings chip plates, quiet rings |
| `accent` | The fill behind a highlighted ROW (settings rows, menu rows, picker rows). ⚠ Text on it takes whichever of `fg`/`bg` contrasts better — so `accent` must not sit halfway between them |
| `tag` | The game count on a card, the R1/R2 preset marks, the scrollbar thumb, the favourite star, the lit label on a pressed tab. ⚠ NOT the console badge on a games page — that takes its MAKER's hue (`rows.MAKER_HUE`), which no skin reaches |
| `ok` | Ticks, the green "in use" marker |
| `drop` | The delete tag and its X mark in the list, errors, the **Remove this collection** row inside the collection editor, a battery at 15% or less. ⚠ Must not read as Nintendo's badge red `#C8102E` — see § 6 |
| `outline` | The modal panel's outer frame and the games picture's frame |
| `gloss` | A white-ish sheen painted over the top 45% of a gloss bar. **Use alpha** (`#RRGGBBAA`) |
| `scrim` | The dim over the screen behind a modal. **Use alpha** |
| `tag_blue` | The `rescrape` tag glyph, and nothing else. ⚠ Named `icon_blue` before 2026-09-14, and it never was an icon colour — a skin still saying `icon_blue` is an unknown role, which the loader IGNORES in silence |
| `tag_pink` | The `category` tag glyph, and nothing else. ⚠ Was `icon_pink`, same trap |
| `list_ink` | The games list's own ink — the list is a readout in its own well. ⚠ Defaults to **that skin's** `fg`, never the baseline's |
| `plate` | Nothing by itself — a FREE colour for your own recipes (a cursor plate, a lit face, a second ground). It exists because a skin borrowed `scrim` for its selection and then could not retune the modal veil without moving the cursor with it |
| `icon_ink` | OPTIONAL. The primary ink of a flat pictogram — every genre, collection and System tile, plus the six small icons beside a game's metadata on a games page |
| `icon_accent` | OPTIONAL. That pictogram's second ink (the `__acc` mask of § 3.7). The metadata icons have no second ink |
| `art_shade` | OPTIONAL. The halo around console ARTWORK — the edge that replaced the framed well |

⚠ **The three ART roles are optional in a way the other sixteen are not.** Their sentinel is
**alpha 0** — "this skin said nothing" — and a role left unset is resolved PER CARD from the ground
that card actually shows: `icon_ink` and `art_shade` become whichever of `fg`/`bg` contrasts better
with it, and `icon_accent` is chosen FOR you out of the six colours your palette already owns — to
be seen on that card and to be unlike the primary ink, never to be the most vivid (§ 3.7 carries the
rule; `ui_theme.icon_inks`, `ui_theme.art_halo`). That is not a nicety: `jade` has LIGHT
unselected cards (a near-white machined plate) and a DARK selected card, so one fixed value is right
on one and wrong on the other. Name one only when you want it on both grounds — a skin that names a colour takes that on
knowingly, and the gate then measures it against both (§ 5.1). One exception: the games-page
metadata icons take `icon_ink` when it is named and `muted` when it is not; they never follow the
ground.

### 3.2 `bands` — five colours, four jobs

The 4px rainbow rule under the titlebar (`app.py`'s `header()`), the 5px rule under a modal panel's
title band (`ui_theme.draw_panel_at`), the progress fill on the busy and Health screens, and **the
wordmark**: "ROW STACK" is drawn one band colour per letter.

Before drawing, every band is pulled a fifth of the way toward its own grey (`calm()`), and a band
drawn as *text* is then pulled toward the foreground until it clears 3:1 on its ground
(`readable()`). So:

- Do not hand in five near-identical values — they drew as one muddy stripe in the first Cartridge,
  and made the wordmark unreadable as a word.
- Do not hand in five near-blacks expecting a moody rule — they come back pale, because legibility
  wins.
- Five *distinguishable* markings in the skin's own world is the brief. A monochrome direction can
  still carry one warm and one cool marking without breaking character.

### 3.3 `font` — one typeface, four sizes

A `.ttf`/`.otf` file name inside `skins/fonts/`. The whole app uses **one** face at **16 / 20 / 24 /
34 px**; SDL_ttf 2.0.14 here cannot resize an open font, so those four are opened at load.

Already shipped: `BebasNeue.otf`, `Cabin-Bold.ttf`, `ChakraPetch.ttf`, `DejaVuSansMono.ttf`,
`Fredoka.ttf`, `InterTight-Medium.ttf`, `Rajdhani.ttf`, `Silkscreen.ttf`, `VarelaRound.ttf`,
`VT323.ttf`.

Adding one:

```
curl -sSL -o skins/fonts/<Family>.ttf \
  https://raw.githubusercontent.com/google/fonts/main/ofl/<family>/<File>-Regular.ttf
```

- Open licence only (OFL/Apache). Name the file after the family. Keep it under **400 KB** — this
  ships to a card that is 100 % full.
- **Judge it at 16 px on a rendered screen, not in your head.** Stardos Stencil lost its stencil
  bridges entirely at 16 px and was rejected; Fredoka's variable file renders too thin; Titillium's
  line boxes are 25 % taller than the fixed row geometry and clipped the footer.
- ⚠ **`skins/fonts/` is SHARED.** Never delete a font file — another skin may reference it, and a
  skin whose font is missing is refused at startup. Two agents once traded the same file mid-run.
- Most faces carry no `★`, `✗`, `◆`. That is fine: everything that must always appear is **drawn**
  (§ 7), not set.

### 3.4 `type` — how display text is treated

```jsonc
"type": {
  "shadow": ["<role>", dx, dy],   // dx, dy each -2..2
  "glow":   ["<role>", reach]     // reach 1-2: a bloom BEHIND the letter
}
```

A ghost of the same string, drawn 1px away before the letter itself. **Down-right in a dark role is
embossed; straight down in a LIGHT role is engraved into the face** — `enamel` is the surviving
worked example (a pure-white ghost straight below every display string on its light page), and it is
half of Skin's rule too. It applies to display sizes only (20 / 24 / 34 px), never to 16px body
text, where a shadow is mud rather than material. Cost: one extra cached blit per string.

`glow` is the other half: the same cached texture drawn AROUND the letter at falling alpha — 8
blits at reach 1, 16 at reach 2 — which is the only way to say **lit lettering**. A tube skin wants
it; a metal one does not. Both may be set at once (a bloom behind, a hard ghost below).

### 3.5 `surfaces` — the part that makes it look finished

Eight roles. Each takes `fill`, `edge`, `radius`.

| Role | Every place it is drawn |
|---|---|
| `chassis` | The titlebar |
| `raised` | Console and genre cards; the games-page detail panel; a modal panel's body |
| `inset` | The games list panel; the games picture on a games page. ⚠ NOT the card art any more — that well is gone (§ 3.7). ⚠ The **New collection** / **Manage collections** BUTTONS this role also used to draw are gone: since owner ruling D49 (2026-09-16) Manage collections is an ordinary card (`selected`/`raised` like every other) and New collection is a row inside its menu |
| `selected` | The CARD under the cursor — nothing else. A row is `row` |
| `tab` | An **unpressed** maker tab. Inherits `raised` |
| `tab_on` | The **live** maker tab. Inherits `inset` |
| `row` | Every highlighted ROW — a settings row, a menu row, a picker row, a games-list row. ⚠ This is a different box from `selected`: one is 18px tall, the other is a 324px card, and one recipe could never light both. It is the ONE role with no parent: left out, it is the program's gloss bar over `accent` |
| `panel_title` | A modal panel's title band (its body is `raised`). Inherits `chassis`, but it is its own role because the titlebar and the band want opposite corners |

**Inheritance — a role you leave out borrows YOUR skin's parent, not the program's.** Three roles
name a parent: `tab` → `raised`, `tab_on` → `inset`, `panel_title` → `chassis`
(`ui_theme.SURFACE_PARENT`, applied in `set_theme`). Leave `tab` out and your own `raised` recipe
draws it whole — fill, edge and radius together. Only where the PARENT is missing too does the role
fall through to the program baseline. `row` is deliberately outside this: an 18px row and a 324px
card cannot share one recipe, so an unset `row` is the program's own gloss bar and nothing of yours.

⚠ **That rule is for a role you omit ENTIRELY. A role you define PARTIALLY gets none of it.** Write
`{"radius": 6}` and you have written the whole recipe: the two keys you left out come from the
PROGRAM baseline — `fill` → `["solid", "surface"]`, `edge` → `["none"]`, `radius` → `0` — never from
the parent, and never from that role's own default. So `"inset": {"edge": [...]}` draws a
`surface`-coloured well, not the `bg` one the table promises, and `"selected": {"radius": 6}` throws
away the default 2px `tag` ring. Nothing reports either: the skin loads, passes the gate, and looks
wrong. **State all three keys on every role you touch.** (`ui_theme.SURFACE_DEFAULTS` holds each
role's default recipe; `set_theme` is where an omitted role takes its parent, and `surface()` is
where a missing KEY takes the baseline.)

**Grammar** — these are the only forms that exist:

```jsonc
"fill":   ["solid", "<role>"]                       // one flat colour
        | ["gradient", "<topRole>", "<bottomRole>"] // 24 horizontal bands, top to bottom
        | ["gloss", "<role>"]                       // a face under a white sheen over its top 45%
        | ["striped", "<base>", "<line>", <period 2-8>[, "grain"]]  // 1px lines every `period` rows
        | ["none"]                                  // draw nothing; whatever is behind shows

"edge":   ["none"]
        | ["bevel", "<lightRole>", "<darkRole>"]  // 1px light on top+left, 1px dark on bottom+right
        | ["ring", "<role>", <px>]                // a border, px thick, all four sides
        | ["glow", "<role>", <reach 1-12>]        // up to 4 alpha rings OUTSIDE the box, on its curve
        | ["inner", "<role>", <reach 1-12>]       // ...or INSIDE it: haze under lit glass, same curve
        | ["cap", "<role>"[, <px>]]               // a single lit edge along the TOP
        | ["underline", "<role>"[, <px>]]         // ...or along the BOTTOM
        | [ <edge>, <edge>, ... ]                 // SEVERAL: a tube is a ring AND a glow

"radius": 0-12                                     // all four corners
        | [tl, tr, br, bl]                         // or one per corner - a tab rounded on top only
```

Notes that decide how a skin looks:

- **A bevel is the cheapest way to say "raised" or "pressed".** Swap the two roles to invert it: a
  light top-left is a face catching light; a dark top-left is a hole cut into the panel. That one
  swap is what makes tabs read as buttons and wells read as recesses.
- **There is no blur.** A glow is four rings at falling alpha, drawn outside the box. It is the only
  bloom, and the closest thing to a drop shadow: a *dark* glow under a raised card reads as lift.
  ⚠ **The one skin that actually shipped that halo is DELETED.** `lift` drew it as
  `"edge": [["glow", "scrim", 4]]` over a `#0B0A16CC` scrim — a measured 4-pixel falloff under
  every card, and the only worked example this engine has of a soft dark halo rendering. It now
  lives at `skins/_rejected/lift.json`: **copy it to a SCRATCH name in `skins/` to see the
  effect**, never move it back. No live skin demonstrates it, and card depth is something the
  owner keeps asking for.
  **Each ring follows the box's OWN curve, grown by its reach**, and `inner` does the same on the
  way in — so a glow on a capsule is a capsule. Drawn as four raw rects it used to put a square
  plate behind every rounded card and tab, and left a dark wedge at the card's bottom-right where
  the arc and the square could not meet; a skin that avoided glowing a rounded box was working
  around that, and it is gone.
- **A rounded box is CLIPPED, not knocked out.** Every row of it knows how far its own edges sit,
  and the fill, the ring, the bevel and the caps are all drawn against those insets — so an edge
  FOLLOWS the curve. ⚠ Until 2026-09-14 the corners were painted over after the edge, which
  erased a ring's corner pixels: harmless at radius 3 on a card, fatal on a 22px pill, where a
  1px ring rendered as two stray stubs. If you read an older skin that avoided ringing a
  rounded box, that is why — the limit is gone.
- **`grain`** on a striped fill makes the spacing irregular. Regular lines beat against the 16px
  text rows; wood is not regular anyway.
- **`striped` is the material primitive**: brushed aluminium, a CRT's scanlines, a pinstripe, a
  weave, wood grain. Period 2 is the tightest that still reads as a material on this panel rather
  than as noise; 3-4 is the usual answer. It is a fill, so it stacks under any edge.
- **Several edges** make a real tube (`ring` + `glow`) or a glass panel (`bevel` + `cap`). They are
  drawn in the order given.
- **A light face is allowed anywhere.** Every ink that lands on a skin-drawn surface is picked
  against that surface: the card's name, its year and its count, the lit label on a pressed tab,
  a highlighted row's text. A skin may invert its selection (dark on a bright plate) or give
  `tab_on` a light face, and the text follows. ⚠ Until 2026-09-14 several of those inks were
  hard-coded to the foreground colour, which is why older skins avoided light fills — do not copy
  that caution.
- **A surface drawn inside another gets the right ground automatically** — the games picture is an
  `inset` inside a `raised` panel, and every ink on it is measured against what that panel shows,
  not against the page. You never pass a ground; `surface()`'s old `ground=` argument is ignored.
- **A radius can never exceed half its box's height** (`ui_theme._insets` clamps it). Give the same
  number to `row` and `selected` and the row gets the smaller shape: a card's 12px radius on a 20px
  row is not a rounded row, it is a lozenge. Shape the two roles separately if you want both.
- **What the skin picker shows is what the screen does.** The preview draws with the real
  `surface()` code pointed at that look (its `theme=` argument), not with a miniature of its own —
  radius, edges and all. It used to carry a hand-written copy that ignored radius, so every rounded
  skin previewed square.
- **The maker's colour bar keeps a card's rounded top corners**, so a top radius is real on the
  Consoles row.
- **A rounded modal loses the square sticker frame** automatically: give `raised` or `panel_title`
  a radius and the frame steps aside rather than marking the corners.
- **Cost, per box, per frame, on a 1.5 GHz box:** solid = 1 fill, gradient = 24, striped =
  h/period, glow and inner = 16 each, and a radius adds one fill per corner row (at most 24 per
  box). Glow belongs on `selected` (one box on screen); on `raised` it is paid five times over.
- ⚠ **A RECTANGLE is the unit of cost, and the budget is real.** One frame of the Consoles row
  must stay near a millisecond on the PC harness, because the handheld is roughly ten times
  slower. 2026-09-14 the renderer briefly drew every box row by row and the app became unusable
  on the device: 23.8 ms for the plainest skin, 113 ms for Neon. If you are about to add a
  per-row or per-pixel effect to a skin, measure it before you ship it:

  ```
  ROWSTACK_FIXTURE=<your fixture dir>  python bench.py <skin>   # ms per frame, three screens
  ```

  `bench.py` sits beside the app. Budget: keep the Consoles row **near 1 ms** and under 3 ms. Every
  skin in `skins/` is between 0.6 and 2.1 ms; if yours is not, the recipe is doing per-row work.

### 3.6 Your radius rounds more than its own box

One more primitive exists: `rounded_rect(x, y, w, h, color, radius, px)` — a filled (`px=0`) or
ringed (`px>0`) box in ONE colour, following a radius. It draws the shapes that have no surface role
of their own, and every one of them BORROWS the radius of the role it sits in or on. So **setting
`row`'s radius is what rounds the badges**, and `inset`'s is what rounds the keycaps.

| Shape | Takes the radius of |
|---|---|
| The console badge and the tag badge on a games page | `row` |
| The focus strip down the left of a highlighted row (settings, System, game sheet) | `row`, top-left and bottom-left corners only |
| The toast plate | `row` |
| The frame around the games picture | `inset` |
| A keycap in the controls list, and the text field in Search / Add collection | `inset` |
| The progress bar's frame and track | `inset` |
| The maker's colour strip across a card's top | that card's own role — `selected` under the cursor, `raised` otherwise — pulled in by its edge thickness, so it never overpaints the ring |
| The rainbow rule under the titlebar | `chassis`, bottom corners only |

⚠ The settings On/Off switch is the exception: it is a capsule at a fixed radius and no skin moves
it.

### 3.7 The card art — what a skin colours, and what it must not

Two kinds of picture sit on a card, and a skin reaches only one of them.

- **A flat pictogram** — every `genre-*`, `collection-*` and `section-*` tile — is TWO files:
  `<stem>.png` is the primary-ink mask and `<stem>__acc.png` the second. **A mask is pure WHITE and
  carries its whole shape in ALPHA** — the same contract the six metadata icons are written to.
  That is forced by how the colour lands: SDL's colour-mod MULTIPLIES, so white becomes the skin's
  ink exactly and alpha is the only channel left to say how much ink a pixel gets. The card draws
  the first mask in `icon_ink` and the second in `icon_accent` (§ 3.1); a tile with no second ink
  has no `__acc` file and only the first blit happens. The naming rules live in `rows.py` —
  `FLAT_TILE_PREFIXES`, `ACC_SUFFIX`, and `is_flat_tile()`, which is what decides the branch.
- **The third ink is the ABSENCE of ink, not a colour.** In the source art `#171b27` is a detail
  stroke drawn ON the light shape — a basketball's seams, a book's text lines, a trigger guard. In
  the mask it falls out at alpha 0, so the CARD shows through it, and that is what makes it invert
  with the skin by itself: a dark seam on a light skin, a light one on a dark skin. Eight of the
  twenty genre tiles have these holes (sports, story-adventures, brawlers, strategy, simulation,
  party-quiz, explore, light-gun) — they are the design, not damage, and no skin names them.
- **`console-*.png` is photographic artwork** — 1,200 to 9,000 colours — and is **NEVER
  recoloured**; a multiply would destroy it. It is blitted as it is, over a halo of its own
  silhouette in `art_shade`. That halo is the whole edge it gets: the framed well is gone (owner
  2026-09-14, "remove the bg flat color behind the consoles"). The two hand-drawn ones
  (`console-fds`, `console-pokemonmini`) are flat but not on the two-ink scheme, and follow the
  artwork rule with the rest.

**Name no `icon_accent` and the program picks one out of your own palette.** It scores all six of
`tag`, `ok`, `drop`, `accent`, `tag_blue` and `tag_pink` on two axes at once — how well the colour
is SEEN on that card, and how far it is from the primary ink — and takes the best of the two worst
cases. Deliberately the most DISTINCT readable colour, never the most saturated: the second ink runs
to 59 % of the pixels on some marks, and the most vivid one there turns a pictogram into a blob
beside a photograph of a real console. Picking `accent` was the old rule and it was wrong on both
counts — `accent` is what most skins fill their SELECTED card with, so the one colour guaranteed to
vanish there was the one being chosen.

⚠ **"Seen" is NOT the text rule.** A filled pictogram is not a letterform: text needs lightness
contrast because a stroke is thin, and a shape the size of a card is served just as well by being a
different COLOUR. So either axis qualifies — **3:1 luminance contrast OR 100 redmean of colour
distance**, whichever scores better (`ui_theme._seen_on`; that hue bar is twice the 50 the tag
glyphs are held to, because this is a shape that fills a card). Scoring lightness alone collapsed on
`sonique`, whose selected card is a vivid mint nothing in its palette can out-contrast: both inks
were dragged to near-black and read as one colour. The same either/or is what the gate holds a
hand-set `icon_accent` to (§ 5.1), so naming one is never refused for looking like the default.

⚠ So your skin inks the pictograms and cannot touch the console pictures. Where the card face lands
near the artwork's own luminance, the halo is the only thing separating them — judge it on BOTH card
grounds, because the artwork set is dark-heavy (29 of 46 tiles carry most of their ink below
luminance 40).

---

### 3.8 `wordmark` — the skin's own logo (optional)

Added 2026-12-23 on the owner's ask (the Noscer Play themes): a skin may put its own logo in the
header instead of ROW STACK, with colours of its own.

```json
"wordmark": { "mark": "noscer-logo.png", "mark_ink": "#FFFFFF", "text": "Play", "text_ink": "#9EE6BC" }
```

- `mark`: a PNG in `skins/marks/`, WHITE on transparent; it is drawn at its own size (keep it about
  20 px tall), centred in the 40 px header, tinted with `mark_ink`.
- `text`: drawn after the mark in the skin's font at title size, in `text_ink`.
- An ink is a colour role or a hex. Every key is optional; a skin without `wordmark` keeps the
  old behaviour (`assets/wordmark.png` when it exists, else the drawn ROW STACK).
- ⚠ `skins/` is not in the deploy tar: a skin's mark goes to the card with the skin, in `skins/marks/`.

## 4. The quality bar

A finished skin does all of this. Anything less is the palette-only mistake from § 1.

1. **All eight surface roles are defined**, and each is a decision. `radius: 0` on a square
   direction is a decision; omitting the role is not. ⚠ An omitted `tab`/`tab_on`/`panel_title`
   silently inherits your own `raised`/`inset`/`chassis` (§ 3.5), and an omitted `row` is the
   program's old gloss bar: sane fallbacks, NOT finished answers. The tabs are the first thing the
   owner looks at, and a highlighted row is the most-seen box in the app.
2. **The maker tabs read as buttons** — raised versus pressed is a *shape* change legible at 22 px,
   not a tint.
3. **The card art is visibly bounded** — the well is gone (§ 3.7), so this is the `art_shade` halo
   and the pictogram inks doing that job now. Judge it on the selected card AND on an unselected
   one: they are two different grounds.
4. **The selection is unmistakable at a glance**, and never mistakable for a disabled state.
5. **The skin has one rule and keeps it.** Glass: every raised surface is capped by a light top
   edge, and light comes from under the glass. Neon: cyan is structure, magenta is the cursor, and
   they never cross. Write your rule down in the report; if you cannot state it, the skin is a
   colour set.
6. **The contrast gate passes** (§ 5) with headroom, not by a hair.
7. **It is legible on a 3.5" panel in daylight.** Atmosphere never wins over reading.
8. **It passes the performance gate** (§ 5.4). A skin that looks right and runs at 8 fps is not
   finished — that is not a theoretical risk, it is what shipped on 2026-09-14.

---

## 5. The gate, and how to verify

### 5.1 The floors (one place: `ui_theme.theme_contrast_failures`)

| Pair | Floor |
|---|---|
| `fg` on `bg` | 7:1 |
| `muted` on `bg` | 4.5:1 |
| whichever ink is picked on `accent` | 4.5:1 |
| `fg` on `surface` | 7:1 |
| `list_ink` on **the games-list well** (your `inset` ground, not the page) | 4.5:1 |
| the six tag colours (`drop`, `tag`, `tag_blue`, `ok`, `muted`, `tag_pink`) from each other | 50 redmean apart |
| `icon_ink`, only if you named it, on **both** card grounds (`raised` and `selected`) | 4.5:1 |
| `art_shade`, only if you named it, on both card grounds | 3.0:1 |
| `icon_accent`, only if you named it, on both card grounds | SEEN on it: 3:1 contrast **or** 100 redmean of colour distance, whichever is better (§ 3.7) |

⚠ An art role left UNSET is never gated — it is resolved per card at draw time (§ 3.1) and cannot
be wrong. Naming one is what puts it in front of the gate, on both grounds at once.

A skin that fails **is dropped at startup**, listed in `ui_theme.SKIN_PROBLEMS`, and never reaches
the screen. Run the gate yourself:

```
python skins.py --check          # every skin: ok / FAILS with the failing ratio named
python app.py --selftest         # must end: selftest OK
```

### 5.2 Render and LOOK — this is not optional

The harness draws one frame to a PNG. **Open the image and look at it**, fix, render again. Every
good skin in `skins/` went round this loop five to eleven times.

```
python -c "import sys; sys.argv=['app.py','--shot','<tmp>/rows.png','--data','<tmp>/data','--root','<fixture>','--theme','<skin>']; import app; app.main()"
```

⚠ Forward slashes, and `mkdir` the `--data` directory before the first shot — § 6 traps 9 and 10;
both fail silently. An agent with no vision verifies 1px work by sampling pixel columns out of the
PNG it just wrote (§ 6 trap 8).

Add `--keys` to reach a screen (comma-separated, applied before the shot):

| Screen | `--keys` |
|---|---|
| Consoles row (opens here) | *(none)* |
| Collections row | `UP` |
| Genres row | `UP,UP` |
| System row | `DOWN,RIGHT` |
| A games page | `UP,RIGHT,RIGHT,A,DOWN` |
| The Start menu over it | `UP,RIGHT,RIGHT,A,START` |
| A tagged game (delete) | `UP,RIGHT,RIGHT,A,L2` |

**Check at least:** the Consoles row, a games page, and the Start menu. Zoom crops of the tab strip
and a card corner are what prove a 1px bevel actually lands.

### 5.3 The fixture

`--root` needs a ROM tree. Do not point it at the real mirror; build a throwaway one:

```python
import io, os, random
root = "<tmp>/roms"
for s in ("nes", "snes", "gb", "gba", "n64", "megadrive", "psx", "gameandwatch"):
    d = os.path.join(root, s); os.makedirs(d, exist_ok=True)
    for i in (1, 2, 3):
        open(os.path.join(d, "Game %d.zip" % i), "wb").write(os.urandom(6000))
    io.open(os.path.join(d, "gamelist.xml"), "w", encoding="utf-8").write(
        "<?xml version='1.0'?>\n<gameList>\n" + "".join(
            "  <game><path>./Game %d.zip</path><name>%s</name>"
            "<genre>Action</genre><rating>0.%d</rating></game>\n" % (i, n, 5 + i)
            for i, n in enumerate(("Super Test Adventure", "Racer Deluxe", "Puzzle Quest"), 1))
        + "</gameList>\n")
```

`--data <tmp>/data` keeps the scan cache and prefs out of the app folder, and each parallel agent
gets its OWN `--data` directory so two of them never share a scan cache. ⚠ Never leave an
`index.json` in the app folder — it is a 32 MB scan cache and it has shipped in a deploy before.

The 2026-09-14 eleven-skin run built its fixture at `%TEMP%\rowstack-fixture\` — the ROM tree above
plus `sheet/` (one render per skin), `contact-sheet.png`, `tabs-zoom.png` and a per-skin data
directory. **It is in Temp and is wiped**; rebuild it from the recipe above rather than looking for
it. One fixture is built ONCE by the orchestrator and handed to every agent read-only (§ 8).

---

### 5.4 The performance gate

```
ROWSTACK_FIXTURE=<fixture>  python bench.py <skin>
```

One frame of the Consoles row, a games page and the Start menu, in milliseconds. **Near 1 ms, under
3 ms.** The handheld is roughly ten times slower than the PC harness — a ratio taken from the
hardware, never measured by running `bench.py` on the device — so 10 ms here is a screen the
owner cannot use — and on 2026-09-14 exactly that shipped: a drawing change took the plainest skin
to 23.8 ms and Neon to 113 ms.

What costs: `glow`/`inner` on a role drawn many times per frame (`raised` is five cards plus two
panels), a tight `striped` period on a tall box, and a large `radius`, which draws its corner rows
one at a time. What is free: solid fills, bevels, caps, rings on square boxes.

## 6. Traps that have already cost time

1. ⚠ **A light skin is where the engine gets tested.** `ink_on()` used to assume `bg` is the darker
   token; Brushed rendered text at 1.55:1 before it was fixed. Always render a light skin, never
   reason about it.
2. ⚠ **The console art is mostly DARK.** Median tile luminance is 47, not light grey (PSP 1, Neo
   Geo 8, Dreamcast 201) — measured over all 46 tiles. With the well gone the art lands straight on
   the card face, so a graphite `raised` or `selected` fill swallows a third of the library and the
   `art_shade` halo (§ 3.7) is the only thing holding it off the ground.
3. ⚠ **`drop` must not read as Nintendo's badge red** (`rows.MAKER_HUE["Nintendo"] = #C8102E`). The
   delete mark takes `drop` and sits a few rows from a Nintendo badge. Keep them ≥ ~100 redmean
   apart, and check `drop` against your own `tag` too — a burnt orange that cleared Nintendo
   collided with Candy's tangerine, and the gate caught it.
4. ⚠ **The games list and the games picture share the `inset` recipe.** Whatever ground you give it
   must work behind a photograph *and* behind text. The card art no longer uses `inset` at all.
5. ⚠ **`list_ink` defaults to the skin's own `fg`.** Set it only when the list should differ from
   the rest of the chrome (Skin inks it green, like the prototype).
6. ⚠ **Never edit a `.py` file** while building a skin. If a skin cannot express something, that is
   a finding to report, not a licence to change the renderer — nine agents working in parallel made
   this a hard rule, and their five reported findings became five engine fixes.
7. ⚠ **Never delete a font file.** See § 3.3.
8. ⚠ **No sub-agent can SEE its own render.** `cast route --caps image` returns `zero_candidates` —
   no model in the routing roster has vision — so § 5.2's render-and-LOOK loop is not something a
   skin agent can do. The split that works: **agents build, render and run the measurable gates; a
   human does the looking.** An agent must still verify its own 1px details, by **sampling pixel
   columns out of its own PNG** (read the file, print the colour at each x across a tab edge or a
   card corner): that technique caught real 1px errors on 2026-09-14 and is required of any skin
   agent, not optional.
9. ⚠ **`app.py --shot` fails if the `--data` directory does not already exist.** `mkdir` it before
   the first render, or the run dies with nothing useful said.
10. ⚠ **Windows backslash paths passed through the shell into `python -c` render NOTHING and still
    exit 0** — a silent failure; a whole batch came back with zero PNGs and no error. **Use forward
    slashes everywhere**; Windows Python accepts them.
11. ⚠ **Heredocs containing backslashes get mangled on this machine** (`.artifacts/tooling-caveats.md`).
    Two generator scripts broke this way on 2026-09-14. Write the script to a FILE with the Write
    tool and run it; never send one through a shell heredoc.

---

## 7. What a skin CANNOT change

Say so plainly in your report rather than working around it:

- Geometry — where any box is, how navigation works, what the rows contain.
- Which element uses which surface role, or which colour role.
- Anything **drawn**: the battery, the Wi-Fi bars, the +/− buttons, the favourite star, the delete
  X, the attention eye. They take a colour role but their shapes are the program's.
- Animation, behaviour, artwork, per-screen overrides. None exist, by owner ruling.

---

## 8. Dispatching several skins at once

The proven shape: **one agent per skin, in parallel, on the strongest model available.** They never
collide because each writes exactly one file. Before dispatching, read `../../../../CLAUDE.md`
§ parallel sessions and the workspace's own sub-agent routing.

**The orchestrator's checklist**

0. ⚠ **Prove the routed model actually launches before dispatching the batch.** Send one agent, or
   one trivial call, and wait for it to return. On 2026-09-14 a whole round of eleven agents died
   instantly on `personal-team-blocked:spending-limit` — out of credits — and did no work at all.
   `cast route` recommends a model on job shape and knows nothing about billing; its own first
   alternate is the fallback, and it worked.
1. One agent per skin. Give each: this file, its skin's name and direction, and any reference the
   owner supplied (a prototype CSS block, a screenshot, an era).
2. Tell each agent explicitly: **only `skins/<name>.json`**, plus at most one new font file; no
   `.py`, no other skin, no document, no git, no deploy.
3. **Build ONE fixture yourself (§ 5.3) and hand it to every agent read-only**, with its own private
   `--data` directory per agent and the exact command lines already verified to work on this machine
   — forward slashes, `--data` directory pre-made (§ 6 traps 9 and 10). Eleven agents each guessing
   at a fixture is eleven chances to render nothing and not notice.
4. Require the verification loop of § 5 and a report (below) — and say plainly that **they cannot see
   images** (§ 6 trap 8), so their own check is the measurable gates plus pixel-column sampling.
5. When they return: run `python skins.py --check`, `python app.py --selftest` and `python
   bench.py` over every skin yourself, confirm **every skin's font file still exists**, and build a
   contact sheet of all the skins at once —
   rendering each, then tiling the PNGs — to judge them as a set rather than one at a time.
6. **Do the visual pass yourself.** The contact sheet for the set, plus a zoom crop of the tab strip
   — that crop is what proves a 1px bevel landed and is where the two defective skins of the
   2026-09-14 run should have been caught before deploy.
7. Collect every engine finding they surfaced. Those are worth more than the skins.
8. **Then ASK the owner whether to deploy** (§ 9). Do not upload on your own initiative.

**The per-agent prompt template** — fill the four placeholders:

> You are finishing ONE skin file for **Row Stack**, a Python 3.7 + PySDL2 launcher that runs
> full-screen at 640×480 on a 3.5" handheld (R36H, ArkOS). Yours is **{SKIN_NAME}** — {ONE LINE ON
> THE MATERIAL WORLD}.
>
> WORKING DIR: `{ABSOLUTE PATH TO rowstack}`
>
> **Read `SKINS.md` in that folder first and follow it.** It carries the schema, what every value
> draws, the quality bar, the verification loop and the traps. Then read `skins/skin.json` as the
> worked example and `ui_theme.py`'s `surface()` as the renderer's true capability.
>
> Your reference for this direction: {PROTOTYPE CSS PATH + LINE RANGE, OR THE OWNER'S REFERENCE}.
> You may research the real-world era it comes from.
>
> **The only file you may change is `skins/{SKIN_KEY}.json`**, plus at most one new font file in
> `skins/fonts/` if the direction needs a face we do not ship. Do not edit any `.py`, any other
> skin, or any document. Do not run git. Do not deploy to the device. Other agents are working on
> sibling skins in parallel.
>
> The bar is § 4 of SKINS.md, and the owner named two of its points himself: the maker tabs must
> read as real buttons, and the card art must read as bounded — in YOUR material. The framed well
> is gone, so that second one is the `art_shade` halo and the pictogram inks of § 3.7, not a frame.
>
> Verify as § 5 says: `python skins.py --check` must report your skin `ok`, `python app.py
> --selftest` must end `selftest OK`, you must RENDER the Consoles row, a games page and the Start
> menu and LOOK at them, iterating until each is deliberate, and `python bench.py {SKIN_KEY}` must
> keep the Consoles row near 1 ms and under 3 ms.
>
> Report back in 8–12 lines: the one rule your skin keeps; each surface recipe and what it does on
> screen; the font decision (including anything you tried and rejected, and why); your contrast
> headroom against each floor; the screenshots you verified; and anything the RENDERER could not
> express — that last one is valuable, report it rather than working around it.

---

## 9. Finishing — ask before you deploy

When the skins are done and checked:

1. Show the owner what was built: the contact sheet, one line per skin naming its rule, and every
   engine finding.
2. **Ask whether to put them on the device.** Do not deploy as part of "finishing the job" — the
   card is his, the device may be off, and a deploy is not reversible from a distance.
3. Only on a yes, follow `SPEC.md` § Deploy. For a handful of files that is one `console.py put`
   per file followed by `python3 app.py --selftest` on the device; for a whole set it is the
   chunked tarball recipe. ⚠⚠ **Never `rm -rf` the app folder** — it destroys `menu/`, and an empty
   EmulationStation system launches nothing and logs nothing.
4. Then record it: `DESIGN.md` gains the new skins in its § 8 table, and the hub's
   `reference/row-stack.md`, `memory/` and `state.md` follow the handoff rules in
   `../../../../CLAUDE.md`.

---

## 10. The seven that exist, as worked examples

Read the file beside the name — each is a different answer to the same four recipes.
⚠ `brushed` and `candy` were in this list until 2026-09-15, when the owner had them deleted with
`blossom`, `platinum` and `silver`; `heirloom` and `lcd` followed on 2026-09-16, and `shell`, `slate`
and `lift` the same day. `lift` was in THIS list — its soft-capsule dark glow is the halo worked
example, now at `skins/_rejected/lift.json` (§ 3.5). The set is 11; the light-skin worked example is
now `enamel`.

| Skin | Its one rule |
|---|---|
| `skin` | Winamp-era chassis: every edge a 1px bevel, light top-left and dark bottom-right; a finely striped faceplate, embossed lettering, tabs rounded on top only |
| `glass` | Light arrives only from a 1px lit top edge and from inside the wells — caps and underlines, never a bevel, because acrylic is not lit from the left |
| `sonique` | No element is a rectangle — one asymmetric lozenge everywhere, dark inside, lit at its own rim |
| `phosphor` | A terminal: no fills, boundaries are drawn rules on a scanlined tube, and the text ghost sits one pixel RIGHT, because a CRT bleeds horizontally |
| `stencil` | Nothing shines: depth is a light top edge over a black bottom edge, and every marking is sprayed onto the paint |
| `neon` | Cyan is structure, magenta is the cursor, and they never cross. Every frame is a tube; the only question is whether it is lit |
| `cartridge` | A walnut shell under a lamp above it: grain on every standing face, rounded at the top, square where it rests, amber only where something is lit |

The thirteen original directions, including the three that were never built (Veneer, Carbon,
Chrome), are still browsable in the prototype:
https://claude.ai/code/artifact/a4431c1f-3529-4a9b-a48b-92a35afbf66d
