"""DD-1: deployment, what runs where.

Which machines there are, what runs on each of them, and how they reach each
other.
UML deployment diagram. Run this file to write the SVG beside it.
Sources: requirements v0.39, sections 10.1 to 10.6, 11.5, 11.6 and 11.7, the
build kit's build-reference.md (section 6) and implementation-brief.md
(sections 4 and 5), and diagrams DFD-0, CD-2 and SD-04. Draft 4 follows
requirements v0.81, section 10.4.

Layout: the internet is the large frame, and the internal network is the
frame inside it, at the lower right. A call goes from the left to the right:
from the teammate's computer, which is outside the internal network, to the
internal server. What goes out to Anthropic goes up.
"""

from pathlib import Path

from deployment import DEPTH, FACE, OUTSIDE, SOFT, DeploymentDiagram
from gane_sarson import INK

W = 1760

# ---- the two networks -----------------------------------------------------

NET_X, NET_W = 40, W - 80
INTERNET_Y = 92
GAP_TEXT_Y = 327
INSIDE_Y = 352
INSIDE_X = 950
NET_FILL = "#FAFAFA"       # the ground of the internet

# ---- the machines ---------------------------------------------------------

CLOUD_X, CLOUD_Y, CLOUD_W, CLOUD_H = 180, 150, 1490, 114
NODE_Y, NODE_H = 420, 590
TX, TW = 80, 720            # a teammate's computer
SX, SW = 980, 690           # the internal server
NODE_BOTTOM = NODE_Y + NODE_H
INSIDE_H = NODE_BOTTOM + 30 - INSIDE_Y
INSIDE_W = NET_X + NET_W - 18 - INSIDE_X
BOTTOM = INSIDE_Y + INSIDE_H + 20
INTERNET_H = BOTTOM - INTERNET_Y

# ---- what runs on them ----------------------------------------------------

APP = (TX + 20, NODE_Y + 64, 420, 214)
VIEWS = (APP[0] + 22, APP[1] + 64, 376, 126)
BRIDGE = (TX + 20, NODE_Y + 340, 250, 76)
POSTMAN = (TX + 20, NODE_Y + 466, 250, 76)
SSH_CLIENT = (TX + 480, NODE_Y + 340, 200, 202)

SSH_SERVICE = (SX + 20, NODE_Y + 340, 170, 202)
SERVER = (SX + 320, NODE_Y + 288, 330, 190)
DATABASE = (SX + 320, NODE_Y + 508, 330, 62)
LLAMA = (SX + 20, NODE_Y + 74, 230, 110)
KEEPER = (SX + 20, NODE_Y + 228, 280, 92)

CLAUDE = (200, CLOUD_Y + 12, 240, 90)
CLAUDE_API = (SERVER[0] + 90, CLOUD_Y + 12, 240, 90)


def right(box):
    return box[0] + box[2]


def bottom(box):
    return box[1] + box[3]


def middle(box):
    return box[0] + box[2] / 2


NOTE_Y = BOTTOM + 26
NOTE_H = 26 + 18 + 16 * 5

d = DeploymentDiagram(width=W, height=int(NOTE_Y + NOTE_H + 346))

d.text(40, 38, "DD-1  Deployment: what runs where", size=19, anchor="start",
       weight="bold")
d.text(40, 59, "Which machines there are, what runs on each of them, and how "
       "they reach each other. UML deployment diagram. Accepted 2026-12-08. "
       "Draft 4 of 2026-12-15: the worker's keeper, and the graphics card. "
       "Not yet accepted.",
       size=12.5, anchor="start", fill="#444444")

# ---- the internet ---------------------------------------------------------

d.frame(NET_X, INTERNET_Y, NET_W, INTERNET_H, "The internet")
d.node(CLOUD_X, CLOUD_Y, CLOUD_W, CLOUD_H, "Anthropic",
       "the company that runs Claude", centre=True)
