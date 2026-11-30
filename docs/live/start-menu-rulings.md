> Source: `archives/gaming-records/rowstack-build/rowstack-start-menu-20260914/read-first.md` (its archive place), at vault commit `f2a338a456`, blob `374228374f84`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# Absorbing EmulationStation's START menu into Row Stack

**Open this FIRST.** The sibling run `../rowstack-menu-absorb-20260914/` absorbed the *Options*
menu (the `/opt/system` scripts). This run is the different source: **EmulationStation's own START
menu**, whose settings live in `/home/ark/.emulationstation/es_settings.cfg`.

`../rowstack-menu-absorb-20260914/owner-rulings.md` still governs wording, row shape and card
count. Nothing here overrides it. This page adds the rulings taken in THIS session.

---

## Status

Six read-only investigation seats reported, then the console itself was probed over SSH
(2026-09-14, `10.0.50.34`, Remote Services already on). **Every blocker is now answered and there
are no open questions.** Fourteen owner rulings taken (R1-R12 below, R13-R14 after them). **Every item is built, DEPLOYED
to card 1 and verified on the device; the performance tune is applied. The owner has pressed no
button on any of it, and nothing is committed.** Deploy record: `../../SPEC.md` § Status, top block.

---

## The owner's ask, verbatim

> now some things i want to bring in from the start menu
> display — brightness (show overlay not needed, on by default)
> UI — screensaver timer (not bring from there, but create one for rowstack, with our screensaver);
> show clock (and we must create a clock.. again, not bringing, creating); there are these game
> loading image mode.. if this impacts performance, bring it to performance.. otherwise ignore
> Emulator settings (it would be cool if we could bring it, but it would be its own card/sub menu)
> advanced settings — vram limit; optimize images vram use; threaded loading; any other that impacts
> performance; log level (nice to have)
> sound — system volume; áudio device; play theme musics; verbal battery warning (lets make this
> visual.. if it adds too much weight or complexity, no need to do now, just document); enable vídeo
> áudio
>
> FYI, much of these rulings and "imports" i am making is because in the future i want to make
> rowstack standalone, as a lighter alternative to the emulation station and whatever other system
> this runs, so i am ruling basically what i want to have in the final system.

---

## Owner rulings taken this session

### R1 — No clock. At all.

> "never check. ignore clock, dont need it"

**Settles:** the clock is cut, and so is the question of whether this handheld keeps time. Do not
re-propose it. **Implies:** he will drop a feature rather than chase an unverified dependency —
when a want rests on an unproven fact, put the fact to him before the design.

### R2 — Idle means dim, then screen off — and EmulationStation must behave the same way

> "option 1, but then make the screensaver of the start menu in rowstack also do the same"

**Settles two things.** (1) Row Stack's idle behaviour is dim → blank → wake on any button, NOT an
artwork screensaver. (2) EmulationStation's own screensaver, which today plays random game videos
(`ScreenSaverBehavior = "random video"`), is changed to match, and that control is surfaced in Row
Stack. **One setting, one behaviour, whichever program is on screen.**

⚠ **Partly impossible as stated, and he has not been told yet.** This EmulationStation fork's
`ScreenSaverBehavior` accepts only `black`, `random video`, `slideshow` — **there is no `dim`**
(verified: `strings` of the binary, 2026-09-14). So EmulationStation can go straight to black but
cannot dim first. Row Stack's own can do both. The closest honest match is: Row Stack dims then
blanks; EmulationStation blanks. **Put this to him before wording the row.**

**REVERSED IN PART BY R9 (same session).** Once told EmulationStation cannot dim, he chose to leave
EmulationStation alone entirely. Only Row Stack gets the new idle behaviour. **Build no
EmulationStation screensaver rows.**

**Implies:** where the console and Row Stack both have an opinion about the same thing, he wants ONE
answer, not two rows. This is a new rule — check for a duplicate before adding any row.

### R3 — Emulator choice is per-console, not per-game

Picked "per-console only" over per-console-and-per-game. **Implies:** he reaches for this when a
whole console runs badly, not to nurse one game. A per-game layer is not wanted and is not a
deferred want — do not build toward it.

### R4 — EmulationStation's own performance settings get tuned once, not given rows

Picked "tune once, no rows, document it" for VRAM limit, optimize-images-VRAM, threaded loading and
log level, after being shown they are settings of the program he plans to delete.

**Implies (the general rule this establishes):** the test for a row is **how often he would change
it**, not whether the old menu had it. A set-once value is tuned, recorded, and given no row.

### R5 — Probe the device rather than guess

Authorised the SSH probe over the three alternatives. **Done** — see § Probe results. Everything
that was blocked is now answered. **Implies:** reach for `procedures/console-ssh.md` before writing
a line of code against an unverified path. The console was reachable with no owner action needed.

### R6 — Theme music: check first, then decide

> "Check if it's already on the card, then decide"

**Half-settled.** The sound library IS on the card (`libSDL2_mixer-2.0.so.0.2.2`) — so no new
dependency, contrary to what was expected. **But a second gap surfaced that he has not ruled on:
Row Stack has no music to play.** EmulationStation's theme music comes from the theme's own audio
files; Row Stack's skins carry none. Building this means also choosing and loading music onto the
card. **SUPERSEDED BY R10 — he dropped it.**

### R7 — Standalone: build two now, record two as to-dos

Folded into this run: **a restart loop so a crash is not a dead console**, and **power off / reboot
/ sleep**. Recorded as to-dos: finding the boot autostart, and owning the favourites / play-history
writing.

⚠ **The boot-autostart to-do is already answered** — the probe found it (see § Probe results), so no
task was minted for it. Only the favourites/play-history one became a task.

