import { type Field, type Schema, fieldsOf, newField } from "../src/schema-ui/fields.ts";
import type { Proposal, Proposed, ProposalState, SavedSpec } from "../src/schema-ui/host.ts";
import type { Refused } from "../src/shared/refusal.ts";

export type Step = { click: string } | { type: string; into: string } | { leave: string };
export type SaveAnswer = "saves" | "refuses" | "never answers" | "cannot be reached";

export type DevState = {
  id: string;
  title: string;
  drawn: boolean;
  heights: Record<number, number>;
  answer: Proposed | Refused | null;
  proposalState: ProposalState;
  keptEdits: { request: Field[]; response: Field[] } | null;
  save: SaveAnswer;
  steps: Step[];
  howTo: string;
};

const TRIAGE_REQUEST: Schema = {
  type: "object",
  properties: {
    subject: { type: "string", description: "The ticket's subject line" },
    body: { type: "string", description: "The full text of the ticket" },
  },
  required: ["subject", "body"],
  additionalProperties: false,
};

const TRIAGE_REQUEST_WITH_LANGUAGE: Schema = {
  type: "object",
  properties: {
    subject: { type: "string", description: "The ticket's subject line" },
    body: { type: "string", description: "The full text of the ticket" },
    language: { type: "string", description: "The customer's language" },
  },
  required: ["subject", "body", "language"],
  additionalProperties: false,
};

const TRIAGE_RESPONSE: Schema = {
  type: "object",
  properties: {
    category: { type: "string", enum: ["billing", "technical", "account", "other"], description: "What the ticket is about" },
    priority: { type: "string", enum: ["low", "medium", "high"], description: "How urgent the ticket is" },
    needs_human: { type: "boolean", description: "Whether a human agent needs to take over" },
  },
  required: ["category", "priority", "needs_human"],
  additionalProperties: false,
};

const TOPICS_RESPONSE: Schema = {
  type: "object",
  properties: {
    topics: {
      type: "array",
      items: { type: "string", enum: ["billing", "technical", "account", "shipping"] },
      uniqueItems: true,
      description: "Every topic the ticket is about",
    },
    needs_human: { type: "boolean", description: "Whether a human agent needs to take over" },
  },
  required: ["topics", "needs_human"],
  additionalProperties: false,
};

const INVOICE_REQUEST: Schema = {
  type: "object",
  properties: {
    text: { type: "string", description: "The full text of the invoice" },
    filename: { type: "string", description: "The file name, if known" },
  },
  required: ["text"],
  additionalProperties: false,
};

const INVOICE_RESPONSE: Schema = {
  type: "object",
  properties: {
    vendor: { type: "string", description: "Who sent the invoice" },
    invoice_number: { type: "string", description: "The number printed on the invoice" },
    invoice_date: { type: "string", description: "The date of the invoice" },
    currency: { type: "string", enum: ["THB", "USD", "EUR"], description: "The currency of the amounts" },
    subtotal: { type: "number", description: "The amount before tax" },
    tax: { type: "number", description: "The tax, if the invoice shows it" },
    total: { type: "number", description: "The amount to pay" },
    line_items: { type: "array", items: { type: "string" }, description: "One line for each item" },
  },
  required: ["vendor", "invoice_number", "invoice_date", "currency", "subtotal", "total", "line_items"],
  additionalProperties: false,
};

const BEYOND_THE_EDITOR_RESPONSE: Schema = {
  type: "object",
  properties: {
    vendor: { type: "string", description: "Who sent the invoice" },
    stars: { type: "integer", minimum: 1, maximum: 5, description: "How sure the service is, from 1 to 5" },
    supplier: {
      type: "object",
      properties: { name: { type: "string" }, tax_id: { type: "string" } },
      required: ["name"],
      description: "The supplier's details",
    },
    line_items: {
      type: "array",
      items: { type: "object", properties: { what: { type: "string" }, amount: { type: "number" } } },
      description: "One group for each line",
    },
  },
  required: ["vendor", "stars"],
  additionalProperties: false,
};

