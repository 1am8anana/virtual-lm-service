import assert from "node:assert/strict";
import { test } from "node:test";

import { jsonText } from "../src/schema-ui/json_text.ts";

const REQUEST = {
  type: "object",
  properties: {
    subject: { type: "string", description: "The ticket's subject line" },
    body: { type: "string", description: "The full text of the ticket" },
  },
  required: ["subject", "body"],
  additionalProperties: false,
};

const RESPONSE = {
  type: "object",
  properties: {
    category: { type: "string", enum: ["billing", "technical", "account", "other"], description: "What the ticket is about" },
    priority: { type: "string", enum: ["low", "medium", "high"], description: "How urgent the ticket is" },
    needs_human: { type: "boolean", description: "Whether a human agent needs to take over" },
  },
  required: ["category", "priority", "needs_human"],
  additionalProperties: false,
};

test("at 720 px a property that fits is printed on one line, as in frame 6 of the mockup", () => {
  assert.equal(
    jsonText(REQUEST, 88),
    [
      "{",
      '  "type": "object",',
      '  "properties": {',
      '    "subject": { "type": "string", "description": "The ticket\'s subject line" },',
      '    "body": { "type": "string", "description": "The full text of the ticket" }',
      "  },",
      '  "required": ["subject", "body"],',
      '  "additionalProperties": false',
      "}",
    ].join("\n"),
  );
});

test("a property that does not fit is printed with each part on its own line, as in the second frame 6", () => {
  assert.equal(
    jsonText(RESPONSE, 88),
    [
      "{",
      '  "type": "object",',
      '  "properties": {',
      '    "category": {',
      '      "type": "string",',
      '      "enum": ["billing", "technical", "account", "other"],',
      '      "description": "What the ticket is about"',
      "    },",
      '    "priority": {',
      '      "type": "string",',
      '      "enum": ["low", "medium", "high"],',
      '      "description": "How urgent the ticket is"',
      "    },",
      '    "needs_human": {',
      '      "type": "boolean",',
      '      "description": "Whether a human agent needs to take over"',
      "    }",
      "  },",
      '  "required": ["category", "priority", "needs_human"],',
      '  "additionalProperties": false',
      "}",
    ].join("\n"),
  );
});

test("at 320 px every property is printed with each part on its own line", () => {
  const text = jsonText({ type: "object", properties: { n: { type: "number" } } }, 33);
  assert.equal(text, ['{', '  "type": "object",', '  "properties": {', '    "n": {', '      "type": "number"', "    }", "  }", "}"].join("\n"));
});

test("a group inside a field is printed too", () => {
  const text = jsonText({ type: "object", properties: { lines: { type: "array", items: { type: "object", properties: {} } } } }, 40);
  assert.ok(text.includes('"items": {\n        "type": "object",\n        "properties": {}\n      }'));
});

test("an empty schema is two brackets", () => {
  assert.equal(jsonText({}, 88), "{}");
});
