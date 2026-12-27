import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import neptune from "../../games/neptune/proof.json" with { type: "json" };
import amber from "../../games/amber/proof.json" with { type: "json" };
import { run } from "../browser/support.ts";

test("Disk Box fits small screens and supports keyboard selection", async ({ page }) => {
  await page.goto("./");
  await page.evaluate(() => document.fonts.ready);
  await expect(page.locator("article")).toHaveCount(2);
  const notices = await page.request.get("licenses.txt");
  expect(notices.ok()).toBe(true);
  expect(await notices.text()).toContain("CC BY 4.0");
  expect(await notices.text()).toContain("SIL Open Font License");
  expect(await page.evaluate(() => Array.from(document.images).every((i) => i.naturalWidth))).toBe(true);
  for (const width of [1440, 820, 390, 320]) {
    await page.setViewportSize({ width, height: 800 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  }
  await page.keyboard.press("ArrowRight");
  await expect(page.locator(".play").first()).toBeFocused();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator(".play").last()).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#command")).toBeFocused({ timeout: 10000 });
  await expect(page).toHaveTitle("Infinite Floppy · Fading Amber Light");
  await expect(page.locator("canvas")).toHaveAttribute("data-scene", "arrival");
  await run(page, ["examine fading pier"]);
  await expect(page.locator("#log")).toContainText("ticket booth stands closed");
});

test("Old romance links open the new adventure", async ({ page }) => {
  await page.goto("the-worst-photo.html?play");
  await expect(page).toHaveTitle("Infinite Floppy · Fading Amber Light");
  await expect(page.locator("#command")).toBeFocused();
});

for (const [title, slug, proof] of [
  ["Echoes of Neptune", "echoes-of-neptune", neptune],
  ["Fading Amber Light", "fading-amber-light", amber],
] as const) {
  test(title + " downloads the offline edition", async ({ page }) => {
    await page.goto("./");
    const downloading = page.waitForEvent("download");
    await page.getByRole("link", { name: "Download " + title + " for offline play" }).click();
    const file = await downloading;
    expect(file.suggestedFilename()).toBe(slug + ".html");
    const html = await readFile(await file.path(), "utf8");
    expect(html).toContain('id="licenses"');
    for (const notice of ["LICENSE", "CONTENT-LICENSE.md", "TRADEMARKS.md", "THIRD-PARTY-NOTICES.md"]) {
      expect(html).toContain(await readFile(notice, "utf8"));
    }
    expect(html).toContain("OFL-1.1");
    expect(html).not.toContain("./assets/");
    if (!process.env.DISK_BOX_URL) expect(html).toBe(await readFile("_site/" + slug + ".html", "utf8"));
  });
  for (const [name, commands] of Object.entries(proof.routes)) {
    test(title + " · " + name, async ({ page, context }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.goto("./");
      await page.getByRole("link", { name: "Play " + title }).click();
      await expect(page.locator("#command")).toBeFocused();
      await expect(page).toHaveTitle("Infinite Floppy · " + title);
      await context.setOffline(true);
      await run(page, commands);
      await expect(page.locator("#heading")).toHaveText("Final choice");
      await page.keyboard.press("Enter");
      await expect(page.locator("#log .credits")).toBeVisible();
    });
  }
}

test("Carousel Deck Sunset replays first-edition saves with the new score", async ({ page }) => {
  await page.goto("carousel-deck-sunset.html?play");
  await expect(page.locator("#command")).toBeFocused();
  // Exported from the first edition after reading the map and collecting the token.
  const original = {
    version: 1,
    gameId: "disk_40ac19607fa0c68b",
    revision: 1,
    digest: "d7a55b0b2d85cd4a6f776b885f0418d6e5626979b4f953bf75a2d26b0ef9f38c",
    seed: 317,
    log: [
      { intent: { kind: "act", verb: "read", args: ["letter"] }, original: "read map" },
      { intent: { kind: "go", direction: "north" }, original: "go north" },
      { intent: { kind: "go", direction: "north" }, original: "go north" },
      { intent: { kind: "act", verb: "take", args: ["item"] }, original: "take token" },
    ],
  };
  async function load(data: unknown) {
    const next = page.waitForEvent("filechooser");
    await run(page, ["import"]);
    await (
      await next
    ).setFiles({
      name: "save.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(data)),
    });
  }
  for (const change of [{ revision: 2 }, { digest: "other" }, { log: original.log.slice(-1) }]) {
    const errors = page.locator("#log p").filter({ hasText: "Current progress kept" });
    const count = await errors.count();
    await load({ ...original, ...change });
    await expect(errors).toHaveCount(count + 1);
  }
  await load(original);
  await expect(page.locator("#content")).toContainText("Turn 4");
  await page.keyboard.press("Enter");
  const download = page.waitForEvent("download");
  await run(page, ["export"]);
  const updated = JSON.parse(await readFile(await (await download).path(), "utf8"));
  expect(updated).toEqual({ ...original, revision: 2, digest: expect.stringMatching(/^[a-f0-9]{64}$/) });
  expect(updated.digest).not.toBe(original.digest);
});
