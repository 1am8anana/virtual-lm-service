import { type Json, type Schema, isObject } from "./fields.ts";

export const ONE_LINE_FROM = 60;

function label(key: string): string {
  return `${JSON.stringify(key)}: `;
}

function onOneLine(value: Json): string {
  if (Array.isArray(value)) return `[${value.map(onOneLine).join(", ")}]`;
  if (isObject(value)) {
    const parts = Object.entries(value).map(([key, item]) => label(key) + onOneLine(item));
    return parts.length === 0 ? "{}" : `{ ${parts.join(", ")} }`;
  }
  return JSON.stringify(value);
}

function isPlainList(value: Json): boolean {
  return Array.isArray(value) && value.every((item) => !Array.isArray(item) && !isObject(item));
}

function print(value: Json, indent: string, lead: number, room: number, spread: boolean): string {
  const flat = onOneLine(value);
  if (!Array.isArray(value) && !isObject(value)) return flat;
  const fits = room >= ONE_LINE_FROM && indent.length + lead + flat.length + 1 <= room;
  if (flat === "{}" || isPlainList(value) || (fits && !spread)) return flat;
  const inner = `${indent}  `;
  const items = Array.isArray(value)
    ? value.map((item) => inner + print(item, inner, 0, room, false))
    : Object.entries(value).map(([key, item]) => inner + label(key) + print(item, inner, label(key).length, room, false));
  const [open, close] = Array.isArray(value) ? ["[", "]"] : ["{", "}"];
  return [open, items.join(",\n"), indent + close].join("\n");
}

export function jsonText(schema: Schema, room: number): string {
  const items = Object.entries(schema).map(
    ([key, value]) => `  ${label(key)}${print(value, "  ", label(key).length, room, key === "properties")}`,
  );
  return items.length === 0 ? "{}" : ["{", items.join(",\n"), "}"].join("\n");
}
