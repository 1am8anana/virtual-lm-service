"""SD-10: release, retire, delete, and a refusal.

What happens when a teammate asks for one of the three actions that cannot
be undone, and what a refusal looks like, for this tool and for every other.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.36, sections 6.1 to 6.3, 7.5, 10.1, 10.6, 11.1,
11.3, 11.5 and 11.6, the build kit's flows.md (flows A9, E and G) and
build-reference.md, and diagrams FC-1, ER-1, SD-01, SD-04 and SD-08.

Layout: as in SD-03. The two notes under the lifelines hold what the arrows
cannot show.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 420
T, C, S, D = (190 + n * PITCH for n in range(4))
HEAD_W, HEAD_H = 236, 52
HEAD_Y = 122
OWN_W = 360

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 54), (3, 48), (4, 60), (5, 50),
    ("alt", 48),
    (6, 74), (7, 60), (8, 62),
    ("else", 30),
    (9, 68), (10, 62),
    ("end", 28),
]:
    y += gap
    Y[step] = y

BOTTOM = Y["end"] + 30
NOTE_Y = BOTTOM + 26
NOTE_H = 26 + 18 + 16 * 7

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60),
                    height=int(NOTE_Y + NOTE_H + 264))

d.text(40, 38, "SD-10  Release, retire, delete, and a refusal", size=19,
       anchor="start", weight="bold")
d.text(40, 59, "What happens when a teammate asks for one of the three "
       "actions that cannot be undone, and what a refusal looks like, for "
       "this tool and for every other. UML sequence diagram. Accepted 2026-12-03. Draft 2 of 2026-12-08: one note.",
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

# ---- the call -------------------------------------------------------------

d.call(T, C, Y[1], "“Release it.”", 1)
d.call(C, T, Y[2], "the Claude app's own prompt: allow service-transition "
                   "to run?", 2)
d.call(T, C, Y[3], "allows it", 3)
d.call(C, S, Y[4], ["service-transition", "(name, action: release)"], 4)
d.own(S, Y[5], OWN_W, ["reads the service from the Store, and makes the",
                       "checks of FC-1: its status allows the action,",
                       "and no run is going on it"], 5)

# ---- the two outcomes -----------------------------------------------------

FRAME_X = T - HEAD_W / 2 - 14
FRAME_W = D + HEAD_W / 2 + 14 - FRAME_X
d.fragment(FRAME_X, Y["alt"], FRAME_W, Y["end"] - Y["alt"], "alt",
           "every check passes")

d.call(S, D, Y[6], ["does what the action says, in one step.",
                    "For release: sets the status of the",
                    "service to Released"], 6)
d.answer(S, C, Y[7], ["done: the service's name,",
                      "and its status now"], 7)
d.answer(C, T, Y[8], ["“Released. ticket-triage@helpdesk.3.0 is now",
                      "read-only and can only be retired.”"], 8)

d.divider(FRAME_X, FRAME_W, Y["else"],
          "a check fails. Here the teammate asked to retire a draft")

d.answer(S, C, Y[9], ["the refusal: what is the case, why the call",
                      "cannot go ahead, and the next step"], 9)
d.answer(C, T, Y[10], ["“A draft cannot be retired.",
                       "Release it first, or delete it.”"], 10)

# ---- what the arrows cannot show ------------------------------------------

d.note(FRAME_X, NOTE_Y, 640, "The three actions", [
    "release: needs a draft with no run going. Sets the status to Released. "
    "The service is then read-only:",
    "  it can be read, used and retired.",
    "retire: needs a released service. Sets the status to Retired. The "
    "service can then only be read.",
    "delete: needs a draft with no run going. Removes the service with its "
    "challenges, its validation report",
    "  and its steering run. Its proposals stay.",
    "None of the three can be undone. A released or a retired service "
    "keeps its name for good.",
    "  The name of a deleted draft is free again.",
])
d.note(FRAME_X + 670, NOTE_Y, 600, "A refusal, from this tool and from "
                                   "every other", [
    "The first check of FC-1 that fails gives the refusal, and nothing is "
    "changed.",
    "A refusal has three parts, in plain words: what is the case, why the "
    "call cannot go ahead,",
    "  and the next step. It also says which of the checks failed.",
    "To Claude it comes as the tool's answer, marked as an error. Claude "
    "passes it on in its own",
    "  words. If a host opens a view all the same, the view shows the refusal.",
    "A view gets it as the answer of its own tool, and shows the reason "
    "(SD-01, steps 19 to 21).",
    "Over HTTP it comes with a status code (SD-04).",
])

# ---- key ------------------------------------------------------------------

key_y = NOTE_Y + NOTE_H + 60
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

d.raw(f'<rect x="336" y="{key_y - 6}" width="52" height="28" '
      f'fill="{OUTSIDE}" stroke="{INK}" stroke-width="1.4"/>')
key_text(400, key_y + 4, ["Not a part of", "the product"])

d.call(498, 554, key_y + 8, [""])
key_text(566, key_y + 4, ["Asks, calls", "or sends"])

d.answer(650, 706, key_y + 8, [""])
key_text(718, key_y + 4, ["Answers"])

d.raw(f'<rect x="788" y="{key_y - 5}" width="52" height="26" rx="8" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.2"/>')
key_text(852, key_y + 4, ["Something a participant", "does by itself"])

d.raw(f'<circle cx="1012" cy="{key_y + 8}" r="10" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.2"/>')
d.text(1012, key_y + 12, "1", size=11, weight="bold")
key_text(1032, key_y + 4, ["The order", "of the steps"])

d.fragment(1124, key_y - 6, 62, 30, "alt", "")
key_text(1198, key_y + 4, ["Only one of the two cases", "happens. Each is named in bold"])

d.raw(f'<rect x="1392" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{SOFT}" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(1456, key_y + 4, ["What the arrows", "cannot show"])

key_text(103, key_y + 62, [
    "The prompt of steps 2 and 3 belongs to the Claude app, not to the "
    "product. It is the only question before an action that cannot be "
    "undone: the server asks for no second agreement.",
    "The prompt comes before the server's checks. So a teammate may be asked "
    "to allow a call that is then refused. Claude can avoid that by reading "
    "the status first. A teammate who chose “always allow” for this tool is "
    "not asked.",
    "There is no ownership in UAT. Every teammate can release, retire or "
    "delete every service.",
    "Release has no gate. A draft that fails its challenges can be released. "
    "So can a draft with no instruction, which can then never answer a call.",
    "After a delete, a progress view of the service shows “Replaced”, with "
    "the reason (SD-08). A schema UI keeps the state of its proposal. A "
    "proposal that is still open can be saved, which creates the service "
    "anew (SD-01).",
    "Not drawn: the refusals of the other tools. They differ only in the "
    "check that fails. Flow G of the kit lists them.",
])

d.text(40, key_y + 168, [
    "Sources: requirements v0.36, sections 6.1 to 6.3, 7.5, 10.1, 10.6, "
    "11.1, 11.3, 11.5, 11.6, the build kit's flows.md (flows A9, E and G) "
    "and build-reference.md, and diagrams FC-1, ER-1, SD-01, SD-04 and SD-08.",
    "What this diagram decided is in sections 6.2, 7.5, 10.1, 11.1, 11.3 and 11.5 of v0.37.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
