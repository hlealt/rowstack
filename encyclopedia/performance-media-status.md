---
tags: [r36h, gaming, status]
---
# Encyclopedia responsiveness and media investigation

## Handoff — 2026-09-16; both responsiveness fixes and bookmark removal owner-verified

This is the single cold-start handoff for the Encyclopedia performance/media work. Read this section and the final deployment evidence immediately below first. Older investigation sections retain the sequence of evidence and decisions; their statements about pending authorization, pending verification, old process IDs or no fixes are historical, not current instructions. The owner requested a total handoff after confirming **“Responsive; bookmarks gone”** in response to the request to reopen Encyclopedia and test the first article RIGHT press and bookmark removal. No further implementation is in flight.

### Objective, completed scope and remaining work

Original request: investigate severe R36H Encyclopedia navigation and launch delays, and apparently missing images/videos, using subagents over the existing SSH console connection. Owner clarified that both machine lists lagged, and the roughly ten-second load meant opening Encyclopedia from Row Stack. Later observation reduced launch time to about five seconds without an intervening production change; the reason for that improvement is unknown.

Completed and physically owner-verified:

- By machine and each machine's attached-page list are responsive after caching unchanged relationships. Owner: “machine and inside machine is now very responsive”.
- First article RIGHT/link selection is responsive after moving the game-catalogue scan out of drawing into one lazy background worker. Subsequent selections were already fast. Latest owner confirmation above closes this verification.
- Bookmarks were removed on explicit owner demand, not merely hidden. Reading positions and recent history remain. Select is safely ignored. Old bookmark fields are ignored on load and omitted on the next ordinary save; we did not manually overwrite live preferences or claim every old saved field has already been erased.

Unfinished: approximately five-second launch, not diagnosed end to end; actual gallery display/video playback not tested on the physical device. All referenced media files exist. No startup fix is authorized by this handoff; the current request is to transfer state and stop. Original investigation authority supports read-only diagnosis when work is resumed, but agree a startup implementation before changing it.

### Decisions and behavioral contracts

Owner twice chose option a to implement/deploy the measured fixes, then explicitly requested “delete [bookmarks] completely”. That removal supersedes historical app/navigation specifications. Do not reintroduce bookmarks to satisfy old documents. Preserve Row Stack entirely: **do not edit anything under `r36h/rowstack/`, including its historical build documents**. Content, launcher, console settings/governors and live preference files were not changed by deployment. Do not add speculative features.

Machine relationships are computed lazily once per `Library.load`, invalidated on every load, held as tuples and exposed through fresh outer/attachment lists with unchanged page objects and ordering. Initial construction still costs time once; this is not a launch optimization.

`Library.installed_status(game_title, on_ready=None)` returns `("loading"|"ready"|"failed", path-or-None)`. One daemon thread builds the complete game map; a lock protects publication and deduplicated callbacks. Callbacks run outside the lock; callback errors are logged. Scan and thread-start failures publish failed state rather than retrying forever. The obsolete synchronous `installed()` interface was removed. No scan occurs at startup. `App.request_redraw()` only signals a threading event; drawing stays on the main thread. Pending A explains that the lookup is running and asks for A again; completion must never auto-open or auto-launch. B remains usable. Ready installed games retain read/play choice with captured path, including title/display-text fallback. Failed lookup warns explicitly, then a second A can read the article. Do not move the roughly 2.6-second scan into startup.

### Workspace, transport and console safety

Workspace: `C:/Users/henri/Documents/second-brain`, Windows PowerShell. All local paths below are relative to that root unless absolute. Program: `workbench/rowstack/encyclopedia/`. Console helper: `areas/gaming/vintage/r36h/scripts/console.py`. Console address at last contact: `10.0.50.34`; existing helper owns connection/credential setup, do not copy secrets into documents. Console Linux 4.4, Python 3.7. Root agent was the sole console operator to avoid concurrent load.

Use the established transport:

```powershell
uv run --with paramiko python -X utf8 areas/gaming/vintage/r36h/scripts/console.py run '<bounded remote command>'
uv run --with paramiko python -X utf8 areas/gaming/vintage/r36h/scripts/console.py put LOCAL REMOTE
uv run --with paramiko python -X utf8 areas/gaming/vintage/r36h/scripts/console.py put-many @MANIFEST
uv run --with paramiko python -X utf8 areas/gaming/vintage/r36h/scripts/console.py get REMOTE LOCAL
```

