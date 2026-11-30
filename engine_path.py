"""engine_path.py - where the game-library engine (its `core/` folder) is, for every program here.

Row Stack imports the tool's engine files (`from core import deletefs`). One lookup, in this order:
  1. `core/` beside the program - the console (the deploy tarball ships it as tools/RowStack/core/);
  2. the environment variable GAME_LIBRARY_HOME - the folder that HOLDS `core/` (make_deploy appends `core`);
  3. the game-library tool in the installation, `../../.rbtv/mirror/tech/gaming/capabilities/tools/game-library`
     from this repository (workbench/rowstack).
Python 3.7, stdlib only (it is deployed to the console).

    python3 engine_path.py            print the engine folder (the one that holds core/)
    python3 engine_path.py --selftest
"""
import os
import shutil
import sys
import tempfile

ENV = "GAME_LIBRARY_HOME"
TOOL = ("..", "..", ".rbtv", "mirror", "tech", "gaming", "capabilities", "tools", "game-library")


def engine_home(here=None, env=None):
    """The folder that holds the engine's `core/`. `here` and `env` are for the selftest."""
    here = here or os.path.dirname(os.path.abspath(__file__))
    env = os.environ if env is None else env
    if os.path.isdir(os.path.join(here, "core")):
        return here
    named = env.get(ENV)
    if named:
        if not os.path.isdir(os.path.join(named, "core")):
            raise RuntimeError("%s=%s holds no core/ folder" % (ENV, named))
        return named
    return os.path.normpath(os.path.join(here, *TOOL))


def add_to_path():
    """Puts engine_home() first on sys.path, so `from core import ...` finds the engine; returns it."""
    home = engine_home()
    if home not in sys.path:
        sys.path.insert(0, home)
    return home


def _check():
    """The three cases of the lookup, in scratch folders."""
    scratch = tempfile.mkdtemp(prefix="engine-path-selftest-")
    try:
        prog = os.path.join(scratch, "prog")
        os.makedirs(os.path.join(prog, "core"))
        assert engine_home(here=prog, env={}) == prog, "core/ beside the program wins"
        assert engine_home(here=prog, env={ENV: "/elsewhere"}) == prog, "core/ beside beats the variable"
        bare = os.path.join(scratch, "bare")
        os.makedirs(bare)
        home = os.path.join(scratch, "home")
        os.makedirs(os.path.join(home, "core"))
        assert engine_home(here=bare, env={ENV: home}) == home, "the variable names the folder that holds core/"
        try:
            engine_home(here=bare, env={ENV: bare})
        except RuntimeError as err:
            assert ENV in str(err), err
        else:
            raise AssertionError("a variable naming a folder without core/ must fail, not fall through")
        want = os.path.normpath(os.path.join(bare, *TOOL))
        assert engine_home(here=bare, env={}) == want, "no variable: the tool in the installation"
        assert engine_home(here=bare, env={ENV: ""}) == want, "an empty variable is no variable"
        print("engine_path selftest OK")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _check()
    else:
        print(engine_home())
