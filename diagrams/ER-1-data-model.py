"""ER-1: the data model.

The tables behind the domain classes of CD-1, their keys, how their rows
belong together, and what is removed when.
Entity-relationship diagram in crow's foot notation. Run this file to write
the SVG beside it.
Sources: requirements v0.26, sections 5, 6.2, 7.5, 8.1, 8.3, 9.4, 9.7, 10.5
and 11.6, the build kit's diagram-brief.md and implementation-brief.md, and
diagrams DFD-1, DFD-2.1, FC-1, CD-1 and CD-2.

Layout: as in CD-1. The service is at the top, what hangs on it is in the
row under it, and what hangs on a validation or a steering run is in the
last row.
"""

from pathlib import Path

from er import SHADE, ERDiagram, table_height
from gane_sarson import INK

# ---- the tables -----------------------------------------------------------

SERVICE = [
    ("PK", "name", "text: task@project.version"),
    ("", "description", "text"),
    ("", "status", "drafted, released or retired"),
    ("", "request_schema", "JSON Schema"),
    ("", "response_schema", "JSON Schema"),
    ("", "instruction", "text, or none"),
    ("", "instruction_written_by", "user or steering"),
    ("", "review_standard", "text, or none"),
    ("", "review_standard_written_by", "chat side or trainer"),
    ("", "created_by", "the teammate's name, as text"),
    ("", "created_at", "time"),
]
PROPOSAL = [
    ("PK", "id", "number"),
    ("", "service_name", "text. Not a key: see the line"),
    ("", "description", "text"),
    ("", "request_schema", "JSON Schema"),
    ("", "response_schema", "JSON Schema"),
    ("", "unsaved_edits", "JSON, or none"),
    ("", "state", "open, saved or replaced"),
]
CHALLENGE = [
    ("PK", "id", "number"),
    ("FK", "service_name", "its service"),
    ("", "number", "1 to 100, in the order imported"),
    ("", "input", "JSON. Fits the request"),
    ("", "expected_output", "JSON. Fits the response"),
]
VALIDATION = [
    ("PK", "id", "number"),
    ("FK", "report_of_service", "filled for a validation report"),
    ("FK", "baseline_of_run", "filled for a baseline"),
    ("FK", "validation_of_round", "filled for a round's validation"),
    ("", "state", "running, finished or stopped"),
    ("", "pass_criteria", "exact match or review"),
    ("", "instruction_tested", "text. A copy"),
    ("", "review_standard_used", "text, or none. A copy"),
    ("", "batches_done", "number"),
    ("", "batches_total", "number"),
    ("", "started_at", "time"),
    ("", "stopped_because", "text, or none"),
    ("", "digest", "JSON, or none"),
]
RESULT = [
    ("PK FK", "validation_id", "its validation"),
    ("PK FK", "challenge_id", "its challenge"),
    ("", "answer", "JSON, or none"),
    ("", "passed", "yes or no"),
    ("", "why", "one of the six reasons"),
    ("", "fields_that_differ", "JSON list"),
    ("", "review_verdict", "pass or fail, or none"),
    ("", "review_explanation", "text, 300 characters at most"),
    ("", "review_failed_fields", "JSON list, or none"),
    ("", "review_standard_gap", "text, or none"),
]
RUN = [
    ("PK", "id", "number"),
    ("FK", "service_name", "its service. One run for each"),
    ("", "state", "waiting, running or ended"),
    ("", "ending", "one of the six, or none"),
    ("", "failed_because", "text, or none"),
    ("", "pass_criteria", "exact match or review"),
    ("", "round_limit", "number"),
    ("", "knowledge", "text, or none"),
    ("", "review_standard_used", "text, or none. A copy"),
    ("", "starting_instruction", "text, or none. A copy"),
    ("", "starting_written_by", "user or steering, or none"),
    ("", "kept_round", "number. None: the starting one"),
    ("", "started_at", "time. Sets the waiting order"),
]
ROUND = [
    ("PK", "id", "number"),
    ("FK", "run_id", "its steering run"),
    ("", "number", "1 up to the round limit"),
    ("", "instruction", "text, or none until it is written"),
    ("", "diagnosis", "JSON, or none"),
    ("", "step", "1 to 5: the step it has reached"),
]

# ---- the grid -------------------------------------------------------------

TW = 460                       # width of a table
PITCH = 580                    # from one column to the next
X1 = 60


def left(n):
    return X1 + (n - 1) * PITCH


def centre(n):
    return left(n) + TW / 2


def right(n):
    return left(n) + TW