SFTP is broken; do not use direct SFTP/SCP. The helper transfers base64 through the command channel and verifies SHA256. Multiple uploads use one `put-many` connection, not repeated `put` calls. `run` buffers output until the command finishes; bound remote probes with `timeout`. On this desktop standalone `python` and `rg` were unavailable: use `uv run python`, PowerShell `Get-Content`/`Select-String`. Use apply_patch for local edits. Do not pass a sandbox override: approvals are disabled.

Actual program is `/mnt/sd1_internal/tools/Encyclopedia`; live union path `/roms/tools/Encyclopedia`. SD1 is exFAT `/dev/mmcblk0p3`, last measured free space 5.9 GB. `/roms` is a mergerfs union: **write to the explicit SD1 mount, never the union**. Launcher is `/roms/tools/Encyclopedia.sh`, one level above the program directory. PortMaster SDL binding is `/roms/tools/PortMaster/exlibs`; program `sdl_path.ensure()` sets it up. Standalone probes set `PYSDL2_DLL_PATH=/usr/lib`.

Do not seize the device display or controller for tests. Its SDL build has KMSDRM/offscreen but no dummy driver. Do not run `app.py --selftest` on-device: it forces dummy. Safe timing probes used `SDL_Init(0)` plus an RGB software surface/renderer, no window/controller, and disabled preference writes only within the probe process. Offscreen video initialization succeeded, accelerated-renderer creation did not. No game or video was launched by the tests. Physical response verification came from the owner.

No process was forcibly killed or restarted: user B-backs to Row Stack and reopens normally. Last observed Encyclopedia PID before the latest reopening was 30189, Row Stack 596; these are **historical**, not current targets. Current PID and post-reopen log were not rechecked for this handoff. Earlier `app.log` was empty. No observer or agent job remains running. Render/runtime/media seats completed; independent review found no material remaining defect. Generic staffing suggested Sonnet, but the recorded owner Codex-only/no-Anthropic ruling took precedence.

### Changes, records and repository state

Runtime changes are the five deployed files `library.py`, `reader.py`, `app.py`, `prefs.py`, `trail.py`. `make_deploy.py` changed only its bookmark-related docstring; `_index.md` descriptions were updated. The older generated deployment package was **not rebuilt** and can be stale; a future release must use current source. The whole Encyclopedia directory was already untracked from other work. Nothing was staged or committed: do not blindly commit that directory or other sessions' changes.

Known entry points and records:

- `areas/gaming/vintage/r36h/CLAUDE.md`, `encyclopedia/CLAUDE.md`, and `encyclopedia/_index.md`: project instructions and app entry points. Historical Row Stack app-spec/navigation/build-status were read, not edited; older “never owner-tested” or bookmark requirements are superseded here.
- This run directory, `encyclopedia/build/performance-media-20260916/` (its `status.md` is this file, now `encyclopedia/performance-media-status.md`; the rest of `encyclopedia/build/` is archived): `_index.md` indexes the run; `_observe_launch.py` is the corrected passive observer; `_verify_links.py` is the real App/Reader software-rendered first-link probe; `_link-stage.tsv` is the historical six-file upload manifest, not a reusable deployment target without checking it.
- `seats/render/seat.md`, `seats/runtime/seat.md`, `seats/media/seat.md` and their indexes capture original assignments. Render implemented both responsiveness fixes plus reader/app bookmark removal; runtime removed prefs/trail bookmarks; media independently reviewed. Their later findings are consolidated here.
- Hub records reconciled at owner request during handoff: `r36h/state.md`, `r36h/memory/20260916-i-encyclopedia-navigation-timing-and-media.md`, `r36h/reference/performance-levers.md` now cover both deployed/owner-verified fixes and bookmark removal; `r36h/memory/_index.md` regenerated. `r36h/reference/row-stack.md`, `encyclopedia/row-stack-wiring.md`, app/run indexes now distinguish actual owner navigation proof from still-unverified placement aesthetics and playback. `r36h/r36h-tasks.md` no longer claims nothing exists on-device: its original Master System writing task remains unchecked because research traceability and editorial acceptance were not audited. Other research/game-map tasks are unrelated and unchanged. `history.md` retains historical records; Recent still has three blocks, so no further history rollover was needed. No protected `rowstack/` file was edited.
- Desktop visual captures: `C:/Users/henri/AppData/Local/Temp/encyclopedia-link-fix-check.png` (checking-games footer, no Select bookmark hint), `encyclopedia-trail-no-bookmarks.png` (recent-only trail), and earlier `encyclopedia-machine-index-check.png`. Temporary images are supporting evidence, not durable source dependencies.

