"""SD-04: call a service.

What happens, step by step, when a service is used on one request: what is
sent to the worker, who waits for whom, and what the caller is told when the
worker gives no usable answer.
UML sequence diagram. Run this file to write the SVG beside it.
Sources: requirements v0.30, sections 6.4, 8.3, 10.3 (R-05), 10.5, 11.1,
11.2 and 11.7, the build kit's flows.md (flows A8, G and L), and diagrams
DFD-1, FC-1, FC-2 and CD-2.

Layout: as in SD-01. The Store has no lifeline, because a call only reads
from it, in step 3. The two notes under the lifelines hold what the arrows
cannot show.
"""

from pathlib import Path

from gane_sarson import INK
from sequence import OUTSIDE, SOFT, SequenceDiagram

# ---- the participants -----------------------------------------------------

PITCH = 300
T, C, S, R, Q, W = (170 + n * PITCH for n in range(6))
HEAD_W, HEAD_H = 224, 52
HEAD_Y = 122
OWN_W = 276

# ---- when each step happens -----------------------------------------------

Y = {}
y = HEAD_Y + 80
for step, gap in [
    (1, 0), (2, 60), (3, 52), (4, 76), (5, 92), (6, 52), (7, 78),
    ("alt", 34),
    (8, 62), (9, 48), (10, 44), (11, 56), (12, 62), (13, 62),
    ("else", 30),
    (14, 68), (15, 62), (16, 62),
    ("end", 28),
]:
    y += gap
    Y[step] = y

BOTTOM = Y["end"] + 30
NOTE_Y = BOTTOM + 26
NOTE_H = 26 + 18 + 16 * 7

d = SequenceDiagram(width=int(W + HEAD_W / 2 + 60),
                    height=int(NOTE_Y + NOTE_H + 292))

d.text(40, 38, "SD-04  Call a service", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "What happens, step by step, when a service is used on one "
       "request: what is sent to the worker, who waits for whom, and what "
       "the caller is told when the worker gives no usable answer. "
       "UML sequence diagram. Accepted 2026-12-03. Draft 2 of 2026-12-09: "
       "a note on step 10.",
       size=12.5, anchor="start", fill="#444444")

# ---- lifelines ------------------------------------------------------------

for x in (T, C, S, R, Q, W):
    d.lifeline(x, HEAD_Y + HEAD_H / 2, BOTTOM)

d.head(T, HEAD_Y, HEAD_W, HEAD_H, "Teammate", "the user", outside=True)
d.head(C, HEAD_Y, HEAD_W, HEAD_H, "Conversation Claude",
       "in the Claude desktop app", outside=True)
d.head(S, HEAD_Y, HEAD_W, HEAD_H, "Server",
       "the ways in, Operations, Call checks")
d.head(R, HEAD_Y, HEAD_W, HEAD_H, "Run a service", "the one core function")
d.head(Q, HEAD_Y, HEAD_W, HEAD_H, "Worker client",
       "holds the waiting line")
d.head(W, HEAD_Y, HEAD_W, HEAD_H, "Worker",
       "llama-cpp, with the model", outside=True)

# ---- the request goes to the worker ---------------------------------------

d.call(T, C, Y[1], ["“Try it with the subject ‘Charged twice",
                    "this month’ and this body: …”"], 1)
d.call(C, S, Y[2], ["call-service", "(name, request)"], 2)
d.own(S, Y[3], OWN_W, ["reads the service from the Store, and",
                       "makes the checks of FC-1. The last of",
                       "them: the request fits the request schema"], 3)
d.call(S, R, Y[4], ["hands over the instruction, the",
                    "request and the response schema"], 4)
d.call(R, Q, Y[5], ["one request for the worker:",
                    "the instruction as the system message,",
                    "the request as the user message, and the",
                    "response schema as the structured output"], 5)
d.own(Q, Y[6], OWN_W, ["waits in the line, first come, first",
                       "served, until the worker can take",
                       "one more request"], 6)
d.call(Q, W, Y[7], ["sends the request. The time",
                    "limit counts from here"], 7)

# ---- the two outcomes -----------------------------------------------------

