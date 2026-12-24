> Source: `archives/gaming-records/rowstack-build/rowstack-standalone-20260915/read-first.md` (its archive place), at vault commit `f2a338a456`, blob `ce74e554e203`; moved here on 30 Nov 2026. In code spans, a path
> starting `areas/`, `archives/` or `.rbtv/` is in the vault, from the installation root; any other is from this repository's root.

# Row Stack standalone — what stays current (boot, BaRT, the console changes)

The console boots straight into Row Stack since 2026-09-15 (owner-proven). This page keeps the parts of the
standalone run's `read-first.md` that are still current: 10.3 (corrections to the original brief), 10.4 (hazards), and
11.1 to 11.7 (the device session: results, measurements, what was left changed on the console, what failed, the owner
rulings, what is open, the environment). Decided once, 30 Nov 2026. Left out, and archived with the run:
§§ 1-9 (the original brief, written before the work), 10.1, 10.2, 10.5 and 10.6 (the desk investigation and the
measurements it called for, done in § 11) and 11.8 (the build log: its device facts are in 11.3 to 11.6). The device
scripts that re-apply the changes after an ArkOS update are in `device-scripts/`.

### 10.3 CORRECTIONS to this brief's own claims

| § | The brief said | Established 2026-09-15 |
|---|---|---|
| 2 | `StartupSystem = rowstack` already | TRUE on the live device (capture 2026-09-15). ⚠ But the vault's config mirror `bulk/config/` reads `favorites` and is STALE — two further keys in it are also wrong. Do not trust that mirror until the next config pull |
| 2 | Boot already lands on Row Stack | **Only the SCREEN.** EmulationStation has no launch-on-select, so the owner still presses A once. Press count unverified |
| 2 | `es_systems.cfg` is a job EmulationStation provides | **PARTLY WRONG.** Row Stack already reads it independently; EmulationStation does not own it. The SD-card-script overwrite hazard survives EmulationStation's removal unchanged |
| 2 | Four jobs remain | **Ten more found** (see `a-boot-chain.md`). But only THREE are genuinely irreplaceable: start at boot, the crash net, and possibly BaRT |
| 6 | `perfmax`/`perfnorm` must be reimplemented | **NO.** They live in `/usr/local/bin/` — ArkOS, not EmulationStation — and survive its removal untouched. Row Stack strips them today only because `%GOVERNOR%` had no value to substitute |
| 6 | The BOOT partition / `.dtb` / `boot.ini` may need touching | **OUT OF SCOPE.** Booting into Row Stack is a systemd unit swap on the ext4 partition. `reference/boot-and-panel.md` contains no service or front-end reference at all. This retires the hazard |
| 7 | Skins may depend on EmulationStation themes | **NO.** 22 self-contained JSON skins; `ui_theme.py` has zero EmulationStation references. The claim was design lineage only |


### 10.4 ⚠⚠ NEW HAZARDS — fire before acting

- ⚠⚠ **DISABLE the EmulationStation service; NEVER delete `/usr/bin/emulationstation/`.** The boot
  recovery menu (BaRT) drives itself with `boot_controls`, a binary INSIDE that folder. Deleting the
  folder removes the owner's recovery menu along with it.
- ⚠ **Whether BaRT survives disabling the service is UNSETTLED.** The only invocation this vault can
  see lives inside the Quick Mode generated script, and Quick Mode is off. The brief's claimed second
  copy at `/usr/bin/emulationstation/emulationstation.sh` exists nowhere in the vault and cannot be
  checked from the PC. Settle with `cat /usr/bin/emulationstation/emulationstation.sh` and
  `grep -rn BaRT /usr/bin/emulationstation/ /usr/local/bin/ /etc/systemd/system/`.