Local verification commands used `uv run python -X utf8 <module>.py --selftest` for library/prefs and `uv run --with pysdl2 --with pysdl2-dll python -X utf8 <module>.py --selftest` for reader/trail/app/theme, from the program directory. Final app test covered six screens/111 pages; screenshot contained 173 colors. Full validator with SDL dependencies passed with zero errors and the existing missing-poster note. Final console tests passed for library/prefs/reader/trail through imports in a software-only process. Deliberately injected scan/thread-start/full-card/not-a-directory errors in test output are expected fixtures, not production failures. Early fixture mistakes were fixed before deployment. Hub check rerun after handoff record reconciliation: **zero findings**.

Hub maintenance commands, when resumed:

```powershell
uv run python -X utf8 areas/gaming/vintage/hub.py memory-index areas/gaming/vintage/r36h
uv run python -X utf8 areas/gaming/vintage/hub.py check areas/gaming/vintage/r36h
```

### Recovery and cleanup left behind

The latest deployment replaced five files individually after all original/backup/candidate checks, staging on the same SD1 mount, flushing, and checking live union hashes. Final hashes appear below. To reverse this release, use the **matched five-file** backup set `/mnt/sd1_internal/tools/Encyclopedia/{library.py,reader.py,app.py,prefs.py,trail.py}.bak-link-lookup-20260916`, with the app exited and validated copies. Do not mix old library with new asynchronous callers. This backup set retains the first machine-list fix but restores old synchronous link lookup and bookmark code. No rollback is currently requested.

Expected pre-second-release hashes:

| File | Backup SHA256 |
|---|---|
| library.py | `baea00d5ececa163e8a9d4ef2bfd38a3bc2cfce1ccdc259cee5894a5f74327a6` |
| reader.py | `3c5dc68c4a98152e35b4dd850b330f5b5f822e191f51058cb0beb53d4ab14d00` |
| app.py | `050fd6d4c92d6246ec7cc6137a2a9b21ae5cd56cb7392c835507146988b906ab` |
| prefs.py | `6ebd01f7aef2585d2d333ecc66703ecc148fe8dc80b170dd8934f793a9ef1c8d` |
| trail.py | `ba8f447b24b2ac165d357fc08c1407bc0c6514a5ec79af9e09ffa3f31002e6fb` |

The separate `library.py.bak-machine-index-20260916` is the original before BOTH fixes, not suitable alone with current callers. Its hash and first-release evidence are retained below. Backups must remain available. No separate live-preferences backup was made because those were never directly overwritten.

Cleanup is pending for our exact remote staging directory `/tmp/encyclopedia-link-check.pqOKrU`, containing five candidate modules, `_verify_links.py`, and generated bytecode. Validate its exact resolved target before removing it; do not delete backups. Absence of final `.next-link-lookup` siblings was not explicitly rechecked. `_link-stage.tsv` points to that temporary directory; do not replay it blindly. The older `/tmp/encyclopedia-observe-launch.py` was already removed and absence verified. No monitoring is armed. These gaps are intentionally recorded without new investigation during handoff.

### First actions for the successor

1. Treat owner confirmation as closure of both navigation fixes and bookmark removal; do not ask the same verification again. Hub summaries have been reconciled. Clean only the validated temporary staging directory if still present.
2. For startup, coordinate a fresh physical launch with the owner before rerunning `_observe_launch.py`; refresh process IDs and upload the corrected observer. Separate button-to-child-spawn from Python startup and first visible frame. Prior 90-second monitoring captured no launch, so it established no real startup duration. Sampling/resource milestones alone do not prove visible-frame time.
3. Existing measured startup contribution: approximately 2.1 seconds importing app, 1.538 seconds of it PySDL2 library discovery with 14 `ctypes.util.find_library` calls involving compiler/linker discovery. Row Stack tears down its display before child launch; teardown and actual graphics setup remain unmeasured. Shell/sudo, small preference writes and chapter layout did not reproduce multi-second delays. Do not call the full five-second cause solved based only on import profiling.
4. For media, direct owner to **By machine → machine → its own article → Start → Gallery/Videos → A**. Only the ten machine articles expose media, not the 101 other pages. Seven chapters precede Facts/Gallery/Videos; R eight/nine times from chapter 1 reaches Gallery/Videos. Verify actual image display/video playback separately if requested. All 207 references are present and nonzero, but that is not playback proof. One Dreamcast film has no poster and uses a placeholder. Three unreferenced packaged files were noted, not removed.

