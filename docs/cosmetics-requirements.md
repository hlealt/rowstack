> Source: `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/requirements.md` (its archive place), at vault commit `f2a338a456`, blob `6c17c2db1f70`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root. Marked VOID on arrival: D1, R8.1, R8.2, R8.4. The run is closed.

# Row Stack — cosmetic changes, owner dictation 2026-09-15

**What this is.** The owner's requested cosmetic changes to Row Stack, gathered section by section
in one dictation session and written down as implementable requirements. **Nothing here is built.**
No file under `../../` and nothing on the console was touched producing this document — a second
agent held the code while this was written.

**Status:** IN PROGRESS — sections 1-8 captured (Emulators, Look, Network, Library, header, Device
card, Start menu, and row order across all of them). The owner is still dictating; more sections may
follow. **D1-D21 are all RULED and NOTHING is open.** § 8 is cross-cutting: it re-orders cards that
sections 1-7 also change, so a builder touching any card reads its own section AND § 8.

**How to read it.** Each requirement is anchored to *intent* ("the row that picks which program
plays this console's games"), never to today's on-screen wording, because that wording may move
before this is built. The wording as observed on 2026-09-15 is recorded beside it as evidence, not
as the identifier.

**All ten decisions are RULED** (D1-D10) — see § Decisions. Nothing in §§ 1-8 is waiting on the
owner. One ruling (D1) strikes an earlier
ruling of the owner's own; two (D4, D9) rest on read-only checks of the console and the skins,
recorded there.

---

## 1. System row → Emulators card

### R1.1 — Picking an emulator moves from a side-scrolling value to a pop-up list

**Requirement.** Pressing A on a console's row in the Emulators card opens a pop-up listing every
emulator available for that console, one per line. The owner moves up/down and picks one. The list
closes and the choice applies exactly as it does today.

**Why.** The emulator names do not fit the side-scrolling value slot the row uses now. They are
long by nature and the owner cannot read them.

**Evidence, 2026-09-15.** `settings.py:1071 _sync_emulator_items()` builds one row per console of
`"type": "choice"`. A `choice` row renders its value in place on the right-hand edge as
`‹ value ›` at the small type size (`ui_rows.py:1056-1061`), changed with ←/→. Option labels are
built as `"<emulator> (<core>)"` — real names, never friendly ones, per owner ruling 7. Real case
from the console's `es_systems.cfg`: n64 offers five emulators, among them `standalone-Glide64mk2`
and `standalone-GlideN64`, before the core name is appended.

**Already in the program — reuse it, do not build a new one.** `ui_gpage.py:744 draw_gfilteropts()`
is this exact control: it dims the page behind, draws a sheet over it (`draw_gsheet`), lists options
one per row (`gsheet_row`), marks the one in force with `●`, and scrolls with `visible_window` for
lists of 50+. It was built for the game-list filters. The emulator pop-up is the same widget with a
different source list.

**Done when.** On the console, A on any Emulators row opens the list; every emulator for that
console is readable in full, none clipped; picking one writes the same setting ←/→ writes today.

### R1.2 — The pop-up says which emulator is the console's default

**Requirement.** Inside the pop-up, the emulator that is the console's default is visibly marked as
the default — distinct from, and simultaneous with, the marker for whichever one is currently in
force.

**Why.** The owner needs to know what "back to normal" is before he changes anything.

**Evidence, 2026-09-15.** The default is already defined in code and needs no new source:
`es_systems.cfg` lists the emulators in order, EmulationStation runs the FIRST one until someone
picks another, and `_sync_emulator_items()` records this as `"default_index": 0`. Until the owner
picks, the default IS the current choice and both markers land on the same line; after he picks,
they separate. The pop-up must be able to show both at once.

**Open:** how each is marked visually — see decision **D3**.

### R1.3 — The consoles in the Emulators card are listed alphabetically

**Requirement.** The rows of the Emulators card are ordered **alphabetically by the console's
readable name** — the name the owner sees after R1.4, not the card's folder name.

**⚠ This reverses owner ruling R14 of 2026-09-14.** Ruled by the owner 2026-09-15 — see **D1**,
which strikes R14 and records why.

**Evidence, 2026-09-15.** `docs/live/start-menu-rulings.md` § R14: *"Chose a flat
39-row list ordered by use, over alphabetical and over folders by manufacturer."* The order in force
is favourites per console descending, then game count descending, then name — computed live from the
library so it re-sorts as the collection changes. Play counts were considered and rejected as too
thin (only 21 consoles have any, highest 27). Favourites at the time: psx 43, n64 32, gba 28,
snes 28, psp 27.

**Sort key:** the readable name (D2), so *Nintendo 64* sorts under N and *PC Engine CD* under P —
not `n64` under n and `pcenginecd` under p.

### R1.4 — The Emulators card names consoles readably

**Requirement.** Each row of the Emulators card is labelled with the console's readable name —
*Nintendo 64*, *PlayStation*, *Sega Master System* — instead of the card's folder name (`n64`,
`psx`, `mastersystem`).

**Why.** The owner asked to sort "the console names"; these rows do not currently carry console
names. Sorting folder ids alphabetically would put `pcenginecd` nowhere near where he would look
for *PC Engine*.

**Evidence, 2026-09-15.** `_sync_emulator_items()` sets each row's name to the raw system id and
never translates it. `labels.py`, `system_name()` is the translation table, already used by the
games page — the Emulators card is the one place that does not use it.

**Boundary — do NOT extend this to the emulator options.** Owner ruling 7 stands: the emulators
inside the pop-up keep their real names (`standalone-Glide64mk2`, `retroarch32`), never a friendly
invention. Only the console label changes.

**Done when.** No row of the Emulators card shows a folder id, and the rows read in alphabetical
order of what is printed on them.

---

## 2. System row → Look card

### R2.1 — "While it starts up" comes off the Look card

**Requirement.** The folder currently named *While it starts up* is removed from the Look card,
**both of its rows with it** (D4). It is removed from the menu only: nothing is uninstalled,
disabled or changed on the console, and the boot splash keeps working exactly as it does now.

**Why.** The owner does not want it in that menu. He has ruled explicitly that no investigation of
whether the underlying boot-splash program is in use is wanted — he knows it is, and it stays.

**Evidence, 2026-09-15.** `settings.py:1139 _ES_LOOK` — a folder holding **two** rows, not one:

| Row on screen | What it actually runs | Still reachable after removal? |
|---|---|---|
| *Picture at power-on* | `/opt/system/Tools/Themes/Plymouth Theme Changer.sh` — a launcher for the stock ArkOS tool, not a setting Row Stack reads or writes | **Yes** — System → Tools → Every tool → Themes. Verified on the console: the file is present under `/opt/system/Tools/`, which is the folder `tools_tree()` mirrors into *Every tool* |
| *Video at power-on* | on/off switch over `play-video.service`, via `/opt/system/Advanced/Video Boot/Enable|Disable Video Boot.sh` | **No** — verified on the console: `/opt/system/Advanced/` sits OUTSIDE `/opt/system/Tools/`, so *Every tool* does not mirror it. Removing the folder makes this switch unreachable from Row Stack |

The second row cost the owner a decision — **D4**, ruled: it goes, and it is not rescued elsewhere.

**Not a rule-driven removal.** Ruling R15 ("nothing that only configures EmulationStation belongs in
Row Stack") does NOT require this: both rows survive EmulationStation being deleted, so both pass
R15's test. This is the owner's tidiness call, which is his to make — recorded here so nobody later
argues R15 forced it.

### R2.2 — The Look card is renamed "Themes"

**Requirement.** Once R2.1 leaves the card holding nothing but the skins, the card's name on screen
changes from *Look* to *Themes*.

**Evidence, 2026-09-15.** The card's internal key is already `themes` (`settings.py:300`); only the
name the owner sees changes. Owner ruling of 2026-09-14 already states the card IS the list of
skins with no nesting — removing the one folder makes the name match what the ruling always said the
card was.

**Depends on R2.1**, which under D4 removes the folder whole — so the card holds nothing but skins
and the rename is unconditional.

---

## 3. System row → Network card

### R3.1 — "Join a Wi-Fi network" becomes "Manage Wi-Fi"

**Requirement.** The row that opens the console's Wi-Fi tool is renamed from *Join a Wi-Fi network*
to **Manage Wi-Fi**. Its description is rewritten in the same change (see below) — leaving the old
one makes the row contradict itself.

**The owner asked whether this makes sense. It does, and the current name is the wrong one.**
Ruling 7 of `docs/menu-absorb-rulings.md` says a proposed rename is a
hypothesis to check against the code. Checked, read-only, on the console 2026-09-15 — the tool the
row opens is `/opt/system/Tools/Network/Wifi.sh`, and it does considerably more than join:

| Line in `Wifi.sh` | What it does |
|---|---|
| 169 | `nmcli con delete` — removes a saved network |
| 199 | `nmcli con down` — disconnects the current one |
| 283 | a menu titled *"Which connection would you like to delete?"* |
| 135, 253, 287, 332, 384 | five further menus |

So *Join a Wi-Fi network* **understates** the row: it names one of several things the tool does, and
the owner would have no reason to open it to forget a network. *Manage Wi-Fi* covers the set.
Ruling 7's own test — "names must be true, not merely short" — is passed by the new name and failed
by the old one.

**Description must change with it.** Today it reads *"Finds the Wi-Fi networks around you and joins
one. Use it the first time you connect, or when you are somewhere new."* Under the new name that is
wrong by omission. Proposed replacement, in the description contract's register (plain words, what
it does and when to reach for it, no file names): *"Joins a Wi-Fi network, or forgets one you no
longer use. Use it the first time you connect, when you are somewhere new, or to clear out networks
you have left behind."*

### R3.2 — ⚠⚠ SUPERSEDED — DO NOT BUILD. Both rows are deleted instead (§ 23, ruling D46)

> **The owner ruled twice on these rows in one day and the LATER ruling wins.** He dictated this
> rename to one session; to the other he ruled *"delete both, both rows… don't remove it from the
> card, remove it only from the menu so far."* **§ 23 / R23.1 deletes them.** Renaming a row that is
> being deleted is wasted work, and the deletion carries evidence this rename never had: verified on
> the console 2026-09-15, **this handheld has no Bluetooth radio at all**, no `bluetooth.service`, and
> no Bluetooth software beyond one shared library — so neither row could ever have worked.
>
> **What survives of this requirement:** the naming pattern he set, below — spell a word in full once
> with its short form in brackets, then use the short form in rows beneath it. It has nothing to apply
> to today, and it is kept here as the rule for the next time an abbreviation comes up.

**Requirement (SUPERSEDED, kept for the naming pattern only).** Two rows change:

| Row | Today | Becomes |
|---|---|---|
| the Bluetooth radio switch | *Bluetooth* | **Bluetooth (BT)** |
| the pairing row | *Pair Bluetooth device* | **Pair BT device** |

**Constraint that must hold, or the change backfires.** The switch teaches the abbreviation and the
pairing row uses it, so **the switch must stay above the pairing row on the card**. It does today,
and owner ruling 8 ("group related things next to each other") already fixes that pairing. If a
later change ever reorders the card, *Pair BT device* would appear before anything says what BT
means.

**A naming pattern the owner is setting, recorded so it is applied consistently.** These are the
first abbreviated words in the System row. The pattern is: **spell the word in full once, with the
short form in brackets, then use the short form in rows below it.** It is not extended to anything
else in this document — no other row is abbreviated — but a future row about Bluetooth follows it.

---

## 4. System row → Library card

The owner dictated the names he wants from written notes, without the console in front of him.

### R4.1 — Six rows renamed

| # | Today | Becomes | Check against ruling 7 ("names must be true") |
|---|---|---|---|
| 1 | *Same game twice* | **See duplicates** | True — it finds games held more than once across systems |
| 2 | *Delete what you marked* | **Delete marked** | True, same meaning, shorter |
| 3 | *Check the lists* | **Game lists health** | True and informative — ruled at **D6**. The owner confirmed he read this out as ONE name, which also settled D5 |
| 4 | *Past checks* | **Health reports** | True — it lists previous runs of #3 |
| 5 | *Resume last game* | **Resume from last game** | True — the switch powers the console straight into the last game played |
| 6 | *Forget what you played* | **Clear last played** | True — it clears the *Last Played* collection |

**Order is unchanged.** The six rows stay in the order they are in today, which is also the order
the owner read them out.

**The seven-names question is settled.** The owner confirmed *game lists health* is ONE name, not
two (**D5**). The six spoken names map one-to-one onto the six existing rows, in their existing
order. No row is added and none is removed.

---

## 5. The header — the band across the top of every screen

### R5.1 — The item name comes out of the header

**Requirement.** On the main carousel, the header stops showing the name of the item the cursor is
on. The Row Stack wordmark stays. The Wi-Fi, battery and attention marks stay. Only the **screen
title** remains.

**Why this is safe — nothing is lost, it is all already on screen twice.** Verified in the code
2026-09-15:

| What the header shows today | Where else it already appears |
|---|---|
| the highlighted item's name — e.g. *Nintendo 64* (`ui_rows.py:473-479`, the `where` line) | **on the tile itself** — every card draws its own name centred under its picture, wrapped to two lines (`ui_rows.py:723-726`) |
| the maker, on the Consoles row only — e.g. *Nintendo ·* | **in the tab strip** directly below the header, which groups the Consoles row by maker (`ui_rows.py:522`) |

So the header line is a third copy of things the eye is already on. Removing it is the same move the
owner already made on 2026-09-14, when the position counter (*3 / 46*) was taken out of the header
and put in the bottom status strip — and it is what his own ruling R2, "one answer, not two rows",
says for settings.

**What it frees.** The name line reserves the whole width from after the title to 80px short of the
right edge. That span becomes empty, which is what makes R5.2 possible.

**Owner clarification, same session:** *"there's written the name of the session, or the row — System,
Consoles, Collections, Genres. Right after that, still in the header, on the right of that, you also
see the name of, for instance, Nintendo 64, if I have selected it. I want that to not be seen. I want
only to see the name of the row, which is not seen nowhere else."*

**His reason checks out.** The ROW's own name (*Consoles*, *Collections*, *Genres*, *System*) appears
in the header and **nowhere else on the screen** — the tiles carry item names, the tab strip carries
makers (Consoles) or entry names (every other row), and the dots column at the right marks which row
you are on without naming it. So the header's title is the one thing on that screen that must stay,
and the item name beside it is the one thing that is already elsewhere. R5.1 and R5.2 are exactly
and only this.

### R5.2 — The screen title is centred in the header

**Requirement.** The screen title (*Consoles*, *Collections*, *Genres*, *System*) is centred in the
header instead of sitting immediately to the right of the wordmark.

**Evidence, 2026-09-15.** `app.py:1259 header()` draws the title at a fixed left position — after
the wordmark plus 14px — and clips it to whatever is left before the status marks. Centring is a
change to that one x position plus its clip width.

**Open:** centred against what — see decision **D7**.

### R5.3 — Inner screens carry one title too — ONE header design in the program

**Requirement.** No screen's header shows a two-part title. Ruled at **D8**: one header design, not
two.

**The complete list — five screens, checked 2026-09-15. There are no others.**

| Screen | Header today | Becomes | Why |
|---|---|---|---|
| duplicates (`app.py:1298`) | *Library › Duplicates* | **Duplicates** | mechanical chop; the remainder stands alone |
| a hotkey's value picker (`ui_popups.py:976`) | *Row Stack › Volume* | **Volume** | mechanical chop; the wordmark beside it already says Row Stack |
| one past report (`ui_reports.py:130`) | *Reports › Run 3* | **Report 3** | ⚠ NOT a mechanical chop — *Run 3* alone does not say a report is being read |
| choosing what to delete (`ui_rounds.py:94`) | *Delete › choose* | **Choose what to delete** | ⚠ NOT a mechanical chop — *choose* alone says nothing |
| choosing what to fix (`ui_health.py:329`) | *Fix › choose* | **Choose what to fix** | ⚠ same |

**⚠ Three of the five need a written name, not a chop.** Chopping at the arrow produces *Run 3*,
*choose* and *choose* — two of them identical and neither meaning anything. The names above are
proposals; the owner vetoes or replaces them, but the requirement that they not be mechanical stands.

**⚠ EXPLICITLY NOT TOUCHED — the Health screens' headers are live status, not a title.** They read
*Health — run 3 · 5 selected · ~2 min*, *Scanning psx · 18/42*, *image 900/13012*
(`ui_health.py:91`, `ui_health.py:154-210`). The `·` separators are progress, not a breadcrumb, and
that progress has **no other home on those screens**. An implementer who treats every separator as a
subtitle deletes the only thing telling the owner the scan is still moving.

### R5.4 — The three overlay screens stop repeating "Row Stack", and two of them centre their caption

