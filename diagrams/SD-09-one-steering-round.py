"""SD-09: one steering round.

What happens inside one round of a steering run: who the Steering engine
asks, in which order, and what it writes to the steering report.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.35, sections 6.4, 8.3, 8.5, 9.1 to 9.5, 9.7, 10.5,
10.6 and 11.6, and diagrams DFD-2.6, FC-2, FC-3, CD-2, ER-1, SD-05, SD-07
and SD-08.

Layout: as in SD-01. Nobody outside the server takes part. The Steering
engine stands second, with the trainer on its left and the Store on its
right, so that most arrows cross no lifeline.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 420
R, E, D, V = (230 + n * PITCH for n in range(4))
HEAD_W, HEAD_H = 236, 52
HEAD_Y = 122
OWN_W = 300

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 52
for step, gap in [
    ("ref", 0),
    (1, 104), (2, 60), (3, 76), (4, 60), (5, 62), (6, 78), (7, 52),
    ("box", 24), (8, 170), (9, 62), (10, 62), (11, 60), (12, 54), (13, 56),
]:
    y += gap
    Y[step] = y

BOTTOM = Y[13] + 70

d = SequenceDiagram(width=int(V + HEAD_W / 2 + 60), height=int(BOTTOM + 260))

d.text(40, 38, "SD-09  One steering round", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "What happens inside one round of a steering run: who the "
       "Steering engine asks, in which order, and what it writes to the "
       "steering report. UML sequence diagram. Accepted 2026-12-03.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (R, E, D, V):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)

d.head(R, HEAD_Y, HEAD_W, HEAD_H, "Trainer",
       "and the Claude API behind it (SD-07)")
d.head(E, HEAD_Y, HEAD_W, HEAD_H, "Steering engine", "drives the run (FC-3)")
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store",
       "holds the steering report")
d.head(V, HEAD_Y, HEAD_W, HEAD_H, "Validation",
       "and what is behind it (SD-05)")

FRAME_X = R - HEAD_W / 2 - 14
FRAME_W = V + HEAD_W / 2 + 14 - FRAME_X
d.ref(FRAME_X, Y["ref"], FRAME_W, 40,
      "SD-08, steps 1 to 5, and FC-3: the run's turn has come, the baseline "
      "is done, and round 2 of 3 begins")

# ---- step 1 of the round: the trainer writes an instruction ---------------

d.call(E, D, Y[1], ["round 2, step 1: adds the round to the report,",
                    "and reads the record of the earlier rounds"], 1)
d.answer(D, E, Y[2], ["the record: for the baseline and for round 1,",
                      "the instruction, its pass count and what failed"], 2)
d.call(E, R, Y[3], ["write an instruction: the description, the spec,",
                    "the challenges, the knowledge, the review",
                    "standard and the record"], 3)
d.answer(R, E, Y[4], ["the instruction, from one fresh call to the",
                      "Claude API (SD-07, steps 5 to 8)"], 4)

# ---- steps 2 to 4: the instruction is saved and validated -----------------

d.call(E, D, Y[5], ["step 2: saves the instruction on the service,",
                    "as write-instruction does, and in the round"], 5)
d.call(E, V, Y[6], ["step 3: starts the validation of the round, with what "
                    "validate hands over (SD-05, step 4),",
                    "and with the answers and verdicts of the run's "
                    "earlier validations"], 6)
d.call(V, D, Y[7], ["adds the validation of the round,",
                    "marked “running”"], 7)

d.ref(V - 180, Y["box"], 312, Y[8] - 52 - Y["box"], [
    "SD-05, steps 6 to 12:",
    "the worker answers every challenge.",
    "Step 4 begins when the judging begins.",
    "An answer that a reviewer judged earlier",
    "in this run keeps its verdict. Only the",
    "other mismatches go to reviewers (FC-2).",
])

d.call(V, D, Y[8], ["stores every result and the digest, and",
                    "marks the validation “finished”"], 8)
d.answer(V, E, Y[9], "the digest: the pass count, and for each failed "
                     "challenge the reason and the failed fields", 9)

# ---- step 5: the trainer diagnoses ----------------------------------------

d.call(E, R, Y[10], ["step 5: diagnose. The same items as in step 3,",
                     "with this round's instruction and its digest"], 10)
d.answer(R, E, Y[11], ["the diagnosis: why the worker passed",
                       "or failed, challenge by challenge"], 11)
d.call(E, D, Y[12], "writes the diagnosis to the round. The round is done",
       12)
d.own(E, Y[13], OWN_W, ["chooses what comes next (FC-3): the run ends",
                        "as “All passed”, or it ends because the",
                        "limit is used up, or round 3 begins"], 13)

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

d.call(350, 406, key_y + 8, [""])
key_text(418, key_y + 4, ["Asks, calls", "or sends"])

d.answer(520, 576, key_y + 8, [""])
key_text(588, key_y + 4, ["Answers"])

d.raw(f'<rect x="678" y="{key_y - 5}" width="52" height="26" rx="8" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.2"/>')
key_text(742, key_y + 4, ["Something a participant", "does by itself"])

d.raw(f'<circle cx="916" cy="{key_y + 8}" r="10" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.2"/>')
d.text(916, key_y + 12, "1", size=11, weight="bold")
key_text(936, key_y + 4, ["The order of the arrows. The steps", "of the round are named in words"])

d.ref(1160, key_y - 6, 62, 30, "")
key_text(1234, key_y + 4, ["Steps that are drawn", "in another diagram"])

key_text(103, key_y + 62, [
    "The Steering engine drives every step, and waits for each. The trainer "
    "and Validation answer it and never call it, and they never call each "
    "other (CD-2). A round costs two calls to the trainer.",
    "The engine writes the number of a step to the round when the step "
    "begins, and each result as soon as it is there. The progress view shows "
    "this. Step 4 is the exception: Validation marks it, when the judging "
    "begins.",
    "The record in arrow 2 is all that the trainer knows of the earlier "
    "rounds: for the baseline its instruction, its pass count and its "
    "digest, and for each round its instruction, its pass count and its "
    "diagnosis.",
    "Arrow 5 saves the instruction on the draft at once. A call to the "
    "service during the run is answered with it. If another instruction "
    "turns out to be the best, that one is saved when the run ends (FC-3).",
    "The validation of a round belongs to the round, and does not touch the "
    "service's validation report. If it stops, or the trainer brings no "
    "usable answer on two tries, the run ends as “Failed” (FC-3).",
    "Not drawn: the baseline, which is arrows 6 to 9 for the instruction "
    "the draft had, and the trainer writing a review standard before it "
    "(SD-07). What the view shows meanwhile is in SD-08.",
])

d.text(40, key_y + 168, [
    "Sources: requirements v0.35, sections 6.4, 8.3, 8.5, 9.1 to 9.5, 9.7, "
    "10.5, 10.6, 11.6, and diagrams DFD-2.6, FC-2, FC-3, CD-2, ER-1, SD-05, "
    "SD-07 and SD-08.",
    "What this diagram decided is in sections 6.4, 9.4 and 9.5 of v0.36.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
