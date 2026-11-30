"""Picture albums for the Picture show (owner ask 2026-11-28, projects/game-christmas).

An album is a folder of pixel-art PNG pictures. "Standard" is the set that ships with the program
(`assets/splash/`, the 200 pictures). Every other album is a folder under `<data dir>/albums/` -
on the console `/roms/tools/RowStack/data/albums/<name>/` - created from the PC by copying a folder
of PNGs there. The data folder is the one a deploy never ships into or deletes (SPEC.md
§ Deploying), so a deploy cannot touch an album. `prefs.json` key `albums` lists the albums that are
ON; Select's Picture show draws a random picture from all of them, and falls back to Standard
when none of the ones named still exists, so the show is never empty.

An album also houses LOADING SCREENS (owner ask 2026-11-28, same day): the files in its `loading/`
subfolder (`<album>/loading/`; Standard's is `assets/splash/loading/`). THE KIND RULE, read from the
file's own header: a `.gif` or `.png` of EXACTLY 640x480 is a FULL-SCREEN loading screen; any other
size is an ICON that drifts over the screen behind it. Each time a loading screen starts, one is
picked at random from the loading screens of every album that is ON. THE RACE (the built-in loading
screen) is the FALLBACK only: it shows when no album that is on has a loading screen, so the screen is
never blank (owner ruling 2026-11-28, option b: album screens always replace THE RACE, and Standard
can stay on for its pictures without putting THE RACE back into the draw).

A loading screen may also be a FOLDER in `loading/` holding PNG frames and `sequence.json`
(`{"size": [w, h], "loop": true, "sequence": [{"frame": "01.png", "ms": 1200}, ...]}`, a frame may
repeat): the animation for an SDL_image too old for GIFs (ONCA's 2.0.4). Same kind rule, read from
the FIRST frame's header. A folder whose sequence.json is missing or invalid, or names a frame that
is not a PNG in the folder, is left out (`read_sequence`).

Python 3.7, stdlib only (importable on a bare device run: `python3 albums.py --selftest`).
"""
import json
import os
import shutil
import sys
import tempfile

STANDARD = "Standard"
DEFAULT_ON = [STANDARD]
FOLDER = "albums"
LOADING = "loading"                       # the loading-screen subfolder of an album
FULL_SCREEN = (640, 480)                  # this exact size = full screen; any other = an icon
RACE = {"path": None, "kind": "race"}     # Standard's built-in loading screen (ui_theme.loading_blits)


def _pngs(path):
    try:
        return sorted(n for n in os.listdir(path)
                      if n.lower().endswith(".png") and os.path.isfile(os.path.join(path, n)))
    except OSError:
        return []


def image_size(path):
    """(width, height) from a GIF's or PNG's header, None for anything else or unreadable. The
    header is enough: the kind rule needs only the size, and this runs without SDL."""
    try:
        with open(path, "rb") as fh:
            h = fh.read(24)
    except OSError:
        return None
    if h[:6] in (b"GIF87a", b"GIF89a") and len(h) >= 10:
        return int.from_bytes(h[6:8], "little"), int.from_bytes(h[8:10], "little")
    if h[:8] == b"\x89PNG\r\n\x1a\n" and len(h) == 24:
        return int.from_bytes(h[16:20], "big"), int.from_bytes(h[20:24], "big")
    return None


def read_sequence(folder):
    """A PNG-sequence loading screen: {"steps": [(frame path, ms)], "loop": bool}, or None when
    `sequence.json` is missing or invalid or names a frame that is not a PNG in this folder. A frame
    name is a bare file name (no folder part), so it can never point outside the folder."""
    try:
        with open(os.path.join(folder, "sequence.json"), "rb") as fh:
            data = json.loads(fh.read().decode("utf-8"))
        steps = []
        for st in data["sequence"]:
            name, ms = st["frame"], st["ms"]
            if (not isinstance(name, str) or os.path.basename(name) != name or name in ("", ".", "..")
                    or not isinstance(ms, int) or isinstance(ms, bool) or ms <= 0):
                return None
            path = os.path.join(folder, name)
            if not _is_png(path):          # also: missing, a folder, or not a PNG inside
                return None
            steps.append((path, ms))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if not steps:
        return None
    return {"steps": steps, "loop": data.get("loop", True) is not False}


def _is_png(path):
    try:
        with open(path, "rb") as fh:
            return fh.read(8) == b"\x89PNG\r\n\x1a\n" and image_size(path) is not None
    except OSError:
        return False


def _loading(album_dir):
    """[{"path", "kind"}] of the album's `loading/` folder, by name: "full" or "icon" (the kind
    rule above). A file whose header is not a GIF or PNG is left out, and so is a folder that is
    not a valid PNG sequence (`read_sequence`; its kind comes from its first frame)."""
    d = os.path.join(album_dir, LOADING)
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    out = []
    for n in names:
        full = os.path.join(d, n)
        if os.path.isdir(full):
            seq = read_sequence(full)
            size = image_size(seq["steps"][0][0]) if seq else None
        elif n.lower().endswith((".gif", ".png")):
            size = image_size(full)
        else:
            size = None
        if size:
            out.append({"path": os.path.join(d, n), "kind": "full" if size == FULL_SCREEN else "icon"})
    return out


