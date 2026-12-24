"""JSM — full-screen PySDL2 game browser/marker for the R36H (ArkOS).

Python 3.7.5 only. Imports `library.py` (same folder) for the scan/marks API.
One module-level state dict, plain functions per screen, one draw() dispatch,
one handle() dispatch. See SPEC.md for the contract, DESIGN.md for the look.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import argparse
import ctypes
import time
import traceback

APP_DIR = os.path.dirname(os.path.abspath(__file__))

# ---- SDL import (device path first, per the proven probe) -----------------
import sdl_lookup  # noqa: E402  (beside this file; imports no sdl2, and must come before the first)
_PM_EXLIBS = "/roms/tools/PortMaster/exlibs"
if os.path.isdir(_PM_EXLIBS) and _PM_EXLIBS not in sys.path:
    sys.path.insert(0, _PM_EXLIBS)

with sdl_lookup.fast_sdl_lookup():     # PySDL2's library search, fast (sdl_lookup.py)
    import sdl2
    import sdl2.sdlttf as ttf
    import sdl2.sdlimage as simg

sys.path.insert(0, APP_DIR)
import durable_write  # noqa: E402  (the one function that replaces a file: the boot picture)
import library  # noqa: E402  (needs sys.path set above first)
import franchises  # noqa: E402  (franchise filter: the catalog matched against game names)
import labels  # noqa: E402  (proper names for systems and Health finding kinds)
import albums  # noqa: E402  (the Picture show's albums and every loading screen: System > Albums)
import boot_frame  # noqa: E402  (the early picture: the next start's loading screen as a screen-buffer file)
import prefs  # noqa: E402  (R1/R2 presets, last list across launches)
import es_collections  # noqa: E402  (stage() for favorite/setting/played pending ops)
import settings  # noqa: E402  (the System row's data + read/apply, for open_jsm/launch_script)
import rows as rows_data  # noqa: E402  (COLLECTION_ICONS: the marks a collection can wear)
from ui_health import HealthMixin  # noqa: E402  (Health pick/run screens, Fix entry)
from ui_rounds import RoundsMixin  # noqa: E402  (tick list -> confirm -> done: Delete tagged and Fix)
from ui_rows import ADD_COLLECTION, RowsMixin, manage_pick_rows  # noqa: E402  (the rows/section screens)
from ui_gpage import GamesPageMixin  # noqa: E402  (the gpage/gfilters/gsort screens)
import ui_theme  # noqa: E402  (module import too: App.set_theme needs ui_theme.set_theme/current_theme)
from ui_theme import (  # noqa: E402  (the look: tokens, grid, themed drawing)
    C, DETAIL_ART_Y, DETAIL_LINE_H, FOOTER_Y0, HEADER_Y0, HEADER_Y1, HEIGHT, MARGIN_L, MARGIN_R, SIZE_CARD,
    NUM_COL_R, PANEL_ROW_H, ROW_H, ROWS_VISIBLE, ROWS_Y0, ROWS_Y1, SCROLL_X0, SCROLL_X1, SIZE_ROW, SIZE_SMALL,
    SIZE_TITLE, TAG_ICONS, WIDTH, ThemeMixin, ink_on, visible_window, wrap_pixels)
from ui_popups import HELP, TEXT_KEYS, PopupsMixin, trigger_event  # noqa: E402  (tags, collections, picker, help)
from ui_reports import ReportsMixin  # noqa: E402  (Reports browser)

# How many consecutive frames one change paints. The panel shows one of several buffers, so a
# single paint can land on one the display is not showing (owner report 2026-09-14).
SETTLE_FRAMES = 3

ES_SYSTEMS_CFG = "/etc/emulationstation/es_systems.cfg"
# The save step, run the MOMENT a game ends (`App.save_staged`) instead of at the next start.
# The shell function behind `--save` is the one save this program has: it holds the `pidof
# emulationstation` guard, `sudo -u ark` (the collections and es_settings.cfg live in ark's home
# on the ext4 partition, where a root-owned rewrite would lock EmulationStation out of its own
# files) and `timeout 60`. Never reimplemented here - this path, RowStack.sh's own start-up
# safety net and the Start menu's Turn off / Restart rows all call that one function.
SAVE_CMD = ["/roms/tools/RowStack.sh", "--save"]


def _launcher_path(here):
    """Where `RowStack.sh` actually is, or None. ⚠ It sits BESIDE app.py in the vault and ONE LEVEL
    ABOVE it on the console (`/roms/tools/RowStack.sh`, with the program in `/roms/tools/RowStack/`)
    - the selftests that read the shell function looked only beside app.py and so failed on the
    device, where the checks matter most (2026-09-15). Both places, then give up quietly."""
    for path in (os.path.join(here, "RowStack.sh"),
                 os.path.join(os.path.dirname(here), "RowStack.sh")):
        if os.path.isfile(path):
            return path
    return None
# The Python side's own cap on that call, above the 60 s `timeout` INSIDE the shell
# function's sudo, so the inner cap always fires first and this one only catches a sudo or a
# shell that hangs before the applier ever starts.
SAVE_TIMEOUT = 75.0
# The exit code that shell function returns when it refuses because EmulationStation is
# running (the BaRT rescue path). Nothing was saved - see `save_staged`.
SAVE_SKIPPED = 3
NOTICE_SECONDS = 2.0
# Wi-Fi/restart reads are expensive (nmcli, a file read) - never per frame.
# ⚠ PAIRED WITH `settings._CACHE_TTL` (20 s), AND THE TWO MUST NEVER BE EQUAL. They were both 5.0
# until 2026-09-15, so every poll expired the cache on exactly the beat it ran and never once hit
# it: `settings.wifi_on()` costs 0.105 s measured on the device, and it forked an `nmcli` process
# every 5 seconds forever, blanked screen included. The poll interval MUST stay comfortably under
# the cache's life, so a refresh's repeated reads are free and only the first one pays. Do not
# "tidy" these two numbers back together.
STATUS_REFRESH_SECONDS = 15.0

FILTER_DEFAULT = {"genre": None, "franchise": None, "played": "any", "picture": "any",
                  "desc": "any", "tag": []}
SORT_DEFAULT = {"key": "size", "dir": -1}
SORT_FIELDS = ("name", "size", "lastplayed", "playcount")

BUTTON_MAP = {
    sdl2.SDL_CONTROLLER_BUTTON_A: "A",
    sdl2.SDL_CONTROLLER_BUTTON_B: "B",
    sdl2.SDL_CONTROLLER_BUTTON_X: "X",
    sdl2.SDL_CONTROLLER_BUTTON_Y: "Y",
    sdl2.SDL_CONTROLLER_BUTTON_LEFTSHOULDER: "L1",
    sdl2.SDL_CONTROLLER_BUTTON_RIGHTSHOULDER: "R1",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_UP: "UP",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_DOWN: "DOWN",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_LEFT: "LEFT",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_RIGHT: "RIGHT",
    sdl2.SDL_CONTROLLER_BUTTON_START: "START",
    sdl2.SDL_CONTROLLER_BUTTON_BACK: "SELECT",
    # Item 27: pressing the RIGHT STICK opens the controls menu. The pad's own mapping line in the
    # database RowStack.sh exports carries it:
    #   190000004b4800000011000000010000,GO-Super Gamepad,...,leftstick:b14,rightstick:b15,...
    #   (/roms/tools/PortMaster/gamecontrollerdb.txt, line 13)
    sdl2.SDL_CONTROLLER_BUTTON_RIGHTSTICK: "R3",
    sdl2.SDL_CONTROLLER_BUTTON_LEFTSTICK: "L3",
}
KEY_MAP = {
    sdl2.SDLK_UP: "UP", sdl2.SDLK_DOWN: "DOWN", sdl2.SDLK_LEFT: "LEFT", sdl2.SDLK_RIGHT: "RIGHT",
    sdl2.SDLK_RETURN: "A", sdl2.SDLK_BACKSPACE: "B",
    sdl2.SDLK_x: "X", sdl2.SDLK_y: "Y",
    sdl2.SDLK_q: "L1", sdl2.SDLK_w: "R1", sdl2.SDLK_e: "L2", sdl2.SDLK_r: "R2",
    sdl2.SDLK_ESCAPE: "SELECT", sdl2.SDLK_SPACE: "START",
    sdl2.SDLK_m: "R3", sdl2.SDLK_n: "L3",  # PC harness stand-ins: no sticks to press
}
# L2/R2 are trigger AXES in SDL's controller layer, not buttons (SPEC.md § v2 › Buttons)
TRIGGER_MAP = {
    sdl2.SDL_CONTROLLER_AXIS_TRIGGERLEFT: "L2",
    sdl2.SDL_CONTROLLER_AXIS_TRIGGERRIGHT: "R2",
}

# ---- held-direction auto-repeat -------------------------------------------
# Hold UP or DOWN and the cursor keeps moving: nothing for REPEAT_DELAY, then one
# more dispatch every REPEAT_INTERVAL until the button is released. Tune both here.
REPEAT_DELAY = 0.40       # seconds held before the FIRST repeat (guards against a nudge repeating)
REPEAT_INTERVAL = 0.07    # seconds between repeats after that (~14 rows/second)
# ⚠ UP/DOWN ONLY, and this is a safety rule, not a feel preference. LEFT/RIGHT on a settings row
# CHANGE a value and apply it immediately - brightness, volume, sound output, both speed limits go
# straight to the hardware, and Front light colour RESTARTS the console. A repeating sideways press
# would race those. A/B/START/SELECT/L*/R* fire actions (a repeating SELECT reopens the picture
# show). Up/down only move a cursor, so they are the only safe ones.
REPEATABLE = ("UP", "DOWN")


# ---- pure helpers (covered by --selftest, no SDL needed) -------------------

def right_x(text_w, right_edge):
    """x to draw text of pixel width text_w so it ends flush at right_edge
    (`number-tabular` — fixed x, right-aligned so digits line up)."""
    return right_edge - text_w


def scrollbar_thumb(top, visible, total, track_h, min_h=12):
    """Thumb (height, y-offset-in-track) or None when everything fits and no
    scrollbar is needed."""
    if total <= visible or total <= 0:
        return None
    thumb_h = max(min_h, int(track_h * visible / float(total)))
    span = track_h - thumb_h
    denom = max(1, total - visible)
    thumb_y = int(span * (top / float(denom)))
    return thumb_h, thumb_y


def notice_expired(expires_at, now):
    """True once a transient footer notice (self.notice = (text, expires_at))
    should stop being shown."""
    return now >= expires_at


# ---- the four names sdl2.ext was imported for ---------------------------
# `import sdl2.ext` pulls the whole extension package in: resources (urllib.request, http.client,
# email, zipfile, tarfile), pixelaccess (numpy where present), bitmapfont, uisystem, msgbox,
# spritesystem, ebs. Measured 198 ms against 54 ms for bare sdl2 on the PC, est. ~1.4 s on the
# device (out/perf-startup.md row 3, 2026-09-14) - and Row Stack called exactly four of its names.
# These two wrappers replace them while keeping `.sdlrenderer`, `.clear()`, `.present()`,
# `.destroy()` and `.close()` exactly as they read before: no other module changes.


class _Window(object):
    def __init__(self, title, size, flags):
        self.window = sdl2.SDL_CreateWindow(
            title.encode("utf-8"), sdl2.SDL_WINDOWPOS_UNDEFINED, sdl2.SDL_WINDOWPOS_UNDEFINED,
            size[0], size[1], flags)
        if not self.window:
            raise RuntimeError("SDL_CreateWindow failed")

    def close(self):
        if self.window:
            sdl2.SDL_DestroyWindow(self.window)
            self.window = None


class _Renderer(object):
    def __init__(self, window, flags):
        self.sdlrenderer = sdl2.SDL_CreateRenderer(window.window, -1, flags)
        if not self.sdlrenderer:
            raise RuntimeError("SDL_CreateRenderer failed")

    def clear(self, color):
        sdl2.SDL_SetRenderDrawColor(self.sdlrenderer, color[0], color[1], color[2],
                                    color[3] if len(color) > 3 else 255)
        sdl2.SDL_RenderClear(self.sdlrenderer)

    def present(self):
        sdl2.SDL_RenderPresent(self.sdlrenderer)

    def destroy(self):
        if self.sdlrenderer:
            sdl2.SDL_DestroyRenderer(self.sdlrenderer)
            self.sdlrenderer = None


# ---- SDL-backed app -----------------------------------------------------

class App(ThemeMixin, RowsMixin, GamesPageMixin, PopupsMixin, ReportsMixin, HealthMixin, RoundsMixin):
    def __init__(self, root, app_dir, asset_dir=None):
        self.root = root
        self.app_dir = app_dir
        self.asset_dir = asset_dir or app_dir
        self.window = None
        self.renderer = None
        self.fonts = {}
        self.symbol_fonts = {}
        self._glyph_ok = {}
        self._font_in_use = None
        self._font_mem = []
        self.text_cache = {}
        self._measure_cache = {}
        self._clip_cache = {}
        self._image_path = None
        self._image_tex = None
        self._index = None        # the records, loaded on first use - see the `index` property
        self._summary = None      # the landing screen's finished numbers (summary.json)
        self._index_loads = 0     # real loads of the records; ui_rows._selftest asserts on it
        self._rows_cache_key = None
        self.marks = {}
        self.notice = None  # (text, expires_at) — transient footer message, see launch()
        self._notice_color = None
        self.held = set()
        # auto-repeat bookkeeping: the direction currently repeating and when it next fires.
        # `held` stays the ONLY source of truth for what is down - these two are derived from it
        # every frame in `_repeat`, so a release can never leave a repeat running.
        self._repeat_name = None
        self._repeat_at = 0.0
        # W1: the loop paints ONLY when this is set, and everything that can change the picture
        # arms it - handle() (every key), set_notice(), _refresh_status_flags() on a real change,
        # and the two animated states run() checks. frame() is the ONE place it is cleared.
        # True here so the first frame is always drawn.
        self.dirty = True
        # ...and SETTLE_FRAMES consecutive frames are painted for every arming, not one.
        # WHY (owner report 2026-09-14, first launch after W1): painting exactly once left the
        # handheld showing a buffer that was never painted - the screen went black after the
        # loading screen and stayed black until any button forced a second paint. The display
        # swaps between more than one buffer, so one paint fills only one of them. Painting a
        # few in a row fills them all; the loop still idles at zero work once they are drawn.
        self._settle = SETTLE_FRAMES
        # Idle timer (R2): last time any button/key arrived, and the ORIGINAL brightness value to
        # restore exactly - not a default, and not the dim floor - when input returns.
        # `_dim_saved_brightness` None means "nothing to restore"; `_blanked` is the second,
        # independent flag for "backlight is at 0 right now" (dim alone never sets it).
        self.last_input_t = time.time()
        self._dim_saved_brightness = None
        self._blanked = False
        # W4: _health_pump() sets this when B is pressed while a long run holds the loop; the
        # Health callbacks read it and stop the run at their next safe point.
        self.cancel = False
        self._visible_key = None
        self._visible_cache = []
        self._marks_version = 0
        self._list_gen = 0
        self._coll_cache = None
        self._coll_version = 0
        self._report_cache = {}
        self._franchises = None
        self.status_flags = {"wifi": None, "restart": False, "battery": None,
                             "charging": False, "checked_at": 0.0}
        saved = prefs.load(app_dir, FILTER_DEFAULT, SORT_DEFAULT, SORT_FIELDS)
        self.presets = saved["presets"]
        self.last = saved["last"]
        self.theme = saved["theme"]
        # {collection name: icon key} - kept here, not in the collection file, which is
        # EmulationStation's and holds one game path per line and nothing else
        self.coll_icons = saved["coll_icons"]
        # the Picture show albums that are ON (owner ask 2026-11-28; albums.py, ui_theme.saver_pool)
        self.albums_on = saved["albums"]
        # owner ask 2026-12-24: the Picture show's seconds
        self.saver_seconds = saved["saver_seconds"]
        self.state = {
            "screen": "rows",
            "stack": [],
            "cursor": {"home": 0, "consoles": 0, "games": 0, "dup": 0, "filter": 0, "sort": 1, "choose": 0,
                       "health": 0, "del_ask": 0, "pick": 0, "tagfilter": 0, "colls": 0, "text": 0,
                       "reports": 0, "report_kinds": 0, "report_items": 0,
                       "rows": 0, "section": 0, "gpage": 0, "gfilters": 0, "gsort": 0,
                       "gfilteropts": 0, "colledit": 0, "icons": 0},
            "games_list": [],
            "games_title": "",
            "games_show_system": False,
            "games_source": None,
            "filter": saved["filter"],
            "sort": saved["sort"],
            "detail_game": None,
            "detail_scroll": 0,
            "choose_field": None,
            "choose_rows": [],
            "row": 2,
            "row_idx": [],        # one cursor per row, sized by enter_rows() from the row list at start
            "row_dir": 0,
            "section": None,
            "section_path": [],
            "section_state": {},
            "lock": {},
            "gfilter": {},
            "gsort": "az",
            "fav_top": False,
            "desc_scroll": 0,
        }

    def save_prefs(self):
        prefs.save(self.app_dir, {"presets": self.presets, "filter": self.state["filter"],
                                  "sort": self.state["sort"], "last": self.last, "theme": self.theme,
                                  "coll_icons": self.coll_icons,
                                  "albums": getattr(self, "albums_on", list(albums.DEFAULT_ON)),
                                  "saver_seconds": getattr(self, "saver_seconds",
                                                           albums.SAVER_SECONDS_DEFAULT)})
        # the skin (for THE RACE) and the loading screens on the console decide the next start's early
        # picture: re-check it after the next settled paint (run(); boot_frame.renew), unless a start's
        # check is already due
        if getattr(self, "_boot_frame_due", None) is None:
            self._boot_frame_due = False

    def set_theme(self, name):
        """The System row's themes-manager item wires HERE (`self.set_theme(name)`) instead of
        touching `ui_theme` directly: mutates C/BANDS in place, clears the text cache (cached
        glyphs keep the old theme's ink otherwise), and persists the choice."""
        ui_theme.set_theme(name)
        self.theme = ui_theme.current_theme()
        # a stub App in the selftests has no fonts dict at all; only reopen when SDL is up
        if getattr(self, "fonts", None) and ui_theme.FONT.get("path") != getattr(self, "_font_in_use", None):
            self._open_fonts()      # the skin changed the typeface, not just the palette
        self.clear_text_cache()
        self.save_prefs()

    # -- init / teardown, ported from research/probe-screen.txt --
    def init_sdl(self):
        ui_theme.set_theme(self.theme)  # applied before the first frame; mutates C/BANDS in place
        # what sdl2.ext.init(controller=True) did: video + events + gamecontroller, nothing else
        if sdl2.SDL_Init(sdl2.SDL_INIT_VIDEO | sdl2.SDL_INIT_EVENTS
                         | sdl2.SDL_INIT_GAMECONTROLLER) != 0:
            sys.stderr.write("Row Stack: SDL init failed\n")
            sys.exit(1)
        # SDL emits controller button events only for pads that were OPENED.
        # Without this loop the first console run drew the screen and ignored every button.
        for i in range(sdl2.SDL_NumJoysticks()):
            if sdl2.SDL_IsGameController(i):
                sdl2.SDL_GameControllerOpen(i)
        windowed = os.environ.get("JSM_WINDOW") or os.environ.get("JAYS_WINDOW")
        if windowed:
            w, h = WIDTH, HEIGHT
            flags = 0
        else:
            m = sdl2.SDL_DisplayMode()
            sdl2.SDL_GetCurrentDisplayMode(0, m)
            w, h = m.w, m.h
            flags = sdl2.SDL_WINDOW_FULLSCREEN
        self.window = _Window("Row Stack", (w, h), flags)
        # Smooth (bilinear) texture scaling. The console art is rendered at 300x200 and drawn
        # around half that, and SDL defaults to NEAREST - which is what made the small tiles
        # look harsh and jagged (owner 2026-09-14). Must be set BEFORE any texture is created.
        sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY, b"linear")
        self.renderer = _Renderer(self.window, sdl2.SDL_RENDERER_ACCELERATED)
        sdl2.SDL_RenderSetLogicalSize(self.renderer.sdlrenderer, WIDTH, HEIGHT)
        sdl2.SDL_SetRenderDrawBlendMode(self.renderer.sdlrenderer, sdl2.SDL_BLENDMODE_BLEND)
        self._fill_rect = sdl2.SDL_Rect()   # reused by every fill(); see its docstring
        img_flags = simg.IMG_INIT_PNG | simg.IMG_INIT_JPG
        if not (simg.IMG_Init(img_flags) & simg.IMG_INIT_PNG):
            sys.stderr.write("JSM: SDL2_image init failed\n")
            sys.exit(1)
        if ttf.TTF_Init() != 0:
            sys.stderr.write("JSM: SDL2_ttf init failed\n")
            sys.exit(1)
        self._open_fonts()
        self.load_assets()

    def quit_sdl(self):
        # Release in reverse order of creation BEFORE SDL_Quit. Run #3 on the console
        # exited with 139 (SIGSEGV): the Renderer/Window wrappers were still alive at
        # SDL_Quit and destroyed themselves afterwards, into a torn-down SDL.
        # ponytail: each step guarded so a crash before init finished doesn't raise
        # a second exception out of the `finally` in run().
        for step in (self.free_tiles, self.free_icons, self.clear_image_cache, self.clear_text_cache,
                     self.end_loading_screen, self.free_assets,
                     self._close_fonts, self._close_video, ttf.TTF_Quit, simg.IMG_Quit, sdl2.SDL_Quit):
            try:
                step()
            except Exception:
                pass

    def _default_font_path(self):
        """JSM_FONT wins; then PortMaster's DejaVu on the device; then a Windows fallback."""
        env = os.environ.get("JSM_FONT") or os.environ.get("JAYS_FONT")
        if env:
            return env
        # PortMaster's copy first (where the owner's console has it), then the SYSTEM copy every
        # ArkOS image ships: a console with an older PortMaster has no pylibs/resources folder, and
        # without DejaVu every skin draws the app's symbols blank (fresh install, 2026-11-28).
        for candidate in ("/roms/tools/PortMaster/pylibs/resources/DejaVuSans.ttf",
                          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                          os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "DejaVuSans.ttf"),
                          os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "arial.ttf")):
            if os.path.isfile(candidate):
                return candidate
        return os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "arial.ttf")

    FONT_SIZES = (SIZE_SMALL, SIZE_ROW, SIZE_TITLE, SIZE_CARD)

    def _open_face(self, path, sizes):
        """One font file, read ONCE, opened at every size off that one buffer. `TTF_OpenFont`
        re-reads the whole file per size, and this app wants four sizes of the skin face plus four
        of the DejaVu fallback - ~3.6 MB off the SD card at every launch, est. 150-250 ms cold
        (out/perf-startup.md row 9). Returns `(fonts, data)` or None if the face will not open.

        ⚠ `data` is the memory SDL_ttf keeps reading for the whole life of every handle opened from
        it. The caller MUST hold it (`self._font_mem`) until those handles are closed, or SDL_ttf
        reads freed memory. One RW stream per size: a stream carries a read position and cannot be
        shared between fonts; `freesrc=1` makes TTF_CloseFont free the stream (never the buffer)."""
        try:
            with open(path, "rb") as fh:
                data = fh.read()
        except (IOError, OSError):
            return None
        fonts = {}
        for size in sizes:
            rw = sdl2.SDL_RWFromConstMem(data, len(data))
            f = ttf.TTF_OpenFontRW(rw, 1, size) if rw else None
            if not f:
                for opened in fonts.values():
                    ttf.TTF_CloseFont(opened)
                return None
            fonts[size] = f
        return fonts, data

    def _open_fonts(self):
        """Open the three sizes in the ACTIVE SKIN's typeface (owner 2026-09-14: a skin must be
        able to change the type, not only the colours - a pixel face at 16px reads nothing like
        DejaVu at 16px). A skin naming a font that will not open falls back to the default rather
        than killing the app: skins come off the card and can be edited by hand."""
        wanted = ui_theme.FONT.get("path")
        default = self._default_font_path()
        for path in ([wanted] if wanted else []) + [default]:
            opened = self._open_face(path, App.FONT_SIZES)
            if opened:
                fonts, data = opened
                self._close_fonts()          # drops the OLD buffers; the new one is not in yet
                self.fonts, self._font_mem = fonts, [data]
                self._font_in_use = path
                self._open_symbol_fonts(default)
                return
            sys.stderr.write("Row Stack: could not load font %r, falling back\n" % path)
        sys.stderr.write("Row Stack: no usable font\n")
        sys.exit(1)

    def _open_symbol_fonts(self, default_path):
        """The skin's typeface is picked for its LETTERS, and every one of them (VT323, Bebas,
        Fredoka, Rajdhani...) is missing the symbols this UI draws - the chosen-option dot, the
        star, the tick boxes, the tag glyphs, the pulsing header mark - which SDL_ttf then renders
        as an empty rectangle. DejaVu has all of them, so it stays open BESIDE the skin font and
        `text()`/`measure()` fall back to it character by character: letters keep the skin's face,
        symbols stop being boxes. Observed 2026-09-14 (the header mark and the chosen-option dot
        both drew as rectangles under every skin)."""
        self._glyph_ok = {}
        if default_path == self._font_in_use:
            self.symbol_fonts = self.fonts
            return
        opened = self._open_face(default_path, App.FONT_SIZES)
        if not opened:
            self.symbol_fonts = self.fonts   # no fallback to be had: boxes, but still running
            return
        self.symbol_fonts, data = opened
        self._font_mem.append(data)          # ⚠ outlives every handle above; see _open_face

    def _close_fonts(self):
        if self.symbol_fonts and self.symbol_fonts is not self.fonts:
            for f in self.symbol_fonts.values():
                ttf.TTF_CloseFont(f)
        self.symbol_fonts = {}
        for f in self.fonts.values():
            ttf.TTF_CloseFont(f)
        self.fonts = {}
        self._font_mem = []   # only now: every handle reading these buffers is closed

    def _close_video(self):
        if self.renderer is not None:
            self.renderer.destroy()
            self.renderer = None
        if self.window is not None:
            self.window.close()
            self.window = None

    # -- text cache --
    def _font_for(self, ch, size):
        """The skin font when it has this character, the DejaVu fallback when it does not
        (`_open_symbol_fonts`). Coverage is a property of the FACE, not of the size, so the answer
        is cached once per character."""
        if self.symbol_fonts is self.fonts:
            return self.fonts[size]
        code = ord(ch)
        if code < 128:
            return self.fonts[size]
        ok = self._glyph_ok.get(code)
        if ok is None:
            ok = code <= 0xFFFF and bool(ttf.TTF_GlyphIsProvided(self.fonts[size], code))
            self._glyph_ok[code] = ok
        return self.fonts[size] if ok else self.symbol_fonts[size]

    def _runs(self, s, size):
        """`s` split into the longest stretches that one font can draw: [(text, font), ...]."""
        runs = []
        for ch in s:
            f = self._font_for(ch, size)
            if runs and runs[-1][1] is f:
                runs[-1][0] += ch
            else:
                runs.append([ch, f])
        return runs

    def _render_text(self, s, size, color):
        """One surface for `s`. A string the skin font covers is one TTF call as before; a mixed
        one is drawn run by run and stitched side by side on a shared baseline."""
        col = sdl2.SDL_Color(*color)
        runs = self._runs(s, size)
        if len(runs) <= 1:
            # one font covers the whole string - the ordinary case, rendered exactly as before.
            # It is the RUN's font, not the skin font: a string that is nothing but symbols is one
            # run too, and drawing it in the skin face is what put an empty box on screen.
            font = runs[0][1] if runs else self.fonts[size]
            return ttf.TTF_RenderUTF8_Blended(font, s.encode("utf-8"), col)
        parts = []
        for text, font in runs:
            surf = ttf.TTF_RenderUTF8_Blended(font, text.encode("utf-8"), col)
            if surf:
                parts.append((surf, ttf.TTF_FontAscent(font)))
        if not parts:
            return ttf.TTF_RenderUTF8_Blended(runs[0][1], s.encode("utf-8"), col)
        top = max(a for _s, a in parts)
        w = max(1, sum(sf.contents.w for sf, _a in parts))
        h = max(1, max(sf.contents.h + (top - a) for sf, a in parts))
        fmt = parts[0][0].contents.format.contents
        out = sdl2.SDL_CreateRGBSurface(0, w, h, 32, fmt.Rmask, fmt.Gmask, fmt.Bmask, fmt.Amask)
        sdl2.SDL_FillRect(out, None, 0)
        x = 0
        for surf, ascent in parts:
            # the runs never overlap, so copy the pixels straight in - blending them onto a
            # transparent destination would wash the glyph edges out
            sdl2.SDL_SetSurfaceBlendMode(surf, sdl2.SDL_BLENDMODE_NONE)
            dst = sdl2.SDL_Rect(x, top - ascent, surf.contents.w, surf.contents.h)
            sdl2.SDL_BlitSurface(surf, None, out, ctypes.byref(dst))
            x += surf.contents.w
            sdl2.SDL_FreeSurface(surf)
        return out

    def text(self, s, size, color):
        """The texture for `s`, with the size it was rendered at. The size is stored WITH the
        texture: `SDL_QueryTexture` was two ctypes calls on every cache hit, 40-80 strings a
        frame, for a number that cannot change once the texture exists."""
        key = (s, size, color)
        hit = self.text_cache.get(key)
        if hit is None:
            surf = self._render_text(s, size, color)
            tex = sdl2.SDL_CreateTextureFromSurface(self.renderer.sdlrenderer, surf)
            sdl2.SDL_FreeSurface(surf)
            w, h = sdl2.c_int(0), sdl2.c_int(0)
            sdl2.SDL_QueryTexture(tex, None, None, ctypes.byref(w), ctypes.byref(h))
            hit = (tex, w.value, h.value)
            self.text_cache[key] = hit
        return hit

    def measure(self, s, size):
        """Pixel width of `s` at `size`. Memoised: `clip_text` and `ui_theme.wrap_pixels` are built
        entirely out of this, and it costs a `_runs()` split (43 % of it) plus one `TTF_SizeUTF8`
        per run - 9.0 us for a 45-character name, every call, for strings that never change.
        Emptied by `clear_text_cache()`, which is what fires when the FONT changes."""
        w = self._measure_cache.get((s, size))
        if w is None:
            w = 0
            for text, font in self._runs(s, size):
                cw, ch = sdl2.c_int(0), sdl2.c_int(0)
                ttf.TTF_SizeUTF8(font, text.encode("utf-8"), ctypes.byref(cw), ctypes.byref(ch))
                w += cw.value
            self._measure_cache[(s, size)] = w
        return w

    def clip_text(self, s, size, max_w):
        """Trim `s` to fit max_w pixels at `size`, adding an ellipsis. Rows sit
        next to fixed-position columns, so a character-count truncation (which
        assumes a fixed-width font) is not safe with this proportional font.

        Memoised on `(s, size, max_w)` and emptied by `clear_text_cache()`: the games list clips
        20 unchanging names on every frame, measured at 92 us each (out/perf-frame.md row 1).
        The trim itself is a binary search on the cut point - it used to drop ONE character and
        re-measure the whole string, up to 45 full measures for one name.
        ponytail: the search assumes width never falls as the string grows, which is true of
        TTF_SizeUTF8 here; a face whose kerning breaks that would clip a character short."""
        if max_w <= 0:
            return ""
        key = (s, size, max_w)
        out = self._clip_cache.get(key)
        if out is None:
            if self.measure(s, size) <= max_w:
                out = s
            else:
                lo, hi = 0, len(s) - 1   # the whole string does not fit, so nor does it + ellipsis
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if self.measure(s[:mid] + "\u2026", size) <= max_w:
                        lo = mid
                    else:
                        hi = mid - 1
                out = (s[:lo] + "\u2026") if lo else ""
            self._clip_cache[key] = out
        return out

    def draw_text(self, s, x, y, size=SIZE_ROW, color=C["fg"]):
        # A skin may give DISPLAY text a 1px ghost: embossed (a dark role, down-right) or engraved
        # into metal (a light role, straight down). Only SIZE_ROW and up - a shadow under 16px body
        # text is mud, not material (owner 2026-09-14).
        glow = ui_theme.TYPE.get("glow")
        if glow and size >= SIZE_ROW:
            # A bloom behind the letter: the same cached texture drawn around it at falling alpha.
            # No blur exists, so the halo is offsets - 8 at reach 1, 16 at reach 2 - which is the
            # only way a skin can say LIT lettering (asked for by the Neon and Sonique passes).
            gcol, reach = self._role(glow[0]), max(1, min(2, int(glow[1])))
            gtex, gw, gh = self.text(s, size, gcol)
            for ring in range(reach, 0, -1):
                sdl2.SDL_SetTextureAlphaMod(gtex, max(24, 150 // (ring * 2)))
                for dx, dy in ((-ring, 0), (ring, 0), (0, -ring), (0, ring),
                               (-ring, -ring), (ring, -ring), (-ring, ring), (ring, ring)):
                    sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, gtex, None,
                                        sdl2.SDL_Rect(x + dx, y + dy, gw, gh))
            sdl2.SDL_SetTextureAlphaMod(gtex, 255)

        shadow = ui_theme.TYPE.get("shadow")
        if shadow and size >= SIZE_ROW:
            ghost, dx, dy = self._role(shadow[0]), int(shadow[1]), int(shadow[2])
            gtex, gw, gh = self.text(s, size, ghost)
            sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, gtex, None,
                                sdl2.SDL_Rect(x + dx, y + dy, gw, gh))
        tex, w, h = self.text(s, size, color)
        r = sdl2.SDL_Rect(x, y, w, h)
        sdl2.SDL_RenderCopy(self.renderer.sdlrenderer, tex, None, r)
        return w, h

    def draw_right(self, s, right_edge, y, size=SIZE_ROW, color=C["muted"]):
        w = self.measure(s, size)
        self.draw_text(s, right_x(w, right_edge), y, size, color)
        return w

    def draw_centered(self, s, cx, y, size=SIZE_SMALL, color=C["muted"]):
        w = self.measure(s, size)
        self.draw_text(s, cx - w // 2, y, size, color)
        return w

    def clear_text_cache(self):
        """The ONE invalidation point for everything keyed on the current font and palette: the
        glyph textures, the measured widths and the clipped strings. It already fires wherever
        either can change - `set_theme` (palette, and the font reopen it triggers), `load()`, and
        `quit_sdl` - so the two metrics caches need no invalidation of their own."""
        for tex, _w, _h in self.text_cache.values():  # values are (texture, w, h) - see text()
            sdl2.SDL_DestroyTexture(tex)
        self.text_cache = {}
        self._measure_cache = {}
        self._clip_cache = {}

    def fill(self, x, y, w, h, color):
        """One rectangle, straight at SDL.

        ⚠ This used to call `renderer.fill()`, PySDL2's wrapper, which builds a `Color`, validates
        every channel and sanitises the rect on EVERY call - measured at 83,000 channel checks per
        30 frames, and the single biggest cost in the app once skins started drawing bevels,
        stripes and rounded corners (owner 2026-09-14: "it's unusable"). The blend mode is set once
        at init, so the two calls below are all the work a rectangle needs."""
        r = self._fill_rect
        r.x, r.y, r.w, r.h = int(x), int(y), int(w), int(h)
        sdl2.SDL_SetRenderDrawColor(self.renderer.sdlrenderer, color[0], color[1], color[2],
                                    color[3] if len(color) > 3 else 255)
        sdl2.SDL_RenderFillRect(self.renderer.sdlrenderer, r)

    # -- image cache (mix art), grey box on missing/unloadable --
    # Bounded to ONE texture (the detail screen shows exactly one game's art at
    # a time): switching game destroys the previous texture immediately instead
    # of accumulating one per game visited this session.
    def get_image(self, path):
        if path != self._image_path:
            self.clear_image_cache()
            if path and os.path.isfile(path):
                self._image_tex = simg.IMG_LoadTexture(self.renderer.sdlrenderer, path.encode("utf-8"))
            self._image_path = path
        return self._image_tex

    def clear_image_cache(self):
        if self._image_tex:
            sdl2.SDL_DestroyTexture(self._image_tex)
        self._image_tex = None
        self._image_path = None

    # -- data --
    def progress(self, name, i, n):
        # The library scan's YIELD POINT - `library._scan_many` calls this between two consoles,
        # which is the only moment a scan hands the loop back. `tick_loading`, never a bare
        # `draw_loading`: the cassette's cell comes off the wall clock, so painting at the WORK's
        # pace painted the same cell several times over on the quick consoles (~4 ms each) and
        # bought nothing. The tick paints only when the clock has reached the next cell.
        self.tick_loading("Scanning %s\u2026 %d / %d" % (name, i, n), 0 if n == 0 else i / float(n))

    def _load_records(self, force=(), progress=None):
        """THE one place this program reads the game records off disk. Every `self.index` anywhere
        in the app arrives through here, and nothing else calls `library.load_index`.

        It is the FULL read - every record in the library - and it is wanted by exactly five
        things: All games, Health, the reports, the delete rounds and the duplicate screen. It
        costs ~0.8 s on the device and that is accepted (owner ruling: "All games genuinely needs
        every record and keeps its 0.8 s behind the loading picture").

        Entering ONE console or ONE genre must NOT come through here - `system_records` and
        `genre_records` below read that list's own slice files instead, which is 0.115 s for the
        biggest console, ~4 ms for the median one and ~143 ms for the biggest genre. And the
        landing screen reads neither: `_load_skeleton` gives it the per-system numbers.

        ⚠ Keep this the only `library.load_index` call: a second one is a second thing to find
        and convert, and it will be found by whoever is already debugging something else.
        `progress` exists for the Health screen, which draws its own scan progress.

        `tick` is the OTHER half of that 0.8 s: `progress` only fires for a console being
        rescanned, and the common case here rescans nothing and spends the whole wait reading
        slice files back (`library._assemble`). That half had no yield point at all, so the
        loading screen's cassette stood still through it. Same `tick_loading` as everywhere else -
        it repaints only when the clock has reached the next cell."""
        self._index_loads = getattr(self, "_index_loads", 0) + 1
        index = library.load_index(self.app_dir, self.root,
                                   self.progress if progress is None else progress, force=force,
                                   tick=self.tick_loading)
        # the star he just pressed and the game he just played are STAGED until exit; the records
        # on disk still carry the old values - see `_records_or_full` below
        es_collections.overlay_records(self.app_dir, index.get("games") or [])
        return index

    def _load_skeleton(self, force=()):
        """The library's per-system SUMMARIES - counts, bytes, genre tallies, favourites, played -
        with no game record at all, brought up to date first.

        This is the cheap half of the split. It rescans whatever moved (a played game moves one
        console's gamelist.xml) and rewrites only that console's slice files - roughly 0.6 MB for
        the biggest console, against the 18 MB index.json + descs.json rewrite that made the
        first launch after a game 7.3 s. Everything the landing screen draws is a sum of what it
        returns."""
        return library.refresh_index(self.app_dir, self.root, self.progress, force=force)

    def _records_or_full(self, got, keep):
        """A slice read's result, or the full read filtered by `keep` when the slice was in doubt.

        ANY doubt - a missing, unreadable, stale or wrong-length slice file - lands here, and the
        full path rebuilds what it reads. Row Stack is the console's only front-end: a wrong or
        short list is far worse than a slow one.

        Either way the records leave here with the STAGED favourite/played ops applied. They are
        written to the gamelists only on exit (EmulationStation must be stopped), so a page built
        from slice files read a second later would otherwise show the star he just cleared as set
        and never list the game he just played under Last played (review.md finding 1). This and
        `_load_records` are the two doors records come through, so this is where the overlay is."""
        if got is None:
            got = [g for g in self.index.get("games", []) if keep(g)]
        return es_collections.overlay_records(self.app_dir, got)

    def system_records(self, system):
        """Every record of ONE console. Reads that console's slice files and nothing else."""
        if self._index is not None:
            return [g for g in self._index.get("games", []) if g.get("system") == system]
        self._load_skeleton()
        return self._records_or_full(library.load_system(self.app_dir, self.root, system),
                                     lambda g: g.get("system") == system)

    def genre_records(self, genre):
        """Every record of ONE genre. Reads that genre's file in each console that has one."""
        if self._index is not None:
            return [g for g in self._index.get("games", []) if g.get("genre") == genre]
        self._load_skeleton()
        return self._records_or_full(library.load_genre(self.app_dir, self.root, genre),
                                     lambda g: g.get("genre") == genre)

    def flagged_records(self, field, keep):
        """Every record carrying one flag: `field` "fav" for Favorites, "play" for Last played.

        These two open the FIRST card of the Collections row, so they are the path the owner hits
        most - and they were the one path the slice split made slower, because a flag can be on
        any console and both took the full read (1,350 file opens for a few dozen games). The flag
        index in the skeleton says which console AND WHICH GENRE each flagged game is in, so
        `library.load_flagged` opens only those files - tens, not 1,350.

        The staged ops come first (`es_collections.staged_game_ids`): a star pressed this session
        is not in any scan's flag list, so its console is read whole and the overlay puts the
        staged state on the record. The filter runs AFTER the overlay, exactly as it did when
        these two read `self.index` - which `_load_records` had already overlaid - so a star just
        cleared leaves Favorites and a game just played reaches Last played.

        ANY doubt in the flag index - a console that appeared, a gamelist that moved, a list that
        does not match the count beside it, a slice that will not read back - returns None from
        `load_flagged` and this falls to the full read, which repairs the cache."""
        if self._index is not None:
            return [g for g in self._index.get("games", []) if keep(g)]
        self._load_skeleton()
        extra = es_collections.staged_game_ids(
            self.app_dir, "favorite" if field == "fav" else "played")
        got = library.load_flagged(self.app_dir, self.root, field, extra)
        if got is None:
            return self._records_or_full(None, keep)
        return [g for g in es_collections.overlay_records(self.app_dir, got) if keep(g)]

    @property
    def index(self):
        """The full library index - every game record - loaded on FIRST USE, not at launch.

        WHY (2026-09-15): reading all 15,588 records costs ~0.89 s of a 5.1 s launch on the
        device, and it is the ONLY second of that launch Row Stack owns - the other 4.2 s is
        PySDL2 binding its libraries, opening the window and the panel painting its first frame
        (archives/gaming-records/rowstack-build/rowstack-followups-20260915/startup-attribution.md, measured on the console).
        Nothing the landing screen draws needs a record: every number on it is an aggregate, and
        those come from summary.json now (`library.build_summary`).

        Since the records were split into per-(console, genre) slice files, even FIRST USE rarely
        lands here: opening a console or a genre reads that list's own files through
        `system_records` / `genre_records`. What is left for this property is the handful of
        screens that genuinely want the whole library - All games, Health, the reports, the delete
        rounds and the duplicate screen.

        A property and not a renamed attribute on purpose: about 25 places across app.py,
        ui_rows.py, settings.py, health.py, ui_health.py, ui_reports.py and ui_rounds.py read
        `self.index` / `app.index`, and every one of them keeps working untouched.

        WARNING - `_index_loads` counts real loads, and `ui_rows._selftest` asserts it does not
        move while the landing screen is built. A single stray `self.index` on that path silently
        undoes this whole change while every other check still passes."""
        if self._index is None:
            self._index = self._load_records()
        return self._index

    @index.setter
    def index(self, value):
        self._index = value

    @property
    def franchises(self):
        """The franchise map, built on FIRST USE instead of at boot. Normalising all 16,175 game
        names and matching them against the catalog costs 55 ms on the PC, est. ~550 ms on the
        device (out/perf-startup.md row 6), and the only thing that reads it is the games-page
        franchise filter (`ui_gpage._opts_franchise` / `_test_franchise`) - which the landing
        screen never opens. Invalidated by `load()`, the one place the games behind it change."""
        if self._franchises is None:
            # the catalog ships beside the program (`make_deploy.py`, `franchises.py`'s own docstring),
            # so it is read from the program folder, never from `app_dir`: that is the DATA folder since
            # the 2026-09-15 move, and reading the catalog there found nothing - the Franchise filter
            # offered only "Any" on the handheld for weeks (owner report 2026-11-08)
            self._franchises = franchises.load(self.asset_dir, (self.index or {}).get("games", []))
        return self._franchises

    @franchises.setter
    def franchises(self, value):
        self._franchises = value

    def load(self, rescan=False, force=()):
        self.clear_text_cache()
        self.clear_image_cache()
        self.marks = library.load_marks(self.app_dir)
        self._coll_cache = None
        if rescan:
            # Force a full rescan through the documented cache API: drop the
            # cached index so load_index's own "missing index" branch rescans
            # and rewrites it (SPEC names no separate save/force-scan call).
            cached = os.path.join(self.app_dir, "index.json")
            if os.path.isfile(cached):
                os.remove(cached)
        self._index = None           # reloaded on first use - see the `index` property
        self._summary = None
        self._rows_cache_key = None  # that cache was keyed on numbers that may have just moved
        self._franchises = None   # rebuilt from the new index the first time the filter asks
        self._visible_key = None  # same address-reuse trap as games_list: never trust id(index)
        if rescan or force:
            # A rebuild the owner ASKED for (a delete round, a Health fix). Done now rather than
            # deferred: `force` names the systems to rescan and a deferred load has no way to
            # carry them, and this call already sits behind run()'s "Loading library…" picture.
            self.index = self._load_records(force=force)
        # The summary is validated - and rebuilt from the full index when it cannot be trusted -
        # HERE, never from the draw loop: a rebuild can mean a full rescan with a progress screen,
        # and nothing in this program may draw from inside a frame.
        self._rows_summary()

    # -- navigation --
    def enter_games(self, games, title, show_system):
        """Kept for Duplicates and Reports (SPEC.md § Screens: `enter_games` keeps its signature) --
        opens the one games page (decision 1); `show_system` has no gpage equivalent."""
        self.open_gpage(games, title, {})

    # Choices that belong to the LIST, not to the sheet that set them. `go_back` restores the
    # snapshot a pushed screen took of the whole state, and that snapshot is a SHALLOW copy: a
    # nested container edited in place (the filter dict) survived the restore, while a plain value
    # written on the pushed screen was silently thrown away. Sorting therefore never worked at all
    # - the sheet wrote `gsort`, `go_back` restored the old one, and the list never moved (owner
    # 2026-09-14: "the menu opens and all, but nothing happens when I select an option"). These
    # keys are carried across the restore, so the accident that saved the filters becomes the rule
    # for every choice a sheet makes. ⚠ A new cross-screen choice must be added here or it is lost.
    CARRIED_BACK = ("gsort", "fav_top", "gfilter")

    def go_back(self):
        st = self.state
        if st["stack"]:
            prev = st["stack"].pop()
            for key in self.CARRIED_BACK:
                if key in st:
                    prev[key] = st[key]
            self.state = prev
        else:
            self.enter_rows()

    def set_notice(self, text, color=None):
        self.notice = (text, time.time() + NOTICE_SECONDS)
        self._notice_color = color
        self.dirty = True   # W1: a new toast is a new picture

    def _refresh_status_flags(self):
        """Re-reads Wi-Fi/pending-restart/battery at most every STATUS_REFRESH_SECONDS (all hit
        `nmcli` or a file read - too slow for a 60 fps loop). On the PC (no console) the `settings`
        reads return None/False and the header draws no mark.

        W1: run() calls this every pass, not only header() - a screen that is NOT being redrawn
        would otherwise never notice the battery moving. It arms `dirty` when a value ACTUALLY
        changed, never on the bare throttle tick, so an idle screen still paints nothing."""
        now = time.time()
        if self._blanked:
            # Nothing is on screen and nothing can be, so there is nothing to keep fresh: every
            # read below costs real work (`wifi_on()` forks an `nmcli` - 0.105 s measured on the
            # device) and this runs on every pass of the loop. Blanking exists to stop the console
            # working while the owner is not looking; polling through it defeats half of that.
            # `wake()` does not need a value stashed here - it arms a repaint, and the first pass
            # after it re-reads on the throttle like any other.
            return
        if now - self.status_flags["checked_at"] < STATUS_REFRESH_SECONDS:
            return
        before = (self.status_flags.get("wifi"), self.status_flags.get("restart"),
                  self.status_flags.get("battery"), self.status_flags.get("charging"))
        self.status_flags["wifi"] = settings.wifi_on()
        self.status_flags["restart"] = settings.pending_restart(self.app_dir)
        self.status_flags["battery"], self.status_flags["charging"] = settings.battery()
        self.status_flags["checked_at"] = now
        if (self.status_flags["wifi"], self.status_flags["restart"],
                self.status_flags["battery"], self.status_flags["charging"]) != before:
            self.dirty = True

    def draw_notice(self):
        """Item 28: a live notice draws as a toast over the current screen (`draw()` calls this
        last, so it sits over modal panels too) and expires on the same NOTICE_SECONDS timer.
        Replaces `footer_text()` — the footer no longer carries messages at all."""
        if not self.notice:
            return
        text, expires_at = self.notice
        if notice_expired(expires_at, time.time()):
            self.notice = None
            self._notice_color = None
            return
        self.draw_toast(text, self._notice_color == C["drop"])

    def launch(self, game):
        """A on the detail screen: run the game's emulator command, blocking,
        then resume. PC / no es_systems.cfg -> notice only, no subprocess."""
        if os.environ.get("JSM_WINDOW") or os.environ.get("JAYS_WINDOW") or not os.path.isfile(ES_SYSTEMS_CFG):
            self.set_notice("Launch works on the console only")
            return
        with open(ES_SYSTEMS_CFG, "rb") as f:
            cfg_bytes = f.read()
        cmd = library.launch_command(cfg_bytes, self.root, game)
        if cmd is None:
            print("launch: no command for system %r (game %r)" % (game["system"], game["id"]),
                  file=sys.stderr)
            self.set_notice("No launch command for %s — see app.log" % game["system"])
            return
        # The per-game speed EmulationStation put around every launch with perfmax/perfnorm, which
        # `launch_command` strips: set here instead, and put back to automatic when the game ends
        # (owner ruling 2026-09-15 - the speed without perfmax's loading picture). None = nothing set.
        # Only for a system EmulationStation itself wrapped in %GOVERNOR% - a console like love2d
        # never had a speed to restore, so Row Stack must not invent one (review.md finding 1).
        governed = library.emulator_options(cfg_bytes).get(game["system"], {}).get("governed")
        governor = settings.game_governor(game["system"], self.app_dir) if governed else None
        print("launch: %s (speed %s)" % (cmd, governor), file=sys.stderr)
        self.quit_sdl()
        if governor:
            for problem in settings.set_speed(governor):
                print("launch speed: %s" % problem, file=sys.stderr)
        code = subprocess.call(["sudo", "-n", "-u", "ark", "bash", "-lc", ". /home/ark/.profile && " + cmd])
        if governor:
            for problem in settings.set_speed("ondemand"):
                print("launch speed restore: %s" % problem, file=sys.stderr)
        print("launch exit: %d" % code, file=sys.stderr)
        self.init_sdl()
        self.wake()          # he was playing, not idling - see wake()
        if code == 0:
            self.record_play(game)
        # Owner ruling 2026-09-15: the save happens HERE, at the end of the game, not at the next
        # start. It runs on the error path too - a star pressed during the session is staged
        # whether or not the emulator exited cleanly, and leaving it for the next start is exactly
        # what this ruling removes.
        self.save_staged()
        # AFTER the save, never before it. NOTICE_SECONDS is 2.0 and its clock starts the moment
        # the notice is set, while the save blocks for a measured 1.7 s behind the loading picture
        # - so set first, the only sign the game crashed had <=0.3 s of life left on a screen
        # nobody was looking at yet. The owner gets the full 2 s on the screen he comes back to.
        if code != 0:
            self.set_notice("Game exited with code %d — see app.log" % code)

    # The command `save_staged` runs, as a class attribute so a test can point it at a real
    # applier without a console. Never read from anywhere else.
    save_cmd = SAVE_CMD
    save_timeout = SAVE_TIMEOUT

    def save_staged(self):
        """Writes everything staged (this play, and every star/setting/collection edit of the
        session) into the game lists, RIGHT NOW - the moment the game ended and the owner is
        already waiting on this screen.

        Measured on the console 2026-09-15: this step costs 1.72 s, and until this change it ran
        from RowStack.sh BEFORE app.py on the NEXT start - so the launch after a game was 5.85 s
        against 4.00 s for a plain one. The work did not get cheaper; it moved off the start, to
        the one moment the owner is already watching a loading picture.

        ⚠ RowStack.sh's save at the start STAYS as the safety net: a crash, a flat battery or a
        kill mid-game never reaches this line, and that path still applies what it left staged.

        ⚠ It must NOT freeze the screen. The save is `Popen`'d and polled every ~50 ms, and each
        slice repaints the picture with a moving bar and DRAINS SDL - so nothing pressed here
        reaches the screen that comes back (where A re-launches the game just played), and the
        loop has its own cap (SAVE_TIMEOUT) on top of the `timeout 60` that sits inside the shell
        function's sudo.

        Nothing here can cost the owner anything. No pending file -> not even a screen. The
        `pidof emulationstation` guard and the 60 s cap live in the shell function (SAVE_CMD).
        A failure of any kind - missing script, nonzero exit, an OSError spawning it - leaves the
        ops staged exactly as they were, says so in app.log, and returns: the next start applies
        them, which is the behaviour this change moved away from, not one it removed."""
        if not settings.pending_restart(self.app_dir):
            return               # nothing staged: no subprocess, no screen, no delay
        if not os.path.isfile(self.save_cmd[0]):
            return               # the PC, or a card without the launcher script
        # The unicorn loading picture with this caption, for the whole save. `draw_busy`, never a
        # bare `draw_loading`: this panel cycles buffers (SETTLE_FRAMES). The renderer was
        # recreated by `init_sdl()` a moment ago, so nothing has been on screen since the emulator
        # let go of it - without this the owner watches an undefined panel for 1.7 s. It goes
        # up BEFORE the spawn, so even a save that never starts has a picture behind it.
        self.draw_busy("Saving your game…", 0.0)
        try:
            proc = subprocess.Popen(self.save_cmd)
        except OSError as exc:
            print("save: %s" % exc, file=sys.stderr)
            return
        started = time.time()
        while proc.poll() is None:
            elapsed = time.time() - started
            if elapsed > self.save_timeout:
                # The Python side's OWN cap. `timeout 60` lives INSIDE the shell function's
                # `sudo`, so it caps the applier, not the sudo call that could itself hang - and
                # `subprocess.call` had no cap at all. Row Stack is the front-end with nothing
                # under it: a wait with no end is the owner holding the power button.
                proc.kill()
                proc.wait()
                print("save: still running after %.0f s - killed; the edits stay staged for the "
                      "next start" % self.save_timeout, file=sys.stderr)
                return
            # The spin's drive for this wait: the loading screen is a SPINNING cassette
            # (ui_theme.draw_loading) and its reels only turn while something repaints them, so
            # every 50 ms slice offers the tick a chance and the tick takes one every 90 ms. A
            # stopped spin is what reads as hung. `tick_loading`, not `draw_busy`: draw_busy put
            # the screen up before the spawn and filled every buffer; repeating its three frames
            # 20 times a second would paint 60 frames a second to show 11 different cells.
            # No `frac`: `draw_loading` draws no bar (owner ruling 2026-09-16) and the pulse it
            # was computed from fed nothing else.
            self.tick_loading("Saving your game…")
            # Drain what the owner pressed at THIS screen. Without it SDL queues those presses and
            # they fire on the game-detail screen that comes back, where A re-launches the game.
            self._health_pump()
            time.sleep(0.05)
        code = proc.returncode
        self._health_pump()      # and whatever landed in the last 50 ms slice
        if code != 0:
            if code == SAVE_SKIPPED:
                # The rescue path: EmulationStation is running, so the shell function refused -
                # it rewrites the game lists from memory when it stops and would undo us. Nothing
                # was saved, so the header's attention mark must STAY: it is telling the truth.
                print("save: EmulationStation is running - nothing saved, the edits stay staged",
                      file=sys.stderr)
                self.set_notice("Not saved yet — EmulationStation is running")
                return
            print("save: exit %d - the edits stay staged for the next start" % code,
                  file=sys.stderr)
            return
        # The header's attention mark says "a change is waiting"; it no longer is. The status read
        # is throttled to 5 s and only re-reads on that beat, so expire it rather than wait.
        self.status_flags["checked_at"] = 0.0

    def record_play(self, game):
        """EmulationStation is not the launcher here (SPEC.md decision 6): bump the in-memory
        record and stage a "played" op, which `save_staged` below writes into the gamelist
        (EmulationStation stopped) before this method's caller returns - the same way
        favorite/setting ops land."""
        game["playcount"] = (game.get("playcount") or 0) + 1
        game["lastplayed"] = time.strftime("%Y%m%dT%H%M%S")
        es_collections.stage(self.app_dir, [{"op": "played", "game": game["id"],
                                             "playcount": game["playcount"], "lastplayed": game["lastplayed"]}])

    def launch_script(self, cmd):
        """Runs a System-row `app` item's shell command exactly like `launch()` runs a game: SDL
        torn down and reinitialised around it. PC (no console) -> a notice only, no subprocess."""
        if os.environ.get("JSM_WINDOW") or os.environ.get("JAYS_WINDOW") or not os.path.isdir("/opt/system"):
            self.set_notice("This action works on the console only")
            return
        self.quit_sdl()
        code = subprocess.call(["bash", "-lc", cmd])
        self.init_sdl()
        self.wake()          # he was answering a script on the tty, not idling - see wake()
        if code != 0:
            self.set_notice("Exited with code %d" % code)

    def open_jsm(self, key):
        """A System-row `jsm` item: opens one of JSM's own screens (settings.py only supplies the
        key; SPEC.md § New App methods)."""
        if key == "explorer":
            self.open_gpage(list(self.index.get("games", [])), "All games", {})
        elif key == "dup":
            self.state["cursor"]["dup"] = 0
            self.state["stack"].append(dict(self.state))
            self.state["screen"] = "dup"
        elif key == "delete":
            self.enter_delete()
        elif key == "health":
            self.enter_health_h1(push=True)
        elif key == "reports":
            self.enter_reports()

    def move_cursor(self, key, delta, count):
        """Item 19 (owner ruling 2026-09-13, "all caroussels wrap around"): every list cursor wraps
        at both ends. The one deliberate exception keeps `move_cursor_clamped` below."""
        st = self.state
        st["cursor"][key] = 0 if count <= 0 else (st["cursor"][key] + delta) % count

    def move_cursor_clamped(self, key, delta, count):
        """The `del_ask` destructive question ONLY (SPEC § Wrap everywhere: "unless a confirm screen
        deliberately pins it"): its three rows are (delete all, choose, cancel), so wrapping would put
        "delete every tagged game" one press DOWN from "cancel"."""
        st = self.state
        st["cursor"][key] = 0 if count <= 0 else max(0, min(count - 1, st["cursor"][key] + delta))

    def row_highlight(self, y, active):
        """Full-row glossy accent bar + a 4px white strip at x16 — meaning is never
        colour alone (`focus-states`, `color-not-only`). The text ink over the bar is picked for
        contrast against the ground the `row` recipe ACTUALLY resolves to, not against `accent`:
        the two agree only because every skin shipped so far fills `row` from `accent`, and the
        first skin that does not would have printed the row's text against the wrong colour."""
        if active:
            self.surface("row", 0, y, WIDTH, ROW_H)
            rad = self.role_shape("row")[0]
            self.rounded_rect(MARGIN_L, y, 4, ROW_H, C["outline"], radius=(rad[0], 0, 0, rad[3]))
            return ink_on(self.surface_ground("row"))
        return C["fg"]

    def draw_scrollbar(self, top, visible, total):
        thumb = scrollbar_thumb(top, visible, total, ROWS_Y1 - ROWS_Y0)
        self.fill(SCROLL_X0, ROWS_Y0, SCROLL_X1 - SCROLL_X0, ROWS_Y1 - ROWS_Y0, C["line"])
        if thumb:
            thumb_h, thumb_y = thumb
            self.fill(SCROLL_X0, ROWS_Y0 + thumb_y, SCROLL_X1 - SCROLL_X0, thumb_h, C["tag"])

    def current_game(self):
        """The game under the cursor, or None on a screen that has no game (the rows screen, the
        settings list). The stick hotkeys act on this and say so when it is None."""
        if self.state["screen"] != "gpage":
            return None
        games = self.visible_games()
        if not games:
            return None
        return games[min(self.state["cursor"]["gpage"], len(games) - 1)]

    # -- input handling --
    def wake(self):
        """Back to a lit screen and a fresh idle clock. The ONE place the backlight is restored,
        and the ONE place the idle clock is reset.

        Called on every input, AND on returning from anything that took the screen away from Row
        Stack - a game, a Tools script - AND on the way out of `run()`. Those last three used to
        be missing, each with its own symptom:

        - The idle clock ran right through a game. Quit anything longer than
          `IDLE_BLANK_SECONDS` and `_apply_idle` blanked the panel on the very next pass, so the
          owner came back from a thirty-minute game to a black screen that looks exactly like a
          dead console - and the press that fixed it was swallowed as the wake press (2026-09-15).
        - Nothing restored the backlight on the way out. A crash or an exit while blanked left the
          panel at 0 with no Row Stack running to wake it.

        -> True when the caller's press must be SWALLOWED (the screen was blanked and this press
        only woke it), False when it may go on to act."""
        self.last_input_t = time.time()
        was_blanked = self._blanked
        self._blanked = False
        if self._dim_saved_brightness is not None:
            settings.write_brightness(self._dim_saved_brightness)
            self._dim_saved_brightness = None
        return was_blanked

    def handle(self, name):
        # W1: the ONE input funnel - every key on every screen arrives here. Arming the redraw
        # flag as the FIRST statement, before any dispatch and before any early return, is what
        # makes "paint only when something changed" safe for screens this file knows nothing
        # about: no screen handler can forget it, because no screen handler does it.
        self.dirty = True
        # R2: any input resets the idle clock, before dispatch - same reason W1 arms `dirty`
        # here: no screen handler can forget it.
        if self.wake():
            # The screen was BLANKED (backlight off): this press only woke it and does NOTHING
            # else - it is swallowed here, before `st`/`screen` are even read, so it can never
            # also launch a game or trigger the row under the cursor. The saver screen gave this
            # for free when blank went through `enter_saver()`; now that blank is a plain
            # backlight write (owner correction 2026-09-14), this is what replaces it.
            return
        st = self.state
        screen = st["screen"]
        # ⚠ Start+Select is GONE (owner ruling 2026-09-14: it does nothing, anywhere). It was never
        # an atomic combo: the check fired on whichever of the two landed SECOND, so the FIRST one
        # had already run its screen's ordinary Start action - on the text keyboard that COMMITS
        # the typed value to disk. Never put it back. (There is no Exit either, since 2026-09-15.)
        h2 = st.get("health_h2") or {}
        if screen == "health_h2" and not h2.get("done"):
            return
        if screen == "saver":
            # Inside the Picture show only Select ends it (since 2026-12-24), and
            # go_back() restores the snapshot the screen underneath pushed - so he lands exactly
            # where he was, with no side effect. Left and Right step through the pictures
            # (ui_theme.saver_step); every other button does nothing.
            if name == "SELECT":
                self.go_back()
            elif name in ("LEFT", "RIGHT"):
                self.saver_step(st["saver_show"], -1 if name == "LEFT" else 1)
            return
        if name == "SELECT":
            # Select opens the Picture show from EVERY screen (owner ruling D39, 2026-09-15). It sits
            # here, above every screen's own dispatch, for the same reason Start does: one binding,
            # no screen can forget it and no screen can claim it. It is NOT gated on `self.held` -
            # with Start held it still opens the show. The saver screen itself returns above, so the
            # press that ends the show can never re-open it. Select's old close role in the menu and
            # the hotkey picker came out the same day; B and Start keep it there.
            self.enter_saver()
            return
        if name == "START":
            # Start opens the Row Stack menu everywhere (owner 2026-09-14: "the start button is
            # free... this pop up will have the exit JSM option [and] the option to configure JSM
            # hot keys [and] the controls"; its Exit row was removed 2026-09-15). The three screens below keep Start because it is their
            # own confirm button; "surprise me", which Start used to do on a games page, is the
            # menu's first row there. The menu and the picker handle Start themselves, as close.
            if screen == "health_h1":
                self.start_health_run()
            elif screen == "pick":
                self.confirm_ticked()
            elif screen == "text":
                self.handle_text(name)
            elif screen == "menu":
                return self.handle_menu(name)
            elif screen == "hotkey":
                self.handle_hotkey(name)
            elif screen in ("colledit", "icons"):
                # Start closes the collection editor the way B does, instead of stacking the Row
                # Stack menu on top of a screen that menu is what opened.
                self.go_back()
            else:
                self.enter_menu()
            return
        # The sticks are the owner's own hotkeys (owner 2026-09-14). They used to open the
        # controls menu, which now lives inside the Start menu instead, so both are free to
        # do whatever the owner set them to - one press, on the game under the cursor.
        # (Start+Select is gone entirely - owner ruling 2026-09-14, see the note above.)
        if name in ("L3", "R3") and screen not in ("menu", "hotkey", "text", "colledit", "icons"):
            self.apply_hotkey(name)
            return

        if screen == "menu":
            return self.handle_menu(name)
        if screen == "hotkey":
            self.handle_hotkey(name)
            return
        if screen == "rows":
            return self.handle_rows(name)
        if screen == "section":
            self.handle_section(name)
        elif screen == "album":
            self.handle_album(name)
        elif screen == "gpage":
            self.handle_gpage(name)
        elif screen == "gfilters":
            self.handle_gfilters(name)
        elif screen == "gsort":
            self.handle_gsort(name)
        elif screen == "gfilteropts":
            self.handle_gfilteropts(name)
        elif screen == "dup":
            self.handle_dup(name)
        elif screen == "colls":
            self.handle_colls(name)
        elif screen == "text":
            self.handle_text(name)
        elif screen == "colledit":
            self.handle_colledit(name)
        elif screen == "icons":
            self.handle_icons(name)
        elif screen == "reports":
            self.handle_reports(name)
        elif screen == "report_kinds":
            self.handle_report_kinds(name)
        elif screen == "report_items":
            self.handle_report_items(name)
        elif screen == "health_h1":
            self.handle_health_h1(name)
        elif screen == "health_h2":
            self.handle_health_h2(name)
        elif screen == "del_ask":
            self.handle_del_ask(name)
        elif screen == "pick":
            self.handle_pick(name)
        elif screen == "confirm":
            self.handle_confirm(name)
        elif screen == "done":
            self.handle_done(name)

    def _health_pump(self):
        """Drains input while a long run holds the main loop. It deliberately does NOT dispatch a
        key (the screen underneath is mid-run and could not survive one) - it keeps `held` true
        and, W4, notices a B press so the run can stop itself at its next safe point."""
        ev = sdl2.SDL_Event()
        while sdl2.SDL_PollEvent(ev):
            if ev.type == sdl2.SDL_CONTROLLERAXISMOTION:
                self.trigger(ev)
            elif ev.type == sdl2.SDL_CONTROLLERBUTTONDOWN:
                bname = BUTTON_MAP.get(ev.cbutton.button)
                if bname:
                    self.held.add(bname)
                    if bname == "B":
                        self.cancel = True      # W4: stop this run at its next safe point
            elif ev.type == sdl2.SDL_CONTROLLERBUTTONUP:
                bname = BUTTON_MAP.get(ev.cbutton.button)
                if bname:
                    self.held.discard(bname)
            elif ev.type == sdl2.SDL_KEYDOWN:
                bname = KEY_MAP.get(ev.key.keysym.sym)
                if bname:
                    self.held.add(bname)
                    if bname == "B":
                        self.cancel = True      # W4: same cancel from the PC harness keyboard
            elif ev.type == sdl2.SDL_KEYUP:
                bname = KEY_MAP.get(ev.key.keysym.sym)
                if bname:
                    self.held.discard(bname)

    def handle_dup(self, name):
        st = self.state
        groups = self.index.get("duplicates", [])
        c = st["cursor"]["dup"]
        if name == "UP":
            self.move_cursor("dup", -1, len(groups))
        elif name == "DOWN":
            self.move_cursor("dup", 1, len(groups))
        elif name == "A" and groups:
            grp = groups[c]
            by_id = {g["id"]: g for g in self.index.get("games", [])}
            members = [by_id[i] for i in grp["ids"] if i in by_id]
            self.enter_games(members, grp["name"], True)
        elif name == "B":
            self.go_back()

    def draw_busy(self, text, frac=None):
        """The "something is happening, wait" screen, shown before a call that blocks.

        ⚠ It paints SETTLE_FRAMES times, not once. This panel cycles between buffers, so a single
        present can land on one the display is not showing - the same defect `SETTLE_FRAMES` was
        introduced for (see its comment above the main loop). Presenting once meant "Turning Wi-Fi
        on…" could simply never appear, and the owner watched a frozen picture for the whole
        25-120 s wait (found 2026-09-15). The gate is HERE rather than at the call sites because
        every caller has the same need: ui_rows, ui_gpage, ui_health, ui_rounds and ui_reports all
        reach this one method."""
        if self.renderer is None:
            return
        # which loading screen this wait shows is decided by draw_loading's first frame
        # (ui_theme.start_loading_screen)
        for _ in range(max(1, SETTLE_FRAMES)):
            self.draw_loading(text, frac)

    # -- drawing --
    def draw(self):
        """The main loop's paint. Reaching it means any wait is over, so the album loading screen
        is freed here; and a page has now been shown, so a later ICON loading screen floats over
        the page instead of over black (ui_theme.start_loading_screen)."""
        self.end_loading_screen()
        self.draw_page()
        self.renderer.present()
        self._page_shown = True

    def draw_page(self):
        # The current screen, not presented: `draw`, and the page behind an icon loading screen.
        # A comment, not a docstring: the controls-help selftest reads this method's string constants.
        self.renderer.clear(C["bg"])
        screen = self.state["screen"]
        if screen == "rows":
            self.draw_rows()
        elif screen == "section":
            self.draw_section()
        elif screen == "gpage":
            self.draw_gpage()
        elif screen == "gfilters":
            self.draw_gfilters()
        elif screen == "gsort":
            self.draw_gsort()
        elif screen == "gfilteropts":
            self.draw_gfilteropts()
        elif screen == "dup":
            self.draw_dup()
        elif screen == "colls":
            self.draw_colls()
        elif screen == "text":
            self.draw_text_picker()
        elif screen == "colledit":
            self.draw_colledit()
        elif screen == "icons":
            self.draw_icons()
        elif screen == "menu":
            self.draw_menu()
        elif screen == "hotkey":
            self.draw_hotkey()
        elif screen == "reports":
            self.draw_reports()
        elif screen == "report_kinds":
            self.draw_report_kinds()
        elif screen == "report_items":
            self.draw_report_items()
        elif screen == "health_h1":
            self.draw_health_h1()
        elif screen == "health_h2":
            self.draw_health_h2()
        elif screen == "del_ask":
            self.draw_del_ask()
        elif screen == "pick":
            self.draw_pick()
        elif screen == "confirm":
            self.draw_confirm()
        elif screen == "done":
            self.draw_done()
        elif screen == "saver":
            self.draw_saver()
        elif screen == "album":
            self.draw_album()
        self.draw_notice()  # item 28: over EVERY screen, modal panels included

    def header(self, title, right_text=""):
        """The one header of every screen (owner ask 2026-09-13): glossy band over a thin rainbow, the
        JSM wordmark at the left ALWAYS, then the screen's title, a discreet Wi-Fi mark and a pulsing
        "act on this" mark (item 11/13). The wordmark is DRAWN from the live skin (no logo bitmap
        any more, owner 2026-09-14); `right_text` goes to the bottom status strip, not here."""
        self._refresh_status_flags()
        # the titlebar is the skin's own chassis panel, not a fixed gloss bar (owner 2026-09-14)
        self.surface("chassis", 0, HEADER_Y0, WIDTH, HEADER_Y1 - HEADER_Y0 - 4)
        # the rule sits directly under the titlebar, so it finishes that box's bottom corners
        self.draw_bands(0, HEADER_Y1 - 4, WIDTH, 4, radius=[0, 0] + self.role_shape("chassis")[0][2:])
        x = MARGIN_L + self.draw_wordmark(MARGIN_L, 5) + 14
        show_wifi = bool(self.status_flags["wifi"])
        show_attn = bool(self.status_flags["restart"])
        show_batt = self.status_flags["battery"] is not None
        batt_w = (self.measure("%d%%" % self.status_flags["battery"], SIZE_SMALL) + 6) if show_batt else 0
        marks_w = (19 if show_wifi else 0) + (24 if show_attn else 0) + batt_w
        right_edge = WIDTH - (marks_w + 24 if marks_w else 16)
        if title:
            # CENTRED ON THE SCREEN, not in the gap between the wordmark and the marks (owner
            # ruling D7, 2026-09-15: "centered against the screen"). The header is not symmetrical
            # - the wordmark is wider than the marks - so centring in the gap reads as permanently
            # slightly right of centre, like a mistake. Clamped to the gap at both ends: a title
            # too long to sit in the middle stops at whichever side it would touch first instead of
            # drawing under the wordmark. Nothing in the program is that long today (`Collections`
            # is the longest), so the clamp is insurance, not a working case.
            text = self.clip_text(title, SIZE_TITLE, right_edge - x)
            tw = self.measure(text, SIZE_TITLE)
            self.draw_text(text, max(x, min((WIDTH - tw) // 2, right_edge - tw)), 5,
                           SIZE_TITLE, C["fg"])
        mark_x = MARGIN_R
        if show_attn:
            mark_x -= 18
            self.draw_attention("✱", mark_x, 9)
            mark_x -= 6
        if show_batt:
            mark_x -= batt_w - 6                           # the mark's own width, gap excluded
            self.draw_battery_mark(mark_x, 11, self.status_flags["battery"],
                                   self.status_flags["charging"])
            mark_x -= 6
        if show_wifi:
            mark_x -= 13
            self.draw_wifi_mark(mark_x, 15)
        if right_text:
            # The position counter lives in the bottom status strip now, not the header (owner
            # 2026-09-14). Drawn here so every screen gets it from its one `header()` call.
            self.draw_right(right_text, MARGIN_R, FOOTER_Y0 + 2, SIZE_SMALL, C["muted"])

    def draw_dup(self):
        groups = self.index.get("duplicates", [])
        # One header design in the whole program (owner ruling D8/R5.3, 2026-09-15): no screen puts
        # two parts in its title. `Library \u203a Duplicates` lost its breadcrumb here.
        self.header("Duplicates", "%d groups" % len(groups))
        c = self.state["cursor"]["dup"]
        top, bottom = visible_window(c, len(groups))
        y = ROWS_Y0
        for i in range(top, bottom):
            g = groups[i]
            color = self.row_highlight(y, i == c)
            count_text = "%d systems" % len(g["ids"])
            count_w = self.measure(count_text, SIZE_ROW)
            self.draw_text(self.clip_text(g["name"], SIZE_ROW, 480 - 24 - count_w - 8), 24, y + 5, SIZE_ROW, color)
            self.draw_right(count_text, 480, y + 5, SIZE_ROW, C["muted"])
            self.draw_right(library.human_bytes(g["bytes"]), NUM_COL_R, y + 5, SIZE_ROW, C["muted"])
            y += ROW_H
        self.draw_scrollbar(top, bottom - top, len(groups))

    # -- main loop --
    def frame(self):
        """One painted frame of the main loop, and the ONE place the redraw flag is cleared.
        Cleared BEFORE the paint, so anything the paint itself changes (the toast draw_notice
        expires) arms the NEXT frame instead of being swallowed by this one. A plain
        `self.draw()` called from a blocking run's progress callback deliberately does NOT clear
        it: the state can move again after that forced paint, and the loop still owes a frame
        when the blocking call returns.

        BLANKED (R2, backlight at 0) paints NOTHING, whatever armed the repaint. The blank exists
        to stop burning battery (owner correction 2026-09-14) and it did not: `run()` re-arms
        `dirty` on every single pass while `status_flags["restart"]` is set - the pulsing "a change
        is waiting" mark - and `record_play` queues a "played" change on EVERY game launch, which
        is exactly what turns that flag on. So from the owner's first game onward the loop
        repainted ~60 times a second behind a dead panel (found 2026-09-15). The gate is HERE, on
        the paint, and not on the arming: the pulse is a deliberate animation the owner asked for,
        and every other armer is legitimate too. `dirty` is left SET, so the frame this pass owed
        is painted the moment `wake()` lights the panel again."""
        if self._blanked:
            return
        self.dirty = False
        self.draw()

    def _apply_idle(self, now):
        """R2 (owner correction 2026-09-14): idle -> dim -> BLANK (backlight fully off, not the
        drawn saver screen - the saver's drifting wordmark repaints every frame, `app.py:1141-
        1145`, which is exactly the CPU/backlight cost the owner asked to stop). Plain time
        comparisons, no drawing, and this never touches `self.dirty` (SPEC.md:674's trap).

        ⚠ What stops the repaint is `frame()`'s gate on `_blanked`, NOT an absence of arming.
        These lines used to claim "the screen underneath is simply not repainted while blanked,
        because nothing arms it" - and that was false: `run()` arms `dirty` on every pass while
        `status_flags["restart"]` is set, and `record_play` sets that flag on every game launch,
        so the blanked screen repainted at full rate (found 2026-09-15). Never re-derive "nothing
        paints" from "nothing arms it"; the gate is the thing that holds.

        `_dim_saved_brightness` always holds the ORIGINAL value (from before dim), never the dim
        floor: the blank step reuses it if dim already set it, so a dim->blank->wake sequence
        restores the original, not 8. `write_brightness(0)`/`read_brightness()` are no-ops/None
        off-device (settings.py, same shape as battery()), so `_blanked` never turns on there and
        this whole method is inert off-device."""
        if self.state["screen"] == "saver":
            # R21.4 (owner ruling, 2026-09-15): the Picture show is the ONE screen the idle timer
            # does not act on - "to see a picture, you cannot have a black screen". Nothing else
            # changes: the dim and the blank still fire normally on every other screen, and this
            # gate lapses the moment Select ends the show. There is deliberately NO timeout of
            # its own: a show left running holds the panel lit until the battery runs down, which
            # the owner accepted - opening it is a deliberate act and the power button sleeps the
            # console. The gate is HERE, on the one method that decides idle, rather than at its
            # caller, so no future caller can miss it.
            return
        idle_for = now - self.last_input_t
        if idle_for >= settings.IDLE_BLANK_SECONDS:
            if not self._blanked:
                cur = self._dim_saved_brightness
                if cur is None:
                    cur = settings.read_brightness()
                if cur is not None:
                    self._dim_saved_brightness = cur
                    settings.write_brightness(0)
                    self._blanked = True
        elif idle_for >= settings.IDLE_DIM_SECONDS and self._dim_saved_brightness is None:
            cur = settings.read_brightness()
            if cur is not None:
                self._dim_saved_brightness = cur
                settings.write_brightness(settings.IDLE_DIM_BRIGHTNESS)

    PLYMOUTH_THEME = "/usr/share/plymouth/themes/unicorn"

    def pick_boot_splash(self):
        """Choose the picture the NEXT boot's splash screen will show.

        The boot splash (Plymouth) runs long before the SD card's `/roms` union is mounted, so it
        can only read the root partition — it cannot reach `assets/splash/`. Its theme therefore
        keeps its own copy of the set at `<theme>/pics/` and draws one fixed file, `splash.png`.
        This copies a random one of those over `splash.png`, so the picture is chosen here, in
        Python, where it can be tested — rather than in the theme's own script, where the only way
        to find out whether its random number works is to reboot the console.

        Written by `durable_write.replace_file` (temp file, synced, renamed over, folder synced): a
        half-copied `splash.png` would be what the splash reads if power went at the wrong moment,
        and a truncated PNG is a broken boot screen.

        ⚠ This can NEVER raise. Row Stack is the front-end with nothing under it — an exception on
        this path costs the owner three crashes and the blue rescue menu, to decorate a screen.
        Any failure here simply leaves the previous picture in place, which is always valid.
        """
        try:
            pics = os.path.join(self.PLYMOUTH_THEME, "pics")
            names = [n for n in os.listdir(pics) if n.lower().endswith(".png")]
            if not names:
                return
            with open(os.path.join(pics, random.choice(names)), "rb") as src:
                durable_write.replace_file(os.path.join(self.PLYMOUTH_THEME, "splash.png"), src.read())
        except Exception:
            pass

    def run(self):
        try:
            # The boot splash is closed by RowStack.sh before every start, before it paints the early
            # picture (boot_frame.py) that stays up until SDL's first frame (2026-12-24).
            self.pick_boot_splash()
            self.init_sdl()
            # D2: the panel showed NOTHING for the whole 5.75 s from launch to the rows screen
            # (measured on the console 2026-09-15), which is indistinguishable from a dead
            # handheld - the owner's "opening Row Stack takes 10-15 seconds" complaint is mostly
            # this blank. The program already draws a loading screen on a FULL scan, through the
            # `progress` callback below; on a warm reopen `load_index` returns the cached index
            # without ever calling it, so on the common launch nothing is drawn at all.
            # `init_sdl()` above is the last thing the picture needs (renderer, fonts, the unicorn
            # texture), so the loading screen goes on screen HERE - ~3.2 s earlier - and every
            # slow step after it happens behind a picture instead of behind a black panel.
            # ⚠ `draw_busy`, never a bare `draw_loading`: this panel cycles buffers and a single
            # present can land on one it is not showing (SETTLE_FRAMES, above). An early frame
            # that ignores that is an early frame nobody sees.
            self.draw_busy("Loading library…")
            self.load(rescan=False)
            self.enter_rows()
            # R2's idle clock has been running since __init__ - i.e. since before SDL, the fonts
            # and the 8 MB index - so on the device 5.75 s of the 60 s dim timer was already spent
            # before the owner could see or press anything, and D2's early frame does not change
            # that (a loading screen is not a console the owner can act on). Restamped HERE,
            # through `wake()` - the ONE place the idle clock is reset - at the moment Row Stack
            # actually becomes usable. Nothing else happens: at this point the backlight was never
            # touched, so `_dim_saved_brightness` is None and `_blanked` is False.
            self.wake()
            # None: nothing due; True: this start's choice of the next start's early picture, made
            # once the menu is on screen; False: a settings save's check (save_prefs)
            self._boot_frame_due = True
            ev = sdl2.SDL_Event()
            running = True
            while running:
                while sdl2.SDL_PollEvent(ev):
                    if ev.type == sdl2.SDL_QUIT:
                        running = False
                    elif ev.type == sdl2.SDL_CONTROLLERDEVICEADDED:
                        sdl2.SDL_GameControllerOpen(ev.cdevice.which)  # pad enumerated after init
                    elif ev.type == sdl2.SDL_CONTROLLERAXISMOTION:
                        if self.trigger(ev):
                            self.handle(TRIGGER_MAP[ev.caxis.axis])
                    elif ev.type == sdl2.SDL_CONTROLLERBUTTONDOWN:
                        name = BUTTON_MAP.get(ev.cbutton.button)
                        if name:
                            self.held.add(name)
                            self.handle(name)
                    elif ev.type == sdl2.SDL_CONTROLLERBUTTONUP:
                        name = BUTTON_MAP.get(ev.cbutton.button)
                        if name:
                            self.held.discard(name)
                    elif ev.type == sdl2.SDL_KEYDOWN:
                        name = KEY_MAP.get(ev.key.keysym.sym)
                        if name:
                            self.held.add(name)
                            self.handle(name)
                    elif ev.type == sdl2.SDL_KEYUP:
                        name = KEY_MAP.get(ev.key.keysym.sym)
                        if name:
                            self.held.discard(name)
                    elif ev.type == sdl2.SDL_WINDOWEVENT:
                        self.dirty = True   # shown / uncovered / resized (the PC window harness)
                self._repeat(time.time())
                self._apply_idle(time.time())
                # W1 - everything that can change the picture with NO keypress, in ONE place.
                self._refresh_status_flags()   # throttled to 5 s; arms `dirty` only on a change
                if self.notice and notice_expired(self.notice[1], time.time()):
                    self.dirty = True          # a toast disappears on its own timer
                if self.state["screen"] == "saver" or self.status_flags["restart"]:
                    # the two genuinely animated states: the screen saver's drifting unicorn and
                    # the pulsing attention mark (ui_theme.draw_attention). Both change every
                    # frame, so both keep the flag set - the intended exception, not a bug.
                    self.dirty = True
                if self.dirty:
                    self._settle = SETTLE_FRAMES   # re-arm: every buffer needs the new picture
                if self._settle > 0:
                    self._settle -= 1
                    self.frame()
                elif self._boot_frame_due is not None:
                    # every buffer holds the new picture: renew the next start's early picture
                    boot_frame.renew(self, self._boot_frame_due)
                    self._boot_frame_due = None
                sdl2.SDL_Delay(16)             # a clean frame still yields the CPU
        finally:
            # Runs on every exit path, including an exception mid-loop — the
            # SDL/TTF resources are released even when main() below is about
            # to re-raise/exit non-zero (quit_sdl() itself never raises).
            # The backlight comes back FIRST: leaving here with it at 0 hands the owner a console
            # that looks dead, and nothing downstream of this line would turn it back on.
            self.wake()
            self.quit_sdl()
            self.save_prefs()

    def _repeat(self, now):
        """Auto-repeat for a HELD direction. Called once per loop pass, AFTER the event drain.

        A repeatable button still in `held` is dispatched again through `handle()` - the same call
        a real press makes - so every screen that scrolls (game lists, settings, the collections
        pick list, the reports list) repeats with no per-screen code, and the repeat marks the
        screen dirty exactly the way a press does.

        Release stops it with no bookkeeping: `held` is read fresh each pass, so the moment the
        BUTTONUP/KEYUP lands `name` is None and nothing fires. There is no parallel "is repeating"
        flag that could disagree with `held`, which is why a stuck repeat cannot happen. Both input
        paths (pad and the PC harness keyboard) put the SAME name in that set, so a key and a button
        mapped to UP cannot double-fire.

        ⚠ NOT called from `drain_input` - that one deliberately does not dispatch, and repeating
        there would fire a burst the moment a long scan finished."""
        name = next((n for n in REPEATABLE if n in self.held), None)
        if name != self._repeat_name:       # new hold, a swap, or a release: restart the clock
            self._repeat_name = name
            self._repeat_at = now + REPEAT_DELAY
        elif name is not None and now >= self._repeat_at:
            self._repeat_at = now + REPEAT_INTERVAL
            self.handle(name)

    def trigger(self, ev):
        """Updates `held` for an L2/R2 axis event; True when it is a new press (SPEC § v2 › Buttons)."""
        name = TRIGGER_MAP.get(ev.caxis.axis)
        if not name:
            return False
        pressed, released = trigger_event(ev.caxis.value, name in self.held)
        if pressed:
            self.held.add(name)
        elif released:
            self.held.discard(name)
        return pressed


def _fake_library(app, index):
    """Hand a bare selftest App a library with no rom tree behind it.

    The landing screen no longer builds its numbers from the records - it sums the per-system
    SUMMARIES `library.refresh_index` keeps in index.json - so a fake that sets only `app.index`
    would draw four empty rows. This derives those summaries from the same fake records, which is
    exactly what a real scan would have written, and stands in for the disk read."""
    app.index = index
    app.root = getattr(app, "root", "")
    app._summary = None
    app._rows_cache_key = None
    app._load_skeleton = lambda force=(): {
        "version": library.INDEX_VERSION, "root": app.root, "generated": 0, "empty": {},
        "systems": dict(
            (name, dict(summary, **library.system_aggregates(
                [g for g in index.get("games", []) if g.get("system") == name])))
            for name, summary in (index.get("systems") or {}).items())}
    return app


def selftest():
    import tempfile

    long_text = "one two three four five six seven eight nine ten eleven twelve"
    lines = wrap_pixels(long_text, 100, lambda l: len(l) * 8)
    assert lines and all(len(l) * 8 <= 100 for l in lines)
    assert wrap_pixels("", 100, lambda l: 0) == []

    assert right_x(50, 616) == 566
    assert visible_window(5, 3) == (0, 3)
    # derived from ROWS_VISIBLE, not a literal: this assertion broke when the footer band was
    # removed and the grid grew from 13 rows to 14 (owner ruling 2026-09-14).
    _mid = visible_window(20, 100)
    assert _mid == (20 - ROWS_VISIBLE // 2, 20 - ROWS_VISIBLE // 2 + ROWS_VISIBLE), _mid
    assert visible_window(0, 0) == (0, 0)
    assert scrollbar_thumb(0, 13, 13, 390) is None
    thumb = scrollbar_thumb(0, 13, 100, 390)
    assert thumb[0] >= 12
    assert set(TAG_ICONS) == set(library.TAGS), "every tag has an icon"
    assert len(set(g for g, _c in TAG_ICONS.values())) == len(TAG_ICONS), "no two tags share a glyph"
    assert all(k in C for _g, k in TAG_ICONS.values())

    # item 19 (owner ruling: every carousel wraps) - and the one screen that deliberately pins
    wrap_app = App.__new__(App)
    wrap_app.state = {"cursor": {"dup": 0, "del_ask": 0}}
    wrap_app.move_cursor("dup", -1, 3)
    assert wrap_app.state["cursor"]["dup"] == 2, "UP at the top wraps to the end"
    wrap_app.move_cursor("dup", 1, 3)
    assert wrap_app.state["cursor"]["dup"] == 0, "DOWN at the end wraps to the top"
    wrap_app.move_cursor("dup", 1, 0)
    assert wrap_app.state["cursor"]["dup"] == 0, "an empty list never moves"
    wrap_app.move_cursor_clamped("del_ask", -1, 3)
    assert wrap_app.state["cursor"]["del_ask"] == 0, "the delete question pins its cursor"
    wrap_app.state["cursor"]["del_ask"] = 2
    wrap_app.move_cursor_clamped("del_ask", 1, 3)
    assert wrap_app.state["cursor"]["del_ask"] == 2, "...at both ends"

    # every texture is released BEFORE SDL_Quit (a survivor segfaults the console on exit)
    assert "free_icons" in App.quit_sdl.__code__.co_names, "quit_sdl frees the gpage icon textures"
    assert "free_tiles" in App.quit_sdl.__code__.co_names, "quit_sdl frees the row tiles"

    assert notice_expired(5, 5) is True
    assert notice_expired(5, 4.999) is False
    assert notice_expired(4, 5) is True

    # item 28: set_notice's API is unchanged; what changed is that it DRAWS as a toast, over the
    # screen, and never as footer text again
    assert not hasattr(App, "footer_text"), "the footer lost its notice job"
    assert not hasattr(App, "legend"), (
        "the footer band is gone (owner 2026-09-14) - nothing may draw one again")
    toast_app = App.__new__(App)
    toast_app.notice, toast_app._notice_color = None, None
    toasts = []
    toast_app.draw_toast = lambda text, danger=False: toasts.append((text, danger))
    toast_app.draw_notice()
    assert toasts == [], "no notice, no toast"
    toast_app.set_notice("Applied")
    toast_app.draw_notice()
    assert toasts == [("Applied", False)]
    toast_app.set_notice("Name taken", C["drop"])
    toast_app.draw_notice()
    assert toasts[-1] == ("Name taken", True), "a drop notice reads as a warning toast"
    toast_app.notice = ("stale", time.time() - 1)
    toast_app.draw_notice()
    assert toast_app.notice is None and len(toasts) == 2, "expired: cleared, never drawn"
    assert toast_app.dirty is True, "W1: a new toast is a new picture, so it arms a repaint"

    # W1 - the redraw flag. The loop paints ONLY when it is set, so the two halves that make that
    # safe are checked here: every key arms it, and a painted frame clears it.
    # a) handle() is the ONE input funnel and arms the flag as its FIRST statement, before any
    #    dispatch and before any early return. Driven here on a screen name that has no handler at
    #    all - if it is armed for THAT, no real screen can be left out.
    dirty_app = App.__new__(App)
    dirty_app.state = {"screen": "no-such-screen", "stack": [], "cursor": {}}
    dirty_app.held = set()
    dirty_app.dirty = False
    dirty_app._dim_saved_brightness = None
    dirty_app._blanked = False
    dirty_app.handle("DOWN")
    assert dirty_app.dirty is True, "handle() arms the redraw flag before it dispatches"
    assert dirty_app.last_input_t > 0, "handle() stamps the idle clock (R2)"

    # R2 (owner correction 2026-09-14): idle -> dim -> BLANK (backlight 0, not the saver screen).
    # Faked read/write_brightness so this runs off-device and proves the sequence, not just states
    # it: dim then blank must remember the ORIGINAL value, never overwrite it with the dim floor,
    # and the wake press must be swallowed before it can reach a real screen's dispatch.
    old_read, old_write = settings.read_brightness, settings.write_brightness
    try:
        backlight = {"level": 32}
        settings.read_brightness = lambda: backlight["level"]
        settings.write_brightness = lambda v: backlight.__setitem__("level", int(v))

        idle_app = App.__new__(App)
        idle_app.last_input_t = 0.0
        idle_app._dim_saved_brightness = None
        idle_app._blanked = False
        idle_app.dirty = False
        # R21.4: `_apply_idle` now reads the screen (it is suspended on the Picture show), so the
        # fixture carries one. Nothing else about this App is set up - see the wake proof below.
        idle_app.state = {"screen": "rows"}

        idle_app._apply_idle(settings.IDLE_DIM_SECONDS + 1)   # crosses DIM only
        assert backlight["level"] == settings.IDLE_DIM_BRIGHTNESS, "dim wrote the dim floor"
        assert idle_app._dim_saved_brightness == 32, "dim remembered the ORIGINAL value"
        assert idle_app._blanked is False, "dim alone never blanks"
        assert idle_app.dirty is False, "dim is a one-shot file write - it never arms a repaint"

        idle_app._apply_idle(settings.IDLE_BLANK_SECONDS + 1)  # now crosses BLANK too
        assert backlight["level"] == 0, "blank wrote 0, the backlight goes fully off"
        assert idle_app._dim_saved_brightness == 32, (
            "blank must NOT overwrite the remembered value with the dim floor (8) - the bug the "
            "owner named explicitly")
        assert idle_app._blanked is True
        assert idle_app.dirty is False, "_apply_idle itself never arms a repaint"

        # ⚠ The assert that used to stand here read "nothing sets `dirty` while blanked, so the
        # loop never paints" - checked with NOTHING queued, which is the one case that cannot
        # fail. Things DO arm it while blanked: `run()` re-arms `dirty` every pass while
        # `status_flags["restart"]` is set, and `record_play` sets that flag on every game launch.
        # So this drives the case that slipped through: blanked, with the pulsing mark armed.
        blank_app = App.__new__(App)
        blank_app.state = {"screen": "no-such-screen"}
        blank_app._blanked = True
        blank_app.dirty = True
        blank_app.status_flags = {"wifi": None, "restart": True, "battery": None,
                                  "charging": False, "checked_at": time.time()}
        try:
            blank_app.frame()   # a bare App has no renderer: a real paint dies in draw()
        except AttributeError:
            raise AssertionError(
                "a BLANKED screen painted: frame() reached draw() with `_blanked` True, so the "
                "~60 fps repaint behind a backlight at 0 is back - see frame()'s docstring")
        assert blank_app.dirty is True, (
            "blanked: frame() painted NOTHING even with the pulsing `restart` mark armed - and it "
            "KEPT the owed repaint, which is what makes the picture correct again on wake")
        blank_app._blanked = False
        try:
            blank_app.frame()
        except AttributeError:
            pass
        assert blank_app.dirty is False, "lit again: the same frame() paints and clears the flag"

        # a second idle pass while already blanked must not write again (no repeated 0 -> 0 churn,
        # and no accidental re-read of the dim floor into the remembered value)
        idle_app._apply_idle(settings.IDLE_BLANK_SECONDS + 2)
        assert backlight["level"] == 0 and idle_app._dim_saved_brightness == 32

        # wake: the press must be SWALLOWED - restore-and-return, before the screen's own dispatch
        # is reached. `idle_app` is a bare App carrying nothing but the fields set above and a
        # screen NAME, so a fall-through reaches `handle_rows`, which dies on `rows_data()` /
        # `st["row"]` - neither of which this fixture has. Returning from the call at all IS the
        # proof; before R21.4 the same proof was the absence of `.state`, which the idle gate now
        # needs (it is suspended on the Picture show).
        idle_app.held = set()
        idle_app.handle("A")
        assert backlight["level"] == 32, "wake restored the ORIGINAL value, not the dim floor (8)"
        assert idle_app._dim_saved_brightness is None
        assert idle_app._blanked is False
        assert idle_app.state == {"screen": "rows"}, (
            "the wake press never reached dispatch - handle() would have crashed inside "
            "handle_rows otherwise, which is the proof that it was swallowed")

        # R21.4 (owner ruling D39/§ 21): the idle dim-and-blank is SUSPENDED while the Picture show
        # is up - "to see a picture, you cannot have a black screen" - and fires normally on every
        # other screen. Both halves are proved here, from the same clean starting state.
        show_app = App.__new__(App)
        show_app.last_input_t = 0.0
        show_app._dim_saved_brightness = None
        show_app._blanked = False
        show_app.dirty = False
        show_app.state = {"screen": "saver"}
        backlight["level"] = 32
        show_app._apply_idle(settings.IDLE_BLANK_SECONDS + 1)   # well past BOTH thresholds
        assert backlight["level"] == 32 and show_app._blanked is False \
            and show_app._dim_saved_brightness is None, (
                "the Picture show blanked itself: a show that goes dark after three minutes shows "
                "nothing (requirements § 21 R21.4)")
        show_app.state["screen"] = "rows"      # the same App, the same idle clock, any other screen
        show_app._apply_idle(settings.IDLE_BLANK_SECONDS + 1)
        assert backlight["level"] == 0 and show_app._blanked is True, (
            "the suspension is the Picture show's ALONE - the idle blank must still fire everywhere "
            "else, unchanged")
        settings.write_brightness(32)

        # off-device (both read/write raise/no-op -> read_brightness() is None): the whole thing
        # is inert, exactly like today's dim path.
        settings.read_brightness = lambda: None
        settings.write_brightness = lambda v: (_ for _ in ()).throw(AssertionError(
            "write_brightness must never be called off-device"))
        off_app = App.__new__(App)
        off_app.last_input_t = 0.0
        off_app._dim_saved_brightness = None
        off_app._blanked = False
        off_app.dirty = False
        off_app.state = {"screen": "rows"}
        off_app._apply_idle(settings.IDLE_BLANK_SECONDS + 1)
        assert off_app._blanked is False and off_app._dim_saved_brightness is None, (
            "off-device, read_brightness() is None, so dim/blank never engage")
    finally:
        settings.read_brightness, settings.write_brightness = old_read, old_write

    # b) frame() clears it BEFORE the paint, so anything the paint itself changes (the toast that
    #    expires inside draw_notice) arms the NEXT frame instead of being swallowed by this one.
    #    A bare App has no renderer, so the frame dies at draw()'s first paint call - after the
    #    clear, which is exactly what this is proving.
    frame_app = App.__new__(App)
    frame_app.dirty = True
    frame_app._blanked = False    # lit: frame()'s blank gate must let this one through
    frame_app.state = {"screen": "no-such-screen"}
    try:
        frame_app.frame()
    except AttributeError:
        pass
    assert frame_app.dirty is False, "a painted frame clears the flag before it paints"
    # c) the loop is the only caller of frame(), and it is what keeps the two animated states and
    #    the toast timer painting with no keypress.
    for token in ("dirty", "frame", "_refresh_status_flags", "notice_expired"):
        assert token in App.run.__code__.co_names, "the main loop lost %r" % token

    # themes (item 12): App.set_theme wires ui_theme.set_theme + clear_text_cache + persistence,
    # round-tripped through prefs.json exactly like presets/filter/sort/last
    theme_app = App.__new__(App)
    theme_app.app_dir = tempfile.mkdtemp(prefix="jsm-theme-selftest-")
    theme_app.text_cache = {}
    theme_app.presets, theme_app.last = {"R1": None, "R2": None}, None
    theme_app.coll_icons = {}
    theme_app.state = {"filter": dict(FILTER_DEFAULT), "sort": dict(SORT_DEFAULT)}
    _t = [n for n in ui_theme.THEME_NAMES if n != ui_theme.DEFAULT_THEME][0]
    theme_app.set_theme(_t)
    assert theme_app.theme == _t and C["bg"] == ui_theme.THEMES[_t]["bg"]
    assert theme_app.text_cache == {}, "set_theme clears the text cache"
    reloaded = prefs.load(theme_app.app_dir, FILTER_DEFAULT, SORT_DEFAULT, SORT_FIELDS)
    assert reloaded["theme"] == _t, "persisted by save_prefs"
    theme_app.set_theme(ui_theme.DEFAULT_THEME)  # leave C/BANDS as the other selftests expect

    # header status marks (item 11/13): throttled to STATUS_REFRESH_SECONDS, never per frame
    calls = {"n": 0}

    def fake_wifi_on():
        calls["n"] += 1
        return True
    old_wifi_on, old_pending_restart = settings.wifi_on, settings.pending_restart
    settings.wifi_on = fake_wifi_on
    settings.pending_restart = lambda app_dir: False
    try:
        status_app = App.__new__(App)
        status_app.app_dir = theme_app.app_dir
        status_app.status_flags = {"wifi": None, "restart": False, "checked_at": 0.0}
        status_app._blanked = False        # the method reads it: a blanked screen polls nothing
        status_app._refresh_status_flags()
        assert calls["n"] == 1 and status_app.status_flags["wifi"] is True
        status_app._refresh_status_flags()
        assert calls["n"] == 1, "a second call inside the window must not re-read"
        status_app.status_flags["checked_at"] -= STATUS_REFRESH_SECONDS + 1
        status_app._refresh_status_flags()
        assert calls["n"] == 2, "past the window: reads again"
        # 2026-09-15: nothing is on screen while blanked, so nothing is polled - `wifi_on()` forks
        # an nmcli (0.105 s measured on the device) and this runs on every pass of the loop.
        status_app._blanked = True
        status_app.status_flags["checked_at"] -= STATUS_REFRESH_SECONDS + 1
        status_app._refresh_status_flags()
        assert calls["n"] == 2, "a blanked screen must not poll, however stale the throttle is"
        status_app._blanked = False
        status_app._refresh_status_flags()
        assert calls["n"] == 3, "...and it reads again on the first pass after waking"
        # W1: run() calls this every pass now (a screen that is not being redrawn would never
        # notice the battery move), so it must arm a repaint only when a value actually MOVED.
        status_app.dirty = False
        status_app.status_flags["checked_at"] -= STATUS_REFRESH_SECONDS + 1
        status_app._refresh_status_flags()
        assert status_app.dirty is False, "same values: the throttle tick paints nothing"
        settings.wifi_on = lambda: False
        status_app.status_flags["checked_at"] -= STATUS_REFRESH_SECONDS + 1
        status_app._refresh_status_flags()
        assert status_app.dirty is True, "Wi-Fi went away: that is a new picture"
    finally:
        settings.wifi_on, settings.pending_restart = old_wifi_on, old_pending_restart

    # rows/System row wiring (replaces the old home menu; decision 1: one games page everywhere)
    app = App.__new__(App)
    _fake_library(app, {"systems": {"psx": {"count": 2, "bytes": 10}}, "games": [],
                        "duplicates": [{"bytes": 1}]})
    app.marks = {"marks": {}}
    app.app_dir = tempfile.mkdtemp(prefix="jsm-home-selftest-")
    app._marks_version = 0
    app._coll_version = 0
    app._coll_cache = None   # Select now dispatches into handle_rows, which reads collections
    app._list_gen = 0
    app.franchises = {}
    app.presets = {"R1": None, "R2": None}
    app.held = set()
    app.notice = None
    app._dim_saved_brightness = None
    app._blanked = False
    app.state = {"screen": "rows", "stack": [], "cursor": {"dup": 0}, "section_state": {}}
    app.enter_rows()
    assert app.state["screen"] == "rows" and app.state["row"] == 2, "starts on the Consoles row"

    # The Encyclopedia card (E14 corrected): physical slot 0 inside Consoles, styled like Manage
    # collections and skipped as the cold-start cursor. A on its card launches the separate program.
    import ui_rows as _ur
    keys = [r["key"] for r in app.rows_data()]
    assert keys == ["genres", "collections", "consoles", "system"], keys
    assert [i["key"] for i in app.rows_data()[3]["items"]] == [s["key"] for s in settings.SECTIONS] \
        and app.rows_data()[3]["items"][0]["key"] == "albums", \
        "the System row holds the cards in SECTIONS' order, Albums first"
    assert app.rows_data()[2]["items"][0]["key"] == "encyclopedia"
    assert app.state["row_idx"][2] == 1, "Consoles opens on the first real console, not Encyclopedia"
    assert len(app.state["row_idx"]) == len(keys), "one cursor per row"
    app.state["row_idx"] = [0, 3, 1, 2, 9]   # longer/stale cursor lists are trimmed to real rows
    app.enter_rows()
    assert app.state["row_idx"] == [0, 3, 1, 2], "row positions are kept and stale extras trimmed"
    launched, real = [], app.launch_script
    app.launch_script = launched.append
    app.state["row"] = keys.index("consoles")
    app.state["row_idx"][app.state["row"]] = 0
    app.handle_rows("A")
    app.launch_script = real
    assert launched == [_ur.ENCYCLOPEDIA_LAUNCHER] == ["/roms/tools/Encyclopedia.sh"], launched
    app.state["row"] = 2

    # A script row re-reads the WHOLE card when it returns: the Tailscale account screen signed the
    # console in and the Tailscale switch kept the Off it read before (owner, 2026-09-16).
    net = next(s for s in settings.SECTIONS if s["key"] == "network")
    real_read, real_cmd = settings.read_state, settings.open_command
    live = {"tailscale": False}
    settings.read_state = lambda item, app_dir=None: live.get(item.get("key"))
    settings.open_command = lambda item: "true"
    try:
        app.launch_script = lambda cmd: live.__setitem__("tailscale", True)
        app.enter_section(net)
        assert app.state["section_state"]["tailscale"] is False
        acct = next(i for i in app.state["section_items"] if i["key"] == "tailscale_account")
        app._activate_section_item(acct)
        assert app.state["section_state"]["tailscale"] is True, app.state["section_state"]
    finally:
        settings.read_state, settings.open_command, app.launch_script = real_read, real_cmd, real
        app.go_back()
    app.state["row"] = 2

    # Owner ruling 2026-09-14: Start opens the Row Stack menu (the two stick hotkeys, this screen's
    # controls, and the three power rows). Owner rulings 2026-09-15: no Exit row - the console boots
    # on Row Stack and stops on it - and Turn off / Restart live in this menu. There is no Sleep row
    # (D38, § 21 R21.2): a short press of the power button already suspends the console, and no
    # Picture show row either (D50, § 26 R26.1): Select is its only way in. Restart Row Stack was
    # added 2026-09-16 (owner: "restart Row Stack, so it does not restart the whole system")
    # and sits FIRST of the three - it is the lightest of them, the console stays on.
    app.handle("START")
    assert app.state["screen"] == "menu" and app.state["menu_under"] == "rows", "Start opens the menu"
    menu_keys = [r[0] for r in app.menu_rows()]
    assert menu_keys == ["set:L3", "set:R3", "power:restart_app", "power:restart",
                         "power:power_off"], \
        "no surprise-me row outside a games page, no Exit row anywhere, no Sleep row, no Picture " \
        "show row, the three power rows last, lightest first"
    assert "saver" not in menu_keys, \
        "the Picture show has NO menu row (owner ruling D50, 2026-09-16). It was DELIBERATELY " \
        "removed, not lost: Select opens the show from every screen and is the only way in. The " \
        "screen and all its machinery stay. Do not restore the row without a new owner ruling"
    # A power row asks first, answers No by default, and only a moved-to Yes runs its command.
    ran = []
    app.launch_script = ran.append
    app.state["cursor"]["menu"] = menu_keys.index("power:power_off")
    app.handle("A")
    assert app.state["section_confirm"]["key"] == "power_off" and app.state["screen"] == "menu", \
        "Turn off asks first, over the menu"
    app.handle("A")
    assert ran == [] and not app.state["section_confirm"], "the default answer is No"
    app.handle("A")
    app.handle("B")
    assert ran == [] and not app.state["section_confirm"], "B cancels the question"
    app.handle("A")
    app.handle("RIGHT")
    app.handle("A")
    assert ran == ["/roms/tools/RowStack.sh --save; systemctl poweroff"], ("Yes turns it off, saving first", ran)
    del app.launch_script
    assert app.state["screen"] == "menu", "the question closed, the menu is still there"
    # Restart Row Stack (owner ask 2026-09-16): the SAME Yes/No gate, and a command that restarts
    # ONLY the front-end. `systemctl restart emulationstation` replaces the Row Stack process; the
    # Linux system underneath keeps running, which is the whole point of the row - it is quick and
    # it does not drop a remote connection. The `--save` prefix is what writes the staged edits:
    # RowStack.sh never stops or restarts EmulationStation on its own (owner ruling 2026-09-28), so
    # this prefix is the ONLY thing that applies them before the restart - and the restart SIGTERMs
    # the whole unit cgroup anyway, so no exit path of ours is reached. Guard the words too: a future
    # edit that turned this into poweroff/reboot would restart the whole console and read the same on
    # screen.
    ran = []
    app.launch_script = ran.append
    app.state["cursor"]["menu"] = menu_keys.index("power:restart_app")
    app.handle("A")
    assert app.state["section_confirm"]["key"] == "restart_app" and app.state["screen"] == "menu", \
        "Restart Row Stack asks first too - it throws away whatever is on screen"
    app.handle("A")
    assert ran == [] and not app.state["section_confirm"], "the default answer is No here too"
    app.handle("A")
    app.handle("RIGHT")
    app.handle("A")
    assert ran == ["/roms/tools/RowStack.sh --save; systemctl restart emulationstation"], \
        ("Yes restarts the front-end only, saving first", ran)
    assert "poweroff" not in ran[0] and "reboot" not in ran[0], \
        "this row must NEVER take the console down - it restarts Row Stack, nothing else"
    del app.launch_script
    assert app.state["screen"] == "menu", "the question closed, the menu is still there"
    app.handle("B")
    assert app.state["screen"] == "rows", "B closes the menu"
    # W2 (owner ruling 2026-09-14): the Picture show covers the screen it was opened over, and ANY
    # button puts that screen back exactly as it was - proven on the Select path below, which is the
    # only way in since D50 took the menu row away.
    app.handle("L3")
    assert app.state["screen"] == "rows", "an unset stick does nothing but say so"
    assert "Left stick" in (app.notice or ("",))[0], "and it always says something"
    # Select OPENS the Picture show, from every screen (owner ruling D39, 2026-09-15). It stopped
    # exiting Row Stack on 2026-09-14 and was free until this; it blanks nothing - the backlight
    # design in the same dictation was dropped.
    app.handle("SELECT")
    assert app.state["screen"] == "saver", "Select opens the Picture show"
    app.handle("SELECT")
    assert app.state["screen"] == "rows", "and Select puts back exactly the screen it covered"
    app.handle("START")
    app.handle("SELECT")
    assert app.state["screen"] == "saver", "...from inside the menu too: Select no longer closes it"
    app.handle("SELECT")
    assert app.state["screen"] == "menu", "the menu is still underneath, where it was"
    app.handle("B")
    assert app.state["screen"] == "rows", "B still closes the menu"
    # Owner ruling 2026-09-14: Start+Select does nothing, anywhere. It was never atomic - the check
    # fired on whichever button landed SECOND, so the FIRST one always ran its screen's ordinary
    # Start action first (on the text keyboard, that COMMITS the typed value to disk).
    app.held = {"SELECT"}
    app.handle("START")
    assert app.state["screen"] == "menu", "Start with Select held is an ordinary Start: the menu"
    app.handle("B")
    app.held = {"START"}
    app.handle("SELECT")
    assert app.state["screen"] == "saver", (
        "...and Select with Start held is an ordinary Select: the Picture show. The binding is "
        "deliberately NOT gated on `held` - Start+Select was never atomic and is gone entirely")
    app.handle("SELECT")
    assert app.state["screen"] == "rows"
    app.held = set()

    # -- "About this console" (requirements § 20 R20.1): an `info` row draws its facts OVER the
    # card and takes no input but closing, so B leaves the card exactly where it was - the same
    # idiom the danger confirm above uses, and the reason it is not a screen of its own.
    device = [s for s in settings.SECTIONS if s["key"] == "device"][0]
    app.enter_section(device)
    assert [i["key"] for i in app.state["section_items"]][0] == "system_info"
    app.state["cursor"]["section"] = 0
    app.handle("A")
    assert app.state["section_info"]["key"] == "system_info", "A opens the facts pop-up"
    assert app.state["screen"] == "section", "over the card, not a screen of its own"
    app.handle("A")
    assert app.state["section_info"], "nothing but B or Start closes it"
    app.handle("B")
    assert not app.state["section_info"] and app.state["screen"] == "section", \
        "B closes it and the card is where it was"
    app.handle("B")
    assert app.state["screen"] == "rows"

    # -- "Network details": the same in-place facts pop-up pattern as About this console, but
    # opened from the Network card instead of shelling out to the stock blue Network Info screen.
    network = [s for s in settings.SECTIONS if s["key"] == "network"][0]
    app.enter_section(network)
    assert [i["key"] for i in app.state["section_items"]][0:3] == [
        "wifi", "manage_networks", "network_info"]
    app.state["cursor"]["section"] = 2
    app.handle("A")
    assert app.state["section_info"]["key"] == "network_info", "A opens the Network facts pop-up"
    assert app.state["screen"] == "section", "over the card, not a stock script screen"
    app.handle("A")
    assert app.state["section_info"], "nothing but B or Start closes it"
    app.handle("B")
    assert not app.state["section_info"] and app.state["screen"] == "section", \
        "B closes it and the Network card is where it was"
    app.handle("B")
    assert app.state["screen"] == "rows"

    # every screen draw() can put up has its own entry in the ONE per-screen control list
    # (the screen dispatch is `draw_page` since 2026-11-28; `draw` presents it)
    drawn = set(c for c in App.draw_page.__code__.co_consts if isinstance(c, str))
    # draw()'s string constants are its screen names plus the two dict keys it reads ("screen",
    # "bg") and the menu itself, which has no controls page of its own.
    drawn -= {"screen", "bg"}
    assert drawn and not [s for s in drawn if s not in HELP], \
        "screens with no controls entry: %r" % sorted(s for s in drawn if s not in HELP)

    app.open_jsm("health")
    assert app.state["screen"] == "health_h1"
    app.state = {"screen": "rows", "stack": [], "cursor": {"dup": 0}, "row": 2, "row_idx": [0, 0, 0, 0]}

    # Delete tagged, reached through the System row's "jsm" item (no more home menu)
    _fake_library(app, {"systems": {}, "duplicates": [], "games": [
        {"id": "psx/A.chd", "system": "psx", "name": "A", "bytes": 5},
        {"id": "psx/B.chd", "system": "psx", "name": "B", "bytes": 7},
        {"id": "psx/C.chd", "system": "psx", "name": "C", "bytes": 9}]})
    app.marks = {"marks": {"psx/A.chd": {"mark": "drop"}, "psx/B.chd": {"mark": "drop"},
                           "psx/C.chd": {"mark": "keep"}}}
    app.notice = None
    app.held = set()
    app.state = {"screen": "rows", "stack": [], "cursor": {"del_ask": 0, "pick": 0},
                 "row": 2, "row_idx": [0, 0, 0, 0]}
    app.open_jsm("delete")
    assert app.state["screen"] == "del_ask" and app.state["pick_ticked"] == {"psx/A.chd", "psx/B.chd"}
    app.state["cursor"]["del_ask"] = 1
    app.handle_del_ask("A")
    assert app.state["screen"] == "pick"
    app.handle_pick("X")
    assert app.state["pick_ticked"] == set()
    app.handle("START")
    assert app.state["screen"] == "pick", "nothing ticked: no confirm"
    app.handle_pick("DOWN")
    app.handle_pick("A")
    assert [i["id"] for i in app.picked()] == ["psx/B.chd"]
    app.handle("START")
    assert app.state["screen"] == "confirm" and app.state["job"] == "delete"
    app.handle_confirm("B")
    app.handle_pick("B")
    app.handle_del_ask("B")
    assert app.state["screen"] == "rows"
    assert app.marks["marks"]["psx/A.chd"] == {"mark": "drop"}, "unticking never clears a mark"

    # arcade clones (owner ask 2026-09-11): a ticked parent is flagged only while a clone stays
    app.state = {"screen": "rows", "stack": [], "cursor": {"pick": 0}, "job": "delete",
                 "pick_items": [{"id": "mame2003/ssf2.zip"}, {"id": "mame2003/ssf2t.zip"}],
                 "pick_ticked": {"mame2003/ssf2.zip"},
                 "pick_clones": {"mame2003/ssf2.zip": ["mame2003/ssf2t.zip"]}}
    assert app.parents_keeping_clones() == {"mame2003/ssf2.zip": 1}
    app.state["pick_ticked"] = {"mame2003/ssf2.zip", "mame2003/ssf2t.zip"}
    assert app.parents_keeping_clones() == {}, "parent and clone both deleted: nothing breaks"

    # Health fixes (owner ruling 2026-09-11): X on a finished run opens the same tick list, all ticked;
    # no fixable finding -> a notice, no screen; B walks back to the run summary.
    app.state = {"screen": "health_h2", "stack": [], "cursor": {"pick": 0},
                 "health_h2": {"done": True}, "health_fixes": []}
    app.handle_health_h2("X")
    assert app.state["screen"] == "health_h2" and app.notice, "nothing fixable: stays on the summary"
    app.state["health_fixes"] = [{"kind": "nongame", "target": "psx/Tool.chd"},
                                 {"kind": "gamelist-halfstate", "target": "snes"}]
    app.handle_health_h2("X")
    assert app.state["screen"] == "pick" and app.state["job"] == "fix"
    assert [(i["label"], i["sub"]) for i in app.state["pick_items"]] == [
        ("Tool.chd", "hide \u00b7 psx"), ("snes", "restore list \u00b7 snes")], app.state["pick_items"]
    assert len(app.picked()) == 2
    app.handle("START")
    assert app.state["screen"] == "confirm"
    app.handle_confirm("B")
    app.handle_pick("B")
    assert app.state["screen"] == "health_h2"

    # The round summary's way out. It used to set a screen name ("home") that nothing draws and
    # nothing handles - a blank screen with every key dead, which W1 would have frozen for good.
    app.state = {"screen": "done", "stack": [], "cursor": {}, "round_record": {}}
    app.handle("A")
    assert app.state["screen"] == "rows", "A on a finished round goes back to the rows screen"

    selftest_v2()
    # the ui_* mixins import sdl2, which only resolves on the console once app.py has put PortMaster's
    # exlibs on sys.path - so their own checks run from here (a standalone `python3 ui_health.py`
    # works on the PC only)
    import ui_health
    import ui_popups
    import ui_rows
    # ⚠ ui_rows belongs in this list and was missing until 2026-09-15: every check written into
    # `ui_rows._selftest()` - the settings rows, the row/tile drawing rules, the busy screen - ran
    # only if somebody thought to type `python3 ui_rows.py` by hand, so the project's own gate
    # ("app.py --selftest must pass") was silently not covering the file that draws the screen the
    # owner spends the most time on. A check nothing runs is not a check.
    assert ui_health._selftest() and ui_popups._selftest() and ui_rows._selftest()
    _selftest_franchise_catalog()
    _selftest_boot_splash()
    _selftest_picture_show()
    _selftest_glyph_fallback()
    _selftest_startup_order()
    _selftest_loading_spin()
    assert sdl_lookup._selftest()
    assert boot_frame._selftest()
    _selftest_boot_frame()
    _selftest_boot_still()
    _selftest_sequence_first_picture()
    _selftest_sequence_failed_picture()
    _selftest_race_sources()
    _selftest_launcher_paint()
    _selftest_hold_repeat()
    _selftest_slice_readers()
    _selftest_write_through()
    _selftest_save_at_game_end()
    _selftest_save_does_not_freeze()
    print("selftest OK")


def _selftest_picture_show():
    """The Picture show: only Select ends it; Left and Right step
    through the pictures, Right drawing new ones at random once past the remembered ones, Left going
    back to the first; a press starts the picture's seconds again; the clock moves on every
    `saver_seconds`. Through `App.handle`, the one input funnel, with SDL stood in for: `load_picture`
    records, `blit` draws nothing, the pool is three paths. Frames are drawn at explicit times."""
    show = App.__new__(App)
    show.state = {"screen": "rows", "stack": []}
    show.held, show.dirty, show._blanked, show._dim_saved_brightness = set(), False, False, None
    show._saver_pool, show.saver_seconds = ["/p/a.png", "/p/b.png", "/p/c.png"], 2
    loaded = []
    show.load_picture = lambda slot, path: loaded.append(path) or True
    show.blit = lambda *a, **k: True

    def frame(now):
        """One frame of the show at `now`: the picture on screen."""
        assert show.saver_picture(show.state["saver_show"], now)
        return loaded[-1]

    show.handle("SELECT")
    assert show.state["screen"] == "saver", "Select opens the Picture show"
    first = frame(100.0)
    others = sorted((set(BUTTON_MAP.values()) | set(KEY_MAP.values()) | set(TRIGGER_MAP.values()))
                    - {"SELECT", "LEFT", "RIGHT"})
    assert {"A", "B", "START", "UP", "DOWN"} <= set(others), others
    for name in others:
        show.handle(name)
        assert show.state["screen"] == "saver" and frame(100.5) == first, \
            ("every button but Select, Left and Right leaves the show and its picture as they are", name)
    show.handle("RIGHT")
    second = frame(100.6)
    assert second != first, "Right shows another picture at once"
    show.handle("LEFT")
    assert frame(100.7) == first, "Left returns to the picture before"
    show.handle("LEFT")
    assert frame(100.8) == first and len(loaded) == 3, "at this show's first picture Left stays there"
    show.handle("RIGHT")
    assert frame(100.9) == second, "Right after Left gives the same pictures again"
    show.handle("RIGHT")
    third = frame(101.0)
    assert third != second, "past the remembered ones Right draws a new one, never the one on screen"
    # the seconds: a press at 101.0 starts them again, so at 102.9 the picture is still there
    assert frame(102.9) == third, "a press starts the picture's seconds again"
    fourth = frame(103.0)
    assert fourth != third, "and the clock moves on after saver_seconds"
    show.handle("LEFT")
    assert frame(103.5) == third
    assert frame(105.25) == third and frame(105.5) == fourth, \
        "after a Left the clock goes forward through the remembered pictures, like Right"
    assert show.state["saver_show"]["shown"] == [first, second, third, fourth]
    show.handle("SELECT")
    assert show.state["screen"] == "rows", "Select ends it"
    show.handle("SELECT")
    assert show.state["saver_show"]["shown"] == [], "a show opened again starts with nothing shown"
    show.handle("SELECT")

    # no picture installed: the drifting wordmark; Left and Right do nothing, Select ends the show
    show._saver_pool = []
    show.handle("SELECT")
    record = show.state["saver_show"]
    for name in ("LEFT", "RIGHT", "RIGHT"):
        show.handle(name)
        assert show.saver_picture(record, 200.0) is False and show.state["screen"] == "saver", name
    assert record == ui_theme.picture_show(), ("Left and Right changed nothing", record)
    show.handle("SELECT")
    assert show.state["screen"] == "rows", "Select ends a show with no picture"


def _selftest_slice_readers():
    """The seam: entering ONE console or ONE genre reads that list's own files, gives exactly
    what the full read gives, and falls back to the full read the moment anything is in doubt.

    On a real rom tree, through the real `App` methods - the whole point is that nothing between
    the button press and the disk is faked."""
    import shutil
    import tempfile

    tmp = tempfile.mkdtemp(prefix="rowstack-slices-selftest-")
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        os.makedirs(app_dir)
        tree = {"snes": [("SF2.zip", "Fighting"), ("SMW.zip", "Platformer")],
                "psx": [("T.chd", "Fighting"), ("R.chd", "Racing")],
                "nes": [("M.nes", "Platformer")]}
        for system, entries in tree.items():
            d = os.path.join(root, system)
            os.makedirs(d)
            xml = []
            for fn, genre in entries:
                with open(os.path.join(d, fn), "wb") as fh:
                    fh.write(b"x")
                xml.append("<game><path>./%s</path><name>%s</name><genre>%s</genre></game>"
                           % (fn, fn, genre))
            with open(os.path.join(d, "gamelist.xml"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write("<gameList>%s</gameList>\n" % "".join(xml))

        def fresh():
            a = App.__new__(App)
            a.root, a.app_dir = root, app_dir
            a._index = None
            a.progress = lambda name, i, n: None
            return a

        full = fresh().index
        assert len(full["games"]) == 5, full["systems"]

        for system in sorted(tree):
            a = fresh()
            assert a.system_records(system) == [g for g in full["games"]
                                                if g["system"] == system], system
            assert a._index is None, "%s: entering one console must not load the records" % system
        for genre in ("Fighting", "Platformer", "Racing", "Nothing has this"):
            a = fresh()
            assert a.genre_records(genre) == [g for g in full["games"]
                                              if g.get("genre") == genre], genre
            assert a._index is None, "%r: entering one genre must not load the records" % genre

        # ANY doubt = the full read. A corrupt slice must still give the RIGHT list: Row Stack is
        # the console's only front-end, and a quietly short list is worse than a slow one.
        broken = os.path.join(app_dir, library.SLICES_DIR, "snes",
                              library.genre_file("Fighting"))
        with open(broken, "w", encoding="utf-8") as fh:
            fh.write("{not json at all")
        a = fresh()
        assert a.system_records("snes") == [g for g in full["games"] if g["system"] == "snes"], \
            "a corrupt slice must not shorten a console's list"
        shutil.rmtree(os.path.join(app_dir, library.SLICES_DIR, "psx"))
        a = fresh()
        assert a.genre_records("Fighting") == [g for g in full["games"]
                                               if g.get("genre") == "Fighting"], \
            "a missing slice must not shorten a genre's list"

        # a console that appeared since: the genre read must notice and take the full path
        d = os.path.join(root, "gb")
        os.makedirs(d)
        with open(os.path.join(d, "G.gb"), "wb") as fh:
            fh.write(b"x")
        with open(os.path.join(d, "gamelist.xml"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("<gameList><game><path>./G.gb</path><name>G</name>"
                     "<genre>Platformer</genre></game></gameList>\n")
        a = fresh()
        names = [g["id"] for g in a.genre_records("Platformer")]
        assert "gb/G.gb" in names, ("a new console must reach its genre card", names)

        # review.md finding 1: a star he just pressed, and a game he just played, are STAGED in
        # collections-pending.json until exit. Every page built from freshly-read slice records
        # must already show them - otherwise the star is gone the moment he re-enters the console
        # and the game he launched never reaches Last played, all session.
        es_collections.stage(app_dir, [
            {"op": "favorite", "game": "snes/SF2.zip", "on": True},
            {"op": "played", "game": "psx/T.chd", "playcount": 4,
             "lastplayed": "20260915T101500"}])

        a = fresh()
        star = [g for g in a.system_records("snes") if g["id"] == "snes/SF2.zip"][0]
        assert star.get("favorite") in (True, "true"),             ("a staged favourite must show on a freshly-read console page", star)
        a = fresh()
        star = [g for g in a.genre_records("Fighting") if g["id"] == "snes/SF2.zip"][0]
        assert star.get("favorite") in (True, "true"),             ("and on a freshly-read genre page", star)

        a = fresh()
        played = [g for g in a.system_records("psx") if g["id"] == "psx/T.chd"][0]
        assert (played.get("playcount") or 0) == 4 and played.get("lastplayed"),             ("a staged play must show on a freshly-read console page", played)

        # ...and on the full read, which is what Favorites, Last played and All games are built
        # from (`ui_rows._open_collection`)
        games = fresh().index["games"]
        favs = [g["id"] for g in games if g.get("favorite") in (True, "true")]
        recent = [g["id"] for g in games if (g.get("playcount") or 0) > 0]
        assert favs == ["snes/SF2.zip"], ("Favorites must list the game he just starred", favs)
        assert recent == ["psx/T.chd"], ("Last played must list the game he just played", recent)
        os.remove(os.path.join(app_dir, es_collections.PENDING))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _selftest_write_through():
    """A play the owner makes in Row Stack, carried the whole way: staged by `record_play`, written
    into the gamelist by `es_collections.apply` (what RowStack.sh runs with EmulationStation
    stopped), and the cache updated in the SAME operation - so the next launch rescans nothing and
    the play is already on Last played and the star already on the console page.

    This is the 1,680 ms the launch after a game cost on the device (5,751 ms against 3,988 ms for
    a plain one, 2026-09-15): the gamelist's mtime moved and the next launch rescanned that whole
    console to rediscover what this program had itself just written.

    Through the real App methods and the real applier - nothing between the button press and the
    disk is faked."""
    import shutil
    import tempfile

    tmp = tempfile.mkdtemp(prefix="rowstack-writethrough-selftest-")
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        coll_dir, es_cfg = os.path.join(tmp, "collections"), os.path.join(tmp, "es_settings.cfg")
        os.makedirs(app_dir)
        os.makedirs(coll_dir)
        tree = {"snes": [("SF2.zip", "Fighting"), ("SMW.zip", "Platformer")],
                "psx": [("T.chd", "Fighting"), ("R.chd", "Racing")],
                "nes": [("M.nes", "Platformer")]}
        for system, entries in tree.items():
            d = os.path.join(root, system)
            os.makedirs(d)
            xml = []
            for fn, genre in entries:
                with open(os.path.join(d, fn), "wb") as fh:
                    fh.write(b"x")
                # one <game> per LINE: core/gamelist.py's block regex ends on a newline, and a
                # whole gamelist on one line is invisible to the applier (it reports every row
                # "missing" and writes nothing) - which is not how the card's files are written
                xml.append("  <game><path>./%s</path><name>%s</name><genre>%s</genre></game>\n"
                           % (fn, fn, genre))
            with open(os.path.join(d, "gamelist.xml"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write("<gameList>\n%s</gameList>\n" % "".join(xml))

        def fresh():
            a = App.__new__(App)
            a.root, a.app_dir = root, app_dir
            a._index = None
            a.progress = lambda name, i, n: None
            return a

        def rescanned():
            """The consoles the NEXT launch would scan - the whole measurement."""
            seen = []
            library.refresh_index(app_dir, root, lambda name, i, n: seen.append(name))
            return seen

        assert len(fresh().index["games"]) == 5          # the cache exists and is current
        assert rescanned() == [], "the fixture must start with nothing owed"

        # he plays a game and stars another, both on snes
        a = fresh()
        played = [g for g in a.system_records("snes") if g["id"] == "snes/SF2.zip"][0]
        a.record_play(played)
        es_collections.stage(app_dir, [{"op": "favorite", "game": "snes/SMW.zip", "on": True}])

        # the STAGED star must already show, from the flag index's own path and with no full read
        b = fresh()
        stars = b.flagged_records("fav", lambda g: g.get("favorite") in (True, "true"))
        assert [g["id"] for g in stars] == ["snes/SMW.zip"], [g["id"] for g in stars]
        assert b._index is None, "a staged star must not cost the full read"
        b = fresh()
        recent = b.flagged_records("play", lambda g: (g.get("playcount") or 0) > 0)
        assert [g["id"] for g in recent] == ["snes/SF2.zip"], [g["id"] for g in recent]
        assert b._index is None, "a staged play must not cost the full read"

        # review2 MEDIUM 2: while collections-pending.json exists, the NUMBER on the Favorites
        # and Last played cards must agree with the LIST that card opens. The skeleton knows
        # nothing of the staged ops, so summing it said 0 while the list behind it had 1 - the
        # card and its own contents disagreeing on the landing screen.
        real_coll_dir = es_collections.collections_dir
        es_collections.collections_dir = lambda: coll_dir
        try:
            assert os.path.isfile(os.path.join(app_dir, es_collections.PENDING)),                 "the fixture must have a star and a play STAGED at this point"
            for field, key, keep in (
                    ("fav", "favorites", lambda g: g.get("favorite") in (True, "true")),
                    ("play", "played", lambda g: (g.get("playcount") or 0) > 0)):
                d = fresh()
                d._summary = None
                d._coll_cache, d._coll_version, d.coll_icons = None, 0, {}
                number = d._rows_summary()[key]
                d._summary, d._index = None, None
                listed = [g["id"] for g in d.flagged_records(field, keep)]
                assert number == len(listed), (
                    "the landing card's number and the list it opens must agree while an op is "
                    "staged", key, number, listed)
                assert number == 1, (key, number)
        finally:
            es_collections.collections_dir = real_coll_dir

        # RowStack.sh's save step: EmulationStation stopped, the ops go into the gamelists
        report = es_collections.apply(app_dir, root, folder=coll_dir, settings=es_cfg)
        assert report["played"]["updated"] == ["snes/SF2.zip"], report["played"]
        assert report["favorites"]["set"] == ["snes/SMW.zip"], report["favorites"]
        with open(os.path.join(root, "snes", "gamelist.xml"), "rb") as fh:
            raw = fh.read()
        assert b"<playcount>1</playcount>" in raw and b"<favorite>true</favorite>" in raw

        # THE point of this test: the console Row Stack just wrote to is NOT rescanned
        owed = rescanned()   # ONE call: it rescans, so asking twice always answers []
        assert owed == [], ("the launch after a game must rescan nothing", owed)

        # ...and the play and the star are on the screens at that launch, from the cache alone
        c = fresh()
        star = [g for g in c.system_records("snes") if g["id"] == "snes/SMW.zip"][0]
        assert star.get("favorite") is True, ("the star must be on the console page", star)
        assert c._index is None
        c = fresh()
        ids = [g["id"] for g in c.flagged_records("play", lambda g: (g.get("playcount") or 0) > 0)]
        assert ids == ["snes/SF2.zip"], ("Last played must list it", ids)
        assert c._index is None, "Last played must not read every record"
        skel = library.refresh_index(app_dir, root)
        assert (skel["systems"]["snes"]["played"], skel["systems"]["snes"]["favorites"]) == (1, 1), \
            ("the landing screen's own numbers must agree", skel["systems"]["snes"])

        # the WIRING, through the real card press: the Collections row's first two cards must go
        # to the flag index, not to `self.index` - which is what they read until 2026-09-15
        for ck, name, want in (("played", "Last played", ["snes/SF2.zip"]),
                               ("favorites", "Favorites", ["snes/SMW.zip"])):
            c = fresh()
            shown = {}
            c.open_gpage = lambda games, title, lock: shown.update(games=games)
            c._open_collection({"key": ck, "name": name})
            assert [g["id"] for g in shown["games"]] == want, (name, shown["games"])
            assert c._index is None, "opening %s must not read every record" % name

        # the cache is not merely current-looking: it is what a full rescan would have built
        assert sorted(fresh().index["games"], key=lambda g: g["id"]) \
            == sorted(library.scan(root)["games"], key=lambda g: g["id"]), \
            "the cache the writer left must equal a full rescan of the same card"

        # a write that cannot touch the cache leaves a USABLE app: the console is simply rescanned
        es_collections.stage(app_dir, [{"op": "played", "game": "psx/T.chd", "playcount": 7,
                                        "lastplayed": "20260915T101500"}])
        real_update = library.update_records

        def no_space(*_a, **_k):
            raise OSError(28, "No space left on device")

        library.update_records = no_space
        try:
            report = es_collections.apply(app_dir, root, folder=coll_dir, settings=es_cfg)
        except OSError:
            raise AssertionError("a failed cache update must never escape the applier")
        finally:
            library.update_records = real_update
        assert report["played"]["updated"] == ["psx/T.chd"], report["played"]
        owed = rescanned()
        assert owed == ["psx"], ("the console it could not cache is rescanned, alone", owed)
        assert sorted(fresh().index["games"], key=lambda g: g["id"]) \
            == sorted(library.scan(root)["games"], key=lambda g: g["id"]), \
            "and the library still reads whole"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _selftest_save_at_game_end():
    """The save happens when the GAME ENDS, not at the next start (owner ruling 2026-09-15).

    Measured on the console that night: a launch with nothing played is 4.00 s, the launch right
    after a game is 5.85 s, and the difference is RowStack.sh's save step - 1.72 s of gamelist
    rewriting done before app.py even starts. The work is the same work; it is paid here instead,
    where Row Stack has just taken the screen back from the emulator and the owner is already
    waiting on a loading picture.

    Everything below runs the REAL path: `App.launch` itself, with the emulator faked and the save
    a real subprocess running the real `es_collections.py --apply` - the same program, the same
    arguments, the same order the console runs them in."""
    import shutil
    import tempfile

    here = os.path.dirname(os.path.abspath(__file__))
    tmp = tempfile.mkdtemp(prefix="rowstack-saveatend-selftest-")
    mod = sys.modules[__name__]
    real_call, real_popen, real_cfg = subprocess.call, subprocess.Popen, ES_SYSTEMS_CFG
    saved_env = dict((k, os.environ.get(k)) for k in
                     ("JSM_COLLECTIONS_DIR", "JSM_WINDOW", "JAYS_WINDOW"))
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        coll_dir = os.path.join(tmp, "collections")
        os.makedirs(coll_dir)
        os.makedirs(os.path.join(root, "snes"))
        for fn in ("SF2.zip", "SMW.zip"):
            with open(os.path.join(root, "snes", fn), "wb") as fh:
                fh.write(b"x")
        gl = os.path.join(root, "snes", "gamelist.xml")
        # one <game> per LINE: the applier's block regex ends on a newline (see the write-through
        # selftest), and the card's real files are written this way
        card = ("<gameList>\n"
                "  <game><path>./SF2.zip</path><name>SF2</name><genre>Fighting</genre></game>\n"
                "  <game><path>./SMW.zip</path><name>SMW</name><genre>Platformer</genre></game>\n"
                "</gameList>\n")
        es_cfg = os.path.join(tmp, "es_systems.cfg")
        with open(es_cfg, "w", encoding="utf-8") as fh:
            fh.write("<systemList><system><name>snes</name><path>%s/snes</path>"
                     "<command>exit 0</command></system></systemList>"
                     % root.replace("\\", "/"))
        os.environ["JSM_COLLECTIONS_DIR"] = coll_dir
        for key in ("JSM_WINDOW", "JAYS_WINDOW"):
            os.environ.pop(key, None)        # launch() refuses to run a game in the PC window
        mod.ES_SYSTEMS_CFG = es_cfg

        def clean_card():
            """The fixture back to a card nobody has played on: the same game FILES (so `mtime`
            and every scanned field are identical run to run), a fresh gamelist and no cache."""
            with open(gl, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(card)
            shutil.rmtree(app_dir, ignore_errors=True)
            os.makedirs(app_dir)

        def fresh():
            a = App.__new__(App)
            a.root, a.app_dir = root, app_dir
            a._index = None
            a.progress = lambda name, i, n: None
            a.status_flags = {"checked_at": 999.0}
            a.quit_sdl = a.init_sdl = a.wake = lambda: None
            a.painted, a.notices, a.pumped = [], [], []
            a.draw_busy = lambda text, frac=None: a.painted.append(text)
            a._health_pump = lambda: a.pumped.append(len(a.painted))
            a.set_notice = lambda text, color=None: a.notices.append(text)
            return a

        def visible():
            """What the owner's screens show, with nothing staged left: the records off disk."""
            return sorted((dict(g) for g in fresh().index["games"]), key=lambda g: g["id"])

        def played_on(recs):
            """Pops the one field a clock makes different between two runs, and returns it."""
            return [g.pop("lastplayed") for g in recs]

        # -- the BASELINE: the old order. The play and the star are staged, and the save happens
        # at the NEXT START, which is where RowStack.sh ran it before this change.
        clean_card()
        a = fresh()
        a.record_play([g for g in a.index["games"] if g["id"] == "snes/SF2.zip"][0])
        es_collections.stage(app_dir, [{"op": "favorite", "game": "snes/SMW.zip", "on": True}])
        es_collections.apply(app_dir, root, folder=coll_dir)
        before_change = visible()
        stamps_before = played_on(before_change)

        # -- the CHANGE: the same play, through the real `launch`, saving when the game ends
        clean_card()
        a = fresh()
        game = [g for g in a.index["games"] if g["id"] == "snes/SF2.zip"][0]
        # a star pressed DURING the session must ride along with the play - the same set the Start
        # menu's Turn off / Restart applies
        es_collections.stage(app_dir, [{"op": "favorite", "game": "snes/SMW.zip", "on": True}])
        a.save_cmd = [sys.executable, "-X", "utf8", os.path.join(here, "es_collections.py"),
                      "--apply", "--root", root, "--data", app_dir]
        runs = []

        def fake_call(cmd, *args, **kwargs):
            """The emulator is faked - there is none on the PC."""
            runs.append(cmd)
            return 0

        def watched_popen(cmd, *args, **kwargs):
            """The SAVE is real, and it is spawned, never blocked on (review3 finding 3)."""
            runs.append(cmd)
            return real_popen(cmd, *args, **kwargs)

        subprocess.call, subprocess.Popen = fake_call, watched_popen
        try:
            a.launch(game)
        finally:
            subprocess.call, subprocess.Popen = real_call, real_popen
        assert len(runs) == 2 and runs[0][0] == "sudo" and runs[1] is a.save_cmd, \
            ("the save runs when the game ends, after it, in launch itself", runs)
        assert a.painted and set(a.painted) == {"Saving your game…"}, \
            ("the owner sees the loading picture with a caption, never a frozen panel", a.painted)
        assert a.pumped, "and SDL is drained while the save runs (review3 finding 3)"
        assert a.status_flags["checked_at"] == 0.0, \
            "the header's attention mark must be re-read now that nothing is waiting"

        # THE point: nothing is left staged, so the next start has no apply step to run at all
        assert not os.path.exists(os.path.join(app_dir, es_collections.PENDING)), \
            "a game launched and exited must leave NOTHING staged"
        assert not settings.pending_restart(app_dir), "and nothing for the next start to apply"
        with open(gl, "rb") as fh:
            raw = fh.read()
        assert b"<playcount>1</playcount>" in raw and b"<favorite>true</favorite>" in raw, raw
        rescanned = []
        library.refresh_index(app_dir, root, lambda name, i, n: rescanned.append(name))
        assert rescanned == [], ("the next launch still rescans nothing", rescanned)

        # ...and what the owner sees is what he saw before this change, field for field
        after_change = visible()
        stamps_after = played_on(after_change)
        assert after_change == before_change, (after_change, before_change)
        assert stamps_before[1] == stamps_after[1] == "", "SMW was starred, never played"
        for stamp in (stamps_before[0], stamps_after[0]):
            assert len(stamp) == 15 and stamp[8] == "T" and stamp.replace("T", "").isdigit(),                 ("SF2's last played, as EmulationStation writes it", stamp)

        # -- a save that FAILS costs the owner nothing: the ops stay staged, the app stays alive,
        # and the next start applies them - which is exactly the path this change moved off.
        for broken, why in (([sys.executable, "-c", "raise SystemExit(4)"], "a nonzero exit"),
                            ([gl], "a file that is not a program at all (OSError)")):
            clean_card()
            a = fresh()
            a.save_cmd = broken
            a.record_play([g for g in a.index["games"] if g["id"] == "snes/SF2.zip"][0])
            es_collections.stage(app_dir, [{"op": "favorite", "game": "snes/SMW.zip", "on": True}])
            a.save_staged()                       # never raises, whatever the save did
            assert settings.pending_restart(app_dir), ("the ops stay staged after %s" % why)
            with open(gl, "rb") as fh:
                assert b"<playcount>" not in fh.read(), ("and nothing was half-written", why)
            es_collections.apply(app_dir, root, folder=coll_dir)   # the next start
            recovered = visible()
            played_on(recovered)
            assert recovered == before_change, ("the next start applies them", why, recovered)

        # -- nothing staged: not even a screen, and no subprocess
        clean_card()
        a = fresh()
        a.save_cmd = [sys.executable, "-c", "raise SystemExit(4)"]
        a.save_staged()
        assert a.painted == [], "nothing to save is nothing to show"

        # -- the guard that must never be reimplemented here: RowStack.sh's `save_staged` refuses
        # to touch the files while EmulationStation is running (it rewrites the game lists from
        # memory when it stops, so an apply under it is overwritten). `pidof`, never `pgrep -x`:
        # the name is 16 characters and the kernel's process name holds 15.
        sh = _launcher_path(here)
        assert App.save_cmd == ["/roms/tools/RowStack.sh", "--save"], App.save_cmd
        if sh:
            with open(sh, "r", encoding="utf-8") as fh:
                text = fh.read()
            body = text.split("save_staged() {", 1)[1].split("\n}", 1)[0]
            assert "pgrep" not in body, "pgrep -x never matches a 16-character name"
            assert "pidof emulationstation" in body, \
                "EmulationStation rewrites the game lists from memory when it stops: an apply " \
                "under a live one is overwritten, so the shell function must refuse"
            assert body.index("pidof emulationstation") < body.index("es_collections.py"), \
                "the apply is SKIPPED while EmulationStation is running"
            assert os.path.basename(App.save_cmd[0]) == os.path.basename(sh), \
                "app.py's save must be that same one function"
            assert "\nsave_staged > " in text, \
                "the save before every start STAYS: a crash or a flat battery never reaches app.py"
            # Owner ruling 2026-09-28 (Q1a): Row Stack never stops, starts or restarts
            # EmulationStation again, including from the rescue path - the after-exit block that
            # used to do that is deleted, not just gated.
            code = "\n".join(ln for ln in text.splitlines() if not ln.strip().startswith("#"))
            for cmd in ("systemctl stop emulationstation", "systemctl start emulationstation",
                        "systemctl restart emulationstation"):
                assert cmd not in code, \
                    ("RowStack.sh never stops, starts or restarts EmulationStation", cmd)
            # The save syncs before it returns, so a power cut right after a game cannot tear a
            # freshly written gamelist (design § 2.4) - one sync covers all three write kinds.
            assert "sync" in body, "the save syncs before it returns"
            assert body.index("es_collections.py") < body.index("sync"), \
                "the sync must come AFTER the apply, not before"
    finally:
        subprocess.call, subprocess.Popen = real_call, real_popen
        mod.ES_SYSTEMS_CFG = real_cfg
        for key, value in saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(tmp, ignore_errors=True)


def _selftest_save_does_not_freeze():
    """review3's five findings about that save, each with the check that fails without its fix.

    1 (HIGH) - five games played on one console leave no `.bak-` copy of the game list (Row Stack
    keeps no copy of a file it edits). That is a card fact, so it is measured on a real gamelist
    through the real applier.
    2 - the "Game exited with code N" notice is set AFTER the save, so its 2 s are its own.
    3 - the save is polled, not blocked on: it repaints, it drains SDL, and it has its own cap.
    4/5 - the shell function uses `sudo -n` and says so with exit 3 when it saves NOTHING because
    EmulationStation is running, which app.py must not read as a save that worked."""
    import shutil
    import tempfile

    here = os.path.dirname(os.path.abspath(__file__))
    tmp = tempfile.mkdtemp(prefix="rowstack-savefix-selftest-")
    try:
        # -- 1: no copy of the game list, however many games are played -------------------------
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        coll = os.path.join(tmp, "coll")
        for d in (os.path.join(root, "snes"), app_dir, coll):
            os.makedirs(d)
        gl = os.path.join(root, "snes", "gamelist.xml")
        pristine = ("<gameList>\n"
                    "  <game><path>./SF2.zip</path><name>SF2</name></game>\n"
                    "</gameList>\n")
        with open(gl, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(pristine)
        with open(os.path.join(root, "snes", "SF2.zip"), "wb") as fh:
            fh.write(b"x")
        for play in range(1, 6):                      # five games played in one evening
            es_collections.stage(app_dir, [{"op": "played", "game": "snes/./SF2.zip",
                                            "playcount": play,
                                            "lastplayed": "2026091520000%d" % play}])
            es_collections.apply(app_dir, root, coll, os.path.join(tmp, "es_settings.cfg"))
        assert es_collections.bak_files(tmp) == [], ("five plays, no copy - a copy fills a full card",
                                                     es_collections.bak_files(tmp))
        with open(gl, encoding="utf-8") as fh:
            assert "<playcount>5</playcount>" in fh.read(), "the fifth play still landed"

        # -- 2: the notice outlives the save -----------------------------------------------------
        order = []

        class _Launch(object):
            app_dir = "/nonexistent"
            root = None          # set below, to the fixture card
            launch = App.launch
            record_play = App.record_play

            def quit_sdl(self):
                pass

            def init_sdl(self):
                pass

            def wake(self):
                pass

            def save_staged(self):
                order.append("save")

            def set_notice(self, text, color=None):
                order.append("notice")

        mod, real_cfg, real_call = sys.modules[__name__], ES_SYSTEMS_CFG, subprocess.call
        es_cfg = os.path.join(tmp, "es_systems.cfg")
        with open(es_cfg, "w", encoding="utf-8") as fh:
            fh.write("<systemList><system><name>snes</name><path>%s/snes</path>"
                     "<command>exit 0</command></system></systemList>" % root.replace("\\", "/"))
        saved_env = dict((k, os.environ.get(k)) for k in ("JSM_WINDOW", "JAYS_WINDOW"))
        for key in saved_env:
            os.environ.pop(key, None)
        mod.ES_SYSTEMS_CFG = es_cfg
        subprocess.call = lambda cmd, *a, **k: 7          # the game crashed
        try:
            crashed = _Launch()
            crashed.root = root
            crashed.launch({"system": "snes", "id": "snes/SF2.zip", "path": "./SF2.zip"})
        finally:
            subprocess.call, mod.ES_SYSTEMS_CFG = real_call, real_cfg
            for key, value in saved_env.items():
                if value is not None:
                    os.environ[key] = value
        assert order == ["save", "notice"], \
            ("the crash notice is set AFTER the save, or its 2 s are spent behind the splash",
             order)

        # -- 3: polled, repainted, drained, and capped -------------------------------------------
        class _Save(object):
            """The save loop with the REAL loading screen under it - `draw_busy`, `tick_loading`
            and `draw_loading` exactly as they ship, SDL faked down to clear/present/blit - so the
            cells recorded below are the cells the panel would have been shown. A REAL clock here,
            unlike `_selftest_loading_spin`: this check is about THIS loop's own pace."""
            save_staged = App.save_staged
            draw_busy = App.draw_busy
            draw_loading = ui_theme.ThemeMixin.draw_loading
            tick_loading = ui_theme.ThemeMixin.tick_loading
            start_loading_screen = ui_theme.ThemeMixin.start_loading_screen
            save_cmd = [sys.executable, "-c", "import time; time.sleep(0.4)"]
            save_timeout = SAVE_TIMEOUT

            def __init__(self, data_dir):
                self.app_dir = data_dir
                self.cells, self.pumps, self.notices = [], 0, []
                self.status_flags = {"checked_at": 999.0}
                self.renderer = self

            def clear(self, color):
                pass

            def present(self):
                # one entry per painted frame: the race's pose on screen (2026-09-28 - a frame
                # is several blits now, so the frame is recorded here, not per blit)
                self.cells.append(self._loading_frame)

            def blit(self, name, x, y, src=None, size=None):
                return True

            def album_list(self):
                return []           # no loading screen on this console: THE RACE

            def _health_pump(self):
                self.pumps += 1

            def set_notice(self, text, color=None):
                self.notices.append(text)

        es_collections.stage(app_dir, [{"op": "favorite", "game": "snes/./SF2.zip", "on": True}])
        slow = _Save(app_dir)
        slow.save_staged()
        assert len(slow.cells) > SETTLE_FRAMES, \
            ("the picture is repainted through the save, never frozen", slow.cells)
        # REWRITTEN 2026-09-16. This used to assert that the progress BAR moved, and both halves
        # of that are now false: `draw_loading` draws no bar (owner ruling - the screen is the
        # cassette alone) and the `frac` it watched was drawn nowhere. What must move is the
        # PICTURE: a 0.4 s save spans several LOADING_FRAME_MS frames, so at least three
        # DIFFERENT ones reach the panel. A still picture through a save is the defect the owner
        # reported (on the cassette, 2026-09-16; the race replaced it 2026-09-28).
        assert len(set(slow.cells)) >= 3, \
            ("and the loading picture MOVES through the save - a still one reads as hung", slow.cells)
        assert slow.pumps >= 3, \
            ("SDL is drained every 50 ms slice AND once after, or a button pressed here fires on "
             "the game screen that comes back", slow.pumps)

        # its own cap: `timeout 60` lives inside the shell function's sudo, and nothing capped the
        # Python side at all. A save that never ends must not hold the front-end for ever.
        es_collections.stage(app_dir, [{"op": "favorite", "game": "snes/./SF2.zip", "on": True}])
        capped = _Save(app_dir)
        capped.save_cmd = [sys.executable, "-c", "import time; time.sleep(30)"]
        capped.save_timeout = 0.3
        started = time.time()
        capped.save_staged()
        took = time.time() - started
        assert took < 5.0, ("the loop kills a save that overruns its own cap", took)
        assert settings.pending_restart(app_dir), "and the edits stay staged for the next start"

        # -- 5: the rescue path saved NOTHING, and must not clear the attention mark -------------
        skipped = _Save(app_dir)
        skipped.save_cmd = [sys.executable, "-c", "raise SystemExit(%d)" % SAVE_SKIPPED]
        skipped.save_staged()
        assert skipped.status_flags["checked_at"] == 999.0, \
            "nothing was saved, so the header's attention mark stays up"
        assert skipped.notices and "EmulationStation" in skipped.notices[0], \
            ("and the screen says so instead of claiming a save", skipped.notices)

        # -- 4/5 in the shell function itself ----------------------------------------------------
        sh = _launcher_path(here)
        if sh:
            with open(sh, encoding="utf-8") as fh:
                body = fh.read().split("save_staged() {", 1)[1].split("\n}", 1)[0]
            assert "sudo -n -u ark" in body, \
                "sudo -n, like launch: a password prompt would hang the front-end behind a still picture"
            assert "pidof emulationstation >/dev/null && return %d" % SAVE_SKIPPED in body, \
                "the skip is reported, never reported as a save that worked"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _selftest_loading_spin():
    """THE contract nothing guarded until now: while a blocking call holds the main loop, the
    cassette on the loading screen TURNS - one cell every LOADING_FRAME_MS (90 ms), a full turn
    about every second. A PC render shows one still frame and can never show that, so it is
    checked here against a FAKED clock instead.

    It drives the REAL path - `ui_theme.ThemeMixin.draw_loading` and `.tick_loading`, `App.draw_busy`
    and `App.progress`, unmodified - with only SDL faked: a renderer that swallows clear/present,
    and a `blit` that records WHICH cell of the spin sheet was asked for. So a caller that goes
    back to a bare `draw_loading`, a tick dropped out of a blocking loop, or a throttle that stops
    letting the clock through, all show up here as a cell that stops changing.

    ⚠ What it CANNOT check is the call sites that never yield at all - `settings.apply`'s subprocess
    behind the Wi-Fi switch above all. Those are frozen by the shape of the work, not by this code,
    and no check here can say otherwise."""
    class _Clock(object):
        """Stands in for the `time` module inside ui_theme. `now` is moved by hand."""
        now = 0.0

        def time(self):
            return self.now

    class _Screen(object):
        """A loading screen with no SDL under it. `renderer` is itself: `draw_loading` wants
        `clear`/`present` on the renderer and `blit` on the screen, and nothing else."""
        draw_loading = ui_theme.ThemeMixin.draw_loading
        tick_loading = ui_theme.ThemeMixin.tick_loading
        start_loading_screen = ui_theme.ThemeMixin.start_loading_screen
        end_loading_screen = ui_theme.ThemeMixin.end_loading_screen
        draw_busy = App.draw_busy
        progress = App.progress

        def __init__(self, loading=()):
            self.cells = []
            self.renderer = self
            self.loading = list(loading)     # the console's loading screens (`album_list`)

        def album_list(self):
            return [{"name": albums.STANDARD, "dir": "", "pictures": [], "loading": self.loading}]

        def clear(self, color):
            pass

        def present(self):
            self.cells.append(self._loading_frame)   # one entry per painted frame

        def blit(self, name, x, y, src=None, size=None):
            assert name in ui_theme.ASSETS, name
            return True

    def frames_seen(times):
        """The frames a correct drive paints, offered a tick at each of `times`: one per change
        of `loading_frame`, never the same one twice in a row - derived from the constants, so a
        retuned speed or cycle length keeps the check honest."""
        out, last = [], 0
        for t in times:
            f = ui_theme.loading_frame(t)
            if f != last:
                out.append(f)
                last = f
        return out

    clock, real_time = _Clock(), ui_theme.time
    ui_theme.time = clock
    try:
        # -- the screen going UP still fills every buffer, and every one of those frames is the
        # SAME cell. That is not a defect: no time passes between them. It is also exactly why
        # `draw_busy` alone can never animate anything - the bug the owner reported.
        screen = _Screen()
        screen.draw_busy("Loading library…")
        assert screen.cells == [0] * SETTLE_FRAMES, \
            ("draw_busy fills every buffer, and paints one cell doing it", screen.cells)

        # -- album loading screens (2026-11-28): with no loading screen on the console, `draw_busy`
        # picks THE RACE and draws it exactly as above; a second wait with no page between keeps
        # the pick; the main loop's `draw` frees it, and the next wait picks again.
        alb = _Screen()
        alb.draw_busy("Loading library…")
        first = alb._loading_shot
        assert first["kind"] == "race" and not first["behind"], ("Standard alone: THE RACE, startup black", first)
        assert alb.cells == [0] * SETTLE_FRAMES, ("THE RACE drawn as before", alb.cells)
        alb.draw_busy("Saving your game…")
        assert alb._loading_shot is first, "a wait right after a wait keeps its loading screen"
        alb.end_loading_screen()
        alb._page_shown = True
        assert alb._loading_shot is None, "the page's paint frees it"
        alb.draw_busy("Saving your game…")
        assert alb._loading_shot is not first and alb._loading_shot["behind"], \
            "the next wait picks again, over the page"

        # -- a wait made of ticks alone (the first card entered after a start reads the library
        # through `tick_loading`, never `draw_busy`) shows the console's loading screen too, not THE
        # RACE: `draw_loading`, the one painter, starts it when none is up.
        class _Album(_Screen):
            def _open_loading_shot(self, path, still=False):
                return {"frames": [path], "delays": [100]}

            def _draw_loading_shot(self, shot):
                self.drawn.append(shot["frames"][0])

        tick = _Album([{"path": "/card/loading/logo", "kind": "full"}])
        tick.drawn = []
        tick.tick_loading("Loading library…")
        assert (getattr(tick, "_loading_shot", None) or {}).get("kind") == "full" \
            and tick.drawn == ["/card/loading/logo"], \
            ("a tick-only wait starts and draws the console's loading screen", tick.drawn)
        tick.tick_loading("Loading library…")
        assert tick.drawn == ["/card/loading/logo"], "the throttle holds: the same frame is not painted again"

        # -- a blocking operation that offers the tick a chance every 30 ms for 1.2 s. The cell
        # must advance once per 90 ms and wrap after twelve - never faster (the throttle), never
        # slower (the drive), and never twice on the same cell.
        turned = []
        for step in range(1, 41):
            clock.now = step * 30 / 1000.0
            before = len(screen.cells)
            screen.tick_loading("Loading library…")
            turned.extend(screen.cells[before:])
        assert turned == frames_seen([k * 30 / 1000.0 for k in range(1, 41)]), \
            ("the picture advances one frame per LOADING_FRAME_MS and wraps at the cycle", turned)
        assert 0 in turned, ("and it WRAPS back to its first frame inside 1.2 s", turned)
        assert ui_theme.LOADING_FRAMES * ui_theme.LOADING_FRAME_MS <= 1200, \
            "a full stride cycle is about a second - long enough to read, short enough to feel alive"

        # -- the library scan's yield point drives the same tick, so a scan behind the loading
        # screen turns the reels instead of stepping them at the work's pace.
        scan = _Screen()
        clock.now = 0.0
        scan.draw_busy("Loading library…")
        base = len(scan.cells)
        for i in range(30):
            clock.now = (i + 1) * 45 / 1000.0
            scan.progress("snes", i, 30)
        stepped = scan.cells[base:]
        assert stepped == frames_seen([(i + 1) * 45 / 1000.0 for i in range(30)]), \
            ("App.progress drives the animation, it does not paint its own frames", stepped)

        # -- the SETTINGS path: the reels turn while `settings.apply()` is blocked on its
        # subprocess. This was the worst frozen screen in the program - the Wi-Fi switch and the
        # value pickers sat still for 25-120 s - and it is the screen the owner spent the night
        # on. The real `settings._pump` is driven here, with the real `tick_loading` hung off it
        # exactly as `ui_rows` hangs it: only `apply()`'s own shelling out is stood in for, by a
        # function that blocks on the worker thread until the paint loop has had its turns.
        # So a `progress=` dropped from either call site in `ui_rows.py`, or a `_pump` that stops
        # calling back, shows up here as a cassette that never leaves its first cell.
        flip = _Screen()
        clock.now = 0.0
        flip.draw_busy("Turning Wi-Fi on…")
        base = len(flip.cells)
        offers, release = [], []

        def blocking_apply():
            """Stands in for the sudo script behind the switch: holds the worker thread until the
            caller's thread has painted its way through more than one full turn."""
            while not release:
                time.sleep(0.005)
            return "now"

        def paint():
            # Each offer is 45 ms of wall clock, so the 90 ms cell changes every second offer -
            # the same shape as the loop above, and proof the THROTTLE still holds on this path.
            clock.now = len(offers) * 45 / 1000.0
            offers.append(1)
            flip.tick_loading("Turning Wi-Fi on…")
            if len(offers) >= 30:
                release.append(1)

        assert settings._pump(blocking_apply, paint) == "now", \
            "_pump hands back exactly what the work returned - apply()'s answer is unchanged"
        spun = flip.cells[base:]
        assert spun[:10] == frames_seen([k * 45 / 1000.0 for k in range(1, 31)])[:10], \
            ("the loading picture moves while settings.apply() blocks", spun)
        assert all(a != b for a, b in zip(spun, spun[1:])), \
            ("and never paints the same cell twice in a row", spun)

        # -- and `_pump` without a `progress` is the old single-threaded path, untouched: this is
        # what `settings.py --selftest` runs, bare, with no PySDL2 on the machine.
        assert settings._pump(lambda: "staged", None) == "staged"
        try:
            settings._pump(_raise_oserror, paint)
        except OSError as exc:
            assert str(exc) == "from the worker thread", exc
        else:
            raise AssertionError("_pump must re-raise the work's error on the CALLER's thread, "
                                 "or apply()'s own try/except stops seeing what it used to")

        # -- the library READ-BACK path (`library._assemble`): a full read whose slices are all
        # current rescans nothing, so `progress` never fires and the whole ~0.8 s wait used to
        # pass with a still picture. The tick fires once per console instead.
        ticks = []
        skeleton = {"systems": {"nes": {"genres": {}, "count": 0},
                                "psx": {"genres": {}, "count": 0},
                                "snes": {"genres": {}, "count": 0}}}
        library._assemble(".", skeleton, lambda: ticks.append(1))
        assert len(ticks) == 3, ("one yield point per console read back", ticks)
    finally:
        ui_theme.time = real_time


def _raise_oserror():
    """The work `_pump` runs in the check above when the error path is the subject."""
    raise OSError("from the worker thread")


def _selftest_boot_frame():
    """The early picture (boot_frame.py, 2026-12-24), through the program's real drawing code into a
    software renderer: a full-screen loading screen with four distinct corners lands at the right bytes
    of the buffer's layout; a second renewal with nothing changed draws and writes nothing; THE RACE
    wears the skin; a buffer the program cannot fill removes a stale frame; the start's loading screen
    is the one the record names; a renewal that fails (the draw, the frame's write, the record's write)
    leaves neither file and no temporary file; and the pool is every loading screen on the console."""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="rowstack-bootframe-app-")
    try:
        loading = os.path.join(tmp, "albums", "Test", "loading")
        os.makedirs(loading)
        corners = {(0, 0): (255, 0, 0), (WIDTH - 1, 0): (0, 255, 0), (0, HEIGHT - 1): (0, 0, 255),
                   (WIDTH - 1, HEIGHT - 1): (10, 20, 30)}
        surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
        fmt = surf.contents.format
        sdl2.SDL_FillRect(surf, None, sdl2.SDL_MapRGB(fmt, 50, 50, 50))
        for (x, y), rgb in corners.items():
            sdl2.SDL_FillRect(surf, sdl2.SDL_Rect(x, y, 1, 1), sdl2.SDL_MapRGB(fmt, *rgb))
        for name in ("a-full.png", "b-full.png", "../../Other/loading/c-full.png"):
            os.makedirs(os.path.dirname(os.path.join(loading, name)), exist_ok=True)
            assert simg.IMG_SavePNG(surf, os.path.join(loading, name).encode("utf-8")) == 0
        sdl2.SDL_FreeSurface(surf)

        class _Stub(ThemeMixin):
            """What boot_frame reads off the App: folders, albums, skin, and the renderer's class. No
            albums are on: they do not decide the loading screen (albums.loading_pool). The program
            folder is the check's own (`asset_dir`), so the loading screens installed beside this
            file never enter it."""
            def __init__(self, app_dir=tmp):
                self.app_dir, self.asset_dir, self.albums_on, self.theme = app_dir, app_dir, [], "skin-a"
                self.renderer = object.__new__(_Renderer)

        xrgb = {"w": WIDTH, "h": HEIGHT, "bpp": 32, "stride": WIDTH * 4, "channels": {"r": 2, "g": 1, "b": 0}}
        frame, record = boot_frame.paths(tmp)
        app = _Stub()
        assert boot_frame.renew(app, True, xrgb) == "written"
        with open(frame, "rb") as fh:
            data = fh.read()
        assert len(data) == boot_frame.frame_bytes(xrgb), len(data)
        for (x, y), (r, g, b) in corners.items():
            i = (y * WIDTH + x) * 4
            assert data[i:i + 4] == bytes([b, g, r, 0]), ((x, y), data[i:i + 4])
        rec = boot_frame.read_record(record)
        assert rec["screen"]["kind"] == "full" and rec["skin"] is None and rec["fb"] == xrgb, rec
        when = os.stat(frame).st_mtime_ns
        assert boot_frame.renew(app, False, xrgb) == "kept", "a settings save with nothing changed: kept"
        app.theme = "skin-b"
        assert boot_frame.renew(app, False, xrgb) == "kept", "an album screen does not depend on the skin"
        app.albums_on = ["Other"]
        assert boot_frame.renew(app, False, xrgb) == "kept", "nor on the albums that are on"
        assert os.stat(frame).st_mtime_ns == when, "kept means not written"

        # the start's loading screen is the recorded one (here one of three, every time)
        named, opened = boot_frame.read_record(record)["screen"]["path"], []
        real_open = app._open_loading_shot
        app._open_loading_shot = lambda path, still=False: opened.append((path, still)) or real_open(path, still)
        for _ in range(16):
            app._loading_shot, app._page_shown = None, False
            app.start_loading_screen()
            app.end_loading_screen()
        assert opened == [(named, False)] * 16, \
            ("a start opens the recorded screen, and the running program never asks for a still", named, opened)

        # a failed renewal never leaves a picture or a temporary file: the recorded screen's file
        # changes, so the frame is stale, and the draw fails (no surface) or raises, or the frame's or
        # the record's write fails on a full card: the data folder holds neither file nor any other
        def fail_replace(target):
            def _replace(src, dst, *a, **k):
                if os.path.abspath(dst) == os.path.abspath(target):
                    raise OSError(28, "No space left on device")
                return real_replace(src, dst, *a, **k)
            return _replace

        real_paint, real_replace = boot_frame._paint, os.replace
        failures = (("the draw makes no surface", lambda app, pick: None, real_replace),
                    ("the draw raises", lambda app, pick: 1 / 0, real_replace),
                    ("the frame's write fails", real_paint, fail_replace(frame)),
                    ("the record's write fails after the frame's", real_paint, fail_replace(record)))
        try:
            for what, paint, replace in failures:
                boot_frame._paint, os.replace = real_paint, real_replace
                assert boot_frame.renew(_Stub(), True, xrgb) in ("written", "kept"), what
                assert os.path.exists(frame) and os.path.exists(record), what
                shown = boot_frame.read_record(record)["screen"]["path"]
                moved = os.stat(shown).st_mtime_ns + 4 * 10 ** 9
                os.utime(shown, ns=(moved, moved))
                boot_frame._paint, os.replace = paint, replace
                assert boot_frame.renew(_Stub(), False, xrgb) == "failed", what
                assert sorted(os.listdir(tmp)) == ["albums"], \
                    ("a renewal that did not complete leaves no frame, no record, no temporary file",
                     what, os.listdir(tmp))
        finally:
            boot_frame._paint, os.replace = real_paint, real_replace

        # every loading screen on the console is in the pool, whatever albums are on: a screen added or
        # removed redraws the next start's frame when the recorded screen is gone, and only then
        console = os.path.join(tmp, "console")

        def screen(album, name):
            return os.path.join(console, "albums", album, "loading", name)

        def put(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            shutil.copyfile(os.path.join(loading, "a-full.png"), path)

        def start():
            """A new start's check (a new App lists the albums again)."""
            return boot_frame.renew(_Stub(console), True, xrgb)

        def recorded():
            return boot_frame.read_record(boot_frame.paths(console)[1])["screen"]["path"]

        x, y = screen("One", "x.png"), screen("Two", "y.png")
        put(x)
        assert start() == "written" and recorded() == x, "the console's one loading screen, with no album on"
        when = os.stat(boot_frame.paths(console)[0]).st_mtime_ns
        put(y)
        assert boot_frame.renew(_Stub(console), False, xrgb) == "kept", "a screen added: a save's check keeps"
        real_choice = random.choice
        try:
            random.choice = lambda seq: [e for e in seq if e.get("path") == x][0]   # the start picks x again
            assert start() == "kept", "a screen added does not by itself make the frame stale"
        finally:
            random.choice = real_choice
        os.remove(y)
        assert start() == "kept", "another screen removed, the recorded one still there: kept"
        assert os.stat(boot_frame.paths(console)[0]).st_mtime_ns == when, "kept means not written"
        put(y)
        os.remove(x)
        assert boot_frame.renew(_Stub(console), False, xrgb) == "written" and recorded() == y, \
            "the recorded screen removed from the console: the next start's frame is redrawn"
        assert boot_frame.start_pick(console, albums.loading_pool(_Stub(console).album_list()))["path"] == y
        assert start() == "kept"
        os.remove(y)
        assert start() == "written" and recorded() is None, "no loading screen left: THE RACE"

        bare = os.path.join(tmp, "bare")
        os.makedirs(bare)
        frame, record = boot_frame.paths(bare)
        race = _Stub(bare)
        assert boot_frame.renew(race, True, xrgb) == "written"
        rec = boot_frame.read_record(record)
        assert rec["screen"]["kind"] == "race" and rec["skin"] == "skin-a" and rec["bg"] == list(C["bg"]), rec
        assert boot_frame.renew(race, True, xrgb) == "kept", "one screen allowed and nothing changed: kept"
        race.theme = "skin-b"
        assert boot_frame.renew(race, False, xrgb) == "written", "THE RACE under another skin: renewed"

        assert boot_frame.renew(race, True, dict(xrgb, h=HEIGHT * 2)) == "removed"
        assert not os.path.exists(frame) and not os.path.exists(record), "a buffer it cannot fill: no frame"

        class _Broken(_Stub):
            def album_list(self):
                raise RuntimeError("albums gone")
        assert boot_frame.renew(_Broken(), True, xrgb) == "failed", "a failure is reported, never raised"
    finally:
        shutil.rmtree(tmp)


def _selftest_boot_still():
    """A sequence's still (boot_frame's THE STILL), through the real drawing code
    into a software renderer: the start frame is the still's pixels, not frame 1's; without the key, or
    with a still that cannot be read, frame 1 as before; a changed still renews the frame; among two
    screens the one that names a still is picked, after a start and after a save; a record of THE RACE
    already on a console (DUM's) is renewed to the still's screen; and the running program's loading
    screen plays the same frames with and without the key."""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="rowstack-bootstill-")
    xrgb = {"w": WIDTH, "h": HEIGHT, "bpp": 32, "stride": WIDTH * 4, "channels": {"r": 2, "g": 1, "b": 0}}
    one, two, still = (200, 10, 10), (10, 200, 10), (10, 10, 200)

    def png(path, rgb, size=(WIDTH, HEIGHT)):
        surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, size[0], size[1], 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
        sdl2.SDL_FillRect(surf, None, sdl2.SDL_MapRGB(surf.contents.format, *rgb))
        assert simg.IMG_SavePNG(surf, path.encode("utf-8")) == 0
        sdl2.SDL_FreeSurface(surf)

    def sequence(console, name, key=None):
        """A two-frame 640x480 sequence on `console`, `"still": key` when given, and its still.png."""
        d = os.path.join(console, "albums", "Logo", "loading", name)
        os.makedirs(d)
        png(os.path.join(d, "01.png"), one)
        png(os.path.join(d, "02.png"), two)
        png(os.path.join(d, "still.png"), still)
        spec = {"size": [WIDTH, HEIGHT], "loop": True,
                "sequence": [{"frame": "01.png", "ms": 120}, {"frame": "02.png", "ms": 120}]}
        if key is not None:
            spec["still"] = key
        with open(os.path.join(d, "sequence.json"), "w") as fh:
            json.dump(spec, fh)
        return d

    class _Stub(ThemeMixin):
        """The program folder is the check's own (`asset_dir`): the loading screens installed beside
        this file never enter it."""
        def __init__(self, app_dir):
            self.app_dir, self.asset_dir, self.albums_on, self.theme = app_dir, app_dir, [], "skin-a"
            self.renderer = object.__new__(_Renderer)

    def frame_is(console, rgb):
        with open(boot_frame.paths(console)[0], "rb") as fh:
            return fh.read() == bytes([rgb[2], rgb[1], rgb[0], 0]) * (WIDTH * HEIGHT)

    def recorded(console):
        return os.path.basename(boot_frame.read_record(boot_frame.paths(console)[1])["screen"]["path"])

    try:
        # the still: the start frame is its pixels; the record lists it; written once, then kept
        c = os.path.join(tmp, "still")
        d = sequence(c, "logo", "still.png")
        assert boot_frame.renew(_Stub(c), True, xrgb) == "written"
        assert frame_is(c, still) and not frame_is(c, one), "the start frame is the still, not frame 1"
        assert os.path.join(d, "still.png") in [p for p, _s, _t in boot_frame.read_record(boot_frame.paths(c)[1])["sources"]], \
            "the still is among the record's sources"
        assert boot_frame.renew(_Stub(c), True, xrgb) == "kept", "one screen with a still: written once, kept"
        moved = os.stat(os.path.join(d, "still.png")).st_mtime_ns + 4 * 10 ** 9
        os.utime(os.path.join(d, "still.png"), ns=(moved, moved))
        assert boot_frame.renew(_Stub(c), True, xrgb) == "written", "a changed still renews the frame"

        # no key, and stills that cannot be read: frame 1, as before the key
        for name, key, spoil in (("plain", None, None), ("gone", "nothing.png", None),
                                 ("text", "still.png", "text"), ("small", "still.png", "small"),
                                 ("outside", "../still.png", None), ("number", 7, None)):
            c = os.path.join(tmp, name)
            d = sequence(c, "logo", key)
            if spoil == "text":
                with open(os.path.join(d, "still.png"), "w") as fh:
                    fh.write("not a picture")
            elif spoil == "small":
                png(os.path.join(d, "still.png"), still, (320, 240))
            assert boot_frame.renew(_Stub(c), True, xrgb) == "written", name
            assert frame_is(c, one), ("no readable still: frame 1", name)

        # two screens, one naming a still: that one, after a start and after a save
        real_choice = random.choice
        try:
            random.choice = lambda seq: seq[0]          # "anim" sorts before "logo"
            c = os.path.join(tmp, "two")
            sequence(c, "anim")
            sequence(c, "logo", "still.png")
            assert boot_frame.renew(_Stub(c), True, xrgb) == "written" and recorded(c) == "logo", \
                "after a start: the screen that names a still"
            c = os.path.join(tmp, "added")
            sequence(c, "anim")
            assert boot_frame.renew(_Stub(c), True, xrgb) == "written" and recorded(c) == "anim"
            sequence(c, "logo", "still.png")
            assert boot_frame.renew(_Stub(c), False, xrgb) == "written" and recorded(c) == "logo", \
                "after a save: the screen that names a still, over the recorded one"
            assert frame_is(c, still)
        finally:
            random.choice = real_choice

        # DUM's record (24 Dec 2026): THE RACE, made before its logo screen named a still
        c = os.path.join(tmp, "dum")
        sequence(c, "noscer-play", "still.png")
        with open(boot_frame.paths(c)[1], "w") as fh:
            json.dump({"bg": [244, 245, 245, 255], "fb": xrgb, "frame": [1228800, 1798082548797069135],
                       "screen": {"kind": "race", "path": None}, "skin": "noscer-branco",
                       "sources": [["/tmp/bp/prog/ui_theme.py", 111894, 1798082472579507896]]}, fh)
        assert boot_frame.start_pick(c, albums.loading_pool(_Stub(c).album_list())) is None, \
            "read without error: THE RACE is no longer in the pool"
        assert boot_frame.renew(_Stub(c), True, xrgb) == "written" and recorded(c) == "noscer-play"
        assert frame_is(c, still)

        # the running program's loading screen: the same frames with the key and without it
        surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
        soft = sdl2.SDL_CreateSoftwareRenderer(surf)
        try:
            plays = []
            for name in ("still", "plain"):
                screen = _Stub(os.path.join(tmp, name))
                screen.renderer.sdlrenderer, screen._page_shown = soft, True
                screen.start_loading_screen()
                shot = screen._loading_shot
                plays.append(([os.path.basename(f) for f in shot["frames"]], shot["delays"], shot["kind"]))
                screen.end_loading_screen()
            assert plays[0] == plays[1] == (["01.png", "02.png"], [120, 120], "full"), plays
        finally:
            sdl2.SDL_DestroyRenderer(soft)
            sdl2.SDL_FreeSurface(surf)
    finally:
        shutil.rmtree(tmp)


class _SequenceScreen(object):
    """A PNG-sequence loading screen for the checks below: frames 01-03 (one colour each, 640x480) as
    steps 01, 02, 03, 01 of 100 ms, looping, in `tmp`'s one album; the real loading-screen code
    (`ThemeMixin`) drawing into a software renderer; the clock faked; every texture load and
    destruction counted. `close()` puts the clock and SDL back and frees the renderer."""
    COLOURS = ((200, 10, 10), (10, 200, 10), (10, 10, 200))

    def __init__(self, tmp):
        self.dir = os.path.join(tmp, "albums", "Logo", "loading", "logo")
        os.makedirs(self.dir)
        for n, rgb in enumerate(self.COLOURS):
            surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
            sdl2.SDL_FillRect(surf, None, sdl2.SDL_MapRGB(surf.contents.format, *rgb))
            assert simg.IMG_SavePNG(surf, self.frame(n + 1).encode("utf-8")) == 0
            sdl2.SDL_FreeSurface(surf)
        with open(os.path.join(self.dir, "sequence.json"), "w") as fh:
            json.dump({"size": [WIDTH, HEIGHT], "loop": True,
                       "sequence": [{"frame": "%02d.png" % n, "ms": 100} for n in (1, 2, 3, 1)]}, fh)
        self.surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
        self.screen = ThemeMixin()
        self.screen.app_dir = self.screen.asset_dir = tmp
        self.screen.renderer = object.__new__(_Renderer)
        self.screen.renderer.sdlrenderer = sdl2.SDL_CreateSoftwareRenderer(self.surf)
        self.loads, self.made, self.destroyed = [], [], []
        self.now = 1000.0
        self.saved = ui_theme.time, simg.IMG_LoadTexture, sdl2.SDL_DestroyTexture
        ui_theme.time = self
        real_load, real_destroy = self.saved[1:]

        def load(renderer, path):
            self.loads.append(os.path.basename(path.decode("utf-8")))
            tex = real_load(renderer, path)
            if tex:
                self.made.append(ctypes.cast(tex, ctypes.c_void_p).value)
            return tex

        def destroy(tex):
            self.destroyed.append(ctypes.cast(tex, ctypes.c_void_p).value)
            real_destroy(tex)
        simg.IMG_LoadTexture, sdl2.SDL_DestroyTexture = load, destroy

    def frame(self, n):
        return os.path.join(self.dir, "%02d.png" % n)

    def time(self):
        return self.now

    def spoil(self, n):
        """Frame `n` damaged on the card: its PNG header and size still read (`albums.read_sequence`
        keeps the sequence) but the picture does not decode."""
        with open(self.frame(n), "rb") as fh:
            head = fh.read(33)
        with open(self.frame(n), "wb") as fh:
            fh.write(head)

    def open(self):
        """The wait's loading screen opened, as `start_loading_screen` opens it; the shot."""
        ui_theme.open_loading_screen(self.screen, albums.loading_pool(self.screen.album_list())[0])
        return self.screen._loading_shot

    def draw_at(self, ms):
        """One painted frame `ms` after the screen opened; the colour of its top-left pixel."""
        self.now = self.screen._loading_shot["t0"] + ms / 1000.0
        self.screen.draw_loading()
        b, g, r = bytearray(ctypes.string_at(self.surf.contents.pixels, 3))
        return r, g, b

    def close(self):
        ui_theme.time, simg.IMG_LoadTexture, sdl2.SDL_DestroyTexture = self.saved
        sdl2.SDL_DestroyRenderer(self.screen.renderer.sdlrenderer)
        sdl2.SDL_FreeSurface(self.surf)


def _selftest_sequence_first_picture():
    """Opening a PNG-sequence loading screen loads only its first step's picture, and the first frame
    shows it; each other picture is loaded the first time a step shows it, once in the opening; the
    step on screen is the one the time since the opening gives, a late load shifting nothing; every
    texture made is destroyed with the screen; a first picture that does not load is THE RACE."""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="rowstack-firstpicture-")
    seq = _SequenceScreen(tmp)
    one, two, three = seq.COLOURS
    try:
        shot = seq.open()
        assert seq.loads == ["01.png"], ("opening loads the first picture only", seq.loads)
        t0 = shot["t0"]
        assert seq.draw_at(0) == one and seq.loads == ["01.png"], "the first frame is the first picture"
        assert seq.draw_at(150) == two and seq.loads == ["01.png", "02.png"], seq.loads
        assert seq.draw_at(250) == three and seq.draw_at(350) == one and seq.draw_at(450) == one, \
            "the steps keep the clock of the opening after a late load"
        assert shot["t0"] == t0
        for ms in (550, 650, 750, 1150, 1250):
            seq.draw_at(ms)
        assert seq.loads == ["01.png", "02.png", "03.png"], ("each picture loaded once", seq.loads)
        seq.screen.end_loading_screen()
        assert sorted(seq.destroyed) == sorted(seq.made) and len(seq.made) == 3, \
            ("every texture made is destroyed with the screen", seq.made, seq.destroyed)

        del seq.loads[:]
        seq.spoil(1)
        assert seq.open()["kind"] == "race" and seq.loads == ["01.png"], \
            ("a first picture that does not load: THE RACE", seq.loads)
        seq.screen.end_loading_screen()
    finally:
        seq.close()
        shutil.rmtree(tmp)


def _selftest_sequence_failed_picture():
    """A later picture of a PNG-sequence loading screen that does not load: the picture already on
    screen stays, that file is not tried again in this opening, nothing raises, and the pictures after
    it still come up on their steps."""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="rowstack-failedpicture-")
    seq = _SequenceScreen(tmp)
    one, two, _three = seq.COLOURS
    try:
        seq.open()
        seq.spoil(3)
        assert seq.draw_at(0) == one and seq.draw_at(150) == two
        assert seq.draw_at(250) == two, "03 does not load: 02 stays on screen"
        assert seq.draw_at(350) == one, "the next step still comes up on its time"
        assert seq.draw_at(650) == one and seq.loads.count("03.png") == 1, \
            ("03's step again: not tried again in this opening, 01 stays", seq.loads)
        seq.screen.end_loading_screen()
        assert sorted(seq.destroyed) == sorted(seq.made), (seq.made, seq.destroyed)
    finally:
        seq.close()
        shutil.rmtree(tmp)


def _selftest_race_sources():
    """THE RACE's record names the files the drawing code reads - `ui_theme.ASSETS` as `load_assets`
    opens them, and `LOADING_LAYOUT` - never a second list of names, so renamed art still renews."""
    import ui_theme
    race = dict(albums.RACE)
    files = boot_frame.sources(race, APP_DIR, ui_theme)
    assert files[0] == os.path.abspath(ui_theme.__file__) and files[1] == os.path.abspath(boot_frame.__file__), files
    assert files[2:] == [ui_theme.asset_png(APP_DIR, n) for n in ui_theme.ASSETS] + [ui_theme.LOADING_LAYOUT], files
    assert all(os.path.isfile(p) for p in files), ("every file of THE RACE exists", files)
    saved = ui_theme.ASSETS, ui_theme.LOADING_LAYOUT
    try:
        ui_theme.ASSETS, ui_theme.LOADING_LAYOUT = ("land-renamed",), "/elsewhere/scene.json"
        assert boot_frame.sources(race, "/a", ui_theme)[2:] == [ui_theme.asset_png("/a", "land-renamed"),
                                                                "/elsewhere/scene.json"], "the names follow ui_theme"
    finally:
        ui_theme.ASSETS, ui_theme.LOADING_LAYOUT = saved


def _launcher_block(text, name):
    """The lines of RowStack.sh between `# >>> <name>` and `# <<< <name>`, each marker there once."""
    start, end = "# >>> %s\n" % name, "# <<< %s\n" % name
    assert text.count(start) == 1 and text.count(end) == 1, ("RowStack.sh has one pair of markers", name)
    return text.split(start, 1)[1].split(end, 1)[0]


def _selftest_launcher_paint():
    """RowStack.sh's paint lines (between their markers), run by bash against a temporary sysfs folder,
    data folder and target: the frame `boot_frame` writes is painted only when its record is beside it
    and its size is the buffer's; nothing is printed when a sysfs file or the open of the target fails;
    the launcher always goes on to start the program."""
    import tempfile
    launcher = _launcher_path(APP_DIR)
    assert launcher, "RowStack.sh is neither beside app.py nor one folder above: its paint lines cannot be run"
    with open(launcher, encoding="utf-8") as fh:
        block = _launcher_block(fh.read(), "early picture")
    tmp = tempfile.mkdtemp(prefix="rowstack-paint-")
    try:
        data, sysfs = os.path.join(tmp, "data with space"), os.path.join(tmp, "fb0")
        os.makedirs(data)
        os.makedirs(sysfs)
        frame, record = boot_frame.paths(data)
        target = os.path.join(tmp, "fb-device")
        picture = bytes(range(32))                      # a 4x2 buffer of 32 bits: 32 bytes

        def case(size="4,2", bpp="32", frame_len=32, with_record=True, target_path=target):
            for p in (frame, record, target):
                if os.path.exists(p):
                    os.remove(p)
            for name, value in (("virtual_size", size), ("bits_per_pixel", bpp)):
                p = os.path.join(sysfs, name)
                if os.path.exists(p):
                    os.remove(p)
                if value is not None:
                    with open(p, "w") as fh:
                        fh.write(value + "\n")
            if frame_len is not None:
                with open(frame, "wb") as fh:
                    fh.write(picture[:frame_len])
            if with_record:
                with open(record, "w") as fh:
                    fh.write("{}")
            with open(target, "wb") as fh:
                fh.write(b"before")
            env = dict(os.environ, DATA=data, FB=sysfs, FBDEV=target_path)
            # in a group: an expansion error there abandons the rest of the group, so a block that
            # can raise one never reaches "started" (bash 5.3 at a script's top level goes on)
            run = subprocess.run(["bash", "-c", "{\n" + block + "echo started\n}\n"], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            assert run.stdout == b"started\n" and run.stderr == b"", (run.stdout, run.stderr)
            with open(target, "rb") as fh:
                return fh.read()

        assert case() == picture, "the right size, with its record: painted"
        assert case(target_path=os.path.join(tmp, "missing", "fb0")) == b"before", \
            "the screen device cannot be opened: no message"
        assert case(frame_len=16) == b"before", "a frame of another size: nothing"
        assert case(bpp="16") == b"before", "a 16-bit buffer: nothing"
        assert case(size="4,4") == b"before", "a buffer of another height: nothing"
        assert case(frame_len=None) == b"before", "no frame: nothing"
        assert case(with_record=False) == b"before", "a frame without its record: nothing"
        assert case(size=None) == b"before", "no sysfs size: nothing, and no message"
        assert case(size="garbage") == b"before", "an unreadable sysfs size: nothing, and no message"
        for text in ("4,2junk", "1/0,2", "08,2", "fbw,2", "a b,2", "-4,-2"):
            assert case(size=text) == b"before", ("a sysfs size that is not a number: nothing", text)
        assert case(bpp="3x") == b"before", "a sysfs depth that is not a number: nothing"
    finally:
        shutil.rmtree(tmp)


def _selftest_startup_order():
    """D2 (2026-09-15): a real frame reaches the panel BEFORE the heavy load, and the idle clock
    starts when Row Stack becomes usable rather than when the process started.

    Both are ORDER facts about `App.run()` and nothing else can see them, so the real method is
    driven with every step recorded. The stub `wake()` raises on its first call, which stops the
    run before `sdl2.SDL_Event()` - so this needs no SDL, no window and no console.

    It also checks the thing D2 leans on: `draw_busy` presents SETTLE_FRAMES times, not once.
    `ui_rows._selftest` used to own that check and dropped it on 2026-09-15 with a note saying
    `app.py --selftest` covered it - which it did not, until this function. A check nothing runs
    is not a check."""
    class _Stop(Exception):
        pass

    class _Run(object):
        def __init__(self):
            self.calls = []
            self.woke = 0

        def _note(self, name):
            self.calls.append(name)

        def pick_boot_splash(self):
            self._note("pick_boot_splash")

        def init_sdl(self):
            self._note("init_sdl")

        def draw_busy(self, text):
            self._note("draw_busy")

        def load(self, rescan=False, force=()):
            self._note("load")

        def enter_rows(self):
            self._note("enter_rows")

        def wake(self):
            self._note("wake")
            self.woke += 1
            if self.woke == 1:
                raise _Stop()

        def quit_sdl(self):
            self._note("quit_sdl")

        def save_prefs(self):
            self._note("save_prefs")

    rec = _Run()
    try:
        App.run(rec)
    except _Stop:
        pass
    # The second "wake" is run()'s `finally` on the way out - the one that stops a crash leaving
    # the backlight at 0. The first is the new startup stamp, and it sits AFTER enter_rows.
    # `pick_boot_splash` chooses the NEXT boot's splash picture and sits FIRST: it is a file
    # copy on the root partition that must not wait behind the
    # ~3 s of SDL init, and it must happen even on a launch that goes on to fail.
    assert rec.calls == ["pick_boot_splash", "init_sdl", "draw_busy", "load", "enter_rows", "wake",
                         "wake", "quit_sdl", "save_prefs"], rec.calls

    class _Busy(object):
        def __init__(self, renderer):
            self.renderer = renderer
            self.painted = []

        def draw_loading(self, text, frac=None):
            self.painted.append(text)

    busy = _Busy(object())
    App.draw_busy(busy, "Loading library…")
    assert len(busy.painted) == SETTLE_FRAMES, busy.painted
    blind = _Busy(None)
    App.draw_busy(blind, "Loading library…")
    assert blind.painted == [], "no renderer yet, no paint - draw_busy must not raise"


def _trim_by_character(app, s, size, max_w):
    """`clip_text` as it was before 2026-09-14: drop one character, re-measure the whole string.
    Kept in the selftest ONLY, as the reference the memoised binary search must agree with."""
    if max_w <= 0:
        return ""
    if app.measure(s, size) <= max_w:
        return s
    while s and app.measure(s + "…", size) > max_w:
        s = s[:-1]
    return (s + "…") if s else ""



def _selftest_franchise_catalog():
    """The franchise map is built from the catalog BESIDE THE PROGRAM, with the data folder somewhere
    else - the device's layout (`App(root, data_dir, APP_DIR)`). Reading it from the data folder is
    the defect that left the Franchise filter at "Any" on the handheld (2026-09-15 → 2026-11-08)."""
    import shutil
    import tempfile
    data_dir = tempfile.mkdtemp(prefix="rowstack-franchise-selftest-")
    try:
        app = App.__new__(App)
        app.app_dir, app.asset_dir = data_dir, APP_DIR
        app._index = {"games": [{"id": "snes/Super Mario World.zip", "name": "Super Mario World"},
                                {"id": "md/Sonic the Hedgehog 2.zip", "name": "Sonic the Hedgehog 2"}]}
        app._franchises = None
        got = app.franchises
        assert got and all(members for members in got.values()), \
            "the shipped catalog, read beside the program, must match the two games: %r" % (got,)
        assert not os.listdir(data_dir), "the data folder is never where the catalog is looked for"
    finally:
        shutil.rmtree(data_dir, ignore_errors=True)
    print("franchise catalog selftest OK")

def _selftest_boot_splash():
    """pick_boot_splash puts one of the theme's pictures over `splash.png`, whole, and leaves no
    temp file; with no pictures, or no theme folder, it changes nothing and never raises."""
    import shutil
    import tempfile

    class _Stub(object):
        pick_boot_splash = App.pick_boot_splash

    tmp = tempfile.mkdtemp(prefix="rowstack-splash-selftest-")
    try:
        theme = os.path.join(tmp, "unicorn")
        stub = _Stub()
        stub.PLYMOUTH_THEME = theme
        stub.pick_boot_splash()                       # no theme folder at all: nothing, no raise
        assert not os.path.exists(theme), "no theme folder: nothing is made"
        os.makedirs(os.path.join(theme, "pics"))
        stub.pick_boot_splash()                       # no pictures: nothing
        assert os.listdir(theme) == ["pics"], os.listdir(theme)
        for name, body in (("a.png", b"\x89PNG-a" * 50), ("b.PNG", b"\x89PNG-b" * 70)):
            with open(os.path.join(theme, "pics", name), "wb") as fh:
                fh.write(body)
        with open(os.path.join(theme, "splash.png"), "wb") as fh:
            fh.write(b"old")
        stub.pick_boot_splash()
        with open(os.path.join(theme, "splash.png"), "rb") as fh:
            shown = fh.read()
        assert shown in (b"\x89PNG-a" * 50, b"\x89PNG-b" * 70), "one picture of the set, whole"
        assert sorted(os.listdir(theme)) == ["pics", "splash.png"], os.listdir(theme)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _selftest_glyph_fallback():
    """Every skin typeface must still be able to draw the app's symbols. Opens each skin font as
    the live face and renders the symbols that used to come out as empty rectangles, checking the
    surface has ink in it and that `measure` agrees with the width actually drawn. Surfaces only -
    no window and no renderer - so this runs on the console over SSH as well as on the PC, and it
    can never take the display away from EmulationStation."""
    import glob
    ttf.TTF_Init()
    symbols = "✱●★☑▶⚠◉"
    font_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skins", "fonts")
    faces = sorted(glob.glob(os.path.join(font_dir, "*.ttf")) + glob.glob(os.path.join(font_dir, "*.otf")))
    for face in faces:
        app = App.__new__(App)
        app.fonts, app.symbol_fonts, app._glyph_ok = {}, {}, {}
        app._font_in_use, app.text_cache, app._font_mem = None, {}, []
        app._measure_cache, app._clip_cache = {}, {}
        ui_theme.FONT["path"] = face
        app._open_fonts()
        # A1: the memoised binary-search clip must return exactly what the one-character-at-a-time
        # trim it replaced returns - on a real ROM name, at the games list's real column width -
        # and must return the same string again from the cache.
        name = "Tony Hawk's Pro Skater 4 (USA) (Rev 1)"
        for width in (0, 40, 176, 4000):
            app._clip_cache = {}
            first = app.clip_text(name, SIZE_ROW, width)
            assert first == _trim_by_character(app, name, SIZE_ROW, width), (face, width, first)
            assert first == app.clip_text(name, SIZE_ROW, width), "the cached clip differs"
        for text in list(symbols) + ["● Sonic", "Games ▼2"]:
            surf = app._render_text(text, SIZE_ROW, (255, 255, 255, 255))
            assert surf, (face, text)
            w, h = surf.contents.w, surf.contents.h
            sdl2.SDL_LockSurface(surf)
            px = ctypes.cast(surf.contents.pixels, ctypes.POINTER(ctypes.c_uint32))
            pitch = surf.contents.pitch // 4
            inked = any(px[y * pitch + x] >> 24 for y in range(h) for x in range(w))
            sdl2.SDL_UnlockSurface(surf)
            sdl2.SDL_FreeSurface(surf)
            assert inked, "%s draws %r blank" % (os.path.basename(face), text)
            assert app.measure(text, SIZE_ROW) == w, (face, text, w)
        app._close_fonts()
    ui_theme.FONT["path"] = None


TEXT_KEYS_INDEX = dict((k, i) for i, k in enumerate(TEXT_KEYS))


def selftest_v2():
    """v2 flows (SPEC.md \u00a7 v2), now through rows -> gpage: tags, filters, sort, collections,
    favorites, help, surprise, reports -- on a real App without SDL."""
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="jsm-v2-selftest-")
    old_coll = os.environ.get("JSM_COLLECTIONS_DIR")
    try:
        coll_dir = os.path.join(tmp, "collections")
        os.makedirs(coll_dir)
        os.environ["JSM_COLLECTIONS_DIR"] = coll_dir
        with open(os.path.join(coll_dir, "custom-Fighting.cfg"), "w", encoding="utf-8") as f:
            f.write("/roms/snes/SF2.zip\n")
        games = [{"id": "snes/SF2.zip", "system": "snes", "name": "Street Fighter II", "bytes": 3},
                 {"id": "snes/SMW.zip", "system": "snes", "name": "Super Mario World", "bytes": 2},
                 {"id": "psx/T.chd", "system": "psx", "name": "Tekken", "bytes": 9}]

        app = App("/roms", tmp)
        # bytes are real-ROM sized on purpose: rows.console_rows now hides a system whose whole
        # contents are under MIN_SYSTEM_BYTES (the measured easyrpg case - count 2, 484 bytes).
        _fake_library(app, {"systems": {"snes": {"count": 2, "bytes": 500000},
                                        "psx": {"count": 1, "bytes": 9000000}},
                            "games": games, "duplicates": []})
        app.marks = library.load_marks(tmp)
        app.renderer = None
        app.enter_rows()
        assert app.state["screen"] == "rows" and app.state["row"] == 2, "starts on Consoles"
        assert app.rows_data()[2]["items"][0]["key"] == "encyclopedia", "Encyclopedia is row 0"
        assert app.rows_data()[2]["items"][1]["key"] == "snes", "Nintendo before Sony: snes first after Encyclopedia"
        app.state["row_idx"][2] = 1
        app.handle("A")
        assert app.state["screen"] == "gpage" and app.state["lock"] == {"console": "snes"}
        shown = app.visible_games()
        assert [g["name"] for g in shown] == ["Street Fighter II", "Super Mario World"], "az default sort"

        # L2: one tag per game, each press steps to the next, no popup; persisted at once
        app.handle("DOWN")
        app.handle("L2")
        assert app.state["screen"] == "gpage" and library.game_tags(app.marks, "snes/SMW.zip") == ["delete"]
        assert app.notice[0] == "Tag: delete"
        app.handle("UP")
        for _ in range(3):
            app.handle("L2")
        assert library.game_tags(app.marks, "snes/SF2.zip") == ["rescrape"], "delete -> broken -> rescrape"
        app.handle("DOWN")
        app.handle("L2")
        assert library.game_tags(library.load_marks(tmp), "snes/SMW.zip") == ["broken"], "persisted, one tag only"
        app.handle("L2")
        assert library.game_tags(app.marks, "snes/SMW.zip") == ["rescrape"]

        # Y filters: tag is a single-value cycle here (Any / All tags / one tag at a time)
        app.handle("Y")
        assert app.state["screen"] == "gfilters"
        rows = app.gfilters_rows()
        assert not any(f[0] == "console" for f in rows), "the page's own lock is not offered as a filter"
        tag_row = next(i for i, f in enumerate(rows) if f[0] == "tag")
        app.state["cursor"]["gfilters"] = tag_row
        app.handle("RIGHT")
        assert app.state["gfilter"]["tag"] == "All tags"
        assert sorted(g["id"] for g in app.visible_games()) == ["snes/SF2.zip", "snes/SMW.zip"]

        # item 9: A on a filter row opens the every-option popup - reached through handle()'s
        # dispatch (the screen app.py had no branch for until integrate2)
        app.handle("A")
        assert app.state["screen"] == "gfilteropts" and app.state["gfilteropts_key"] == "tag"
        app.handle("DOWN")
        app.handle("A")
        assert app.state["screen"] == "gfilters", "A picks the option and closes back to the filters"
        assert app.state["gfilter"]["tag"] != "All tags", "...and the pick took effect"
        app.state["cursor"]["gfilters"] = tag_row
        app.handle("A")
        app.handle("B")
        assert app.state["screen"] == "gfilters", "B closes the popup with no change"
        app.state["cursor"]["gfilters"] = len(rows)  # "Clear filters"
        app.handle("A")
        assert app.state["gfilter"]["tag"] == "Any"
        app.handle("Y")
        assert app.state["screen"] == "gpage"

        # X sort. ⚠ The choice must SURVIVE the sheet closing: `go_back` restores the snapshot the
        # sheet pushed, and until 2026-09-14 that silently threw the new sort away - the menu
        # worked, the list never moved. Choosing one and closing the sheet is the only shape that
        # catches it; opening and cancelling (what this check used to do) never did.
        from ui_gpage import SORTS
        app.handle("X")
        assert app.state["screen"] == "gsort"
        app.state["cursor"]["gsort"] = [k for k, _l in SORTS].index("size")
        app.handle("A")
        assert app.state["screen"] == "gpage", "choosing a sort closes the sheet"
        assert app.state["gsort"] == "size", "the chosen sort outlives the sheet"
        assert [g["name"] for g in app.visible_games()] == ["Street Fighter II", "Super Mario World"],             "biggest first: SF2 is 3 bytes, SMW is 2"
        app.handle("X")
        app.state["cursor"]["gsort"] = len(SORTS)          # the "Favorites on top" row
        app.handle("A")
        app.handle("B")                                     # B leaves the sheet without choosing
        assert app.state["fav_top"] is True, "the favourites toggle outlives the sheet too"
        app.state["fav_top"] = False
        app.handle("X")
        app.state["cursor"]["gsort"] = [k for k, _l in SORTS].index("az")
        app.handle("A")
        assert app.state["gsort"] == "az"
        assert app.state["screen"] == "gpage"
        app.gpage_surprise()
        assert app.state["cursor"]["gpage"] in range(len(app.visible_games()))

        # R2 collections: Favorites flips the game's favorite in memory; A toggles a custom one
        app.state["cursor"]["gpage"] = 0  # Street Fighter II (az order)
        app.handle("R2")
        assert app.state["screen"] == "colls"
        coll_rows = app.coll_rows()
        assert coll_rows[0] == "Favorites" and "Fighting" in coll_rows  # item 17: no star, ui_popups.py
        app.state["cursor"]["colls"] = 0
        app.handle("A")
        assert app.state["pop_game"]["favorite"] is True
        app.state["cursor"]["colls"] = coll_rows.index("Fighting")
        app.handle("A")
        assert "/roms/snes/SF2.zip" not in app.coll_members()["Fighting"], "was in: A removes"
        app.handle("R1")
        assert app.presets["R1"] == "Fighting"
        app.handle("B")
        assert app.state["screen"] == "gpage"

        # New collection through the letter picker
        app.handle("R2")
        app.state["cursor"]["colls"] = len(app.coll_rows()) - 1
        app.handle("A")
        assert app.state["screen"] == "text"
        for key in ("M", "A", "R", "I", "O"):
            app.state["cursor"]["text"] = TEXT_KEYS_INDEX[key]
            app.handle("A")
        assert app.state["text_value"] == "Mario"
        app.handle("START")
        # Name, then picture (owner 2026-09-14): the picker is the step that creates it, so the
        # keyboard's Start no longer writes anything by itself.
        assert app.state["screen"] == "icons" and app.state["icon_purpose"] == "create"
        assert app.coll_members().get("Mario") is None, "nothing is staged until a picture is picked"
        # the picker pages (owner 2026-09-27): R1 from page 1 lands on the first character picture
        app.state["cursor"]["icons"] = 0
        app.handle("R1")
        assert rows_data.PICKABLE_ICONS[app.state["cursor"]["icons"]] == "mario-play"
        app.handle("L1")
        assert app.state["cursor"]["icons"] == 0
        app.state["cursor"]["icons"] = rows_data.COLLECTION_ICONS.index("dice")
        app.handle("A")
        assert app.state["screen"] == "colls" and app.coll_members()["Mario"] == ["/roms/snes/SF2.zip"]
        assert app.coll_icons["Mario"] == "dice", "the picked mark is remembered"
        app.handle("B")
        assert app.state["screen"] == "gpage"

        # Start opens the menu over the games page, and there it also carries "surprise me".
        app.handle("START")
        assert app.state["screen"] == "menu" and app.state["menu_under"] == "gpage"
        assert [r[0] for r in app.menu_rows()][0] == "surprise"
        # setting a stick: the picker writes prefs, and one press then tags the game under the cursor
        app.state["cursor"]["menu"] = 1          # the "Left stick" setting row
        app.handle("A")
        assert app.state["screen"] == "hotkey" and app.state["hotkey_button"] == "L3"
        rows = app.hotkey_rows()
        app.state["cursor"]["hotkey"] = [r[0] for r in rows].index("tag:delete")
        app.handle("A")
        assert app.presets["L3"] == "tag:delete" and app.state["screen"] == "menu"
        app.handle("B")
        assert app.state["screen"] == "gpage"
        game = app.current_game()
        app.handle("L3")
        assert "delete" in library.game_tags(app.marks, game["id"]), "the stick tagged the game"
        app.handle("L3")
        assert not library.game_tags(app.marks, game["id"]), "a second press takes it off again"
        app.handle("B")
        assert app.state["screen"] == "rows"

        # Reports: runs -> kinds -> the one games page for a game-level kind
        rdir = os.path.join(tmp, "reports")
        os.makedirs(rdir)
        for n, ids in ((1, ["snes/SF2.zip"]), (2, ["snes/SMW.zip", "gone/X.zip"])):
            with open(os.path.join(rdir, "health-%04d.json" % n), "w", encoding="utf-8") as f:
                json.dump({"run": n, "device_time": "2026-09-13T10:00:00", "checks": {"no-image": {
                    "findings": [{"kind": "no-image", "id": i} for i in ids]},
                    "extension-drift": {"findings": [{"kind": "ext-unused", "id": "3do/.BIN"}]}}}, f)
        app.enter_reports()
        assert app.state["screen"] == "reports" and [r["run"] for r in app.state["report_rows"]] == [2, 1]
        assert app.state["report_rows"][0]["delta"] == "+2 new \u22121 fixed", "SMW and gone/X new, SF2 fixed"
        app.handle("A")
        assert [r["kind"] for r in app.state["kind_rows"]] == ["no-image", "ext-unused"]
        app.handle("A")
        assert app.state["screen"] == "gpage" and [g["id"] for g in app.state["games_list"]] == ["snes/SMW.zip"]
        assert "1 no longer here" in app.state["games_title"]
        app.handle("B")
        app.handle("DOWN")
        app.handle("A")
        assert app.state["screen"] == "report_items" and app.state["items"] == ["3do/.BIN"]

        # item 4: the Collections row's `new` card creates a collection with NO game attached
        # (the same letter picker, `finish_text` staging `create` without an `add`)
        app.state = {"screen": "rows", "stack": [], "cursor": {"text": 0}, "row": 1,
                     "row_idx": [0, 1, 0, 0], "row_dir": 0,
                     # save_prefs reads both: picking a collection's picture writes prefs.json
                     "filter": dict(FILTER_DEFAULT), "sort": dict(SORT_DEFAULT)}
        app._open_new_collection()
        assert app.state["screen"] == "text" and "pop_game" not in app.state
        app.state["text_value"] = "Empty"
        app.finish_text()
        assert app.state["screen"] == "icons", "the name hands over to the picture picker"
        app.handle("B")
        assert app.state["screen"] == "text", "B goes back to the name, not out of the flow"
        assert app.coll_members().get("Empty") is None, "backing out of the picker creates nothing"
        app.finish_text()
        app.handle("A")
        assert app.state["screen"] == "rows", "back to the row it was opened from"
        assert app.coll_members()["Empty"] == [], "created, with no game in it"
        assert app.coll_icons["Empty"] == rows_data.COLLECTION_ICONS[0]

        # editing it: Start on the card opens the menu, which now carries the editor
        app.state["row"], app.state["row_idx"] = 1, [0, 3, 0, 0]
        coll_items = app.rows_data()[1]["items"]
        assert coll_items[3]["key"] == "custom:Empty", [i["key"] for i in coll_items]
        assert coll_items[3]["tile"] == "collection-heart", "the card wears its picked mark"
        app.handle("START")
        assert app.state["screen"] == "menu"
        menu_keys = [r[0] for r in app.menu_rows()]
        assert "editcoll" in menu_keys, menu_keys
        app.state["cursor"]["menu"] = menu_keys.index("editcoll")
        app.handle("A")
        assert app.state["screen"] == "colledit" and app.state["coll_edit"] == "Empty"
        app.handle("A")                                   # the Name row
        assert app.state["screen"] == "text" and app.state["text_value"] == "Empty"
        app.state["text_value"] = "Full"
        app.finish_text()
        assert app.coll_members().get("Full") == [] and "Empty" not in app.coll_members()
        assert app.coll_icons["Full"] == rows_data.COLLECTION_ICONS[0], "the picture follows the name"
        assert app.state["coll_edit"] == "Full", "the editor is retitled, not left on a dead name"

        # the three built-in collections have no file of ours to rename: never editable
        app.state = dict(app.state, screen="rows", menu_under="rows", row=1, row_idx=[0, 0, 0, 0])
        assert app.editable_collection() is None, "Favorites is EmulationStation's own"

        # the owner's own route (2026-09-14): INSIDE the collection, press Start, rename it. The
        # games page behind the editor is holding the old name in two places - its title and its
        # `lock` - and both must follow, or B lands on a page named after a collection that is gone.
        app.state = dict(app.state, screen="rows", row=1, menu_under=None)
        at = [i["key"] for i in app.rows_data()[1]["items"]].index("custom:Full")
        app.state["row_idx"] = [0, at, 0, 0]
        app.handle("A")
        assert app.state["screen"] == "gpage" and app.state["games_title"] == "Full"
        assert app.state["lock"] == {"collection": "Full"}
        app.handle("START")
        keys = [r[0] for r in app.menu_rows()]
        app.state["cursor"]["menu"] = keys.index("editcoll")
        app.handle("A")
        assert app.state["screen"] == "colledit" and app.state["coll_edit"] == "Full"
        app.handle("A")
        app.state["text_value"] = "Sunday"
        app.finish_text()
        assert "Full" not in app.coll_members() and "Sunday" in app.coll_members()
        app.handle("B")                                    # out of the editor, back to the games page
        assert app.state["screen"] == "gpage", app.state["screen"]
        assert app.state["games_title"] == "Sunday", "the page behind the editor was retitled"
        assert app.state["lock"] == {"collection": "Sunday"}, "and so was its filter lock"

        # the Manage card: pick one -> the SAME editor Start opens -> its Remove row -> confirm.
        # Owner ruling 2026-09-14: removing is a row inside the editor, not a button of its own.
        app.state = dict(app.state, screen="rows", row=1, menu_under=None, rows_modal=None)
        keys = [i["key"] for i in app.rows_data()[1]["items"]]
        assert "remove" not in keys, "the standalone Remove button is gone"
        # D49 (2026-09-16): one card, last. `new` left the row for the Manage menu's first row.
        assert keys[-1] == "manage" and "new" not in keys, keys
        app.state["row_idx"] = [0, keys.index("manage"), 0, 0]
        app.handle("A")
        assert app.state["rows_modal"] == "manage_pick", app.state.get("rows_modal")
        assert app.state["rows_manage_names"] == ["Fighting", "Mario", "Sunday"], (
            app.state["rows_manage_names"])
        # row 0 is "Add collection" (D49), so the names start at 1: Fighting, Mario, Sunday
        assert manage_pick_rows(app.state["rows_manage_names"])[0] == ADD_COLLECTION
        app.state["rows_manage_cursor"] = 3                # Sunday, the one this story built
        app.handle("A")
        assert app.state["screen"] == "colledit" and app.state["coll_edit"] == "Sunday"
        assert app.state.get("rows_modal") is None, "the pick modal closes behind the editor"
        edit_keys = [r[0] for r in app.colledit_rows()]
        assert edit_keys == ["name", "icon", "remove"], edit_keys
        app.state["cursor"]["colledit"] = edit_keys.index("remove")
        app.handle("A")
        assert app.state["coll_confirm"] is True, "removing asks first"
        app.handle("B")
        assert app.state["coll_confirm"] is False and app.state["screen"] == "colledit", (
            "B keeps the collection and stays in the editor")
        assert "Sunday" in app.coll_members(), "nothing was staged by backing out"
        app.handle("A")
        app.handle("A")                                    # arm, then confirm
        assert "Sunday" not in app.coll_members(), "the delete is staged"
        assert app.state["screen"] == "rows", "the editor and any page behind it are left behind"
        assert "Sunday" not in app.coll_icons, "its picture went with it"

        # ⚠ THE DEAD END, inverted (owner ruling D49, 2026-09-16). With nothing of his own the
        # Manage menu used to REFUSE to open, telling him to use the New collection button - safe
        # only while that button existed. It is the menu's own first row now, so a refusal would
        # leave NO way to make a first collection from this row. The menu must open, carry
        # "Add collection", and that row must reach the letter picker. Proven end to end here.
        real = app._coll_cache
        app._coll_cache = {}
        app._coll_version += 1
        app.state["row_idx"] = [0, [i["key"] for i in app.rows_data()[1]["items"]].index("manage"), 0, 0]
        app.handle("A")
        assert app.state.get("rows_modal") == "manage_pick", "the menu opens with no collections"
        assert app.state["rows_manage_names"] == [], app.state["rows_manage_names"]
        assert manage_pick_rows(app.state["rows_manage_names"]) == [ADD_COLLECTION]
        assert app.state["rows_manage_cursor"] == 0, "the cursor starts on the only way out"
        app.handle("A")
        assert app.state["screen"] == "text" and app.state.get("rows_modal") is None, (
            "Add collection opens the letter picker", app.state["screen"])
        app.state["text_value"] = "First"
        app.finish_text()
        app.handle("A")                                    # take the offered picture
        assert app.coll_members()["First"] == [], "a FIRST collection was made from an empty menu"
        app._coll_cache = real
        app._coll_version += 1
    finally:
        if old_coll is None:
            os.environ.pop("JSM_COLLECTIONS_DIR", None)
        else:
            os.environ["JSM_COLLECTIONS_DIR"] = old_coll
        shutil.rmtree(tmp)


def shoot(root, data_dir, path, keys, theme=None):
    """PC screenshot harness (SPEC.md decision 5): init SDL windowed, load, enter the rows screen,
    feed each key name through the SAME `App.handle()` a real button takes (so the shot proves the
    dispatch, not a screen's handler called directly), draw one frame, save it as a PNG."""
    os.environ["JSM_WINDOW"] = "1"
    app = App(root, data_dir, APP_DIR)
    if theme:
        app.theme = theme
    app.init_sdl()
    app.load(rescan=False)
    app.enter_rows()
    for name in [k.strip() for k in keys.split(",") if k.strip()]:
        app.handle(name)
    app.draw()
    surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_ARGB8888)
    sdl2.SDL_RenderReadPixels(app.renderer.sdlrenderer, None, sdl2.SDL_PIXELFORMAT_ARGB8888,
                              surf.contents.pixels, surf.contents.pitch)
    simg.IMG_SavePNG(surf, path.encode("utf-8"))
    sdl2.SDL_FreeSurface(surf)
    app.quit_sdl()


def main():
    # The console runs Python 3.7, where stderr is BLOCK buffered when it is a file (app.log) and
    # not a terminal: every diagnostic below sits in a 4 KB buffer until the program exits, so a
    # running Row Stack shows none of them. Proven 2026-09-15: the launch/speed lines of two games
    # never reached app.log while retroarch's own output did. 3.9 made stderr line-buffered; until
    # this console gets it, ask for it explicitly.
    try:
        sys.stderr.reconfigure(line_buffering=True)
    except AttributeError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/roms")
    ap.add_argument("--data", default=None,
                    help="data dir for index.json/marks.json/prefs.json/collections-pending.json "
                         "(default: this folder)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--shot", default=None, help="PC harness: render one frame after --keys, save a PNG")
    ap.add_argument("--keys", default="", help='comma-separated key names, e.g. "DOWN,A,RIGHT"')
    ap.add_argument("--theme", default=None, choices=ui_theme.THEME_NAMES,
                    help="force a theme for this run, overriding the saved pref (harness use)")
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    data_dir = args.data or APP_DIR
    if args.shot:
        shoot(args.root, data_dir, args.shot, args.keys, args.theme)
        return
    app = App(args.root, data_dir, APP_DIR)
    if args.theme:
        app.theme = args.theme
    try:
        app.run()
    except Exception:
        traceback.print_exc()
        sys.exit(1)


def _selftest_hold_repeat():
    """THE contract: hold UP or DOWN and the cursor keeps moving - nothing for REPEAT_DELAY, then
    one dispatch every REPEAT_INTERVAL, and it STOPS the instant the button is released.

    SDL cannot be driven here, so the real `App._repeat` is run against a hand-moved clock on a
    stub that only records what `handle()` was called with. The safety half is checked too: A and
    RIGHT must NEVER repeat (a repeating A fires an action over and over; a repeating RIGHT on a
    settings row would write to the hardware and, on Front light colour, restart the console)."""
    class _Pad(object):
        _repeat = App._repeat

        def __init__(self):
            self.held, self.fired = set(), []
            self._repeat_name, self._repeat_at = None, 0.0

        def handle(self, name):
            self.fired.append(name)

    pad, t = _Pad(), 100.0
    pad.held.add("DOWN")
    pad._repeat(t)
    # -- the initial delay: press-and-hold must not repeat before REPEAT_DELAY, or a nudge scrolls
    for step in (0.1, 0.2, 0.39):
        pad._repeat(t + step)
    assert pad.fired == [], ("nothing repeats inside the initial delay", pad.fired)

    pad._repeat(t + REPEAT_DELAY)
    assert pad.fired == ["DOWN"], ("the first repeat lands at REPEAT_DELAY", pad.fired)

    # -- then the steady interval, and NOT faster: one frame (16 ms) later is still too soon
    pad._repeat(t + REPEAT_DELAY + 0.016)
    assert pad.fired == ["DOWN"], ("a frame is shorter than REPEAT_INTERVAL", pad.fired)
    for n in range(1, 6):
        pad._repeat(t + REPEAT_DELAY + n * REPEAT_INTERVAL)
    assert pad.fired == ["DOWN"] * 6, ("one repeat per REPEAT_INTERVAL while held", pad.fired)

    # -- release: `held` is the only source of truth, so the repeat dies with the BUTTONUP
    pad.held.discard("DOWN")
    for n in range(20):
        pad._repeat(t + 10.0 + n * REPEAT_INTERVAL)
    assert pad.fired == ["DOWN"] * 6, ("released means stopped - no stuck repeat", pad.fired)

    # -- and a fresh hold starts from the delay again, never mid-burst
    pad.held.add("UP")
    pad._repeat(t + 20.0)
    pad._repeat(t + 20.0 + 0.3)
    assert pad.fired == ["DOWN"] * 6, ("a new hold serves its own initial delay", pad.fired)
    pad._repeat(t + 20.0 + REPEAT_DELAY)
    assert pad.fired[-1] == "UP", ("UP repeats too", pad.fired)

    # -- THE SAFETY HALF: nothing else repeats, however long it is held. RIGHT changes a settings
    # value and applies it to the hardware; A fires an action.
    for name in ("A", "B", "LEFT", "RIGHT", "START", "SELECT", "L1", "R1", "L2", "R2"):
        quiet = _Pad()
        quiet.held.add(name)
        for n in range(200):                      # 10 s of holding it down
            quiet._repeat(n * 0.05)
        assert quiet.fired == [], (name + " must NEVER auto-repeat", quiet.fired)
    return True


if __name__ == "__main__":
    main()
