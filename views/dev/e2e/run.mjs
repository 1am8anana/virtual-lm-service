import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "../../..");
const DATABASE = join(ROOT, "data/service-builder.db");
const CHALLENGES = join(ROOT, "virtual-api-service-build-kit/sample-data/challenges.csv");
const SHOTS = join(ROOT, "views/shots");
const BROWSER = "http://127.0.0.1:9223";
const HOST_PAGE = "http://localhost:8080/";
const SERVER = "http://localhost:8765/mcp";
const TEAMMATE = "e2e-tester";
const VIEW_IS_DRAWN = ".schema-ui, .steering-progress, .one-line, .notice";

const RUN = "e2e-run@checks.1.0";
const EDITED = "e2e-edit@checks.1.0";
const QUICK = "e2e-quick@checks.1.0";
const SORTED = "e2e-sorted@checks.1.0";
const STOPPED = "e2e-stopped@checks.1.0";
const EVERY_SERVICE = [RUN, EDITED, QUICK, SORTED, STOPPED];
const only = process.argv.slice(2);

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

const DESCRIPTION = "Classifies an incoming helpdesk ticket by category and priority, and flags whether a human agent needs to take over.";

function inOrder(request, response) {
  return {
    request_schema: request,
    response_schema: response,
    request_order: Object.keys(request.properties),
    response_order: Object.keys(response.properties),
  };
}

function sortedByName(value) {
  if (Array.isArray(value) || value === null || typeof value !== "object") return value;
  return Object.fromEntries(Object.keys(value).sort().map((key) => [key, sortedByName(value[key])]));
}

function pause(milliseconds) {
  return new Promise((done) => setTimeout(done, milliseconds));
}

async function until(check, seconds, what) {
  const end = Date.now() + seconds * 1000;
  while (Date.now() < end) {
    const found = await check().catch(() => null);
    if (found) return found;
    await pause(250);
  }
  throw new Error(`waited ${seconds} s for: ${what}`);
}

function inTheDatabase(sql, ...values) {
  const database = new DatabaseSync(DATABASE, { readOnly: true });
  const rows = database.prepare(sql).all(...values);
  database.close();
  return rows;
}

function theChallenges() {
  const script = [
    "import csv, json, sys",
    "rows = csv.DictReader(open(sys.argv[1]))",
    "print(json.dumps([{'input': {'subject': r['subject'], 'body': r['body']}, 'expected_output': {'category': r['expected_category'], 'priority': r['expected_priority'], 'needs_human': r['expected_needs_human'] == 'true'}} for r in rows]))",
  ].join("\n");
  return JSON.parse(execFileSync("python3", ["-I", "-c", script, CHALLENGES], { encoding: "utf8" }));
}

class Bridge {
  constructor() {
    this.asked = new Map();
    this.next = 0;
    this.rest = "";
    this.process = spawn("npx", ["-y", "mcp-remote@0.17.4", SERVER, "--header", "X-Teammate:${VAS_TEAMMATE}"], {
      env: { ...process.env, VAS_TEAMMATE: TEAMMATE },
      stdio: ["pipe", "pipe", "ignore"],
    });
    this.process.stdout.on("data", (chunk) => this.read(chunk.toString()));
  }

  read(text) {
    const lines = (this.rest + text).split("\n");
    this.rest = lines.pop();
    for (const line of lines) {
      let message;
      try {
        message = JSON.parse(line);
      } catch {
        continue;
      }
      this.asked.get(message.id)?.(message.result ?? message);
      this.asked.delete(message.id);
    }
  }

  ask(method, params) {
    this.next += 1;
    this.process.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id: this.next, method, params })}\n`);
    return new Promise((answer) => this.asked.set(this.next, answer));
  }

  async start() {
    await this.ask("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "e2e", version: "1" } });
    this.process.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })}\n`);
  }

  async call(name, carried) {
    const result = await this.ask("tools/call", { name, arguments: carried });
    return { refused: result.isError === true, data: result.structuredContent, words: result.content?.[0]?.text ?? "" };
  }

  stop() {
    this.process.kill();
  }
}

class Host {
  constructor(page) {
    this.page = page;
    this.known = new Set();
    this.heard = [];
    this.faults = [];
    page.on("console", (message) => this.listen(message));
    page.on("pageerror", (error) => this.faults.push(`page error: ${error.message}`));
  }