const TRIAGE: Proposal = {
  id: 7,
  service_name: "ticket-triage@helpdesk.3.0",
  description:
    "Classifies an incoming helpdesk ticket by category and priority, and flags whether a human agent needs to take over.",
  request_schema: TRIAGE_REQUEST,
  response_schema: TRIAGE_RESPONSE,
  state: "open",
  unsaved_edits: null,
};

const INVOICE: Proposal = {
  id: 9,
  service_name: "invoice-extract@finance.2.0",
  description: "Extracts the vendor, invoice number, dates, currency and amounts from the text of an invoice.",
  request_schema: INVOICE_REQUEST,
  response_schema: INVOICE_RESPONSE,
  state: "open",
  unsaved_edits: null,
};

const TRIAGE_AS_SAVED: SavedSpec = {
  name: TRIAGE.service_name,
  status: "drafted",
  description: TRIAGE.description,
  request_schema: TRIAGE_REQUEST,
  response_schema: TRIAGE_RESPONSE,
};

const NEW_SERVICE: Proposed = { proposal: TRIAGE, saved_spec: null, challenges: 0 };
const CHANGE: Proposed = {
  proposal: { ...TRIAGE, request_schema: TRIAGE_REQUEST_WITH_LANGUAGE },
  saved_spec: TRIAGE_AS_SAVED,
  challenges: 0,
};
const MANY_FIELDS: Proposed = { proposal: INVOICE, saved_spec: null, challenges: 0 };
const TOPICS: Proposed = {
  proposal: {
    ...TRIAGE,
    id: 13,
    service_name: "ticket-topics@helpdesk.1.0",
    description: "Names every topic an incoming helpdesk ticket is about, and flags whether a human agent needs to take over.",
    response_schema: TOPICS_RESPONSE,
  },
  saved_spec: null,
  challenges: 0,
};

export const NAME_IS_USED: Refused = {
  refused: true,
  check: "status_does_not_allow",
  what: "The name ticket-triage@helpdesk.3.0 is already used by another service.",
  why: "Nothing was saved.",
  next_step: "Ask Claude to propose it under a different name or version.",
};

const WRONG_VERSION: Refused = {
  refused: true,
  check: "name_does_not_fit",
  what: "The name `ticket-triage@helpdesk.v3` was refused.",
  why: "The version, `v3`, does not fit. A version is a whole number, a point and exactly one digit, such as 1.0.",
  next_step: "Use a name such as `ticket-triage@helpdesk.3.0`.",
};

function triageWith(changes: Partial<Field>): { request: Field[]; response: Field[] } {
  const response = fieldsOf(TRIAGE_RESPONSE, "response");
  response[2] = { ...response[2], ...changes };
  return { request: fieldsOf(TRIAGE_REQUEST, "request"), response };
}

const OPEN_PRIORITY: Step = { click: 'button[aria-label="Open priority"]' };
const SWITCH_ON_THE_JSON: Step = { click: 'button[aria-label="JSON preview"]' };
const PRESS_SAVE: Step = { click: "button.save" };
const ADD_UNDER_THE_REQUEST: Step = { click: ".section:nth-of-type(1) .add-field button" };
const ADD_UNDER_THE_RESPONSE: Step = { click: ".section:nth-of-type(2) .add-field button" };

function state(id: string, title: string, changes: Partial<DevState>): DevState {
  return {
    id,
    title,
    drawn: true,
    heights: {},
    answer: NEW_SERVICE,
    proposalState: "open",
    keptEdits: null,
    save: "saves",
    steps: [],
    howTo: "",
    ...changes,
  };
}

