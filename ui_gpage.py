"""Row Stack's games page (SPEC.md `gpage`/`gfilters`/`gsort`): one title list + one detail pane
(picture, metadata, tag/collections, description) replacing JSM's separate list/detail/filter/sort
screens (decision 1). `GamesPageMixin` needs the App's state/stack, `visible_games` callers already
expect (`shown_games`, `gpage_surprise`), the drawing helpers (`ThemeMixin`), `marks`, `franchises`,
`app_dir`, `game_collections`/`cycle_tag`/`enter_popup`/`enter_text`/`launch`/`go_back` (`PopupsMixin`/App). Never
touches JSM (`../../game-manager/jsm/`) or a console/SD card. Python 3.7.5, stdlib + sdl2 only.
"""
import ctypes
import functools
import json
import os
import random
import re

import sdl2
import sdl2.sdlimage as simg

import es_collections
import franchises
import labels
import library
import rows
from ui_theme import (C, DETAIL_LINE_H, FONT, FOOTER_Y0, HEADER_Y1, HEIGHT, MARGIN_R, ROWS_Y0, SIZE_ROW, SIZE_SMALL,
                      theme_ground as THEME_GROUND,
                      SKIN_SET, TAG_ICONS, WIDTH, ink_on, visible_window, wrap_pixels)

# ---- look: two colours this screen adds beyond ui_theme.C (owner ruling, design.md § Games page) ---
TEAL = (95, 211, 198, 255)  # collections line ("bookmark glyph + name in teal")

# Fallback glyph per metadata line, used only when its icon PNG (assets/icons/<name>.png, item 8)
# is missing — each verified present in DejaVuSans and none a JSM tag glyph (✗ ⚠ ↻ ▣ ¶ ◆).
GLYPH_GRADE, GLYPH_GENRE, GLYPH_YEAR = "★", "⚑", "▤"
GLYPH_PLAYERS, GLYPH_SIZE, GLYPH_LASTPLAYED = "♟", "▨", "▶"
GLYPH_TYPE = "✎"
GLYPH_COLLECTION = "◉"  # collections line's own glyph, teal — distinct from the six above
ICON_SIZE = 16
ICON_GAP = 4  # px between an icon and its text

# ---- layout (below JSM's header; DESIGN.md 8px rhythm) ----------------------
LIST_X0, LIST_X1 = 10, 186
LIST_ROW_H = 20
LIST_ROWS_VISIBLE = 20   # 48 + 20*20 = 448, inside the content area above the status strip
DETAIL_X0 = 196
DETAIL_X1 = MARGIN_R
DETAIL_TITLE_Y = ROWS_Y0
# Item 6: the title is ONE line always (shrink, never wrap) — the line a 2-line title used to take
# is handed to the picture instead, grown at the same 4:3 aspect (288x216 -> 320x240); the picture's
# bottom edge (and so GPAGE_DESC_Y below) lands exactly where it did before.
GPAGE_TITLE_GAIN = 24
GPAGE_PIC_Y = 98 - GPAGE_TITLE_GAIN
GPAGE_PIC_H = 216 + GPAGE_TITLE_GAIN
GPAGE_PIC_W = GPAGE_PIC_H * 4 // 3
GPAGE_DESC_Y = GPAGE_PIC_Y + GPAGE_PIC_H + 10
# The two grounds of the games page: the list sits in a recessed panel, the detail in a raised one
# (owner 2026-09-14). Both stop short of the screen edge and of each other, and the whole pair sits
# between the header and the bottom status strip.
PANEL_Y = ROWS_Y0 - 6
PANEL_H = FOOTER_Y0 - 4 - PANEL_Y
PANEL_LIST_X, PANEL_LIST_W = 4, 182
PANEL_DETAIL_X, PANEL_DETAIL_W = 190, 640 - 190 - 6

GSHEET_X0, GSHEET_X1 = 300, 624
GSHEET_ROW_H = 38
GFILTEROPTS_ROWS_VISIBLE = 8  # item 9: windowed, a console filter can carry 50+ options
# The filters sheet windows too: ten filters (nine until Type, 2026-10-06) plus "Clear filters" would be 436px of panel and
# only 434px exist below the header, so the last row fell off the bottom of the screen (found
# when Played was added, 2026-09-16). Eight FILTER rows scroll; "Clear filters" is pinned under
# them and always drawn, so the sheet stays exactly as tall as it has always been.
GFILTERS_ROWS_VISIBLE = 8


# ---- pure helpers (covered by --selftest, no SDL needed) -------------------

def players_max(players):
    """The bigger number in a `players` string ("1-2" -> 2, "2" -> 2, "" -> None)."""
    if not players:
        return None
    nums = [int(p) for p in re.split(r"[-–]", players) if p.strip().isdigit()]
    return max(nums) if nums else None


def year_decade(year):
    """`"1992"` -> `"1990s"`; None when `year` is missing or not a number."""
    try:
        y = int(year)
    except (TypeError, ValueError):
        return None
    return "%ds" % (y - y % 10)


def format_lastplayed_short(raw):
    """`YYYYMMDDTHHMMSS` (gamelist.xml's lastplayed) -> `dd/mm/yy`; "" when absent/too short."""
    if not raw or len(raw) < 8:
        return ""
    return "%s/%s/%s" % (raw[6:8], raw[4:6], raw[2:4])


def row_ink(active, base):
    """Text colour for a highlighted row: the ink that contrasts with whatever the skin draws for
    the `row` surface — the fg-or-bg pick `ui_theme`'s own
    selftest actually verifies at >= 4.5:1 against a highlighted `accent` fill (never a bare `fg`:
    on a light-accent theme like `sober`, fg-on-accent is 1.54:1) — while the row is highlighted,
    else `base` (the token that was already reading fine off the highlight)."""
    return ink_on(THEME_GROUND("row")) if active else base


def scrollbar_thumb(top, visible, total, track_h, min_h=12):
    """Thumb (height, y-offset-in-track) or None when everything fits — ui_gpage's own copy of
    app.py's helper (that module imports THIS one, so the reverse import would be circular)."""
    if total <= visible or total <= 0:
        return None
    thumb_h = max(min_h, int(track_h * visible / float(total)))
    span = track_h - thumb_h
    denom = max(1, total - visible)
    thumb_y = int(span * (top / float(denom)))
    return thumb_h, thumb_y


def gpage_metadata_lines(game):
    """[(icon_name, glyph, text)] in the fixed order: grade, genre, year, players, size, last played
    (only when the game has one), game type LAST (only when the game has one: a commercial release
    shows no line - owner 2026-10-07) — design.md § Games page. `icon_name` selects the item-8 PNG
    (assets/icons/<icon_name>.png); `glyph` is the fallback drawn when that PNG is missing. Ratings
    are base 10 (item 7): show `2.0`, never `2.0/10`."""
    rating = game.get("rating")
    players = game.get("players")
    lines = [
        ("grade", GLYPH_GRADE, "%.1f" % (rating * 10) if rating is not None else "-"),
        ("genre", GLYPH_GENRE, game.get("genre") or "-"),
        ("year", GLYPH_YEAR, game.get("year") or "-"),
        ("players", GLYPH_PLAYERS, players.replace("-", "–") if players else "-"),
        ("size", GLYPH_SIZE, library.human_bytes(game.get("bytes") or 0)),
    ]
    lastplayed = format_lastplayed_short(game.get("lastplayed"))
    if lastplayed:
        lines.append(("played", GLYPH_LASTPLAYED, lastplayed))
    gametype = game.get("gametype")
    if gametype:
        lines.append(("type", GLYPH_TYPE, dict(library.GAME_TYPES)[gametype]))
    return lines


