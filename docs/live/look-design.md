> Source: `archives/gaming-records/rowstack-build/rowstack-design-20260914/synthesis.md` (its archive place), at vault commit `f2a338a456`, blob `251488e01d70`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# Row Stack shape-and-skin run — synthesis

**Status 2026-09-14:** the owner ruled on all five decisions, the work is **IMPLEMENTED in
`rowstack/` and DEPLOYED to card 1**, and the owner's device testing found three defects, all
fixed and re-deployed — see § 8 and § 9, which is the live part of this page. §§ 1-7 are the
record of the design phase that preceded it and are not rewritten. Review page (the MOCK-UP, not
the shipped build): `out/rowstack-shapes.html`, published at
<https://claude.ai/artifact/XgWuT8cq45n7JPMrgmmqWq>.

---

## 1. What was asked

| # | Owner's words | Read as |
|---|---|---|
| 1 | "all icons must have inverted colors, so the skins can work better… this also applies to genre icons" | A pictogram's colour must come from the skin, not from the file |
| 2 | "remove the bg flat color behind the consoles and icons, on the carousel, and the rectangle around it too… but i dont know what the solution could be to the consoles, which we cannot invert colors" | Drop the `inset` well; console artwork needs a different answer |
| 3 | "in themes such as sonique… i can see sharp 90 degrees edges around the shapes… i want it fixed there and in other places this may also happen" | Repair the rounded-corner bleed, systemically |

Mid-run the owner added: *"icon colors (maximum 2 colors are used, right?) can be configured in the
skin. the same for the shade behind consoles."* — accepted, with the two conditions in § 3.

---

## 2. The three findings that changed the plan

1. **The icon problem is not a two-skin problem.** The 52 flat pictograms (20 `genre-*`, 26
   `collection-*`, 6 `section-*`) carry three baked inks: `#d7dbe8` (81 % of ink pixels), `#7fd1b9`
   (16.5 %) and `#171b27` (1.1 %, interior detail). Measured against the surface each sits on,
   **12 of 21 skins fall below readable contrast** — `lcd` 1.20:1, `candy` 1.36, `silver` 1.38,
   `platinum` 1.80. The six 16 px metadata icons are already single-ink white masks and are already
   tinted at runtime; they were the existing proof the approach works. Detail: `out/icons.md`.

2. **Removing the artwork well hurts the DARK skins, not the light ones.** The opposite of the
   assumption this run started with. The console artwork set is dark-heavy — 29 of 46 tiles have
   >20 % of their ink below luminance 40 (Neo Geo 92.9 %). Removing the well makes things worse on
   8 dark skins (`filament` 0→29 of 46 tiles unreadable, `slate` 16→29, `cobalt` 12→27) and better
   on 8 others (`sonique` 27→7, `skin` 27→6, `platinum` 12→9). **This is why the console shade has
   to exist and has to be able to be LIGHT.** Detail: `out/tile-art.md`.

3. **The sharp corners are mostly ONE function.** `_draw_edge`'s `glow` and `inner` branches
   (`ui_theme.py:619-645`) draw four plain rectangles and ignore the `insets` they are handed —
   17 skin-and-role combinations across 12 skins, and the cause of both the dark notch at a card's
   bottom-right and the square plate behind every tab pill. Separately, ~14 hand-rolled squares
   exist because **there is no public "rounded rect at an arbitrary rect and colour"** — each caller
   wanted one and wrote `self.fill`. Detail: `out/corners.md`.

---

## 3. The design as built (in the mock-up copy)

**Three new skin colour roles**, all OVERRIDES with an automatic fallback:

| Role | Means | When the skin says nothing |
|---|---|---|
| `icon_ink` | primary ink of a flat pictogram | `ink_on(<the card's own ground>)` — flips by itself between a light unselected card and a dark selected one |
| `icon_accent` | second ink of a flat pictogram | `lit_ink(accent, ground, 3.0)` |
| `art_shade` | the halo that separates console ARTWORK from the card | `ink_on(<the card's own ground>)` |

⚠ **Sentinel:** the baseline value is alpha 0, meaning "unset". A skin file that names the role wins;
`skins.py` injects no default, so no existing skin file needs editing.

⚠ **Why override-with-fallback and not a plain skin value.** `platinum` has LIGHT unselected cards
and a DARK selected card. One fixed colour is correct on one and wrong on the other. A skin that
names the colour takes that responsibility knowingly; a skin that says nothing is always right.

