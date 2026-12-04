# The views

The two views of the MCP App, in TypeScript: the schema UI and the steering progress view.

Each view is built into one HTML file that carries its own script, style and icons. The server hands that file to Claude as a UI resource.

## What is here

| Path | What it is |
|---|---|
| `src/schema-ui/` | The schema UI |
| `src/schema-ui/fields.ts` | A JSON Schema as a list of fields, and back. The six field types are listed here, in one place |
| `src/schema-ui/checks.ts` | The three problems that stop a save, with their sentences |
| `src/schema-ui/tags.ts` | Which field carries "New", "Edited" or "Added" |
| `src/schema-ui/json_text.ts` | How the JSON preview is printed |
| `src/schema-ui/words.ts` | Every word the view shows |
| `src/schema-ui/notes.ts` | What the view tells Claude in the background |
| `src/schema-ui/host.ts` | What the view needs from its host: five things |
| `src/schema-ui/claude_host.ts` | Those five things in Claude, through the MCP Apps client |
| `src/schema-ui/settings.ts` | The six-fields threshold, and how often the view asks the server |
| `src/schema-ui/SchemaUi.tsx`, `parts.tsx`, `schema-ui.css` | The view itself |
| `src/steering-progress/` | The steering progress view |
| `src/steering-progress/report.ts` | What a steering report means for the view: which rounds have finished, where a point sits, which rounds the axis labels |
| `src/steering-progress/words.ts` | Every word the view shows, and the sentences it builds from a report |
| `src/steering-progress/Chart.tsx` | The chart, drawn from the report |
| `src/steering-progress/SteeringProgress.tsx`, `steering-progress.css` | The view itself |
| `src/shared/` | What both views use: the connection to Claude, the badge, the icons, the boxes, and the shared styles |
| `assets/` | The icons, as exported from the Figma file |
| `dev/` | The development page, and two scripts that drive it in a browser |
| `tests/` | Tests of the parts that have no screen |

## Commands

Run them here, with Node.js on the path: `export PATH="$PWD/../.tools/node/bin:$PATH"`.

| Command | What it does |
|---|---|
| `npm install` | Installs the packages |
| `npm run build` | Writes the two views, `dist/schema-ui.html` and `dist/steering-progress.html`, and `dist/dev.html`, the development page |
| `npm test` | Runs the tests of the parts that have no screen |
| `npm run check` | Checks the types |
| `npm run walk` | Uses the view like a person would, in a browser, and checks what happens |
| `npm run shots` | Takes a picture of every state of the schema UI into `shots/`, and prints each height beside the mockup's |

## The development page

`dist/dev.html` stands in for Claude. It runs a real view file in a frame, hands it the host's colours and fonts, and answers its calls with a pretend server. Every state of the mockup has a link, for both views, at 720 px and 320 px, light and dark. The page also shows what the view told Claude, what it posted into the chat, and what Save schema sent.

It uses Inter and JetBrains Mono, the fonts of the mockup. The view itself ships no font: it takes the host's.

To look at it from another computer, serve `dist/` on this machine's own address and forward the port over SSH:

```bash
python3 -m http.server 8770 --bind 127.0.0.1 --directory dist
```

```bash
ssh -N -L 8770:localhost:8770 <user>@<internal-server>
```

Then open `http://localhost:8770/dev.html`.

## The browser for `walk` and `shots`

The server has no browser, so the two scripts use one in a container. It reads `dist/` and listens on this machine's own address only. Start it before the scripts, and remove it afterwards.

```bash
docker run -d --rm --name vas-shots -p 127.0.0.1:9223:9222 -v "$PWD/dist:/work/dist:ro" chromedp/headless-shell:stable --force-device-scale-factor=2 --window-size=800,1400
```

```bash
docker rm -f vas-shots
```

`npm run shots` takes every state of the schema UI at 720 px in the light theme. To choose the view, the states, the widths and the themes: `node dev/shots.mjs steering-progress 5,8 320,720 dark`.