**Raised by the agent from the D7 ruling, then RULED by the owner 2026-09-15** — *"you don't have to
duplicate Row Stack right next to the wordmark… for the start menu only, you don't show anything…
for the other two, they are not aligned left, they are aligned in the middle."*

**The screens.** Three pass the literal string *Row Stack* as their header title — the Start menu
(`ui_popups.py:631`), the collection editor (`:796`) and the picture picker for a collection
(`:905`). Today that word sits immediately right of the *Row Stack* wordmark and reads as one thing.
Centred (R5.2), it would be the same words twice in one band.

**Each of the three also draws its own captioned panel below the header**, and that caption is the
screen's real title: *Menu*, *Edit 'Racing'* / *Remove 'Racing'?*, *Picture for 'Racing'*.

| Screen | Header title | Its panel's caption |
|---|---|---|
| Start menu | **empty** | *Menu* — **unchanged, stays left-aligned** |
| collection editor | **empty** | **centred** |
| picture picker | **empty** | **centred** |

**Done when.** None of the three shows the words *Row Stack* twice; the two named captions are
centred in their panel's title band; the Start menu looks exactly as it does today apart from the
removed header word.

**⚠ BLAST RADIUS — the caption is drawn by a function ELEVEN panels share. Read this before
centring anything.** `ui_theme.py:934 draw_panel_at()` draws every panel's caption at a fixed
left offset, and it is called by all of these: the game sheet pinned to the right of the games page
(`ui_gpage.py:537`), the tag filter, the collections panel, the new-collection keyboard, the Start
menu, the collection editor's remove and edit panels, the picture picker, a hotkey's value picker,
and the Yes/No confirm on a dangerous settings row (`ui_rows.py:1100`).

**Centring inside that shared function centres all eleven.** The owner ruled on two. The change is
therefore an OPTIONAL argument on `draw_panel_at`, default unchanged, passed by exactly the two
callers named above — never a change to the function's own default.

**Why the owner kept the Start menu's caption left-aligned is not recorded**, so do not "fix" it for
consistency. The observable difference: the Start menu's panel is a full-width LIST, and a centred
caption over a left-aligned list reads as detached; the picture picker's panel is a grid, where a
centred caption sits naturally. That is an observation, not his stated reason — if a later change
makes another list-shaped panel a candidate, it needs his word, not this paragraph.

---

## 6. The Collections row's two buttons read badly on some skins — INVESTIGATED, cause found

The owner reported: *"in the collections row there are some themes, like for instance the cobalt
theme, where the letters are a bit weird in Manage collections and New collection… I don't know if
that's because they have some shading… check that, and check if it happens in other places too, but
I want that fixed."*

**It is not shading. It is a missing contrast guard, and it is in five places, not one.** Measured
2026-09-15 against all 21 skins on disk, read-only, by re-implementing the program's own WCAG
contrast maths rather than running its code.

### The cause, in one sentence

**These are the only inks in the program drawn straight from a skin's colour token onto a themed
surface without passing through the two helpers that every other label already uses** —
`lit_ink(wanted, ground, floor)` and `ink_on(ground)` in `ui_theme.py`, which pull a colour until it
actually contrasts with what it is drawn on and fall back to the best available ink when it cannot.

