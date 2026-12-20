/** Independent of the five-minute timer. Run against the same bytes as the player. */
import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { chromium, firefox, webkit } from "@playwright/test";
import { exercise, start } from "./studio-replay.mjs";
import { measuredDisks } from "./measured-disks.mjs";

const viewports = [
  [1440, 900],
  [1280, 720],
  [1024, 768],
  [1920, 1080],
];
const disks = measuredDisks(process.argv.slice(2));
const results = [];

async function inspect(browser, engine, { id, seed, folder, file }) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [],
    issues = [];
  let layouts = 0;
  try {
    page.setDefaultTimeout(10000);
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("request", (r) => {
      if (/^https?:/.test(r.url())) errors.push(r.url());
    });
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(file).href);
    await start(page);
    async function checkLayout(scene) {
      for (const [width, height] of viewports) {
        await page.setViewportSize({ width, height });
        const layout = await page.evaluate(async (opening) => {
          await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
          const log = document.getElementById("log");
          const bounds = log.getBoundingClientRect();
          const fits = (el) => {
            const box = el.getBoundingClientRect();
            return box.height > 0 && box.top >= bounds.top - 1 && box.bottom <= bounds.bottom + 1;
          };
          const prompt = document.getElementById("command");
          const input = prompt.getBoundingClientRect();
          const header = document.querySelector("#play header");
          return {
            header: header.scrollWidth <= header.clientWidth + 1,
            first: fits(
              opening
                ? log.firstElementChild
                : Array.from(log.querySelectorAll(".command")).at(-1).nextElementSibling,
            ),
            ...(opening ? {} : { credits: fits(log.querySelector(".credits")) }),
            tail: fits(log.lastElementChild),
            focused: document.activeElement === prompt,
            prompt: input.height > 0 && input.top >= 0 && input.bottom <= innerHeight + 1,
          };
        }, scene === "arrival");
        if (!Object.values(layout).every(Boolean)) issues.push({ scene, width, height, layout });
        layouts++;
      }
      await page.setViewportSize({ width: 1440, height: 900 });
    }
    await checkLayout("arrival");
    const played = await exercise(page, folder, checkLayout);
    assert.deepEqual(errors, []);
    return { engine, version: browser.version(), id, seed, layouts, issues, ...played };
  } finally {
    await page.close();
  }
}

for (const [engine, type] of Object.entries({ chromium, firefox, webkit })) {
  const browser = await type.launch();
  try {
    for (const disk of disks) {
      const row = await inspect(browser, engine, disk);
      results.push(row);
      console.error(engine, disk.seed, row.layouts, "checks,", row.issues.length, "issues");
    }
  } finally {
    await browser.close();
  }
}
console.log(JSON.stringify({ viewports, results }, null, 2));
if (results.some((r) => r.issues.length)) process.exitCode = 1;
