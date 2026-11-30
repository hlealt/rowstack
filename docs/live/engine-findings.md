> Source: `archives/gaming-records/rowstack-build/system-view-redesign/seats/winamp-picks/ENGINE-FINDINGS.md` (its archive place), at vault commit `f2a338a456`, blob `06e9d576e8e2`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# Row Stack renderer — consolidated engine findings

Source: 11 winamp-picks skin reports (`out/blossom.log`, `cobalt.log`, `enamel.log`,
`filament.log`, `heirloom.log`, `jade.log`, `lcd.log`, `platinum.log`, `shell.log`,
`silver.log`, `slate.log`). Each report's closing "what the renderer could not express"
section named a limit the skin author hit and could not fix from a skin JSON file alone.
Duplicates across reports are merged below into one entry each. `_findings.log` and
`_lcdfix.log` are empty process stubs, not reports, and are excluded.

**On the genuine-defect-vs-misreading split asked for:** every item below is a limit an
agent verified by measurement (pixel sampling, rendered PNGs, or reading the cited source
line) — none of the 11 reports trace back to a skin author misunderstanding a documented
rule. Three items (#3, #11, #12) are explicit code-vs-`SKINS.md`/behaviour contradictions,
which makes them defects regardless of which side is "wrong." The rest split into hard bugs
(wrong function called, off-by-zero, hard-coded literal) and vocabulary gaps (a shape the
recipe language cannot express at all). Both classes are flagged per entry.

---

## Ranked findings

### 1. Two of three "what's under this fill" functions don't handle `gloss` — ink gets picked against the wrong surface
**Class:** hard bug (missing branch) · **Skins hit: 4** — cobalt, enamel, platinum, slate

`ui_theme.theme_ground()` resolves a `gloss` fill correctly (cited at line 260 by enamel).
`ThemeMixin.surface_ground()` (line 754) and the contrast-gate's own copy `_theme_ground()`
(line 279) both have no `gloss` branch and silently fall through to `C["bg"]` — the page
colour, not the surface the text sits on. `surface_ground()` is specifically the one that
picks ink for the cursor card, both tab states, the art/list well, and the modal title band
(platinum). The shipped **default** `row` recipe is `("gloss", "accent")`, so any skin that
leaves `row` unchanged is already exposed to this on day one.

**On screen:** worst case is unreadable text — dark-on-dark or light-on-light — on any
glossed surface, most likely the highlighted list row since that's the shared default.

**Suggested fix (enamel):** add the same `gloss` branch to `surface_ground()` and
`_theme_ground()` that `theme_ground()` already has.

---

### 2. Edges can't stack or be inset — a border and a bevel on the same side just overwrite each other
**Class:** vocabulary gap · **Skins hit: 4** — blossom, enamel, silver, slate

Every edge spec (`ring`, `bevel`, `outline`) draws to the box's outermost pixel ring, in
the order given. A second edge on the same side doesn't sit inside the first — it replaces
it. There is no way to say "draw this ring 2px in from the border," so a genuine double
bevel (the classic period chrome silver wanted: outer grey-over-white, inner
black-over-face) or a bordered recess with its own separate light cue (blossom) cannot be
built directly.

**On screen:** each affected skin faked the effect another way — blossom drew a ring then
let a 1px bevel overwrite its outer row; enamel swapped a 3px cap/underline band for a
bevel, costing 3px of tab height it didn't want to spend; silver's chrome reads flatter
than the double-bevel original it's referencing.

**Suggested fix (enamel):** an optional inset distance on the edge spec, e.g.
`["ring", "outline", 1, 1]` = draw 1px in from the border.

---

### 3. `selected` is drawn for both the 324px card *and* the ~10–24px games-list cursor row — contradicts `SKINS.md` §3.5
**Class:** hard defect, code vs. documented contract · **Skins hit: 3** — heirloom, jade, shell

`SKINS.md` §3.5 states `selected` is "the CARD under the cursor — nothing else. A row is
`row`." The code disagrees: `ui_gpage.py:567` draws the games-list cursor row with
`surface("selected", …)` too. One recipe now has to work as a glow/ring sized for a
324px‑wide card and as a ~20px list row at the same time.

**On screen:** every skin's `selected` recipe is a compromise tuned to survive both sizes —
shell dropped its ring from 3px to 2px specifically so the 20px row keeps room for its
text; jade and heirloom sized their glow reach the same way. Either the doc or the call
site is wrong; every skin author following the doc has been told the opposite of what the
code does.

**No fix suggested beyond:** "the doc should say so" (heirloom), or split the recipe so a
row gets its own smaller selected-state variant.

---

### 4. A maker-colour bar erases the card's top light cue (`cap`) — hits the very first screen the owner sees
**Class:** hard bug · **Skins hit: 2** (cobalt, jade) — **every card, on-screen impact is high**

The per-console maker-colour bar is a plain rect painted over each card's top 5px *after*
`surface()` has drawn the card. `knock_top_corners` restores the card's rounded corner
there, but nothing restores a `cap` edge — the 1–2px light line that says "this face is lit
from above" in a top-lit skin. On the Consoles row — the app's home screen — this fires on
every single card.

**On screen:** jade measured its 2px `plate` lip replaced by the maker colour on every card
of the first screen; cobalt had to move its own "light lands on top" cue from the cap to
the ring to survive it.

**No fix suggested;** both skins worked around it by relocating the light cue off the cap.

---

### 5. Unselected-card veil is hard-coded to `C["bg"]` at alpha 140 (`ui_rows.py:558`)
**Class:** hard bug · **Skins hit: 2** (blossom, silver) — **on-screen impact is high**

Every non-cursor card gets washed with the page colour at fixed alpha, applied on top of
whatever the skin's own `raised`/`surface` recipe already drew. On a light skin this washes
the card *toward the page*, not away from it.

**On screen:** blossom measured its 2px well frame at `#A34878` on the cursor card and
`#D398B8` (washed lighter, toward the page) on its four neighbours — collapsing the value
contrast that is blossom's *only* depth mechanism on 4 of 5 cards on the Consoles row.

**Suggested fix (blossom):** the wash needs a colour role (or `ink_on`-style picking) so a
light skin can wash toward its own dark instead of toward its own light.

---

### 6. Unselected-card art is blitted at a fixed 50% alpha (`ui_rows.py:518`), unreachable from a skin
**Class:** hard bug · **Skins hit: 2** (lcd primary finding; blossom names the same line as a compounding factor on finding #5)

Art on every unselected card is always drawn at half opacity, no exceptions. Combined with
finding #5 (the same-region `bg`-alpha veil at line 558, immediately after), unselected-card
art separation from its well gets reduced twice over.

**On screen:** lcd quantified it directly — separation from the well is `0.5 × |art −
ground|`; with the console-art median luminance at 47, a bright `bg` well nets ~84 tonal
levels of separation where a mid-tone well would net ~65 and a dark one ~45. This is why lcd
(and several other agents) chose the brightest available role for the well, not because they
wanted a bright well on principle.

**No fix suggested;** lcd notes "a skin has no way to say do not fade my unselected art."

---

### 7. `readable()` used where `lit_ink()` was needed — unfocused button label unreadable on light wells (`ui_rows.py:451`)
**Class:** hard bug, already fixed at a sibling line · **Skins hit: 2** (heirloom, slate)

The unfocused New/Remove action-tile label calls `readable(C["muted"], ground, 4.5)`.
`readable()` only ever walks *toward* `fg` — on a light `inset` well inside a dark skin it
walks the wrong direction entirely. `lit_ink()` exists and is already used correctly two
lines away (heirloom cites the working call at `ui_rows.py:504`).

**On screen:** slate measured the broken call at **1.52:1** contrast vs. **9.12:1** if
`lit_ink()` were used on the same pixels — the label is functionally invisible. Slate calls
it "`SKINS §6.1`'s bug, still live on one line."

**Fix:** swap the one call at line 451 from `readable()` to `lit_ink()` — both agents
independently identified the exact same one-line fix.

---

### 8. Semantic mark colours (tag/drop/ok/icon_blue/icon_pink) are drawn raw onto whatever ground they land on
**Class:** hard bug (missing contrast adaptation) · **Skins hit: 2** (filament, heirloom) — plus a same-family sibling in cobalt (see note)

`ui_gpage.py:575` (the games-list delete-X and eye marks) and `ui_rows.py:457`/`470` (the
New/Remove sign bars) paint the six semantic tag colours directly, with no ground-aware
adaptation. The contrast gate only checks the six colours against *each other*, never
against the well they're drawn on.

**On screen:** heirloom measured `tag` at ~1.1:1 on its light `inset` well — effectively
gone. Filament's delete-X/eye marks sit near 2:1 on a mixed-ground skin. Heirloom notes
there is no skin-side lever available: `muted` is forced light by its own floor against
`bg`, so a light well and legible marks can't coexist today.

**Related, not counted above:** cobalt separately found the *dimmed* games-list ink
(different call site, same root cause) hard-coded to `muted` and gated against the page
rather than the well — same family of bug, one more instance.

---

### 9. `inset` is one recipe forced to serve conflicting jobs — a small dark-art picture mat and a much larger list panel, or "dark well" and "legible art" at once
**Class:** vocabulary gap · **Skins hit: 2** (filament, shell)

The hard requirement (console art at median tile luminance 47) forces `inset` toward a pale
fill so dark art stays legible. Filament measured this costs it on the games page: the
`inset`-filled list panel is ~324×413px, roughly 45% of the whole screen, so satisfying the
art-legibility rule there forces nearly half of an intentionally matte-black skin to be a
bright plate. Shell hit the same wall from the other side, wanting a genuinely dark well:
there is no way to say "dark frame, light interior" in one recipe value.

**On screen:** both authors made a visible compromise rather than a bug — filament kept the
pale well; shell split the effect across frame (dark, `#322D32`) vs. interior (mid-grey,
`#8F8F8B`) since a recipe can't do both natively.

**Suggested fix (filament):** a separate `well` role, distinct from `inset`, so a skin can
size/tune the picture mat and the list panel independently — and a dark skin could stay dark.

---

### 10. Silver — saturated titlebar colour is architecturally impossible (single-skin, but this was the brief's signature requirement)
**Class:** hard bug · **Skins hit: 1** (silver)

The header's screen title ink is hard-coded to `C["fg"]` (`app.py:854`), and the wordmark's
legibility is guaranteed against `C["surface"]` (`ui_theme.py:791`) — never against the
chassis's own resolved ground. Silver's whole premise (a saturated navy titlebar, the one
saturated colour in an otherwise flat-grey skin) could not be built at the titlebar itself;
silver diverted the navy onto the modal title band and a 3px rule instead. Called out by
the author as "the one requirement I could not build."

---

### 11. Silver — first of 5 header colour bands never draws (off-by-zero)
**Class:** hard bug, concrete and reproducible · **Skins hit: 1** (silver)

`draw_bands` splits a 4px strip across 5 colours using `h*i//n` — integer division gives
band 0 a height of zero. Confirmed in the render: only bands 2–5 appear on screen.

---

### 12. Silver — `ink_on` only ever resolves to `bg` or `fg`, never a bespoke colour
**Class:** vocabulary gap · **Skins hit: 1** (silver)

A skin can't name a specific ink (e.g. white) for its own filled surfaces. Silver's
pressed-tab and selected-card lettering wanted white but is forced to the silver `bg`
colour, landing at 6.00:1 instead of the intended full-white result.

---

### 13. Platinum — `type.shadow` is one global role regardless of the ground text sits on
**Class:** vocabulary gap · **Skins hit: 1** (platinum)

Platinum mixes light plates (dark ink) and dark lavender faces (light ink) in the same
skin. The single down-right `outline` shadow reads correctly as a cast shadow on light
plates, but on the cursor card, the pressed tab, and the highlighted row (all dark-faced)
the same shadow colour is *lighter* than the ink it sits under — the light direction
visibly inverts there. No per-ground shadow role exists.

---

### 14. Cobalt — a pressed surface can never go darker than the page itself
**Class:** vocabulary gap (role-hierarchy limit) · **Skins hit: 1** (cobalt)

The darkest available colour role is `bg`, which *is* the page. A control sitting directly
on the page can lose its top edge (go flush) but can never read as sinking below the page
plane — there's no role darker than the floor to sink into.

---

### 15. LCD — a fixed 40px gloss band is painted outside the recipe system entirely (`ui_gpage.py:524`)
**Class:** hard bug (hard-coded outside the theming path) · **Skins hit: 1** (lcd)

A 40px sheen band is drawn independent of any surface recipe. A skin wanting zero gloss
anywhere has no direct switch — lcd could only neutralize it indirectly, setting the gloss
colour role to a low-alpha dark tone so the band reads as faintly driven rather than lit.

---

### 16. LCD — a `bevel` light edge disappears when the page itself is the lightest colour
**Class:** vocabulary gap · **Skins hit: 1** (lcd)

`["bevel", "bg", …]` paints its highlight in the page's own colour when `bg` is already the
lightest role in the skin, so `raised` silently loses half its shape cue for free on any
light-ground skin. Lcd worked around it with an extra 2px underline; flags that a future
direction may want an inset-offset ring the current vocabulary has no form for (same
underlying gap as finding #2).

---

### 17. Slate — highlighted-row ink is picked against the literal `C["accent"]`, not the `row` recipe's actual resolved ground (`app.py:648`)
**Class:** hard bug (latent) · **Skins hit: 1** (slate, but flagged as a trap for others)

If a skin fills `row` from any role other than `accent`, its ink is still chosen as if it
sat on `accent`. Slate happened to fill `row` from `accent` itself, so it never triggered —
but the bug is live for the next skin that doesn't.

---

## Not included as renderer findings

- Blossom's note on Start-menu render cost varying by typeface (0.82–1.91ms across six
  fonts) — this is a tunable choice (pick a cheaper font), not a renderer limit a skin
  cannot work around, so it's excluded from the ranked list.
- Cobalt's and heirloom's advisory notes about the well possibly dominating the games page
  visually — both are subjective "worth a look" flags with a named single-value fix
  (`colors.plate`), not unreachable engine limits.
