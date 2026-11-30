"""media.py - the Gallery and the Videos parts of a page (navigation.md § 2-3, app-spec.md § Video).

GalleryScreen: one picture large at a time, d-pad left/right between pictures, caption / year /
territory / credit under it. Pictures are fitted to the reserved full-screen box without changing
their aspect ratio. The box is fixed, so the caption never moves while a picture loads (rule 6).
A page with no pictures shows one line and still answers B.

VideosScreen: one film per screen, up/down between films. Plays through the first player found
(mpv, then ffplay). While a film plays, the screen's buttons reach the player through app.py's
runner (navigation.md § 13): B stops the film and comes back, A pauses or resumes, left/right seek
10 seconds and L/R a minute - pause and seek are mpv-only, sent as commands over its
--input-ipc-server pipe; any other player answers B alone, and a mpv that starts but fails on the
device restarts the film once in ffplay, so a controllable player is never traded for a working
one. Not found -> the section STILL renders every film's still frame, caption and length, with one
line saying playback is not available here. Button control during playback is UNPROVEN on the
device; the no-player screen remains the honest case.

Shared state it reads (app.py owns it): `library` (a loaded Library, pages are dicts, `data_dir`)
and `page_id` (the page whose media is shown). Optional: `run_external(cmd, on_button=None) -> int`
- if app.py provides it, the player is run through it so SDL can release the display first (Row
Stack does exactly this around a game) and every canonical button pressed while the film plays is
fed back as `on_button(button, proc)`; otherwise subprocess.call is used and the film runs to its
end with no button reaching it.

L/R return "facts" / "videos" (gallery) and "gallery" / "deeper" (videos): the neighbouring parts.
B returns "back", always. Never writes a file. Imports no other screen and no Row Stack module.

    python -X utf8 media.py --selftest
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile

import sdl_path
sdl_path.ensure()
import sdl2
import sdl2.sdlimage as simg

import theme as T

# mpv first: it is the one player that accepts commands while it plays (§ PlayerButtons below),
# so the film can be stopped, paused and seeked. ffplay answers B alone.
PLAYERS = (("mpv", ["--fs", "--really-quiet"]), ("ffplay", ["-fs", "-autoexit", "-loglevel", "quiet"]))
FFPLAY_ARGS = PLAYERS[1][1]
SEEKS = {"left": -10, "right": 10, "l": -60, "r": 60}    # seconds, by canonical button
UNIX_PIPES = hasattr(socket, "AF_UNIX")  # mpv's --input-ipc-server is a Unix socket file
MARGIN = 10
CAPTION_LINES = 3                    # reserved whether the caption needs them or not
NO_PLAYBACK = "Playback is not available on this device."


def _get(state, key, default=None):
    return state.get(key, default) if isinstance(state, dict) else getattr(state, key, default)


def _button(button):
    b = str(button).upper()
    return {"L": "L1", "R": "R1"}.get(b, b)


def find_player(which=shutil.which):
    """[executable, args...] for the first player found (mpv first - it is the controllable one),
    or None."""
    for name, args in PLAYERS:
        path = which(name)
        if path:
            return [path] + args
    return None


def is_mpv(player):
    """True when the player command runs mpv, the one player that accepts commands while it
    plays. ffplay does not, which is why it only ever answers B."""
    return bool(player) and "mpv" in os.path.basename(player[0]).lower()


def _connect_unix(path):
    """Connects to mpv's --input-ipc-server pipe (a plain Unix socket file)."""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.connect(path)
    return sock


def _blocking_call(cmd, on_button=None):
    """The no-app.py runner: no screen to hand over and no button feed - the film simply runs to
    its end. app.py is the only real provider of run_external."""
    return subprocess.call(cmd)


