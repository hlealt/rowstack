"""The contents of the four rows (Genres, Collections, Consoles, System) as plain data, built from
JSM's `index.json` (`library.build_index` shape: `systems` {folder: {count, ...}}, `games` [records]).
Console order, maker grouping and the genre list are the mockup's (`../design.md` § Decision, the
`genres/genres.md` standard). Tile keys name files in `assets/tiles/<key>.png` made by
`assets/make_tiles.py`. Never reads the card, never writes anything. Python 3.7, stdlib only.
"""
import re
import sys

import labels

MAKERS = ("Nintendo", "Sega", "Sony", "NEC", "SNK", "Atari", "Arcade", "Other consoles",
          "Computers", "PC & Ports")

# (folder, maker, name, year, tile) in the mockup's order: MAKERS order, oldest first inside a maker
CONSOLES = [
    ("nes", "Nintendo", "NES", "1985", "console-nes"),
        ("gameandwatch", "Nintendo", "Game & Watch", "1980", "console-gameandwatch"),
("famicom", "Nintendo", "Famicom", "1983", "console-famicom"),
    ("fds", "Nintendo", "Disk System", "1986", "console-fds"),
    ("gb", "Nintendo", "Game Boy", "1989", "console-gb"),
    ("snes", "Nintendo", "Super Nintendo", "1990", "console-snes"),
    ("sfc", "Nintendo", "Super Famicom", "1990", "console-sfc"),
    ("virtualboy", "Nintendo", "Virtual Boy", "1995", "console-virtualboy"),
    ("n64", "Nintendo", "Nintendo 64", "1996", "console-n64"),
    ("gbc", "Nintendo", "Game Boy Color", "1998", "console-gbc"),
    ("pokemonmini", "Nintendo", "Pokémon mini", "2001", "console-pokemonmini"),
    ("gba", "Nintendo", "Game Boy Advance", "2001", "console-gba"),
    ("sg-1000", "Sega", "SG-1000", "1983", "console-sg-1000"),
    ("mastersystem", "Sega", "Master System", "1985", "console-mastersystem"),
    ("megadrive", "Sega", "Mega Drive", "1988", "console-megadrive"),
    ("gamegear", "Sega", "Game Gear", "1990", "console-gamegear"),
    ("segacd", "Sega", "Sega CD", "1991", "console-segacd"),
    ("sega32x", "Sega", "32X", "1994", "console-sega32x"),
    ("dreamcast", "Sega", "Dreamcast", "1998", "console-dreamcast"),
    ("psx", "Sony", "PlayStation", "1994", "console-psx"),
    ("psp", "Sony", "PSP", "2004", "console-psp"),
    ("pcengine", "NEC", "PC Engine", "1987", "console-pcengine"),
    ("pcenginecd", "NEC", "PC Engine CD", "1988", "console-pcenginecd"),
    ("supergrafx", "NEC", "SuperGrafx", "1989", "console-supergrafx"),
    ("neogeo", "SNK", "Neo Geo", "1990", "console-neogeo"),
    ("neogeocd", "SNK", "Neo Geo CD", "1994", "console-neogeocd"),
    ("ngp", "SNK", "Neo Geo Pocket", "1998", "console-ngp"),
    ("ngpc", "SNK", "NGP Color", "1999", "console-ngpc"),
    ("atari2600", "Atari", "Atari 2600", "1977", "console-atari2600"),
    ("atari5200", "Atari", "Atari 5200", "1982", "console-atari5200"),
    ("atari7800", "Atari", "Atari 7800", "1986", "console-atari7800"),
    ("atarilynx", "Atari", "Lynx", "1989", "console-atarilynx"),
    ("arcade", "Arcade", "Arcade", "", "console-arcade"),
    ("mame2003", "Arcade", "MAME 2003", "", "console-mame2003"),
    ("cps1", "Arcade", "CPS-1", "1988", "console-cps1"),
    ("cps2", "Arcade", "CPS-2", "1993", "console-cps2"),
    ("cps3", "Arcade", "CPS-3", "1996", "console-cps3"),
    ("naomi", "Arcade", "Naomi", "1998", "console-naomi"),
    ("intellivision", "Other consoles", "Intellivision", "1979", "console-intellivision"),
    ("coleco", "Other consoles", "ColecoVision", "1982", "console-coleco"),
    ("vectrex", "Other consoles", "Vectrex", "1982", "console-vectrex"),
    ("wonderswan", "Other consoles", "WonderSwan", "1999", "console-wonderswan"),
    ("wonderswancolor", "Other consoles", "WonderSwan Color", "2000", "console-wonderswancolor"),
    ("msx", "Computers", "MSX", "1983", "console-msx"),
    ("msx2", "Computers", "MSX2", "1985", "console-msx2"),
    ("scummvm", "PC & Ports", "ScummVM", "", "console-scummvm"),
    ("ports", "PC & Ports", "Ports", "", "console-ports"),
]