  async listen(message) {
    const parts = await Promise.all(message.args().map((part) => part.jsonValue().catch(() => null)));
    const at = parts.findIndex((part) => typeof part === "string" && part.includes("from MCP App"));
    if (at >= 0) this.heard.push({ what: parts[at], text: (parts[at + 1]?.content ?? []).map((block) => block.text).join("\n") });
    if (message.type() === "error") this.faults.push(`console error: ${message.text().slice(0, 300)}`);
  }

  messages() {
    return this.heard.filter((one) => one.what.startsWith("Message")).map((one) => one.text);
  }

  notes() {
    return this.heard.filter((one) => one.what.startsWith("Model context")).map((one) => one.text);
  }

  async views() {
    const found = [];
    for (const frame of this.page.frames()) {
      const isAView = await frame.evaluate(() => document.getElementById("view") !== null).catch(() => false);
      if (isAView) found.push(frame);
    }
    return found;
  }

  async call(tool, input) {
    await this.page.select('select[class*="toolSelect"]', tool);
    await this.page.$eval(
      'textarea[class*="toolInput"]',
      (box, text) => {
        Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set.call(box, text);
        box.dispatchEvent(new Event("input", { bubbles: true }));
      },
      JSON.stringify(input),
    );
    await this.page.click('button[type="submit"]');
  }

  async open(tool, input) {
    await this.call(tool, input);
    const view = await until(async () => (await this.views()).find((frame) => !this.known.has(frame)), 20, `a view for ${tool}`);
    this.known.add(view);
    await view.waitForSelector(VIEW_IS_DRAWN, { timeout: 20000 });
    return new View(view, this.page);
  }

  async shot(name) {
    await this.page.screenshot({ path: join(SHOTS, `e2e-${name}.png`), fullPage: true });
  }
}

class View {
  constructor(frame, page) {
    this.frame = frame;
    this.page = page;
  }

  words(selector) {
    return this.frame.$$eval(selector, (found) => found.map((one) => one.textContent.trim()));
  }

  async word(selector) {
    return (await this.words(selector)).join(" | ");
  }

  async settle() {
    const box = await this.frame.frameElement();
    let before = -1;
    await until(
      async () => {
        const shown = (await box.boundingBox()).height;
        const needed = await this.frame.evaluate(() => document.documentElement.scrollHeight);
        const still = shown === before && shown >= needed - 1;
        before = shown;
        return still;
      },
      10,
      "the host to finish resizing the view",
    );
  }

  async click(selector) {
    await this.settle();
    await this.frame.click(selector);
  }

  async type(selector, text) {
    await this.frame.$eval(selector, (box) => box.select());
    await this.frame.type(selector, text);
  }

  cannotSave() {
    return this.frame.$eval("button.save", (button) => button.disabled);
  }

  size() {
    return this.frame.evaluate(() => ({ width: window.innerWidth, height: document.documentElement.scrollHeight }));
  }

  style(selector, property) {
    return this.frame.$eval(selector, (one, name) => getComputedStyle(one)[name], property);
  }

  async shot(name) {
    await this.settle();
    const box = await this.frame.parentFrame().frameElement();
    await box.screenshot({ path: join(SHOTS, `e2e-${name}.png`) });
  }
}

const results = [];

async function check(title, steps) {
  if (only.length > 0 && !only.some((word) => title.includes(word))) return;
  const began = Date.now();
  try {
    await steps();
    results.push(`✔ ${title} (${Math.round((Date.now() - began) / 1000)} s)`);
  } catch (error) {
    results.push(`✖ ${title}\n    ${String(error.message).split("\n").slice(0, 6).join("\n    ")}`);
  }
  console.log(results[results.length - 1]);
}

async function follow(view, name, seconds) {
  const seen = [];
  const began = Date.now();
  let last = "";
  while (Date.now() - began < seconds * 1000) {
    const now = await view.frame.evaluate(() => {
      const text = (selector) => document.querySelector(selector)?.textContent.trim() ?? "";
      const legend = [...document.querySelectorAll(".legend-item")].map((one) => one.textContent.trim()).join(" | ");
      return {
        badge: text(".badge"),
        heading: text(".progress h2") || text(".notice-title") || text(".replaced-notice"),
        line: text(".progress p"),
        results: text(".results-sentence") || legend,
        ended: document.querySelector(".explain") !== null,
      };
    });
    const line = `${now.badge} | ${now.heading} | ${now.line} | ${now.results}`;
    if (line !== last) {
      seen.push({ after: Math.round((Date.now() - began) / 1000), ...now });
      console.log(`    ${name} +${String(seen[seen.length - 1].after).padStart(3)} s  ${line}`);
      last = line;
    }
    if (now.ended) return seen;
    await pause(1000);
  }
  throw new Error(`${name} had not ended after ${seconds} s`);
}

