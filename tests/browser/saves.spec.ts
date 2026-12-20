import { test, expect, openDisk, run, type, startGame, slot } from "./support.ts";
import { readFile } from "node:fs/promises";
import proof from "../../games/neptune/proof.json" with { type: "json" };
import type { Page } from "@playwright/test";

const route = proof.routes.rescue;
const split = route.indexOf("examine beacon");
async function upload(page: Page, json: string) {
  const next = page.waitForEvent("filechooser");
  await type(page, "import");
  await (
    await next
  ).setFiles({ name: "save.json", mimeType: "application/json", buffer: Buffer.from(json) });
}

test("S01 | separate slots, fresh tab restore before dish, undo ending and branch", async ({
  page,
  context,
}) => {
  await startGame(page);
  await run(page, route.slice(0, split));
  await type(page, "save");
  await expect(page.locator("#log")).toContainText("Saved to the manual slot.");
  const manual = await slot(page, "manual");
  expect(JSON.parse(manual!).log.length).toBe(split);
  await run(page, ["examine beacon", "set dish to 217", "undo", "undo", "s"]);
  await expect.poll(async () => JSON.parse((await slot(page, "auto"))!).log.at(-1).original).toBe("s");
  expect(await slot(page, "manual")).toBe(manual);
  await page.close();

  const fresh = await context.newPage();
  await openDisk(fresh);
  await fresh.keyboard.press("Enter");
  await fresh.keyboard.press("l");
  await expect(fresh.locator("#options button").first()).toHaveText(/Manual.*Antenna Platform/);
  await fresh.keyboard.press("Enter");
  await expect(fresh.locator("#content")).toContainText("Replace current progress");
  await fresh.keyboard.press("Escape");
  await expect(fresh.locator("#box")).toBeVisible();
  await fresh.keyboard.press("l");
  await expect(fresh.locator("#options button").first()).toHaveText(/Manual.*Antenna Platform/);
  await fresh.keyboard.press("Enter");
  await fresh.keyboard.press("Enter");
  await expect(fresh.locator("#room")).toHaveText("Antenna Platform");
  const original = JSON.parse(manual!);
  for (const raw of [
    "{",
    JSON.stringify({ ...original, digest: "different" }),
    JSON.stringify({ ...original, log: [original.log[2]] }),
  ]) {
    const count = await fresh.locator("#log p").count();
    await upload(fresh, raw);
    await expect(fresh.locator("#log p")).toHaveCount(count + 1);
    await expect(fresh.locator("#log p").last()).toContainText("Current progress kept");
    await expect(fresh.locator("#room")).toHaveText("Antenna Platform");
  }
  await run(fresh, route.slice(split));
  await fresh.keyboard.press("Enter");
  await expect(fresh.locator("#room")).toHaveText("Home Signal");
  await type(fresh, "undo");
  await expect(fresh.locator("#room")).toHaveText("Dock");
  await type(fresh, "launch shuttle");
  await fresh.keyboard.press("y");
  await expect(fresh.locator("#room")).toHaveText("Last Seat");
  await expect
    .poll(async () => JSON.parse((await slot(fresh, "auto"))!).log.at(-1).original)
    .toBe("launch shuttle");
  expect(await slot(fresh, "manual")).toBe(manual);
});

test("S01 | no IndexedDB or audio · export, restart, import and continue", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "indexedDB", {
      get() {
        throw new Error("storage disabled");
      },
    });
    Object.defineProperty(window, "AudioContext", {
      get() {
        throw new Error("audio disabled");
      },
    });
  });
  await startGame(page);
  await run(page, ["n", "w", "get jumper", "save"]);
  await expect(page.locator("#log")).toContainText("Storage unavailable");
  const downloading = page.waitForEvent("download");
  await type(page, "export");
  const file = await downloading;
  const raw = await readFile(await file.path(), "utf8");
  expect(JSON.parse(raw).log).toHaveLength(3);
  await type(page, "restart");
  await page.keyboard.press("Escape");
  await expect(page.locator("#room")).toHaveText("Workshop");
  await type(page, "restart");
  await page.keyboard.press("y");
  await expect(page.locator("#room")).toHaveText("Observation Deck");
  await upload(page, raw);
  await expect(page.locator("#heading")).toHaveText("Import save");
  await page.keyboard.press("Enter");
  await expect(page.locator("#room")).toHaveText("Workshop");
  await run(page, ["n", "x diagram", "use jumper on bypass", "pull breaker"]);
  await expect(page.locator("canvas")).toHaveAttribute("data-scene", "power_lit");
});
