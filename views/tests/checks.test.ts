import assert from "node:assert/strict";
import { test } from "node:test";

import { NO_NAME, isStillBeingNamed, noChoices, problemOf } from "../src/schema-ui/checks.ts";
import { type Field, newField } from "../src/schema-ui/fields.ts";

function field(name: string, changes: Partial<Field> = {}): Field {
  return { ...newField(name || "nameless"), origin: name || null, name, ...changes };
}

test("a field with a name and a type has no problem", () => {
  const fields = [field("subject"), field("body")];
  assert.equal(problemOf(fields[0], fields, "request"), null);
});

test("a field with no name has a problem", () => {
  const fields = [field("subject"), field("  ")];
  assert.equal(problemOf(fields[1], fields, "request"), NO_NAME);
  assert.equal(NO_NAME, "A field needs a name. Type one, or remove the field.");
});

test("two fields with the same name both have a problem, and it names the list", () => {
  const fields = [field("category"), field("priority"), field("priority ", { id: "other" })];
  const sentence = "Another response field is already named priority. Use a different name.";
  assert.equal(problemOf(fields[1], fields, "response"), sentence);
  assert.equal(problemOf(fields[2], fields, "response"), sentence);
  assert.equal(problemOf(fields[0], fields, "response"), null);
  assert.equal(problemOf(fields[1], fields, "request"), "Another request field is already named priority. Use a different name.");
});

test("a Choice field with no choices has a problem", () => {
  const fields = [field("needs_human", { type: "Choice" })];
  assert.equal(problemOf(fields[0], fields, "response"), noChoices("Choice"));
  assert.equal(noChoices("Choice"), "A Choice field needs at least one choice. Open the field to add one, or pick another type.");
});

test("a Multiple choice field with no choices has the same problem, under its own name", () => {
  const fields = [field("topics", { type: "Multiple choice" })];
  assert.equal(
    problemOf(fields[0], fields, "response"),
    "A Multiple choice field needs at least one choice. Open the field to add one, or pick another type.",
  );
});

test("a Multiple choice field with a choice has no problem", () => {
  const fields = [field("topics", { type: "Multiple choice", choices: ["billing"] })];
  assert.equal(problemOf(fields[0], fields, "response"), null);
});

test("a Choice field with a choice has no problem", () => {
  const fields = [field("priority", { type: "Choice", choices: ["low"] })];
  assert.equal(problemOf(fields[0], fields, "response"), null);
});

test("a field that was just added is still being named until its name box is left", () => {
  const added = newField("added-1");
  assert.ok(isStillBeingNamed(added, []));
  assert.ok(!isStillBeingNamed(added, ["added-1"]));
  assert.ok(!isStillBeingNamed({ ...added, name: "language" }, []));
  assert.ok(!isStillBeingNamed(field("subject", { name: "" }), []));
});
