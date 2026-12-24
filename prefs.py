"""JSM's remembered choices, `prefs.json` in the app dir (SPEC.md § v2 › Prefs): the R1/R2 collection
presets, the filter, the sort and the last games list. A missing or corrupt file is the defaults;
unknown or mistyped keys fall back per key. Python 3.7, stdlib only.
"""
import json
import os
import shutil
import sys
import tempfile

import albums
import library

FILENAME = "prefs.json"
# The look saved across launches. Kept as a plain string so prefs.py stays importable with no
# PySDL2 (a bare `python3 prefs.py` on the device); ui_theme owns the real default and an unknown
# name falls back there anyway. The six built-in themes were deleted 2026-09-14 — a prefs.json
# still naming one of them is exactly the case set_theme's fallback exists for.
DEFAULT_THEME = "skin"


def _known_theme(name):
    """True when `name` is a theme this build has. ⚠ `ui_theme` is a UI module (it imports sdl2) and
    is therefore imported LAZILY, never at module level: this file must stay importable on a bare
    device run (`python3 prefs.py --selftest`, no PySDL2 on the path - and `settings.py` imports it,
    so a module-level import broke that file's bare run too). With ui_theme out of reach any plain
    string is accepted: every caller that consumes the value has ui_theme loaded, and
    `ui_theme.set_theme()` falls back on an unknown name by itself."""
    if not isinstance(name, str):
        return False
    try:
        import ui_theme
    except ImportError:
        return True
    return name in ui_theme.THEME_NAMES


def defaults(filter_default, sort_default):
    return {"presets": {"R1": None, "R2": None, "L3": None, "R3": None},
            "filter": dict(filter_default),
            "sort": dict(sort_default), "last": None, "theme": DEFAULT_THEME, "coll_icons": {},
            # the Picture show albums that are ON (owner ask 2026-11-28; albums.py)
            "albums": list(albums.DEFAULT_ON),
            # owner ask 2026-12-24: the loading screens on by themselves (None = follow the albums,
            # albums.loading_on_ids) and the seconds the Picture show holds each picture
            "loading": None, "saver_seconds": albums.SAVER_SECONDS_DEFAULT}


