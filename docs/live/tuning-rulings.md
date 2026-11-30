> Source: `archives/gaming-records/rowstack-build/rowstack-tune-20260914/read-first.md` (its archive place), at vault commit `f2a338a456`, blob `acbef35ff900`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# rowstack-tune-20260914 — investigation run

Owner ask (2026-09-14): make Row Stack faster to load and run, fix known bugs, fix the
Remote-Services/Wi-Fi behaviour, always show the unicorn while loading, make Start+Select
stop being an exit path, add a Screen saver item to the Start menu, and give the Genres /
Collections / System rows the same top "buttons" strip the Consoles row has.

This folder is INVESTIGATION ONLY — six read-only seats, one question each. No seat edits
code, and no seat touches the device (no SSH, no `console.py`).

| | |
|---|---|
| Seat briefs | `seats/<name>.md` |
| Reports | `out/<name>.md` |
| Code under investigation | `../../../rowstack/` |
| Contract + live status | `../../../rowstack/SPEC.md` § Status |

---

## Owner rulings (2026-09-14, this run)

| # | Question | Ruling | What it means for the build |
|---|---|---|---|
| 1 | The top "buttons" strip on Genres / Collections / System: what happens when a row holds more entries than fit across 640 px? | **Scroll the strip.** A window of roughly 8 readable buttons that slides with the cursor; the current entry is always visible. | Labels are never shrunk below readable; the strip is a sliding window, not a fit-everything compression. Owner also CONFIRMED the whole ask: the buttons carry that row's OWN entry labels, the one under the cursor lights up, and the purpose is seeing more of the row than the big cards allow. |
| 2 | What should the new **Screen saver** Start-menu item do? | **The same thing the system's own screensaver does** — hand off to EmulationStation's screensaver exactly as its Select button would. | If a separate program cannot trigger it on this device, come BACK to the owner with evidence rather than substituting a Row Stack-drawn one. |
| 3 | Start+Select is today both an exit and the only way to stop a running health scan. What replaces the escape hatch? | **Kill it everywhere.** Start+Select does nothing, anywhere. Anything long-running (health scan, delete round) gains a **B-button cancel** instead. | The Start menu becomes the only exit. No screen may be left with no way out — every modal/long-running screen needs its own cancel before Start+Select is removed. |

## Manager's standing constraint for this run

Three of the owner's asks ADD drawing work (the strip on three rows, the screensaver item,
the always-on unicorn) to a program whose headline complaint is speed. `DESIGN.md` § 5
records the precedent: a per-row drawing loop took the Consoles row from ~1 ms/frame to
23.8 ms (113 ms on one skin) and the app became unusable.

**Therefore:** every strip is BUILT ONCE when the row changes, never per frame, and
`bench.py` must still pass before anything ships.

---

## Owner rulings, round 2 (2026-09-14, after the investigation landed)

| # | Question | Ruling |
|---|---|---|
| 4 | The system screensaver cannot be triggered from Row Stack (evidence: `out/rows-chrome.md` § b). What instead? | **Row Stack draws its own** — a dark screen with the unicorn drifting on it, any button wakes it. Reached from the Start menu. |
| 5 | How far to go on the 18 MB index? | **Descriptions out to a side file only.** 52.7 % of the file, never touched by the home screen: 17.9 → 8.4 MB, about half the after-playing rewrite gone. A game's description is read on demand when its detail panel opens. The full head/body split and per-system writes are NOT done — revisit after measuring on the device. |
| 6 | Bypass the stock ArkOS scripts for the Wi-Fi and Remote Services switches? | **Bypass BOTH** (owner overrode the recommended split). Row Stack performs the work directly, skipping the blocking `NetworkManager-wait-online` wait and both scripts' dead `sleep`s. ⚠ Owner accepted the stated cost: Row Stack now OWNS behaviour ArkOS owns (ssh · smbd · nmbd · filebrowser · ntp) and will silently diverge if a system update changes those scripts. Record that in `SPEC.md` § Decisions. |

## Build order

| Wave | Contents | Why this order |
|---|---|---|
| 1 | Five file-disjoint seats: `app.py` · `settings.py` · `ui_rows.py`+`rows.py` · `ui_theme.py`+`ui_gpage.py`+`ui_popups.py` · `library.py`+`es_collections.py`+`RowStack.sh` | No two seats touch the same file, so they cannot collide |
| 2 | Sequential, all `app.py`-centric and cross-cutting: the redraw-only-when-changed flag, the screensaver screen, the keyboard's quick cancel, the B-cancel for a running health scan or delete round | Each of these reaches into every screen; running them in parallel would collide |
| 3 | Docs (`SPEC.md`, `DESIGN.md`), the two skin files, the stale task, then verification: `app.py --selftest` and `bench.py` | Verification last, over the whole result |

