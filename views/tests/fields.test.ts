import assert from "node:assert/strict";
import { test } from "node:test";

import { type Schema, countFields, fieldsOf, inThisOrder, newField, schemaOf } from "../src/schema-ui/fields.ts";

const REQUEST: Schema = {
  type: "object",
  properties: {
    subject: { type: "string", description: "The ticket's subject line" },
    body: { type: "string", description: "The full text of the ticket" },
  },
  required: ["subject", "body"],
  additionalProperties: false,
};

const RESPONSE: Schema = {
  type: "object",
  properties: {
    category: { type: "string", enum: ["billing", "technical", "account", "other"], description: "What the ticket is about" },
    priority: { type: "string", enum: ["low", "medium", "high"], description: "How urgent the ticket is" },
    needs_human: { type: "boolean", description: "Whether a human agent needs to take over" },
  },
  required: ["category", "priority", "needs_human"],
  additionalProperties: false,
};

const EVERY_TYPE: Schema = {
  type: "object",
  properties: {
    a_text: { type: "string" },
    a_whole_number: { type: "integer" },
    a_decimal_number: { type: "number" },
    a_yes_or_no: { type: "boolean" },
    a_choice: { type: "string", enum: ["one", "two"] },
    a_multiple_choice: { type: "array", items: { type: "string", enum: ["one", "two"] }, uniqueItems: true },
    a_list: { type: "array", items: { type: "string" } },
  },
};

const BEYOND_THE_EDITOR: Schema = {
  type: "object",
  title: "An invoice",
  required: ["total", "not_a_field"],
  properties: {
    total: { type: "number", minimum: 0 },
    stars: { type: "integer", minimum: 1, maximum: 5, description: "From 1 to 5" },
    supplier: { type: "object", properties: { name: { type: "string" } }, required: ["name"] },
    lines: { type: "array", items: { type: "object", properties: { amount: { type: "number" } } } },
    code: { type: "string", pattern: "^[A-Z]{3}$" },
    empty_note: { type: "string", description: "" },
    anything: {},
  },
};

test("a schema becomes one field for each property, in the same order", () => {
  const fields = fieldsOf(RESPONSE, "response");
  assert.deepEqual(fields.map((field) => field.name), ["category", "priority", "needs_human"]);
  assert.deepEqual(fields.map((field) => field.type), ["Choice", "Choice", "Yes/No"]);
  assert.deepEqual(fields[0].choices, ["billing", "technical", "account", "other"]);
  assert.equal(fields[2].description, "Whether a human agent needs to take over");
  assert.ok(fields.every((field) => field.required));
});

test("each of the seven types is read from its own shape", () => {
  const fields = fieldsOf(EVERY_TYPE, "request");
  assert.deepEqual(
    fields.map((field) => field.type),
    ["Text", "Whole number", "Decimal number", "Yes/No", "Choice", "Multiple choice", "List"],
  );
  assert.deepEqual(fields[5].choices, ["one", "two"]);
});

test("a list of allowed texts that may name a value twice is not a Multiple choice field", () => {
  const schema: Schema = {
    type: "object",
    properties: {
      may_repeat: { type: "array", items: { type: "string", enum: ["one", "two"] } },
      says_false: { type: "array", items: { type: "string", enum: ["one", "two"] }, uniqueItems: false },
      has_a_limit: { type: "array", items: { type: "string", enum: ["one", "two"] }, uniqueItems: true, maxItems: 1 },
    },
  };
  assert.deepEqual(fieldsOf(schema, "response").map((field) => field.type), [null, null, null]);
});

test("a field with no entry under required is optional", () => {
  assert.ok(fieldsOf(EVERY_TYPE, "request").every((field) => !field.required));
});

test("what the editor cannot express has no type", () => {
  const fields = fieldsOf(BEYOND_THE_EDITOR, "response");
  const types = Object.fromEntries(fields.map((field) => [field.name, field.type]));
  assert.deepEqual(types, {
    total: null,
    stars: null,
    supplier: null,
    lines: null,
    code: null,
    empty_note: "Text",
    anything: null,
  });
});

for (const schema of [REQUEST, RESPONSE, EVERY_TYPE, BEYOND_THE_EDITOR, { type: "object" }]) {
  test(`fields that nobody touched give back the schema itself: ${Object.keys(schema.properties ?? {}).join(", ")}`, () => {
    assert.equal(schemaOf(fieldsOf(schema, "request"), schema, "request"), schema);
  });
}

test("a renamed field keeps its place, its shape and its place under required", () => {
  const fields = fieldsOf(RESPONSE, "response");
  fields[2] = { ...fields[2], name: "needs_agent" };
  const schema = schemaOf(fields, RESPONSE, "response");
  assert.deepEqual(Object.keys(schema.properties as Schema), ["category", "priority", "needs_agent"]);
  assert.deepEqual(schema.required, ["category", "priority", "needs_agent"]);
  assert.deepEqual((schema.properties as Schema).needs_agent, RESPONSE.properties!["needs_human" as never]);
  assert.deepEqual(Object.keys(schema), ["type", "properties", "required", "additionalProperties"]);
});

