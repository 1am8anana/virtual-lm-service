# Setup guide for teammates

How to connect your Claude desktop app to the Virtual API Service Builder on the internal server.

> **Written on 2026-12-04, and brought up to date on 2026-12-09.** One person has connected the Claude desktop app this way, on 2026-12-04: a proposal and a Save schema from the view reached the server through the port-forward and the bridge. The check of step 2 and the bridge of step 3 were also tried on the server itself. The table at the end lists what usually goes wrong with such a setup: none of it was seen here. Both views are built, and were tested end to end outside the app. Nobody has yet written down what a view looks like inside the app, such as how tall it may be.

## What you need

| You need | Why |
|---|---|
| The Claude desktop app | It shows the product inside a conversation. Claude Code and the web app cannot reach the internal server this way |
| Node.js, version 20.18.1 or newer | A small bridge runs on it. With the installer of step 3, the Claude desktop app for macOS and for Windows brings its own, so you need none. On Linux that is not known yet |
| An SSH client | The internal server is reached over SSH only |
| SSH access to the internal server | Ask the person who runs the server for your own account or key. Do not share an account |

Of the product, only the small bridge is put on your computer, with your name and the port.

## Step 1. Open the port-forward

Run this in a terminal and leave it open for as long as you use the product. It makes port 8765 of the internal server appear on your own computer.

```bash
ssh -N -L 8765:localhost:8765 <user>@<internal-server>
```

It prints nothing while it works. To stop it, press Ctrl+C.

If you connect often, put this into `~/.ssh/config`, and then run `ssh -N vas`:

```text
Host vas
    HostName <internal-server>
    User <user>
    LocalForward 8765 localhost:8765
    ServerAliveInterval 30
```

## Step 2. Check the forward

With the forward open, run this in a second terminal.

```bash
curl -s -X POST http://localhost:8765/services/none -d '{}'
```

The answer is a refusal that begins with `{"refused":true,"check":"no_such_service"`. That is the right answer: it means the forward works and the server is running. No service is named `none`.

## Step 3. Add the bridge to the Claude desktop app

There are two ways. Use one of them, not both: with both, Claude sees every tool twice.

### The installer

> **Not tried in the Claude desktop app yet.** The installer was built on 2026-12-08 and checked on the server: its bridge, started the way the app starts it, reached the product and saved a service under the right name. Nobody has installed it in the app. If it does not work for you, use the way by hand below, which one person has used.

1. Get the file `virtual-api-service.mcpb`. It is in the folder `installer/` of the repository. If you cannot open the repository, ask the person who runs the server for the file.
2. Open it with the Claude desktop app: double-click the file, or open Settings, then Extensions, and drag the file in.
3. The app shows what the extension is and asks for two things. **Your name:** the server records it as the creator of a service you save. **Forwarded port:** leave it at 8765, unless you forward another port in step 1.
4. Install it, and go on with step 4.

To change your name or the port later, open the extension's settings in the same place.

### By hand

This way needs Node.js on your computer.

Open Settings, then Developer, then "Edit Config". That opens the file `claude_desktop_config.json`.

| System | Where the file is |
|---|---|
| macOS | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Windows | `%APPDATA%\Claude\claude_desktop_config.json` |
| Linux | Use the "Edit Config" button to open it |

Add the entry below, and put your own name in place of `<your-name>`. The server records it as the creator of a service you save. If the file already has `mcpServers`, add only the `virtual-api-service` part to it.

```json
{
  "mcpServers": {
    "virtual-api-service": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.17.4", "http://localhost:8765/mcp", "--header", "X-Teammate:${VAS_TEAMMATE}"],
      "env": { "VAS_TEAMMATE": "<your-name>" }
    }
  }
}
```

Write the header exactly as shown, with no space around the colon.

## Step 4. Restart the app

Quit the Claude desktop app completely and start it again. Closing the window is not enough on Windows.

## Step 5. Try it

Open a normal chat and ask:

> Show my services.

Then ask for a new service, in your own words:

