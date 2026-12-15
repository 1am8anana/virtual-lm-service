"""FC-2: one validation.

What happens from the moment a validation starts until its results are ready.
Flowchart. Run this file to write the SVG beside it.
Sources: requirements v0.22, sections 8.2 to 8.5, 9.1, 11.4 and 11.6, and
diagram DFD-2.5.

Layout: the page reads from top to bottom, and each frame from left to right.
Inside a frame the checks stand in a row. The way on leaves a check to the
right, and the way a challenge ends leaves it downward. A note stands above
the check it belongs to.
"""

from pathlib import Path

from flowchart import Flowchart, GREY
from gane_sarson import INK

# ---- the grid -------------------------------------------------------------

PITCH = 285                    # from one column to the next
SW = 236                       # width of a symbol in a column
DH = 120                       # height of a check
RH = 70                        # height of a result
PAD = 32                       # between a frame and what is inside it

K1 = 200                       # centre of the first column


def col(n):
    return K1 + (n - 1) * PITCH


FRAME_X = K1 - SW / 2 - PAD
FRAME_W = col(6) + SW / 2 + PAD - FRAME_X
MID = FRAME_X + FRAME_W / 2    # the line the page reads down

START = 125                    # centre height of the start

F1_TOP = 200                   # frame 1: for every challenge
A = F1_TOP + 78                # the input is sent to the worker
B = A + 138                    # the row of checks
C = B + 145                    # the row of results
F1_BOTTOM = C + RH / 2 + 30

SPLIT = F1_BOTTOM + 80         # the split into batches

F2_TOP = SPLIT + 70            # frame 2: for every batch
NOTE_TOP = F2_TOP + 44
E = NOTE_TOP + 136 + 30 + DH / 2   # the row of checks
F = E + 145                    # the row of results
LOOP = F + RH / 2 + 34         # the way back for the second try
F2_BOTTOM = LOOP + 30

DIGEST = F2_BOTTOM + 82
END = DIGEST + 114

d = Flowchart(width=int(FRAME_X + FRAME_W + 50), height=int(END + 37 + 306))