- ✅ **FIXED 2026-09-15:** the drafted Row Stack service unit in
  `docs/live/start-menu-rulings.md` had `ExecStart=/roms/tools/RowStack/RowStack.sh` —
  the DECOY path that broke the console for hours on 2026-09-15 and was then deleted. Installed as
  written it would have failed to start and, because the unit correctly removes systemd's retry
  limit, retried forever: a dead console with no EmulationStation to fall back to. Corrected to
  `/roms/tools/RowStack.sh` and the trap documented in the unit's own table.


### 11.1 Status in one paragraph

Every question § 3 said to settle before building is now answered **on the console**, except whether
EmulationStation loads *all* game pictures. Answers: EmulationStation costs **0.00 % of the processor**
during a game and ~240 MB of memory, so standalone Row Stack **cannot make games faster** — its value is
memory headroom and deleting the staged-edit machinery. **Row Stack runs and draws as the only
front-end** (owner-seen). The line estimate is **near zero, keep Python** (`synthesis.md`). The owner has
ruled the order: **③ boot change → he power-cycles to verify → then the governor import.**
✅ **③ IS BUILT AND LIVE (2026-09-15 night): the console boots straight into Row Stack**, with no Exit, saves at
start and at Turn off / Restart, power rows in the Start menu, a repaired and reshaped BaRT (1-8), a merge wait so
Row Stack loads once, the unicorn splash through boot, and a 100 MB `/roms` reserve. Owner-proven over several
restarts. The build record is § 11.8 item 2 below; the durable digest is
`areas/gaming/vintage/r36h/memory/20260915-c-the-console-boots-straight-into-row-stack.md` and `../../../reference/device.md`.


### 11.2 Measured on the console (SSH, owner present) — facts, not estimates

| Question | Answer | Evidence |
|---|---|---|
| EmulationStation processor during a game | **0.00 % of one core**, 61 s, sleeping | `measure-es.py --mode ingame`, Mario Kart 64 |
| EmulationStation memory | 158 MB carousel → 241 MB in game → 263 MB later; stopping it freed ~87 MB "used" | same, plus `free -m` |
| Pre-declared verdict | SUPPORTS REMOVAL — **on memory only** | thresholds inside the script |
| Does Row Stack run without EmulationStation? | **Yes — 18 s, then 90 s used by the owner, drawn on screen** | `device-scripts/standalone_test3.py` + owner's eyes |
| Do the buttons/power button need EmulationStation? | **No.** `oga_events` is `After=` only; `Requires`/`BindsTo`/`PartOf` empty | `systemctl show oga_events` |
| Where is the rescue menu? | `/usr/bin/emulationstation/emulationstation.sh`, BaRT branch; `boot_controls` in the same folder | read on device |
| What does the console boot? | `emulationstation.service` → that 128-line script → the 3.7 MB binary at ~line 112. `Wants=play-video.service`, `Restart=on-failure`, `StandardInput=null` | `systemctl cat` |
| Rescue button and timing | **B**, held ~20-30 s — the check runs 20.5 s after the kernel (boot ends 15.4 s) | `evtest --query` while held, `systemctl show …Monotonic` |
| Governor values | `GlobalPerformanceGovernor=powersave`, `n64.governor=performance`; games go through `sudo perfmax <value>` from EmulationStation; Row Stack strips it | live `es_settings.cfg`, process tree |
| A hidden in-game cost | `batt_life_verbal_warning.py` spun a full core — **fixed**, load while gaming 42.7 % → 14.6 % | `device-scripts/cpu_hogs.py` |
| Journal | **No persistent journal** — previous boots' logs are gone | `/var/log/journal` absent |


### 11.3 Left changed on the console — an ArkOS update may restore any (current at write-up, 2026-09-15 night)