---

## Cross-seat handoffs (wave 1 → wave 2/3) — MUST be applied

| From | To | What |
|---|---|---|
| `settings.py` seat | `ui_rows.py` | `settings.apply()` now returns a `Result` (a `str` subclass carrying the state it already read), so an UNCHANGED `ui_rows.py` still works. To collect the win, replace two lines — `ui_rows.py:659` and `:669` — with `settings.state_after(result, item, self.app_dir)`. Defined at `settings.py:554,567`. |
| `app.py` seat | `ui_gpage.py` | The franchise map is now built on FIRST USE instead of at boot. The first open of the franchise filter therefore pays ~0.5 s. It needs a `draw_busy` splash, which must fire from the games-page code — not from `app.py`. |
| `library.py` seat | `ui_gpage.py` | Descriptions moved out of the index; the games page must call the new `library` accessor for a game's description. Exact call named in `out/impl-library.md`. |
| `library.py` seat | wave 2 (`app.py`) | **E2 saved nothing yet.** Deferring the health-engine import inside `es_collections.py` does not help while a launch still pulls it through `app.py:35` -> `ui_health.py:11` -> `health.py:14`. To collect the ~340 ms, the `ui_health` import in `app.py` must be deferred too. |
| `library.py` seat | wave 3 (docs) | `SPEC.md:419` still says `INDEX_VERSION` 6; it is 7 now, and the bump forces ONE full rescan (~26-47 s on the device, once, behind the loading screen). |

---

## Closing obligations (hub conventions — `../../../CLAUDE.md` § Keep it current, § Handoff)

- [ ] `archives/gaming-records/rowstack-build/_index.md` gains a row for this run folder, same change as the run existing
- [ ] Every subfolder of this run carries an `_index.md` (`seats/`, `out/`) — whatever
      `hub.py check` demands; the sibling `rowstack-move-20260914/` is the shape precedent
- [ ] `reference/row-stack.md` gains the durable facts and traps found here (propagation)
- [ ] `memory/` entries for what was LEARNED, each propagated, then `hub.py memory-index`
- [ ] `rowstack/SPEC.md` § Status rewritten: `INDEX_VERSION` is 7 now, Start+Select is gone,
      the switches no longer call the stock scripts, and the false "Start+Select aborts a
      health scan" line is corrected
- [ ] `state.md` rewritten + one `## Recent` block, window pruned into `history.md`
- [ ] `r36h-tasks.md:516` — the stale task claiming Row Stack never ran on the device
- [ ] `python -X utf8 areas/gaming/vintage/hub.py check areas/gaming/vintage/r36h` → 0 findings
- [ ] Nothing here is deployed: the card is BEHIND the vault until a device session runs

---

## Device window OPEN (owner, 2026-09-14) — deploy evidence

Owner turned Remote Services on. Verified read-only before touching anything:

| Check | Result |
|---|---|
| Reachable | yes — `rg351mp`, Linux 4.4.189 aarch64 |
| Python on device | **3.7.5** (the syntax floor every seat was held to) |
| Card 1 free | **1.1 G of 229 G, 100 % used** — ⚠ write to `/mnt/sd1_internal/...`, NEVER through the `/roms` union (mergerfs `minfreespace=1G` would land new files on card 2 silently) |
| `menu/` | intact — `Row Stack.rowstack` (41 B) + `gamelist.xml` (610 B) + `.old` |
| `skins/*.json` | 21 |
| `*.py` at app root | 22 |
| `core/` | all six engine files |
| `tools/JSM/index.json` | **18,039,114 B** — confirms the investigation's 17.9 MB figure ON THE DEVICE |
| `tools/JSM/descs.json` | absent (created by the one-off rescan after this deploy) |

**Deploy recipe chosen: per-file `console.py put` of ONLY the changed modules — NOT the tarball.**
The tarball's extraction step is what destroyed `menu/` on 2026-09-14 and made the carousel entry
launch nothing while writing no log line. Per-file skips that step entirely.
⚠ NEVER `rm -rf` the app folder. ⚠ Never flip Wi-Fi or Remote Services over SSH — it kills the
session; those two switches are tested from the handheld's own screen, by the owner.