Avoid repeating known failed approaches: a long combined inline SSH probe stalled about 428 seconds and produced no valid timing; bounded small probes worked. `/proc/<pid>/wchan` and task children paths are absent on this kernel; missing optional metadata must not discard other observations. `strace`/`perf` are unavailable. A raw local/deployed source mismatch was only CRLF-versus-LF line endings, disproved by normalized hashes. A staged library must point explicitly to the live read-only Row Stack catalogue or its relative `/tmp` path yields a misleading empty game map. Evidence and precise original/reuse/restored experiments follow below.

## Final deployment evidence — owner verification complete

Final implementation and independent review passed. Five runtime files changed: library.py (single lazy worker and explicit lookup status, complete-map publication, de-duplicated completion notifications, scan/start failure handling), reader.py (loading/ready/failed hints, nonblocking A/B, no delayed auto-open, read/play with captured path), app.py (thread-safe repaint signal consumed only by main loop), prefs.py and trail.py (bookmarks removed, positions/history preserved). Obsolete synchronous installed() interface removed; no runtime bookmark code remains. Only bookmark text in top-level Python sources is the legacy-data regression test. Select now does nothing. Existing saved bookmark fields are ignored and dropped on next ordinary state save; the live prefs file was not overwritten during deployment.

All local selftests pass: library, prefs, reader, trail, app (six screens/111 pages), theme; full content validation zero errors. Expected injected scan/start/write failures are test output, not live errors. Reader and recent-only Trail screenshots visually inspected. Independent reviewer found no remaining material issues in publication/callback locking, main-thread drawing, pending A/error/B behavior or bookmark removal.

Final five-file deployment used the existing originals with `.bak-link-lookup-20260916` suffix for rollback; all old/current/candidate hashes checked before replacing any file. New files copied to same-SD1 staging names, flushed, hash-checked, then each renamed into place; live `/roms` reads verified identical to local source. No Row Stack files or launcher touched, no forced restart. Old console session remained active until owner reopens. Local packager docstring/index descriptions updated; an older packaged deploy copy was not regenerated. No git commit because the Encyclopedia tree was already wholly untracked from other work.

Final deployed SHA256: library.py `4a3d6d6d43947c37748049b0121ef14cc5ab45d035ee88513d5eeac757b02e6e`; reader.py `02bc29e3b61b887431668a3c7f0f518643de3a72cf1d1ef95db62488402cb964`; app.py `0b2043a5874e0da3db81b7f03977fd6cba9fd13f979ee50107c6e9e630f03276`; prefs.py `9e97060ffc3a063a86e41d9e098b9292aece0d50aae4d85357c26c9e86786d0b`; trail.py `89a874aeb0f122b665dc09401a72bcda09e1a75846941e2cbde288a28d54d979`.

Live-code device verification: first RIGHT + three offscreen frames **0.060291 s**, warm RIGHT **0.046217 s**, longest pending frame **0.016938 s**, 12,518 game names ready after **2.853891 s** in background. Automatic completion repaint occurred without input, footer switched from checking to open, bookmark API/hints absent. No game scan before first link selection. Timings exclude physical panel latency; owner subsequently confirmed **“Responsive; bookmarks gone”** after being asked to reopen and test. Startup ~5 s remains outside this fix; prior machine-list fix also owner-confirmed.

### Implementation history (superseded by deployed status above)

Staged-device verification passed before live activation: `/tmp/encyclopedia-link-check.pqOKrU` contains five candidate modules and `_verify_links.py`, uploaded through one hash-verified put-many connection. Probe explicitly points staged Library to live read-only Row Stack data (otherwise a /tmp-relative catalogue would falsely appear empty). Real 12,518-name scan: first RIGHT plus three frames 0.059785 s (old 2.670724 s), longest pending frame 0.014213 s, ready after 2.839378 s, subsequent RIGHT 0.044857 s. Completion repaint occurred with no new input; loading footer became normal open hint. No startup catalogue build. Library/prefs selftests also passed on console Python 3.7, including deliberate scan/thread-start/full-card failure cases. Local prefs/trail/reader/theme tests and full content validation pass; app selftest fixture updates are still finishing. Reader screenshot visually inspected: selected link and checking-games footer visible; no bookmark hint. No live activation yet. Clean up exact staging directory after deployment/verification; preserve rollback backups.

