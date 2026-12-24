"""Pluggable skins — a skin is a JSON file in `skins/`, nothing else.

Owner ruling 2026-09-14 (`../skin-system.md`): Row Stack's look is a Winamp-style skinnable
player. The skins we ship are there at launch; the owner adds more by copying a file onto the
card. No code change, no registry to edit.

WHY THIS FILE IS SO SMALL: the structure already existed. `ui_theme` already routes every colour
in the app through `C["role"]` (203 call sites, 14 roles) and already swaps them with `set_theme`.
All that was missing was reading those role values off disk instead of out of a Python dict. This
module does exactly that and nothing else.

    skins/glass.json
    {
      "label": "Glass",
      "colors": { "bg": "#05070C", "fg": "#E8F2FF", ... },
      "bands":  ["#1E3A5F", "#2B5C8A", "#35C8FF", "#7FE0FF", "#BFF0FF"]
    }

The file name is the skin's key; `label` is what the picker shows. **Every key is optional** —
anything left out falls back to the default theme, so the smallest valid skin is one colour. That
fallback is what lets this file stay this short: there is nothing to validate for completeness,
no versioning, no inheritance, no defaults file.

This module does NOT validate contrast. `ui_theme` does, with the same WCAG floors it already
applies to the built-in themes, because it owns those helpers - importing them here would make
the two modules circular. A skin that fails is dropped with a reason, never crashes the app:
the owner will paste in palettes from real Winamp skins and some of them will be unreadable.

Check a skin before trusting it:  python3 skins.py --check
"""
import json
import os

SKIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skins")


def parse_color(value):
    """'#RGB' / '#RRGGBB' / '#RRGGBBAA' / [r,g,b] / [r,g,b,a] -> (r, g, b, a). None if unparseable."""
    if isinstance(value, (list, tuple)):
        if len(value) not in (3, 4):
            return None
        try:
            nums = [int(n) for n in value]
        except (TypeError, ValueError):
            return None
        if any(n < 0 or n > 255 for n in nums):
            return None
        return tuple(nums) if len(nums) == 4 else (nums[0], nums[1], nums[2], 255)

    if not isinstance(value, str):
        return None
    s = value.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) == 6:
        s += "ff"
    if len(s) != 8:
        return None
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4, 6))
    except ValueError:
        return None


