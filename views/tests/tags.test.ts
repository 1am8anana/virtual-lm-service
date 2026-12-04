import assert from "node:assert/strict";
import { test } from "node:test";

import { type Schema, fieldsOf, newField } from "../src/schema-ui/fields.ts";
import { tagOf } from "../src/schema-ui/tags.ts";

const SAVED: Schema = {
  type: "object",
  properties: {
    subject: { type: "string", description: "The ticket's subject line" },
    body: { type: "string", description: "The full text of the ticket" },
  },
  required: ["subject", "body"],
};

const PROPOSED: Schema = {
  type: "object",
  properties: {
    subject: { type: "string", description: "The ticket's subject line" },
    body: { type: "string", description: "The whole ticket" },
    language: { type: "string", description: "The customer's language" },
  },
  required: ["subject", "language"],
};

function tags(fields = fieldsOf(PROPOSED, "request"), saved: Schema | null = SAVED) {
  const proposedFields = fieldsOf(PROPOSED, "request");
  return fields.map((field) => tagOf(field, proposedFields, PROPOSED, saved));
}

test("a proposal for a new service has no tags", () => {
  assert.deepEqual(tags(undefined, null), [null, null, null]);
});

test("a proposed field that differs from the saved spec is New", () => {
  assert.deepEqual(tags(), [null, "New", "New"]);
});

test("a field that only changed between required and optional is New", () => {
  const saved = { ...SAVED, properties: PROPOSED.properties, required: ["subject", "body", "language"] };
  assert.deepEqual(tags(undefined, saved), [null, "New", null]);
});

test("a field the user changed in the view is Edited, also when it was New", () => {
  const fields = fieldsOf(PROPOSED, "request");
  fields[0] = { ...fields[0], name: "title" };
  fields[2] = { ...fields[2], required: false };
  assert.deepEqual(tags(fields), ["Edited", "New", "Edited"]);
});

test("a field the user changed back is not Edited any more", () => {
  const fields = fieldsOf(PROPOSED, "request");
  fields[0] = { ...fields[0], type: "Choice", choices: ["a"] };
  assert.deepEqual(tags(fields), ["Edited", "New", "New"]);
  fields[0] = { ...fields[0], type: "Text" };
  assert.deepEqual(tags(fields), [null, "New", "New"]);
});

test("a field the user added in the view is Added", () => {
  const fields = [...fieldsOf(PROPOSED, "request"), newField("added-1")];
  assert.equal(tags(fields)[3], "Added");
});
