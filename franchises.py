"""JSM's franchise filter (SPEC.md § v2 › Franchises): matches every indexed game's on-screen name
against the curated catalog `franchises.json` (deployed beside this file). One catalog serves every
card, because it matches names, never card paths.

Catalog: {"franchises": {"Mega Man": {"match": ["mega man", "rockman"], "exclude": ["mega man x"]}}}.
Every phrase is compared as whole words on the normalized name (lower case, accents and punctuation
removed). A game joins a franchise when any `match` phrase is in its name and no `exclude` phrase is;
a game may join several. Python 3.7, stdlib only.
"""
import json
import os
import sys
import unicodedata

FILENAME = "franchises.json"


def normalize(text):
    """'Pokémon: Red (USA)' -> ' pokemon red usa ' (padded, so phrase checks match whole words)."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).casefold()
    text = "".join(ch if ch.isalnum() else " " for ch in text)
    return " " + " ".join(text.split()) + " "


def load_catalog(app_dir):
    """[(franchise, [match phrases], [exclude phrases])] normalized; absent or unreadable = []."""
    try:
        with open(os.path.join(app_dir, FILENAME), "r", encoding="utf-8") as f:
            data = json.load(f)
        entries = data["franchises"].items()
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return []
    out = []
    for name, rule in entries:
        if not isinstance(rule, dict):
            continue
        match = [normalize(p) for p in rule.get("match") or [] if normalize(p).strip()]
        exclude = [normalize(p) for p in rule.get("exclude") or [] if normalize(p).strip()]
        if match:
            out.append((str(name), match, exclude))
    return out


def match_games(games, catalog):
    """{franchise: set(game ids)}. Phrases are looked up by their first word, so each game only tests
    the phrases that could be in it (15k names x ~150 franchises stays a fraction of a second)."""
    by_word = {}
    for name, match, exclude in catalog:
        for phrase in match:
            by_word.setdefault(phrase.split()[0], []).append((name, phrase, exclude))
    out = {}
    for game in games:
        norm = normalize(game.get("name"))
        for word in set(norm.split()):
            for name, phrase, exclude in by_word.get(word, ()):
                if phrase in norm and not any(x in norm for x in exclude):
                    out.setdefault(name, set()).add(game["id"])
    return out


def load(app_dir, games):
    return match_games(games, load_catalog(app_dir))


def _selftest():
    import shutil
    import tempfile
    assert normalize("Pokémon: Red (USA)") == " pokemon red usa "
    assert normalize("Dr. Mario") == " dr mario "
    catalog = [("Mario", [" mario ", " yoshi "], [" mario andretti "]),
               ("Mega Man", [" mega man ", " rockman "], []),
               ("Sonic", [" sonic the hedgehog ", " sonic 3d "], [])]
    games = [{"id": "a", "name": "Super Mario World"}, {"id": "b", "name": "Mario Andretti Racing"},
             {"id": "c", "name": "Yoshi's Island"}, {"id": "d", "name": "Rockman X4 (Japan)"},
             {"id": "e", "name": "Megamania"}, {"id": "f", "name": "Sonic the Hedgehog 2"},
             {"id": "g", "name": "Sonic Wings"}, {"id": "h", "name": "Marios Picross"}]
    got = match_games(games, catalog)
    assert got == {"Mario": {"a", "c"}, "Mega Man": {"d"}, "Sonic": {"f"}}, got
    tmp = tempfile.mkdtemp(prefix="jsm-franchise-selftest-")
    try:
        assert load_catalog(tmp) == [], "no file: no catalog"
        with open(os.path.join(tmp, FILENAME), "w", encoding="utf-8") as f:
            json.dump({"franchises": {"Zelda": {"match": ["Zelda"]}, "Bad": "x", "Empty": {"match": ["  "]}}}, f)
        assert load_catalog(tmp) == [("Zelda", [" zelda "], [])]
        assert load(tmp, [{"id": "z", "name": "The Legend of Zelda"}]) == {"Zelda": {"z"}}
        with open(os.path.join(tmp, FILENAME), "w") as f:
            f.write("{broken")
        assert load_catalog(tmp) == []
    finally:
        shutil.rmtree(tmp)
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.isfile(os.path.join(here, FILENAME)):
        assert load_catalog(here), "the shipped catalog parses and is not empty"
    print("franchises selftest OK")
    return True


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if _selftest() else 1)
    sys.exit("usage: python3 franchises.py --selftest")
