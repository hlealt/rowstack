"""app.py - the Encyclopedia's main loop: the page stack, input routing, screen switching, the slide.

    python -X utf8 app.py [--page ID] [--data DIR] [--skin NAME]      run (full screen on the console)
    python -X utf8 app.py --shot out.png [--page ID] [--keys "r,down,a"]  photograph one frame, headless
    python -X utf8 app.py --selftest                                   the whole program, end to end

=============================== THE CONTRACTS THIS FILE OWNS ===============================

1. BUTTONS. One canonical name set, lowercase, converted ONCE at the input boundary (`pump`):
       up down left right  a b x y  l r  select start
   Every screen receives only these. `reader.py` compares lowercase; `find.py`, `trail.py` and
   `media.py` upper-case what they get (and map L/R to Row Stack's L1/R1 themselves), so this one
   set reaches all four unchanged. `dispatch` refuses any other name - a screen never sees "UP".

2. B IS BACK (navigation.md § 3). Every screen answers B with "back" (pop) or by stepping out of its
   own inner layer (Find's way-in -> Find's menu, the reader's contents overlay -> the page). Nothing
   ever pushes on B. Held B unwinds to the nearest machine page. B on the last page leaves the program.

3. OPEN A PAGE. A screen that wants a page opened returns "reader" and leaves
       state["open"] = {"page_id": str, "chapter": int | None, "line": int | None}
   chapter/line None = the page's own saved reading position. `take_open` is the ONE reader of it.
   ⚠ `reader.py` and `find.py` still set `state["open_page"] = page_id` (the pre-contract shape);
   `take_open` converts that one legacy key and nothing else, and refuses a state carrying both or
   neither. When those two seats move to `state["open"]`, delete the legacy branch.

4. SHARED STATE is a dict: library, prefs, theme, run_external, and page_id (set by this file before
   a gallery/videos screen draws or handles - media.py reads the page from it). run_external may be
   called as run_external(cmd, on_button) while a film plays, and every canonical button pressed
   during playback then reaches on_button(button, proc) (navigation.md § 13).

Must never touch: Row Stack. Imports no Row Stack module and writes nothing outside `--data`.
"""
import argparse
import ctypes
import os
import subprocess
import sys
import tempfile
import threading
import time

import sdl_path
sdl_path.ensure()
import sdl2
import sdl2.sdlimage as simg
import sdl2.sdlttf as ttf

import theme as T
from compare import CompareScreen
from find import FindScreen
from library import Library
from media import GalleryScreen, VideosScreen
from prefs import Prefs
from reader import Reader
from trail import TrailScreen

HERE = os.path.dirname(os.path.abspath(__file__))
BUTTONS = ("up", "down", "left", "right", "a", "b", "x", "y", "l", "r", "select", "start")
PAD_MAP = {
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_UP: "up", sdl2.SDL_CONTROLLER_BUTTON_DPAD_DOWN: "down",
    sdl2.SDL_CONTROLLER_BUTTON_DPAD_LEFT: "left", sdl2.SDL_CONTROLLER_BUTTON_DPAD_RIGHT: "right",
    sdl2.SDL_CONTROLLER_BUTTON_A: "a", sdl2.SDL_CONTROLLER_BUTTON_B: "b",
    sdl2.SDL_CONTROLLER_BUTTON_X: "x", sdl2.SDL_CONTROLLER_BUTTON_Y: "y",
    sdl2.SDL_CONTROLLER_BUTTON_LEFTSHOULDER: "l", sdl2.SDL_CONTROLLER_BUTTON_RIGHTSHOULDER: "r",
    sdl2.SDL_CONTROLLER_BUTTON_BACK: "select", sdl2.SDL_CONTROLLER_BUTTON_START: "start",
}
# PC stand-ins, the same keys Row Stack's harness uses
KEY_MAP = {
    sdl2.SDLK_UP: "up", sdl2.SDLK_DOWN: "down", sdl2.SDLK_LEFT: "left", sdl2.SDLK_RIGHT: "right",
    sdl2.SDLK_RETURN: "a", sdl2.SDLK_BACKSPACE: "b", sdl2.SDLK_x: "x", sdl2.SDLK_y: "y",
    sdl2.SDLK_q: "l", sdl2.SDLK_w: "r", sdl2.SDLK_ESCAPE: "select", sdl2.SDLK_SPACE: "start",
}
REPEATS = ("up", "down")      # only scrolling repeats; a repeating A or L/R would fire actions
REPEAT_DELAY, REPEAT_INTERVAL = 0.40, 0.07
HOLD_B = 0.6                  # seconds B is held before it unwinds to the machine page
SETTLE_FRAMES = 3             # the console panel cycles buffers: present a change this many times
PARTS = ("facts", "gallery", "videos", "deeper")   # what media.py's L/R returns: a part of the page


