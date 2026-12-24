"""Row Stack's `rows` screen (the four-row tile carousel: Genres, Collections, Consoles, System) and
its `section` screen (the System row's settings list + description panel, including the nested Tools
browser). Never touches the games list screen (`ui_gpage.py`) or the settings data (`settings.py`) -
only calls into them. Python 3.7.
"""
import ctypes
import os
import sys

import sdl2
import sdl2.sdlimage as simg

import albums
import es_collections
import library
import rows
import settings
import ui_theme                       # module import: the theme preview reads THEMES directly
from ui_gpage import row_ink   # text on an accent-filled row: ink_on(accent), never a bare fg
from rows import ACC_SUFFIX, is_flat_tile
from ui_theme import (C, FONT, FOOTER_Y0, HEADER_Y1, MARGIN_L, SIZE_ROW, SIZE_SMALL, SIZE_TITLE,
                      CUE_OUTLINE_PX, ink_on, lit_ink, readable,
                      selected_cue, SURFACES,
                      WIDTH, HEIGHT, visible_window, wrap_pixels)

# The `rows`/`section` control lists used to live here and be merged into ui_popups.HELP by app.py.
# Item 27 folded them into that ONE dict with every other screen's, so a screen's controls are
# written in exactly one place.

# ---- pure helpers (selftest-covered, no SDL) -------------------------------

# Card size (owner 2026-09-14: "make the console images a little larger... we can make the cards
# larger now"). The console art is the point of this screen, and the only thing that can make it
# bigger is CARD WIDTH - the art is 3:2, so extra card height buys padding, never pixels.
#
# The old rule was "the largest tile that still shows a FULL neighbour either side inside the 606px
# track" (3*192 + 2*14 <= 606). That is what kept the art at 163px wide. Dropped deliberately: the
# neighbours are now partly off-screen, which is what a carousel normally looks like and still says
# "there is more either side". Everything below is derived from the width, so one number moves it.
TILE_FULL_W, TILE_GAP = 260, 14

# How hard every card that is NOT under the cursor is washed with the PAGE colour, 0-255, painted
# over the finished card - face, ring, bevel and all (the last line of `_draw_tile`). It exists so
# the cursor card stands out; no skin can reach it, by design.
# ⚠ ONE card is exempt: the Manage collections card at rest draws no box at all (D50, see below),
# and washing a card that is not there only dimmed its artwork on a dark page.
# ⚠ TUNE THIS NUMBER BY EYE - it is the one knob. What the old value cost, measured 2026-09-16
# (`archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/g6-out.md`): at 140 (55%) it took 55% of EVERY skin's
# card-to-page separation away on every card but one - `shell`'s 2px #322D32 outline (luminance 50)
# rendered at 125 against a 187 page, i.e. halfway between card and page, which is what "flat"
# means. Card-vs-page contrast at 140 vs none: shell 11.0/24.0, skin 33.1/73.2, lift 18.2/39.5,
# lcd -8.5/-19.1. Lowered to 60 (24%) on 2026-09-16; comparison renders at 140/90/60/40/0 are
# `gaps/wash-shell-alpha*.png`. The cursor card is also cued by SIZE (neighbours draw at 90%), by
# its own `selected` skin surface, and by full-strength art - the wash is the fourth cue, not the
# only one.
UNSELECTED_WASH = 60
# The Encyclopedia's launcher, deployed to the card's tools/ ROOT beside RowStack.sh - never inside
# the program folder, where a copy runs nothing (Row Stack's own 2026-09-15 lesson).
ENCYCLOPEDIA_LAUNCHER = "/roms/tools/Encyclopedia.sh"
ART_PAD = 14                                      # air between the art and its well's edge
TILE_ART_W = TILE_FULL_W - 2 * ART_PAD            # 232 - was 163
TILE_ART_H = TILE_ART_W * 2 // 3                  # every console tile is rendered 3:2 (300x200)
TILE_FACE_H = TILE_ART_H + 52                     # the art, centred, with 26px above and below
TILE_FULL_H = TILE_FACE_H + 110                   # + the name (up to 2 lines) and the sub line
TRACK_VIEW_W = 606
TABS_Y0, TABS_Y1 = 48, 74
TRACK_Y0, TRACK_Y1 = TABS_Y1, FOOTER_Y0
DOTS_X = 612
SECTION_LIST_X0, SECTION_LIST_W = 14, 360
SECTION_DESC_X0, SECTION_DESC_X1 = 390, 622
SECTION_ROW_H = 42
SECTION_ROWS_VISIBLE = 8
# The pop-up list a `pick: True` value row opens (R1.1 - today that is every Emulators row). Wider
# than the other two modals on this screen (520) because it has to show a whole emulator name at
# its REAL length - `standalone-Glide64mk2 (glide64mk2)` is 34 characters and owner ruling 7
# forbids shortening it - plus the word "default" in its own column on the right. The selftest
# asserts the panel fits between the header and the footer with its hint line, so raising either
# number fails there instead of off the bottom of the owner's screen.
SECTION_PICK_W = 560
SECTION_PICK_ROW_H = 30
SECTION_PICK_ROWS_VISIBLE = 8
SECTION_PICK_VALUE_W = 90       # the "default" column; the label is clipped to what is left
# Which button a settings-row press came from. ←/→ pass -1 and +1 (the step they ask for); A passes
# this. They were the same number until D60 (2026-09-16) - A defaulted to 1, so nothing downstream
# could tell it from → and a `pick` row had to be EITHER a pop-up OR side-scrolling. It is now both:
# A opens the list, ←/→ step the value. Anything that stores or replays a press (the confirm step's
# `section_confirm_dir`) must carry this value through unchanged.
PRESS_A = 0
# The `manage` card's pick-one list. It drew EVERY collection while the cursor wrapped through all
# of them, so past ten names the owner was selecting rows below the bottom of a 480px screen
# (2026-09-15). 9 is what fits: the two hint lines are drawn BELOW the last row, at +8 and +30, so
# the list may not run to FOOTER_Y0 itself - the selftest asserts that budget, so moving either
# constant fails loudly instead of pushing the hints off the screen again.
MANAGE_ROW_H = 32

# The Manage collections card HAS NO BOX, EVER (owner ruling D50, 2026-09-16, restated absolutely
# after seeing the build: "it's not only no box at rest, it's no box ALWAYS. When it's selected, I
# don't know, you can highlight the icon, something, but no box"). Its picture and its two lines
# draw straight on the page in every state - no face, no edge, no corner radius, no unselected
# wash. It is an ordinary card by D49 in every other respect (navigation, picture, menu), but it is
# not a collection, and not being a card is the cue.
#
# ⚠ SELECTION IS CARRIED ON THE ICON AND ITS LETTERING, never by a box: under the cursor the
# artwork's own silhouette is OUTLINED (`blit_outline` - a crisp, opaque sticker outline, NOT the
# soft `blit_halo` shade console artwork wears) in the colour this skin CHANGES to when a card is
# selected - its face on some skins, its edge on others, whichever actually moves (`selected_cue`).
# ⚠ The colour was reported wrong from the device on 2026-09-16 morning; the PAINT was reported
# invisible three times that day ("glass - you see nothing... skin - no border") while it was a
# soft halo, and only a hard edge fixed it. Never repaint it with a gradient. The name and
# sub-line switch to that same ink; at rest
# all three are `muted` instead. ⚠ `muted` at rest, never the plain contrasting ink: on cobalt and
# neon that ink and the accent measured 1.05:1 and 1.10:1 apart, i.e. the same colour twice. And
# the artwork itself dims at rest and comes up to full strength under the cursor, exactly as every
# other card's does. The ~11% size step the whole row already has rides along, but it is NOT the
# cue - it was measured insufficient on its own, which is what sank the first floating version.
#
# ⚠ TWO REJECTED FAMILIES, both by the owner, both on the device. (1) A 2px `tag` ring: several
# skins ring their own cards (jade's `raised` and `selected` recipes both carry
# `["ring", "line", 1]`), so it read as one more card edge - "in the collections I still see the
# whole card, NOT JUST THE ICON". (2) An INVERTED box - no box at rest, the full `selected` surface
# under the cursor - rejected the same day by the ruling quoted above. A box in ANY state is
# rejected: never reintroduce a ring, an outline, an underline bar or a plate behind the text -
# each is a box by another name. Drawn in `_draw_tile` via `card_floats()`; there is no setting and
# no variant switch - one cue. Every ink still goes through the contrast helpers against the PAGE
# (`C["bg"]`), never a raw token, so eleven skins each supply their own (R6.1).
# Renders: `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-nobox/`; the rejected ring, inverted box
# and three other alternatives are at `gaps/manage-cue/` and `gaps/manage-ring-v2/`.
MANAGE_ROWS_VISIBLE = 9


def card_floats(item):
    """True when this card draws with NO box - no face, no edge, no radius, no wash - in EITHER
    cursor state.

    Manage collections set the pattern: the special "tool" card inside an otherwise content row is
    not a content card, so it gets no box. Encyclopedia follows that same pattern inside Consoles:
    no face, no edge, selected cue on the icon and text only. Every ordinary collection or console
    card is boxed in both states."""
    return item.get("key") in ("manage", "encyclopedia")


def wrap_index(idx, delta, length):
    """New index after moving `delta` inside a wrapping list of `length` items."""
    if length <= 0:
        return 0
    return (idx + delta) % length


def clamp_row(row, delta, length):
    """New row after moving up or down the STACK. It stops at Genres and at System instead of
    wrapping (owner 2026-09-14) - a row is a ring of cards, the stack is a short list with two
    ends, and rolling round it made the owner lose his place."""
    return max(0, min(length - 1, row + delta))


def blocked_reason(item, section_state):
    """None if `item` may act normally; otherwise the `why` sentence its `blocked_by` gate
    carries. Resolved ONLY from `section_state` (the section's own already-loaded values,
    never a fresh read) so this never shells out or blocks from the draw loop. An unknown gate
    state (None - not loaded yet, or the key is stale) must NOT block a row it cannot actually
    verify; that would freeze a row muted forever if the other item never finished loading."""
    gate = item.get("blocked_by")
    if not gate:
        return None
    # `.get()`, not `[...]`, on every gate field: a malformed `blocked_by` must never raise
    # into the draw loop - it just fails to block (same "unknown means not blocked" rule as
    # the other item's state below).
    other_state = section_state.get(gate.get("key"))
    if other_state is None:
        return None
    if other_state == gate.get("when"):
        return gate.get("why") or "Blocked"
    return None


def maker_jump(items, cur_idx, direction):
    """The index of the first tile of the previous/next maker group (wraps)."""
    groups = rows.maker_groups(items)
    if not groups:
        return cur_idx
    gi = 0
    for i, (_maker, start) in enumerate(groups):
        if start <= cur_idx:
            gi = i
    ngi = wrap_index(gi, direction, len(groups))
    return groups[ngi][1]


def collection_records(app, paths, skeleton=None):
    """The records that could possibly match `paths` - the records of the CONSOLES those paths
    name, read through `App.system_records`, and the whole library only when a path cannot be
    placed on a console at all.

    A `custom-<name>.cfg` stores absolute game paths under the rom root, so the console is the
    first folder of each line. Reading only those consoles is what keeps the landing screen's
    collection counts off the full-record path: a rebuild after a game was played then costs one
    console's slice files, not all 15,588 records.

    A line the SKELETON cannot place - a console that has left the card, or a path written under
    another rom root (`/storage/roms/...` against `/roms`) - is SKIPPED, not escalated: no game
    that is on the card now can be behind it, and one stale `custom-*.cfg` line used to drop the
    whole landing screen back to the full read (review.md finding 5)."""
    root = getattr(app, "root", "")
    prefix = es_collections.game_path(root, "")
    known = None
    if skeleton is None and hasattr(app, "system_records") and hasattr(app, "_load_skeleton"):
        skeleton = app._load_skeleton()   # the caller had none; `system_records` would anyway
    if skeleton is not None:
        known = set(skeleton.get("systems") or {}) | set(skeleton.get("empty") or {})
    systems = set()
    for path in paths:
        rel = path[len(prefix):] if path.startswith(prefix) else ""
        top = rel.split("/", 1)[0]
        if known is None:
            # nothing to check against (a caller that is not the App): the old rule stands
            if not top or not hasattr(app, "system_records"):
                return app.index.get("games", [])   # cannot say which console: full read
            systems.add(top)
        elif top in known:
            systems.add(top)
    out = []
    for system in sorted(systems):
        out.extend(app.system_records(system))
    return out


def collection_counts(app, skeleton=None):
    """{collection name: how many of its games are actually on the card}. A `custom-<name>.cfg`
    can still name a game that has been deleted since, so counting its LINES would put a number on
    the card that the list behind it cannot fill; this counts the lines that still have a game."""
    if not hasattr(app, "coll_members"):
        return {}
    members = app.coll_members()
    have = set(es_collections.game_path(getattr(app, "root", ""), g["id"])
               for g in collection_records(app, [p for ps in members.values() for p in ps],
                                           skeleton))
    return dict((name, sum(1 for path in paths if path in have))
                for name, paths in members.items())


ADD_COLLECTION = "Add collection"


def manage_pick_rows(names):
    """The rows of the Manage collections menu: "Add collection" FIRST, then the owner's own
    lists. The add row moved in here when the row's two action buttons became one card (owner
    ruling D49, 2026-09-16) - it is the ONLY way into the letter picker from the Collections row
    now, which is why the menu opens even when `names` is empty. Index 0 is the add row; the
    handler keys on that index, never on the label, so a collection actually NAMED "Add
    collection" still opens its own editor."""
    return [ADD_COLLECTION] + list(names)


def track_offset(slot, tile_w=TILE_FULL_W, gap=TILE_GAP, view_w=TRACK_VIEW_W):
    """x of the track's left edge so the tile in `slot` sits CENTRED - always, including the first
    and last (owner 2026-09-14: "I want all of them to start with the selection in the middle").
    The track used to stop at its left edge, so a row opened left-aligned and only Collections,
    whose first card was an action card, looked centred."""
    return view_w // 2 - tile_w // 2 - slot * (tile_w + gap)


# ---- mixin ------------------------------------------------------------------

def _with_staged_counts(app, app_dir, summary):
    """The Favorites and Last played numbers on the landing card, corrected for STAGED ops.

    `build_summary` sums the skeleton, and the skeleton knows nothing of
    `collections-pending.json` - so between the button press and the next boot's `save_staged`
    the card said 1 while the list it opens had 2. The list is the one that is right (it is
    `flagged_records`, staged ops overlaid), so while that file exists the NUMBER comes from the
    same place the list does. It costs 0.020 s / 0.026 s on the real mirror and only while
    something is staged; with no pending file this returns `summary` untouched and nothing on
    this path reads a record.

    Never raises into the draw path: any doubt leaves the skeleton's own numbers in place."""
    if not app_dir or not os.path.exists(os.path.join(app_dir, es_collections.PENDING)):
        return summary
    try:
        favorites = len(app.flagged_records("fav", lambda g: g.get("favorite") in (True, "true")))
        played = len(app.flagged_records("play", lambda g: (g.get("playcount") or 0) > 0))
    except (OSError, ValueError):
        return summary
    return dict(summary, favorites=favorites, played=played)


