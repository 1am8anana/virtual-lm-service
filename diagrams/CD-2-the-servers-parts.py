"""CD-2: the server's parts.

The parts the product is built from, what each one does, and which part
calls which.
UML class diagram. Run this file to write the SVG beside it.
Sources: requirements v0.25, sections 6.3, 6.4, 7.5, 8.3, 8.5, 9.4, 9.7,
10.3, 11.1, 11.4, 11.5 and 11.7, the build kit's diagram-brief.md,
implementation-brief.md and worker-endpoint/README.md, and diagrams DFD-1,
FC-1, FC-2, FC-3, UC-1 and CD-1.

Layout: a call comes in at the top and goes out at the bottom. The ways in
are the first row of the server, the ways out are its last row, and the work
is between them. A part calls only parts that are beside it or below it.
"""

from pathlib import Path

from classdiagram import MARK, OUTSIDE, SOFT, ClassDiagram, class_height
from gane_sarson import INK

# ---- what each part does --------------------------------------------------

SCHEMA_UI = [
    "shows a proposed spec as fields",
    "lets the teammate type and change them",
    "sends unsaved edits as they are typed",
    "saves when Save schema is pressed",
]
PROGRESS = [
    "asks for the run's state again and again",
    "shows waiting, the steps before round 1,",
    "  the rounds and the ending",
    "offers “Explain this result”",
]
TOOLS = [
    "the 16 tools of UC-1",
    "turns a tool call into one operation",
    "turns the outcome into the tool's answer:",
    "  words for Claude, data for a view",
    "write-spec and steering open a view",
]
VIEW_TOOLS = [
    "hidden from the conversation Claude",
    "three calls: Save schema, keep unsaved",
    "  edits, and poll a steering run",
    "turns each call into one operation",
    "turns the outcome into data for the view",
]
UI_RESOURCES = [
    "one page for each view,",
    "  a single HTML file each",
    "linked from the tool that opens the view",
    "holds no data and makes no checks",
    "calls no other part",
]
HTTP = [
    "POST /services/{name}",
    "turns a request into the operation",
    "  “use a service”, the same one that",
    "  call-service is turned into",
    "turns the outcome into JSON",
]
OPERATIONS = [
    ["one operation for each thing a call can ask for",
     "first asks Call checks if the call may go ahead,",
     "  and answers with the refusal when it may not"],
    ["does the simple work itself: the spec and its proposals,",
     "  the instruction, the challenges, the review standard,",
     "  release, retire and delete, and every read"],
    ["hands on the rest: using a service, validating, steering,",
     "  and a review standard that the trainer is to write",
     "lets validate wait a fixed time, then says “still running”"],
]
CHECKS = [
    "makes the checks in their fixed order",
    "knows which status allows which call",
    "sees if a run is going on the service",
    "checks what the service has, and what",
    "  the call carries",
    "answers “go ahead”, or the refusal with",
    "  its reason and the next step",
]
STEERING = [
    "carries a steering run in the background",
    "lets one run go at a time on the server,",
    "  and the others wait their turn",
    "saves every step to the steering report",
    "chooses the ending, and the instruction",
    "  that the draft keeps",
    "after a restart, marks a cut-off run failed",
    "stops a run at once when it is asked to",
]
VALIDATION = [
    "tests an instruction on every challenge",
    "compares each answer with what is expected",
    "keeps the earlier verdicts it is handed",
    "splits what needs review into batches",
    "builds the digest",
    "one logic for validate, baseline and round",
]
RUN = [
    "one request in, one answer out",
    "is handed the spec, the instruction and",
    "  the request, and keeps nothing",
    "sends them on to the worker",
    "checks the worker's answer against",
    "  the response schema",
    "one logic for call-service, HTTP, validation",
]
TRAINER = [
    "three jobs: writes a review standard,",
    "  writes an instruction, diagnoses a round",
    "builds what the Claude API is sent",
    "starts every call fresh",
    "tries a call twice at most",
]
REVIEWERS = [
    "judges one batch of up to 10 challenges",
    "  against the review standard",
    "builds what the Claude API is sent",
    "makes the six checks on the answer",
    "tries a batch twice at most",
]
STORE = [
    "keeps all that CD-1 lists: services, specs,",
    "  proposals, instructions, challenges,",
    "  review standards, reports and runs",
    "saves a change whole, or not at all",
    "hides which database is used (ER-1)",
]
CLAUDE_CLIENT = [
    ["sends one call and waits for its answer",
     "takes the API key and the model names from",
     "  the server's settings"],
    ["tells apart: not reached, ended normally,",
     "  cut off, refused",
     "keeps nothing between calls"],
]
WORKER_CLIENT = [
    "sends one request with the response schema",
    "lets through only as many requests at once",
    "  as the worker can take. The others wait",
    "tells apart: not reached, too late,",
    "  cut off, answered",
    "takes the worker's address from the settings",
]

