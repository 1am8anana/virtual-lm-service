"""UML deployment symbols, drawn as SVG on the same page object as the other
diagrams.

A deployment diagram source places every machine, and everything that runs
on it, by hand. Nothing is laid out automatically.
"""

from classdiagram import OUTSIDE, SOFT, ClassDiagram
from gane_sarson import INK, LINE

DEPTH = 12             # how far the top and the side of a machine stand back
FACE = "#EFEFEF"       # the top and the side of a machine


class DeploymentDiagram(ClassDiagram):
    def node(self, x, y, w, h, name, sub=None, centre=False):
        """A machine, or a place where programs run: a box with depth.

        x, y, w and h are its front. The name stands at its top left, or in
        its middle when centre is set.
        """
        d = DEPTH
        self.items.append(
            f'<polygon points="{x},{y} {x + d},{y - d} {x + w + d},{y - d} '
            f'{x + w},{y}" fill="{FACE}" stroke="{INK}" stroke-width="{LINE}" '
            f'stroke-linejoin="round"/>'
            f'<polygon points="{x + w},{y} {x + w + d},{y - d} '
            f'{x + w + d},{y + h - d} {x + w},{y + h}" fill="{FACE}" '
            f'stroke="{INK}" stroke-width="{LINE}" stroke-linejoin="round"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" '
            f'stroke="{INK}" stroke-width="{LINE}"/>'
        )
        if centre:
            cy = y + h / 2
            self.text(x + w / 2, cy - 2 if sub else cy + 5, name, size=15,
                      weight="bold")
            if sub:
                self.text(x + w / 2, cy + 16, sub, size=11.5, fill="#444444")
        else:
            self.text(x + 18, y + 28, name, size=15, anchor="start",
                      weight="bold")
            if sub:
                self.text(x + 18, y + 46, sub, size=11.5, anchor="start",
                          fill="#444444")

    def unit(self, x, y, w, h, name, lines=(), outside=False):
        """Something that runs on a machine, or is kept on it: its name, and
        under it what it does. outside shades what is not part of the
        product."""
        fill = OUTSIDE if outside else "#FFFFFF"
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
            f'stroke="{INK}" stroke-width="1.4"/>'
        )
        self.text(x + 12, y + 22, name, size=13.5, anchor="start",
                  weight="bold")
        for i, line in enumerate(lines):
            indent = 12 if line.startswith("  ") else 0
            self.text(x + 12 + indent, y + 41 + 16 * i, line.strip(), size=12,
                      anchor="start")

    def says(self, x, y, lines, anchor="middle", ground="#FFFFFF"):
        """How a connection talks, in words, on a ground of its own.

        ground is the colour of what the words stand on."""
        if isinstance(lines, str):
            lines = [lines]
        width = max(len(line) for line in lines) * 6.1 + 10
        left = {"middle": x - width / 2, "start": x - 5, "end": x - width + 5}
        self.items.append(
            f'<rect x="{left[anchor]}" y="{y - 12}" width="{width}" '
            f'height="{15 * len(lines) + 3}" fill="{ground}" opacity="0.92"/>'
        )
        self.text(x, y, lines, size=12, anchor=anchor, style="italic",
                  leading=15)


__all__ = ["DeploymentDiagram", "DEPTH", "FACE", "OUTSIDE", "SOFT"]
