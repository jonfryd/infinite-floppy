import { test as base, expect, type Page } from "@playwright/test";
import { pathToFileURL } from "node:url";

export const playtestURL = pathToFileURL("playtest/Infinite-Floppy.html").href;
export const trialURL = pathToFileURL("playtest/The-Trial.html").href;

// Include worker requests when supported. All checks run against dist/.
export const test = base.extend<{ audit: void }>({
  audit: [
    async ({ context, baseURL }, use) => {
      const traffic: string[] = [],
        errors: string[] = [];
      context.on("request", (r) => {
        if (
          !r.url().startsWith(baseURL!) &&
          r.url() !== playtestURL &&
          r.url() !== trialURL &&
          !r.url().startsWith("blob:") &&
          !r.url().startsWith("data:")
        )
          traffic.push(r.url());
      });
      context.on("page", (p) => p.on("pageerror", (err) => errors.push(err.message)));
      await use();
      expect(traffic, "Requests outside the production server").toEqual([]);
      expect(errors, "Unhandled browser errors").toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };
export async function openDisk(page: Page) {
  await page.goto("/");
  await expect(page.locator("#enter")).toBeFocused();
  await page.evaluate(() => document.fonts.ready);
}
export async function startGame(page: Page) {
  await openDisk(page);
  await page.keyboard.press("Escape");
  await expect(page.locator("#command")).toBeFocused();
}
export async function type(page: Page, line: string) {
  await page.keyboard.type(line);
  await page.keyboard.press("Enter");
}
export async function run(page: Page, commands: string[]) {
  for (const s of commands) await type(page, s);
}
export async function slot(page: Page, slot: "manual" | "auto") {
  return page.evaluate(async (slot) => {
    const db = await new Promise<IDBDatabase>((resolve, reject) => {
      const req = indexedDB.open("infinite-floppy", 1);
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
    const data = await new Promise<string | undefined>((resolve, reject) => {
      const read = db
        .transaction("saves")
        .objectStore("saves")
        .get("neptune:" + slot);
      read.onsuccess = () => resolve(read.result);
      read.onerror = () => reject(read.error);
    });
    db.close();
    return data;
  }, slot);
}