def take_open(state):
    """(page_id, chapter, line) from contract 3 above; consumes the key."""
    opened, legacy = state.pop("open", None), state.pop("open_page", None)
    if (opened is None) == (legacy is None):
        raise ValueError("a screen returned 'reader' with open=%r open_page=%r" % (opened, legacy))
    if legacy is not None:
        opened = {"page_id": legacy}
    return opened["page_id"], opened.get("chapter"), opened.get("line")


class App(object):
    def __init__(self, data_dir, prefs_path=None, skin=None, clock=time.monotonic, which=None):
        self.data_dir, self.skin, self.clock, self.which = data_dir, skin, clock, which
        self.library = Library().load(data_dir)
        for path, err in self.library.errors:
            sys.stderr.write("skipped page %s: %s\n" % (path, err))
        self.prefs = Prefs(prefs_path or os.path.join(data_dir, "prefs.json"))
        self.window = self.renderer = self.theme = None
        self.stack, self.anim, self.running = [], None, True
        self._redraw_requested = threading.Event()
        self.held, self._b_down, self.dirty = {}, None, SETTLE_FRAMES
        self.state = {"library": self.library, "prefs": self.prefs, "theme": None,
                      "run_external": self.run_external, "request_redraw": self.request_redraw}

    # ------------------------------------------------------------------ SDL
    def init_sdl(self, windowed=False, hidden=False):
        self._window_args = (windowed, hidden)
        if sdl2.SDL_Init(sdl2.SDL_INIT_VIDEO | sdl2.SDL_INIT_EVENTS | sdl2.SDL_INIT_GAMECONTROLLER) != 0:
            raise RuntimeError("SDL init failed: %s" % sdl2.SDL_GetError())
        for i in range(sdl2.SDL_NumJoysticks()):      # SDL only reports buttons of OPENED pads
            if sdl2.SDL_IsGameController(i):
                sdl2.SDL_GameControllerOpen(i)
        if windowed:
            w, h, flags = T.WIDTH, T.HEIGHT, sdl2.SDL_WINDOW_HIDDEN if hidden else 0
        else:
            mode = sdl2.SDL_DisplayMode()
            sdl2.SDL_GetCurrentDisplayMode(0, mode)
            w, h, flags = mode.w, mode.h, sdl2.SDL_WINDOW_FULLSCREEN
        self.window = sdl2.SDL_CreateWindow(b"Encyclopedia", 0, 0, w, h, flags)
        sdl2.SDL_SetHint(sdl2.SDL_HINT_RENDER_SCALE_QUALITY, b"linear")
        self.renderer = (sdl2.SDL_CreateRenderer(self.window, -1, sdl2.SDL_RENDERER_ACCELERATED)
                         or sdl2.SDL_CreateRenderer(self.window, -1, 0))
        if not self.window or not self.renderer:
            raise RuntimeError("no window or renderer: %s" % sdl2.SDL_GetError())
        sdl2.SDL_RenderSetLogicalSize(self.renderer, T.WIDTH, T.HEIGHT)
        sdl2.SDL_SetRenderDrawBlendMode(self.renderer, sdl2.SDL_BLENDMODE_BLEND)
        simg.IMG_Init(simg.IMG_INIT_PNG | simg.IMG_INIT_JPG)
        self.theme = self.state["theme"] = T.Theme(self.renderer, skin=self.skin)
        self.dirty = SETTLE_FRAMES

    def quit_sdl(self):
        """Every texture goes BEFORE SDL does - a survivor segfaults the console on exit (Row Stack,
        run #3). Screens stay alive: they reload their pictures on the next draw."""
        for entry in self.stack + ([self.anim[2]] if self.anim else []):
            self._free(entry)
        if self.theme:
            self.theme.close()
        self.theme = self.state["theme"] = None
        if self.renderer:
            sdl2.SDL_DestroyRenderer(self.renderer)
        if self.window:
            sdl2.SDL_DestroyWindow(self.window)
        self.window = self.renderer = None
        ttf.TTF_Quit()
        simg.IMG_Quit()
        sdl2.SDL_Quit()

    def run_external(self, cmd, on_button=None):
        """Run a program that needs the screen (the video player), then take the screen back. The
        display is released FIRST, exactly as Row Stack does around a game - on this device a child
        drawing under a live SDL window shows nothing. Returns the exit code; OSError propagates to
        the caller (media.py reports it).

        With on_button(button, proc), the player is started unblocked and every canonical button
        pressed while it runs is handed to it: the reader can stop, pause and seek a film
        (navigation.md § 13). Input survives the display release - after the full quit, the pad
        layer alone is brought back for the length of the film, then quit again before the
        display returns. Without it, the player runs blocked, as before."""
        args = self._window_args
        self.quit_sdl()
        code = None
        try:
            if on_button is None:
                return subprocess.call(cmd)
            if sdl2.SDL_Init(sdl2.SDL_INIT_GAMECONTROLLER | sdl2.SDL_INIT_EVENTS) == 0:
                try:
                    code = self._run_with_buttons(cmd, on_button)
                finally:
                    sdl2.SDL_Quit()               # drop the playback pads; init_sdl reopens them
            else:
                code = subprocess.call(cmd)        # no pads answerable: the film still plays
            return code
        finally:
            self.init_sdl(*args)
            self.held, self._b_down = {}, None     # a release during playback never arrived here

    def _run_with_buttons(self, cmd, on_button):
        """The player runs while SDL buttons reach on_button(button, proc); returns its exit code.
        A player still running when the loop leaves (SDL_QUIT) is terminated, never abandoned."""
        proc = subprocess.Popen(cmd)
        ev, stop = sdl2.SDL_Event(), False
        try:
            while not stop and proc.poll() is None:
                while sdl2.SDL_PollEvent(ctypes.byref(ev)):
                    t = ev.type
                    if t == sdl2.SDL_QUIT:
                        stop = True
                    elif t == sdl2.SDL_CONTROLLERDEVICEADDED:
                        sdl2.SDL_GameControllerOpen(ev.cdevice.which)
                    elif t in (sdl2.SDL_CONTROLLERBUTTONDOWN, sdl2.SDL_KEYDOWN):
                        pad = t == sdl2.SDL_CONTROLLERBUTTONDOWN
                        name = PAD_MAP.get(ev.cbutton.button) if pad else KEY_MAP.get(ev.key.keysym.sym)
                        if name and not (not pad and ev.key.repeat):
                            on_button(name, proc)
                sdl2.SDL_Delay(15)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        return proc.returncode

    @staticmethod
    def _free(entry):
        scr = entry["screen"]
        if isinstance(scr, Reader):
            scr.close()        # flushes the reading position and frees its pictures; reusable after
        elif hasattr(scr, "free"):
            scr.free()

    # ------------------------------------------------------------------ the stack
    def push(self, kind, page_id=None, chapter=None, line=None, index=0, animate=True):
        if kind == "reader":
            scr = Reader(page_id, self.clock)
            scr.open(self.state)                   # lay the page out now, so a restore can clamp
            if chapter is not None:                # the trail's exact spot, not the saved one
                scr.go_part(min(chapter, len(scr.parts) - 1))
                scr.top, scr._pending = min(line or 0, scr.max_top()), self.clock()
        elif kind == "find":
            scr = FindScreen()
        elif kind == "compare":
            scr = CompareScreen()
        elif kind == "trail":
            scr = TrailScreen()
        elif kind in ("gallery", "videos"):
            self.state["page_id"] = page_id
            scr = GalleryScreen() if kind == "gallery" else VideosScreen(which=self.which) if self.which else VideosScreen()
            scr.show(self.state, index)
        else:
            raise ValueError(kind)
        entry = {"kind": kind, "screen": scr, "page_id": page_id}
        self._settle_anim()
        if animate and self.stack:
            self.anim = ("push", self.clock(), entry)
        self.stack.append(entry)
        self.dirty = SETTLE_FRAMES

    def pop(self, animate=True):
        self._settle_anim()
        entry = self.stack.pop()
        if animate and self.stack:
            self.anim = ("pop", self.clock(), entry)     # freed when the slide ends
        else:
            self._free(entry)
        if not self.stack:
            self.running = False
        self.dirty = SETTLE_FRAMES

    def _settle_anim(self):
        """A press during a slide finishes the slide first: input never waits on motion."""
        if self.anim:
            kind, _, entry = self.anim
            self.anim = None
            if kind == "pop":
                self._free(entry)

    def unwind_to_machine(self):
        """Held B: pop until the top is a machine's page (or only one page is left)."""
        def is_machine(e):
            return e["kind"] == "reader" and (self.library.page(e["page_id"]) or {}).get("type") == "machine"
        if not any(is_machine(e) for e in self.stack[:-1]) or is_machine(self.stack[-1]):
            return
        while not is_machine(self.stack[-1]):
            self.pop(animate=False)

    # ------------------------------------------------------------------ input
    def dispatch(self, button):
        if button not in BUTTONS:
            raise ValueError("not a canonical button: %r" % button)
        if not self.stack:
            return
        self._settle_anim()
        entry = self.stack[-1]
        kind, scr = entry["kind"], entry["screen"]
        self.dirty = SETTLE_FRAMES
        # Y and X mean Find and Trail on EVERY screen; the reader answers them itself (it saves first).
        if kind != "reader" and button in ("y", "x"):
            target = "find" if button == "y" else "trail"
            if kind != target:
                self.push(target)
            return
        if kind in ("gallery", "videos"):
            self.state["page_id"] = entry["page_id"]
        self.route(scr.handle(button, self.state), entry)

    def route(self, result, entry):
        if result is None:
            return
        if result == "back":
            self.pop()
        elif result == "reader":
            page_id, chapter, line = take_open(self.state)
            self.push("reader", page_id, chapter, line)
        elif result in ("find", "trail"):
            self.push(result)
        elif result == "compare":
            self.push("compare")
        elif result == "media":
            page_id, kind, index = self.state.pop("media")
            self.push(kind, page_id, index=index)
        elif result == "play":
            # ponytail: launching a game needs Row Stack's emulator commands, which this program may
            # not import. Say so on the page instead of pretending; wire it when Row Stack exposes a launch.
            self.state.pop("play", None)
            entry["screen"].flash = "Play it from Row Stack"
        elif result in PARTS and entry["kind"] in ("gallery", "videos"):
            # L/R on a picture or a film = the neighbouring part of the SAME page: leave the viewer,
            # land the reader beneath on that part (when the page has it).
            below = self.stack[-2]["screen"] if len(self.stack) > 1 else None
            parts = [p[0] for p in getattr(below, "parts", [])]
            if result in parts:
                self.pop(animate=False)
                below.go_part(parts.index(result))
        else:
            raise ValueError("screen %s returned %r" % (entry["kind"], result))

    def pump(self, now=None):
        """Drain SDL events into canonical buttons: the ONE place names are converted."""
        now = self.clock() if now is None else now
        ev = sdl2.SDL_Event()
        while sdl2.SDL_PollEvent(ctypes.byref(ev)):
            t = ev.type
            if t == sdl2.SDL_QUIT:
                self.running = False
            elif t == sdl2.SDL_CONTROLLERDEVICEADDED:
                sdl2.SDL_GameControllerOpen(ev.cdevice.which)
            elif t in (sdl2.SDL_CONTROLLERBUTTONDOWN, sdl2.SDL_KEYDOWN, sdl2.SDL_CONTROLLERBUTTONUP, sdl2.SDL_KEYUP):
                pad = t in (sdl2.SDL_CONTROLLERBUTTONDOWN, sdl2.SDL_CONTROLLERBUTTONUP)
                name = PAD_MAP.get(ev.cbutton.button) if pad else KEY_MAP.get(ev.key.keysym.sym)
                if not name:
                    continue
                if t in (sdl2.SDL_CONTROLLERBUTTONDOWN, sdl2.SDL_KEYDOWN):
                    if not pad and ev.key.repeat:
                        continue                   # the OS key repeat; ours is below
                    self.held[name] = now + REPEAT_DELAY
                    self._b_down = now if name == "b" else self._b_down
                    self.dispatch(name)
                else:
                    self.held.pop(name, None)
                    if name == "b":
                        self._b_down = None
        self.tick(now)

    def tick(self, now):
        for name in REPEATS:
            if name in self.held and now >= self.held[name]:
                self.held[name] = now + REPEAT_INTERVAL
                self.dispatch(name)
        if self._b_down is not None and now - self._b_down >= HOLD_B and self.stack:
            self._b_down = None
            self.unwind_to_machine()
            self.dirty = SETTLE_FRAMES
        if self.stack and self.stack[-1]["kind"] == "reader":
            self.stack[-1]["screen"].tick()     # the debounced position save

    # ------------------------------------------------------------------ drawing
    def request_redraw(self):
        """Thread-safe signal only; the main loop performs every SDL operation."""
        self._redraw_requested.set()

    def _draw_entry(self, entry):
        if entry["kind"] in ("gallery", "videos"):
            self.state["page_id"] = entry["page_id"]
        entry["screen"].draw(self.theme, self.state)

    def draw(self):
        th = self.theme
        if self.anim:
            kind, started, moving = self.anim
            x, done = T.slide_x(kind, (self.clock() - started) * 1000.0)
            below = self.stack[-2] if kind == "push" else (self.stack[-1] if self.stack else None)
            if below:
                self._draw_entry(below)
            th.origin_x = x
            try:
                self._draw_entry(moving)
            finally:
                th.origin_x = 0
            if done:
                self._settle_anim()
            self.dirty = SETTLE_FRAMES
        elif self.stack:
            self._draw_entry(self.stack[-1])

    def frame(self):
        if self._redraw_requested.is_set():
            self._redraw_requested.clear()
            self.dirty = max(self.dirty, SETTLE_FRAMES)
        if self.dirty > 0 and self.stack:
            self.dirty -= 1
            self.draw()
            sdl2.SDL_RenderPresent(self.renderer)

    def run(self):
        try:
            while self.running and self.stack:
                self.pump()
                self.frame()
                sdl2.SDL_Delay(16)
        finally:
            for entry in reversed(self.stack):
                self._free(entry)
            self.quit_sdl()

    def start(self, page_id=None):
        if page_id and self.library.page(page_id):
            self.push("reader", page_id, animate=False)
        else:
            self.push("find", animate=False)      # no page asked for: the ways in

    def read_pixels(self):
        buf = (ctypes.c_uint8 * (4 * T.WIDTH * T.HEIGHT))()
        sdl2.SDL_RenderReadPixels(self.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, T.WIDTH * 4)
        return buf

    def shot(self, path):
        """Draw one frame and save it as a PNG. Returns the number of distinct colours in it."""
        self._settle_anim()
        self.draw()
        buf = self.read_pixels()
        surf = sdl2.SDL_CreateRGBSurfaceWithFormatFrom(buf, T.WIDTH, T.HEIGHT, 32, T.WIDTH * 4,
                                                       sdl2.SDL_PIXELFORMAT_RGBA32)
        simg.IMG_SavePNG(surf, path.encode("utf-8"))
        sdl2.SDL_FreeSurface(surf)
        return len({bytes(buf[i:i + 3]) for i in range(0, len(buf), 4 * 97)})


