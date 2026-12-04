import { mkdir } from "node:fs/promises";
import puppeteer from "puppeteer-core";

import { STATES } from "./states.ts";
import { STEERING_STATES } from "./steering_states.ts";

const BROWSER = "http://127.0.0.1:9223";
const PAGE = "file:///work/dist/dev.html";
const VIEW_IS_DRAWN = ".schema-ui, .steering-progress, .one-line, .notice, .skeleton";

const [view, onlyStates, onlyWidths, onlyThemes] = process.argv.slice(2).map((list) => list.split(","));
const everyState = view?.[0] === "steering-progress" ? STEERING_STATES : STATES;
const viewName = view?.[0] === "steering-progress" ? "steering-progress" : "schema-ui";
const states = everyState.filter((state) => !onlyStates || onlyStates[0] === "all" || onlyStates.includes(state.id));
const widths = (onlyWidths ?? ["720"]).map(Number);
const themes = onlyThemes ?? ["light"];

function pause(milliseconds) {
  return new Promise((done) => setTimeout(done, milliseconds));
}

async function take(browser, state, width, theme) {
  const page = await browser.newPage();
  await page.goto(`${PAGE}?view=${viewName}&state=${state.id}&width=${width}&theme=${theme}&plain=1`);
  await page.waitForSelector('body[data-ready="yes"]');
  const frame = await (await page.$("#frame")).contentFrame();
  await frame.waitForSelector(VIEW_IS_DRAWN);
  for (const step of state.steps) {
    if ("click" in step) {
      await frame.waitForSelector(step.click);
      await frame.click(step.click);
    }
    if ("type" in step) await frame.type(step.into, step.type);
    if ("leave" in step) await frame.$eval(step.leave, (box) => box.blur());
    await pause(150);
  }
  await pause(1300);
  const card = await page.$("#card");
  const height = Math.round((await card.boundingBox()).height);
  await card.screenshot({ path: `shots/${viewName}-${state.id}-${width}-${theme}.png` });
  await page.close();
  const drawn = state.heights[width];
  const difference = drawn ? `${height - drawn > 0 ? "+" : ""}${height - drawn}` : "";
  console.log([state.id.padEnd(14), String(width).padEnd(4), theme.padEnd(5), String(height).padStart(5), String(drawn ?? "").padStart(5), difference.padStart(4)].join(" "));
}

await mkdir("shots", { recursive: true });
const browser = await puppeteer.connect({ browserURL: BROWSER, defaultViewport: null });
console.log("state          width theme built drawn");
for (const state of states) {
  for (const width of widths) {
    for (const theme of themes) await take(browser, state, width, theme);
  }
}
await browser.disconnect();