def list_albums(app_dir, standard_dir):
    """[{"name", "dir", "pictures": [file names], "loading": [{"path", "kind"}]}], Standard first,
    then the other albums by name. An album folder with neither a PNG nor a loading screen in it
    is left out: there is nothing to show or browse."""
    out = [{"name": STANDARD, "dir": standard_dir, "pictures": _pngs(standard_dir),
            "loading": _loading(standard_dir)}]
    root = os.path.join(app_dir, FOLDER)
    try:
        names = sorted((n for n in os.listdir(root) if os.path.isdir(os.path.join(root, n))),
                       key=str.lower)
    except OSError:
        names = []
    for name in names:
        if name.lower() == STANDARD.lower():
            continue          # the shipped set owns the name; a folder called that is ignored
        pics, load = _pngs(os.path.join(root, name)), _loading(os.path.join(root, name))
        if pics or load:
            out.append({"name": name, "dir": os.path.join(root, name), "pictures": pics, "loading": load})
    return out


def clean_on(value):
    """The saved `albums` pref, checked: a list of strings, duplicates dropped, order kept.
    Anything else is the default."""
    if not isinstance(value, list):
        return list(DEFAULT_ON)
    seen, out = set(), []
    for v in value:
        if isinstance(v, str) and v not in seen:
            seen.add(v)
            out.append(v)
    return out


def pool(albums, on):
    """Full paths of every picture in the albums that are ON. Falls back to Standard when none of
    them exists or has a picture, so turning every album off never blanks the show."""
    chosen = [a for a in albums if a["name"] in set(on) and a["pictures"]]
    if not chosen:
        chosen = [a for a in albums if a["name"] == STANDARD and a["pictures"]]
    return [os.path.join(a["dir"], p) for a in chosen for p in a["pictures"]]


def loading_pool(albums, on):
    """Every loading screen of the albums that are ON; [RACE] when that is none, so a loading
    screen always has something to draw. The caller picks one at random each time one starts."""
    return [e for a in albums if a["name"] in set(on) for e in a["loading"]] or [RACE]


def toggle(on, name):
    """The `on` list with `name` switched. A new list; the caller saves it."""
    return [n for n in on if n != name] if name in on else list(on) + [name]