⚠ **The restart loop protects nothing today.** Row Stack is launched from the tools menu and returns
to EmulationStation; a crash today lands him back in the carousel, not on a dead console. It only
matters the day Row Stack is the boot target. **He was told, and ruled R11: document it, write no
file.** The power off / reboot / sleep half of R7 still stands and is still to build.

### R8 — Brightness is five named steps, not a sliding bar

Picked the `choice` pattern the CPU and GPU speed rows already use over building a new control type.
**Implies:** he will take the cheap shape when it is honestly presented against the expensive one —
present the cost, do not pre-decide.

### R9 — EmulationStation's screensaver is left alone

Told that EmulationStation's fork offers only `black` / `random video` / `slideshow` and cannot dim,
he chose "Leave EmulationStation's alone" over making the two match.

**Settles:** no `ScreenSaverTime` or `ScreenSaverBehavior` row is built, and EmulationStation keeps
playing random game videos when idle. **This reverses half of R2.**

**Implies — and this is the reusable part:** he accepted two different idle behaviours rather than
degrade Row Stack's to match a limitation of the program he is replacing. **Row Stack is not held
back to the console's level.** When the old system cannot do what Row Stack can, Row Stack does it
anyway and the old system is left as it is.

### R10 — Theme music is dropped, not deferred into this run

> "Drop it — document and move on"

**Settles:** no audio work in this run. The finding that matters for whoever revisits it: **the sound
library is already on the card** (`libSDL2_mixer-2.0.so.0.2.2`, verified 2026-09-14), so the obstacle
is CONTENT, not code — tracks must be chosen, put on the card, and bound per skin. Row Stack's skins
carry no audio; EmulationStation gets its music from its theme's own sound files.

### R11 — The restart loop is documented, not written

> "just document it very well and leave a next step, dont write no file"

**Settles:** **write no service file.** The documentation is the deliverable — see
§ Standalone: the restart loop, below.

**Implies:** when something protects nothing today, he wants it understood and ready to execute, not
sitting on disk unused. Prefer a well-written next step over speculative scaffolding.

### R12 — Two new cards, and he overrode his own six-card limit knowingly

Chose "Two new cards: **Screen and sound** and **Emulators**" over folding them into folders, having
been shown that this is the option costing him the most presses per trip.

**Settles:** eight cards. **Do not cite last session's ruling 9 against this** — he was shown the cost
and took it anyway.

**Implies:** ruling 9 was about avoiding needless nesting, not a hard cap. A subject big enough to
name deserves its own card; the limit bends for a real subject and holds against a folder built for
tidiness.

### R13 — All three power rows, even though the power button already does two

Told that the console's physical power button ALREADY powers off and sleeps (the `oga_events`
service owns the power key; `logind.conf` sets `HandlePowerKey=ignore` so it can), and that Restart
is the only power action the button cannot do, he chose **"All three anyway"**.

**Settles:** Turn off / Restart / Sleep all live at the end of the Device card.

