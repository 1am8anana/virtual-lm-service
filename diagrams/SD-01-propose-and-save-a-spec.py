"""SD-01: propose and save a spec.

What happens, step by step, from the moment a teammate describes a service
until its request and response are saved.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.27, sections 7.1, 7.3, 7.5, 10.5, 11.1, 11.2, 11.5
and 11.6, the build kit's flows.md (flows A1, C and H), build-reference.md
and views-from-mockup.md, and diagrams DFD-2.1, FC-1, CD-2 and ER-1.

Layout: the participants stand side by side, in the order in which they come
into play. Time runs down the page. The schema UI starts where it is opened.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 330
T, C, V, S, D = (176 + n * PITCH for n in range(5))
HEAD_W, HEAD_H = 236, 52
HEAD_Y = 122
OWN_W = 262

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 76), (3, 42), (4, 76), (5, 60), (6, 62), (7, 54), (8, 44),
    (9, 62), (10, 66), (11, 58), (12, 90), (13, 50),
    ("alt", 44),
    (14, 82), (15, 60), (16, 42), (17, 62), (18, 60),
    ("else", 30),
    (19, 62), (20, 46), (21, 68),
    ("end", 28),
]:
    y += gap
    Y[step] = y

BOTTOM = Y["end"] + 30

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60), height=int(BOTTOM + 292))

d.text(40, 38, "SD-01  Propose and save a spec", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "What happens, step by step, from the moment a teammate "
       "describes a service until its request and response are saved. "
       "UML sequence diagram. Accepted 2026-12-03. Draft 2 of 2026-12-08: "
       "steps 2, 6 and 12 carry the order of the fields.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, S, D):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)
d.lifeline(V, Y[9] + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store", "and the database")

# ---- the proposal ---------------------------------------------------------

d.call(T, C, Y[1], ["describes the service: its name,",
                    "what goes in and what comes out"], 1)
d.call(C, S, Y[2], ["write-spec",
                    "(name, description, request, response,",
                    "and the order of their fields)"], 2)
d.own(S, Y[3], OWN_W, "makes the checks of FC-1", 3)
d.call(S, D, Y[4], ["marks the open proposal for this name",
                    "as replaced, if there is one, and",
                    "adds the new proposal as open"], 4)
d.answer(D, S, Y[5], ["the proposal's id, the saved spec if there",
                      "is one, and the number of challenges"], 5)
d.answer(S, C, Y[6], ["words for Claude: “proposed, not saved yet”",
                      "data for the view: the proposal, the order of its "
                      "fields, and what the store answered in step 5"], 6)

# ---- the view opens -------------------------------------------------------

d.call(C, S, Y[7], "reads the page of the schema UI, a UI resource", 7)
d.answer(S, C, Y[8], "the page", 8)
d.call(C, V - HEAD_W / 2, Y[9], ["opens the view, and hands",
                                 "it the data of step 6"], 9)
d.head(V, Y[9], HEAD_W, HEAD_H, "Schema UI", "a view, shown in the chat")
d.answer(C, T, Y[10], ["“Here is the request and response I'd propose.",
                       "Press Save schema when they look right.”"], 10)

# ---- the save -------------------------------------------------------------

d.call(T, V, Y[11], "checks the fields, and presses Save schema", 11)
d.call(V, S, Y[12], ["save-schema, which only a view can call",
                     "(the proposal's id, the request, the response,",
                     "the order of their fields, and the agreement",
                     "to clear challenges, if asked)"], 12)
d.own(S, Y[13], OWN_W, ["makes the same checks again, and",
                        "checks that the proposal is still open"], 13)

FRAME_X = T - HEAD_W / 2 - 14
FRAME_W = D + HEAD_W / 2 + 14 - FRAME_X
d.fragment(FRAME_X, Y["alt"], FRAME_W, Y["end"] - Y["alt"], "alt",
           "every check passes")

d.call(S, D, Y[14], ["saves the spec on the service, which",
                     "creates the draft when it is new, and",
                     "marks the proposal as saved"], 14)
d.answer(S, V, Y[15], ["saved: the service's name, its status",
                       "and the number of its fields"], 15)
d.own(V, Y[16], OWN_W, "shows “Saved”, as one line", 16)
d.call(V, C, Y[17], ["posts a line into the chat:",
                     "the spec is saved"], 17)
d.answer(C, T, Y[18], ["“Saved. It is now a draft. Next it needs",
                       "an instruction and some challenges.”"], 18)

d.divider(FRAME_X, FRAME_W, Y["else"], "a check fails")

d.answer(S, V, Y[19], ["the refusal, with its reason",
                       "and the next step"], 19)
d.own(V, Y[20], OWN_W, ["shows “Not saved” with the reason.",
                        "Save schema stays enabled"], 20)
d.call(V, C, Y[21], ["tells Claude, in the background,",
                     "that the save was refused, and why"], 21)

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
    "write-spec saves nothing on the service. From step 4 to step 14 the "
    "spec is only a proposal, and a new write-spec for the same name takes "
    "its place (SD-02).",
    "The view never reaches the store. It reaches the server through tools "
    "that only a view can call. save-schema is the first of the three "
    "(CD-2).",
    "The teammate's name comes with every call, from the settings of their "
    "bridge. Step 14 records it as created_by when the service is new.",
    "A draft that has challenges: when the save would change its request or "
    "response, the view warns first, and step 12 must carry the teammate's "
    "agreement. Step 14 then also removes the challenges, the validation "
    "report and the steering run (ER-1).",
    "Step 17 posts its line in the teammate's name, so that Claude answers "
    "at once. Step 21 shows nothing in the chat: Claude knows of the "
    "refusal when the teammate next writes.",
    "The order of the fields travels as lists of names, in steps 2, 6 and "
    "12. A list keeps its order on the way. A schema does not always: the "
    "Claude desktop app was seen to hand one over with its fields sorted by "
    "name.",
    "A write-spec that fails a check in step 3 is answered with the "
    "refusal (SD-10). If the host opens the view all the same, the view "
    "shows the refusal.",
    "Not drawn: typing in the view, and a view that is replaced (SD-02). "
    "What the view shows in each state is in views-from-mockup.md.",
])

d.text(40, key_y + 198, [
    "Sources: requirements v0.27, sections 7.1, 7.3, 7.5, 10.5, 11.1, 11.2, "
    "11.5, 11.6, the build kit's flows.md (flows A1, C and H), "
    "build-reference.md and views-from-mockup.md, and diagrams DFD-2.1, "
    "FC-1, CD-2 and ER-1.",
    "What this diagram decided is in sections 7.5 and 11.5 of v0.28. "
    "Draft 2 follows sections 7.6 and 10.7 of v0.65.",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
