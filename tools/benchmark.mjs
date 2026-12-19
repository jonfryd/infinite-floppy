/** End-to-end local measurements. No paid services, cached games or mocked replies. */
import assert from "node:assert/strict";
import { spawn, execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { mkdtemp, mkdir, rename, writeFile, readFile } from "node:fs/promises";
import { createServer } from "node:net";
import { cpus, totalmem } from "node:os";
import { join, resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { parseArgs } from "node:util";
import { deduce } from "../packages/verify/src/deduction.ts";
import { chromium } from "@playwright/test";

const { values } = parseArgs({
  options: {
    rounds: { type: "string", default: "5" },
    seed: { type: "string", default: "31700" },
    offset: { type: "string", default: "0" },
    limit: { type: "string" },
    genre: { type: "string" },
    prompt: { type: "string" },
    cases: { type: "string" },
  },
});
const rounds = Number(values.rounds),
  base = Number(values.seed);
const starters = ["romance", "fantasy", "christmas"];
assert(!values.genre || starters.includes(values.genre), "Use romance, fantasy or christmas.");
assert(
  [values.genre, values.prompt, values.cases].filter(Boolean).length <= 1,
  "Select one starter, a prompt or a JSON file of prompts.",
);
const cases = values.cases
  ? JSON.parse(await readFile(values.cases, "utf8"))
  : values.prompt
    ? { custom: values.prompt }
    : null;
if (cases) {
  assert(typeof cases === "object" && !Array.isArray(cases) && Object.keys(cases).length);
  for (const [name, text] of Object.entries(cases)) {
    assert(/^[a-z][a-z0-9_-]{0,40}$/.test(name), "Use short lowercase case identifiers.");
    assert(typeof text === "string" && text === text.trim() && text.length >= 3 && text.length <= 1000);
  }
}
assert(Number.isInteger(rounds) && rounds > 0);
const genres = cases ? Object.keys(cases) : values.genre ? [values.genre] : starters;
assert(Number.isInteger(base) && base >= 0 && base + rounds * genres.length <= 2 ** 32);
// Slice the already-rotated schedule so separately launched batches exercise
// exactly the same order, prompts and seeds as the uninterrupted benchmark.
const offset = Number(values.offset);
const limit = Number(values.limit ?? rounds * genres.length);
assert(
  Number.isSafeInteger(offset) && offset >= 0 && offset < rounds * genres.length,
  "Offset outside the schedule.",
);
assert(Number.isSafeInteger(limit) && limit >= 1, "Limit must be a positive integer.");
const schedule = Array.from({ length: rounds }, (_, round) =>
  genres.map((_, i) => ({
    genre: genres[(i + round) % genres.length],
    seed: base + round * genres.length + i,
  })),
)
  .flat()
  .slice(offset, offset + limit);

const root = resolve(".floppy/benchmarks");
await mkdir(root, { recursive: true });
const output = await mkdtemp(join(root, "run-"));
console.log("Results and all attempts", output);
const reservation = createServer().listen(0, "127.0.0.1");
await once(reservation, "listening");
const port = String(reservation.address().port);
const url = "http://127.0.0.1:" + port;
reservation.close();
await once(reservation, "close");
const service = spawn("python3", ["-m", "studio", "serve", "--port", port], {
  cwd: "apps/studio",
  env: { ...process.env, FLOPPY_LIBRARY: output },
  stdio: "inherit",
});
const closed = once(service, "close");
const stop = () => {
  if (service.exitCode === null && !service.killed) service.kill("SIGTERM");
};
process.once("SIGINT", stop);
process.once("SIGTERM", stop);
let browser;
const seconds = (start) => Math.round(performance.now() - start) / 1000;
const git = (...args) => execFileSync("git", args, { encoding: "utf8" }).trim();

async function startup() {
  for (let i = 0; i < 100 && service.exitCode === null; i++) {
    const response = await fetch(url + "/api/studio").catch(() => null);
    if (response?.ok) return response.json();
    await delay(100);
  }
  throw Error("The isolated local studio did not start.");
}

async function start(page) {
  await page.waitForSelector("#enter:focus");
  await page.keyboard.press("Escape");
  await page.waitForSelector("#command:focus");
  await page.waitForSelector('canvas[data-scene="arrival"]');
  await page.evaluate(async () => {
    await document.fonts.ready;
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  });
}

async function exercise(page, folder) {
  const { routes } = JSON.parse(await readFile(join(folder, "proof.json"), "utf8"));
  assert.equal(Object.keys(routes).length, 6);
  let previous = [];
  const verified = [];
  let puzzle;
  for (const [name, route] of Object.entries(routes)) {
    if (previous.length) {
      if (JSON.stringify(previous.slice(0, -1)) === JSON.stringify(route.slice(0, -1))) {
        await page.keyboard.insertText("undo");
        await page.keyboard.press("Enter");
        await page.waitForSelector('canvas[data-scene="finale"]');
      } else {
        await page.reload();
        await start(page);
        previous = [];
      }
    }
    for (const command of previous.length ? route.slice(-1) : route) {
      let typed = command;
      if (
        /^(choose|set) /i.test(command) &&
        (await page.locator('canvas[data-scene="trial"]').count())
      ) {
        const solution = deduce(await page.locator("#log").innerText());
        puzzle = solution.puzzle;
        typed = solution.command;
      }
      await page.keyboard.insertText(typed);
      await page.keyboard.press("Enter");
    }
    await page.waitForSelector('#heading:text-is("Final choice")');
    await page.keyboard.press("Enter");
    await page.waitForSelector("#log .credits");
    assert.equal(await page.locator("canvas").getAttribute("data-scene"), name.split("_")[0]);
    previous = route;
    verified.push(name);
  }
  assert.ok(puzzle, "No puzzle deductions performed.");
  return { routes_tested: verified.length, puzzle };
}

async function measure(entry, prompt) {
  const { genre, seed } = entry;
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const failures = [];
  const row = { ...entry, status: "failed" };
  page.setDefaultTimeout(10000);
  page.on("pageerror", (error) => failures.push(error.message));
  page.on("request", (r) => {
    if (/^https?:/.test(r.url()) && new URL(r.url()).origin !== url) failures.push(r.url());
  });
  // Control the seed. The request, server, worker and responses are real.
  await page.route(url + "/api/jobs", (route) =>
    route.continue({
      postData: JSON.stringify({ ...route.request().postDataJSON(), seed }),
    }),
  );
  try {
    await page.goto(url);
    await page.waitForSelector("#submit:enabled");
    if (cases) await page.fill("#prompt", prompt);
    else await page.locator('[data-genre="' + genre + '"]').click();
    assert.equal(await page.inputValue("#prompt"), prompt);
    const submission = page.waitForResponse((r) => r.url() === url + "/api/jobs");
    const startTime = performance.now();
    await page.click("#submit");
    const response = await submission;
    assert.equal(response.status(), 202, await response.text());
    row.id = (await response.json()).id;
    await page.waitForSelector("#frame:visible, #play:visible, #failed:visible", { timeout: 310000 });
    if (await page.isVisible("#frame")) {
      await page.locator("#frame").evaluate((img) => img.decode());
      row.preview_seconds = seconds(startTime);
      await page.waitForSelector("#play:visible, #failed:visible", {
        timeout: Math.max(1000, 310000 - row.preview_seconds * 1000),
      });
    }
    row.result_seconds = seconds(startTime);
    if (await page.isVisible("#play")) {
      await page.click("#play");
      await start(page);
      row.playable_seconds = seconds(startTime);
    }
    const receipt = await (await fetch(url + "/api/jobs/" + row.id)).json();
    assert.equal(receipt.seed, seed);
    assert.equal(receipt.prompt, prompt);
    const {
      calls,
      stages,
      created,
      elapsed_seconds,
      cost,
      gpu,
      title,
      rooms,
      endings,
      states,
      variants,
      turns,
      input_tokens,
      output_tokens,
      size,
      game_id,
    } = receipt;
    Object.assign(row, {
      model: receipt.model,
      server: receipt.server,
      illustrator: receipt.illustrator,
      selector: receipt.selector,
      created,
      title,
      gpu,
      elapsed_seconds,
      cost,
      rooms,
      endings,
      states,
      variants,
      turns,
      input_tokens,
      output_tokens,
      size,
      game_id,
      author_seconds: Math.round(calls.reduce((n, call) => n + call.seconds, 0) * 1000) / 1000,
      retries: calls.filter((c) => c.rejected).length,
      stages,
    });
    if (receipt.status !== "ready") {
      row.status = receipt.status;
      row.error = receipt.error || receipt.stage;
      return row;
    }
    assert.ok(row.playable_seconds);
    const folder = join(output, "disks", row.id);
    row.game_sha256 = createHash("sha256")
      .update(await readFile(join(folder, "game.json")))
      .digest("hex");
    await page.screenshot({ path: join(output, genre + "-" + seed + ".png") });
    Object.assign(row, await exercise(page, folder));
    assert.deepEqual(failures, []);
    row.status = row.playable_seconds <= 300 ? "passed" : "slow";
  } catch (err) {
    row.error = err.message;
    if (row.id) {
      // Preserve charges even on browser failure. Let the supervisor release
      // the GPU before the next measurement.
      for (let i = 0; i < 310; i++) {
        const receipt = await (await fetch(url + "/api/jobs/" + row.id)).json();
        if (receipt.status !== "running") {
          row.cost = receipt.cost;
          row.elapsed_seconds = receipt.elapsed_seconds;
          break;
        }
        await delay(1000);
      }
    }
  } finally {
    await page.close();
  }
  return row;
}

try {
  const { installed, examples } = await startup();
  assert.ok(installed, "Install the local models with npm run studio:setup first.");
  browser = await chromium.launch();
  const report = {
    commit: git("rev-parse", "HEAD"),
    dirty: !!git("status", "--porcelain"),
    start: new Date().toISOString(),
    cpu: cpus()[0]?.model,
    ram_bytes: totalmem(),
    browser: "Chromium " + browser.version(),
    node: process.version,
    python: execFileSync("python3", ["--version"], { encoding: "utf8" }).trim(),
    prompts: cases ?? Object.fromEntries(genres.map((g) => [g, examples[g]])),
    schedule,
    results: [],
  };
  const save = async () => {
    const temporary = join(output, "results.tmp");
    await writeFile(temporary, JSON.stringify(report, null, 2) + "\n");
    await rename(temporary, join(output, "results.json"));
  };
  await save();
  for (const entry of schedule) {
    if (service.killed) break;
    console.log("Writing", entry.genre, entry.seed);
    const row = await measure(entry, report.prompts[entry.genre]);
    report.results.push(row);
    await save();
    console.log(
      row.status,
      row.title,
      row.playable_seconds ?? row.elapsed_seconds,
      "seconds",
      row.cost,
      row.error ?? "",
    );
  }
  if (report.results.length !== schedule.length || report.results.some((r) => r.status !== "passed"))
    process.exitCode = 1;
} finally {
  await browser?.close();
  stop();
  await closed;
}
