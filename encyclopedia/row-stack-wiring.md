---
type: proposal
tags:
  - r36h
  - gaming
---

# Opening the Encyclopedia from Row Stack

> ✅ **2026-09-16: FINAL PLACEMENT APPLIED ON SD1 — Encyclopedia is card 0 in Consoles. Owner has opened it repeatedly and verified both navigation fixes; separate visual approval of placement remains unrecorded.**
> Current handoff: `build/performance-media-20260916/status.md`. Bookmarks removed and confirmed gone;
> startup remains ~5 seconds, media playback unverified. Proposals below are historical, not work to apply.
> The first deploy mistakenly made a separate Encyclopedia row. The owner corrected the mental model:
> it belongs in the existing Consoles row, just as Manage collections is card 0 in Collections. The
> final SD1 patch puts the Encyclopedia card first in Consoles and launches
> `/roms/tools/Encyclopedia.sh`; Row Stack was restarted after an on-console `app.py --selftest`
> passed. Backups: `app.py.bak-encyclopedia-20260916`,
> `ui_rows.py.bak-encyclopedia-20260916`, `app.py.bak-encyclopedia-row0-20260916`,
> `ui_rows.py.bak-encyclopedia-row0-20260916`.

## The original proposal (kept for its reasoning)

⚠ **Nothing below has been applied, and no file under `rowstack/` was edited.** Owner ruling N1
(nothing in Row Stack is edited tonight). This is the owner's call. Line numbers were read from
`rowstack/` on 2026-09-16; re-read them before editing, because other sessions change these files.

## What there is to launch

The deploy (`encyclopedia/make_deploy.py`) puts the launcher at **`/roms/tools/Encyclopedia.sh`**
(the tools root) and the program at `/roms/tools/Encyclopedia/`.

- `/roms/tools/Encyclopedia.sh` opens Find (the ways in).
- `/roms/tools/Encyclopedia.sh --page megadrive` opens one machine's page.

B on the last page closes the Encyclopedia and returns to Row Stack. A crash ends on a box that A
dismisses, so the owner is never left on a dead screen.

## Ruling E10 wanted its own row. It is not a one-line change, and it is not recommended tonight

Ruling E10 asks for a fifth row on the landing screen, beside Genres, Collections, Consoles and
System. In Row Stack's code the four rows are fixed in five places, so a fifth row means editing all
of them:

| File | Line | What is fixed there |
|---|---|---|
| `rowstack/ui_rows.py` | 360-370 | the list of the four rows |
| `rowstack/ui_rows.py` | 380-381 | the saved cursor for each row must hold exactly **4** entries, or it is reset |
| `rowstack/app.py` | 301 | the starting cursors, `[0, 0, 0, 0]` |
| `rowstack/ui_rows.py` | 427-451 | what A does on a card in each row (a new row does nothing until added) |
| `rowstack/assets/tiles/` | — | a picture for the card |

Row Stack is the console's whole front end. An error in any of those five places stops it starting,
and the owner lands in the blue BaRT rescue menu at every power-on.

## Recommended: a ninth card on the System row

**What it does:** the System row gets an "Encyclopedia" card. Open the card, press A on its one row,
and the Encyclopedia starts. Row Stack hands the screen over and takes it back afterwards, the same
way it runs File browser or Manage Wi-Fi today (`launch_script`, `rowstack/app.py` 1093-1104).
**That is two presses, not one.** Ruling E10 and task T1 (one press from the console card you are
playing) both need the bigger change described above.

### The change

**File:** `rowstack/settings.py`. **Where:** inside `SECTIONS`, after the `device` card closes at
line 720 (`    },`) and before the list closes at line 721 (`]`). Insert:

```python
    {
        "key": "encyclopedia",
        "name": "Encyclopedia",
        "items": [
            {"key": "encyclopedia_open", "name": "Open the Encyclopedia", "type": "app",
             "cmd": "/roms/tools/Encyclopedia.sh",
             "desc": "The history of the machines you play: how each was made, sold and ended, "
                     "with the people behind them. Reads without a network. B leaves it."},
        ],
    },
```

**File:** `rowstack/settings.py`, **lines 2173-2175**: Row Stack's selftest pins the card order
the owner dictated on 2026-09-16. Without this edit the selftest fails. Add the new key in the place
the owner chooses. Recommended: last, so his dictated order stays as it is:

```python
        assert [s["key"] for s in SECTIONS] == [
            "network", "performance", "screen_sound", "themes",
            "emulators", "library", "files", "device", "encyclopedia"], SECTIONS
```

**Picture:** the card looks for the tile `section-encyclopedia`. No picture exists, and what Row
Stack draws for a card with no picture has NOT been checked. Before deploying, run
`rowstack/app.py --shot` on the System row and look at the result.

### Why not the Library card