export const STATES: DevState[] = [
  state("1", "Loading", { answer: null, heights: { 720: 593 } }),
  state("2", "Proposed, new service", { heights: { 720: 775, 320: 994 } }),
  state("3", "Proposed, change to a draft", { answer: CHANGE, heights: { 720: 838 } }),
  state("4", "Edited in the view", { keptEdits: triageWith({ name: "needs_agent" }), heights: { 720: 777 } }),
  state("5", "A field open", { steps: [OPEN_PRIORITY], howTo: "Open the field priority.", heights: { 720: 1060, 320: 1522 } }),
  state("5b", "A field just added", {
    steps: [ADD_UNDER_THE_REQUEST],
    howTo: "Press Add field under the request.",
    heights: { 720: 1066 },
  }),
  state("6", "JSON preview on, the request", {
    steps: [SWITCH_ON_THE_JSON],
    howTo: "Switch on the JSON preview.",
    heights: { 720: 517, 320: 759 },
  }),
  state("6-response", "JSON preview on, the response", {
    steps: [SWITCH_ON_THE_JSON, { click: ".segment:nth-child(2)" }],
    howTo: "Switch on the JSON preview, then press Response.",
    heights: { 720: 718, 320: 910 },
  }),
  state("7", "Cannot save", { keptEdits: triageWith({ type: "Choice", choices: [] }), heights: { 720: 815 } }),
  state("8", "Saving will clear challenges", { answer: { ...CHANGE, challenges: 5 }, heights: { 720: 979 } }),
  state("9", "Saving", {
    save: "never answers",
    steps: [PRESS_SAVE],
    howTo: "Press Save schema. The server never answers here.",
    heights: { 720: 775 },
  }),
  state("10", "Saved", { steps: [PRESS_SAVE], howTo: "Press Save schema.", heights: { 720: 102 } }),
  state("11", "Save refused", {
    save: "refuses",
    steps: [PRESS_SAVE],
    howTo: "Press Save schema. The server refuses here.",
    heights: { 720: 884 },
  }),
  state("12", "Replaced", { proposalState: "replaced", heights: { 720: 102 } }),
  state("many", "Many fields", { answer: MANY_FIELDS, heights: { 720: 850 } }),
  state("many-open", "Many fields, one field open", {
    answer: MANY_FIELDS,
    steps: [{ click: 'button[aria-label="Open currency"]' }],
    howTo: "Open the field currency.",
    heights: { 720: 1157 },
  }),
  state("no-name", "Not drawn: a field with no name", {
    drawn: false,
    keptEdits: { ...triageWith({}), request: [...fieldsOf(TRIAGE_REQUEST, "request"), newField("added-1")] },
  }),
  state("same-name", "Not drawn: two fields with the same name", {
    drawn: false,
    keptEdits: triageWith({ name: "priority" }),
  }),
  state("added-response", "Not drawn: a new field under the response", {
    drawn: false,
    steps: [ADD_UNDER_THE_RESPONSE],
    howTo: "Press Add field under the response.",
  }),
  state("not-reached", "Not drawn: the server cannot be reached on Save schema", {
    drawn: false,
    save: "cannot be reached",
    steps: [PRESS_SAVE],
    howTo: "Press Save schema. The call fails here.",
  }),
  state("multiple-choice", "Not drawn: a Multiple choice field", { drawn: false, answer: TOPICS }),
  state("multiple-choice-open", "Not drawn: a Multiple choice field, open", {
    drawn: false,
    answer: TOPICS,
    steps: [{ click: 'button[aria-label="Open topics"]' }],
    howTo: "Open the field topics.",
  }),
  state("multiple-choice-json", "Not drawn: a Multiple choice field in the JSON preview", {
    drawn: false,
    answer: TOPICS,
    steps: [SWITCH_ON_THE_JSON, { click: ".segment:nth-child(2)" }],
    howTo: "Switch on the JSON preview, then press Response.",
  }),
  state("beyond", "Not drawn, and open: fields the editor cannot express", {
    drawn: false,
    answer: { proposal: { ...INVOICE, id: 11, response_schema: BEYOND_THE_EDITOR_RESPONSE }, saved_spec: null, challenges: 0 },
  }),
  state("not-proposed", "Not drawn, and open: write-spec itself is refused", { drawn: false, answer: WRONG_VERSION }),
];
