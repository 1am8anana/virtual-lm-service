"""Draws Gane & Sarson data flow diagrams as SVG.

A diagram source is a short Python file that places symbols on the page and
joins them with flows. Coordinates are in pixels, x to the right and y down.
Nothing is laid out automatically: the source decides where everything goes.
"""

from xml.sax.saxutils import escape

FONT = "Helvetica, Arial, 'Liberation Sans', FreeSans, sans-serif"
INK = "#111111"
SHADOW = "#F2C14E"
SHADOW_OFFSET = 7
LINE = 1.6
ARROW_LENGTH = 11
ARROW_HALF_WIDTH = 4.5
CORNER = 8


class Diagram:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.items = []

    # ---- text -----------------------------------------------------------

    def text(self, x, y, lines, size=12.5, anchor="middle", weight="normal",
             style="normal", fill=INK, leading=None):
        """Writes one or more lines. y is the baseline of the first line."""
        if isinstance(lines, str):
            lines = lines.split("\n")
        leading = leading or round(size * 1.2, 1)
        for i, line in enumerate(lines):
            self.items.append(
                f'<text x="{x}" y="{y + i * leading}" font-size="{size}" '
                f'text-anchor="{anchor}" font-weight="{weight}" '
                f'font-style="{style}" fill="{fill}">{escape(line)}</text>'
            )

    def centred_text(self, cx, cy, lines, size, **kw):
        """Writes lines so that the block is centred on cy."""
        if isinstance(lines, str):
            lines = lines.split("\n")
        leading = kw.pop("leading", None) or round(size * 1.2, 1)
        first = cy - (len(lines) - 1) * leading / 2 + size * 0.35
        self.text(cx, first, lines, size=size, leading=leading, **kw)

    # ---- symbols --------------------------------------------------------

    def entity(self, x, y, w, h, letter, name, note=None, name_size=15.5,
               repeated=False):
        """External entity: a square with a shadow, a letter and a name.

        repeated marks an entity that is drawn more than once on the page,
        with a line across its lower right corner.
        """
        o = SHADOW_OFFSET
        self.items.append(
            f'<rect x="{x - o}" y="{y - o}" width="{w}" height="{h}" '
            f'fill="{SHADOW}" stroke="{INK}" stroke-width="{LINE}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'fill="#FFFFFF" stroke="{INK}" stroke-width="{LINE}"/>'
        )
        self.text(x + 9, y + 18, letter, size=13, anchor="start",
                  weight="bold", style="italic")
        cy = y + h / 2 - (9 if note else 0)
        self.centred_text(x + w / 2, cy, name, name_size, weight="bold",
                          style="italic")
        if repeated:
            self.items.append(
                f'<line x1="{x + w - 20}" y1="{y + h}" x2="{x + w}" '
                f'y2="{y + h - 20}" stroke="{INK}" stroke-width="1.3"/>'
            )
        if note:
            names = name.split("\n")
            below = cy + len(names) * 9.5 + 14
            self.text(x + w / 2, below, note, size=11.5, fill="#333333")

    def process(self, x, y, w, h, number, name, place=None, name_size=14,
                fill="#FFFFFF"):
        """Process: a rounded box. Number on top, name, and where it runs.

        fill shades a process that is not part of this diagram.
        """
        band = 28
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
            f'fill="{fill}" stroke="{INK}" stroke-width="{LINE}"/>'
            f'<line x1="{x}" y1="{y + band}" x2="{x + w}" y2="{y + band}" '
            f'stroke="{INK}" stroke-width="1.2"/>'
        )
        self.text(x + w / 2, y + 19, number, size=13.5, style="italic")
        bottom = y + h
        if place:
            lines = place.split("\n")
            foot = 14 + 14 * len(lines)
            self.items.append(
                f'<line x1="{x}" y1="{bottom - foot}" x2="{x + w}" '
                f'y2="{bottom - foot}" stroke="{INK}" stroke-width="1.2"/>'
            )
            self.text(x + w / 2, bottom - foot + 18, lines, size=11.5,
                      style="italic", leading=14)
            bottom -= foot
        self.centred_text(x + w / 2, (y + band + bottom) / 2, name, name_size)

    def store(self, x, y, w, h, ident, name, repeated=False):
        """Data store: a box open on the right, with its id in a cell.

        repeated marks a store that is drawn more than once on the page,
        with a second bar at its left end.
        """
        cell = 40
        self.items.append(
            f'<path d="M {x + w} {y} L {x} {y} L {x} {y + h} L {x + w} {y + h}" '
            f'fill="#FFFFFF" stroke="{INK}" stroke-width="{LINE}"/>'
            f'<line x1="{x + cell}" y1="{y}" x2="{x + cell}" y2="{y + h}" '
            f'stroke="{INK}" stroke-width="1.2"/>'
        )
        if repeated:
            self.items.append(
                f'<line x1="{x + 6}" y1="{y}" x2="{x + 6}" y2="{y + h}" '
                f'stroke="{INK}" stroke-width="1.2"/>'
            )
        left = x + (6 if repeated else 0)
        self.centred_text((left + x + cell) / 2, y + h / 2, ident, 13)
        self.centred_text(x + cell + 10, y + h / 2, name, 13.5, anchor="start")

    # ---- flows ----------------------------------------------------------

    def flow(self, points, label=None, side="above", at=0, dashed=False,
             colour=INK):
        """Data flow: a right-angle line through the points, with an arrow.

        label  the data the flow carries. Use "\\n" to break lines.
        at     which segment carries the label, counted from 0.
        side   "above" or "below" a horizontal segment,
               "left" or "right" of a vertical one.
        dashed draws a flow that lies outside the product.
        """
        (x1, y1), (x2, y2) = points[-2], points[-1]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        bx, by = x2 - ux * ARROW_LENGTH, y2 - uy * ARROW_LENGTH
        path_points = points[:-1] + [(x2 - ux * (ARROW_LENGTH - 1),
                                      y2 - uy * (ARROW_LENGTH - 1))]
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        self.items.append(
            f'<path d="{_rounded_path(path_points)}" fill="none" '
            f'stroke="{colour}" stroke-width="{LINE}"{dash}/>'
            f'<polygon points="{x2},{y2} '
            f'{bx - uy * ARROW_HALF_WIDTH},{by + ux * ARROW_HALF_WIDTH} '
            f'{bx + uy * ARROW_HALF_WIDTH},{by - ux * ARROW_HALF_WIDTH}" '
            f'fill="{colour}"/>'
        )
        if label:
            self._flow_label(points[at], points[at + 1], label, side, colour)

    def _flow_label(self, a, b, label, side, colour):
        lines = label.split("\n")
        size, leading = 12.5, 15
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        kw = dict(size=size, style="italic", leading=leading, fill=colour)
        if side == "above":
            self.text(mx, my - 7 - (len(lines) - 1) * leading, lines, **kw)
        elif side == "below":
            self.text(mx, my + 17, lines, **kw)
        else:
            first = my - (len(lines) - 1) * leading / 2 + size * 0.35
            if side == "left":
                self.text(mx - 9, first, lines, anchor="end", **kw)
            else:
                self.text(mx + 9, first, lines, anchor="start", **kw)

    # ---- output ---------------------------------------------------------

    def raw(self, svg):
        self.items.append(svg)

    def svg(self):
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}" '
            f'font-family="{FONT}">\n'
            f'<rect width="{self.width}" height="{self.height}" fill="#FFFFFF"/>\n'
            + "\n".join(self.items) + "\n</svg>\n"
        )

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.svg())


def _rounded_path(points):
    """A path through the points, with each right-angle corner rounded."""
    d = [f"M {points[0][0]} {points[0][1]}"]
    for i in range(1, len(points) - 1):
        (px, py), (x, y), (nx, ny) = points[i - 1], points[i], points[i + 1]
        r_in = min(CORNER, (abs(x - px) + abs(y - py)) / 2)
        r_out = min(CORNER, (abs(nx - x) + abs(ny - y)) / 2)
        ix = x - r_in * _sign(x - px)
        iy = y - r_in * _sign(y - py)
        ox = x + r_out * _sign(nx - x)
        oy = y + r_out * _sign(ny - y)
        d.append(f"L {ix} {iy} Q {x} {y} {ox} {oy}")
    d.append(f"L {points[-1][0]} {points[-1][1]}")
    return " ".join(d)


def _sign(v):
    return (v > 0) - (v < 0)
