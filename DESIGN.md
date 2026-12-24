# Row Stack — the look: what it is, where it came from, and every ruling behind it

This file is the design record for the 2026-09-14 look pass. `SPEC.md` is the contract (what the
program does, what is deployed, how to deploy it); this is **why it looks the way it does**. Read
it before changing anything visual, and add to it when the owner rules on something new.

**Making a NEW skin? `SKINS.md` in this folder is the complete how-to** — the schema, what every
value draws, the quality bar, the verification loop, the traps, and the dispatch protocol for
building several at once. This file is the why; that one is the how.

The machine sets the rules: **640×480 on a 3.5" panel, no pointer, a gamepad, Python 3.7 + PySDL2,
SDL_ttf 2.0.14.** No blur, no rounded-rectangle primitive, no font resizing after open, no shaders.
Everything below is rectangles, text and PNG blits — that constraint is not a limitation to work
around, it is the grammar.

---

## 1. The system: one chassis, many skins

**Owner ruling 2026-09-14:** the look is a **Winamp-style skinnable player**. The program owns the
GEOMETRY; a skin owns the APPEARANCE. A bad skin can only ever look wrong, never work wrong.

| The program owns | A skin owns |
|---|---|
| Where every box is, how navigation works, what the rows contain | Colour, typeface, and how a box is DRAWN |

A skin is one JSON file in `skins/`. Drop one on the card, it appears in the picker; delete it, it
is gone. No code change, no registry, no versioning. It carries three things, all optional:

| Block | What it sets |
|---|---|
| `colors` | The 16 colour ROLES (`bg`, `surface`, `fg`, `muted`, `line`, `accent`, `tag`, `ok`, `drop`, `outline`, `gloss`, `scrim`, `icon_blue`, `icon_pink`, `list_ink`, `plate`) and `bands`, the five-colour rainbow. ⚠ `list_ink` is the games list's own ink — the list is a readout in its own well, and Skin inks it green like the prototype. It defaults to THAT SKIN's `fg`, never the baseline's, or a light skin would print white on white |
| `font` | A `.ttf`/`.otf` in `skins/fonts/` — the whole app's typeface |
| `type` | `shadow: [role, dx, dy]` — a 1px ghost under DISPLAY text: embossed (dark, down-right) or engraved into metal (light, straight down); `glow: [role, reach]` — a bloom BEHIND the letter, which is the only way to say lit lettering. Never under 16px body text |
| `surfaces` | Per surface role, HOW a box is drawn: `fill` (solid / gradient / gloss / striped[+grain] / none), `edge` (none / bevel / ring / glow / **inner** / cap / underline, or a LIST), `radius` (one number or four corners). A rounded box is CLIPPED, so every edge follows its curve |

