import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { readFileSync, rmSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import { getMcpConfigForManifest } from "@anthropic-ai/mcpb";

const here = fileURLToPath(new URL(".", import.meta.url));
const installer = `${here}virtual-api-service.mcpb`;
const unpacked = `${here}build/unpacked`;
const database = `${here}../data/service-builder.db`;
const mcpb = `${here}node_modules/.bin/mcpb`;

const TEAMMATE = "Installer Check";
const SERVICE = "installer-check@checks.1.0";
const REQUEST = { type: "object", properties: { text: { type: "string" } }, required: ["text"] };
const RESPONSE = { type: "object", properties: { language: { type: "string" } }, required: ["language"] };

function commandOfTheApp(manifest, userConfig) {
  return getMcpConfigForManifest({ manifest, extensionPath: unpacked, systemDirs: {}, userConfig, pathSeparator: "/" });
}

class Bridge {
  constructor(config) {
    const command = config.command === "node" ? process.execPath : config.command;
    this.asked = new Map();
    this.next = 0;
    this.rest = "";
    this.process = spawn(command, config.args, { env: { ...process.env, ...config.env }, stdio: ["pipe", "pipe", "ignore"] });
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
    const started = await this.ask("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "installer-check", version: "1" } });
    this.process.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })}\n`);
    return started;
  }

  async call(name, carried) {
    const result = await this.ask("tools/call", { name, arguments: carried });
    return { refused: result.isError === true, data: result.structuredContent };
  }

  stop() {
    this.process.kill();
  }
}

function creatorOf(name) {
  const db = new DatabaseSync(database, { readOnly: true });
  const rows = db.prepare("SELECT created_by FROM service WHERE name = ?").all(name);
  db.close();
  return rows.map((row) => row.created_by);
}

const checks = [];

async function check(title, steps) {
  try {
    await steps();
    checks.push(true);
    console.log(`✔ ${title}`);
  } catch (error) {
    checks.push(false);
    console.log(`✖ ${title}\n    ${String(error.message).split("\n").slice(0, 6).join("\n    ")}`);
  }
}

rmSync(unpacked, { recursive: true, force: true });
execFileSync(mcpb, ["unpack", installer, unpacked], { stdio: "ignore" });
const manifest = JSON.parse(readFileSync(`${unpacked}/manifest.json`, "utf8"));
let bridge;

await check("the installer unpacks, and the app starts nothing until the teammate's name is given", async () => {
  assert.equal(await commandOfTheApp(manifest, {}), undefined);
});

await check("the app's command points at the forwarded port, 8765 unless the teammate changes it", async () => {
  const usual = await commandOfTheApp(manifest, { teammate: TEAMMATE });
  assert.equal(usual.command, "node");
  assert.equal(usual.args[0], `${unpacked}/node_modules/mcp-remote/dist/proxy.js`);
  assert.equal(usual.args[1], "http://localhost:8765/mcp");
  assert.equal(usual.env.VAS_TEAMMATE, TEAMMATE);
  const other = await commandOfTheApp(manifest, { teammate: TEAMMATE, port: 8766 });
  assert.equal(other.args[1], "http://localhost:8766/mcp");
});

await check("the bridge inside the installer reaches the server and hands on what the server says about itself", async () => {
  bridge = new Bridge(await commandOfTheApp(manifest, { teammate: TEAMMATE }));
  const started = await bridge.start();
  assert.equal(started.serverInfo.name, "virtual-api-service");
  assert.match(started.instructions, /task@project\.version/);
  const listed = await bridge.ask("tools/list", {});
  assert.equal(listed.tools.length, 18);
});

await check("the bridge hands on the three prompts, and the text of one of them", async () => {
  const listed = await bridge.ask("prompts/list", {});
  assert.deepEqual(listed.prompts.map((prompt) => prompt.name), ["get-started", "new-service", "continue-service"]);
  const got = await bridge.ask("prompts/get", { name: "continue-service", arguments: { name: SERVICE } });
  assert.equal(got.messages[0].role, "user");
  assert.ok(got.messages[0].content.text.includes(`Its full name: ${SERVICE}`));
});

await check("a service saved through the installer's bridge is recorded under the teammate's name", async () => {
  await bridge.call("service-transition", { name: SERVICE, action: "delete" });
  const proposed = await bridge.call("write-spec", {
    name: SERVICE,
    description: "Made by the check of the installer.",
    request_schema: REQUEST,
    response_schema: RESPONSE,
    request_order: ["text"],
    response_order: ["language"],
  });
  assert.equal(proposed.refused, false);
  const saved = await bridge.call("save-schema", {
    proposal_id: proposed.data.proposal.id,
    request_schema: REQUEST,
    response_schema: RESPONSE,
    request_order: ["text"],
    response_order: ["language"],
    clear_challenges: false,
  });
  assert.equal(saved.refused, false);
  assert.deepEqual(creatorOf(SERVICE), [TEAMMATE]);
});

await check("the service of the check is deleted again", async () => {
  const deleted = await bridge.call("service-transition", { name: SERVICE, action: "delete" });
  assert.equal(deleted.refused, false);
  assert.deepEqual(creatorOf(SERVICE), []);
});

bridge?.stop();
rmSync(unpacked, { recursive: true, force: true });
console.log(`${checks.filter(Boolean).length} of ${checks.length} checks passed`);
process.exit(checks.every(Boolean) ? 0 : 1);
