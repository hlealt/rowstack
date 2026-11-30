> Source: `archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/owner-rulings.md` (its archive place), at vault commit `f2a338a456`, blob `a7a11e22e6ef`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# What the owner decided, in his own words, and what it means for Row Stack

**Read this BEFORE adding, removing or wording anything in Row Stack's System row.** The code and
the card layout are recoverable from git and from `plan.md`. This page is not: it is the owner's
judgement about which parts of the underlying console belong in Row Stack, why, and how they must
read. It was formed across one session of him actually using the thing.

Every ruling below is quoted from what he actually said, then what it settles, then what it implies
for a decision nobody has put to him yet. The implications are the point — a successor will face
cases this session never hit.

---

## 1. "Delete" means the program, not the row

> "i saw that you did not delete some of the programs like the add new games. Why? If I said to
> delete and to back up in the computer?"

**Settles:** when he says delete, the `.sh` comes off the card, not just the Row Stack row. The
standing backup rule is the tell — a row needs no backup, only a file does.

**Standing rule he set first:** *"for all that im saying to delete or modify the original program,
save a backup copy in desktop before"*. Backups this session went to
`Desktop/r36h-backup-20260914/`, sha256-verified each way.

**Implies:** he is willing to lose functionality he does not use, permanently, to keep the menu
short. Do not soften a deletion into a hide. Do ask when deleting would strand something else
(below), but never to talk him out of the deletion itself.

**He overrides the backup rule case by case:** *"this one needs no backup"* (the 256 MB PortMaster
6.51 folder). An explicit waiver beats the standing rule; absence of a waiver does not.

## 2. A description says what it does and when to use it. Nothing else

> "I don't care about the file name or where does it come from. It's not like that. I want a
> description is what does it do and when should I use it. That's it. Right? Plain words, few words,
> something who does not know how the system works"

**Settles:** the description contract. No file name, no folder, no script, no service, no command.
One or two short sentences. His words for things, not the system's: "the console", "your games",
"the light on the front" — never mount, daemon, config, partition.

**This killed two things on sight:** the September gamelist descriptions (written from reading the
scripts, mechanics first), and the `Replaces: <script name>` line the panel used to print, which is
exactly where-it-came-from information.

**He rejects a description that answers no question:**

> "in which handheld this is: the description is saying (it is already right... VERY bad
> description.. what if i change it? what if i import this system to a r36s?"

**Implies:** a description must survive the reader asking "so what?" and "when would I?". A true
statement that leaves those unanswered is a bad description even when accurate. Say what the setting
does, when you would reach for it, and what it costs if it goes wrong.

## 3. A label must carry meaning, not a degree

> "power saving is on 'more' and i cant change it.. and i dont know what more is"

**Settles:** `Off / Normal / More / Most` is not a scale anybody can read. More WHAT, than what.
Replaced with `Never / Normal / Sooner / Right away`, which says WHEN the thing happens, and a
description that names every value.

**Implies:** ordinal words only work once the axis is named. Prefer values that state when or what
happens. Where a scale is genuinely abstract, the description must enumerate every value.

## 4. Use the common icon, not the word

> "in every menu, there is the Opens > text... there is a very common icon that represent to open
> things, use it instead of the text"

**Settles:** `Opens ›` became the open-elsewhere mark (a box with an arrow leaving its corner) for a
row that LEAVES Row Stack, and a plain chevron for a folder that goes deeper. Both drawn from
rectangles, never a font glyph, because skin fonts draw missing characters as empty boxes.

**Implies:** he reads icons fluently and prefers them to repeated words. He also, without being
told, valued the distinction the split gave him — two different destinations had looked identical.

## 5. Break up a composite program and surface what is buried