| File / unit | Change | Backups (beside the file) | Re-apply with (in this order) |
|---|---|---|---|
| `/usr/local/bin/batt_life_verbal_warning.py` | missing `else: time.sleep(30)` added | `.bak-spinfix-20260915` | `device-scripts/fix_batt.py` |
| `/usr/bin/emulationstation/emulationstation.sh` | BaRT reads `< /dev/tty1`, closes the splash + forces text mode, keeps `/run/bart-menu`, menu 1-8; normal branch waits for card 2's merge, loops Row Stack, 3 fast crashes → BaRT; option 1 → rescue EmulationStation. Live md5 `8df1dac5…` | stock `.es` (md5 `43550224…`), `.bak-bootchange-20260915` (pre-boot-change), then `.bak-bartoptions-`, `.bak-bartmenu-`, `.bak-noretroarch-`, `.bak-renumber-`, `.bak-splash-20260915` | `fix_bart.py` → `boot_change.py` → `fix_bart_paths.py` |
| `/usr/local/bin/arkos_sd_daemon.sh` | boot restart skipped while `/run/bart-menu` or `/run/frontend-after-merge` exists; the latter deleted on card-2 removal; `minfreespace=100M`. Live md5 changed again by the reserve patch | `.bak-bartfix-`, `.bak-bartmenu-`, `.bak-splash-`, `.bak-reserve-20260915` | `fix_bart.py`, `mergerfs_reserve.py --apply` |
| `plymouth-quit.service`, `plymouth.service` (its alias), `plymouth-quit-wait.service` | MASKED | `boot_splash.py --undo` | `boot_splash.py --apply` |
| running mount `/roms` | `user.mergerfs.minfreespace` = 100M (set at boot by the patched daemon) | — | `mergerfs_reserve.py --apply` |
| `/mnt/sd1_internal/tools/RowStack*` | the deployed Row Stack (no Exit, saves, power rows, splash close: since 2026-12-24 the launcher `RowStack.sh` runs `plymouth quit` before every start, then paints the early picture `data/boot-frame.raw` (only with its record `boot-frame.json` beside it and at the buffer's size); `app.py` closed it until then) | on the PC: `out/card1-rowstack-backups-20260915/` | per-file deploy, `../../SPEC.md` |

Also on the device: the owner's `WiFi_HI` profile re-created at 16:28 (from BaRT's Wifi, owner-typed);
`/home/ark/boot_trace.py` (inert); two owner collections "Aa" and "Ll".


### 11.4 Tried, and what went wrong — do not repeat

- **Standalone test 1** — contaminated: Row Stack was already open, so "is it running" matched the owner's
  instance. **Test 2** — detached (`setsid nohup </dev/null`) and exited 0 silently. **Test 3** — foreground,
  bounded by `timeout`, then 90 s via `systemd-run`: worked. The memory figure in test 3 matched the `sudo`
  wrapper (3.8 MB) — **Row Stack's standalone memory is still unmeasured.**
- **The rescue menu, attempt 1:** B held only at power-on → no menu (released ~10 s before the check).
- **A gamepad event listener saw nothing** — EmulationStation holds the device. `evtest --query` (state, not
  events) works.
- ⚠⚠ **Repointing BaRT options 3/4/5 broke the owner's Wi-Fi.** The agent made them reachable before reading
  the scripts they launch. They never stop `boot_controls`, so the Wi-Fi tool (which `gptokeyb`s itself
  and runs `nmcli con delete` while connecting) got a doubled keyboard; after the next normal boot the
  console had no network until the owner re-joined by hand. Reverted. ⚠ Option 4's own script cannot touch
  Wi-Fi (read in full) — it refuses without a default route, and BaRT runs before Wi-Fi rejoins.
- **Agent errors corrected in-session:** called the wrapper "already a restart loop" (it only re-launches on
  `/tmp/es-restart`; crash recovery is systemd's `Restart=on-failure`, and a clean exit restarts nothing);
  filed an option-4 Wi-Fi mechanism and a timestamp "proof" before reading the script; a first
  "already fixed" guard that matched stock text.
- **Quoting:** PowerShell and Git Bash both mangle `$` and nested quotes sent through `console.py run`. Put
  anything non-trivial in a `.py` file and send it with `console.py py`.


### 11.5 Owner rulings this session

1. **Order:** boot change → owner power-cycles several times → then the speed feature.
2. **Speed feature:** "very important" — import EmulationStation's governor behaviour into Row Stack's
   Performance card **faithfully first, then set the right values**. A faithful import makes most games
   slower (powersave = fixed 1.008 GHz vs today's accidental 1.2 GHz); do not change the owner's
   `powersave` ruling on your own.
3. **The spoken battery warning stays OUT of Row Stack.**
4. **Safety net: repair the stock BaRT menu (option B)** — chosen over an automatic fall-back to
   EmulationStation (A), always-on remote access (C) and deferring (D), knowing an update can undo it.
5. **Deferred, captured:** a proper graceful restart, and making the physical panic-reset button need a
   combination (he presses it by accident).
6. **(2026-09-15 night) No Exit in Row Stack** — "the console boots on Row Stack and stops on Row Stack"; leaving
   is only Turn off or Restart. The Start menu's Exit row goes.
7. **(2026-09-15 night) After 3 crashes in a row: the blue BaRT menu, NOT EmulationStation.** Supersedes the
   a/b/c variants offered that night. Design: `d-boot-change-design.md` § 3.


### 11.6 Open, declared — not closed

1. ⚠⚠ **THE BLOCKER for ③: BaRT option 1 calls `emulationstation.sh`.** Change that script's launch line to
   Row Stack and option 1 relaunches Row Stack — the rescue menu can no longer rescue a failing Row Stack.
   The design must keep option 1 launching the real EmulationStation binary. **Designed:**
   `d-boot-change-design.md` § 4 (option 1 sets a `/run` marker the loop obeys).
2. **A clean Row Stack exit restarts nothing** under `Restart=on-failure` → black screen. **Designed:**
   `d-boot-change-design.md` § 3 — RULED: there is no Exit; 3 crashes in a row open BaRT.
3. **Wi-Fi loss cause stays open: the owner does not remember whether he pressed BaRT option 3 after
   option 4** (answered 2026-09-15 night). Owner ruling: this blocks nothing — he re-joins Wi-Fi by hand if
   it recurs, and the cause is investigated then.
4. **BaRT defect 4 unfixed** — options 3/4/5 must `kill -9 $(pidof boot_controls)` before, and restart it
   after, like 6/7. Until then they stay dead. Option 4 would still fail at boot for lack of network.
5. **Unmeasured:** whether EmulationStation loads ALL pictures; Row Stack's standalone memory; one game-list
   save time (±200 lines); every remaining caller of EmulationStation incl. PortMaster; how stale
   `/home/ark/es_settings_factory.cfg` is.
6. **Unknown: what starts `batt_life_verbal_warning.py`** — not running after a clean boot; no launcher found.
7. **Live, recorded, not fixed:** pressing `RowStack.sh` inside "Every tool on the card" runs Row Stack
   inside Row Stack; removing card 2 makes `arkos_sd_daemon.sh` copy a factory settings file over
   `es_settings.cfg` wholesale (its comment says "theme settings").
8. `bulk/config/` is stale (pulled 2026-09-12) — run `game-library config-pull --apply`.


### 11.7 Environment

Console `10.0.50.34`, user `ark` (credentials: `procedures/console-ssh.md` / `scripts/console.py`, never
copied elsewhere). PC must be on `WiFi_HI` (was `10.0.50.24`). **Remote access dies on every reboot** —
owner runs Tools › Network › Enable Remote Services. Transport: `python -X utf8 scripts\console.py
run|put|get|py` from `areas/gaming/vintage/r36h`, PowerShell. SFTP is broken on the device (transfers ride
the command channel, sha256-checked). For swarms: `cast` routing — **xAI (grok-4.6) and DeepSeek were out
of credits on 2026-09-15**; the panel ran on Anthropic, OpenAI, Zhipu and Google.

