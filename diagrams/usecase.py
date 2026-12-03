"""UML use case symbols, drawn as SVG on the same page object as the other
diagrams.

A use case diagram source places every symbol by hand and joins them with
straight lines. Nothing is laid out automatically.
"""

from gane_sarson import Diagram, INK, LINE

SOFT = "#777777"       # frames
HAND = "#FFF1CC"       # a use case that is done by hand in a view


class UseCaseDiagram(Diagram):
    def actor(self, cx, top, name, note=None):
        """An actor: a stick figure with its name under it. Returns the
        height at which lines should meet the figure."""
        head = 11
        neck, hip, feet = top + 2 * head, top + 54, top + 80
        arms = top + 34
        self.items.append(
            f'<circle cx="{cx}" cy="{top + head}" r="{head}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="{LINE}"/>'
            f'<path d="M {cx} {neck} L {cx} {hip} M {cx - 19} {arms} '
            f'L {cx + 19} {arms} M {cx} {hip} L {cx - 15} {feet} '
            f'M {cx} {hip} L {cx + 15} {feet}" fill="none" stroke="{INK}" '
            f'stroke-width="{LINE}" stroke-linecap="round"/>'
        )
        self.text(cx, feet + 20, name, size=13.5, weight="bold")
        if note:
            self.text(cx, feet + 37, note, size=11.5, fill="#444444",
                      leading=14)
        return arms

    def boundary(self, x, y, w, h, title):
        """The system boundary: what is inside is the product."""
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="{LINE}"/>'
        )
        self.text(x + w / 2, y + 27, title, size=15, weight="bold")

    def group(self, x, y, w, h, title, covers):
        """A group of use cases, with the features it covers."""
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" '
            f'fill="#FAFAFA" stroke="{SOFT}" stroke-width="1.3"/>'
        )
        self.text(x + 18, y + 25, title, size=14, anchor="start", weight="bold")
        self.text(x + 18, y + 42, covers, size=12, anchor="start",
                  fill="#444444")

    def use_case(self, cx, cy, w, h, name, how, fill="#FFFFFF"):
        """A use case: an oval with its name and, smaller, how it is done."""
        self.items.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{w / 2}" ry="{h / 2}" '
            f'fill="{fill}" stroke="{INK}" stroke-width="{LINE}"/>'
        )
        names, hows = name.split("\n"), how.split("\n")
        block = 16 * len(names) + 14 * len(hows)
        top = cy - block / 2
        self.text(cx, top + 12.5, names, size=13.5, leading=16)
        self.text(cx, top + 16 * len(names) + 11, hows, size=11.5,
                  style="italic", fill="#444444", leading=14)

    def association(self, a, b):
        """An actor takes part in a use case: a plain line."""
        self.items.append(
            f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" '
            f'stroke="{INK}" stroke-width="1.3"/>'
        )

    def dependency(self, a, b):
        """Include or extend: a dashed line from a to b with an open arrow."""
        (x1, y1), (x2, y2) = a, b
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        bx, by = x2 - ux * 11, y2 - uy * 11
        self.items.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" '
            f'stroke-width="1.3" stroke-dasharray="6 4"/>'
            f'<path d="M {bx - uy * 5} {by + ux * 5} L {x2} {y2} '
            f'L {bx + uy * 5} {by - ux * 5}" fill="none" stroke="{INK}" '
            f'stroke-width="1.3" stroke-linecap="round"/>'
        )