def _selftest():
    tmp = tempfile.mkdtemp(prefix="rowstack-albums-")
    try:
        std = os.path.join(tmp, "assets", "splash")
        os.makedirs(std)
        for n in ("b.png", "a.png", "notes.txt"):
            open(os.path.join(std, n), "w").close()
        assert list_albums(tmp, std) == [{"name": STANDARD, "dir": std, "pictures": ["a.png", "b.png"],
                                          "loading": []}], \
            "no albums folder: Standard alone, PNGs only, sorted"
        for album, files in (("Mario", ["m1.png", "m2.PNG"]), ("empty", []), ("standard", ["x.png"]),
                             ("zelda", ["z.png"])):
            d = os.path.join(tmp, FOLDER, album)
            os.makedirs(d)
            for f in files:
                open(os.path.join(d, f), "w").close()
        got = list_albums(tmp, std)
        assert [a["name"] for a in got] == [STANDARD, "Mario", "zelda"], \
            "Standard first, then by name; an empty folder and one named like Standard are left out: %r" % got
        assert got[1]["pictures"] == ["m1.png", "m2.PNG"], "any case of .png counts"
        assert len(pool(got, ["Standard"])) == 2
        assert sorted(os.path.basename(p) for p in pool(got, ["Mario", "zelda"])) == ["m1.png", "m2.PNG", "z.png"], \
            "several albums at once"
        assert len(pool(got, [])) == 2 and len(pool(got, ["Gone"])) == 2, "nothing on: Standard, never empty"
        assert clean_on("Mario") == DEFAULT_ON and clean_on(None) == DEFAULT_ON, "not a list: default"
        assert clean_on(["Mario", 7, "Mario", "zelda"]) == ["Mario", "zelda"], "bad and repeated entries dropped"
        assert toggle(["Standard"], "Mario") == ["Standard", "Mario"]
        assert toggle(["Standard", "Mario"], "Standard") == ["Mario"]
        assert pool(list_albums(tmp, os.path.join(tmp, "nowhere")), []) == [], \
            "no Standard pictures and nothing on: an empty pool (the caller keeps its wordmark)"

        # loading screens: <album>/loading/, the kind read from the header's size
        def gif(path, w, h):
            with open(path, "wb") as fh:
                fh.write(b"GIF89a" + w.to_bytes(2, "little") + h.to_bytes(2, "little") + b"\0" * 14)

        def png(path, w, h):
            with open(path, "wb") as fh:
                fh.write(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + w.to_bytes(4, "big") + h.to_bytes(4, "big"))

        ml, ol = os.path.join(tmp, FOLDER, "Mario", LOADING), os.path.join(tmp, FOLDER, "Only", LOADING)
        os.makedirs(ml)
        os.makedirs(ol)
        gif(os.path.join(ml, "full.gif"), 640, 480)
        gif(os.path.join(ml, "coin.GIF"), 64, 64)
        png(os.path.join(ml, "star.png"), 32, 48)
        png(os.path.join(ml, "big.png"), 640, 480)
        open(os.path.join(ml, "fake.gif"), "w").close()          # not a GIF inside: left out
        open(os.path.join(ml, "notes.txt"), "w").close()
        gif(os.path.join(ol, "spin.gif"), 640, 479)               # one pixel off: an icon
        assert image_size(os.path.join(ml, "full.gif")) == (640, 480)
        assert image_size(os.path.join(ml, "star.png")) == (32, 48)
        assert image_size(os.path.join(ml, "fake.gif")) is None
        got = list_albums(tmp, std)
        by = {a["name"]: a for a in got}
        assert [a["name"] for a in got] == [STANDARD, "Mario", "Only", "zelda"], \
            "an album with loading screens and no pictures is listed: %r" % [a["name"] for a in got]
        assert [(os.path.basename(e["path"]), e["kind"]) for e in by["Mario"]["loading"]] == \
            [("big.png", "full"), ("coin.GIF", "icon"), ("full.gif", "full"), ("star.png", "icon")], \
            "640x480 = full screen, any other size = icon; non-images and broken headers left out"
        assert by["Mario"]["pictures"] == ["m1.png", "m2.PNG"], "loading/ holds no pictures of the show"
        assert by["Only"]["pictures"] == [] and by["Only"]["loading"][0]["kind"] == "icon"
        assert by[STANDARD]["loading"] == [] and by["zelda"]["loading"] == []
        assert loading_pool(got, ["Standard"]) == [RACE], "Standard alone: THE RACE, as before"
        assert loading_pool(got, []) == [RACE] and loading_pool(got, ["zelda"]) == [RACE], \
            "no loading screen in the albums that are on: THE RACE, never blank"
        assert len(loading_pool(got, ["Mario", "Only"])) == 5, "several albums pool together"
        both = loading_pool(got, ["Standard", "Only"])
        assert RACE not in both and len(both) == 1, \
            "THE RACE is the fallback only (owner, option b): Standard on does not add it to the draw"
        assert pool(got, ["Only"]) == pool(got, ["Standard"]), \
            "an album with only loading screens gives the Picture show nothing: Standard"

        # PNG-sequence folders (2026-11-28, for SDL_image < 2.6): loading/<name>/{frames, sequence.json}
        import json as _j

        def seq(name, frames, spec, album="Seq"):
            d = os.path.join(tmp, FOLDER, album, LOADING, name)
            os.makedirs(d)
            for f, (w, h) in frames.items():
                png(os.path.join(d, f), w, h)
            if spec is not None:
                with open(os.path.join(d, "sequence.json"), "w") as fh:
                    fh.write(spec if isinstance(spec, str) else _j.dumps(spec))
            return d

        good = seq("park", {"01.png": (640, 480), "02.png": (640, 480), "03.png": (640, 480)},
                   {"size": [640, 480], "loop": True, "sequence": [
                       {"frame": "01.png", "ms": 1200}, {"frame": "02.png", "ms": 700},
                       {"frame": "01.png", "ms": 1200}, {"frame": "03.png", "ms": 200}]})
        seq("coin", {"a.png": (32, 32)}, {"loop": False, "sequence": [{"frame": "a.png", "ms": 100}]})
        seq("badjson", {"01.png": (640, 480)}, "{not json")
        seq("nojson", {"01.png": (640, 480)}, None)
        seq("missing", {"01.png": (640, 480)}, {"sequence": [{"frame": "01.png", "ms": 100},
                                                             {"frame": "02.png", "ms": 100}]})
        seq("escape", {"01.png": (640, 480)}, {"sequence": [{"frame": "../01.png", "ms": 100}]})
        seq("zero", {"01.png": (640, 480)}, {"sequence": [{"frame": "01.png", "ms": 0}]})
        seq("empty", {"01.png": (640, 480)}, {"sequence": []})
        gif(os.path.join(tmp, FOLDER, "Seq", LOADING, "park.gif"), 640, 480)   # x.gif and x/: two screens
        s = read_sequence(good)
        assert [(os.path.basename(p), ms) for p, ms in s["steps"]] == \
            [("01.png", 1200), ("02.png", 700), ("01.png", 1200), ("03.png", 200)] and s["loop"], \
            "a valid sequence, a repeated frame kept in place"
        got = {a["name"]: a for a in list_albums(tmp, std)}["Seq"]["loading"]
        assert [(os.path.basename(e["path"]), e["kind"]) for e in got] == \
            [("coin", "icon"), ("park", "full"), ("park.gif", "full")], \
            "invalid json, no json, a missing frame, a path out, ms 0 and an empty sequence are skipped: %r" % got
        assert read_sequence(os.path.join(tmp, FOLDER, "Seq", LOADING, "coin"))["loop"] is False
    finally:
        shutil.rmtree(tmp)
    print("albums selftest OK")
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 albums.py --selftest")