In `ui_rows.py:645 _draw_action_tile()` the button's NAME is guarded (`name_ink = ink_on(ground) if
active else lit_ink(C["muted"], ground, 4.5)`, line 658) — and the sign, the ring and the sub-line
beside it, three lines away, are not. That is the whole defect.

### Why cobalt, specifically

Cobalt is the **only** skin of 21 whose `inset` surface — the well those two buttons are drawn in —
fills itself from the `muted` token: `"fill": ["gradient", "muted", "plate"]`. The unfocused button's
sign is ALSO drawn in raw `muted`. So on cobalt it is muted on a muted-to-plate gradient:

| Where on the cobalt button | Contrast | Readable? |
|---|---|---|
| the ✚ / ☰ sign, unfocused, at the gradient's top end | **1.00:1** | the identical colour — invisible |
| the same sign, judged against the gradient's midpoint | 1.12:1 | no |
| Manage's sign and ring when focused (`tag`) | 1.80:1 | no |
| New's sign and ring when focused (`ok`) | 1.36:1 | no |

A button whose edge and symbol are near-invisible while its name is sharp is exactly what "the
letters are a bit weird" describes from the outside — the name is left floating with a ghost of a
box around it.

⚠ **Unproven, and it must be confirmed by eye before this is called done:** the measurements prove
the SIGN, the RING and the SUB-LINE fail. The NAME itself is guarded and measures fine. Whether the
owner's "weird letters" are the name or the marks around it cannot be settled from the code —
**show him a cobalt screenshot after the fix and get his word.**

### R6.1 — Every ink drawn on a themed surface goes through the contrast helpers

**Requirement.** The five unguarded spots below are changed to pick their ink against the surface
they sit on, using the helpers that already exist. No new mechanism, no new tokens, no skin edits —
the skins are not at fault; the drawing code is.

| # | Where | What is drawn raw | Skins that fail below 3:1 today |
|---|---|---|---|
| 1 | `ui_rows.py:644` `_action_sign` ink, unfocused (`C["muted"]`) — also the sub-line at `:680` | the ✚ / ☰ mark and the line under the button's name | **5** — cobalt 1.12, heirloom 1.24, slate 1.24, filament 1.37, brushed 2.80 |
| 2 | `ui_rows.py:644` the same ink, focused on Manage (`C["tag"]`) | that mark **and the ring round the button** | **6** — filament 1.05, heirloom 1.12, cobalt 1.80, shell 2.25, blossom 2.37, brushed 2.48 |
| 3 | `ui_rows.py:644` the same ink, focused on New (`C["ok"]`) | same | **5** — filament 1.27, cobalt 1.36, heirloom 1.67, brushed 2.39, shell 2.52 |
| 4 | `ui_rows.py:745` (`C["muted"]`) | the words *no picture* on a card whose artwork is missing | **5** — silver 1.01, jade 1.18, platinum 1.38, lcd 1.50, sonique 2.28 |
| 5 | `ui_theme.py:953` (`C["muted"]`) | the count or size at the right of any panel's title band | **3** — silver 1.01, heirloom 1.24, platinum 1.38 |

**Also found, one skin only, same cause:** `ui_popups.py:653`, the line *"Buttons on the screen
behind this menu"* drawn in `C["tag"]` on the Start menu's panel — 1.70:1 on slate.

⚠ **The ring is not decoration.** Spots 2 and 3 set the button's EDGE as well as its symbol
(`ui_rows.py:652`). On six skins the focused button has no visible edge, which is what makes it stop
reading as a button at all.

**Done when.** `_action_sign`'s ink, the action tile's sub-line, the *no picture* label and the
panel's right-hand count all clear 3:1 on every skin in `skins/`, measured — and the owner confirms
the cobalt Collections row by eye.

### R6.2 — The skin checker gains these five checks — RULED (D9)

**Requirement.** `theme_contrast_failures()` (`ui_theme.py:364`) — the ONE place the contrast floors
live, which both `skins.py --check` and the program's own selftest call — gains a check for each of
R6.1's five spots, held to the same 3:1 floor R6.1 must meet. ⚠ It lands AFTER the R6.1 fix in the
same change: added first, it reports six of the owner's own skins as failing for a fault that is in
the drawing code, not in them.

`python skins.py --check` is what the owner runs after dropping a new skin in, and the owner has a
standing instruction to run it after any skin or token change. It tests **five** colour pairs
(`ui_theme.py:364 theme_contrast_failures`) plus the optional artwork roles. **None of the five
spots above is among them.** So every failure in the table passed the check, on every one of the 21
skins, every time it has been run.

Fixing R6.1 without this leaves the cause half-fixed: the drawing code stops being wrong today, and
nothing stops the next skin — or the next new label — from reintroducing it.


---

## 7. Order of entries — every menu this document touches (owner instruction, 2026-09-15)

> *"in every menu touched in this review, review the order of the entries, so they make sense (see
> network now, it's ordered 'correctly')"*

### The standard, taken from the menu the owner named

Network is the reference because it already obeys owner **ruling 8** (`docs/menu-absorb-rulings.md`):
*"put network details right after join a network · put change password right under it · put memory
cards close to the USB entries"* — **ordering is by SUBJECT, not by kind. A setting sits next to the
thing you do with it.** Network is three such pairs:

| Network today | The pair |
|---|---|
| Wi-Fi · Manage Wi-Fi · Network details | the radio, then joining, then what you joined |
| Remote access · Change remote password | the thing, then its password |
| Bluetooth (BT) · Pair BT device | the radio, then pairing |

**No card is reordered by kind** (all switches together, all actions together). That is the failure
mode this standard exists to prevent.

### The verdict, menu by menu

| Menu | Order after this document | Change needed? |
|---|---|---|
| **Network** | unchanged | **No** — it is the reference |
| **Themes** (was Look) | alphabetical by skin name | **No** — already alphabetical, and it is a list of interchangeable looks with no pairs to make. `ui_theme.py:443` sorts them; the one folder above them is removed by R2.1, so nothing else is in the card |
| **Emulators** | alphabetical by readable console name | **No** — settled by D1/D2. A list of 39 unrelated consoles has no subject pairs; findability is the whole job |
| **the emulator pop-up** (new, R1.1) | the console's default FIRST, then the alternatives in the order the console itself lists them | **No, but state it** — see R7.1 |
| **Library** | six rows, unchanged order | **No** — it already reads as three pairs. See R7.2 |

### R7.1 — The emulator pop-up lists the default first

**Requirement.** Inside the pop-up (R1.1), the console's default emulator is the FIRST line, and the
alternatives follow in the order the console's own configuration lists them.

**Why, and why NOT alphabetical.** This list does a different job from the Emulators card. The card
is a list of 39 consoles the owner scans to FIND one — alphabetical wins (D1). The pop-up is a short
list he opens having already decided something is wrong, to pick an alternative to what he has —
default first states "this is where you came from" before offering anywhere to go, and R1.2 marks it
as the default besides. Sorting it alphabetically would scatter the one entry that is not like the
others.

**This needs no work.** The console already lists its emulators default-first; keeping that order is
doing nothing, and the requirement exists so nobody "tidies" it into alphabetical later.

### R7.2 — The Library card's order is correct and must not be changed

**Requirement.** The six rows keep the order they are in. Recorded here because the renames of R4.1
make the pairing visible for the first time, and an implementer re-reading a renamed card is exactly
who would decide to "tidy" it.

| # | Row (after R4.1) | The pair it belongs to |
|---|---|---|
| 1 | See duplicates | **find copies you do not want → get rid of them.** Duplicates is where marking usually starts |
| 2 | Delete marked | |
| 3 | Game lists health | **check the lists → read what the checks found.** Now obvious from the names; it was not before |
| 4 | Health reports | |
| 5 | Resume from last game | **the last game you played → forget the last games you played.** One reads that history, the other wipes it |
| 6 | Clear last played | |

Three pairs, the same shape as Network. Ruling 8 is satisfied without moving anything.

**Observation, NOT a change — the owner's call, and nothing in this document acts on it.** Row 5,
*Resume from last game*, is the only row on this card that is not about the game library at all: it
is a power-on behaviour (the console starts straight into a game instead of showing Row Stack). It
sits here because it pairs with row 6 on the words "last played", which is a real link. If the owner
ever wants it on the Device card instead, row 6 should move with it or the pair breaks.


---

## 8. The loading picture — Row Stack's own, the small spinning unicorn

> **Numbering reservation.** §§ 1-8 and D1-D29 belong to this session; §§ 20-22 and D30-D42 to the
> second session that took the same dictation into this file on the same day. A third writer claims
> §§ 30+ / D50+, never the next sequential number
> (`areas/gaming/vintage/r36h/memory/20260915-i-two-sessions-one-dictation-collided-in-one-file.md`).

The owner, thinking aloud and explicitly undecided: *"the loading Row Stack icon — not the loading
the system icon, which is the unicorn, but also the same unicorn, the one that is loading Row Stack,
that appears small. I don't like the way it's styled… everything is so stylish, and this does not
inherit any colour of the theme. Maybe instead of the unicorn we could get a controller that we
already have, like a Super Nintendo controller… the idea was to get something related to gaming, but
it's spinning so it's loading, and have the square around the icon inherit the theme colours."*

### ⚠ WHICH unicorn this section is about — the owner corrected an agent on exactly this

**There are TWO loaders on this console and they show the SAME unicorn.** The owner's words: *"I'm
not talking about the big unicorn that renders when the system starts. I'm talking about the small
unicorn that is the loader of our program, of Row Stack. It's a different thing, it's the same
unicorn, two different loaders."*

**They do NOT share a file.** Measured on the console, read-only, 2026-09-15 — the owner asked
directly whether the two are the same file, and they are not:

| | 1 — the SYSTEM's loader | 2 — ROW STACK's own loader |
|---|---|---|
| What draws it | **Plymouth**, a system program that runs before anything else | **Row Stack itself** (`ui_theme.py:1300`) |
| When | the ~13.6 s while the console powers up; stays until `app.py` closes it (`RowStack.sh`) | while the program loads and scans the library |
| Its pictures | `/usr/share/plymouth/themes/unicorn/` — **27 separate numbered PNGs** (`progress-0.png` …), ~29 KB each | `/roms/tools/RowStack/assets/loading.png` — **ONE file**, a 24-frame sprite sheet, 314,684 bytes |
| Which disk, whose | the Linux system partition, owned by `root` | the game card, owned by `ark` |
| Checksum | `c9b42f0f5954e8b7aacfdbcf509605a8` (frame 0) | `770d017d47338ffdad29a6c8fa89b739` |
| **In scope for § 8?** | **NO** | **YES — this section is only ever about this one** |

Same unicorn *drawn twice*, into two formats, for two programs. Changing one changes nothing about
the other. The splash pictures go into Row Stack's own `assets/` folder and **Plymouth never reads
them.**

**Where #2 lives in the code, and there is exactly one place:** `ui_theme.py:1300`, inside
`draw_loading()` — a 150px sprite cut from `assets/loading.png`. The sprite is blitted nowhere else
in the program. Grep `blit("loading"` to confirm before assuming otherwise.

**⚠ And this is the join an agent will get wrong:** `draw_loading()` has TWO branches for the SAME
screen. Line 1286 draws a full-screen picture if one is installed; line 1300 draws the small unicorn
when none is. **They are not two screens — they are two modes of loader #2.** So the splash-art run
below, which installs those pictures, and the owner's complaint about the small unicorn, are the
same screen. Loader #1 (Plymouth) is untouched by either, and that run says so itself.

### ⚠ FIRST — most of this is already a live run. Do NOT restart it.

**`../splash-art-20260915/` is replacing this exact screen, with the owner's rulings already taken
and a pilot already judged.** Read its `read-first.md` before touching § 8. Settled there, by him,
the same day:

- The unicorn goes. It is replaced by **pixel art of famous retro games, a different picture every
  launch**.
- **A curated set baked into the deploy package** — he picked this over two alternatives.
- **Pixel art, never screenshots** — *"It can be fan art. Maybe we'll only find fan art and that's
  okay."* The 18,733 scraped library images were checked and ruled out: every one is a Skraper mix
  composite with a photographic 3D box render baked into it.

**His "maybe a Super Nintendo controller" here is superseded by his own ruling there.** It was him
thinking aloud in this dictation and a decided direction in that run. Recorded, not actioned. ⚠ Get
his word before anyone builds a controller pictogram.

### [VOID] R8.1 — The NEW requirement: the frame around the picture takes the skin's colours

> ⚠ **VOID (marked 30 Nov 2026): voided by R28.1 (D61), further down this page.**

**This is the one thing today's dictation adds that the splash-art run does not cover, and the two
fit together exactly.**

That run's pilot found most candidate pictures scale by a whole number to something that fits
**inside** 640×480 rather than filling it — its words: *"the leftover is a centred margin, not a
distortion, and a framed picture on a background reads as deliberate."* **That margin IS the owner's
"square around the icon", and he is now saying it must inherit the theme colours.** The run created
the frame; it never said what colour it is.

**Requirement.** The margin around the splash picture, and the frame that defines it, are drawn from
the skin's surface roles — like every card and panel in the program — so the loading screen changes
with the skin even though the picture inside it cannot.

**Why the picture itself cannot be themed — a hard limit, not a preference.** A picture can only be
re-coloured by the skin if it is a flat single-colour silhouette. Pixel art of a famous game is not,
and Row Stack's own code says what happens if you try (`ui_rows.py:701-704`: *"artwork is
photographic and a colour-mod would destroy it"*) — which is why detailed tiles get a halo behind
them rather than a tint. **The frame is therefore the ONLY part of this screen that can carry the
theme**, which is exactly what the owner asked for.

### [VOID] R8.2 — The caption and the progress bar move onto the themed frame

> ⚠ **VOID (marked 30 Nov 2026): voided by R28.1 (D61), further down this page.**

**Requirement.** The caption and the progress bar sit on the themed margin, not on a scrim laid over
the artwork.

Today they sit on a dark scrim band over the picture for a documented reason (`ui_theme.py:1234`:
the pictures are busy and light in places, and white text on a pale wall is unreadable). Once the
picture is framed rather than full-bleed, the margin is a themed surface with a known ground — so
the text is inked against it properly and the scrim band, which exists only to rescue unreadable
text, is no longer needed.

### R8.3 — RULED: ONE new icon, an hourglass, drawn in the house style

**Owner ruling 2026-09-15, his third and final position on this** — *"instead of cycling icons,
let's just — I want to create an icon of an ampoule and use as reference other icons of the theme.
The icons that I like the most are the Last played icon, the Favorites icon… and not the most, but
icons that can be used as reference, the Fighting icon and the Sports icon. Using those also as
reference, create the ampoule and use this icon in the loading screen, and the wheel spinning around
it."*

**"Ampoule" means HOURGLASS** — Portuguese *ampulheta*. Confirmed with him directly, against a potion
vial (*ampola*) and a lightbulb (French *ampoule*), because the three look nothing alike and the word
alone could not settle it.

**Requirement.** One new icon is drawn: an hourglass, in the same house style as Row Stack's existing
artwork. It is the picture inside the themed frame on the loading screen (R8.1), with the ring
turning around it (R8.4). It does not change or cycle — it is a single, fixed picture.

**The four style references, in his words and his order of preference:**

| Reference | What that icon actually is | Why he named it |
|---|---|---|
| `played` — Last played | a perfectly round brass alarm clock, cream enamel dial, bold dark hands and hour marks, two bells on top | one of the two he likes MOST |
| `favorites` — Favorites | a gold star medal hanging from a short striped ribbon | the other one he likes most |
| `fighting` — Fighting | a pair of red leather boxing gloves with white laces | named as a style reference, not a favourite |
| `sports` — Sports | an orange basketball dropping through a hoop and its white net | named as a style reference, not a favourite |

**⚠ Follow the established method — this is not a free-hand drawing job.** Read
`../../icons/CLAUDE.md` BEFORE making the picture. Passing the owner's favourite tiles to the image
model as style REFERENCES is a proven, owner-tested technique with its own run record
(`../icon-reference-test-20260915/`): 28 live pictures were remade that way on 2026-09-15, and both
`favorites` and `sports` were themselves made with references (clock + skull). ⚠ **`icons.py gen` is
a PAID image call.**

**⚠ An hourglass was in this icon set once and was REMOVED. That is NOT a reason to refuse this
one.** `../../icons/subjects.md` records it: the `cassette` tile *"replaces `hourglass` — an hourglass
and `played`'s clock were two timepieces in one set."* That reason was about two tiles sitting in the
same carousel row. **The loading screen is not that row**, and the owner has ruled for an hourglass
there knowing the clock is one of its four references. No file from the old one survived — this is
drawn fresh.

**⚠ Where it lives needs the owner's nod before it is invented.** Every picture in `icons/` today is
a carousel tile. This is the first that is not — it belongs to a screen, not to a row. Its folder and
its name follow `../../icons/CLAUDE.md`; where that file has no answer, this is a NEW convention and
the vault requires the owner to agree it and it to be written down BEFORE it is applied. Do not
improvise a folder.

**Superseded on the way here — recorded so nobody reopens any of them:**

| Position | Outcome |
|---|---|
| Cycle the program's 115 existing tiles, one per second | **his own idea, then withdrawn by him** in favour of this one |
| Cycle the old flat pictograms, which DO take the skin's colour | **rejected** — *"totally shit idea. The pictograms look like shit."* See R8.5 |
| A single new flat, skin-inked controller icon | superseded |
| Keep the unicorn, theme only the frame | superseded |

### [VOID] R8.4 — A themed ring turns around the picture

> ⚠ **VOID (marked 30 Nov 2026): voided by R28.1 (D61), further down this page.**

**Requirement.** A ring or arc drawn in the skin's colours rotates around the framed picture for as
long as the screen is up. The picture itself does not rotate.

**Why the ring and not the picture.** A recognisable object tumbling on its own axis reads as a
glitch rather than as progress. Since R8.3 settled on ONE fixed picture rather than a cycling one,
**the ring is now the screen's only continuous motion** apart from the progress bar — it carries
the whole "still working" signal, so it must keep turning for as long as the screen is up.

⚠ **An hourglass has an obvious second option the owner has NOT been asked about:** sand falling
inside it, or the glass flipping over. He ruled for a ring around the icon and that is what is
built — do not substitute an animation inside the picture without asking him first.

**Already there and kept:** the rainbow progress bar under the caption, which the code records as the
thing that tells the owner the console is alive rather than hung (`ui_theme.py:1237`).

### R8.5 — The flat pictograms are deleted — OWNER RULING, NOT EXECUTED HERE

**Owner ruling 2026-09-15:** *"the pictograms look like shit. They're the old ones, right? They're
just flat pictures. They can be deleted."*

**Confirmed — they are dead, and his read is right:**

| Check | Result |
|---|---|
| Does the program ever draw them? | **No.** `is_flat_tile()` (`rows.py:176`) gates that path on `FLAT_TILE_PREFIXES`, which is an **empty tuple** (`rows.py:170`) — the test can never be true |
| Is anything else reading the folder? | **No.** The only reference is `assets/make_tiles_from_theme.py`, which calls it *"the originals… backed up on first run"* |
| Are they on the console? | **No.** `/roms/tools/RowStack/assets/` holds no `tiles-pictograms/` — verified on the device |
| Size | 340 KB, PC-only |
| Recoverable if wrong? | **Yes** — tracked in git |

**⚠ NOT executed by this session, deliberately.** It is a delete, and a delete of a folder whose own
build script calls it a backup. It is recorded here as the owner's ruling for whoever executes § 8.
Whoever does it removes the folder AND the now-meaningless backup logic in
`assets/make_tiles_from_theme.py` in the same change — a backup path pointing at a folder that no
longer exists is worse than either state.

**Adjacent, NOT ruled, surfaced only:** `assets/hero.png` is in exactly the same condition — decoded
on every launch for a while with nothing drawing it, now unused but still on disk **and still shipped
to the console**. `ui_theme.py:497` says deleting it is "a deploy-manifest change for another wave".
The owner has not been asked about it and this document does not act on it.

### R8.6 — ⚠ Finding: he is judging a FALLBACK that was never meant to ship

`draw_loading()` has two paths (`ui_theme.py:1240`). Its first choice is a full-screen picture; the
unicorn runs **only when no picture is installed**, which the function's own docstring says in those
words. Ten pixel-art scenes already exist in the vault at `assets/splash/`.

**Verified on the console, read-only, 2026-09-15: `/roms/tools/RowStack/assets/` has NO `splash/`
folder.** They were never deployed. So the small spinning unicorn he dislikes is the fallback, every
time, and the screen designed to replace it has never once been on his device.

**What this means for the splash-art run:** the plumbing already exists and works — what is missing
is pictures on the card, not code to show them. ⚠ One known defect in that plumbing is recorded in
that run: the renderer's smooth scaling is on (`app.py:315`), which softens pixel art, so the splash
texture must be switched to hard-edged scaling or drawn at native size.

## Decisions — RULED (sections 1-2)

### [VOID] D1 — RULED: alphabetical

> ⚠ **VOID (marked 30 Nov 2026): BOTH console lists are ordered by USAGE, the unplayed consoles alphabetical below (the router `CLAUDE.md` of this program, before this move).**

The Emulators card is ordered **alphabetically**. This **strikes ruling R14** of
`docs/live/start-menu-rulings.md`, which chose most-used-first over alphabetical
on 2026-09-14. R14 is superseded, not forgotten: anyone reading it must read this line too.

**Why the reversal is right, for whoever doubts it later:** R14 assumed this was a list the owner
browses, so the consoles he plays most should float up. It is not. It is a list he opens already
knowing which console he came to fix, because a game on it ran badly. For that job a fixed,
predictable position beats frequency, and a frequency order actively hurts — it puts the same
console somewhere different every time his favourites change.

### D2 — RULED: readable console names

The rows show readable console names — *Nintendo 64*, *PlayStation*, *Sega Master System* — not the
card's folder names (`n64`, `psx`, `mastersystem`). The alphabetical sort of D1 is **on the readable
name**, which is what the owner reads.

**Source, already in the program:** `labels.py`, `system_name()` — the same table the games page
already uses. `_sync_emulator_items()` is the one place that sets a row's name to the raw folder id
and never translates it.

**Not in conflict with ruling 7.** Ruling 7 ("real emulator and core names, never a made-up friendly
name") governs the **emulator** options inside the pop-up. Those stay raw and exact —
`standalone-Glide64mk2`, not "the sharp one". Only the **console** the row names becomes readable.

### D3 — RULED: dot for in-force, the word "default" on the default line

Inside the pop-up: `●` marks the emulator **in force right now**; the word **default** appears on the
line that is the console's default. Both appear at once, and land on the same line until the owner
picks something else.

The `●` half is already a convention the program has taught the owner — the game-list filter pop-up
uses it for exactly this meaning.

### D4 — RULED: drop it. The switch is dead, and the evidence says so plainly

*While it starts up* is removed whole, both rows, and **Video at power-on is not rescued** — no move
to the Device card, no replacement row.

**Verified on the console 2026-09-15, read-only,** in answer to the owner's own question "is video at
power-on being used?" — the answer is **no, and it could not be even if switched on**:

| Check | Result |
|---|---|
| `systemctl is-enabled play-video.service` | `disabled` |
| `systemctl is-active play-video.service` | `inactive` |
| The video it would play — `/boot/logo.mp4`, per the service's own `ExecStart` | **Does not exist on the console** |
| What the on-switch script does | `systemctl enable play-video.service` **and restarts EmulationStation** |

So the row offered to switch on a service that would run `ffplay` against a missing file, and the
act of switching it on restarted a program that, since the standalone change of 2026-09-15, no
longer runs this console at all. The owner's read — "inheritance from old tools, useless" — is
correct on both counts. Nothing on the console is touched: the service stays disabled exactly as it
is, it simply stops having a row in Row Stack.

---

## Decisions — RULED (sections 3-5), 2026-09-15

### D5 — RULED: it was six names. *Game lists health* is ONE name

The owner read his Library-card names from written notes without the console in front of him:
*"see duplicates, delete marked, game lists, health, health reports, resume from last game, clear
last played"* — **seven names.** The card has **six** rows.

| Option | What it means | What it costs |
|---|---|---|
| **(a) It is SIX names — "Game lists health" is one name for row 3** ← recommended | The list maps one-to-one onto the six existing rows, in their exact current order, with *Check the lists* becoming *Game lists health* | Nothing. It is also the only reading under which the count and the order both come out right |
| (b) It is SEVEN — "Game lists" is a new row he expects | A seventh row is added to the Library card | **Outside this document's scope.** Nothing in Row Stack today opens "game lists" as a destination; this would be a new feature, not a rename, and it needs its own design and its own ruling |
| (c) It is seven and "Game lists" replaces a row elsewhere | Something moves onto the Library card from another card | No card in the System row has a row that fits — the full inventory was checked 2026-09-15 |

**Owner ruling: (a)** — *"game lists health is one"*. Under (a) the seven spoken names collapse to six and land on the six rows
**in the order he read them, which is the order they are in today** — see duplicates, delete marked,
game lists health, health reports, resume from last game, clear last played. That is too exact to be
coincidence. But it rests on hearing "game lists health" as one phrase, so it is his to confirm.

No row is added to the Library card. § 4 is the six renames and nothing else.

### D6 — RULED: *Game lists health* / *Health reports*

The owner's doctrine, his words, from `docs/menu-absorb-rulings.md`:
*"word it so someone who does not know how the console works can tell what it does and when to reach
for it."* And ruling 7: *"names must be true, not merely short"* — with his own invitation attached:
*"a proposed rename is a hypothesis to check against the code… He will accept 'no, because' when the
reason is a fact."*

**The fact:** *Health* names the code, not the job. `health.py` is what the engine is called
internally. A row labelled *Health* tells someone nothing about what it does (looks through the
console's game lists for entries pointing at games that are gone, missing pictures, and things that
are not games) or when to reach for it (after adding or moving games, or when a list looks wrong).
The name it replaces, *Check the lists*, says both.

**But the owner's instinct behind it is right, and the current names are worse in a different way.**
*Check the lists* and *Past checks* are two rows about the same thing, and nothing in either name
says so. *Health* / *Health reports* makes the pairing unmissable. That gain is real and should not
be lost.

| Option | Rows 3 and 4 read | What it costs |
|---|---|---|
| **(a) "Game lists health" / "Health reports"** ← recommended | Names the subject (the game lists), names the job (health), and pairs with row 4 through the shared word | Longer than a bare *Health* |
| (b) "Health" / "Health reports" as dictated | Shortest; the pairing is obvious | Row 3 stops telling anyone what it does; it is the only row in the System row named after the code rather than the job |
| (c) Keep "Check the lists" / "Past checks" | No change | The two rows stay unrelated to the eye, which is the problem he is trying to fix |

**Owner ruling: (a).** One answer settled both decisions, as expected — the name he confirmed at D5
IS the name that passes his own doctrine. Row 3 reads **Game lists health**, row 4 **Health
reports**: the subject is named, the job is named, and the two rows are visibly a pair.

### D7 — RULED: centred on the screen

The header is not symmetrical: the Row Stack wordmark sits at the left, and the Wi-Fi, battery and
attention marks at the right take less width than the wordmark does.

| Option | What it looks like | What it costs |
|---|---|---|
| **(a) Centred on the screen** ← recommended | The title sits at the true middle of the header, which is what the eye reads as centred | A long title could run under the wordmark or the marks, so it must be clamped — it stops at whichever side it would touch first |
| (b) Centred in the gap between the wordmark and the marks | Can never collide with anything | Reads as slightly right of centre, always, because the left side is wider. It looks like a mistake rather than a choice |

**Owner ruling: (a)** — *"centered against the screen"*. The clamp is still built: it is a few lines
and only ever fires on a title longer than any in the program today (the longest is *Collections*).

⚠ **This ruling is what surfaced R5.4** — three screens pass the literal string *Row Stack* as their
title, which reads as one thing beside the wordmark today and as the same words twice once centred.

### D8 — RULED: yes. One header design in the whole program

The owner described the main carousel — the screen with the console tiles, where the header reads
*Consoles* and then *Nintendo · Nintendo 64*. Several **inner** screens put two things in the header
too, but differently: they pass one string joined by an arrow — *Library › Duplicates*, *Reports ›
Run 3*, *Row Stack › Volume*.

| Option | What the inner screens' headers read | What it costs |
|---|---|---|
| **(a) Flatten them too — keep only the part after the arrow** ← recommended | *Duplicates*, *Run 3*, *Volume* | *Run 3* alone does not say a report is being read. Two or three of these need a hand-picked name rather than a mechanical chop |
| (b) Leave inner screens exactly as they are | No risk; the change stays where he pointed | The header is then centred and single on one screen and left-aligned with an arrow on others — two header designs in one program |
| (c) Flatten them and move the dropped part to the bottom status strip | Nothing is lost, and the strip is where he already moved the position counter on 2026-09-14 | The bottom strip already carries a count or a size on most of these screens |

**Owner ruling: (a)** — *"yes, one header only"*. The five affected screens, and the three that need
a written name rather than a chop, are listed in **R5.3**. ⚠ That requirement also names what must
NOT be swept up in this: the Health screens' headers are live progress with no other home on the
screen, not breadcrumbs.

## HANDOFF — read this before building sections 20, 21 and 22

Written 2026-09-15 by the session that took the owner's dictation for the Device card, the Start
menu and their row order. The owner is taking this to a **building** agent next. This block is the
cold start: everything that session knew and that is not already a requirement below.

### What is being handed over, and what "done" looks like

Sections **20** (Device card), **21** (Start menu) and **22** (row order for the three menus § 7 could
not cover) — eleven requirements and rulings **D30-D42**. Done = the Device card, the Screen and
sound card, the Emulators card and the Start menu match §§ 20-22 on the owner's handheld, every
self-check passes on the device as well as the PC, and the owner has seen it.

**Sections 1-19 and D1-D29 are NOT this handoff.** The other session captured §§ 1-8 and D1-D10 in this same file
from the same dictation session. They are equally ruled and equally buildable; they simply were not
written here. **§ 22 depends on § 7** — read § 7 first, it holds the ordering standard.

### Status: nothing is built, nothing is open

- **No code was written.** Not one file under `rowstack/` was modified by this session.
- **The console was not modified.** Every device fact in §§ 20-22 came from read-only commands.
- **Nothing was committed to git.** The vault working tree carries other sessions' uncommitted work;
  scope any commit to the exact paths you touched (`git commit -- <path>`), per the vault's rules.
- **Every question is ruled.** D30-D42 are all settled. Two questions were open mid-session (how the
  screen rows land on Screen and sound, and whether the tool-menu-tidying row survives); both were
  ruled by the owner the same day and are recorded as **D40** and **D41**.

### ⚠ Another session may be editing this very file

Two agents wrote into `requirements.md` at the same time on 2026-09-15, from the same dictation. It
produced **duplicate section numbers and a duplicate decision number** before it was caught and
repaired. Consequences for you:

- **Re-read the file before you edit it**, and if an edit is rejected for "file modified since read",
  re-read and re-apply only your own change — never restore the file from an older copy.
- **Decision numbering is split on purpose:** §§ 1-7 use D1-D29, §§ 20-22 use D30-D47. Keep it.
- During the repair, the other session's **D9** was briefly renumbered and re-pointed at the wrong
  section, then restored. If any reference looks like it points at a section that does not discuss
  it, that is the residue — check both sections before trusting it.

### The device, and how to reach it

- **It was reachable over SSH at the time of writing** and was left that way. Address `10.0.50.34`,
  user `ark`. The full procedure, including the scripted client, is
  `areas/gaming/vintage/r36h/procedures/console-ssh.md`. Read it before connecting.
- ⚠ **Remote access does not survive a reboot.** The owner must re-enable it on the handheld after
  every restart — including one you trigger. Plan work so you are not stranded mid-change.
- ⚠ **The device's file-transfer service is broken.** Use the procedure's own `put` / `get` / `py`
  commands, which move bytes over the ordinary command channel and verify checksums both ends. Do
  not reach for `sftp` or `scp`.
- ⚠ **Card 1 is 98 % full — 6.1 GB free.** On 2026-09-15, 390 KB of deploy backups pushed it under
  its reserve and Row Stack could not create its log: three crashes and a drop to the rescue boot
  menu. **Check free space before writing anything to the card**, and keep deploy backups on the PC.

### What this session actually verified on the device, so you do not redo it

All read-only, 2026-09-15:

| Checked | Result |
|---|---|
| Where the memory cards really are | `/mnt/sd1_internal` (229 GB, 98 % used) and `/mnt/sd2_external` (51 GB, 28 % used). `/roms` is a **merged view** of both (279 GB, 43 GB free); `/roms2` is an empty folder with nothing mounted on it |
| Why the stock device screen shows nothing for the cards | It reads `/roms` and `/roms2` — see R20.2. **Cause found, and deliberately not fixed** (D34) |
| The system version file the stock screen reads | `/home/ark/.config/.VERSION` is **absent**, which is why it prints "Unknown" — hence D36 |
| The backup scripts | Read in full. `/roms/backup/` is **empty**, dated Dec 2024 — never used. Full findings in R20.6 |
| Memory, temperature, system version | 897 MB total / 637 MB available; 52.1 °C; Ubuntu 19.10, kernel 4.4.189 |
| Whether the console can suspend | `/sys/power/state` reads `freeze mem disk`. **The owner then tested the power button himself** and confirmed a short press sleeps the console — which is what retired the Sleep row (D38) |

### Declared gaps — things this session did NOT verify

State these to the owner rather than guessing, or verify them yourself as your first step:

1. **Whether `tools_tree()` and `_sync_tools_items()` have any caller other than the row R20.7
   deletes.** R20.7 says to delete them; **check first**. Same for the "is this the Tools card" branch
   in `ui_rows.py` — it was read about in the 2026-09-14 plan document, not read in the code.
2. **Whether any self-check beyond `settings.py:1899` names the `screen`, `resets`, `backup` or
   `sleep` keys.** Those four rows move or go; any assertion naming them breaks. The one at
   `settings.py:1899` was read and is certain; the others were not searched for.
3. **How the Screen and sound card renders seven rows.** It holds three today. Seven was judged to
   fit one screen from the row height, not from a screenshot.
4. **Whether suspend actually resumes cleanly.** The owner tested the power button; nobody tested
   `systemctl suspend` from the menu row. This does not block anything — D38 deletes that row.

### What was tried and rejected, so it is not retried

- **Investigating the zero-storage bug on the device.** Ruled out by the owner (D34): the pop-up in
  R20.1 computes storage itself, so that screen leaves every path he walks. The cause is recorded in
  R20.2 anyway, because the replacement must read different paths.
- **Keeping "Every tool on the card" as an emergency escape hatch.** This session argued for keeping
  it and was wrong: the rescue boot menu covers the case. Full reasoning in R20.7. Do not re-argue it.
- **Making the backup rows work rather than deleting them.** They cannot be driven from inside Row
  Stack — they are press-A-on-a-text-screen scripts. R20.6.
- **Binding the Select button to switch the screen OFF.** Designed, then dropped (D39). Select is now
  bound to something else entirely — it opens the Picture show (R21.3). The blanking design stays dead.
- **Deleting the screen saver.** Ruled, written up, then REVERSED by the owner the same day: it is kept
  and repurposed as the Picture show. ⚠ An earlier draft listed its code for deletion; that list is
  void and R21.1 says so. Do not act on any copy of it.
- **Reordering the Library card.** Proposed by this session, overruled by § 7 R7.2 with better
  evidence. § 7 wins.

### Suggested order of work

1. Read `rowstack/SPEC.md` § Status first — it is the live handoff for the program itself: what is
   deployed, the known traps, and the deploy recipe. Then `rowstack/CLAUDE.md`.
2. Read `docs/menu-absorb-rulings.md` — standing instruction before
   touching the System row. **R20.7 knowingly overrides one of its rulings.**
3. Read § 7 of this document before § 10.
4. Build § 20 and § 21 — they are independent of §§ 1-7 except that both touch `settings.py`.
5. Apply § 22's ordering in the same change, not afterwards.
6. Run every self-check on the PC, then again **on the device** — a past defect passed on the PC and
   failed on the handheld because it asserted something only true off-device.
7. The owner sees it and confirms. Nothing is done until he has.

### Still owed, from the other session's own notes

The row for this run folder in `archives/gaming-records/rowstack-build/_index.md` has not been written — deliberately, to avoid
colliding with the agent holding that folder. It is the last step of this document, not of the build.

---

> **Section numbering.** §§ 20-23 are a RESERVED BLOCK. Two sessions wrote into this file on
> 2026-09-15 from the same dictation and both numbered sequentially, producing two § 6s, two § 7s,
> two § 8s and clashing requirement ids. The other thread continues at § 9 and D10; this one lives
> at §§ 20-22 and D30-D42. Keep the gap.

## 20. System row → Device card

The whole card is restructured. Rows leave it for two other cards, two rows are deleted outright,
one row becomes a pop-up, and the order changes. Every requirement below is anchored to what the row
DOES, never to its wording today.

**The card after everything in this section, in order:**

| # | Row | What happens to it |
|---|---|---|
| 1 | About this console | becomes an in-program pop-up — R20.1, R20.2 |
| 2 | Buttons and sticks | unchanged |
| 3 | Front light colour | stays, now a lone row on the card — R20.4 |
| 4 | Date and time | moves down — R22.2 |
| 5 | Update the console | its folder collapses, the row moves up — R22.1 |
| 6 | Which handheld this is | moves to last — R20.3 |

**Leaving the card:** the screen settings (→ Screen and sound, R20.4) and Reset an emulator
(→ Emulators, R20.5). **Deleted:** Back up your settings (R20.6) and Every tool on the card (R20.7).

### R20.1 — "About this console" becomes a pop-up inside Row Stack

**Requirement.** The row that shows what is inside the console stops handing the screen over to an
outside program. Pressing A draws a Row Stack pop-up listing the facts, over the menu, in the live
skin. B closes it and the card is exactly where it was.

**Why.** Two reasons, and the second is the important one. It is faster — no handover to the text
console and back. And the screen it replaces is **broken**: it reports nothing for either memory
card (R20.2 explains why) and "Unknown" for the system version.

**Evidence, 2026-09-15.** `settings.py:436` declares the row as `"type": "app"` with
`"path": "./Tools/System/System Info.sh"`. An `app` row runs through `_script_cmd`
(`settings.py:1398`), which hands the script `/dev/tty1` — the console's plain text screen — and
clears it afterwards. On the device the script is third-party ("R36S System Info by Jason"), it
**downloads a panel database from GitHub** at every run, and it kills `gptokeyb` and `osk.py`
before drawing with `dialog`.

**What the pop-up shows** (owner rulings D30, D35, D36):

| Line | Source on the device, verified over SSH 2026-09-15 |
|---|---|
| Card 1 — size, used, free | `/mnt/sd1_internal` → 229 GB, 98 % used, 6.1 GB free |
| Card 2 — size, used, free | `/mnt/sd2_external` → 51 GB, 28 % used, 37 GB free |
| Both cards together | the merged view at `/roms` → 279 GB, 43 GB free |
| Memory | `/proc/meminfo` → 897 MB total, 637 MB available |
| Temperature | `/sys/class/thermal/thermal_zone0/temp` → `52083`, i.e. 52.1 °C |
| System | `/etc/os-release` → Ubuntu 19.10, and `uname -r` → kernel 4.4.189 |
| Which handheld | the same check the three model rows already carry (`settings.py:485-506`) |

**Explicitly NOT shown: the battery.** Owner ruling D30 — *"remove battery because battery is already
in the header"*.

**What has to be built.** A row type Row Stack does not have: a row that shows facts and takes no
input. Today the menu knows only `app`, `switch`, `choice`, `folder` and `theme` (the `SECTIONS`
tree in `settings.py`). Reuse the existing sheet-over-a-dimmed-page drawing rather than inventing a
second one — `ui_gpage.py:744 draw_gfilteropts()` and `draw_gsheet` are the pattern, the same one
R1.1 adopts for the emulator picker. **Read the values in Python** (`shutil.disk_usage`, reading the
two files above), never by calling out to the stock script.

### R20.2 — Why the storage numbers are wrong today, and what the pop-up must read instead

**Not a bug to fix — a reason the replacement must read different paths.** Owner ruling D34: the
stock screen is not investigated, because R20.1 takes it off every path the owner walks.

**Evidence, 2026-09-15, read-only over SSH.** `System Info.sh` asks for card 1 at `/roms` and card 2
at `/roms2` (its lines 254-255). On this console **neither is a memory card**: `/roms` is a
**mergerfs union — one merged view stitched from both cards** — and `/roms2` is an empty leftover
folder with nothing mounted on it (`grep -c roms2 /etc/fstab` returns `0`). The script resolves a
card by asking which physical disk backs the mount point; a merged view is not a disk, so it finds
none and reports nothing for both. The real cards are `/mnt/sd1_internal` and `/mnt/sd2_external`.

**Requirement.** The pop-up reads the two real card mount points for the per-card lines, and the
merged view for the "both cards together" line. **The merged figure is the one that governs whether
Row Stack can write at all**, which is why D35 keeps all three rather than only the two cards.

**Same evidence, same file:** the system version line reads `/home/ark/.config/.VERSION` (its line
257), and that file is **absent on this console**, which is why it prints "Unknown". Hence D36 — the
pop-up shows the underlying Ubuntu and kernel versions instead.

### R20.3 — "Which handheld this is" moves to the bottom of the card

**Requirement.** The folder holding the three handheld-model rows becomes the **last** row on the
Device card. Its contents and behaviour do not change.

**Why.** Owner, this session: *"which handheld this is should be the last one"*. It is the rarest
thing on the card — it matters only if the memory card is moved into a different machine — and all
three rows inside it are flagged dangerous.

**Evidence.** `settings.py:480` declares it; it sits third on the card today.

### R20.4 — The screen settings move to Screen and sound; the front light stays in Device

**Requirement.** The folder holding the picture settings moves off the Device card and onto the
Screen and sound card, **except the row that sets the colour of the little light on the front of the
console, which stays on the Device card as a plain row of its own.**

**Why.** Owner ruling D31, in his words: *"a lone row in the device. It's not the screen, it's a
light in the device."* The light is part of the console's body, not part of the picture.

**Evidence, 2026-09-15.** `settings.py:507` declares the folder, currently five rows: lift dark
colours (`gamma`), fine-tune the picture (`gamma_tune`), front light colour (`led`, line 521), DS
screen frame (`nds_overlay`), screen timing (`screen_timings`). The destination card is declared at
`settings.py:607` and holds three plain rows today — brightness, volume, sound output — **and no
folders at all**.

**Owner ruling D40: FLAT.** The four rows join the card as four more rows, making seven. **The
folder itself ceases to exist**, so there is nothing to rename — which also settles the problem that
its name stopped being true the moment the light stayed behind. Their order on the card is **R22.3**.

### R20.5 — "Reset an emulator" moves to the Emulators card

**Requirement.** The folder holding the per-emulator reset rows leaves the Device card and becomes a
row on the Emulators card. Its contents and behaviour do not change.

**Why.** Owner, this session: *"the part to reset an emulator should go to the emulators"*. It is
about emulators, and the Emulators card is now where emulator things live.

**Evidence.** `settings.py:564` declares it, built from the fixed `_RESETS` list — eight rows, all
flagged dangerous. The Emulators card is `settings.py:645`.

⚠ **TRAP, and it will silently eat the work.** The Emulators card declares `"items": []` and is
filled at runtime by `_sync_emulator_items()` (`settings.py:1085-1117`), whose last act is
`section["items"] = rows` — it **REPLACES the whole list**. A folder simply written into the card's
declaration is wiped on the first run and the owner sees nothing. **There is already a solved case of
exactly this**: `_ES_LOOK` (`settings.py:1140`) is prepended by the Look card's own sync function
for this precise reason, and its comment says so. Follow that pattern — the sync function prepends
the resets folder to the rows it builds.

### R20.6 — "Back up your settings" is deleted, both rows

**Requirement.** The folder and both rows inside it — the one that saves a copy and the one that
puts the copy back — are removed from the Device card. The scripts on the card are **not** deleted;
only the menu rows go.

**Owner ruling D33: delete.** Ruled after reading the actual script on the device, not from the
menu's description of it.

**Evidence, 2026-09-15, read-only over SSH — four findings, any one of which justifies it:**

1. **It has never been used.** `/roms/backup/` exists and is **empty**; the folder is dated
   5 Dec 2024. So the restore row currently restores nothing at all.
2. **It destroys the old copy first.** The script deletes `arkosbackup.tar.gz` before writing the
   new one, so a failed run leaves the owner with none.
3. **It writes to the fullest card.** It saves into `/roms`, and card 1 is at **98 % — 6.1 GB
   free**; the script's own failure message says it needs at least 1 GB.
4. **Its off-card copy never happens.** It copies to a second location only when `/etc/fstab`
   mentions `roms2`; on this console it does not, so the copy lives on one card — the same card
   holding everything it is meant to protect.

**For the record, what it would have saved** (so nobody re-creates it blind): Wi-Fi network details
including passwords, RetroArch settings for both the 32- and 64-bit builds, EmulationStation's
settings and custom collections, the N64 / DS / Amiga emulator configs and savestates, and the
timezone. **Not** games, **not** scraped artwork, **not** Row Stack or any of its data.

**It also could never have become a pop-up.** Both rows are press-A-on-a-text-screen scripts driven
by `buttonmon.sh`, which SPEC.md's own rule excludes from headless driving.

### R20.7 — "Every tool on the card" is deleted, and this supersedes the ruling of 2026-09-14

**Requirement.** The row that opens the console's own raw tool listing is removed from the Device
card, together with the code that builds it from disk and the self-check that forces it to exist.

**Owner ruling D32: delete.** ⚠ **This strikes an earlier ruling of his own** — the 2026-09-14
ruling recorded at `archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/plan.md` § *Why the raw browser stays*, which
deliberately kept the row as an escape hatch. Whoever builds this must not "restore" it as a
regression.

**Why the earlier reasoning no longer holds.** That ruling rested on one argument: if Row Stack will
not draw, the stock menu is the only way to repair anything. **The console has since gained a
different rescue path.** After three Row Stack crashes the handheld falls back to **BaRT**, a small
boot menu that appears instead of Row Stack, and its option 1 starts the real EmulationStation —
which carries the console's own stock tool menu (`reference/device.md:519-528`). The spare key
survives the deletion.

**One thing the owner believed that is NOT true, recorded so it is not re-litigated:** this row does
not open EmulationStation. It is a real folder drawn inside Row Stack, built by walking the card's
tool folder on disk (`tools_tree()`, `settings.py:1797`). What leaves Row Stack is *running* a tool
from it — that drops to the text screen, the same handover R20.1 removes.

**What has to be deleted with it:**

- the row itself, `settings.py:596`;
- `_sync_tools_items()` (`settings.py:1118`) and `tools_tree()` (`settings.py:1797`), which exist
  only to fill it — verify no other caller before deleting;
- the branch in `_load_section_items()` (`ui_rows.py`, per
  `archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/plan.md` § *What the code has to gain*) that tests "is this
  the Tools card" and reads from disk, if that test has no other user;
- ⚠ **the self-check at `settings.py:1899`**, `assert _find_item("tools") is not None, "the raw tool
  list must stay reachable"`. It is a deliberate guard and it becomes false. **Rewrite it to the new
  truth — assert the row is gone — never silently delete it.** Same discipline the existing
  Implementation notes set for the Look card's two guards.

**Owner ruling D41: the row above it goes too.** The row that tidies the console's own tool menu
maintains a menu the owner no longer has a route into, so it is deleted in the same change. That
leaves its folder holding a single row — see **R22.1**, which collapses it.

---

## 21. The Start menu — the Picture show, and sleep

⚠ **This section was REVERSED by the owner on 2026-09-15, after an earlier draft ruled the screen
saver deleted.** The saver is KEPT and repurposed. Only the Sleep row still goes. Anyone reading an
older copy, an older task text, or this session's earlier chat will find the opposite instruction —
**this section is the truth**, and D37 and D39 below record the reversal.

### R21.1 — The screen saver becomes the Picture show, and NOTHING of it is deleted

**Requirement.** The Start menu row stays. It is renamed **"Picture show"** (D43), and what it draws
changes: instead of the ROW STACK wordmark drifting over black, it shows **pixel artwork of famous
retro games, one after another in a loop**. Everything else about it — the row, the screen it pushes,
the fact that a press returns to where you were — stays as it worked then. (Since 2026-12-24 only Select
returns; Left and Right step through the pictures and every other button does nothing.)

**Why.** The owner: the old screen saver *"does not actually save anything"*, which is true and is
why an earlier draft deleted it. He then ruled the opposite and better use for it: the artwork being
produced for this program is worth looking at, and this is the screen that shows it. **Saving power
is not this feature's job** — that is sleep's job (R21.2), and the two are deliberately separate.

⚠ **DELETE NOTHING.** An earlier draft of this section listed `enter_saver`, `draw_saver`,
`saver_pos`, the `SAVER_*` constants in `ui_theme.py`, the `"saver"` branches in `app.py` and the
`saver_t0` state key for deletion. **That list is void.** Every one of them is the machinery this
feature now runs on: the screen that gets pushed, the return-to-where-you-were behaviour, and the
higher frame rate `app.py` already holds for this screen. The only thing that goes is the drifting
wordmark drawing itself, replaced by the picture loop.

**NOT this document's scope: the pictures.** Another agent owns the artwork and the wiring that feeds
it to this screen (D44). This section requires the row, the name and the Select binding — it does
**not** specify the picture set, its format, where it is stored, or how often the picture changes.
Do not design those here and do not duplicate that agent's work.

### R21.2 — The Sleep row is deleted

**Unchanged from the earlier draft; this is the one deletion that still stands.**

**Requirement.** The Sleep row leaves the Start menu. Turn off and Restart stay, each behind the
Yes/No confirm they have today.

**Why.** Owner ruling D38, after testing on the handheld: **a short press of the power button already
sleeps the console.** *"the power button, if clicked and not held, already does what sleep does."*

**Evidence.** The row is `settings.py:160`, one of the three in `POWER_ITEMS`, running
`systemctl suspend`. The console's kernel supports suspend (`/sys/power/state` reads
`freeze mem disk`, 2026-09-15), and the owner confirmed the button behaviour by pressing it.

