import { AppBridge, PostMessageTransport } from "@modelcontextprotocol/ext-apps/app-bridge";

import { type Schema, countFields } from "../src/schema-ui/fields.ts";
import "./host.css";
import { NAME_IS_USED, STATES, type SaveAnswer } from "./states.ts";
import { DARK, LIGHT } from "./tokens.ts";

declare const VIEW_HTML: string;
declare const FONT_CSS: string;

type Answer = { content: { type: "text"; text: string }[]; structuredContent: Record<string, unknown>; isError: boolean };

const asked = new URLSearchParams(location.search);
const state = STATES.find((one) => one.id === asked.get("state")) ?? STATES[1];
const width = Number(asked.get("width") ?? 720);
const theme = asked.get("theme") === "dark" ? "dark" : "light";
const save = (asked.get("save") as SaveAnswer | null) ?? state.save;
const variables = theme === "dark" ? DARK : LIGHT;

let proposalState = state.proposalState;
let keptEdits: unknown = state.keptEdits;

function element<Kind extends HTMLElement>(id: string): Kind {
  return document.getElementById(id) as Kind;
}

function link(changes: Record<string, string>): string {
  const next = new URLSearchParams({ state: state.id, width: String(width), theme, ...changes });
  return `?${next}`;
}

function textOf(blocks: unknown): string {
  const list = Array.isArray(blocks) ? blocks : [];
  return list.map((block) => (block && typeof block.text === "string" ? block.text : "")).join("\n");
}

function log(id: string, text: string, add = false): void {
  const box = element(id);
  box.textContent = add ? `${box.textContent}${text}\n` : text;
}

function answer(data: object, isError = false): Answer {
  return {
    content: [{ type: "text", text: JSON.stringify(data) }],
    structuredContent: data as Record<string, unknown>,
    isError,
  };
}

function pause(milliseconds: number): Promise<void> {
  return new Promise((done) => setTimeout(done, milliseconds));
}

async function fakeServer(name: string, carried: Record<string, unknown>): Promise<Answer> {
  if (name === "sync-proposal") {
    if (carried.unsaved_edits != null && proposalState === "open") keptEdits = carried.unsaved_edits;
    const kind = carried.unsaved_edits == null ? "asks for the state" : "keeps the unsaved edits";
    log("calls", `sync-proposal ${kind}: ${proposalState}`, true);
    return answer({ proposal_id: carried.proposal_id, state: proposalState, unsaved_edits: keptEdits });
  }
  log("calls", `save-schema, clear_challenges ${carried.clear_challenges}: the server ${save}`, true);
  log("sent", JSON.stringify({ request_schema: carried.request_schema, response_schema: carried.response_schema }, null, 2));
  if (save === "never answers") return new Promise(() => undefined);
  await pause(700);
  if (save === "cannot be reached") throw new Error("The server could not be reached");
  if (save === "refuses") return answer(NAME_IS_USED, true);
  proposalState = "saved";
  return answer({
    name: state.answer && "proposal" in state.answer ? state.answer.proposal.service_name : "",
    status: "drafted",
    request_fields: countFields(carried.request_schema as Schema),
    response_fields: countFields(carried.response_schema as Schema),
    challenges_cleared: carried.clear_challenges === true,
  });
}

function drawThePage(): void {
  document.documentElement.dataset.theme = theme;
  for (const [name, value] of Object.entries(variables)) document.documentElement.style.setProperty(name, value);
  const fonts = document.createElement("style");
  fonts.textContent = FONT_CSS;
  document.head.append(fonts);
  if (asked.has("plain")) document.body.classList.add("plain");

  element("states").innerHTML = STATES.map((one) => {
    const here = one.id === state.id ? ' aria-current="page"' : "";
    const number = one.drawn ? `${one.id} · ` : "";
    return `<a href="${link({ state: one.id })}"${here}>${number}${one.title}</a>`;
  }).join("");
  element("widths").innerHTML = [720, 560, 480, 320]
    .map((one) => `<a href="${link({ width: String(one) })}"${one === width ? ' aria-current="page"' : ""}>${one} px</a>`)
    .join("");
  element("themes").innerHTML = ["light", "dark"]
    .map((one) => `<a href="${link({ theme: one })}"${one === theme ? ' aria-current="page"' : ""}>${one}</a>`)
    .join("");
  element("saves").innerHTML = (["saves", "refuses", "never answers", "cannot be reached"] as SaveAnswer[])
    .map((one) => `<a href="${link({ save: one })}"${one === save ? ' aria-current="page"' : ""}>${one}</a>`)
    .join("");
  element("how-to").textContent = state.howTo || "Nothing to do: the view opens in this state.";
  element("mockup-height").textContent = state.heights[width] ? `${state.heights[width]} px in the mockup` : "not drawn at this width";
  element("card").style.width = `${width}px`;
  element("replace").addEventListener("click", () => {
    proposalState = "replaced";
    log("calls", "A newer proposal now exists. The view finds out at its next sync-proposal.", true);
  });
}

async function hostTheView(): Promise<void> {
  const frame = element<HTMLIFrameElement>("frame");
  const bridge = new AppBridge(
    null,
    { name: "Development host", version: "1.0.0" },
    { serverTools: {}, updateModelContext: { text: {} }, message: { text: {} } },
    {
      hostContext: {
        theme,
        displayMode: "inline",
        availableDisplayModes: ["inline"],
        platform: "desktop",
        containerDimensions: { width, maxHeight: 6000 },
        styles: { variables: variables as never, css: { fonts: FONT_CSS } },
      },
    },
  );

  bridge.onsizechange = ({ height }) => {
    if (height === undefined) return;
    frame.style.height = `${height}px`;
    element("height").textContent = `${Math.round(height + 52)} px now, with the card's header`;
    document.body.dataset.height = String(Math.round(height + 52));
  };
  bridge.oninitialized = () => {
    document.body.dataset.ready = "yes";
    if (state.answer === null) return;
    bridge.sendToolInput({ arguments: {} });
    bridge.sendToolResult(answer(state.answer, "refused" in state.answer));
  };
  bridge.oncalltool = async (params) => fakeServer(params.name, params.arguments ?? {});
  bridge.onupdatemodelcontext = async (params) => {
    log("told", textOf(params.content));
    return {};
  };
  bridge.onmessage = async (params) => {
    log("posted", textOf(params.content));
    return {};
  };

  await bridge.connect(new PostMessageTransport(frame.contentWindow!, frame.contentWindow!));
  frame.srcdoc = VIEW_HTML;
}

drawThePage();
await hostTheView();