FRAME_X = T - HEAD_W / 2 - 14
FRAME_W = W + HEAD_W / 2 + 14 - FRAME_X
d.fragment(FRAME_X, Y["alt"], FRAME_W, Y["end"] - Y["alt"], "alt",
           "the worker gives a usable answer")

d.answer(W, Q, Y[8], "the answer, as JSON text", 8)
d.answer(Q, R, Y[9], "the answer", 9)
d.own(R, Y[10], OWN_W, ["reads the answer, and checks it",
                        "against the response schema"], 10)
d.answer(R, S, Y[11], "the response", 11)
d.answer(S, C, Y[12], ["the service's status,", "and the response"], 12)
d.answer(C, T, Y[13], ["“The service is Drafted. It answered: category",
                       "billing, priority medium, needs human no.”"], 13)

d.divider(FRAME_X, FRAME_W, Y["else"],
          "the worker cannot be reached, or gives no usable answer")

d.answer(R, S, Y[14], ["the failure, and which",
                       "of the two it is"], 14)
d.answer(S, C, Y[15], ["the failure, with its",
                       "reason and the next step"], 15)
d.answer(C, T, Y[16], ["“The service could not answer: the worker",
                       "did not reply in time. Try again shortly.”"], 16)

# ---- what the arrows cannot show ------------------------------------------

d.note(FRAME_X, NOTE_Y, 500, "The two failures of a call", [
    "The worker cannot be reached: there is no connection to it, or it sends an",
    "  error in place of an answer. The Worker client notices it.",
    "No usable answer: the answer does not come within the time limit, which",
    "  the Worker client notices. Or it does not fit the response schema, which",
    "  Run a service notices in step 10.",
    "Nothing is tried a second time. An answer that does not fit is never",
    "  passed on to the caller.",
])
d.note(FRAME_X + 540, NOTE_Y, 520,
       "What the HTTP endpoint answers, by status code", [
    "200  the service's name, its status and the response",
    "400  the body is not JSON, or it does not fit the request schema",
    "404  no service has this name",
    "409  the service cannot be used as it is: it is retired, or has no instruction",
    "502  the worker gave no usable answer",
    "503  the worker could not be reached",
    "Every answer but 200 carries the reason and the next step, as a refusal does.",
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

d.raw(f'<rect x="1530" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{SOFT}" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(1594, key_y + 4, ["What the arrows", "cannot show"])

key_text(103, key_y + 62, [
    "Over HTTP there is no Claude. cURL or Postman sends POST "
    "/services/{name}, with the request as its body, in place of steps 1 "
    "and 2, and gets the answer of step 12 or of step 15. Steps 3 to 11 are "
    "the same operation (CD-2).",
    "A call stores nothing. The Store is only read, in step 3: for the "
    "checks, and for what step 4 hands over. While a run is going on the "
    "service, a call gets the instruction that the draft has at that moment.",
    "The time limit for one answer is a server setting, and so is the number "
    "of requests the worker takes at once. Waiting in the line does not "
    "count: a busy worker makes a call slow, and does not make it fail.",
    "The worker is called in exactly this way for every challenge of a "
    "validation (FC-2). So a validation shows what a call will give.",
    "Not decided here: how a validation shares the line with calls, so that "
    "a call does not wait behind a hundred challenges. That is for SD-05.",
    "Not drawn: a call that fails a check in step 3 is answered with the "
    "refusal, and steps 4 to 13 do not happen (FC-1, SD-10).",
    "In step 10, a value that the worker names twice in a list which takes "
    "no value twice, such as a Multiple choice field, counts once: the "
    "repeat is dropped before the check. Nothing else of an answer is "
    "changed.",
])

d.text(40, key_y + 182, [
    "Sources: requirements v0.30, sections 6.4, 8.3, 10.3 (R-05), 10.5, "
    "11.1, 11.2, 11.7, the build kit's flows.md (flows A8, G and L), and "
    "diagrams DFD-1, FC-1, FC-2 and CD-2.",
    "What this diagram decided is in sections 6.4, 10.5 and 11.7 of v0.31.",
    "Draft 2 adds the last line of the notes, for the Multiple choice type "
    "that the user asked for on 2026-12-09 (v0.78).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
