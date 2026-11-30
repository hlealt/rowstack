"""The machine comparison table: frozen headers, strict page-fact cells, and fact detail.

`data/compare.json` is only a label map. Values are always read from the loaded machine pages;
this module never stores, edits, shortens, or synthesises a fact value.

    python -X utf8 compare.py --selftest
"""
import ctypes
import json
import os
import sys

import sdl_path
sdl_path.ensure()
import sdl2
import sdl2.sdlimage as simg

from theme import (FOOTER_H, HEADER_H, HEIGHT, SIZE_BODY, SIZE_CAPTION, WIDTH)

HERE = os.path.dirname(os.path.abspath(__file__))
COMPARE_PATH = os.path.join(HERE, "data", "compare.json")
# The first folder that exists: beside this program on the console, else Row Stack's repository in the vault
# (workbench/rowstack, five folders up from here; `../rowstack` still exists there, holding only build/).
_TILE_DIRS = (os.path.join(HERE, "..", "rowstack", "assets", "tiles"),
              os.path.join(HERE, *[".."] * 5, "workbench", "rowstack", "assets", "tiles"))
TILE_DIR = next((os.path.normpath(d) for d in _TILE_DIRS if os.path.isdir(d)), os.path.normpath(_TILE_DIRS[0]))

LABEL_W = 160
COL_W = 160
MACHINE_H = 104
ROW_H = 76
BODY_Y = HEADER_H + MACHINE_H
VISIBLE_COLS = (WIDTH - LABEL_W) // COL_W
VISIBLE_ROWS = (HEIGHT - FOOTER_H - BODY_Y) // ROW_H
MACHINE_NAMES = {
    "dreamcast": "Dreamcast",
    "famicom": "Famicom / NES",
    "gamegear": "Game Gear",
    "gba": "Game Boy Advance",
    "gbc": "Game Boy Color",
    "mastersystem": "Master System",
    "megadrive": "Mega Drive",
    "n64": "Nintendo 64",
    "neogeo": "Neo Geo",
    "snes": "Super NES",
}
MARK = 9                       # the disputed corner square, in px


def load_rows(path=COMPARE_PATH):
    with open(path, "r", encoding="utf-8") as handle:
        rows = json.load(handle)
    if not isinstance(rows, list):
        raise ValueError("compare.json must be an ordered list")
    return rows


def _fit_lines(theme, text, width, size, limit):
    lines = theme.wrap(str(text), width, size) or [""]
    if len(lines) > limit:
        lines = lines[:limit]
        lines[-1] = theme.fit(lines[-1].rstrip("…") + "…", width, size)
    return lines