mkdirSync(SHOTS, { recursive: true });
const bridge = new Bridge();
await bridge.start();
for (const name of EVERY_SERVICE) await bridge.call("service-transition", { name, action: "delete" });

const browser = await puppeteer.connect({ browserURL: BROWSER, defaultViewport: null });
const page = await browser.newPage();
await page.goto(HOST_PAGE);
await page.waitForSelector('select[class*="toolSelect"] option[value="write-spec"]', { timeout: 20000 });
const host = new Host(page);
const state = {};

await check("the reference host lists the tools for Claude and hides the three that only a view may call", async () => {
  const tools = await page.$$eval('select[class*="toolSelect"] option', (options) => options.map((option) => option.value));
  assert.equal(tools.length, 16);
  assert.ok(tools.includes("stop-steering"));
  for (const hidden of ["save-schema", "sync-proposal", "poll-steering"]) assert.ok(!tools.includes(hidden));
});

await check("write-spec opens the schema UI with the proposal, in the order it was written", async () => {
  const view = await host.open("write-spec", { name: EDITED, description: DESCRIPTION, ...inOrder(REQUEST, RESPONSE) });
  state.first = view;
  await until(async () => (await view.words(".schema-ui")).length === 1, 15, "the proposal in the view");
  assert.equal(await view.word(".kind"), "New service");
  assert.equal(await view.word(".service-name"), EDITED);
  assert.equal(await view.word(".badge"), "Not saved yet");
  assert.deepEqual(await view.words(".field-name"), ["subject", "body", "category", "priority", "needs_human"]);
  assert.deepEqual(await view.words(".chip"), ["billing", "technical", "account", "other", "low", "medium", "high"]);
  assert.equal(await view.word(".hint"), "Edit fields here, or ask Claude in the chat.");
  assert.ok(!(await view.cannotSave()));
  assert.deepEqual(await view.words(".tag"), []);
  state.firstSize = await view.size();
  await view.shot("schema-ui-proposed");
});

await check("the view wears the host's colours and font", async () => {
  const view = state.first;
  const dressed = {
    font: await view.style("body", "fontFamily"),
    text: await view.style("body", "color"),
    ground: await view.style("body", "backgroundColor"),
    button: await view.style("button.save", "backgroundColor"),
    badge: await view.style(".badge", "backgroundColor"),
    line: await view.style(".json-row", "borderTopColor"),
  };
  state.dressed = dressed;
  assert.notEqual(dressed.font, "");
  for (const colour of [dressed.ground, dressed.button, dressed.badge]) assert.notEqual(colour, "rgba(0, 0, 0, 0)");
  assert.notEqual(dressed.button, dressed.ground);
});

await check("typing in the view is kept on the server and told to the host for Claude", async () => {
  const view = state.first;
  await view.click('button[aria-label="Open needs_human"]');
  await view.type(".name-box", "needs_agent");
  await view.click('button[aria-label="Close needs_agent"]');
  assert.deepEqual(await view.words(".tag"), ["Edited"]);
  const proposal = inTheDatabase("SELECT id FROM proposal WHERE service_name = ? ORDER BY id DESC LIMIT 1", EDITED)[0].id;
  state.firstProposal = proposal;
  await until(
    async () => (inTheDatabase("SELECT unsaved_edits FROM proposal WHERE id = ?", proposal)[0].unsaved_edits ?? "").includes("needs_agent"),
    10,
    "the edit in the server's database",
  );
  await until(async () => host.notes().some((note) => note.includes("needs_agent") && note.includes("not saved")), 10, "the note for Claude");
  assert.equal(inTheDatabase("SELECT COUNT(*) AS services FROM service WHERE name = ?", EDITED)[0].services, 0);
});

