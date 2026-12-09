import assert from "node:assert/strict";
import puppeteer from "puppeteer-core";

const BROWSER = "http://127.0.0.1:9223";
const PAGE = "file:///work/dist/dev.html";

const browser = await puppeteer.connect({ browserURL: BROWSER, defaultViewport: null });

function pause(milliseconds) {
  return new Promise((done) => setTimeout(done, milliseconds));
}

async function open(query) {
  const page = await browser.newPage();
  await page.goto(`${PAGE}?${query}`);
  await page.waitForSelector('body[data-ready="yes"]');
  const frame = await (await page.$("#frame")).contentFrame();
  await frame.waitForSelector(".schema-ui, .steering-progress, .one-line, .notice, .skeleton");
  return {
    page,
    frame,
    words: (selector) => frame.$$eval(selector, (found) => found.map((one) => one.textContent.trim())),
    cannotSave: () => frame.$eval("button.save", (button) => button.disabled),
    log: (id) => page.$eval(`#${id}`, (box) => box.textContent),
  };
}

async function walk(title, query, steps) {
  const view = await open(query);
  await steps(view);
  await view.page.close();
  console.log(`✔ ${title}`);
}

await walk("a field is added, named, typed and saved", "state=2", async ({ page, frame, words, cannotSave, log }) => {
  await frame.click(".section:nth-of-type(1) .add-field button");
  await pause(200);
  assert.equal(await frame.evaluate(() => document.activeElement.className), "box name-box");
  assert.deepEqual(await words(".hint"), ["Name the new field to save."]);
  assert.deepEqual(await words(".problem"), []);
  assert.ok(await cannotSave());

  await frame.click(".panel .box:not(.name-box)");
  await pause(200);
  assert.deepEqual(await words(".problem"), ["A field needs a name. Type one, or remove the field."]);
  assert.deepEqual(await words(".hint"), ["Fix the problem above to save."]);

  await frame.type(".name-box", "language");
  await frame.type(".panel .box:not(.name-box)", "The customer's language");
  await frame.click(".option:nth-child(5)");
  await pause(100);
  assert.deepEqual(await words(".problem"), [
    "A Choice field needs at least one choice. Open the field to add one, or pick another type.",
  ]);

  await frame.type(".choice-box", "en");
  await page.keyboard.press("Enter");
  await frame.type(".choice-box", "th");
  await frame.click(".add-a-choice .small-button");
  await frame.type(".choice-box", "en");
  await page.keyboard.press("Enter");
  await pause(100);
  assert.deepEqual(await words(".choice"), ["en", "th"]);
  await frame.click('.choice button[aria-label="Remove th"]');
  await frame.click(".required-line .switch");
  await frame.click('button[aria-label="Close language"]');

  await frame.click('button[aria-label="Open needs_human"]');
  await frame.$eval(".name-box", (box) => box.select());
  await frame.type(".name-box", "needs_agent");
  await frame.click('button[aria-label="Close needs_agent"]');
  await frame.click('button[aria-label="Open body"]');
  await frame.click(".required-and-remove .small-button");
  await pause(1200);
  assert.deepEqual(await words(".field-name"), ["subject", "language", "category", "priority", "needs_agent"]);
  assert.deepEqual(await words(".tag"), ["Added", "Edited"]);
  assert.deepEqual(await words(".hint"), ["Edit fields here, or ask Claude in the chat."]);
  assert.match(await log("told"), /The edits are not saved/);
  assert.match(await log("calls"), /keeps the unsaved edits/);

  await frame.click("button.save");
  await pause(1500);
  assert.deepEqual(await words(".one-line"), ["Savedticket-triage@helpdesk.3.0Drafted · Request 2 fields · Response 3 fields"]);
  const sent = JSON.parse(await log("sent"));
  assert.deepEqual(sent.request_schema.properties.language, { type: "string", enum: ["en"], description: "The customer's language" });
  assert.deepEqual(sent.request_schema.required, ["subject"]);
  assert.deepEqual(sent.response_schema.required, ["category", "priority", "needs_agent"]);
  assert.equal(await log("posted"), "I saved the schema of ticket-triage@helpdesk.3.0.");
  assert.match(await log("told"), /is saved, and the service is drafted/);
});

await walk("a field is made Multiple choice, given its choices and saved as a list that takes no value twice", "state=2", async ({ page, frame, words, cannotSave, log }) => {
  await frame.click('button[aria-label="Open needs_human"]');
  assert.deepEqual(await words(".option"), ["Text", "Whole number", "Decimal number", "Yes/No", "Choice", "Multiple choice", "List"]);
  await frame.click(".option:nth-child(6)");
  await pause(100);
  assert.deepEqual(await words(".problem"), [
    "A Multiple choice field needs at least one choice. Open the field to add one, or pick another type.",
  ]);
  assert.ok(await cannotSave());

  await frame.type(".choice-box", "agent");
  await page.keyboard.press("Enter");
  await frame.type(".choice-box", "supervisor");
  await page.keyboard.press("Enter");
  await frame.type(".choice-box", "agent");
  await page.keyboard.press("Enter");
  await pause(100);
  assert.deepEqual(await words(".choice"), ["agent", "supervisor"]);
  assert.deepEqual(await words(".problem"), []);

  await frame.click(".option:nth-child(5)");
  await pause(100);
  assert.deepEqual(await words(".choice"), ["agent", "supervisor"]);
  await frame.click(".option:nth-child(6)");
  await frame.click('button[aria-label="Close needs_human"]');
  await pause(100);
  assert.deepEqual((await words(".type-line")).at(-1), "Multiple choiceagentsupervisor");

  await frame.click("button.save");
  await pause(1500);
  const sent = JSON.parse(await log("sent"));
  assert.deepEqual(sent.response_schema.properties.needs_human, {
    type: "array",
    items: { type: "string", enum: ["agent", "supervisor"] },
    uniqueItems: true,
    description: "Whether a human agent needs to take over",
  });
});

