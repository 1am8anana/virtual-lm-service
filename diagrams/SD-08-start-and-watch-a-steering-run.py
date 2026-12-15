"""SD-08: start and watch a steering run.

What happens around a steering run: how it is started, how the progress view
follows it, and how the teammate and Claude learn how it ended.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.34, sections 9.3, 9.4, 9.6, 9.7, 10.5, 10.6, 11.3
to 11.5, the build kit's flows.md (flows A5, B and J), build-reference.md
and views-from-mockup.md, and diagrams DFD-2.6, FC-1, FC-3, CD-2, ER-1 and
SD-01.

Layout: as in SD-01. The view starts where it is opened. The "ref" box
stands beside the loop, because the run goes on while the view asks.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 300
T, C, V, S, E, D = (170 + n * PITCH for n in range(6))
HEAD_W, HEAD_H = 224, 52
HEAD_Y = 122
OWN_W = 290

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 60), (3, 46), (4, 66), (5, 56), (6, 60), (7, 62), (8, 66),
    ("loop", 34), (9, 74), (10, 58), (11, 46), ("endloop", 40),
    (12, 58), (13, 48), (14, 64), (15, 56), (16, 60), (17, 54), (18, 48),
    (19, 76),
]:
    y += gap
    Y[step] = y

BOTTOM = Y[19] + 50

d = SequenceDiagram(width=int(D + HEAD_W / 2 + 60), height=int(BOTTOM + 302))

d.text(40, 38, "SD-08  Start and watch a steering run", size=19,
       anchor="start", weight="bold")
d.text(40, 59, "How a steering run is started, how the progress view follows "
       "it, and how the teammate and Claude learn how it ended. "
       "UML sequence diagram. Accepted 2026-12-08, as draft 2. Draft 3 of "
       "2026-12-15: a note on stopping a run. Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, S, E, D):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)
d.lifeline(V, Y[7] + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(E, HEAD_Y, HEAD_W, HEAD_H, "Steering engine", "drives the run (FC-3)")
d.head(D, HEAD_Y, HEAD_W, HEAD_H, "Store", "and the database")

# ---- the run is started ---------------------------------------------------

d.call(T, C, Y[1], ["“Run prompt-steering with exact",
                    "match, 3 rounds at most.”"], 1)
d.call(C, S, Y[2], ["steering (name, pass criteria: exact match, round "
                    "limit: 3,",
                    "knowledge: none in this case)"], 2)
d.own(S, Y[3], OWN_W, ["makes the checks of FC-1: a draft, no",
                       "run going, and it has challenges"], 3)
d.call(S, D, Y[4], ["removes the earlier steering run of the service, and "
                    "adds the new one,",
                    "in the state “waiting”, with its settings and the "
                    "draft's instruction"], 4)
d.call(S, E, Y[5], ["hands over the run, and", "does not wait for it"], 5)
d.answer(S, C, Y[6], ["“started”: words for Claude, and data for the view:",
                      "the steering report, with the run's id and its settings"], 6)
d.call(C, V - HEAD_W / 2, Y[7], ["opens the view, as in",
                                 "SD-01, steps 7 to 9"], 7)
d.head(V, Y[7], HEAD_W, HEAD_H, "Steering progress view",
       "a view, shown in the chat")
d.answer(C, T, Y[8], ["“Started. It can take a few minutes. You can",
                      "watch it here, or ask me about it later.”"], 8)

# ---- the view follows the run, while the run goes on ----------------------

LOOP_X = V - 150
d.fragment(LOOP_X, Y["loop"], S + 150 - LOOP_X, Y["endloop"] - Y["loop"],
           "loop", "every few seconds, until the run has ended")
d.ref(E - HEAD_W / 2, Y["loop"], D - E + HEAD_W, Y["endloop"] - Y["loop"], [
    "The run goes on meanwhile (FC-3):",
    "it waits its turn, then come the baseline and the rounds.",
    "One round is SD-09. Every step writes its part to the",
    "steering report as soon as it is done.",
])

d.call(V, S, Y[9], ["poll-steering, which only a view can call",
                    "(the run's id and the service's name)"], 9)
d.answer(S, V, Y[10], ["the steering report,", "as it is now"], 10)
d.own(V, Y[11], OWN_W, ["shows where the run is: “Waiting”, then",
                        "“Round 2 of 3, step 3 of 5”, and the chart"], 11)

# ---- the run ends ---------------------------------------------------------

d.call(E, D, Y[12], ["writes the ending to the report, saves the",
                     "kept instruction, and marks the run “ended”"], 12)
d.own(V, Y[13], OWN_W, ["the report says “ended”: shows “All passed”,",
                        "the chart and the button, and stops asking"], 13)
d.call(V, C, Y[14], ["tells Claude, in the background,",
                     "how the run ended"], 14)
d.call(T, V, Y[15], "presses “Explain this result”", 15)
d.call(V, C, Y[16], ["posts the question into the chat,",
                     "in the teammate's name"], 16)
d.call(C, S, Y[17], "read-steering-report (name)", 17)
d.answer(S, C, Y[18], "the steering report", 18)
d.answer(C, T, Y[19], ["“All 5 challenges pass now. Your instruction",
                       "passed 2 of 5. Round 3 reached 5, so the",
                       "draft now uses its instruction.”"], 19)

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

d.fragment(1222, key_y - 6, 62, 30, "loop", "")
key_text(1296, key_y + 4, ["The steps inside are repeated,",
                           "as the words in bold say"])

d.ref(1500, key_y - 6, 62, 30, "")
key_text(1574, key_y + 4, ["Steps that are drawn", "in another diagram"])

key_text(103, key_y + 62, [
    "steering answers at once. The run goes on inside the server and does "
    "not need the view: a teammate who closes the conversation can ask "
    "later, and Claude reads the report with read-steering-report.",
    "poll-steering gives the view what read-steering-report gives Claude. "
    "The view asks every few seconds, by the same server setting as the "
    "schema UI. A view that is loaded again asks at once, so it shows the "
    "present state.",
    "One steering run at a time on the whole server. Until its turn comes, "
    "the run is in the state “waiting”, and the view says so. From step 4 "
    "on, a run is going on the service (FC-1, FC-3).",
    "Step 14 shows nothing in the chat: Claude knows how the run ended when "
    "the teammate next writes. Step 16 is a message in the chat, and Claude "
    "answers it at once.",
    "A run that is no longer kept: a newer run was started, the challenges "
    "were changed, or the service was deleted. poll-steering then says so, "
    "and why. The view shows “Replaced” with that reason, and no button.",
    "The server needs the service's name in step 9 to give that reason: a "
    "run that is gone has left nothing behind.",
    "Not drawn: what the run does (FC-3, SD-09). A steering call that fails "
    "a check in step 3 is answered with the refusal (SD-10). If the host "
    "opens the view all the same, the view shows the refusal.",
    "A run can be stopped: the teammate asks in the chat, and Claude calls "
    "stop-steering. The run ends at once as “Stopped”, and the view shows "
    "that when it next asks (FC-3).",
])

d.text(40, key_y + 196, [
    "Sources: requirements v0.34, sections 9.3, 9.4, 9.6, 9.7, 10.5, 10.6, "
    "11.3 to 11.5, the build kit's flows.md (flows A5, B and J), "
    "build-reference.md and views-from-mockup.md, and diagrams DFD-2.6, "
    "FC-1, FC-3, CD-2, ER-1 and SD-01.",
    "What this diagram decided is in sections 9.4, 10.5, 11.4 and 11.5 of v0.35. "
    "Draft 2 follows sections 9.8 and 10.7 of v0.66.",
    "Draft 3 adds the note on stop-steering, which the user asked for on "
    "2026-12-15 (v0.91).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