# -- filters: (key, label, options_fn(self, base_games), test_fn(self, game, value)) ---------------

def search_value(typed):
    """The keyboard's typed text as the Search filter's value: trimmed, "Any" (no filter) when empty."""
    return typed.strip() or "Any"


def _opts_search(self, games):
    """Search has no list of options: its value is typed (A on the row opens the keyboard,
    `handle_gfilters`), so ←/→ and the options popup only ever offer "Any"."""
    return ["Any"]


@functools.lru_cache(maxsize=64)
def _search_needle(value):
    return franchises.normalize(value).strip()


def _test_search(self, game, value):
    """The game's name CONTAINS the typed text - any part of a word, accents, case and
    punctuation ignored ("son" keeps "Sonic Wings", "pokem" keeps "Pokémon Red"; owner ask
    2026-11-08). Same `franchises.normalize` the franchise matcher uses, never a second one."""
    return _search_needle(value) in _search_name(self, game)


def _search_name(self, game):
    """`game`'s normalized name, cached for the games list on screen (`games_gen`) - the live
    count re-runs the filter on every typed letter, and normalizing every name each time costs
    ~55 ms per 16k names on the PC (est. ~550 ms on the device) on All games.
    ponytail: one dict per opened list, filled on its first search (that first pass still pays the
    full normalize once); upgrade path if it shows on the device: fill it behind the busy picture
    when the list opens, or keep the normalized name in the index record."""
    gen = self.state.get("games_gen")
    if getattr(self, "_search_names_gen", None) != gen or not hasattr(self, "_search_names"):
        self._search_names, self._search_names_gen = {}, gen
    gid = game["id"]
    name = self._search_names.get(gid)
    if name is None:
        name = self._search_names[gid] = franchises.normalize(game.get("name"))
    return name


def _opts_collection(self, games):
    names = sorted(es_collections.current(self.app_dir).keys(), key=lambda n: n.casefold())
    return ["Any", "Favorites", "Last played"] + names


def _test_collection(self, game, value):
    if value == "Favorites":
        return bool(game.get("favorite"))
    if value == "Last played":
        return bool(game.get("lastplayed"))
    return value in self.game_collections(game)


def _opts_console(self, games):
    return ["Any"] + sorted(set(g["system"] for g in games if g.get("system")))


def _test_console(self, game, value):
    return game.get("system") == value


def _opts_genre(self, games):
    return ["Any"] + sorted(set(g["genre"] for g in games if g.get("genre")))


def _test_genre(self, game, value):
    return (game.get("genre") or "") == value


def _opts_franchise(self, games):
    if self._franchises is None:
        # first open only: app.py's `franchises` property builds the catalog lazily on this
        # access and never again (self._franchises is cached from then on)
        self.draw_busy("Loading franchises…")
    ids = set(g["id"] for g in games)
    return ["Any"] + sorted(name for name, members in self.franchises.items() if members & ids)


def _test_franchise(self, game, value):
    return game["id"] in self.franchises.get(value, set())


def _opts_tag(self, games):
    return ["Any", "All tags"] + list(library.TAGS)


def _test_tag(self, game, value):
    tags = library.game_tags(self.marks, game["id"])
    return bool(tags) if value == "All tags" else value in tags


def _opts_played(self, games):
    return ["Any", "Yes", "No"]


def _test_played(self, game, value):
    """Have I played this game at all - yes or no, never when (owner ask 2026-09-16). "Played"
    is `playcount > 0`, the SAME contract `library.system_aggregates` states and `app.py` reads,
    not a second definition of it; `lastplayed` (the date) is deliberately not consulted. A
    missing or non-numeric playcount counts as not played rather than raising, the way
    `rating_stars` treats a malformed rating."""
    played = _playcount_num(game) > 0
    return played if value == "Yes" else not played


def _opts_gametype(self, games):
    return ["Any"] + [label for _value, label in library.GAME_TYPES]


def _test_gametype(self, game, value):
    """Is this game of the picked TYPE - the library's own value, one per game, read from the
    row's `<gametype>` tag by `library._parse_gamelist` (`library.GAME_TYPES` is the list and
    its labels). A game without the tag, or an index record from before the field existed, is
    a Commercial release."""
    return dict((label, v) for v, label in library.GAME_TYPES)[value] == (game.get("gametype") or "")


def _opts_players(self, games):
    return ["Any", "1 only", "2+", "3+", "4+"]


def _test_players(self, game, value):
    pmax = players_max(game.get("players"))
    if pmax is None:
        return False
    return pmax == 1 if value == "1 only" else pmax >= int(value[0])


def rating_stars(game):
    """A game's rating as 0-5 stars, or None when it has never been rated. The scraper stores it
    as a 0.0-1.0 float in the gamelist, which `library.py` reads into the index."""
    r = game.get("rating")
    if r is None:
        return None
    try:
        return max(0, min(5, int(round(float(r) * 5))))
    except (TypeError, ValueError):
        return None


def _opts_rating(self, games):
    return ["Any", "5 stars", "4+ stars", "3+ stars", "2+ stars", "Unrated"]


def _test_rating(self, game, value):
    stars = rating_stars(game)
    if value == "Unrated":
        return stars is None
    if stars is None:
        return False
    return stars == 5 if value == "5 stars" else stars >= int(value[0])


def _opts_released(self, games):
    return ["Any", "1970s", "1980s", "1990s", "2000s", "2010s"]


def _test_released(self, game, value):
    return year_decade(game.get("year")) == value


FILTERS = (
    ("search", "Search", _opts_search, _test_search),
    ("collection", "Collection", _opts_collection, _test_collection),
    ("console", "Console", _opts_console, _test_console),
    ("genre", "Genre", _opts_genre, _test_genre),
    ("franchise", "Franchise", _opts_franchise, _test_franchise),
    ("tag", "Tag", _opts_tag, _test_tag),
    ("played", "Played", _opts_played, _test_played),
    ("gametype", "Type", _opts_gametype, _test_gametype),
    ("rating", "Rating", _opts_rating, _test_rating),
    ("players", "Players", _opts_players, _test_players),
    ("released", "Released", _opts_released, _test_released),
)


def filter_games(self, games, gfilter):
    """`games` kept by every filter in `gfilter` that is not "Any" - THE filter pass: the games
    page (`visible_games`) and the keyboard's live Search count (`search_count`) both run it."""
    for fkey, _label, _opts, test in FILTERS:
        value = gfilter.get(fkey, "Any")
        if value != "Any":
            games = [g for g in games if test(self, g, value)]
    return games

# -- sorts: key -> sort key fn; SORTS keeps the UI order + labels ------------------------------------


def _year_num(g):
    try:
        return int(g.get("year"))
    except (TypeError, ValueError):
        return None


def _lastplayed_num(g):
    digits = "".join(ch for ch in (g.get("lastplayed") or "") if ch.isdigit())
    return int(digits) if digits else None


def _playcount_num(g):
    try:
        return int(g.get("playcount") or 0)
    except (TypeError, ValueError):
        return 0


