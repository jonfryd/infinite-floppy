/** Independent of the five-minute timer. Run against the same bytes as the player. */
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium, firefox, webkit } from "@playwright/test";
import { deduce } from "../packages/verify/src/deduction.ts";
import { exercise, start } from "./studio-replay.mjs";
import { followHints } from "./check-hints.mjs";
import { measuredDisks } from "./measured-disks.mjs";

const viewports = [
  [1440, 900],
  [1280, 720],
  [1024, 768],
  [1920, 1080],
];
const args = process.argv.slice(2);
const measureLatency = args.includes("--latency");
const hints = args.includes("--hints");
const disks = measuredDisks(args.filter((arg) => arg !== "--latency" && arg !== "--hints"));
const results = [];

// Exercise the disk's own directions through the guide and the command line.
// Proof routes still run unchanged from a fresh page afterwards.
async function testTravel(page, { verbs, startRoom, rooms }) {
  if (verbs.go?.args.length !== 0 && !verbs.participate) return {};
  const movement = verbs.go?.phrases[0] ?? "go";
  const greeting = verbs.talk.phrases[0];
  await page.keyboard.press("F1");
  await page.waitForSelector("#content dt");
  const terms = await page.locator("#content dt").allTextContents();
  assert.ok(terms.includes(verbs.go ? movement.toUpperCase() + " N" : "N E S W"));
  assert.ok(terms.includes(greeting.toUpperCase()));
  if (!verbs.take) {
    assert.ok(terms.includes("STUDY"));
    for (const command of ["TAKE", "USE", "INVENTORY (I)"]) assert.ok(!terms.includes(command));
  }
  await page.keyboard.press("Enter");
  await page.waitForSelector("#command:focus");
  const [direction, exit] = Object.entries(rooms[startRoom].exits).find(([, e]) => !e.when.length);
  await page.keyboard.insertText(movement + " " + direction);
  await page.keyboard.press("Enter");
  await page.waitForSelector('canvas[data-scene="' + rooms[exit.target].scene + '"]');
  await page.reload();
  await start(page);
  return { movement, greeting };
}

// A certified solution isn't enough if a player can't discover an unusual
// action. Ask before typing it, while the evidence is visible in the game.
function checkDiscovery(page, verbs) {
  const actions = [
    "traverse",
    "witness",
    "participate",
    "act_memory",
    "act_gate",
    "act_supply",
    "perform_one",
    "perform_two",
    "recall",
    "select",
  ].filter((id) => verbs[id]);
  const remaining = new Map(actions.map((id) => [verbs[id].phrases[0], verbs[id].args.length]));
  const discovered = [];
  return {
    async check(typed) {
      const phrase = [...remaining.keys()].find((word) =>
        remaining.get(word) ? typed.startsWith(word + " ") : typed === word,
      );
      if (!phrase) return;
      for (const command of ["actions", "verbs"]) {
        await page.keyboard.insertText(command);
        await page.keyboard.press("Enter");
        const answer = await page.locator("#log > :last-child").innerText();
        const label =
          command === "actions" && !remaining.get(phrase) ? phrase.replace(/\s.+$/u, " …") : phrase;
        assert.ok(
          answer.split("·").some((word) => word.trim() === label.toUpperCase()),
          answer,
        );
      }
      remaining.delete(phrase);
      discovered.push(phrase);
    },
    complete() {
      assert.equal(discovered.length, actions.length);
      return discovered;
    },
  };
}

// Include the disk's own movement and inspection verbs as well as common
// commands. Warm up a full lap, then use the same paint bound as U03.
async function timing(page, browser, engine, { startRoom, rooms, entities, verbs }) {
  const { sampleCommands } = await import("../tests/browser/latency.ts");
  const { run } = await import("../tests/browser/support.ts");
  await page.reload();
  await start(page);
  const [out, exit] = Object.entries(rooms[startRoom].exits).find(([, e]) => !e.when.length);
  const [back] = Object.entries(rooms[exit.target].exits).find(([, e]) => e.target === startRoom);
  const move = verbs.go?.phrases[0] ?? "go";
  const inspect = verbs[entities.letter.inspectAs].phrases[0] + " " + entities.letter.name;
  const lap = [
    move + " " + out,
    "l",
    "actions",
    "exits",
    move + " " + back,
    inspect,
    "verbs",
    "look",
    "actions",
    "exits",
  ];
  await run(page, [inspect, ...lap]);
  assert.equal(await page.locator("canvas").getAttribute("data-scene"), rooms[startRoom].scene);
  return sampleCommands(page, browser, engine, lap);
}

async function inspect(browser, engine, { id, seed, freedom, folder, file }) {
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
        const layout = await page.evaluate(async (stage) => {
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
              stage === "arrival"
                ? log.firstElementChild
                : Array.from(log.querySelectorAll(".command")).at(-1).nextElementSibling,
            ),
            ...(stage === "arrival" || stage === "comparison"
              ? {}
              : { credits: fits(log.querySelector(".credits")) }),
            tail: fits(log.lastElementChild),
            focused: document.activeElement === prompt,
            prompt: input.height > 0 && input.top >= 0 && input.bottom <= innerHeight + 1,
          };
        }, scene);
        if (!Object.values(layout).every(Boolean)) issues.push({ scene, width, height, layout });
        layouts++;
      }
      await page.setViewportSize({ width: 1440, height: 900 });
    }
    await checkLayout("arrival");
    let guided;
    if (hints) {
      guided = await followHints(page);
      await page.reload();
      await start(page);
    }
    const game = JSON.parse(await readFile(join(folder, "game.json"), "utf8"));
    const travel = await testTravel(page, game);
    const discovery =
      game.verbs.traverse || game.verbs.participate ? checkDiscovery(page, game.verbs) : undefined;
    const played = await exercise(page, folder, {
      onEnding: checkLayout,
      async onFirstRoute(command) {
        if (game.verbs.participate && command.startsWith("choose ")) {
          // All three candidates and both clues have to fit in the
          // same reply, including on the smallest desktop.
          const last = await page.locator("#log > :last-child").innerText();
          assert.equal(deduce(last).command, command);
          await checkLayout("comparison");
          travel.comparisonLayouts = viewports.length;
        }
        await discovery?.check(command);
      },
    });
    if (discovery) travel.discovered = discovery.complete();
    if (measureLatency) {
      travel.timing = await timing(page, browser, engine, game);
      const { samples, summary } = travel.timing;
      if (Math.min(...samples) <= 0 || summary.p95 >= 100) issues.push({ scene: "commands", summary });
    }
    assert.deepEqual(errors, []);
    return {
      engine,
      version: browser.version(),
      id,
      seed,
      ...(freedom !== undefined ? { freedom } : {}),
      layouts,
      issues,
      guided,
      ...travel,
      ...played,
    };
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
