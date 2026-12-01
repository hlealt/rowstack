---
type: status
tags:
  - r36h
  - gaming
---

# The Encyclopedia — live status and handoff

**Rewritten, never appended.** Last rewrite: 2026-09-17, menu-reshape deploy.
Read `design.md` next for the design and every owner ruling; `fact-sheet-contract.md` before touching
any research seat.

## Latest status — 2026-09-17, the menu reshape DEPLOYED to SD1

**The owner's menu-reshape review (navigation.md § 14, M1-M4) plus the parallel session's film-button
work are now ON THE CARD.** Deployed over SSH (`procedures/console-ssh.md`) with the owner's explicit
tag-along approval for the film work. Method: package rebuilt with `make_deploy.py` (0 validation
errors), the card's whole tree hashed, and ONLY the 6 differing files pushed with
`console.py put-many`, every file sha256-verified on both ends — `app.py`, `find.py`, `library.py`,
`media.py`, `reader.py`, `trail.py`. Media, pages and `data/compare.json` were already identical
(no 231 MB re-copy); `data/prefs.json` (the owner's reading positions) was never touched. The card
kept 5.9 GB free. `make_deploy.py` also learned that `_probe_review3.py` is PC-only (added to
`PC_ONLY`; its selftest still passes).

Verification: the full selftest suite passed on the PC against the exact pushed blobs;
`python3 -m py_compile` passes ON THE DEVICE for all ten modules; `app.py --selftest` cannot run
under bare SSH (no display — Row Stack owns it; known since 2026-09-16, when the on-card proof was
PC-from-mounted-card). **Owner proof owed, exactly as before:** open Encyclopedia from the Consoles
row and judge the four-row Find menu, the game-list layout with the right-hand description box and
type+year badges, Compare machines as the Consoles first row — and pause a film with A.

**What the reshape is** (rulings M1-M4 in navigation.md § 14): Find is the four-row menu
(Consoles / Timeline / Surprise me / All pages) with Person and Search removed; every Find screen
uses the game list layout (titles left, text-only detail box right, badges above the description);
Compare machines is the first row of the Consoles list; the machine drill-down keeps the format.
Renders: `screens/review-3/01-menu.png` … `07-surprise.png`, probe `_probe_review3.py` green.

The 2026-09-16 close (superseded by the above only in what is deployed):

**Copied to SD1 and wired into Row Stack, console-selftested, not yet owner-proven on
the handheld.** The package is on SD1 `EASYROMS` at `tools/Encyclopedia/`, with launcher
`tools/Encyclopedia.sh`; Row Stack on SD1 has **Encyclopedia** as card 0 in the Consoles row, matching
Manage collections as the benchmark: no card body, selected cue on the icon/text, and the row opens
on card 1, the first real console. It launches `/roms/tools/Encyclopedia.sh`.

Verification from the mounted card: `D:\tools\Encyclopedia\app.py --selftest` passes (6 screens, 111
pages walked). After the Manage-style card-0 correction over SSH, on-console `RowStack/app.py
--selftest` passes, a targeted probe prints `item0 encyclopedia`, `floats True`, `default cursor 1`,
and Row Stack was restarted with an empty `app.log`. The owner still needs to open it by hand. Real
panel rendering and video playback are therefore still unproven.

Two deploy defects were fixed during close: `sdl_path.py` adds PortMaster's PySDL2 binding path
before `import sdl2`, and `make_deploy.py` now includes top-level `data/*.json` after the first
package missed `data/compare.json`. The game-maps idea was split out, undecided, at
`archives/gaming-records/rowstack-build/game-maps-20260916/`.

## The unattended night run — 2026-09-16, closed

**The owner is AFK until tomorrow and will NOT be reviewing anything.** He asked for the ten most-played
machines built end to end — research, pictures, film, full pages, and a navigation design for the
Encyclopedia as an app of its own — so that tomorrow is "only a matter of deploying".

**His constraints, verbatim in effect:**

| # | Constraint |
|---|---|
| N1 | **DO NOT BREAK ROW STACK.** He is away and it is the console's whole front end. Consequence: the Encyclopedia is built as a SEPARATE program with ZERO edits to any Row Stack source file tonight, and the landing-screen row that launches it is left as a documented one-line change for him to approve. |
| N2 | **Sonnet for research, Opus for judgement and synthesis.** His ruling, replacing the Grok question. |
| N3 | **Ten machines** — the ones he plays. Chosen and reasoned in `machines.json`. |
| N4 | **20-30 images and 2-3 films per machine**, downloaded, not merely inventoried. |
| N5 | **The appendix stays UNLIMITED.** "I want a lot of information, I don't want to restrain that — the key is how this information is going to be FOUND." Depth is not the problem to solve; findability is. |
| N6 | **The Encyclopedia is an app inside an app.** Its navigation has NOTHING to do with Row Stack's current navigation and must not inherit it. |
| N7 | Nothing is deployed to the card or the console tonight. What lands is PC-proven and device-UNPROVEN, and says so. |

**Because he is not reviewing, an extra gate was added that he did not ask for:** independent Opus
checker seats whose only job is to verify that written prose obeys the fact sheets — every number
traced, every invention flagged. Unreviewed mass-generated history is worse than less history.

### Night plan — the waves

| Wave | What | Model | State |
|---|---|---|---|
| 1 | Research: 10 machines x 5 seats | sonnet-5 | ✅ **DONE — 50 fact sheets** |
| 2 | Media: curate, then download | sonnet-5 + script | ✅ curated (10 manifests); 🔄 downloading |
| 3 | Writing: the ten machine pages | opus-5 | ✅ **DONE — all ten** |
| 4 | People and company pages (link targets) | sonnet-5 | 🔄 84 pages, batches of 12 |
| 5 | The Encyclopedia program | opus-5 | ✅ **DONE — built, integrated, repaired, all selftests pass** |
| 6 | Checking: prose verified against the sheets | opus-5 | ready (`check_seats.py`), waits on wave 4 |
| 7 | Appendix articles | sonnet-5 | proposals collected in the writing seats' logs |

**The scripts that drive it**, all in this folder — a successor re-runs any wave from these:

| Script | What it does |
|---|---|
| `dispatch.py` | `run <machine-id> ...` — five research prompts, five seats |
| `write_seats.py` | `run <machine-id> ...` — one writing seat per machine |
| `curate_media.py` | `run <machine-id> ...` — picks which pictures and films to carry |
| `fetch_media.py` | Downloads them, re-encodes for the handheld, patches the page JSON |
| `fill_links.py` | `list` shows every `[[link]]` with no page; `run` writes those pages |
| `check_seats.py` | The adversarial checker — verifies written prose against the fact sheets |
| `build_seats.py` | The program build seats |
| `machines.json` | The ten machines and why each was chosen |

### What is DONE and independently verified

**The program — `workbench/rowstack/encyclopedia/`, complete and running on the PC.**
Twelve files, every one with a passing `--selftest`, built by six parallel seats against a written
interface contract and then integrated and repaired:

| File | What it is |
|---|---|
| `app.py` | The main loop, the page stack, input routing. `--selftest`, `--shot`, `--data` |
| `theme.py` | Colours from Row Stack's 11 skins (read-only), body text 20px, pixel-accurate wrapping at ~52 characters, WCAG contrast enforced on **every** colour pair, 180 ms slide |
| `library.py` | Page loading, `[[link]]` resolution, the four indexes, installed-game lookup |
| `reader.py` | The reading screen — chapters, scrolling, inline link hopping, Mentioned here, Read next |
| `find.py` | The five ways in, including the **timeline** and the on-screen keyboard |
| `trail.py` / `media.py` | Recent + bookmarks; the gallery and the videos section |
| `prefs.py` | Positions, bookmarks, history; survives a full card |
| `validate.py` | The schema validator — the deploy FAILS rather than ship a broken page |
| `make_deploy.py` | The deploy package; runs the validator first |
| `run.sh` | The launcher, shipped to the card's `tools/` ROOT (Row Stack's own hard lesson) |
| `row-stack-wiring.md` | The **prepared, UNAPPLIED** change to add the Encyclopedia to Row Stack |

