"""One-run device integration probe; no physical window, controller or prefs writes."""
import argparse
import json
import sys
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", required=True)
    parser.add_argument("--live", default="/roms/tools/Encyclopedia")
    args = parser.parse_args()
    sys.path[:0] = [args.code, args.live]
    import app
    import sdl2
    from theme import Theme

    assert sdl2.SDL_Init(0) == 0
    surface = sdl2.SDL_CreateRGBSurfaceWithFormat(
        0, 640, 480, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
    renderer = sdl2.SDL_CreateSoftwareRenderer(surface)
    assert renderer
    book = app.App(args.live + "/data")
    # Staged library.py lives under /tmp; retain the real read-only catalogue source.
    book.library.rowstack_data = args.live + "/../RowStack/data"
    book.prefs._write = lambda: None
    book.renderer = renderer
    book.theme = book.state["theme"] = Theme(renderer)
    try:
        book.start("megadrive")
        reader = book.stack[-1]["screen"]
        reader.go_part(0)
        reader.top, reader.hi = 0, None
        book.draw()
        assert book.library._games is None, "catalogue loaded before link selection"
        assert reader.screen_links(), "test article has no visible links"
        began = time.monotonic()
        book.dispatch("right")
        for _ in range(3):
            book.frame()
        first = time.monotonic() - began
        print(json.dumps({"first_right_seconds": first,
                          "selected": reader.links[reader.hi],
                          "hints": reader.hints()}), flush=True)
        assert first < 0.5, "first right still blocks on catalogue"

        # Only frame(), with no further button event: completion must schedule repaint.
        frames = [0]
        original_draw = book.draw

        def counted_draw():
            frames[0] += 1
            original_draw()

        book.draw = counted_draw
        longest = 0.0
        while time.monotonic() - began < 20:
            started = time.monotonic()
            book.frame()
            longest = max(longest, time.monotonic() - started)
            status, _ = book.library.installed_status("Nintendo")
            if status != "loading":
                # The worker publishes before signaling; give signal a bounded opportunity.
                deadline = time.monotonic() + 1
                while frames[0] < 3 and time.monotonic() < deadline:
                    book.frame()
                    time.sleep(0.01)
                break
            time.sleep(0.016)
        else:
            raise AssertionError("catalogue never completed")
        assert status == "ready", status
        assert frames[0] >= 3, "completion did not repaint without input"
        assert longest < 0.5, "frame blocked during catalogue scan"
        started = time.monotonic()
        book.dispatch("right")
        for _ in range(3):
            book.frame()
        print(json.dumps({"ready_after_seconds": time.monotonic() - began,
                          "completion_frames": frames[0],
                          "longest_pending_frame": longest,
                          "warm_right_seconds": time.monotonic() - started,
                          "game_names": len(book.library._games),
                          "ready_hints": reader.hints()}), flush=True)
        assert not hasattr(book.prefs, "bookmarks")
        assert not hasattr(book.prefs, "add_bookmark")
        assert not any("bookmark" in str(h).lower() for h in reader.hints())
        reader.handle("select", book.state)
        assert not hasattr(book.prefs, "bookmarks")
    finally:
        book.theme.close()
        sdl2.SDL_DestroyRenderer(renderer)
        sdl2.SDL_FreeSurface(surface)
        sdl2.SDL_Quit()


if __name__ == "__main__":
    main()
