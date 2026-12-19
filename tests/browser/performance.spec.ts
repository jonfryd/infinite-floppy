import { cpus, arch, platform } from "node:os";
import { writeFileSync } from "node:fs";
import { test, expect, startGame, run, type } from "./support.ts";

test("U03 | warmed keydown to rendered text, 100 local commands", async ({ page, browser }, info) => {
  await startGame(page);
  const lap = ["n", "w", "x rack", "n", "x breaker", "s", "e", "s", "x clock", "i"];
  await run(page, ["read terminal", ...lap]);
  await page.evaluate(() => {
    let time = 0;
    window.addEventListener(
      "keydown",
      (event) => {
        if (event.key === "Enter") time = performance.now();
      },
      true,
    );
    const log = document.getElementById("log")!;
    new MutationObserver(() => {
      const stamp = time;
      const last = log.lastElementChild!;
      const visible = last.getBoundingClientRect().bottom <= log.getBoundingClientRect().bottom + 1;
      requestAnimationFrame(() => {
        // A second frame is a conservative upper bound for the first paint.
        requestAnimationFrame(() => {
          log.dataset.latency = String(visible ? performance.now() - stamp : -1);
        });
      });
    }).observe(log, { childList: true });
  });
  const samples: number[] = [];
  for (let i = 0; i < 100; i++) {
    await type(page, lap[i % lap.length]!);
    const duration = await page.evaluate(
      () =>
        new Promise<number>((resolve) => {
          const log = document.getElementById("log")!;
          const read = () => {
            if (log.dataset.latency !== undefined) {
              resolve(Number(log.dataset.latency));
              delete log.dataset.latency;
            } else requestAnimationFrame(read);
          };
          read();
        }),
    );
    samples.push(duration);
  }
  const sorted = [...samples].sort((a, b) => a - b);
  const summary = {
    engine: info.project.name,
    version: browser.version(),
    os: platform() + " " + arch(),
    cpu: cpus()[0]?.model,
    logicalCPUs: cpus().length,
    samples: samples.length,
    median: sorted[49],
    p95: sorted[94],
    max: sorted[99],
  };
  console.log("Enter to paint", JSON.stringify(summary));
  writeFileSync(info.outputPath("timing.json"), JSON.stringify({ summary, samples }, null, 2));
  expect(sorted[0]!).toBeGreaterThan(0);
  expect(summary.p95!).toBeLessThan(100);
});

test("U03 | score continuity across commands and load, crossfades, effects and tab suspension", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const audit = {
      loops: 0,
      stops: 0,
      fx: 0,
      fades: [] as number[],
      contexts: [] as AudioContext[],
      peaks: [] as number[],
    };
    Object.assign(window, { audit });
    const original = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...args) {
      if (this.loop) {
        audit.loops++;
        audit.contexts.push(this.context as AudioContext);
        let peak = 0;
        for (const v of this.buffer!.getChannelData(0)) peak = Math.max(peak, Math.abs(v));
        audit.peaks.push(peak);
      } else audit.fx++;
      return original.apply(this, args);
    };
    const stop = AudioBufferSourceNode.prototype.stop;
    AudioBufferSourceNode.prototype.stop = function (time) {
      if (this.loop) {
        audit.stops++;
        audit.fades.push((time ?? 0) - this.context.currentTime);
      }
      return stop.call(this, time);
    };
  });
  const status = () =>
    page.evaluate(() => {
      const { audit: a } = window as unknown as {
        audit: {
          loops: number;
          stops: number;
          fx: number;
          fades: number[];
          contexts: AudioContext[];
          peaks: number[];
        };
      };
      return {
        loops: a.loops,
        stops: a.stops,
        fx: a.fx,
        fades: a.fades,
        state: a.contexts.at(-1)?.state,
        peaks: a.peaks,
      };
    });
  await startGame(page);
  await expect.poll(async () => (await status()).state).toBe("running");
  const initial = await status();
  await run(page, ["i", "look", "read terminal", "north", "south", "save", "load"]);
  await expect(page.locator("#options button").first()).toHaveText(/Manual.*Observation Deck/);
  await page.keyboard.press("Enter");
  await page.keyboard.press("Enter");
  const restored = await status();
  expect(restored.loops).toBe(initial.loops);
  expect(restored.fx).toBeGreaterThan(initial.fx);
  expect(restored.loops - restored.stops).toBe(1);
  await run(page, [
    "sound off",
    "n",
    "w",
    "get jumper",
    "n",
    "x diagram",
    "use jumper on bypass",
    "pull breaker",
    "s",
    "e",
    "n",
  ]);
  const radio = await status();
  expect(radio.fx).toBe(restored.fx);
  expect(radio.loops).toBe(initial.loops + 1);
  expect(radio.loops - radio.stops).toBe(1);
  expect(radio.fades.at(-1)!).toBeGreaterThan(0.45);
  expect(radio.fades.at(-1)!).toBeLessThan(0.55);
  expect(radio.peaks.every((v) => v > 0 && v < 1)).toBe(true);
  const hidden = async (value: boolean) =>
    page.evaluate((value) => {
      Object.defineProperty(document, "hidden", { value, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    }, value);
  await hidden(true);
  await expect.poll(async () => (await status()).state).toBe("suspended");
  await hidden(false);
  await expect.poll(async () => (await status()).state).toBe("running");
  expect((await status()).loops).toBe(radio.loops);
  await type(page, "music off");
  await expect.poll(async () => (await status()).state).toBe("suspended");
  await hidden(true);
  await hidden(false);
  expect((await status()).state).toBe("suspended");
  await type(page, "sound on");
  await expect.poll(async () => (await status()).state).toBe("running");
  const silent = await status();
  expect(silent.loops - silent.stops).toBe(0);
  await type(page, "music on");
  await expect.poll(async () => (await status()).state).toBe("running");
  expect((await status()).loops).toBe(radio.loops + 1);
});
