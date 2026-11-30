"""Reading state on disk: per-page reading position and recent history.

Every change is written at once, atomically (temp file, fsync, os.replace), because the console
loses power abruptly. A missing, corrupt or wrongly-shaped prefs file degrades to empty - it is
never a crash. Must never write anywhere but its own prefs file.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PREFS_PATH = os.path.join(HERE, "data", "prefs.json")
HISTORY_MAX = 50


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


class Prefs:
    def __init__(self, path=PREFS_PATH):
        self.path = path
        self.write_error, self._error_told = None, False
        self._positions, self._history = self._read()

    def _read(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}, []
        if not isinstance(data, dict):
            return {}, []
        # each field is cleaned on its own: one bad entry never costs the others
        pos = data.get("positions")
        positions = {k: (v[0], v[1]) for k, v in (pos.items() if isinstance(pos, dict) else ())
                     if isinstance(k, str) and isinstance(v, list) and len(v) == 2
                     and _int(v[0]) and _int(v[1])}
        hist = data.get("history")
        history = [h for h in (hist if isinstance(hist, list) else ()) if isinstance(h, str)]
        return positions, list(dict.fromkeys(history))[:HISTORY_MAX]

    def _write(self):
        """Never raises. Card 1 is full: a failed write (no space, read-only card) keeps the state
        in memory, leaves the existing file untouched, removes its half-written temp file, and sets
        `write_error` - reported ONCE by `take_write_error` so the reader can say its place is not
        being saved. The next successful write clears it and saves everything held in memory."""
        data = {"version": 1,
                "positions": {k: list(v) for k, v in self._positions.items()},
                "history": self._history}
        tmp = self.path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            if self.write_error is None:
                self.write_error, self._error_told = str(e), False
                sys.stderr.write("prefs: cannot save reading state to %s: %s\n" % (self.path, e))
            return
        self.write_error = None

    def take_write_error(self):
        """The write failure message the first time it is asked for, then None until a new failure
        (after a successful write). Screens show it once; asking again never nags."""
        if self.write_error is None or self._error_told:
            return None
        self._error_told = True
        return self.write_error

    def position(self, page_id):
        """(chapter_index, scroll_line); (0, 0) for a page never opened."""
        return self._positions.get(page_id, (0, 0))

    def set_position(self, page_id, chapter, line):
        if self._positions.get(page_id) != (chapter, line):
            self._positions[page_id] = (chapter, line)
            self._write()

    def history(self):
        """[page_id], newest first; pair with position() to return to the exact spot."""
        return list(self._history)

    def push_history(self, page_id):
        if self._history[:1] == [page_id]:
            return
        self._history = ([page_id] + [h for h in self._history if h != page_id])[:HISTORY_MAX]
        self._write()


def _selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "sub", "prefs.json")

        p = Prefs(path)                       # missing file -> empty, no crash
        assert p.position("x") == (0, 0) and p.history() == []

        p.set_position("megadrive", 2, 17)
        for pid in ["a", "b", "a", "c"]:
            p.push_history(pid)
        assert not os.path.exists(path + ".tmp")

        q = Prefs(path)                       # survives a restart
        assert q.position("megadrive") == (2, 17)
        assert q.history() == ["c", "a", "b"], q.history()

        # an old file may still contain bookmarks: ignore them, retain the supported fields, and
        # drop the obsolete field on the next ordinary write
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "positions": {"legacy": [4, 9]},
                       "bookmarks": [{"page_id": "legacy", "chapter": 4, "line": 9, "label": "old"}],
                       "history": ["legacy", "other"]}, f)
        legacy = Prefs(path)
        assert legacy.position("legacy") == (4, 9) and legacy.history() == ["legacy", "other"]
        legacy.push_history("new")
        with open(path, "r", encoding="utf-8") as f:
            saved = json.load(f)
        assert set(saved) == {"version", "positions", "history"}, saved
        assert saved["positions"]["legacy"] == [4, 9] and saved["history"] == ["new", "legacy", "other"]

        for i in range(HISTORY_MAX + 10):
            q.push_history("p%d" % i)
        assert len(Prefs(path).history()) == HISTORY_MAX
        assert Prefs(path).history()[0] == "p%d" % (HISTORY_MAX + 9)

        # corrupt file -> empty
        with open(path, "w", encoding="utf-8") as f:
            f.write('{"positions": {"megadrive": [2, ')
        r = Prefs(path)
        assert r.position("megadrive") == (0, 0) and r.history() == []

        # wrong shapes: bad entries dropped, good ones kept
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"positions": {"ok": [1, 2], "bad": [1], "neg": [-1, 0], "str": "x"},
                       "history": ["ok", 3, None, "ok"]}, f)
        s = Prefs(path)
        assert s.position("ok") == (1, 2) and s.position("bad") == (0, 0) and s.position("neg") == (0, 0)
        assert s.history() == ["ok"]

        with open(path, "w", encoding="utf-8") as f:
            f.write("[]")                     # valid JSON, wrong type
        assert Prefs(path).history() == []

        # a crash mid-write leaves the old file intact (temp never replaced it)
        good = Prefs(path)
        good.set_position("keep", 1, 1)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write("{half")
        assert Prefs(path).position("keep") == (1, 1)

        # a FULL card: the write dies half-way with ENOSPC - no crash, state kept in memory,
        # the saved file untouched, no temp left behind, the failure told exactly once
        import errno
        with open(path, "rb") as f:
            before = f.read()
        full = Prefs(path)
        real_dump = json.dump

        def dump_until_full(obj, f, **kw):
            f.write('{"positions": {"keep"')
            raise OSError(errno.ENOSPC, "No space left on device")
        json.dump = dump_until_full
        try:
            full.set_position("new", 3, 9)
            full.push_history("new")
        finally:
            json.dump = real_dump
        assert full.position("new") == (3, 9)
        assert full.history()[0] == "new"
        with open(path, "rb") as f:
            assert f.read() == before, "a failed write changed the saved file"
        assert not os.path.exists(path + ".tmp")
        assert "No space" in full.take_write_error() and full.take_write_error() is None
        full.set_position("new", 4, 0)                  # space again: everything held is saved
        assert full.write_error is None and full.take_write_error() is None
        back = Prefs(path)
        assert back.position("new") == (4, 0) and back.history()[0] == "new"
    print("prefs selftest: ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