class PlayerButtons(object):
    """The buttons that reach a film while it plays (navigation.md § 13). B stops the film - it
    terminates the player, needs no command pipe and always works. A pauses or resumes,
    left/right seek 10 seconds and L/R a minute; those travel as JSON commands over mpv's
    --input-ipc-server pipe, and with no pipe (any other player) they do nothing. `stopped`
    records a B stop so the player's exit-after-terminate is not read as an error."""

    def __init__(self, path=None, connect=None):
        self.path = path
        self.stopped = False
        self._sock = None
        self._connect = connect if connect is not None else _connect_unix

    def on_button(self, button, proc):
        if button == "b":
            self.stopped = True
            proc.terminate()
        elif button == "a" and self.path:
            self.send(["cycle", "pause"])
            self.send(["show-text", "${pause?Paused:Playing}", "1500"])
        elif button in SEEKS and self.path:
            self.send(["seek", SEEKS[button], "relative"])
            self.send(["show-progress"])       # mpv's own bar: elapsed against total

    def send(self, command):
        """One JSON command to the running mpv. Never raises: a pipe that is not there yet (mpv
        creates it moments after starting) or a player that already died only means this one
        press has no effect; the next press tries the pipe again."""
        if not self._sock:
            try:
                self._sock = self._connect(self.path)
            except OSError:
                return
        try:
            self._sock.sendall(json.dumps({"command": command}).encode("utf-8") + b"\n")
        except OSError:
            self._sock = None

    def close_pipe(self):
        """Closes the command pipe if one was opened. The film is over."""
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


def fit_rect(iw, ih, bx, by, bw, bh):
    """(x, y, w, h): the picture centred in the box and scaled to fit without stretching."""
    if iw <= 0 or ih <= 0:
        return bx, by, 0, 0
    s = min(bw / float(iw), bh / float(ih))
    w, h = max(1, int(iw * s)), max(1, int(ih * s))
    return bx + (bw - w) // 2, by + (bh - h) // 2, w, h


