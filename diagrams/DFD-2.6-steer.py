"""DFD-2.6: level 2 of process 6, steer the instruction.

Opens up process 6 of DFD-1 into seven processes.
Gane & Sarson notation. Run this file to write the SVG beside it.
Sources: requirements v0.20, sections 8.4, 9.1 to 9.6, 11.2 to 11.4 and 11.6.

Layout: the steps the server takes by itself are on the left, the three jobs
it gives the trainer are on the right, and the data stores they share are
between them. No flow joins two processes: each one reads the steering report
and writes its part back.
"""

from pathlib import Path

from gane_sarson import Diagram, INK

SHADE = "#E9E9E9"      # a process of DFD-1 that is not part of process 6

# ---- the grid -------------------------------------------------------------

ENTITY_W, PROCESS_W, STORE_W, STORE_H = 150, 190, 200, 44
SMALL = 96                                  # height of a small entity
SHORT, TALL = 230, 344                      # process heights

X_ASK = 56                                  # entities on the left edge
X_LEFT = X_ASK + ENTITY_W + 200             # what the server does by itself
X_STORE = X_LEFT + PROCESS_W + 210          # data stores
X_RIGHT = X_STORE + STORE_W + 210           # the trainer's three jobs
X_OUT = X_RIGHT + PROCESS_W + 222           # entities on the right edge

ROW_A = 104                                 # top edges of the four rows
ROW_B = ROW_A + TALL + 60
ROW_C = ROW_B + TALL + 60
ROW_D = ROW_C + TALL + 60
REPORT_H = 244

d = Diagram(width=X_OUT + ENTITY_W + 48, height=ROW_D + REPORT_H + 172)

d.text(40, 38, "DFD-2.6  Level 2 of process 6: steer the instruction",
       size=19, anchor="start", weight="bold")
d.text(40, 59, "Opens up process 6 of DFD-1. Gane & Sarson notation. "
       "Accepted 2026-12-03.",
       size=12.5, anchor="start", fill="#444444")

# ---- processes ------------------------------------------------------------

d.process(X_LEFT, ROW_A, PROCESS_W, SHORT, "6.1", "Start a run",
          place="steering. It answers\n“started” at once", name_size=15)
d.process(X_RIGHT, ROW_A, PROCESS_W, TALL, "6.2",
          "Have the trainer\nwrite the review\nstandard",
          place="before round 1, when review\nmode has no saved standard.\n"
                "Also write-review-standard", name_size=15)
d.process(X_LEFT, ROW_B, PROCESS_W, SHORT, "6.3",
          "Get the instruction\nvalidated",
          place="through process 5: the baseline,\nthen steps 3 and 4 of a round",
          name_size=15)
d.process(X_RIGHT, ROW_B, PROCESS_W, TALL, "6.4",
          "Have the trainer\nwrite an instruction",
          place="step 1 of a round, a fresh call.\nStep 2: the instruction is\n"
                "saved on the draft", name_size=15)
d.process(X_RIGHT, ROW_C, PROCESS_W, TALL, "6.5",
          "Have the trainer\ndiagnose the results",
          place="step 5 of a round,\na fresh call", name_size=15)
d.process(X_LEFT, ROW_C, PROCESS_W, SHORT, "6.6",
          "Keep the best\ninstruction",
          place="when the run ends. On a tie,\nthe earlier one is kept",
          name_size=15)
d.process(X_LEFT, ROW_D, PROCESS_W, REPORT_H, "6.7", "Report the run",
          place="read-steering-report\nthe progress view, which polls",
          name_size=15)

# The process of DFD-1 that process 6 exchanges data with
d.process(X_ASK, ROW_B + 24, ENTITY_W, 140, "5",
          "Validate against\nthe challenges", fill=SHADE)

# ---- data stores ----------------------------------------------------------


def store(centre_y, ident, name):
    d.store(X_STORE, centre_y - STORE_H / 2, STORE_W, STORE_H, ident, name,
            repeated=True)


