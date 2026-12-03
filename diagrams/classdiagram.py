"""UML class symbols, drawn as SVG on the same page object as the other
diagrams.

A class diagram source places every class by hand and joins the classes with
right-angle lines. Nothing is laid out automatically.
"""

from gane_sarson import Diagram, INK, LINE, _rounded_path

SOFT = "#777777"
HEAD = 34              # height of the part of a class that holds its name
ROW = 16               # height of one line of a class


def class_height(lines):
    return HEAD + ROW * len(lines) + 12


class ClassDiagram(Diagram):
    def klass(self, x, y, w, name, lines):
        """A class: its name, and under it what it knows. A line that starts
        with two spaces continues the line above. Returns the height."""
        h = class_height(lines)
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="{LINE}"/>'
            f'<line x1="{x}" y1="{y + HEAD}" x2="{x + w}" y2="{y + HEAD}" '
            f'stroke="{INK}" stroke-width="1.2"/>'
        )
        self.text(x + w / 2, y + 22, name, size=14, weight="bold")
        for i, line in enumerate(lines):
            indent = 14 if line.startswith("  ") else 0
            self.text(x + 12 + indent, y + HEAD + 19 + ROW * i, line.strip(),
                      size=12, anchor="start")
        return h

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