d.unit(*CLAUDE, "Claude", [
    "the conversation Claude:",
    "reads the chat, calls the tools",
], outside=True)
d.unit(*CLAUDE_API, "Claude API", [
    "plays the trainer",
    "and the reviewers",
], outside=True)

# ---- the internal network -------------------------------------------------

d.frame(INSIDE_X, INSIDE_Y, INSIDE_W, INSIDE_H, "The internal network",
        fill="#F1F1F1")

d.node(TX, NODE_Y, TW, NODE_H, "A teammate's computer",
       "one for each teammate, anywhere")
d.unit(*APP, "Claude desktop app", [
    "where the teammate chats",
], outside=True)
d.unit(*VIEWS, "The two views", [
    "Schema UI and Steering progress view.",
    "Pages that the app loads from the product's",
    "server and shows in the chat. They call the",
    "server through the app",
])
d.unit(*BRIDGE, "Local bridge", [
    "mcp-remote, started by the app",
], outside=True)
d.unit(*POSTMAN, "Postman or cURL", [
    "for testing a service over HTTP",
], outside=True)
d.unit(*SSH_CLIENT, "SSH client", [
    "keeps the port-forward",
    "open: port P of this",
    "computer leads to port P",
    "of the internal server",
], outside=True)
d.note(right(APP) + 28, APP[1], 232, "Set once, by each teammate", [
    "with the installer, or by hand",
    "in the app's configuration:",
    "the bridge, the forwarded port",
    "and the teammate's name",
])

d.node(SX, NODE_Y, SW, NODE_H, "The internal server",
       "one machine, used for UAT")
d.unit(*LLAMA, "llama-cpp", [
    "serves the worker's model,",
    "on a port of its own",
], outside=True)
d.unit(*KEEPER, "The worker's keeper", [
    "starts llama-cpp on the graphics card",
    "while no other application uses it,",
    "and on the processor otherwise (FC-4)",
])
d.unit(*SSH_SERVICE, "SSH service", [
    "the only way in. It can",
    "be reached from the",
    "internet: teammates",
    "sign in with a key or",
    "a password (R-02)",
], outside=True)
d.unit(*SERVER, "The product's server", [
    "one process, with the twelve parts of CD-2.",
    "Listens on this machine's own address only,",
    "  on port P:",
    "MCP on /mcp, for the tools and the views",
    "POST /services/{name}, for testing",
    "Its settings and the Claude API key are",
    "  kept on this machine, outside the code",
])
d.unit(*DATABASE, "The database", [
    "SQLite, one file (ER-1)",
])

# ---- the connections ------------------------------------------------------

# the chat, and the tool calls that come back from Claude
chat_x = middle(CLAUDE)
d.flow([(chat_x, APP[1]), (chat_x, bottom(CLAUDE))])
d.says(chat_x + 12, GAP_TEXT_Y,
       "HTTPS: the chat, every tool call and every answer of a tool",
       anchor="start", ground=NET_FILL)

# the app runs the bridge
run_x = middle(BRIDGE)
d.flow([(run_x, bottom(APP)), (run_x, BRIDGE[1])])
d.says(run_x + 12, (bottom(APP) + BRIDGE[1]) / 2 + 4,
       "starts it, and hands it every tool call", anchor="start")

# the two callers reach the forwarded port
bridge_y = BRIDGE[1] + BRIDGE[3] / 2
postman_y = POSTMAN[1] + POSTMAN[3] / 2
d.flow([(right(BRIDGE), bridge_y), (SSH_CLIENT[0], bridge_y)])
d.says((right(BRIDGE) + SSH_CLIENT[0]) / 2, bridge_y - 24,
       ["MCP over HTTP, to", "localhost:P/mcp"])
d.flow([(right(POSTMAN), postman_y), (SSH_CLIENT[0], postman_y)])
d.says((right(POSTMAN) + SSH_CLIENT[0]) / 2, postman_y - 24,
       ["HTTP, to localhost:P", "/services/{name}"])

