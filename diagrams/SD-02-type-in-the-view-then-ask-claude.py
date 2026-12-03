"""SD-02: type in the view, then ask Claude.

What happens when a teammate types in the schema UI and then asks Claude for
one more change: how the typing is kept, how Claude comes to know of it, and
how the older view finds out that it has been replaced.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.28, sections 7.4, 7.5, 10.5 and 11.5, the build
kit's flows.md (flows D and K), build-reference.md and views-from-mockup.md,
and diagrams DFD-2.1, CD-2, ER-1 and SD-01.

Layout: as in SD-01. The first view is there from the start. The second view
starts where it is opened.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 290
T, C, V1, V2, S, D = (170 + n * PITCH for n in range(6))
HEAD_W, HEAD_H = 224, 52
HEAD_Y = 122
OWN_W = 256

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 52
for step, gap in [
    ("ref", 0),
    (1, 96), (2, 42), (3, 66), (4, 58), (5, 50), (6, 64),
    (7, 66), (8, 62), (9, 42), (10, 76), (11, 56), (12, 66), (13, 68),
    (14, 68), (15, 50), (16, 50),
]:
    y += gap
    Y[step] = y

BOTTOM = Y[16] + 60

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60), height=int(BOTTOM + 260))

d.text(40, 38, "SD-02  Type in the view, then ask Claude", size=19,
       anchor="start", weight="bold")
d.text(40, 59, "How typing in the schema UI is kept, how Claude comes to know "
       "of it, and how the older view finds out that it has been replaced. "
       "UML sequence diagram. Accepted 2026-12-03.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, V1, S, D):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)
d.lifeline(V2, Y[12] + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(V1, HEAD_Y, HEAD_W, HEAD_H, "Schema UI, first view",
       "shows the first proposal")
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store", "and the database")

FRAME_X = T - HEAD_W / 2 - 14
FRAME_W = D + HEAD_W / 2 + 14 - FRAME_X
d.ref(FRAME_X, Y["ref"], FRAME_W, 40,
      "SD-01, steps 1 to 10: a proposal is open in the first view, and "
      "nothing is saved yet")

# ---- the teammate types ---------------------------------------------------

d.call(T, V1, Y[1], "types in the view: renames the field needs_human "
                    "to needs_agent", 1)
d.own(V1, Y[2], OWN_W, "shows the field with the tag “Edited”", 2)
d.call(V1, S, Y[3], ["sync-proposal, which only a view can call",
                     "(the proposal's id, the unsaved edits)"], 3)
d.call(S, D, Y[4], ["keeps the unsaved edits",
                    "with the proposal"], 4)
d.answer(S, V1, Y[5], "the state of the proposal: open", 5)
d.call(V1, C, Y[6], ["tells Claude, in the background,",
                     "what is typed and not saved"], 6)

# ---- the teammate asks Claude ---------------------------------------------

d.call(T, C, Y[7], ["“Also add the customer's",
                    "language to the request.”"], 7)
d.call(C, S, Y[8], ["write-spec",
                    "(the same name, and a request that has the new field "
                    "and keeps the rename)"], 8)
d.own(S, Y[9], OWN_W, "makes the checks of FC-1", 9)
d.call(S, D, Y[10], ["marks the first proposal as",
                     "replaced, and adds the second",
                     "proposal as open"], 10)
d.answer(S, C, Y[11], "words for Claude and data for the view, as in SD-01, "
                      "step 6", 11)
d.call(C, V2 - HEAD_W / 2, Y[12], ["opens a second view, as in SD-01, steps "
                                   "7 to 9.",
                                   "It shows no “Edited” tag"], 12)
d.head(V2, Y[12], HEAD_W, HEAD_H, "Schema UI, second view",
       "shows the second proposal")
d.answer(C, T, Y[13], ["“Here is the updated proposal. I kept",
                       "your rename, and added language.”"], 13)

# ---- the first view finds out ---------------------------------------------

d.call(V1, S, Y[14], ["sync-proposal again, on the view's timer",
                      "(the proposal's id, the unsaved edits)"], 14)
d.answer(S, V1, Y[15], "the state of the proposal: replaced", 15)
d.own(V1, Y[16], OWN_W, ["shows “Replaced”, as one line, and stops",
                         "asking. It can no longer be saved"], 16)

# ---- key ------------------------------------------------------------------

key_y = BOTTOM + 70
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.raw(f'<rect x="103" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.4"/>'
      f'<line x1="129" y1="{key_y + 22}" x2="129" y2="{key_y + 34}" '
      f'stroke="{SOFT}" stroke-width="1.2" stroke-dasharray="4 3"/>')
key_text(167, key_y + 4, ["A part of the product, and", "its time, which runs down"])

d.raw(f'<rect x="350" y="{key_y - 6}" width="52" height="28" '
      f'fill="{OUTSIDE}" stroke="{INK}" stroke-width="1.4"/>')
key_text(414, key_y + 4, ["Not a part of", "the product"])

d.call(530, 586, key_y + 8, [""])
key_text(598, key_y + 4, ["Asks, calls", "or sends"])

d.answer(700, 756, key_y + 8, [""])
key_text(768, key_y + 4, ["Answers"])

d.raw(f'<rect x="858" y="{key_y - 5}" width="52" height="26" rx="8" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.2"/>')
key_text(922, key_y + 4, ["Something a participant", "does by itself"])

d.raw(f'<circle cx="1096" cy="{key_y + 8}" r="10" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.2"/>')
d.text(1096, key_y + 12, "1", size=11, weight="bold")
key_text(1116, key_y + 4, ["The order", "of the steps"])

d.ref(1222, key_y - 6, 62, 30, "")
key_text(1296, key_y + 4, ["Steps that are drawn", "in another diagram"])

key_text(103, key_y + 62, [
    "A view calls sync-proposal whenever its unsaved edits change, and on a "
    "timer for as long as its proposal is open. Every answer carries the "
    "state of the proposal, which is how the first view finds out in step 15.",
    "A view that is loaded again calls sync-proposal first, with no edits, "
    "and gets back the state and the edits that the server keeps. So typing "
    "is not lost when the conversation is opened again.",
    "In step 6 the view tells Claude everything that is typed and not saved. "
    "It takes the place of what the view told Claude before, so Claude never "
    "holds an older set of edits.",
    "The server merges nothing. The second proposal has the rename because "
    "Claude wrote it into the request of step 8. The second view starts "
    "clean, because nothing in it is typed yet.",
    "Flow D of the kit is this picture without steps 1 to 6: the teammate "
    "asks for a change before typing anything.",
    "Not drawn: saving the second proposal, which is SD-01 from step 11. A "
    "first view that is saved before step 14 would be refused, because its "
    "proposal is no longer open (SD-01, step 13).",
])

d.text(40, key_y + 168, [
    "Sources: requirements v0.28, sections 7.4, 7.5, 10.5, 11.5, the build "
    "kit's flows.md (flows D and K), build-reference.md and "
    "views-from-mockup.md, and diagrams DFD-2.1, CD-2, ER-1 and SD-01.",
    "What this diagram decided is in sections 7.5 and 11.5 of v0.29.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
