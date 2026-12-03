"""UML sequence symbols, drawn as SVG on the same page object as the other
diagrams.

A sequence diagram source places every lifeline and every message by hand.
Time runs down the page. Nothing is laid out automatically.
"""

from gane_sarson import Diagram, INK, LINE

SOFT = "#777777"
OUTSIDE = "#E9E9E9"    # something that is not part of the product


def _width(lines, size=12):
    """About how wide the longest of these lines is drawn."""
    return max(len(line) for line in lines) * size * 0.5 + 12


class SequenceDiagram(Diagram):
    def head(self, cx, cy, w, h, name, sub=None, outside=False):
        """The top of a lifeline: who or what takes part."""
        fill = OUTSIDE if outside else "#FFFFFF"
        self.items.append(
            f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
            f'fill="{fill}" stroke="{INK}" stroke-width="{LINE}"/>'
        )
        self.text(cx, cy - 3 if sub else cy + 5, name, size=13.5, weight="bold")
        if sub:
            self.text(cx, cy + 14, sub, size=11.5, fill="#444444")

    def lifeline(self, x, y1, y2):
        """The time during which a participant is there."""
        self.items.append(
            f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{SOFT}" '
            f'stroke-width="1.2" stroke-dasharray="5 5"/>'
        )

    def _badge(self, x, y, number):
        self.items.append(
            f'<circle cx="{x}" cy="{y}" r="10" fill="#FFFFFF" stroke="{INK}" '
            f'stroke-width="1.2"/>'
        )
        self.text(x, y + 4, str(number), size=11, weight="bold")

    def _label(self, cx, y, lines):
        """The words of a message, above its line, on a white ground so that
        a lifeline behind them does not run through the letters."""
        if isinstance(lines, str):
            lines = [lines]
        w, h = _width(lines), 14 * len(lines) + 3
        top = y - 7 - h
        self.items.append(
            f'<rect x="{cx - w / 2}" y="{top}" width="{w}" height="{h}" '
            f'fill="#FFFFFF"/>'
        )
        self.text(cx, top + 12, lines, size=12, leading=14)

    def _arrow(self, x1, x2, y, lines, number, dashed):
        way = 1 if x2 > x1 else -1
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.items.append(
            f'<line x1="{x1}" y1="{y}" x2="{x2 - way * (0 if dashed else 9)}" '
            f'y2="{y}" stroke="{INK}" stroke-width="1.4"{dash}/>'
        )
        back = x2 - way * 11
        if dashed:
            self.items.append(
                f'<path d="M {back} {y - 5} L {x2} {y} L {back} {y + 5}" '
                f'fill="none" stroke="{INK}" stroke-width="1.4" '
                f'stroke-linecap="round" stroke-linejoin="round"/>'
            )
        else:
            self.items.append(
                f'<polygon points="{back},{y - 5} {x2},{y} {back},{y + 5}" '
                f'fill="{INK}"/>'
            )
        self._label((x1 + x2) / 2, y, lines)
        if number is not None:
            self._badge(x1 + way * 24, y, number)

    def call(self, x1, x2, y, lines, number=None):
        """One participant asks, calls or sends: a line with a filled arrow."""
        self._arrow(x1, x2, y, lines, number, dashed=False)

    def answer(self, x1, x2, y, lines, number=None):
        """An answer comes back: a dashed line with an open arrow."""
        self._arrow(x1, x2, y, lines, number, dashed=True)

    def own(self, x, y, w, lines, number=None):
        """Something a participant does by itself: a box on its lifeline."""
        if isinstance(lines, str):
            lines = [lines]
        h = 14 * len(lines) + 16
        self.items.append(
            f'<rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" '
            f'rx="8" fill="#FFFFFF" stroke="{INK}" stroke-width="1.2"/>'
        )
        self.text(x, y - h / 2 + 20, lines, size=12, leading=14)
        if number is not None:
            self._badge(x - w / 2, y, number)

    def _condition(self, x, y, text):
        if not text:
            return
        w = _width([text])
        self.items.append(
            f'<rect x="{x}" y="{y - 13}" width="{w}" height="18" fill="#FFFFFF"/>'
        )
        self.text(x + 6, y, text, size=12, anchor="start", weight="bold")

    def fragment(self, x, y, w, h, tag, condition):
        """A frame around steps that happen only in the case that is named."""
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" '
            f'stroke="{INK}" stroke-width="1.2"/>'
            f'<path d="M {x} {y} L {x + 46} {y} L {x + 46} {y + 14} '
            f'L {x + 38} {y + 22} L {x} {y + 22} Z" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="1.2"/>'
        )
        self.text(x + 21, y + 15, tag, size=12, weight="bold")
        self._condition(x + 54, y + 16, condition)

    def ref(self, x, y, w, h, lines):
        """Steps that are drawn in another diagram: a frame marked "ref"."""
        if isinstance(lines, str):
            lines = [lines]
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="1.2"/>'
            f'<path d="M {x} {y} L {x + 46} {y} L {x + 46} {y + 14} '
            f'L {x + 38} {y + 22} L {x} {y + 22} Z" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="1.2"/>'
        )
        self.text(x + 21, y + 15, "ref", size=12, weight="bold")
        first = y + h / 2 + 4 - 7 * (len(lines) - 1)
        self.text(x + w / 2, first, lines, size=12.5, leading=14)

    def note(self, x, y, w, title, lines):
        """What the arrows cannot show: a dashed box. A line that starts
        with two spaces is set in a little. Returns the height."""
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

    def divider(self, x, w, y, condition):
        """Between the cases of a frame."""
        self.items.append(
            f'<line x1="{x}" y1="{y}" x2="{x + w}" y2="{y}" stroke="{INK}" '
            f'stroke-width="1.2" stroke-dasharray="7 5"/>'
        )
        self._condition(x + 54, y + 20, condition)
