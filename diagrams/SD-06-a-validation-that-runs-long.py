"""SD-06: a validation that runs long.

What happens when a validation is not finished by the time `validate` has
waited as long as it may: what the teammate is told, where the validation
goes on, and how its report is read later.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.32, sections 8.3, 10.5, 11.2 to 11.4 and 11.6, the
build kit's flows.md (flow M), and diagrams DFD-2.5, FC-1, FC-2, CD-2, ER-1
and SD-05.

Layout: as in SD-01. The "ref" box stands beside steps 6 to 8, because the
validation goes on while they happen.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 330
T, C, S, V, D = (176 + n * PITCH for n in range(5))
HEAD_W, HEAD_H = 236, 52
HEAD_Y = 122
OWN_W = 276

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 60), (3, 46), (4, 66), (5, 62), (6, 56), (7, 62), (8, 62),
    (9, 74), (10, 58), (11, 50), (12, 52), (13, 46),
    ("alt", 34),
    (14, 62), (15, 62),
    ("else1", 30),
    (16, 68), (17, 62),
    ("else2", 30),
    (18, 68), (19, 62),
    ("end", 28),
]:
    y += gap
    Y[step] = y

BOTTOM = Y["end"] + 30

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60), height=int(BOTTOM + 260))

d.text(40, 38, "SD-06  A validation that runs long", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "What happens when a validation is not finished by the time "
       "validate has waited as long as it may, and how its report is read "
       "later. UML sequence diagram. Accepted 2026-12-03.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, S, V, D):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(V, HEAD_Y, HEAD_W, HEAD_H, "Validation", "one validation, as in FC-2")
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store", "and the database")

# ---- validate waits, and gives up waiting ---------------------------------

d.call(T, C, Y[1], ["“Validate invoice-extract@finance.2.0",
                    "with review.” It has 100 challenges"], 1)
d.call(C, S, Y[2], ["validate", "(name, pass criteria: review)"], 2)
d.own(S, Y[3], OWN_W, "makes the checks of FC-1", 3)
d.call(S, V, Y[4], ["starts the validation, as in SD-05, step 4,",
                    "and waits for it, for the fixed time at most"], 4)
d.call(V, D, Y[5], ["removes the earlier validation report, and",
                    "adds the new one, marked “running”"], 5)

d.ref(V - HEAD_W / 2, Y[5] + 22, D - V + HEAD_W, Y[9] - 52 - (Y[5] + 22), [
    "SD-05, steps 6 to 12, go on meanwhile:",
    "the worker answers the 100 challenges, one after another,",
    "and then the reviewers judge the answers that do not match.",
    "This takes longer than validate waits.",
])

d.own(S, Y[6], OWN_W, ["the fixed time is over, and the validation",
                       "has not finished: stops waiting for it"], 6)
d.answer(S, C, Y[7], ["“still running”: since when, and that the report",
                      "can be read with read-validation-report"], 7)
d.answer(C, T, Y[8], ["“The validation is still running. Ask me in",
                      "a moment and I'll read the report.”"], 8)
d.call(V, D, Y[9], ["stores every result and the digest, and",
                    "marks the report “finished” (SD-05, step 13)"], 9)

# ---- the report is read later ---------------------------------------------

d.call(T, C, Y[10], "“Is it done?”", 10)
d.call(C, S, Y[11], "read-validation-report (name)", 11)
d.call(S, D, Y[12], "reads the validation report of the service", 12)
d.answer(D, S, Y[13], "the report, and its state", 13)

FRAME_X = T - HEAD_W / 2 - 14
FRAME_W = S + HEAD_W / 2 + 14 - FRAME_X
d.fragment(FRAME_X, Y["alt"], FRAME_W, Y["end"] - Y["alt"], "alt",
           "the report is “finished”")

d.answer(S, C, Y[14], "the validation report", 14)
d.answer(C, T, Y[15], ["“62 of 100 challenges passed: 55 by exact",
                       "match and 7 by review.” and a table"], 15)

d.divider(FRAME_X, FRAME_W, Y["else1"],
          "it is still “running”: the teammate asked before step 9")

d.answer(S, C, Y[16], ["“still running”: since when, and",
                       "how many batches are done"], 16)
d.answer(C, T, Y[17], ["“Not finished yet. The reviewers have",
                       "judged 2 of 5 batches.”"], 17)

d.divider(FRAME_X, FRAME_W, Y["else2"],
          "it is “stopped”: step 9 did not happen")

d.answer(S, C, Y[18], ["“stopped”, and why.", "There are no results"], 18)
d.answer(C, T, Y[19], ["“The validation stopped: the worker could",
                       "not be reached. Shall I run it again?”"], 19)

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

d.raw(f'<rect x="336" y="{key_y - 6}" width="52" height="28" '
      f'fill="{OUTSIDE}" stroke="{INK}" stroke-width="1.4"/>')
key_text(400, key_y + 4, ["Not a part of", "the product"])

d.call(498, 554, key_y + 8, [""])
key_text(566, key_y + 4, ["Asks, calls", "or sends"])

d.answer(650, 706, key_y + 8, [""])
key_text(718, key_y + 4, ["Answers"])

d.raw(f'<rect x="788" y="{key_y - 5}" width="52" height="26" rx="8" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.2"/>')
key_text(852, key_y + 4, ["Something a participant", "does by itself"])

d.raw(f'<circle cx="1012" cy="{key_y + 8}" r="10" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.2"/>')
d.text(1012, key_y + 12, "1", size=11, weight="bold")
key_text(1032, key_y + 4, ["The order", "of the steps"])

d.fragment(1124, key_y - 6, 62, 30, "alt", "")
key_text(1198, key_y + 4, ["Only one of the cases happens.",
                           "Each case is named in bold"])

d.ref(1392, key_y - 6, 62, 30, "")
key_text(1466, key_y + 4, ["Steps that are drawn", "in another diagram"])

key_text(103, key_y + 62, [
    "The fixed time that validate waits is a server setting, safely under "
    "the 240 seconds that Claude allows one tool call. After step 7 the "
    "validation goes on inside the server, with nobody waiting for it.",
    "Nobody is told when a long validation finishes. It has no view, and "
    "the server cannot write into the chat. The teammate asks, and Claude "
    "reads the report.",
    "From step 5 until the report is finished or stopped, a run is going on "
    "the service. Reads and calls are allowed. Everything else is refused, a "
    "second validate too (FC-1).",
    "A validation cannot be stopped early. It ends by itself: finished, or "
    "stopped because the worker or a reviewer could not be reached, or "
    "because the server restarted (FC-2, ER-1).",
    "read-validation-report has a fourth answer: the service has no "
    "validation report. It was never validated, or its challenges were "
    "imported or cleared since.",
    "Not drawn: what goes on inside the validation (SD-05), and a validation "
    "inside a steering run, which no call waits for (SD-09).",
])

d.text(40, key_y + 168, [
    "Sources: requirements v0.32, sections 8.3, 10.5, 11.2 to 11.4, 11.6, "
    "the build kit's flows.md (flow M), and diagrams DFD-2.5, FC-1, FC-2, "
    "CD-2, ER-1 and SD-05.",
    "What this diagram decided is in sections 8.3, 11.3 and 11.4 of v0.33.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