⚠ **Place superseded 2026-09-15 night** (owner: "shutdown, restart and sleep should be in the start button,
not in the device menu"): the three rows now live in the Start menu, behind the same confirm
(`settings.POWER_ITEMS`; `../../SPEC.md` top status block). The choice of all three still stands.

**Implies:** he will accept a deliberate duplicate of a hardware button for the convenience of
having everything in one place. **Do not remove one of these later on a tidiness argument** — it was
put to him with the duplication named and he took it knowingly. Note the shape of the rule though:
this is a duplicate of a BUTTON, not of another row. R2's "one answer, not two rows" still stands
for settings.

### R14 — Emulators is a flat list, ordered most-used first

> ⚠ **STRUCK 2026-09-15 — the owner reversed this.** The Emulators card is now ordered
> **alphabetically, by the console’s readable name**. Decision D1 of
> `../rowstack-cosmetics-20260915/requirements.md` carries his ruling and the reasoning: this is not
> a list he browses, it is one he opens already knowing which console he came to fix, and a
> favourites-derived order moves a console every time his favourites change. **Everything below in
> R14 is history.** The live requirements are R1.3 and R1.4 of that document.

Chose a flat 39-row list ordered by use, over alphabetical and over folders by manufacturer.

**Settles:** no nesting. **How "most-used" is derived matters more than the ruling** — it is computed
live, never hardcoded: favourites per console descending, then game count, then name. So the order
re-sorts itself as his library changes instead of going stale. Play counts were rejected as the key:
only 21 consoles have ANY play count and the highest is 27, too thin to order by. Favourites are
what he actually marked — psx 43, n64 32, gba 28, snes 28, psp 27.

### R15 — NOTHING that only configures EmulationStation belongs in Row Stack

> "it makes no sense to have inside role stack configurations of … this layer … the emulators
> configurations do make sense to have because once we drop this layer we'll still gonna have the
> emulators … but i dont want anything regarding this layer inside role stack"

**The layer he means is EmulationStation** — the menu-and-launcher program Row Stack is replacing. He
did not have its name to hand; that is the thing.

**The test, and it is a single question:** *if EmulationStation were deleted tomorrow and Row Stack
booted the console directly, would this row still change anything?*

- **No** → it does not belong in Row Stack. Remove it.
- **Yes** → it stays, whatever it is called.

**Emulator and core choices STAY.** He reasoned it out himself: the emulators are separate programs
and outlive EmulationStation, so choosing between them keeps working. The Emulators card is safe.

**⚠ Judge by what a row WRITES, never by what it is called.** He was shown this and it is the whole
difficulty of applying the rule:

| Row | Sounds like | Actually is | Verdict |
|---|---|---|---|
| `Picture at power-on` | an EmulationStation thing | the Plymouth BOOT SPLASH — the operating system's first screen | **stays** |
| `Loading picture` | the same kind of thing | EmulationStation's own loading logo | **goes** |

**This generalises R4.** R4 settled one case — four EmulationStation performance values got no rows.
R15 is the rule behind it, and it is now the standing test for every row, old and new.

**APPLIED 2026-09-14.** Two seats classified every row; five failed and were removed, one was
rewired to stop depending on EmulationStation, and one folder was renamed because removing half its
contents made its name untrue. The full classification, including every row that STAYS and why, is
`emulationstation-layer-scan.md` beside this file. **Read it before removing any row under this
rule** — it already contains the answer for every row that exists today.

**⚠ What this rule does NOT license.** Deleting a row is not agent cleanup. On the day this ruling
was given, a row had just been deleted on his instruction and he immediately said *"don't just go and
delete — check it"*, and he was right: the folder held two items he wanted. **Classify, put the list
to him, THEN remove.** A row removed on an agent's own reading of this rule is the same failure as a
row added on one.

### R16 — JSM is retired, and Row Stack SUBSTITUTES it everywhere

> "I want JSM … totally obsolete. I'm not going to use it anymore. So I want everything moved to the
> row stack folder, and I want row stack rewired. And don't worry if that breaks JSM because you're
> going to delete JSM from the device after that."

and, when asked what the PC tool should do about it:

> "whatever jsm sync does, in whatever game-library does, from JSM, make it do from row stack. Row stack
> is gonna substitute JSM."

**Settles three things.**

1. **Row Stack's data leaves JSM's folder.** It had lived at `/roms/tools/JSM/` since Row Stack was
   forked from JSM — `RowStack.sh` set `DATA="/roms/tools/JSM"` so a mark made on the console still
   reached the PC by the path the `game-library` CLI knew. New home: **`/roms/tools/RowStack/data/`**.
2. **Substitute, never just unhook.** Anything in the `game-library` CLI that acted on JSM now acts on Row
   Stack — including the verb named after JSM, which is renamed, and the config pull that copied
   JSM's program files, which now copies Row Stack's. **Not** "delete the JSM bit".
3. **Breaking JSM is acceptable and expected.** It is being deleted from the device.

**⚠ The dependency he did not have in mind, and it is the reason this is not a one-line change:**
the PC-side `game-library` CLI reads `tools/JSM/marks.json` and `tools/JSM/deletions.jsonl` **by exact
path** (`game-library.json`, `core/marks.py`, `verbs/jsm_sync.py`). That is his live library tool, NOT
JSM. Moving the data without moving `game-library` makes it read nothing and report **no marks** rather
than an error — silence that looks like a real answer. **Both sides land together or neither does.**

**Why a `data/` SUBFOLDER and not the program folder root:** `SPEC.md` § Deploying clears stale
program files with a `-maxdepth 1 -name '*.py' -delete` sweep before extracting, and that same
section records `menu/` and `skins/` being destroyed by careless deploys. Data one level down cannot
be caught by the sweep. **`data/` now joins `menu/` and `skins/` as a folder a deploy must never
touch.**

**⚠ No fallback to the old path, by instruction.** A reader that quietly falls back hides a
half-finished move. A missing file must be visible.

**Implies:** when he retires a thing, he wants its successor to inherit the job, not the job to
disappear. Ask "what took this over?" before deleting anything that something else called.

---

## Probe results — the device, 2026-09-14

Every one of these was "NO EVIDENCE ON DISK" before the probe. Commands are read-only.

| Thing | Answer | How |
|---|---|---|
| **Brightness** | `/sys/class/backlight/backlight/brightness`, range **0-160**, currently **32**. `max_brightness` 160, `actual_brightness` confirms | Plain file |
| **Brightness permission** | ⭐ **No `sudo` needed.** The file is `root:video` mode `rw-rw-r--`, and user `ark` is in group `video`. A udev rule makes it so on every boot (`/etc/udev/rules.d/10-odroid.rules` runs `chgrp video` + `chmod g+w`) | `ls -la`, `id ark` |
| **System volume** | ALSA simple control **`Playback`** on card 0, range **0-237**, currently **141 (59%)**. Set with `amixer -c 0 sset 'Playback' N%` | `amixer -c 0 sget 'Playback'` |
| **Volume persistence** | Survives reboot — `alsa-state` is enabled and `/var/lib/alsa/asound.state` is live | `systemctl is-enabled alsa-state` |
| **Audio device** | ⭐ **A real four-way choice exists**: ALSA enum **`Playback Path`** with values `OFF` / `SPK` / `HP` / `SPK_HP`, currently `SPK_HP` (speaker and headphones both). Not a card choice — `aplay -l` shows ONE card, the rk817 codec | `amixer -c 0 sget 'Playback Path'` |
| **Sound library for music** | ⭐ **Already installed**: `/usr/lib/aarch64-linux-gnu/libSDL2_mixer-2.0.so.0.2.2`. No new dependency, no internet errand | `find / -name 'libSDL2_mixer*'` |
| **Boot autostart** | ⭐ **Found** — `/etc/systemd/system/emulationstation.service`, **enabled**, `WantedBy=multi-user.target`, `ExecStart=/usr/bin/emulationstation/emulationstation.sh`, and already `Restart=on-failure`. **A Row Stack service is a 13-line copy of this file.** Standalone gap #6 is closed and gap #1 is nearly free | `systemctl cat emulationstation` |
| **The EmulationStation build** | `emulationstation-fcamod-351v`, binary dated 2025-05-09. Source path baked in: `/home/rk3326_core_builds/emulationstation-fcamod-351v/` | `strings` |

⚠ **This corrects `areas/gaming/vintage/r36h/memory/20260914-i-boot-critical-path-measured.md`**, which said EmulationStation
"has no system service unit". It does. That note was fixed in the same change as this page. Its
conclusion still stands for a different reason: the unit is wanted BY `multi-user.target`, so it
starts only after the measured 15.2 s chain finishes.

### Second probe round — taken while building

| Question | Answer |
|---|---|
| How many consoles would the Emulators card list? | 127 systems declared, **65** offer a real choice, but only **39** of those hold games. The other 26 are rows whose effect can never be seen |
| Does anything already auto-suspend on idle? | **No.** `/usr/local/bin/auto_suspend.py` exists on the card but is not a service and is not running — no conflict with Row Stack's idle dim/blank |
| Can the console suspend at all? | Yes — `/sys/power/state` reads `freeze mem disk` |
| ⚠ Does the power button already do this? | **YES, and it changes what is worth building.** `oga_events.py` (active service) watches the power key and runs `systemctl poweroff` / `systemctl suspend` itself; `logind.conf` sets `HandlePowerKey=ignore` so that daemon owns it. **Power off and Sleep rows would duplicate a physical button. Reboot is the only power action the button does not cover** |
| Is `es_systems.cfg` parseable? | **Not by a strict parser.** Line 2510 has a bare `&` inside `2>&1` in the Options entry. `library.py`'s `_BARE_AMP_RE` already escapes it, so Row Stack is fine — but do not "fix" the file, and any new reader must escape first |

### The correction that matters most

Three items were reported as "NO SUCH KEY on this device" from the config file alone. **That was
wrong, and the reason is worth remembering.** This EmulationStation writes a SPARSE settings file —
only values changed from default are written, so the live file is 34 lines, not the full set.

`strings` of the binary confirms **all eleven keys exist**: `OptimizeVRAM`, `OptimizeVideo`,
`ThreadedLoading`, `VideoAudio`, `ScreenSaverTime`, `ScreenSaverBehavior`, `MaxVRAM`, `DrawClock`,
`audio.bgmusic`, `VerbalBatteryWarning`, `PowerSaverMode`.

**The rule this establishes: absence from `es_settings.cfg` proves the setting is at its DEFAULT,
never that it does not exist.** Check the binary before concluding a setting is unavailable.

---

## What the evidence changed about the ask

| Owner's item | Verdict | Note |
|---|---|---|
| **Brightness** | **BUILD** — five-step `choice` (R8), plain file write, no `sudo` | Rungs against a 0-160 range; he runs it at 32 today |
| **Screensaver timer** | **BUILD** — cheapest item on the list. Row Stack already HAS the screensaver screen and wake-on-any-button; only the idle trigger is missing | `app.py:1029-1030` `draw_saver`, wake at `app.py:850-854`. No last-input timestamp exists (`handle()`, `app.py:835-840`) — one line |
| **EmulationStation's screensaver** | **BUILD** — `ScreenSaverTime` (the delay) plus `ScreenSaverBehavior` set to `black`. ⚠ Cannot dim, see R2 | |
| **Show clock** | **CUT by R1** | |
| **Game loading image mode** | **ALREADY BUILT — no action.** It is two flag files, not an EmulationStation setting, and Row Stack's Look card already exposes it as "Loading picture" and "Picture at power-on" | Flag files `/home/ark/.config/.GameLoadingIModeASCII` / `.PIC`, read by `usr/local/bin/perfmax.pic:22,28`. Rows at `settings.py:202-209` |
| **Emulator settings (own card)** | **BUILD**, per-console only (R3). The READ path already exists; only a write path is missing | Per-console default = first `<core>` in that system's `<emulators>` block of `es_systems.cfg`, parsed at `library.py:645`. Per-game override in each `/roms/<system>/gamelist.xml`, read at `library.py:229-230, 666-667`. No write call exists |
| **VRAM limit / optimize VRAM / threaded loading / log level** | **Tune once (R4), no rows.** All four keys exist in the binary | `MaxVRAM` is 150 today (`es_settings.cfg:8`); `LogLevel` is `disabled` (`:16`); the other two are unset, i.e. at the binary's default |
| **System volume** | **BUILD** — five-step `choice` via `amixer` | |
| **Audio device** | **BUILD** — four-value `choice`: Off / Speaker / Headphones / Both | |
| **Play theme musics** | **BLOCKED on R6** — the library is there, the music is not | |
| **Verbal battery warning → visual** | ⭐ **ALREADY BUILT — nothing to do.** `ui_theme.py:1154-1160` `draw_battery_mark` already turns the header battery figure the `drop` (danger) colour below **15%**, suppressed while charging, with no blink. Committed earlier on 2026-09-14 by another session; this page listed it as BUILD in error | `settings.py:565-579` `battery()` reads `/sys/class/power_supply/battery/capacity` and `/status`, world-readable, no root. Drawn at `app.py:1058-1061`, refreshed on a ~5s throttle. ES's own threshold is 15% (`es_settings.cfg:30-31`) |
| **Enable video audio** | The `VideoAudio` key exists, but Row Stack plays no video and makes no sound. **Nothing to import; it is an EmulationStation-only behaviour.** Set it once with the R4 batch if wanted | |

---

## What Row Stack's settings engine can and cannot do today

Rows are plain data in `settings.SECTIONS` (`settings.py:86-453`), dispatched in three places:
`read_state()` (`settings.py:834-857`), `apply()` (`settings.py:1129-1156`), and drawing/input in
`ui_rows.py:696-880`.

**Types that exist:** `switch` (on/off), `choice` (cycle a fixed list), `app` (launcher), `folder`
(nest), `theme` (skin swatch). A `choice` can be filled from disk at runtime —
`_sync_tools_items()` (`settings.py:647-660`) and `_sync_theme_items()` (`settings.py:716-725`)
already do it. **This is what makes the emulator card possible without a new type.**

**Types that do NOT exist, and what each costs:**

| Missing type | Cost |
|---|---|
| Numeric / slider | **Not needed** — R8 chose the `choice` pattern. ~60-120 lines across three files if ever wanted |
| Information row (text, no action) | ~10-20 lines in `ui_rows.py` only |
| Confirm step before a dangerous row | ~50-100 lines across `ui_rows.py` / `ui_popups.py`. **Required by the power off / reboot rows (R7).** Still missing though the sibling run's `plan.md:58,146,212` said it would be built — `danger: True` today only colours the row and adds a red chip (`ui_rows.py:834,917-918`); pressing A fires immediately |

**Cost of an ordinary new row:** one dict in `settings.py`, ~10-15 lines, no UI change.

---

## The main loop, and the one trap

`App.run()`, `app.py:1099-1156`. Continuous poll loop, but it **only paints when something changed**
— a `dirty` flag plus a 3-frame settle (`SETTLE_FRAMES`, `app.py:50`). Idle costs zero drawing.

⚠ **`SPEC.md:674` names the trap:** anything that moves ON ITS OWN — a timer, an animation, a
blinking mark — forces a repaint every frame and destroys the idle-at-zero-work property. Row
Stack's existing screensaver and its pulsing restart mark already do this deliberately
(`app.py:1141-1145`). **A blinking low-battery warning would join them; a non-blinking colour change
would not. Use the colour change.**

**Frame budget:** ~0.90-1.30 ms on PC against a 3 ms gate (`SPEC.md:351`). The handheld is roughly
10x slower (`bench.py:5`). A per-row drawing loop once cost 23.8 ms plain / 113 ms on the Neon skin
and the owner could not use the app (`bench.py:6-8`). **Run `bench.py` before accepting any new
per-frame work.**

---

## The standalone question — what is already done, and what is not

Row Stack is much closer to standalone than the ask assumed.

**Already owned by Row Stack:** it launches games itself. `app.py:730-750` parses `es_systems.cfg`,
builds the same command EmulationStation would (`library.py:620-679`), tears down its own window and
runs the emulator directly. `app.py:755`: *"EmulationStation is not the launcher here (SPEC.md
decision 6)."*

