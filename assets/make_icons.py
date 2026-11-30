"""Renders the games page's seven metadata icons (SPEC.md § Round 2 item 8: `grade`, `genre`, `year`,
`players`, `size`, `played` — the owner's own words: award, tag, calendar, two people, card/
cartridge, controller — and `type`, a wrench, the game type of a hack, translation, pirate,
homebrew or prototype, owner 2026-10-07) as 16x16 white-on-transparent PNGs into `icons/`. Same Playwright-screenshot
pattern as the existing `make_tiles.py`, but self-contained SVGs (no mockup.html dependency). PC
only; never deployed; overwrites only `icons/*.png`.

    python -m playwright install chromium   # once
    python make_icons.py
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "icons")
SIZE = 16

# 16x16 viewBox SVGs, plain white so ui_gpage.py can tint them per theme at draw time.
ICONS = {
    "grade": """<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
        <circle cx="8" cy="6" r="4.5" fill="none" stroke="white" stroke-width="1.4"/>
        <path d="M6 9.5 L5 15 L8 13.3 L11 15 L10 9.5 Z" fill="white"/>
    </svg>""",
    "genre": """<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
        <path d="M2 2 H9 L14 7 L9 12 H2 Z" fill="none" stroke="white" stroke-width="1.4"/>
        <circle cx="4.5" cy="4.5" r="1" fill="white"/>
    </svg>""",
    "year": """<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
        <rect x="2" y="3" width="12" height="11" rx="1" fill="none" stroke="white" stroke-width="1.4"/>
        <line x1="2" y1="6.5" x2="14" y2="6.5" stroke="white" stroke-width="1.4"/>
        <line x1="5" y1="1.3" x2="5" y2="4" stroke="white" stroke-width="1.4"/>
        <line x1="11" y1="1.3" x2="11" y2="4" stroke="white" stroke-width="1.4"/>
    </svg>""",
    "players": """<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
        <circle cx="5.3" cy="5" r="2.3" fill="white"/>
        <circle cx="11.2" cy="6.2" r="2" fill="white" opacity="0.75"/>
        <path d="M1 15 C1 11 3.3 9.3 5.3 9.3 C7.3 9.3 9.6 11 9.6 15 Z" fill="white"/>
        <path d="M8.6 15 C8.6 11.8 10 10.5 11.2 10.5 C12.6 10.5 15 12 15 15 Z" fill="white" opacity="0.75"/>
    </svg>""",
    "size": """<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
        <rect x="1.5" y="4" width="13" height="9.5" rx="1.2" fill="none" stroke="white" stroke-width="1.4"/>
        <rect x="4" y="1.3" width="4" height="3.2" fill="white"/>
        <line x1="4" y1="9.5" x2="12" y2="9.5" stroke="white" stroke-width="1.1"/>
    </svg>""",
    "played": """<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
        <path d="M4 6 H12 C14 6 14.6 8.6 13.5 10.7 C13 11.6 12 11.6 11.3 10.8 L10.4 9.6 H5.6
                 L4.7 10.8 C4 11.6 3 11.6 2.5 10.7 C1.4 8.6 2 6 4 6 Z" fill="none" stroke="white"
              stroke-width="1.4"/>
        <line x1="4.6" y1="8" x2="6.2" y2="8" stroke="white" stroke-width="1"/>
        <line x1="5.4" y1="7.2" x2="5.4" y2="8.8" stroke="white" stroke-width="1"/>
        <circle cx="10" cy="7.6" r="0.7" fill="white"/>
        <circle cx="11.3" cy="8.9" r="0.7" fill="white"/>
    </svg>""",
    "type": """<svg viewBox="0 0 16 16" xmlns="http://www.w3.org/2000/svg">
        <path d="M10.2 1.6 A3.6 3.6 0 0 0 6.2 6.4 L1.6 11 A1.7 1.7 0 0 0 4 13.4 L8.6 8.8
                 A3.6 3.6 0 0 0 13.4 4.8 L11.3 6.9 L9.4 6.4 L8.9 4.5 Z" fill="none" stroke="white"
              stroke-width="1.3" stroke-linejoin="round"/>
    </svg>""",
}

SHOW = """([svg, w, h]) => {
  document.documentElement.style.background = "transparent";
  document.body.style.background = "transparent";
  document.body.innerHTML = '<div id="icon" style="position:fixed;left:0;top:0">' + svg + "</div>";
  const el = document.querySelector("#icon svg");
  el.setAttribute("width", w); el.setAttribute("height", h);
  el.style.cssText = "display:block;width:" + w + "px;height:" + h + "px";
}"""


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": SIZE, "height": SIZE})
        page.goto("about:blank")
        for name, svg in ICONS.items():
            page.evaluate(SHOW, [svg, SIZE, SIZE])
            page.query_selector("#icon svg").screenshot(
                path=os.path.join(OUT, name + ".png"), omit_background=True)
        browser.close()
    print("%d icons in %s" % (len(ICONS), OUT))
    return len(ICONS)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
