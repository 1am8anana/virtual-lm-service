"""UC-1: use cases.

Everything the product does for a teammate, and who else takes part.
UML use case diagram. Run this file to write the SVG beside it.
Sources: requirements v0.24, sections 3, 6.3, 6.4, 7, 8, 9, 11.2, 11.3,
11.5 and 11.7, and diagram DFD-0.

Layout: the teammate is on the left and the three other actors are on the
right. The use cases stand in five groups, one under the other. The right
column holds the four use cases that build on each other, so the lines to
the actors on the right stay short.
"""

from pathlib import Path

from gane_sarson import INK
from usecase import HAND, SOFT, UseCaseDiagram

# ---- the grid -------------------------------------------------------------

PITCH = 256                    # from one column of use cases to the next
OW, OH = 216, 80               # a use case
GROUP_H = 150                  # a group
STEP_Y = GROUP_H + 48          # from one group to the next

TEAMMATE_X = 118
BOUNDARY_X, BOUNDARY_TOP = 230, 92
GROUP_X = BOUNDARY_X + 26
C1 = GROUP_X + 22 + OW / 2     # centre of the first column
GROUP_W = 4 * PITCH + OW + 44
BOUNDARY_W = GROUP_W + 52
ACTOR_X = BOUNDARY_X + BOUNDARY_W + 124

FIRST_GROUP = BOUNDARY_TOP + 48


def col(n):
    return C1 + (n - 1) * PITCH


def top(row):
    return FIRST_GROUP + (row - 1) * STEP_Y


def mid(row):
    """Centre height of the use cases of a group."""
    return top(row) + 95


BOUNDARY_H = top(5) + GROUP_H + 26 - BOUNDARY_TOP

d = UseCaseDiagram(width=int(ACTOR_X + 100),
                   height=int(BOUNDARY_TOP + BOUNDARY_H + 264))

