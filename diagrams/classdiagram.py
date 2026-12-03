"""UML class symbols, drawn as SVG on the same page object as the other
diagrams.

A class diagram source places every class by hand and joins the classes with
right-angle lines. Nothing is laid out automatically.
"""

from gane_sarson import Diagram, INK, LINE, _rounded_path

SOFT = "#777777"
OUTSIDE = "#E9E9E9"    # something that is not part of the product
MARK = "#FFF1CC"       # the store, and the mark of a part that uses it
HEAD = 34              # height of the part of a class that holds its name
REF = 14               # added to it when a small line stands under the name
ROW = 16               # height of one line of a class


def class_height(lines, ref=None):
    return HEAD + (REF if ref else 0) + ROW * len(lines) + 12


class ClassDiagram(Diagram):
    def _box(self, x, y, w, h, name, ref, head_fill):
        """The outline of a class and its name. Returns the height of the
        part that holds the name."""
        head = HEAD + (REF if ref else 0)
        filled = (
            f'<rect x="{x}" y="{y}" width="{w}" height="{head}" '
            f'fill="{head_fill}" stroke="{INK}" stroke-width="{LINE}"/>'
        ) if head_fill else ""
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="{LINE}"/>{filled}'
            f'<line x1="{x}" y1="{y + head}" x2="{x + w}" y2="{y + head}" '
            f'stroke="{INK}" stroke-width="1.2"/>'
        )
        self.text(x + w / 2, y + 22, name, size=14, weight="bold")
        if ref:
            self.text(x + w / 2, y + 38, ref, size=11.5, fill="#444444")
        return head

    def _lines(self, x, y, lines):
        for i, line in enumerate(lines):
            indent = 14 if line.startswith("  ") else 0
            self.text(x + indent, y + ROW * i, line.strip(), size=12,
                      anchor="start")

    def klass(self, x, y, w, name, lines, ref=None, head_fill=None):
        """A class: its name, and under it what it knows or does. A line that
        starts with two spaces continues the line above. ref is a small line
        under the name. Returns the height."""
        h = class_height(lines, ref)
        head = self._box(x, y, w, h, name, ref, head_fill)
        self._lines(x + 12, y + head + 19, lines)
        return h

    def wide(self, x, y, w, name, blocks, ref=None):
        """A class that is as wide as several others. Its lines stand in
        blocks side by side. Returns the height."""
        h = class_height(max(blocks, key=len), ref)
        head = self._box(x, y, w, h, name, ref, None)
        for i, block in enumerate(blocks):
            self._lines(x + 12 + i * w / len(blocks), y + head + 19, block)
        return h

    def outside(self, x, y, w, h, title, line):
        """Something outside the product that a part talks to."""
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'fill="{OUTSIDE}" stroke="{INK}" stroke-width="1.2"/>'
        )
        self.text(x + w / 2, y + h / 2 - 3, title, size=13.5, weight="bold")
        self.text(x + w / 2, y + h / 2 + 14, line, size=11.5, fill="#444444")

    def frame(self, x, y, w, h, title, fill="#FAFAFA", stroke=SOFT, centre=False):
        """A group of classes that belong together."""
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
        )
        if centre:
            self.text(x + w / 2, y + 27, title, size=15, weight="bold")
        else:
            self.text(x + 18, y + 25, title, size=14, anchor="start",
                      weight="bold")

    def uses(self, points):
        """The part at the start of the line knows the part at its end and
        calls it: a line with an open arrow at its end."""
        (x1, y1), (x2, y2) = points[-2], points[-1]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        bx, by = x2 - ux * 11, y2 - uy * 11
        self.items.append(
            f'<path d="{_rounded_path(points)}" fill="none" stroke="{INK}" '
            f'stroke-width="1.3"/>'
            f'<path d="M {bx - uy * 5} {by + ux * 5} L {x2} {y2} '
            f'L {bx + uy * 5} {by - ux * 5}" fill="none" stroke="{INK}" '
            f'stroke-width="1.3" stroke-linecap="round" '
            f'stroke-linejoin="round"/>'
        )

    def mark(self, x, y, text="uses the Store"):
        """A mark that hangs from the lower edge of a class, in place of a
        line to a class that many others use. y is that lower edge."""
        w, h, r = 104, 21, 8
        self.items.append(
            f'<path d="M {x} {y} L {x + w} {y} L {x + w} {y + h - r} '
            f'Q {x + w} {y + h} {x + w - r} {y + h} L {x + r} {y + h} '
            f'Q {x} {y + h} {x} {y + h - r} Z" fill="{MARK}" stroke="{INK}" '
            f'stroke-width="1.2"/>'
        )
        self.text(x + w / 2, y + 14.5, text, size=11.5)

    def link(self, points):
        """Two classes belong together: a plain right-angle line."""
        self.items.append(
            f'<path d="{_rounded_path(points)}" fill="none" stroke="{INK}" '
            f'stroke-width="1.3"/>'
        )

    def part(self, points):
        """The class at the end of the line is a part of the class at its
        start: a filled diamond at the start."""
        (x1, y1), (x2, y2) = points[0], points[1]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        mx, my = x1 + ux * 9, y1 + uy * 9
        tip = (x1 + ux * 18, y1 + uy * 18)
        self.link([tip] + points[1:])
        self.items.append(
            f'<polygon points="{x1},{y1} {mx - uy * 5.5},{my + ux * 5.5} '
            f'{tip[0]},{tip[1]} {mx + uy * 5.5},{my - ux * 5.5}" fill="{INK}"/>'
        )

    def label(self, x, y, lines, anchor="start"):
        """What a line means, in words."""
        self.text(x, y, lines, size=12, anchor=anchor, style="italic",
                  leading=15)

    def count(self, x, y, text, anchor="start"):
        """How many, at one end of a line."""
        self.text(x, y, text, size=12, anchor=anchor)

    def note(self, x, y, w, title, lines):
        """Rules that the lines cannot show: a dashed box."""
        h = 26 + 18 + 16 * len(lines)
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{SOFT}" stroke-width="1.1" stroke-dasharray="5 4"/>'
        )
        self.text(x + 14, y + 24, title, size=12.5, anchor="start",
                  weight="bold")
        for i, line in enumerate(lines):
            indent = 12 if line.startswith("  ") else 0
            self.text(x + 14 + indent, y + 46 + 16 * i, line.strip(), size=12,
                      anchor="start")
        return h