**Two conditions the owner's "configurable" ask must carry** (stated to the owner, not yet ruled):
1. Both new ink roles get a contrast floor in `theme_contrast_failures` against the card ground —
   otherwise a hand-set colour reintroduces exactly the 12-skin failure this run is fixing.
2. Defaults come from the skin, never from `BASE_THEME` — the baseline is the old party palette and
   a light skin inheriting its white prints white on white (the bug already caught on Candy).

**How the two inks are separated.** `mockup/split_masks.py` splits each flat tile into
`<stem>__ink.png` and `<stem>__acc.png` — white-based masks that keep RELATIVE brightness, so
SDL's multiply colour-mod turns the `#171b27` interior detail into a dark shade of the chosen ink
instead of a third colour. Two `SDL_RenderCopy` per pictogram. 52 tiles → 104 masks, ~+110 KB.

**How console artwork gets an edge with no panel.** The artwork texture is blitted 24 times
(3 rings × 8 offsets) colour-modded to `art_shade` at falling alpha, then once normally — a halo
that follows the console's real silhouette, not a box. This is the same trick `app.py:551-563`
already uses for glowing display type. `console-*` tiles are never colour-modded for display.

**Corners.** `_rounded_ring()` lifted out of the `ring` branch; `glow` now draws grown-radius rounded
rings, `inner` a rounded ring. The maker colour strip moved INSIDE the card's outline via
`role_inset_band()`, so it no longer overpaints the top of the ring and `knock_top_corners` is no
longer needed for it.

---

## 4. Measured

| Check | Result |
|---|---|
| `bench.py` rows screen, skin / sonique | 0.21→0.20 ms, 0.34→0.34 ms — no change |
| `bench.py` rows screen, phosphor / platinum | 0.19→0.24 ms, 0.20→0.25 ms — +0.05 ms, the halo |
| `app.py --selftest` | OK |
| `skins.py --check` | 25 loaded (21 + 4 tuned), 0 refused, all ok |

⚠ **UNVERIFIED: nothing was run on the console.** The handheld is ~10× slower, so +0.05 ms reads as
~0.5 ms against a screen that must stay near 1 ms. The halo's ring count (3) is the dial.

---

## 5. Open — owner decisions

1. **Override or requirement?** Recommendation: override. No existing skin file changes.
2. **Naming.** `icon_blue` / `icon_pink` already exist and are NOT icon colours — they colour two tag
   glyphs. Recommendation: rename them `tag_blue` / `tag_pink` in the same change (touches all 21
   skin files, hence an owner call).
