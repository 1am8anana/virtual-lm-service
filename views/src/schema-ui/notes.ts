import type { Schema } from "./fields.ts";
import type { Saved } from "./host.ts";

const TAKES_THE_PLACE = "This note takes the place of every earlier note from this view.";

function bothSchemas(request: Schema, response: Schema): string {
  return `Request schema:\n${JSON.stringify(request, null, 2)}\n\nResponse schema:\n${JSON.stringify(response, null, 2)}`;
}

export function aboutUnsavedEdits(name: string, request: Schema, response: Schema): string {
  return [
    `The user has edited the proposal for ${name} in the schema UI. The edits are not saved. ${TAKES_THE_PLACE}`,
    `The request and the response as they stand in the view now:\n\n${bothSchemas(request, response)}`,
    "If you call write-spec for this service again, start from these two schemas, so that the user's edits are kept, and say what you kept.",
  ].join("\n\n");
}

export function aboutNoUnsavedEdits(name: string): string {
  return `The user has no unsaved edits in the schema UI for ${name}. The view shows the proposal as you wrote it. ${TAKES_THE_PLACE}`;
}

export function aboutTheSave(saved: Saved, request: Schema, response: Schema): string {
  const cleared = saved.challenges_cleared
    ? " Its challenges, its validation report and its steering report were cleared, with the user's agreement. The review standard is kept."
    : "";
  return [
    `The user pressed Save schema. The spec of ${saved.name} is saved, and the service is ${saved.status}.${cleared} ${TAKES_THE_PLACE}`,
    `What was saved:\n\n${bothSchemas(request, response)}`,
  ].join("\n\n");
}

export function aboutTheRefusal(name: string, reason: string): string {
  return `The user pressed Save schema for ${name}, and the server refused. Nothing was saved. The reason: ${reason}`;
}
