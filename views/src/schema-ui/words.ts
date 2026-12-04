import type { Side } from "./fields.ts";

export const NEW_SERVICE = "New service";
export const CHANGE_TO_A_DRAFT = "Change to an existing draft";

export const NOT_SAVED_YET = "Not saved yet";
export const SAVING = "Saving…";
export const SAVED = "Saved";
export const REPLACED = "Replaced";

export const JSON_PREVIEW = "JSON preview";
export const READ_ONLY = "Read-only";

export const SECTION: Record<Side, { title: string; about: string }> = {
  request: { title: "Request", about: "What the service receives" },
  response: { title: "Response", about: "What the service returns" },
};

export const REQUIRED = "Required";
export const OPTIONAL = "Optional";
export const NEW_FIELD = "New field";
export const ADD_FIELD = "Add field";

export const NAME = "Name";
export const DESCRIPTION = "Description";
export const TYPE = "Type";
export const CHOICES = "Choices";
export const FIELD_NAME = "Field name";
export const WHAT_THIS_FIELD_HOLDS = "What this field holds";
export const TYPE_A_CHOICE = "Type a choice";
export const ADD = "Add";
export const REMOVE_FIELD = "Remove field";
export const FOR_ANYTHING_ELSE = "For anything else, such as a limit like “1 to 5”, ask Claude in the chat.";

export const SAVE_SCHEMA = "Save schema";
export const HINT_EDIT = "Edit fields here, or ask Claude in the chat.";
export const HINT_NAME = "Name the new field to save.";
export const HINT_FIX = "Fix the problem above to save.";
export const HINT_JSON = "Switch off the JSON preview to edit fields, or ask Claude in the chat.";

export const NOT_SAVED = "Not saved";
export const THE_REVIEW_STANDARD_IS_KEPT =
  "The validation report and the steering report will be removed too. The review standard is kept.";
export const A_NEWER_PROPOSAL_IS_BELOW = "A newer proposal is below. This one can no longer be saved.";

export const NOT_REACHED = "The server could not be reached. Nothing was saved. Press Save schema to try again.";
export const NOT_PROPOSED = "Not proposed";
export const ASK_CLAUDE_TO_CHANGE_IT = "Ask Claude in the chat to change this field.";

function counted(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? "" : "s"}`;
}

export function savingWillClear(challenges: number): string {
  return `Saving will clear this service's ${counted(challenges, "challenge")}`;
}

export function writtenForTheOldRequest(challenges: number): string {
  const start = challenges === 1 ? "It was" : "They were";
  return `${start} written for the old request. ${THE_REVIEW_STANDARD_IS_KEPT}`;
}

export function clearThem(challenges: number): string {
  return `Clear the ${counted(challenges, "challenge")} and both reports`;
}

export function savedLine(status: string, requestFields: number, responseFields: number): string {
  const word = status.charAt(0).toUpperCase() + status.slice(1);
  return `${word} · Request ${counted(requestFields, "field")} · Response ${counted(responseFields, "field")}`;
}

export function iSaved(name: string): string {
  return `I saved the schema of ${name}.`;
}