3. **Halo strength.** 3 rings. Needs the owner's eye on the device.
4. **The other ~14 square corners** (settings On/Off pill, badges, the game sheet panel, and the
   skin picker's own preview which advertises every rounded skin as square). Recommendation: second
   pass, behind one new shared rounded-rect helper.
5. **`make_tiles.py` stale path** — see § 6.

---

## 6. Loose ends found on the way (not fixed — the real program was not touched)

- **`make_tiles.py:18` resolves `MOCKUP` to `r36h/mockup.html`**, but the file is at
  `r36h/build/system-view-redesign/mockup.html` — the path did not move when `rowstack/` left
  `build/` on 2026-09-14. The pass is guarded by `os.path.isfile` and skips **silently**, so the 20
  genre tiles cannot be rebuilt today and the tool reports a lower count with no error.
- **Texture caches are never invalidated on a skin switch.** `App.set_theme` (`app.py:259-269`)
  clears the text cache and reopens fonts but never frees `_icon_tex` / `_tile_tex`. The six
  metadata icons **already** keep the previous skin's tint after a live skin change, today.
- **`SKINS.md` carries three claims measured as false**: bands drawing "the rule under a type-led
  card's name" (no such call site); and `tab` / `tab_on` / `panel_title` inheriting a skin's OWN
  `raised` / `inset` / `chassis` recipe — they fall back to the BASELINE, which is why `sonique`'s
  `row` and `panel_title` come back flat at radius 0 inside a fully rounded skin (13 of 21 skins
  omit those two roles).
- **`assets/tiles-pictograms/`** (77 files, 340 KB) is loaded by no code path — a one-time backup
  taken before the 2026-09-14 theme-art swap. Whether it ships to the card is unverified.

---

## 7. Reproducing the mock-up

```
cp -r rowstack/ <scratch>/rs/
cp -r .rbtv/mirror/tech/gaming/capabilities/tools/game-library/core <scratch>/rs/core     # rowstack resolves `core` by path
python patch.py && python patch2.py && python split_masks.py   # from <scratch>
cd <scratch>/rs && python -X utf8 app.py \
  --root ../../library/easyroms --data <scratch>/rsdata \
  --shot out.png --keys "" --theme sonique
```
`--keys ""` is the consoles carousel, `"UP,UP"` the genres row, `"A"` the games page.


---

## 8. RULED AND SHIPPED (2026-09-14, the live section)

**Owner rulings**, in order of § 5: (1) the skin colours are an **override**, not a requirement;
(2) rename `icon_blue`/`icon_pink` → `tag_blue`/`tag_pink`, yes; (3) keep the halo at three rings
until it is seen on the device; (4) fix the other ~14 square corners **now**, not in a later pass;
(5) fix every bug the run found.

### What is in `rowstack/` now

| Change | Where |
|---|---|
| `tag_blue` / `tag_pink` (renamed; they were never icon colours) | `ui_theme.C`, `TAG_ICONS`, `TAG_DISTINCT_KEYS`, all 21 `skins/*.json` |
| `icon_ink`, `icon_accent`, `art_shade` — optional, alpha-0 sentinel, resolved per card when unset | `ui_theme.C`, `ThemeMixin.icon_inks`, `ThemeMixin.art_halo` |
| Contrast floors for the three, checked against BOTH card grounds, only when the skin names one | `ui_theme.theme_contrast_failures` |
| Flat pictograms are two single-ink masks, painted per blit; console artwork is haloed, never recoloured | `ui_rows._draw_tile`, `ThemeMixin.blit_art` / `blit_halo`, `rows.is_flat_tile` |
| The framed artwork well is GONE from the card | `ui_rows._draw_tile` |
| `glow` and `inner` follow the box's curve | `ui_theme._draw_edge`, new `_ring` / `_ring_sides` |
| `rounded_rect(x, y, w, h, color, radius, px)` — the primitive that was missing | `ui_theme.ThemeMixin` |
| A radius can no longer exceed half its box | `ui_theme._insets` |
| An omitted `tab` / `tab_on` / `panel_title` borrows THAT SKIN's parent, as `SKINS.md` always claimed | `ui_theme.SURFACE_PARENT`, `set_theme` |
| ~14 hand-rolled squares converted: maker strip, action-button ring, On/Off switch, both badges, three focus strips, the picture frame, the keycap, the text field, the toast plate, the progress bar, the titlebar rule | `ui_rows`, `ui_gpage`, `ui_popups`, `app.py`, `ui_theme` |
| The game sheet and the modal panel were the same panel written twice — now one | `ui_theme.draw_panel_at`, `ui_gpage.draw_gsheet` |
| The skin picker previews with the REAL `surface()` (new `theme=` argument), not a hand-written miniature that ignored radius | `ui_theme.surface`, `ui_rows._draw_theme_preview` |
| `make_tiles.py`'s stale mockup path fixed, the silent skip made a loud failure, and the mask split built in (`--masks` re-splits without Chromium) | `assets/make_tiles.py` |
| Deleted as dead: `knock_top_corners` (the band-aid the primitive replaced), `surface_ground_at` (only the well called it) | `ui_theme` |

### Measured, PC

`app.py --selftest` OK · `skins.py --check` 21 loaded / 0 refused · `pyflakes` no new warnings ·
`bench.py` rows screen unchanged within noise on skin / sonique / phosphor / platinum / neon.
⚠ **One real regression: `lift`'s games and menu screens, 0.48 → ~0.80 ms** (PC). `lift` is the one
skin that puts a `glow` on `raised` AND rounds it, so its rounded glow now does real work where the
square one did not. ~8 ms on the handheld; the screen budget is about 1 ms for the Consoles row,
which is unaffected. The dial is the glow's ring count.

### Deployed to card 1, 2026-09-14

130 files over SSH in one connection (`impl/deploy.py`, using `scripts/console.py`), every one
sha256-verified on both ends, LF-normalised before upload: 5 `.py` (`ui_theme`, `ui_rows`,
`ui_gpage`, `ui_popups`, `rows`), 21 skins, 104 tiles (52 rewritten flat tiles + 52 new
`__acc` masks). `assets/tiles/` on the card: 98 → 150 files. `__pycache__` cleared, and
**`python3 app.py --selftest` passes ON the device**; md5 of every deployed file matches the vault
LF-normalised.

⚠ **`app.py` was deliberately NOT deployed.** Another session was mid-change in it during this run.
The two lines this session added there are cosmetic (a row's focus strip and the titlebar rule's
corners) and nothing depends on them; the card's `app.py` references neither deleted helper. The
card therefore runs the tuning run's `app.py` with this run's everything else.

### UNVERIFIED

**The owner has not had hands on this build.** Every screen was rendered by the PC harness
(`out/shots-final/`, 4 skins x 5 screens) and the selftest passes on the device — which is not the
same as used. Specifically unproven on the console: the console-artwork halo at three rings (the
one setting the owner said to judge on the device), the two-mask pictogram tint, and the frame cost
on `lift`.

### Not fixed, on purpose

- The games-list cursor row draws with the `selected` CARD recipe rather than `row`
  (`ui_gpage.py`). The corners report calls it out, and it is what makes `lift` expensive. It was
  an explicit owner ruling on 2026-09-14 ("the skin's own selected surface"), so changing it is the
  owner's call, not a defect fix. The radius clamp removes its worst symptom.
- Scrollbars (3-4px) and 1px rules stay square — the corners report itself calls them cosmetically
  irrelevant.
- `assets/tiles-pictograms/` (77 files, 340 KB) is still loaded by nothing.


---

## 9. The owner's device test, and the two defects it found (2026-09-14, after § 8)

The owner ran the build on the console and reported: *"some icons, such as light gun, story
adventures, strategy, are using a third color, black (sports too), and wherever that black is, the
borders between it and the other color look weird"*, then *"there are surely other icons with the
same issue"*, then *"use the 2 different icon colors to add some punch.. right now some are using
too little contrast between colors themselves, or between the color of the icon and the theme's
colors"*.

All were real. All are fixed in `rowstack/` and re-deployed.

### Defect 1 — the mask encoded BRIGHTNESS where it had to encode COVERAGE

**Root cause:** `assets/make_tiles.py::write_masks` wrote each pixel's luminance into the mask's RGB
and kept the pixel's original alpha. The contract a mask consumed by a multiply colour-mod must
satisfy is the opposite, and it was already written down in this repo: `make_icons.py` builds the
six metadata icons "plain white so ui_gpage.py can tint them per theme at draw time", and PIL
confirms they are exactly one RGB with 20-56 distinct ALPHA values. White RGB, shape in alpha.

**Two consequences**, and the owner saw both: every anti-aliased edge came out a flat mid-tone at
full opacity instead of a blend (the "weird borders" — this affected ALL 52 tiles, not only the 8);
and the third ink `#171b27` became a solid 12 %-brightness smear.

**The third ink is not a colour.** In the source art it is a detail stroke drawn ON the light shape
— a basketball's seams, a book's text lines, a trigger guard, the bunkers on a golf hill. It now
falls out of the coverage formula at alpha 0, so the card shows through it, which is exactly what
makes it invert with the skin. **8 of the 20 genre tiles use it**, of which the owner spotted 4:
`sports` (16.3 % of its ink), `story-adventures` (6.2), `brawlers` (5.4), `strategy` (5.0),
`simulation` (4.2), `party-quiz` (3.7), `explore` (3.3), `light-gun` (3.3).

All 52 flat tiles were REGENERATED from source (`make_tiles.py`, full run — the first end-to-end
proof that the stale-path fix works), then split by the corrected splitter. Every mask is now one
RGB with 18-169 distinct alphas. Silhouettes were compared against the previous build: identical
everywhere except the 8 tiles above, where the difference is precisely the dark regions becoming
transparent.

### Defect 2 — the second ink was picked on one axis and could not win on the other

**Root cause:** the unset `icon_accent` resolved to `lit_ink(C["accent"], ground, 3.0)`. `accent` is
what most skins fill their SELECTED card with, so the one colour guaranteed to vanish on that card
was the one being chosen — mint dashes on a mint card.

**Three fixes, in the order they were needed** (each found by measuring all 21 skins, not by eye):

1. **Score both jobs.** The accent must be seen on the card AND not read as the primary ink. Score
   every colour in `ACCENT_CANDIDATES` (six roles the skin already owns) on both axes, normalised
   so 1.0 is the threshold in each, and take the best of the two worst cases. Deliberately the most
   DISTINCT readable colour, never the most saturated: the accent runs to 59 % of the pixels on
   `collection-gem`, and maximising vividness there turns a pictogram into a blob beside a
   photograph of a real console.
2. **Score the colour that will actually be DRAWN, not the token.** Scoring the raw token first
   picked two IDENTICAL inks on `platinum` and `lcd` — the readability pull had landed the winner
   exactly on the primary ink, and nothing noticed.
3. **`readable()` gained `toward=`.** It only ever pulled toward `fg`. On a skin whose palette sits
   on the same side of the scale as its card — `platinum`, `lcd`, `silver`, all dark palettes built
   for a light page, all with a dark selected card — that walked every candidate further INTO the
   ground, so `lit_ink` gave up and returned the primary ink.
4. **`_seen_on`: a filled pictogram is not text.** Text needs lightness contrast because a
   letterform is thin; a shape the size of a card is equally well served by being a different
   COLOUR. Either axis qualifies — 3:1 luminance, or 100 redmean (twice the glyph bar, because this
   is a fill not a mark) — and the score is the better of the two. Without it the rule collapsed on
   `sonique`, whose selected card is a vivid mint nothing in its palette can out-contrast: both inks
   were dragged to near-black and read as one colour. The validator uses the same rule for a
   hand-set `icon_accent`, so a skin is never refused for looking exactly like the default.

**Result, measured across all 21 skins:** every one now has a second ink that is both seen on its
card and clearly not the first. Visual proof: `out/shots-final/marks-across-skins.png` — six
accent-heavy collection marks on six skins.

`icon_inks` is cached per skin (cleared by `set_theme`); the six-candidate search ran once per card
per frame before that.

### Measured after the fix

`app.py --selftest` OK on PC **and on the device** · `skins.py --check` 21 loaded / 0 refused ·
no new lint · every deployed file md5-matches the vault LF-normalised.
`bench.py`: the Consoles carousel is unchanged (0.20-0.35 ms). ⚠ **The modal/menu screens on the
two glow-heavy skins roughly doubled** — `lift` 0.46 → ~1.03 ms, `sonique` 0.63 → ~0.93 ms — which
is the rounded glow doing real work on a large panel. ~10 ms on the handheld for a screen that is an
overlay, not a scrolling list. Still the owner's call whether to trade it back.

⚠ This section's changes were applied directly rather than through a numbered script, so `impl/`
covers § 8 only; the code in `rowstack/` is the record for § 9.


### Defect 3 — the two masks left a gap exactly where they met

Owner, after the coverage fix had shipped: *"where the theme's orange touches the white, there is a
weird serrated black line? very thin, but its there... surely also in other icons"*. **36 of the 52
tiles**, down to 36/255 total coverage on `genre-explore`.

**Root cause:** `write_masks` classified each pixel into whichever ink it was NEARER, then measured
its coverage against `_D` — "how far is this from nothing?". That is right for a pixel on the
shape's outer edge and wrong for a pixel on a boundary BETWEEN the two inks, which is not fading at
all. A halfway blend landed at 0.92 in one mask and 0.0 in the other, so 8 % of the card leaked
through; the nearest-ink test flips along a curve, which is the "serrated" part.

**Fix:** `_unmix` solves each pixel for how much of each reference colour it holds
(`wI*I + wA*A + wD*D`, weights summing to 1, least squares over the three channels). Ink alpha is
`a*wI`, accent alpha `a*wA`, so the pair sums to the source alpha. Verified at all four corners: a
50/50 blend now returns (0.5, 0.5) summing to 1.0 instead of 0.92.

**The contract, now written down:** the two masks together must reproduce the SOURCE tile's own
alpha. Measured that way, only 9 of 52 tiles differ at all and every one is intentional — the 8 with
see-through detail strokes, plus `genre-compilation-misc`, whose artwork carries a dimmed fourth
tone the unmixer correctly renders as ink at 81 %.

⚠ **The two mask faults mask each other**, which is why the second build looked right everywhere the
first looked wrong: brightness-in-RGB keeps every boundary opaque with the wrong tone;
coverage-with-classification gets the tone right and leaks.

⚠ A detector that looked for "partial coverage wedged between both inks" reported 17 tiles still
broken AFTER the fix. All false positives — the shape's own outline runs along an ink boundary often
enough to make that test lie. Compare against the source alpha instead.

Dead after the change and removed in it: `_lum` and the `li, la, ld` / `d` locals the classification
used. Entry: `areas/gaming/vintage/r36h/memory/20260914-i-the-two-ink-masks-left-a-gap-where-they-met.md`.