await walk("a proposed Multiple choice field shows its choices and can be opened", "state=multiple-choice", async ({ frame, words }) => {
  assert.deepEqual((await words(".type-line"))[2], "Multiple choicebillingtechnicalaccountshipping");
  assert.deepEqual(await words(".field-note"), []);
  await frame.click('button[aria-label="Open topics"]');
  await pause(100);
  assert.deepEqual(await words(".option[aria-checked=\"true\"]"), ["Multiple choice"]);
  assert.deepEqual(await words(".choice"), ["billing", "technical", "account", "shipping"]);
});

await walk("an untouched proposal is saved exactly as proposed", "state=2", async ({ frame, log }) => {
  await frame.click("button.save");
  await pause(1500);
  const sent = JSON.parse(await log("sent"));
  assert.deepEqual(Object.keys(sent.request_schema), ["type", "properties", "required", "additionalProperties"]);
  assert.deepEqual(sent.request_schema.required, ["subject", "body"]);
});

await walk("a refusal shows the reason, tells Claude and leaves Save schema on", "state=11", async ({ frame, words, cannotSave, log }) => {
  await frame.click("button.save");
  await pause(1500);
  const reason =
    "The name ticket-triage@helpdesk.3.0 is already used by another service. Nothing was saved. Ask Claude to propose it under a different name or version.";
  assert.deepEqual(await words(".notice"), [`Not saved${reason}`]);
  assert.ok(!(await cannotSave()));
  assert.match(await log("told"), /the server refused/);
  assert.equal(await log("posted"), "");
});

await walk("challenges are cleared only after the box is ticked", "state=8", async ({ frame, words, cannotSave, log }) => {
  assert.ok(await cannotSave());
  await frame.click(".agree input");
  await pause(100);
  assert.ok(!(await cannotSave()));
  await frame.click("button.save");
  await pause(1500);
  assert.match(await log("calls"), /clear_challenges true/);
  assert.deepEqual(await words(".one-line .badge"), ["Saved"]);
});

await walk("the warning goes when the change is taken back", "state=8", async ({ frame, words, cannotSave }) => {
  await frame.click('button[aria-label="Open language"]');
  await frame.click(".required-and-remove .small-button");
  await pause(200);
  assert.deepEqual(await words(".notice-title"), []);
  assert.ok(!(await cannotSave()));
});

await walk("the JSON preview shows unsaved typing, and nothing can be edited while it is on", "state=4", async ({ frame, words }) => {
  await frame.click('button[aria-label="JSON preview"]');
  await frame.click(".segment:nth-child(2)");
  await pause(200);
  assert.match((await words(".code"))[0], /"needs_agent": \{/);
  assert.deepEqual(await words(".field"), []);
  assert.deepEqual(await words(".add-field"), []);
  assert.deepEqual(await words(".hint"), ["Switch off the JSON preview to edit fields, or ask Claude in the chat."]);
});

await walk("a view whose proposal was replaced finds out within one interval", "state=2", async ({ page, words }) => {
  await page.click("#replace");
  await pause(6000);
  assert.deepEqual(await words(".one-line"), [
    "Replacedticket-triage@helpdesk.3.0A newer proposal is below. This one can no longer be saved.",
  ]);
});

await walk("the steering view follows a run to its end, tells Claude and then asks no more", "view=steering-progress&state=short-run", async ({ words, log }) => {
  assert.deepEqual(await words(".badge"), ["Running"]);
  assert.deepEqual(await words(".progress h2"), ["Round 3 of 3"]);
  assert.deepEqual(await words(".explain"), []);
  await pause(6000);
  assert.deepEqual(await words(".badge"), ["All passed"]);
  assert.deepEqual(await words(".notice-title"), ["All 5 challenges passed in round 3 of 3"]);
  assert.deepEqual(await words(".legend-item"), ["Baseline: 2 of 5", "Kept: round 3, 5 of 5"]);
  assert.match(await log("told"), /has ended: All passed/);
  await pause(6000);
  assert.equal((await log("calls")).trim().split("\n").length, 2);
});

await walk("Explain this result posts the question into the chat", "view=steering-progress&state=8", async ({ frame, words, log }) => {
  assert.deepEqual(await words(".hint"), ["For each round’s instruction and diagnosis, ask Claude in the chat."]);
  await frame.click(".explain");
  await pause(300);
  assert.equal(await log("posted"), "Explain this result of prompt-steering on ticket-triage@helpdesk.3.0.");
});

await walk("a replaced run says so, is dimmed and has no button", "view=steering-progress&state=12", async ({ words }) => {
  await pause(500);
  assert.deepEqual(await words(".replaced-notice"), ["A newer run is below. This view no longer updates."]);
  assert.deepEqual(await words(".badge"), ["Replaced"]);
  assert.deepEqual(await words(".dimmed .notice-title"), ["Round limit reached. The best instruction passed 4 of 5"]);
  assert.deepEqual(await words(".explain"), []);
  assert.deepEqual(await words(".hint"), ["Ask Claude about the newer run below."]);
});

await walk("a failed run shows its results as a sentence, and the button", "view=steering-progress&state=11", async ({ words }) => {
  assert.deepEqual(await words(".notice-title"), ["The run stopped in round 2: the worker could not be reached"]);
  assert.deepEqual(await words(".results-sentence"), ["Baseline: 2 of 5. Round 1: 3 of 5. Neither changed the draft."]);
  assert.deepEqual(await words(".chart"), []);
  assert.deepEqual(await words(".explain"), ["Explain this result"]);
});

await browser.disconnect();
