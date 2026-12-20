import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { chromium } from "@playwright/test";
import { test, expect, run, startGame } from "./support.ts";
import proof from "../../games/neptune/proof.json" with { type: "json" };

// Chromium's real page zoom, including font rounding and the change in CSS
// pixel density. The extension has no permissions and lives in a temporary
// Playwright profile. It is never shipped with the player.
test("U02 | native 200% zoom in Chromium at all three screen sizes", async ({ baseURL }, info) => {
  const extension = info.outputPath("zoom");
  mkdirSync(extension, { recursive: true });
  writeFileSync(
    join(extension, "manifest.json"),
    JSON.stringify({
      name: "Zoom measurement",
      version: "0.1.0",
      manifest_version: 3,
      background: { service_worker: "worker.js" },
    }),
  );
  writeFileSync(join(extension, "worker.js"), "chrome.runtime.onInstalled.addListener(() => {})");
  const ctx = await chromium.launchPersistentContext("", {
    channel: "chromium",
    baseURL: baseURL!,
    headless: true,
    viewport: { width: 1440, height: 900 },
    args: ["--disable-extensions-except=" + extension, "--load-extension=" + extension],
  });
  const errors: string[] = [];
  ctx.on("request", (req) => {
    if (req.url().startsWith("http") && !req.url().startsWith(baseURL!)) errors.push(req.url());
  });
  try {
    const worker = ctx.serviceWorkers()[0] ?? (await ctx.waitForEvent("serviceworker"));
    const page = ctx.pages()[0]!;
    page.on("pageerror", (e) => errors.push(e.message));
    await startGame(page);
    const zoom = await worker.evaluate(async () => {
      const { tabs } = (
        globalThis as unknown as {
          chrome: {
            tabs: {
              query(opts: { active: true }): Promise<{ id: number }[]>;
              setZoom(id: number, level: number): Promise<void>;
              getZoom(id: number): Promise<number>;
            };
          };
        }
      ).chrome;
      const [tab] = await tabs.query({ active: true });
      await tabs.setZoom(tab!.id, 2);
      return tabs.getZoom(tab!.id);
    });
    expect(zoom).toBe(2);
    for (const [width, height] of [
      [1440, 900],
      [1280, 720],
      [1024, 768],
    ] as const) {
      await page.setViewportSize({ width, height });
      await page.waitForFunction(
        ([w, h]) => devicePixelRatio === 2 && innerWidth === w && innerHeight === h,
        [width / 2, height / 2] as const,
      );
      await page.evaluate(
        () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
      );
      const input = page.locator("#command");
      await expect(input).toBeFocused();
      await expect(input).toBeInViewport({ ratio: 0.99 });
      const rows = await page
        .locator("#log")
        .evaluate((log) => log.clientHeight / parseFloat(getComputedStyle(log).lineHeight));
      expect(rows).toBeGreaterThanOrEqual(4);
      await page.screenshot({ path: info.outputPath("zoom-" + width + ".png") });
    }
    await run(page, proof.routes.rescue);
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Enter");
    await page.keyboard.press("PageDown");
    await expect(page.locator("#log .credits")).toBeInViewport({ ratio: 0.99 });
    await expect(page.locator("#command")).toBeFocused();
    expect(errors).toEqual([]);
  } finally {
    await ctx.close();
  }
});
