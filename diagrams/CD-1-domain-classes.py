"""CD-1: domain classes.

The kinds of thing the product keeps, what it knows about each, and how they
belong together.
UML class diagram. Run this file to write the SVG beside it.
Sources: requirements v0.24, sections 2, 5, 6.1, 7.3, 7.5, 8.1 to 8.5,
9.3 to 9.7 and 11.6, the sample data of the build kit, and diagrams FC-2
and FC-3.

Layout: the service is at the top. Its five parts hang under it in a row.
What a validation and a steering run are made of hangs under those two.
"""

from pathlib import Path

from classdiagram import SOFT, ClassDiagram, class_height
from gane_sarson import INK

# ---- what each class knows ------------------------------------------------

SERVICE = [
    "name: task, project and version",
    "description",
    "status: Drafted, Released or Retired",
    "created by, created at",
]
SCHEMA = [
    "kept as JSON Schema",
    "read by the schema UI as fields:",
    "  name, type, required or optional,",
    "  description, choices",
]
PROPOSAL = [
    "id",
    "service name",
    "proposed spec: description,",
    "  request and response",
    "unsaved edits",
    "state: open, saved or replaced",
]
INSTRUCTION = [
    "text",
    "written by: the user or steering",
]
STANDARD = [
    "text",
    "written by: the chat side or",
    "  the trainer",
]
CHALLENGE = [
    "number",
    "input, which fits the request",
    "expected output, which fits",
    "  the response",
]
VALIDATION = [
    "state: running, finished or stopped",
    "pass criteria: exact match or review",
    "instruction tested (a copy)",
    "review standard used (a copy)",
    "reviewer batches: done and total",
    "started at",
    "when stopped: what could not",
    "  be reached",
]
RESULT = [
    "the worker's answer, or none",
    "passed: yes or no",
    "why, one of six: exact match,",
    "  not an exact match, no usable",
    "  answer, reviewer's verdict,",
    "  earlier verdict kept, review",
    "  could not be completed",
    "fields that differ",
]
REVIEW = [
    "explanation, 300 characters at most",
    "failed fields",
    "standard gap, or none",
    "verdict: pass or fail",
]
DIGEST = [
    "passed, failed and total",
    "for each failed challenge:",
    "  the reason and the failed fields",
    "standard gaps, listed together",
]
RUN = [
    "state: waiting, running or ended",
    "ending, one of six: Nothing to do,",
    "  All passed, Round limit reached,",
    "  No improvement, Stopped, Failed",
    "when failed: why",
    "pass criteria: exact match or review",
    "round limit",
    "knowledge, or none",
    "review standard used (a copy)",
    "starting instruction (a copy),",
    "  or none",
    "kept instruction: the starting one,",
    "  or a round's",
    "started at",
]
ROUND = [
    "number",
    "instruction, written by the trainer",
    "diagnosis",
    "step it has reached, 1 to 5",
]

# ---- the grid -------------------------------------------------------------

BW = 262                       # width of a class
PITCH = 340                    # from one column to the next
X1 = 50


def left(n):
    return X1 + (n - 1) * PITCH


def centre(n):
    return left(n) + BW / 2


def right(n):
    return left(n) + BW


ROW_1 = 100
BUS = ROW_1 + class_height(PROPOSAL) + 35
ROW_2 = BUS + 60
ROW_3 = ROW_2 + class_height(RUN) + 70
ROW_4 = ROW_3 + class_height(RESULT) + 64
BOTTOM = ROW_4 + class_height(REVIEW)

d = ClassDiagram(width=int(right(5) + 50), height=int(BOTTOM + 264))