d.text(40, 38, "FC-2  One validation", size=19, anchor="start", weight="bold")
d.text(40, 59, "What happens from the moment a validation starts until its "
       "results are ready. Flowchart. Accepted 2026-12-09, as draft 2. Draft 3 "
       "of 2026-12-15: the first batch goes to its reviewer alone. Not yet "
       "accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- symbols --------------------------------------------------------------


def check(n, cy, lines):
    d.decision(col(n), cy, SW, DH, lines)


def passed(n, cy, title, lines):
    d.result(col(n), cy, SW, RH, title, lines)


def failed(n, cy, title, lines):
    d.result(col(n), cy, SW, RH, title, lines, fill=GREY)


def stops(n, cy):
    d.terminator(col(n), cy, SW, 56, "The validation stops", fill=GREY)


d.terminator(MID, START, 320, 74,
             "A validation starts:\nvalidate was called, or\n"
             "a steering run asks for one")

# Frame 1: for every challenge
d.frame(FRAME_X, F1_TOP, FRAME_W, F1_BOTTOM - F1_TOP, "For every challenge")

d.step(col(1), A, SW, 56, "The challenge's input\nis sent to the worker")
check(1, B, "Could the worker\nbe reached?")
check(2, B, "Is there an answer,\nin time, that fits the\nresponse schema?")
check(3, B, "Does the answer\nequal the expected\noutput?")
check(4, B, "Do the pass criteria\nask for review?")
check(5, B, "Did a reviewer judge\nthis same answer earlier\nin the steering run?")
d.result(col(6), B, SW, RH, "Waits for a reviewer",
         "with the fields that differ")

stops(1, C)
failed(2, C, "Failed", "no usable answer:\ntoo late, or it does not fit")
passed(3, C, "Passed", "exact match")
failed(4, C, "Failed", "not an exact match,\nwith the fields that differ")
passed(5, C, "Earlier verdict kept", "Passed or Failed,\nas the reviewer judged")

# Between the frames
d.step(MID, SPLIT, 400, 60,
       "The challenges that wait for a reviewer\n"
       "are split into batches of up to 10")
d.text(MID + 222, SPLIT - 12,
       ["When no challenge waits, there are no batches and no",
        "reviewer is called. In exact match mode this is always so."],
       size=12, anchor="start", style="italic", leading=15)

# Frame 2: for every batch
d.frame(FRAME_X, F2_TOP, FRAME_W, F2_BOTTOM - F2_TOP, "For every batch",
        "The first alone, then the others together")

d.step(col(1), E, SW, 64,
       "The batch is sent to one\nreviewer, to be judged against\nthe review standard")
check(2, E, "Did an answer come\nthat passes the\nsix checks?")
check(3, E, "Was this the\nfirst try?")
check(4, E, "Could the reviewer be\nreached on the second try?")
stops(5, E)

passed(2, F, "Passed or Failed",
       "each challenge of the batch,\nby the reviewer's verdict")
failed(4, F, "Failed", "every challenge of the batch:\n"
       "“review could not be completed”")

# After the frames
d.step(MID, DIGEST, 440, 64,
       "Build the digest: the pass count, and for each failed\n"
       "challenge the reason and the failed fields")
d.terminator(MID, END, 360, 74,
             "The validation is finished.\nIts results and its digest go to the\n"
             "validation report, or back to steering")

# ---- the notes ------------------------------------------------------------


def note(n, row, gap, left, w, title, lines):
    """A note above the check of column n in a row, joined to its top.
    left is how far the note reaches to the left of the check's centre."""
    h = 22 + 18 + 16 * len(lines)
    bottom = row - DH / 2 - gap
    d.note(col(n) - left + w, bottom - h / 2, w, title, lines)
    d.link((col(n), bottom), (col(n), row - DH / 2))


note(2, B, 26, 120, 372, "Not reached, or no usable answer?", [
    "Not reached: no connection to the worker, or an",
    "  error in place of an answer.",
    "No usable answer: the worker is there, but this",
    "  answer came too late or does not fit.",
])
note(5, B, 26, 165, 330, "Only in a steering run", [
    "Steering hands over the answers and the",
    "verdicts of its earlier rounds. With validate",
    "alone, the answer here is always no.",
])
note(2, E, 30, 130, 410, "The six checks on a reviewer's answer", [
    "1. The call ended normally: not cut off, not refused",
    "2. Exactly one entry for each challenge of the batch",
    "3. The verdict reads pass or fail, whatever the capitals",
    "4. A pass has no failed fields, a fail has at least one",
    "5. Every failed field is a response field that really differs",
    "6. The explanation is not empty. It is cut at 300 characters",
])

# ---- flows ----------------------------------------------------------------

half_w, half_h = SW / 2, DH / 2


def down(x, y1, y2, label=None, side="right"):
    d.flow([(x, y1), (x, y2)], label, side=side)


def on(n, row, label, to_width=SW):
    """From the check in column n to the symbol in the next column."""
    d.flow([(col(n) + half_w, row), (col(n + 1) - to_width / 2, row)], label)


# The page, from top to bottom
down(MID, START + 37, F1_TOP)
down(MID, F1_BOTTOM, SPLIT - 30)
down(MID, SPLIT + 30, F2_TOP)
down(MID, F2_BOTTOM, DIGEST - 32)
down(MID, DIGEST + 32, END - 37)

# Frame 1
down(col(1), A + 28, B - half_h)
on(1, B, "Yes")
on(2, B, "Yes")
on(3, B, "No")
on(4, B, "Yes")
on(5, B, "No")
down(col(1), B + half_h, C - 28, "No")
down(col(2), B + half_h, C - RH / 2, "No")
down(col(3), B + half_h, C - RH / 2, "Yes")
down(col(4), B + half_h, C - RH / 2, "No")
down(col(5), B + half_h, C - RH / 2, "Yes")

# Frame 2
d.flow([(col(1) + half_w, E), (col(2) - half_w, E)])
on(2, E, "No")
on(3, E, "No")
on(4, E, "No")
down(col(2), E + half_h, F - RH / 2, "Yes")
down(col(4), E + half_h, F - RH / 2, "Yes")
d.flow([(col(3), E + half_h), (col(3), LOOP), (col(1), LOOP),
        (col(1), E + 32)], "Yes: the batch is\nsent once more", side="right")

# ---- key ------------------------------------------------------------------

key_y = END + 37 + 70
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.terminator(131, key_y + 8, 56, 26, "")
key_text(170, key_y + 4, ["The start or the end of the",
                          "validation. Grey: it stops early"])

d.raw(f'<rect x="372" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.4"/>')
key_text(436, key_y + 4, ["A step: something", "that is done"])

d.decision(588, key_y + 8, 58, 34, "")
key_text(628, key_y + 4, ["A check, answered", "yes or no"])

d.raw(f'<rect x="764" y="{key_y - 6}" width="52" height="28" rx="9" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.4"/>')
key_text(828, key_y + 4, ["How one challenge ends.", "Grey: it failed"])

d.raw(f'<rect x="1000" y="{key_y - 6}" width="52" height="28" rx="7" '
      f'fill="#FAFAFA" stroke="#777777" stroke-width="1.3"/>')
key_text(1064, key_y + 4, ["A frame: what is inside is done",
                           "for every challenge, or every batch"])

d.raw(f'<rect x="1290" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="#777777" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(1354, key_y + 4, ["A note on the check", "it is joined to"])

d.flow([(1520, key_y + 8), (1572, key_y + 8)])
key_text(1584, key_y + 4, ["The next step,", "or the outcome"])

key_text(103, key_y + 62, [
    "A validation that stops gives no results. Called by validate, its report "
    "is marked “stopped” and says what could not be reached. Called by a "
    "steering run, the run ends as “failed” (FC-3).",
    "A batch is sent to a reviewer twice at most. A result with the note "
    "“review could not be completed” has no verdict, so in a steering run the "
    "next round sends it to a reviewer again.",
    "The worker is called exactly as call-service calls it. Not drawn: how "
    "long validate waits for the result before it answers “still running”, "
    "which SD-06 will show.",
    "“Equal the expected output”: in a list which takes no value twice, such "
    "as a Multiple choice field, the order does not count. The answer equals "
    "the expected output when both name the same values.",
    "The first batch goes to its reviewer alone. The Claude API then keeps "
    "the review standard for an hour, and the calls for the other batches "
    "read it there at a small part of the price.",
    "The other batches are sent, all at the same time, when the first batch "
    "is judged. If the reviewer of the first batch cannot be reached, the "
    "validation stops and no other batch is sent.",
])

d.text(40, key_y + 168, [
    "Sources: requirements v0.22, sections 8.2 to 8.5, 9.1, 11.4, 11.6, "
    "and diagram DFD-2.5. What this diagram decided is in sections 8.3, "
    "8.5 and 11.6 of v0.23.",
    "Draft 2 adds the last line of the notes, for the Multiple choice type "
    "that the user asked for on 2026-12-09 (v0.78).",
    "Draft 3 sends the first batch alone, for the prompt cache of the Claude "
    "API that the user asked for on 2026-12-15 (v0.88). Until then all "
    "batches went at the same time.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