**Recorded objection, overruled with reason.** The short-press-means-sleep behaviour is set by the
operating system, and this console has a list of behaviours that must be re-applied by hand after a
system update (`reference/device.md:530`). If an update reset it, both the button and the row would
be gone. The owner ruled delete anyway: the failure is noticeable at once and the row is one line to
restore. **Do not treat the objection as a reason to keep it.**

### R21.3 — Select opens the Picture show, on every screen

**Requirement.** Pressing **Select** opens the Picture show from anywhere in the program. Pressing
Select while it is showing returns to exactly where you were, which is what the screen already
does today. (As ruled here, any button did; since 2026-12-24 only Select does: Left and Right step
through the pictures and every other button does nothing.)

**Why.** Owner ruling D39. Select does nothing on the main screens — its old exit job was removed on
2026-09-14 — so the button is free, and the owner wants the artwork one press away rather than four
presses into a menu.

**On every screen, and B stays the way you close things.** The owner ruled earlier the same day, in
his words: *"I use B as close in popups... should blank in all screens"* — the instruction was about
Select working everywhere, and it carries to this. So Select loses the close role it has today at
`ui_popups.py:625` and `ui_popups.py:967`; B and Start keep it.

⚠ **The self-check at `app.py:1801` becomes false.** It asserts *"Select no longer exits (owner
2026-09-14)"* and that Select does nothing. Select now does something. **Rewrite the assertion to the
new truth — it opens the Picture show — never delete it.**