REF = "x"                      # every part has a small line under its name

# ---- the grid -------------------------------------------------------------

BW = 300                       # width of a part
PITCH = 400                    # from one column to the next
X1 = 94


def left(n):
    return X1 + (n - 1) * PITCH


def centre(n):
    return left(n) + BW / 2


def right(n):
    return left(n) + BW


BAND_X = X1 - 22               # the rows of the ways in and of the ways out
BAND_W = right(4) + 22 - BAND_X
SERVER_X = BAND_X - 22
SERVER_W = BAND_W + 44

APP_TOP = 88                   # the Claude desktop app
VIEWS_TOP = APP_TOP + 42
VIEW_Y = VIEWS_TOP + 40
VIEWS_BOTTOM = VIEW_Y + class_height(SCHEMA_UI, REF) + 18
APP_BOTTOM = VIEWS_BOTTOM + 18

SERVER_TOP = APP_BOTTOM + 58
BAND1_TOP = SERVER_TOP + 46    # the ways in
ROW_1 = BAND1_TOP + 40
ROW_1_BOTTOM = ROW_1 + class_height(TOOLS, REF)
BAND1_BOTTOM = ROW_1_BOTTOM + 20

BAR_TOP = BAND1_BOTTOM + 58    # the operations
BAR_BOTTOM = BAR_TOP + class_height(OPERATIONS[0], REF)

ROW_3 = BAR_BOTTOM + 80        # the checks, and the work
ROW_4 = ROW_3 + class_height(STEERING, REF) + 68
ROW_4_BOTTOM = ROW_4 + class_height(TRAINER, REF)

BAND5_TOP = ROW_4_BOTTOM + 44  # the ways out
ROW_5 = BAND5_TOP + 40
BAND5_BOTTOM = ROW_5 + class_height(WORKER_CLIENT, REF) + 20
SERVER_BOTTOM = BAND5_BOTTOM + 22

OUT_Y, OUT_H = SERVER_BOTTOM + 54, 58
BOTTOM = OUT_Y + OUT_H

d = ClassDiagram(width=int(SERVER_X + SERVER_W + 50), height=int(BOTTOM + 332))