ADDITIONAL OWNER RULING: delete bookmarks completely. This supersedes the historical navigation/spec bookmark requirement without editing the protected Row Stack build documents. Preserve reading-position memory and recent history. Render owns bookmark removal in reader/app; runtime owns prefs/trail and active index/packager descriptions; media reviews both. Existing saved bookmark fields will be ignored and omitted on next normal state write; do not overwrite the owner's live prefs while the old process can still save. No new bookmark controls/API/UI or persistence remain after this change. Exact prefs/trail originals are also backed up on SD1 with `.bak-link-lookup-20260916` suffix.

Owner chose option a to fix/deploy first-link responsiveness. Render seat implements non-blocking game catalogue lookup in library.py/reader.py/app.py and their tests; media seat independently reviews. No scan at startup, one lazy background reader, complete-result publication, explicit pending/error state, automatic repaint on completion, preserved read/play, B/back stays usable. Pending A must not silently classify a game as absent or auto-launch after delayed completion. Worker must never call SDL. Row Stack/content/settings remain untouched. Parent owns verification and SSH deployment. Console currently runs PID 30189. Exact pre-change originals backed up on SD1 with suffix `.bak-link-lookup-20260916`; previous machine-index rollback remains separate. Existing source already diagnosed synchronous footer lookup as the cause (measurements below). No further startup optimization in scope.

## Latest owner result — list fix verified; first link-selection stall reported

Owner reopened and reports machine and inside-machine lists are now very responsive. Startup remains approximately five seconds. New symptom: inside any article, the FIRST right press to select links takes very long; subsequent presses are fast, even in other articles. New live PID 28206 and unchanged deployed hash confirm a fresh launch; app.log is empty.

Read-only investigation and diagnosis completed for first link selection. Render seat independently traced Reader.handle (284–291) selecting a link without disk reads; the following Reader.draw -> hints (234–251, 375–397) calls _game (253–254) for EVERY page link. Library.installed (162–167) synchronously populates _games through _read_rowstack_games (169–185), reading all game slices. One Library is shared across all articles. Standalone console measurement: 640 slice files, 12,518 normalized game names, first lookup 2.659580 s, next lookup 0.000169 s.

Discriminating on-console test used real App/Reader/Theme with an SDL_Init(0) software surface, writes disabled only in probe, no physical display/controller. Mega Drive chapter 1, first visible link ('page', 'company-nintendo', 'Nintendo'): right handler 0.000178 s, three following frames 2.670724 s; measured game-index build alone 2.626571 s. Same selection with retained index: handler 0.000295 s, frames 0.042743 s. Clear ONLY the probe's game index while retaining warm text/render caches: handler 0.000226 s, frames 2.670060 s, index build 2.627189 s. Thus the full game-catalogue scan in the synchronous footer path is the confirmed measured bottleneck; text initialization does not explain the repeat after only index invalidation. High confidence for this code path; exact physical-panel latency remains unmeasured.

Recommended next change: remove full game-catalogue loading from synchronous selection/drawing, preserve immediate article navigation and read/play behavior, and avoid moving this same cost into the already slow startup. A non-blocking lookup needs explicit loading/ready handling plus tests for correct game availability and no worker calls to display APIs. No new fix/deployment authorized or applied for this distinct symptom. Next owner decision: fix first-link responsiveness now (recommended), or investigate startup first. All diagnostic swaps were process-local; owner reading state and Row Stack unchanged.

## Authorized machine-list fix — deployed and owner-verified

Owner chose option a: fix and deploy the confirmed machine-list correction, then verify on-console. Changed only `encyclopedia/library.py` and its existing selftests. The index is computed lazily once per Library.load, invalidated at each load, stored as tuples and returned as fresh outer/attachment lists with original page objects. Render seat implemented; media seat independently reviewed and passed it; parent verified and deployed. Row Stack, content, preferences and launcher were untouched. Generic routing returned Sonnet; the existing owner Codex-only ruling retained Codex seats.

Verification: library selftest passed locally and on the console's Python 3.7; tests cover no repeated relationship scans, returned-list mutation isolation, page identity/order, reload to changed content and empty index. Desktop app selftest passed after final edit (six screens, 111 pages); theme selftest passed for 11 skins; full validator with SDL dependencies reported zero errors (existing note: one film lacks a poster). Mega Drive screenshot rendered with 157 colors and was visually inspected. Initial test-only defects (fixture did not exercise scanning; reload preceded old-fixture assertions) were caught and corrected before deployment.

