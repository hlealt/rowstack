"""The words JSM shows for its own codes (owner ask 2026-09-13: "real titles, make it look like someone
thought of it"): a proper name per system folder and, per Health finding kind, a title plus one
sentence saying what it means and what to do. Unknown codes fall back to a tidied code, never blank.
Python 3.7, stdlib only.
"""
import sys

SYSTEM_NAMES = {
    "3do": "3DO", "advision": "Adventure Vision", "amiga": "Amiga", "amigacd32": "Amiga CD32",
    "amstradcpc": "Amstrad CPC", "apple2": "Apple II", "arcade": "Arcade", "astrocde": "Astrocade",
    "atari2600": "Atari 2600", "atari5200": "Atari 5200", "atari7800": "Atari 7800", "atari800": "Atari 800",
    "atarijaguar": "Atari Jaguar", "atarilynx": "Atari Lynx", "atarist": "Atari ST", "atarixegs": "Atari XEGS",
    "atomiswave": "Atomiswave", "bbcmicro": "BBC Micro", "c64": "Commodore 64", "cavestory": "Cave Story",
    "channelf": "Fairchild Channel F", "coleco": "ColecoVision", "cps1": "Capcom CPS-1", "cps2": "Capcom CPS-2",
    "cps3": "Capcom CPS-3", "daphne": "Daphne (laserdisc)", "dos": "MS-DOS", "dreamcast": "Dreamcast",
    "easyrpg": "EasyRPG", "famicom": "Famicom", "fds": "Famicom Disk System", "gameandwatch": "Game & Watch",
    "gamegear": "Game Gear", "gb": "Game Boy", "gba": "Game Boy Advance", "gbc": "Game Boy Color",
    "genesis": "Genesis", "gx4000": "Amstrad GX4000", "intellivision": "Intellivision", "mame": "MAME",
    "mame2003": "MAME 2003", "mastersystem": "Master System", "megadrive": "Mega Drive", "megaduck": "Mega Duck",
    "msumd": "Mega Drive MSU-1", "msx": "MSX", "msx2": "MSX2", "n64": "Nintendo 64", "n64dd": "Nintendo 64DD",
    "naomi": "Sega Naomi", "nds": "Nintendo DS", "neogeo": "Neo Geo", "neogeocd": "Neo Geo CD",
    "nes": "NES", "ngp": "Neo Geo Pocket", "ngpc": "Neo Geo Pocket Color", "odyssey2": "Odyssey 2",
    "pcengine": "PC Engine", "pcenginecd": "PC Engine CD", "pico-8": "PICO-8", "pokemonmini": "Pokémon Mini",
    "ports": "Ports", "psp": "PSP", "psx": "PlayStation", "satellaview": "Satellaview", "saturn": "Saturn",
    "scummvm": "ScummVM", "sega32x": "Sega 32X", "segacd": "Sega CD", "sfc": "Super Famicom",
    "sg-1000": "SG-1000", "sgb": "Super Game Boy", "snes": "Super Nintendo", "snes-hacks": "Super Nintendo Hacks",
    "snesmsu1": "Super Nintendo MSU-1", "sufami": "SuFami Turbo", "supergrafx": "SuperGrafx",
    "tic80": "TIC-80", "turbografx": "TurboGrafx-16", "turbografxcd": "TurboGrafx-CD", "vectrex": "Vectrex",
    "vic20": "Commodore VIC-20", "virtualboy": "Virtual Boy", "vmac": "Macintosh", "vmu": "Dreamcast VMU",
    "wonderswan": "WonderSwan", "wonderswancolor": "WonderSwan Color", "zxspectrum": "ZX Spectrum",
}