⚠ **What Select must NOT do.** An intermediate design in the same dictation session had Select
switching the backlight off on demand. **That design is dead** (D39). Select opens the Picture show;
it does not blank anything.

### R21.4 — The idle behaviour is untouched, and does not fire while the Picture show is up

**Requirement.** The automatic idle behaviour stays exactly as it is: 60 seconds with no button dims
the backlight, 3 minutes switches it fully off (`settings.py:780-785`, sequenced in
`app.py:1337-1368`). **It is suspended while the Picture show is on screen** — a picture show that
blanks itself after three minutes shows nothing.

**Why, in the owner's framing.** These are two different things and must not be confused: **sleep is
for idling** — walking away, saving the battery, handled by the power button — and the **Picture show
is for looking at**, which means the screen stays lit. *"to see a picture, you cannot have a black
screen."*

**Consequence, stated because it is the cost of the ruling.** A Picture show left running holds the
screen lit until the battery runs down. That is accepted: opening it is a deliberate act, Select
ends it (any button did until 2026-12-24), and the power button sleeps the console. **Do not add an unasked-for timeout to "fix" this.**

⚠ The idle dim-then-blank is **not** the screen saver and never was. It is the owner's own correction
of 2026-09-14 and it is what actually saves power. Touching it is out of scope.

## 22. Row order — the cards § 7 does not cover

**This section EXTENDS § 7, it does not compete with it.** The owner gave the same ordering
instruction to two sessions on 2026-09-15; § 7 was written by the other one and **its standard is
the standard** — order by SUBJECT, never by kind, per owner ruling 8 in
`docs/menu-absorb-rulings.md`. § 7 rules on Network, Themes, Emulators, the
emulator pop-up and Library. This section rules on the three menus § 7 could not see, because the
sections that change them (§ 20 and § 21) were being written at the same time: the **Device card**, the
**Screen and sound card**, and the **Start menu** — plus where the resets folder lands on Emulators.

⚠ **Library and Themes are NOT reordered.** An earlier draft of this section proposed reordering the
Library card; § 7 R7.2 rules the opposite with better evidence (the six rows are already three
subject pairs), and § 7 wins. Nobody should resurrect the reorder.

### R22.1 — A folder with one row left in it is not a folder

**Requirement.** When the deletions in this document leave a folder holding a single row, the folder
is removed and **that row moves up onto the card in its place**.

**Where it fires today: "Updates and upkeep" on the Device card.** It holds three rows. R20.7 deletes
"Every tool on the card" and D41 deletes "Tidy the tool menu", leaving only "Update the console". So
the folder goes and **"Update the console" becomes a plain row on the Device card**, keeping its
dangerous flag and its wording.

**Why.** A folder exists to spare the owner a long list. One row behind a chevron is a press that
buys nothing, and it hides a dangerous action one level deeper than it needs to be.

### R22.2 — Device card, final order

| # | Row | Why here |
|---|---|---|
| 1 | About this console (the pop-up, R20.1) | the one row you open to *look* rather than to change something |
| 2 | Buttons and sticks | the hardware you actually touch, and the card's most-used block |
| 3 | Front light colour | the other piece of the console's body — same block as the buttons (R20.4) |
| 4 | Date and time | housekeeping; needed only when the clock is wrong |
| 5 | Update the console | housekeeping, and dangerous — last before the identity row (R22.1) |
| 6 | Which handheld this is | ruled last by the owner (R20.3); rarest row on the card, all three rows inside it dangerous |

**What moved beyond the rulings already recorded:** Date and time drops from second to fourth, so the
two housekeeping rows sit together below the two body rows. Nothing else changes position.

### R22.3 — Screen and sound, final order

Seven rows after R20.4 lands its four flat (ruling D40), in two blocks, screen before sound —
the order the card's own name promises.

| # | Row | Block |
|---|---|---|
| 1 | Brightness | screen — the most-used row on the card |
| 2 | Lift dark colours | screen — picture quality |
| 3 | Fine-tune the picture | screen — picture quality, and it acts on what row 2 turns on |
| 4 | DS screen frame | screen — decoration, one console only |
| 5 | Screen timing | screen — **dangerous**: it restarts the console with no warning, so it ends its block |
| 6 | Volume | sound — the most-used sound row |
| 7 | Sound output | sound |

**Alternative considered and not taken:** putting the dangerous row dead last on the card, below the
sound rows. Rejected because it breaks rule 1 — it would separate a screen row from the screen block
to satisfy rule 3, and rule 1 is the one the Network card never breaks.

### R22.4 — Emulators card, where the resets folder goes

**Requirement.** "Reset an emulator" (arriving by R20.5) is the **last** row on the Emulators card,
below the alphabetical list of consoles ruled by D1.

**Why.** It belongs to no single console, so it is not part of the list; all eight rows inside it are
flagged dangerous; and putting it first would push the console list — the reason the card exists —
down the screen. Rule 3.

⚠ The console list is built at runtime, so this is an ordering requirement on
`_sync_emulator_items()` (see the trap in R20.5), not on a written list.

### R22.5 — Start menu: no reorder needed

**Finding, not a change.** After R21.2 deletes the Sleep row — the screen saver STAYS, renamed the
Picture show (R21.1) — the Start menu already satisfies § 7's standard: the actions that apply to the screen behind it come first, the two
stick-button settings next, and the two power actions — the expensive ones — last, each behind its
Yes/No confirm. **Leave the order alone.**

## Decisions — RULED (section 6), 2026-09-15

> Written by the other session taking the owner's dictation into this file on 2026-09-15; it
> belongs to § 6, not to § 8-10 below.

### D9 — RULED: extend the skin checker in the same change

Every failure in R6.1's table passed `skins.py --check` — the check the owner runs after dropping a
new skin in — because that check tests five colour pairs and none of them is one of these.

| Option | What you get | What it costs |
|---|---|---|
| **(a) Add the five spots to the checker in the same change** ← recommended | The check fails loudly the next time a skin or a new label reintroduces this, instead of the owner finding it by eye months later | The five failing skins would then REPORT as failing until R6.1 lands. Order the work so the fix goes first |
| (b) Fix the drawing code only | Smaller change, nothing else moves | The next skin dropped into `skins/` can reintroduce every one of these and the check will say ok. This is the sixth time a contrast fault has been found by eye on this program — the code comments record five earlier ones, each fixed in place |
| (c) Fix the drawing code, add the checker later as its own task | The fix lands now, the guard is not lost | "Later" needs a task written for it, or it is lost |

**Owner ruling: (a)**, 2026-09-15. The checker gap is not a separate problem — it is why the skins
shipped this way and why the owner is the one who found it.

⚠⚠ **ORDER IS PART OF THE RULING, AND GETTING IT WRONG IS WORSE THAN "A NOISY REPORT".** R6.1 (the
drawing fix) lands FIRST, then R6.2 (the new checks). A skin that fails `theme_contrast_failures()`
is not merely reported — `ui_theme.py:443-448` **drops it from `THEMES` entirely**, so it disappears
from the Themes card and cannot be chosen. Adding the five checks before the drawing fix would take
six of the owner's twenty-one skins off his console, cobalt among them. Both land in the same
change; the check is run at the END of it and must come back clean.

---

## 23. Network card — the two Bluetooth rows come off the menu

### R23.1 — Delete the Bluetooth switch and the Bluetooth pairing row

**Requirement.** Both Bluetooth rows leave the Network card: the on/off switch and the row that pairs
a device. **Nothing on the card is deleted** — no script, no package, no service. Only the two menu
rows go, exactly as R20.6 does for the settings-backup rows.

**Owner ruling D46: delete both, menu only.** *"delete both, both rows… don't remove it from the
card, remove it only from the menu so far."*

**Why — verified on the console 2026-09-15, read-only over SSH. Bluetooth has never been able to
work on this machine:**

| Check | Result |
|---|---|
| A built-in Bluetooth radio | **None.** `rfkill list` reports no radio device at all |
| The service the switch turns on | **Does not exist** — `systemctl status bluetooth` returns `Unit bluetooth.service could not be found`. This is the break the owner reported |
| The Bluetooth software stack | **Not installed.** The only Bluetooth package present is `libbluetooth3` (a shared library, version 5.50). No `bluetoothd`, no `bluetoothctl`, no `hciconfig`, no `hcitool` |
| Kernel drivers for a USB Bluetooth dongle | **Present** — `/lib/modules/4.4.189/kernel/drivers/bluetooth/` ships `btusb.ko` and friends, and `net/bluetooth/` ships `hidp` and `rfcomm` |
| What occupies the USB port today | The **Realtek 802.11n Wi-Fi dongle** (`/sys/bus/usb/devices/1-1` → "802.11n NIC", Realtek) — the console's only network hardware |

So the switch row offers to start a service that was never installed, and the pairing row points at
the stock ArkManager script, whose Bluetooth section calls `bluetoothctl` — a command that is not on
this console. **Neither row can ever have worked.**

**A dongle alone would NOT be enough.** The kernel would see it — the drivers are there — but there
is no userspace stack to drive it. Making Bluetooth work means installing BlueZ first, and at that
point these rows would have to be rebuilt against whatever that install provides. Deleting them
costs nothing that a future dongle could not get back in two lines.

⚠ **Declared unverified** (recorded, not closed): whether this handheld has a second USB port free
while the Wi-Fi dongle occupies the one in use, and whether BlueZ is installable at all on this
system's Ubuntu 19.10 base with a 4.4 kernel. Both matter ONLY if the owner buys a dongle, and both
are the subject of the study task below.

⚠ **Method note:** establishing the driver answer involved one `modprobe bluetooth` on the console —
a load attempt, not a pure read. Nothing loaded, nothing persisted, and a reboot clears it regardless.

**This is not the end of Bluetooth on this console.** The owner wants it back if it can be made to
work: *"I would like to study it back and see the alternatives, just to have Bluetooth in the device
if that can work."* That study is a task in the hub's own task file,
`../../../r36h-tasks.md` — deliberately NOT in this folder, because it is device research that
outlives this cosmetic run.

### R23.2 — The Bluetooth library on the console MUST NOT be removed

**Requirement.** `libbluetooth3`, the only Bluetooth package on the console, **stays installed**. It
is not a program and removing it is not a cleanup — it would break the Wi-Fi.

**Owner question, 2026-09-15:** whether the installed Bluetooth program would help a future dongle,
or should be deleted too. **Answer: it is a shared code library, and it is load-bearing for something
else.**

**Evidence, read-only over SSH 2026-09-15:**

| Check | Result |
|---|---|
| What it is | `libbluetooth3` 5.50, a shared library — `libbluetooth.so.3.18.16` plus one BlueZ plugin, `sixaxis.so` (PlayStation 3 controller support). **212 KB** |
| What depends on it | `apt-cache rdepends` names **`network-manager`** — the software that runs this console’s Wi-Fi |
| Consequence of removing it | NetworkManager goes or breaks, and the handheld’s only network hardware is the USB Wi-Fi dongle. **The console loses Wi-Fi** |

**For a future dongle it is neither help nor hindrance.** If BlueZ is ever installed, this library is
one of its dependencies and is reused or upgraded automatically. It is on the console because the
Wi-Fi stack requires it, not because anyone prepared for Bluetooth.

### R23.3 — The rename requirement in § 3 is void

**Requirement.** § 3's R3.2 requires these rows to be written "Bluetooth (BT)" with the pairing row
using the short form. **R23.1 deletes both rows, so there is nothing left to rename.** Build R23.1
and treat R3.2's Bluetooth half as withdrawn; R3.2's other content, if any, is unaffected.

Recorded here rather than by editing § 3, which belongs to the other session that wrote it.

## Decisions — RULED (sections 20-23), 2026-09-15

> **Numbering.** These rulings are **D30 and up**. §§ 1-19 are the other thread's and use D1-D29. Two sessions took
> the owner's dictation into this one file on 2026-09-15 and both reached for D9; the split keeps
> them apart. A later section continues from the highest number already used.

