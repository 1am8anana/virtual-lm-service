"""FC-1: can this call go ahead?

The checks the server makes before it carries out a call, in their order.
Flowchart. Run this file to write the SVG beside it.
Sources: requirements v0.21, sections 5, 6.3, 6.4, 7.5, 8.1 to 8.4, 9.3,
11.1 to 11.3, 11.6 and 11.7.

Layout: the checks run down the middle. A call that may go ahead early
leaves to the left. A refusal leaves to the right. The tables that three of
the checks use are on the left, joined to their check by a dotted line.
"""

from pathlib import Path

from flowchart import Flowchart, GREY
from gane_sarson import INK

# ---- the grid -------------------------------------------------------------

CX = 650                       # centre of the column of checks
STEP_X = 330                   # from one column to the next
DW, DH = 250, 120              # a check
TW, TH = 250, 60               # a start or an outcome

START = 130                    # centre heights of the rows
R1, R2, R3, R4, R5, R6, R7 = (270 + 170 * i for i in range(7))
END = R7 + 150


def col(n):
    return CX + n * STEP_X


d = Flowchart(width=col(3) + TW / 2 + 50, height=END + 250)

d.text(40, 38, "FC-1  Can this call go ahead?", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "The checks the server makes before it carries out a call, in "
       "their order. Flowchart. Accepted 2026-12-04, as draft 2. Draft 3 of "
       "2026-12-15: stop-steering goes ahead like a read. Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- symbols --------------------------------------------------------------


def check(cx, cy, lines):
    d.decision(cx, cy, DW, DH, lines)


def go(cx, cy, lines):
    d.terminator(cx, cy, TW, TH, lines)


def refuse(cx, cy, lines):
    d.terminator(cx, cy, TW, TH, lines, fill=GREY)


d.terminator(CX, START, 300, 74,
             "A call arrives:\none of the 15 tools,\n"
             "or a request over HTTP")

check(CX, R1, "Is it\nlist-services?")
go(col(-1), R1, "Go ahead")

check(CX, R2, "Does a service with\nthis name exist?")
check(col(1), R2, "Is the call\nwrite-spec?")
check(col(2), R2, "Does the name\nfit the template?")
go(col(3), R2, "Go ahead,\nas a new service")
refuse(col(1), R3, "Refuse: no service\nhas this name")
refuse(col(2), R3, "Refuse, and say which\npart of the name is wrong")

check(CX, R3, "Is the call a read,\nor stop-steering?")
go(col(-1), R3, "Go ahead: allowed in every\nstatus, and while a run goes")

check(CX, R4, "Does the status\nallow the call?")
refuse(col(1), R4, "Refuse, and name the\nstatus and the next step")

check(CX, R5, "Is a steering run or\na validation going\non this service?")
check(col(1), R5, "Is the call a use:\ncall-service or HTTP?")
refuse(col(2), R5, "Refuse: wait until\nthe run has finished")

check(CX, R6, "Does the service have\nwhat the call needs?")
refuse(col(1), R6, "Refuse, and name what is\nmissing and the tool that adds it")

check(CX, R7, "Is what the call\ncarries acceptable?")
refuse(col(1), R7, "Refuse, and name the rows\nor the fields that do not fit")

go(CX, END, "Go ahead")

# ---- the tables three of the checks use -----------------------------------

note_right = CX - DW / 2 - 60

d.note(note_right, R4, 330, "The status each call needs", [
    "call-service, HTTP: Drafted or Released",
    "service-transition, to retire: Released",
    "every other call: Drafted",
])
d.note(note_right, R6, 400, "What each call needs on the service", [
    "validate: an instruction and challenges, and in review",
    "  mode a saved review standard",
    "steering: challenges",
    "call-service, HTTP: an instruction",
    "write-review-standard with no text: challenges",
    "every other call: nothing",
])
d.note(note_right, R7, 400, "What each call must carry", [
    "import-challenges: 1 to 100 rows, and every row",
    "  fits the request and the response",
    "call-service, HTTP: a request that fits the request schema",
    "write-spec, Save schema: a request and a response",
    "  that are each a JSON Schema of an object",
    "every other call: nothing more to check",
])
for row in (R4, R6, R7):
    d.link((note_right, row), (CX - DW / 2, row))

# ---- flows ----------------------------------------------------------------

half_w, half_h = DW / 2, DH / 2


def down(cx, y1, y2, label=None, side="right"):
    d.flow([(cx, y1), (cx, y2)], label, side=side)


def across(x1, x2, y, label=None):
    d.flow([(x1, y), (x2, y)], label)


down(CX, START + 37, R1 - half_h)

# Is it list-services?
across(CX - half_w, col(-1) + TW / 2, R1, "Yes")
down(CX, R1 + half_h, R2 - half_h, "No")

# Does a service with this name exist?
across(CX + half_w, col(1) - half_w, R2, "No")
down(CX, R2 + half_h, R3 - half_h, "Yes")
across(col(1) + half_w, col(2) - half_w, R2, "Yes")
down(col(1), R2 + half_h, R3 - TH / 2, "No")
across(col(2) + half_w, col(3) - TW / 2, R2, "Yes")
down(col(2), R2 + half_h, R3 - TH / 2, "No")

# Is the call a read?
across(CX - half_w, col(-1) + TW / 2, R3, "Yes")
down(CX, R3 + half_h, R4 - half_h, "No")

# Does the status allow the call?
across(CX + half_w, col(1) - TW / 2, R4, "No")
down(CX, R4 + half_h, R5 - half_h, "Yes")

# Is a run going on this service?
across(CX + half_w, col(1) - half_w, R5, "Yes")
down(CX, R5 + half_h, R6 - half_h, "No", side="left")
across(col(1) + half_w, col(2) - TW / 2, R5, "No")
join_y = R5 + half_h + 25
d.flow([(col(1), R5 + half_h), (col(1), join_y), (CX, join_y)], "Yes",
       side="right")

# Does the service have what the call needs?
across(CX + half_w, col(1) - TW / 2, R6, "No")
down(CX, R6 + half_h, R7 - half_h, "Yes")

# Is what the call carries acceptable?
across(CX + half_w, col(1) - TW / 2, R7, "No")
down(CX, R7 + half_h, END - TH / 2, "Yes")

# ---- key ------------------------------------------------------------------

key_y = END + 92
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.terminator(131, key_y + 8, 56, 26, "")
key_text(170, key_y + 4, ["The start, or a call", "that may go ahead"])

d.terminator(359, key_y + 8, 56, 26, "", fill=GREY)
key_text(398, key_y + 4, ["A refusal, with what", "the message says"])

d.decision(590, key_y + 8, 58, 34, "")
key_text(630, key_y + 4, ["A check, answered", "yes or no"])

d.raw(f'<rect x="800" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="#777777" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(864, key_y + 4, ["The table a check uses,", "one line for each kind of call"])

d.flow([(1090, key_y + 8), (1142, key_y + 8)])
key_text(1154, key_y + 4, ["The next check,", "or the outcome"])

key_text(103, key_y + 62,
         ["The checks are made in this order, and the first one that fails "
          "gives the refusal. Every refusal is a friendly message that names "
          "the next step.",
          "Save schema, the tool that only the view can call, passes the same "
          "checks as write-spec. It must also carry a proposal that is still "
          "open, and the user's agreement when challenges would be cleared. "
          "For a new service too, what these two calls carry is checked before they go ahead.",
          "stop-steering needs no run to be going. With none, it changes "
          "nothing, and it answers with how the last run ended."])

d.text(40, key_y + 126, [
    "Sources: requirements v0.21, sections 5, 6.3, 6.4, 7.5, 8.1 to 8.4, "
    "9.3, 11.1 to 11.3, 11.6, 11.7. What this diagram decided is in "
    "sections 6.4, 7.5, 11.1 and 11.6 of v0.22. Draft 2 adds the check of "
    "the request and the response that write-spec and Save schema carry (v0.54).",
    "Draft 3 lets stop-steering go ahead like a read, for the stop that the "
    "user asked for on 2026-12-15 (v0.91).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
