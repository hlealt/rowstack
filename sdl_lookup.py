"""sdl_lookup.py - a fast library lookup for the process's PySDL2 import (2026-12-24; design: the
boot-speed Issue's `build/design.md`, part B).

`app.py` imports PySDL2 inside `fast_sdl_lookup()`. It must run before the first `import sdl2` of the
process (`ui_theme` and the other screens import it at their top, after `app.py`'s), and this file
never imports `sdl2` at import time. Stdlib only, Python 3.7.

    python3 sdl_lookup.py --selftest
    (on the console: PYTHONPATH=/roms/tools/PortMaster/exlibs python3 sdl_lookup.py --selftest, since
    its last check imports PySDL2, which app.py finds in PortMaster's folder)
"""
import contextlib
import ctypes
import ctypes.util
import os
import sys

# PySDL2's loader (`sdl2/dll.py`, `_findlib`) calls `ctypes.util.find_library` for every SDL name and
# its debug `d` variant - 14 calls for the three libraries, 0.1 to 0.19 s each on the console, about
# 1.5 s of every start (measured 24 Dec 2026). While the three imports run, those names answer at once
# with the library's standard name when it loads by that name; anything else gets the original search.
SDL_SONAMES = (("SDL2", "libSDL2-2.0.so.0"), ("SDL2_image", "libSDL2_image-2.0.so.0"),
               ("SDL2_ttf", "libSDL2_ttf-2.0.so.0"))


def _sdl_from_system(env=os.environ, find_spec=None):
    """True when PySDL2's loader takes SDL from the system search, so loading a library by its
    standard name loads the file the loader would: PYSDL2_DLL_PATH is "system", or names folders with
    no `libSDL2` file in them, or is unset with no pysdl2-dll package to set it."""
    path = env.get("PYSDL2_DLL_PATH")
    if not path:
        import importlib.util
        return (find_spec or importlib.util.find_spec)("sdl2dll") is None
    if path.lower() == "system":
        return True
    for folder in path.split(os.pathsep):
        try:
            if any(n.startswith("libSDL2") for n in os.listdir(folder)):
                return False
        except OSError:
            pass
    return True


def _sdl_find_library(original, loadable):
    """`find_library` for the loader: a loadable library's own name -> its standard name, the loader's
    other names for it (`SDL2-2.0`, `SDL2d`, ...) -> None at once; every other name -> `original`."""
    def find_library(name):
        if isinstance(name, str):
            for base, soname in loadable:
                if name == base:
                    return soname
                if name.startswith((base + "-", base + "d")):
                    return None
        return original(name)
    return find_library


@contextlib.contextmanager
def fast_sdl_lookup(util=ctypes.util, load=ctypes.CDLL, modules=sys.modules, env=os.environ):
    """The fast answer around the PySDL2 imports, and the original `find_library` back afterwards in
    `util` and in every `sdl2` module that took a reference to the fast one. Never raises: when
    anything here fails, the imports run exactly as before."""
    original, fast = getattr(util, "find_library", None), None
    try:
        if original is not None and _sdl_from_system(env):
            loadable = []
            for base, soname in SDL_SONAMES:
                try:
                    load(soname)
                    loadable.append((base, soname))
                except Exception:
                    pass
            if loadable:
                fast = _sdl_find_library(original, loadable)
                util.find_library = fast
    except Exception:
        fast = None
    try:
        yield
    finally:
        if fast is not None:
            try:
                util.find_library = original
                for name, mod in list(modules.items()):
                    if name.split(".")[0] == "sdl2" and getattr(mod, "find_library", None) is fast:
                        mod.find_library = original
            except Exception:
                pass


# ---- selftest ---------------------------------------------------------------------------------

def _no_library(soname):
    """A loader for which no library loads."""
    raise OSError("not found: %s" % (soname,))


