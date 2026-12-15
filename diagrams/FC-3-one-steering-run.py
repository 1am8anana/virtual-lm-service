"""FC-3: one prompt-steering run.

What happens from the moment steering has answered "started" until the run
ends in one of its six ways.
Flowchart. Run this file to write the SVG beside it.
Sources: requirements v0.23, sections 8.3 to 8.5, 9.1 to 9.6 and 11.6,
views-from-mockup.md for the names of the steps and of the endings, and
diagrams DFD-2.6 and FC-2.

Layout: the page reads from top to bottom, and each frame from left to right,
as in FC-2. Every path is drawn as a line, also from one frame to the next.
An ending leaves its check downward, or stands beside the last check.
"""

from pathlib import Path

from flowchart import Flowchart, GREY
from gane_sarson import INK

# ---- the grid -------------------------------------------------------------

PITCH = 285                    # from one column to the next
SW = 236                       # width of a symbol in a column
DH = 120                       # height of a check
EH = 76                        # height of an ending
PAD = 32                       # between a frame and what is inside it

K1 = 200                       # centre of the first column


def col(n):
    return K1 + (n - 1) * PITCH


FRAME_X = K1 - SW / 2 - PAD
FRAME_W = col(6) + SW / 2 + PAD - FRAME_X

START = 125                    # centre height of the start

F1_TOP = 200                   # frame 1: before round 1
LANE_1 = F1_TOP + 60           # the way past the baseline
B = LANE_1 + 38 + DH / 2       # the row of frame 1
C = B + DH / 2 + 50 + 45       # what hangs under that row
F1_BOTTOM = C + 47 + 28

RETURN = F1_BOTTOM + 34        # the line from frame 1 to frame 2

F2_TOP = RETURN + 34           # frame 2: a round
LANE_2 = F2_TOP + 62           # the way back for the next round
E = LANE_2 + 38 + DH / 2       # the row of frame 2
F = E + DH / 2 + 50 + EH / 2   # the ending under that row
F2_BOTTOM = F + EH / 2 + 28

JOG = F2_BOTTOM + 30           # the line from frame 2 to the last check
H = JOG + 36 + DH / 2          # the last check and its two endings

FAIL_X, FAIL_W = FRAME_X, 820  # the frame for a run that fails
STOP_GAP = 104                 # from the run that fails to the run that is stopped
FAIL_TOP, FAIL_BOTTOM = H - 78, H + 62 + STOP_GAP

d = Flowchart(width=int(FRAME_X + FRAME_W + 50), height=int(FAIL_BOTTOM + 304))

