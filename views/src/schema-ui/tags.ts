import { type Field, type Schema, propertiesOf, requiredNamesOf, same, whatCounts } from "./fields.ts";

export type Tag = "New" | "Edited" | "Added";

function differsFromSaved(name: string, proposed: Schema, saved: Schema): boolean {
  const before = propertiesOf(saved)[name];
  if (before === undefined) return true;
  if (!same(propertiesOf(proposed)[name], before)) return true;
  return requiredNamesOf(proposed).includes(name) !== requiredNamesOf(saved).includes(name);
}

export function tagOf(field: Field, proposedFields: Field[], proposed: Schema, saved: Schema | null): Tag | null {
  if (field.origin === null) return "Added";
  const before = proposedFields.find((other) => other.origin === field.origin);
  if (before === undefined || !same(whatCounts(field), whatCounts(before))) return "Edited";
  if (saved !== null && differsFromSaved(field.origin, proposed, saved)) return "New";
  return null;
}
