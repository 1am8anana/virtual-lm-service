"""Entity-relationship symbols in crow's foot notation, drawn as SVG on the
same page object as the other diagrams.

An ER diagram source places every table by hand and joins the tables with
right-angle lines. Nothing is laid out automatically.
"""

from classdiagram import ClassDiagram
from gane_sarson import INK, LINE, _rounded_path

HEAD = 32              # height of the part of a table that holds its name
ROW = 17               # height of one column of a table
SHADE = "#EFEFEF"      # behind the name of a table


def table_height(columns):
    return HEAD + ROW * len(columns) + 10


class ERDiagram(ClassDiagram):
    def table(self, x, y, w, name, columns):
        """A table: its name, and under it one line for each column. A column
        is (mark, name, what it holds). The mark is PK, FK, both or nothing.
        Returns the height."""
        h = table_height(columns)
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="{LINE}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{HEAD}" '
            f'fill="{SHADE}" stroke="{INK}" stroke-width="{LINE}"/>'
        )
        self.text(x + w / 2, y + 21, name, size=14, weight="bold")
        for i, (mark, column, holds) in enumerate(columns):
            line = y + HEAD + 18 + ROW * i
            if mark:
                self.text(x + 12, line, mark, size=10.5, anchor="start",
                          weight="bold")
            self.text(x + 54, line, column, size=12, anchor="start")
            self.text(x + 238, line, holds, size=11.5, anchor="start",
                      fill="#444444")
        return h

    def relation(self, points, start, end, dashed=False):
        """Rows of two tables belong together. start and end say how many
        rows there can be at each end of the line: "one", "zero_or_one" or
        "zero_or_many". None leaves an end without a mark."""
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.items.append(
            f'<path d="{_rounded_path(points)}" fill="none" stroke="{INK}" '
            f'stroke-width="1.3"{dash}/>'
        )
        self.end_mark(points[0], points[1], start)
        self.end_mark(points[-1], points[-2], end)

    def end_mark(self, at, towards, kind):
        """The mark at one end of a line. at is the end, on the edge of a
        table, and towards is the next point along the line."""
        if kind is None:
            return
        (x, y), (tx, ty) = at, towards
        length = ((tx - x) ** 2 + (ty - y) ** 2) ** 0.5
        ux, uy = (tx - x) / length, (ty - y) / length      # along the line
        nx, ny = -uy, ux                                    # across it

        def bar(distance):
            cx, cy = x + ux * distance, y + uy * distance
            return (f'<line x1="{cx - nx * 7}" y1="{cy - ny * 7}" '
                    f'x2="{cx + nx * 7}" y2="{cy + ny * 7}" stroke="{INK}" '
                    f'stroke-width="1.4"/>')

        def circle(distance):
            cx, cy = x + ux * distance, y + uy * distance
            return (f'<circle cx="{cx}" cy="{cy}" r="5" fill="#FFFFFF" '
                    f'stroke="{INK}" stroke-width="1.4"/>')

        if kind == "one":
            marks = bar(8) + bar(14)
        elif kind == "zero_or_one":
            marks = bar(8) + circle(19)
        elif kind == "zero_or_many":
            ax, ay = x + ux * 13, y + uy * 13
            marks = (f'<path d="M {x - nx * 7} {y - ny * 7} L {ax} {ay} '
                     f'L {x + nx * 7} {y + ny * 7}" fill="none" '
                     f'stroke="{INK}" stroke-width="1.4"/>' + circle(18))
        else:
            raise ValueError(kind)
        self.items.append(marks)