REPORT, SERVICES, CHALLENGES = 56, 152, 258     # centre heights within a row

for row in (ROW_A, ROW_B, ROW_C):
    store(row + REPORT, "D4", "Steering reports")
    store(row + SERVICES, "D1", "Services")
    store(row + CHALLENGES, "D2", "Challenges")
store(ROW_D + 70, "D4", "Steering reports")

# ---- external entities ----------------------------------------------------


def entity(x, y, h, letter, name, repeated, note=None):
    d.entity(x, y, ENTITY_W, h, letter, name, name_size=14.5,
             repeated=repeated, note=note)


entity(X_ASK, ROW_A + 32, SMALL, "b", "Conversation\nClaude", True)
entity(X_ASK, ROW_D + 10, SMALL, "b", "Conversation\nClaude", True)
entity(X_ASK, ROW_D + 124, SMALL, "a", "Teammate", False)

entity(X_OUT, ROW_A + 14, SMALL, "b", "Conversation\nClaude", True)
TRAINER_TOP, TRAINER_BOTTOM = ROW_A + 160, ROW_C + 120
entity(X_OUT, TRAINER_TOP, TRAINER_BOTTOM - TRAINER_TOP, "e", "Claude API",
       False, note="as the trainer")

# ---- flows ----------------------------------------------------------------

ask_edge = X_ASK + ENTITY_W
l_in, l_out = X_LEFT, X_LEFT + PROCESS_W
s_in, s_out = X_STORE, X_STORE + STORE_W
r_in, r_out = X_RIGHT, X_RIGHT + PROCESS_W
out_edge = X_OUT - 7


def right(x1, x2, y, label, side="above"):
    d.flow([(x1, y), (x2, y)], label, side=side)


def left(x1, x2, y, label, side="above"):
    d.flow([(x2, y), (x1, y)], label, side=side)


# 6.1 Start a run
right(ask_edge, l_in, ROW_A + 80, "Pass criteria, round\nlimit, knowledge")
right(l_out, s_in, ROW_A + REPORT,
      "New run: pass criteria,\nround limit, knowledge,\nthe draft's instruction")
left(l_out, s_in, ROW_A + SERVICES, "Instruction the\ndraft has")

# 6.2 Have the trainer write the review standard
right(s_out, r_in, ROW_A + REPORT, "Knowledge of the run")
right(s_out, r_in, ROW_A + SERVICES - 11, "Description, spec")
left(s_out, r_in, ROW_A + SERVICES + 11, "Trainer's review standard",
     side="below")
right(s_out, r_in, ROW_A + CHALLENGES, "Challenges")
left(r_out, out_edge, ROW_A + 39, "Knowledge")
right(r_out, out_edge, ROW_A + 85, "Review standard")
right(r_out, out_edge, ROW_A + 205, "Description, spec,\nchallenges, knowledge")
left(r_out, out_edge, ROW_A + 251, "Review standard")

# 6.3 Get the instruction validated
left(ask_edge, l_in, ROW_B + 70, "Pass criteria,\nearlier verdicts")
right(ask_edge, l_in, ROW_B + 126, "Results, digest")
left(l_out, s_in, ROW_B + REPORT - 11,
     "Pass criteria, earlier\nresults and verdicts")
right(l_out, s_in, ROW_B + REPORT + 11,
      "Results and digest of the\nbaseline or the round", side="below")

# 6.4 Have the trainer write an instruction
right(s_out, r_in, ROW_B + REPORT - 11,
      "Knowledge, earlier\ninstructions and digests")
left(s_out, r_in, ROW_B + REPORT + 11, "This round's instruction",
     side="below")
right(s_out, r_in, ROW_B + SERVICES - 11,
      "Description, spec,\ninstruction, review standard")
left(s_out, r_in, ROW_B + SERVICES + 11,
     "Instruction, saved as\nwrite-instruction saves it", side="below")
