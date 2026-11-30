<p align="center"><img src="docs/readme/banner.png" alt="Row Stack: Collections, Consoles and System, each in a different skin"></p>

<p align="center">
  <img alt="Python 3.7" src="https://img.shields.io/badge/python-3.7-3776AB?logo=python&logoColor=white">
  <img alt="PySDL2" src="https://img.shields.io/badge/PySDL2-full%20screen-4FC7B4">
  <img alt="640x480" src="https://img.shields.io/badge/screen-640%C3%97480-F0B44A">
  <img alt="R36H on ArkOS" src="https://img.shields.io/badge/runs%20on-R36H%20%C2%B7%20ArkOS-8E7CF0">
</p>

<p align="center"><b>Turn the handheld on and you are already choosing a game.</b><br>
Row Stack is the screen an R36H boots into: four rows of cards, one gamepad, and a look you can swap like a Winamp skin.</p>

<p align="center"><img src="docs/readme/tour.gif" width="640" alt="Moving through the rows and into a games list"></p>

## Four rows. That's the whole map.

| | |
|---|---|
| <img src="docs/readme/genres.png" alt="Genres row"> | **Genres**<br>Twenty of them, across every console at once. |
| <img src="docs/readme/collections.png" alt="Collections row"> | **Collections**<br>Favorites, last played, all games, and your own, each with a picture you pick. |
| <img src="docs/readme/consoles.png" alt="Consoles row"> | **Consoles**<br>Grouped by maker. L1 and R1 jump between makers. |
| <img src="docs/readme/system.png" alt="System row"> | **System**<br>Network, performance, screen and sound, themes, emulators, library, files. No hunting through menus. |

Up and down change row. Left and right move along it. **A** opens.

## Find it fast

<img src="docs/readme/filters.png" align="right" width="46%" alt="The Filters sheet: search, collection, genre, franchise, tag, played, type, rating">

- **Search** as you type, ignoring accents, case and punctuation
- **Filter** by genre, franchise, collection, tag, played, rating
- **Type** tells hacks, fan translations, homebrew and prototypes apart
- **Sort** with one button, jump by letter, year or ten with L1 and R1
- **Surprise me** when you can't decide

<br clear="all">

## Fifteen skins, and room for yours

<p align="center"><img src="docs/readme/skins.png" alt="Twelve of the skins on the same screen"></p>

A skin is **one JSON file**. It owns colour, typeface and how a box is drawn; the program owns where things are and how they work, so a bad skin can look wrong but never work wrong. Drop a file in `skins/` and it shows up in the picker. Skins that fail the contrast check never reach the screen.

```json
{ "label": "Midnight", "colors": { "bg": "#0A0E1A" } }
```

The full guide is [SKINS.md](SKINS.md).

## More inside

- **Picture show:** 200 pixel-art pictures, plus your own albums
- **Health:** finds problems in the library and fixes the ones you tick
- **Reports** about your games, right on the console
- **Your loading screens:** full screen or floating, still or animated
- **It is the front-end:** if it crashes it restarts itself, and after three fast crashes it opens the console's rescue menu

## Make it yours

| What | Where, on the card |
|---|---|
| A picture album | `/roms/tools/RowStack/data/albums/<name>/`, PNGs at 640×480 or 320×240 |
| Loading screens for an album | `/roms/tools/RowStack/data/albums/<name>/loading/` |
| A skin | `/roms/tools/RowStack/skins/` |
| Games | `/roms/<console>/`, listed in that folder's `gamelist.xml` |

Albums live in `data/`, which a deploy never touches.

## Try it on a computer

Needs Python 3 with `PySDL2` and `pysdl2-dll`, the `core/` folder of the game-library tool (point `GAME_LIBRARY_HOME` at the folder that holds it), and a folder of consoles with `gamelist.xml` files.

```bash
pip install PySDL2 pysdl2-dll
mkdir -p scratch
python -X utf8 app.py --root /path/to/roms --data scratch --theme glass --shot frame.png --keys "RIGHT,RIGHT,A"
```

That renders one real frame to `frame.png`. Add or drop keys to walk anywhere. On a machine with no display, set `SDL_VIDEODRIVER=offscreen` and `SDL_RENDER_DRIVER=software`.

## Put it on the console

```bash
python -X utf8 make_deploy.py out/
```

It builds the package and a checksum list. Then follow the deploy section of [SPEC.md](SPEC.md). Two rules matter: unpack **over** the folder, and **never** delete it first, because your data lives inside.

## The Encyclopedia

[`encyclopedia/`](encyclopedia/CLAUDE.md) is a second program for the same handheld: an offline, sourced history of game and home-computing machines, read on the console with no network. Its pictures and films are **heavy files**, kept in Git LFS (git's storage for heavy files).

**Build its package on a machine that has Git LFS installed.** Only there are the films and pictures real files; anywhere else each is a small pointer file, and `make_deploy.py` refuses to pack it. On 30 Nov 2026 that machine is Henrique's PC, not the server.

## New to the R36H?

The [R36H guide](docs/r36h/README.md) takes a console from a blank card to booting into Row Stack: which ArkOS image to download and how to flash it, the screen driver, the second card, adding games, installing Row Stack, reaching the console over SSH, ports, buttons, speed, backups.

## Around the code

| Start with | For |
|---|---|
| [CLAUDE.md](CLAUDE.md) | which page to open when, and the traps |
| [SPEC.md](SPEC.md) | the contract and the live status |
| [DESIGN.md](DESIGN.md) | why it looks the way it does |
| [docs/r36h/](docs/r36h/README.md) | the console itself |
| [docs/](docs/index.md) | facts and rulings |

<p align="center"><sub>Screenshots are real frames rendered on a computer, with made-up games and the built-in wordmark.<br>Console names and pictures belong to their owners.</sub></p>
