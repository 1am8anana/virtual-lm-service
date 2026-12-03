"""DFD-1: level 1 of the Virtual API Service Builder.

Opens up box 0 of DFD-0 into six processes and four data stores.
Gane & Sarson notation. Run this file to write DFD-1-level-1.svg beside it.
Sources: requirements v0.18, sections 6.3, 6.4, 7.3, 8.1 to 8.5, 9.1 to 9.5,
11.1 to 11.4, 11.6 and 11.7.

Layout: the processes that define a service are on the left, the processes
that run it are on the right, and the data stores they share are between
them. An entity or a store that several processes use is drawn more than
once and marked, so that no two flows cross.
"""

from pathlib import Path

from gane_sarson import Diagram, INK

# ---- the grid -------------------------------------------------------------

ENTITY_W, PROCESS_W, STORE_W = 150, 190, 200
SMALL, TALL = 96, 265          # entity heights: for one process, or for two
STORE_H = 44

X_ASK = 56                                  # entities on the left edge
X_DEFINE = X_ASK + ENTITY_W + 200           # processes that define a service
X_STORE = X_DEFINE + PROCESS_W + 210        # data stores
X_RUN = X_STORE + STORE_W + 210             # processes that run a service
X_OUT = X_RUN + PROCESS_W + 222             # entities on the right edge

ROW_A = 104                                 # top edges of the three rows
ROW_B = ROW_A + 344 + 60
ROW_C = ROW_B + 310 + 60

d = Diagram(width=X_OUT + ENTITY_W + 48, height=ROW_C + 344 + 150)

d.text(40, 38, "DFD-1  Level 1", size=19, anchor="start", weight="bold")
d.text(40, 59, "Opens up box 0 of DFD-0 into six processes and four data "
       "stores. Gane & Sarson notation. Accepted 2026-12-03. Changed since, "
       "to be confirmed: the trainer's input also names the review standard and the instructions.",
       size=12.5, anchor="start", fill="#444444")

# ---- processes ------------------------------------------------------------

d.process(X_DEFINE, ROW_A, PROCESS_W, 344, "1", "Design\nthe spec",
          place="write-spec\nSave schema, in the view\nread-spec", name_size=15)
d.process(X_DEFINE, ROW_B, PROCESS_W, 300, "2",
          "Maintain the\ndraft's contents",
          place="write-instruction\nimport-challenges\nwrite-review-standard\n"
                "and their three read tools", name_size=15)
d.process(X_DEFINE, ROW_C + 76, PROCESS_W, 150, "3",
          "List services and\nchange their status",
          place="list-services\nservice-transition", name_size=15)

d.process(X_RUN, ROW_A, PROCESS_W, 344, "4", "Run a service\non a request",
          place="call-service\nPOST /services/{name}", name_size=15)
d.process(X_RUN, ROW_B, PROCESS_W, 310, "5",
          "Validate against\nthe challenges",
          place="validate\nread-validation-report", name_size=15)
d.process(X_RUN, ROW_C, PROCESS_W, 344, "6", "Steer the\ninstruction",
          place="steering, and its view\nwrite-review-standard,\n"
                "when the trainer writes it\nread-steering-report",
          name_size=15)

# ---- data stores ----------------------------------------------------------


def store(centre_y, ident, name, repeated):
    d.store(X_STORE, centre_y - STORE_H / 2, STORE_W, STORE_H, ident, name,
            repeated=repeated)


SERVICES_A = ROW_A + 100       # centre heights of the stores
CHALLENGES_B = ROW_B + 56
SERVICES_B = ROW_B + 152
VALIDATION = ROW_B + 258
CHALLENGES_C = ROW_C + 56
SERVICES_C = ROW_C + 152
STEERING = ROW_C + 258

store(SERVICES_A, "D1", "Services", True)
store(CHALLENGES_B, "D2", "Challenges", True)
store(SERVICES_B, "D1", "Services", True)
store(VALIDATION, "D3", "Validation reports", False)
store(CHALLENGES_C, "D2", "Challenges", True)
store(SERVICES_C, "D1", "Services", True)
store(STEERING, "D4", "Steering reports", False)

# ---- external entities ----------------------------------------------------


