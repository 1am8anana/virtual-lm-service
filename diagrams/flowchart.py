"""Flowchart symbols, drawn as SVG on the same page object as the data flow
diagrams.

A flowchart source places every symbol by its centre and joins the symbols
with Diagram.flow. Nothing is laid out automatically.
"""

from gane_sarson import Diagram, INK, LINE

GREY = "#E9E9E9"
NOTE_INK = "#777777"


class Flowchart(Diagram):
    def terminator(self, cx, cy, w, h, lines, fill="#FFFFFF", size=13.5):
        """Start or end: a box with round ends."""
        self.items.append(
            f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
            f'rx="{h / 2}" fill="{fill}" stroke="{INK}" stroke-width="{LINE}"/>'
        )
        self.centred_text(cx, cy, lines, size)

    def decision(self, cx, cy, w, h, lines, size=13.5):
        """A check with two answers: a diamond."""
        self.items.append(
            f'<polygon points="{cx},{cy - h / 2} {cx + w / 2},{cy} '
            f'{cx},{cy + h / 2} {cx - w / 2},{cy}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="{LINE}"/>'
        )
        self.centred_text(cx, cy, lines, size)

    def step(self, cx, cy, w, h, lines, fill="#FFFFFF", size=13.5):
        """Something that is done: a plain box."""
        self.items.append(
            f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
            f'fill="{fill}" stroke="{INK}" stroke-width="{LINE}"/>'
        )
        self.centred_text(cx, cy, lines, size)

    def note(self, right, cy, w, title, lines):
        """A table that belongs to a check: a dashed box, placed by its right
        edge and its centre height. A line that starts with two spaces is the
        continuation of the line above."""
        h = 22 + 18 + 16 * len(lines)
        x, y = right - w, cy - h / 2
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{NOTE_INK}" stroke-width="1.1" stroke-dasharray="5 4"/>'
        )
        self.text(x + 14, y + 24, title, size=12.5, anchor="start",
                  weight="bold")
        for i, line in enumerate(lines):
            indent = 16 if line.startswith("  ") else 0
            self.text(x + 14 + indent, y + 44 + 16 * i, line.strip(), size=12,
                      anchor="start")
        return h

    def link(self, a, b):
        """Joins a note to its check: a dotted line with no arrow."""
        self.items.append(
            f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" '
            f'stroke="{NOTE_INK}" stroke-width="1.3" stroke-dasharray="2 4"/>'
        )