# the port-forward
tunnel_y = SSH_CLIENT[1] + SSH_CLIENT[3] / 2
d.flow([(right(SSH_CLIENT), tunnel_y), (SSH_SERVICE[0], tunnel_y)])
d.says((TX + TW + DEPTH + INSIDE_X) / 2, tunnel_y - 39,
       ["SSH, encrypted,", "over the internet:", "the port-forward"],
       ground=NET_FILL)
d.flow([(right(SSH_SERVICE), tunnel_y), (SERVER[0], tunnel_y)])
d.says((right(SSH_SERVICE) + SERVER[0]) / 2, tunnel_y - 24,
       ["HTTP, on this", "machine only"])

# what the server reaches
db_x = middle(SERVER)
d.flow([(db_x, bottom(SERVER)), (db_x, DATABASE[1])])
d.says(db_x + 12, (bottom(SERVER) + DATABASE[1]) / 2 + 4,
       "reads and writes", anchor="start")

worker_x = SERVER[0] + 70
worker_y = LLAMA[1] + LLAMA[3] / 2
d.flow([(worker_x, SERVER[1]), (worker_x, worker_y), (right(LLAMA), worker_y)])
d.says((right(LLAMA) + worker_x) / 2, worker_y - 24,
       ["HTTP, on this", "machine"])

keeper_x = middle(LLAMA)
d.flow([(keeper_x, KEEPER[1]), (keeper_x, bottom(LLAMA))])
d.says(keeper_x + 12, (bottom(LLAMA) + KEEPER[1]) / 2 + 4,
       "starts it, and moves it", anchor="start")

api_x = middle(CLAUDE_API)
d.flow([(api_x, SERVER[1]), (api_x, bottom(CLAUDE_API))])
d.says(api_x - 12, GAP_TEXT_Y,
       "HTTPS, with the API key: the trainer's and the reviewers' calls",
       anchor="end", ground=NET_FILL)

# ---- what the lines cannot show -------------------------------------------

d.note(NET_X, NOTE_Y, 810, "What each machine needs", [
    "A teammate's computer: the Claude desktop app, Node.js to run the "
    "bridge, and an SSH client.",
    "  Of the product, only an installer for the bridge is put there. "
    "The views are pages from the server.",
    "The internal server: the product's server with its database file, "
    "llama-cpp with the worker's model and",
    "  its keeper, an SSH service that can be reached from the internet, "
    "and a way out to the Claude API.",
    "Anthropic: nothing of the product. Claude and the Claude API are used "
    "as they are.",
])
d.note(NET_X + 840, NOTE_Y, NET_W - 840,
       "What crosses the edge of the internal network", [
    "In, over SSH: every call of a tool, and every test call over HTTP. "
    "This is the only way in.",
    "Out, over the same SSH connection: every answer of the product's "
    "tools, such as specs, challenges,",
    "  results and reports. The app then hands them to Claude.",
    "Out, to the Claude API, from the server: what the trainer and the "
    "reviewers are given (requirements 8.5 and 9.5).",
    "Calls to the worker never leave the internal server.",
])

# ---- key ------------------------------------------------------------------

key_y = NOTE_Y + NOTE_H + 60
d.raw(f'<line x1="40" y1="{key_y - 22}" x2="{d.width - 40}" y2="{key_y - 22}" '
      f'stroke="#BBBBBB" stroke-width="1"/>')
d.text(40, key_y + 6, "Key", size=12.5, anchor="start", weight="bold")


def key_text(x, y, lines):
    d.text(x, y, lines, size=11.5, anchor="start", leading=14)


d.raw(f'<polygon points="103,{key_y - 4} 109,{key_y - 10} 161,{key_y - 10} '
      f'155,{key_y - 4}" fill="{FACE}" stroke="{INK}" stroke-width="1.3" '
      f'stroke-linejoin="round"/>'
      f'<polygon points="155,{key_y - 4} 161,{key_y - 10} 161,{key_y + 18} '
      f'155,{key_y + 24}" fill="{FACE}" stroke="{INK}" stroke-width="1.3" '
      f'stroke-linejoin="round"/>'
      f'<rect x="103" y="{key_y - 4}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.3"/>')