def entity(x, y, h, letter, name, repeated):
    d.entity(x, y, ENTITY_W, h, letter, name, name_size=14.5,
             repeated=repeated)


entity(X_ASK, ROW_A + 14, SMALL, "a", "Teammate", True)
entity(X_ASK, ROW_A + 249, TALL, "b", "Conversation\nClaude", True)
entity(X_ASK, ROW_C + 104, SMALL, "b", "Conversation\nClaude", True)

entity(X_OUT, ROW_A + 14, SMALL, "c", "HTTP client", False)
entity(X_OUT, ROW_A + 124, SMALL, "d", "Worker", False)
entity(X_OUT, ROW_A + 249, TALL, "b", "Conversation\nClaude", True)
entity(X_OUT, ROW_B + 215, TALL, "e", "Claude API", False)
entity(X_OUT, ROW_C + 124, SMALL, "b", "Conversation\nClaude", True)
entity(X_OUT, ROW_C + 234, SMALL, "a", "Teammate", True)

# ---- flows ----------------------------------------------------------------

ask_edge = X_ASK + ENTITY_W                 # right edge of a left entity
define_in, define_out = X_DEFINE, X_DEFINE + PROCESS_W
store_in, store_out = X_STORE, X_STORE + STORE_W
run_in, run_out = X_RUN, X_RUN + PROCESS_W
out_edge = X_OUT - 7                        # outer edge of a right entity


def right(x1, x2, y, label, side="above"):
    d.flow([(x1, y), (x2, y)], label, side=side)


def left(x1, x2, y, label, side="above"):
    d.flow([(x2, y), (x1, y)], label, side=side)


# Process 1, Design the spec
right(ask_edge, define_in, ROW_A + 39, "Field edits,\ndecision to save")
left(ask_edge, define_in, ROW_A + 85, "Proposed spec,\nsave outcome")
right(ask_edge, define_in, ROW_A + 274, "Proposed spec")
left(ask_edge, define_in, ROW_A + 320, "Spec, unsaved edits,\nsave outcome")
right(define_out, store_in, SERVICES_A - 11, "Saved spec")
left(define_out, store_in, SERVICES_A + 11, "Saved spec, status", side="below")
clear_x = X_STORE + 120
d.flow([(define_out, ROW_A + 200), (clear_x, ROW_A + 200),
        (clear_x, CHALLENGES_B - STORE_H / 2)],
       "Clearing of challenges\n(the reports go with them)")
count_x = X_STORE + 70
d.flow([(count_x, CHALLENGES_B - STORE_H / 2), (count_x, ROW_A + 250),
        (define_out, ROW_A + 250)], "Number of challenges", at=1)

# Process 2, Maintain the draft's contents
right(ask_edge, define_in, ROW_B + 39, "Instruction, challenge\nrows, review standard")
left(ask_edge, define_in, ROW_B + 85, "Saved contents,\nrows that do not fit")
right(define_out, store_in, CHALLENGES_B - 11, "Challenges")
left(define_out, store_in, CHALLENGES_B + 11, "Challenges", side="below")
right(define_out, store_in, SERVICES_B - 11, "Instruction,\nreview standard")
left(define_out, store_in, SERVICES_B + 11,
     "Schemas, instruction,\nreview standard", side="below")

# Process 3, List services and change their status
right(ask_edge, define_in, ROW_C + 129, "Delete, release\nor retire")
left(ask_edge, define_in, ROW_C + 175, "Service list,\nconfirmation")
right(define_out, store_in, SERVICES_C - 11, "New status,\nor deletion")
left(define_out, store_in, SERVICES_C + 11, "Names, statuses,\ndescriptions",
     side="below")

# Process 4, Run a service on a request
right(store_out, run_in, SERVICES_A, "Status, instruction,\nschemas")
left(run_out, out_edge, ROW_A + 39, "Service request")
right(run_out, out_edge, ROW_A + 85, "Status and response")
right(run_out, out_edge, ROW_A + 149, "Instruction, request,\nresponse schema")
left(run_out, out_edge, ROW_A + 195, "Answer in the\nresponse shape")
left(run_out, out_edge, ROW_A + 274, "Service request")
right(run_out, out_edge, ROW_A + 320, "Status and response")

