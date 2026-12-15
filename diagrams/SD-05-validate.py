"""SD-05: validate.

What happens, step by step, when a teammate asks for a validation in review
mode and it finishes while the call is still waiting.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.31, sections 8.2 to 8.5, 10.5, 10.6, 11.1, 11.2 and
11.4, the build kit's flows.md (flows A4 and I2), and diagrams DFD-2.5, FC-1,
FC-2, CD-2, ER-1 and SD-04.

Layout: as in SD-01. The worker and the Claude API have no lifeline of their
own: SD-04 shows the worker, and CD-2 shows how the reviewers reach the
Claude API.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 270
T, C, S, V, R, J, D = (160 + n * PITCH for n in range(7))
HEAD_W, HEAD_H = 224, 52
HEAD_Y = 122
OWN_W = 256

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 56), (3, 52), (4, 86), (5, 58),
    ("loop1", 30), (6, 76), (7, 60), (8, 46), ("end1", 40),
    ("loop2", 24), (9, 78), (10, 62), (11, 46), ("end2", 40),
    (12, 52), (13, 66), (14, 56), (15, 54), (16, 64),
]:
    y += gap
    Y[step] = y

BOTTOM = Y[16] + 50

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60), height=int(BOTTOM + 288))

d.text(40, 38, "SD-05  Validate", size=19, anchor="start", weight="bold")
d.text(40, 59, "What happens, step by step, when a teammate asks for a "
       "validation in review mode, and it finishes while the call is still "
       "waiting. UML sequence diagram. Accepted 2026-12-03. Draft 2 of "
       "2026-12-15: the first batch goes to its reviewer alone. Not yet "
       "accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, S, V, R, J, D):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(V, HEAD_Y, HEAD_W, HEAD_H, "Validation", "one validation, as in FC-2")
d.head(R, HEAD_Y, HEAD_W, HEAD_H, "Run a service",
       "and the worker behind it (SD-04)")
d.head(J, HEAD_Y, HEAD_W, HEAD_H, "Reviewers",
       "one Claude API call for each batch")
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store", "and the database")

# ---- the frames, drawn first so that the steps lie on top -----------------

LOOP_X = V - 150
d.fragment(LOOP_X, Y["loop1"], R + 150 - LOOP_X, Y["end1"] - Y["loop1"],
           "loop", "for each challenge, one after another")
d.fragment(LOOP_X, Y["loop2"], J + 150 - LOOP_X, Y["end2"] - Y["loop2"],
           "loop", "review mode only: for each batch of up to 10 answers "
                   "that do not match, the first alone, then the others")

# ---- the validation starts ------------------------------------------------

d.call(T, C, Y[1], "“Validate it with review.”", 1)
d.call(C, S, Y[2], ["validate", "(name, pass criteria: review)"], 2)
d.own(S, Y[3], OWN_W, ["makes the checks of FC-1: a draft, no",
                       "run going, and it has an instruction,",
                       "challenges and a review standard"], 3)
d.call(S, V, Y[4], ["hands over the instruction, the",
                    "challenges, the response schema, the",
                    "review standard and the pass criteria"], 4)
d.call(V, D, Y[5], "removes the earlier validation report, and adds the new "
                   "one, marked “running”", 5)

# ---- the worker answers every challenge -----------------------------------

d.call(V, R, Y[6], ["the instruction, the challenge's",
                    "input and the response schema"], 6)
d.answer(R, V, Y[7], ["the worker's answer, as in",
                      "SD-04, steps 5 to 11"], 7)
d.own(V, Y[8], OWN_W, ["compares the answer with the expected",
                       "output, and notes the fields that differ"], 8)

# ---- the reviewers judge the mismatches -----------------------------------

d.call(V, J, Y[9], ["one batch: the review standard, the response fields, "
                    "and for each",
                    "challenge its input, the expected output, the answer "
                    "and what differs"], 9)
d.answer(J, V, Y[10], ["for each challenge: an explanation, the failed "
                       "fields,",
                       "a gap in the standard if there is one, and the "
                       "verdict"], 10)
d.own(V, Y[11], OWN_W, ["makes the six checks on the",
                        "reviewer's answer (section 8.5)"], 11)

# ---- the report -----------------------------------------------------------

d.own(V, Y[12], OWN_W, ["builds the digest: the pass count, and",
                        "for each failed challenge the reason",
                        "and the failed fields. No model is used"], 12)
d.call(V, D, Y[13], "stores every result and the digest, and marks the "
                    "report “finished”", 13)
d.answer(V, S, Y[14], ["the validation", "has finished"], 14)
d.answer(S, C, Y[15], "the validation report", 15)
d.answer(C, T, Y[16], ["“3 of 4 challenges passed: 1 by exact",
                       "match and 2 by review.” and a table"], 16)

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

d.fragment(1222, key_y - 6, 62, 30, "loop", "")
key_text(1296, key_y + 4, ["The steps inside are repeated,",
                           "as the words in bold say"])

key_text(103, key_y + 62, [
    "validate waits for the validation, up to a fixed time. Here the "
    "validation finishes inside that time. SD-06 shows what happens when it "
    "does not.",
    "One after another: a validation sends the next challenge only when the "
    "answer to the one before is back. So it never has more than one request "
    "in the worker's line, and a call waits behind one challenge of each run "
    "at most (SD-04).",
    "The results are kept in the server's memory until step 13, and are "
    "stored in one step. Until then the report says only “running”, and how "
    "many batches are done. A validation that stops stores no results (FC-2).",
    "Exact match mode: steps 9 to 11 do not happen, and an answer that does "
    "not match fails. In review mode an answer that matches exactly never "
    "goes to a reviewer.",
    "Step 7 can also bring “no usable answer”. That challenge fails, and the "
    "validation goes on. Everything else that can go wrong, and the second "
    "try for a batch, is in FC-2.",
    "Not drawn: steps 6 to 12 inside a steering run, where the validation "
    "belongs to the run and verdicts from earlier rounds are kept (SD-09).",
    "The first batch goes alone: the Claude API then keeps the review "
    "standard for an hour, and the calls for the other batches read it there "
    "at a small part of the price. The others are sent, all at the same "
    "time, when the first is judged (FC-2).",
])

d.text(40, key_y + 182, [
    "Sources: requirements v0.31, sections 8.2 to 8.5, 10.5, 10.6, 11.1, "
    "11.2, 11.4, the build kit's flows.md (flows A4 and I2), and diagrams "
    "DFD-2.5, FC-1, FC-2, CD-2, ER-1 and SD-04.",
    "What this diagram decided is in sections 8.3, 8.5 and 10.5 of v0.32.",
    "Draft 2 sends the first batch alone, for the prompt cache of the Claude "
    "API that the user asked for on 2026-12-15 (v0.88). Until then all "
    "batches went at the same time.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
