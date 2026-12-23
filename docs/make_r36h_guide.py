"""Write docs/r36h/, the R36H guide for people who have only this repository.

The pages are copies of the device expert's pages in the owner's installation, which stay the
source: never edit docs/r36h/ by hand, change the source and run this again.

    python3 docs/make_r36h_guide.py            writes the pages
    python3 docs/make_r36h_guide.py --check    writes nothing; exit 1 when a copy differs from its source

A link to a page of the guide stays a link; a link to anything else becomes its text. The owner's
name becomes "the owner" and each console's name "console N". Run it from a clone inside the installation (workbench/rowstack).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAMING = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".rbtv", "mirror", "tech", "gaming"))
SOURCE = os.path.join(GAMING, "capabilities", "methods")
SKILL = os.path.join(GAMING, "skills", "device-expert.md")
OUT = os.path.join(HERE, "r36h")
PAGES = (
    ("setting-up-an-r36h", "Set up a console from a blank card"),
    ("r36h-boot-and-screen", "Flash the system, choose the screen driver, fix a black screen"),
    ("r36h-hardware-and-software", "The hardware, the two card slots, the Linux it runs"),
    ("reaching-an-r36h", "Connect to the console over SSH"),
    ("r36h-tools-menu", "Scripts in the Tools menu"),
    ("r36h-ports", "Ports and PortMaster"),
    ("r36h-buttons", "Buttons and hotkeys"),
    ("r36h-performance", "Speed and what the console cannot run"),
    ("r36h-emulators", "Which emulator and core runs each system"),
    ("r36h-backup-and-restore", "Back up and restore a card"),
    ("testing-an-sd-card", "Test a new or suspect SD card"),
    ("reading-a-linux-card-on-windows", "Read a Linux card on Windows"),
    ("card-safety", "What may be run on a card, and what never"),
    ("adding-games", "Add games to the library"),
    ("filling-a-card", "Put games on a card"),
)
NAMES = {name for name, _ in PAGES}
INVENTORY = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".rbtv", "config", "gaming", "inventory.json"))


def consoles():
    """The gift consoles' names, read from the installation's card registry so that none is written
    here: (1, name), (2, name)... in the registry's order."""
    import json
    with open(INVENTORY, encoding="utf-8") as fh:
        roots = json.load(fh)["roots"]
    names = []
    for spec in roots.values():
        label = spec.get("label") or ""
        if spec.get("device") == "r36h-gift" and re.fullmatch(r"[A-Z]+-SD[12]", label):
            if label[:-4] not in names:
                names.append(label[:-4])
    return tuple(enumerate(names, 1))


CONSOLES = consoles()
MARK = ("> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that "
        "start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, "
        "not in this repository.\n")


def link(match):
    text, target = match.group(1), match.group(2)
    path, _, anchor = target.partition("#")
    name = os.path.basename(path)[:-3] if path.endswith(".md") else ""
    if not path or (name in NAMES and "/" not in path):
        return match.group(0)
    if name == "device-expert" and anchor == "proof-words":
        return "[%s](README.md#proof-words)" % text
    if name == "rowstack" and "/" not in path:
        return "[%s](../../README.md)" % text
    return text


def convert(text):
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    # The consoles keep no names here: the repository is public (owner, form AC-2342, 23 Dec 2026).
    for number, name in CONSOLES:
        text = re.sub(r"\b%s-SD([12])\b" % name, r"C%d-SD\1" % number, text)
        text = re.sub(r"\b%s-sd([12])\b" % name.lower(), r"c%d-sd\1" % number, text)
        text = re.sub(r"\b%s\b" % name, "console %d" % number, text)
        text = re.sub(r"\b%s\b" % name.lower(), "console%d" % number, text)
    text = text.replace(" a Henrique ", " an owner ")
    text = re.sub(r"\bHenrique\b", "the owner", text)
    return re.sub(r"(^|[.!?:]\s+|\| |- )the owner\b", lambda m: m.group(1) + "The owner", text, flags=re.M)


def page(name):
    with open(os.path.join(SOURCE, name + ".md"), encoding="utf-8") as fh:
        text = fh.read()
    text = re.sub(r"\A---\n.*?\n---\n+", "", text, flags=re.S)
    head, _, rest = convert(text).partition("\n")
    return "%s\n\n%s%s" % (head, MARK, rest if rest.startswith("\n") else "\n" + rest)


def index():
    with open(SKILL, encoding="utf-8") as fh:
        proof = re.search(r"^## Proof words\n(.*?)(?=^## |\Z)", fh.read(), re.S | re.M).group(1)
    bullets = "\n".join(line for line in proof.splitlines() if line.startswith("- "))
    words = re.search(r"The pages say (.*?), in that reading:", proof, re.S).group(1)
    rows = "\n".join("| [%s](%s.md) |" % (what, name) for name, what in PAGES)
    return ("# The R36H guide\n\n%s\n| Page |\n|---|\n%s\n\n## Proof words\n\nThe pages say %s:\n\n%s\n"
            % (MARK, rows, words, convert(bullets)))


def main():
    check = sys.argv[1:] == ["--check"]
    if sys.argv[1:] and not check:
        sys.exit(__doc__)
    if not os.path.isdir(SOURCE):
        sys.exit("the source pages are not here: " + SOURCE)
    wanted = {name + ".md": page(name) for name in NAMES}
    wanted["README.md"] = index()
    stale = []
    for name, text in sorted(wanted.items()):
        path = os.path.join(OUT, name)
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != text:
            stale.append(name)
            if not check:
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
    stale += [n + " (no source)" for n in sorted(os.listdir(OUT)) if n not in wanted]
    print("%s: %s" % ("differs" if check else "written", ", ".join(stale) or "nothing"))
    return 1 if check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