ROW_1 = 100
service_bottom = ROW_1 + table_height(SERVICE)
ROW_2 = service_bottom + 96
LANE = ROW_2 - 52              # the way from the service to its row
challenge_bottom = ROW_2 + table_height(CHALLENGE)
validation_bottom = ROW_2 + table_height(VALIDATION)
run_bottom = ROW_2 + table_height(RUN)
ROW_3 = validation_bottom + 96
BOTTOM = ROW_3 + table_height(RESULT)
NOTES = BOTTOM + 52

d = ERDiagram(width=int(right(3) + 60), height=int(NOTES + 204 + 254))

d.text(40, 38, "ER-1  The data model", size=19, anchor="start", weight="bold")
d.text(40, 59, "The tables behind the domain classes of CD-1, their keys, how "
       "their rows belong together, and what is removed when. "
       "Entity-relationship diagram, crow's foot notation. "
       "Accepted 2026-12-04, as draft 3. Draft 4 of 2026-12-15: a sixth "
       "ending, “Stopped”. Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- tables ---------------------------------------------------------------

d.table(left(1), ROW_1, TW, "proposal", PROPOSAL)
d.table(left(2), ROW_1, TW, "service", SERVICE)

d.table(left(1), ROW_2, TW, "challenge", CHALLENGE)
d.table(left(2), ROW_2, TW, "validation", VALIDATION)
d.table(left(3), ROW_2, TW, "steering_run", RUN)

d.table(left(1), ROW_3, TW, "result", RESULT)
d.table(left(3), ROW_3, TW, "round", ROUND)

# ---- a proposal and the service it is for ---------------------------------

beside = ROW_1 + 76
d.relation([(right(1), beside), (left(2), beside)],
           "zero_or_many", "zero_or_one", dashed=True)
d.text((right(1) + left(2)) / 2, beside - 26, ["is for the", "name of"],
       size=12, style="italic", leading=14)

# ---- what hangs on a service ----------------------------------------------

d.relation([(centre(2) - 130, service_bottom), (centre(2) - 130, LANE),
            (centre(1), LANE), (centre(1), ROW_2)], "one", "zero_or_many")
d.label(centre(1) + 14, ROW_2 - 30, "its challenges, 100 at most")

d.relation([(centre(2), service_bottom), (centre(2), ROW_2)],
           "one", "zero_or_one")
d.label(centre(2) + 14, ROW_2 - 30, "its validation report")

d.relation([(centre(2) + 130, service_bottom), (centre(2) + 130, LANE),
            (centre(3), LANE), (centre(3), ROW_2)], "one", "zero_or_one")
d.label(centre(3) + 14, ROW_2 - 30, "its latest steering run")

# ---- what hangs on a steering run -----------------------------------------

baseline = ROW_2 + 76
d.relation([(left(3), baseline), (right(2), baseline)], "one", "zero_or_one")
d.text((right(2) + left(3)) / 2, baseline - 14, "its baseline", size=12,
       style="italic")

d.relation([(centre(3), run_bottom), (centre(3), ROW_3)],
           "one", "zero_or_many")
d.label(centre(3) + 14, ROW_3 - 30, "its rounds, up to the round limit")

round_side = ROW_3 + 60
round_meets = centre(2) + 130
d.relation([(left(3), round_side), (round_meets, round_side),
            (round_meets, validation_bottom)], "one", "zero_or_one")
d.label(round_meets + 34, round_side - 10, "its validation, steps 3 and 4")

# ---- what hangs on a validation -------------------------------------------

result_side = ROW_3 + 120
result_leaves = centre(2) - 130
d.relation([(result_leaves, validation_bottom), (result_leaves, result_side),
            (right(1), result_side)], "one", "zero_or_many")
d.label(right(1) + 28, result_side - 10, "its results, one for each challenge")

d.relation([(centre(1), challenge_bottom), (centre(1), ROW_3)],
           "one", "zero_or_many")
d.label(centre(1) + 14, ROW_3 - 30, "the results it has")

# ---- where the classes of CD-1 are kept -----------------------------------

d.note(left(3), ROW_1, TW, "Where the twelve classes of CD-1 are kept", [
    "Seven classes are a table each.",
    "The other five are kept as columns of the row they",
    "  belong to:",
    "Schema: two columns of service, and two of proposal.",
    "Instruction: two columns of service.",
    "Review standard: two columns of service.",
    "Digest: one column of validation.",
    "Review: the four review columns of result.",
])

# ---- what is removed, and the rules ---------------------------------------

NOTE_W = (right(3) - left(1) - 30) / 2
d.note(left(1), NOTES, NOTE_W, "What is removed, and when", [
    "A draft is deleted: the service goes, with its challenges, its validation report and its",
    "  steering run. Its proposals stay. A released or retired service is never deleted.",
    "Challenges are imported, or are cleared by a saved spec: the earlier challenges go, and with",
    "  them the validation report and the steering run. The instruction and the review standard stay.",
    "validate is called: the earlier validation report goes at once, with its results.",
    "steering is called: the earlier run goes at once, with its rounds, their validations and results.",
    "A proposal is never removed. A saved or a replaced one stays, so that its view can still show",
    "  how it ended.",
])
d.note(left(1) + NOTE_W + 30, NOTES, NOTE_W, "Rules the lines cannot show", [
    "A validation has one owner: exactly one of its three FK columns is filled.",
    "One open proposal for each service name. A challenge's number is unique in its service.",
    "A kept verdict is a copy. A result whose why is “earlier verdict kept” holds its own review",
    "  columns. It is found by comparing the answer with the answers to the same challenge in the",
    "  earlier validations of the run.",
    "A run is going on a service while its steering run has not ended, or its validation report is",
    "  running. After a restart, such a steering run is marked failed and such a report stopped.",
    "There is no table of teammates. created_by is the name that comes with the call.",
    "A round is added when its step 1 begins. Its instruction is none until the trainer has written it.",
    "A failed run says why in failed_because. A draft gets its starting instruction back with who wrote it.",
])

# ---- key ------------------------------------------------------------------

key_y = NOTES + 204 + 70
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.raw(f'<rect x="103" y="{key_y - 8}" width="52" height="34" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.4"/>'
      f'<rect x="103" y="{key_y - 8}" width="52" height="12" fill="{SHADE}" '
      f'stroke="{INK}" stroke-width="1.4"/>')
key_text(167, key_y + 4, ["A table. One line for each column:",
                          "its name, and what it holds"])

d.text(398, key_y + 5, "PK", size=10.5, anchor="start", weight="bold")
d.text(398, key_y + 19, "FK", size=10.5, anchor="start", weight="bold")
key_text(424, key_y + 4, ["The key: it names one row of the table",
                          "Points to the key of a row in another table"])


d.relation([(700, key_y + 8), (756, key_y + 8)], None, "one")
key_text(768, key_y + 4, ["Exactly one row", "at this end"])
d.relation([(888, key_y + 8), (944, key_y + 8)], None, "zero_or_one")
key_text(956, key_y + 4, ["No row or one row", "at this end"])
d.relation([(1092, key_y + 8), (1148, key_y + 8)], None, "zero_or_many")
key_text(1160, key_y + 4, ["No row, one row or", "many at this end"])
d.raw(f'<line x1="1306" y1="{key_y + 8}" x2="1362" y2="{key_y + 8}" '
      f'stroke="{INK}" stroke-width="1.3" stroke-dasharray="6 4"/>')
key_text(1374, key_y + 4, ["Matched by name. The service may not",
                           "exist yet, so the database cannot check it"])

key_text(103, key_y + 62, [
    "Read a line from one table to the other, with the mark at the far end: "
    "a service has no challenge, one or many, and a challenge belongs to "
    "exactly one service.",
    "A JSON column holds a value that is always read and written in one "
    "piece: a schema, a challenge's input, an answer, a digest. The six "
    "reasons and the six endings are the ones of CD-1.",
    "The database is SQLite, in one file on the server. Only the Store of "
    "CD-2 touches it, so another database can take its place later without "
    "a change to the other parts.",
    "Not drawn: the indexes, and the server's settings, which are not kept "
    "in the database.",
])

d.text(40, key_y + 140, [
    "Sources: requirements v0.26, sections 5, 6.2, 7.5, 8.1, 8.3, 9.4, 9.7, "
    "10.5, 11.6, the build kit's diagram-brief.md and "
    "implementation-brief.md, and diagrams DFD-1, DFD-2.1, FC-1, CD-1 and "
    "CD-2.",
    "What this diagram decided is in sections 7.5, 8.1, 8.3, 10.6 and 11.6 "
    "of v0.27. Draft 2 lets a round's instruction be none until the trainer "
    "has written it, as SD-09 needs (v0.46). Draft 3 adds failed_because and "
    "starting_written_by to steering_run (v0.52).",
    "Draft 4 counts six endings, for the stop that the user asked for on "
    "2026-12-15 (v0.91).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
