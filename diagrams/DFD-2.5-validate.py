"""DFD-2.5: level 2 of process 5, validate against the challenges.

Opens up process 5 of DFD-1 into six processes.
Gane & Sarson notation. Run this file to write the SVG beside it.
Sources: requirements v0.19, sections 8.2 to 8.5, 9.1, 11.2 to 11.4 and 11.6.

Layout: the processes run down the middle in the order things happen.
Whoever asks for a validation is on the left. What a validation uses is on
the right. Review is a side step to the right of the main line, because only
some results go through it.
"""

from pathlib import Path

from gane_sarson import Diagram, INK

SHADE = "#E9E9E9"      # a process of DFD-1 that is not part of process 5

# ---- the grid -------------------------------------------------------------

ENTITY_W, PROCESS_W, STORE_W, STORE_H = 150, 200, 200, 44

X_ASK = 56                                  # who asks for a validation
X_MAIN = X_ASK + ENTITY_W + 210             # the main line of processes
X_B = X_MAIN + PROCESS_W + 240              # stores, process 4, and review
X_C = X_B + PROCESS_W + 250                 # what review uses

H_1, H_2, H_3, H_4, H_5 = 200, 270, 230, 250, 150
ROW_1 = 104                                 # top edges on the main line
ROW_2 = ROW_1 + H_1 + 70
ROW_3 = ROW_2 + H_2 + 80
ROW_4 = ROW_3 + H_3 + 90
ROW_5 = ROW_4 + H_4 + 70
REVIEW_TOP, REVIEW_H = ROW_3 + 100, 370     # review spans rows 3 and 4

d = Diagram(width=X_C + STORE_W + 56, height=ROW_5 + H_5 + 172)

d.text(40, 38, "DFD-2.5  Level 2 of process 5: validate against the challenges",
       size=19, anchor="start", weight="bold")
d.text(40, 59, "Opens up process 5 of DFD-1. Gane & Sarson notation. "
       "Accepted 2026-12-03.",
       size=12.5, anchor="start", fill="#444444")

# ---- processes ------------------------------------------------------------

d.process(X_MAIN, ROW_1, PROCESS_W, H_1, "5.1",
          "Open a new\nvalidation report",
          place="validate, when it is called", name_size=15)
d.process(X_MAIN, ROW_2, PROCESS_W, H_2, "5.2",
          "Run the worker on\nevery challenge",
          place="through process 4, the same\ncall as call-service",
          name_size=15)
d.process(X_MAIN, ROW_3, PROCESS_W, H_3, "5.3",
          "Compare each answer\nwith the expected output",
          place="plain comparison, no model", name_size=15)
d.process(X_B, REVIEW_TOP, PROCESS_W, REVIEW_H, "5.4",
          "Have reviewers judge\nthe mismatches",
          place="Claude API calls, in batches\nof up to 10. Each answer is\n"
                "checked, with one retry", name_size=15)
d.process(X_MAIN, ROW_4, PROCESS_W, H_4, "5.5", "Build the digest",
          place="plain logic, no model", name_size=15)
d.process(X_MAIN, ROW_5, PROCESS_W, H_5, "5.6", "Hand over\nthe report",
          place="validate, after its wait\nread-validation-report",
          name_size=15)

# Processes of DFD-1 that process 5 exchanges data with
STEER_TOP, STEER_BOTTOM = ROW_2 + 14, ROW_4 + 146
d.process(X_ASK, STEER_TOP, ENTITY_W, STEER_BOTTOM - STEER_TOP, "6",
          "Steer the\ninstruction", fill=SHADE)
d.process(X_B, ROW_2 + 100, PROCESS_W, 112, "4",
          "Run a service\non a request", fill=SHADE)

# ---- data stores ----------------------------------------------------------


def store(x, centre_y, ident, name, repeated):
    d.store(x, centre_y - STORE_H / 2, STORE_W, STORE_H, ident, name,
            repeated=repeated)


SERVICES_1 = ROW_1 + 62        # centre heights of the stores
REPORTS_1 = ROW_1 + 136
CHALLENGES = ROW_2 + 56
SERVICES_3 = ROW_3 + 160
REPORTS_4 = ROW_4 + 196

store(X_B, SERVICES_1, "D1", "Services", True)
store(X_B, REPORTS_1, "D3", "Validation reports", True)
store(X_B, CHALLENGES, "D2", "Challenges", False)
store(X_C, SERVICES_3, "D1", "Services", True)
store(X_B, REPORTS_4, "D3", "Validation reports", True)

