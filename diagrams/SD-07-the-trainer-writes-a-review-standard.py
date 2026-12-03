"""SD-07: the trainer writes a review standard.

What happens when a teammate lets the trainer write the review standard,
outside a steering run: what the trainer is given, how often it is asked,
and when the standard is saved.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.33, sections 8.4, 9.5, 9.7, 10.5, 11.3 and 11.6,
the build kit's flows.md (flows I1 and I3), and diagrams DFD-2.6, FC-1, CD-2
and ER-1.

Layout: as in SD-01. The Claude API is drawn, because this is the first
sequence in which the server calls it. The Claude API client, through which
it is reached, has no lifeline of its own.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 300
T, C, S, R, A, D = (170 + n * PITCH for n in range(6))
HEAD_W, HEAD_H = 224, 52
HEAD_Y = 122
OWN_W = 276

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 60), (3, 52), (4, 76), (5, 50), (6, 62), (7, 52), (8, 50),
    ("alt", 52),
    (9, 58), (10, 44), (11, 62), (12, 60), (13, 62),
    ("else", 30),
    (14, 68), (15, 62), (16, 62),
    ("end", 28),
]:
    y += gap
    Y[step] = y

BOTTOM = Y["end"] + 30

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60), height=int(BOTTOM + 260))

d.text(40, 38, "SD-07  The trainer writes a review standard", size=19,
       anchor="start", weight="bold")
d.text(40, 59, "What happens when a teammate lets the trainer write the "
       "review standard, outside a steering run: what the trainer is given, "
       "how often it is asked, and when the standard is saved. "
       "UML sequence diagram. Accepted 2026-12-03.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, S, R, A, D):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(R, HEAD_Y, HEAD_W, HEAD_H, "Trainer", "a role the Claude API plays")
d.head(A, HEAD_Y, HEAD_W, HEAD_H, "Claude API",
       "through the Claude API client", outside=True)
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store", "and the database")

# ---- the trainer is asked -------------------------------------------------

d.call(T, C, Y[1], ["“Let the trainer write", "the review standard.”"], 1)
d.call(C, S, Y[2], ["write-review-standard (name, no standard,",
                    "knowledge: what Claude knows of the task)"], 2)
d.own(S, Y[3], OWN_W, ["reads the service from the Store, and",
                       "makes the checks of FC-1: a draft, no",
                       "run going, and it has challenges"], 3)
d.call(S, R, Y[4], ["hands over the description, the spec,",
                    "the challenges and the knowledge"], 4)
d.own(R, Y[5], OWN_W, ["builds one fresh call: the fixed rules for",
                       "writing a standard, and these four items"], 5)
d.call(R, A, Y[6], ["the call: write a review",
                    "standard for this service"], 6)
d.answer(A, R, Y[7], "the answer, as text", 7)
d.own(R, Y[8], OWN_W, ["checks that the answer is usable. If it is",
                       "not, or none came in time, sends the",
                       "call once more, and only once"], 8)

# ---- the two outcomes -----------------------------------------------------

FRAME_X = T - HEAD_W / 2 - 14
FRAME_W = D + HEAD_W / 2 + 14 - FRAME_X
d.fragment(FRAME_X, Y["alt"], FRAME_W, Y["end"] - Y["alt"], "alt",
           "a usable answer came, on the first or the second try")

d.answer(R, S, Y[9], "the review standard", 9)
d.own(S, Y[10], OWN_W, ["makes the checks of step 3 again,",
                        "because the call took time"], 10)
d.call(S, D, Y[11], "saves the standard on the service, in place of the "
                    "earlier one, and records that the trainer wrote it", 11)
d.answer(S, C, Y[12], ["saved: the review standard,",
                       "and that the trainer wrote it"], 12)
d.answer(C, T, Y[13], ["“The trainer wrote this review standard: …",
                       "Please check that it judges as you would.”"], 13)

d.divider(FRAME_X, FRAME_W, Y["else"], "no usable answer came on two tries")

d.answer(R, S, Y[14], ["the failure, and", "what went wrong"], 14)
d.answer(S, C, Y[15], ["the failure, with its reason and",
                       "the next step. Nothing was saved"], 15)
d.answer(C, T, Y[16], ["“The trainer could not write a standard.",
                       "Shall I try again, or will you say the rules?”"], 16)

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

d.fragment(1222, key_y - 6, 62, 30, "alt", "")
key_text(1296, key_y + 4, ["Only one of the two cases happens.",
                           "Each case is named in bold"])

key_text(103, key_y + 62, [
    "With a standard in the call, steps 4 to 10 do not happen: the text is "
    "saved as it is written, and the record says that the chat side wrote "
    "it (flows I1 and I3).",
    "A usable answer has ended normally, which means it was not cut off and "
    "not refused, and it is not empty. Whatever goes wrong on the first try, "
    "there is one more try, and no third.",
    "The call waits for the trainer. The time limit for one call to the "
    "Claude API is a server setting, and it must leave room for two tries "
    "inside the 240 seconds that Claude allows one tool call.",
    "Saving asks for no agreement and removes nothing: the validation report "
    "and the steering run each recorded the standard they used (ER-1). If a "
    "check fails in step 10, nothing is saved, and the call is refused.",
    "The knowledge is used for this one call and is not kept. The challenges "
    "and the knowledge leave the internal network in step 6, as with every "
    "call to the Claude API.",
    "Not drawn: the trainer writing a standard at the start of a steering "
    "run. That uses steps 4 to 9, and then the run goes on (SD-08).",
])

d.text(40, key_y + 168, [
    "Sources: requirements v0.33, sections 8.4, 9.5, 9.7, 10.5, 11.3, 11.6, "
    "the build kit's flows.md (flows I1 and I3), and diagrams DFD-2.6, FC-1, "
    "CD-2 and ER-1.",
    "What this diagram decided is in sections 8.4 and 10.5 of v0.34.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