# kind -> (title, what it means and what to do). Kinds come from health.py / health_checks.py.
KIND_INFO = {
    "no-image": ("No cover picture",
                 "The menu shows no picture for these games. Tag them 'image' (L1) and fill them on the PC."),
    "no-desc": ("No description",
                "The menu shows no text about these games. Tag them 'description' (L1) to fill them on the PC."),
    "dead-image-missing": ("Picture file missing",
                           "The menu points at a picture that is not on the card, so none is shown. Rescrape them."),
    "dead-image-empty": ("Empty picture file",
                         "The picture file is there but empty (0 bytes), a failed download. Rescrape them."),
    "blank-picture": ("Blank picture",
                      "The picture opens but shows nothing useful (one flat colour). Rescrape them."),
    "nongame": ("Not-a-game entries",
                "Entries marked ZZZ(notgame) that still show in the menu. Health > Fix can hide them."),
    "dup-title": ("Same game listed twice",
                  "One console lists the same game more than once. Open it to see every copy and tag the extras 'delete'."),
    "gamelist-halfstate": ("Half-written menu list",
                           "A console's menu list was left incomplete, so games may be missing. Health > Fix can restore the backup."),
    "dead-row": ("Menu entries with no game",
                 "The menu lists games whose files are not on the card. Health > Fix can remove the entries."),
    "hidden": ("Hidden games",
               "Games hidden from the menu on purpose. Nothing to fix; listed so you know they are there."),
    "ext-not-listed": ("Games the console cannot open",
                       "Menu entries pointing at a file type this console's emulator does not accept."),
    "ext-not-accepted": ("Files the menu never shows",
                         "Files of a type this console does not accept: they take space and never appear."),
    "ext-unused": ("File types nobody uses",
                   "The console accepts this file type but no game on the card uses it. Harmless, information only."),
    "unlisted-file": ("Games missing from the menu",
                      "Game files on the card with no menu entry: they show as a bare file name or not at all."),
    "zero-byte": ("Empty game files",
                  "Game files of 0 bytes, broken copies that cannot run. Tag them 'broken' to replace them."),
    "orphan-save": ("Saves without a game",
                    "Save files whose game is no longer on the card. Safe to ignore; they only take a little space."),
    "save-listed-as-game": ("Saves listed as games",
                            "A save file has its own menu entry as if it were a game."),
    "m3u-missing-disc": ("Playlist missing a disc",
                         "A multi-disc game's playlist (.m3u) names a disc that is not on the card."),
    "multidisc-without-m3u": ("Multi-disc game without a playlist",
                              "Each disc shows as its own game; a playlist (.m3u) would show them as one."),
    "system-unticked": ("Consoles switched off",
                        "Consoles with games that are switched off in the menu settings, so they do not show."),
    "branch-unmeasured": ("A card could not be read",
                          "One of the two cards could not be measured; it may be out. Never press Fix in this state."),
    "branch-below-1gib": ("A card is almost full",
                          "Less than 1 GB free on a card. New saves may fail; free some space."),
    "minfreespace-unread": ("Free-space reserve unknown",
                            "The cards' safety reserve could not be read, so Health cannot say it is right."),
    "minfreespace-not-300mb": ("Free-space reserve changed",
                               "The cards' safety reserve is not the 300 MB you set, so saves may fail sooner or later than expected."),
    # the kind the reports written before 2026-10-07 carry
    "minfreespace-not-1gib": ("Free-space reserve changed",
                              "The cards' safety reserve was not 1 GB, the value Health expected until 2026-10-07."),
}


def system_name(folder):
    return SYSTEM_NAMES.get(folder, folder)


# The badge beside a game's picture has about 85px: one line, always (owner 2026-09-14). A system
# missing from here falls back to its full name - these are only the ones that do not fit, plus the
# few whose short form is what people actually say (SNES, N64, PS1).
SYSTEM_SHORT = {
    "snes": "SNES", "sfc": "SFC", "n64": "N64", "psx": "PS1", "gba": "GBA", "gbc": "GBC",
    "gameandwatch": "G&W", "fds": "FDS", "virtualboy": "Virtual Boy", "pokemonmini": "Pok\u00e9 Mini",
    "mastersystem": "SMS", "sega32x": "32X", "pcenginecd": "PCE CD", "atarilynx": "Lynx",
    "intellivision": "Intv", "coleco": "Coleco", "wonderswancolor": "WS Color",
    "ngp": "NGP", "ngpc": "NGPC", "cps1": "CPS-1", "cps2": "CPS-2", "cps3": "CPS-3",
}


def short_system_name(folder):
    """The tightest name a system has - for the console badge on the games page, which gets one
    line. Everything else keeps `system_name`."""
    return SYSTEM_SHORT.get(folder) or system_name(folder)


def kind_title(kind):
    info = KIND_INFO.get(kind)
    return info[0] if info else kind.replace("-", " ").capitalize()


def kind_help(kind):
    info = KIND_INFO.get(kind)
    return info[1] if info else "A problem Health found. It has no explanation in this version of JSM yet."


def _selftest():
    assert system_name("n64") == "Nintendo 64" and system_name("mystery") == "mystery"
    assert kind_title("no-desc") == "No description" and kind_title("new-kind") == "New kind"
    assert kind_help("dup-title").startswith("One console") and kind_help("new-kind")
    for kind, (title, text) in KIND_INFO.items():
        assert title[0].isupper() and text[0].isupper() and text.endswith("."), kind
    print("labels selftest OK")
    return True


if __name__ == "__main__":
    sys.exit(0 if _selftest() else 1)
