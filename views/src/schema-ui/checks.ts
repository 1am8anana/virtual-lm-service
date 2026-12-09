import { type Field, type Side, type TypeWithChoices, hasChoices, nameOf } from "./fields.ts";

export const NO_NAME = "A field needs a name. Type one, or remove the field.";
export function noChoices(type: TypeWithChoices): string {
  return `A ${type} field needs at least one choice. Open the field to add one, or pick another type.`;
}

export function sameName(side: Side, name: string): string {
  return `Another ${side} field is already named ${name}. Use a different name.`;
}

export function problemOf(field: Field, fields: Field[], side: Side): string | null {
  const name = nameOf(field);
  if (name === "") return NO_NAME;
  if (fields.some((other) => other !== field && nameOf(other) === name)) return sameName(side, name);
  if (hasChoices(field.type) && field.choices.length === 0) return noChoices(field.type);
  return null;
}

export function isStillBeingNamed(field: Field, nameBoxesLeft: string[]): boolean {
  return field.origin === null && nameOf(field) === "" && !nameBoxesLeft.includes(field.id);
}
