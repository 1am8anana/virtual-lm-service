"""DFD-0: context diagram of the Virtual API Service Builder.

Gane & Sarson notation. Run this file to write DFD-0-context.svg beside it.
Sources: requirements v0.18, sections 1, 6.4, 7.3, 7.4, 8.1, 8.4, 8.5, 9.5,
9.6, 10.1, 11.1 to 11.4 and 11.7.
"""

from pathlib import Path

from gane_sarson import Diagram, INK

OUTSIDE = "#555555"   # flows that lie outside the product

# ---- the grid -------------------------------------------------------------

ENTITY_W, ENTITY_H = 190, 176
LEFT = 56                      # left edge of the left column of entities
CORRIDOR = 284                 # room for the flows and their labels
PROCESS_X = LEFT + ENTITY_W + CORRIDOR
PROCESS_W = 250
RIGHT = PROCESS_X + PROCESS_W + CORRIDOR

ROW_1, ROW_2, ROW_3 = 92, 352, 586          # top edges of the three rows
PROCESS_Y, PROCESS_H = ROW_1, ROW_3 + ENTITY_H - ROW_1
SPACING = 46                   # between two flows of the same entity

d = Diagram(width=RIGHT + ENTITY_W + 44, height=900)

# ---- heading --------------------------------------------------------------

d.text(40, 38, "DFD-0  Context diagram", size=19, anchor="start", weight="bold")
d.text(40, 59, "Virtual API Service Builder (working title). "
       "Gane & Sarson notation. Accepted 2026-12-03. Changed since, to be "
       "confirmed: the trainer's input also names the review standard and the instructions.",
       size=12.5, anchor="start", fill="#444444")

# ---- symbols --------------------------------------------------------------

d.entity(LEFT, ROW_1, ENTITY_W, ENTITY_H, "a", "Teammate")
d.entity(LEFT, ROW_2, ENTITY_W, ENTITY_H, "b", "Conversation\nClaude",
         note="in the Claude desktop app")
d.entity(LEFT, ROW_3, ENTITY_W, ENTITY_H, "c", "HTTP client",
         note="Postman or cURL,\nrun by a teammate")
d.entity(RIGHT, ROW_1, ENTITY_W, ENTITY_H, "d", "Worker",
         note="open-weight model on llama-cpp")
d.entity(RIGHT, ROW_3, ENTITY_W, ENTITY_H, "e", "Claude API",
         note="as the trainer and as reviewers")

d.process(PROCESS_X, PROCESS_Y, PROCESS_W, PROCESS_H, "0",
          "Virtual API\nService Builder",
          place="MCP server, database, two views", name_size=18)

# ---- flows ----------------------------------------------------------------

left_out = LEFT + ENTITY_W              # right edge of a left entity
left_in = PROCESS_X                     # left edge of the process
right_out = PROCESS_X + PROCESS_W       # right edge of the process
right_in = RIGHT - 7                    # outer edge of a right entity's shadow


def flow_ys(row, count):
    """The heights of an entity's flows, centred on the entity."""
    middle = row + ENTITY_H / 2
    return [middle + (i - (count - 1) / 2) * SPACING for i in range(count)]


def to_product(y, label):
    d.flow([(left_out, y), (left_in, y)], label)


def from_product(y, label):
    d.flow([(left_in, y), (left_out, y)], label)


def to_model(y, label):
    d.flow([(right_out, y), (right_in, y)], label)


def from_model(y, label):
    d.flow([(right_in, y), (right_out, y)], label)


# a. Teammate, through the two views
y = flow_ys(ROW_1, 2)
to_product(y[0], "Field edits, decision to save")
from_product(y[1], "Proposed spec, save outcome,\nsteering progress")

# b. Conversation Claude, through the tools
y = flow_ys(ROW_2, 4)
to_product(y[0], "Proposed spec, instruction, challenge\nrows, review standard, knowledge")
to_product(y[1], "Requests to validate, steer, call,\nread, or change status")
from_product(y[2], "Service contents, reports,\nservice responses, refusals")
from_product(y[3], "Unsaved edits, save outcome,\nquestion to explain a result")

# c. HTTP client, through the test endpoint
y = flow_ys(ROW_3, 2)
to_product(y[0], "Service request")
from_product(y[1], "Status and response,\nor a refusal")

# d. Worker
y = flow_ys(ROW_1, 2)
to_model(y[0], "Instruction, request,\nresponse schema")
from_model(y[1], "Answer in the response shape")

# e. Claude API
y = flow_ys(ROW_3, 4)
to_model(y[0], "Trainer's input: description, spec,\nchallenges, knowledge, review "
         "standard,\ninstructions, digests")
from_model(y[1], "Instruction, diagnosis,\nreview standard")
to_model(y[2], "Reviewer's input: review standard,\nresponse fields, up to 10 results")
from_model(y[3], "Verdicts, explanations,\nfailed fields, standard gaps")

# The chat between the teammate and the conversation Claude. It lies outside
# the product, and is drawn only so that the picture is complete.
chat_top, chat_bottom = ROW_1 + ENTITY_H, ROW_2 - 7
down_x, up_x = LEFT + 70, LEFT + 122
d.flow([(down_x, chat_top), (down_x, chat_bottom)],
       "Chat messages,\nchallenge file", side="left", dashed=True,
       colour=OUTSIDE)
d.flow([(up_x, chat_bottom), (up_x, chat_top)],
       "Answers,\napproval prompts", side="right", dashed=True,
       colour=OUTSIDE)

# ---- key ------------------------------------------------------------------

key_y = ROW_3 + ENTITY_H + 46
d.raw(f'<line x1="40" y1="{key_y - 18}" x2="{d.width - 40}" y2="{key_y - 18}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")

kx = 96
d.entity(kx + 7, key_y - 2, 40, 30, "", "")
d.text(kx + 58, key_y + 10, ["External entity: a person or a system",
                             "outside the product"],
       size=11.5, anchor="start", leading=14)

kx = 392
d.raw(f'<rect x="{kx}" y="{key_y - 6}" width="46" height="36" rx="7" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.4"/>'
      f'<line x1="{kx}" y1="{key_y + 5}" x2="{kx + 46}" y2="{key_y + 5}" '
      f'stroke="{INK}" stroke-width="1"/>')
d.text(kx + 58, key_y + 10, ["Process: here, the whole product",
                             "as one process"],
       size=11.5, anchor="start", leading=14)

kx = 690
d.flow([(kx, key_y + 12), (kx + 52, key_y + 12)])
d.text(kx + 64, key_y + 10, ["Data flow, labelled with the data",
                             "it carries. One arrow, one direction"],
       size=11.5, anchor="start", leading=14)

kx = 1000
d.flow([(kx, key_y + 12), (kx + 52, key_y + 12)], dashed=True, colour=OUTSIDE)
d.text(kx + 64, key_y + 10, ["Flow outside the product,",
                             "shown for context only"],
       size=11.5, anchor="start", leading=14)

d.text(40, key_y + 62,
       "Sources: requirements v0.18, sections 1, 6.4, 7.3, 7.4, 8.1, 8.4, 8.5, "
       "9.5, 9.6, 10.1, 11.1 to 11.4, 11.7.",
       size=11.5, anchor="start", fill="#444444")

d.save(Path(__file__).with_suffix(".svg"))
