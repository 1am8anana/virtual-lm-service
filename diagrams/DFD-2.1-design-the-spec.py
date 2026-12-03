"""DFD-2.1: level 2 of process 1, design the spec.

Opens up process 1 of DFD-1 into four processes and one store of its own.
Gane & Sarson notation. Run this file to write the SVG beside it.
Sources: requirements v0.18, sections 5, 7.1, 7.3, 7.4, 8.1, 11.2, 11.3
and 11.6.

Layout: the four processes run down the middle in the order things happen.
Entities are on the left and data stores on the right.
"""

from pathlib import Path

from gane_sarson import Diagram, INK

# ---- the grid -------------------------------------------------------------

ENTITY_W, PROCESS_W, STORE_W, STORE_H = 150, 200, 200, 44

X_ASK = 56                                  # entities
X_PROCESS = X_ASK + ENTITY_W + 200
X_STORE = X_PROCESS + PROCESS_W + 230

ROW_1 = 104                                 # top edges of the four processes
ROW_2 = ROW_1 + 270 + 76
ROW_3 = ROW_2 + 230 + 76
ROW_4 = ROW_3 + 365 + 60
H_1, H_2, H_3, H_4 = 270, 230, 365, 130

d = Diagram(width=X_STORE + STORE_W + 56, height=ROW_4 + H_4 + 160)

d.text(40, 38, "DFD-2.1  Level 2 of process 1: design the spec", size=19,
       anchor="start", weight="bold")
d.text(40, 59, "Opens up process 1 of DFD-1. Gane & Sarson notation. "
       "Accepted 2026-12-03.",
       size=12.5, anchor="start", fill="#444444")

# ---- processes ------------------------------------------------------------

d.process(X_PROCESS, ROW_1, PROCESS_W, H_1, "1.1",
          "Check and register\na proposal",
          place="write-spec\non the server", name_size=15)
d.process(X_PROCESS, ROW_2, PROCESS_W, H_2, "1.2",
          "Show the proposal\nand take edits",
          place="the schema UI\nin the Claude desktop app", name_size=15)
d.process(X_PROCESS, ROW_3, PROCESS_W, H_3, "1.3", "Save the spec",
          place="Save schema, a tool only the\nview can call, on the server",
          name_size=15)
d.process(X_PROCESS, ROW_4, PROCESS_W, H_4, "1.4", "Report\nthe spec",
          place="read-spec\non the server", name_size=15)

# ---- data stores ----------------------------------------------------------


def store(centre_y, ident, name, repeated):
    d.store(X_STORE, centre_y - STORE_H / 2, STORE_W, STORE_H, ident, name,
            repeated=repeated)


SERVICES_1 = ROW_1 + 60        # centre heights of the stores
CHALLENGES_1 = ROW_1 + 130
PROPOSALS = ROW_2 + 80
CHALLENGES_3 = ROW_3 + 170
SERVICES_3 = ROW_3 + 276

store(SERVICES_1, "D1", "Services", True)
store(CHALLENGES_1, "D2", "Challenges", True)
store(PROPOSALS, "1/1", "Proposals", False)
store(CHALLENGES_3, "D2", "Challenges", True)
store(SERVICES_3, "D1", "Services", True)

# ---- external entities ----------------------------------------------------


def entity(y, h, letter, name, repeated):
    d.entity(X_ASK, y, ENTITY_W, h, letter, name, name_size=14.5,
             repeated=repeated)


entity(ROW_1 + 175, ROW_2 + 70 - (ROW_1 + 175), "b", "Conversation\nClaude", True)
entity(ROW_2 + 90, 96, "a", "Teammate", False)
entity(ROW_4 + 17, 96, "b", "Conversation\nClaude", True)

# ---- flows ----------------------------------------------------------------

ask_edge = X_ASK + ENTITY_W
p_in, p_out = X_PROCESS, X_PROCESS + PROCESS_W
s_in = X_STORE


def right(x1, x2, y, label, side="above"):
    d.flow([(x1, y), (x2, y)], label, side=side)


def left(x1, x2, y, label, side="above"):
    d.flow([(x2, y), (x1, y)], label, side=side)