def format_seconds(seconds):
    try:
        s = int(seconds)
    except (TypeError, ValueError):
        return ""
    return "%d:%02d" % (s // 60, s % 60) if s >= 0 else ""


def caption_lines(entry, theme, width):
    """The caption block, wrapped with theme.wrap: the caption, then "year · territory · length",
    then the credit. Cut to CAPTION_LINES so the reserved space is never overrun."""
    meta = " · ".join(str(v) for v in (entry.get("year"), entry.get("territory"),
                                             format_seconds(entry.get("seconds")) if "seconds" in entry else None) if v)
    lines = theme.wrap(entry.get("caption") or "", width, T.SIZE_CAPTION)
    tail = [theme.fit(meta, width, T.SIZE_CAPTION)] if meta else []
    if entry.get("credit"):
        tail.append(theme.fit("Credit: %s" % entry["credit"], width, T.SIZE_CAPTION))
    keep = max(0, CAPTION_LINES - len(tail))
    if len(lines) > keep and keep:
        lines = lines[:keep - 1] + [theme.fit(" ".join(lines[keep - 1:]), width, T.SIZE_CAPTION)]
    return (lines[:keep] + tail)[:CAPTION_LINES]


class _MediaScreen(object):
    key = None                   # "gallery" | "videos"
    neighbours = (None, None)

    def __init__(self):
        self.index = 0
        self._page_id = None
        self._tex = None         # (path, texture, w, h) - only the picture on screen is kept

    def page(self, state):
        lib = _get(state, "library")
        return lib.page(_get(state, "page_id")) if lib else None

    def entries(self, state):
        page = self.page(state) or {}
        items = page.get(self.key) or []
        return [e for e in items if isinstance(e, dict)]

    def sync(self, state):
        """Follows `state`'s page: a different page starts again at its first entry, and the
        current index is clamped to the entries that exist. Returns the entry count."""
        pid = _get(state, "page_id")
        if pid != self._page_id:
            self._page_id, self.index = pid, 0
        n = len(self.entries(state))
        self.index = min(self.index, max(0, n - 1))
        return n

    def show(self, state, index):
        """Opens `state`'s page at entry `index` (clamped to the entries that exist)."""
        self.sync(state)
        self.index = index
        return self.sync(state)

    def media_path(self, state, rel):
        lib = _get(state, "library")
        base = getattr(lib, "data_dir", None) or _get(state, "data_dir") or ""
        return os.path.join(base, *rel.split("/")) if rel else None

    def move(self, delta, n):
        if n:
            self.index = (self.index + delta) % n

    def handle_common(self, b, n):
        if b == "B":
            return "back"
        if b == "L1":
            return self.neighbours[0]
        if b == "R1":
            return self.neighbours[1]
        return None

    # -- the reserved picture box --
    def box(self):
        top = T.HEADER_H + MARGIN
        bottom = T.HEIGHT - T.FOOTER_H - MARGIN - CAPTION_LINES * int(round(T.SIZE_CAPTION * 1.4))
        return MARGIN, top, T.WIDTH - 2 * MARGIN, bottom - top - MARGIN

    def draw_picture(self, theme, path):
        """Draws the picture fitted into box(); returns the drawn rect, or None if it will not load.
        The box is fixed, so nothing else on screen depends on whether this succeeds."""
        bx, by, bw, bh = self.box()
        if not path or not os.path.isfile(path) or not theme.renderer:
            return None
        if not self._tex or self._tex[0] != path:
            self.free()
            tex = simg.IMG_LoadTexture(theme.renderer, path.encode("utf-8"))
            if not tex:
                return None
            w, h = ctypes_size(tex)
            self._tex = (path, tex, w, h)
        _, tex, w, h = self._tex
        rect = fit_rect(w, h, bx, by, bw, bh)
        sdl2.SDL_RenderCopy(theme.renderer, tex, None,
                            sdl2.SDL_Rect(rect[0] + theme.origin_x, rect[1], rect[2], rect[3]))
        return rect

    def draw_caption(self, theme, entry):
        _, by, _, bh = self.box()
        y = by + bh + MARGIN
        x, w = theme.text_x, theme.text_w
        for i, line in enumerate(caption_lines(entry, theme, w)):
            theme.draw_text(line, x, y, T.SIZE_CAPTION, "body" if i == 0 else "dim")
            y += int(round(T.SIZE_CAPTION * 1.4))

    def draw_frame(self, theme, color="rule"):
        bx, by, bw, bh = self.box()
        for r in ((bx, by, bw, 1), (bx, by + bh - 1, bw, 1), (bx, by, 1, bh), (bx + bw - 1, by, 1, bh)):
            theme.fill(*r, color=color)

    def draw_notice(self, theme, text):
        bx, by, bw, bh = self.box()
        lines = theme.wrap(text, bw - 40, T.SIZE_BODY)
        y = by + (bh - len(lines) * theme.line_h()) // 2
        for line in lines:
            theme.draw_text(line, bx + (bw - theme.measure(line, T.SIZE_BODY)) // 2, y, T.SIZE_BODY, "dim")
            y += theme.line_h()

    def free(self):
        if self._tex:
            sdl2.SDL_DestroyTexture(self._tex[1])
            self._tex = None


def ctypes_size(tex):
    import ctypes
    w, h = ctypes.c_int(0), ctypes.c_int(0)
    sdl2.SDL_QueryTexture(tex, None, None, ctypes.byref(w), ctypes.byref(h))
    return w.value, h.value


class GalleryScreen(_MediaScreen):
    key = "gallery"
    neighbours = ("facts", "videos")

    def handle(self, button, state):
        b = _button(button)
        n = self.sync(state)
        if b in ("LEFT", "RIGHT"):
            self.move(-1 if b == "LEFT" else 1, n)
            return None
        return self.handle_common(b, n)

    def draw(self, theme, state):
        n = self.sync(state)
        page = self.page(state) or {}
        theme.fill(0, 0, T.WIDTH, T.HEIGHT, "background")
        theme.draw_header((page.get("title") or "").upper(),
                          "Gallery · %d/%d" % (self.index + 1, n) if n else "Gallery")
        hints = [("B", "back"), ("L/R", "part")]
        if not n:
            self.draw_notice(theme, "No pictures for this page yet.")
        else:
            entry = self.entries(state)[self.index]
            if self.draw_picture(theme, self.media_path(state, entry.get("file"))) is None:
                self.draw_frame(theme)
                self.draw_notice(theme, "Picture not found.")
            self.draw_caption(theme, entry)
        theme.draw_footer(hints)


class VideosScreen(_MediaScreen):
    key = "videos"
    neighbours = ("gallery", "deeper")

    def __init__(self, player=None, which=shutil.which):
        _MediaScreen.__init__(self)
        self.which = which
        self.player = player if player is not None else find_player(which)
        self.last_exit = None

    def still_path(self, state, entry):
        """The explicitly named poster frame, or None so a missing still is visibly honest."""
        return self.media_path(state, entry.get("still")) if entry.get("still") else None

    def show(self, state, index):
        n = _MediaScreen.show(self, state, index)
        autoplay = state.pop("media_autoplay", False) if isinstance(state, dict) else False
        if autoplay and n and self.player:
            self.play(state, self.entries(state)[self.index])
        return n

    def play(self, state, entry):
        """Runs the player on the film and returns when it exits. Never raises: a missing file or
        a failed launch is reported on screen, and the screen stays. While the film plays,
        app.py's runner feeds every canonical button to PlayerButtons (navigation.md § 13)."""
        path = self.media_path(state, entry.get("file"))
        if not self.player or not path or not os.path.isfile(path):
            self.last_exit = "missing"
            return
        runner = _get(state, "run_external") or _blocking_call
        sock_dir = (tempfile.mkdtemp(prefix="encyclopedia-video-")
                    if is_mpv(self.player) and UNIX_PIPES else None)
        attempts, controls, code = [], PlayerButtons(), None
        try:
            attempts = list(self._attempts(path, os.path.join(sock_dir, "cmd") if sock_dir else None))
            for cmd, attempt in attempts:
                controls, code = attempt, runner(cmd, on_button=attempt.on_button)
                if attempt.stopped or code == 0 or not attempt.path:
                    break                         # played, stopped by B, or the last attempt
        except OSError:
            self.last_exit = "failed"
            return
        finally:
            for _, attempt in attempts:
                attempt.close_pipe()
            if sock_dir:
                shutil.rmtree(sock_dir, ignore_errors=True)
        self.last_exit = 0 if controls.stopped else code

    def _attempts(self, path, sock_path):
        """(player command, PlayerButtons) pairs to try in order. The discovered player first;
        when it is mpv, that run carries the command pipe and plain ffplay comes second, so a mpv
        that starts but cannot display on this device never costs the owner the film."""
        if sock_path:
            yield self.player + ["--input-ipc-server=" + sock_path, path], PlayerButtons(sock_path)
            ffplay = (self.which or shutil.which)("ffplay")
            if ffplay:
                yield [ffplay] + FFPLAY_ARGS + [path], PlayerButtons()
            return
        yield self.player + [path], PlayerButtons()

    def handle(self, button, state):
        b = _button(button)
        n = self.sync(state)
        if b in ("UP", "DOWN"):
            self.move(-1 if b == "UP" else 1, n)
            self.last_exit = None
            return None
        if b == "A" and n and self.player:
            self.play(state, self.entries(state)[self.index])
            return None
        return self.handle_common(b, n)

    def status_line(self):
        if not self.player:
            return NO_PLAYBACK
        if self.last_exit == "missing":
            return "This film's file is missing."
        if self.last_exit not in (None, 0):
            return "The player stopped with an error."
        return None

    def draw(self, theme, state):
        n = self.sync(state)
        page = self.page(state) or {}
        theme.fill(0, 0, T.WIDTH, T.HEIGHT, "background")
        theme.draw_header((page.get("title") or "").upper(),
                          "Videos · %d/%d" % (self.index + 1, n) if n else "Videos")
        hints = [("B", "back")]
        if not n:
            self.draw_notice(theme, "No films for this page.")
        else:
            entry = self.entries(state)[self.index]
            if self.draw_picture(theme, self.still_path(state, entry)) is None:
                self.draw_film_placeholder(theme, format_seconds(entry.get("seconds")) or "Film")
            self.draw_caption(theme, entry)
            status = self.status_line()
            if status:
                _, by, _, _ = self.box()
                w = theme.measure(status, T.SIZE_CAPTION)
                theme.fill(0, by, T.WIDTH, int(round(T.SIZE_CAPTION * 1.6)), "surface")
                theme.draw_text(status, (T.WIDTH - w) // 2, by + 3, T.SIZE_CAPTION, "header")
            if self.player:
                hints.insert(0, ("A", "play"))
        hints.append(("L/R", "part"))
        theme.draw_footer(hints)

    def draw_film_placeholder(self, theme, label):
        """A neutral film frame that occupies exactly the same fixed box as a loaded still."""
        bx, by, bw, bh = self.box()
        theme.fill(bx, by, bw, bh, "surface")
        self.draw_frame(theme)
        theme.fill(bx + 18, by + 18, bw - 36, 4, "rule")
        theme.fill(bx + 18, by + bh - 22, bw - 36, 4, "rule")
        self.draw_notice(theme, label)


# ---- selftest ----------------------------------------------------------------------------------

def _selftest():
    import ctypes
    import tempfile
    import types

    # pure maths: fit large or small pictures without changing their shape
    assert fit_rect(310, 200, 10, 50, 620, 300) == (87, 50, 465, 300)
    x, y, w, h = fit_rect(1240, 400, 10, 50, 620, 300)
    assert (w, h) == (620, 200) and x == 10 and y == 100
    assert fit_rect(620, 900, 0, 0, 620, 300)[2:] == (206, 300)
    assert fit_rect(0, 0, 5, 5, 100, 100) == (5, 5, 0, 0)
    assert format_seconds(31) == "0:31" and format_seconds(125) == "2:05" and format_seconds(None) == ""

    # player discovery: mpv before ffplay (mpv is the controllable one), None when neither exists
    both = {"ffplay": "/usr/bin/ffplay", "mpv": "/usr/bin/mpv"}
    assert find_player(both.get)[0] == "/usr/bin/mpv" and "--fs" in find_player(both.get)
    assert find_player({"ffplay": "/usr/bin/ffplay"}.get)[0] == "/usr/bin/ffplay" and "-autoexit" in find_player({"ffplay": "/usr/bin/ffplay"}.get)
    assert find_player(lambda name: None) is None
    assert is_mpv(["/usr/bin/mpv", "--fs"]) and not is_mpv(["/usr/bin/ffplay", "-fs"])
    assert not is_mpv(None) and not is_mpv([])

    # the film's buttons: B stops (always, by terminating the player); A and the seek buttons
    # only reach a player through the command pipe, and a missing pipe costs one press, no more
    class _Proc(object):
        def __init__(self):
            self.terminated = False
        def terminate(self):
            self.terminated = True

    class _FakeSock(object):
        def __init__(self):
            self.sent = []
        def sendall(self, data):
            self.sent.append(data)

    fsock = _FakeSock()
    sent = lambda: [json.loads(s) for s in fsock.sent]
    proc = _Proc()
    buttons = PlayerButtons("/tmp/somewhere/cmd", connect=lambda p: fsock)
    buttons.on_button("a", proc)
    buttons.on_button("right", proc)
    buttons.on_button("l", proc)
    assert sent() == [{"command": ["cycle", "pause"]},
                      {"command": ["show-text", "${pause?Paused:Playing}", "1500"]},
                      {"command": ["seek", 10, "relative"]}, {"command": ["show-progress"]},
                      {"command": ["seek", -60, "relative"]}, {"command": ["show-progress"]}], sent()
    buttons.on_button("b", proc)
    assert buttons.stopped and proc.terminated and len(sent()) == 6    # B needs no pipe
    plain = PlayerButtons()                                            # no pipe: pause/seek are lost
    plain.on_button("a", proc)
    plain.on_button("right", proc)
    plain.on_button("b", proc)
    assert plain.stopped and proc.terminated and len(sent()) == 6
    lost = PlayerButtons("/tmp/somewhere/cmd",
                         connect=lambda p: (_ for _ in ()).throw(OSError("not yet")))
    lost.on_button("right", proc)                                      # pipe not there yet: press lost
    assert not lost.stopped and len(sent()) == 6
    lost._connect = lambda p: fsock                                    # the next press goes through
    lost.on_button("right", proc)
    assert sent()[-2] == {"command": ["seek", 10, "relative"]}
    dead = PlayerButtons("/tmp/somewhere/cmd", connect=lambda p: fsock)
    fsock.sendall = lambda data: (_ for _ in ()).throw(OSError("died"))
    dead.on_button("a", proc)                                          # a dead pipe never raises
    dead.close_pipe()
    dead.close_pipe()                                                  # closing twice is safe
    plain.close_pipe()                                                 # a pipe that never was: safe too

    simg.IMG_Init(simg.IMG_INIT_PNG | simg.IMG_INIT_JPG)
    surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, T.WIDTH, T.HEIGHT, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
    ren = sdl2.SDL_CreateSoftwareRenderer(surf)
    th = T.Theme(ren)
    buf = (ctypes.c_uint8 * (4 * T.WIDTH * T.HEIGHT))()

    def pixel(px, py):
        sdl2.SDL_RenderReadPixels(ren, sdl2.SDL_Rect(0, 0, T.WIDTH, T.HEIGHT), sdl2.SDL_PIXELFORMAT_RGBA32, buf, T.WIDTH * 4)
        i = (py * T.WIDTH + px) * 4
        return tuple(buf[i:i + 3])

    near = lambda a, b: all(abs(p - q) <= 3 for p, q in zip(a, b))

    with tempfile.TemporaryDirectory() as tmp:
        media = os.path.join(tmp, "media", "megadrive")
        os.makedirs(media)
        # a 200x100 solid red picture, and a still for one film
        pic = sdl2.SDL_CreateRGBSurfaceWithFormat(0, 200, 100, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
        sdl2.SDL_FillRect(pic, None, sdl2.SDL_MapRGB(pic.contents.format, 255, 0, 0))
        simg.IMG_SavePNG(pic, os.path.join(media, "ad.png").encode("utf-8"))
        simg.IMG_SavePNG(pic, os.path.join(media, "tv.png").encode("utf-8"))
        sdl2.SDL_FreeSurface(pic)
        open(os.path.join(media, "tv.mp4"), "wb").close()

        long_caption = "An advert that ran in British magazines, in plain words, " * 4
        pages = {
            "megadrive": {"id": "megadrive", "title": "Sega Mega Drive",
                          "gallery": [{"file": "media/megadrive/ad.png", "caption": long_caption, "year": 1990,
                                       "territory": "United Kingdom", "credit": "Sega", "source": "x"},
                                      {"file": "media/megadrive/missing.jpg", "caption": "gone", "credit": "c"}],
                          "videos": [{"file": "media/megadrive/tv.mp4", "still": "media/megadrive/tv.png",
                                      "caption": "TV advert", "year": 1991,
                                      "territory": "Brazil", "seconds": 31, "credit": "Tectoy", "source": "x"},
                                     {"file": "media/megadrive/none.mp4", "caption": "No still", "seconds": 75,
                                      "credit": "c", "source": "s"}]},
            "empty": {"id": "empty", "title": "Nothing Here"},       # no gallery, no videos keys at all
        }
        lib = types.SimpleNamespace(data_dir=tmp, page=pages.get)
        state = types.SimpleNamespace(library=lib, page_id="empty")

        # zero pictures: draws, moves, and B is still back
        g = GalleryScreen()
        g.draw(th, state)
        assert g.handle("RIGHT", state) is None and g.handle("LEFT", state) is None and g.index == 0
        assert g.handle("B", state) == "back"
        assert g.handle("L", state) == "facts" and g.handle("R1", state) == "videos"
        state.page_id = None                       # no page at all: still no crash
        g.draw(th, state)

        # real pictures: enlarged to the reserved box without stretching; caption stays reserved
        state.page_id = "megadrive"
        g.draw(th, state)
        bx, by, bw, bh = g.box()
        rx, ry, rw, rh = fit_rect(200, 100, bx, by, bw, bh)
        assert (rw, rh) == (606, 303), "small picture did not open large while keeping its shape"
        assert near(pixel(rx + 100, ry + 50), (255, 0, 0)), "picture not drawn"
        assert near(pixel(rx - 3, ry + 50), th.colors["background"])
        lines = caption_lines(pages["megadrive"]["gallery"][0], th, th.text_w)
        assert len(lines) == CAPTION_LINES and lines[-1] == "Credit: Sega" and "1990" in lines[-2]
        assert all(th.measure(l, T.SIZE_CAPTION) <= th.text_w for l in lines)
        assert by + bh + MARGIN + CAPTION_LINES * int(round(T.SIZE_CAPTION * 1.4)) <= T.HEIGHT - T.FOOTER_H
        # the caption block starts at the same y whether the picture loads or not (rule 6)
        box_before = g.box()
        g.handle("RIGHT", state)
        assert g.index == 1
        g.draw(th, state)                           # missing file: frame + notice, no crash
        assert g.box() == box_before
        g.handle("RIGHT", state)
        assert g.index == 0                         # wraps
        state.page_id = "empty"
        g.draw(th, state)
        assert g.index == 0 and g._page_id == "empty"
        g.free()

        # videos with NO player: the section renders every film, says so, and A does nothing
        state.page_id = "megadrive"
        calls = []
        state.run_external = lambda cmd, on_button=None: calls.append(cmd) or 0
        v = VideosScreen(which=lambda name: None)
        assert v.player is None and v.status_line() == NO_PLAYBACK
        v.draw(th, state)
        assert near(pixel(rx + 100, ry + 60), (255, 0, 0)), "still frame not drawn"
        assert v.still_path(state, pages["megadrive"]["videos"][0]).endswith("tv.png")
        assert v.handle("A", state) is None and calls == []
        assert v.handle("DOWN", state) is None and v.index == 1
        v.draw(th, state)                           # a film with no still: frame + its length
        assert v.still_path(state, pages["megadrive"]["videos"][1]) is None
        bx, by, bw, bh = v.box()
        assert near(pixel(bx, by + bh - 1), th.colors["rule"]), "film placeholder did not fill its fixed box"
        assert v.handle("B", state) == "back" and v.handle("L1", state) == "gallery" and v.handle("R", state) == "deeper"
        state.page_id = "empty"
        v.draw(th, state)                           # no films key at all

        # videos WITH a player: A runs it through app's runner, B reaches the film, screen stays
        state.page_id = "megadrive"
        films = []

        def fake_runner(cmd, on_button=None):
            films.append((cmd, on_button))
            return 0

        state.run_external = fake_runner
        p = VideosScreen(player=["/usr/bin/ffplay", "-fs", "-autoexit"])
        assert p.handle("A", state) is None
        assert len(films) == 1 and films[0][0][0] == "/usr/bin/ffplay" and films[0][0][-1].endswith("tv.mp4")
        assert callable(films[0][1]) and p.status_line() is None
        p.handle("DOWN", state)
        p.handle("A", state)                        # file missing: never launched, said on screen
        assert len(films) == 1 and p.status_line() == "This film's file is missing."
        p.handle("UP", state)

        def stop_runner(cmd, on_button=None):       # a B stop mid-film is not an error
            on_button("b", _Proc())
            return -15

        state.run_external = stop_runner
        assert p.handle("A", state) is None and p.status_line() is None
        state.run_external = lambda cmd, on_button=None: (_ for _ in ()).throw(OSError("no such file"))
        assert p.handle("A", state) is None and p.status_line() == "The player stopped with an error."
        p.draw(th, state)

        # mpv: the command pipe rides along; a mpv that fails restarts the film in ffplay
        real_pipes = globals()["UNIX_PIPES"]
        globals()["UNIX_PIPES"] = True              # the pipe path must be testable everywhere
        m = VideosScreen(player=["/usr/bin/mpv", "--fs", "--really-quiet"],
                         which={"ffplay": "/usr/bin/ffplay"}.get)
        runs = []

        def mpv_runner(cmd, on_button=None):
            runs.append(cmd)
            return 3 if len(runs) == 1 else 0       # the first attempt (mpv) fails on the device

        state.run_external = mpv_runner
        assert m.handle("A", state) is None
        assert len(runs) == 2 and runs[0][0] == "/usr/bin/mpv" and runs[0][-1].endswith("tv.mp4")
        assert any(a.startswith("--input-ipc-server=") for a in runs[0][1:-1]), runs[0]
        assert runs[1][0] == "/usr/bin/ffplay" and runs[1][-1].endswith("tv.mp4")
        assert m.status_line() is None
        m.handle("A", state)                        # a later play: mpv succeeds first try
        assert len(runs) == 3 and runs[2][0] == "/usr/bin/mpv"

        def sock_dir_of(run):                       # each finished film takes its pipe dir with it
            ipc = [a for a in run[1:-1] if a.startswith("--input-ipc-server=")][0]
            return os.path.dirname(ipc.split("=", 1)[1])

        assert not os.path.isdir(sock_dir_of(runs[0])) and not os.path.isdir(sock_dir_of(runs[2])), \
            "a finished film left its command-pipe directory behind"
        globals()["UNIX_PIPES"] = real_pipes
        m.draw(th, state)
        m.free()

        # A on a reader row asks the existing video screen to play immediately on open.
        auto = {"library": lib, "page_id": "megadrive",
                "run_external": lambda cmd, on_button=None: calls.append(cmd) or 0,
                "media_autoplay": True}
        q = VideosScreen(player=["/usr/bin/ffplay", "-fs", "-autoexit"])
        before = len(calls)
        q.show(auto, 0)
        assert len(calls) == before + 1 and q.index == 0 and "media_autoplay" not in auto
        q.free()
        p.free()
        v.free()

    th.close()
    sdl2.SDL_DestroyRenderer(ren)
    sdl2.SDL_FreeSurface(surf)
    print("media.py selftest OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