**The gap list as it now stands, after the probe:**

| # | Missing job | Size | Status |
|---|---|---|---|
| 1 | **Writing favourites / collections / play history** | Large | **TO-DO (R7)** — task written to `../../../r36h-tasks.md`. Row Stack STAGES these edits (`app.py:760`) and depends on a step that stops EmulationStation, applies them, restarts it (`RowStack.sh:26-29`) |
| 2 | **Being the restart target other tools rely on** | Large | Open. JSM and the delete-round flow both restart EmulationStation on exit to reload gamelists |
| 3 | **Scraping / metadata refresh** | Large | Open. ScreenScraper login lives in `es_settings.cfg` |
| 4 | **Power off / reboot / sleep** | Small | **IN THIS RUN (R7).** Needs the confirm step that does not exist yet |
| 5 | **Controller remapping UI** | Medium | Open |
| 6 | **Boot autostart** | — | ⭐ **CLOSED by the probe.** `/etc/systemd/system/emulationstation.service`, a 13-line unit |
| 7 | **Theme engine for the carousel** | Medium | Open. Row Stack's skins derive from ES themes (`SKINS.md`) |
| 8 | **Crash recovery** | Small | **DOCUMENTED, NOT BUILT (R11).** The whole recipe is in § Standalone: the restart loop, below — execute it on standalone day |