def load(app_dir, filter_default, sort_default, sort_keys):
    out = defaults(filter_default, sort_default)
    try:
        with open(os.path.join(app_dir, FILENAME), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return out
    if not isinstance(data, dict):
        return out
    presets = data.get("presets") if isinstance(data.get("presets"), dict) else {}
    # L3/R3 are the stick hotkeys (owner 2026-09-14): their value is "tag:<name>",
    # "collection:<name>" or "favorites", not a bare collection name like R1/R2.
    for button in ("R1", "R2", "L3", "R3"):
        if isinstance(presets.get(button), str):
            out["presets"][button] = presets[button]
    filt = data.get("filter") if isinstance(data.get("filter"), dict) else {}
    for key, default in out["filter"].items():
        # a list-valued field keeps only a saved list: the tag filter was a single string before
        # 2026-09-13, and "any" read as a list of tags would be three one-letter tags
        if key in filt and (not isinstance(default, list) or isinstance(filt[key], list)):
            out["filter"][key] = filt[key]
    sort = data.get("sort") if isinstance(data.get("sort"), dict) else {}
    if sort.get("key") in sort_keys and sort.get("dir") in (1, -1):
        out["sort"] = {"key": sort["key"], "dir": sort["dir"]}
    last = data.get("last")
    if isinstance(last, dict) and isinstance(last.get("list"), str) and isinstance(last.get("cursor"), int):
        out["last"] = {"list": last["list"], "cursor": max(0, last["cursor"])}
    if _known_theme(data.get("theme")):
        out["theme"] = data["theme"]
    # {collection name: icon key} - the picture the owner picked for each custom collection. Kept
    # HERE and not in the collection file: `custom-<name>.cfg` is EmulationStation's, one path per
    # line, and anything else in it is a game EmulationStation cannot find. Values are not checked
    # against the icon list - `rows.collection_tile` falls back on a key this build does not have.
    icons = data.get("coll_icons")
    if isinstance(icons, dict):
        out["coll_icons"] = dict((k, v) for k, v in icons.items()
                                 if isinstance(k, str) and isinstance(v, str))
    if "albums" in data:
        out["albums"] = albums.clean_on(data["albums"])
    out["loading"] = albums.clean_loading(data.get("loading"))
    if "saver_seconds" in data:
        out["saver_seconds"] = albums.clean_seconds(data["saver_seconds"])
    return out


def save(app_dir, prefs):
    library._atomic_write_json(os.path.join(app_dir, FILENAME), prefs)


def _selftest():
    tmp = tempfile.mkdtemp(prefix="jsm-prefs-selftest-")
    try:
        fdef = {"genre": None, "tag": []}
        sdef = {"key": "size", "dir": -1}
        keys = ("name", "size")
        assert load(tmp, fdef, sdef, keys) == defaults(fdef, sdef), "no file: defaults"
        p = defaults(fdef, sdef)
        p["presets"]["R1"] = "Fighting"
        p["filter"]["genre"] = "RPG"
        p["sort"] = {"key": "name", "dir": 1}
        p["last"] = {"list": "snes", "cursor": 7}
        save(tmp, p)
        got = load(tmp, fdef, sdef, keys)
        assert got == p, got
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"presets": {"R1": 5}, "filter": {"bogus": 1}, "sort": {"key": "x", "dir": 1}, "last": {"list": "x"}}')
        got = load(tmp, fdef, sdef, keys)
        assert got == defaults(fdef, sdef), got
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"filter": {"tag": "any", "genre": "RPG"}}')
        got = load(tmp, fdef, sdef, keys)
        assert got["filter"] == {"genre": "RPG", "tag": []}, "an old string tag filter is dropped, not split"
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write("{corrupt")
        assert load(tmp, fdef, sdef, keys) == defaults(fdef, sdef)

        p = defaults(fdef, sdef)
        p["coll_icons"] = {"Party": "dice"}
        save(tmp, p)
        assert load(tmp, fdef, sdef, keys)["coll_icons"] == {"Party": "dice"}, "icons round-trip"
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"coll_icons": {"Party": 7, "Kids": "moon"}}')
        assert load(tmp, fdef, sdef, keys)["coll_icons"] == {"Kids": "moon"}, "a bad value is dropped"
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"coll_icons": "moon"}')
        assert load(tmp, fdef, sdef, keys)["coll_icons"] == {}, "a non-dict falls back per key"

        assert defaults(fdef, sdef)["theme"] == DEFAULT_THEME, "default falls back per key like the rest"
        p = defaults(fdef, sdef)
        p["theme"] = "neon"
        save(tmp, p)
        assert load(tmp, fdef, sdef, keys)["theme"] == "neon", "round-trips a known theme"
        try:
            import ui_theme  # the PC / the app's path; absent on a bare device run (no PySDL2)
        except ImportError:
            ui_theme = None
        if ui_theme is not None:
            assert DEFAULT_THEME == ui_theme.DEFAULT_THEME, "one default theme, named in both files"
            with open(os.path.join(tmp, FILENAME), "w") as f:
                f.write('{"theme": "disco"}')
            assert load(tmp, fdef, sdef, keys)["theme"] == DEFAULT_THEME, "an unknown theme falls back"
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"theme": 7}')
        assert load(tmp, fdef, sdef, keys)["theme"] == DEFAULT_THEME, "a non-string theme falls back"
        assert defaults(fdef, sdef)["albums"] == ["Standard"], "albums default: Standard on"
        p = defaults(fdef, sdef)
        p["albums"] = ["Mario", "Standard"]
        save(tmp, p)
        assert load(tmp, fdef, sdef, keys)["albums"] == ["Mario", "Standard"], "albums round-trip"
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"albums": "Mario"}')
        assert load(tmp, fdef, sdef, keys)["albums"] == ["Standard"], "a non-list falls back"
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"albums": []}')
        assert load(tmp, fdef, sdef, keys)["albums"] == [], "every album off is kept: the show falls back on its own"
        got = load(tmp, fdef, sdef, keys)
        assert got["loading"] is None and got["saver_seconds"] == 10, "absent: follow the albums, 10 s"
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"loading": ["Standard/ayutan-play"], "saver_seconds": 3}')
        got = load(tmp, fdef, sdef, keys)
        assert got["loading"] == ["Standard/ayutan-play"] and got["saver_seconds"] == 3, got
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write('{"loading": [], "saver_seconds": 1}')
        got = load(tmp, fdef, sdef, keys)
        assert got["loading"] == [] and got["saver_seconds"] == 10, "every screen off is kept; under 2 s falls back"
    finally:
        shutil.rmtree(tmp)
    print("prefs selftest OK")
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 prefs.py --selftest")
