"""The Encyclopedia's page library: loads data/pages/*.json once, resolves [[links]], builds the
three Find indexes (machine, year, A-Z), and answers whether a game is installed on the card.

A page is the loaded JSON dict, exactly as schema.md describes it.

Must never modify Row Stack. `installed_status()` lazily READS Row Stack's record slices
(`/roms/tools/RowStack/data/slices/<system>/g-*.json`, skeleton `index.json` for the root) and
never writes, never imports a Row Stack module. It reports loading, ready, or failed while that
one background scan is shared by every lookup.
"""
import glob
import json
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
# On the card this program is /roms/tools/Encyclopedia, so Row Stack's data is its sibling.
ROWSTACK_DATA = os.path.join(HERE, "..", "RowStack", "data")

LINK_RE = re.compile(r"\[\[([^\[\]|]+?)(?:\|([^\[\]]+?))?\]\]")


def _norm_title(title):
    """Game-title key: brackets/parentheses dropped ("(USA)", "[!]"), a leading "the" dropped,
    letters and digits only, case-folded."""
    t = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", title or "").casefold()
    t = re.sub(r"^\s*the\s+", "", t)
    return re.sub(r"[\W_]+", "", t)


class Library:
    def __init__(self, rowstack_data=ROWSTACK_DATA):
        self.pages = {}
        self.errors = []          # (file, message) for pages that could not be read
        self.rowstack_data = rowstack_data
        self._games = None        # published only after the background scan is complete
        self._games_state = "idle"
        self._games_callbacks = set()
        self._games_lock = threading.Lock()
        self._machine_index = None

    # ------------------------------------------------------------------ loading
    def load(self, data_dir):
        self.data_dir = data_dir
        self._machine_index = None
        self.pages, self.errors = {}, []
        for path in sorted(glob.glob(os.path.join(data_dir, "pages", "*.json"))):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    page = json.load(f)
                if not isinstance(page, dict) or not isinstance(page.get("id"), str):
                    raise ValueError("not a page object with a string id")
            except (OSError, ValueError) as e:
                # On the device a bad page is skipped, never fatal; validate.py fails the build.
                self.errors.append((path, str(e)))
                continue
            self.pages[page["id"]] = page
        return self

    def page(self, page_id):
        return self.pages.get(page_id)

    # ------------------------------------------------------------------ links
    def render(self, body):
        """(plain text, spans): the body with link markup replaced by the words shown, and
        [(start, end, page_id, text)] with offsets into that PLAIN text - what a reader draws."""
        out, spans, pos, at = [], [], 0, 0
        for m in LINK_RE.finditer(body or ""):
            out.append(body[pos:m.start()])
            at += m.start() - pos
            page_id = m.group(1).strip()
            target = self.pages.get(page_id)
            text = m.group(2) or (target["title"] if target and target.get("title") else page_id)
            out.append(text)
            spans.append((at, at + len(text), page_id, text))
            at += len(text)
            pos = m.end()
        out.append((body or "")[pos:])
        return "".join(out), spans

    def links_in(self, body):
        return self.render(body)[1]

    # ------------------------------------------------------------------ indexes
    def _sorted(self, pages):
        return sorted(pages, key=lambda p: (p.get("title") or p["id"]).casefold())

    def _year(self, page):
        start = (page.get("timeline") or {}).get("start")
        return start if isinstance(start, int) else None

    def index_machines(self):
        """[(machine page, [attached pages])], machines by launch year. Attached = the machine's
        own `deeper` then `related`, then every other page that lists the machine in ITS
        `deeper`/`related` or links it in a chapter body, by title. Page data is immutable between
        `load()` calls, so the expensive scan is cached; callers still receive fresh list containers."""
        if self._machine_index is None:
            machines = sorted((p for p in self.pages.values() if p.get("type") == "machine"),
                              key=lambda p: (self._year(p) or 9999, (p.get("title") or "").casefold()))
            out = []
            for m in machines:
                ids = [i for i in (m.get("deeper") or []) + (m.get("related") or []) if i in self.pages]
                pointing = [p for p in self.pages.values()
                            if p["id"] != m["id"] and p["id"] not in ids and self._mentions(p, m["id"])]
                seen, attached = set(), []
                for i in ids:
                    if i not in seen and i != m["id"]:
                        seen.add(i)
                        attached.append(self.pages[i])
                out.append((m, tuple(attached + self._sorted(pointing))))
            self._machine_index = tuple(out)
        return [(machine, list(attached)) for machine, attached in self._machine_index]

    def _mentions(self, page, target):
        if target in (page.get("deeper") or []) or target in (page.get("related") or []):
            return True
        return any(target == s[2] for ch in page.get("chapters") or []
                   for s in self.links_in(ch.get("body")))

    def index_years(self):
        """[(year, [pages])] ascending - every page with a timeline.start, at that year."""
        years = {}
        for p in self.pages.values():
            y = self._year(p)
            if y is not None:
                years.setdefault(y, []).append(p)
        return [(y, self._sorted(years[y])) for y in sorted(years)]

    def index_az(self):
        """[(label, page)] alphabetical, one row per title AND per `aka` name, so "Sega Genesis"
        is found under G. Find groups by label[0] for its left/right letter jump."""
        rows = []
        for p in self.pages.values():
            labels = [p.get("title") or p["id"]] + [a for a in p.get("aka") or []]
            for label in dict.fromkeys(labels):   # de-duplicated, order kept
                rows.append((label, p))
        return sorted(rows, key=lambda r: (r[0].casefold(), r[1]["id"]))

    # ------------------------------------------------------------------ the card
    def installed_status(self, game_title, on_ready=None):
        """("loading"|"ready"|"failed", card path or None), without blocking the caller.

        The first lookup starts one background scan. Completion callbacks must only signal their
        owner; this worker never calls SDL or draws. The complete mapping is published atomically."""
        start = False
        with self._games_lock:
            if self._games_state == "ready":
                return "ready", self._games.get(_norm_title(game_title))
            if self._games_state == "failed":
                return "failed", None
            if on_ready is not None:
                self._games_callbacks.add(on_ready)
            if self._games_state == "idle":
                self._games_state = "loading"
                start = True
        if start:
            try:
                self._start_game_scan()
            except Exception as exc:
                self._finish_games(None, "failed", exc)
                return "failed", None
        return "loading", None

    def _start_game_scan(self):
        threading.Thread(target=self._load_games, name="encyclopedia-games", daemon=True).start()

    def _load_games(self):
        try:
            games = self._read_rowstack_games()
        except Exception as exc:
            self._finish_games(None, "failed", exc)
            return
        self._finish_games(games, "ready")

    def _finish_games(self, games, state, error=None):
        if error is not None:
            sys.stderr.write("library: installed-game scan failed: %s: %s\n" %
                             (type(error).__name__, error))
        with self._games_lock:
            self._games, self._games_state = games, state
            callbacks = tuple(self._games_callbacks)
            self._games_callbacks.clear()
        for callback in callbacks:
            try:
                callback()
            except Exception as exc:
                sys.stderr.write("library: redraw notification failed: %s: %s\n" %
                                 (type(exc).__name__, exc))

    def _read_rowstack_games(self):
        games = {}
        try:
            with open(os.path.join(self.rowstack_data, "index.json"), "r", encoding="utf-8") as f:
                root = json.load(f).get("root") or "/roms"
        except (OSError, ValueError, AttributeError):
            root = "/roms"
        for path in sorted(glob.glob(os.path.join(self.rowstack_data, "slices", "*", "g-*.json"))):
            try:
                with open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
                    records = json.load(f).get("games") or []
                for g in records:
                    key = _norm_title(g.get("name") or os.path.splitext(os.path.basename(g["path"]))[0])
                    if key and key not in games:
                        games[key] = root.rstrip("/") + "/" + g["system"] + "/" + g["path"]
            except (OSError, ValueError, AttributeError, KeyError, TypeError):
                continue   # one bad slice never costs the rest
        return games