d.text(40, 38, "CD-1  Domain classes", size=19, anchor="start", weight="bold")
d.text(40, 59, "The kinds of thing the product keeps, what it knows about "
       "each, and how they belong together. UML class diagram. "
       "Accepted 2026-12-04, as draft 2. Draft 3 of 2026-12-15: a sixth "
       "ending, “Stopped”. Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- classes --------------------------------------------------------------

d.klass(left(1), ROW_1, BW, "Proposal", PROPOSAL)
d.klass(left(3), ROW_1, BW, "Service", SERVICE)
d.klass(left(5), ROW_1, BW, "Schema", SCHEMA)

d.klass(left(1), ROW_2, BW, "Instruction", INSTRUCTION)
d.klass(left(2), ROW_2, BW, "Review standard", STANDARD)
d.klass(left(3), ROW_2, BW, "Challenge", CHALLENGE)
d.klass(left(4), ROW_2, BW, "Validation", VALIDATION)
d.klass(left(5), ROW_2, BW, "Steering run", RUN)

d.klass(left(3), ROW_3, BW, "Result", RESULT)
d.klass(left(4), ROW_3, BW, "Digest", DIGEST)
d.klass(left(5), ROW_3, BW, "Round", ROUND)

d.klass(left(3), ROW_4, BW, "Review", REVIEW)

# ---- the service and what is beside it ------------------------------------

beside = ROW_1 + 54
d.link([(right(1), beside), (left(3), beside)])
mid_12 = (right(1) + left(3)) / 2
d.label(mid_12, beside - 9, "is for the name of", anchor="middle")
d.count(right(1) + 8, beside + 17, "any number")
d.count(left(3) - 8, beside + 17, "0..1", anchor="end")

d.part([(right(3), beside), (left(5), beside)])
mid_35 = (right(3) + left(5)) / 2
d.label(mid_35, beside - 9, "its request and its response", anchor="middle")
d.count(left(5) - 8, beside + 17, "2", anchor="end")

# ---- the five parts of a service ------------------------------------------

service_bottom = ROW_1 + class_height(SERVICE)
d.part([(centre(3), service_bottom), (centre(3), ROW_2)])
d.link([(centre(1), ROW_2), (centre(1), BUS), (centre(5), BUS),
        (centre(5), ROW_2)])
d.link([(centre(2), BUS), (centre(2), ROW_2)])
d.link([(centre(4), BUS), (centre(4), ROW_2)])

PARTS = [
    (1, "0..1", None),
    (2, "0..1", None),
    (3, "0..100", None),
    (4, "0..1", "its validation report"),
    (5, "0..1", "its latest run"),
]
for n, count, role in PARTS:
    d.count(centre(n) + 9, ROW_2 - 9, count)
    if role:
        d.label(centre(n) + 9, ROW_2 - 28, role)

# ---- what a validation is made of -----------------------------------------

validation_bottom = ROW_2 + class_height(VALIDATION)
challenge_bottom = ROW_2 + class_height(CHALLENGE)
lane_34 = left(4) - 39
lane_45 = left(5) - 39
result_side = ROW_3 + 70

# Validation and its results
d.part([(left(4), ROW_2 + 135), (lane_34, ROW_2 + 135), (lane_34, result_side),
        (right(3), result_side)])
d.count(lane_34 + 9, validation_bottom + 36, "0..100")
d.label(lane_34 + 9, validation_bottom + 53, ["one for each", "challenge"])

# Validation and its digest
d.part([(centre(4), validation_bottom), (centre(4), ROW_3)])
d.count(centre(4) + 9, ROW_3 - 9, "0..1")
d.label(centre(4) + 9, validation_bottom + 86, ["built when", "it finishes"])

# A result is for a challenge
d.link([(centre(3), challenge_bottom), (centre(3), ROW_3)])
d.count(centre(3) + 9, challenge_bottom + 17, "1")
d.label(centre(3) + 9, (challenge_bottom + ROW_3) / 2 + 4, "is for")
d.count(centre(3) + 9, ROW_3 - 9, "any number")

# A result and its review
result_bottom = ROW_3 + class_height(RESULT)
d.part([(centre(3), result_bottom), (centre(3), ROW_4)])
d.count(centre(3) + 9, ROW_4 - 9, "0..1")
d.label(centre(3) + 46, ROW_4 - 9, "when a reviewer judged it")

# ---- what a steering run is made of ---------------------------------------

run_bottom = ROW_2 + class_height(RUN)

# The baseline
baseline = ROW_2 + 52
d.part([(left(5), baseline), (right(4), baseline)])
gutter = (right(4) + left(5)) / 2
d.label(gutter + 6, baseline - 9, "baseline", anchor="middle")
d.count(right(4) + 7, baseline + 17, "0..1")

# The rounds
d.part([(centre(5), run_bottom), (centre(5), ROW_3)])
d.count(centre(5) + 9, ROW_3 - 9, "any number")
d.label(centre(5) + 9, run_bottom + 30, "up to the round limit")

# The validation of a round
round_side = ROW_3 + 54
round_meets = ROW_2 + 120
d.part([(left(5), round_side), (lane_45, round_side), (lane_45, round_meets),
        (right(4), round_meets)])
d.count(right(4) + 7, round_meets - 8, "0..1")
d.label(lane_45 - 9, validation_bottom + 122, "steps 3 and 4", anchor="end")

# ---- rules the lines cannot show ------------------------------------------

note_y = ROW_2 + class_height(STANDARD) + 62
d.note(left(1), note_y, right(2) - left(1), "Rules the lines cannot show", [
    "A validation has one owner. It is a service's validation report, or a steering",
    "  run's baseline, or the validation of one round. All three are made the same",
    "  way (FC-2).",
    "A service keeps the latest only: one validation report and one steering run.",
    "  A new one takes the place of the earlier one.",
    "A report keeps its own copy of the instruction and of the review standard",
    "  it used. It stays true when the draft is changed later.",
    "One open proposal for each service name at most. A proposal for a new",
    "  service has no service yet.",
    "A service always has a request and a response, because saving them is",
    "  what creates it.",
])

# ---- key ------------------------------------------------------------------

key_y = BOTTOM + 70
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.raw(f'<rect x="103" y="{key_y - 8}" width="52" height="34" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.4"/>'
      f'<line x1="103" y1="{key_y + 4}" x2="155" y2="{key_y + 4}" '
      f'stroke="{INK}" stroke-width="1"/>')
key_text(167, key_y + 4, ["A class: a kind of thing the product keeps.",
                          "Under its name, what it knows about each one"])

d.link([(450, key_y + 8), (502, key_y + 8)])
key_text(514, key_y + 4, ["Two kinds of thing", "belong together"])

d.part([(666, key_y + 8), (718, key_y + 8)])
key_text(730, key_y + 4, ["A part: it is made for the class at the",
                          "diamond, and it goes when that one goes"])

d.count(990, key_y + 12, "0..1")
key_text(1024, key_y + 4, ["How many there can be: 0..1 is none or one,",
                           "0..100 is none up to a hundred"])

d.raw(f'<rect x="1300" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{SOFT}" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(1364, key_y + 4, ["Rules that the", "lines cannot show"])

key_text(103, key_y + 62, [
    "Read a line from one class to the other with the number at the far end: "
    "a service has 0 to 100 challenges, and a result is for 1 challenge.",
    "Not drawn: what the classes do, which is in CD-2, and the tables behind "
    "them, which are in ER-1. The worker, the trainer and the reviewers are "
    "not classes: they are outside the product (UC-1).",
])

d.text(40, key_y + 112, [
    "Sources: requirements v0.24, sections 2, 5, 6.1, 7.3, 7.5, 8.1 to 8.5, "
    "9.3 to 9.7, 11.6, the sample data of the build kit, and diagrams FC-2 "
    "and FC-3. What this diagram decided is in sections 8.3, 9.4 and 9.7 "
    "of v0.25. Draft 2 lets a steering run say why it failed (v0.52).",
    "Draft 3 adds the ending “Stopped”, which the user asked for on "
    "2026-12-15 (v0.91).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
