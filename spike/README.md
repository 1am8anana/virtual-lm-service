# Stage 0: the spike

A hello-world MCP App that answers the nine questions of `implementation-brief.md` section 5 before anything is built on them. It is not part of the product.

## What is in it

| File | What it is |
|---|---|
| `server.py` | The spike server. Three tools, one view, and `GET /health`. It listens on `127.0.0.1:8080` |
| `view/` | The spike view, in TypeScript. `npm run build` bundles it into one HTML file, `view/dist/view.html` |
| `check_claude_api.py` | One call to the Claude API with the reviewer's response format |
| `reviewer-response.schema.json` | A copy of the kit's schema, for that call |

| Tool | Who calls it | What it does |
|---|---|---|
| `spike-open-view` | Claude | Opens the view and hands it a number |
| `spike-tick` | Only the view | Counts the view's polls |
| `spike-wait` | Claude | Waits the given number of seconds, then answers |

## Run it on the server

From the top of the repository. Python is in `.venv`, and Node.js is in `.tools/node`. Both folders are ignored by git.

```bash
(cd spike/view && PATH="$PWD/../../.tools/node/bin:$PATH" npm install && PATH="$PWD/../../.tools/node/bin:$PATH" npm run build)
```

```bash
tmux new-session -d -s vas-spike ".venv/bin/python spike/server.py"
```

The server writes what it sees to `spike/spike.log`. To stop it:

```bash
tmux kill-session -t vas-spike
```

## Connect the Claude desktop app

On the teammate's computer, keep a port-forward open:

```bash
ssh -N -L 8080:localhost:8080 <user>@<internal-server>
```

Then add the bridge to `claude_desktop_config.json` and restart the app:

```json
{
  "mcpServers": {
    "virtual-api-service-spike": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.17.4", "http://localhost:8080/mcp", "--header", "X-Teammate:${VAS_TEAMMATE}"],
      "env": { "VAS_TEAMMATE": "<your-name>" }
    }
  }
}
```

## The Claude API check

Run it in a terminal on the server, in a shell that has the key. `read -s` takes the key without showing it or writing it anywhere.

```bash
read -s ANTHROPIC_API_KEY && export ANTHROPIC_API_KEY && .venv/bin/python spike/check_claude_api.py
```