def load_skins(default_theme, skin_dir=SKIN_DIR):
    """Read every skins/*.json. Returns (themes, labels, problems).

    `default_theme` is a complete theme dict (every colour role plus "bands"); it supplies every
    value a skin file leaves out. Returned themes have exactly its key set, so they drop straight
    into THEMES. `problems` is a list of (name, reason) for the caller to report - a bad skin is
    skipped, never fatal.
    """
    themes, labels, problems = {}, {}, []
    if not os.path.isdir(skin_dir):
        return themes, labels, problems

    for filename in sorted(os.listdir(skin_dir)):
        if not filename.endswith(".json"):
            continue
        name = filename[:-5]
        path = os.path.join(skin_dir, filename)
        try:
            with open(path, "r") as handle:
                raw = json.load(handle)
        except (ValueError, IOError) as exc:
            problems.append((name, "unreadable: %s" % exc))
            continue
        if not isinstance(raw, dict):
            problems.append((name, "top level must be an object"))
            continue

        theme = dict(default_theme)
        bad = None

        for role, value in (raw.get("colors") or {}).items():
            if role not in default_theme or role == "bands":
                continue                       # unknown role: ignored, never an error
            color = parse_color(value)
            if color is None:
                bad = "colors.%s is not a colour: %r" % (role, value)
                break
            theme[role] = color

        # `list_ink` defaults to THIS skin's `fg`, not the baseline's: it is the games list's ink,
        # and a light skin that sets `fg` to near-black would otherwise inherit the baseline's
        # white and print white-on-white (owner 2026-09-14, caught by the gate on Candy).
        # ...and only when the baseline HAS that role: a role absent from `default_theme` is
        # never written into a theme (same rule as the colour loop above), or this injection
        # invents a key the baseline never had.
        if "list_ink" in default_theme and "list_ink" not in (raw.get("colors") or {}):
            theme["list_ink"] = theme["fg"]

        # surfaces: how this skin draws a box (owner 2026-09-14). Each role is optional and any
        # role left out falls back to the program's default, same rule as a colour.
        # font: a file name inside skins/fonts/. Resolved to an absolute path here so app.py
        # never has to know where skins live; a name that is not on disk is an error, because a
        # silent fallback would look like the skin simply did nothing.
        if bad is None and raw.get("font"):
            fname = str(raw["font"])
            fpath = os.path.join(skin_dir, "fonts", fname)
            if os.path.sep in fname or "/" in fname or not os.path.isfile(fpath):
                bad = "font %r is not a file in skins/fonts/" % fname
            else:
                theme["font"] = fpath

        # type: how DISPLAY text is treated. One key today - shadow: [role, dx, dy].
        if bad is None and "type" in raw:
            spec = raw.get("type") or {}
            shadow = spec.get("shadow") if isinstance(spec, dict) else None
            if shadow is not None:
                if (not isinstance(shadow, (list, tuple)) or len(shadow) != 3
                        or str(shadow[0]) not in default_theme):
                    bad = "type.shadow must be [colour-role, dx, dy]"
                else:
                    try:
                        theme["type"] = {"shadow": (str(shadow[0]),
                                                    max(-2, min(2, int(shadow[1]))),
                                                    max(-2, min(2, int(shadow[2]))))}
                    except (TypeError, ValueError):
                        bad = "type.shadow offsets must be numbers"
            glow = spec.get("glow") if isinstance(spec, dict) else None
            if bad is None and glow is not None:
                if (not isinstance(glow, (list, tuple)) or len(glow) != 2
                        or str(glow[0]) not in default_theme):
                    bad = "type.glow must be [colour-role, reach]"
                else:
                    try:
                        entry = dict(theme.get("type") or {})
                        entry["glow"] = (str(glow[0]), max(1, min(2, int(glow[1]))))
                        theme["type"] = entry
                    except (TypeError, ValueError):
                        bad = "type.glow reach must be a number"

        if bad is None and "surfaces" in raw:
            surf = raw.get("surfaces") or {}
            if not isinstance(surf, dict):
                bad = "surfaces must be an object"
            else:
                clean = {}
                for role, spec in surf.items():
                    if not isinstance(spec, dict):
                        bad = "surfaces.%s must be an object" % role
                        break
                    entry = {}
                    for key in ("fill", "edge"):
                        if key in spec:
                            val = spec[key]
                            if not isinstance(val, (list, tuple)) or not val:
                                bad = "surfaces.%s.%s must be a non-empty list" % (role, key)
                                break
                            entry[key] = tuple(val)
                    if bad:
                        break
                    if "radius" in spec:
                        val = spec["radius"]
                        try:
                            # one number for all four corners, or [tl, tr, br, bl]
                            entry["radius"] = ([int(v) for v in val][:4] if isinstance(val, list)
                                               else int(val))
                        except (TypeError, ValueError):
                            bad = "surfaces.%s.radius must be a number or four numbers" % role
                            break
                    # ink: the role a label on this surface is drawn in (owner ask 2026-12-23,
                    # Noscer medicina: red text on white maker buttons). Read by the tab row.
                    if "ink" in spec:
                        if str(spec["ink"]) not in default_theme or spec["ink"] == "bands":
                            bad = "surfaces.%s.ink must be a colour role" % role
                            break
                        entry["ink"] = str(spec["ink"])
                    clean[role] = entry
                if bad is None and clean:
                    theme["surfaces"] = clean

        # wordmark: this skin's own logo in the header, instead of ROW STACK (owner ask 2026-12-23,
        # Noscer Play and Ayutan themes: the logo's colours change with the theme). Every key is
        # optional: "mark" is a white-on-transparent PNG in skins/marks/, tinted with "mark_ink";
        # "text" follows it in the skin's font, in "text_ink". An ink is a colour role or a hex.
        if bad is None and "wordmark" in raw:
            spec = raw.get("wordmark") or {}
            entry = {}
            if not isinstance(spec, dict):
                bad = "wordmark must be an object"
            else:
                if spec.get("mark"):
                    mname = str(spec["mark"])
                    mpath = os.path.join(skin_dir, "marks", mname)
                    if os.path.sep in mname or "/" in mname or not os.path.isfile(mpath):
                        bad = "wordmark.mark %r is not a file in skins/marks/" % mname
                    else:
                        entry["mark"] = mpath
                if bad is None and spec.get("text"):
                    entry["text"] = str(spec["text"])
                for key in ("mark_ink", "text_ink"):
                    if bad is None and key in spec:
                        val = spec[key]
                        color = theme.get(val) if val in default_theme and val != "bands" else parse_color(val)
                        if color is None:
                            bad = "wordmark.%s is not a colour role or a colour: %r" % (key, val)
                        else:
                            entry[key] = color
                if bad is None and entry:
                    theme["wordmark"] = entry

        if bad is None and "bands" in raw:
            bands = [parse_color(v) for v in (raw["bands"] or [])]
            if len(bands) != 5 or any(b is None for b in bands):
                bad = "bands must be exactly 5 colours"
            else:
                theme["bands"] = tuple(bands)

        if bad is not None:
            problems.append((name, bad))
            continue

        themes[name] = theme
        labels[name] = raw.get("label") or name.replace("-", " ").title()

    return themes, labels, problems


