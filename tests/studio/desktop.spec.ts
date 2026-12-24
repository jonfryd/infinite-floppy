import { readFileSync } from "node:fs";
import { test, expect } from "@playwright/test";

test("Studio · browse, edit, submit, reconnect and cancel without a GPU", async ({ page }) => {
  // Only the GPU job is simulated here. The live benchmark drives this path
  // with the real author, illustrator and worker.
  let active: string | null = null;
  let prompt = "";
  let freedom = 20;
  let preview: { place: string; line: string; image?: string } | undefined;
  const id = "a".repeat(32);
  await page.route("**/api/studio", async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), installed: true, active } });
  });
  const reply = () => ({
    id,
    prompt,
    freedom,
    status: active ? "running" : "cancelled",
    stage: "Writing",
    elapsed_seconds: 42,
    progress: 35,
    preview,
  });
  await page.route("**/api/jobs", async (route) => {
    active = id;
    prompt = route.request().postDataJSON().prompt;
    freedom = route.request().postDataJSON().freedom;
    await route.fulfill({ json: reply(), status: 202 });
  });
  await page.route("**/api/jobs/" + id, (route) => route.fulfill({ json: reply() }));
  await page.route("**/api/jobs/" + id + "/cancel", (route) => {
    active = null;
    return route.fulfill({ json: { cancelling: true }, status: 202 });
  });
  await page.goto("/");
  await expect(page.locator("#submit")).toBeEnabled();
  const slider = page.getByRole("slider", { name: "Creative freedom" });
  await expect(slider).toHaveValue("20");
  await slider.press("End");
  await expect(page.locator("#amount")).toHaveText("100%");
  await slider.press("Home");
  await expect(slider).toHaveValue("0");
  await expect(slider).toHaveAttribute("aria-valuetext", /Follow your brief/);
  await slider.press("ArrowRight");
  await expect(slider).toHaveValue("1");
  await slider.fill("75");
  await page.locator('[data-genre="christmas"]').click();
  await expect(page.locator("#prompt")).toHaveValue(/Christmas Eve 2026/);
  const custom = "A stranger on the last ferry. <strong>Independent.</strong>";
  await page.locator("#prompt").fill(custom);
  await page.keyboard.press("Control+Enter");
  await expect(page.locator("#premise")).toHaveText(custom);
  expect(freedom).toBe(75);
  await expect(page.locator("#premise strong")).toHaveCount(0);
  await expect(page.locator("#elapsed")).toHaveText("0:42");
  preview = { place: "Pier", line: "The tide leaves <b>a note</b>." };
  await page.reload();
  await expect(page.locator("#working")).toBeVisible();
  await expect(page.locator("#setting")).toContainText("75%");
  await expect(page.locator("#place")).toHaveText("Pier");
  await expect(page.locator("#excerpt")).toHaveText(preview.line);
  await expect(page.locator("#excerpt b")).toHaveCount(0);
  await expect(page.locator("#frame")).toBeHidden();
  preview.image = readFileSync("benchmarks/showcase/romance/assets/arrival.png").toString("base64");
  await expect(page.locator("#frame")).toBeVisible();
  await expect
    .poll(() => page.locator("#frame").evaluate((img: HTMLImageElement) => img.naturalWidth))
    .toBe(320);
  for (const width of [320, 780, 1280]) {
    await page.setViewportSize({ width, height: 800 });
    expect(await page.locator("#frame").evaluate((img) => img.clientWidth)).toBeGreaterThan(115);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
  await page.locator("#library").click();
  await expect(page.locator("#shelf")).toBeVisible();
  await page.locator("#new").click();
  await page.locator("#cancel").click();
  await expect(page.locator("#prompt")).toBeFocused();
  await expect(page.locator("#prompt")).toHaveValue(custom);
  await expect(slider).toHaveValue("75");
});

test("Studio · tell disks with the same title apart without guessing older settings", async ({
  page,
}) => {
  await page.route("**/api/studio", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    const sample = data.disks[0];
    const disk = { ...sample, sample: false };
    const disks = [sample, { ...disk, freedom: 0 }, { ...disk, freedom: 85 }];
    await route.fulfill({ response, json: { ...data, disks } });
  });
  await page.goto("/");
  await page.locator("#library").click();
  const labels = page.locator("#list small");
  await expect(labels.nth(0)).toContainText("Sample");
  await expect(labels.nth(0)).not.toContainText("% freedom");
  await expect(labels.nth(1)).toContainText("0% freedom");
  await expect(labels.nth(2)).toContainText("85% freedom");
});

test("Studio · starters and disk box fit a narrow screen", async ({ page }) => {
  await page.goto("/");
  for (const width of [320, 375, 760, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    await page.evaluate(() => document.fonts.ready);
    for (const id of ["new", "library"]) {
      await page.locator("#" + id).click();
      if (id === "new") await page.locator("#freedom").fill("100");
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }
  }
});