| # | Question | Ruling |
|---|---|---|
| D30 | What goes on the device pop-up | Storage, memory, temperature, system version, which handheld. **No battery** — already in the header |
| D31 | Where the front light row lives | A lone row on the Device card. *"It's not the screen, it's a light in the device"* |
| D32 | Every tool on the card | **Delete**, superseding the 2026-09-14 escape-hatch ruling (R20.7) |
| D33 | Back up your settings | **Delete both rows** — ruled after reading the script on the device (R20.6) |
| D34 | The zero-storage bug | **Do not investigate.** R20.1 takes that screen off every path |
| D35 | How storage is shown | Both cards **and** the merged total — three lines |
| D36 | The system version line | Show the underlying Ubuntu and kernel versions; the ArkOS version file is absent on this console |
| D37 | The screen saver | **REVERSED 2026-09-15 — KEEP it.** It becomes the Picture show: the same screen, showing pixel artwork in a loop instead of a drifting wordmark. Delete nothing (R21.1) |
| D38 | Sleep | **Delete** — the power button's short press already does it (R21.2) |
| D39 | Select | **REVERSED 2026-09-15 — Select OPENS the Picture show**, on every screen; B and Start keep the close role. The earlier “Select blanks the screen” design stays dead (R21.3) |
| D43 | What the repurposed screen is called | **“Picture show”** — owner, 2026-09-15. “Screen saver” stopped being true |
| D44 | Who owns the pictures | **Another agent.** This document requires the row, the name and the Select binding; the artwork and the wiring that feeds it are that agent's scope and must not be duplicated here (R21.1) |
| D45 | Idle while the Picture show is up | **Suspended** — sleep is for idling, the Picture show is for looking at. A left-running show holds the screen lit; that is accepted, no timeout (R21.4) |
| D46 | The two Bluetooth rows on the Network card | **Delete both — from the MENU only.** Nothing is removed from the card. Bluetooth has no radio, no service and no software stack on this console; neither row can ever have worked (R23.1) |
| D47 | The Bluetooth library installed on the console | **Keep it.** `libbluetooth3` is a shared library that `network-manager` depends on — removing it breaks the Wi-Fi (R23.2) |
| D40 | How the screen rows land on Screen and sound | **Flat** — four more rows, no folder, nothing to rename (R20.4, R22.3) |
| D41 | The row that tidies the console's own tool menu | **Delete** it too (R20.7, R22.1) |
| D42 | Row order, the cards § 7 does not cover | Device, Screen and sound and the Start menu ordered to § 7's standard — § 10 |

### Nothing in sections 20-22 is open

Both questions this section once carried — how the screen rows land on Screen and sound, and whether
the tool-menu-tidying row survives — were ruled by the owner on 2026-09-15 as **D40** and **D41**
above. A builder needs no further ruling for sections 20, 21 and 22.



### D10 — RULED: a new hourglass icon, a themed frame, a turning ring; the flat pictograms go

**The owner moved three times on this and the FINAL position is the last one.** The trail is kept
because two of the discarded positions were his own ideas, and an agent who finds only the outcome
will re-propose one of them.

| # | Position | Fate |
|---|---|---|
| 1 | Replace the unicorn with a single new flat, skin-inked icon (a controller) | superseded by 2 |
| 2 | Cycle the program's 115 existing tiles, one per second — no new artwork | **his own idea, then withdrawn by him** |
| 2b | Cycle the old flat pictograms instead — the only option where the picture ITSELF changes colour with the skin | **rejected outright** — *"totally shit idea. The pictograms look like shit."* |
| 3 | **ONE new icon — an hourglass — drawn in the house style from four named references** | **RULED, final** |

**What is settled:**

1. **The picture:** a new hourglass icon (R8.3), style-referenced off `played`, `favorites`,
   `fighting` and `sports`. *"Ampoule"* was confirmed with him to mean **hourglass** (*ampulheta*),
   not a potion vial and not a lightbulb.
2. **The frame around it is themed** (R8.1) — his original ask, unchanged, and the part of this
   screen that carries the skin's colours.
3. **A themed ring turns around the icon** (R8.4) — now the screen's only continuous motion besides
   the progress bar.
4. **The flat pictograms are deleted** (R8.5) — ruled, not executed here.

**⚠ Known and accepted cost.** The picture itself will NOT inherit the skin's ink — house-style
artwork never does; it gets a theme-coloured halo instead. The one option that would have delivered
literal colour inheritance was 2b, and he rejected it on how it looks. **Do not reopen this on the
grounds that the icon "still does not inherit the theme"** — he ruled with that cost in front of him.

**What is NOT decided and is not this document's business:** the system boot animation (Plymouth).
The owner has said the famous-game pixel art goes THERE — which reverses the stated scope of
`../splash-art-20260915/`, whose `read-first.md` targets Row Stack's loading screen and calls the
boot animation out of scope. **⚠ That run must be told.**

## Implementation notes — sections 20-22

- **Self-checks that become false and must be REWRITTEN, not deleted.** `settings.py:1899` (the raw
  tool list must stay reachable) under R20.7. Check also the card-order assertion a few lines above it
  at `settings.py:1896`, and any assertion naming the `screen`, `resets`, `backup` or `sleep` keys,
  since all four move or go.
- **The Emulators card's sync REPLACES its rows.** R20.5 is silently lost unless the resets folder is
  prepended inside `_sync_emulator_items()`. The `_ES_LOOK` case (`settings.py:1140`) is the worked
  precedent — read its comment first.
- **Row Stack has no "show me facts" row type.** R20.1 needs one. It is the second new row type this
  document asks for; R1.1's disk-fed picker is the first. They are different things — do not merge
  them into one over-general mechanism.
- **Read the real card paths, not `/roms`.** `/roms` is a merged view of both cards, not a card.
  R20.2 has the mount points and the numbers as they stood on 2026-09-15.
- **Nothing in sections 20-22 was built, and the console was not modified.** Every device fact here
  came from read-only commands over SSH on 2026-09-15 (`procedures/console-ssh.md`).
- **§ 21 depends on another agent's work.** The Picture show needs pictures, and the artwork plus the
  wiring that feeds it belong to a separate run (`../splash-art-20260915/` is where the pixel art for
  this program is being gathered — confirm with the owner which set this screen uses before wiring
  anything). Build the row, the name and the Select binding; do not invent a picture pipeline.
- **Read before touching the System row:** `docs/menu-absorb-rulings.md`,
  per the standing ⚠ in `archives/gaming-records/rowstack-build/_index.md`. R20.7 knowingly overrides one of its rulings.

## Implementation notes (not decisions — for whoever builds this)

- **Self-checks that will fail and must be updated in the same change.** `settings.py:2011` asserts
  the card's name is literally `"Look"`, and `settings.py:2018` asserts the first row of that card is
  the `es_look` folder. Both are deliberate guards; both become false under R2.1/R2.2 and must be
  rewritten to the new truth, never deleted.
- **R1.1 closes a known gap, not just a cosmetic one.** `docs/menu-absorb-rulings.md`
  lists "a picker whose options come from disk" as a row type Row Stack does not have. The emulator
  pop-up is that row type. Building it also unblocks the Plymouth theme picker, if that is ever
  wanted as a real setting rather than a launcher.
- **What the row itself shows once the pop-up exists** — assumption, not a ruling: the row keeps
  showing the emulator in force on its right-hand side, clipped with an ellipsis where it does not
  fit, because the full name is now readable one press away. Flag if you disagree.
- **Read before touching the System row:** `docs/menu-absorb-rulings.md`,
  per the standing ⚠ in `archives/gaming-records/rowstack-build/_index.md`.

## Next step

1. **D10 is the only open decision.** Recommended first move costs nothing: install the ten
   pixel-art loading scenes that already exist (`assets/splash/`) onto the console and let the owner
   look. He has been judging a fallback screen he was never meant to see (R8.6).
2. **Three naming proposals await a veto, not a decision** — the agent wrote them, the owner has not
   ruled: *Report 3*, *Choose what to delete*, *Choose what to fix* (R5.3).
3. **Nothing here is built.** No file under `../../` and nothing on the console was changed while
   this was written — a second agent held the code throughout.
4. **⚠ Ruling R14 is struck but its own file does not say so.** D1 reverses it, and
   `docs/live/start-menu-rulings.md` § R14 still reads as live. That file is the
   one the router sends agents to before touching the Emulators card, so an agent who opens it and
   not this document rebuilds most-used-first believing it is honouring the owner. **DONE 2026-09-15** — the superseding note is now
   at the top of R14 in that file, pointing here.
5. **Build order, when this is executed:** § 6 (R6.1 the drawing fix) before § 6 (R6.2 the new
   checks) — reversed, six of the owner's skins vanish from the Themes card. Everything else is
   independent.

---

## 24. The consoles cards lose the coloured maker stripe

> Owner dictation 2026-09-15, outside the original run. Continues the reserved block: §§ 20-23 were
> this thread's, so this is § 24 and its ruling is **D48** (the highest number used before it was D47).

**Owner's words.** *"In the consoles row, on the top of each card there's a small, very narrow line,
coloured, that was supposed to indicate — differentiate — consoles. It's not needed at all, so this
card can then be exactly the same as the other cards. Not exactly — it has more text fields — but you
can remove that line."*

### R24.1 — Delete the maker stripe from the console cards

**Requirement.** The thin coloured bar across the top edge of every card in the Consoles row is
removed. Nothing else about the card changes: **the year line stays** — the owner named the extra
text fields and kept them; only the stripe goes.

**What it is.** The code calls it the **stripe** (`rows.py:96`, `ui_gpage.py:599`). It is drawn at
`ui_rows.py:707-714` inside `_draw_tile()` — the one tile painter all four rows share — gated purely
on the item carrying a `"maker"` key. Only `rows.console_rows` sets one (`rows.py:114`), which is why
only the Consoles row shows it. Deleting those eight lines removes it everywhere and touches nothing
else in the draw path.

**What goes dead with it, and what does NOT.** The colour table `MAKER_HUE` (`rows.py:85-91`, ten
hard-coded values) **stays alive** — `ui_gpage.py:321` builds its own copy and `ui_gpage.py:608`
(`draw_system_badge`) fills the console badge on the games page with it. Only these go dead and must
go with the stripe: `ui_rows.py:33` (`HUE`), its `hex_to_rgba` helper (`ui_rows.py:25-27`), and the
selftest line `ui_rows.py:1257` `assert set(HUE) == set(rows.MAKERS)`.

⚠ **That assertion is a genuine DELETION, not a rewrite** — it loses its subject entirely when `HUE`
goes. This is the exception to the run's standing "rewrite, never delete" rule, and it is stated here
so nobody has to decide it alone. Confirm `hex_to_rgba` has no other caller before removing it.

**No skin dependency.** No skin JSON references the stripe or the maker hues (the `"striped"` matches
in `skins/cartridge.json:22` and `skins/platinum.json:29` are an unrelated fill style). `MAKER_HUE`
appears nowhere in `skins.py`, so `skins.py --check` has no opinion on it and no contrast floor covers
it.

**Recorded objection, and why it fell.** The stripe is the only at-a-glance maker signal while
scrolling, and the Consoles row has many similarly-named systems. But the maker **tab strip** above the
cards stays (`ui_rows.py:545`), and the games page's console badge keeps the identical colours
(`ui_gpage.py:608`). The cue is moved off the card, not lost. The objection does not survive that.

**Untouched by this:** maker tabs (`ui_rows.py:545`), the L1/R1 maker jump (`ui_rows.py:354`,
`107-118`), the header breadcrumb "maker · name" (`ui_rows.py:496`), the help line (`ui_popups.py:60`).

Full investigation with screenshots: `gaps/g4-out.md`, `gaps/consoles-row-today.png`.

---

## 25. The Collections row's two buttons become one ordinary card

> Owner dictation 2026-09-15. Ruling **D49**.

**Owner's words.** *"In the collections row there is the Manage collections and New collection part
which is totally different from the other cards, but I want this standardized. I want this to be ONE
card called Manage collections. I will create the icon for it and provide it to you. It will work
exactly the same as it does today: when you click Manage collections it opens the menu, but you have
New collection there — as 'Add collection', actually. And Manage collections then becomes a card just
like the others, and the menu works just like all other cards. So when you press LEFT it goes LEFT,
and will not have this crazy step where pressing left or right actually goes up or down."*

### ⚠ R25.0 — This REVERSES the owner's own ruling of 2026-09-14, and he confirmed the reversal