await check("a second write-spec opens a second view, and the first turns to Replaced while it stays alive", async () => {
  const request = { ...REQUEST, properties: { ...REQUEST.properties, language: { type: "string", description: "The customer's language" } } };
  const response = {
    ...RESPONSE,
    properties: { category: RESPONSE.properties.category, priority: RESPONSE.properties.priority, needs_agent: RESPONSE.properties.needs_human },
    required: ["category", "priority", "needs_agent"],
  };
  const second = await host.open("write-spec", { name: EDITED, description: DESCRIPTION, ...inOrder(request, response) });
  state.second = second;
  await until(async () => (await second.words(".schema-ui")).length === 1, 15, "the second proposal in its view");
  assert.deepEqual(await second.words(".field-name"), ["subject", "body", "language", "category", "priority", "needs_agent"]);
  assert.deepEqual(await second.words(".tag"), []);
  await until(async () => (await state.first.word(".one-line .badge")) === "Replaced", 10, "the first view to say Replaced");
  assert.equal(await state.first.word(".one-line-rest"), "A newer proposal is below. This one can no longer be saved.");
  assert.equal(inTheDatabase("SELECT state FROM proposal WHERE id = ?", state.firstProposal)[0].state, "replaced");
  await host.shot("schema-ui-two-views");
});

await check("the view stops a save for a Choice with no choices, and for a field with no name", async () => {
  const view = state.second;
  await view.click('button[aria-label="Open language"]');
  await view.click(".option:nth-child(5)");
  assert.deepEqual(await view.words(".problem"), ["A Choice field needs at least one choice. Open the field to add one, or pick another type."]);
  assert.equal(await view.word(".hint"), "Fix the problem above to save.");
  assert.ok(await view.cannotSave());
  await view.frame.type(".choice-box", "en");
  await view.click(".add-a-choice .small-button");
  await view.frame.type(".choice-box", "th");
  await view.page.keyboard.press("Enter");
  assert.deepEqual(await view.words(".choice"), ["en", "th"]);
  assert.deepEqual(await view.words(".problem"), []);
  await view.shot("schema-ui-field-open");
  state.openSize = await view.size();
  await view.click('button[aria-label="Close language"]');
  await view.click(".section:nth-of-type(2) .add-field button");
  assert.equal(await view.word(".hint"), "Name the new field to save.");
  assert.ok(await view.cannotSave());
  await view.click(".required-and-remove .small-button");
  assert.ok(!(await view.cannotSave()));
});

