import { readFile } from "node:fs/promises";
import { test, expect, run, startGame, playtestURL, trialURL, type } from "./support.ts";
import proof from "../../games/neptune/proof.json" with { type: "json" };

test("C04 | same browser player, only the football package, both outcomes offline", async ({
  page,
  context,
}, info) => {
  await context.setOffline(true);
  await page.goto(trialURL);
  await expect(page).toHaveTitle("Infinite Floppy · The Trial");
  await expect(page.locator("#command")).toBeFocused();
  await expect(page.locator("canvas")).toHaveAttribute("data-scene", "locker");
  await type(page, "help");
  await expect(page.locator("#announcement")).not.toContainText("TAKE");
  await run(page, ["go to the pitch", "practice", "practice", "shoot"]);
  await expect(page.locator("#announcement")).toContainText("hesitate");
  await type(page, "pass to Kim");
  await expect(page.locator("#announcement")).toContainText("Coach");
  await run(page, ["s", "speak with Reyes", "n", "shoot"]);
  await expect(page.getByRole("dialog")).toHaveAccessibleDescription("Take the shot?");
  await page.keyboard.press("y");
  await expect(page.locator("#room")).toHaveText("Goal");
  await run(page, ["undo", "pass to Kim"]);
  await page.keyboard.press("Enter");
  await expect(page.locator("#room")).toHaveText("Assist");
  await expect(page.locator("canvas")).toHaveAttribute("data-scene", "pitch");
  await expect(page.locator(".credits")).toContainText("The Trial");
  if (info.project.name === "chromium") await page.screenshot({ path: info.outputPath("trial.png") });
  const html = await readFile(new URL(trialURL), "utf8");
  expect(html).not.toContain("Echoes of Neptune");
  expect(html).not.toContain("bypass_ready");
});

test("U01/S01 | open the single HTML file offline, finish and move a save to the installed player", async ({
  page,
  context,
}) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (/^https?:/.test(r.url())) requests.push(r.url());
  });
  await context.setOffline(true);
  await page.goto(playtestURL);
  await expect(page.locator("#enter")).toBeFocused();
  await page.evaluate(() => document.fonts.ready);
  const notices = await page.locator("#licenses").textContent();
  expect(notices).toContain("OFL-1.1");
  expect(notices).toContain(await readFile("LICENSE", "utf8"));
  // HTML parsing normalizes CRLF in third-party license text.
  const installed = await readFile("dist/licenses.md", "utf8");
  expect(notices).toBe(installed.replaceAll("\r\n", "\n"));
  await page.keyboard.press("Enter");
  await page.keyboard.press("Enter");
  await page.keyboard.press("Escape");
  await expect(page.locator("#command")).toBeFocused();
  await run(page, proof.routes.rescue_confided);
  await page.keyboard.press("y");
  await expect(page.locator("#room")).toHaveText("Home Signal");
  await expect(page.locator(".credits")).toBeVisible();
  expect(
    await page.locator("canvas").evaluate((canvas) => {
      const ctx = (canvas as HTMLCanvasElement).getContext("2d")!;
      return new Set(ctx.getImageData(0, 0, 320, 120).data).size;
    }),
  ).toBeGreaterThan(20);
  await type(page, "undo");
  const download = page.waitForEvent("download");
  await type(page, "export");
  const data = await readFile(await (await download).path());
  expect(requests).toEqual([]);
  await context.setOffline(false);
  await startGame(page);
  await page
    .locator("#import")
    .setInputFiles({ name: "local.json", mimeType: "application/json", buffer: data });
  await expect(page.locator("#content")).toContainText("Dock");
  await page.keyboard.press("Enter");
  await type(page, "launch shuttle");
  await page.keyboard.press("y");
  await expect(page.locator("#room")).toHaveText("Last Seat");
  await expect(page.locator("#log")).toContainText("What do I tell them about you?");
});