**Content so far:** all ten machine pages written from 50 sourced fact sheets. The Mega Drive page,
for example: seven chapters, ~2,500 words, **31 facts every one carrying its sheet reference**, 8
disputes preserved unresolved, 17 outbound links. Media: ~180 pictures and ~20 films, 231 MB.

I re-ran every selftest myself rather than taking any seat's word for it.

### ⚠ The check wave — what an independent reviewer found (the gate that replaced his review)

**Every one of the ten machine pages came back FIX FIRST.** None SHIP, none REWRITE. Adversarial Opus
checkers who did not write the pages traced every fact back to the sheets and found **172 defects**:

| Severity | Count | What it means |
|---|---|---|
| MISQUOTED | 40 | The page cites a real sheet line that does not say what the page says |
| OVERSTATED | 39 | A `single` or `unverified` claim written as plain fact |
| INFERRED | 29 | The writer's own "which is why…", which no source said |
| INVENTED | 22 | A claim with no sheet line behind it at all |
| COLLAPSED | 20 | A dispute between sources silently resolved to one figure |
| STYLE | 4 | Banned marketing language |

**The checkers were consistent that the pages are fundamentally sound** — "no wholly invented number",
"the disputes are mostly kept open", "unusually well grounded" recur across the reports. The defects
are real but they are corrections, not rewrites.