> "see that bluetooh actually opens a program called arkos manager.. can u identiy this program and
> split it up, so that bluetooth enter bluettoth directly, as for other settings in this arkos
> manager? i now see that this program seems actually big and usefull, it has overclock in it,
> btw.. but if we can break it up, great.. u can modify the original file if needed (bringing to
> rowstack's UI is a nice to have) there may be hidden/buried things in this program that may be
> Worth exposing directly... specially in performance"

**This is the most load-bearing ruling in the session.** It is a standing instruction, not a
one-off: when a menu entry turns out to be a dashboard hiding several unrelated settings, MAP IT and
surface the parts directly. He explicitly permits modifying the original file, and he explicitly
flags **performance** as where buried things matter most.

**How it was honoured without taking the permission:** every setting in that tool turned out to be a
plain one-to-three-line system write with no dependency on the script, so they were LIFTED rather
than the file forked. That is strictly better than what he allowed — a future console update cannot
leave the new rows pointing at nothing. **Prefer lifting. Fork the original only when lifting is
impossible, and say so.**

**Implies:** the same treatment is owed to any other composite. The catalogue of what is still
buried is at the end of this page.

## 6. Toggles wherever a thing has two states

> "everything that's possible use the same toggle buttons that we already use for on and off"

and, unprompted, after seeing the built menu:

> "doesnt it make sense to make the usb stick a on/off button? in files"

**Settles:** he wants state visible and flippable on the row. Two rows for one thing (mount /
unmount) is the wrong answer.

**The hard limit, which he has not been told and does not need to be:** a stock script that opens
its own dialog menu cannot be driven headlessly — it would hang waiting for a button nobody can
press. Those become rows that SHOW their state and open their own screen. That compromise is
invisible to him and satisfies the intent.

## 7. Names must be true, not merely short

> "rename remote access to SSH (unless it enables more than ssh, then leave as is)"

**Settles:** he supplies the accuracy test himself. It enables ssh, smbd, nmbd, filebrowser and NTP,
so the name stayed general, and the password row became "Change remote password" rather than
"Change SSH password" for the same reason.

**Implies:** a proposed rename is a hypothesis to check against the code, never an instruction to
apply blindly. He will accept "no, because" when the reason is a fact.

## 8. Group related things next to each other

> "put network details right after join a network" · "put change password right under it" ·
> "put memory cards close to the usb entries in the menu"

**Settles:** ordering is by subject, not by kind. A setting and the thing you do with it sit
together. Network ended as three pairs: Wi-Fi then join then details; remote access then its
password; Bluetooth then pairing.

## 9. Few cards; sub-folders only at critical mass

> "I don't want to have, like, too many cards, right, submenus in the system row." ·
> "only for cases where there are too too many things and there are actually critical mass to nest"

**Settles:** six cards, unchanged. Measured reason he was right: only ONE card is fully on screen at
a time, so every extra card is another press on every trip; 8 rows fit before a card scrolls.

## 10. Cleanup is an objective in its own right

> "lets use this to clean up a bit"

**Settles:** removing dead weight is wanted for its own sake, not only as a side effect. He asked
what a thing was before deciding (*"what is the parked older version, JSM?"*), and deleted once told.

**Implies:** surface dead or duplicated things when you find them, with what they are and what they
cost. He will rule quickly.

## 11. He reasons about his own hardware — answer the question he actually asked

> "keep the ports engine, as it runs the ports i have in the device, right?"

**Settles:** the ports engine stays; only its menu entry went. He was right and he worked it out
himself.

**Implies:** when a deletion would break something he owns, say so plainly and let him rule. He does
not want to be protected from the decision, he wants the fact.

---

## What is still NOT surfaced, and what it would take

The catalogue this session produced but did not act on. Each line says where the evidence is, so
nobody has to re-investigate. **Nothing here has been put to the owner.**

### From ArkManager (full map: `out/s5-arkmanager.md`)

| Still buried | Could it be a direct row? | Note |
|---|---|---|
| USB-to-Wi-Fi adaptor mode-switch, and its persist option | Yes — file existence is readable | **The ONLY setting in that tool that survives a reboot** (a udev rule). Relevant the day he adds a Wi-Fi dongle |
| Per-core processor on/off | **Deliberately not** | All four cores share ONE policy so the tool's per-core choice is cosmetic, and nothing stops it switching off core 0, which hangs the console until a hard power cycle |
| ZRAM size | Not as it stands | The tool's own size picker writes a shell variable and nothing else. Row Stack's switch computes half of RAM instead |
| ZRAM detailed status, RAM/compression figures | As an information row | No such row type exists yet |
| Install BlueZ | Inert today | Needs internet; this console has none |

### Elsewhere in the menu (`out/s2-advanced-audit.md`, `out/s3-tools-audit.md`)

- **Wi-Fi off at boot.** `Wifi-Toggle.sh` carried it; that program is now deleted from the card. If
  he ever wants it, it is a third Wi-Fi state, and he cut Wi-Fi to simple connections on 2026-09-14,
  so it needs his word first.
- **Boot logo has no readable state.** Nothing records which logo is live; it stays a launcher.
  Fixable only by hashing the live file against the source folder, which the tool never does.
- **Gamma panel profile and temporary value have no readable state** for the same reason.
- **Plymouth boot splash** has a readable state (`appliedTheme`) but is a picker over a folder of
  themes — it would need a dynamic option list, which no row type does yet.
- **Ports SDL build** is readable and a real pick-one-of-eight; it stayed a launcher only because
  its own screen is already a clean list.

### Row types Row Stack does not have yet

1. **An information row** — text only, no action. Wanted by the ZRAM status and by anything that
   just reports.
2. **A picker whose options come from disk** — wanted by Plymouth themes and by the launch image.
3. **A confirm step.** Three stock scripts act the instant they are launched: one reboots with no
   warning, one wipes all play history, one cuts the card over. Row Stack marks them dangerous but
   adds no confirm of its own.

---

## The one-line doctrine

**Bring a setting into Row Stack when he might change it and its state can be read; bring it
DIRECTLY when a command can set it without a dialog; delete it from the card when he says he does
not use it; and word it so someone who does not know how the console works can tell what it does and
when to reach for it.**