The stacked layout is not an accident. It is the owner's **"see both at the same time"** ruling of
2026-09-14, recorded in four places: `ui_rows.py:174-176` (*"they are drawn one above the other so
both are visible at once (owner 2026-09-14)"*), `SPEC.md:1039-1042`, `SPEC.md:1687-1689`, and
`DESIGN.md:89` (*"New / Manage collections are NOT cards: two thirds the size, sharing one slot
stacked, ringed in their own colour."*). `rows.py:268-272` and `SPEC.md:1034-1044` record the sibling
ruling that killed a third button ("Remove collection").

**The reversal was put to the owner in those terms on 2026-09-15 and he ruled: reverse it (D49).** He
was told the cost — making a collection goes from two button presses to three. **All four documents
above MUST be updated in the same change**, or the next agent rebuilds the stacked buttons believing
it is honouring him.

### R25.1 — One card, named "Manage collections", with the owner's icon

**Requirement.** `manage` and `new` (declared together at `rows.py:273-275`, both flagged
`action: True`, which is what makes them buttons rather than cards) become a **single ordinary card**
named "Manage collections": the `action` flag is dropped and a `tile` (picture) is added. It sits in
the row like any other card.

**Icon — ✅ DONE, IT ALREADY EXISTS. Do not generate one.** As of 2026-09-16 the artwork is drawn,
owner-approved and built:

`assets/tiles/collection-manage.png` — 232x154 RGBA, the standard tile geometry, draws 1:1 with no
resampling. Source of record `icons/gen/manage/` (raw file + the exact prompt). So the stem this card
needs is **`collection-manage`**, loaded by `tile_texture(stem)` (`ui_rows.py:789-799`) from
`rows.collection_tile(icon)` (`rows.py:216-218`). ⚠ `icons.py gen` is a PAID image call — there is
nothing to generate here.

⚠⚠ **DO NOT add `manage` to `rows.COLLECTION_ICONS` (`rows.py:209`).** An earlier draft of this
requirement said to, and that was WRONG — it would break the build. `COLLECTION_ICONS` is asserted to
hold exactly **20 PICKABLE marks**, the ones a player can choose for a list, and `rows.py`'s own
selftest fails the moment a 21st is added. Manage collections is an ACTION card, not a pickable mark.
The key was instead claimed in `icons.py`'s `BUILTIN_COLLECTIONS`, which is what made the artwork
legal to generate (owner-agreed 2026-09-16, the icon session).

⚠ `FLAT_TILE_PREFIXES` in `rows.py` must stay EMPTY, or every `collection-` picture is multiplied by
a flat skin colour at draw time and becomes a silhouette.

⚠ **Do NOT rebuild any other tile.** The picture converter's keyline strip was repaired on 2026-09-16
(`r36h/memory/20260916-i-strip-outline-deleted-the-silhouette.md`), so running `icons.py build` over
an EXISTING tile now changes it slightly. Rebuilding the other 52 is an owner decision he has not
made.

### R25.2 — "Add collection" moves inside the menu

**Requirement.** The menu that "Manage collections" opens gains a row **"Add collection"** routing to
the existing letter-picker, `enter_text("newcoll", "")` (today reached via `_open_new_collection()`,
`ui_rows.py:390-396`). Everything else in that menu works as it does now.

### ⚠⚠ R25.3 — THE DEAD END. Fix in the same change or the owner is locked out

Today `_open_manage_collections()` (`ui_rows.py:408-412`) filters out the three EmulationStation
built-ins and, when nothing of the owner's own is left, **refuses to open**, showing the toast *"No
collections of your own yet — make one with New collection"*. That refusal is safe today only because
New collection is a separate button that still works.

**After the merge, "Add collection" lives inside that menu.** The refusal would make it impossible to
create a first collection from the Collections row. **Invert it: the menu always opens, showing "Add
collection" plus, when there are no names, an explanatory line in place of the list.** The assertion
at `app.py:3101-3107` encodes the old behaviour and must be **rewritten to the new contract, never
deleted**.

### R25.4 — The navigation fixes itself; there is no key remap to find

`handle_rows` is already conventional (`ui_rows.py:337-341`: LEFT/RIGHT call `wrap_index`). The
anomaly is created by the **layout**: `slot_map` (`ui_rows.py:172-183`) gives a run of adjacent action
cards one shared slot and `_draw_row_track` (`ui_rows.py:607-612`) stacks them vertically inside it.
The row holds five items but only four horizontal positions, so LEFT/RIGHT between the two buttons
moves the highlight up and down. Remove the shared slot and the movement is correct with no input
change at all.

**Delete with it:** `slot_map` (`ui_rows.py:172-183`), `shared`/`places` (`ui_rows.py:567-584`), the
action branch in `_draw_row_track` (`ui_rows.py:607-612`), `_draw_action_tile` (`ui_rows.py:631-680`),
`_action_sign` (`ui_rows.py:616-629`), `ACTION_GAP` (`ui_rows.py:50`), and the already-dead action
branch in `_draw_tile` (`ui_rows.py:686-694`, which `SPEC.md:1191-1192` already recommends deleting).

**Do NOT touch** the overflow window — `MANAGE_ROWS_VISIBLE = 9`, `MANAGE_ROW_H = 32`
(`ui_rows.py:69-70`), applied `ui_rows.py:443`, guarded by `ui_rows.py:1341-1343`. The comment at
`ui_rows.py:64-68` records the defect it fixed on 2026-09-15: past ten names the owner was selecting
rows painted below the 480 px screen edge.

**Assertions that break:** `rows.py:347`, `rows.py:357`, `app.py:3070` (all list `"manage", "new"`
explicitly), `app.py:3101-3107` (see R25.3), and `ui_rows.py:1252-1254` (passes mechanically on a
synthetic fixture, but `slot_map` becomes dead code and goes with it).

**Docs to refresh in the same change:** `SPEC.md:1039-1042`, `SPEC.md:1182-1189`, `SPEC.md:1687-1689`,
`DESIGN.md:89`, `SKINS.md:95-96`, `SKINS.md:190`, `SKINS.md:310`.

Full investigation with screenshots: `gaps/g5-out.md`, `gaps/collections-row-today.png`,
`gaps/collections-manage-today.png`.

---

## Decisions — RULED (sections 24-25), 2026-09-15

| # | Question | Ruling |
|---|---|---|
| D48 | The coloured maker stripe on the console cards | **Delete it.** The year line stays. The maker colours survive on the tab strip and the games-page badge, so nothing is lost (R24.1) |
| D49 | The Collections row's two stacked action buttons | **Merge into ONE ordinary card**, "Manage collections", with "Add collection" as a row inside its menu. ⚠ **This REVERSES the owner's own "see both at once" ruling of 2026-09-14** — put to him in those terms and confirmed 2026-09-15, accepting that making a collection goes from two presses to three (R25.0) |

---

## 26. AMENDMENT to § 21 — the Picture show has NO Start-menu row

> Owner dictation 2026-09-16, verbatim: *"there should be no picture show entry in the start menu ..
> it is only accessible through select"*. Ruling **D50**. This AMENDS R21.1 and supersedes the part
> of D43 that kept a row.

### R26.1 — Delete the Picture show row from the Start menu

**Requirement.** The Start menu row is **deleted**. The Picture show is reachable by the **Select
button alone**, from every screen, exactly as R21.3 already requires. R21.3 is unchanged and remains
the only entry point.

⚠ **This narrows R21.1, it does not reverse § 21.** R21.1's "DELETE NOTHING" still governs the
SCREEN and its machinery: `enter_saver`, `draw_saver`, `saver_pos`, the `SAVER_*` constants, the
`"saver"` branches in `app.py` and the `saver_t0` state key all stay — they are what Select opens.
Only the MENU ROW goes. D43's naming ruling ("Picture show") survives wherever the name is still
shown, e.g. the screen's own controls help.

**What this falsifies — both were added on 2026-09-15 by the § 21 build and must be rewritten, not
deleted:**
- `app.py` ~1966-1968, the exact Start-menu key list. It currently reads
  `["set:L3", "set:R3", "saver", "power:power_off", "power:restart"]` (the Sleep row already gone per
  D38). **`"saver"` now comes out of it too.**
- `app.py` ~1969-1970, `dict(app.menu_rows())["saver"] == "Picture show"` — added so the rename could
  not be silently reversed. Its subject is gone; **rewrite it to assert the row is ABSENT**, so nobody
  restores the row believing it was lost by accident.

**Recorded objection, overruled.** Select is an undiscoverable binding: the menu row was the only
place in the program where the Picture show was NAMED, and the screen's own controls help can only be
read once you are already inside it — which needs the button you would need the help to learn about.
The owner ruled delete anyway; it is his device and his button. **Do not treat this objection as a
reason to keep the row**, and do not add a substitute hint, footer or first-run prompt to "solve" it —
that is unasked-for scope.

## Decisions — RULED (section 26), 2026-09-16

| # | Question | Ruling |
|---|---|---|
| D50 | The Picture show's Start-menu row | **Delete it.** Select is the only way in (R26.1). Amends R21.1; the screen and every piece of its machinery stay |

---

## 27. Owner rulings of 2026-09-16 — everything asked for AFTER the plan was written

> This section is not a requirement set written in advance. It is the RECORD of a long working
> session in which the owner sat with the handheld and ruled on what he saw, one thing at a time.
> Sections 1-26 were dictated first and built; everything here came after, and most of it was built
> the same night. Decisions continue from the highest number used: **D51 and up.**
>
> ⚠ Where a ruling here contradicts an earlier section, **this section wins** — it is later and he
> was looking at the running program.

### R27.1 — Card depth: the unselected-card wash is softened, not removed (D51)

The owner asked for "shades on the cards to give some depth". The investigation (`gaps/g6-out.md`)
found the cause was a DEFECT, not a missing feature: every card not under the cursor was washed with
the page colour at **55%**, painted over the finished card, and **no skin could override it** — the
colour was the `bg` role and the alpha a bare literal.

Ruled: **soften it**, do not delete it — the wash is one of four cues marking the cursor card. It is
now the named constant `UNSELECTED_WASH` in `ui_rows.py` at **60/255 (23.5%)**, with the measurement
table in its comment. ⚠ **Unverified on the device**; the number is a knob, not a conclusion.

Related and NOT changed, by the owner's own later ruling: the artwork alpha (255 on the selected
card, 128 on the others) stays as it is.

### R27.2 — The maker stripe is deleted (D48, built) · R27.3 — Console art from the owner's photographs (D52)

The stripe: § 24. The photographs: the theme has **no** hardware art for `pokemonmini` and gives
`fds` a file **byte-identical to the Famicom pad**, so both shipped as 150x100 flat pictograms
against everyone else's 300x200 renders. The owner supplied photographs; they are now a **third,
tracked source** of console art at `assets/console-art-owner/`, and `make_tiles_from_theme.py` prefers
an owner photograph over the theme for any key that has one.

⚠ **The arcade cards are NOT missing and cannot be fixed from the theme.** EpicNoir ships ONE arcade
joystick image and assigns it to twelve systems — all byte-identical. Five of them are on the owner's
Emulators/Consoles rows, so he scrolls past five identical cards. **Only new photographs can fix
this** (he asked about the Capcom systems specifically; nothing was built).

### R27.4 — Skins: three rounds of deletion, and the rejected ten are KEPT (D53)

21 → 16 → 14 → **11**. Round 1 (2026-09-15): blossom, brushed, candy, platinum, silver. Round 2
(2026-09-16): heirloom, lcd. Round 3, same night: shell, slate, lift.

⚠ **The owner then ruled the deleted files RECOVERED and kept** as counter-examples: *"leave them on
folder, but mark somewhere that those are the ones that I don't like. So whenever I'm gonna build
skins in the future, I have examples of what I like and what I don't like."* They live at
`skins/_rejected/` with a full note; they do not load (the loader reads only `skins/*.json`). **Read
`skins/_rejected/_index.md` before designing any new skin.**

⚠ **Two worked examples were lost to the live set and survive ONLY in that folder** — this is the
reason it exists: `lcd` was the only skin whose CARD was DARKER than its PAGE (the one instrument for
testing any card-ground change), and `lift` was the only skin that shipped a working **soft dark
halo** under its cards — the closest thing this engine has to a drop shadow, and directly relevant to
the depth the owner keeps asking for.

### R27.5 — "Lift dark colours" reads Off, not "?" (D54)

Found by the owner ON THE DEVICE. The row asks systemd whether `gamma-correction.service` is enabled;
the vendor's own OFF script **deletes the unit file**, so "not installed" IS "off" for this row alone.
Fixed with a sibling reader (`_unit_read_absent_off`) rather than changing the shared helper, whose
absent-means-unknown behaviour is correct for its other four callers. The 2026-09-15 sweep's open
question about all five units is now CLOSED and recorded in that helper's docstring.

⚠ **Bluetooth's "?" is HONEST** and must not be "fixed": the console has no `bluetooth.service` at
all, only a static target. Those rows are deleted by § 23 anyway.

### R27.6 — Five row renames (D55)

Library `Resume from last game` → **`Boot from last game`** · Device `Which handheld this is` →
**`Set device model`** · Network `Remote access` → **`Remote access (SSH)`** and
`Change remote password` → **`SSH password`** · **Speed per console** prints readable console names
via `labels.system_name`, the same function the Emulators card uses.

⚠ **OPEN, not ruled:** Emulators is now alphabetical while Speed per console is still most-used-first.
The two cards look identical on screen and sort by different rules. The owner has been told and has
not ruled.

⚠ **Row names clip at 190 px and 9 of 47 already overflow**, seven of them long before tonight. The
two new long names join an existing pattern; the owner has been told. Not a defect these renames
introduced.

### R27.7 — The Start menu's stick rows become settings with a value column (D56)

They read `Left stick: Tag: delete` — two colons, and it looked like a sub-menu called "the
favourites of the right stick". Ruled: **a right-hand value column**, the idiom every settings card
already uses. Name left, value right:

```
  Left stick                     Delete tag
  Right stick                       not set
```

A tag now reads `Delete tag` in all three places it appears — the row, the picker and the toast.
⚠ What the press actually DOES: one press marks the game under the cursor (stars it, tags it, or
toggles it into a collection). The value is what that press is bound to.

### R27.8 — Two description chips are deleted; "Asks first" stays (D57)

Owner: *"'Asks first' — leave it, it's important. But 'opens its own screen' or 'changes here' is not
necessary, because the UI already communicates that."* Both deleted. Side effects, both good: folder
rows stopped falsely claiming "Changes here" (a folder changes nothing), and **"Asks first" had been
CLIPPED** when it shared the line — it now fits.

⚠ **OPEN:** a fourth chip, **"Shows facts only"** (on `info` rows — today only "About this console"),
was NOT named in the ruling and was left alone. It is arguably the one worth keeping: an `info` row
draws no mark at all on its right, so nothing else says it only reads. **Put it to the owner.**

### R27.9 — A Played filter on the game lists (D58)

Owner: *"a filter, if I have played a game. I don't care about the date. It's just a yes or no."*
**Any / Yes / No**, added to the filter sheet beside Collection, Console, Genre, Franchise, Tag,
Rating, Players, Released.

⚠ The data already exists: `library.py` states the contract — **a played game is `playcount > 0`**.
⚠ **NOT `lastplayed`**, which is the date, and **not** the existing SORT called `played`, which sorts
by that date. Whether, not when.

### R27.10 — Manage collections needs a visual cue (D59) — RULED `ring`, then REOPENED

Owner: *"it's not a collection, it's a different thing"* — and explicitly **not** by changing the
icon. Four variants were rendered (`gaps/manage-cue/`) behind one constant `MANAGE_CUE` in
`ui_rows.py`; he ruled **`ring`** — the card outlined in the skin's own `tag` colour.

⚠ **This RESTORES what the § 25 merge deleted:** `DESIGN.md` recorded those buttons as "ringed in
their own colour" (Manage in `tag`, New collection in `ok`).

⚠ **Then he proposed a FIFTH idea and the decision is OPEN again:** remove the card box entirely —
icon and text floating on the page, possibly with a shadow behind the icon. It is being rendered.
Three risks were put to him and must be answered from the pictures: (1) **selection** — every other
card shows the cursor through its surface, and a card with no surface has nothing to highlight;
(2) **contrast** — the ink would sit on the page ground, which differs per skin, and his own rule bans
black outlines because a dark object dissolves into a dark ground; (3) **the shadow does not exist** —
this engine has no offset drop shadow, only a concentric glow, and that was a recorded scope decision.

⚠ **Whichever wins, the losing variants and the `MANAGE_CUE` constant are DELETED** — the switch exists
only for this comparison.

### R27.11 — Every side-scrolling row should also open a list (D60) — SIZED, NOT YET BUILT

Owner: *"they should all be clickable… the user wants to SEE the options before scrolling. Even more
in our system, which does not have lazy loading — once I press right or left, it already applies."*

The survey (`gaps/side-scroll-survey.md`) answers it: **SMALL.** Only **two** places let ←/→ change a
value — settings rows and the filter sheet — and **the filter sheet already behaves this way**, so the
target is proven and only the settings side needs matching.

⚠ **The one real obstacle:** tonight's pop-up is **either/or**. A row with `"pick": True` LOSES
side-scrolling — by the time the press arrives the code cannot tell A from RIGHT (both are
`direction=1`). The owner wants BOTH routes. Three or four lines, then a flag on the remaining rows.

⚠ **His safety argument is STRONGER than he put it, and it decides the two-option question.** Five of
nine settings pickers write **straight to the hardware** on a sideways press: brightness, volume, sound
output, and both speed limits. Worse, **Front light colour is a two-option row whose change RESTARTS
the console.** So a "no pop-up under three options" exemption would leave the most dangerous row
unprotected — **two-option rows get the pop-up too.**

⚠ **His premise about switches is FALSE and needs no ruling:** On/Off rows do not respond to ←/→ at
all and never did; they toggle on A. A two-item pop-up there would be pure ceremony.

⚠ Asymmetry worth fixing later, surfaced not ruled: there is ONE shared implementation of "cycle a
value" and **FOUR** hand-written implementations of "show the options as a list".

## Decisions — RULED (section 27), 2026-09-16

| # | Question | Ruling |
|---|---|---|
| D51 | Why the cards look flat | **A bug, not a missing feature.** Soften the unselected-card wash 55% → 23.5%, keep it as a named tunable constant (R27.1) |
| D52 | The Pokémon Mini and Famicom Disk System pictures | **Use the owner's photographs**, wired as a tracked third source the converter prefers (R27.3) |
| D53 | The deleted skins | **Keep the files** as counter-examples in `skins/_rejected/`, out of the picker (R27.4) |
| D54 | "Lift dark colours" showing "?" | **Absence of the unit means OFF for this row**; fix it there, not in the shared helper (R27.5) |
| D55 | Five row names | Boot from last game · Set device model · Remote access (SSH) · SSH password · readable console names (R27.6) |
| D56 | The two stick rows | **A right-hand value column**, the settings idiom (R27.7) |
| D57 | The description chips | Delete "Opens its own screen" and "Changes here"; **keep "Asks first"** (R27.8) |
| D58 | A played filter | **Any / Yes / No**, from `playcount > 0`, never the date (R27.9) |
| D59 | Marking Manage collections | **`ring`** — then REOPENED by his own "remove the card" proposal (R27.10) |
| D60 | Side-scrolling rows opening a list | **Do it** — small; both routes on one row, two-option rows included (R27.11) |

### Still OPEN at the end of this session

1. **The Manage collections cue** — `ring` versus the floating no-card idea (R27.10).
2. **"Shows facts only"** — keep or delete (R27.8).
3. **Speed per console's ordering** — alphabetical like Emulators, or leave most-used-first (R27.6).
4. **The Capcom / arcade pictures** — only new photographs can fix them (R27.3).
5. **R27.11 is sized but NOT BUILT.**
6. ⚠ **The 46 console tiles are UNTRACKED in git** — they exist in one working tree on one PC. A fresh
   clone or one `git clean` loses every console picture. The owner has been told twice; not yet ruled.

---

## 28. Owner rulings of 2026-09-16, LATE — the device-driven pass

> § 27 recorded the night's first pass. This section records what he ruled **after deploying and
> looking at the real handheld**, which is where almost every judgement in this run was actually
> settled. Decisions continue at **D61**.
>
> ⚠ Several rulings here REVERSE something built earlier the same night. That is not churn — it is
> what looking at the real screen does, and the reversals are recorded so nobody rebuilds the
> superseded version from reading an earlier section.

### R28.1 — The loading screen is the cassette ALONE (D61) — voids R8.1, R8.2, R8.4

The hourglass of R8.3/D10 is **retired**: the owner could not place it and said it *"resembles a much
older age, much older than what we want to resemble"* — sand in glass predates the cartridge era by
centuries and failed the period rule. It is replaced by a **cassette tape, face on**, with a 12-cell
spin sheet (`assets/ui-tape-spin.png`, 4 columns, 232x154 cells, 90 ms per cell ≈ 1.1 s per turn).
His own idea: *"if we could make a cassette tape, and make their gears spin, that would be awesome."*

Shown four options, he ruled **"just the spinning cassette"**: no panel, **no ring**, no caption, no
progress bar. His words on the ring: *"I didn't quite love the squares around it… I don't like it."*

⚠ **The ring's only job (R8.4) was to show motion. Spinning reels do that better and are
period-correct**, so removing it cost nothing — that argument is what made the decision clean.
⚠ He was told, and accepted, that removing the panel also removes the caption and the progress bar
(R8.2 inked them against it). **Do not restore either to "help".**
⚠ The renderer cannot rotate a texture. The rotation is baked into the sheet's cells; draw each cell
1:1 with no resampling and no code rotation.

### R28.2 — The animation had no DRIVE, and one path still lacks it (D62)

The owner, after deploying: *"the cassette tape from loading, I see it as a picture, not as a GIF."*

**Root cause, and it was not the artwork, the sheet, or the 90 ms value** — all three verified correct
on the device (sheet measured 928x462 = 4x232 by 3x154). `loading_frame()` picks its cell from the
wall clock, but **nothing repainted on the clock.** `draw_busy` painted its SETTLE_FRAMES iterations
inside one microsecond, so every one landed on the same cell; `progress` painted at the work's pace.

Fixed with ONE mechanism, `ThemeMixin.tick_loading` — a throttled repaint any caller may call freely,
which repaints only when the clock has reached the next cell. **Not a sleep, not a per-site special
case.**

⚠ **The settings screens were still frozen after that fix, and that is where the owner was looking.**
`settings.apply()` blocks in `proc.communicate(timeout=120)` with no yield point, so the Wi-Fi switch
and the value pickers showed a still picture for 25-120 s — the longest wait in the program.
Confirmed on the device by counting call sites: `tick_loading` appeared in `app.py`, `ui_health.py`,
`ui_reports.py` and `ui_theme.py`, and **zero times in `ui_rows.py`**.
⚠ `settings.py` must stay importable with NO PySDL2 (it runs bare on the device), so the repaint
reaches it as a **callback passed in from the UI layer**, never as an import.

### R28.3 — Manage collections: NO BOX, EVER (D63) — supersedes D59 and its own first fix

Three passes, because the first two softened the constraint:
1. `ring` was ruled, built, deployed — and he reported *"in the collections I still see the whole card."*
2. Read as "the ring is too faint", it was rebuilt as no-box-at-rest / boxed-when-selected. Still wrong.
3. He stated it absolutely: *"it's not only no box at rest, it's **no box ALWAYS**. When it's selected,
   I don't know, you can **highlight the icon**, something, but no box."*

**Final: the card never draws a face, an edge, a radius or the unselected wash, in either state.**
Selection is shown ON THE ICON — its artwork goes to full strength with a halo tracing the picture's
own silhouette, and its name and sub-line take that colour; at rest the artwork is half strength and
the lettering is `muted`.

⚠ **NO ring, outline, underline bar or plate — he rejected that family twice.** The only shape drawn
is the halo, which follows the artwork, not a rectangle.

**Why the ring could never have worked, measured across all 11 skins:** a card's FACE is worth almost
nothing visually (1.00-1.95 against the page) and its **EDGE is the whole cue** (2.06-9.97). Every one
of the 11 skins already rings its cards. So adding a ring added noise to the one channel already
carrying the signal; **removing the edge is the only move available in that channel.**

⚠ Reads weakly at rest on `cobalt`, `neon`, `phosphor` — their cards are barely a mark to begin with.
All three are unmistakable when selected.

### R28.4 — The halo takes the skin's SELECTED-EDGE colour, not `tag` (D64)

The owner, on the neon skin: *"Can you put the same highlight that you put around the boxes of the
collections… around the icon of Manage collections when it's selected? … I'm in neon and I see it
pink."*

He was right, and it was wrong on **8 of the 11 skins**, not just his. The halo used the `tag` role;
what a skin actually paints around a selected card is its `surfaces.selected.edge` list. On neon that
is `accent` `#FF3CC8` (pink) while `tag` is `#8FEBFF` (pale cyan) — two unrelated parts of the skin.

**Now:** `selected_edge_role()` reads the `selected` edge recipe and prefers the **`glow`** entry (a
glow IS a halo — the same visual thing), then the `ring`, then the first usable entry, falling back to
`tag` for a skin that defines none. All 11 skins now agree with their own card edges.

### R28.5 — The Start menu gains "Restart Row Stack", and the power rows are renamed (D65)

Owner: *"add to the Start menu an option to restart Row Stack, so it does not restart the whole
system."* Then, seeing it: *"the menu power rows should be restart row stack, restart console, shut
down console."*

**Final order and names, lightest first:** `Restart Row Stack` · `Restart console` · `Shut down console`.
**No power row is a bare verb** — every one names what it acts on. A check enforces that.

⚠⚠ **THE BLOCKING FINDING, found while building it: a service restart does NOT reach the exit path
that applies staged edits.** Two independent reasons — the apply block is gated on EmulationStation
running (false since the console boots straight into Row Stack), and `systemctl restart` SIGTERMs the
whole cgroup, so every line after `app.py` returns is unreachable. **The row therefore runs
`RowStack.sh --save` FIRST**, exactly as Turn off and Restart already do. Without it the owner's
pending collection and settings edits would sit unsaved across the whole restart.

### R28.6 — A stale check, not abandoned work (D66)

`ui_gpage.py` failed its own selftest and was reported to the owner as "another session's abandoned
BROKEN work", which blocked his Played filter from deploying. **That was wrong.** The feature —
`gpage_desc_lines` reading through `library.game_desc(app_dir, game)` — is correct and complete. The
CHECK was written against the **v7** descriptions layout (one `descs.json` at the app-dir root, cache
keyed on `app_dir`) while the library had moved to **v8** (one file per system at
`descs/<system>.json`, cache keyed on `(app_dir, system)`). It failed while the code worked.

⚠ **Lesson recorded because it cost a deploy:** a red check was read as broken code without reading
WHY it was red. The check is now repointed at v8 and carries a note naming the layout and telling the
next reader to look at `library._descs_path` before suspecting the drawing code.

## Decisions — RULED (section 28), 2026-09-16 late

| # | Question | Ruling |
|---|---|---|
| D61 | The loading screen | **The spinning cassette ALONE.** No panel, ring, caption or bar. Voids R8.1/R8.2/R8.4; the hourglass of R8.3 is retired on period grounds (R28.1) |
| D62 | Why it did not spin | **The frame picker was right; the DRIVE was missing.** One throttled repaint mechanism, `tick_loading`. The settings path was still frozen and is the one he was watching (R28.2) |
| D63 | The Manage collections card | **NO BOX, EVER** — in either state. Selection is shown on the icon. No ring, outline, underline or plate (R28.3) |
| D64 | The halo's colour | **The skin's own selected-edge role**, glow first — not `tag`, which disagreed on 8 of 11 skins (R28.4) |
| D65 | The power rows | `Restart Row Stack` · `Restart console` · `Shut down console`, lightest first, no bare verbs. ⚠ The new row MUST save staged edits first (R28.5) |
| D66 | `ui_gpage.py`'s failure | **A stale check, not broken code.** Repointed at the v8 layout (R28.6) |

### Still OPEN at the end of this pass — ⚠ CORRECTED, see the CLOSING section at the end of this file

> ⚠ **Four of the five entries below are STALE.** They were true when § 28 was written and were
> overtaken the same night. The list is left standing because it is the record of what was open at
> that moment; the corrections are immediately after item 4. Do not act on this list on its own.

1. **The settings busy screen** — being fixed; until it lands, the Wi-Fi switch and the value pickers
   show a still cassette for 25-120 s.
2. **Selection reads quietly on `jade`**, the owner's live skin — its accent and its resting grey are
   only 1.12:1 apart in lightness, so selection rests on hue, artwork strength and size. Measured, not
   guessed; worth a look on the device.
3. ⚠ **NOTHING IS COMMITTED.** Three sessions' finished work sits uncommitted in one tree, and the 46
   console tiles have never been committed at all — they exist in one working copy on one machine. The
   owner has been asked three times and has not ruled.
4. **Speed per console's ordering**, **"Shows facts only"**, and **the Capcom/arcade pictures** — all
   still open from § 27.

**Corrections to the five entries above, 2026-09-16:**

| # | Then | Now |
|---|---|---|
| 1 | The settings busy screen was frozen for 25-120 s | **LANDED.** `settings.apply` runs its subprocess on a worker thread through `settings._pump` and drives `tick_loading`, so the Wi-Fi switch and the value pickers animate. All nine self-checks pass; every touched file matches the console byte for byte |
| 2 | Selection reads quietly on `jade` | **DEAD — the cue it described no longer exists.** That concern was about the soft halo. Three further rounds replaced it: the colour now follows **what the skin CHANGES to when a card is selected**; the primitive changed from `blit_halo` to `blit_outline`, a **crisp opaque outline** built from a thresholded white mask (`ui_rows.tile_mask`), because colour-modding the artwork multiplies the skin's colour by the picture's own dark pixels; and the outline was then restricted to the **selected state only**, with the resting picture dimmed to match its washed neighbours. Measured on all eleven skins — **none below 4.9:1** — and confirmed by the owner on the handheld |
| 3 | Nothing is committed | Still factually true, stated once as a fact. It is the owner's call and he has made his position clear; no agent raises it again |
| 4 | Speed per console's ordering | **RULED AND BUILT.** Both console lists are ordered by **usage**, unplayed consoles alphabetical below — which is what voids D1 |
| 4 | "Shows facts only" · the Capcom/arcade pictures | **Genuinely still open.** Both carried into the CLOSING section below |

**Also landed after § 28 was written, and therefore missing from it:**

- **Holding UP or DOWN auto-repeats** in every list — 0.40 s to the first repeat, then 0.07 s. ←/→
  deliberately **never** repeat: a sideways press applies instantly, and Front light colour restarts
  the console.
- **`Restart Row Stack`** in the Start menu, which runs `RowStack.sh --save` **first** — a
  `systemctl restart` does not reach the exit path that applies staged edits (R28.5).
- **The power rows**: `Restart Row Stack` · `Restart console` · `Shut down console` — no bare verbs.
- **Manage collections is boxless in BOTH states**, selection shown as the crisp outline on the icon.

---

## CLOSING — this run is CLOSED, 2026-09-16

> **Read this section BEFORE reading the document top to bottom.** Everything above is the record of
> what was ruled *when*, reversals included. Nothing above was rewritten when it was superseded, so a
> sequential reader WILL meet dead requirements stated with full confidence. This section is the map
> of which ones are dead. It adds no new requirement and rules nothing new.

### Status

**Closed 2026-09-16.** §§ 1-8 and §§ 20-28 are built, deployed to card 1, self-tested on the handheld,
and confirmed by the owner in his own words: *"I have checked and it looks good."* 66 rulings, D1-D66.
All nine self-checks pass, and every file touched by this run is byte-identical (md5) between the
vault and the console. Nothing in this document is awaiting a build.

### ⚠ Dead requirements — what a top-to-bottom reader will otherwise trip on

| Stated above as a requirement | Its real status |
|---|---|
| **D1** — "the consoles in the Emulators card are listed alphabetically" (§ 1, R1.3) | **VOID.** Both console lists are now ordered by **usage**, with the consoles he has never played alphabetical below that (§ 28). Do not re-alphabetise either list. |
| **§ 8's hourglass**, and **R8.1** (themed frame), **R8.2** (caption + progress bar on the frame), **R8.4** (a themed ring turning around the picture) | **ALL VOID (D61).** The loading screen is the **spinning cassette alone** — no panel, no ring, no caption, no bar. The hourglass picture was retired on period grounds (R28.1). |
| **D59** — mark Manage collections with a `ring`; and its own first fix, "no box at rest only" | **BOTH VOID (D63).** The card carries **NO box in either state**. Selection is a crisp outline drawn on the icon itself — never a ring, underline or plate. |
| **R28.4** — the halo takes the skin's selected-edge role (D64) | **SUPERSEDED the same night.** There is no halo any more. The colour follows **what the skin CHANGES to when a card is selected**, and the primitive is `blit_outline` — a crisp opaque outline from a thresholded white mask (`ui_rows.tile_mask`) — not `blit_halo`, whose colour-mod multiplied the skin's colour by the picture's own dark pixels. Selected state only; the resting picture is dimmed to match its neighbours. All eleven skins measured, none below 4.9:1, owner-confirmed on the device. |
| **R3.2** — rename the two Bluetooth rows | **Already void before this run closed** — both rows are deleted instead (§ 23, D46). R23.3 says so; the § 3 text does not. |
| **R22.5** — Start-menu row order | **A finding, not a change.** With the Sleep row gone the order was already correct; nothing was reordered for it. The Start menu has since changed anyway: the Picture show row was deleted (D50), `Restart Row Stack` was added, and the power rows were renamed (D65). |
| **R8.6** — "he is judging a fallback that was never meant to ship" | **Premise dead.** The screen it described no longer exists (D61). |
| **R21.1** — the Picture show keeps a Start-menu row | **Narrowed by D50**: the row is deleted, the screen and all its machinery stay. **Select is the only way in** (R21.3, unchanged). |
| **§ 28's own "Still OPEN" list** | **Four of its five entries are stale.** Corrected in place, immediately below that list. |

### What is live on the handheld now

The Emulators / Look / Network / Library card restructure (§§ 1-4), the one header design with centred
titles (§ 5), contrast-safe ink on every skin plus the five new checker rules (§ 6), the Device card
restructure and its in-program "About this console" pop-up (§ 20), the Picture show on Select with the
Sleep row gone (§ 21, as amended by § 26), the final row orders (§ 22), the Bluetooth rows deleted
(§ 23), no maker stripe on the console cards (§ 24), Manage collections as one ordinary card (§ 25),
and the whole device-driven pass of §§ 27-28 — softened card wash, owner photographs as a third source
of console art, 11 skins, five row renames, value columns on the stick rows, two description chips
deleted, the Played filter, and the animated cassette with its `tick_loading` drive.

**And, after § 28 was written:** the settings busy screen animates (`settings._pump` runs the
subprocess on a worker thread and drives `tick_loading`; `settings.py` still imports no PySDL2 — the
repaint arrives as a callback from the UI layer); both console lists are ordered by usage with
unplayed consoles alphabetical below; holding UP or DOWN auto-repeats (0.40 s, then 0.07 s) while
←/→ never repeat by design; `Restart Row Stack` sits in the Start menu and runs `RowStack.sh --save`
first; the power rows read `Restart Row Stack` · `Restart console` · `Shut down console`; and Manage
collections is boxless in both states with the crisp outline as its selection cue.

### Still open — and where each one lives now

Nothing here blocks the build; none of it was dropped silently.

1. **The Capcom / arcade pictures.** EmulationStation's EpicNoir theme ships ONE joystick image for
   twelve arcade systems, so five cards on his rows are byte-identical. The theme cannot fix it —
   only new photographs can. He asked about the Capcom systems specifically and nothing was built.
   **Captured as a task in `../../../r36h-tasks.md`.**
2. **"Shows facts only"** — the fourth description chip, on `info` rows. He deleted two siblings
   (D57) and was never asked about this one. Arguably the one worth keeping: an `info` row draws no
   mark at all on its right, so nothing else says it only reads. **No task** — nothing is waiting on
   the answer; ask him the next time chips come up.
3. **R27.11 — every side-scrolling row also opens a list (D60).** Ruled DO IT, sized SMALL in
   `gaps/side-scroll-survey.md`, **not built**. The obstacle is named there: a row with `"pick": True`
   loses side-scrolling today, and he wants both routes.
4. **This run's work is not committed to git**, and the 46 console tiles have never been committed.
   Stated once, as a fact. It is the owner's decision and he has made it clear he will commit when he
   chooses — no agent raises it again.
5. **Two dead artwork files** — `assets/tiles/ui-hourglass.png` (retired with the hourglass) and
   `assets/tiles/collection-paw.png`. Already covered by the existing task *"Delete the dead Row
   Stack tiles on the card and in the vault"* in `../../../r36h-tasks.md`; **no new task was minted.**
   That task's hold — "do not delete the hourglass tile out from under a half-built screen, confirm
   with the cosmetics run first" — **is released by this closing**: `LOADING_TILE` is now
   `tiles/ui-tape`. The hourglass source stays parked at `../../icons/gen/_alt-hourglass-retired/`.

### Deliberately left, with reason — NOT tasks

- **Two loading screens never animate.** The franchise build finishes in about **0.55 s** on the
  device, and the arcade clone check runs **once ever** and is cached from then on. Both are far
  under the time a viewer needs to see a spin, so wiring `tick_loading` into them would buy nothing
  observable. Judged below the bar and left on purpose — recorded here so nobody "discovers" it later
  as a defect.
- **The three screen titles proposed in R5.3** — *Report 3*, *Choose what to delete*, *Choose what to
  fix* — went in unvetoed. He said he would rule by looking; he has now used the build and said it
  looks good. Treat them as **accepted by use**, not as an explicit ruling: if he objects to one, it
  is a rename, not a reopened design.