The Library card's six rows and their words were dictated by the owner (R4.1, D5/D6, R7.2: "this
order must NOT be tidied"). They are pinned at `rowstack/settings.py` 2144-2151. A row added there
would break a ruling, not only a test.

### ⚠ Before editing

`settings.py` marks `SECTIONS` as a **generated block** (lines 226 and 722). No generator was found
in `rowstack/` outside the `build/` backups. If one still exists, an edit made by hand is lost the next
time the block is generated. Find out which is true first.

### Checks, then deploy (Row Stack's own rules, `rowstack/CLAUDE.md`)

1. `python -X utf8 rowstack/app.py --selftest` and `python -X utf8 rowstack/rows.py` pass on the PC.
2. Deploy the Encyclopedia first (`encyclopedia/make_deploy.py`), so the command has something to run.
3. Deploy Row Stack with its own `make_deploy.py`, then run `app.py --selftest` ON the console and
   restart the service with remote access on. **A change that stops Row Stack starting leaves the
   owner in BaRT.**
4. On the handheld: open the card, start the Encyclopedia, press B until it closes, and confirm Row
   Stack comes back with working buttons.

## How to undo it

Delete the inserted `{ "key": "encyclopedia", ... },` block and `, "encyclopedia"` from the
assertion, then redeploy Row Stack. The Encyclopedia's own files on the card can stay. Nothing in Row
Stack reads them, and they do not affect how the console starts.

## What stays open

- **T1, one press from a console card**, needs a Row Stack button on the console card that runs
  `Encyclopedia.sh --page <id>`, plus a table that maps each console folder to its page
  (`megadrive` → `megadrive`, `mastersystem` → `mastersystem`, …). Neither exists.
- **Skin:** the Encyclopedia uses Row Stack's default skin (`skin`), not the one the owner picked.
  The pick is saved in Row Stack's prefs, and the build contract allows reading only the skin files.
  `--skin NAME` on the command line overrides it.

---

## Appendix — Option B: the OWN ROW the owner actually ruled (E10)

⚠ **Added by the orchestrating session, 2026-09-16.** The recommendation above is a build seat's, and
it quietly declines an owner ruling. E10 is the owner's decision, so his option is written out here in
full too. **He chooses; neither option is applied.**

**What he gets that Option A does not:** one press from anywhere on the landing screen, the
Encyclopedia as a world of its own rather than a setting buried in System, and the shape he asked for.
**What it costs:** five edits instead of one, to the program the console boots into.

### The five edits

1. **`rowstack/ui_rows.py` ~line 360** — add a fifth entry to `data`, after the `system` row:
   ```python
   {"key": "encyclopedia", "label": "Encyclopedia",
    "items": [{"key": "encyclopedia_open", "name": "Encyclopedia",
               "tile": "section-encyclopedia"}]},
   ```
2. **`rowstack/ui_rows.py` ~line 380** — `enter_rows()` resets the saved cursor unless it holds
   exactly **4** entries. Change both the length test and the default to **5**:
   `len(st["row_idx"]) != 5` and `st["row_idx"] = [0, 0, 0, 0, 0]`.
3. **`rowstack/app.py` line 301** — the starting cursor `"row_idx": [0, 0, 0, 0]` becomes
   `[0, 0, 0, 0, 0]`.
4. **`rowstack/ui_rows.py` ~lines 427-451** — what A does per row. Add the `encyclopedia` case, calling
   the same `launch_script` path the System row's File browser and Manage Wi-Fi already use
   (`rowstack/app.py` 1093-1104), with `/roms/tools/Encyclopedia.sh`.
5. **`rowstack/assets/tiles/section-encyclopedia.png`** — the card picture. The tile builders live in
   `rowstack/assets/` and the generated pixel-art method is `rowstack/icons/CLAUDE.md`. ⚠ `icons.py gen`
   is a PAID image call.

### ⚠ Why this is riskier, stated plainly

Row Stack is the console's entire front end and it boots straight into it. **A mistake in any of these
five places stops it starting, and every power-on lands in the blue BaRT rescue menu.** Edits 2 and 3
are the dangerous pair: the cursor length is checked in one file and set in another, and changing only
one of them resets the owner's cursor on every entry — a symptom that looks like a different bug
entirely.

**Do it in this order:** the tile picture first (harmless), then 1, then 2 and 3 **in the same change**,
then 4. After every step: `python -X utf8 app.py --selftest`, `python -X utf8 rows.py`, and a restart
of the service on the device with remote access ON, per `rowstack/CLAUDE.md`. Row Stack's own selftest
pins the System card ORDER the owner dictated, so run it — it will catch a row list you have disturbed.

### Recommendation between the two

**Option A tonight, Option B when he is at the console.** Not because B is wrong — it is what he asked
for — but because A cannot stop the console booting and B can, and he is not here to be rescued from
BaRT. A is also fully reversible by deleting one block. Once he is sitting in front of it with remote
access on, B is a twenty-minute change with a selftest after every step.
