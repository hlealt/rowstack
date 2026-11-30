"""Time one frame of each screen, per skin - the performance gate for any drawing change.

    python bench.py [skin ...]          # ROWSTACK_FIXTURE=<dir with roms/ and data/>

The PC is roughly ten times faster than the handheld, so the RELATIVE number is what
matters: keep the Consoles row near a millisecond. On 2026-09-14 a per-row drawing loop
took it to 23.8 ms for the plainest skin and 113 ms for Neon, and the owner could not use
the app (`DESIGN.md` section 5). Build a fixture with the recipe in `SKINS.md` section 5.3.
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.environ.get("ROWSTACK_FIXTURE") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
os.environ["JSM_WINDOW"] = "1"

import settings                                    # noqa: E402
settings.battery = lambda: (50, False)
import app as appmod                               # noqa: E402
import ui_theme                                    # noqa: E402


def bench(theme, frames=40):
    a = appmod.App(os.path.join(SCRATCH, "roms"), os.path.join(SCRATCH, "data"),
                   asset_dir=ROOT)
    a.theme = theme
    a.init_sdl()
    try:
        a.load()
        a.enter_rows()
        a.draw()                                   # warm the text cache
        out = {}
        for name, keys in (("rows", []), ("games", ["UP", "RIGHT", "RIGHT", "A"]), ("menu", ["START"])):
            for k in keys:
                a.handle(k)
            a.draw()
            t0 = time.time()
            for _ in range(frames):
                a.draw()
            out[name] = (time.time() - t0) / frames * 1000.0
            while a.state["stack"]:
                a.go_back()
            a.enter_rows()
        return out
    finally:
        a.quit_sdl()


if __name__ == "__main__":
    themes = sys.argv[1:] or ["skin", "jade", "neon", "phosphor"]
    for t in themes:
        r = bench(t)
        print("%-10s rows %6.2f ms   games %6.2f ms   menu %6.2f ms"
              % (t, r["rows"], r["games"], r["menu"]))