# 1.1 Check and register a proposal
right(ask_edge, p_in, ROW_1 + 200, "Proposed spec")
left(p_out, s_in, SERVICES_1, "Saved spec, status")
left(p_out, s_in, CHALLENGES_1, "Number of challenges")
d.flow([(p_out, ROW_1 + 200), (X_STORE + 120, ROW_1 + 200),
        (X_STORE + 120, PROPOSALS - STORE_H / 2)],
       "New proposal, “replaced” mark\non the older one")

# 1.1 hands the proposal to the view
mid = X_PROCESS + PROCESS_W / 2
d.flow([(mid, ROW_1 + H_1), (mid, ROW_2)],
       "Proposal and its id,\nsaved spec,\nnumber of challenges", side="right")

# 1.2 Show the proposal and take edits
left(ask_edge, p_in, ROW_2 + 45, "Unsaved edits,\nsave outcome")
right(ask_edge, p_in, ROW_2 + 115, "Field edits,\ndecision to save")
left(ask_edge, p_in, ROW_2 + 161, "Proposed spec,\nsave outcome")
right(p_out, s_in, PROPOSALS - 11, "Unsaved edits")
left(p_out, s_in, PROPOSALS + 11, "Unsaved edits,\nstate of the proposal",
     side="below")

# between 1.2 and 1.3
d.flow([(mid - 12, ROW_2 + H_2), (mid - 12, ROW_3)],
       "Spec to save,\nproposal id,\nagreement to clear", side="left")
d.flow([(mid + 12, ROW_3), (mid + 12, ROW_2 + H_2)], "Save\noutcome",
       side="right")

# 1.3 Save the spec
proposals_bottom = PROPOSALS + STORE_H / 2
d.flow([(X_STORE + 90, proposals_bottom), (X_STORE + 90, ROW_3 + 45),
        (p_out, ROW_3 + 45)], "State of the proposal", at=1)
d.flow([(p_out, ROW_3 + 91), (X_STORE + 140, ROW_3 + 91),
        (X_STORE + 140, proposals_bottom)], "“Saved” mark")
left(p_out, s_in, CHALLENGES_3 - 11, "Number of challenges")
right(p_out, s_in, CHALLENGES_3 + 11,
      "Clearing of challenges\n(the reports go with them)", side="below")
right(p_out, s_in, SERVICES_3 - 11, "Saved spec")
left(p_out, s_in, SERVICES_3 + 11, "Saved spec, status", side="below")

# 1.4 Report the spec
d.flow([(X_STORE + 100, SERVICES_3 + STORE_H / 2), (X_STORE + 100, ROW_4 + 65),
        (p_out, ROW_4 + 65)], "Saved spec, status", at=1)
left(ask_edge, p_in, ROW_4 + 65, "Spec")

# ---- key ------------------------------------------------------------------

key_y = ROW_4 + H_4 + 52
d.raw(f'<line x1="40" y1="{key_y - 20}" x2="{d.width - 40}" y2="{key_y - 20}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.entity(103, key_y - 4, 40, 30, "", "", repeated=True)
key_text(154, key_y + 4, ["External entity. A corner line",
                          "means it is drawn more than once"])

d.raw(f'<rect x="380" y="{key_y - 8}" width="46" height="36" rx="7" '
      f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.4"/>'
      f'<line x1="380" y1="{key_y + 3}" x2="426" y2="{key_y + 3}" '
      f'stroke="{INK}" stroke-width="1"/>'
      f'<line x1="380" y1="{key_y + 17}" x2="426" y2="{key_y + 17}" '
      f'stroke="{INK}" stroke-width="1"/>')
key_text(438, key_y + 4, ["Process: its number, what it does,",
                          "and at the foot where it runs"])

d.store(690, key_y - 5, 62, 30, "", "", repeated=True)
key_text(764, key_y + 4, ["Data store. A second bar means it is",
                          "drawn more than once. 1/1 is a store",
                          "that only process 1 uses"])

d.flow([(103, key_y + 62), (155, key_y + 62)])
key_text(167, key_y + 60, ["Data flow, labelled with the data it carries"])

key_text(438, key_y + 60,
         ["Not drawn: refusals, the request to read, and the check that",
          "no steering run is going. FC-1 will show the checks."])

d.text(40, key_y + 96,
       "Sources: requirements v0.18, sections 5, 7.1, 7.3, 7.4, 8.1, 11.2, "
       "11.3, 11.6. What this diagram decided is section 7.5 of v0.19.",
       size=11.5, anchor="start", fill="#444444")

d.save(Path(__file__).with_suffix(".svg"))
