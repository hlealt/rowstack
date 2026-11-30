"""clones.py - which ticked arcade games are PARENTS of clones that stay on the card (owner ask
2026-09-11). A clone set can borrow files from its parent's zip; deleting the parent while the
clone stays may break the clone. JSM only WARNS - nothing here deletes or edits anything.

Parent/clone comes from the catalogue (DAT) of the emulator each system launches by default -
the DATs already on the card. They disagree: FinalBurn Neo lists `ssf2t` as its own game, MAME 2003
lists it as a clone of `ssf2` - so the DAT is chosen per system, never shared. The map is parsed once
and cached in the app dir (`clones.json`), re-parsed only when a DAT's size or mtime changes.
Python 3.7, stdlib only.
"""
import html
import json
import os
import re

import library

_FBNEO_ARCADE = "bios/fbneo/FinalBurn Neo (ClrMame Pro XML, Arcade only).dat"
# system folder -> DAT of its default core in es_systems.cfg (the first <core> listed)
# ponytail: a game launched with a per-game <core> override (neogeo has ~20) is judged by the
# system default's DAT; the `mame` folder (no listed core) gets no tag.
DATS = {
    "arcade": _FBNEO_ARCADE,
    "cps1": _FBNEO_ARCADE,
    "cps2": _FBNEO_ARCADE,
    "cps3": _FBNEO_ARCADE,
    "neogeo": "bios/fbneo/FinalBurn Neo (ClrMame Pro XML, Neogeo only).dat",
    "mame2003": "mame2003/clrmamepro/mame2003/mame2003.dat",
}
CACHE = "clones.json"
# Only the <game ...> / <machine ...> opening tags are read, not the document: the card's
# mame2003.dat once held 33 inserted blank lines (one inside `<game name="gunbird2">`), a strict
# parser rejected the whole file and MAME 2003 got no map at all. Repaired 2026-09-11; the tag
# reader stays so a damaged DAT still yields its readable parent/clone pairs.
_TAG_RE = re.compile(rb"<\s*(?:game|machine)\s([^>]*)>")
_ATTR_RE = re.compile(rb'(\w+)\s*=\s*"([^"]*)"')


def _parse_dat(path):
    """{parent set name: [clone set names]} from a ClrMame Pro XML DAT (`<game name cloneof>`)."""
    with open(path, "rb") as fh:
        data = fh.read()
    out = {}
    for tag in _TAG_RE.finditer(data):
        attrs = dict(_ATTR_RE.findall(tag.group(1)))
        parent = html.unescape(attrs.get(b"cloneof", b"").decode("utf-8", "replace")).lower()
        name = html.unescape(attrs.get(b"name", b"").decode("utf-8", "replace")).lower()
        if parent and name:
            out.setdefault(parent, []).append(name)
    return out


def clone_maps(root, app_dir, systems):
    """{system: {parent: [clones]}} for the DAT-backed systems among `systems`; cached per DAT file.
    A missing or unreadable DAT gives that system no map (no tag), never an error."""
    path = os.path.join(app_dir, CACHE)
    try:
        with open(path, encoding="utf-8") as fh:
            cache = json.load(fh)
    except (OSError, ValueError):
        cache = {}
    changed, maps = False, {}
    for system in sorted(set(systems) & set(DATS)):
        dat = os.path.join(root, *DATS[system].split("/"))
        try:
            st = os.stat(dat)
        except OSError:
            continue
        stamp = [st.st_size, int(st.st_mtime)]
        entry = cache.get(DATS[system])
        if not entry or entry.get("stamp") != stamp:
            try:
                entry = {"stamp": stamp, "clones": _parse_dat(dat)}
            except OSError:
                continue
            cache[DATS[system]] = entry
            changed = True
        maps[system] = entry["clones"]
    if changed:
        library._atomic_write_json(path, cache)
    return maps


def clones_on_card(games, maps):
    """{game id: [ids of its clones present on the card]} for every indexed arcade parent that has
    at least one. Sets match by zip name (the file stem), in the same system folder."""
    by_stem = {}
    for g in games:
        if g["system"] in maps:
            stem = os.path.splitext(os.path.basename(g["path"]))[0].lower()
            by_stem.setdefault((g["system"], stem), []).append(g["id"])
    out = {}
    for g in games:
        clone_names = maps.get(g["system"], {}).get(os.path.splitext(os.path.basename(g["path"]))[0].lower())
        if not clone_names:
            continue
        present = [cid for name in clone_names for cid in by_stem.get((g["system"], name), [])]
        if present:
            out[g["id"]] = present
    return out


def kept_clones(parent_id, clones, ticked):
    """How many of a ticked parent's clones stay on the card (not ticked). 0 for anything else."""
    if parent_id not in ticked:
        return 0
    return sum(1 for cid in clones.get(parent_id, []) if cid not in ticked)


def _selftest():
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp(prefix="jsm-clones-selftest-")
    try:
        root, app_dir = os.path.join(tmp, "roms"), os.path.join(tmp, "app")
        os.makedirs(os.path.join(root, "mame2003", "clrmamepro", "mame2003"))
        os.makedirs(app_dir)
        dat = os.path.join(root, *DATS["mame2003"].split("/"))
        with open(dat, "w", encoding="utf-8") as fh:
            fh.write('<?xml version="1.0"?>\n<!DOCTYPE datafile PUBLIC "-//Logiqx//DTD//EN" "x.dtd">\n'
                     '<datafile><game name="ssf2"><rom name="a"/></game>'
                     '<game name="ssf2t" cloneof="ssf2" romof="ssf2"><rom name="b"/></game>'
                     '<game name="ssf2u" cloneof="ssf2"/><game name="neogeo"/>\n\t<\n\ngame name="gunbird2" '
                     'cloneof="gunbird"></game></datafile>')  # the card DAT's real break
        games = [{"id": "mame2003/ssf2.zip", "system": "mame2003", "path": "ssf2.zip"},
                 {"id": "mame2003/Library/SSF2T.zip", "system": "mame2003", "path": "Library/SSF2T.zip"},
                 {"id": "cps2/ssf2.zip", "system": "cps2", "path": "ssf2.zip"},
                 {"id": "cps2/ssf2t.zip", "system": "cps2", "path": "ssf2t.zip"}]
        maps = clone_maps(root, app_dir, {"mame2003", "cps2", "snes"})
        assert set(maps) == {"mame2003"}, "no DAT on disk for cps2 here -> no map, no error"
        assert maps["mame2003"]["gunbird"] == ["gunbird2"], "a tag broken across lines is still read"
        clones = clones_on_card(games, maps)
        assert clones == {"mame2003/ssf2.zip": ["mame2003/Library/SSF2T.zip"]}, clones  # ssf2u not on card
        assert kept_clones("mame2003/ssf2.zip", clones, {"mame2003/ssf2.zip"}) == 1
        assert kept_clones("mame2003/ssf2.zip", clones, {"mame2003/ssf2.zip", "mame2003/Library/SSF2T.zip"}) == 0
        assert kept_clones("mame2003/Library/SSF2T.zip", clones, {"mame2003/Library/SSF2T.zip"}) == 0, "a clone is never flagged"
        assert os.path.isfile(os.path.join(app_dir, CACHE))
        assert clone_maps(root, app_dir, {"mame2003"}) == maps, "served from clones.json while the DAT is unchanged"
        print("clones selftest OK")
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    _selftest()