d.text(40, 38, "CD-2  The server's parts", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "The parts the product is built from, what each one does, and "
       "which part calls which. UML class diagram. Accepted 2026-12-09, as "
       "draft 2. Draft 3 of 2026-12-15: 16 tools, and a run can be stopped. "
       "Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- in the Claude desktop app --------------------------------------------

d.frame(BAND_X, APP_TOP, right(3) + 36 - BAND_X, APP_BOTTOM - APP_TOP,
        "In the Claude desktop app")
d.frame(left(2) - 18, VIEWS_TOP, right(3) - left(2) + 36,
        VIEWS_BOTTOM - VIEWS_TOP, "The two views of the MCP App",
        fill="#FFFFFF")
d.klass(left(2), VIEW_Y, BW, "Schema UI", SCHEMA_UI,
        ref="opened by write-spec")
d.klass(left(3), VIEW_Y, BW, "Steering progress view", PROGRESS,
        ref="opened by steering")

CALLER_Y, CALLER_H = VIEW_Y + 30, 64
d.outside(left(1), CALLER_Y, BW, CALLER_H, "The conversation Claude",
          "asks on the teammate's behalf")
d.outside(left(4), CALLER_Y, BW, CALLER_H, "An HTTP client",
          "such as Postman or cURL")

# ---- the server -----------------------------------------------------------

d.frame(SERVER_X, SERVER_TOP, SERVER_W, SERVER_BOTTOM - SERVER_TOP,
        "The server: one process", fill="#FFFFFF", stroke=INK, centre=True)
d.frame(BAND_X, BAND1_TOP, BAND_W, BAND1_BOTTOM - BAND1_TOP, "The ways in")
d.frame(BAND_X, BAND5_TOP, BAND_W, BAND5_BOTTOM - BAND5_TOP, "The ways out")

# The ways in
d.klass(left(1), ROW_1, BW, "Tools", TOOLS,
        ref="MCP: what the conversation Claude can call")
d.klass(left(2), ROW_1, BW, "View-only tools", VIEW_TOOLS,
        ref="MCP: what only a view can call")
d.klass(left(3), ROW_1, BW, "UI resources", UI_RESOURCES,
        ref="MCP: the pages of the two views")
d.klass(left(4), ROW_1, BW, "HTTP endpoint", HTTP,
        ref="plain HTTP, for testing")

# The operations
d.wide(left(1), BAR_TOP, right(4) - left(1), "Operations", OPERATIONS,
       ref="what a call does, whichever way it came in. "
           "Processes 1, 2 and 3 of DFD-1 are done here")

# The checks, and the work
checks_bottom = ROW_3 + d.klass(left(1), ROW_3, BW, "Call checks", CHECKS,
                                ref="the lifecycle rules. Inside: FC-1")
steering_bottom = ROW_3 + d.klass(
    left(2), ROW_3, BW, "Steering engine", STEERING,
    ref="process 6 of DFD-1. Inside: FC-3, DFD-2.6")
validation_bottom = ROW_3 + d.klass(
    left(3), ROW_3, BW, "Validation", VALIDATION,
    ref="process 5 of DFD-1. Inside: FC-2, DFD-2.5")
run_bottom = ROW_3 + d.klass(
    left(4), ROW_3, BW, "Run a service", RUN,
    ref="process 4 of DFD-1. The one core function")

d.klass(left(2), ROW_4, BW, "Trainer", TRAINER,
        ref="a role the Claude API plays. Inside: DFD-2.6")
d.klass(left(3), ROW_4, BW, "Reviewers", REVIEWERS,
        ref="a role the Claude API plays. Inside: FC-2")

# The ways out
store_bottom = ROW_5 + d.klass(left(1), ROW_5, BW, "Store", STORE,
                               ref="the only way to the database",
                               head_fill=MARK)
client_bottom = ROW_5 + d.wide(left(2), ROW_5, right(3) - left(2),
                               "Claude API client", CLAUDE_CLIENT,
                               ref="the only way to the Claude API")
worker_bottom = ROW_5 + d.klass(left(4), ROW_5, BW, "Worker client",
                                WORKER_CLIENT,
                                ref="the only way to the worker")

# ---- outside the product, below -------------------------------------------

client_x = (left(2) + right(3)) / 2
d.outside(left(1), OUT_Y, BW, OUT_H, "Database", "which one is chosen with ER-1")
d.outside(client_x - BW / 2, OUT_Y, BW, OUT_H, "Claude API",
          "plays the trainer and the reviewers")
d.outside(left(4), OUT_Y, BW, OUT_H, "Worker",
          "the open-weight model on llama-cpp")

# ---- which part calls which -----------------------------------------------


def down(x, y1, y2, label=None):
    d.uses([(x, y1), (x, y2)])
    if label:
        d.label(x + 9, y1 + 38, label)


def across(n, y, lines):
    """From the part in column n to the part in the next column."""
    d.uses([(right(n), y), (left(n + 1), y)])
    d.text((right(n) + left(n + 1)) / 2, y - 23, lines, size=12,
           style="italic", leading=14)


# Into the server
callers = APP_BOTTOM - 4
d.uses([(centre(1), CALLER_Y + CALLER_H), (centre(1), ROW_1)])
d.uses([(centre(2), VIEWS_BOTTOM), (centre(2), ROW_1)])
d.uses([(centre(3), VIEWS_BOTTOM), (centre(3), ROW_1)])
d.uses([(centre(4), CALLER_Y + CALLER_H), (centre(4), ROW_1)])
d.label(centre(1) + 9, callers + 38, "calls the tools")
d.label(centre(2) + 9, callers + 38, "the views call")
d.label(centre(3) + 9, callers + 38, "the views are loaded from")
d.label(centre(4) + 9, callers + 38, "sends a request")

# From the ways in to the operations
for n in (1, 2, 4):
    down(centre(n), ROW_1_BOTTOM, BAR_TOP)

# From the operations
down(centre(1), BAR_BOTTOM, ROW_3, "for every call, first")
down(centre(2), BAR_BOTTOM, ROW_3, "for steering")
down(centre(3), BAR_BOTTOM, ROW_3, "for validate")
down(centre(4), BAR_BOTTOM, ROW_3, "for call-service and HTTP")

lane = right(1) + 50
trainer_side = ROW_4 + 76
d.uses([(lane, BAR_BOTTOM), (lane, trainer_side), (left(2), trainer_side)])
d.label(lane - 10, trainer_side - 26,
        ["for write-review-standard", "with no text"], anchor="end")

# Between the parts that do the work
chain = ROW_3 + 84
across(2, chain, ["the baseline,", "each round"])
across(3, chain, ["each", "challenge"])
down(centre(2), steering_bottom, ROW_4, "its three jobs")
down(centre(3), validation_bottom, ROW_4, "each batch")
down(centre(4), run_bottom, ROW_5, "the request")

# To the ways out, and out of the server
down(centre(2), ROW_4_BOTTOM, ROW_5)
down(centre(3), ROW_4_BOTTOM, ROW_5)
down(centre(1), store_bottom, OUT_Y)
down(client_x, client_bottom, OUT_Y)
down(centre(4), worker_bottom, OUT_Y)

# ---- who uses the store ---------------------------------------------------

d.mark(left(1) + 16, BAR_BOTTOM)
d.mark(left(1) + 16, checks_bottom)
d.mark(left(2) + 16, steering_bottom)
d.mark(left(3) + 16, validation_bottom)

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
key_text(167, key_y + 4, ["A part of the product.", "Under its name, what it does"])

d.raw(f'<rect x="372" y="{key_y - 6}" width="52" height="28" '
      f'fill="{OUTSIDE}" stroke="{INK}" stroke-width="1.2"/>')
key_text(436, key_y + 4, ["Not a part of the product:", "the product talks to it"])

d.uses([(622, key_y + 8), (674, key_y + 8)])
key_text(686, key_y + 4, ["Calls: the part at the start calls the part",
                          "at the arrow, and never the other way"])

d.mark(944, key_y - 3)
key_text(1060, key_y + 4, ["Reads and writes what is kept, through the",
                           "Store. These lines are not drawn"])

d.raw(f'<rect x="1352" y="{key_y - 6}" width="52" height="28" rx="7" '
      f'fill="#FAFAFA" stroke="{SOFT}" stroke-width="1.3"/>')
key_text(1416, key_y + 4, ["Parts that belong together. A line from",
                           "the two views stands for both of them"])

key_text(103, key_y + 62, [
    "Read it from the top. A call comes in through one of the ways in and "
    "becomes an operation. The operation asks Call checks, and then does the "
    "work itself or hands it on. No part calls a part above it.",
    "The ways in hold no rules. So a rule in Call checks holds for a tool, "
    "for a view-only tool and for the HTTP endpoint alike, and Save schema "
    "passes the same checks as write-spec.",
    "Run a service, the Trainer and the Reviewers are handed all they need "
    "and keep nothing, so they carry no mark. Each can be tested with a "
    "stand-in for the part it calls.",
    "A steering run saves an instruction and validates it through the same "
    "two parts that write-instruction and validate go through: the Store "
    "and Validation.",
    "A steering run, and a validation that outlasts the wait of validate, go "
    "on inside the server after the call has answered. There is no second "
    "process.",
    "Not drawn: the server's settings, small helpers such as the check of "
    "JSON against a schema, how the desktop app reaches the server "
    "(requirements, section 10.4), and the order in which things happen "
    "(the sequence diagrams).",
    "Also not drawn: the fixed text the server hands out, which reaches no "
    "operation. That is what the server says about itself, and its three "
    "prompts for a teammate who is new (requirements, sections 11.1 and "
    "11.8).",
])

d.text(40, key_y + 182, [
    "Sources: requirements v0.25, sections 6.3, 6.4, 7.5, 8.3, 8.5, 9.4, "
    "9.7, 10.3, 11.1, 11.4, 11.5, 11.7, the build kit's diagram-brief.md, "
    "implementation-brief.md and worker-endpoint/README.md, and diagrams "
    "DFD-1, FC-1, FC-2, FC-3, UC-1 and CD-1.",
    "What this diagram decided is in section 10.5 of v0.26.",
    "Draft 2 adds the last line of the notes, for the prompts that the "
    "user asked for on 2026-12-09 (v0.76).",
    "Draft 3 counts the tool stop-steering and what the steering engine does "
    "for it, which the user asked for on 2026-12-15 (v0.91).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
