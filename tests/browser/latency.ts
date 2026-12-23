import type { Browser, Page, TestInfo } from "@playwright/test";
import { expect, type } from "./support.ts";
import { cpus, arch, platform } from "node:os";
import { writeFileSync } from "node:fs";

/** Wait for the text to reach the screen and keep the raw U03 samples. */
export async function sampleCommands(page: Page, browser: Browser, engine: string, lap: string[]) {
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
    engine,
    version: browser.version(),
    os: platform() + " " + arch(),
    cpu: cpus()[0]?.model,
    logicalCPUs: cpus().length,
    samples: samples.length,
    median: sorted[49],
    p95: sorted[94],
    max: sorted[99],
  };
  return { summary, samples };
}

export async function measureCommands(page: Page, browser: Browser, info: TestInfo, lap: string[]) {
  const result = await sampleCommands(page, browser, info.project.name, lap);
  console.log("Enter to paint", JSON.stringify(result.summary));
  writeFileSync(info.outputPath("timing.json"), JSON.stringify(result, null, 2));
  expect(Math.min(...result.samples)).toBeGreaterThan(0);
  expect(result.summary.p95!).toBeLessThan(100);
}
