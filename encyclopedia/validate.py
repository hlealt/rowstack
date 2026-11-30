"""The schema.md validator. PC-only; the deploy build FAILS when it reports anything.

    python -X utf8 validate.py [data_dir]     exit 0 = clean, 1 = errors listed
    python -X utf8 validate.py --selftest

Checks every rule in schema.md § Validation: links resolve (chapter bodies, `deeper`, `related`),
machine chapters exact, every fact row sourced (`sheet`, per version when disputed), media files
exist with credit + source, timeline.start present, no markup but [[links]], and body text wrapping
to 50-60 characters per line - measured with theme.py's own wrap, never by counting.
Reads only; writes nothing.
"""
import glob
import json
import os
import re
import sys

from library import Library, LINK_RE

HERE = os.path.dirname(os.path.abspath(__file__))
TYPES = {"machine", "era", "company", "person", "article"}
MACHINE_CHAPTERS = ["what-it-was", "where-it-came-from", "the-hardware", "how-it-sold",
                    "the-games-that-mattered", "how-it-ended", "the-one-thing"]
# Anything left once [[links]] are removed that looks like markup: HTML tags, entities, markdown
# emphasis/code/headings/lists/links, stray link brackets.
MARKUP_RE = re.compile(r"<[A-Za-z/!]|&[A-Za-z#][A-Za-z0-9]*;|\*\*|__|`|^\s*#|^\s*[-*+]\s|\]\(|\[\[|\]\]",
                       re.MULTILINE)
LINE_MIN, LINE_MAX = 50, 60


def validate(data_dir, wrap=None, width_px=None, size=None, notes=None):
    """List of error strings; [] means the build may ship. `wrap(text, width_px, size) -> lines`
    is theme.wrap at the reader's own column and body size - get all three from `load_measurer`.
    wrap=None SKIPS the line-length check (never guesses a width). Things worth saying that are
    not errors (the skip, films with no still) are appended to `notes` when a list is given."""
    notes = [] if notes is None else notes
    errors = []
    raw = {}
    films = films_without_still = 0
    for path in sorted(glob.glob(os.path.join(data_dir, "pages", "*.json"))):
        name = os.path.basename(path)
        try:
            with open(path, "r", encoding="utf-8") as f:
                page = json.load(f)
        except (OSError, ValueError) as e:
            errors.append("%s: unreadable JSON: %s" % (name, e))
            continue
        if not isinstance(page, dict) or not isinstance(page.get("id"), str):
            errors.append("%s: not a page object with a string id" % name)
            continue
        if page["id"] + ".json" != name:
            errors.append("%s: id %r does not match the file name" % (name, page["id"]))
        raw[page["id"]] = page

    lib = Library(rowstack_data=None)
    lib.pages = raw
    for pid, p in sorted(raw.items()):
        e = lambda msg: errors.append("%s: %s" % (pid, msg))
        if p.get("type") not in TYPES:
            e("type %r is not one of %s" % (p.get("type"), sorted(TYPES)))
        for key in ("title", "summary"):
            if not isinstance(p.get(key), str) or not p[key].strip():
                e("missing %s" % key)

        tl = p.get("timeline")
        if not isinstance(tl, dict) or not isinstance(tl.get("start"), int):
            e("timeline.start missing or not a year")

        chapters = p.get("chapters")
        if not isinstance(chapters, list):
            e("chapters is not a list")
            chapters = []
        ids = [c.get("id") if isinstance(c, dict) else None for c in chapters]
        if p.get("type") == "machine" and ids != MACHINE_CHAPTERS:
            e("machine chapters must be exactly %s, got %s" % (MACHINE_CHAPTERS, ids))
        full_lines = []
        for i, c in enumerate(chapters):
            if not isinstance(c, dict) or not isinstance(c.get("body"), str) or not c.get("title"):
                e("chapter %d needs id, title and a string body" % i)
                continue
            body = c["body"]
            for _, _, target, _ in lib.links_in(body):
                if target not in raw:
                    e("chapter %r: dead link [[%s]]" % (c.get("id"), target))
            m = MARKUP_RE.search(LINK_RE.sub("", body))
            if m:
                e("chapter %r: markup other than [[links]]: %r" % (c.get("id"), m.group(0)))
            if wrap is not None:
                for para in lib.render(body)[0].split("\n"):
                    if para.strip():
                        full_lines += wrap(para, width_px, size)[:-1]   # a paragraph's last line is short by nature

        for key in ("deeper", "related"):
            for target in p.get(key) or []:
                if target not in raw:
                    e("%s: dead link %r" % (key, target))

        for n, f in enumerate(p.get("facts") or []):
            if not isinstance(f, dict) or not f.get("label"):
                e("fact %d has no label" % n)
                continue
            versions = f.get("versions")
            if f.get("value") == "disputed" or versions is not None:
                if not isinstance(versions, list) or len(versions) < 2:
                    e("fact %r: a dispute needs at least two versions" % f["label"])
                    continue
                # `sheet` is required only on machine pages: they are written from research fact
                # sheets. Person, company and article pages were researched directly and cite `sources`.
                need = ("figure", "who", "when", "sheet") if p.get("type") == "machine" else ("figure", "who", "when")
                for v in versions:
                    if not isinstance(v, dict) or not all(v.get(k) for k in need):
                        e("fact %r: every version needs %s" % (f["label"], ", ".join(need)))
            elif not f.get("sheet"):
                e("fact %r has no sheet" % f["label"])
            elif not f.get("value"):
                e("fact %r has no value" % f["label"])

        def check_file(section, f):
            if not isinstance(f, str) or os.path.isabs(f) or ".." in f.replace("\\", "/").split("/"):
                e("%s: file %r must be a relative path inside the data folder" % (section, f))
            elif not os.path.isfile(os.path.join(data_dir, f)):
                e("%s: file missing on disk: %s" % (section, f))

        media = [("hero", {"file": p["hero"]}, False)] if p.get("hero") else []
        media += [("gallery", m, True) for m in p.get("gallery") or []]
        media += [("videos", m, True) for m in p.get("videos") or []]
        for section, m, needs_credit in media:
            f = m.get("file") if isinstance(m, dict) else None
            check_file(section, f)
            if needs_credit and isinstance(m, dict) and not (m.get("credit") and m.get("source")):
                e("%s: %r has no credit or no source" % (section, f))
            if section == "videos" and isinstance(m, dict):
                films += 1
                if m.get("still"):          # the poster frame: optional, but a named one must exist
                    check_file("videos still", m["still"])
                else:
                    films_without_still += 1

        if full_lines:
            avg = sum(len(l) for l in full_lines) / len(full_lines)
            if not LINE_MIN <= avg <= LINE_MAX:
                e("body wraps to %.1f characters per line, must be %d-%d" % (avg, LINE_MIN, LINE_MAX))

    if wrap is None:
        notes.append("line-length check SKIPPED: no measurer from theme.py, so no line was measured")
    if films_without_still:
        notes.append("%d of %d films have no `still` - where playback is unavailable (this device, "
                     "until proven) media.py can only try the film's own name as .jpg/.png"
                     % (films_without_still, films))
    return errors


