"""SD-03: import challenges.

What happens, step by step, from the moment a teammate gives the challenges
until the rows are stored on the service, or refused.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.29, sections 8.1, 10.3 (R-06), 10.6, 11.1, 11.2 and
11.6, the build kit's flows.md (flows A3 and G), and diagrams DFD-1, FC-1 and
ER-1.
Draft 2 of 2026-12-09, for requirements v0.75: the challenges can come in any
form.

Layout: as in SD-01. No view takes part, so there are four participants.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 420
T, C, S, D = (190 + n * PITCH for n in range(4))
HEAD_W, HEAD_H = 236, 52
HEAD_Y = 122
OWN_W = 336

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 52), (3, 50), (4, 46), (5, 50), (6, 70), (7, 106), (8, 58),
    ("alt", 52),
    (9, 82), (10, 66), (11, 80),
    ("else", 30),
    (12, 68), (13, 62),
    ("end", 28),
]:
    y += gap
    Y[step] = y

BOTTOM = Y["end"] + 30

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60), height=int(BOTTOM + 302))

d.text(40, 38, "SD-03  Import challenges", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "What happens, step by step, from the moment a teammate "
       "gives the challenges until the rows are stored on the service, or "
       "refused. UML sequence diagram. Accepted 2026-12-03. Draft 2 of "
       "2026-12-09: the challenges can come in any form.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, S, D):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store", "and the database")

# ---- Claude prepares the rows ---------------------------------------------

d.call(T, C, Y[1], ["attaches challenges.csv:",
                    "“Here are my challenges.”"], 1)
d.call(C, S, Y[2], "read-spec (name)", 2)
d.call(S, D, Y[3], "looks up the service", 3)
d.answer(D, S, Y[4], "its request and its response", 4)
d.answer(S, C, Y[5], "the request and the response: the name and the type "
                     "of every field", 5)
d.own(C, Y[6], OWN_W, ["reads the rows, here with a script in its",
                       "sandbox: works out which columns are the",
                       "input and which the expected output,",
                       "converts each value to the type of its field,",
                       "and fits a value to the spec only when its",
                       "meaning is clear"], 6)

# ---- the import -----------------------------------------------------------

d.call(C, S, Y[7], ["import-challenges",
                    "(name, rows: each with an input and an expected "
                    "output)"], 7)
d.own(S, Y[8], OWN_W, ["makes the checks of FC-1. The last of them:",
                       "1 to 100 rows, and every row fits the",
                       "request and the response"], 8)

FRAME_X = T - HEAD_W / 2 - 14
FRAME_W = D + HEAD_W / 2 + 14 - FRAME_X
d.fragment(FRAME_X, Y["alt"], FRAME_W, Y["end"] - Y["alt"], "alt",
           "every check passes")

d.call(S, D, Y[9], ["in one step: removes the service's earlier",
                    "challenges, its validation report and its steering",
                    "run, and stores the rows, numbered from 1"], 9)
d.answer(S, C, Y[10], ["imported: the number of rows, the first five rows",
                       "as they are stored, and what was removed"], 10)
d.answer(C, T, Y[11], ["“Imported 5 challenges from challenges.csv. I took",
                       "subject and body as the input. Please check that",
                       "they arrived unchanged:” and a table of the rows"],
         11)

d.divider(FRAME_X, FRAME_W, Y["else"], "a check fails")

d.answer(S, C, Y[12], ["the refusal, with its reason and the next step. For "
                       "rows",
                       "that do not fit: the number of each, and what is "
                       "wrong"], 12)
d.answer(C, T, Y[13], ["“Rows 2 and 4 do not fit the request: body",
                       "is missing. Nothing was imported.”"], 13)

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
    "The challenges can come in any form: a file of any kind, as in step 1, "
    "or rows typed or pasted into the chat. The server never sees what the "
    "teammate gave, only the rows of step 7.",
    "Step 6 is Claude's own work, and not a part of the product. A file of "
    "rows and columns it parses with a script in its sandbox. Anything "
    "else, such as pasted text, a PDF or a picture, it reads itself.",
    "When the columns are unclear, or fitting a value would be a guess, "
    "Claude asks the teammate before step 7. When it finds no challenges in "
    "what the teammate gave, it says so and calls no tool.",
    "The server converts nothing: a value of the wrong type makes its row "
    "unfit. In step 11 Claude also names every value that it fitted to the "
    "spec.",
    "All or nothing. One row that does not fit refuses the whole import, and "
    "the refusal lists every such row at once. Rows are numbered from 1 in "
    "the order of step 7, and the reports use the same numbers.",
    "An import replaces. It never adds, and it asks for no agreement. The "
    "answer of step 10 says how many earlier challenges were replaced, and "
    "whether a validation report and a steering run were removed.",
    "Step 10 gives only the first five rows, so that the answer stays small "
    "with 100 challenges. read-challenges gives them all. The instruction "
    "and the review standard stay as they are.",
    "Not drawn: a name with no saved spec is refused in step 2 already. The "
    "other refusals of step 8, such as a service that is not a draft or a "
    "run that is going, are in FC-1 and SD-10.",
])

d.text(40, key_y + 196, [
    "Sources: requirements v0.29, sections 8.1, 10.3 (R-06), 10.6, 11.1, "
    "11.2, 11.6, the build kit's flows.md (flows A3 and G), and diagrams "
    "DFD-1, FC-1 and ER-1.",
    "What this diagram decided is in sections 8.1, 11.2 and 11.6 of v0.30.",
    "Draft 2 lets the challenges come in any form, which the user decided "
    "on 2026-12-09, and lets Claude fit a value whose meaning is clear "
    "(v0.75).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
