import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import neptune from "../../games/neptune/proof.json" with { type: "json" };
import carousel from "../../games/carousel/proof.json" with { type: "json" };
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
  await expect(page.locator("canvas")).toHaveAttribute("data-scene", "arrival");
});

test("Old romance links open the new adventure", async ({ page }) => {
  await page.goto("the-worst-photo.html?play");
  await expect(page).toHaveTitle("Infinite Floppy · Carousel Deck Sunset");
  await expect(page.locator("#command")).toBeFocused();
});

for (const [title, slug, proof] of [
  ["Echoes of Neptune", "echoes-of-neptune", neptune],
  ["Carousel Deck Sunset", "carousel-deck-sunset", carousel],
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
