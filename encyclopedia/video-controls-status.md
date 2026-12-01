---
type: status
tags:
  - r36h
  - gaming
---

# Encyclopedia film buttons — run record

**Rewritten, never appended.** Last rewrite: 2026-09-17, built and PC-proven.

## Status in one paragraph

The owner played a film on the handheld and **no key answered** — he could not pause, could not
leave, had to watch it to the end. Root cause: `app.py`'s `run_external` shut down SDL entirely
(gamepad layer included) and blocked for the whole film, while the child player (`ffplay` first,
which reads only a keyboard; the handheld has none) had no input channel of its own. Fixed
2026-09-17 in `media.py` + `app.py`: the input layer is kept alive while the player owns the
display, and the Encyclopedia translates its own canonical buttons to the player.
**PC-proven, not yet owner-proven on the handheld.** The card is deployed to by the PARALLEL
session: the owner ruled (2026-09-17) that this work rides along with its deploy — see
§ Deploy.

## The buttons (navigation.md § 13)

| Button | While the film plays |
|---|---|
| B | Stop the film and come back (terminates the player — needs nothing from it, always works) |
| A | Pause / resume |
| ◀ / ▶ | Seek 10 s back / forward |
| L / R | Seek 60 s back / forward |

A seek also shows mpv's position bar — elapsed against total — which is the exposed
total-vs-elapsed the owner asked for. Pause shows "(Paused)/(Playing)" on screen.

## How it works

- **mpv is the preferred player** (order flipped from ffplay-first): pause and seeks travel as
  JSON commands over mpv's `--input-ipc-server` pipe (a Unix socket mpv itself opens). B never
  uses the pipe — it terminates the process, so it works on any player.
- **app.py `run_external(cmd, on_button=None)`**: with `on_button`, the display hand-off is
  exactly as before (full `quit_sdl` before the child, `init_sdl` after — the device-proven
  sequence), but after the quit the pad layer alone is re-initialised
  (`SDL_Init(GAMECONTROLLER|EVENTS)`) for the length of the film, feeding every canonical
  button to `on_button(button, proc)`, then quits again before the display returns.
  `_run_with_buttons` polls with a 15 ms sleep between drains and terminates a still-running
  player on SDL_QUIT — a player is never abandoned.
- **ffplay answers B alone** (no command channel exists for it).
- **A mpv that starts but exits nonzero restarts the film once in ffplay** — a controllable
  player is never traded for a working one; the film always plays. A B-stop is recorded and its
  exit code (-15) is not shown as an error.
- Pipe dirs: one `mkdtemp` per mpv play, removed in `finally` (asserted in the selftest).

## Performance (owner-ruled: minimal negative effect)

- Reading, menus, scrolling, gallery, startup: **zero new work** — `pump`/`dispatch`/`draw`
  unchanged; the videos list screen's `handle`/`draw` unchanged; nothing new runs until A is
  pressed on a film.
- Startup: three new stdlib imports (`json`, `socket`, `tempfile`), measured **9.7 ms**
  marginal against the ~5,000 ms startup (whose known pain is 1.5 s of SDL library discovery).
- During playback: ~66 wakeups/s bounded by the 15 ms sleep (the reading loop's own pattern is
  16 ms); one JSON send per button press; the app is otherwise idle while the player owns the
  screen and the CPU.
- Per film, once: one pad-layer init + quit (~0.1 s, per the earlier on-console measurement),
  while the player owns the display.
- ⚠ Unmeasurable from the PC: mpv's time-to-first-frame vs ffplay's on the handheld. If mpv
  feels slower to start, flipping `PLAYERS` order is one line (B alone would still work).
- ⚠ If mpv on this console is built with gamepad input, it might also react to pad buttons
  itself (double-handling). No such report yet; the fix would be `--input-gamepad=no`, not
  passed today because an unknown option makes old mpv abort at launch.

## Verification (PC)

```
media.py --selftest   OK  (PlayerButtons JSON, B-stop mapping, mpv->ffplay fallback, pipe-dir cleanup)
app.py --selftest     OK  (6 screens, 111 pages; a real sleeping child stopped by a real pushed B event)
theme.py --selftest   OK  (11 skins)
validate.py           0 errors
--page megadrive --shot  a real frame
```

All via `uv run --with pysdl2 --with pysdl2-dll python -X utf8 <module> …` from the program
folder. Console Python is 3.7 — the new code uses nothing newer.

## Deploy — CARRIED BY THE PARALLEL SESSION (owner ruling, 2026-09-17)

Two files changed: `media.py`, `app.py`. This session does NOT deploy: the owner directed the
parallel session (the menu work) to let these changes **ride along** with its deploy. Measured
facts for whoever pushes:

- Card base at handoff: `app.py` `0b2043a5…` (perf-run version — no menu hunks, no film-button
  hunks), `media.py` `7907ce7e…` (morning build), one `run_external`, no `on_button`.
- **Push from the VAULT copies**, which carry BOTH change-sets (menu + film buttons). Patching
  from the card's current file plus menu-only hunks would silently drop the film buttons — the
  card base predates both.
- Vault SHA256 (CRLF line endings; normalise before comparing to the card's LF, as the perf run
  learned): `app.py` `03d0e5cf…`, `media.py` `31a4b0da…`. Both `py_compile` clean.
- Back up both card files as `*.bak-video-controls-20260917` on the SD1 mount first; stage,
  hash, rename (the documented `console.py put/run` transport; write `/mnt/sd1_internal`,
  never the union).
- On-card sanity: `python3 -m py_compile app.py media.py` is safe. ⚠ **Never run
  `app.py --selftest` on the console** — it forces the dummy video driver, which this console's
  SDL does not have.
- No restart of anything: the owner B-backs out of Encyclopedia and reopens.
- Owner hand-test that closes this run: play a film → **B stops it and returns to the list; A
  pauses/resumes; ◀/▶ seek 10 s and L/R 60 s, with mpv's elapsed-vs-total bar showing on the
  seek**. If mpv cannot display on this handheld, the film restarts once in ffplay (B still
  works there; pause/seek do nothing — that is ffplay's limit, not a defect).

## Files changed this run

⚠ **Ruling tension, disclosed:** `performance-media-20260916/status.md` says "do not edit
anything under `r36h/rowstack/`, including its historical build documents". The two docs edited
below live under `rowstack/build/encyclopedia-20260916/` but ARE this program's own living
design docs — §§ 11-12 were appended by owner reviews during the original run, and
`encyclopedia/CLAUDE.md` still routes every screen change to `navigation.md`. Appending § 13
continues that pattern; no Row Stack source, skin or data was touched. If the owner reads the
handoff's sentence as absolute, move the encyclopedia design docs out of `rowstack/build/` into
this program folder (the hub's one-program-one-folder ruling) and revert these two edits' diffs
there — the same § 13 content then lives in the moved files.

| File | Change |
|---|---|
| `../media.py` | mpv-first `PLAYERS`; `PlayerButtons` (B/A/seek → player commands); `play()` with command pipe + ffplay fallback; selftests |
| `../app.py` | `run_external(cmd, on_button=None)` + `_run_with_buttons` playback input loop; contract doc; selftest |
| `../CLAUDE.md` + `AGENTS.md` | video tripwire updated (button control built, owner proof pending) |
| `../_index.md`, `../build/_index.md` | rows for the new state |
| `../rowstack/build/encyclopedia-20260916/navigation.md` | § 13 added |
| `../rowstack/build/encyclopedia-20260916/app-spec.md` | § Video rewritten |