def _selftest():
    """While PySDL2 imports, its loader's `find_library` calls for the SDL names answer at once when the
    library loads by its standard name; any other name, and an SDL library that does not load so, get
    the original search; the original is back afterwards, in ctypes.util and in the loader's module;
    nothing here raises."""
    import shutil
    import tempfile
    import types
    asked, loaded = [], []

    def original(name):
        asked.append(name)
        return "orig:%s" % (name,)

    util, dll_mod = types.SimpleNamespace(find_library=original), types.SimpleNamespace()
    system = {"PYSDL2_DLL_PATH": "system"}
    with fast_sdl_lookup(util, loaded.append, {"sdl2.dll": dll_mod, "os": os}, system):
        dll_mod.find_library = util.find_library        # what the loader's `from ctypes.util import` does
        fast = util.find_library
        assert [fast(n) for n in ("SDL2", "SDL2-2.0", "SDL2-2.0.0", "SDL2d", "SDL2-2.0d", "SDL2-2.0.0d")] == \
            ["libSDL2-2.0.so.0"] + [None] * 5, "SDL2: its standard name, and nothing for the other names"
        assert [fast(n) for n in ("SDL2_image", "SDL2_image-2.0", "SDL2_imaged", "SDL2_image-2.0d")] == \
            ["libSDL2_image-2.0.so.0", None, None, None]
        assert [fast(n) for n in ("SDL2_ttf", "SDL2_ttf-2.0", "SDL2_ttfd", "SDL2_ttf-2.0d")] == \
            ["libSDL2_ttf-2.0.so.0", None, None, None]
        assert asked == [], ("no system search for an SDL name", asked)
        assert fast("SDL2_mixer") == "orig:SDL2_mixer" and fast("c") == "orig:c" and fast(None) == "orig:None", \
            "every other name: the original search"
    assert util.find_library is original and dll_mod.find_library is original, "the original is back, everywhere"
    assert loaded == [soname for _b, soname in SDL_SONAMES], loaded

    def no_ttf(soname):
        if "ttf" in soname:
            raise OSError("not found")
    asked[:] = []
    with fast_sdl_lookup(util, no_ttf, {}, system):
        assert util.find_library("SDL2") == "libSDL2-2.0.so.0"
        assert util.find_library("SDL2_ttf") == "orig:SDL2_ttf" and util.find_library("SDL2_ttf-2.0d") == "orig:SDL2_ttf-2.0d", \
            "a library that does not load by its standard name: the original search, for each of its names"
    assert asked == ["SDL2_ttf", "SDL2_ttf-2.0d"] and util.find_library is original
    with fast_sdl_lookup(util, _no_library, {}, system):
        assert util.find_library is original, "none loads: the original function itself"

    # PySDL2 will take a library from PYSDL2_DLL_PATH first: no preloading of the system's then
    tmp = tempfile.mkdtemp(prefix="rowstack-sdl-path-")
    try:
        assert _sdl_from_system({"PYSDL2_DLL_PATH": tmp}), "a folder with no SDL: the system search"
        open(os.path.join(tmp, "libSDL2_ttf-2.0.so.0"), "w").close()
        assert not _sdl_from_system({"PYSDL2_DLL_PATH": os.pathsep.join(["/nowhere", tmp])})
        with fast_sdl_lookup(util, loaded.append, {}, {"PYSDL2_DLL_PATH": tmp}):
            assert util.find_library is original, "SDL on the loader's own path: nothing changed"
    finally:
        shutil.rmtree(tmp)
    assert _sdl_from_system({}, lambda name: None) and not _sdl_from_system({}, lambda name: object()), \
        "no path set: the system search, unless the pysdl2-dll package will set one"

    # never raises: an odd error from the loader, no find_library at all, an object that refuses it
    with fast_sdl_lookup(util, lambda soname: 1 / 0, {}, system):
        assert util.find_library is original
    with fast_sdl_lookup(types.SimpleNamespace(), loaded.append, {}, system):
        pass

    class _Frozen(object):
        find_library = staticmethod(original)

        def __setattr__(self, key, value):
            raise TypeError("frozen")
    with fast_sdl_lookup(_Frozen(), loaded.append, {}, system):
        pass
    try:
        with fast_sdl_lookup(util, loaded.append, {}, system):
            raise ImportError("no sdl2 here")
    except ImportError:
        pass
    else:
        raise AssertionError("the import's own error still reaches the caller")
    assert util.find_library is original, "and the original is back after it"

    # the real one: after the process's import of PySDL2 through the shim (app.py's, or here when this
    # file runs alone), no shim is left anywhere
    if "sdl2" not in sys.modules:
        with fast_sdl_lookup():
            import sdl2  # noqa: F401
    import ctypes.util as real_util
    assert real_util.find_library.__module__ == "ctypes.util", real_util.find_library
    assert getattr(sys.modules.get("sdl2.dll"), "find_library", real_util.find_library) is real_util.find_library
    print("sdl_lookup selftest OK")
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 sdl_lookup.py --selftest")