# Process 5, Validate against the challenges
right(store_out, run_in, CHALLENGES_B, "Challenges")
right(store_out, run_in, SERVICES_B, "Instruction, response\nschema, review standard")
left(store_out, run_in, VALIDATION - 11, "Validation report")
right(store_out, run_in, VALIDATION + 11, "Validation report", side="below")
left(run_out, out_edge, ROW_B + 39, "Pass criteria")
right(run_out, out_edge, ROW_B + 85, "Validation report,\nor “still running”")
right(run_out, out_edge, ROW_B + 240,
      "Review standard, response\nfields, up to 10 results")
left(run_out, out_edge, ROW_B + 286,
     "Verdicts, explanations,\nfailed fields, standard gaps")

# Process 6, Steer the instruction
right(store_out, run_in, CHALLENGES_C, "Challenges")
right(store_out, run_in, SERVICES_C - 11,
      "Description, spec,\ninstruction, review standard")
left(store_out, run_in, SERVICES_C + 11,
     "Instructions,\ntrainer's review standard", side="below")
left(store_out, run_in, STEERING - 11, "Run state, rounds,\nknowledge")
right(store_out, run_in, STEERING + 11, "Steering report", side="below")
right(run_out, out_edge, ROW_C + 39,
      "Description, spec, challenges,\nknowledge, review standard,\n"
      "instructions, digests")
left(run_out, out_edge, ROW_C + 85, "Instruction, diagnosis,\nreview standard")
left(run_out, out_edge, ROW_C + 149, "Pass criteria, round\nlimit, knowledge")
right(run_out, out_edge, ROW_C + 195,
      "Steering report, review\nstandard, question to explain")
right(run_out, out_edge, ROW_C + 282, "Steering progress")

# Between the processes that run a service
up_x, down_x = X_RUN + 83, X_RUN + 107
d.flow([(up_x, ROW_B), (up_x, ROW_A + 344)], "Challenge\ninput", side="left")
d.flow([(down_x, ROW_A + 344), (down_x, ROW_B)], "Worker's\nanswer",
       side="right")
d.flow([(up_x, ROW_C), (up_x, ROW_B + 310)], "Pass criteria,\nearlier verdicts",
       side="left")
d.flow([(down_x, ROW_B + 310), (down_x, ROW_C)], "Results,\ndigest",
       side="right")

# ---- key ------------------------------------------------------------------

key_y = ROW_C + 344 + 50
d.raw(f'<line x1="40" y1="{key_y - 20}" x2="{d.width - 40}" y2="{key_y - 20}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, lines):
    d.text(x, key_y + 4, lines, size=11.5, anchor="start", leading=14)


d.entity(103, key_y - 4, 40, 30, "", "", repeated=True)
key_text(154, ["External entity, with its letter",
               "from DFD-0. A corner line means",
               "it is drawn more than once"])

d.raw(f'<rect x="380" y="{key_y - 8}" width="46" height="36" rx="7" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.4"/>'
      f'<line x1="380" y1="{key_y + 3}" x2="426" y2="{key_y + 3}" '
      f'stroke="{INK}" stroke-width="1"/>'
      f'<line x1="380" y1="{key_y + 17}" x2="426" y2="{key_y + 17}" '
      f'stroke="{INK}" stroke-width="1"/>')
key_text(438, ["Process: its number, what it",
               "does, and the tools that",
               "carry it out"])

d.store(650, key_y - 5, 62, 30, "", "", repeated=True)
key_text(724, ["Data store: what the product",
               "keeps. A second bar means it",
               "is drawn more than once"])

d.flow([(940, key_y + 10), (992, key_y + 10)])
key_text(1004, ["Data flow, labelled with the",
                "data it carries. One arrow,",
                "one direction"])

d.text(1230, key_y + 4,
       ["Not drawn: refusals, which every process can answer with, and",
        "requests to read, which carry only the name of a service.",
        "The chat between the teammate and Claude is on DFD-0."],
       size=11.5, anchor="start", leading=14)

d.text(40, key_y + 70,
       "Sources: requirements v0.18, sections 6.3, 6.4, 7.3, 8.1 to 8.5, "
       "9.1 to 9.5, 11.1 to 11.4, 11.6, 11.7.",
       size=11.5, anchor="start", fill="#444444")

d.save(Path(__file__).with_suffix(".svg"))