Deployment: exact original backed up at `/mnt/sd1_internal/tools/Encyclopedia/library.py.bak-machine-index-20260916`, SHA256 `0c89842e820a6fb4d833d401dc80b90af0883508e08e56419a9fce3bbfa3e1dc`. Uploaded candidate to sibling staging path, ran its selftest, rechecked original/backup/candidate hashes, then atomically replaced only library.py. Final local/direct-SD1/live `/roms` SHA256 `baea00d5ececa163e8a9d4ef2bfd38a3bc2cfce1ccdc259cee5894a5f74327a6`. Staging path no longer exists. Backup retained for recovery. Free space before deployment: 5.9 GB. No application killed or restarted. PID 23641 held old code at deployment; owner was asked to B back to Row Stack and reopen normally. No claim yet that the live session has loaded the fix or that the owner has verified it.

Same on-console isolated benchmark, full input plus three software-rendered/presented frames (four alternating down/up movements):

| List | Before, seconds | Deployed fix, seconds |
|---|---|---|
| By machine | 1.163855, 1.167385, 1.173137, 1.166534 | 0.037579, 0.038667, 0.036947, 0.035930 |
| Attached pages | 1.168738, 1.170086, 1.171248, 1.166639 | 0.038524, 0.037803, 0.038193, 0.038362 |

Approximately 31x faster in this measured path. Machine/attachment signature unchanged: `87ecaebc0c0bd0d9674ef05dad2206ad3b714bb1a3dff543170073fbb62369c3`. Uses SDL_Init(0), software surface, real deployed App/Find/Theme, no window/controller, preference writes disabled only inside probe. This is not physical-button-to-panel timing. First index construction still occurs once when needed; startup delay is separate and remains unresolved. Working tree was already untracked for the entire Encyclopedia folder, so no commit/staging was performed to avoid capturing another session's work.

Subsequent owner check confirmed both lists responsive; fresh PID 28206 and empty app.log observed. No staging file remains. Hub check at deployment: zero findings. Startup still approximately five seconds; first-link diagnosis and next decision are at the top. Media route remains machine article -> Start -> Gallery/Videos -> A; playback untested.

## Historical investigation before the authorized fix

Status: investigation complete, 2026-09-16; no fixes applied. Owner reports 2–3 s per list movement and 5–7 s opening entries, then clarified both By machine lists are affected and loading takes about 10 s; images/videos were not discoverable.

Continuation: owner said "proceed" after the proposed diagnostic next step. List-bottleneck diagnosis is complete through an on-device original/reuse/restored comparison. Owner clarified that the ten-second delay is opening Encyclopedia from Row Stack. Full launch diagnosis is incomplete: isolated startup profiling did not reproduce ten seconds. Production files and settings remain unchanged. Latest process check found Row Stack PID 596 and no Encyclopedia process; no test took over the display or controller.

Actual-launch check: `_observe_launch.py` was uploaded to `/tmp/encyclopedia-observe-launch.py` and ran as a bounded 90-second passive observer. It reads gamepad events without grabbing or injecting them, and samples Row Stack and its descendants every 0.1 seconds. Owner was asked to open Encyclopedia once, but no button or new descendant was captured; the run finished normally at 90.07 seconds. The console kernel omits `/proc/<pid>/wchan`; the initial observer incorrectly discarded the other resource metadata when that optional read failed. This diagnostic-only defect was corrected, and a two-second console smoke test verified command detection, loaded SDL libraries and display/input descriptors. Temporary console script removed and absence verified. No observer remains running. Next launch attempt must be coordinated with the owner first; re-upload the local script, refresh Row Stack's PID, then run the bounded observer. Independent review: timing resolution is approximately 0.1 seconds plus sampling overhead, and observer load is nonzero. Process/resource milestones do not establish when the first frame becomes visible. Shell baseline is small: bash 0.009 seconds, login bash 0.0153, sudo 0.0781, sudo plus login bash 0.0933. Row Stack releases display resources before spawning the child; this teardown remains unmeasured. No production source edits. Hub check after diagnostic-script addition: zero findings.

## Diagnostic continuation — measured results

Latest owner observation: opening Encyclopedia now took about five seconds, but moving inside By machine (Nintendo Famicom, Sega Master System, etc.) remains laggy. This launch was not captured by the completed passive monitor. No production change preceded the improvement; its cause is unknown. This confirms the affected screen and does not alter the measured repeated-index diagnosis. Recommended next decision: authorize the focused list fix and console verification, or continue launch-only diagnosis first. No implementation/deployment authorization inferred from this observation.