---

## What was BUILT — 2026-09-14

⚠ **Everything below is PC-verified, NOT device-proven.** Nothing has been deployed to the card and
the owner has not pressed a button on any of it. `SPEC.md`'s proven/unproven split governs.

⚠ **Nothing is committed.** At the time of writing the repo had **548 modified files** from other
sessions running in parallel, including roughly 1,600 uncommitted lines in `app.py` and
`settings.py` alone. Per the vault's commit-collision rule, scope any commit with
`git commit -- <path>` and diff each file against this run's delta first.

### 1. Idle: dim, then screen off (R2)

- `settings.py` — `IDLE_DIM_SECONDS` = 60, `IDLE_BLANK_SECONDS` = 180, `IDLE_DIM_BRIGHTNESS` = 8,
  plus `read_brightness()` / `write_brightness()` copying `battery()`'s safe-sysfs shape. **A future
  menu row binds to these three module attributes** — no row was added.
- `app.py` — `last_input_t` stamped in `handle()`; `_blanked` flag; `_apply_idle(now)` called from
  the main loop.
- Dim writes brightness 8. Blank writes **0** — the backlight genuinely goes off, verified on the
  device (32 → 0 → 32, clean). Any button restores the ORIGINAL value and **returns immediately**,
  before the normal dispatch, so the waking press cannot also launch a game.

⚠ **The first build of this used the existing animated saver screen for the blank step and was sent
back.** That screen draws a drifting wordmark and forces a repaint every frame — it is the artwork
screensaver the owner explicitly declined, on the battery grounds he stated himself. The seat
defended it by citing an earlier SPEC ruling; **a prior ruling does not outrank the owner's fresh
one.** If a future change is tempted to re-enter `enter_saver()` on idle, this is why it must not.

`enter_saver()` / `draw_saver()` and the manual menu row are untouched and still work.

### 2. The launcher now respects the per-console emulator choice