right(s_out, r_in, ROW_B + CHALLENGES, "Challenges")
right(r_out, out_edge, ROW_B + 140,
      "Description, spec, challenges,\nknowledge, review standard,\n"
      "earlier instructions and digests")
left(r_out, out_edge, ROW_B + 200, "Instruction")

# 6.5 Have the trainer diagnose the results
right(s_out, r_in, ROW_C + REPORT - 11,
      "Knowledge, this round's\ninstruction and digest")
left(s_out, r_in, ROW_C + REPORT + 11, "Diagnosis", side="below")
right(s_out, r_in, ROW_C + SERVICES, "Description, spec,\nreview standard")
right(s_out, r_in, ROW_C + CHALLENGES, "Challenges")
right(r_out, out_edge, ROW_C + 39,
      "Description, spec, challenges,\nknowledge, review standard,\n"
      "this round's instruction and digest")
left(r_out, out_edge, ROW_C + 85, "Diagnosis")

# 6.6 Keep the best instruction
left(l_out, s_in, ROW_C + REPORT - 11,
     "Instruction and pass count of\nthe baseline and of each round")
right(l_out, s_in, ROW_C + REPORT + 11,
      "Outcome, and which\ninstruction is kept", side="below")
right(l_out, s_in, ROW_C + SERVICES, "Kept instruction")

# 6.7 Report the run
left(l_out, s_in, ROW_D + 70, "Steering report")
left(ask_edge, l_in, ROW_D + 35, "Steering report")
left(ask_edge, l_in, ROW_D + 81, "Question to explain\nthe result")
left(ask_edge, l_in, ROW_D + 172, "Steering progress")

# ---- key ------------------------------------------------------------------

key_y = ROW_D + REPORT_H + 54
d.raw(f'<line x1="40" y1="{key_y - 20}" x2="{d.width - 40}" y2="{key_y - 20}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


def key_process(x, fill):
    d.raw(f'<rect x="{x}" y="{key_y - 8}" width="46" height="36" rx="7" '
          f'fill="{fill}" stroke="{INK}" stroke-width="1.4"/>'
          f'<line x1="{x}" y1="{key_y + 3}" x2="{x + 46}" y2="{key_y + 3}" '
          f'stroke="{INK}" stroke-width="1"/>')


d.entity(103, key_y - 4, 40, 30, "", "", repeated=True)
key_text(154, key_y + 4, ["External entity. A corner line",
                          "means it is drawn more than once"])

key_process(376, "#FFFFFF")
d.raw(f'<line x1="376" y1="{key_y + 17}" x2="422" y2="{key_y + 17}" '
      f'stroke="{INK}" stroke-width="1"/>')
key_text(434, key_y + 4, ["Process: its number, what it does,",
                          "and at the foot when it happens"])

key_process(672, SHADE)
key_text(730, key_y + 4, ["Shaded: another process of DFD-1,",
                          "which process 6 exchanges data with"])

d.store(966, key_y - 5, 62, 30, "", "", repeated=True)
key_text(1040, key_y + 4, ["Data store. A second bar means",
                           "it is drawn more than once"])

d.flow([(1262, key_y + 10), (1314, key_y + 10)])
key_text(1326, key_y + 4, ["Data flow, labelled with",
                           "the data it carries"])

key_text(103, key_y + 62,
         ["No flow joins two processes: each one reads the steering report "
          "(D4) and writes its part back. Not drawn: refusals, the request "
          "to read, and the answer “started”."])

d.text(40, key_y + 100,
       "Sources: requirements v0.20, sections 8.4, 9.1 to 9.6, 11.2 to 11.4, "
       "11.6. What this diagram decided is in sections 9.1, 9.4 and 9.5 of v0.21.",
       size=11.5, anchor="start", fill="#444444")

d.save(Path(__file__).with_suffix(".svg"))
