import { App } from "@modelcontextprotocol/ext-apps";

const POLL_EVERY_MS = 2000;

const app = new App(
  { name: "Spike view", version: "0.1.0" },
  { availableDisplayModes: ["inline"] },
);

const pageId = Math.random().toString(16).slice(2, 6);
let viewNumber = 0;
let wordNumber = 0;
let timer: number | undefined;

function clock(): string {
  return new Date().toLocaleTimeString();
}

function show(id: string, value: unknown): void {
  const text = typeof value === "string" ? value : JSON.stringify(value);
  document.getElementById(id)!.textContent = text;
}

function drawRuler(length: number): void {
  const ruler = document.getElementById("ruler")!;
  ruler.style.height = `${length}px`;
  ruler.querySelectorAll(".mark").forEach((mark) => mark.remove());
  for (let y = 100; y <= length; y += 100) {
    const mark = document.createElement("div");
    mark.className = "mark";
    mark.style.top = `${y - 19}px`;
    mark.textContent = `${y} px`;
    ruler.append(mark);
  }
  show("length", `${length} px long, one mark every 100 px`);
  showSizes();
}

function showSizes(): void {
  const page = document.documentElement.scrollHeight;
  show("sizes", `window ${window.innerWidth} x ${window.innerHeight}, page ${page} tall`);
}

function showHost(): void {
  const host = app.getHostContext();
  show("host", {
    theme: host?.theme,
    displayMode: host?.displayMode,
    availableDisplayModes: host?.availableDisplayModes,
    containerDimensions: host?.containerDimensions,
    platform: host?.platform,
    styleVariables: Object.keys(host?.styles?.variables ?? {}).length,
  });
}

async function poll(): Promise<void> {
  try {
    const result = await app.callServerTool({
      name: "spike-tick",
      arguments: { view_number: viewNumber },
    });
    show("tick", result.isError ? `error: ${JSON.stringify(result.content)}` : result.structuredContent);
  } catch (error) {
    show("tick", `failed at ${clock()}: ${error}`);
  }
  showSizes();
}

async function postMessage(): Promise<void> {
  const text = `Spike view ${viewNumber} posted this line. Please answer with the single word: received.`;
  try {
    const result = await app.sendMessage({ role: "user", content: [{ type: "text", text }] });
    show("post-status", result.isError ? `refused at ${clock()}` : `handed over at ${clock()}`);
  } catch (error) {
    show("post-status", `failed at ${clock()}: ${error}`);
  }
}

async function updateContext(): Promise<void> {
  wordNumber += 1;
  const word = `mango-${pageId}-${wordNumber}`;
  const text = `Spike view ${viewNumber} now holds the secret word ${word}. It takes the place of any earlier secret word of this view.`;
  try {
    await app.updateModelContext({ content: [{ type: "text", text }] });
    show("context-status", `told Claude the word ${word} at ${clock()}`);
  } catch (error) {
    show("context-status", `failed at ${clock()}: ${error}`);
  }
}

app.ontoolinput = (params) => {
  show("input", params.arguments ?? {});
};

app.ontoolresult = (result) => {
  const data = result.structuredContent as { view_number?: number } | undefined;
  viewNumber = data?.view_number ?? 0;
  show("result", data ?? result.content);
};

app.onhostcontextchanged = () => {
  showHost();
  showSizes();
};

app.onteardown = async () => {
  window.clearInterval(timer);
  return {};
};

document.getElementById("post")!.addEventListener("click", postMessage);
document.getElementById("context")!.addEventListener("click", updateContext);
document.querySelectorAll<HTMLButtonElement>("button[data-length]").forEach((button) => {
  button.addEventListener("click", () => drawRuler(Number(button.dataset.length)));
});
window.addEventListener("resize", showSizes);

show("page", `id ${pageId}, loaded at ${clock()}`);
drawRuler(2000);

await app.connect();
showHost();
await poll();
timer = window.setInterval(poll, POLL_EVERY_MS);
