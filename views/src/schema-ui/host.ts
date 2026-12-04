import type { Schema } from "./fields.ts";

export type ProposalState = "open" | "saved" | "replaced";

export type Proposal = {
  id: number;
  service_name: string;
  description: string;
  request_schema: Schema;
  response_schema: Schema;
  state: ProposalState;
  unsaved_edits: unknown;
};

export type SavedSpec = {
  name: string;
  status: string;
  description: string;
  request_schema: Schema;
  response_schema: Schema;
};

export type Proposed = {
  proposal: Proposal;
  saved_spec: SavedSpec | null;
  challenges: number;
};

export type Refused = {
  refused: true;
  check: string;
  what: string;
  why: string;
  next_step: string;
};

export type Saved = {
  name: string;
  status: string;
  request_fields: number;
  response_fields: number;
  challenges_cleared: boolean;
};

export type Synced = {
  proposal_id: number;
  state: ProposalState;
  unsaved_edits: unknown;
};

export type Save = {
  proposal_id: number;
  request_schema: Schema;
  response_schema: Schema;
  clear_challenges: boolean;
};

export type Host = {
  whenWriteSpecAnswers(handler: (answer: Proposed | Refused) => void): void;
  saveSchema(save: Save): Promise<Saved | Refused>;
  syncProposal(proposalId: number, unsavedEdits: unknown): Promise<Synced | Refused>;
  tellClaude(note: string): Promise<void>;
  postIntoTheChat(line: string): Promise<void>;
};

export function isRefused(answer: object): answer is Refused {
  return "refused" in answer;
}

export function reasonOf(refused: Refused): string {
  return `${refused.what} ${refused.why} ${refused.next_step}`;
}