# ---------------------------------------------------------------------- selftest
def _selftest():
    import json
    import shutil
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    now = [1000.0]
    clock = lambda: now[0]

    def settle(app):
        now[0] += 1.0
        app.draw()
        assert app.anim is None

    tmp = tempfile.mkdtemp(prefix="encyc-app-")
    try:
        # ---- a small book: a machine linking a person, an article, a game; pictures and a film ----
        data = os.path.join(tmp, "data")
        os.makedirs(os.path.join(data, "pages"))
        os.makedirs(os.path.join(data, "media", "m1"))
        prose = T._REFERENCE + " "
        chapters = [{"id": c, "title": c.replace("-", " ").capitalize(), "body": prose}
                    for c in ("what-it-was", "where-it-came-from", "the-hardware", "how-it-sold",
                              "the-games-that-mattered", "how-it-ended", "the-one-thing")]
        chapters[0]["body"] = "Built by [[p1|Person One]] and explained in [[a1]]. " + prose * 3
        chapters[2]["body"] = prose * 4
        pages = {
            "m1": {"id": "m1", "type": "machine", "title": "Machine One", "summary": "s",
                   "timeline": {"start": 1985}, "chapters": chapters,
                   "facts": [{"label": "CPU", "value": "Z80", "sheet": "hardware#1"}],
                   "gallery": [{"file": "media/m1/a.png", "caption": "Advert", "credit": "c", "source": "s"},
                               {"file": "media/m1/b.png", "caption": "Box", "credit": "c", "source": "s"}],
                   "videos": [{"file": "media/m1/tv.mp4", "caption": "TV", "seconds": 30, "credit": "c", "source": "s"}],
                   "deeper": ["a1"], "related": ["p1"]},
            "p1": {"id": "p1", "type": "person", "title": "Person One", "summary": "Ran it",
                   "timeline": {"start": 1940},
                   "chapters": [{"id": "life", "title": "Life", "body": "Worked on [[m1]] and [[a1]]. " + prose}]},
            "a1": {"id": "a1", "type": "article", "title": "Article One", "summary": "Deep",
                   "timeline": {"start": 1986},
                   "chapters": [{"id": "x", "title": "X", "body": "About [[m1]]. " + prose}]},
        }
        for pid, p in pages.items():
            with open(os.path.join(data, "pages", pid + ".json"), "w", encoding="utf-8") as f:
                json.dump(p, f)
        pic = sdl2.SDL_CreateRGBSurfaceWithFormat(0, 120, 80, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
        sdl2.SDL_FillRect(pic, None, sdl2.SDL_MapRGB(pic.contents.format, 200, 30, 30))
        for name in ("a.png", "b.png", "tv.png"):
            simg.IMG_SavePNG(pic, os.path.join(data, "media", "m1", name).encode("utf-8"))
        sdl2.SDL_FreeSurface(pic)
        open(os.path.join(data, "media", "m1", "tv.mp4"), "wb").close()
        prefs_path = os.path.join(tmp, "prefs.json")

        # ---- the open contract: one shape in, exactly one key present ----
        assert take_open({"open": {"page_id": "x", "chapter": 2, "line": 5}}) == ("x", 2, 5)
        assert take_open({"open_page": "y"}) == ("y", None, None)
        for bad in ({}, {"open": {"page_id": "x"}, "open_page": "y"}):
            try:
                take_open(bad)
                raise AssertionError("take_open accepted %r" % bad)
            except ValueError:
                pass
        assert set(PAD_MAP.values()) == set(BUTTONS) and set(KEY_MAP.values()) == set(BUTTONS)

        app = App(data, prefs_path, clock=clock, which=lambda name: None)
        # Most App tests exercise established navigation, not the one-time catalogue scan.
        # Give those fixtures a completed snapshot; Reader owns the blocked-loader regression.
        app.library._games = {}
        app.library._games_state = "ready"
        app.init_sdl(windowed=True, hidden=True)
        visited = set()
        top = lambda: app.stack[-1]
        press = lambda *bs: [app.dispatch(b) for b in bs]

        # ---- launch: one page, and the program ends when the stack does ----
        app.start("m1")
        assert [e["kind"] for e in app.stack] == ["reader"] and app.anim is None
        r = top()["screen"]
        app.dirty = 0
        app.request_redraw()                         # a worker may signal; SDL stays on this thread
        assert app._redraw_requested.is_set()
        app.frame()
        assert not app._redraw_requested.is_set() and app.dirty == SETTLE_FRAMES - 1
        try:
            app.dispatch("UP")
            raise AssertionError("a non-canonical name reached a screen")
        except ValueError:
            pass

        # ---- L/R walk every part of the page, in order ----
        assert [p[0] for p in r.parts] == ["chapter"] * 7 + ["facts", "gallery", "videos", "deeper"]
        seen = []
        for _ in range(len(r.parts) + 2):
            seen.append(r.parts[r.part][0])
            app.dispatch("r")
        assert seen[:11] == [p[0] for p in r.parts] and r.part == len(r.parts) - 1
        for _ in range(len(r.parts)):
            app.dispatch("l")
        assert r.part == 0 and r.header()[1].startswith("1/7")

        # ---- follow a link, the push slides in from the right, B comes back ----
        app.dispatch("down")                       # the hero-less first rows hold both links
        app.dispatch("up")
        app.dispatch("right")
        assert r.links[r.hi][1] == "p1", r.links[r.hi]
        app.dispatch("a")
        assert [e["page_id"] for e in app.stack] == ["m1", "p1"] and app.anim[0] == "push"
        assert "open" not in app.state and "open_page" not in app.state
        app.draw()                                 # mid-slide: both pages drawn, origin restored
        assert app.theme.origin_x == 0 and app.anim is not None
        now[0] += 0.09
        app.draw()
        buf = app.read_pixels()
        mid_x = T.slide_x("push", 90)[0]
        assert 0 < mid_x < T.WIDTH, mid_x
        settle(app)
        visited.add("reader")
        app.dispatch("b")
        assert [e["page_id"] for e in app.stack] == ["m1"] and app.anim[0] == "pop"
        popped = app.anim[2]["screen"]
        settle(app)
        assert popped._tex == {}                   # the popped page was freed when its slide ended

        # ---- reading position: debounced while scrolling, written once still, restored on reopen ----
        app.dispatch("r"), app.dispatch("r")       # chapter 3, "The hardware": long
        assert r.part == 2 and r.max_top() > 8
        for _ in range(6):
            app.dispatch("down")
            now[0] += 0.1
            app.tick(now[0])
        assert app.prefs.position("m1") != (2, 6), "position written while still scrolling"
        now[0] += 1.1
        app.tick(now[0])
        assert Prefs(prefs_path).position("m1") == (2, 6), Prefs(prefs_path).position("m1")
        app.dispatch("down")                       # one more line, then leave at once
        app.dispatch("b")
        assert not app.stack and not app.running
        assert Prefs(prefs_path).position("m1") == (2, 7), "leaving must save without the 1 s wait"
        settle(app)

        app.running = True
        app.start("m1")
        r = top()["screen"]
        assert (r.part, r.top) == (2, 7), (r.part, r.top)

        # ---- held B from B's input path, through real SDL events ----
        def key(sym, down=True):
            ev = sdl2.SDL_Event()
            ev.type = sdl2.SDL_KEYDOWN if down else sdl2.SDL_KEYUP
            ev.key.keysym.sym = sym
            sdl2.SDL_PushEvent(ctypes.byref(ev))

        app.push("reader", "p1")
        app.push("reader", "a1")
        app.push("find")
        settle(app)
        key(sdl2.SDLK_BACKSPACE)
        app.pump(now[0])
        assert [e["kind"] for e in app.stack] == ["reader", "reader", "reader"]    # the press popped Find
        app.pump(now[0] + HOLD_B + 0.01)                                           # still held
        assert [e["page_id"] for e in app.stack] == ["m1"], [e["page_id"] for e in app.stack]
        key(sdl2.SDLK_BACKSPACE, down=False)
        app.pump(now[0] + 1)
        assert app._b_down is None and "b" not in app.held
        # held DOWN repeats through pump; the OS's own key repeat is ignored
        settle(app)
        r.top = 0
        key(sdl2.SDLK_DOWN)
        app.pump(now[0])
        app.pump(now[0] + REPEAT_DELAY + 0.01)
        app.pump(now[0] + REPEAT_DELAY + REPEAT_INTERVAL + 0.02)
        assert r.top == 3, r.top
        key(sdl2.SDLK_DOWN, down=False)
        app.pump(now[0] + 5)
        assert r.top == 3

        # ---- Find (Y): Compare returns to Find; A-Z opens a page; B unwinds step by step ----
        settle(app)
        app.dispatch("y")
        assert top()["kind"] == "find"
        visited.add("find")
        app.dispatch("y")                          # Y on Find does not stack a second Find
        assert [e["kind"] for e in app.stack] == ["reader", "find"]
        press("a")                                 # Consoles -> the machine list
        assert app.state["find"]["mode"] == "machine"
        press("a")                                 # the list's first row: Compare machines
        assert top()["kind"] == "compare"
        visited.add("compare")
        settle(app)
        press("b")
        settle(app)
        assert top()["kind"] == "find"             # exact opener restored, still in Consoles
        assert app.state["find"]["mode"] == "machine"
        press("b")                                 # the machine list -> the menu
        assert app.state["find"]["mode"] == "menu"
        press("down", "down", "down", "a")         # menu row 4: All pages
        assert app.state["find"]["mode"] == "az"
        press("a")                                 # the first A-Z row
        assert top()["kind"] == "reader" and top()["page_id"] == "a1", top()["page_id"]
        settle(app)
        press("b")
        settle(app)
        assert top()["kind"] == "find"
        press("b")                                 # A-Z -> Find's menu: B is still back, one layer
        assert top()["kind"] == "find" and app.state["find"]["mode"] == "menu"
        press("b")
        settle(app)
        assert [e["kind"] for e in app.stack] == ["reader"]

        # Any screen may ask for Compare; returning still restores that exact screen.
        reader_entry = top()
        app.route("compare", reader_entry)
        assert [e["kind"] for e in app.stack] == ["reader", "compare"]
        settle(app)
        press("b")
        settle(app)
        assert top() is reader_entry

        # ---- Trail (X): the exact recent reading spot ----
        r.go_part(4)
        r.top = min(2, r.max_top())
        r._pending = clock()
        r.flush()
        app.prefs.push_history(r.page_id)            # this is the newest recent entry under test
        app.dispatch("x")
        assert top()["kind"] == "trail"
        visited.add("trail")
        press("a")                                 # open the newest recent entry
        assert top()["kind"] == "reader" and (top()["screen"].part, top()["screen"].top) == (4, min(2, r.max_top()))
        settle(app)
        press("b")
        settle(app)
        press("b")
        settle(app)
        assert [e["kind"] for e in app.stack] == ["reader"]

        # ---- Gallery: A on a picture, left/right between pictures, R to the next part ----
        r.go_part([p[0] for p in r.parts].index("gallery"))
        press("right", "a")
        assert top()["kind"] == "gallery" and top()["screen"].index == 0
        visited.add("gallery")
        settle(app)
        buf = app.read_pixels()
        press("right")
        assert top()["screen"].index == 1
        press("y")
        assert top()["kind"] == "find"             # Y is Find from a picture too
        settle(app)
        press("b")
        settle(app)
        press("r")                                 # the next part: Videos, back on the page itself
        assert top()["kind"] == "reader" and r.parts[r.part][0] == "videos"

        # ---- Videos: no player -> honest line, A does nothing; a player -> the display is released ----
        press("right", "a")
        assert top()["kind"] == "videos"
        visited.add("videos")
        vids = top()["screen"]
        settle(app)
        assert vids.status_line() and vids.handle("a", app.state) is None
        vids.player = [sys.executable, "-c", "pass"]     # a real child process, standing in for ffplay
        old_theme, old_renderer = app.theme, app.renderer
        press("a")
        assert vids.last_exit == 0, vids.last_exit
        assert app.theme is not old_theme and app.state["theme"] is app.theme and app.renderer
        assert old_theme.renderer is not None and app.theme.renderer == app.renderer
        settle(app)                                # draws on the NEW renderer, pictures reloaded
        vids.player = [os.path.join(tmp, "no-such-player")]
        press("a")
        assert vids.status_line() == "The player stopped with an error." and app.renderer
        # while a film plays the buttons still reach it: B stops the player, and that is no error
        vids.player = [sys.executable, "-c", "import time; time.sleep(8)"]
        stopper = threading.Timer(0.4, key, (sdl2.SDLK_BACKSPACE,))
        stopper.start()
        press("a")                                   # returns once B has stopped the film
        stopper.join()
        assert vids.last_exit == 0 and app.renderer, vids.last_exit
        press("l")                                 # Videos -> Gallery part of the page
        assert top()["kind"] == "reader" and r.parts[r.part][0] == "gallery"

        # ---- play: an installed game says where to play it, and nothing else moves ----
        app.library._games = {"articleone": "/roms/x/a.zip"}
        r.go_part(0)
        while r.hi is None or r.links[r.hi][1] != "a1":
            press("right")
        press("a")
        assert r.overlay and r.overlay[0] == "choice"
        press("down", "a")
        assert len(app.stack) == 1 and r.flash and "play" not in app.state
        app.library._games = {}

        # ---- B always gets out: from anywhere, repeated B empties the stack and never grows it ----
        press("start")                              # an overlay open on the page
        app.push("find")
        press("down", "a")                          # inside Consoles
        app.push("trail")
        app.push("reader", "p1")
        app.push("gallery", "m1")
        n, presses = len(app.stack), 0
        while app.stack:
            before = len(app.stack)
            press("b")
            settle(app)
            assert len(app.stack) <= before
            presses += 1
            assert presses < 20, "B did not unwind the stack"
        assert not app.running and presses > n

        # ---- every screen was reached through real routing ----
        assert visited == {"reader", "find", "compare", "trail", "gallery", "videos"}, visited

        # ---- a screenshot is a real picture ----
        app.running = True
        app.start("m1")
        shot = os.path.join(tmp, "shot.png")
        colours = app.shot(shot)
        assert os.path.getsize(shot) > 1000 and colours > 4, colours

        # ---- the shipped pages: every page opens, every part draws, every link on screen follows ----
        for e in list(app.stack):
            app._free(e)
        app.stack = []
        real = App(os.path.join(HERE, "data"), os.path.join(tmp, "real-prefs.json"), clock=clock,
                   which=lambda name: None)
        real.window, real.renderer = app.window, app.renderer
        real.theme = real.state["theme"] = app.theme
        for pid in sorted(real.library.pages):
            real.running = True
            real.push("reader", pid, animate=False)
            rr = real.stack[-1]["screen"]
            for part in range(len(rr.parts)):
                rr.go_part(part)
                real.draw()
                while rr.top < rr.max_top():
                    for i in rr.screen_links():
                        assert real.library.page(rr.links[i][1]) or rr.links[i][0] != "page", rr.links[i]
                    rr.top = min(rr.top + rr.visible(), rr.max_top())
            while real.stack:
                real.pop(animate=False)
        real_count = len(real.library.pages)
        app.quit_sdl()

        print("app.py selftest OK - 6 screens reached, %d shipped pages walked, shot %d colours"
              % (real_count, colours))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    try:
        sys.stderr.reconfigure(line_buffering=True)     # the console's Python block-buffers a log file
    except AttributeError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--data", default=os.path.join(HERE, "data"))
    ap.add_argument("--page", default=None, help="open this page id; none opens Find")
    ap.add_argument("--skin", default=None, help="a Row Stack skin name")
    ap.add_argument("--shot", default=None, help="headless: draw one frame after --keys, save a PNG")
    ap.add_argument("--keys", default="", help='comma-separated canonical buttons, e.g. "r,down,a"')
    args = ap.parse_args()
    if args.selftest:
        _selftest()
        return
    if args.shot:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        # a photograph must not move the owner's reading state: prefs go to a throwaway file
        app = App(args.data, os.path.join(tempfile.mkdtemp(prefix="encyc-shot-"), "prefs.json"), args.skin)
        app.init_sdl(windowed=True, hidden=True)
        app.start(args.page)
        for name in [k.strip() for k in args.keys.split(",") if k.strip()]:
            app.dispatch(name)
        colours = app.shot(args.shot)
        app.quit_sdl()
        print("shot: %s (%d colours)" % (args.shot, colours))
        return
    app = App(args.data, skin=args.skin)
    app.init_sdl(windowed=bool(os.environ.get("ENCYC_WINDOW")))
    app.start(args.page)
    app.run()


if __name__ == "__main__":
    main()