List-delay cause confirmed within the isolated test: Library.index_machines reconstructs the same machine/attachment index on input and on every redraw. The library content is unchanged across these calls. Swapping only the test instance's index_machines method for reuse of one precomputed result reduced the complete input-plus-three-redraw cycle from about 1.17 seconds to 0.036–0.038 seconds. Restoring the original method returned the delay to 1.15–1.17 seconds. This baseline/reuse/restored sequence discriminates repeated index construction from text rasterization and the rest of Find drawing; those stayed unchanged. High confidence for the measured list bottleneck; this does not quantify the owner's exact physical-display delay.

| Test phase | Machine list, seconds (two moves) | Attached-page list, seconds (two moves) |
|---|---|---|
| Original | 1.1700, 1.1733 | 1.1878, 1.1744 |
| Reuse identical precomputed index | 0.0363, 0.0357 | 0.0378, 0.0376 |
| Original restored | 1.1673, 1.1498 | 1.1516, 1.1486 |

Correctness check for the experimental swap: sorted machine/ordered attachment ID signature identical before and after (SHA256 87ecaebc0c0bd0d9674ef05dad2206ad3b714bb1a3dff543170073fbb62369c3). This was a process-local experimental replacement, not a production fix. Independent source review recommends invalidating on every Library.load, keeping loaded pages read-only, preserving page-object identity, and returning fresh outer/attachment containers so a caller cannot corrupt the cached index. Tests for a production change must also cover reload and caller-mutated result lists; these were not claimed by the experiment.

Additional discrimination:

- Real Prefs.push_history calls on a separate temporary JSON on SD1 took 0.0071 / 0.0062 / 0.0064 seconds, with no write errors. Both temporary filenames were removed and absence verified. Owner reading state was untouched. This rules out a consistently multi-second small synchronous write on that direct mount in these samples, not every possible merged-filesystem or load condition.
- Opening chapter 1 of each of the ten real machine articles plus drawing its first offscreen frame took 0.036–0.077 seconds, excluding history writes and transitions. Chapter layout alone did not reproduce multi-second page entry.
- Import profiling measured 2.138 seconds total, including 1.538 seconds in PySDL2 library discovery and 14 ctypes.util.find_library calls (compiler/linker discovery included). This identifies a startup contribution, not the full reported 10 seconds.
- Controller/event subsystem initialization took 0.108 seconds and found one controller; no controller was opened or input injected in that test.
- This console SDL build offers KMSDRM and offscreen, NOT dummy. SDL_Init(VIDEO) with dummy explicitly failed (dummy not available); the earlier valid software-surface tests use SDL_Init(0) and never depend on dummy support. Offscreen video initialization succeeded in 0.029 seconds, but accelerated-renderer creation failed (no matching render driver); no accelerated-render timing is claimed.

Full launch still not diagnosed. There is no strace or perf command available on PATH. Owner confirmed the roughly 10 seconds refers to opening Encyclopedia from Row Stack. Passive actual-launch observation is the next discriminating test; it leaves application code, settings and input ownership unchanged.

Scope: evidence only; no application fixes, deployments, restarts or governor changes. Three Codex seats inspect rendering, runtime timings and media navigation. The existing build records the owner's later Codex-only instruction; this overrides the generic cast route Sonnet verdict.

Decisions: use existing console.py transport; one SSH seat to avoid simultaneous device load. Preserve Row Stack entirely. Findings are not a diagnosis.

Confirmed: SSH connection succeeds; initial console load was low (0.01 / 0.11 / 0.09). Source navigation exposes media inside the machine's own reader: Start opens Contents, then select Gallery or Videos; A enlarges a gallery picture or requests video playback. Shoulder L/R changes article parts. This route is source-verified, not live-input-tested.

Still unproven: the complete physical-display/button latency and the full roughly 10-second launch. Video playback was not exercised. No final root-cause verdict is claimed for those gaps.

Media source inventory: 111 pages, of which the 10 machine pages alone expose media. Local machine pages reference 166 gallery pictures, 21 films and 20 poster stills; all 207 references exist and are nonzero locally (230,879,570 bytes). The other 101 pages have no Gallery/Videos parts. Every machine has seven chapters followed by Facts, Gallery and Videos: Start/Contents is the direct jump; from chapter 1, R eight times reaches Gallery and nine reaches Videos. Deployed presence and playback remain separate questions. One Dreamcast film lacks a poster still; code provides a placeholder. Three non-underscore media files are unreferenced but selected by the current packager (Dreamcast alternate mp4, Master System fixture.png, SNES image 16); surfaced only, not changed.

