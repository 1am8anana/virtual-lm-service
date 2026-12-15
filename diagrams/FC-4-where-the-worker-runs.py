"""FC-4: where the worker runs.

How the worker's keeper chooses between the graphics card and the processor,
and when it moves the worker.
Flowchart. Run this file to write the SVG beside it.
Sources: requirements v0.81, section 10.4 and risk R-12.

Layout: the steps run down the middle. A worker that starts on the processor
leaves to the right. A worker that stays where it is goes back up on the
left. A worker that moves goes back to the first check on the far right. The
notes are joined to their check or step by a dotted line.
"""

from pathlib import Path

from flowchart import Flowchart

# ---- the grid -------------------------------------------------------------

CX = 560                       # centre of the column of checks
RIGHT = CX + 360               # centre of the column on the right
DW, DH = 270, 130              # a check
TW, TH = 250, 60               # a step

START, R1, R2, R3, R4, R5, R6 = 130, 300, 470, 600, 770, 960, 1120
BACK_X = CX - DW / 2 - 90      # the line of a worker that stays
AGAIN_X = RIGHT + TW / 2 + 90  # the line of a worker that moves
AGAIN_Y = (START + 37 + R1 - DH / 2) / 2

d = Flowchart(width=int(AGAIN_X + 70), height=R6 + 330)

d.text(40, 38, "FC-4  Where the worker runs", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "How the worker's keeper chooses between the graphics card "
       "and the processor, and when it moves the worker. Flowchart. "
       "Draft 1 of 2026-12-15. Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- symbols --------------------------------------------------------------

d.terminator(CX, START, 300, 74,
             "The worker's container starts,\nand with it the keeper")

d.decision(CX, R1, DW, DH,
           "Is a graphics card\nin reach, and is it free?")
d.step(CX, R2, TW, TH, "Start llama-cpp\non the graphics card")
d.step(RIGHT, R2, TW, TH, "Start llama-cpp\non the processor")

d.step(CX, R3, TW, TH, "The worker runs.\nWait 15 seconds")

d.decision(CX, R4, DW, DH,
           "Does the first check\nnow name another place\n"
           "than the worker's own?")
d.decision(CX, R5, DW, DH,
           "Has the worker had\nno call for\nten minutes?")
d.step(CX, R6, TW, TH, "Stop llama-cpp")

# ---- what the checks and the steps need said ------------------------------

note_right = CX - DW / 2 - 60

d.note(note_right, R1, 330, "In reach, and free", [
    "In reach: Docker handed the card to the",
    "  worker's container. On a machine without",
    "  a card, the answer is no.",
    "Free: other applications hold less than",
    "  100 MB of the card's memory. What the",
    "  worker itself holds there does not count.",
])
d.link((note_right, R1), (CX - DW / 2, R1))

d.note(note_right, R2 + 8, 330, "If llama-cpp does not start on the card", [
    "The keeper starts it on the processor, and",
    "  does not try the card again until the",
    "  container is started again.",
])
d.link((note_right, R2), (CX - TW / 2, R2))

why_left = CX + DW / 2 + 60
d.note(why_left + 330, R5, 330, "Why only then", [
    "A move stops llama-cpp and starts it again:",
    "  about 6 seconds with no worker. A call in",
    "  those seconds stops a validation and",
    "  fails a steering run.",
])
d.link((CX + DW / 2, R5), (why_left, R5))

# ---- flows ----------------------------------------------------------------

half_w, half_h = DW / 2, DH / 2

d.flow([(CX, START + 37), (CX, R1 - half_h)])

d.flow([(CX, R1 + half_h), (CX, R2 - TH / 2)], "Yes", side="right")
d.flow([(CX + half_w, R1), (RIGHT, R1), (RIGHT, R2 - TH / 2)], "No")

d.flow([(CX, R2 + TH / 2), (CX, R3 - TH / 2)])
d.flow([(RIGHT, R2 + TH / 2), (RIGHT, R3), (CX + TW / 2, R3)])

d.flow([(CX, R3 + TH / 2), (CX, R4 - half_h)])

d.flow([(CX, R4 + half_h), (CX, R5 - half_h)], "Yes", side="right")
d.flow([(CX - half_w, R4), (BACK_X, R4)], "No")

d.flow([(CX, R5 + half_h), (CX, R6 - TH / 2)], "Yes", side="right")
d.flow([(CX - half_w, R5), (BACK_X, R5), (BACK_X, R3), (CX - TW / 2, R3)],
       "No")

d.flow([(CX + TW / 2, R6), (AGAIN_X, R6), (AGAIN_X, AGAIN_Y), (CX, AGAIN_Y)],
       "the worker moves:\nthe first check\nchooses its place", at=1,
       side="left")

# ---- key ------------------------------------------------------------------

key_y = R6 + 100
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.terminator(131, key_y + 8, 56, 26, "")
key_text(170, key_y + 4, ["The start"])

d.decision(290, key_y + 8, 58, 34, "")
key_text(330, key_y + 4, ["A check, answered", "yes or no"])

d.step(500, key_y + 8, 52, 28, "")
key_text(538, key_y + 4, ["Something the", "keeper does"])

d.raw(f'<rect x="680" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="#777777" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(744, key_y + 4, ["What a check or", "a step needs said"])

d.flow([(920, key_y + 8), (972, key_y + 8)])
key_text(984, key_y + 4, ["What comes", "next"])

key_text(103, key_y + 62, [
    "The keeper is a small program of the product, worker/keeper.py. It runs "
    "in the worker's container, beside llama-cpp, for as long as the container "
    "runs. It never ends by itself.",
    "The first check is asked again every 15 seconds. The worker moves only "
    "when it is quiet. So a worker that is in a run stays where it is until "
    "the run is over,",
    "and another application that comes to the card in that time shares the "
    "card with the worker. On the card the worker holds about 1.7 GB. On the "
    "processor it holds nothing there.",
    "If llama-cpp ends by itself, the container ends with it, and Docker "
    "starts the container again. When the container is stopped, the keeper "
    "stops llama-cpp.",
    "The keeper prints where the worker runs, and why, into the log of the "
    "container. The product's server does not know the place: it calls the "
    "worker at one address.",
])

d.text(40, key_y + 150, [
    "Sources: requirements v0.81, section 10.4 and risk R-12. Decided by the "
    "user on 2026-12-15: the worker uses the graphics card while no other "
    "application uses it, and the processor otherwise.",
    "The numbers, and the rule that the worker moves only when it is quiet, "
    "were chosen by Claude in the build.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