d.text(40, 38, "UC-1  Use cases", size=19, anchor="start", weight="bold")
d.text(40, 59, "Everything the product does for a teammate, and who else "
       "takes part. UML use case diagram. Accepted 2026-12-03. Draft 2 of "
       "2026-12-15: the use case “Stop the run”. Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- the product and its groups -------------------------------------------

d.boundary(BOUNDARY_X, BOUNDARY_TOP, BOUNDARY_W, BOUNDARY_H,
           "Virtual API Service Builder")

GROUPS = [
    ("Design the spec", "Features F-01, F-02, F-04, F-07"),
    ("Fill the draft", "Features F-03, F-05, and the review standard"),
    ("Steer the instruction", "Feature F-08"),
    ("Validate", "Feature F-06"),
    ("Use and manage a service", "Features F-09, F-10, F-11, and using a service"),
]
for row, (title, covers) in enumerate(GROUPS, start=1):
    d.group(GROUP_X, top(row), GROUP_W, GROUP_H, title, covers)

# ---- use cases ------------------------------------------------------------


def use_case(row, n, name, how, fill="#FFFFFF"):
    d.use_case(col(n), mid(row), OW, OH, name, how, fill)


use_case(1, 3, "Propose a spec", "write-spec")
use_case(1, 4, "Edit and save the spec", "in the schema UI", HAND)
use_case(1, 5, "Read the spec", "read-spec")

use_case(2, 1, "Write the instruction", "write-instruction")
use_case(2, 2, "Import challenges", "import-challenges")
use_case(2, 3, "Read what the draft holds",
         "read-instruction, read-challenges,\nread-review-standard")
use_case(2, 4, "Write the review standard", "write-review-standard")
use_case(2, 5, "Have the trainer write\nthe review standard",
         "write-review-standard, no text")

use_case(3, 2, "Stop the run", "stop-steering")
use_case(3, 3, "Watch the run", "in the progress view", HAND)
use_case(3, 4, "Read the steering report", "read-steering-report")
use_case(3, 5, "Start prompt-steering", "steering")

use_case(4, 4, "Read the validation report", "read-validation-report")
use_case(4, 5, "Validate against\nthe challenges", "validate")

use_case(5, 1, "List the services", "list-services")
use_case(5, 2, "Release a draft", "service-transition")
use_case(5, 3, "Retire a released service", "service-transition")
use_case(5, 4, "Delete a draft", "service-transition")
use_case(5, 5, "Use a service", "call-service, or over HTTP")

# ---- actors ---------------------------------------------------------------

teammate_top = BOUNDARY_TOP + BOUNDARY_H / 2 - 60
teammate_y = d.actor(TEAMMATE_X, teammate_top, "Teammate", "the user")

trainer_y = d.actor(ACTOR_X, (mid(2) + mid(3)) / 2 - 48, "Trainer",
                    "the Claude API")
reviewers_y = d.actor(ACTOR_X, mid(4) - 40, "Reviewers", "the Claude API")
worker_y = d.actor(ACTOR_X, mid(5) - 40, "Worker",
                   ["the open-weight model", "on llama-cpp"])

# ---- who takes part -------------------------------------------------------

for row in range(1, 6):
    d.association((TEAMMATE_X + 24, teammate_y),
                  (GROUP_X, top(row) + GROUP_H / 2))

oval_edge = col(5) + OW / 2
actor_edge = ACTOR_X - 24
d.association((oval_edge, mid(2)), (actor_edge, trainer_y))
d.association((oval_edge, mid(3)), (actor_edge, trainer_y))
d.association((oval_edge, mid(4)), (actor_edge, reviewers_y))
d.association((oval_edge, mid(5)), (actor_edge, worker_y))

# ---- include and extend ---------------------------------------------------


def between(row, lines):
    """From the use case in the right column of a row to the one below it."""
    x = col(5)
    d.dependency((x, mid(row) + OH / 2), (x, mid(row + 1) - OH / 2))
    y = (top(row) + GROUP_H + top(row + 1)) / 2
    first = y + 4 - 7 * (len(lines) - 1)
    d.text(x - 12, first, lines, size=11.5, anchor="end", style="italic",
           leading=14)


between(2, ["«extend» in review mode, when", "no review standard is saved"])
between(3, ["«include» for the baseline", "and for every round"])
between(4, ["«include» for every challenge"])

d.dependency((col(5) - OW / 2, mid(2)), (col(4) + OW / 2, mid(2)))
gap = (col(4) + col(5)) / 2
d.text(gap, mid(2) - 27, "«extend»", size=11.5, style="italic")
d.text(gap, mid(2) + 34, ["when no text", "is given"], size=11.5,
       style="italic", leading=13)

# ---- key ------------------------------------------------------------------

key_y = BOUNDARY_TOP + BOUNDARY_H + 70
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.raw(f'<circle cx="118" cy="{key_y - 3}" r="6" fill="#FFFFFF" stroke="{INK}" '
      f'stroke-width="1.3"/>'
      f'<path d="M 118 {key_y + 3} L 118 {key_y + 16} M 108 {key_y + 8} '
      f'L 128 {key_y + 8} M 118 {key_y + 16} L 110 {key_y + 27} '
      f'M 118 {key_y + 16} L 126 {key_y + 27}" fill="none" stroke="{INK}" '
      f'stroke-width="1.3" stroke-linecap="round"/>')
key_text(142, key_y + 4, ["An actor: someone or something",
                          "outside the product that takes part"])

d.raw(f'<ellipse cx="386" cy="{key_y + 8}" rx="28" ry="15" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.4"/>')
key_text(424, key_y + 4, ["A use case: something the product does.",
                          "Under its name, the tool that carries it"])

d.raw(f'<ellipse cx="702" cy="{key_y + 8}" rx="28" ry="15" fill="{HAND}" '
      f'stroke="{INK}" stroke-width="1.4"/>')
key_text(740, key_y + 4, ["Done by hand in a view,",
                          "not asked for in the chat"])

d.raw(f'<rect x="910" y="{key_y - 6}" width="52" height="28" rx="7" '
      f'fill="#FAFAFA" stroke="{SOFT}" stroke-width="1.3"/>')
key_text(974, key_y + 4, ["A group. A line to a group stands for",
                          "a line to every use case in it"])

d.association((1210, key_y + 8), (1262, key_y + 8))
key_text(1274, key_y + 4, ["Takes part in"])

d.dependency((1390, key_y + 8), (1442, key_y + 8))
key_text(1454, key_y + 4, ["«include»: the first always contains the",
                           "second. «extend»: the first is added to",
                           "the second, in the case that is named"])

key_text(103, key_y + 66, [
    "A teammate asks in the chat, and the conversation Claude calls the tool "
    "that is named under the use case. This is the way into every white use "
    "case, so the conversation Claude is not drawn as an actor of its own.",
    "Every one of the 16 tools is named once. service-transition carries "
    "three use cases, and the three tools that read a draft's contents share "
    "one. Use a service can also be reached over HTTP, with a tool such as "
    "Postman.",
    "Not drawn: which status allows which use case (FC-1), and the order in "
    "which things happen (the sequence diagrams).",
])

d.text(40, key_y + 130, [
    "Sources: requirements v0.24, sections 3, 6.3, 6.4, 7, 8, 9, 11.2, "
    "11.3, 11.5, 11.7, and diagram DFD-0.",
    "Draft 2 adds the use case “Stop the run” and its tool, which the user "
    "asked for on 2026-12-15 (v0.91).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