Fixed a defect that was already live. Full detail:
`areas/gaming/vintage/r36h/memory/20260914-i-row-stack-launcher-ignored-the-per-console-emulator-choice.md`.
Precedence is now per-game override → per-console `<system>.emulator` / `<system>.core` → first core
listed. `library.py --selftest` PASS **99/99** (was 89).

### 3. "Screen and sound" card (R8, R12)

Three `choice` rows in `settings.py`, all through the generic declarative engine — no bespoke apply
function:

| Row | Options | Values |
|---|---|---|
| Brightness | Dim / Low / Medium / High / Brightest | 8 / 32 / 64 / 112 / 160 (32 is the owner's live value, kept as an exact rung) |
| Volume | Silent / Quiet / Medium / Loud / Loudest | 0 / 25 / 50 / 75 / 100 percent |
| Sound output | Off / Speaker / Headphones / Speaker and headphones | `OFF` / `SPK` / `HP` / `SPK_HP` |

- A new helper `_nearest_read(value_cmd, candidates)` snaps a live reading to the closest rung, so a
  value between rungs (the console runs 59% volume) shows the right option instead of none. A failed
  or non-numeric read exits non-zero and degrades to "unknown" — **never a fabricated 0**.
- **The wording was rewritten after the build.** Two of the three descriptions explained how the row
  WORKS ("picks whichever step is closest to how the screen looks right now") and one stated a
  persistence mechanic — both are exactly what owner ruling 2 kills. Ruling 3 still requires every
  value to be enumerated, so each description names all of its options and nothing else. "Half" became
  "Medium", the only fraction among four quality words.

### 4. Visual low-battery warning — ALREADY EXISTED

No work needed. `ui_theme.py:1154-1160` already draws the header battery figure in the `drop`
(danger) role below 15%, suppressed while charging, with no blink. Built earlier the same day by
another session.

### 5. A confirm step before a row acts — and the `danger` / `confirm` split

Built in `ui_rows.py` only. **One gate at the single dispatch point** (`_activate_section_item`), so
every current and future flagged row is covered by construction. The old body became
`_perform_section_item` and is called either directly (ordinary row) or after the confirm clears.

- The cursor starts on **No**. B always cancels. Nothing runs unless Yes is chosen.
- The confirm's body text is **the row's own `desc`**, verbatim — one source of truth, so the panel
  and the confirm can never disagree about what a row does.
- All 16 `danger: True` rows are now gated, plus the three new power rows.

⚠ **Two flags, not one** (added for R13): `danger` means "this can hurt you" and paints the row in
the `drop` colour; `confirm` means "needs a deliberate press" and paints `accent`. The gate fires on
either. Sleep needs asking but is not dangerous — painting it red would be a false alarm, which is
ruling 7 applied to colour rather than to words.

### 6. "Emulators" card (R3, R12, R14)

One `choice` row per console, built at runtime from `library.emulator_options()` — no second parser.
**Two filters**, both necessary: the console must offer more than one emulator/core combination, AND
it must actually hold games. Measured on the device: **127 systems declared → 65 with a real choice
→ 39 with a choice AND games.** Without the second filter the card would carry 26 rows whose effect
can never be seen.

- Picking an option stages **two** settings (`<system>.emulator` and `<system>.core`), because an
  option is a PAIR. The existing `choice`+`setting` mechanism was extended to carry a tuple;
  `es_collections.py` needed no change, and that was verified against the actual staged JSON rather
  than assumed.
- ⚠ **A staged pick does not take effect until it is applied** (EmulationStation stopped), while
  `library.launch_command` reads the file directly. Until then the menu shows the new emulator and
  games still launch on the old one. **Each row's description says so plainly** — that was the
  deliberate choice over restarting EmulationStation on every pick.

### 7. Three power rows (R13)

At the end of the Device card, all `confirm: True`: **Turn off** (`systemctl poweroff`), **Restart**
(`systemctl reboot`), **Sleep** (`systemctl suspend` — supported, `/sys/power/state` reads
`freeze mem disk`). `open_command()` gained a `cmd` field for a plain command with no Tools-menu
script behind it; the older `path` shape is untouched.

The two descriptions that duplicate the power button say so, in his words — that is "when would I"
information, not provenance.

### 8. Two defects found and fixed while building

**(a) A one-second freeze, introduced during this run and caught before it shipped.** The Emulators
card's games filter called `json.load()` on the app's `index.json` on every System-row open. On the
device that file is **8.5 MB / 15,588 games and takes 0.878 s to parse** — measured, not estimated.
`app.py` already holds the parsed index in `self.index`, so it is now threaded through
`refresh_themes()` from `ui_rows.py`'s two call sites. PC benchmark of the eliminated path: **0.0236
s → 0.0005 s per open, ~48x.** The remaining disk load is a test-only helper.

⚠ **`bench.py` would never have caught this** — it measures per-frame drawing, and this was a
once-per-open cost. **A new cost that is not per-frame needs its own timing.**

**(b) A label that lied.** The red chip on every `danger` row read **"Deletes files"** — false on the
row that reboots, the row that wipes play history and the eight that reset an emulator (ruling 7).
It now reads **"Asks first"**, which is true of all of them by construction now that the gate exists,
and sits in the same register as the two chips beside it ("Opens its own screen", "Changes here").
`SPEC.md:1074` was updated to match.

### The eight cards, in order

`network` · `performance` · `themes` · `library` · `files` · `device` · **`screen_sound`** ·
**`emulators`**

### Verified by the manager, independently of the seats

`settings.py --selftest` OK · `app.py --selftest` OK · `library.py --selftest` **PASS 99/99** ·
`skins.py --check` **21 loaded, 0 refused** · `bench.py` 0.23-0.30 ms rows / 0.32-0.54 ms games /
0.52-0.81 ms menu, all far under the 3 ms gate.

---

## The one-time performance tune (R4) — values, reasons, and how to apply it

R4: these get set once and recorded, never given menu rows. **Not yet applied** — apply it with the
code deploy, because changing any of them means stopping EmulationStation (below).

### The device, measured 2026-09-14

`free -m`: **897 MB total, 297 used, 578 available. No swap and no ZRAM active** — `/proc/swaps` is
empty. That single fact decides the VRAM row below: there is nothing to fall back on when memory
runs out, so the OOM killer is the next stop.

All five settings were confirmed present in the binary; the three unset ones sit at the fork's own
defaults. Menu text, read off the binary: `VRAM LIMIT`, `OPTIMIZE IMAGES VRAM USE`, `THREADED
LOADING`.

| Setting | Now | Set to | Why |
|---|---|---|---|
| `MaxVRAM` | **150** | **leave at 150** | The binary's own help: *"Max VRAM to use in Mb before swapping. 0 for unlimited"*. 150 MB is already ~17% of this console's 897 MB and above the ArkOS default. **Raising it on a machine with no swap trades a smoother carousel for a risk of the console killing a game as it launches.** Do not raise it without measuring |
| `OptimizeVRAM` | unset (default) | **true** | Releases texture memory that is off screen (`TextureData::releaseVRAM` / `OPTIMIZEVRAM` in the binary). On a 897 MB machine with no swap this is the safe direction |
| `OptimizeVideo` | unset (default) | **true** | Same reasoning, for video previews |
| `ThreadedLoading` | unset (default) | **true** | Loads game lists off the main thread. `areas/gaming/vintage/r36h/memory/20260914-i-boot-critical-path-measured.md` records that gamelist loading is the slow part of reaching a playable carousel and is not even inside the measured 15.2 s boot — this is the one of the five with a real shot at being felt |
| `LogLevel` | **disabled** | **leave disabled** | Already the least-work setting. Raising it only helps while actively debugging EmulationStation, which is the program being replaced |

⚠ **None of this is measured.** These are reasoned from the device's memory figures and the
binary's own strings, not from a before/after timing. A real tune means repeated reboots of a
console the owner uses, and R4's whole point was that these are set-once values for a program he
plans to delete — so the reasoned setting is the proportionate answer. **If any of it is ever
measured, replace this table with the numbers.**

### How to apply it

⚠ **EmulationStation rewrites `es_settings.cfg` when it exits**, so a write while it is running is
lost. The house mechanism already handles this: stage the change and let it be applied with
EmulationStation stopped (`es_collections.py --apply`, the same path `settings.py` uses for every
`choice` row that carries a `setting` key; `SPEC.md:1057`). **Do not hand-edit the live file.**

### Two things found while measuring, not acted on

1. **ZRAM (compressed memory) is OFF.** Row Stack's Performance card already has a "Squeezed memory"
   switch for it, and with no swap at all on a 897 MB device this is the largest untouched memory
   lever on the machine. Not changed — it is an existing row and the owner's to flip.
2. **EmulationStation was not running during the probe** (`ps -C emulationstation` found nothing),
   so the 297 MB used figure is the console at rest WITHOUT the menu program loaded. Real headroom
   while browsing is lower than it looks.

---

## Standalone: the restart loop — the whole recipe (R11)

**Do not build this now.** This section IS the deliverable of R11. It exists so that on standalone
day nobody has to re-investigate. Everything here was verified on the device on 2026-09-14.

### Why it is not needed yet

Row Stack is opened from the tools menu and returns to EmulationStation when it ends. If `app.py`
crashes today, the owner lands back in the carousel. **The exposure appears only when Row Stack is
what starts the console** — then a crash before the first drawn frame leaves a black screen with no
menu and no way back in, and the card has to come out.

### What Row Stack has today

`RowStack.sh` runs `app.py` exactly **once**. No retry loop, no `while`, no service unit. Confirmed
by reading the script — there is nothing to change about that fact.

### The model to copy — EmulationStation's own unit, read off the device

`/etc/systemd/system/emulationstation.service`, enabled:

```
[Unit]
Description=ODROID-GO2 EmulationStation
After=firstboot.service play-video.service
Wants=play-video.service

[Service]
Type=simple
User=ark
WorkingDirectory=/home/ark
ExecStart=/usr/bin/emulationstation/emulationstation.sh
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

**It already restarts itself on failure.** The pattern Row Stack needs is not novel on this console
— it is what the program being replaced already does.

### The unit to write on standalone day

```
[Unit]
Description=Row Stack front-end
After=firstboot.service
Conflicts=emulationstation.service

[Service]
Type=simple
User=ark
WorkingDirectory=/home/ark
ExecStart=/roms/tools/RowStack.sh
Restart=always
RestartSec=2
StartLimitIntervalSec=0

[Install]
WantedBy=multi-user.target
```

**Five deliberate differences from EmulationStation's, each with its reason:**

| Line | Why it differs |
|---|---|
| `ExecStart=/roms/tools/RowStack.sh` | ⚠ **CORRECTED 2026-09-15 — this line read `/roms/tools/RowStack/RowStack.sh` until now, the DECOY path one level too deep.** That copy was deleted after it broke the console for hours (`../../../state.md`, top tripwire). Installed with the old path the unit would fail to start, and `StartLimitIntervalSec=0` below means it would retry forever — a dead console with no EmulationStation left to fall back to. Re-verify with `ls -la /roms/tools/RowStack.sh` on the device before installing |
| `Conflicts=emulationstation.service` | Both draw to the same screen. Without this, enabling one while the other is enabled gives two front-ends fighting over the framebuffer and the gamepad |
| `Restart=always`, not `on-failure` | A sole front-end that exits CLEANLY also leaves a dead console. `on-failure` would not catch that. ⚠ The cost: it makes quitting to a shell impossible without stopping the unit first — decide which you want before installing |
| `RestartSec=2` | Without a delay a crash-on-startup spins as fast as the CPU allows |
| `StartLimitIntervalSec=0` | ⚠ **The trap that makes the whole thing useless.** systemd's default gives up after 5 starts in 10 seconds and then stops trying — so a Row Stack that crashes instantly would be restarted five times and then leave exactly the dead console this unit exists to prevent. This line removes that limit |

### Install steps

1. Verify the install path first: `ls -la /roms/tools/RowStack.sh`. The card is mounted at
   `/mnt/sd1_internal` and exposed at `/roms`; `reference/row-stack.md:310` records deploys going to
   `/mnt/sd1_internal/tools/RowStack/`. **Use whichever path the console itself resolves** — check
   with `mount | grep roms` (`procedures/console-ssh.md` § 2 explains why the console's own view is
   the only one that counts).
2. Write the unit to `/etc/systemd/system/rowstack.service`.
3. `sudo systemctl daemon-reload`
4. **Test it BEFORE handing the console over, and before disabling EmulationStation:**
   `sudo systemctl start rowstack` — then kill `app.py` and confirm it comes back.
5. Only then: `sudo systemctl disable emulationstation && sudo systemctl enable rowstack`, reboot.

### Before disabling EmulationStation — what else breaks

⚠ **The restart loop is the easy half.** Three things still depend on EmulationStation being there,
and they break silently:

1. **Favourites, collections and play history are not written by Row Stack.** It stages them and
   relies on a step that stops EmulationStation, applies them, restarts it (`RowStack.sh:26-29`).
   This is gap #1 and has its own task in `../../../r36h-tasks.md`. **Do this first.**
2. **JSM and the delete-round flow both restart EmulationStation on exit** to reload gamelists.
   Every one of those call sites needs retargeting.
3. **Row Stack's skins derive from EmulationStation themes** (`SKINS.md`), and the active theme
   lives only on the console (`reference/device.md`).

### How to back out

`sudo systemctl disable rowstack && sudo systemctl enable emulationstation`, reboot. If the console
is already unbootable to a menu, the card comes out and the unit file is deleted from the ext4
partition on the PC. **Keep a way in:** Remote Services does not survive a reboot
(`procedures/console-ssh.md` § 1), so if Row Stack fails at boot there is no SSH either. Test with
the card readable on the PC before trusting it.

---

## Open questions

**None.** All three were put to the owner on 2026-09-14 and answered as R9, R10 and R11.

---

## Next step

**Built, deployed and device-verified. The only thing left is the owner's hands.**

### Done in this run

1. ✓ Four files deployed to card 1 per-file (`app.py`, `settings.py`, `ui_rows.py`, `library.py`),
   md5-equal to the vault. Card's previous copies backed up at
   `/mnt/sd1_internal/tools/RowStack/.bak-startmenu-20260914/`.
2. ✓ Every device selftest passes — `app.py` OK, `library.py` **99/99**, `settings.py`,
   `es_collections`, `prefs`, `labels`, `rows` all OK.
3. ✓ `menu/`, 21 skins and 156 tiles intact; carousel entry present; EmulationStation `NRestarts=0`.
4. ✓ The R4 performance tune applied with EmulationStation stopped, backup at
   `/home/ark/.emulationstation/es_settings.cfg.bak-perftune-20260914`.
5. ✓ Proven on the device, not just self-tested: the Emulators card builds **38 rows** ordered by the
   owner's favourites (psx, n64, snes, gba, psp, dreamcast…); Screen and sound reads live state; the
   brightness round trip 32 → 8 → 32 restores exactly.

### What the owner must judge — in this order

1. **The dim level.** Idle drops the backlight to **8 of 160**. That is a reasoned guess, not a
   measured one. If it reads as "already off", raise it.
2. **The idle timings** — dim at 60 s, screen off at 180 s, untried against how he actually uses it.
   ⚠ They are `IDLE_DIM_SECONDS` / `IDLE_BLANK_SECONDS` / `IDLE_DIM_BRIGHTNESS` in `settings.py`;
   **a menu row was deliberately NOT added.** Bind one there if he wants to tune it himself.
3. **The brightness rungs** (8 / 32 / 64 / 112 / 160). Only 32 is a value the console was actually
   using; the other four are spread, not tried.
4. **The Emulators card's 38 rows** — whether the favourites order really puts his consoles first.
5. **The confirm step.** It now stands in front of 16 dangerous rows plus the three power rows. Worth
   trying the destructive path first, as SPEC has always advised.
6. **Whether the performance tune is felt at all.** It was reasoned from the device's memory figures,
   never timed. If nothing changes, say so in SPEC rather than leaving the table looking measured.

### Left undone, by ruling — do not re-propose

Theme music (R10 — the sound library is on the card, the music is not), the Row Stack service file
(R11 — the recipe is § Standalone: the restart loop, execute it on standalone day), and the clock (R1).

### Open work

`../../../r36h-tasks.md` carries two: **write favourites/collections/play history without
EmulationStation** (the largest thing between Row Stack and standing alone), and the deploy task,
whose remaining criteria are the owner's own use.

⚠ **Committing.** Still nothing. At deploy time the repo had 548 files modified by other sessions,
including large uncommitted diffs in the very files this run touched. Scope any commit with
`git commit -- <path>` and diff each file against this run's delta first.

⚠ **The artwork was deliberately not deployed** and the vault/card tile counts diverge — card 156,
vault 112. Not this run's to reconcile, but a whole-folder deploy from the vault would not carry the
card's extra 44.