class CompareScreen(object):
    """One cell at a time. The top header stays at y=40; fact headers stay at x=0."""

    def __init__(self, config_path=COMPARE_PATH):
        self.rows = load_rows(config_path)
        self.machines = []
        self.fact_indexes = {}
        self.row = self.col = self.row_top = self.col_left = 0
        self.detail = False
        self.detail_top = 0
        self._textures = {}
        self._bound_library = None

    def _ensure(self, state):
        library = state.get("library") if isinstance(state, dict) else state.library
        if library is self._bound_library:
            return
        self._bound_library = library
        self.machines = [machine for machine, _ in library.index_machines()]
        self.fact_indexes = {
            page["id"]: {fact.get("label"): fact for fact in page.get("facts") or []}
            for page in self.machines
        }
        self.row = min(self.row, max(0, len(self.rows) - 1))
        self.col = min(self.col, max(0, len(self.machines) - 1))
        self._reveal()

    def cell(self, row=None, col=None):
        row = self.row if row is None else row
        col = self.col if col is None else col
        machine = self.machines[col]
        label = self.rows[row].get("labels", {}).get(machine["id"])
        fact = self.fact_indexes[machine["id"]].get(label) if label else None
        if not fact:
            # The maker is on every machine page, in `timeline.maker`, even where no fact row repeats
            # it. Reading it there is not inventing a fact. Without this the table's FIRST row was
            # blank for eight of the ten machines.
            maker = (machine.get("timeline") or {}).get("maker") if self.rows[row].get("id") == "maker" else None
            return {"machine": machine, "row": self.rows[row], "label": "timeline.maker" if maker else None,
                    "fact": None, "value": str(maker) if maker else "—", "disputed": False}
        versions = fact.get("versions") or []
        value = versions[0].get("figure", "") if versions else fact.get("value", "")
        return {"machine": machine, "row": self.rows[row], "label": label, "fact": fact,
                "value": str(value), "disputed": bool(versions)}

    @staticmethod
    def grid_text(cell):
        return cell["value"]

    def _reveal(self):
        if self.col < self.col_left:
            self.col_left = self.col
        elif self.col >= self.col_left + VISIBLE_COLS:
            self.col_left = self.col - VISIBLE_COLS + 1
        if self.row < self.row_top:
            self.row_top = self.row
        elif self.row >= self.row_top + VISIBLE_ROWS:
            self.row_top = self.row - VISIBLE_ROWS + 1

    def _page_columns(self, direction):
        self.col = min(max(0, self.col + direction * VISIBLE_COLS), len(self.machines) - 1)
        if direction > 0:
            self.col_left = self.col
        else:
            self.col_left = max(0, self.col - VISIBLE_COLS + 1)
        self._reveal()

    def handle(self, button, state):
        self._ensure(state)
        key = (button or "").lower()
        if self.detail:
            if key == "b":
                self.detail, self.detail_top = False, 0
            elif key == "up":
                self.detail_top = max(0, self.detail_top - 1)
            elif key == "down":
                self.detail_top += 1
            return None
        if key == "b":
            return "back"
        if key == "a":
            self.detail, self.detail_top = True, 0
        elif key == "left":
            self.col = max(0, self.col - 1)
        elif key == "right":
            self.col = min(len(self.machines) - 1, self.col + 1)
        elif key == "up":
            self.row = max(0, self.row - 1)
        elif key == "down":
            self.row = min(len(self.rows) - 1, self.row + 1)
        elif key in ("l", "r"):
            self._page_columns(1 if key == "r" else -1)
            return None
        self._reveal()
        return None

    def layout(self):
        """Coordinates and visible ranges. Frozen-axis assertions use this directly."""
        return {
            "corner": (0, HEADER_H, LABEL_W, MACHINE_H),
            "column_y": HEADER_H,
            "row_x": 0,
            "columns": range(self.col_left, min(len(self.machines), self.col_left + VISIBLE_COLS)),
            "rows": range(self.row_top, min(len(self.rows), self.row_top + VISIBLE_ROWS)),
        }

    def hints(self):
        if self.detail:
            return [("B", "table"), ("Y", "find"), ("X", "trail")]
        # The disputed-mark legend lives in the footer with the button legend (owner, review 4).
        return [("B", "back"), ("A", "detail"), ("L/R", "page"),
                ("Y", "find"), ("X", "trail"), ("■", "disputed", "link")]

    def draw(self, theme, state):
        self._ensure(state)
        if self.detail:
            self._draw_detail(theme)
        else:
            self._draw_grid(theme)

    def _draw_grid(self, theme):
        theme.fill(0, 0, WIDTH, HEIGHT, "background")
        visible = self.layout()

        for vr, ri in enumerate(visible["rows"]):
            y = BODY_Y + vr * ROW_H
            if ri % 2:
                theme.fill(0, y, WIDTH, ROW_H, "surface")
            for vc, ci in enumerate(visible["columns"]):
                x = LABEL_W + vc * COL_W
                selected = ri == self.row and ci == self.col
                if selected:
                    theme.fill(x + 1, y + 1, COL_W - 2, ROW_H - 2, "link_hi_bg")
                cell = self.cell(ri, ci)
                # A disputed figure gets a corner mark rather than a "DISPUTED ·" prefix: the prefix
                # used most of a two-line cell, so the figure itself was cut off. The detail (A) says
                # it in words and lists every version.
                mark_w = MARK + 6 if cell["disputed"] else 0
                if cell["disputed"]:
                    theme.fill(x + COL_W - MARK - 4, y + 4, MARK, MARK, "link")
                lines = _fit_lines(theme, self.grid_text(cell), COL_W - 12 - mark_w, SIZE_CAPTION, 2)
                color = "link_hi" if selected else "body"
                for n, line in enumerate(lines):
                    theme.draw_text(line, x + 6, y + 8 + n * theme.line_h(SIZE_CAPTION),
                                    SIZE_CAPTION, color)
                theme.fill(x, y + ROW_H - 1, COL_W, 1, "rule")
                theme.fill(x + COL_W - 1, y, 1, ROW_H, "rule")

        # Frozen fact-name column: x never changes; its contents follow vertical body movement.
        for vr, ri in enumerate(visible["rows"]):
            y = BODY_Y + vr * ROW_H
            if ri == self.row:
                theme.fill(0, y, LABEL_W, ROW_H, "surface")
                theme.fill(0, y, 4, ROW_H, "link")
            lines = _fit_lines(theme, self.rows[ri]["name"], LABEL_W - 18, SIZE_CAPTION, 2)
            for n, line in enumerate(lines):
                theme.draw_text(line, 10, y + 10 + n * theme.line_h(SIZE_CAPTION), SIZE_CAPTION,
                                "link" if ri == self.row else "body")
            theme.fill(0, y + ROW_H - 1, LABEL_W, 1, "rule")
            theme.fill(LABEL_W - 1, y, 1, ROW_H, "rule")

        # Frozen machine row: y never changes; its contents follow horizontal body movement.
        for vc, ci in enumerate(visible["columns"]):
            x = LABEL_W + vc * COL_W
            selected = ci == self.col
            theme.fill(x, HEADER_H, COL_W, MACHINE_H, "surface" if selected else "background")
            if selected:
                theme.fill(x, HEADER_H + MACHINE_H - 4, COL_W, 4, "link")
            machine = self.machines[ci]
            self._draw_picture(theme, machine["id"], x + 6, HEADER_H + 4, COL_W - 12, 67)
            name = MACHINE_NAMES.get(machine["id"], machine.get("title") or machine["id"])
            fitted = theme.fit(name, COL_W - 12, SIZE_CAPTION)
            tx = x + (COL_W - theme.measure(fitted, SIZE_CAPTION)) // 2
            theme.draw_text(fitted, tx, HEADER_H + 76, SIZE_CAPTION, "link" if selected else "body")
            theme.fill(x + COL_W - 1, HEADER_H, 1, MACHINE_H, "rule")

        theme.fill(0, HEADER_H, LABEL_W, MACHINE_H, "surface")
        theme.draw_text("FACT", 10, HEADER_H + 38, SIZE_BODY, "header")
        theme.fill(LABEL_W - 1, HEADER_H, 1, MACHINE_H, "rule")
        theme.fill(0, BODY_Y - 1, WIDTH, 1, "rule")
        theme.draw_header("COMPARE", "%d/%d · %d/%d" %
                          (self.row + 1, len(self.rows), self.col + 1, len(self.machines)))
        theme.draw_footer(self.hints())

    def _draw_picture(self, theme, machine_id, x, y, w, h):
        entry = self._textures.get(machine_id)
        if entry is None:
            path = os.path.join(TILE_DIR, "console-%s.png" % machine_id)
            texture = simg.IMG_LoadTexture(theme.renderer, path.encode("utf-8"))
            if texture:
                tw, th = ctypes.c_int(), ctypes.c_int()
                sdl2.SDL_QueryTexture(texture, None, None, ctypes.byref(tw), ctypes.byref(th))
                entry = (texture, tw.value, th.value)
            else:
                entry = (None, 0, 0)
            self._textures[machine_id] = entry
        texture, tw, th = entry
        if not texture or not tw or not th:
            theme.draw_text("No picture", x + 8, y + 20, SIZE_CAPTION, "dim")
            return
        scale = min(w / float(tw), h / float(th))
        dw, dh = max(1, int(round(tw * scale))), max(1, int(round(th * scale)))
        target = sdl2.SDL_Rect(x + (w - dw) // 2 + theme.origin_x, y + (h - dh) // 2, dw, dh)
        sdl2.SDL_RenderCopy(theme.renderer, texture, None, target)

    def _detail_lines(self, theme):
        cell = self.cell()
        fact = cell["fact"]
        items = []

        def add(text, color="body"):
            if text == "":
                items.append(("", color))
                return
            items.extend((line, color) for line in theme.wrap(str(text), WIDTH - 32, SIZE_BODY))

        add(cell["row"]["name"] + " · " + MACHINE_NAMES.get(cell["machine"]["id"], cell["machine"]["title"]),
            "link")
        if not fact:
            add("")
            add("Not on this machine's page.", "dim")
            return items
        add("")
        if fact.get("versions"):
            add("DISPUTED — the page preserves every version.", "link")
            for number, version in enumerate(fact["versions"], 1):
                add("")
                add("Version %d" % number, "link")
                add(version.get("figure") or "—")
                add("Who: " + (version.get("who") or "—"), "dim")
                add("When: " + str(version.get("when") or "—"), "dim")
                add("Sheet: " + (version.get("sheet") or "—"), "dim")
        else:
            add("Value", "link")
            add(fact.get("value") or "—")
            add("")
            add("Note", "link")
            add(fact.get("note") or "—", "dim")
            add("")
            add("Sheet", "link")
            add(fact.get("sheet") or "—", "dim")
        return items

    def _draw_detail(self, theme):
        theme.fill(0, 0, WIDTH, HEIGHT, "background")
        lines = self._detail_lines(theme)
        y0 = HEADER_H + 10
        line_h = theme.line_h(SIZE_BODY)
        visible = (HEIGHT - FOOTER_H - y0) // line_h
        self.detail_top = min(max(0, self.detail_top), max(0, len(lines) - visible))
        for n, (text, color) in enumerate(lines[self.detail_top:self.detail_top + visible]):
            theme.draw_text(text, 16, y0 + n * line_h, SIZE_BODY, color)
        cell = self.cell()
        theme.draw_header("COMPARE · DETAIL", MACHINE_NAMES.get(cell["machine"]["id"], cell["machine"]["title"]))
        theme.draw_scrollbar(self.detail_top, visible, len(lines))
        theme.draw_footer(self.hints())

    def free(self):
        for texture, _, _ in self._textures.values():
            if texture:
                sdl2.SDL_DestroyTexture(texture)
        self._textures.clear()


def _selftest():
    from library import Library
    from theme import Theme

    library = Library(rowstack_data=os.path.join(HERE, "no-such-rowstack")).load(os.path.join(HERE, "data"))
    state = {"library": library}
    screen = CompareScreen()
    screen._ensure(state)

    assert len(screen.machines) == 10, len(screen.machines)
    assert len(screen.rows) == 18 and len({row["id"] for row in screen.rows}) == 18
    machine_ids = {machine["id"] for machine in screen.machines}
    assert machine_ids == set(MACHINE_NAMES), machine_ids ^ set(MACHINE_NAMES)
    used = {machine_id: set() for machine_id in machine_ids}
    for row in screen.rows:
        assert set(row) == {"id", "name", "labels"} and row["name"]
        assert set(row["labels"]) <= machine_ids
        for machine_id, label in row["labels"].items():
            assert label in screen.fact_indexes[machine_id], (machine_id, row["id"], label)
            assert label not in used[machine_id], (machine_id, label, "mapped twice")
            used[machine_id].add(label)

    filled = disputed = timeline_makers = 0
    for ri in range(len(screen.rows)):
        for ci in range(len(screen.machines)):
            cell = screen.cell(ri, ci)
            if not cell["fact"]:
                if cell["label"] == "timeline.maker":        # read from the page, not invented
                    assert cell["value"] == cell["machine"]["timeline"]["maker"]
                    timeline_makers += 1
                else:
                    assert cell["value"] == "—"
                continue
            filled += 1
            fact = cell["fact"]
            page_fact = screen.fact_indexes[cell["machine"]["id"]][cell["label"]]
            assert fact is page_fact
            if fact.get("versions"):
                disputed += 1
                assert cell["disputed"]
                assert screen.grid_text(cell) == str(fact["versions"][0]["figure"])
            else:
                assert screen.grid_text(cell) == str(fact["value"])
    assert (filled, len(screen.rows) * len(screen.machines) - filled) == (140, 40)
    assert disputed > 0

    # Both body axes move while the frozen axes retain their exact screen coordinates.
    fixed = screen.layout()
    assert (fixed["corner"], fixed["column_y"], fixed["row_x"]) == ((0, 40, 160, 104), 40, 0)
    screen.handle("r", state)
    for _ in range(6):
        screen.handle("down", state)
    moved = screen.layout()
    assert screen.col == VISIBLE_COLS and screen.col_left == VISIBLE_COLS
    assert screen.row == 6 and screen.row_top > 0
    assert (moved["corner"], moved["column_y"], moved["row_x"]) == \
           (fixed["corner"], fixed["column_y"], fixed["row_x"])
    assert list(moved["columns"]) != list(fixed["columns"])
    assert list(moved["rows"]) != list(fixed["rows"])

    # A opens detail; B closes only the detail; the next B returns to the opener.
    screen.row = next(i for i, row in enumerate(screen.rows) if row["id"] == "units-worldwide")
    screen.col = next(i for i, machine in enumerate(screen.machines) if machine["id"] == "famicom")
    screen._reveal()
    assert screen.cell()["disputed"]
    assert screen.handle("a", state) is None and screen.detail
    assert screen.handle("b", state) is None and not screen.detail
    assert screen.handle("b", state) == "back"

    # A real renderer loads all ten read-only console pictures and draws grid, scroll, and detail.
    surf = sdl2.SDL_CreateRGBSurfaceWithFormat(0, WIDTH, HEIGHT, 32, sdl2.SDL_PIXELFORMAT_RGBA32)
    renderer = sdl2.SDL_CreateSoftwareRenderer(surf)
    assert renderer
    simg.IMG_Init(simg.IMG_INIT_PNG)
    theme = Theme(renderer)
    screen.row = screen.col = screen.row_top = screen.col_left = 0
    screen.draw(theme, state)
    screen.handle("r", state)
    for _ in range(7):
        screen.handle("down", state)
    screen.draw(theme, state)
    screen.row = next(i for i, row in enumerate(screen.rows) if row["id"] == "units-worldwide")
    screen.col = next(i for i, machine in enumerate(screen.machines) if machine["id"] == "famicom")
    screen.detail = True
    screen.draw(theme, state)
    assert all(os.path.isfile(os.path.join(TILE_DIR, "console-%s.png" % machine_id)) for machine_id in machine_ids)
    assert len(screen._textures) >= VISIBLE_COLS
    screen.free()
    theme.close()
    sdl2.SDL_DestroyRenderer(renderer)
    sdl2.SDL_FreeSurface(surf)
    simg.IMG_Quit()
    print("compare.py selftest OK - 18 rows, %d filled, %d blank, %d disputed" %
          (filled, 180 - filled, disputed))


if __name__ == "__main__" and "--selftest" in sys.argv:
    _selftest()
