export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Schema = { [key: string]: Json };
export type Side = "request" | "response";

export const TYPES = ["Text", "Whole number", "Decimal number", "Yes/No", "Choice", "Multiple choice", "List"] as const;
export type FieldType = (typeof TYPES)[number];
export type TypeWithChoices = "Choice" | "Multiple choice";

export type Field = {
  id: string;
  origin: string | null;
  name: string;
  description: string;
  type: FieldType | null;
  choices: string[];
  required: boolean;
};

const SHAPES: Record<FieldType, Schema> = {
  "Text": { type: "string" },
  "Whole number": { type: "integer" },
  "Decimal number": { type: "number" },
  "Yes/No": { type: "boolean" },
  "Choice": { type: "string" },
  "Multiple choice": { type: "array", items: { type: "string" }, uniqueItems: true },
  "List": { type: "array", items: { type: "string" } },
};

const PLAIN_TYPES: Record<string, FieldType> = {
  string: "Text",
  integer: "Whole number",
  number: "Decimal number",
  boolean: "Yes/No",
};

export function hasChoices(type: FieldType | null): type is TypeWithChoices {
  return type === "Choice" || type === "Multiple choice";
}

export function isObject(value: unknown): value is Schema {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function isListOfText(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}

export function same(a: unknown, b: unknown): boolean {
  if (isObject(a) && isObject(b)) {
    const keys = Object.keys(a);
    return keys.length === Object.keys(b).length && keys.every((key) => key in b && same(a[key], b[key]));
  }
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, index) => same(item, b[index]));
  }
  return a === b;
}

function hasOnly(property: Schema, keys: string[]): boolean {
  return Object.keys(property).every((key) => keys.includes(key));
}

export function readType(property: Json): { type: FieldType; choices: string[] } | null {
  if (!isObject(property)) return null;
  if ("description" in property && typeof property.description !== "string") return null;
  const type = property.type;
  if (hasOnly(property, ["type", "description"]) && typeof type === "string" && Object.hasOwn(PLAIN_TYPES, type)) {
    return { type: PLAIN_TYPES[type], choices: [] };
  }
  if (hasOnly(property, ["type", "enum", "description"]) && type === "string" && isListOfText(property.enum)) {
    return { type: "Choice", choices: property.enum };
  }
  const items = property.items;
  if (
    hasOnly(property, ["type", "items", "uniqueItems", "description"]) &&
    type === "array" &&
    property.uniqueItems === true &&
    isObject(items) &&
    hasOnly(items, ["type", "enum"]) &&
    items.type === "string" &&
    isListOfText(items.enum)
  ) {
    return { type: "Multiple choice", choices: items.enum };
  }
  if (hasOnly(property, ["type", "items", "description"]) && type === "array" && same(property.items, SHAPES.List.items)) {
    return { type: "List", choices: [] };
  }
  return null;
}

export function propertiesOf(schema: Schema): Schema {
  return isObject(schema.properties) ? schema.properties : {};
}

export function inThisOrder(schema: Schema, order: string[] | undefined): Schema {
  if (order === undefined || !isObject(schema.properties)) return schema;
  const properties = schema.properties;
  const first = order.filter((name) => name in properties);
  const rest = Object.keys(properties).filter((name) => !first.includes(name));
  return { ...schema, properties: Object.fromEntries([...first, ...rest].map((name) => [name, properties[name]])) };
}

export function requiredNamesOf(schema: Schema): string[] {
  return isListOfText(schema.required) ? schema.required : [];
}

export function fieldsOf(schema: Schema, side: Side): Field[] {
  const required = requiredNamesOf(schema);
  return Object.entries(propertiesOf(schema)).map(([name, property], index) => {
    const read = readType(property);
    return {
      id: `${side}-${index}`,
      origin: name,
      name,
      description: isObject(property) && typeof property.description === "string" ? property.description : "",
      type: read === null ? null : read.type,
      choices: read === null ? [] : read.choices,
      required: required.includes(name),
    };
  });
}

export function newField(id: string): Field {
  return { id, origin: null, name: "", description: "", type: "Text", choices: [], required: true };
}

export function nameOf(field: Field): string {
  return field.name.trim();
}

export function whatCounts(field: Field): Omit<Field, "id"> {
  return {
    origin: field.origin,
    name: nameOf(field),
    description: field.description.trim(),
    type: field.type,
    choices: hasChoices(field.type) ? field.choices : [],
    required: field.required,
  };
}

export function sameFields(a: Field[], b: Field[]): boolean {
  return same(a.map(whatCounts), b.map(whatCounts));
}

function propertyOf(field: Field, proposed: Schema): Json {
  const before = field.origin === null ? undefined : propertiesOf(proposed)[field.origin];
  if (field.type === null) return before === undefined ? {} : before;
  const property: Schema = { ...SHAPES[field.type] };
  if (field.type === "Choice") property.enum = field.choices;
  if (field.type === "Multiple choice") property.items = { type: "string", enum: field.choices };
  if (field.description.trim() !== "") property.description = field.description.trim();
  return before !== undefined && same(property, before) ? before : property;
}

function requiredOf(fields: Field[], proposed: Schema): string[] {
  const before = requiredNamesOf(proposed);
  const known = Object.keys(propertiesOf(proposed));
  const required = fields.filter((field) => field.required);
  const kept = before.flatMap((name) => {
    if (!known.includes(name)) return [name];
    return required.filter((field) => field.origin === name).map(nameOf);
  });
  const added = required.filter((field) => field.origin === null || !before.includes(field.origin)).map(nameOf);
  return [...kept, ...added];
}

export function schemaOf(fields: Field[], proposed: Schema, side: Side): Schema {
  if (sameFields(fields, fieldsOf(proposed, side))) return proposed;
  const named = fields.filter((field) => nameOf(field) !== "");
  const properties = Object.fromEntries(named.map((field) => [nameOf(field), propertyOf(field, proposed)]));
  const required = requiredOf(named, proposed);
  const schema: Schema = {};
  const start = "properties" in proposed ? proposed : { ...proposed, properties: {} };
  for (const [key, value] of Object.entries(start)) {
    if (key === "required") continue;
    schema[key] = key === "properties" ? properties : value;
    if (key === "properties" && (required.length > 0 || "required" in proposed)) schema.required = required;
  }
  return schema;
}

export function countFields(schema: Schema): number {
  return Object.keys(propertiesOf(schema)).length;
}