def _selftest():
    assert parse_color("#fff") == (255, 255, 255, 255)
    assert parse_color("#1A0B2E") == (26, 11, 46, 255)
    assert parse_color("#1A0B2E80") == (26, 11, 46, 128)
    assert parse_color([1, 2, 3]) == (1, 2, 3, 255)
    assert parse_color([1, 2, 3, 4]) == (1, 2, 3, 4)
    for junk in ("", "#12", "nope", "#GGGGGG", None, 7, [1, 2], [0, 0, 999]):
        assert parse_color(junk) is None, junk

    default = {"bg": (0, 0, 0, 255), "fg": (255, 255, 255, 255), "bands": ((1, 1, 1, 255),) * 5}

    import tempfile, shutil
    tmp = tempfile.mkdtemp()
    try:
        def write(fname, obj):
            with open(os.path.join(tmp, fname), "w") as fh:
                json.dump(obj, fh)

        write("good.json", {"label": "Good", "colors": {"fg": "#ABCDEF"}})
        write("partial.json", {"colors": {}})                       # empty skin is legal
        write("unknown-role.json", {"colors": {"nonsense": "#fff", "bg": "#101010"}})
        write("surf.json", {"colors": {}, "surfaces": {
            "raised": {"fill": ["gradient", "surface", "bg"], "edge": ["bevel", "fg", "bg"], "radius": 6},
            "selected": {"edge": ["glow", "accent", 8]}}})
        write("bad-surf.json", {"surfaces": {"raised": {"fill": "solid"}}})
        write("bad-colour.json", {"colors": {"fg": "potato"}})
        write("bad-bands.json", {"bands": ["#fff", "#000"]})
        write("notadict.json", [1, 2, 3])
        with open(os.path.join(tmp, "broken.json"), "w") as fh:
            fh.write("{oops")

        themes, labels, problems = load_skins(default, tmp)

        assert set(themes) == {"good", "partial", "unknown-role", "surf"}, sorted(themes)
        sf = themes["surf"]["surfaces"]
        assert sf["raised"]["fill"] == ("gradient", "surface", "bg")
        assert sf["raised"]["radius"] == 6
        assert sf["selected"] == {"edge": ("glow", "accent", 8)}, "a role sets only what it changes"
        assert "surfaces" not in themes["good"], "no surfaces key unless the skin declares one"
        assert themes["good"]["fg"] == (171, 205, 239, 255)
        assert themes["good"]["bg"] == default["bg"], "an omitted role falls back"
        assert themes["good"]["bands"] == default["bands"], "omitted bands fall back"
        assert labels["good"] == "Good"
        assert labels["partial"] == "Partial", "no label -> derived from the file name"
        assert themes["unknown-role"]["bg"] == (16, 16, 16, 255), "unknown role ignored, rest kept"
        for name in themes:
            extra = set(themes[name]) - set(default)
            assert extra <= {"surfaces", "font"}, "a skin may add only surfaces/font: %r" % extra
        assert {n for n, _ in problems} == {"bad-colour", "bad-bands", "notadict", "broken", "bad-surf"}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    themes, labels, problems = load_skins(default, os.path.join(tmp, "nope"))
    assert (themes, labels, problems) == ({}, {}, []), "a missing skins/ folder is not an error"

    print("skins _selftest OK")


def _check():
    """`python3 skins.py --check` - what the owner runs after dropping a skin in.

    Reports every skin on disk: loaded or refused, and for the loaded ones whether ui_theme's
    WCAG floors pass, with the failing ratio named. Imports ui_theme here, not at module level,
    so this file stays importable on its own.
    """
    import ui_theme

    themes, labels, problems = load_skins(ui_theme.THEMES[ui_theme.DEFAULT_THEME])
    print("skins/ -> %d loaded, %d refused\n" % (len(themes), len(problems)))

    for name, reason in problems:
        print("  REFUSED  %-18s %s" % (name, reason))
    if problems:
        print("")

    worst = 0
    for name in sorted(themes):
        failures = ui_theme.theme_contrast_failures(themes[name])
        if failures:
            worst += 1
            print("  FAILS    %-18s %s" % (name, labels.get(name, name)))
            for line in failures:
                print("           %s" % line)
        else:
            print("  ok       %-18s %s" % (name, labels.get(name, name)))
    print("")
    return 1 if (problems or worst) else 0


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        raise SystemExit(_check())
    _selftest()
