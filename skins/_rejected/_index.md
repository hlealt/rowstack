---
type: index
tags:
  - r36h
  - gaming
---

# skins/_rejected/ — the ten skins the owner turned down, kept as counter-examples

**These are NOT live skins.** They were removed from Row Stack on the owner's ruling (2026-09-15),
deleted from the console's card, and then recovered here on 2026-09-16 at his request: *"leave them
on folder, but mark somewhere that those are the ones that I don't like. So whenever I'm gonna build
skins in the future, I have examples of what I like and what I don't like."*

**Open this folder when you are designing, proposing or judging a NEW skin** — before, not after.
The kept 11 in `../` are the positive examples; these ten are the negative ones.

## They do not load, and must not

`skins.py` reads `os.listdir(skins/)` and keeps only names ending `.json` (`../../skins.py:77-78`), so
a SUBFOLDER is skipped and these ten never enter the picker. Verified after the third round:
`python -X utf8 skins.py --check` → **11 loaded, 0 refused**.

⚠ **Never move one of these back into `../` to "try it".** Copy it to a new name instead. A file
here is a record of a decision, not a draft.
⚠ **Never rewrite these files.** They are evidence of what was rejected; editing one destroys the
comparison that is the whole point of keeping it.

## The ten

| Skin | Page value (0 = black, 1 = white) | What the design notes recorded about it |
|---|---|---|
| `blossom.json` | **0.98** | Hello Kitty Angel. Pink on pink; depth carried by value alone, no dark ground |
| `candy.json` | **0.93** | Sweet-shop brights. Its tangerine collided with another token; it was the skin that first tripped the contrast gate (`../../skins.py:106`) |
| `platinum.json` | **0.87** | Near-white machined plate: light unselected cards, a dark selected card |
| `brushed.json` | **0.71** | Brushed aluminium. Its display text came out at **1.55:1** — the measurement that the contrast floor exists because of |
| `silver.json` | **0.70** | Excel-like: hard 1px bevels, saturated navy title band |
| `heirloom.json` | — | Rejected in the SECOND round, 2026-09-16. Its panel title band fills from `muted` itself, which is what exposed the raw-token bug at 1.24:1 that R6.1 fixed |
| `lcd.json` | — | Rejected in the second round. A yellow-green LCD field whose CARD is DARKER than its PAGE — the only skin in the set with that inversion (see the warning below) |
| `shell.json` | — | Round THREE, 2026-09-16. AMPBOY matte: *depth from bevel and radius only, never gloss*. The skin the whole card-depth investigation was measured against, and the case that exposed edges being unable to stack — a 2-pixel depth budget where its recipe asked for 3. Its 2px `#322D32` outline is the worked example in `../../ui_rows.py`'s `UNSELECTED_WASH` note |
| `slate.json` | — | Round three. Its pale-green LCD readout well was `slate`'s OWN material — nothing to do with the `lcd` skin above |
| `lift.json` | — | Round three. **The ONLY skin that ever shipped a working soft dark halo under its cards** (see the second warning below) |

⚠ **Three rounds, all on the owner's word: 21 → 16 → 14 → 11.** Round 2 (2026-09-16): *"delete the heirloom one also from the device. And also the LCD"*. Round 3, the same night: *"remove three other skins… Shell, Slate. Lift. And that's it."* Same treatment and same reversibility each time. **No round ever deleted the skin he was using** — he moved `shell` → `lift` → `jade` as they went, and `jade` is live.

## The pattern — an OBSERVATION, not a stated reason

⚠ **The owner did not give a reason.** His words were only *"there are some skins that I want to
delete… I'm not gonna need them."* Do not present anything below as his rationale.

What is measurable: **these were four of the five lightest skins in the set.** After the deletion the
lightest survivor is `enamel` at **0.86**, and the light-skin role — the instrument every picture must
be judged against, because black outlines are banned and a dark object with no outline dissolves into
a dark card — passed to it. Whether lightness is what he disliked is unknown; it may equally have been
the pastel/novelty character several of them share. **Ask him rather than inferring.**

Also true and worth separating from taste: `brushed`, `candy` and `heirloom` are the skins whose
measured failures produced the engine's contrast rules. Those rules survive them — the sentences
recording what each one cost the engine were deliberately KEPT in `../../DESIGN.md` and
`../../SKINS.md` when the rows describing them as live were removed.

## ⚠ `lcd` was a TEST INSTRUMENT, and the set no longer has a replacement for it

`lcd` was the **only skin whose card is DARKER than its page** — every other skin draws a light card on
a darker ground, `lcd` inverts it. That made it the one surface where a change affecting card-versus-page
separation behaves in the OPPOSITE direction, and it was used as exactly that on 2026-09-16 to prove the
softened unselected-card wash (`UNSELECTED_WASH`, `../../ui_rows.py`) had not made the cursor card hard
to find.

**Consequence, stated plainly: the live 11 contain no inverted skin.** A future change to card grounds,
washes or selection cues can no longer be tested against that case without copying `lcd.json` out of
this folder to a scratch name. **Do that rather than reasoning about it** — the inversion is easy to get
wrong in the head.

## ⚠ `lift` was the ONLY working soft dark halo, and the owner keeps asking for card depth

`lift.json` draws `"edge": [["glow", "scrim", 4]]` over a `#0B0A16CC` scrim — **a measured 4-pixel
darkness falling away under every card.** `../../SKINS.md` § 3.5 documents a dark glow under a raised
card as the closest thing this engine has to a drop shadow, and `lift` was the proof it actually
renders; the falloff was measured on 2026-09-16 (`18 · 21 · 23 · 25 · 26` scanning down off a card's
bottom edge into the page).

**No live skin demonstrates it any more.** This matters more than the other two counter-examples,
because on the same night the owner asked for exactly this — *"add shades to the cards and the buttons
to give some depth"* — and the investigation that followed named this halo as the one-line, no-code way
to give it to him. **Copy `lift.json` to a scratch name in `../` to see it**, then read that section.

⚠ What the halo genuinely CANNOT do: `glow` has a REACH but no DIRECTION — concentric rings, so the
darkness falls above a card as much as below it. A true cast shadow, thrown down and to one side, needs
a `dx`/`dy` that no edge spec has; that was a recorded scope decision
(`archives/gaming-records/rowstack-build/system-view-redesign/skin-system.md:196-199`), not an oversight.

Those two lost worked examples — the inverted ground and this halo — are the strongest reason this
folder exists at all.

## Provenance

Recovered from git (`HEAD:…/skins/<name>.json`), byte-for-byte as they last shipped. They remain in
version history regardless of this folder; this copy exists to put them in front of whoever is
building a skin, which history cannot do.

Removed from the console's card the same night (the card's `skins/` now holds 11). Nothing here is
deployed and nothing here should ever be.