class RowsMixin(object):
    # -- data --
    def _rows_summary(self):
        """The landing screen's finished numbers (`library.build_summary`): count per genre, count
        per system, the favourites count, the played count, the total, and how many games each
        collection actually still has. A few dozen numbers, read from summary.json.

        Validated against disk on the way in, and rebuilt from the FULL index - loading it if
        nothing has yet - the moment ANYTHING it was computed from has moved. It never returns
        None and never returns a number it cannot stand behind: this program's "unknown, never a
        confident lie" rule applies to a count exactly as it does to a state, and a card showing a
        stale or guessed number is a worse bug than the slow launch this removes.

        WARNING - called from `App.load()` and from `rows_data()`'s cache MISS only, never per
        frame. Stamping stats every system's gamelist.xml, and the rows cache is what keeps that
        off the draw path."""
        app_dir = getattr(self, "app_dir", "")
        watch = library.summary_watch(app_dir, es_collections.collections_dir(),
                                      es_collections.PENDING)
        stamp = library.summary_stamp(app_dir, getattr(self, "root", ""), watch)
        got = getattr(self, "_summary", None)
        if got is not None and got.get("stamp") == stamp:
            return got
        got = library.load_summary(app_dir, stamp)
        if got is None:
            # The per-system SUMMARIES, not the records: `_load_skeleton` rescans whatever moved
            # and returns each console's counts, genre tallies, favourites and played totals.
            # `build_summary` adds them up. The only records this screen can still reach are the
            # ones behind a collection's own lines (`collection_counts` -> `collection_records`).
            skeleton = self._load_skeleton()
            # ⚠ The stamp is taken AGAIN, here, because the line above can REWRITE index.json:
            # a rescanned system's summary changes it, which changes the very size and mtime the
            # stamp above was built from. Stamping before that meant every launch which rescanned
            # wrote a summary that was already stale, so the NEXT launch rebuilt it again -
            # measured on the device 2026-09-15 as a two-launch settle (8005 ms, then 4456 ms)
            # where one launch should have been enough. The numbers below come from the skeleton
            # as it is NOW, so the stamp must describe disk as it is now.
            stamp = library.summary_stamp(app_dir, getattr(self, "root", ""), watch)
            got = library.build_summary(skeleton, collection_counts(self, skeleton), stamp)
            try:
                library.write_summary(app_dir, got)
            except (OSError, ValueError):
                # a full or read-only card must never stop the screen from drawing; the only cost
                # of not writing it is that the next launch builds it again
                pass
        got = _with_staged_counts(self, app_dir, got)
        self._summary = got
        return got

    def rows_data(self):
        names = sorted(_current_collection_names(self))
        icons = getattr(self, "coll_icons", {})
        # `_coll_version` is in the key because a collection's COUNT changes without its name
        # changing - add a game to "Party" and the card must say 8 games, not 7. The icon map is
        # in the key for the same reason: picking a new mark changes no name.
        # The index's identity LEFT this key on 2026-09-15 and must not come back: this screen no
        # longer reads the records at all, and `App.load()` - the one place the numbers behind
        # them change - clears `_rows_cache_key` outright, which is a stronger invalidation than
        # an `id()` a freshly allocated dict can reuse.
        key = (tuple(names), getattr(self, "_coll_version", 0), tuple(sorted(icons.items())))
        if getattr(self, "_rows_cache_key", None) == key:
            return self._rows_cache
        # A MISS is the only place the summary is re-validated, and the only place this screen can
        # reach the full index. Every miss is a button press (a collection made, renamed, removed,
        # or one that gained a game); a frame that changed nothing never gets here, which is what
        # keeps the stamp's stat() walk off the draw path.
        summary = self._rows_summary()
        # ⚠ There is deliberately NO settings.refresh_themes() call here, and putting one back
        # puts its cost on EVERY launch: the Emulators and Speed per console builds plus a read of
        # the per-system summaries (`_load_skeleton`). Measured on the device 2026-09-15, when it
        # stood here: 0.6 s - the Emulators card build 0.37 s + a tools-folder disk walk 0.19 s
        # that `refresh_themes` no longer makes. It was here to stop "the System row's Themes
        # card reading 0 items until entered" - a justification the very next block contradicts,
        # because a System card shows no count at all. Nothing on this screen reads a card's items:
        # `_load_section_items()` refreshes them when a card is actually OPENED, which is the only
        # moment they are looked at.
        # A System card is a picture and its name - nothing else (owner 2026-09-14: "the number of
        # items and settings dont work here"). Same shape, same picture box and same type as a
        # Genres or Consoles card; it just has no count to show.
        system_items = [{"key": s["key"], "name": s["name"],
                         "tile": "section-" + s["key"], "section": s} for s in settings.SECTIONS]
        console_items = ([{"key": "encyclopedia", "maker": "Encyclopedia",
                           "name": "Encyclopedia",
                           "tile": "ui-encyclopedia"}] +
                         rows.console_rows(None, summary["systems"]))
        data = [
            {"key": "genres", "label": "Genres",
             "items": rows.genre_rows(None, summary["genres"])},
            {"key": "collections", "label": "Collections",
             "items": rows.collection_rows(None, names, icons, summary["collections"],
                                           (summary["favorites"], summary["played"],
                                            summary["games"]))},
            {"key": "consoles", "label": "Consoles",
             "items": console_items, "home": True},
            {"key": "system", "label": "System", "items": system_items},
        ]
        self._rows_cache_key = key
        self._rows_cache = data
        return data

    # -- rows screen --
    def enter_rows(self):
        st = self.state
        st["screen"] = "rows"
        st["row"] = 2
        # One cursor per row, sized from the row list itself. The count used to be typed by hand
        # here AND in app.py's seed, and adding a row meant changing both or losing the cursor.
        # Existing positions are kept; a missing row starts at 0.
        data = self.rows_data()
        n_rows = len(data)
        idx = st.get("row_idx") if isinstance(st.get("row_idx"), list) else []
        st["row_idx"] = (list(idx) + [0] * n_rows)[:n_rows]
        if not getattr(self, "_rows_entered_once", False):
            # Cold start only: land on the first NORMAL card, not the special tool card in that
            # row. Manage collections is available from Collections without being the default;
            # Encyclopedia follows that pattern in Consoles.
            st["row_idx"][1] = getattr(rows, "COLLECTIONS_HOME_INDEX", 0)
            if len(data) > 2 and data[2].get("items") and data[2]["items"][0].get("key") == "encyclopedia":
                st["row_idx"][2] = 1
            self._rows_entered_once = True
        st["row_dir"] = 0

    def handle_rows(self, name):
        st = self.state
        modal = st.get("rows_modal")
        if modal == "manage_pick":
            return self._handle_manage_pick(name)
        data = self.rows_data()
        row = st["row"]
        items = data[row]["items"]
        n = len(items)
        if name == "LEFT":
            st["row_idx"][row] = wrap_index(st["row_idx"][row], -1, n)
        elif name == "RIGHT":
            st["row_idx"][row] = wrap_index(st["row_idx"][row], 1, n)
        elif name == "UP":
            # The STACK does not wrap (owner 2026-09-14, reversing the round-2 "everything wraps"
            # ruling): it stops at Genres going up and at System going down. Inside a row, Left and
            # Right still wrap - that is a ring of cards, this is a short list with two ends.
            st["row"] = clamp_row(row, -1, len(data))
            st["row_dir"] = -1
        elif name == "DOWN":
            st["row"] = clamp_row(row, 1, len(data))
            st["row_dir"] = 1
        elif name in ("L1", "R1") and data[row]["key"] == "consoles" and items:
            direction = -1 if name == "L1" else 1
            st["row_idx"][row] = maker_jump(items, st["row_idx"][row], direction)
        elif name == "A" and items:
            self._open_row_item(data[row], items[st["row_idx"][row]])
        # Select never reaches here: `App.handle` takes it first and opens the Picture show, from
        # every screen (owner ruling D39, 2026-09-15). It stopped exiting Row Stack on 2026-09-14
        # ("make the select button stop exiting row stack") and was free until then. Start+Select
        # was deleted the same day (it was never atomic - the first button ran this screen's own
        # Start action first), and the Exit row on 2026-09-15: leaving Row Stack is the Start
        # menu's Turn off or Restart, nothing else.

    def _open_row_item(self, rdata, item):
        key = rdata["key"]
        if key == "system":
            # Every card opens the same way now. The Tools CARD was retired 2026-09-14 when the
            # Options menu was absorbed, and with it the special case that opened section None to
            # browse /opt/system/Tools off disk. The raw list that survived as a folder inside
            # Device was deleted on 2026-09-15 (owner ruling D32) - there is nothing here to
            # special-case in either direction.
            self.enter_section(item["section"])
            return
        if item.get("key") == "encyclopedia":
            # Row 0 of Consoles, like Manage collections is row 0 of Collections: a launcher card,
            # not a real console and not a separate stack row.
            self.launch_script(ENCYCLOPEDIA_LAUNCHER)
            return
        if key == "collections" and item.get("key") == "manage":
            self._open_manage_collections()
            return
        # ONE console reads that console's own slice files, ONE genre reads that genre's file in
        # each console that has one - never the whole library (`App.system_records` /
        # `App.genre_records`; both fall back to the full read on any doubt). Collections still
        # want every record: a favourite or a played game can be on any console.
        if key == "consoles":
            self.open_gpage(self.system_records(item["key"]), item["name"],
                            {"console": item["key"]})
        elif key == "genres":
            self.open_gpage(self.genre_records(item["name"]), item["name"],
                            {"genre": item["name"]})
        elif key == "collections":
            self._open_collection(item)

    def _open_new_collection(self):
        """The same letter picker the `colls` popup's `+ New collection...` row uses.
        `finish_text` stages the `add` op only when a game is attached (integrate2), so from here
        it creates an empty collection. Reached from the "Add collection" row of the Manage menu
        since D49 (2026-09-16) - the `new` card it used to hang off is gone."""
        self.state.pop("pop_game", None)  # no game behind this one: never inherit a stale popup's
        self.enter_text("newcoll", "")

    # -- the `manage` card's pick-one flow, layered on the `rows` screen ------------------------
    # app.py's handle()/draw() dispatch on `state["screen"]` with a hard-coded if/elif per screen
    # name, so this stays on screen "rows" the whole time and keeps its own `rows_modal` state
    # (None / "manage_pick"); handle_rows/draw_rows branch to the methods below before doing
    # anything row-related. Picking a name opens the `colledit` screen - the SAME editor Start over
    # a collection card opens - so there is one place where a collection is renamed, re-pictured or
    # removed, reached two ways (owner ruling 2026-09-14).
    def _open_manage_collections(self):
        # through `coll_members()`, not a fresh `es_collections.current()`: that re-read the
        # collections folder off the card on every press of this button, and the app already keeps
        # the same data cached and invalidated by `_coll_version`.
        names = sorted((n for n in self.coll_members()
                        if n.casefold() not in es_collections.AUTO_COLLECTIONS), key=lambda n: n.casefold())
        # ⚠ This menu ALWAYS opens, empty or not (owner ruling D49, 2026-09-16). It used to refuse
        # with a toast - "make one with New collection" - which was safe only while New collection
        # was a button of its own on the row. It is now the "Add collection" row INSIDE this menu,
        # so refusing to open would leave the owner with no way to make his FIRST collection from
        # the Collections row at all. With no names, `_draw_manage_pick` says so in their place.
        st = self.state
        st["rows_modal"] = "manage_pick"
        st["rows_manage_names"] = names
        st["rows_manage_cursor"] = 0

    def _handle_manage_pick(self, name):
        st = self.state
        names = st["rows_manage_names"]
        n = len(manage_pick_rows(names))
        if name == "UP":
            st["rows_manage_cursor"] = wrap_index(st["rows_manage_cursor"], -1, n)
        elif name == "DOWN":
            st["rows_manage_cursor"] = wrap_index(st["rows_manage_cursor"], 1, n)
        elif name == "A":
            i = st["rows_manage_cursor"]
            st["rows_modal"] = None     # both doors lead to a screen of their own; this modal is done
            if i == 0:
                self._open_new_collection()
            else:
                self.enter_colledit(names[i - 1])
        elif name == "B":
            st["rows_modal"] = None

    def _draw_manage_pick(self):
        st = self.state
        names = st["rows_manage_names"]
        entries = manage_pick_rows(names)
        c = st["rows_manage_cursor"]
        self.header("Manage collections", "%d / %d" % (c + 1, len(entries)))
        y = TRACK_Y0 + 20
        row_w = 300
        # The SAME window every other list on this screen scrolls through (`draw_section` below,
        # the games page, the help): it drew all of them, and the cursor wraps, so with a dozen
        # collections the owner was picking rows painted past the bottom edge (2026-09-15).
        top, bottom = visible_window(c, len(entries), MANAGE_ROWS_VISIBLE)
        for i in range(top, bottom):
            active = i == c
            if active:
                self.surface("row", MARGIN_L - 6, y - 4, row_w, 28)
            self.draw_text(self.clip_text(entries[i], SIZE_ROW, row_w - 16), MARGIN_L, y, SIZE_ROW,
                           row_ink(active, C["muted"]))
            y += MANAGE_ROW_H
        if names:
            hint = "A opens it: name, picture, or remove it"
        else:
            # The explanatory line stands where the names would be (owner ruling D49): this is the
            # state the owner is in before his first collection exists, and Add collection above is
            # his way out of it. The hint above would be false here - it describes a NAME row.
            hint = "None of your own yet — Add collection makes the first one"
        self.draw_text(hint, MARGIN_L, y + 8, SIZE_SMALL, C["muted"])
        self.draw_text("Favorites, Last played and All games are EmulationStation's own",
                       MARGIN_L, y + 30, SIZE_SMALL, C["muted"])

    def _open_collection(self, item):
        """Favorites and Last played read only the slice files their flagged games live in
        (`App.flagged_records` -> the flag index in the skeleton); ALL GAMES keeps the full read,
        because the owner ruled it genuinely needs every record. One of HIS OWN collections reads
        only the consoles its file names."""
        ck = item["key"]
        if ck == "favorites":
            chosen = self.flagged_records("fav", lambda g: g.get("favorite") in (True, "true"))
            lock = {"collection": "Favorites"}
        elif ck == "played":
            chosen = self.flagged_records("play", lambda g: (g.get("playcount") or 0) > 0)
            lock = {"collection": "Last played"}
        elif ck == "all":
            chosen = list(self.index.get("games", []))
            lock = {}
        else:
            name = item["name"]
            paths = (self.coll_members().get(name) or []) if hasattr(self, "coll_members") else []
            chosen = [g for g in collection_records(self, paths)
                      if name in self.game_collections(g)]
            lock = {"collection": name}
        self.open_gpage(chosen, item["name"], lock)

    def draw_rows(self):
        st = self.state
        modal = st.get("rows_modal")
        if modal == "manage_pick":
            self._draw_manage_pick()
            return
        data = self.rows_data()
        row = st["row"]
        rdata = data[row]
        items = rdata["items"]
        n = len(items)
        idx = min(st["row_idx"][row], max(0, n - 1))

        pos_text = "%d / %d" % (idx + 1, n) if n else "0 / 0"
        # The header carries the ROW's name and nothing else (owner ruling R5.1, 2026-09-15). The
        # highlighted item's name used to be drawn beside it - "Nintendo · Nintendo 64" - and was a
        # third copy: the card under the cursor already prints its own name, and the maker is on
        # the tab strip right below. The row's own name is the only thing on this screen that
        # appears nowhere else, so it is the only thing left up there. Clearing that span is also
        # what lets the title be CENTRED (R5.2, in `App.header`).
        self.header(rdata["label"], pos_text)

        self._draw_row_tabs(rdata, items, idx)
        self._draw_row_track(rdata, items, idx)
        self._draw_row_dots(data, row)

        # The neighbouring rows are already shown by the dots column at the right and named in the
        # controls menu; the footer carries only the hint now (item 27).

    def _tab_positions(self, row_key, groups):
        """[(label, x, width)] for the tab strip - built ONCE per (row contents, row, skin
        typeface) and reused every frame instead of re-measuring on each of the 40-60 draws a
        second this screen gets (`DESIGN.md` section 5: a per-frame layout scan once took this
        very screen to 113ms and made the app unusable). Keyed on `_rows_cache_key` (row
        contents / custom collections), `row_key` (a different row) and `FONT["path"]` (a skin
        swap changes the typeface, so the same labels measure differently) - the three things
        that can actually change what this list should hold. `clear_text_cache()` already keeps
        `self.measure()` itself correct after a skin change; this cache sits on top of it and
        needs its own key for exactly that case."""
        key = (self._rows_cache_key, row_key, FONT["path"])
        if getattr(self, "_tabs_cache_key", None) != key:
            cx = MARGIN_L
            xs = []
            for label, _start in groups:
                w = self.measure(label, SIZE_SMALL) + 16
                xs.append((label, cx, w))
                cx += w + 6
            self._tabs_cache_key = key
            self._tabs_cache = xs
        return self._tabs_cache

    def _draw_row_tabs(self, rdata, items, idx):
        y = TABS_Y0
        if not items:
            return
        # Consoles groups by maker (several tiles share a tab); Genres/Collections/System have
        # no "maker" field, so each entry is its own tab - same [(label, index)] shape either
        # way, so everything below is generic (owner 2026-09-14: the strip on every row).
        groups = rows.maker_groups(items) if rdata["key"] == "consoles" else rows.entry_tabs(items)
        xs = self._tab_positions(rdata["key"], groups)
        cur_group = 0
        for gi, (_label, start) in enumerate(groups):
            if start <= idx:
                cur_group = gi
        cur_x = xs[cur_group][1] if xs else MARGIN_L
        scroll = max(0, cur_x - MARGIN_L - 160)
        for gi, (label, cx0, w) in enumerate(xs):
            dx = cx0 - scroll
            if dx + w < MARGIN_L or dx > WIDTH - MARGIN_L:
                continue
            # Chassis BUTTONS, not text: raised, with the live one pressed in - the
            # prototype's tab row, for every skin. The ink is picked against whatever the skin
            # makes of each surface, never assumed.
            on = gi == cur_group
            surf = "tab_on" if on else "tab"
            self.surface(surf, dx, y, w, 22)
            ink = SURFACES[surf].get("ink")      # a skin may name its label ink (skins.py)
            wanted = C[ink] if ink else (C["tag"] if on else C["muted"])
            self.draw_text(label, dx + 8, y + 3, SIZE_SMALL, lit_ink(wanted, self.surface_ground(surf)))

    def _draw_row_track(self, rdata, items, idx):
        n = len(items)
        if not n:
            self.draw_centered("Nothing here yet", WIDTH // 2, (TRACK_Y0 + TRACK_Y1) // 2, SIZE_ROW, C["muted"])
            return
        # One card, one slot - always. Until D49 (2026-09-16) a run of adjacent ACTION cards shared
        # a slot and was stacked inside it (`slot_map`, `_draw_action_tile`), which is what made
        # LEFT/RIGHT move the highlight up and down on the Collections row; the last two action
        # cards became one ordinary card and every one of those parts went with them.
        offset = track_offset(min(idx, n - 1))
        top = TRACK_Y0 + max(0, (TRACK_Y1 - TRACK_Y0 - TILE_FULL_H) // 2)
        # The row WRAPS when you move, so it wraps when you look: the strip is drawn once more on
        # each side, which puts the last card left of the first and the first card right of the
        # last (owner 2026-09-14). Three copies is all it takes - one strip is already wider than
        # the screen whenever there are three cards or more, which is the only case this applies to.
        strip = n * (TILE_FULL_W + TILE_GAP)
        repeats = (-strip, 0, strip) if n >= 3 else (0,)
        for dx in repeats:
            for i, item in enumerate(items):
                x = offset + dx + i * (TILE_FULL_W + TILE_GAP)
                if x + TILE_FULL_W < 0 or x > WIDTH:
                    continue
                self._draw_tile(item, x, top, (i == idx) and dx == 0)  # only the real one is the selection

    def _draw_tile(self, item, x, top, active):
        w, h = TILE_FULL_W, TILE_FULL_H
        if not active:
            w, h = int(w * 0.9), int(h * 0.9)
            x += (TILE_FULL_W - w) // 2
            top += (TILE_FULL_H - h) // 2
        face_h = int(TILE_FACE_H * h / float(TILE_FULL_H))
        # The skin decides the tile's SHAPE, not just its colour (owner 2026-09-14). The defaults
        # reproduce the old flat fill + 2px tag ring exactly, so a skin that says nothing is
        # pixel-identical to before.
        role = "selected" if active else "raised"
        # D50 (2026-09-16): the Manage collections card HAS NO BOX IN EITHER STATE - its picture
        # and its two lines sit straight on the page whether the cursor is on it or not. That is
        # the cue: it is not a collection because it is not a card. Selection is carried on the
        # ICON and its lettering instead (accent halo + accent ink below), never by a box: both a
        # ring and an inverted box - no box at rest, the full `selected` surface under the cursor -
        # were rejected by the owner on the device (see the D50 note at the top of this file).
        floating = card_floats(item)
        # No surface means the art and the lettering sit on the PAGE, so the page is the ground
        # every ink below is chosen against - `surface_ground(role)` would hand them the face of a
        # card that is not being drawn.
        ground = C["bg"] if floating else self.surface_ground(role)
        if not floating:
            self.surface(role, x, top, w, h)
        # The ink follows the GROUND, never a hard-coded fg: a skin is allowed to make its
        # `selected` surface light, and this line is what used to make the console name
        # vanish when one did (found by the Phosphor pass, 2026-09-14). Same rule as every
        # other highlighted row in the app.
        # R6.1: a floating card's name is on the PAGE, not on a card face, so it goes through the
        # helpers against that page - raw `muted` is a page-coloured token on several skins.
        # THE cue on the boxless card, and the only one: ONE ink drives its halo, its name and its
        # sub-line together - under the cursor the very colour this skin paints around a SELECTED
        # card (`selected_cue`), plain `muted` when the cursor is away. The three stay on one
        # ink deliberately: they are one cue, and splitting them would say the lettering and the
        # halo mean different things. Both through the helpers against the PAGE (R6.1), so eleven
        # skins each supply their own and none can print an unreadable ink.
        # ⚠ This was `tag` until 2026-09-16, which is a DIFFERENT role from the card edge on most
        # skins: on neon the boxes are `accent` (#FF3CC8, pink) and `tag` is #8FEBFF (pale cyan),
        # so the owner saw a cyan icon in a row of pink boxes and asked for "the same highlight
        # that you put around the boxes of the collections".
        # ⚠ `muted` at rest, NOT `ink_on(page)`. The plain contrasting ink measured 1.05:1 against
        # the accent on cobalt and 1.10:1 on neon - `lit_ink` walks an accent that does not read on
        # the page toward the foreground until it clears 4.5:1, and on those skins it arrives at
        # very nearly the same near-white the plain ink already was, so the two states came out
        # identical. Against `muted` the accent survives as itself on all eleven (measured
        # 2026-09-16, `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-nobox/`).
        # ⚠ The role is NOT "the colour of the selected card's EDGE" - that was the rule for one
        # day and the owner falsified it on the device: on the LIGHT skins the edge barely moves
        # between the two states while the card's FACE changes completely ("in jade, if we follow
        # the border pattern the glow would be black - it should be green"). `selected_cue` follows
        # WHAT CHANGES between the unselected and the selected recipe instead, fill or edge,
        # whichever it is on this skin, and hands back the spread in the same read.
        cue_role = selected_cue() if floating else None
        float_ink = lit_ink(C[cue_role] if active else C["muted"], ground) if floating else None
        if floating:
            color = float_ink
        else:
            color = ink_on(ground) if active else C["muted"]
        # ONE card shape for all four rows (owner 2026-09-14: "im matching the standardization of
        # cards look and feel"): the same picture well, the same name below it in the same size,
        # and the same centred count line under that. The Collections and System rows used to draw
        # their name huge in place of a picture instead; both have real pictures now.
        # No well, no frame: the art sits on the card's own face (owner 2026-09-14, "remove the bg
        # flat color behind the consoles and icos... to make the shape cleaner"). What replaces the
        # well differs by what the art IS - a flat pictogram is inked by the skin, artwork is
        # haloed, because artwork is photographic and a colour-mod would destroy it.
        stem = item.get("tile")
        tex = self.tile_texture(stem)
        if tex:
            pic_w = w - 2 * ART_PAD
            pic_h = pic_w * 2 // 3
            dst = sdl2.SDL_Rect(x + (w - pic_w) // 2, top + (face_h - pic_h) // 2, pic_w, pic_h)
            # Every card's artwork dims at rest and comes up to full strength under the cursor -
            # the boxless one INCLUDED, and here that is not decoration, it is the second half of
            # the cue. Measured 2026-09-16: on jade the accent and the muted ink are 1.12:1 apart
            # in luminance, so ink alone would have left the owner's own skin guessing which card
            # the cursor was on; artwork strength is the one axis that does not depend on how far
            # apart a skin holds its two inks.
            alpha = 255 if active else 128
            if floating and not active:
                # The boxless card is the ONE card the wash at the end of this function skips
                # (there is no box to push back), so at rest its picture was the only unwashed
                # picture on the row and read BRIGHTER than its washed neighbours - loudest on
                # phosphor and neon, where it "gets all bright" (owner, on the device 2026-09-16).
                # Take the wash out of the alpha instead, so it recedes by exactly as much as a
                # boxed card's picture does. Derived from the constant, never a second number.
                alpha = alpha * (255 - UNSELECTED_WASH) // 255
            # The boxless card's own silhouette carries the cue: OUTLINED in `float_ink`, which is
            # the accent under the cursor and `muted` at rest. The outline follows the PICTURE, so
            # it is never a rectangle - there is still no box, in either state.
            halo = float_ink if floating else self.art_halo(role)
            if is_flat_tile(stem):
                ink, accent = self.icon_inks(role)
                self.blit_art(tex, dst, ink, alpha)
                acc = self.tile_texture(stem + ACC_SUFFIX)
                if acc:
                    self.blit_art(acc, dst, accent, alpha)
            else:
                # ⚠ TWO DIFFERENT PRIMITIVES, and the difference is the whole cue. A console tile
                # gets `blit_halo`, a soft shade that lifts photographic art off the card. The
                # boxless card's outline IS a selection border and gets `blit_outline`, crisp and
                # opaque at `CUE_OUTLINE_PX`. Painting the border with the shade is what failed on
                # the device three times running - see `blit_outline` in `ui_theme`.
                if floating and active:
                    # the SILHOUETTE, never the picture: colour-modding the picture multiplies the
                    # skin's colour by the artwork's own dark edges - see `tile_mask`.
                    self.blit_outline(self.tile_mask(stem), dst, halo, alpha)
                elif not floating:
                    self.blit_halo(tex, dst, halo, alpha)
                # ⚠ The boxless card gets NOTHING around its picture at rest - no outline and no
                # halo. The outline IS the selection cue, so drawing it unselected (it was, in
                # `muted`) put a crisp pale border on the one card that should be quietest: on
                # phosphor and neon it drew MORE attention at rest than under the cursor (owner,
                # on the device 2026-09-16). A cue that shows in both states is not a cue.
                self.blit_art(tex, dst, None, alpha)
        else:
            # R6.1: this sits ON the card's own surface, so its ink follows that ground like
            # the name and count below do - raw `muted` measured 1.01:1 on silver.
            self.draw_centered("no picture", x + w // 2, top + face_h // 2 - 8, SIZE_SMALL,
                               lit_ink(C["muted"], ground))
        cx = x + w // 2
        name_y = top + face_h + 8
        for line in wrap_pixels(item["name"], w - 20, lambda s: self.measure(s, SIZE_ROW))[:2]:
            self.draw_centered(line, cx, name_y, SIZE_ROW, color)
            name_y += 24
        # Every card in every row has the same shape (owner 2026-09-14): the descriptor - which
        # only the Consoles row still has, the year - dim on its own line, then the number of games
        # on ANOTHER line in the tag colour. All centred, and always at the same height, so the
        # names line up across the stack. A System card has neither and stops after its name.
        line_y = name_y + 2
        # Both lines follow the GROUND on the selected card, like its name does. `readable()` alone
        # pulls a colour toward `fg`, so on a skin whose selected fill IS fg it converged onto the
        # very ground it had to contrast with - the year measured 1.77:1 and the count 1.05:1
        # (found by the Phosphor pass, 2026-09-14). `lit_ink` falls back to the contrasting ink.
        # `role` IS "selected" on every cursor card - and these two lines only ink against `ground`
        # when the card is active.
        label = item.get("label") or (None if item.get("count_line") else item.get("sub"))
        if label:
            # The floating card's sub-line moves with its name, into the accent under the cursor.
            sub_ink = float_ink if floating else (lit_ink(C["muted"], ground) if active else C["muted"])
            self.draw_centered(self.clip_text(label, SIZE_SMALL, w - 20), cx, line_y, SIZE_SMALL,
                               sub_ink)
            line_y += 20
        if item.get("count_line"):
            self.draw_centered(item["count_line"], cx, line_y, SIZE_SMALL,
                               lit_ink(C["tag"], ground) if active else C["muted"])
        if not active and not floating:
            self.fill(x, top, w, h, (C["bg"][0], C["bg"][1], C["bg"][2], UNSELECTED_WASH))

    def _draw_row_dots(self, data, row):
        n = len(data)
        y0, y1 = float(TABS_Y0), float(FOOTER_Y0 - 2)
        dot, gap = 8, 10
        total = n * dot + (n - 1) * gap
        start = y0 + max(0.0, (y1 - y0 - total) / 2)
        for i, rdata in enumerate(data):
            cy = int(start + i * (dot + gap) + dot / 2)
            color = C["tag"] if i == row else C["line"]
            self.fill(DOTS_X, cy - 4, 8, 8, color)
            if rdata.get("home"):
                self.fill(DOTS_X - 2, cy - 6, 12, 1, C["muted"])
                self.fill(DOTS_X - 2, cy + 5, 12, 1, C["muted"])
                self.fill(DOTS_X - 2, cy - 6, 1, 12, C["muted"])
                self.fill(DOTS_X + 9, cy - 6, 1, 12, C["muted"])

    # -- tile textures --
    def tile_texture(self, stem):
        if not stem:
            return None
        if not getattr(self, "_tile_tex", None):
            self._tile_tex = {}
        if stem in self._tile_tex:
            return self._tile_tex[stem]
        path = os.path.join(getattr(self, "asset_dir", self.app_dir), "assets", "tiles", stem + ".png")
        tex = simg.IMG_LoadTexture(self.renderer.sdlrenderer, path.encode("utf-8")) if os.path.isfile(path) else None
        self._tile_tex[stem] = tex
        return tex

    def tile_mask(self, stem):
        """The tile's SILHOUETTE as a solid-white texture - every pixel the picture covers turned
        opaque white, everything else fully transparent. Cached beside the picture itself.

        ⚠ This exists because a colour-mod CANNOT turn a picture into a silhouette: it MULTIPLIES,
        so tinting the artwork gives colour x artwork, and the pictures' own edges are dark. That
        is why the first v4 outline came out as a dim brown-magenta rim instead of the skin's
        colour - measured 2026-09-16, `archives/gaming-records/rowstack-build/rowstack-cosmetics-20260915/gaps/manage-halo-v4/`. The
        mask is white, so colour x white is exactly the colour.

        The alpha is THRESHOLDED, not copied: the pictures are drawn small and scaled up, so their
        anti-aliased rim is several screen pixels of partial alpha, and copying it back would make
        the outline a gradient again - the very thing that failed three times. Everything at least
        a quarter opaque becomes fully opaque; everything under that disappears."""
        if not stem:
            return None
        key = stem + "__mask"
        if not getattr(self, "_tile_tex", None):
            self._tile_tex = {}
        if key in self._tile_tex:
            return self._tile_tex[key]
        path = os.path.join(getattr(self, "asset_dir", self.app_dir), "assets", "tiles", stem + ".png")
        tex = None
        if os.path.isfile(path):
            raw = simg.IMG_Load(path.encode("utf-8"))
            if raw:
                surf = sdl2.SDL_ConvertSurfaceFormat(raw, sdl2.SDL_PIXELFORMAT_ARGB8888, 0)
                sdl2.SDL_FreeSurface(raw)
                n = (surf.contents.pitch // 4) * surf.contents.h
                buf = ctypes.cast(surf.contents.pixels,
                                  ctypes.POINTER(ctypes.c_uint32 * n)).contents
                for i in range(n):
                    buf[i] = 0xFFFFFFFF if (buf[i] >> 24) >= 64 else 0
                tex = sdl2.SDL_CreateTextureFromSurface(self.renderer.sdlrenderer, surf)
                sdl2.SDL_FreeSurface(surf)
                if tex:
                    sdl2.SDL_SetTextureBlendMode(tex, sdl2.SDL_BLENDMODE_BLEND)
        self._tile_tex[key] = tex
        return tex

    def free_tiles(self):
        for tex in (getattr(self, "_tile_tex", None) or {}).values():
            if tex:
                sdl2.SDL_DestroyTexture(tex)
        self._tile_tex = {}

    # -- section screen (settings list + description; Tools' nested browser) --
    def enter_section(self, section, path=None):
        st = self.state
        st["stack"].append(dict(st))
        st["screen"] = "section"
        st["section"] = section
        st["section_path"] = list(path) if path is not None else []
        st["cursor"]["section"] = 0
        st["section_state"] = {}
        st["section_confirm"] = None          # no stale confirm carried in from another section
        st["section_info"] = None             # nor a stale facts pop-up
        self._load_section_items()

    def _load_section_items(self):
        st = self.state
        # the Themes rows are built from ui_theme at runtime. The Emulators and Speed per console
        # rows need only which consoles hold a game and how many each has played: the per-system
        # SUMMARIES, never `self.index` - that is every record, ~0.8 s on the device, and it made
        # the first card opened after a start wait for the whole library (owner 2026-12-24).
        settings.refresh_themes(self._load_skeleton())
        # `st["section"]` is always a real settings.SECTIONS card. The "section is None -> list
        # /opt/system/Tools off disk" branch that used to stand here went on 2026-09-15 with the
        # row it served (owner ruling D32): it had already been unreachable since the Tools CARD
        # was retired, because enter_section() is only ever called with a card.
        items = st["section"].get("items") or []
        # A `folder` item nested inside a section card (owner 2026-09-14): walk the saved path
        # down through each matched item's own `items` list, one segment at a time - empty
        # section_path (the common case) skips this and leaves `items` as the flat top list.
        # The Tools disk-browser's folders are matched by `rel`; a SECTIONS folder has no `rel`
        # (only Tools' own dynamic entries carry it), so it is matched by `key` instead - the
        # same identifier `_activate_section_item` pushes onto section_path below. A step that
        # no longer matches (e.g. the item vanished under us) empties the list instead of
        # raising, same as a stale Tools `rel` already does today.
        for step in st["section_path"]:
            match = None
            for it in items:
                if (it.get("rel") or it.get("key")) == step:
                    match = it
                    break
            items = (match.get("items") or []) if match else []
        if st["section"].get("key") == "albums" and not st["section_path"]:
            # owner ask 2026-12-24: the Albums card - one row per album first, then its fixed rows
            # (Seconds per picture), drawn apart under a caption (`draw_section`)
            items = self._album_items() + list(items)
        st["section_items"] = items
        for item in st["section_items"]:
            key = item.get("key")
            if key not in st["section_state"]:
                st["section_state"][key] = settings.read_state(item, self.app_dir)

    def handle_pending_confirm(self, name):
        """Drives a pending `section_confirm` (set by `_activate_section_item`); True when one was
        pending, i.e. the press is consumed. The confirm is a state OF the screen that raised it,
        not a screen of its own (same idiom as `coll_confirm` in ui_popups.py) - a dangerous row can
        be reached from any depth of the Tools folder walk, and from the Start menu's power rows,
        and a separate screen would need its own way back to every one of them. Each caller runs
        this FIRST, before reading its own cursor, so nothing can fire while a confirm is pending."""
        st = self.state
        if not st.get("section_confirm"):
            return False
        if name in ("UP", "DOWN", "LEFT", "RIGHT"):
            st["section_confirm_yes"] = not st.get("section_confirm_yes")
        elif name == "A":
            item = st["section_confirm"]
            yes = st.get("section_confirm_yes", False)
            direction = st.get("section_confirm_dir", PRESS_A)
            st["section_confirm"] = None
            st["section_confirm_yes"] = False
            st["section_confirm_dir"] = PRESS_A
            if yes:
                self._perform_section_item(item, direction)
        elif name == "B":
            st["section_confirm"] = None
            st["section_confirm_yes"] = False
        return True

    def handle_pending_info(self, name):
        """Drives the facts pop-up an `info` row opens (R20.1); True when one is up, i.e. the press
        is consumed. Like `section_confirm` above it is a state OF this screen and not a screen of
        its own - it takes no input beyond closing, so it needs no cursor and no way back of its
        own. B is how the owner closes anything (his own words, 2026-09-15) and Start closes it the
        way Start closes every other overlay; nothing else does anything, so a stray press cannot
        dismiss what he is reading."""
        st = self.state
        if not st.get("section_info"):
            return False
        if name in ("B", "START"):
            st["section_info"] = None
        return True

    def handle_pending_pick(self, name):
        """Drives the pop-up list a `pick: True` value row opens (R1.1); True when one is up, i.e.
        the press is consumed. Like `section_info` and `section_confirm` it is a state OF this
        screen rather than a screen of its own, so B leaves the card exactly where it was, App.draw
        needs no new branch, and there is no second controls-help entry to keep in step with this
        one. Up/down move (wrapping, as everywhere else in the program), A picks the line the
        cursor is on and closes, B closes changing nothing. ←/→ deliberately do NOTHING here: on
        this list they would be a second, invisible way to change the same value."""
        st = self.state
        item = st.get("section_pick")
        if not item:
            return False
        n = len(item.get("opts") or [])
        c = min(st.get("section_pick_cursor", 0), max(0, n - 1))
        if name == "UP" and n:
            st["section_pick_cursor"] = wrap_index(c, -1, n)
        elif name == "DOWN" and n:
            st["section_pick_cursor"] = wrap_index(c, 1, n)
        elif name == "A" and n:
            st["section_pick"] = None
            self._set_choice(item, c)
        elif name in ("B", "START"):
            st["section_pick"] = None
        return True

    def handle_section(self, name):
        st = self.state
        if self.handle_pending_pick(name):
            return
        if self.handle_pending_info(name):
            return
        if self.handle_pending_confirm(name):
            return
        items = st.get("section_items") or []
        n = len(items)
        c = min(st["cursor"]["section"], max(0, n - 1))
        if name == "UP":
            st["cursor"]["section"] = wrap_index(c, -1, n)
        elif name == "DOWN":
            st["cursor"]["section"] = wrap_index(c, 1, n)
        elif name == "RIGHT" and n and items[c].get("type") == "album":
            self.open_album(items[c]["album"])
        elif name in ("LEFT", "RIGHT") and n and items[c].get("type") == "seconds":
            self._step_saver_seconds(-1 if name == "LEFT" else 1)
        elif name in ("LEFT", "RIGHT") and n and items[c].get("type") == "choice":
            # Through the SAME gate A goes through, carrying the direction. ←/→ used to call
            # _apply_choice directly, which walked straight past `blocked_reason` and past the
            # danger/confirm step that `_activate_section_item` exists to be the only holder of -
            # so on "Which handheld this is" (danger: True, and a choice) a single stray press
            # staged a change that stops the buttons working, with nothing asked and, until the
            # staged-value fix, nothing shown either.
            self._activate_section_item(items[c], -1 if name == "LEFT" else 1)
        elif name == "A" and n:
            self._activate_section_item(items[c])
        elif name == "B":
            if st["section_path"]:
                st["section_path"] = st["section_path"][:-1]
                st["cursor"]["section"] = 0
                self._load_section_items()
            else:
                self.go_back()

    def _notice_for_apply(self, item, result):
        # The toast is the only place this used to go - a failed switch left nothing in app.log
        # to diagnose it by. Echo every apply result (switch or choice) to stderr, which
        # RowStack.sh already redirects to app.log, same as the app's other stderr prints.
        print("settings apply: %s -> %s" % (item.get("key"), result), file=sys.stderr)
        if result == "now":
            self.set_notice("Applied")
        elif result in ("staged", "restart"):
            self.set_notice("Saved when you turn off or restart the console")
        else:
            self.set_notice(result, C["drop"])

    def _apply_choice(self, item, direction):
        """←/→ (or A) on a side-scrolling value row: one step from where it is now."""
        st = self.state
        opts = item.get("opts") or []
        cur = st["section_state"].get(item["key"])
        cur = cur if isinstance(cur, int) else 0
        self._set_choice(item, wrap_index(cur, direction, len(opts)) if opts else cur)

    def _set_choice(self, item, new_val):
        """Set a value row to the option at `new_val` and report what happened. The ONE place a
        picker is written, whichever way the owner reached it - a sideways step above, or a line
        chosen in the pop-up list (R1.1). Split out when the pop-up landed, so the busy screen,
        the toast and the read-back can never differ between the two routes."""
        opts = item.get("opts") or []
        busy_up = settings.blocks(item)
        if busy_up:
            # The same courtesy a switch already gets below. A non-staged picker shells out exactly
            # like a switch does - Brightness, Volume, Sound output and the two speed limits -
            # under settings._APPLY_TIMEOUT (120s) with nothing drawn first, so
            # holding ←/→ on Brightness froze the picture with nothing said (owner, 2026-09-15).
            # A row that only stages says nothing: it writes a small file and returns at once, and
            # flashing this at every press of the Emulators picker would be worse than the bug.
            busy = "Setting %s…" % item["name"]
            if 0 <= new_val < len(opts):
                busy = "Setting %s to %s…" % (item["name"], opts[new_val])
            self.draw_busy(busy)
        # The spin's drive for this wait, the same one `App.save_staged` uses: `draw_busy` above
        # filled every buffer with ONE cell and the shell-out that follows takes up to 120 s with
        # no repaint in it, so the cassette stood still for the whole wait. `settings.apply` calls
        # this back while it blocks and `tick_loading` takes a frame every 90 ms.
        # ⚠ ONLY when the busy screen is actually up (`busy_up`): a staging row - the 39 Emulators
        # pickers - returns in a blink with the SETTINGS LIST on screen, and a tick there would
        # paint the loading cassette over it for one frame.
        result = settings.apply(item, new_val, self.app_dir,
                                progress=self.tick_loading if busy_up else None)
        self._notice_for_apply(item, result)
        self.state["section_state"][item["key"]] = settings.state_after(result, item, self.app_dir)

    def _activate_section_item(self, item, direction=PRESS_A):
        """The ONE place a press on a settings row is dispatched - A, and ←/→ on a value picker.

        `direction` says WHICH BUTTON was pressed, not only which way to step: PRESS_A (0) for A,
        -1 for ←, +1 for →. It used to default to 1, so A was indistinguishable from → by the time
        it reached `_perform_section_item` - which is why a `pick` row had to choose between the
        pop-up and side-scrolling and could not have both (D60, 2026-09-16).
        Every `danger: True` OR `confirm: True` row - whatever its `type` - is intercepted HERE,
        before anything it does runs, so a row cannot act without a confirm just because a future
        one forgets to ask for one. `danger` means the row can hurt you (destructive, no way
        back); `confirm` means it only needs a deliberate press (e.g. power off/restart/sleep -
        harmless, but not something a stray A should fire). Both go through the same gate below -
        the actual switch/app/choice/folder/theme work is `_perform_section_item`, which this
        calls directly for a plain row and only after a cleared confirm for either flagged one."""
        st = self.state
        why = blocked_reason(item, st["section_state"])
        if why:
            # Same refusal channel every other blocked action already uses (e.g. Remote
            # services with Wi-Fi off, settings.py's `_apply_remote`) - a toast in the error
            # colour, and NOTHING below runs: settings.apply()/open_command() must never fire
            # for a gate that said no.
            self.set_notice(why, C["drop"])
            return
        if item.get("danger") or item.get("confirm"):
            st["section_confirm"] = item
            st["section_confirm_yes"] = False   # default to the safe answer - he must move to yes
            st["section_confirm_dir"] = direction   # ←/→ must resume in the direction he pressed
            return
        self._perform_section_item(item, direction)

    def _perform_section_item(self, item, direction=PRESS_A):
        st = self.state
        t = item.get("type")
        if t == "choice":
            if direction == PRESS_A and item.get("pick"):
                # D60 (owner, 2026-09-16): on a picking row A opens the LIST and ←/→ still step
                # the value - "they should all be clickable... the user wants to SEE the options
                # before scrolling. Even more in our system, which does not have lazy loading -
                # once I press right or left, it already applies." So this branch is reached by
                # the A press ALONE; a sideways press falls through to `_apply_choice` below, and
                # the `‹ ›` marks stay on the row because they are still true. The cursor opens on
                # the option in force; where that is not known yet (nothing written to
                # es_settings.cfg) it opens on the console's default, which is what is running.
                cur = st["section_state"].get(item["key"])
                st["section_pick"] = item
                st["section_pick_cursor"] = cur if isinstance(cur, int) else (item.get("default_index") or 0)
                return
            # A advances the value, exactly as → does. Until 2026-09-14 A did NOTHING on a value
            # picker and ←/→ was the only way to change one, which nobody can guess: the owner hit
            # a picker on the console, pressed the button that changes everything else on this
            # screen, and reported "I can't change it". A is the one button that always acts, so
            # it acts here too. ←/→ still work and are still the way to go backwards - they arrive
            # here as `direction`, through the same gate, so a danger row cannot be changed by a
            # sideways press without the confirm an A press would have asked for. A arrives as
            # PRESS_A and still steps forward here - it is only a picking row that gives A its
            # own meaning (the list, above).
            self._apply_choice(item, direction or 1)
            return
        if t == "switch":
            cur = st["section_state"].get(item["key"])
            new_val = not bool(cur)
            # settings.apply() for a switch shells out (sudo bash script, up to 60s) with
            # nothing drawn first, so the screen sat frozen for the whole call - draw_busy()
            # clears+presents a frame before the blocking call, same pattern as
            # ui_rounds.py's clone check. apply() now returns the state it already read back
            # (item B5) - state_after() uses that instead of spending a second nmcli/systemctl.
            # `_busy`, not `draw_busy`: one presented frame could land on a buffer the panel was
            # not showing, so this message was often never seen at all (2026-09-15).
            self.draw_busy("Turning %s %s…" % (item["name"], "on" if new_val else "off"))
            # And the spin's drive for THIS wait - the longest one in the program. Wi-Fi on is a
            # command under settings._TIMEOUT (30 s) and then settings._wait_for_route (25 s) for
            # the association and DHCP; Remote services is five daemons off the SD card. All of it
            # ran with a frozen cassette until now. The busy screen is always up here, so this is
            # unconditional (unlike the picker above).
            result = settings.apply(item, new_val, self.app_dir, progress=self.tick_loading)
            self._notice_for_apply(item, result)
            st["section_state"][item["key"]] = settings.state_after(result, item, self.app_dir)
        elif t == "app":
            if item.get("jsm"):
                self.open_jsm(item["jsm"])
            else:
                cmd = settings.open_command(item)
                if cmd:
                    self.launch_script(cmd)
                    # The card read every row ONCE when it opened; a script can change any of them
                    # (owner, 2026-09-16: signed in on the Tailscale account screen, came back, and the
                    # Tailscale switch still read Off). Re-read the whole card, not only this row.
                    # Only a settings CARD has rows to re-read: the Start menu's power rows reach this
                    # same dispatch with no section open.
                    settings.forget_states()
                    if st.get("screen") == "section":
                        st["section_state"] = {}
                        self._load_section_items()
        elif t == "seconds":
            self._step_saver_seconds(1)
        elif t == "album":
            name = item["album"]
            self.albums_on = albums.toggle(self.albums_on, name)
            self.forget_albums()
            self.save_prefs()
            on = name in self.albums_on
            self.set_notice(("%s is shown by the screen saver" if on else "%s is no longer shown") % name)
        elif t == "theme":
            self.set_theme(item["key"])          # mutates C/BANDS/SURFACES, clears the text cache
            self.set_notice("Applied")
            st["section_state"][item["key"]] = True
        elif t == "info":
            # A row that shows facts and takes no input (R20.1). It draws over this screen instead
            # of pushing one, so B leaves the card exactly where it was.
            st["section_info"] = item
        elif t == "folder":
            # `rel` when it's a Tools disk-browser folder, `key` when it's a static SECTIONS
            # folder (no `rel` in that schema) - `_load_section_items()` matches on the same
            # pair, in the same order, so a nested static folder's path segment resolves back
            # to the right item.
            st["section_path"].append(item.get("rel") or item.get("key"))
            st["cursor"]["section"] = 0
            self._load_section_items()

    # -- Picture albums (owner ask 2026-11-28): Screen and sound > Picture albums --
    def _album_items(self):
        """One row per album, rebuilt each time the folder opens, so an album copied onto the card
        shows up without a code change (the Themes pattern). `album` carries the album's name;
        `key` is prefixed so it can never collide with a real settings key."""
        self.forget_albums()
        return [{"key": "album:" + a["name"], "name": a["name"], "type": "album", "album": a["name"],
                 "count": len(a["pictures"])} for a in self.album_list()]

    def _step_saver_seconds(self, direction):
        """←/→ (or A, forward) on Seconds per picture: one step through albums.SAVER_SECONDS, no
        wrap at either end - 2 s is the owner's minimum, and wrapping from 60 to 2 by a stray press
        would be a surprise."""
        opts = albums.SAVER_SECONDS
        i = max(0, min(len(opts) - 1, opts.index(self.saver_seconds) + direction))
        self.saver_seconds = opts[i]
        self.save_prefs()

    def open_album(self, name):
        """→ on an album row: browse its pictures one by one, in order (Select's show is random)."""
        album = next((a for a in self.album_list() if a["name"] == name), None)
        if not album or not album["pictures"]:
            self.set_notice("%s has no pictures" % name, C["drop"])
            return
        st = self.state
        st["stack"].append(dict(st))
        st["screen"] = "album"
        st["album_name"] = name
        st["album_index"] = 0
        self._album_loaded = None

    def handle_album(self, name):
        st = self.state
        album = next((a for a in self.album_list() if a["name"] == st.get("album_name")), None)
        n = len(album["pictures"]) if album else 0
        if name in ("B", "START") or not n:
            self.go_back()
        elif name == "RIGHT":
            st["album_index"] = (st.get("album_index", 0) + 1) % n
        elif name == "LEFT":
            st["album_index"] = (st.get("album_index", 0) - 1) % n

    def draw_album(self):
        """The album viewer: the picture full screen, NEAREST-scaled like the Picture show, and one
        small label in a dark strip at the top: album, position, the buttons."""
        st = self.state
        self.fill(0, 0, WIDTH, HEIGHT, (0, 0, 0, 255))
        album = next((a for a in self.album_list() if a["name"] == st.get("album_name")), None)
        if not album or not album["pictures"]:
            return
        i = st.get("album_index", 0) % len(album["pictures"])
        path = os.path.join(album["dir"], album["pictures"][i])
        if getattr(self, "_album_loaded", None) != path:
            self._album_loaded = path if self.load_picture("album", path) else None
        if self._album_loaded:
            self.blit("album", 0, 0, None, (WIDTH, HEIGHT))
        self.fill(0, 0, WIDTH, 26, (0, 0, 0, 170))
        self.draw_text("%s  ·  %d / %d" % (album["name"], i + 1, len(album["pictures"])),
                       10, 4, SIZE_SMALL, C["fg"])
        self.draw_right("← → move   B back", WIDTH - 10, 4, SIZE_SMALL, C["muted"])

    def draw_section(self):
        st = self.state
        items = st.get("section_items") or []
        n = len(items)
        c = min(st["cursor"]["section"], max(0, n - 1))
        title = st["section"]["name"]
        pos_text = "%d / %d" % (c + 1, n) if n else "0 / 0"
        self.header(title, pos_text)

        if st.get("section_pick"):
            self._draw_section_pick(st["section_pick"])
            return
        if st.get("section_info"):
            self._draw_section_info(st["section_info"])
            return
        if st.get("section_confirm"):
            self._draw_section_confirm(st["section_confirm"])
            return

        list_y0 = HEADER_Y1 + 14
        # The Albums card (owner 2026-12-24): the albums under a caption of their own, then the
        # screen saver's setting apart, under its own caption - two captions cost one row's height.
        grouped = st["section"].get("key") == "albums" and not st["section_path"]
        top, bottom = visible_window(c, n, SECTION_ROWS_VISIBLE - (1 if grouped else 0))
        y = list_y0
        for i in range(top, bottom):
            item = items[i]
            active = i == c
            if grouped:
                caption = None
                if item.get("type") == "album" and (i == 0 or i == top):
                    caption = "Photo albums"
                elif item.get("type") != "album" and (i == top or items[i - 1].get("type") == "album"):
                    caption = "Screen saver"
                if caption:
                    if caption == "Screen saver" and i != top:
                        y += 6
                        self.fill(SECTION_LIST_X0, y, SECTION_LIST_W, 1, C["line"])
                    self.draw_text(caption, SECTION_LIST_X0 + 4, y + 4, SIZE_SMALL,
                                   lit_ink(C["tag"], C["bg"], 3.0))
                    y += 24
            if active:
                self.surface("row", SECTION_LIST_X0, y, SECTION_LIST_W, SECTION_ROW_H)
            rad = self.role_shape("row")[0]
            self.rounded_rect(SECTION_LIST_X0, y, 4, SECTION_ROW_H, C["outline"], radius=(rad[0], 0, 0, rad[3]))
            self.draw_text(self.clip_text(item["name"], SIZE_ROW, 190), SECTION_LIST_X0 + 14, y + 12,
                           SIZE_ROW, row_ink(active, C["muted"]))
            self._draw_section_control(item, SECTION_LIST_X0 + SECTION_LIST_W - 12, y + 10, active)
            y += SECTION_ROW_H

        if items:
            self._draw_section_desc(items[c])

    def _draw_section_control(self, item, right_x, y, active=False):
        """The value at the right of a settings row. On the HIGHLIGHTED row every piece of text
        takes `ink_on(accent)` - a value in `tag` or `fg` on an accent fill is the same
        same-colour-on-same-colour bug the maker tabs had (owner 2026-09-14)."""
        t = item.get("type")
        if t == "seconds":
            self.draw_right("‹ %d s ›" % self.saver_seconds,
                            right_x, y, SIZE_SMALL, row_ink(active, C["tag"]))
            return
        if t == "album":
            on = item["album"] in self.albums_on
            # owner 2026-12-24: the dot alone says it is on, no "on" beside it
            self.draw_right(("●  %d" if on else "%d") % item["count"], right_x, y, SIZE_SMALL,
                            row_ink(active, C["ok"] if on else C["muted"]))
            return
        if t == "theme":
            # the list shows every look at once (owner 2026-09-14); this marks the live one
            if settings.read_state(item, self.app_dir):
                self.draw_right("● in use", right_x, y, SIZE_SMALL, row_ink(active, C["ok"]))
            return
        # Blocked wins over the type's own "on"/tag colour, always - a muted row that still
        # reads its real value (On/Off, the chosen option) so the owner sees WHAT it is set to
        # and looks to the description panel for why it can't be touched right now (item 2).
        # Neither `danger` nor `confirm` reaches this function (each one's warning is the
        # desc-panel chip only, `_draw_section_desc` below), so there is nothing here for the
        # flags to fight over.
        blocked = blocked_reason(item, self.state["section_state"]) is not None
        state = self.state["section_state"].get(item.get("key")) if t in ("switch", "choice", "app") else None
        if t == "switch":
            if state is None:
                self.draw_right("?", right_x, y, SIZE_SMALL, row_ink(active, C["muted"]))
                return
            on = bool(state)
            self.draw_right("On" if on else "Off", right_x - 48, y, SIZE_SMALL,
                            row_ink(active, C["muted"] if blocked else (C["fg"] if on else C["muted"])))
            pill_x = right_x - 40
            pill_fill = C["line"] if (blocked or not on) else C["ok"]
            self.rounded_rect(pill_x, y - 3, 40, 22, pill_fill, radius=11)
            self.rounded_rect(pill_x + (22 if on else 2), y - 1, 16, 16, C["fg"], radius=8)
        elif t == "choice":
            opts = item.get("opts") or []
            if not isinstance(state, int) or not (0 <= state < len(opts)):
                self.draw_right("?", right_x, y, SIZE_SMALL, row_ink(active, C["muted"]))
                return
            ink = row_ink(active, C["muted"] if blocked else C["tag"])
            # `‹ ›` on EVERY choice row, picking or not: since D60 a sideways press steps the value
            # on all of them, so the marks are true everywhere (owner ruling 7 - a mark must be
            # true). They came off `pick` rows while the pop-up was either/or; that is over.
            # The value is CLIPPED: an emulator name is longer than this slot and ran across the
            # description panel beside it, the fault R1.1 exists to fix. Clipping is a no-op on the
            # short rungs (Dim/Low/…), so one line serves both and the full name is in the list.
            self.draw_right("‹ %s ›" % self.clip_text(opts[state], SIZE_SMALL, 140),
                            right_x, y, SIZE_SMALL, ink)
        elif t == "app":
            # Owner 2026-09-14: the words "Opens ›" are gone - the icon says it. An `app` row
            # leaves Row Stack and runs its own program, so it gets the open-elsewhere mark; a
            # `folder` stays inside and gets a plain chevron. Both said "Opens ›" before, which
            # told the owner nothing about which one he was about to press.
            # `read`/`read_any` are legal on any type (schema.md), so where settings.py resolved
            # one into `section_state` the STATE shows instead of the icon - a bool as On/Off, an
            # index as its matching `opts` label. Out-of-range data falls back to the icon rather
            # than raising into the draw loop.
            ink = row_ink(active, C["muted"])
            text = None
            if isinstance(state, bool):
                text = "On" if state else "Off"
            elif isinstance(state, int):
                opts = item.get("opts") or []
                if 0 <= state < len(opts):
                    text = opts[state]
            if text is None:
                self.draw_open_mark(right_x - 11, y + 2, ink)
            else:
                self.draw_right(text, right_x, y, SIZE_SMALL, ink)
        elif t == "folder":
            self.draw_right("›", right_x, y, SIZE_SMALL, row_ink(active, C["muted"]))
        elif t == "info":
            # Nothing at the right: an `info` row has no state and changes nothing, and a chevron
            # or an open mark would promise it goes somewhere. A opens it in place.
            return
        else:
            self.draw_right("?", right_x, y, SIZE_SMALL, row_ink(active, C["muted"]))

    def _draw_section_pick(self, item):
        """The pop-up list a `pick: True` value row opens (R1.1) - the SAME modal panel the facts
        and confirm pop-ups draw, so it carries the live skin with no second copy of that drawing.
        One option per line, in the order `settings.py` built them, which for the Emulators card is
        es_systems.cfg's own order: the console's DEFAULT is therefore the first line, with no
        sorting here at all (R7.1 - never "tidy" this into alphabetical).

        Two marks, and they are deliberately different things (D3):
        `●` on the option IN FORCE right now - the same dot, meaning the same thing, that the
            game-list filter pop-up already taught the owner;
        the word `default` on the console's own default line - what "back to normal" is.
        They land on the SAME line until he picks something else, so both must be able to show at
        once; that is why one is a prefix and the other a column of its own on the right."""
        opts = item.get("opts") or []
        cur = self.state["section_state"].get(item["key"])
        cur = cur if isinstance(cur, int) else None
        default = item.get("default_index")
        c = min(self.state.get("section_pick_cursor", 0), max(0, len(opts) - 1))
        shown = min(len(opts), SECTION_PICK_ROWS_VISIBLE)
        pad = 20
        x, y0 = self.draw_sticker_panel(SECTION_PICK_W, 58 + shown * SECTION_PICK_ROW_H + 34,
                                        item["name"])
        top, bottom = visible_window(c, len(opts), SECTION_PICK_ROWS_VISIBLE)
        y = y0 + 58
        for i in range(top, bottom):
            active = i == c
            if active:
                self.surface("row", x + 8, y, SECTION_PICK_W - 16, SECTION_PICK_ROW_H)
            label = ("● " if i == cur else "   ") + opts[i]
            self.draw_text(self.clip_text(label, SIZE_ROW,
                                          SECTION_PICK_W - 2 * pad - SECTION_PICK_VALUE_W),
                           x + pad, y + 5, SIZE_ROW, row_ink(active, C["fg"]))
            if i == default:
                self.draw_right("default", x + SECTION_PICK_W - pad, y + 7, SIZE_SMALL,
                                row_ink(active, C["muted"]))
            y += SECTION_PICK_ROW_H
        self.draw_text("A choose · B close", x + pad, y + 8, SIZE_SMALL, C["muted"])

    def _draw_section_info(self, item):
        """The facts pop-up (R20.1) - the SAME modal panel the confirm below draws, so it carries
        the live skin with no second copy of that drawing. A label on the left, its value on the
        right, one line each; no motion, nothing to press but B.

        The values come from `settings.info_lines(item)`, read fresh every frame so facts that can
        move while he is looking at them stay true. Each row names its own reader; the panel drawing
        stays shared."""
        lines = settings.info_lines(item)
        w, pad = 520, 20
        h = min(FOOTER_Y0 - HEADER_Y1 - 16, 96 + len(lines) * 24)
        x, y0 = self.draw_sticker_panel(w, h, item["name"])
        y = y0 + 58
        for label, value in lines:
            self.draw_text(label, x + pad, y, SIZE_SMALL, C["muted"])
            self.draw_right(self.clip_text(value, SIZE_SMALL, w - 2 * pad - 110),
                            x + w - pad, y, SIZE_SMALL, C["fg"])
            y += 24
        self.draw_text("B close", x + pad, y + 8, SIZE_SMALL, C["muted"])

    def _draw_section_confirm(self, item):
        """The confirm a `danger: True` row must clear before it acts. The body text is the row's
        OWN description, unchanged - it already says what the row does and when to use it in
        plain words (owner ruling 2), so a second, separately-maintained warning line would only
        be a second place for the two to drift apart. No motion anywhere here (SPEC.md:674): the
        only thing that ever changes on this screen is which of No/Yes is boxed, and only on a
        button press."""
        st = self.state
        desc = item["desc"] if "desc" in item else settings.describe(item)
        w = 520
        pad = 20
        lines = wrap_pixels(desc or "", w - 2 * pad, lambda s: self.measure(s, SIZE_SMALL))
        h = min(FOOTER_Y0 - HEADER_Y1 - 16, 108 + len(lines) * 22)
        x, y0 = self.draw_sticker_panel(w, h, item["name"] + "?")
        y = y0 + 58
        for line in lines:
            self.draw_text(line, x + pad, y, SIZE_SMALL, C["fg"])
            y += 22
        y += 10
        yes = st.get("section_confirm_yes", False)
        opts = (("No", not yes), ("Yes", yes))
        # `drop` (the danger colour) for the boxed Yes ONLY on a `danger: True` row - it carries
        # the same colour as that row's own "Asks first" chip. A `confirm`-only row (e.g. power
        # off/restart/sleep) is not dangerous, so its Yes gets `accent` instead: painting it
        # `drop` would tell the owner this is destructive when it is not (ruling 7 - names, and
        # colours, must be true).
        yes_fill = C["drop"] if item.get("danger") else C["accent"]
        ox = x + pad
        for label, boxed in opts:
            tw = self.measure(label, SIZE_ROW) + 24
            if boxed:
                fill = yes_fill if label == "Yes" else C["line"]
                self.rounded_rect(ox, y - 4, tw, 30, fill, radius=8)
                ink = ink_on(fill)
            else:
                ink = C["muted"]
            self.draw_text(label, ox + 12, y + 1, SIZE_ROW, ink)
            ox += tw + 16
        self.draw_text("A choose · B cancel", x + pad, y + 40, SIZE_SMALL, C["muted"])

    def _draw_theme_preview(self, theme, x, y, w, h):
        """A miniature of one look, drawn from THAT theme's own tokens - never by switching the
        live theme, which would repaint the rest of the frame in the wrong colours. Shows its
        surface recipe, not just its palette, so the list previews the DESIGN."""
        def role(name):
            return theme.get(name, theme["surface"])

        self.fill(x, y, w, h, role("bg"))                     # the look's own ground
        pad, gap = 10, 8
        bw = (w - pad * 2 - gap) // 2
        bh = h - pad * 2 - 16
        # The REAL drawing code, pointed at this look instead of the live one - so what the picker
        # shows is what the screen will do, radius and all.
        self.surface("raised", x + pad, y + pad, bw, bh, theme=theme)
        self.surface("selected", x + pad + bw + gap, y + pad, bw, bh, theme=theme)
        sw = w - pad * 2
        for i, key in enumerate(("fg", "muted", "accent", "tag", "ok", "drop")):
            cw = sw // 6
            self.fill(x + pad + i * cw, y + h - pad - 8, cw - 2, 8, role(key))

    def _draw_section_desc(self, item):
        x0, y0 = SECTION_DESC_X0, HEADER_Y1 + 14
        w = SECTION_DESC_X1 - SECTION_DESC_X0
        if item.get("type") == "album":
            self.draw_text(self.clip_text(item["name"], SIZE_ROW, w), x0, y0, SIZE_ROW, C["fg"])
            self.draw_text("%d pictures" % item["count"], x0, y0 + 30, SIZE_SMALL, C["muted"])
            # owner 2026-12-24: no "Shown by Select" line (the row's dot says it) and no "A to
            # turn on or off" (A still does it); only how to open the album
            self.draw_text("Press → to look through this album", x0, y0 + 78, SIZE_SMALL, C["muted"])
            return
        if item.get("type") == "theme":
            theme = ui_theme.THEMES.get(item["key"])
            self.draw_text(self.clip_text(item["name"], SIZE_ROW, w), x0, y0, SIZE_ROW, C["fg"])
            if theme:
                self._draw_theme_preview(theme, x0, y0 + 30, w, 150)
            live = settings.read_state(item, self.app_dir)
            self.draw_text("In use now" if live else "A to use this one",
                           x0, y0 + 192, SIZE_SMALL, C["ok"] if live else C["muted"])
            return
        self.draw_text(self.clip_text(item["name"], SIZE_ROW, w), x0, y0, SIZE_ROW, C["fg"])
        y = y0 + 28
        # "Opens its own screen" (every `app` row) and "Changes here" (every other type) were
        # DELETED 2026-09-16 by owner ruling: the row's own drawing already says both - an `app`
        # row carries the open mark on its right, an in-place row shows its value there - so the
        # chips only restated what the row draws. "Asks first" below stays: nothing else on this
        # screen says a row confirms before it acts. Deleting "Changes here" also took a wrongness
        # with it - a `folder` row fell into its `else` and claimed to change something here, when
        # it only opens a list.
        chips = []
        if item.get("type") == "info":
            # An `info` row changes nothing and goes nowhere, so it never reaches the gate chip
            # below either (owner ruling 7: a name, and a chip, must be true).
            chips = [("Shows facts only", C["muted"])]
        if item.get("danger"):
            # Was "Deletes files", which was false on the rows that reboot, wipe play history
            # or reset an emulator (owner ruling 7: names must be true). Now that EVERY
            # danger row goes through the confirm gate, this states what pressing A does -
            # the same register as the two chips beside it - and the `drop` colour carries
            # the risk. True by construction: the gate is the one dispatch point.
            chips.append(("Asks first", C["drop"]))
        elif item.get("confirm"):
            # Same wording as the danger chip - it is equally true here, the gate is the same
            # one dispatch point - but `accent` instead of `drop`: this row cannot hurt you, so
            # painting it the danger colour would be a false alarm (ruling 7).
            chips.append(("Asks first", C["accent"]))
        cx = x0
        for text, color in chips:
            cw = self.measure(text, SIZE_SMALL) + 12
            self.fill(cx, y, cw, 18, C["line"])
            # the chip's own plate is `line`, and a status colour on it measured as low as 1.2:1 in
            # some skins (found by the Sonique pass, 2026-09-14) - keep the meaning, force it legible
            self.draw_text(text, cx + 6, y + 1, SIZE_SMALL, readable(color, C["line"], 4.5))
            cx += cw + 6
        if chips:
            y += 26
        desc = item["desc"] if "desc" in item else settings.describe(item)
        for line in wrap_pixels(desc or "", w, lambda s: self.measure(s, SIZE_SMALL)):
            self.draw_text(line, x0, y, SIZE_SMALL, C["muted"])
            y += 20
        # The "Replaces: <script name>" line that used to sit here is GONE (owner 2026-09-14): a
        # description says what the row does and when to use it, never which file it came from or
        # what it used to be called. The `replaces` field stays in SECTIONS as a note to whoever
        # maintains the code; it is no longer shown to the person holding the console.


def _current_collection_names(app):
    """Sorted custom-collection names (`es_collections.current`), read through whatever the app
    already exposes (`coll_members`/`game_collections` come from `ui_popups.PopupsMixin`)."""
    if hasattr(app, "coll_members"):
        return list(app.coll_members().keys())
    import es_collections
    return list(es_collections.current(app.app_dir).keys())


def _selftest_draw_box():
    """Run the REAL `_draw_tile` against a recording stand-in and prove what it draws: the Manage
    card lays down no surface and no wash in either cursor state, and an ordinary collection card
    lays down its surface in both (plus the unselected wash at rest).

    The predicate above says what the code intends; this says what the draw loop actually does -
    a box reintroduced inside `_draw_tile` would slip past the predicate assertions untouched."""
    class Rec(object):
        def __init__(self):
            self.drawn = []
            self.alpha = None
            self.thick = None
            self.outlined = None
        def surface(self, role, x, y, w, h):
            self.drawn.append(("box", role))
        def fill(self, x, y, w, h, color):
            self.drawn.append(("wash", None))
        def surface_ground(self, role):
            return (40, 40, 40, 255)
        def art_halo(self, role):
            return (255, 255, 255, 255)
        def icon_inks(self, role):
            return (255, 255, 255, 255), (255, 0, 0, 255)
        def tile_texture(self, stem):
            return "texture" if stem else None
        def tile_mask(self, stem):
            return "mask" if stem else None
        def blit_halo(self, tex, rect, color, alpha):
            self.drawn.append(("halo", color))
            self.alpha = alpha
        def blit_outline(self, tex, rect, color, alpha=255, thick=CUE_OUTLINE_PX):
            self.drawn.append(("outline", color))
            self.alpha = alpha
            self.thick = thick
            self.outlined = tex
        def blit_art(self, tex, rect, color=None, alpha=255):
            # The PICTURE's alpha is what "dims at rest" means, and since 2026-09-16 it is the
            # only place to read it on the boxless card: nothing is drawn around that picture at
            # rest, so there is no outline or halo call to take it from.
            self.alpha = alpha
        def draw_centered(self, text, cx, y, size, color):
            self.drawn.append(("text", color))
        def measure(self, text, size):
            return len(text) * 8
        def clip_text(self, text, size, w):
            return text
        _draw_tile = RowsMixin._draw_tile

    manage = {"key": "manage", "name": "Manage collections", "sub": "Name, picture, remove",
              "tile": "collection-manage", "count": None}
    ordinary = {"key": "custom:Party", "name": "Party", "sub": "12 games",
                "tile": "collection-party", "count": 12}
    for active in (False, True):
        rec = Rec()
        rec._draw_tile(manage, 100, 100, active)
        kinds = [k for k, _ in rec.drawn]
        assert "box" not in kinds and "wash" not in kinds,             ("the Manage card must draw NO box in either state", active, rec.drawn)
        assert "text" in kinds, ("it still draws its name", active)
        # The outline is the SELECTION cue and appears under the cursor ONLY. Drawn at rest too
        # (it was, in `muted`) it put a crisp pale border on the card that should be quietest -
        # on phosphor and neon it pulled MORE attention unselected than selected (owner, on the
        # device 2026-09-16). A cue present in both states is not a cue.
        assert ("outline" in kinds) is active, ("the outline marks SELECTION: drawn under the "
                                                "cursor, never at rest", active, rec.drawn)
        assert "halo" not in kinds, ("the boxless card's border must be the CRISP outline, never "
                                     "the soft artwork shade", active, rec.drawn)
        rec = Rec()
        rec._draw_tile(ordinary, 100, 100, active)
        kinds = [k for k, _ in rec.drawn]
        assert "box" in kinds, ("ordinary collection cards keep their box", active)
        assert ("wash" in kinds) is (not active), ("and their unselected wash at rest only", active)
    # the outline IS the selection on the boxless card: a different colour under the cursor than at
    # rest, which is the only thing that tells the two frames apart besides the lettering.
    rest, sel = Rec(), Rec()
    rest._draw_tile(manage, 100, 100, False)
    sel._draw_tile(manage, 100, 100, True)
    assert not [c for k, c in rest.drawn if k == "outline"], (
        "nothing is drawn around the picture at rest", rest.drawn)
    assert len([c for k, c in sel.drawn if k == "outline"]) == 1, (
        "and exactly one outline under the cursor", sel.drawn)
    # and it must be the SAME treatment as the boxes beside it: the selected outline wears the role
    # this skin paints around a selected CARD, not `tag` (owner, on the device, 2026-09-16 - neon
    # draws pink boxes and the icon came out pale cyan). `Rec` fakes the renderer, never the
    # palette, so this measures the real colour the real draw loop chose.
    sel_outline = [c for k, c in sel.drawn if k == "outline"][0]
    assert sel_outline == lit_ink(C[selected_cue()], C["bg"]), (
        "the selected Manage outline must wear the colour this skin CHANGES to when a card is "
        "selected", selected_cue(), sel_outline)
    # ...and it must be PAINTED like a border: opaque and thick enough to see on a 3.5" panel.
    # Three rounds shipped a soft halo whose outer edge fell to ~8% opacity, each time passing its
    # own checks and each time invisible on the device ("glass - you see nothing"). This is the
    # check that fails loudly if anyone softens it again.
    rec = Rec()
    rec._draw_tile(manage, 100, 100, True)
    assert rec.alpha == 255, ("the SELECTED card's outline is opaque - a border never fades",
                              rec.alpha)
    assert rec.thick >= 2, ("the outline must be thick enough to see on the device, never 1px",
                            rec.thick)
    assert rec.outlined == "mask", (
        "the outline must be drawn from the picture's SILHOUETTE MASK, never the picture - a "
        "colour-mod multiplies, so tinting the picture paints the skin's colour through the "
        "artwork's own dark edges and the border comes out muddy", rec.outlined)
    # and the ordinary cards' artwork must NOT have been dragged along with it - console tiles get
    # the soft shade, which is right for photographic art on a card and must not become a border.
    rec = Rec()
    rec._draw_tile(ordinary, 100, 100, True)
    kinds = [k for k, _ in rec.drawn]
    assert "halo" in kinds and "outline" not in kinds, (
        "a card WITH a box keeps the plain soft artwork shade", rec.drawn)
    assert rec.thick is None, ("no console tile may be outlined", rec.thick)
    # and the second half of the cue: the artwork itself dims at rest, full strength under the
    # cursor - the axis that does not depend on how far apart a skin holds its accent and its
    # muted ink (jade holds them 1.12:1 apart).
    rest, on = Rec(), Rec()
    rest._draw_tile(manage, 100, 100, False)
    on._draw_tile(manage, 100, 100, True)
    assert rest.alpha < on.alpha == 255, ("the Manage artwork dims at rest", rest.alpha, on.alpha)


def _selftest():
    items = [
        {"key": "a", "maker": "Nintendo"}, {"key": "b", "maker": "Nintendo"},
        {"key": "c", "maker": "Sega"}, {"key": "d", "maker": "Sony"},
    ]
    assert wrap_index(0, -1, 4) == 3 and wrap_index(3, 1, 4) == 0 and wrap_index(2, 1, 4) == 3
    assert wrap_index(0, -1, 0) == 0

    assert maker_jump(items, 0, 1) == 2  # Nintendo -> Sega
    assert maker_jump(items, 2, 1) == 3  # Sega -> Sony
    # the vertical stack STOPS at both ends (owner 2026-09-14) while a row still wraps
    assert clamp_row(0, -1, 4) == 0 and clamp_row(3, 1, 4) == 3, "the stack does not wrap"
    assert clamp_row(1, -1, 4) == 0 and clamp_row(1, 1, 4) == 2
    assert wrap_index(0, -1, 8) == 7, "a ROW still wraps"

    assert maker_jump(items, 3, 1) == 0  # Sony -> wraps to Nintendo
    assert maker_jump(items, 0, -1) == 3  # Nintendo -> wraps back to Sony
    assert maker_jump([], 0, 1) == 0

    # D50 (2026-09-16, restated absolutely after the device review): the one unboxed card in the
    # program, in BOTH cursor states. REWRITTEN from the inverted version of an hour earlier, which
    # asserted the opposite under the cursor ("is False when active") - the owner rejected a box in
    # any state, so that expectation is now wrong, not merely stale. If this ever answers True for
    # a real collection, that collection has lost its card; if it answers False for Manage in
    # either state, the cue is gone.
    for active in (False, True):
        assert card_floats({"key": "manage"}) is True, ("Manage is never boxed", active)
        assert card_floats({"key": "encyclopedia"}) is True, ("Encyclopedia follows Manage", active)
        for key in ("favorites", "played", "all", "custom:Party", "snes"):
            assert card_floats({"key": key}) is False, ("ordinary collections stay boxed", key)
    _selftest_draw_box()

    # every row opens centred, first tile included (owner 2026-09-14)
    centre = TRACK_VIEW_W // 2 - TILE_FULL_W // 2
    assert track_offset(0) == centre, "the first tile sits in the middle, not at the left edge"
    assert track_offset(1) == centre - (TILE_FULL_W + TILE_GAP)
    assert track_offset(20) == centre - 20 * (TILE_FULL_W + TILE_GAP)


    # a collection card counts the games that are actually there, not the lines in its file -
    # and it reads only the CONSOLES its own lines name, never the whole library
    index = {"games": [{"id": "nes/A.zip", "system": "nes"}, {"id": "nes/B.zip", "system": "nes"},
                       {"id": "snes/C.zip", "system": "snes"}]}

    class _Coll(object):
        root = "/roms"

        def __init__(self):
            self.asked = []

        def coll_members(self):
            return {"Party": ["/roms/nes/A.zip", "/roms/nes/GONE.zip"], "Empty": []}

        def system_records(self, system):
            self.asked.append(system)
            return [g for g in index["games"] if g["system"] == system]

    coll = _Coll()
    assert collection_counts(coll) == {"Party": 1, "Empty": 0}, "a deleted game is not counted"
    assert coll.asked == ["nes"], ("only the console the collection names was read", coll.asked)
    assert collection_counts(object()) == {}, "no collections to read: no counts"

    # a line that cannot be placed on a console at all: the full read, never a wrong count
    class _Odd(_Coll):
        def coll_members(self):
            return {"Odd": ["/elsewhere/nes/A.zip"]}

    _Odd.index = index
    odd = _Odd()
    assert collection_records(odd, ["/elsewhere/nes/A.zip"]) == index["games"],         "a path outside the rom root falls back to the full read"
    assert odd.asked == [], "and it did not guess a console"

    # every row's cards are one shape now: a picture, a name, and a count line where there is one
    for item in (rows.genre_rows(index)[0], rows.collection_rows(index, [])[0]):
        assert item.get("tile") and not item.get("type_led"), item

    # item 25: the maker is dropped from the card (it's already in the header/tabs) - the sub line
    # now carries year · count, one line where two used to be, so (name 2 lines + sub) still fits
    # the face-to-bottom budget on the active tile with room to spare
    long_rows = rows.console_rows({"systems": {"wonderswancolor": {"count": 1234, "bytes": 5000000}}})
    assert long_rows[0]["sub"] == "2000 · 1234 games"
    budget = TILE_FULL_H - TILE_FACE_H
    used = 8 + 2 * 24 + 2 + 20 + 18  # gap, 2 name lines, gap, the descriptor line, the count line
    assert used <= budget, "the count line no longer fits below a two-line name"

    # Card geometry (owner 2026-09-14). The card must fit the track band vertically, the art must
    # fit the face, and enough of each neighbour must stay on screen to read as a row.
    assert TILE_FULL_H <= TRACK_Y1 - TRACK_Y0, "the card must fit between the tabs and the strip"
    assert TILE_ART_H + 24 <= TILE_FACE_H, "the art must fit its face with air around it"
    assert TILE_ART_W > 163, "the art must be bigger than the 192px-card version it replaced"
    neighbour_visible = (TRACK_VIEW_W - TILE_FULL_W) // 2 - TILE_GAP
    assert neighbour_visible > TILE_FULL_W // 2, "over half of each neighbour must stay visible"

    # B1 (2026-09-15): which value pickers earn a busy screen. `stage` alone is NOT the test -
    # an Emulators row has no `stage` key and still returns at once. The rule itself lives in
    # `settings.blocks()`, beside the `apply()` whose dispatch it reads; these checks are here
    # because this is the file that has to get the answer right.
    B = settings.blocks
    assert B({"type": "choice", "set": ["cmd0", "cmd1"]}) is True, "a non-staged picker shells out"
    assert B({"type": "choice", "set": ["c"], "stage": True}) is False, "a staged picker returns at once"
    assert B({"type": "choice", "setting": ("a.emulator", "a.core")}) is False, "an Emulators row writes a file"
    assert B({"type": "choice", "setting": "x", "set": ["c"]}) is False, "`setting` wins in apply()"
    assert B({"type": "choice"}) is False, "a picker with no apply never blocks"
    assert B({"type": "folder", "set": ["c"]}) is False, "a folder opens a list, it applies nothing"
    # ...and the same rule against the rows that actually ship, so a change to SECTIONS that makes
    # a fast row slow (or the reverse) fails here instead of on the owner's screen.
    seen = set()
    for key, blocks in (("brightness", True), ("volume", True), ("sound_output", True),
                        ("device_model", False), ("led", False)):
        live = settings._find_item(key)
        if live is None:
            continue            # renamed by another seat: skipped, and the vacuity check below bites
        assert B(live) is blocks, key
        seen.add(blocks)
    assert seen == set((True, False)), "the live settings.blocks() check went vacuous - re-point it"

    # B1b (2026-09-16): and wherever a busy screen goes up, the repaint that keeps its cassette
    # TURNING goes with it. `settings.apply()` blocks for 25-120 s on these two rows and painted
    # nothing while it did, so the owner saw a still picture and read the console as hung. The
    # tick reaches `settings` as a CALLBACK (that file must import with no PySDL2), which means a
    # dropped `progress=` here is invisible everywhere else - hence this check, on the call sites
    # themselves. The rule is one line: a busy screen up means a tick passed, and no busy screen
    # means NO tick, because a tick with the settings list on screen paints the cassette over it.
    class _Applies(RowsMixin):
        def __init__(self):
            self.state = {"section_state": {}, "cursor": {"section": 0},
                          "section_items": [], "section_path": []}
            self.app_dir = "."
            self.busy = []
            self.ticked = []

        def draw_busy(self, text=None, frac=None):
            self.busy.append(text)

        def tick_loading(self, text=None, frac=None):
            self.ticked.append(text)

        def set_notice(self, text, color=None):
            pass

    real_apply, real_state_after = settings.apply, settings.state_after
    passed = []

    def _record_apply(item, value, app_dir, progress=None):
        """Stands in for the real apply: records the tick it was handed and nothing else runs."""
        passed.append(progress)
        return "now"

    settings.apply = _record_apply
    settings.state_after = lambda result, item, app_dir: 0
    try:
        slow_pick = {"key": "brightness", "name": "Brightness", "type": "choice",
                     "set": ["c0", "c1"], "opts": ["Low", "High"]}
        screen = _Applies()
        screen._set_choice(slow_pick, 1)
        assert screen.busy and passed[-1] == screen.tick_loading, \
            ("a blocking picker puts the busy screen up AND hands it the tick", passed)

        # the Emulators picker stages a file and returns at once, with the SETTINGS LIST on
        # screen: no busy screen, so no tick - one would paint the cassette over the list.
        fast_pick = {"key": "emu_snes", "name": "Super Nintendo", "type": "choice",
                     "setting": ("snes.emulator", "snes.core"), "values": [("a", "b")],
                     "opts": ["Default"]}
        screen = _Applies()
        screen._set_choice(fast_pick, 0)
        assert not screen.busy and passed[-1] is None, \
            ("a staging picker draws no busy screen, so it passes no tick", passed)

        # the switch - the longest wait in the program - always has the screen up, so always ticks
        screen = _Applies()
        screen.state["section_state"]["wifi"] = False
        screen._perform_section_item({"key": "wifi", "name": "Wi-Fi", "type": "switch"})
        assert screen.busy and passed[-1] == screen.tick_loading, \
            ("the Wi-Fi switch hands the tick in too", passed)
    finally:
        settings.apply, settings.state_after = real_apply, real_state_after

    # B2: the busy screen is painted as many times as the main loop settles for. That now lives
    # in `App.draw_busy` (app.py) where every caller reaches it, so there is nothing left to check
    # from this file - `app.py --selftest` covers it, and this file no longer has its own copy.

    # R1.1 + D60 (2026-09-16): a picking row does BOTH - A opens the pop-up list, ←/→ still step
    # the value. That contract is the whole point of D60, so it is checked end to end here:
    # which press opens the list, where its cursor lands, that it wraps, that A writes the line
    # the cursor is on and closes, that B closes writing nothing, and that a sideways press on the
    # SAME row never opens the list and does write. `_set_choice` is stubbed because it is the one place BOTH routes
    # write through (the sideways step checked below goes through the same stub), so recording
    # its calls proves the routes agree without touching es_settings.cfg.
    class _Pick(RowsMixin):
        def __init__(self):
            self.state = {"section_state": {}, "cursor": {"section": 0},
                          "section_items": [], "section_path": []}
            self.written = []

        def _set_choice(self, item, new_val):
            self.written.append((item["key"], new_val))

    emu = {"key": "emu_n64", "name": "Nintendo 64", "type": "choice", "pick": True,
           "opts": ["standalone-Glide64mk2 (glide64mk2)", "standalone-GlideN64 (gliden64)",
                    "RetroArch (mupen64plus_next_libretro)"],
           "default_index": 0}
    plain = {"key": "brightness", "name": "Brightness", "type": "choice",
             "opts": ["1", "2", "3"], "default_index": 0}

    p = _Pick()
    p.state["section_items"] = [emu]
    p._activate_section_item(emu)
    assert p.state["section_pick"] is emu, "A on an Emulators row opens the list, it does not step the value"
    assert p.written == [], "...and opening a list writes nothing"
    assert p.state["section_pick_cursor"] == 0, (
        "nothing written to es_settings.cfg yet, so the cursor opens on the console's default")
    p.handle_section("DOWN")
    p.handle_section("DOWN")
    assert p.state["section_pick_cursor"] == 2
    p.handle_section("DOWN")
    assert p.state["section_pick_cursor"] == 0, "the list wraps, like every other list here"
    p.handle_section("UP")
    assert p.state["section_pick_cursor"] == 2
    p.handle_section("A")
    assert p.written == [("emu_n64", 2)], ("A writes the line the cursor is on", p.written)
    assert not p.state["section_pick"], "...and the list closes"

    # D60, the contract, on the REAL button path (`handle_section`, which is where A and ←/→ are
    # told apart): on a picking row ←/→ STEP the value and write, and never open the list. A and
    # RIGHT were the same press until D60 - both reached here as direction 1 - so this is the
    # check that fails if that distinction is ever lost again.
    p.state["section_state"]["emu_n64"] = 1
    p.handle_section("RIGHT")
    assert not p.state.get("section_pick"), "←/→ step the value on a picking row, they do not open the list"
    assert p.written[-1] == ("emu_n64", 2), ("→ steps forward from the option in force", p.written)
    p.handle_section("LEFT")
    assert not p.state.get("section_pick") and p.written[-1] == ("emu_n64", 0), (
        "← steps back", p.written)
    # ...and A on that same row still opens the list and writes nothing, then B closes it, also
    # writing nothing. Both routes on one row is the ruling.
    before = list(p.written)
    p.handle_section("A")
    assert p.state["section_pick"] is emu and p.written == before, (
        "A opens the list and writes nothing", p.written)
    p.handle_section("B")
    assert not p.state["section_pick"] and p.written == before, "B closes, changing nothing"

    # ...and a row with no `pick` at all is unchanged: A steps it forward, as it has since
    # 2026-09-14 (A is the one button that always acts).
    p.state["section_items"] = [plain]
    p.handle_section("A")
    assert not p.state.get("section_pick") and p.written[-1] == ("brightness", 1), p.written

    # the pop-up's panel, at a full window plus its hint line, fits between the header and the
    # footer - draw_sticker_panel does not clamp its height, so this is the only thing that stops
    # a bigger list running off the bottom of the owner's screen
    assert 58 + SECTION_PICK_ROWS_VISIBLE * SECTION_PICK_ROW_H + 34 <= FOOTER_Y0 - HEADER_Y1 - 16,         "the emulator pop-up runs past the footer"
    assert visible_window(0, 30, SECTION_PICK_ROWS_VISIBLE) == (0, SECTION_PICK_ROWS_VISIBLE)

    # B3: the manage-pick list scrolls, and its two hint lines still fit below a full window
    # D49 (2026-09-16): "Add collection" is the menu's FIRST row, and the menu exists even with
    # no collections of the owner's own - that empty case is the ONLY way to make a first one.
    assert manage_pick_rows([]) == [ADD_COLLECTION], "the menu is never empty"
    assert manage_pick_rows(["Kids", "Party"]) == [ADD_COLLECTION, "Kids", "Party"]
    assert visible_window(0, 30, MANAGE_ROWS_VISIBLE) == (0, MANAGE_ROWS_VISIBLE)
    assert visible_window(29, 30, MANAGE_ROWS_VISIBLE) == (30 - MANAGE_ROWS_VISIBLE, 30)
    list_bottom = TRACK_Y0 + 20 + MANAGE_ROWS_VISIBLE * MANAGE_ROW_H
    assert list_bottom + 30 + SIZE_SMALL + 4 <= FOOTER_Y0, "the hints below the list run off-screen"

    # ---- the landing screen reads NEITHER the records nor the whole index (2026-09-15) -------
    # Three things must hold at once and only one of them is about the numbers: the rows must be
    # IDENTICAL to the ones the full record read builds; building them must not read a single
    # record; and a launch right after a game was played must not either - that last one IS the
    # 7.3 s first launch this layout exists to remove. All three are COUNTED here, on a real rom
    # tree with real slice files, rather than assumed.
    import shutil as _shutil
    import tempfile as _tempfile
    import time as _time

    class _Landing(RowsMixin):
        """Just enough of App for rows_data(): the same three readers, each one counted."""

        coll_icons = {"Party": "dice"}

        def __init__(self, app_dir, root, members):
            self.app_dir = app_dir
            self.root = root
            self._members = members
            self._index = None
            self._summary = None
            self._coll_version = 0
            self._rows_cache_key = None
            self.index_loads = 0        # the FULL read - every record in the library
            self.skeleton_loads = 0     # the per-system summaries, no record
            self.systems_read = []      # one console's slice files

        @property
        def index(self):
            if self._index is None:
                self._index = library.load_index(self.app_dir, self.root)
                self.index_loads += 1
            return self._index

        def _load_skeleton(self, force=()):
            self.skeleton_loads += 1
            return library.refresh_index(self.app_dir, self.root, force=force)

        def system_records(self, system):
            self.systems_read.append(system)
            got = library.load_system(self.app_dir, self.root, system)
            if got is None:
                return [g for g in self.index.get("games", []) if g.get("system") == system]
            return got

        def coll_members(self):
            return self._members

        def album_list(self):
            return []

        def forget_albums(self):
            pass

    _tmp = _tempfile.mkdtemp(prefix="rowstack-landing-")
    _old_coll = os.environ.get("JSM_COLLECTIONS_DIR")
    try:
        coll_dir = os.path.join(_tmp, "collections")
        roms = os.path.join(_tmp, "roms")
        os.makedirs(coll_dir)
        os.environ["JSM_COLLECTIONS_DIR"] = coll_dir
        # several genres, two favourites (both spellings), two played games, one game with no
        # genre at all - the same shape library.py's own summary fixture uses
        tree = {
            "snes": [("SF2.zip", "Fighting", "true", 3), ("SMW.zip", "Platformer", "", 0)],
            "psx": [("T.chd", "Fighting", "true", 1)],
            "gb": [("Z.gb", "", "", 0)],
            "n64": [("A.z64", "Racing", "", 2), ("B.z64", "Racing", "", 5)],
            "gx4000": [("C.cpr", "", "", 0)],   # unplayed: Amstrad GX4000 sorts before Game Boy
            "nes": [],    # a folder with no game: `empty` in the summaries, no card row
        }
        for sysname, entries in tree.items():
            sysdir = os.path.join(roms, sysname)
            os.makedirs(sysdir)
            xml = []
            for fn, genre, fav, plays in entries:
                with open(os.path.join(sysdir, fn), "wb") as f:
                    # over rows.MIN_SYSTEM_BYTES, or the console row hides the system and the
                    # summary (which uses that same filter) no longer matches the full records.
                    f.write(b"x" * 4096)
                xml.append("<game><path>./%s</path><name>%s</name><genre>%s</genre>"
                           "<favorite>%s</favorite><playcount>%d</playcount></game>"
                           % (fn, fn, genre, fav or "false", plays))
            with open(os.path.join(sysdir, "gamelist.xml"), "w", encoding="utf-8",
                      newline="\n") as f:
                f.write("<gameList>%s</gameList>\n" % "".join(xml))

        # "Party"'s second line names a game that has been deleted since - the card must say 1
        members = {"Party": [es_collections.game_path(roms, "snes/SF2.zip"),
                             es_collections.game_path(roms, "snes/GONE.zip")],
                   "Empty": []}
        cfg = os.path.join(coll_dir, "custom-Party.cfg")
        with open(cfg, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(members["Party"]) + "\n")

        app = _Landing(_tmp, roms, members)
        data = app.rows_data()
        assert app.skeleton_loads == 1, "nothing on disk yet: the summaries must be built"
        assert app.index_loads == 0, "and not one game record was read to build them"
        assert app.systems_read == ["snes"], \
            ("only the console the collection names was read", app.systems_read)
        assert os.path.isfile(os.path.join(_tmp, library.SUMMARY_NAME)), \
            "the summary goes beside the other data files"

        # the reference: the rows the FULL record read builds, which is what the owner sees today
        full = library.load_index(_tmp, roms)
        ref_names = sorted(members)
        have = set(es_collections.game_path(roms, g["id"]) for g in full["games"])
        ref_counts = dict((n, sum(1 for p in paths if p in have))
                          for n, paths in members.items())
        assert ref_counts == {"Party": 1, "Empty": 0}, ref_counts
        reference = [
            {"key": "genres", "label": "Genres", "items": rows.genre_rows(full)},
            {"key": "collections", "label": "Collections",
             "items": rows.collection_rows(full, ref_names, app.coll_icons, ref_counts)},
            {"key": "consoles", "label": "Consoles",
             "items": ([{"key": "encyclopedia", "maker": "Encyclopedia",
                         "name": "Encyclopedia",
                         "tile": "ui-encyclopedia"}] + rows.console_rows(full)),
             "home": True},
        ]
        assert data[:3] == reference, "the summary must build the SAME cards as the records"
        assert data[2]["items"][0]["key"] == "encyclopedia", \
            "the Encyclopedia card is row 0 of Consoles"
        assert card_floats(data[2]["items"][0]) is True, "Encyclopedia is a floating tool card"
        assert data[3]["key"] == "system", "the System row is untouched - it has no counts"

        # ...and now the one that matters: a fresh launch with that summary on disk draws the same
        # four rows without reading a record, a slice or even the summaries.
        cold = _Landing(_tmp, roms, members)
        assert cold.rows_data() == data, "same rows, cold, from the summary alone"
        assert (cold.index_loads, cold.skeleton_loads, cold.systems_read) == (0, 0, []), \
            "the landing screen went to disk for records - that IS the bug"
        assert cold._index is None, "and it did not so much as hold them"

        # ...nor does opening a System card on that start, the first one included (owner
        # 2026-12-24, AC-2400): the Emulators card and Speed per console need only which consoles
        # hold a game and how many each has played, the summaries' own numbers.
        _selftest_cards_read_no_record(cold, _tmp, roms)

        # THE ONE THIS LAYOUT EXISTS FOR: a gamelist that moved is a game played. It must send the
        # screen back to the per-system SUMMARIES - never to the 15,588 records, which is what made
        # the first launch after a game 7.3 s against 4.4 s for every other launch.
        gl = os.path.join(roms, "snes", "gamelist.xml")
        os.utime(gl, (_time.time() + 60, _time.time() + 60))
        stale = _Landing(_tmp, roms, members)
        stale.rows_data()
        assert stale.skeleton_loads == 1, "a moved gamelist must rebuild the summary"
        assert stale.index_loads == 0, "and it must NOT read the records to do it"

        # that rebuild wrote a fresh summary, so the next launch is cold again
        warm = _Landing(_tmp, roms, members)
        assert warm.rows_data() == data and (warm.index_loads, warm.skeleton_loads) == (0, 0)

        # a collection file that moved changes a count that lives ONLY in the summary
        os.utime(cfg, (_time.time() + 120, _time.time() + 120))
        moved = _Landing(_tmp, roms, members)
        moved.rows_data()
        assert moved.skeleton_loads == 1 and moved.index_loads == 0, \
            "a moved collection file must rebuild the summary, still without the records"

        # a slice file that has gone missing: the rows are still RIGHT, rebuilt on the way
        _shutil.rmtree(os.path.join(_tmp, library.SLICES_DIR, "snes"))
        os.remove(os.path.join(_tmp, library.SUMMARY_NAME))
        broken = _Landing(_tmp, roms, members)
        assert broken.rows_data() == data, "a missing slice must never shorten a card's count"

        # review.md finding 5: one stale line in a custom-*.cfg - a console that has left the
        # card, or a path written under another rom root - used to send the WHOLE landing screen
        # to the full record read, which is the cost this layout exists to remove.
        stale_members = dict(members)
        stale_members["Ghost"] = [es_collections.game_path(roms, "megadrive/Sonic.md"),
                                  "/storage/roms/snes/SF2.zip"]
        with open(os.path.join(coll_dir, "custom-Ghost.cfg"), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write("\n".join(stale_members["Ghost"]) + "\n")
        os.remove(os.path.join(_tmp, library.SUMMARY_NAME))
        ghost = _Landing(_tmp, roms, stale_members)
        gdata = ghost.rows_data()
        assert ghost.index_loads == 0,             "a collection line naming an absent console must not trigger the full read"
        assert ghost.systems_read == ["snes"],             ("only the consoles that are actually on the card were read", ghost.systems_read)
        counts = dict((i["name"], i.get("count"))
                      for i in gdata[1]["items"] if i.get("name") in ("Ghost", "Party"))
        assert counts == {"Ghost": 0, "Party": 1}, counts
        os.remove(os.path.join(coll_dir, "custom-Ghost.cfg"))
        _Landing(_tmp, roms, members).rows_data()   # back to the plain set: summary written again

        # the cache: a second call changes nothing and re-reads nothing
        again = _Landing(_tmp, roms, members)
        first = again.rows_data()
        assert again.rows_data() is first, "the rows cache still holds between frames"
        assert (again.index_loads, again.skeleton_loads) == (0, 0)
    finally:
        if _old_coll is None:
            os.environ.pop("JSM_COLLECTIONS_DIR", None)
        else:
            os.environ["JSM_COLLECTIONS_DIR"] = _old_coll
        _shutil.rmtree(_tmp, ignore_errors=True)

    _selftest_albums_card()
    print("ui_rows selftest OK")
    return True


def _selftest_cards_read_no_record(app, app_dir, roms):
    """Opening every System card on a start that has read no record: still no record read, and the
    Emulators card and Speed per console list the same rows, in the same order, as when they were
    handed the full index (before 2026-12-24) - only consoles that hold a game, most played first,
    the unplayed ones by readable name. `app` is `_selftest`'s counted landing screen; its
    fixture has n64 (2 played), psx and snes (1 each), gb and gx4000 (none played) and nes (no
    game); es_systems.cfg also declares gba, which has no folder."""
    es_systems = os.path.join(app_dir, "es_systems.cfg")
    with open(es_systems, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0"?>\n<systemList>\n' + "".join(
            '<system><name>%s</name><path>/roms/%s</path><command>%%GOVERNOR%% run</command>'
            '<emulators><emulator name="one"><cores><core>a</core></cores></emulator>'
            '<emulator name="two"><cores><core>b</core></cores></emulator></emulators></system>\n'
            % (s, s) for s in ("gb", "gba", "gx4000", "n64", "nes", "psx", "snes"))
            + '</systemList>\n')
    old_env = dict((k, os.environ.get(k)) for k in ("JSM_ES_SYSTEMS", "JSM_ES_SETTINGS"))
    os.environ["JSM_ES_SYSTEMS"] = es_systems
    os.environ["JSM_ES_SETTINGS"] = os.path.join(app_dir, "no-es_settings.cfg")
    emulators = next(s for s in settings.SECTIONS if s["key"] == "emulators")
    speed = settings._find_item("gov_consoles")
    kept = (emulators["items"], speed["items"])
    try:
        app.state = {"screen": "rows", "stack": [], "cursor": {}}
        for section in settings.SECTIONS:
            app.enter_section(section)
            assert (app.index_loads, app._index) == (0, None), \
                ("opening the %s card read every game record: the first card's wait" % section["key"])
        after = ([dict(r) for r in emulators["items"]], [dict(r) for r in speed["items"]])
        # what the cards showed when they were handed every record
        settings.refresh_themes(library.load_index(app_dir, roms))
        before = (emulators["items"], speed["items"])
        assert after == before, ("the same rows as from the full index", after, before)
        order = ["n64", "psx", "snes", "gx4000", "gb"]
        assert [r["key"] for r in after[0]] == ["emu_" + s for s in order] + ["resets"], after[0]
        assert [r["key"] for r in after[1]] == ["gov_" + s for s in order], after[1]
    finally:
        emulators["items"], speed["items"] = kept
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _selftest_albums_card():
    """The Albums card (owner ask 2026-12-24): one row per album, then Seconds per picture; ← and →
    step the seconds through albums.SAVER_SECONDS, lower and higher, held at 2 and at 60."""
    class _Card(RowsMixin):
        def __init__(self):
            self.state = {"section": settings.SECTIONS[0], "section_state": {}, "cursor": {"section": 0},
                          "section_items": [], "section_path": []}
            self.app_dir, self.saver_seconds, self.saved = ".", 2, []

        def _load_skeleton(self):
            return None             # no summaries: the console cards degrade, nothing is hidden

        def album_list(self):
            return [{"name": n, "dir": "", "pictures": ["a.png"], "loading": []} for n in (albums.STANDARD, "Mario")]

        def forget_albums(self):
            pass

        def save_prefs(self):
            self.saved.append(self.saver_seconds)

    card = _Card()
    assert card.state["section"]["key"] == "albums"
    card._load_section_items()
    assert [i.get("type") for i in card.state["section_items"]] == ["album", "album", "seconds"], \
        ("the album rows first, then the card's fixed rows", card.state["section_items"])
    card.state["cursor"]["section"] = 2
    steps = []
    for press, start in (("LEFT", 2), ("RIGHT", 2), ("RIGHT", 3), ("LEFT", 5), ("RIGHT", 60), ("LEFT", 60)):
        card.saver_seconds = start
        card.handle_section(press)
        steps.append(card.saver_seconds)
    assert steps == [2, 3, 5, 3, 60, 30], \
        ("← lowers, → raises, one step; no wrap at 2 s (the owner's minimum) or at 60 s", steps)
    assert card.saved == steps, "every step is saved"


if __name__ == "__main__":
    import sys
    sys.exit(0 if _selftest() else 1)