Source evidence (render seat, independently spot-checked): Find machine/attached input builds its rows once; each press schedules three complete redraws, each rebuilding the same index (app.py:228,334; find.py:169,244; library.py:88). On the local 111-page content, the seat measured 3,730 chapter scans over 4,936,633 characters per index build; four builds per press are approximately 19.75 million scanned characters. This is workload evidence, not device timing. Page entry also synchronously builds the chapter and saves reading history with fsync before starting the slide. Existing app/theme selftests assert correctness, not latency, and use dummy/software display paths. Runtime measurement must distinguish these candidate costs.

Scope correction from independent review: the root Find menu paints seven static rows and never calls index_machines. The four-build path is specific to By machine and attached-page lists; Compare invokes the machine index once for setup. Other lists use separate builders. Do not generalize this evidence to all screens.

Cautions: stale build status says never owner-tested; this user report supersedes it. Headless timing does not prove actual display timing.

## On-console measurements

Measured through console.py on the deployed program under /mnt/sd1_internal/tools/Encyclopedia. A 30-second-bounded Python process used SDL_Init(0), an offscreen software surface and the real Theme/App/Find code; no controller or real window was opened. Prefs._write was replaced in that process with a no-op before navigation. Therefore entry timings exclude SD-card preference writes and graphics-driver/display initialization. Row Stack remained running; Encyclopedia was not open during inspection.

| Operation | Seconds |
|---|---:|
| Standalone Library.load (111 pages), first probe | 0.258 |
| Standalone index_machines (10 machines) | 0.287 |
| Import app and dependencies | 2.055 |
| App data/preferences construction | 0.153 |
| Theme construction | 0.056 |
| Static Find menu first / warm frame | 0.031 / 0.008 |
| By machine first / warm frame | 0.324 / 0.289 |
| Machine-list DOWN input / three redraws | 0.280 / 0.872 |
| Enter attached-pages input / three redraws | 0.281 / 0.881 |
| Attached-pages DOWN input / three redraws | 0.280 / 0.873 |
| Open selected reader input (preference writes disabled) | 0.299 |
| Reader transition frame / following three frames | 0.314 / 0.325 |

Both machine-list moves consumed approximately 1.15 seconds in this isolated test. This is consistent with repeated index construction being a substantial contributor, but is not a reproduced physical 2–3-second button-to-display measurement. Static-menu results show why the finding must not be generalized to every menu.

The real launcher contains no intentional sleep. Source trace: Row Stack launch_script tears down its display, synchronously runs bash; Encyclopedia.sh clears the terminal, may re-exec through sudo, rotates the log, then runs Python. Actual display initialization, process-launch overhead and SD-card writes were not timed end to end. The measured startup components do not establish the cause of the full 10 seconds.

## Deployed media and source parity

The deployed JSON references 166 pictures, 21 films and 20 poster stills: all 207 paths exist and are nonzero. Sorted reference-path digest matches local exactly: 479f276878e27a0d487758c955ae626d7a6c6bfeaf092953c9bb214832dad97a. Both ffplay and mpv exist. These facts establish file availability, not successful playback or image decoding.

Runtime seat initially flagged raw hash differences for theme.py, find.py, reader.py and media.py. Independent normalized-hash comparison disproved source drift: after CRLF-to-LF normalization all four match. app.py, library.py and compare.json matched raw hashes already. Do not propagate the earlier version-mismatch suspicion.

Environment snapshot: CPU interactive at sampled 1.2 GHz (max 1.512 GHz); GPU simple_ondemand at 400 MHz; about 730 MB memory available. No memory-pressure evidence in that sample. No settings changed.

Failed attempt: the first agent's combined inline SSH probe returned no output and was aborted after about 428 seconds; it yielded no valid timing. Parent re-ran smaller bounded commands successfully. A subsequent process check found no residual python3 - command. Treat the failed probe duration as tooling failure, never Encyclopedia latency.

Next: coordinate a real launch with the owner and re-run the corrected bounded observer. The owner has authorized diagnosis, and index reuse is now experimentally proven. A production fix would cache the machine index per Library.load while preserving existing return semantics, then verify both lists on the physical display. Full app-launch delay still needs actual-launch evidence. Media is reached through machine article -> Start -> Gallery/Videos -> A.