test("an added field goes last, and under required when it is required", () => {
  const fields = [...fieldsOf(REQUEST, "request"), { ...newField("added-1"), name: "language", description: "The customer's language" }];
  const schema = schemaOf(fields, REQUEST, "request");
  assert.deepEqual((schema.properties as Schema).language, { type: "string", description: "The customer's language" });
  assert.deepEqual(schema.required, ["subject", "body", "language"]);
});

test("a field with no name is left out of the schema", () => {
  const fields = [...fieldsOf(REQUEST, "request"), newField("added-1")];
  assert.deepEqual(schemaOf(fields, REQUEST, "request"), REQUEST);
});

test("a removed field leaves the properties and the required names", () => {
  const fields = fieldsOf(REQUEST, "request").slice(1);
  const schema = schemaOf(fields, REQUEST, "request");
  assert.deepEqual(Object.keys(schema.properties as Schema), ["body"]);
  assert.deepEqual(schema.required, ["body"]);
});

test("a changed type gives the field the shape of the new type", () => {
  const fields = fieldsOf(RESPONSE, "response");
  fields[2] = { ...fields[2], type: "Choice", choices: ["yes", "no"] };
  const schema = schemaOf(fields, RESPONSE, "response");
  assert.deepEqual((schema.properties as Schema).needs_human, {
    type: "string",
    enum: ["yes", "no"],
    description: "Whether a human agent needs to take over",
  });
});

test("a field changed to Multiple choice is a list of its choices that takes no value twice", () => {
  const fields = fieldsOf(RESPONSE, "response");
  fields[0] = { ...fields[0], type: "Multiple choice" };
  const schema = schemaOf(fields, RESPONSE, "response");
  assert.deepEqual((schema.properties as Schema).category, {
    type: "array",
    items: { type: "string", enum: ["billing", "technical", "account", "other"] },
    uniqueItems: true,
    description: "What the ticket is about",
  });
  assert.deepEqual(fieldsOf(schema, "response")[0].type, "Multiple choice");
  assert.deepEqual(fieldsOf(schema, "response")[0].choices, ["billing", "technical", "account", "other"]);
});

test("a Multiple choice field that nobody touched keeps its schema as it was", () => {
  assert.equal(schemaOf(fieldsOf(EVERY_TYPE, "request"), EVERY_TYPE, "request"), EVERY_TYPE);
});

test("a field made optional leaves the required names", () => {
  const fields = fieldsOf(REQUEST, "request");
  fields[0] = { ...fields[0], required: false };
  assert.deepEqual(schemaOf(fields, REQUEST, "request").required, ["body"]);
});

test("a schema with no required names gets them when a field becomes required", () => {
  const fields = fieldsOf(EVERY_TYPE, "request");
  fields[1] = { ...fields[1], required: true };
  const schema = schemaOf(fields, EVERY_TYPE, "request");
  assert.deepEqual(schema.required, ["a_whole_number"]);
  assert.deepEqual(Object.keys(schema), ["type", "properties", "required"]);
});

test("what the editor cannot express is kept as it was, also beside an edit", () => {
  const fields = fieldsOf(BEYOND_THE_EDITOR, "response");
  fields[5] = { ...fields[5], description: "A note" };
  const schema = schemaOf(fields, BEYOND_THE_EDITOR, "response");
  const before = BEYOND_THE_EDITOR.properties as Schema;
  const after = schema.properties as Schema;
  for (const name of ["total", "stars", "supplier", "lines", "code", "anything"]) {
    assert.equal(after[name], before[name]);
  }
  assert.deepEqual(after.empty_note, { type: "string", description: "A note" });
  assert.equal(schema.title, "An invoice");
  assert.deepEqual(schema.required, ["total", "not_a_field"]);
});

test("the fields of a schema are counted by its properties", () => {
  assert.equal(countFields(REQUEST), 2);
  assert.equal(countFields({ type: "object" }), 0);
});

test("a schema whose fields came sorted by name is put back in the order of the list", () => {
  const sorted: Schema = {
    properties: { category: { type: "string" }, needs_human: { type: "boolean" }, priority: { type: "string" } },
    required: ["category"],
    type: "object",
  };
  const ordered = inThisOrder(sorted, ["category", "priority", "needs_human"]);
  assert.deepEqual(Object.keys(ordered.properties as Schema), ["category", "priority", "needs_human"]);
  assert.deepEqual(fieldsOf(ordered, "response").map((field) => field.name), ["category", "priority", "needs_human"]);
  assert.deepEqual(Object.keys(ordered), ["properties", "required", "type"]);
});

test("a field the list leaves out comes last, a name that is no field is ignored, and no list changes nothing", () => {
  const schema: Schema = { type: "object", properties: { a: {}, b: {}, c: {} } };
  assert.deepEqual(Object.keys(inThisOrder(schema, ["c", "x"]).properties as Schema), ["c", "a", "b"]);
  assert.equal(inThisOrder(schema, undefined), schema);
  assert.deepEqual(inThisOrder({ type: "object" }, ["a"]), { type: "object" });
});
