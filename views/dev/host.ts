import { AppBridge, PostMessageTransport } from "@modelcontextprotocol/ext-apps/app-bridge";

import { type Schema, countFields } from "../src/schema-ui/fields.ts";
import "./host.css";
import { NAME_IS_USED, STATES, type SaveAnswer } from "./states.ts";
import { STEERING_STATES } from "./steering_states.ts";
import { DARK, LIGHT } from "./tokens.ts";

declare const VIEWS_HTML: Record<string, string>;
declare const FONT_CSS: string;

type Answer = { content: { type: "text"; text: string }[]; structuredContent: Record<string, unknown>; isError: boolean };

const VIEWS = { "schema-ui": "Schema UI", "steering-progress": "Steering progress" };

const asked = new URLSearchParams(location.search);
const view = asked.get("view") === "steering-progress" ? "steering-progress" : "schema-ui";
const states = view === "schema-ui" ? STATES : STEERING_STATES;
const state = states.find((one) => one.id === asked.get("state")) ?? states[1];
const schemaState = STATES.find((one) => one === state);
const steeringState = STEERING_STATES.find((one) => one === state);
const width = Number(asked.get("width") ?? 720);
const theme = asked.get("theme") === "dark" ? "dark" : "light";
const save = (asked.get("save") as SaveAnswer | null) ?? schemaState?.save ?? "saves";
const variables = theme === "dark" ? DARK : LIGHT;

let proposalState = schemaState?.proposalState ?? "open";
let keptEdits: unknown = schemaState?.keptEdits ?? null;
let polls = 0;

function element<Kind extends HTMLElement>(id: string): Kind {
  return document.getElementById(id) as Kind;
}

function link(changes: Record<string, string>): string {
  const next = new URLSearchParams({ view, state: state.id, width: String(width), theme, ...changes });
  return `?${next}`;
}

function links(id: string, choices: string[], chosen: string, key: string, words: (choice: string) => string = (choice) => choice): void {
  element(id).innerHTML = choices
    .map((one) => `<a href="${link({ [key]: one })}"${one === chosen ? ' aria-current="page"' : ""}>${words(one)}</a>`)
    .join("");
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

function syncProposal(carried: Record<string, unknown>): Answer {
  if (carried.unsaved_edits != null && proposalState === "open") keptEdits = carried.unsaved_edits;
  const kind = carried.unsaved_edits == null ? "asks for the state" : "keeps the unsaved edits";
  log("calls", `sync-proposal ${kind}: ${proposalState}`, true);
  return answer({ proposal_id: carried.proposal_id, state: proposalState, unsaved_edits: keptEdits });
}

async function saveSchema(carried: Record<string, unknown>): Promise<Answer> {
  log("calls", `save-schema, clear_challenges ${carried.clear_challenges}: the server ${save}`, true);
  log("sent", JSON.stringify({ request_schema: carried.request_schema, response_schema: carried.response_schema }, null, 2));
  if (save === "never answers") return new Promise(() => undefined);
  await pause(700);
  if (save === "cannot be reached") throw new Error("The server could not be reached");
  if (save === "refuses") return answer(NAME_IS_USED, true);
  proposalState = "saved";
  const proposed = schemaState?.answer;
  return answer({
    name: proposed && "proposal" in proposed ? proposed.proposal.service_name : "",
    status: "drafted",
    request_fields: countFields(carried.request_schema as Schema),
    response_fields: countFields(carried.response_schema as Schema),
    challenges_cleared: carried.clear_challenges === true,
  });
}

function pollSteering(): Answer {
  const answers = steeringState?.polls ?? [];
  const polled = answers[Math.min(polls, answers.length - 1)];
  polls += 1;
  const what = polled.state === "replaced" ? `replaced, ${polled.replaced_because}` : `${polled.state}, ${polled.now.phase}`;
  log("calls", `poll-steering ${polls}: ${what}`, true);
  return answer(polled);
}

async function pretendServer(tool: string, carried: Record<string, unknown>): Promise<Answer> {
  if (tool === "sync-proposal") return syncProposal(carried);
  if (tool === "save-schema") return saveSchema(carried);
  return pollSteering();
}

function drawThePage(): void {
  document.documentElement.dataset.theme = theme;
  for (const [name, value] of Object.entries(variables)) document.documentElement.style.setProperty(name, value);
  const fonts = document.createElement("style");
  fonts.textContent = FONT_CSS;
  document.head.append(fonts);
  if (asked.has("plain")) document.body.classList.add("plain");
  document.body.classList.add(view);

  links("views", Object.keys(VIEWS), view, "view", (one) => VIEWS[one as keyof typeof VIEWS]);
  element("states").innerHTML = states
    .map((one) => {
      const here = one.id === state.id ? ' aria-current="page"' : "";
      return `<a href="${link({ state: one.id })}"${here}>${one.drawn ? `${one.id} · ` : ""}${one.title}</a>`;
    })
    .join("");
  links("widths", ["720", "560", "480", "320"], String(width), "width", (one) => `${one} px`);
  links("themes", ["light", "dark"], theme, "theme");
  links("saves", ["saves", "refuses", "never answers", "cannot be reached"], save, "save");
  element("how-to").textContent = state.howTo || "Nothing to do: the view opens in this state.";
  element("mockup-height").textContent = state.heights[width] ? `${state.heights[width]} px in the mockup` : "not drawn at this width";
  element("card").style.width = `${width}px`;
  element<HTMLIFrameElement>("frame").title = VIEWS[view];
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
  };
  bridge.oninitialized = () => {
    document.body.dataset.ready = "yes";
    if (state.answer === null) return;
    bridge.sendToolInput({ arguments: {} });
    bridge.sendToolResult(answer(state.answer, "refused" in state.answer));
  };
  bridge.oncalltool = async (params) => pretendServer(params.name, params.arguments ?? {});
  bridge.onupdatemodelcontext = async (params) => {
    log("told", textOf(params.content));
    return {};
  };
  bridge.onmessage = async (params) => {
    log("posted", textOf(params.content));
    return {};
  };

  await bridge.connect(new PostMessageTransport(frame.contentWindow!, frame.contentWindow!));
  frame.srcdoc = VIEWS_HTML[view];
}

drawThePage();
await hostTheView();