# ---------------------------------------------------------------------- selftest
# One English paragraph of ordinary prose, so a fixture chapter wraps like a real one.
_PROSE = ("The console sold slowly in Japan, where the Famicom held the market, but in Europe and in "
          "Brazil it found a second life that lasted far longer than anyone at the company expected. "
          "Its games were bright and quick, its controller was small, and its price was cut again and "
          "again until it sat beside toys rather than computers on the shelves of department stores.")


def write_fixture(data_dir):
    """Writes a small, VALID data folder for selftests (library.py's and validate.py's) into
    `data_dir`: one machine page `mastersystem` (seven chapters, a sourced fact, a two-version
    dispute, a picture, two films - one with a still, one without), a person page and an article
    page, all linked to each other. Selftests use this, never the real `data/`, so a real page
    landing there can never break them. Returns data_dir."""
    pages, media = os.path.join(data_dir, "pages"), os.path.join(data_dir, "media", "mastersystem")
    os.makedirs(pages, exist_ok=True)
    os.makedirs(media, exist_ok=True)
    for name in ("fixture.png", "film.mp4", "film.jpg"):
        with open(os.path.join(media, name), "wb") as f:
            f.write(b"fixture")
    chapter_ids = ["what-it-was", "where-it-came-from", "the-hardware", "how-it-sold",
                   "the-games-that-mattered", "how-it-ended", "the-one-thing"]
    fixture = [
        {"id": "mastersystem", "type": "machine", "title": "Sega Master System", "aka": ["Sega Mark III"],
         "summary": "Sega's 8-bit console.", "timeline": {"start": 1985},
         "chapters": [{"id": c, "title": c.replace("-", " ").capitalize(),
                       "body": "Under [[person-hayao-nakayama|Nakayama]]. " + _PROSE if i == 0 else _PROSE}
                      for i, c in enumerate(chapter_ids)],
         "facts": [{"label": "Processor", "value": "Zilog Z80", "sheet": "hardware#1"},
                   {"label": "Units sold", "value": "disputed", "versions": [
                       {"figure": "13 million", "who": "Sega", "when": "1996", "sheet": "market#1"},
                       {"figure": "10 million", "who": "an estimate", "when": "2010", "sheet": "market#2"}]}],
         "gallery": [{"file": "media/mastersystem/fixture.png", "caption": "c", "credit": "c", "source": "s"}],
         "videos": [{"file": "media/mastersystem/film.mp4", "still": "media/mastersystem/film.jpg",
                     "caption": "c", "seconds": 30, "credit": "c", "source": "s"},
                    {"file": "media/mastersystem/film.mp4", "caption": "no still", "seconds": 30,
                     "credit": "c", "source": "s"}],
         "deeper": ["article-card-slot"], "related": ["person-hayao-nakayama"], "sources": []},
        {"id": "person-hayao-nakayama", "type": "person", "title": "Hayao Nakayama", "aka": ["Nakayama"],
         "summary": "Sega's president.", "timeline": {"start": 1984},
         "chapters": [{"id": "who", "title": "Who he was", "body": "He backed the [[mastersystem]]. " + _PROSE}],
         "facts": [{"label": "Role", "value": "President of Sega", "sheet": "people#1"}],
         "related": ["mastersystem"]},
        {"id": "article-card-slot", "type": "article", "title": "The card slot",
         "summary": "The Master System's second slot.", "timeline": {"start": 1986},
         "chapters": [{"id": "story", "title": "The story", "body": "The [[mastersystem|Master System]] had it. " + _PROSE}],
         "related": ["mastersystem"]},
    ]
    for page in fixture:
        with open(os.path.join(pages, page["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(page, f)
    return data_dir


def _selftest():
    import tempfile
    fixture_tmp = tempfile.TemporaryDirectory()
    data = write_fixture(os.path.join(fixture_tmp.name, "data"))
    lib = Library(rowstack_data=os.path.join(fixture_tmp.name, "no-such-rowstack")).load(data)
    assert not lib.errors, lib.errors
    assert set(lib.pages) == {"mastersystem", "person-hayao-nakayama", "article-card-slot"}, lib.pages

    # links: plain-text offsets, bare and piped forms, unresolved id kept
    plain, spans = lib.render("A [[mastersystem]] and [[person-hayao-nakayama|Nakayama]], [[nope]].")
    assert plain == "A Sega Master System and Nakayama, nope.", plain
    assert [s[2] for s in spans] == ["mastersystem", "person-hayao-nakayama", "nope"]
    for start, end, _, text in spans:
        assert plain[start:end] == text, (start, end, text)
    assert lib.links_in("no links here") == []

    # A non-explicit backlink forces the expensive chapter scan used by the machine index.
    lib.pages["article-backlink"] = {
        "id": "article-backlink", "type": "article", "title": "A backlink",
        "chapters": [{"body": "See [[mastersystem]]."}],
    }
    mention_calls = [0]
    real_mentions = lib._mentions

    def counted_mentions(page, target):
        mention_calls[0] += 1
        return real_mentions(page, target)

    lib._mentions = counted_mentions
    machines = lib.index_machines()
    assert [m["id"] for m, _ in machines] == ["mastersystem"]
    attached = [p["id"] for p in machines[0][1]]
    assert attached[0] == "article-card-slot" and "person-hayao-nakayama" in attached, attached
    first_calls = mention_calls[0]
    assert first_calls > 0
    assert lib.index_machines() == machines and mention_calls[0] == first_calls
    assert machines[0][0] is lib.page("mastersystem")
    assert all(page is lib.page(page["id"]) for page in machines[0][1])

    # Callers may change the returned containers; the cached index and page objects stay intact.
    signature = [(machine["id"], [page["id"] for page in pages]) for machine, pages in machines]
    returned_attached = machines[0][1]
    machines[0][1].clear()
    machines.clear()
    again = lib.index_machines()
    assert [(machine["id"], [page["id"] for page in pages]) for machine, pages in again] == signature
    assert again is not machines and again[0][1] is not returned_attached

    years = lib.index_years()
    assert [y for y, _ in years] == sorted(y for y, _ in years)
    assert any(y == 1985 and "mastersystem" in [p["id"] for p in ps] for y, ps in years), years

    az = lib.index_az()
    labels = [l for l, _ in az]
    assert labels == sorted(labels, key=str.casefold), labels
    assert ("Sega Mark III", lib.page("mastersystem")) in az   # aka is indexed

    # The first installed-game lookup returns immediately, starts one scan, publishes only the
    # complete result, de-duplicates redraw callbacks, and never respawns after failure.
    blocked = Library(rowstack_data="unused")
    scan_started, release_scan, scan_finished = threading.Event(), threading.Event(), threading.Event()
    scans, callbacks = [0], [0]

    def blocked_scan():
        scans[0] += 1
        scan_started.set()
        assert release_scan.wait(2), "blocked scan was not released"
        return {_norm_title("Alex Kidd in Miracle World"): "/roms/mastersystem/alex.sms"}

    def scan_done():
        callbacks[0] += 1
        scan_finished.set()

    blocked._read_rowstack_games = blocked_scan
    assert blocked.installed_status("Alex Kidd in Miracle World", scan_done) == ("loading", None)
    assert scan_started.wait(2), "background scan did not start"
    assert blocked.installed_status("Alex Kidd in Miracle World", scan_done) == ("loading", None)
    assert blocked.installed_status("Alex Kidd in Miracle World") == ("loading", None) and scans == [1]
    release_scan.set()
    assert scan_finished.wait(2), "background scan did not publish"
    assert blocked.installed_status("Alex Kidd in Miracle World") == \
           ("ready", "/roms/mastersystem/alex.sms")
    assert blocked.installed_status("Wonder Boy") == ("ready", None)
    assert scans == [1] and callbacks == [1]

    failed = Library(rowstack_data="unused")
    failed_done, failed_scans = threading.Event(), [0]

    def failed_scan():
        failed_scans[0] += 1
        raise RuntimeError("fixture failure")

    failed._read_rowstack_games = failed_scan
    assert failed.installed_status("Anything", failed_done.set) == ("loading", None)
    assert failed_done.wait(2), "failed scan did not notify"
    assert failed.installed_status("Anything") == ("failed", None)
    assert failed.installed_status("Anything") == ("failed", None) and failed_scans == [1]

    start_failed = Library(rowstack_data="unused")
    start_notified, starts = threading.Event(), [0]

    def cannot_start():
        starts[0] += 1
        raise RuntimeError("cannot start thread")

    start_failed._start_game_scan = cannot_start
    assert start_failed.installed_status("Anything", start_notified.set) == ("failed", None)
    assert start_notified.is_set()
    assert start_failed.installed_status("Anything") == ("failed", None) and starts == [1]

    # Reloading the same Library invalidates the cache and indexes the new dataset, in exact order.
    with tempfile.TemporaryDirectory() as tmp:
        pages = os.path.join(tmp, "pages")
        os.makedirs(pages)
        reload_pages = [
            {"id": "zeta", "type": "machine", "title": "Zeta", "timeline": {"start": 1999}},
            {"id": "alpha", "type": "machine", "title": "Alpha", "timeline": {"start": 1980}},
            {"id": "linked", "type": "article", "title": "Linked",
             "chapters": [{"body": "See [[zeta]]."}]},
        ]
        for page in reload_pages:
            with open(os.path.join(pages, page["id"] + ".json"), "w", encoding="utf-8") as f:
                json.dump(page, f)
        lib.load(tmp)
        assert lib._machine_index is None
        before_reload = mention_calls[0]
        reloaded = lib.index_machines()
        assert [(m["id"], [p["id"] for p in attached]) for m, attached in reloaded] == \
               [("alpha", []), ("zeta", ["linked"])]
        after_reload = mention_calls[0]
        assert after_reload > before_reload
        assert lib.index_machines() == reloaded and mention_calls[0] == after_reload

    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "slices", "mastersystem")
        os.makedirs(d)
        with open(os.path.join(tmp, "index.json"), "w", encoding="utf-8") as f:
            json.dump({"version": 9, "root": "/roms"}, f)
        with open(os.path.join(d, "g-platform.1234.json"), "w", encoding="utf-8") as f:
            json.dump({"games": [{"system": "mastersystem", "path": "Alex Kidd in Miracle World (USA).sms",
                                  "name": "Alex Kidd in Miracle World"}]}, f)
        with open(os.path.join(d, "g-broken.5678.json"), "w", encoding="utf-8") as f:
            f.write("{not json")
        lib2 = Library(rowstack_data=tmp).load(data)
        want = "/roms/mastersystem/Alex Kidd in Miracle World (USA).sms"
        loaded = threading.Event()
        assert lib2.installed_status("Alex Kidd in Miracle World", loaded.set) == ("loading", None)
        assert loaded.wait(2), "fixture game scan did not finish"
        assert lib2.installed_status("Alex Kidd in Miracle World") == ("ready", want)
        assert lib2.installed_status("alex kidd in miracle world (Europe)") == ("ready", want)
        assert lib2.installed_status("Wonder Boy") == ("ready", None)

    # a corrupt page is skipped and reported, the rest still load
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "pages"))
        with open(os.path.join(tmp, "pages", "bad.json"), "w", encoding="utf-8") as f:
            f.write("[1,2")
        with open(os.path.join(tmp, "pages", "ok.json"), "w", encoding="utf-8") as f:
            json.dump({"id": "ok", "type": "article", "title": "Ok"}, f)
        lib3 = Library().load(tmp)
        assert list(lib3.pages) == ["ok"] and len(lib3.errors) == 1
        assert lib3._machine_index is None and lib3.index_machines() == []
        assert lib3._machine_index == () and lib3.index_machines() == []
    fixture_tmp.cleanup()
    print("library selftest: ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