> Create a service called ticket-language@helpdesk.1.0. It reads a helpdesk ticket and says which language it is written in.

Claude calls `write-spec`, and the schema UI opens in the conversation with the fields Claude proposes. Nothing is saved until you press Save schema there.

For the first request, Claude calls `list-services` and answers with a table. The first time, Claude asks whether it may use the tool. "Always allow" is safe for the tools that only read. Think before you always allow `service-transition`: it releases, retires and deletes, and none of the three can be undone.

## Your first service

A service is built in six steps. You do not have to remember them. Ask Claude "What is the next step?" at any time, and it tells you.

| Step | What you say or do | What happens |
|---|---|---|
| 1. The request and the response | "Create a service that reads a helpdesk ticket and says which language it is written in." | Claude proposes a name and the fields, and the schema UI opens. Change the fields there if you like, and press Save schema. That save creates the draft |
| 2. The instruction | "Use this instruction: ..." You can also skip this step and let step 5 write the instruction | Claude saves the instruction |
| 3. The challenges | Attach a file with examples, or paste them into the chat. Each example is an input with the output you expect. Any form works. `.xlsx` and `.csv` are the usual ones | Claude shapes them to fit the service, saves them, and shows them back for you to check. A service holds at most 100 |
| 4. Validate | "Validate it." | The worker answers every challenge, and you see how many passed |
| 5. Prompt-steering | "Run prompt-steering." | The trainer writes a better instruction, round by round. The steering progress view opens and follows the run |
| 6. Try and release | "Try it on this ticket: ..." and then "Release it." | Claude shows the worker's answer. A released service can no longer be changed |

### Three ready-made starts

> **Not tried in the Claude desktop app yet.** The three were built on 2026-12-09 and checked on the server, through the bridge. Where the app shows them is taken from its documentation.

The product also offers three ready-made messages. In the chat box, open the "+" menu and look under the name of the product.

| Start | When to use it |
|---|---|
| Get started | On your first visit. Claude says what the product is, lists the services, and gives the steps |
| Build a new service | For a new service. Type what it should do, or leave that empty and Claude asks. Claude then takes you through the steps, one at a time |
| Continue a service | To go on with a service. Type its full name, or leave that empty and Claude lists the services. Claude says where the service stands and what comes next |

If the app does not show them, ask in your own words: "I am new here. What can I do, and where do I start?"

## When it does not work

| What you see | What to do |
|---|---|
| `curl` in step 2 says "Connection refused" | The forward is not open, or the server is not running. Open the forward again. If it still fails, ask the person who runs the server |
| `ssh` says "Address already in use" | Something on your computer already uses port 8765. Use another local port, such as `-L 8766:localhost:8765`, and put 8766 into the installer's "Forwarded port", or into the address in step 3 |
| Claude does not know the tools | With the installer: check that the extension is switched on and that your name is filled in, and that the forward of step 1 is open. By hand: check the JSON for a missing comma or bracket. Then quit the app completely and start it again |
| Claude shows every tool twice | Both ways of step 3 are in place. Remove the `virtual-api-service` entry from `claude_desktop_config.json`, or remove the extension |
| The app's log says `spawn npx ENOENT` | The app cannot find Node.js. Install it, or put the full path of `npx` into `command` |
| A tool answers with "could not be reached" | The forward closed while you worked. Open it again, and ask Claude to try once more |
| A call is refused | That is the product at work, not a fault. The refusal says what is the case, why, and the next step |

## What to know while using it

- Everyone on the team sees and can change every draft. There are no permissions in UAT.
- Your challenges and the worker's answers are sent to the Claude API when you validate in review mode or run prompt-steering. Everything else stays on the internal server.
- A service can also be tested without Claude, through the same forward. Claude can write the command for a service of yours: ask "Write me a cURL command that calls this service." You run it in your own terminal, because Claude cannot reach the server from where it runs code.

```bash
curl -s http://localhost:8765/services/<service-name> -H "Content-Type: application/json" -d '<the request as JSON>'
```