**Eight surface roles carry the whole look:** `chassis` (the titlebar), `raised` (a card, a panel),
`inset` (a well — the art, the games list, the picture), `selected` (the CARD under the cursor),
`row` (every highlighted row — settings, menu, picker, games list), `tab` / `tab_on` (the maker
tabs, unpressed and live) and `panel_title` (a modal's title band). The last four were added
2026-09-14 because nine agents each hit the same walls: the tabs could not be shaped without
moving the cards, a highlighted row could not be shaped at all, one `selected` recipe had to
light both an 18px row and a 324px card, and the titlebar and the modal band wanted opposite
corners. Anything a skin leaves out falls back to the baseline, so the smallest valid skin is
one colour.

⚠ **Every colour in a recipe is a ROLE NAME, never a literal** — that is what makes a skin's palette
drive its shapes. A recipe needing a colour the palette does not have means the palette needs a new
role, agreed with the owner, not a hex code smuggled into a recipe.

**The gate:** a skin whose contrast fails the WCAG floors is DROPPED at startup with its reason in
`ui_theme.SKIN_PROBLEMS` — never shipped to the screen. `python3 skins.py --check` prints the
verdict per skin on the PC (it needs the app's SDL environment, so it does not run bare on the
device).

## 2. Where the look came from

- **Thirteen directions** were built as a navigable HTML prototype, A–M, each a different material
  world: lifted tiles, objects on a shelf, a Winamp chassis, black glass, brushed aluminium, wood,
  carbon, candy plastic, an organic shell, a green CRT, chrome, stencilled field kit, neon tubes.
  Prototype: https://claude.ai/code/artifact/a4431c1f-3529-4a9b-a48b-92a35afbf66d
- **The owner kept C, D, E, H, I, J, L, M**, then asked for A and B as well — ten skins SHIPPED on 2026-09-14:
  `skin` (Winamp classic), `glass`, `brushed`, `candy`, `sonique`, `phosphor`, `stencil`, `neon`,
  `lift`, `cartridge`. (Three of those ten — `brushed`, `candy` and `lift` — have since been deleted;
  the live set is 11, § 8.) The six themes that existed before (party, sober, bench, neogeo,
  vector-phosphor, nightlight) were DELETED on the owner's ruling.
- **The other eleven came from real Winamp skins the owner picked** at the Winamp Skin Museum, each
  direction derived from the palette measured off that skin's screenshot — § 8 carries the mapping,
  the method and the museum's API.
- **The console art is the device's own theme art.** The owner rejected drawn illustrations —
  "can we use real pics of the consoles, like the current theme I use does?" — so 440 images were
  pulled off the card (EpicNoir) into `../bulk/theme-art/`, and
  `assets/make_tiles_from_theme.py` builds `assets/tiles/console-*.png` from them.
- ⚠ **That theme's collection and genre art does NOT work here**: its `auto-favorites`,
  `auto-lastplayed`, `custom-collections` and genre pictures are dark embossed plates meant for its
  own chrome, nearly invisible on a card, and its genre choices are idiosyncratic (its "action" is
  a walkie-talkie, its "puzzle" a padlock). Checked 2026-09-14; do not try again.

## 3. What the chassis draws, and why

| Part | Rule |
|---|---|
| **Titlebar** | The skin's `chassis` surface. Carries the wordmark, the screen title and the status marks (attention ✱, battery, Wi-Fi) — nothing else. ⚠ **Since 2026-09-15 the title is CENTRED ON THE SCREEN** (owner ruling D7), clamped so it can never run under the wordmark or the marks, and the **maker · name crumb is GONE** (R5.1): the highlighted card already prints its own name and the tab strip already carries the maker, so the crumb was a third copy — the ROW's name is the one thing on that screen named nowhere else. One header design in the whole program (D8): no screen puts two parts in its title |
| **Wordmark** | DRAWN, not a bitmap: "ROW STACK" in the skin's typeface, one band colour per letter, each `calm()`ed and then `readable()`d against the titlebar. There is no logo PNG any more |
| **The tab strip** | Chassis buttons: `raised`, with the live one pressed IN (`inset`) and lit in `tag`. ⚠ **Since 2026-09-14 it draws on ALL FOUR rows, not only Consoles** (owner ruling). Consoles groups its cards into the 10 MAKER tabs (`rows.maker_groups`); Genres, Collections and System have no `maker` field, so each entry gets its OWN tab (`rows.entry_tabs`) — 20, 5-plus-however-many-custom-collections, and 6 buttons. None of them fits the 608 px between the margins — the 10 maker labels alone measure ~818 px by the investigation's own estimate — so the strip is a SLIDING WINDOW: it scrolls to keep the live tab ~160 px from the left edge and culls everything off screen. Labels are never shrunk. The static caption line that used to sit there on the other three rows ("Every game, sorted by the genre standard", "Your lists", …) is DELETED — once every row has the strip that branch was unreachable. ⚠ L1/R1 still jump by MAKER on the Consoles row only: on the other three the strip is a readout that follows the cursor, with no jump key of its own |
| **Cards** | 260×324 in a slot 274 wide. The art sits in a WELL (`inset`) sunk into the card |
| **Card text** | Name centred (up to 2 lines), a dim descriptor line, then the count on ITS OWN line in `tag`. Same three blocks in every row, at the same heights — a card with fewer facts stops early, it never moves its name up |
| **One card, four rows** | ⚠ **Since 2026-09-14 (owner ruling) there is no type-led card.** Every row draws the SAME card: a picture in the same well, the name under it at `SIZE_ROW`, the count under that in `tag`. What differs is only how many of those blocks a row has — Consoles name + year + count, Genres and Collections name + count, System name alone ("the number of items and settings dont work here"). Collections and System used to draw their name at `SIZE_CARD` in place of a picture; both have real pictures now (`section-*.png`, `collection-*.png`, drawn by `assets/make_tiles.py` in the genre pictograms' own two-colour idiom) |
| **Collection marks** | A custom collection wears one of 20 pictures the owner picks (`rows.COLLECTION_ICONS`), kept per collection in `prefs.json` (`coll_icons`) — never in `custom-<name>.cfg`, which is EmulationStation's and holds one game path per line. None of the 20 repeats a genre pictogram or one of the three built-in collection marks: the star is Favorites', the clock Last played's and the grid All games' (owner: "star is already taken by favorites"). An unknown key falls back to the default mark, so a build that drops an icon never draws a hole |
| **Managing collections** | ⚠ **Since 2026-09-16 (owner ruling D49) there are NO action buttons anywhere in the program.** **Manage collections** is an ORDINARY card, the last on the Collections row — same picture well, same name, same line under it as every other card, wearing `collection-manage.png`. Everything you do to a collection is behind it: **Add collection** is the FIRST row of the menu it opens (it was the separate *New collection* button), and renaming, re-picturing and removing are rows of the editor a name opens. ⚠ **D49 REVERSES the owner's own "see both at the same time" ruling of 2026-09-14**, which made *New* and *Manage* two thirds-size buttons SHARING ONE SLOT, stacked one above the other and ringed in `ok` green / `tag`. That shared slot is precisely what made LEFT and RIGHT move the highlight UP and DOWN on this row alone; ending it is the point of the reversal, and the owner accepted that making a collection now takes three presses instead of two. The stacking code (`slot_map`, `_draw_action_tile`, `_action_sign`, `ACTION_GAP`) is deleted — do not rebuild it believing you are honouring 2026-09-14. ⚠ The menu opens even with no collections of your own, showing Add collection plus a line where the names would be: it is the only way to make a first one ⚠ **Since 2026-09-16 (owner ruling D50) that card HAS NO BOX IN EITHER STATE.** No face, no edge, no corner radius and no wash, cursor on it or not — its picture, its name and its "Name, picture, remove" line sit straight on the page, in the same slot, at the same size and place as any other card. Not being a card is the cue. **Selection is carried ON THE ICON AND ITS LETTERING:** under the cursor the picture's own silhouette wears a **crisp, opaque OUTLINE** in **the very colour this skin paints around a SELECTED card**, and the name and the line under it take that same ink. ⚠⚠ **THAT OUTLINE IS A DIFFERENT PRIMITIVE FROM THE ARTWORK HALO AND MUST STAY ONE.** `blit_outline` (`ui_theme.py`) is a hard-edged sticker outline: the picture's SILHOUETTE MASK, copied at every offset inside a disc of `CUE_OUTLINE_PX` = 3 pixels, each copy at FULL alpha. `blit_halo` — what console artwork wears — is a SHADOW: a falling alpha ramp ending near 8%. **The cue was painted with the shadow for three rounds and the owner could not see it on the device in any of them**, because a gradient cannot be made into a border by any choice of reach or colour: *"try glass — you see nothing. Neon — very small border... phosphor — almost no border, no border actually. Cobalt — no border. Skin — no border. In skin the borders of the cards are YELLOW, and I see no yellow around the icon when I select it."* Each of those three rounds tuned a NUMBER (the colour, then the spread) and each passed its own checks. The fourth changed the primitive. ⚠ **The outline is drawn from `ui_rows.tile_mask(stem)`, never from the picture:** a colour-mod MULTIPLIES, so tinting real artwork gives colour × artwork and the pictures' own edges are dark — the first v4 attempt did exactly that and drew a muddy brown-magenta rim where filament's magenta belonged. The mask is solid white with a THRESHOLDED alpha (everything ≥ 25% opaque becomes fully opaque), so white × colour is the colour, exactly, and the rim cannot go soft again. The colour alone comes from `selected_cue()` in `ui_theme.py`, which returns a role. ⚠ **THE COLOUR IS NOT "the selected EDGE"** — that rule shipped for one day (as `selected_edge_role()`, now deleted) and the owner falsified it on the device: *"in the light screens such as jade and enamel the border on the selected card remains black, almost unchanged, but the CARD COLOUR itself changes... in jade, if we follow the border pattern the glow would be black — it should be green."* Neither channel is universally right: **jade** signals selection in its FILL (`ok`, green) while its edge glow stays the same near-black `outline` the unselected card already wore, and **neon** signals it in its EDGE (`accent`, pink) while its fill goes to a near-black `plate`. So the rule is **FOLLOW WHAT CHANGES**: collect every role the `selected` recipe paints with (both roles of a gradient, plus every edge entry), drop every role the `raised` recipe already paints with, and of what is left take the one that reads best against the **page** — the ground this halo is actually drawn on, since the card it would have sat on is not drawn. A skin that expresses no change at all falls back to `tag`. It was `tag` until 2026-09-16 and `tag` is a DIFFERENT role from the card edge on most skins: on neon the boxes are `accent` (#FF3CC8, pink) while `tag` is #8FEBFF (pale cyan), so the owner saw a cyan icon in a row of pink boxes and asked for "the same highlight that you put around the boxes of the collections". The name and sub-line deliberately follow the halo — they are ONE cue, and splitting the inks would say they mean different things. **Where the outline lands per skin (role · drawn hex · measured contrast of the painted pixels against the page), all eleven skins rendered and sampled 2026-09-16:** jade `ok` #104B2E · 4.94:1 — the green the owner asked for; neon `accent` #FF3CC8 · 6.49:1; enamel `tag` #6B4A05 · 5.76:1; cartridge `tag` #F7C25C · 11.42:1; cobalt `tag` #F5E7C6 · 15.15:1; glass `outline` #8FE0FF · 13.72:1; phosphor `outline` #D9FFE4 · 19.37:1; sonique `accent` #2FD8BE · 10.38:1; skin `tag` #E0A82E · 8.01:1 — the yellow the owner named; stencil `tag` #EDAE30 · 8.98:1; filament `plate` #F53BD9 · 5.39:1. Every one of the 1,600 pixels the outline paints is that single solid colour — 100% of them at or above 4.5:1 — which is the whole difference from the three soft rounds, where the same measurement found 1.05–2.39:1 typical and under 9% of the pixels above the bar. Measured by rendering each frame twice, once with the outline primitive disabled, and taking the pixels that differ (`archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-halo-v4/render.py`). ⚠ **A gradient contributes BOTH its roles and the contrast test picks between them.** That is what enamel needs: its selected face is `gradient accent → tag`, and the loud gold `accent` (#F9D35F) sits at only 1.35:1 on enamel's light-grey page — drawable only by walking it dark — while the gradient's own other end `tag` (#6B4A05) is that same gold already dark enough to read. Both arrive at nearly the same colour (#68562D walked vs #6B4A05 taken), so the rule takes the one needing no walking. ⚠ **THE PAINT FAILED SEPARATELY FROM THE COLOUR, AND IT FAILED THREE TIMES.** The colour was fixed on the morning of 2026-09-16; the owner still reported the cue invisible that evening, and again after the spread was widened, and again after it was floored. What was wrong was never the number: `blit_halo` ends at ~8% opacity by design, and at that opacity there is nothing on a 3.5" panel. The answer is opacity and a hard edge, not reach — three solid pixels beat seven soft ones. The knob that tuned the soft spread (`HALO_REACH_FLOOR`, and `selected_cue`'s second return value) is DELETED; do not reintroduce a reach, a ramp or a glow in place of the outline. ⚠ **The skin's own declared edge WIDTH is deliberately not read either.** Four skins (enamel, filament, skin, stencil) mark selection with a flat 1px ring, and a 1px cue on a silhouette is what the owner called "almost can't see it": a ring reads because it runs unbroken around a card's whole perimeter, and a silhouette has no perimeter to trade on, so it gets its own weight — `CUE_OUTLINE_PX`, the same 3 on every skin. A soft glow OUTSIDE the crisp outline is permitted if it ever helps; the crisp outline is the requirement. The outline, the name and the sub-line are ONE cue: away from the cursor all three are `muted` and the picture dims to the half strength every unselected card's picture has. ONE ink drives all three (`float_ink` in `_draw_tile`), through the contrast helpers against the **page** (`C["bg"]`) — never a raw token, so each of the eleven skins supplies its own (R6.1). ⚠ **`muted` at rest, NEVER the plain contrasting ink `ink_on(page)`:** `lit_ink` walks an accent that does not read on the page toward the foreground until it clears 4.5:1, and on cobalt and neon it lands on very nearly the same near-white that plain ink already is — measured 1.05:1 and 1.10:1 between the two states, i.e. the same colour twice. Against `muted` the accent survives as itself on all eleven skins. **Measured 2026-09-16, accent vs muted on the page, all eleven skins:** luminance 1.08–2.01 and redmean hue distance 86–336 (the just-noticeable bar for this metric is ~25). Hue carries it on most skins; the quietest for ink alone are sonique 1.08/140, stencil 1.10/179, **jade 1.12/86 (the owner's live skin)** and enamel 1.19/108 — which is exactly why the artwork-strength axis is part of the cue and not decoration: 255 vs 128 alpha is the same difference on every skin. The accent clears 5.17–15.15 against the page and the muted ink 5.81–10.13, so both states are readable everywhere. ⚠ **A BOX IN ANY STATE IS REJECTED — twice, by the owner, on the device, and it is not to be reintroduced under another name:** no ring around the CARD, no rectangular outline, no underline bar, no plate behind the text. (This says nothing against the SILHOUETTE outline above — that one follows the picture's shape and is the owner's own instruction, "you can highlight the icon, something, but no box". What is banned is any shape that traces the card's rectangle.) (1) A 2px `tag` ring: several skins already ring their own cards — jade's `raised` and `selected` recipes both carry `["ring", "line", 1]` — so a second ring reads as one more card edge, and on jade's dark-green selected card the skin's `tag` is a dark brown that `lit_ink` correctly falls back off, leaving the ring in a plain light ink indistinguishable from the edge already there. Owner: "in the collections I still see the whole card, **not just the icon**". (2) An INVERTED box — no box at rest, the full `selected` surface under the cursor — built and rejected the same day: *"It's not only no box at rest, it's no box ALWAYS. When it's selected, I don't know, you can highlight the icon, something, but no box."* An always-floating card with NO selection cue at all was rejected before both, because the cursor went invisible on it (only ~11 % size separated the states); the halo, the accent lettering and the artwork strength are what answer that. There is no setting and no variant switch: one cue, decided by `card_floats(item)` in `ui_rows.py` — a predicate on the card, NOT on selection — and proved in that module's selftest, which runs the real `_draw_tile` against a recorder and asserts this card lays down no surface and no wash in either state, that ordinary collection cards lay down both, that the OUTLINE changes colour under the cursor, that the selected outline IS `lit_ink(C[selected_cue()], page)` — the colour this skin changes to when a card is selected — that it is drawn OPAQUE (alpha 255) and at least 2 pixels thick so a future softening fails loudly, that it is drawn from the silhouette MASK and not from the picture, that an ordinary boxed card still gets the soft `blit_halo` shade and is never outlined, and that the artwork dims at rest. Renders: `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-halo-v4/` — **ALL ELEVEN live skins × both cursor states, plus the measurement.** ⚠ Render all eleven, always: the three earlier rounds rendered five, and three of the skins the owner then failed on the device (glass, phosphor, skin) had never been rendered at all. That is how each round passed its own check. The earlier rounds' frames stay at `gaps/manage-nobox/`, `gaps/manage-halo-match/` and `gaps/manage-halo-v3/` as the record of what soft looked like. Earlier alternatives — tinting the name (`ink`), the `inset` card face (`face`), a pure spacing gap (`gap`), the always-floating card (`float`), the ring and the inverted box — were rendered and REJECTED; their code is deleted and they are NOT available. Those renders are kept as the record: `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-cue/` and `gaps/manage-ring-v2/` |
| **Games page** | Two grounds, never one field with a line down it: the list in an `inset` panel, the detail in a `raised` one, the picture sunk into the detail half |
| **Bottom strip** | 18px, no fill, no rule — just the position counter ("3 / 54") |
| **Loading screen** | ⚠ **Since 2026-09-16 (owner ruling) it shows ONE thing: a cassette tape, face on, centred on the page, its reels turning — and nothing else.** No panel, no ring of moving squares, no caption, no progress bar, no header. He chose this from four options — *"just the spinning cassette"* — and on the ring: *"I didn't quite love the squares around it… I don't like it."* The ring existed only to say something was happening; the reels say it now. He was told removing the panel decides the caption's and the bar's fate and chose to lose both — `draw_loading` still ACCEPTS its caption and fraction and draws neither. **This reverses R8.1, R8.2 and R8.4 of `docs/cosmetics-requirements.md` § 8, which are VOID as built**; R8.3's hourglass is void too — the owner could not place it: *"resembles a much older age, much older than what we want to resemble"*, sand in glass predating the cartridge era, the same period rule that killed the Wi-Fi router icon. **The spin is PRE-RENDERED**, 12 cells of 232×154 in 4 columns (`assets/ui-tape-spin.png`, built by `icons/icons.py spin tape`), played one per `LOADING_FRAME_MS` — 90 ms, the value the owner previewed and approved, ~1.1 s per turn. Each cell is blitted at its native size: nothing is resampled and nothing is rotated by code — this renderer cannot rotate a texture, and the cassette must read face on. ⚠ Rebuild the sheet at another geometry and `ui_theme.py`'s self-check fails on purpose |
| **Screen saver** | Reached from the Start menu, never from an idle timer — there is none. The whole screen is filled black, no header and no text: a dark panel is the point. The unicorn ALREADY on `assets/loading.png` drifts across it on two triangle waves of 37 s and 53 s, so the path does not retrace; it is blitted from a sub-rect (`SAVER_SPRITE`) at its own size — never scaled — and one translucent black rect sinks it into the screen. On this screen (the Picture show) Select alone ends it, and `go_back()` restores the screen underneath untouched; Left and Right step through its pictures (nothing when none is installed); every other button does nothing. Until 2026-12-24 any button ended it. Separate from this screen: when idle has switched the backlight off, the first press only wakes the panel and does nothing else. No new asset: the owner's "do not over engineer" applies here as much as to skins. ⚠ **Every frame of that sheet is a white "LOADING" card** — caption, unicorn, progress bar — so a plain crop leaves a grey plate floating on black. The saver therefore keeps its OWN copy of the sheet with the card's background colour keyed out (`SDL_SetColorKey` before the texture is made, the key read from the sprite's own top-left pixel, never hard-coded), built on the FIRST saver frame and never at launch (`saver_sheet`), falling back to the plain sheet if keying fails. **What it looks like, LOOKED at rather than assumed** (`archives/gaming-records/rowstack-build/rowstack-tune-20260914/out/shot-screensaver.png`, PC render): the white card is gone, and the unicorn draws WHOLE — no holes where a body pixel matched the card's colour, which was the risk of keying — muted by the dim rect against a fully black screen, its drawn speed-lines reading as part of the figure. ⚠ Whether it is bright enough on the handheld's own 3.5" panel is UNVERIFIED, the same open question every skin carries; only the owner's eyes on the device settle that. ⚠ Regenerate the sheet with `assets/make_assets.py` and both `SAVER_SPRITE` and the key colour must be re-measured |
| **Marks** | Anything that MUST always appear is DRAWN from rects, never set as a glyph: the battery, the Wi-Fi bars, the + and − buttons, and the favourite star. ⚠ Most of the ten typefaces carry no ★, ✗ or ◆ — the star drew as an empty box until 2026-09-14 |
| **Tags** | A tagged game is flagged IN THE LIST, in front of its name, where the eye scans: a drawn X for `delete`, a diamond for the other five, in that tag's colour — the same place and the same size as the favourite star. In the detail column the tag is a quiet badge above the console one. ⚠ The first answer to "make delete more apparent" was a full-width red badge in the detail; the owner rejected it as too much, and he was right — apparent means visible WHILE SCANNING, not loud once you have arrived |

**Colour discipline.** Every band colour is pulled a fifth of the way toward its own grey before it
is drawn (`ui_theme.calm`) — the owner kept the fun and asked for less shout. A band drawn as text
also passes through `readable()`, which pulls it toward the foreground until it clears 3:1 on its
ground; Phosphor's darkest greens vanished on its own header without it.

**Contrast discipline.** Text on a filled row NEVER takes a bare `fg`: it takes `ink_on(ground)` /
`row_ink(active, base)`, which picks whichever of foreground and background actually contrasts.

## 4. The input map (2026-09-14)

| Button | Does |
|---|---|
| **Start** | The Row Stack menu: exit, **screen saver**, set each stick's hotkey, and the controls of the screen underneath. Keeps its own job on the health run, the delete confirmation and the keyboard. It is now the ONLY way out of the program |
| **Select** | NOTHING. It used to exit; the owner had it stop |
| **B** | Back, everywhere — and since 2026-09-14 it also CANCELS long-running work: a running Health scan stops at the next progress tick and writes nothing at all, and a running fix round stops at its next SAFE point, never mid-gamelist. ⚠ The DELETE round is not cancellable yet. On the keyboard B still erases one character, which is why that screen got its own `EXIT` key |
| ~~**Start + Select**~~ | **DELETED 2026-09-14 (owner ruling), and it must not come back.** It had been the documented backstop that "leaves from any screen, including mid-scan". Both halves of that were wrong. It was never ONE press: the check fired on whichever button landed SECOND, so the FIRST one ran its screen's ordinary Start action on the way out — on the health checklist that started a real scan, on a tick-list it jumped to the confirm screen, and on the keyboard it COMMITTED the typed value to `collections-pending.json`, which the launcher then applied at the next start. That is what "it exits in a different way" was. And it never stopped a scan either: the input pump drained keys during a run but dispatched none, so nothing did |
| **L3 / R3** | The owner's hotkeys: one press applies a tag, Favorites, or a collection to the game under the cursor, and again undoes it. Set from the Start menu, stored in `prefs.json` |

## 5. Errors made here, and the corrections

Written down because each one cost real time and each has a general shape.

| What went wrong | The cause, and the fix |
|---|---|
| Light skins were unreadable (Brushed rendered text at 1.55:1) | `ink_on()` said "whichever contrasts better" but used `_luma(bg) > 140 -> C["bg"]`, which assumes `bg` is the darker token — true of all six old themes, false of any light skin. Now it compares the two actual ratios (`pick_ink`) |
| The same colour-on-colour bug, four more times | The selected maker tab, the remove-collection list, the settings list and its right-hand value each drew `fg` on an `accent` fill. ⚠ The rule is in ONE place (`ui_gpage.row_ink`); every new highlighted row must use it |
| "Themes" said "0 items" and had no picture | Its rows are built at runtime, and nothing built them before the card was drawn; its tile was still named `section-look.png` after the section was renamed. Both fixed at the cause |
| The console pictures looked harsh | 300×200 art drawn at ~half size with SDL's default NEAREST scaling. `SDL_HINT_RENDER_SCALE_QUALITY=linear`, set BEFORE the renderer exists |
| Consoles sat off-centre in their cards | The art was fitted to each source CANVAS, and those renders carry uneven drop shadows. Trim to `im.getbbox()` first |
| Pictograms looked soft beside the consoles | They were 150×100 being blown up 1.6×. Regenerated at 300×200 — and `make_tiles.py` now REFUSES to write `console-*.png`, which one run of it would have overwritten with the old silhouettes |
| A deploy destroyed the carousel entry | `rm -rf` of the app folder took `menu/` with it, and an empty ES system launches nothing and logs nothing. ⚠ NEVER `rm -rf` the app folder — see `SPEC.md § Deploy` |
| A 32 MB scan cache shipped in a deploy | `index.json` is written by any local `--shot` run. The deploy builder excludes it and asserts it is absent |
| Heredocs ate backslashes, four times, once corrupting `ui_theme.py` | Write the patch as a FILE with the Write tool and run it; never send a script containing backslashes through a shell heredoc (`.artifacts/tooling-caveats.md`) |
| The interface became unusable on the device after the rounded-corner work | TWO causes, both measured. (1) Making an edge follow a curve, I drew EVERY box row by row — 324 Python iterations for a card — even when the box had no corners and the old code was one `fill`; `inner` was 4 rings × 324 rows ≈ 4,000 rectangles per card. Only the corner ZONES are drawn per row now. (2) `fill()` went through PySDL2's `renderer.fill()`, which builds a Color, validates every channel and sanitises the rect per call (83,000 channel checks per 30 frames); it calls `SDL_SetRenderDrawColor` + `SDL_RenderFillRect` directly now. 23.8 → 1.41 ms for `skin`, 113 → 1.20 ms for `neon`, with the picture unchanged to within 6 levels of 255 on gradient bands |
| An index-based edit duplicated half of `ui_theme.py` | The anchor matched inside a comment. Anchor on a unique, code-bearing string and assert the result parses |
| The app painted the whole screen ~60×/s forever, idle or not (2026-09-14) | There was no dirty flag anywhere in the program: `draw()` ran unconditionally on every pass of the main loop. Now `self.dirty` gates it, armed in four places and cleared in one. ⚠ The trap it creates is in `SPEC.md` item 12 — anything that moves on its own must arm the flag itself |
| Every frame re-measured text that had not changed (2026-09-14) | The ellipsis trim dropped ONE character and re-measured the WHOLE string, over and over, per frame, for names that never change: **92 µs mean per real ROM name at the games list's 176 px** (5 names, 4.6–203 µs), **×20 rows = 1.84 ms/frame on the PC ≈ 18 ms on the device**, the single biggest per-frame cost ever found here. Memoised on `(text, size, width)` and turned into a binary search: **145.4 → 28.2 µs cold, 0.1 µs cached; 20 rows 2.91 → ~0.00 ms/frame**. The same class, all now cached: the description word-wrap (~260 µs/frame PC ≈ 2.6 ms device), the 9-letter wordmark's colours and width (33 µs ≈ 0.33 ms), the tab strip's 10 label measures (40 µs ≈ 0.4 ms), and the row track's O(n²) slot count over 46 consoles (35 µs ≈ 0.35 ms). ⚠ All five caches hang off `clear_text_cache()` or a key carrying `FONT["path"]`, because a skin swap changes the typeface and every measurement with it. ⚠ **The row-track cache is GONE since 2026-09-16 (D49)** — it existed only to precompute the shared action-card slot; with one card per slot the position is `index × (width + gap)` and there is nothing left to cache. FOUR caches remain; the measurement stands as the record of why the others exist |
| A whole extension package was imported for four names (2026-09-14) | `import sdl2.ext` dragged in numpy, urllib, http.client, email, zipfile and tarfile for `init`, `Window`, `Renderer` and `quit`. Two ~14-line local wrappers replace it: **125 ms of import time removed, PC-measured** (198 ms against 54 ms for bare `sdl2`); est. ~1.4 s on the device, UNVERIFIED there |
| A 70 KB asset was decoded on every launch and drawn nowhere (2026-09-14) | `ASSETS` still named `hero.png`; `blit()` has exactly one call site in the program and it is the unicorn. Dropped from the tuple. ⚠ Check the call site, not the list, before adding an asset |
| Half the index was text the home screen never reads (2026-09-14) | Scraped descriptions travelled inside `index.json` — **9.7 M characters, 48.2 % of the file** — through every startup read AND every rewrite, and EmulationStation touches a gamelist every time a game is played, so that rewrite is the COMMON launch. They live in `descs.json` beside the index now (`SPEC.md` § Games page data) |
| The first of the header's five colour bands never drew (2026-09-14) | `y0 = y + h*i//n` floor-divided band 0 to a height of zero. `divmod` now shares the remainder out, so the heights sum exactly. ⚠ A 4 px strip still cannot show 5 colours — one band is necessarily absent; what is fixed is that it is no longer ALWAYS band 0 |

**What the tab strip costs per frame, and how it was checked (2026-09-14).** The precedent above is
exactly why the owner's "put the strip on every row" ask was NOT built as per-frame work: the label
list — each label, its x and its width — is built ONCE per `(row contents, row, skin typeface)` and
cached (`ui_rows._tab_positions`), so a frame pays one dict lookup plus the draw of the ~8 buttons
that survive culling, on any row. The measuring it replaced cost **40 µs/frame on the PC (≈ 0.4 ms
device)** on the Consoles row alone.

**The Consoles row did not regress**: `bench.py` after the change reads **0.93 ms (`skin`) /
0.95 ms (`neon`)** against **1.01 / 1.04 ms** measured on a clean-HEAD worktree, same machine, same
session; a later seat re-benched 0.98 / 0.95 ms after its own wave. ⚠ **The 0.28–0.41 ms figure in
§ 8 did not reproduce on the machine this run used** — clean HEAD there was already 1.01/1.04 ms,
so that number is machine-specific and is NOT a baseline to compare against. Always bench a
clean-HEAD worktree on the same machine in the same session and compare against that.
⚠ **The strip on Genres, Collections and System has NO per-frame number at all** — `bench.bench()`
calls `enter_rows()`, which hard-resets the cursor to row 2, so only the Consoles row is ever
benched. All four rows were driven through the real `App` under two skins for CORRECTNESS, which is
not a timing. What would verify it: a bench case that sets `row` before timing.

## 6. Owner corrections that changed the design

These are rulings, not preferences — each one reversed something that had been built.

1. **"I don't mean colours"** — a look must change SHAPE and TYPE, not only palette. That is what the
   surface recipes and per-skin fonts exist for.
2. **"Do not over engineer"** — no skin editor, no per-element overrides, no inheritance, no
   marketplace, no migration scheme. A skin is a text file; a bad one falls back.
3. **The footer band** was left empty after its hint was removed: "either you put other info there
   or you remove it". Removed; the counter moved down into the freed strip.
4. **Select must exit** (it had been re-bound to the controls menu, stranding the owner) — and
   later, **Select must stop exiting** once Start carried a menu with Exit in it.
5. **"What are the most marking features of each console?"** — art depicts the machine's own
   marking feature, and in the end the device's own theme photographs.
6. **Everything centred**, in every row, and the count on its own line. The row also WRAPS on
   screen: the last card sits left of the first.
7. **The stack does not wrap.** Up and Down stop at Genres and at System (this reverses the
   round-2 "every carousel wraps, vertical included" ruling). A row is a ring of cards; the stack is
   a short list with two ends, and rolling round it made the owner lose his place. `clamp_row()`.
8. **The readout strip was removed the day it was added** — it repeated the maker and the name that
   the tab row and the card already showed. ⚠ Matching a prototype is not a reason to keep a line
   the real screen does not need.

## 8. The skins, finished (2026-09-14) — the first ten, then eleven more

### The first ten (nine Opus agents, one per skin)

The owner compared them on the device: `skin` looked carefully made and the others did not, and he
named exactly why — **its maker tabs read as real buttons, and its card art sits in a bordered
well**. The others had colours and no `surfaces` block at all, so every box fell back to a flat
fill. One agent per skin translated that skin's own prototype CSS into the four recipes, verified it
by rendering and LOOKING, and left the contrast gate passing.

| Skin | What it is now |
|---|---|
| `skin` | Winamp-era chassis: bevelled grey faces, olive-gold pressed selection, VT323 |
| `glass` | Charcoal-to-black acrylic capped by a white highlight; wells rimmed electric blue; Chakra Petch |
| `sonique` | Teal shell: radius-12 lozenges, black wells leaking aqua glow; Varela Round |
| `phosphor` | Terminal: no fills, drawn rules only, quiet frame vs heavy bright frame for pressed; VT323 |
| `stencil` | Olive-drab field kit: hard offset bevels, sand-lipped recesses, amber markings; Bebas Neue |
| `neon` | Cyan is structure, magenta is the cursor, and they never cross; Rajdhani |
| `cartridge` | Walnut and amber: moulded-shell radius, reversed bevel wells, an amber glow like lamplight |

**Device-proven 2026-09-14:** all ten load on the console, none refused, and every font file opens
with the device's own SDL_ttf 2.0.14.

⚠ **Ten skins were DELETED on the owner's ruling, in THREE rounds.** Round 1, 2026-09-15:
`brushed` and `candy` from the ten above, `blossom`, `platinum` and `silver` from the eleven below.
Round 2, 2026-09-16: `heirloom` and `lcd`, both from the eleven below. Round 3, the same day:
`shell` and `slate` from the eleven below, and `lift` from the ten above. Their rows are gone; the
sentences elsewhere that record what each one cost the ENGINE are kept deliberately, as the evidence
for why a rule exists. **The set is 11** — cartridge, cobalt, enamel, filament, glass, jade, neon,
phosphor, skin, sonique, stencil. All ten deleted files were RECOVERED into `skins/_rejected/` as
counter-examples at the owner's request; they do not load (the loader reads only `skins/*.json`,
never a subfolder).
⚠ **Open `skins/_rejected/_index.md` BEFORE proposing, designing or judging a NEW skin** — it is
the record of what he turned down, and the only place TWO worked examples still exist: the
inverted-ground case (below) and `lift`'s soft dark halo (`SKINS.md` § 3.5).

⚠ **The LIGHT-skin role passes to `enamel`** — the lightest surviving skin, page `#DCDAD4`, value
**MEASURED at 0.86** (the ten deleted ones include four of the five lightest, measured
0.98 / 0.93 / 0.87 / 0.71 / 0.70). This is a live instrument, not a description: since the owner banned black
outlines on artwork (2026-09-15) every picture MUST be judged against one DARK and one LIGHT skin,
because a dark-bodied object with no outline dissolves into a dark card. **Anyone naming a different
light skin MEASURES the page value first and never guesses** — and it must be a NEUTRAL ground.

⚠ **The live 11 contain NO skin whose card is DARKER than its page.** `lcd` was the only inverted
one, and it was used as exactly that instrument on 2026-09-16 to prove the softened unselected-card
wash (`UNSELECTED_WASH`, `ui_rows.py`) had not made the cursor card hard to find. It is deleted. To
test a change to card grounds, washes or selection cues against the inverted case, **copy
`skins/_rejected/lcd.json` out to a SCRATCH name in `skins/` and test with that** — never move it
back, and never reason about the inversion in your head.

### What the pass found in the ENGINE (all fixed here, not in the skins)

Nine careful readings of one renderer found five defects that no single skin could have worked
around — this is the argument for the exercise:

1. **The console card's name was drawn in a hard-coded `fg`**, so a skin whose `selected` surface is
   light made the name vanish. It takes `ink_on(ground)` now, like every other highlighted row.
2. **An edge repainted straight bars over rounded corners.** The corner knock-out now happens AFTER
   the edge, so a box may be both rounded and ringed — which is what Lift's pills and Candy's
   capsules needed.
3. **A card's art well knocked its corners out against the PAGE**, not against the card it sits in,
   so a radius on `inset` could never show. It takes the card's own ground now.
4. **The settings description chips** drew a status colour on a `line` plate as low as 1.2:1.
   Forced legible with `readable()`, keeping the meaning.
5. **Modal panels** were a flat `surface` fill under a fixed white wash that no skin could touch —
   every popup read greyer than the look around it. Body and title band go through the skin now.

### Eleven more, the same day (2026-09-14, one agent per skin) — the set was 21, and is 11 today

Built to `SKINS.md` by eleven agents, one file each, and deployed the same day. Each keeps one rule.

**Where these eleven came from: real Winamp skins the owner picked himself.** He rated 26 of 334
skins from the Winamp Skin Museum in a local picker page and approved eleven; those eleven are the
set. He had asked for 100 originally — only about 35 could be verified against real sources, and
padding to 100 would have meant inventing names, so the picker was built instead and his ratings
decided it.

**A direction was derived from the MEASURED palette, never from the skin's name.** Each pick's
museum screenshot was downloaded and its **top 116 rows — the main player window — quantised to 8
colours** (PIL median-cut), giving the dominant palette and a luminance figure. That measurement is
what each agent was handed as its reference.

⚠ **Every skin was deliberately renamed and re-ruled originally, describing MATERIAL only.** Several
picks are character or franchise skins; a Row Stack skin carries no artwork whatsoever — only colour
roles, a typeface and eight surface recipes — so only material and palette can transfer. **No game,
character, franchise, company or product is named anywhere in the skin files or the reports. Keep it
that way.**

| Skin | From the pick | What it is now |
|---|---|---|
| `jade` | CHROMEngine Indigo | Polished and coloured, never engraved: a machined plate anodised jade |
| `enamel` | Mario Anniversary | White enamel carrying three enamelled markings and nothing else |
| `filament` | Axon amp | Matte black, with exactly one element lit at a time |
| `cobalt` | xskin01 | Cream, never white, is the ink on cobalt |

`shell` was kept on the owner's explicit call in ROUND 1, although it was the most generic of the
three greys (`brushed` and `silver` were the other two, both deleted 2026-09-15) — and then he
deleted `shell` himself in round 3, 2026-09-16, so **the set now has no grey at all**. Its rule,
**matte: depth comes from bevel and radius only, never gloss**, is recorded here because `shell` is
the skin the card-DEPTH work was measured against: its 2px `#322D32` outline is the worked case in
`ui_rows.py`'s `UNSELECTED_WASH` note, and it is the skin that exposed edges being unable to stack —
a 2-pixel depth budget where its recipe asked for 3. The skin is gone; those measurements stand.
`slate`, deleted in the same round, is what the pale-green LCD readout well described — that was
`slate`'s OWN material, never the `lcd` skin, and it is not a live example any more either.

**The source, reusable — the Winamp Skin Museum's undocumented public GraphQL API.** Found by
fetching `https://skins.webamp.org/`, pulling its Next.js chunks and grepping them for hosts and
paths.

- Endpoint: `POST https://skins.webamp.org/graphql`, content-type `application/json`.
- Screenshots: `https://r2.webampskins.org/screenshots/<md5>.png` — 275×348, public, no auth.
  ⚠ `urllib.request` gets a **403** from that CDN on its user-agent; use `curl`.
- `{ skins(first:N, offset:M, sort:MUSEUM){ nodes{ ... on ClassicSkin { md5 filename } } } }` — the
  museum's own curated ordering. ⚠ `sort:MUSEUM` alone works; **adding `filter:APPROVED` makes
  `nodes` come back null.**
- `query S($q:String!){ search_classic_skins(query:$q, first:N){ md5 filename } }` — name lookup.
- ⚠ **`tweets(sort:LIKES)` is dead** — the nodes return but `likes`, `retweets` and `url` all error
  and `skin` is null. The Twitter data is gone; do not retry it as a popularity source.
- A skin's "name" from the API is its original FILENAME (`mikro_amp[1].wsz`), cleaned by stripping
  the extension and the `[n]` suffix and swapping `_`/`-` for spaces.
- Beyond the API, "iconic" came from Winamp's own top-20 download charts via web search (Nucleo NLog
  v2G is #1 all time at 9.1 M downloads, then Slick ReduX, KalaK Amp, S2 High End). ⚠ The forum
  threads themselves 403 automated fetches — only search snippets are obtainable.

**The rating tool is a LOCAL HTML page**, `C:\Users\henri\Downloads\winamp-skin-picker.html` (334
skins, each with its museum screenshot, Keep/Pass, localStorage, export), with the eleven approved
picks beside it as `winamp-picks (2).md`. ⚠ It is local because a **published artifact is CSP-locked
against external images from every host** — a hosted rating page cannot show the museum's
screenshots, and rating a skin from an invented colour swatch was rejected outright by the owner
("I must see the theme"). **308 of the 334 were never rated**; the picker still works if more skins
are wanted.

**Why each of the eleven is the way it is: `archives/gaming-records/rowstack-build/system-view-redesign/seats/winamp-picks/out/<skin>.log`** — the agent's own
full report, the primary record. Read the one for a skin before changing it. The exact brief each was
given is `archives/gaming-records/rowstack-build/system-view-redesign/seats/winamp-picks/prompts/`.

**One new font shipped:** `ZillaSlab.ttf`, 268 KB, OFL, used by `heirloom` — which was deleted
2026-09-16, so NO live skin uses that face today (`skins/_rejected/heirloom.json` still names it).
⚠ `skins/fonts/` is shared — never delete a file from it (`SKINS.md` § 3.3).

**Gates, all passed:** `skins.py --check` 21 loaded / 0 refused; `app.py --selftest` OK on the PC
**and** on the device; `bench.py` 0.28–0.41 ms on the Consoles row against the 3 ms budget.

**Deployed** by one `console.py put` per file into `/mnt/sd1_internal/tools/RowStack/skins/`, not the
tarball recipe, because only skins changed; `menu/Row Stack.rowstack` was verified present after it.

⚠ **Two cosmetic defects are on the device, known and unfixed:** `filament` draws a GOLD label on the
live tab although its stated rule is magenta-only, and `jade` LIGHTS its live tab instead of pressing
it in. Both are skin-file fixes, neither is an engine limit.

**Seventeen engine findings came out of this pass** and are consolidated — with the class, the skins
hit, the on-screen effect and the suggested fix per item — in
`docs/live/engine-findings.md`. They are NOT fixed. Read that file before changing
`ui_theme.py`, `ui_rows.py`, `ui_gpage.py` or `app.py`; four of them (a missing `gloss` branch in two
of the three ground resolvers, `readable()` where `lit_ink()` belongs at `ui_rows.py:451`, the
hard-coded unselected-card veil and the fixed 50 % art alpha) hit every skin at once.

### Ayutan, Noscer and Park (2026-12-23/24) — the set is 22

Added for the two gift consoles: `ayutan-mata`, `ayutan-yoga`, `ayutan-cogumelo` (for ayutan.com.br, a
calm refuge in the Atlantic Forest; Cormorant for the wordmark), the `noscer-*` skins and the `park-*`
skins. Each skin may carry a `"wordmark"` block (`mark` PNG in `skins/marks/`, `mark_ink`), so one
console shows its own logo on every theme: GABRIEL got AYUTAN PLAY with the mountain, yoga or mushroom
icon per skin (table in the agent's `work/ayutan-theme/gabriel-logos.json`, applied to the deploy copy
only). GABRIEL also got the loading screen `assets/splash/loading/ayutan-play/` (a PNG sequence; it must
be a subfolder, loose files there are each a still screen). Device-proven on GABRIEL 24 Dec 2026 over SSH;
the owner saw it on the console ("deu certo").

## 7. What is deliberately NOT built

- No skin editor, validator UI or preview tool; no downloads or marketplace.
- No per-element overrides — a skin sets four surface roles, not eighty selectors.
- No animation or behaviour in skins.
- No expressions, variables or inheritance in a skin file.
- Directions **A (Lift)** and **B (Cartridge)** ship as palettes plus edges; their structural ideas
  (a real drop shadow, artwork that IS the object) are not built.
- The box-art mosaic for collection cards was offered and not chosen.