_SORT_KEYS = {
    "az": lambda g: ((g.get("name") or "").casefold(), g.get("id") or ""),
    "newest": lambda g: (0 if _year_num(g) is not None else 1, -(_year_num(g) or 0),
                         (g.get("name") or "").casefold()),
    "added": lambda g: (-(g.get("mtime") or 0), (g.get("name") or "").casefold()),
    "played": lambda g: (0 if _lastplayed_num(g) is not None else 1, -(_lastplayed_num(g) or 0),
                         (g.get("name") or "").casefold()),
    "playcount": lambda g: (-_playcount_num(g), (g.get("name") or "").casefold()),
    # Sort by the exact rating shown on the page; stars are only for the rating filter.
    # An unrated game follows every rated game, including a genuine zero.
    "rating": lambda g: (0 if g.get("rating") is not None else 1, -(g.get("rating") or 0),
                         (g.get("name") or "").casefold()),
    # biggest first - the reason to sort by size is to find what is eating the card (owner ask
    # 2026-09-14). `bytes` is the ROM's size on disk, put there by library.py's scan.
    "size": lambda g: (-(g.get("bytes") or 0), (g.get("name") or "").casefold()),
}

SORTS = (("az", "A–Z"), ("newest", "Newest"), ("added", "Recently added"),
         ("played", "Last played"), ("playcount", "Most played"),
         ("rating", "Rating"), ("size", "Biggest"))


def sort_gpage(games, sort_key):
    return sorted(games, key=_SORT_KEYS[sort_key])


def gpage_group(game, sort_key):
    """The L1/R1 jump group: first-letter for A-Z, year for Newest, one shared group (-> +/-10
    jumps) for the others — ported from the mockup's `gamesJump` grouping."""
    if sort_key == "az":
        ch = ((game.get("name") or "")[:1]).upper()
        return ch if "A" <= ch <= "Z" else "#"
    if sort_key == "newest":
        return str(game.get("year") or "")
    return None


def jump_index(groups, idx, direction):
    """Next/previous group's start index, or a +/-10 wrap when every entry shares one group —
    ported from the mockup's `gamesJump` (design.md, L1/R1)."""
    n = len(groups)
    if n == 0:
        return idx
    if all(g == groups[0] for g in groups):
        return (idx + direction * 10) % n
    starts = [i for i in range(n) if i == 0 or groups[i - 1] != groups[i]]
    k = len([s for s in starts if s <= idx]) - 1
    if direction > 0:
        k = (k + 1) % len(starts)
    else:
        k = k if idx > starts[k] else (k - 1) % len(starts)
    return starts[k]


def apply_fav_top(games, fav_top):
    """Favourites first, stable within their own sorted order (design.md: works WITH any sort)."""
    if not fav_top:
        return games
    return sorted(games, key=lambda g: 0 if g.get("favorite") else 1)


# ---- SDL-backed mixin -------------------------------------------------------