# ---- external entities ----------------------------------------------------

d.entity(X_ASK, ROW_1 + 52, ENTITY_W, 96, "b", "Conversation\nClaude",
         name_size=14.5, repeated=True)
d.entity(X_ASK, ROW_5 + 18, ENTITY_W, 96, "b", "Conversation\nClaude",
         name_size=14.5, repeated=True)
d.entity(X_C, ROW_3 + 215, ENTITY_W, 170, "e", "Claude API",
         note="as reviewers", name_size=14.5)

# ---- flows ----------------------------------------------------------------

ask_edge = X_ASK + ENTITY_W
m_in, m_out = X_MAIN, X_MAIN + PROCESS_W
b_in, b_out = X_B, X_B + PROCESS_W
c_in = X_C
mid = X_MAIN + PROCESS_W / 2


def right(x1, x2, y, label, side="above"):
    d.flow([(x1, y), (x2, y)], label, side=side)


def left(x1, x2, y, label, side="above"):
    d.flow([(x2, y), (x1, y)], label, side=side)


def down(y1, y2, label):
    d.flow([(mid, y1), (mid, y2)], label, side="right")


# 5.1 Open a new validation report
right(ask_edge, m_in, ROW_1 + 100, "Pass criteria")
left(m_out, b_in, SERVICES_1, "Instruction, review standard")
right(m_out, b_in, REPORTS_1, "New report,\nmarked “running”")
down(ROW_1 + H_1, ROW_2, "Pass criteria")

# 5.2 Run the worker on every challenge
right(ask_edge, m_in, ROW_2 + 56, "Pass criteria")
left(m_out, b_in, CHALLENGES, "Challenges")
right(m_out, b_in, ROW_2 + 134, "Challenge input")
left(m_out, b_in, ROW_2 + 180, "Worker's answer")
down(ROW_2 + H_2, ROW_3, "Challenges with the worker's\nanswers, pass criteria")

# 5.3 Compare each answer with the expected output
right(ask_edge, m_in, ROW_3 + 80, "Earlier results and\nverdicts of the run")
right(m_out, b_in, ROW_3 + 150,
      "Mismatches that need a reviewer,\nwith the fields that differ\n"
      "(review mode only)")
down(ROW_3 + H_3, ROW_4, "Exact-match results,\nreused verdicts")

# 5.4 Have reviewers judge the mismatches
left(b_out, c_in, SERVICES_3, "Response schema,\nreview standard")
right(b_out, c_in - 7, ROW_3 + 265,
      "Review standard, response\nfields, up to 10 results")
left(b_out, c_in - 7, ROW_3 + 335,
     "Verdicts, explanations,\nfailed fields, standard gaps")
left(m_out, b_in, ROW_4 + 70,
     "Checked verdicts, explanations,\nfailed fields, standard gaps")

# 5.5 Build the digest
left(ask_edge, m_in, ROW_4 + 100, "Results, digest\n(when steering asked)")
right(m_out, b_in, REPORTS_4, "Finished report\n(when validate asked)")

# 5.6 Hand over the report
d.flow([(X_B + 100, REPORTS_4 + STORE_H / 2), (X_B + 100, ROW_5 + 66),
        (m_out, ROW_5 + 66)], "Validation report", at=1)
left(ask_edge, m_in, ROW_5 + 66, "Validation report,\nor “still running”")

# ---- key ------------------------------------------------------------------

key_y = ROW_5 + H_5 + 54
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
                          "and at the foot how it is carried out"])

key_process(672, SHADE)
key_text(730, key_y + 4, ["Shaded: another process of DFD-1,",
                          "which process 5 exchanges data with"])

d.store(966, key_y - 5, 62, 30, "", "", repeated=True)
key_text(1040, key_y + 4, ["Data store. A second bar means",
                           "it is drawn more than once"])

d.flow([(1262, key_y + 10), (1314, key_y + 10)])
key_text(1326, key_y + 4, ["Data flow, labelled with",
                           "the data it carries"])

key_text(103, key_y + 62,
         ["Not drawn: refusals, and the request to read, which carries only "
          "the name of a service. FC-2 will show the checks on a reviewer's "
          "answer and the retry."])

d.text(40, key_y + 100,
       "Sources: requirements v0.19, sections 8.2 to 8.5, 9.1, 11.2 to 11.4, "
       "11.6. What this diagram decided is in sections 8.3 and 11.6 of v0.20.",
       size=11.5, anchor="start", fill="#444444")

d.save(Path(__file__).with_suffix(".svg"))