await check("the JSON preview shows what the view holds", async () => {
  const view = state.second;
  await view.click('button[aria-label="JSON preview"]');
  const json = await view.word(".code");
  assert.match(json, /"language": \{/);
  assert.match(json, /"enum": \["en", "th"\]/);
  assert.deepEqual(await view.words(".field"), []);
  await view.click('button[aria-label="JSON preview"]');
  assert.equal((await view.words(".field")).length, 6);
});

await check("Save schema saves through the server, posts a line in the user's name and tells Claude", async () => {
  const view = state.second;
  await view.click("button.save");
  await until(async () => (await view.word(".one-line .badge")) === "Saved", 15, "the Saved line");
  assert.equal(await view.word(".one-line-name"), EDITED);
  assert.equal(await view.word(".one-line-rest"), "Drafted · Request 3 fields · Response 3 fields");
  const service = inTheDatabase("SELECT status, created_by, request_schema FROM service WHERE name = ?", EDITED)[0];
  assert.equal(service.status, "drafted");
  assert.equal(service.created_by, TEAMMATE);
  assert.deepEqual(JSON.parse(service.request_schema).properties.language, { type: "string", enum: ["en", "th"], description: "The customer's language" });
  await until(async () => host.messages().includes(`I saved the schema of ${EDITED}.`), 10, "the posted line");
  assert.ok(host.notes().some((note) => note.includes(`The spec of ${EDITED} is saved`)));
  state.savedSize = await view.size();
  await view.shot("schema-ui-saved");
});

await check("a proposal whose schemas came sorted by name is shown and saved in the order of its lists", async () => {
  const view = await host.open("write-spec", {
    name: SORTED,
    description: DESCRIPTION,
    request_schema: sortedByName(REQUEST),
    response_schema: sortedByName(RESPONSE),
    request_order: ["subject", "body"],
    response_order: ["category", "priority", "needs_human"],
  });
  await until(async () => (await view.words(".schema-ui")).length === 1, 15, "the proposal");
  assert.deepEqual(await view.words(".field-name"), ["subject", "body", "category", "priority", "needs_human"]);
  await view.click('button[aria-label="Open priority"]');
  await view.type(".panel .box:not(.name-box)", "How soon it needs an answer");
  await view.click('button[aria-label="Close priority"]');
  await view.click("button.save");
  await until(async () => (await view.word(".one-line .badge")) === "Saved", 15, "the Saved line");
  const saved = inTheDatabase("SELECT request_schema, response_schema FROM service WHERE name = ?", SORTED)[0];
  assert.deepEqual(Object.keys(JSON.parse(saved.request_schema).properties), ["subject", "body"]);
  assert.deepEqual(Object.keys(JSON.parse(saved.response_schema).properties), ["category", "priority", "needs_human"]);
  assert.equal(JSON.parse(saved.response_schema).properties.priority.description, "How soon it needs an answer");
});

await check("a refused write-spec is shown as a refusal, with the server's reason", async () => {
  const view = await host.open("write-spec", { name: "e2e-edit@checks.v2", ...inOrder(REQUEST, RESPONSE) });
  state.refused = view;
  assert.equal(await view.word(".notice-title"), "Not proposed");
  assert.match(await view.word(".notice-text p:last-child"), /The version, `v2`, does not fit/);
  await view.shot("schema-ui-not-proposed");
});

await check("a run on a draft that already passes ends with nothing to do, and calls no trainer", async () => {
  const request = { type: "object", properties: { text: { type: "string", description: "Any text" } }, required: ["text"] };
  const response = { type: "object", properties: { answer: { type: "string", enum: ["ok"], description: "Always ok" } }, required: ["answer"] };
  const spec = await host.open("write-spec", { name: QUICK, description: "Answers ok to anything.", ...inOrder(request, response) });
  await until(async () => (await spec.words(".schema-ui")).length === 1, 15, "the proposal");
  await spec.click("button.save");
  await until(async () => (await spec.word(".one-line .badge")) === "Saved", 15, "the Saved line");
  const rows = ["one", "two"].map((text) => ({ input: { text }, expected_output: { answer: "ok" } }));
  assert.ok(!(await bridge.call("write-instruction", { name: QUICK, instruction: "Answer ok." })).refused);
  assert.ok(!(await bridge.call("import-challenges", { name: QUICK, rows })).refused);
  const view = await host.open("steering", { name: QUICK, pass_criteria: "exact_match", round_limit: 2 });
  const seen = await follow(view, "quick", 300);
  assert.equal(seen[seen.length - 1].badge, "Nothing to do");
  assert.equal(await view.word(".notice-title"), "The current instruction already passes all 2 challenges");
  assert.equal(await view.word(".results-sentence"), "Baseline: 2 of 2. No rounds were run.");
  assert.equal(await view.word(".hint"), "To see the current instruction, ask Claude in the chat.");
  await view.shot("steering-nothing-to-do");
});

await check("a run that is stopped ends at once, and its view shows Stopped", async () => {
  const request = { type: "object", properties: { text: { type: "string", description: "Any text" } }, required: ["text"] };
  const response = { type: "object", properties: { answer: { type: "string", enum: ["ok", "no"], description: "ok or no" } }, required: ["answer"] };
  const spec = await host.open("write-spec", { name: STOPPED, description: "Answers ok to anything.", ...inOrder(request, response) });
  await until(async () => (await spec.words(".schema-ui")).length === 1, 15, "the proposal");
  await spec.click("button.save");
  await until(async () => (await spec.word(".one-line .badge")) === "Saved", 15, "the Saved line");
  const rows = ["one", "two"].map((text) => ({ input: { text }, expected_output: { answer: "ok" } }));
  assert.ok(!(await bridge.call("write-instruction", { name: STOPPED, instruction: "Always answer no." })).refused);
  assert.ok(!(await bridge.call("import-challenges", { name: STOPPED, rows })).refused);
  const view = await host.open("steering", { name: STOPPED, pass_criteria: "exact_match", round_limit: 3 });
  await until(async () => (await view.word(".progress h2")).startsWith("Round 1"), 120, "round 1 to begin");
  const stopped = await bridge.call("stop-steering", { name: STOPPED });
  assert.ok(!stopped.refused, stopped.words);
  assert.equal(stopped.data.state, "ended");
  assert.equal(stopped.data.ending, "stopped");
  assert.equal(stopped.data.kept_round, null);
  await until(async () => (await view.word(".badge")) === "Stopped", 20, "the Stopped badge");
  assert.equal(await view.word(".notice-title"), "Stopped in round 1. Nothing was changed");
  assert.equal(await view.word(".results-sentence"), "Baseline: 0 of 2. It did not change the draft.");
  assert.equal((await bridge.call("read-instruction", { name: STOPPED })).data.instruction, "Always answer no.");
  assert.equal(inTheDatabase("SELECT COUNT(*) AS rows FROM validation WHERE state = 'running'")[0].rows, 0);
  const again = await bridge.call("stop-steering", { name: STOPPED });
  assert.equal(again.data.ending, "stopped");
  await until(async () => host.notes().some((note) => note.includes(`run on ${STOPPED} has ended: Stopped`)), 10, "the note about the stop");
  await view.shot("steering-stopped");
});

await check("a draft for the run is proposed and saved through the view", async () => {
  const view = await host.open("write-spec", { name: RUN, description: DESCRIPTION, ...inOrder(REQUEST, RESPONSE) });
  await until(async () => (await view.words(".schema-ui")).length === 1, 15, "the proposal");
  await view.click("button.save");
  await until(async () => (await view.word(".one-line .badge")) === "Saved", 15, "the Saved line");
  assert.equal(await view.word(".one-line-rest"), "Drafted · Request 2 fields · Response 3 fields");
  const instruction = await bridge.call("write-instruction", { name: RUN, instruction: "Classify the support ticket." });
  assert.ok(!instruction.refused, instruction.words);
  const imported = await bridge.call("import-challenges", { name: RUN, rows: theChallenges() });
  assert.ok(!imported.refused, imported.words);
  assert.equal(inTheDatabase("SELECT COUNT(*) AS rows FROM challenge WHERE service_name = ?", RUN)[0].rows, 5);
});

await check("a real steering run is followed by its view to the end", async () => {
  const view = await host.open("steering", { name: RUN, pass_criteria: "exact_match", round_limit: 3 });
  state.run = view;
  assert.equal(await view.word(".service-name"), RUN);
  assert.equal(await view.word(".description"), "Pass criteria: exact match · Round limit 3 · 5 challenges");
  let shotInARound = false;
  const watching = follow(view, "run", 900);
  const shooting = (async () => {
    await until(async () => (await view.word(".progress h2")).startsWith("Round"), 600, "a round to begin").catch(() => null);
    await view.shot("steering-in-a-round").catch(() => null);
    shotInARound = true;
  })();
  state.seen = await watching;
  await shooting.catch(() => null);
  assert.ok(shotInARound);
  const phases = state.seen.map((one) => one.heading);
  assert.ok(phases.includes("Before round 1"), `phases: ${phases.join(", ")}`);
  assert.ok(phases.some((phase) => phase.startsWith("Round 1 of 3")), `phases: ${phases.join(", ")}`);
  await view.shot("steering-ended");
  await host.shot("steering-host-page");
});

await check("the ended view agrees with the steering report that Claude reads", async () => {
  const view = state.run;
  const report = (await bridge.call("read-steering-report", { name: RUN })).data;
  state.report = report;
  assert.equal(report.state, "ended");
  const badges = {
    all_passed: "All passed",
    round_limit_reached: "Round limit reached",
    no_improvement: "No improvement",
    nothing_to_do: "Nothing to do",
    stopped: "Stopped",
    failed: "Failed",
  };
  assert.equal(await view.word(".badge"), badges[report.ending]);
  const legend = await view.word(".legend-item");
  if (report.kept_round !== null) {
    const kept = report.rounds.find((round) => round.number === report.kept_round);
    assert.match(legend, new RegExp(`Kept: round ${report.kept_round}, ${kept.passed} of 5`));
  }
  if (report.baseline && report.ending !== "failed" && report.ending !== "nothing_to_do" && report.ending !== "no_improvement") {
    assert.match(legend, new RegExp(`Baseline: ${report.baseline.passed} of 5`));
  }
  const points = await view.frame.$$eval(".point", (found) => found.length);
  const finished = report.rounds.filter((round) => round.passed !== null).length;
  if (report.ending !== "failed" && report.ending !== "nothing_to_do") assert.equal(points, finished);
  await until(async () => host.notes().some((note) => note.includes(`run on ${RUN} has ended`)), 10, "the note about the ending");
});

await check("Explain this result posts the question in the user's name", async () => {
  await state.run.click(".explain");
  await until(async () => host.messages().includes(`Explain this result of prompt-steering on ${RUN}.`), 10, "the posted question");
});

await check("a change to a draft with challenges needs the tick before it can be saved, and clears them", async () => {
  const request = { ...REQUEST, properties: { ...REQUEST.properties, language: { type: "string", description: "The customer's language" } } };
  const view = await host.open("write-spec", { name: RUN, ...inOrder(request, RESPONSE) });
  await until(async () => (await view.words(".schema-ui")).length === 1, 15, "the proposal");
  assert.equal(await view.word(".kind"), "Change to an existing draft");
  assert.deepEqual(await view.words(".tag"), ["New"]);
  assert.equal(await view.word(".notice-title"), "Saving will clear this service's 5 challenges");
  assert.ok(await view.cannotSave());
  await view.shot("schema-ui-clear-challenges");
  await view.click(".agree input");
  assert.ok(!(await view.cannotSave()));
  await view.click("button.save");
  await until(async () => (await view.word(".one-line .badge")) === "Saved", 15, "the Saved line");
  assert.equal(inTheDatabase("SELECT COUNT(*) AS rows FROM challenge WHERE service_name = ?", RUN)[0].rows, 0);
  assert.equal(inTheDatabase("SELECT COUNT(*) AS runs FROM steering_run WHERE service_name = ?", RUN)[0].runs, 0);
  assert.ok(host.notes().some((note) => note.includes("were cleared")));
});

await check("the view follows the host when the theme changes", async () => {
  const view = state.second;
  const before = await view.style("body", "backgroundColor");
  await page.click('button[class*="themeToggle"]');
  await until(async () => (await view.style("body", "backgroundColor")) !== before, 5, "the view's colours to change");
  await host.shot("dark-host-page");
  await page.click('button[class*="themeToggle"]');
});

await check("in a narrow host the view takes its narrow form", async () => {
  const narrowPage = await browser.newPage();
  await narrowPage.setViewport({ width: 400, height: 900, deviceScaleFactor: 2 });
  await narrowPage.goto(HOST_PAGE);
  await narrowPage.waitForSelector('select[class*="toolSelect"] option[value="write-spec"]', { timeout: 20000 });
  const narrowHost = new Host(narrowPage);
  const view = await narrowHost.open("write-spec", { name: "e2e-narrow@checks.1.0", description: DESCRIPTION, ...inOrder(REQUEST, RESPONSE) });
  await until(async () => (await view.words(".schema-ui")).length === 1, 15, "the proposal");
  state.narrowSize = await view.size();
  assert.ok(state.narrowSize.width < 560, `the view is ${state.narrowSize.width} px wide`);
  assert.equal(await view.style(".footer", "flexDirection"), "column");
  assert.equal(await view.style(".field", "flexWrap"), "wrap");
  await view.click('button[aria-label="Open priority"]');
  assert.equal(await view.style(".line", "flexDirection"), "column");
  await view.shot("schema-ui-narrow");
  assert.deepEqual(narrowHost.faults, []);
  await narrowPage.close();
});

await check("nothing went wrong in the page or in a view", async () => {
  assert.deepEqual(host.faults, []);
});

for (const name of EVERY_SERVICE) await bridge.call("service-transition", { name, action: "delete" });
bridge.stop();
await browser.disconnect();

console.log("\nwhat the views measured in the reference host:");
console.log(JSON.stringify({ proposed: state.firstSize, fieldOpen: state.openSize, saved: state.savedSize, narrow: state.narrowSize, dressed: state.dressed }, null, 1));
if (state.report) {
  const { ending, baseline, rounds, kept_round: keptRound } = state.report;
  console.log("the run:", JSON.stringify({ ending, baseline, rounds: rounds.map((round) => round.passed), keptRound }));
}
console.log(`\n${results.filter((line) => line.startsWith("✔")).length} of ${results.length} checks passed`);
process.exit(results.some((line) => line.startsWith("✖")) ? 1 : 0);