**One pattern worth knowing:** several INVENTED defects were in **gallery and video CAPTIONS**, not the
prose — the Neo Geo report says the captions "make up dates and a purchase". The curator seats wrote
captions with detail the pictures sheet did not support. The prose writers had the strict rule; the
curators had a looser one. The fix wave corrects captions too.

**Every defect was invisible on the page.** A misquoted citation looks exactly as verified as a correct
one. Without this wave, all 172 would have shipped. The reports are `check-seats/<machine>-report.md`;
the fix wave (`fix_seats.py`, Opus) corrects exactly what they name and writes
`fix-seats/<machine>-fixlog.md` accounting for every defect.

### 👀 Review set 1 — sent to the owner 2026-09-16 ~11:25

`screens/review-1/` — 14 screens at the real 640x480, plus `contact-sheet.png` (sent). PC renders, not
device. **Three UI defects found by looking at them, flagged to the owner, NOT yet fixed** (he is
reviewing, and a layout change now could cut across his judgement):

1. **Gallery pictures render tiny.** The inline gallery list gives each picture a short fixed box, so a
   portrait advertisement shrinks to ~70px wide on a 640px screen — unreadable, which defeats the point
   of period ads. `navigation.md` says pictures are full-screen in the gallery viewer; the list view
   does not honour that. Fix: open each picture full-screen on A, and give the list taller boxes.
2. **Video and gallery captions render as underlined links**, whole paragraphs in blue. Reads as a wall
   of links. Fix: plain caption text, with the selectable row marked some other way.
3. **The videos list shows no poster frame** even where `still` exists — text only.

Also noted: A-Z repeats near-identical alternate names (`3dfx`, `3Dfx`, `3dfx Interactive`).

### ✅ Review 1 rulings built — review set 2 sent (2026-09-16 ~12:00)

R1-R3 (`navigation.md` § 11) are built and every selftest passes (11 modules). Built by two codex
gpt-5.6-sol seats (owner ruling: no Anthropic agents, low on credits); the compare seat hit the Codex
usage limit (resets 13:20) after its main work, so its result was verified by re-running every selftest
and rendering the screens. `screens/review-2/contact-sheet.png` sent to the owner.

- **Gallery:** list, 110x150 portrait thumbnail left, plain caption right; A = full-screen picture,
  left/right steps, B returns to the row.
- **Videos:** same pattern, 160x120 landscape thumbnail from the `still`, placeholder when missing.
- **Compare machines** (`compare.py`, `data/compare.json`): 18 canonical rows x 10 machines, frozen
  console-picture header row and frozen fact column, A = cell detail with every disputed version and its
  sheet reference. Reached from Find and from the top of every Facts part. 140 cells filled from page
  facts, 24 disputed; the table introduces no fact.
- **Two defects found in the seat's render and fixed by the orchestrator:** (1) the Maker row was blank
  for 8 of 10 machines — now read from each page's `timeline.maker`; (2) a "DISPUTED · " text prefix
  pushed the figure out of its two-line cell — now a small corner mark, with the detail saying it in words.