### PRE-DEPLOY BASELINE, measured ON THE DEVICE against the owner's real card (2026-09-14)

Read-only probe, nothing written, no service touched. `tools/JSM/index.json`, three consecutive runs:

| Measure | Value |
|---|---|
| `index.json` size | **18,039,114 bytes** |
| Read + parse | **1.272 s / 1.333 s / 1.317 s** |
| Games | 15,588 across 47 systems |
| `desc` payload | **9,299,684 chars = 51.6 % of the file** |
| `INDEX_VERSION` | 6 (pre-run) |

This is the honest before-number for the payload change. The investigation estimated the
description share at 52.7 % from captured gamelists and a wave-1 fixture put it at 48.2 %;
**the real card says 51.6 %** — use this figure, not either estimate.

Expected after: roughly 8.7 MB and roughly 0.6 s. ⚠ The FIRST launch after the deploy does not
show it — `INDEX_VERSION` 6 -> 7 forces one full rescan. The SECOND launch is the measurement.

---

## Round 2 — the owner's three device reports, and what each turned out to be (2026-09-14)

All three came from the FIRST real launch of this run's build. All fixed and redeployed;
`app.py --selftest` passes on the device after each push.

| Report | What it actually was | Fix |
|---|---|---|
| "after loading, the screen goes totally black until I press any button" | **The redraw flag, exactly as warned.** The flag logic was correct — `dirty` starts `True`, so a frame IS painted. But this panel cycles between several buffers, so ONE paint fills only one of them and the display can show a buffer that was never painted. A keypress forced a second paint onto the visible one. | `SETTLE_FRAMES = 3` (`app.py`): every arming paints three consecutive frames, not one. Idle still costs nothing. |
| "I turned Remote Services off, then could not turn it back on from Row Stack — I had to leave Row Stack" | **A real defect of this run's own making, though UNPROVEN as the cause.** The stock script runs `systemctl start NetworkManager-wait-online` — a unit whose whole job is to BLOCK until the network is up — and only THEN looks for a default route. This run dropped that start as "dead time" and kept the route check it existed to make answerable, so a check a moment too early refuses and starts nothing. ⚠ All four enable commands were then run on the device by hand and every one returned rc 0, so the defect is real but was NOT confirmed to be this failure. | `settings.py`: ask first (free when already connected — that IS the win), and only wait when the answer is no. Selftest rewritten to the corrected contract, plus two new cases: the wait succeeding, and an already-present route costing no wait. |
| — (found while diagnosing) | **`RowStack.sh` destroyed its own evidence**: `> "$APP/app.log"` truncated the log on every launch, so the owner's next launch erased the failed run. `app.log` held only `exit=0`. | The previous run is kept as `app.log.1`. **This is what makes the next reproduction diagnosable at all.** |
| "the first cold scan took a long time, including time in folders that have no game" | **NOT INVESTIGATED — still open.** Matches the known open finding (cold scan 25.8–47.3 s, three unreconciled measurements, never controlled-tested: `out/perf-prior.md` #3). The "folders with no game" detail is a NEW, specific lead nobody has chased. | Owner offered a seat; not yet run. |

### Owner rulings, round 3

| # | Question | Ruling |
|---|---|---|
| 7 | Revert Remote Services to the stock script after the first flip failed? | **No — keep the bypass and test it again.** The defect above is fixed and `app.log` now survives, so a second failure produces evidence instead of a theory. ⚠ The manager's recommendation was and remains the SPLIT (direct Wi-Fi, stock script for Remote Services); the owner has now overridden it twice, with the cost stated both times. |
| 8 | The screensaver's unicorn rides a colour-changing brick (the sprite sheet's progress bar; the unicorn's arms wrap around it, so no crop separates them, and the source GIF is gone) | **Drop the unicorn there — drift the ROW STACK wordmark instead.** It is already drawn letter by letter in the live skin's typeface and band colours, so it follows every skin, needs no asset, no colour-keying and no new drawing code. Rendered and checked: `out/shot-saver-wordmark.png`. The unicorn still appears everywhere something is LOADING. |

⚠ Dead code removed with that ruling, in the same change (no leftovers): `saver_sheet()`,
`SAVER_SPRITE`, `_saver_keyed`, `_selftest_saver_key()`, and the `ctypes` / `sdl2.sdlimage` /
`LOADING_*` / `loading_frame` imports that existed only for it. ⚠ `SIZE_TITLE` was used by the new
saver but NOT imported — a runtime crash the compile check cannot catch; caught by grepping every
name the new code uses against the import list, and fixed before deploy.

### AFTER, measured on the same card, same probe (2026-09-14, post-deploy, post-rescan)

| Measure | Before | After | Change |
|---|---|---|---|
| `index.json` | 18,039,114 B | **8,522,365 B** | **−52.8 %** |
| Read + parse (3 runs) | 1.272 / 1.333 / 1.317 s | **0.930 / 0.874 / 0.870 s** | **−33.6 %** on the median, ≈ **0.44 s off every launch** |
| `descs.json` (new, read on demand) | — | 10,007,272 B | written only when a description actually changes |
| `INDEX_VERSION` | 6 | 7 | the one-off rescan is done |
| Games / systems | 15,588 / 47 | 15,588 / 47 | unchanged — no data lost |
| `desc` left in the index | 9,299,684 chars | **0** | fully moved out |

**Honest reading of this.** The file halved but the time did not: parsing the remaining structure
is what is left, and description text was cheap per byte. The prediction was "~8.7 MB and ~0.6 s" —
the size beat it, the time did not. ⚠ Total bytes on the card went UP slightly (18.04 MB → 18.53 MB
across the two files) because the side file repeats each game's id as a key. That is the trade that
was bought: +0.5 MB of card space for 0.44 s off every launch and a rewrite that an after-playing
launch no longer touches at all.

---

## The cold scan, measured ON THE DEVICE at last (2026-09-14) — the owner's report answered

Read-only probe: one full scan per system, timed, nothing written. ⚠ TOTAL was **62.99 s across 52
systems**, but that is an UPPER BOUND — the probe re-scans every system with no cache and pays
Python call overhead per system. The recorded range for a real cold scan is 25.8–47.3 s
(`out/perf-prior.md` #3, three unreconciled measurements). **The RELATIVE costs are the finding.**

| System | Scan time | Games | Cost per game |
|---|---|---|---|
| **`ports`** | **12.45 s** | **14** | **0.89 s** — 200x every other system |
| `mame2003` | 7.24 s | 1,843 | 0.004 s |
| `famicom` | 6.63 s | 1,339 | 0.005 s |
| `gb` | 6.34 s | 1,234 | 0.005 s |
| `gbc` | 5.89 s | 1,178 | 0.005 s |
| `megadrive` | 5.13 s | 1,631 | 0.003 s |
| `snes` / `gba` | 3.43 s each | 1,224 / 1,136 | 0.003 s |

**`ports` is ~20 % of the cold scan for 14 games.** On card 1 it holds **16,194 files in 1,491
directories, 2.9 GB** — 16,167 of those files sit two or more levels deep. ⚠ **No system yielded
zero games**, so the owner's "folders that have no game" is `ports`: 14 playable entries buried in
16 thousand data files.

### ⚠ An attempted fix was REVERTED — record it so nobody retries it blind

The obvious move is to stop recursively sizing each port's top-level folder. **It is wrong**, and
`library.py`'s own selftest caught it: `ports` is in `FOLDER_GAME_SYSTEMS`, so it is scanned by
`_scan_folder_system`, and the contract asserted there is **"ports is indexed, one record per
FOLDER"** — those folders ARE the entries Row Stack shows, and their measured sizes are what the
"Biggest" sort reads. Skipping the sizing removes real data; it is NOT lossless. Reverted in full;
vault and card verified md5-identical afterwards. The manager's premise ("every port is a top-level
`.sh`") was true of the GAMELIST and false of the INDEX.

**Options left, all needing an owner ruling (none is free):**

| | What | Saves | Costs |
|---|---|---|---|
| a | Accept it | — | 12.45 s once per cold scan |
| b | Keep the port folders as entries but stop measuring their SIZE | ~12 s of every cold scan | port sizes are gone from the "Biggest" sort and the disk views |
| c | Cache folder sizes across scans, keyed on folder mtime | nothing on a COLD scan (no cache by definition) | complexity for a case that is already fast |

### Owner ruling 9 (2026-09-14): the cold scan — option (a), ACCEPT IT

`ports` keeps costing ~12.45 s of a cold scan. Its folder entries and their measured sizes stay,
because they are what the "Biggest" sort reads. **Nothing is owed here — this is settled, not
deferred.** A future agent must not "fix" it: the attempt and why it is wrong are recorded above.