def load_measurer():
    """theme.py's real measurer: (Theme, (wrap, width_px, size)) - the reader's own face, its column
    `Theme.text_w` and `theme.SIZE_BODY`, exactly what reader.py wraps with. (None, reason) when
    theme.py will not load; the caller then passes wrap=None and the check is skipped, said aloud.
    Close the Theme when done."""
    try:
        import theme
        th = theme.Theme(None)
    except Exception as ex:   # no SDL, no font: nothing to measure with
        return None, "theme.py could not be loaded: %r" % ex
    return th, (th.wrap, th.text_w, theme.SIZE_BODY)


def _selftest():
    import shutil
    import tempfile
    import textwrap
    from library import write_fixture
    fake_wrap = lambda text, width_px, size: textwrap.wrap(text, 58)

    with tempfile.TemporaryDirectory() as tmp:
        data = write_fixture(os.path.join(tmp, "good"))   # never the real data/: pages land there
        notes = []
        assert validate(data, fake_wrap, 592, 20, notes) == [], validate(data, fake_wrap, 592, 20)
        assert any("1 of 2 films have no `still`" in x for x in notes), notes
        notes = []
        assert validate(data, notes=notes) == [] and any("SKIPPED" in x for x in notes), notes
        narrow = validate(data, lambda t, w, s: textwrap.wrap(t, 30), 592, 20)
        assert any("characters per line" in x for x in narrow), narrow

        # the REAL measurer, when this machine can load it: the fixture's prose reads 50-60
        th, m = load_measurer()
        if th is not None:
            assert m[1] == th.text_w and validate(data, *m) == [], validate(data, *m)
            th.close()

        bad = os.path.join(tmp, "data")
        shutil.copytree(data, bad)
        mp = os.path.join(bad, "pages", "mastersystem.json")
        with open(mp, encoding="utf-8") as f:
            page = json.load(f)
        page["chapters"][0]["body"] += " See [[no-such-page]]. It was <b>bold</b>."
        page["chapters"].pop(3)
        page["facts"][0].pop("sheet")
        page["facts"][1]["versions"] = page["facts"][1]["versions"][:1]
        page["gallery"][0].pop("credit")
        page["gallery"].append({"file": "media/mastersystem/missing.png", "credit": "c", "source": "s"})
        page["related"].append("ghost")
        page["videos"][0]["still"] = "media/mastersystem/no-such-still.jpg"
        del page["timeline"]["start"]
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(page, f)
        with open(os.path.join(bad, "pages", "broken.json"), "w", encoding="utf-8") as f:
            f.write("{oops")

        errs = validate(bad, fake_wrap, 592, 20)
        expected = ["dead link [[no-such-page]]", "markup other than", "machine chapters must be",
                    "has no sheet", "at least two versions", "no credit or no source",
                    "file missing on disk: media/mastersystem/missing.png",
                    "videos still: file missing on disk", "related: dead link 'ghost'",
                    "timeline.start", "broken.json: unreadable JSON"]
        for needle in expected:
            assert any(needle in x for x in errs), (needle, errs)
        assert _main([bad], wrap=(fake_wrap, 592, 20)) == 1
        assert _main([data], wrap=(fake_wrap, 592, 20)) == 0
    print("validate selftest: ok")


def _main(argv, wrap=None):
    data_dir = argv[0] if argv else os.path.join(HERE, "data")
    th = None
    if wrap is None:
        th, wrap = load_measurer()
        if th is None:
            print("NOTE " + wrap)
            wrap = (None, None, None)
    notes = []
    try:
        errors = validate(data_dir, *wrap, notes=notes)
    finally:
        if th is not None:
            th.close()
    for x in notes:
        print("NOTE " + x)
    for x in errors:
        print("ERROR " + x)
    print("%d error(s)" % len(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        sys.exit(_main(sys.argv[1:]))