- ⚠ Open: the corner mark has no on-screen legend yet; its meaning is only discoverable by opening a
  cell. Launch-price cells mix currencies by design (the sources' own currency is never converted).

### Afternoon 2026-09-16 — Row Stack launcher placement built, corrected, and deployed

- **Final placement: card 0 in Consoles.** The first build made a separate Encyclopedia row between
  Consoles and System; the owner corrected it to match Manage collections as card 0 in Collections.
  The SD1 correction was made over SSH from the console's current Row Stack files, not by deploying
  the vault files blind. `ui-encyclopedia`, a card-catalogue drawer, launches
  `/roms/tools/Encyclopedia.sh`. Row Stack `app.py --selftest` passes on the console after the
  correction, and Row Stack was restarted. Record: `row-stack-wiring.md` (beside this file).
  ⚠ Observed, not changed: a one-card row says "Encyclopedia" three times (header, tab, card name).
- **Console probe (read-only, Sol): `device-probe.md`.** 233 MB fits on card 1 (6.5 GB free) with the
  100 MB reserve kept; `ffplay` and `mpv` are installed and handle H.264/AAC `.mp4` and `.mkv`; the
  console's DejaVuSans.ttf is byte-identical in size to the PC's. Actual playback NOT exercised.
- **People pages complete** (terra after glm hit its rate limit): 0 dead links to people/companies.
- **Two placeholder pages found in live data** (`person-hayao-nakayama`, `article-card-slot`, both
  "FIXTURE TEXT" from the first build seat) — being replaced by researched pages.
- **Re-check round 2 (Sol, stricter than round 1's Opus): 242 defects** — 159 OVERSTATED, 38
  INVENTED, 29 MISQUOTED, 11 INFERRED, 3 COLLAPSED, 2 STYLE. Not a regression: Mega Drive went
  16 -> 6. 56 are gallery/video CAPTIONS the curators embellished. Round-1 reports and fixlogs kept
  under `check-seats/round1/` and `fix-seats/round1/`. **Fix round 2 (Sol) running.**
- **Gallery top-up:** terra seats appended pictures to the five thin manifests; the download runs
  after fix round 2 so corrected captions are not overwritten.
- **Appendix: 16 of 94 articles written** (terra), batches wait on their slowest seat.
- Model routing now: research -> codex gpt-5.6-terra; judgement -> codex gpt-5.6-sol (owner topped
  up Codex; no Anthropic agents).

### Known shortfalls

- **Galleries are thinner than the 20-30 he ruled for several machines**: Game Boy Color
  11, SNES / GBA 12. The curators could only use items with a DIRECT image address, and
  for those machines the research found few. Master System, Dreamcast, Famicom and N64 reached 24-25.
  Films: 22 across the ten, every machine has at least one.
- **The Claude session limit was hit at ~06:03** with 60 link pages unwritten. opencode/glm-5.3 (web
  access verified) carried some while it was out; its pages were spot-checked and held up, sourced
  from Russian-language material for Steepler/Dendy. Claude returned and the wave moved back to Sonnet.

### Rulings I made while he was away

| # | Ruling | Why |
|---|---|---|
| A1 | Sonnet seats return ~45 claims each against Opus's ~125. **Accepted for the core pages.** | 220 claims per machine is more than a 2,000-word page can carry. Appendix depth comes from dedicated per-article research instead. |
| A2 | **`yt-dlp` and a user-level `ffmpeg` installed** (pip; `imageio-ffmpeg`, copied to `%LOCALAPPDATA%fmpeg-binfmpeg.exe` because yt-dlp only looks for that name). | YouTube now serves **no** single-file formats for these clips — 16 formats offered, 0 progressive — so audio and video must be merged. Without this, every film failed. |
| A3 | **Downloading the films is a YouTube terms-of-service matter.** Done — he asked for it, it is personal offline use of historical advertising, the repo is private — but named here so he knows. | Not my call to make silently. |
| A4 | The program is `encyclopedia/` at the hub root, beside `rowstack/` and `jsm/`. | This hub's own documented convention. Not a new one. |
| A5 | **Films capped at 480 lines tall, 10 minutes and 60 MB.** | A 786 MB VHS-sourced tape rip downloaded before the cap existed and was deleted. The screen is 640x480 and a period advertisement is under a minute. |
| A6 | **Article links are NOT written into `deeper` until the article exists.** | A dead link on a device with no network is a dead end with no way out. People and companies are linked freely because wave 4 writes them; articles are proposed in the seats' replies instead. |

### Flaws I caught in the seats' work

This is the part he asked for by name. None of these were reported by the seat that caused them.

1. **Three seats invented three different shapes for "open this page"** (`state["open_page"]`,
   `state.open_page`, `state.open = {...}`) and **two different button-naming conventions** (lowercase
   vs Row Stack's uppercase). Caught by reading their reports against each other, before integration.
2. **The integration seat found six defects it did not own**, including two REGRESSIONS: the
   `library.py` and `validate.py` selftests had started failing the moment real pages landed beside
   the fixtures, and the validator was reporting **6 false line-length errors** from guessed
   dimensions. A repair seat fixed all six at the cause.
3. **A contrast pair was never being checked** — dim text on the *surface* colour, only on the
   *background*. The `stencil` skin was at 4.40:1, under the floor. Now every pair is checked in every
   skin, with a passing colour swapped in automatically.
4. **My own writing prompt would have shipped dead links** — it told seats to put article ids in
   `deeper` before the articles existed. Fixed before the wave ran.
5. **My own media fetcher failed every film twice**: first an over-strict format filter, then a
   missing ffmpeg. Both fixed; a real film now downloads with a poster frame.
6. **The 786 MB VHS rip** (A5) — no size cap existed. Now capped.

## Where this stands in one paragraph

The Encyclopedia is designed and owner-ruled (twelve rulings, E1-E12 in `design.md`), and the Master
System — the proving slice — has been researched by five parallel sub-agents that returned **625
sourced claims and 41 unresolved disputes** across five fact sheets. **Nothing has been written as
prose. Nothing exists on the device. No code has been touched.** The next unit of work is writing the
Master System page's seven chapters from those sheets, and it has not started.

## What the Encyclopedia is

An offline encyclopedia of video-game and home-computing history, carried on the R36H card and read
inside Row Stack. The use case is the owner's own: a twelve-hour flight, tired of playing, wanting to
read about the machine he was just playing on. Full statement of purpose: `design.md` § 1.

**Done, for the whole run, looks like:** every machine has a seven-chapter page with a facts panel,
period pictures, film where it survives, and sources — readable on the handheld with no network.
**Done for the CURRENT step** is much smaller and deliberately so: ONE machine, the Master System,
all the way through to the owner reading it on the console. See § "Next step".

## What was done this session

| What | Where |
|---|---|
| Designed the page structure and the reading experience | `design.md` §§ 3, 4, 7 |
| Took twelve owner rulings (E1-E12) | `design.md` § 2 |
| Wrote the research output contract | `fact-sheet-contract.md` |
| Wrote five dispatch prompts for the Master System | `seats/mastersystem/prompts/*.md` |
| Ran those five seats and landed five fact sheets | `seats/mastersystem/*.md` (+ `*.log`) |
| Indexed the run | `_index.md`, and a row in the run folder's parent `_index.md` (now `archives/gaming-records/rowstack-build/_index.md`) |

**No source code was touched. No file on the card was touched. Nothing was deployed.** Row Stack
itself is exactly as the cosmetics pass left it.

## The research — what came back, and what it is worth

Five sheets, `seats/mastersystem/<seat>.md`. **Each seat's `.log` ends in its own five-line summary
naming the rows it distrusts — read the logs BEFORE the sheets.**

| Seat | Claims | Firm | Disputes |
|---|---|---|---|
| origin | 95 | ~30 | 5 |
| hardware | 164 | ~75 | 11 |
| market | 158 | 64 | 13 |
| games | 111 | 11 | 7 |
| pictures | 97 | 64 | 5 |
| **total** | **625** | **~244** | **41** |

**The findings that will shape the page:**

- **The Master System has no sound chip.** The Texas Instruments SN76489 is fabricated *inside* the
  video chip — one piece of silicon draws the picture and makes the noise. (hardware)
- **The 3-D Glasses adapter holds no software.** It plugs into the games-card slot but is a passive
  tap on the memory bus watching writes to one address — which is why the Master System II, having no
  card slot, can never use them. (hardware)
- **Brazil was Sega's rehearsal for Korea.** Arnhold's account: Samsung wanted the machine in Korea
  and, like Brazil, could not import finished consoles, so someone inside Sega proposed trying the
  components-for-local-assembly arrangement on the small Brazilian company first, to learn how. The
  machine that became a Brazilian institution got there as a test case for somebody else's deal.
  (market)
- **Console work was the punishment posting inside Sega.** University graduates went to arcades;
  high-school graduates and failing arcade developers were sent to build the machines this
  encyclopedia is about. Sega learned the Famicom was coming from Tokuzo Komai, Sato's own
  supervisor, poached from Nintendo's arcade division. (origin)
- **The period press split along national lines.** Golden Axe Warrior: Mean Machines 40% and Computer
  and Video Games 42% in Britain, against Joystick 88%, Player One 88% and Power Play 82% in France
  and Germany — same game, same months, opposite verdicts. (games)

## ⚠ Traps for whoever writes the page

These are the seats' own warnings. **A writer who ignores them will publish something wrong.**

1. **Sprite flicker is NOT a sourced claim.** The 8-sprites-per-scanline limit is hard fact. "And that
   is why Master System games flicker" is an inference no source in this run actually wrote down.
2. **Worldwide units are genuinely unknowable.** 13 million (Wikipedia), ~19 million (Sega itself),
   ~20.8 million (sum of regions) — and Wikipedia's own regional list contradicts its own headline.
   Brazil: 8 million per Tec Toy in 2016 versus 5 million from Tec Toy's own chairman six months
   earlier. **The page says the sources disagree. It never picks.**
3. **The European 1993 figure (6.25m / 6.8m / 6.95m) is three people misquoting ONE Screen Digest
   page** that nobody in this run opened. "About 6 to 7 million" is the honest phrasing.
4. **Tec Toy's "80% of the Brazilian market" is Tec Toy's own claim**, no independent measurement
   found anywhere. Attribute it; never state it.
5. **Brazilian money cannot be converted.** Three currency changes and thousand-percent inflation
   between 1989 and 1994 — every price is a one-week snapshot and must carry its exact date.
6. **The 8-bit Castle of Illusion dates on Wikipedia are internally impossible** (it cites a Mean
   Machines review from January 1990, ten months before the magazine existed). No year for that game
   without a fresh check.
7. **Every period quote on the games sheet is quoted VIA Wikipedia**, not read in the magazine. The
   page must not present them as directly-read primary material.
8. **Ten of origin's most colourful claims (20, 21, 28, 29, 42, 45, 46, 53, 61, 62) rest on a 2026
   SEGAbits English summary of Japanese interviews**, not the interviews. Thin ice for anything
   load-bearing.
9. **Which video chip sits in which console model is not a clean mapping.** Do not write it as if it
   were.
10. **The Berlin museum catalogue dates the Mark III to 1984 against Sega's own 1985** — and its
    photograph is one of the few clearly licensed images, so the wrong date travels with the picture.

## ⚠ What could not be reached, and what that costs

**Sega Retro was bot-walled for the entire run**, as were ConsoleMods (Cloudflare) and, for some
seats, Sega's own hardware pages, Time Extension and archive.org. Consequences, stated plainly:

- The single best specialist database for Sega part numbers is **entirely absent** from the hardware
  sheet; its last four claims come from search-engine extracts, not pages anyone opened.
- The games sheet is the weakest of the five — **11 firm out of 111** — because most rows rest on one
  general-encyclopedia page. Its own seat says re-running it with Sega Retro reachable "would
  materially improve the sheet".
- Sega Retro is also **by far the largest advertisement archive**, and the pictures seat never got in.

**A human browser will get into Sega Retro where an agent could not.** That is the single highest-value
follow-up in this run, and it improves three sheets at once.

## ⚠ The picture problem nobody expected

**There are no period photographs of people playing a Master System.** None — in any territory, under
any licence. Getty's entire holding is eight images, and the editorial ones were shot in a studio in
2009. The only genuine photographs of the age are printed *inside* the magazine scans and have to be
harvested page by page.

This matters because "people playing, the shops, the age" is the owner's own framing of what he wants
(ruling E4). **The magazine-scan harvest is not a nice-to-have; it is the only route to that material.**

## Film — where it actually is (ruling E12)

The famous Brazilian television campaigns **survive**, and that is the good news. The bad news is
where: entirely on YouTube, in the hands of five separate enthusiast channels — Memória BIT, GameAds,
Museu dos Games, Retrozera, Coisas do Meu Tempo. Nothing Brazilian is on the Internet Archive, and
**Tec Toy's own blog, which once collected its 1990s commercials, no longer resolves in DNS.** The
company's account of its own advertising is gone; only fans hold it.

Full inventory with addresses: `seats/mastersystem/pictures.md`.

## What was tried and FAILED — do not repeat

1. **Grok 4.6 was the routed model and could not run.** `cast route --access open --type text --class
   broad --optimize quality` returns `opencode/grok-4.6`, and all five seats died in under a second:
   `personal-team-blocked:spending-limit — You have run out of credits or need a Grok subscription`.
   The account needs topping up at grok.com before Grok is routable again.
2. **The five seats were re-run on the routed alternate, `claude/opus-5` at effort 3**, and succeeded
   in about 18 minutes wall-clock, the pictures seat being the long pole. ⚠ **This is the expensive
   model.** It is the right choice for the proving slice; it is NOT the right default for the ~50
   machines × 5 seats that follow. Top up Grok before the mass-production wave — this is an
   owner-facing cost decision, already surfaced to the owner once.
3. **A bash heredoc failed** writing `design.md` (`unexpected EOF while looking for matching quote`).
   The `Write` tool worked. Consistent with the vault's own tooling caveats.

## Owner rulings — the short version

Twelve, all in `design.md` § 2 with their reasoning. The ones most likely to be violated by a fresh
agent acting on instinct:

- **E5: NO family-tree / branch view.** It was proposed and rejected. Do not rebuild it.
- **E8: scope is the medium, not the card.** Machines with no games on the card get pages too.
- **E10: the Encyclopedia gets its OWN ROW on the landing screen**, not a card in the System row.
  (Consequence: `archives/gaming-records/rowstack-build/rowstack-menu-absorb-20260914/owner-rulings.md` (requirements now in `../docs/menu-absorb-rulings.md`) does NOT gate this work.)
- **E11: pictures are committed to the vault repo** — verified private — **once, in final form**.
  Processing iterations stay out of git or the repository grows and cannot be shrunk.
- **E12: a videos section wherever film exists**, absent where it does not. No page waits on film.

## Open questions and declared gaps

| # | What | State |
|---|---|---|
| O5 | Can the device play film from inside Row Stack? | **Unverified — a probe, not a decision.** Row Stack is Python + PySDL2 with no video decoder; the card holds `.mp4` files so something plays them, but whether a player can be called from inside Row Stack and returned from cleanly is unknown. Needs the console powered with remote services on (the page `.rbtv/mirror/tech/gaming/capabilities/methods/reaching-an-r36h.md` of the vault; the old `procedures/console-ssh.md` was removed on 2026-11-30, per `areas/gaming/vintage/old-paths.md`). Blocks nothing: pictures are the floor |
| O6 | Which machine is written second? | Only answerable after the Master System page is read on the device |
| — | Era, Company and Person chapter sets | **Not designed, deliberately.** They wait until the machine page is proven on the device |
| — | Where Encyclopedia data lives on the card | **Not decided.** The obvious model is Row Stack's own per-console slices under `/roms/tools/RowStack/data/`, but nothing has been designed or measured |
| — | The reading screen itself | **Not built, not specified beyond `design.md` § 7.** It reuses the game detail page's wrapped-text-plus-picture machinery (`../ui_gpage.py`), which is a claim about reuse that nobody has tested |

## Environment

- Research seats launch with `cast` from the run folder: `cast claude opus-5 3 . -f seats/<machine>/prompts/<seat>.md`. `cast monitor --json` shows live jobs; `cast sessions` lists what ran.
- The five prompts are reusable as the template for any machine — change the machine name and the market seat's regional priority.
- Nothing is left running. Nothing is armed. No process, no deployment, no card state to unwind.

## Next step

**Write the Master System page's seven chapters** (`design.md` § 4) from the five fact sheets, under
the rule in `design.md` § 5: every number and every dated event traces to a line on a sheet, and the
ten traps above are obeyed. Before that, or in parallel, the one thing that would most improve the
result: **get into Sega Retro with a human browser** and re-run the games and pictures seats.

After the chapters exist, the order is: pictures gathered → the reading screen built → on the card →
**the owner reads it on the console**. Everything about this design stays a guess until that happens.