def _rgba(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


MAKER_HUE = dict((k, _rgba(v)) for k, v in rows.MAKER_HUE.items())

class GamesPageMixin(object):
    def open_gpage(self, games, title, lock):
        st = self.state
        st["stack"].append(dict(st))
        self._list_gen += 1
        st["games_gen"] = self._list_gen
        st["screen"] = "gpage"
        st["games_list"] = games
        st["games_title"] = title
        st["lock"] = lock
        st["gfilter"] = dict((f[0], "Any") for f in FILTERS)
        st["gsort"] = "played" if lock == {"collection": "Last played"} else "az"
        st["fav_top"] = False
        st["desc_scroll"] = 0
        st["cursor"]["gpage"] = 0

    def visible_games(self):
        """Filtered + sorted `games_list`, cached until the list, filters, sort, favourites-on-top,
        tags (`_marks_version`) or collections/favourites (`_coll_version`) change."""
        st = self.state
        key = (st.get("games_gen"), json.dumps(st["gfilter"], sort_keys=True), st["gsort"], st["fav_top"],
               self._marks_version, self._coll_version)
        if key != getattr(self, "_gpage_key", None):
            games = filter_games(self, st["games_list"], st["gfilter"])
            games = apply_fav_top(sort_gpage(games, st["gsort"]), st["fav_top"])
            self._gpage_cache, self._gpage_key = games, key
        return self._gpage_cache

    def search_count(self, typed):
        """How many games of the list under the keyboard every current filter keeps with `typed`
        as the Search value - the live count while typing (owner ask 2026-11-08). The keyboard is
        pushed over the Filters sheet, so `games_list` and `gfilter` are on its state snapshot.
        Cached like `visible_games`, so a redraw of the same text does not recount."""
        st = self.state
        gfilter = dict(st["gfilter"], search=search_value(typed))
        key = (st.get("games_gen"), json.dumps(gfilter, sort_keys=True), self._marks_version,
               self._coll_version)
        if key != getattr(self, "_search_count_key", None):
            self._search_count = len(filter_games(self, st["games_list"], gfilter))
            self._search_count_key = key
        return self._search_count

    def gfilter_options(self, row):
        """`row`'s option list for the games list on screen, computed ONCE per list and per
        change of tags or collections, not per key press or per drawn frame. Every Filters
        screen (the sheet's ←/→, the options popup's open, moves and draw) reads it here: the
        popup redraws at up to ~60 fps, and `_opts_franchise` on All games rebuilds the set of
        ~16k ids and intersects 254 franchise sets on each call (owner: "navigating through
        franchises takes a while", 2026-11-08). Keyed like `visible_games`, plus the franchise
        map's identity, which `App.load()` renews."""
        st = self.state
        fkey, _label, opts_fn, _test = row
        key = (fkey, st.get("games_gen"), self._marks_version, self._coll_version,
               id(getattr(self, "_franchises", None)))
        cache = getattr(self, "_gfilter_opts", None)
        if cache is None or cache[0] != key:
            cache = self._gfilter_opts = (key, opts_fn(self, st["games_list"]))
        return cache[1]

    def gfilters_rows(self):
        lock_keys = set(self.state["lock"].keys())
        return [f for f in FILTERS if f[0] not in lock_keys]

    def gpage_desc_lines(self, game):
        """Word-wrapped description lines for `game`, cached on (game id, wrap width, font path) -
        `wrap_pixels` re-runs `textwrap.wrap` up to 14 times and measures every line each pass
        (out/perf-frame.md), for a description that is fixed until the cursor moves to another
        game, the wrap width changes, or a skin swaps the typeface. One slot, like
        `visible_games`' own cache above: only the currently-displayed game's lines are ever
        needed, and `desc_scroll` just slices whatever this returns, unchanged."""
        key = (game.get("id"), DETAIL_X1 - DETAIL_X0, FONT["path"])
        if key != getattr(self, "_desc_lines_key", None):
            desc = library.game_desc(self.app_dir, game)
            self._desc_lines_cache = wrap_pixels(desc, DETAIL_X1 - DETAIL_X0,
                                                 lambda l: self.measure(l, SIZE_SMALL))
            self._desc_lines_key = key
        return self._desc_lines_cache

    def gpage_desc_visible(self):
        return max(1, (FOOTER_Y0 - 8 - GPAGE_DESC_Y) // DETAIL_LINE_H)

    def wrap_cursor(self, key, delta, count):
        st = self.state
        st["cursor"][key] = 0 if count <= 0 else (st["cursor"][key] + delta) % count

    def gpage_surprise(self):
        """The manager calls this from `handle()` on Start when `screen == "gpage"` — App's own
        `surprise()` (JSM's detail-screen version) is unrelated and stays as is."""
        games = self.visible_games()
        if not games:
            self.set_notice("Nothing to pick from: change the filter")
            return
        self.state["cursor"]["gpage"] = games.index(random.choice(games))
        self.state["desc_scroll"] = 0

    # -- buttons --
    def handle_gpage(self, name):
        st = self.state
        games = self.visible_games()
        c = min(st["cursor"]["gpage"], max(0, len(games) - 1))
        if name == "UP":
            self.wrap_cursor("gpage", -1, len(games))
            st["desc_scroll"] = 0
        elif name == "DOWN":
            self.wrap_cursor("gpage", 1, len(games))
            st["desc_scroll"] = 0
        elif name == "LEFT":
            st["desc_scroll"] = max(0, st["desc_scroll"] - 1)
        elif name == "RIGHT" and games:
            max_scroll = max(0, len(self.gpage_desc_lines(games[c])) - self.gpage_desc_visible())
            st["desc_scroll"] = min(max_scroll, st["desc_scroll"] + 1)
        elif name in ("L1", "R1") and games:
            groups = [gpage_group(g, st["gsort"]) for g in games]
            st["cursor"]["gpage"] = jump_index(groups, c, -1 if name == "L1" else 1)
            st["desc_scroll"] = 0
        elif name == "Y":
            st["stack"].append(dict(st))
            st["cursor"]["gfilters"] = 0
            st["screen"] = "gfilters"
        elif name == "X":
            st["stack"].append(dict(st))
            keys = [k for k, _label in SORTS]
            st["cursor"]["gsort"] = keys.index(st["gsort"]) if st["gsort"] in keys else 0
            st["screen"] = "gsort"
        elif name == "L2" and games:
            self.cycle_tag(games[c])
        elif name == "R2" and games:
            self.enter_popup("colls", games[c])
        elif name == "A" and games:
            self.launch(games[c])
        elif name == "B":
            self.go_back()

    def handle_gfilters(self, name):
        st = self.state
        rows = self.gfilters_rows()
        n = len(rows) + 1  # + "Clear filters"
        c = st["cursor"]["gfilters"]
        if name == "UP":
            st["cursor"]["gfilters"] = (c - 1) % n
        elif name == "DOWN":
            st["cursor"]["gfilters"] = (c + 1) % n
        elif name in ("LEFT", "RIGHT") and c < len(rows):
            fkey = rows[c][0]
            opts = self.gfilter_options(rows[c])
            cur = st["gfilter"].get(fkey, "Any")
            i = opts.index(cur) if cur in opts else 0
            st["gfilter"][fkey] = opts[(i + (1 if name == "RIGHT" else -1)) % len(opts)]
            st["cursor"]["gpage"] = 0
            st["desc_scroll"] = 0
        elif name == "A" and c < len(rows) and rows[c][0] == "search":
            value = st["gfilter"].get("search", "Any")
            self.enter_text("search", "" if value == "Any" else value)
        elif name == "A" and c < len(rows):
            self.open_gfilteropts(rows[c])
        elif name == "A" and c == len(rows):
            for fkey, _label, _opts, _test in FILTERS:
                st["gfilter"][fkey] = "Any"
            st["cursor"]["gpage"] = 0
            st["desc_scroll"] = 0
        elif name in ("Y", "B"):
            self.go_back()

    def open_gfilteropts(self, row):
        """Item 9: A on a filter row opens a popup listing every option for it (←/→ on the sheet
        still just cycles the value in place, unchanged above)."""
        st = self.state
        fkey = row[0]
        opts = self.gfilter_options(row)
        cur = st["gfilter"].get(fkey, "Any")
        st["stack"].append(dict(st))
        st["gfilteropts_key"] = fkey
        st["cursor"]["gfilteropts"] = opts.index(cur) if cur in opts else 0
        st["screen"] = "gfilteropts"

    def gfilteropts_row(self):
        fkey = self.state["gfilteropts_key"]
        return next(f for f in FILTERS if f[0] == fkey)

    def handle_gfilteropts(self, name):
        st = self.state
        opts = self.gfilter_options(self.gfilteropts_row())
        if name == "UP":
            self.wrap_cursor("gfilteropts", -1, len(opts))
        elif name == "DOWN":
            self.wrap_cursor("gfilteropts", 1, len(opts))
        elif name in ("L1", "R1") and opts:
            # a page at a time, clamped at the ends - Franchise offers ~250 options on All games
            # (owner 2026-11-08: one row per press "takes a while"); same shoulder buttons that
            # page the picture picker and jump the games list
            c = st["cursor"]["gfilteropts"] + (GFILTEROPTS_ROWS_VISIBLE if name == "R1" else -GFILTEROPTS_ROWS_VISIBLE)
            st["cursor"]["gfilteropts"] = max(0, min(len(opts) - 1, c))
        elif name == "A" and opts:
            fkey = st["gfilteropts_key"]
            st["gfilter"][fkey] = opts[st["cursor"]["gfilteropts"]]
            st["cursor"]["gpage"] = 0
            st["desc_scroll"] = 0
            self.go_back()
        elif name == "B":
            self.go_back()

    def handle_gsort(self, name):
        st = self.state
        rows = list(SORTS) + [("fav_top", None)]
        n = len(rows)
        c = st["cursor"]["gsort"]
        if name == "UP":
            st["cursor"]["gsort"] = (c - 1) % n
        elif name == "DOWN":
            st["cursor"]["gsort"] = (c + 1) % n
        elif name == "A":
            key = rows[c][0]
            if key == "fav_top":
                st["fav_top"] = not st["fav_top"]
            else:
                st["gsort"] = key
                st["cursor"]["gpage"] = 0
                st["desc_scroll"] = 0
                self.go_back()
        elif name in ("X", "B"):
            self.go_back()

    # -- metadata icons (item 8): loaded once, tinted muted, freed by the manager's quit_sdl --
    def icon_texture(self, name):
        if not getattr(self, "_icon_tex", None):
            self._icon_tex = {}
        if name in self._icon_tex:
            return self._icon_tex[name]
        path = os.path.join(getattr(self, "asset_dir", self.app_dir), "assets", "icons", name + ".png")
        tex = simg.IMG_LoadTexture(self.renderer.sdlrenderer, path.encode("utf-8")) if os.path.isfile(path) else None
        self._icon_tex[name] = tex
        return tex

    def free_icons(self):
        """⚠ the manager's quit_sdl must call this (app.py, not owned here) before SDL_Quit — same
        rule as ui_rows.free_tiles: a texture left for the garbage collector after SDL_Quit crashes."""
        for tex in (getattr(self, "_icon_tex", None) or {}).values():
            if tex:
                sdl2.SDL_DestroyTexture(tex)
        self._icon_tex = {}

    # -- drawing --
    def draw_gsheet(self, title, right_text, h):
        """A sheet pinned to the right (design.md, mockup `.sheet`) — a scrim over the page (below
        the header, which stays lit), then the SAME panel every modal draws, at a fixed x rather
        than centred. It carried its own copy of that panel until 2026-09-14, which is why it was
        the one panel in the app that ignored the skin."""
        x0, w = GSHEET_X0, GSHEET_X1 - GSHEET_X0
        self.fill(0, HEADER_Y1, WIDTH, HEIGHT - HEADER_Y1, C["scrim"])
        return self.draw_panel_at(x0, HEADER_Y1 + 6, w, h, title, right_text)

    def gsheet_row(self, x, y, w, active, label, value_text):
        if active:
            self.surface("row", x, y, w, GSHEET_ROW_H)
            rad = self.role_shape("row")[0]
            self.rounded_rect(x, y, 4, GSHEET_ROW_H, C["outline"], radius=(rad[0], 0, 0, rad[3]))
        self.draw_text(label, x + 12, y + 10, SIZE_ROW, row_ink(active, C["fg"]))
        if value_text:
            self.draw_right(self.clip_text(value_text, SIZE_ROW, w // 2), x + w - 12, y + 10, SIZE_ROW,
                            row_ink(active, C["tag"]))

    def draw_gpage(self, dim=False):
        st = self.state
        games = self.visible_games()
        c = min(st["cursor"]["gpage"], max(0, len(games) - 1))
        n_active = sum(1 for v in st["gfilter"].values() if v != "Any")
        title = "%s  ▼%d" % (st["games_title"], n_active) if n_active else st["games_title"]
        sort_label = dict(SORTS)[st["gsort"]]
        right = "%d games · %s%s" % (len(games), "★ " if st["fav_top"] else "", sort_label)
        self.header(title, "" if dim else right)

        # The list and the detail are two different GROUNDS, not one field with a line down it
        # (owner 2026-09-14: "I like the idea of the texture better than the idea of the line").
        # Recessed on the left, raised on the right - drawn through the skin's own surface
        # recipes, so Phosphor rings them, Glass bevels them, Candy rounds them, and a skin that
        # says nothing still separates them by ground colour alone.
        self.surface("inset", PANEL_LIST_X, PANEL_Y, PANEL_LIST_W, PANEL_H)
        self.surface("raised", PANEL_DETAIL_X, PANEL_Y, PANEL_DETAIL_W, PANEL_H)
        self.fill(PANEL_DETAIL_X - 2, PANEL_Y, 1, PANEL_H, C["line"])   # the seam, one pixel

        top, bottom = visible_window(c, len(games), LIST_ROWS_VISIBLE)
        y = ROWS_Y0
        for i in range(top, bottom):
            g = games[i]
            on = (i == c) and not dim
            if on:
                # the skin's own selected surface, like every other highlighted row in the app -
                # it was a flat tag-coloured bar that no look could touch (owner 2026-09-14)
                self.surface("selected", LIST_X0 - 2, y, LIST_X1 - LIST_X0 + 4, LIST_ROW_H)
            color = (ink_on(self.surface_ground("selected")) if on
                     else (C["muted"] if dim else C["list_ink"]))
            tx = LIST_X0
            # A tagged game is flagged HERE, in front of its name, where the eye scans - not by
            # shouting in the detail column after you have landed on it (owner 2026-09-14).
            row_tags = library.game_tags(self.marks, g["id"])
            if row_tags:
                tag_col = C["muted"] if dim else C[TAG_ICONS[row_tags[0]][1]]
                tx += (self.draw_x_mark(tx, y + 6, tag_col) if row_tags[0] == "delete"
                       else self.draw_eye_mark(tx, y + 8, tag_col))
            if g.get("favorite"):
                tx += self.draw_star_mark(tx, y + 6, color)
            self.draw_text(self.clip_text(g.get("name") or "", SIZE_SMALL, LIST_X1 - tx - 4),
                           tx, y + 2, SIZE_SMALL, color)
            y += LIST_ROW_H
        if not games:
            self.draw_text("No games match. Y to change filters.", LIST_X0, ROWS_Y0 + 10, SIZE_SMALL, C["muted"])
        else:
            self.draw_gpage_detail(games[c], dim)

    def draw_system_badge(self, x, y, max_w, system, dim=False):
        """The console a game belongs to, drawn as a filled box, and the y to carry on from. The
        fill is the MAKER's hue so the eye learns Nintendo-red / Sega-blue, and the text takes
        whichever ink contrasts with it. Since ruling D48 (2026-09-16) deleted the console cards'
        top stripe, this badge and the maker tabs are the ONLY places those hues still show."""
        if not system:
            return y
        # ONE line, always (owner 2026-09-14): the short name where a system has one, the full name
        # where it fits anyway. The column beside the picture is about 85px wide.
        name = labels.short_system_name(system)
        if self.measure(name, SIZE_SMALL) > max_w - 16:
            name = self.clip_text(name, SIZE_SMALL, max_w - 16)
        ground = C["line"] if dim else MAKER_HUE.get(rows.maker_of(system), C["accent"])
        w = min(max_w, self.measure(name, SIZE_SMALL) + 16)
        self.rounded_rect(x, y, w, 20, ground, radius=self.role_shape("row")[0])
        self.draw_text(name, x + 8, y + 1, SIZE_SMALL, C["muted"] if dim else ink_on(ground))
        return y + 26

    def draw_tag_badge(self, x, y, max_w, tag, dim=False):
        """What this game is marked as, as a filled badge the same size as the console one beside
        it. The LIST carries the loud version - a mark in front of the name. Returns the next y."""
        _glyph, color_key = TAG_ICONS.get(tag, ("", "muted"))
        ground = C["line"] if dim else C[color_key]
        w = min(max_w, self.measure(tag, SIZE_SMALL) + 16)
        self.rounded_rect(x, y, w, 20, ground, radius=self.role_shape("row")[0])
        self.draw_text(self.clip_text(tag, SIZE_SMALL, w - 12), x + 8, y + 1, SIZE_SMALL,
                       C["muted"] if dim else ink_on(ground))
        return y + 26

    def draw_gpage_detail(self, game, dim):
        title_color = C["muted"] if dim else C["fg"]
        title_x = DETAIL_X0
        if game.get("favorite"):
            title_x += self.draw_star_mark(DETAIL_X0, DETAIL_TITLE_Y + 6,
                                           C["muted"] if dim else C["tag"])
        title_w = DETAIL_X1 - title_x
        title = game.get("name") or ""
        # Item 6: one line always — shrink SIZE_ROW -> SIZE_SMALL before ever wrapping, clip_text as
        # the last resort (app.py's font cache only opens 24/20/16; no size between 20 and 16 exists
        # to step through).
        title_size = SIZE_ROW if self.measure(title, SIZE_ROW) <= title_w else SIZE_SMALL
        self.draw_text(self.clip_text(title, title_size, title_w), title_x, DETAIL_TITLE_Y,
                       title_size, title_color)

        # the frame follows the well it frames - a raw rect squared off every rounded `inset`
        self.rounded_rect(DETAIL_X0 - 3, GPAGE_PIC_Y - 3, GPAGE_PIC_W + 6, GPAGE_PIC_H + 6,
                          C["outline"], radius=self.role_shape("inset")[0], px=3)
        # recessed inside the raised half, so the picture reads as sunk into the panel
        self.surface("inset", DETAIL_X0, GPAGE_PIC_Y, GPAGE_PIC_W, GPAGE_PIC_H)
        tex = self.get_image(game.get("image"))
        if tex:
            w, h = ctypes.c_int(0), ctypes.c_int(0)
            sdl2.SDL_QueryTexture(tex, None, None, ctypes.byref(w), ctypes.byref(h))
            iw, ih = w.value, h.value
            scale = min(GPAGE_PIC_W / float(iw or 1), GPAGE_PIC_H / float(ih or 1))
            dw, dh = int(iw * scale), int(ih * scale)
            r = sdl2.SDL_Rect(DETAIL_X0 + (GPAGE_PIC_W - dw) // 2, GPAGE_PIC_Y + (GPAGE_PIC_H - dh) // 2, dw, dh)
            sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None, r)
        else:
            self.draw_centered("no image", DETAIL_X0 + GPAGE_PIC_W // 2, GPAGE_PIC_Y + GPAGE_PIC_H // 2 - 8,
                               SIZE_SMALL, C["muted"])

        meta_x = DETAIL_X0 + GPAGE_PIC_W + 10
        my = GPAGE_PIC_Y
        # WHICH CONSOLE, first and boxed (owner 2026-09-14: in All games or a genre there was no
        # way to tell an Alien game on one machine from the same name on another). Coloured by the
        # maker, the same hue the console cards carry, with the ink picked for contrast.
        # The TAG comes first and is a filled badge, like the console one - a small glyph and a
        # coloured word lost every time to the maker-coloured box beside it, and `delete` is the
        # one thing on this screen that must shout (owner 2026-09-14). Delete gets the full column
        # and the bigger face; the other five are badges at the normal size.
        tags = library.game_tags(self.marks, game["id"])
        if tags:
            my = self.draw_tag_badge(meta_x, my, DETAIL_X1 - meta_x, tags[0], dim)
        my = self.draw_system_badge(meta_x, my, DETAIL_X1 - meta_x, game.get("system"), dim)
        colls = self.game_collections(game)
        if colls:
            text = "%s %s" % (GLYPH_COLLECTION, ", ".join(colls))
            for part in wrap_pixels(text, DETAIL_X1 - meta_x, lambda l: self.measure(l, SIZE_SMALL)):
                self.draw_text(part, meta_x, my, SIZE_SMALL, C["muted"] if dim else TEAL)
                my += 20
        for icon_name, glyph, text in gpage_metadata_lines(game):
            tex = self.icon_texture(icon_name)
            if tex:
                r = sdl2.SDL_Rect(meta_x, my + 2, ICON_SIZE, ICON_SIZE)
                # These are flat pictograms like the card art, so the skin's `icon_ink` governs
                # them too when it names one; `muted` is the weight they have always had.
                self.blit_art(tex, r, C["icon_ink"] if SKIN_SET("icon_ink") else C["muted"])
                text_x = meta_x + ICON_SIZE + ICON_GAP
            else:
                text = "%s %s" % (glyph, text)
                text_x = meta_x
            self.draw_text(self.clip_text(text, SIZE_SMALL, DETAIL_X1 - text_x), text_x, my, SIZE_SMALL, C["muted"])
            my += 20

        desc_lines = self.gpage_desc_lines(game)
        scroll = self.state["desc_scroll"]
        visible = self.gpage_desc_visible()
        yy = GPAGE_DESC_Y
        for line in desc_lines[scroll:scroll + visible]:
            self.draw_text(line, DETAIL_X0, yy, SIZE_SMALL, C["muted"])
            yy += DETAIL_LINE_H
        if not dim:
            track_h = FOOTER_Y0 - 8 - GPAGE_DESC_Y
            self.fill(DETAIL_X1 - 3, GPAGE_DESC_Y, 3, track_h, C["line"])
            thumb = scrollbar_thumb(scroll, visible, len(desc_lines), track_h)
            if thumb:
                th, ty = thumb
                self.fill(DETAIL_X1 - 3, GPAGE_DESC_Y + ty, 3, th, C["tag"])

    def draw_gfilters(self):
        self.draw_gpage(dim=True)
        st = self.state
        rows = self.gfilters_rows()
        h = (min(len(rows), GFILTERS_ROWS_VISIBLE) + 1) * GSHEET_ROW_H + 56  # + "Clear filters"
        # "N of M games" is INFORMATION, not a control: it moves to the sheet's own right-hand slot
        # rather than dying with the legend (item 27). The lock footnote is a standing fact about
        # this screen and lives in the controls menu instead (`ui_popups.HELP["gfilters"]`).
        x, y0 = self.draw_gsheet("Filters", "%d of %d games" % (len(self.visible_games()),
                                                               len(st["games_list"])), h)
        w = GSHEET_X1 - GSHEET_X0
        c = st["cursor"]["gfilters"]
        top, bottom = visible_window(c, len(rows), GFILTERS_ROWS_VISIBLE)
        y = y0 + 56
        for i in range(top, bottom):
            fkey, label, _opts, _test = rows[i]
            value = st["gfilter"].get(fkey, "Any")
            shown = labels.system_name(value) if fkey == "console" and value != "Any" else value
            self.gsheet_row(x, y, w, i == c, label, "‹ %s ›" % shown)
            y += GSHEET_ROW_H
        active = c == len(rows)
        if active:
            self.surface("row", x, y, w, GSHEET_ROW_H)
        self.draw_text("Clear filters", x + 12, y + 10, SIZE_ROW, row_ink(active, C["fg"]))

    def draw_gsort(self):
        self.draw_gpage(dim=True)
        st = self.state
        rows = list(SORTS) + [("fav_top", "Favorites on top")]
        h = len(rows) * GSHEET_ROW_H + 56
        x, y0 = self.draw_gsheet("Sort by", "", h)
        w = GSHEET_X1 - GSHEET_X0
        y = y0 + 56
        c = st["cursor"]["gsort"]
        for i, (key, label) in enumerate(rows):
            value = ("On" if st["fav_top"] else "Off") if key == "fav_top" else (
                "●" if st["gsort"] == key else "")
            self.gsheet_row(x, y, w, i == c, label, value)
            y += GSHEET_ROW_H

    def draw_gfilteropts(self):
        """Item 9: A on a gfilters row opens this — every option for that filter, current one
        marked, windowed (`visible_window`) for filters with 50+ options like Console."""
        self.draw_gpage(dim=True)
        st = self.state
        row = self.gfilteropts_row()
        fkey, label = row[0], row[1]
        opts = self.gfilter_options(row)
        cur = st["gfilter"].get(fkey, "Any")
        c = st["cursor"]["gfilteropts"]
        rows_visible = min(len(opts), GFILTEROPTS_ROWS_VISIBLE)
        h = rows_visible * GSHEET_ROW_H + 56
        x, y0 = self.draw_gsheet(label, "", h)
        w = GSHEET_X1 - GSHEET_X0
        top, bottom = visible_window(c, len(opts), GFILTEROPTS_ROWS_VISIBLE)
        y = y0 + 56
        for i in range(top, bottom):
            opt = opts[i]
            shown = labels.system_name(opt) if fkey == "console" and opt != "Any" else opt
            self.gsheet_row(x, y, w, i == c, ("● " if opt == cur else "") + shown, "")
            y += GSHEET_ROW_H


def _selftest():
    class _Fake(object):
        def __init__(self):
            self.state = {"stack": [], "cursor": {"gpage": 0}}
            self.marks = {"marks": {}}
            self.franchises = {}
            self.app_dir = "/nonexistent"
            self._marks_version = 0
            self._coll_version = 0
            self._list_gen = 0

        def game_collections(self, game):
            return game.get("_cols", [])

        def measure(self, s, size):
            return len(s)   # no real font in a selftest; wrap_pixels only needs SOME metric

    fake = _Fake()

    # -- filters --
    assert players_max("1-2") == 2 and players_max("2") == 2 and players_max("") is None
    assert gpage_metadata_lines({"gametype": "pirate"})[-1] == ("type", GLYPH_TYPE, "Pirate / unlicensed")
    assert "type" not in [l[0] for l in gpage_metadata_lines({"gametype": ""})], "a commercial release shows no type line"
    assert _test_players(fake, {"players": "1-2"}, "2+") is True
    assert _test_players(fake, {"players": "1"}, "2+") is False
    assert _test_players(fake, {"players": "1"}, "1 only") is True
    assert year_decade("1992") == "1990s" and year_decade("") is None
    assert _test_released(fake, {"year": "1992"}, "1990s") is True

    # Played (owner ask 2026-09-16): whether, never when. Run through the SAME pass
    # `visible_games` runs (`filter_games`), so "Any" is tested the way the screen actually skips it.
    pgames = [{"id": "a", "playcount": 3}, {"id": "b", "playcount": 0}, {"id": "c"},
              {"id": "d", "playcount": "?"}, {"id": "e", "playcount": None}]

    def _filtered(games, **picked):
        return [g["id"] for g in filter_games(fake, games, picked)]

    assert _opts_played(fake, pgames) == ["Any", "Yes", "No"]
    assert _filtered(pgames, played="Any") == ["a", "b", "c", "d", "e"], "Any filters nothing out"
    assert _filtered(pgames, played="Yes") == ["a"], "Yes keeps only playcount > 0"
    assert _filtered(pgames, played="No") == ["b", "c", "d", "e"], "missing/odd playcount is NOT played"

    # Type (owner ask 2026-10-06): one game of each type, a second hack, and two commercial
    # releases - one of them a record from before the field existed (no key at all).
    tgames = [{"id": "h1", "gametype": "hack", "system": "snes", "playcount": 2},
              {"id": "h2", "gametype": "hack", "system": "n64"},
              {"id": "t1", "gametype": "translation", "system": "snes"},
              {"id": "p1", "gametype": "pirate", "system": "nes"},
              {"id": "b1", "gametype": "homebrew", "system": "snes"},
              {"id": "r1", "gametype": "prototype", "system": "n64"},
              {"id": "c1", "gametype": "", "system": "snes", "playcount": 1},
              {"id": "c2", "system": "snes"}]
    assert _opts_gametype(fake, tgames) == [
        "Any", "Commercial release", "Hack", "Fan translation", "Pirate / unlicensed", "Homebrew",
        "Prototype"]
    assert _filtered(tgames, gametype="Any") == [g["id"] for g in tgames]
    assert _filtered(tgames, gametype="Hack") == ["h1", "h2"]
    assert [_filtered(tgames, gametype=v) for v in (
        "Fan translation", "Pirate / unlicensed", "Homebrew", "Prototype")] == [
        ["t1"], ["p1"], ["b1"], ["r1"]]
    assert _filtered(tgames, gametype="Commercial release") == ["c1", "c2"], "no tag = the default"
    assert sorted(i for _v, label in library.GAME_TYPES for i in _filtered(tgames, gametype=label)) \
        == sorted(g["id"] for g in tgames), "every game is in exactly one type"
    assert _filtered(tgames, gametype="Hack", console="snes") == ["h1"], "combines with another filter"
    assert _filtered(tgames, gametype="Commercial release", played="Yes") == ["c1"]
    for lock in ({}, {"console": "snes"}, {"genre": "RPG"}, {"collection": "Favorites"}):
        fake.state["lock"] = lock
        assert "gametype" in [f[0] for f in GamesPageMixin.gfilters_rows(fake)], \
            ("Type is offered on every games page, whatever the page is locked to", lock)
    assert HEADER_Y1 + 6 + (min(len(FILTERS), GFILTERS_ROWS_VISIBLE) + 1) * GSHEET_ROW_H + 56 <= HEIGHT,         "the filters sheet, at its tallest, must fit on screen below the header"
    assert visible_window(len(FILTERS), len(FILTERS), GFILTERS_ROWS_VISIBLE)[1] == len(FILTERS),         "the cursor on Clear filters keeps the window at the bottom of the filter list"

    # Search (owner ask 2026-11-08): any part of the name, accents, case and punctuation ignored.
    sgames = [{"id": "s1", "name": "Sonic the Hedgehog 2"}, {"id": "s2", "name": "Sonic Wings"},
              {"id": "s3", "name": "Super Mario World"}, {"id": "s4", "name": "Pokémon Red"}]
    assert FILTERS[0][0] == "search", "Search is the sheet's first row"
    assert _opts_search(fake, sgames) == ["Any"]
    assert _filtered(sgames, search="son") == ["s1", "s2"], "a partial match keeps both Sonics"
    assert _filtered(sgames, search="SON") == ["s1", "s2"], "case is ignored"
    assert _filtered(sgames, search="pokem") == ["s4"], "accents are ignored"
    assert _filtered(sgames, search="sonic w") == ["s2"], "two words, the second partial"
    assert _filtered(sgames, search="Any") == ["s1", "s2", "s3", "s4"], "Any keeps every game"
    assert search_value("  son ") == "son" and search_value("  ") == "Any"

    class _FakePage(_Fake, GamesPageMixin):
        pass

    page = _FakePage()
    page.open_gpage(sgames, "All games", {})
    page.state["gfilter"]["search"] = "son"
    assert [g["id"] for g in page.visible_games()] == ["s1", "s2"]
    page.state["cursor"]["gfilters"] = len(page.gfilters_rows())   # the pinned "Clear filters" row
    page.handle_gfilters("A")
    assert page.state["gfilter"]["search"] == "Any", "Clear filters resets Search"
    assert len(page.visible_games()) == 4
    # the option list is computed ONCE per opened list (owner 2026-11-08: moving through the
    # Franchise options took a while - the popup rebuilt the list on every frame)
    page.open_gpage(sgames, "All games", {})
    page.franchises = {"Sonic": {"s1", "s2"}, "Mario": {"s3"}, "Zelda": {"zz"}}
    page._franchises = page.franchises
    frow = next(f for f in FILTERS if f[0] == "franchise")
    calls = []
    counted = (frow[0], frow[1], lambda self_, games: calls.append(1) or frow[2](self_, games), frow[3])
    assert [page.gfilter_options(counted) for _ in range(5)][0] == ["Any", "Mario", "Sonic"], \
        "only franchises with a member in THIS list are offered"
    assert len(calls) == 1, ("five reads, one computation", calls)
    page.open_gpage([{"id": "s3", "name": "Super Mario World"}], "Other", {})
    page.gfilter_options(counted)
    assert len(calls) == 2, "a new list recomputes once"
    assert page.gfilter_options(counted) == ["Any", "Mario"]
    # L1/R1 page through a long option list, clamped at both ends
    many = [{"id": "g%d" % i, "name": "G%d" % i, "system": "sys%02d" % i} for i in range(30)]
    page.open_gpage(many, "All games", {})
    page.open_gfilteropts(next(f for f in FILTERS if f[0] == "console"))
    assert page.state["screen"] == "gfilteropts" and page.state["cursor"]["gfilteropts"] == 0
    page.handle_gfilteropts("R1")
    assert page.state["cursor"]["gfilteropts"] == GFILTEROPTS_ROWS_VISIBLE, "R1 moves one page down"
    for _ in range(10):
        page.handle_gfilteropts("R1")
    assert page.state["cursor"]["gfilteropts"] == 30, "clamped at the last option (30 systems + Any)"
    page.handle_gfilteropts("L1")
    assert page.state["cursor"]["gfilteropts"] == 30 - GFILTEROPTS_ROWS_VISIBLE
    for _ in range(10):
        page.handle_gfilteropts("L1")
    assert page.state["cursor"]["gfilteropts"] == 0, "clamped at Any"
    # the normalized-name cache belongs to ONE opened list: a new list (same id, other name) recounts
    page.open_gpage([{"id": "s1", "name": "Zelda"}], "Other", {})
    assert filter_games(page, page.state["games_list"], {"search": "son"}) == [], \
        "a stale name from the previous list must not match"

    fake.marks = {"marks": {"g1": {"tags": ["broken"]}}}
    assert _test_tag(fake, {"id": "g1"}, "broken") is True
    assert _test_tag(fake, {"id": "g1"}, "All tags") is True
    assert _test_tag(fake, {"id": "g2"}, "All tags") is False

    fake.franchises = {"Mario": {"a", "b"}}
    assert _test_franchise(fake, {"id": "a"}, "Mario") is True
    assert _test_franchise(fake, {"id": "z"}, "Mario") is False

    assert _test_collection(fake, {"favorite": True}, "Favorites") is True
    assert _test_collection(fake, {"lastplayed": "20260101T000000"}, "Last played") is True
    assert _test_collection(fake, {"_cols": ["bad md"]}, "bad md") is True

    # -- sorts + ties --
    games = [{"id": "b", "name": "Beta", "year": "1990"}, {"id": "a", "name": "Alpha", "year": "1990"},
             {"id": "c", "name": "Gamma", "year": ""}]
    az = [g["id"] for g in sort_gpage(games, "az")]
    assert az == ["a", "b", "c"]
    newest = [g["id"] for g in sort_gpage(games, "newest")]
    assert newest == ["a", "b", "c"], "same year ties by name; unknown year (c) last"

    added = [g["id"] for g in sort_gpage(
        [{"id": "x", "name": "X", "mtime": 5}, {"id": "y", "name": "Y", "mtime": 20}], "added")]
    assert added == ["y", "x"]

    played = [g["id"] for g in sort_gpage(
        [{"id": "p", "name": "P", "lastplayed": "20250101T000000"},
         {"id": "q", "name": "Q", "lastplayed": ""},
         {"id": "r", "name": "R", "lastplayed": "20260101T000000"}], "played")]
    assert played == ["r", "p", "q"], "never-played last"

    most_played = [g["id"] for g in sort_gpage(
        [{"id": "a", "name": "Alpha", "playcount": 2},
         {"id": "b", "name": "Beta", "playcount": 7},
         {"id": "c", "name": "Charlie", "playcount": 2},
         {"id": "d", "name": "Delta", "playcount": 0},
         {"id": "e", "name": "Echo", "playcount": "?"}], "playcount")]
    assert most_played == ["b", "a", "c", "d", "e"], "most plays first; ties by title"

    rated = [g["id"] for g in sort_gpage(
        [{"id": "a", "name": "Alpha", "rating": 0.7},
         {"id": "b", "name": "Beta", "rating": 0.85},
         {"id": "c", "name": "Gamma", "rating": 1.0},
         {"id": "d", "name": "Delta", "rating": 0},
         {"id": "e", "name": "Epsilon", "rating": None}], "rating")]
    assert rated == ["c", "b", "a", "d", "e"], "exact rating descending; unrated last"

    fav_games = [{"id": "1", "name": "A", "favorite": False}, {"id": "2", "name": "B", "favorite": True},
                 {"id": "3", "name": "C", "favorite": False}]
    ordered = sort_gpage(fav_games, "az")
    topped = apply_fav_top(ordered, True)
    assert [g["id"] for g in topped] == ["2", "1", "3"], "favourite first, az order kept within each group"
    assert apply_fav_top(ordered, False) == ordered

    # -- jump groups --
    assert gpage_group({"name": "Zelda"}, "az") == "Z"
    assert gpage_group({"name": "3D Pinball"}, "az") == "#"
    assert gpage_group({"year": "1992"}, "newest") == "1992"
    assert gpage_group({}, "added") is None

    groups = ["A", "A", "B", "B", "B", "C"]
    assert jump_index(groups, 1, 1) == 2, "next letter start"
    assert jump_index(groups, 1, -1) == 0, "back to the start of the current letter"
    assert jump_index(groups, 2, -1) == 0, "already at a start: previous letter"
    assert jump_index(groups, 5, 1) == 0, "wraps past the last group"
    assert jump_index([None, None, None], 0, 1) == 1, "all one group: +/-10 wraps (10 % 3 == 1)"
    assert jump_index([None] * 15, 2, 1) == 12

    # -- default sort for the Last played collection --
    GamesPageMixin.open_gpage(fake, [], "Last played", {"collection": "Last played"})
    assert fake.state["gsort"] == "played"
    GamesPageMixin.open_gpage(fake, [], "SNES", {"console": "snes"})
    assert fake.state["gsort"] == "az"

    assert format_lastplayed_short("20260305T120000") == "05/03/26"
    assert format_lastplayed_short("") == ""
    assert scrollbar_thumb(0, 5, 20, 100) is not None and scrollbar_thumb(0, 20, 20, 100) is None

    # -- D5: gpage_desc_lines is cached on (game id, wrap width, font path) --
    g1 = {"id": "g1", "desc": "A fairly long description that will wrap across more than one line."}
    lines_a = GamesPageMixin.gpage_desc_lines(fake, g1)
    assert GamesPageMixin.gpage_desc_lines(fake, g1) is lines_a, "same game: must not recompute"
    g2 = {"id": "g2", "desc": "A completely different description."}
    lines_b = GamesPageMixin.gpage_desc_lines(fake, g2)
    assert lines_b is not lines_a, "a different game must recompute"
    _saved_font = FONT["path"]
    FONT["path"] = "some-other-font.ttf"
    lines_c = GamesPageMixin.gpage_desc_lines(fake, g2)
    FONT["path"] = _saved_font
    assert lines_c is not lines_b, "a font change must recompute even for the same game"

    # -- G1: gpage_desc_lines must read through library.game_desc(app_dir, game), not game["desc"] --
    # ⚠ The fixture is v8: ONE FILE PER SYSTEM at descs/<system>.json, and _DESCS keyed on
    # (app_dir, system). Written against v7 (a single descs.json, cache keyed on app_dir alone) it
    # fails while the code is correct - which is exactly what it did until 2026-09-16. If this ever
    # fails again, check library._descs_path before suspecting gpage_desc_lines.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, library.DESCS_DIR))
        with open(library._descs_path(tmp, "dsys"), "w", encoding="utf-8") as f:
            json.dump({"version": library.INDEX_VERSION, "descs": {"g3": "Fetched from the side file."}}, f)
        fake.app_dir = tmp
        lines_g3 = GamesPageMixin.gpage_desc_lines(fake, {"id": "g3", "system": "dsys",
                                                         "desc": "must be ignored"})
        assert lines_g3 == ["Fetched from the side file."], "must read the side file via game_desc"
    # tmp is now deleted: a missing side file must degrade to empty, never a crash
    library._DESCS.pop((tmp, "dsys"), None)
    assert GamesPageMixin.gpage_desc_lines(fake, {"id": "g4", "system": "dsys"}) == [], \
        "a missing descriptions file -> empty, never a crash"
    fake.app_dir = "/nonexistent"

    # -- row_ink: every colour it can return on a highlighted row clears 4.5:1 against `accent`,
    # for all six themes (not just the party theme every hand check happens to run in) --
    from ui_theme import THEMES, contrast_ratio, set_theme, current_theme
    _saved = current_theme()
    worst = (None, 99)
    for _name in THEMES:
        set_theme(_name)
        for base in (C["fg"], C["tag"], C["muted"], C["ok"], C["drop"]):
            ratio = contrast_ratio(row_ink(True, base), C["accent"])
            assert ratio >= 4.5, "theme %r: row_ink(active) on accent is %.2f:1, needs >= 4.5:1" % (_name, ratio)
            if ratio < worst[1]:
                worst = (_name, ratio)
        assert row_ink(False, C["tag"]) == C["tag"], "off the highlight, the base colour is untouched"
    set_theme(_saved)
    print("ui_gpage row_ink worst ratio: %.2f:1 (%s)" % (worst[1], worst[0]))

    print("ui_gpage selftest OK")
    return True


if __name__ == "__main__":
    import sys
    sys.exit(0 if _selftest() else 1)