# the 20 categories of genres/genres.md, in the mockup's row order; a game's `genre` is one of these
GENRES = ("Platformer", "2D shooters", "3D shooters", "Light-gun", "Fighting", "Brawlers",
          "Maze & single-screen", "Explore", "Story adventures", "RPG", "Strategy", "Racing",
          "Sports", "Puzzle", "Simulation", "Board & cards", "Pinball", "Party & quiz",
          "Music & dance", "Compilation & misc")


def slug(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


def count_line(n):
    """"1 game" / "N games", or None when the card has no count (the action cards). The card draws
    this on its own centred line under the descriptor (owner 2026-09-14: "separate # of games in
    another row and centralize all")."""
    if n is None:
        return None
    return "1 game" if n == 1 else "%d games" % n


MAKER_HUE = {
    # Nintendo's own deep red, not the coral it used to be: the delete mark takes the skin's `drop`,
    # which is a coral in most skins, and the two reds sat on top of each other (owner 2026-09-14:
    # "make the delete a different hue of red than Nintendo"). Deeper and purer here, softer there.
    "Nintendo": "#C8102E", "Sega": "#3f7fd6", "Sony": "#8a93a8", "NEC": "#e08a3c",
    "SNK": "#c9a227", "Atari": "#b8563a", "Arcade": "#9b59d0", "Other consoles": "#3fae8c",
    "Computers": "#5aa0b8", "PC & Ports": "#7d8a5a",
}


def maker_of(folder):
    """Which maker a system folder belongs to, for the maker tabs, the L1/R1 maker jump and the
    games page's console badge. Anything not in CONSOLES is "Other consoles", exactly as
    `console_rows` files it. (It also fed the console cards' top stripe until ruling D48,
    2026-09-16, deleted it.)"""
    for key, maker, _name, _year, _tile in CONSOLES:
        if key == folder:
            return maker
    return "Other consoles"


def _tile(key, maker, name, year, tile, count):
    # item 25: the maker is already in the header/tabs, so the card's own line pairs the two facts
    # it still owns - year and count - the same "label · count" shape genre_rows uses ("Genre · N
    # games"); no separate count_line row, one line instead of the old two.
    counts = count_line(count)
    sub = year + " · " + counts if year else counts
    # `label` and `count_line` are the two lines the CARD draws (year dim, count in the tag colour,
    # each centred on its own row); `sub` stays the one joined string every other reader - the
    # games page, the reports - already uses.
    return {"key": key, "maker": maker, "name": name, "sub": sub, "tile": tile, "count": count,
            "label": year, "count_line": counts}


# A system is listed only if it holds at least one PLAYABLE game. A non-zero count is not enough:
# measured on the card 2026-09-14, `easyrpg` reports count=2 for `menu.ldb` (0 bytes, an engine
# file) and `Scan_for_new_games.easyrpg` (484 bytes, a utility stub) - no games at all, yet it
# showed up in Other consoles. No real ROM for any of these machines is under 4 KB (even an Atari
# 2600 cart is 2-4 KB), so a system whose ENTIRE contents are smaller than that holds no games.
# Checked here rather than in library.py: that scanner is shared with JSM and the game-library CLI.
MIN_SYSTEM_BYTES = 4096


def _has_games(entry):
    if not entry or not entry.get("count"):
        return False
    return entry.get("bytes", 0) >= MIN_SYSTEM_BYTES


def console_rows(index, systems=None):
    """One tile per system in the index, CONSOLES order; unknown systems last under Other consoles.
    A system with 0 games is skipped (owner: "atari800 and easyrpg, which have no games") -
    library.py already drops an empty system from index["systems"], but this filter stands on
    its own per the Round 2 contract in case a caller passes an index built another way.

    `systems` is {folder: {count, bytes}} when the caller already holds those numbers - the
    landing screen reads them out of summary.json rather than out of the 8 MB index
    (`library.build_summary`). `index` is then never touched and may be None."""
    if systems is None:
        systems = index["systems"]
    rows = [_tile(folder, maker, name, year, tile, systems[folder]["count"])
            for folder, maker, name, year, tile in CONSOLES if _has_games(systems.get(folder))]
    known = set(c[0] for c in CONSOLES)
    for folder in sorted(systems):
        if folder not in known and _has_games(systems[folder]):
            rows.append(_tile(folder, "Other consoles", labels.system_name(folder), "", None,
                              systems[folder]["count"]))
    return rows


# ---- how a tile file is named -------------------------------------------------------------
# Every stem below is built in this file, so the naming rules live here too - `ui_rows` reads them
# to decide how to draw a tile and `assets/make_tiles.py` to decide how to write one.
#
# A FLAT pictogram is two single-ink masks: `<stem>.png` carries the primary ink and
# `<stem><ACC_SUFFIX>.png` the second, both white-based so one colour-mod per blit paints them in
# whatever the skin names. `console-*` is photographic artwork - 1,200-9,000 colours that a
# multiply would destroy - and that includes the two hand-drawn ones (`console-fds`,
# `console-pokemonmini`), which are flat but not on this two-ink scheme.
#
# EMPTY SINCE 2026-09-14 (owner ruling: the artwork rebuild, `icons/art-direction.md`). The genre,
# collection and section pictures are now full-colour rendered objects drawn to match the console
# artwork, so the SAME reason console art was exempt - a multiply destroys 1,200+ colours - applies
# to all of them. NOTHING is colour-modded any more. ⚠ Putting a prefix back here paints every
# picture under it in one flat skin colour; if a future tile really is a two-ink mask, name that
# prefix here and keep the full-colour ones out.
FLAT_TILE_PREFIXES = ()
ACC_SUFFIX = "__acc"


def is_flat_tile(stem):
    """True when the SKIN chooses this tile's colours; False for console artwork."""
    return bool(stem) and stem.startswith(FLAT_TILE_PREFIXES)


def genre_rows(index, counts=None):
    """One card per genre in GENRES, each with how many games carry it.

    `counts` is {genre: number of games} when the caller already holds the finished numbers - the
    landing screen reads them out of summary.json instead of walking 15,588 records
    (`library.build_summary`, which buckets on the SAME `game.get("genre", "")` expression as the
    loop below). `index` is then never touched and may be None."""
    if counts is None:
        counts = {}
        for game in index["games"]:
            counts[game.get("genre", "")] = counts.get(game.get("genre", ""), 0) + 1
    return [{"key": g, "name": g, "sub": "Genre · %d games" % counts.get(g, 0),
             # no descriptor line: the row is called Genres, so "Genre" on every card said
             # nothing (owner 2026-09-14). The count keeps its own line.
             "count_line": count_line(counts.get(g, 0)),
             "tile": "genre-" + slug(g), "count": counts.get(g, 0)} for g in GENRES]


# The 20 pictures a custom collection can wear, in the order the picker shows them (4 rows of 5).
# Each names `assets/tiles/collection-<key>.png`, drawn by `assets/make_tiles.py`. None of them
# repeats a genre pictogram or one of the three built-in collection marks - the star belongs to
# Favorites, the clock to Last played and the grid to All games (owner 2026-09-14).
# Six were renamed on 2026-09-14 with the artwork rebuild (`icons/subjects.md`), each for a stated
# collision: hourglass -> cassette (an hourglass and Last played's clock are two timepieces),
# gamepad -> sword (a controller badge sat one row from Fighting's arcade stick), alien -> ufo (a
# skull, a ghost and an alien head are three round heads), rocket -> castle (collided with the
# 2D-shooters plane), key -> horseshoe (collided with Explore's dungeon key; drawn as a clover first,
# which the owner rejected 2026-09-14 - it read as a flower), leaf -> sunglasses
# (nobody picked the leaf), paw -> unicorn (owner 2026-09-16: the console's own mascot, and the
# paw was never a manufactured object the way every other mark is).
# (nobody picked the leaf). ⚠ A collection saved against a retired key falls back to the default
# mark - `collection_tile` below - so an existing custom list can silently lose its picture.
COLLECTION_ICONS = ("heart", "trophy", "crown", "flame", "cassette",
                    "sword", "dice", "skull", "ghost", "ufo",
                    "castle", "bomb", "lightning", "gem", "coin",
                    "horseshoe", "robot", "unicorn", "moon", "sunglasses")
# The CHARACTER marks (owner 2026-09-27): 30 classic game characters, at least one per console,
# each in two pictures - `-play` (the character playing a video game) and `-toy` (a painted toy
# figurine of the character in its signature move). They come AFTER the 20 objects, and the picker
# shows the whole list in pages of 20. ⚠ Licensed characters were forbidden for the OBJECT marks
# (`icons/art-direction.md` § 2); this family is the owner's deliberate exception. Record:
# `archives/gaming-records/rowstack-build/character-icons-20260927/_index.md`.
CHARACTERS = ("mario", "link", "samus", "dk", "yoshi", "megaman", "fox", "kirby", "pikachu",
              "wario", "gw", "sonic", "tails", "knuckles", "alexkidd", "ulala", "pacman",
              "invader", "ryu", "terry", "qbert", "bub", "crash", "kratos", "bonk", "pitfall",
              "snake", "mrdo", "guybrush", "doomguy")
CHARACTER_ICONS = tuple("%s-%s" % (c, kind) for c in CHARACTERS for kind in ("play", "toy"))
PICKABLE_ICONS = COLLECTION_ICONS + CHARACTER_ICONS  # everything the picker offers, in order
DEFAULT_COLLECTION_ICON = "custom"


def collection_tile(icon):
    """The tile stem for a collection's icon key; an unknown or missing key is the default mark."""
    return "collection-" + (icon if icon in PICKABLE_ICONS else DEFAULT_COLLECTION_ICON)


COLLECTIONS_HOME_INDEX = 0  # Favorites - the row now OPENS on it; the actions moved to the end


def collection_rows(index, custom_names, icons=None, counts=None, totals=None):
    """Favorites, Last played, All games, each custom collection, then "Manage collections" -
    an ORDINARY card like every other one on this row (owner ruling D49, 2026-09-16).

    Every card carries a picture and two lines - its name and its number of games - exactly like a
    Genres card (owner 2026-09-14: standardise the cards across the rows). The descriptor line the
    three built-ins used to show ("Your starred games", "Newest first", "Every system") is GONE:
    the row is called Collections and the picture already says which one it is.

    `icons` is {collection name: icon key} (the owner's pick, kept in prefs.json); `counts` is
    {collection name: number of games present}, which the caller computes because only it knows
    which of a collection's saved paths still have a game behind them.

    `totals` is (favourites, played, all games) when the caller already holds those three numbers -
    the landing screen reads them out of summary.json rather than making two more passes over the
    records (`library.build_summary`, which counts a favourite and a played game with the SAME two
    expressions as the lines below). `index` is then never touched and may be None."""
    icons = icons or {}
    counts = counts or {}
    if totals is None:
        games = index["games"]
        totals = (sum(1 for g in games if g.get("favorite") in (True, "true")),
                  sum(1 for g in games if g.get("playcount", 0) > 0),
                  len(games))
    favs, played, n_all = totals
    rows = [
        {"key": "favorites", "name": "Favorites", "tile": "collection-favorites",
         "count": favs, "count_line": count_line(favs)},
        {"key": "played", "name": "Last played", "tile": "collection-played",
         "count": played, "count_line": count_line(played)},
        {"key": "all", "name": "All games", "tile": "collection-all",
         "count": n_all, "count_line": count_line(n_all)},
    ]
    for name in custom_names:
        n = counts.get(name)
        rows.append({"key": "custom:" + name, "name": name,
                     "tile": collection_tile(icons.get(name)),
                     "count": n, "count_line": count_line(n)})
    # Manage collections, last, and an ORDINARY card: a picture, a name and a line under it, drawn
    # by `_draw_tile` like every other card on every other row (owner ruling D49, 2026-09-16).
    #
    # It used to be TWO half-height action BUTTONS - "manage" and "new" - flagged `action` and
    # sharing ONE slot, drawn one above the other so both were visible at once (owner 2026-09-14:
    # "put both of them one on top of the other"). That shared slot is exactly what made LEFT and
    # RIGHT move the highlight UP and DOWN on this row alone, and D49 REVERSES the 2026-09-14
    # ruling to end it: one card, standard left/right, and "New collection" became the
    # "Add collection" row INSIDE the menu this card opens (`ui_rows.manage_pick_rows`).
    # "Remove collection" had already stopped being a button of its own on 2026-09-14: removing is
    # a row inside the editor Manage opens, beside renaming and re-picturing.
    #
    # ⚠ `manage` is NOT in COLLECTION_ICONS and MUST NOT be added to it: that tuple is the 20 marks
    # a player can PICK for a list and its length is asserted below. The artwork key is claimed in
    # `icons/icons.py`'s BUILTIN_COLLECTIONS, exactly like `collection-favorites` above, so the
    # stem is written out here rather than going through `collection_tile`.
    rows.append({"key": "manage", "name": "Manage collections", "sub": "Name, picture, remove",
                 "tile": "collection-manage", "count": None})
    return rows


def maker_groups(rows):
    """[(maker, index of its first tile)] in row order, for the maker tabs and the L1/R1 jumps."""
    groups = []
    for i, row in enumerate(rows):
        if not groups or groups[-1][0] != row["maker"]:
            groups.append((row["maker"], i))
    return groups


def entry_tabs(items):
    """[(name, index)] - one tab per entry, same shape as `maker_groups()` so it slots into the
    same tab-strip draw loop unchanged. For Genres, Collections and System, where every entry is
    its own tab (they have no `"maker"` field to group by)."""
    return [(item["name"], i) for i, item in enumerate(items)]


def _selftest():
    index = {
        # `bytes` matters now: a system is listed only if it holds a real ROM (MIN_SYSTEM_BYTES).
        # `easyrpg` is the measured case - count 2, 484 bytes, no games.
        "systems": {"nes": {"count": 3, "bytes": 300000}, "gba": {"count": 2, "bytes": 900000},
                    "zxspectrum": {"count": 1, "bytes": 40000}, "psx": {"count": 4, "bytes": 9000000},
                    "atari800": {"count": 0, "bytes": 0}, "n64": {"count": 0, "bytes": 0},
                    "easyrpg": {"count": 2, "bytes": 484}},
        "games": [
            {"genre": "Platformer", "favorite": "true", "playcount": 2},
            {"genre": "Platformer", "favorite": "", "playcount": 0},
            {"genre": "RPG", "favorite": True, "playcount": 0},
            {"genre": "", "playcount": 1},
        ],
    }
    # 46 since 2026-09-14: Game & Watch was on the card with 53 real games but missing from this
    # table, so it fell into "Other consoles" with no tile art (owner report).
    assert len(GENRES) == 20 and len(CONSOLES) == 47 and len(MAKERS) == 10
    assert len(set(c[4] for c in CONSOLES)) == 47 and len(set(c[0] for c in CONSOLES)) == 47
    assert [c[1] for c in CONSOLES] == sorted((c[1] for c in CONSOLES), key=MAKERS.index)
    assert slug("Maze & single-screen") == "maze-single-screen" and slug("Light-gun") == "light-gun"

    rows = console_rows(index)
    assert [r["key"] for r in rows] == ["nes", "gba", "psx", "zxspectrum"], (
        "easyrpg has a count but no real games - it must not be listed")
    assert "n64" not in [r["key"] for r in rows], "empty known system (n64) must not appear"
    assert "atari800" not in [r["key"] for r in rows], "empty unknown system (atari800) must not appear"
    assert rows[0]["sub"] == "1985 · 3 games" and rows[0]["tile"] == "console-nes" and rows[0]["count"] == 3
    assert rows[3] == {"key": "zxspectrum", "maker": "Other consoles", "name": "ZX Spectrum", "sub": "1 game",
                       "tile": None, "count": 1, "label": "", "count_line": "1 game"}

    # item 23: longest case - long console name + long maker name + a four-digit count
    long_index = {"systems": {"wonderswancolor": {"count": 1234, "bytes": 5000000}}}
    long_rows = console_rows(long_index)
    assert long_rows[0]["maker"] == "Other consoles" and long_rows[0]["name"] == "WonderSwan Color"
    assert long_rows[0]["sub"] == "2000 · 1234 games"
    assert maker_groups(rows) == [("Nintendo", 0), ("Sony", 2), ("Other consoles", 3)]
    assert maker_groups([]) == []

    assert entry_tabs(rows) == [("NES", 0), ("Game Boy Advance", 1), ("PlayStation", 2),
                                ("ZX Spectrum", 3)], "one tab per entry, its own name"
    assert entry_tabs([]) == []

    genres = genre_rows(index)
    assert [g["name"] for g in genres] == list(GENRES)
    assert genres[0]["count"] == 2 and genres[0]["sub"] == "Genre · 2 games" and genres[0]["tile"] == "genre-platformer"
    assert genres[9]["count"] == 1 and genres[16]["count"] == 0

    assert COLLECTIONS_HOME_INDEX == 0

    colls = collection_rows(index, [])
    assert [c["key"] for c in colls] == ["favorites", "played", "all", "manage"]
    assert colls[COLLECTIONS_HOME_INDEX]["key"] == "favorites", "the row opens on Favorites"
    # D49 (2026-09-16): "New collection" is gone from the row - it is the "Add collection" row
    # inside Manage's menu - and Manage itself is an ordinary card, not an action button.
    assert not any(c.get("action") for c in colls), "no card on this row is an action button"
    assert colls[-1]["tile"] == "collection-manage", "Manage collections wears its own picture"
    assert [c["count"] for c in colls[:3]] == [2, 2, 4]
    # a card is a picture, a name and a count - and nothing else (the descriptor line is gone)
    assert all(c.get("tile") and c.get("count_line") and not c.get("label") and not c.get("sub")
               for c in colls[:3]), colls[0]
    colls = collection_rows(index, ["Party", "Kids"], {"Party": "dice"}, {"Party": 7, "Kids": 0})
    assert [c["key"] for c in colls] == ["favorites", "played", "all",
                                         "custom:Party", "custom:Kids", "manage"]
    assert colls[COLLECTIONS_HOME_INDEX]["key"] == "favorites"
    assert colls[3]["tile"] == "collection-dice" and colls[3]["count_line"] == "7 games"
    assert colls[4]["tile"] == "collection-custom", "no icon picked yet -> the default mark"
    assert colls[4]["count_line"] == "0 games", "an empty collection still says so"
    # The landing screen builds these three rows from summary.json's finished numbers instead of
    # from the records (2026-09-15). Same cards, or a card shows a number nothing else agrees with.
    assert console_rows(None, index["systems"]) == console_rows(index)
    assert genre_rows(None, {"Platformer": 2, "RPG": 1, "": 1}) == genre_rows(index)
    assert collection_rows(None, ["Party", "Kids"], {"Party": "dice"}, {"Party": 7, "Kids": 0},
                           (2, 2, 4)) == colls
    assert collection_tile("nope") == "collection-custom", "an icon this build lost falls back"
    assert collection_tile("moon") == "collection-moon"
    assert len(COLLECTION_ICONS) == 20 and len(set(COLLECTION_ICONS)) == 20
    assert DEFAULT_COLLECTION_ICON not in COLLECTION_ICONS, "the fallback is not itself pickable"
    assert len(CHARACTER_ICONS) == 60 and len(set(PICKABLE_ICONS)) == 80
    assert DEFAULT_COLLECTION_ICON not in PICKABLE_ICONS
    assert collection_tile("mario-play") == "collection-mario-play"
    assert all("ghost" not in c for c in colls)
    print("rows selftest OK")
    return True


if __name__ == "__main__":
    sys.exit(0 if _selftest() else 1)