key_text(173, key_y + 4, ["A machine, or a place", "where programs run"])

d.raw(f'<rect x="330" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{INK}" stroke-width="1.4"/>')
key_text(394, key_y + 4, ["A part of the product, drawn", "where it runs or is kept"])

d.raw(f'<rect x="590" y="{key_y - 6}" width="52" height="28" '
      f'fill="{OUTSIDE}" stroke="{INK}" stroke-width="1.4"/>')
key_text(654, key_y + 4, ["Not a part of the product:", "the product needs it"])

d.flow([(832, key_y + 8), (888, key_y + 8)])
key_text(900, key_y + 4, ["A connection. The arrow points away from the",
                          "side that opens it. Answers come back on it"])

d.raw(f'<rect x="1180" y="{key_y - 6}" width="52" height="28" rx="7" '
      f'fill="#FAFAFA" stroke="{SOFT}" stroke-width="1.3"/>')
key_text(1244, key_y + 4, ["A network"])

d.raw(f'<rect x="1340" y="{key_y - 6}" width="52" height="28" fill="#FFFFFF" '
      f'stroke="{SOFT}" stroke-width="1.1" stroke-dasharray="5 4"/>')
key_text(1404, key_y + 4, ["What the lines", "cannot show"])

key_text(103, key_y + 62, [
    "Read it from the left. A teammate chats in the Claude desktop app. "
    "Claude decides to call a tool, the app hands the call to the bridge, "
    "and the bridge sends it through the SSH port-forward to the product's "
    "server. The answer comes back the same way.",
    "The product's server listens on the internal server's own address "
    "only. So SSH is the only way in, for Claude and for testing over HTTP "
    "alike, and both come in on one port. There is no login besides SSH in "
    "UAT (R-02).",
    "The SSH service is reached over the internet, so a teammate can work "
    "from anywhere. It is the one door into the internal network, so how "
    "teammates sign in is what protects the server: a key is safer than a "
    "password.",
    "P stands for the port, which is chosen in the build. llama-cpp has a "
    "port of its own, and the two must differ. The server's settings hold "
    "both, and the worker's address.",
    "The teammate's name reaches the server in a header that the bridge "
    "adds to every call. The server stores it as text where it records who "
    "created a service.",
    "Secrets: the Claude API key is an environment variable on the internal "
    "server. The SSH password stays with the teammates. Neither is written "
    "into a file of the product.",
    "Confirmed by the user: llama-cpp runs on the internal server itself, "
    "and the server can reach the internet (R-03). Seen on 2026-12-04: the "
    "user reaches the server over the internet. The spike tries the Claude "
    "API itself.",
    "The internal server has one graphics card, which other work on the "
    "machine uses too. The keeper looks at it every 15 seconds. Without a "
    "card the worker runs on the processor, so a card is not needed.",
    "Not drawn: what the server is made of (CD-2), how the server is kept "
    "running, backups of the database file, and Route B, a public address "
    "for the server, which is not used in UAT (requirements 10.4).",
])

d.text(40, key_y + 210, [
    "Sources: requirements v0.39, sections 10.1 to 10.6, 11.5, 11.6, 11.7, "
    "the build kit's build-reference.md (section 6) and "
    "implementation-brief.md (sections 4 and 5), and diagrams DFD-0, CD-2 "
    "and SD-04.",
    "What this diagram decided is in sections 10.4 and 11.7 of v0.40. "
    "Where llama-cpp runs was confirmed in v0.41. Draft 2 moved the "
    "teammate's computer out of the internal network (v0.42).",
    "Draft 3 names the installer of the bridge, which the user asked for on 2026-12-08 (v0.73).",
    "Draft 4 adds the worker's keeper and the graphics card: the user decided on 2026-12-15 that the worker "
    "uses the card while it is free (v0.81).",
], size=11.5, anchor="start", fill="#444444", leading=14)

d.save(Path(__file__).with_suffix(".svg"))