d.text(40, 38, "FC-3  One prompt-steering run", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "What happens from the moment steering has answered “started” "
       "until the run ends in one of its six ways. Flowchart. "
       "Accepted 2026-12-03. Draft 2 of 2026-12-15: a run can be stopped. "
       "Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- symbols --------------------------------------------------------------


def check(n, cy, lines):
    d.decision(col(n), cy, SW, DH, lines)


def ending(n, cy, title, lines):
    d.ending(col(n), cy, SW, EH, title, lines)


d.terminator(K1, START, 300, 74,
             "A steering run starts:\nsteering was called and\n"
             "has answered “started”")

# Frame 1: before round 1
d.frame(FRAME_X, F1_TOP, FRAME_W, F1_BOTTOM - F1_TOP, "Before round 1",
        "Not a round")

d.step(col(1), B, SW, 64,
       "The run waits its turn while\nanother steering run is\n"
       "going on the server")
check(2, B, "Do the pass criteria\nask for review, with no\nreview standard saved?")
check(3, B, "Does the draft have\nan instruction?")
d.step(col(4), B, SW, 64,
       "Baseline: the draft's\ninstruction is validated\n(FC-2)")
check(5, B, "Did the baseline pass\nevery challenge?")
d.step(col(6), B, SW, 56, "Round 1 begins")

d.step(col(2), C, SW, 64,
       "The trainer writes the\nreview standard. It is\nsaved on the service")
ending(5, C, "Nothing to do",
       "the draft already passes,\nand nothing is changed")

# Frame 2: a round
d.frame(FRAME_X, F2_TOP, FRAME_W, F2_BOTTOM - F2_TOP, "A round",
        "Steps 1 to 5")

d.titled_step(col(1), E, SW, 70, "Step 1",
              "The trainer writes\nan instruction")
d.titled_step(col(2), E, SW, 70, "Step 2",
              "The instruction is saved\non the draft")
d.titled_step(col(3), E, SW, 70, "Steps 3 and 4",
              "The instruction is\nvalidated (FC-2)")
d.titled_step(col(4), E, SW, 70, "Step 5",
              "The trainer diagnoses\nfrom the digest")
check(5, E, "Did the round pass\nevery challenge?")
check(6, E, "Was this the last round\nthe limit allows?")

ending(5, F, "All passed",
       "this round's instruction\nstays on the draft")

# After the rounds
check(5, H, "Did a round pass\nmore challenges than\nthe baseline?")
ending(4, H, "No improvement",
       "the draft gets back the\ninstruction it had before")
ending(6, H, "Round limit reached",
       "the best round's instruction is\nkept. On a tie, the earlier one")

# A run that fails
d.frame(FAIL_X, FAIL_TOP, FAIL_W, FAIL_BOTTOM - FAIL_TOP,
        "At any step of the run")
FAIL_Y = H + 8
CAUSE_X, CAUSE_W = FAIL_X + 30 + 210, 420
FAILED_X = FAIL_X + FAIL_W - 30 - SW / 2
d.step(CAUSE_X, FAIL_Y, CAUSE_W, 64,
       "A validation stops (FC-2), a call to the trainer brings no\n"
       "usable answer on two tries, or the server restarts")
d.ending(FAILED_X, FAIL_Y, SW, EH, "Failed",
         "the draft gets back the\ninstruction it had before", fill=GREY)

# A run that is stopped
STOP_Y = FAIL_Y + STOP_GAP
d.step(CAUSE_X, STOP_Y, CAUSE_W, 64,
       "A teammate asks Claude to stop the run,\n"
       "and Claude calls stop-steering")
d.ending(FAILED_X, STOP_Y, SW, EH, "Stopped",
         "the best finished round is kept,\nor else the instruction from before")

# ---- the note -------------------------------------------------------------

NOTE_LINES = [
    "On the whole server, in the order the runs",
    "were started. The view shows “Waiting”.",
    "validate, call-service and HTTP do not",
    "wait in this line.",
]
NOTE_W = 276
note_top = B + 32 + 22
note_h = 22 + 18 + 16 * len(NOTE_LINES)
d.note(FRAME_X + 12 + NOTE_W, note_top + note_h / 2, NOTE_W,
       "One steering run at a time", NOTE_LINES)
d.link((col(1), B + 32), (col(1), note_top))

# ---- flows ----------------------------------------------------------------

half_w, half_h = SW / 2, DH / 2


def down(x, y1, y2, label=None, side="right"):
    d.flow([(x, y1), (x, y2)], label, side=side)


def on(n, row, label=None):
    """From the symbol in column n to the symbol in the next column."""
    d.flow([(col(n) + half_w, row), (col(n + 1) - half_w, row)], label)


# Frame 1
down(K1, START + 37, B - 32)
on(1, B)
on(2, B, "No")
on(3, B, "Yes")
on(4, B)
on(5, B, "No")
down(col(2), B + half_h, C - 32, "Yes")
d.flow([(col(2) + half_w, C), (col(3), C), (col(3), B + half_h)])
d.flow([(col(3), B - half_h), (col(3), LANE_1), (col(6), LANE_1),
        (col(6), B - 28)], "No: there is no baseline", at=1)
down(col(5), B + half_h, C - EH / 2, "Yes")

# From frame 1 to frame 2
d.flow([(col(6), B + 28), (col(6), RETURN), (K1 - 45, RETURN),
        (K1 - 45, E - 35)])

# Frame 2
for n in (1, 2, 3, 4):
    on(n, E)
on(5, E, "No")
down(col(5), E + half_h, F - EH / 2, "Yes")
d.flow([(col(6), E - half_h), (col(6), LANE_2), (K1 + 45, LANE_2),
        (K1 + 45, E - 35)], "No: the next round", at=1)

# After the rounds
d.flow([(col(6), E + half_h), (col(6), JOG), (col(5), JOG),
        (col(5), H - half_h)], "Yes", side="right")
d.flow([(col(5) - half_w, H), (col(4) + half_w, H)], "No")
d.flow([(col(5) + half_w, H), (col(6) - half_w, H)], "Yes")

# A run that fails, and a run that is stopped
d.flow([(CAUSE_X + CAUSE_W / 2, FAIL_Y), (FAILED_X - half_w, FAIL_Y)])
d.flow([(CAUSE_X + CAUSE_W / 2, STOP_Y), (FAILED_X - half_w, STOP_Y)])

# ---- key ------------------------------------------------------------------

key_y = FAIL_BOTTOM + 70
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.terminator(131, key_y + 8, 56, 26, "")
key_text(170, key_y + 4, ["The start of the run, or one of",
                          "its six endings. Grey: it failed"])

d.raw(f'<rect x="392" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.4"/>')
key_text(456, key_y + 4, ["A step: something", "that is done"])

d.decision(608, key_y + 8, 58, 34, "")
key_text(648, key_y + 4, ["A check, answered", "yes or no"])

d.raw(f'<rect x="792" y="{key_y - 6}" width="52" height="28" rx="7" '
      f'fill="#FAFAFA" stroke="#777777" stroke-width="1.3"/>')
key_text(856, key_y + 4, ["A frame: one part", "of the run"])

d.raw(f'<rect x="1000" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="#777777" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(1064, key_y + 4, ["A note on the step", "it is joined to"])

d.flow([(1220, key_y + 8), (1272, key_y + 8)])
key_text(1284, key_y + 4, ["The next step,", "or the ending"])

key_text(103, key_y + 62, [
    "The names of the six endings and of the five steps are the ones the "
    "progress view shows. Every step writes its part to the steering report "
    "as soon as it is done, and the view reads that report.",
    "A call to the trainer is tried twice at most. A usable answer has ended "
    "normally, which means not cut off and not refused, and is not empty.",
    "With no instruction at the start there is no baseline. Every round then "
    "counts as better than the baseline, so the run cannot end as "
    "“No improvement”.",
    "The best instruction is the one that passed the most challenges, "
    "counting the baseline. A review standard that the trainer wrote stays "
    "saved in every ending. Every instruction of the run stays in the report.",
    "A run that is stopped ends at once: the call that is going is cut, and "
    "a round that is not finished does not count. The best finished round is "
    "chosen as for “Round limit reached”. A run that waits its turn can be "
    "stopped too.",
    "A stop keeps a round only if it passed more challenges than the "
    "baseline. Otherwise the draft gets back the instruction it had before, "
    "as in “No improvement”.",
    "Not drawn: the states Loading and Replaced, which belong to the view "
    "and not to the run.",
])

d.text(40, key_y + 182, [
    "Sources: requirements v0.23, sections 8.3 to 8.5, 9.1 to 9.6, 11.6, "
    "views-from-mockup.md, and diagrams DFD-2.6 and FC-2. What this "
    "diagram decided is in sections 9.3, 9.4 and 9.7 of v0.24.",
    "Draft 2 adds the ending “Stopped”, which the user asked for on "
    "2026-12-15 (v0.91).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
