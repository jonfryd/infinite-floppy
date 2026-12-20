import { test, expect, openDisk, startGame, run, type } from "./support.ts";
import type { Page } from "@playwright/test";
import proof from "../../games/neptune/proof.json" with { type: "json" };

test("U02 | menu arrows follow the grid with only one gold choice under a parked pointer", async ({
  page,
}) => {
  await startGame(page);
  const key = (k: string) => page.keyboard.press(k);
  const selected = page.locator("#options button:focus");
  await key("Escape");
  await page.getByRole("button", { name: "Export save" }).hover();
  await expect(page.getByRole("button", { name: "Import save" })).toBeVisible();
  await key("ArrowRight");
  await expect(selected).toHaveText("Field guide");
  const gold = await selected.evaluate((el) => getComputedStyle(el).backgroundColor);
  await expect(
    page
      .locator("#options button")
      .evaluateAll(
        (buttons, color) =>
          buttons.filter((b) => getComputedStyle(b).backgroundColor === color).map((b) => b.textContent),
        gold,
      ),
  ).resolves.toEqual(["Field guide"]);
  await key("ArrowDown");
  await expect(selected).toHaveText("History");
  await key("ArrowLeft");
  await expect(selected).toHaveText("Undo");
  await key("ArrowUp");
  await expect(selected).toHaveText("Resume");
  await key("ArrowUp");
  await expect(selected).toHaveText("Settings");
  await key("Enter");
  await expect(page.locator("#heading")).toHaveText("Settings");
  await key("Escape");
  await page.setViewportSize({ width: 420, height: 720 });
  await key("ArrowRight");
  await expect(selected).toHaveText("Field guide");
  await key("ArrowLeft");
  await expect(selected).toHaveText("Resume");
  await key("Enter");
  await expect(page.locator("#command")).toBeFocused();
});

test("U02 | vertical menu navigation skips disabled cells without changing columns", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await startGame(page);
  await page.keyboard.press("F2");
  await page.keyboard.press("ArrowDown");
  await expect(page.locator("#options button:focus")).toHaveText(/CRT scanlines/);
  await page.keyboard.press("ArrowDown");
  await expect(page.locator("#options button:focus")).toHaveText(/Music/);
});

test("U01 | disk moves into the drive, Escape cancels every pending frame and cue", async ({ page }) => {
  await openDisk(page);
  await page.evaluate(() => {
    const start = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...args) {
      if (!this.loop) document.documentElement.dataset.cue = "played";
      return start.apply(this, args);
    };
  });
  await page.clock.install({ time: new Date("2026-12-19T13:00:00Z") });
  await page.clock.pauseAt(new Date("2026-12-19T13:01:00Z"));
  const key = (k: string) => page.keyboard.press(k);
  await key("Enter");
  await key("Escape");
  await expect(page.locator("#enter")).toBeFocused();
  await key("Enter");
  await key("Enter");
  const canvas = page.locator("canvas");
  await expect(canvas).toHaveAttribute("data-scene", "drive");
  await expect(page.locator("#skip")).toBeFocused();
  const frames = new Set<string>();
  for (const ms of [100, 350, 125, 125]) {
    await page.clock.runFor(ms);
    frames.add(await canvas.evaluate((c) => (c as HTMLCanvasElement).toDataURL()));
  }
  expect(frames.size).toBe(4);
  await key("Escape");
  await expect(page.locator("#command")).toBeFocused();
  await run(page, ["n", "x map"]);
  await page.clock.runFor(2500);
  await expect(page.locator("#room")).toHaveText("Central Hub");
  await expect(page.locator("#log")).toContainText("› x map");
  await expect(page.locator("html")).not.toHaveAttribute("data-cue", "played");
  await expect(canvas).toHaveAttribute("data-scene", "hub");
  await expect(page.locator("#command")).toBeFocused();
});

test("P01/U02 | ambiguity, draft recall, scrollback, live region, composition and focus", async ({
  page,
}) => {
  await startGame(page);
  const key = (s: string) => page.keyboard.press(s);
  const input = page.getByRole("textbox", { name: "Command" }),
    speech = page.locator("#announcement"),
    log = page.locator("#log");
  await expect(speech).toHaveAttribute("aria-live", "polite");
  await type(page, "x display");
  await expect(speech).toContainText("Which do you mean?");
  await key("Escape");
  await expect(speech).toContainText("Cancelled");
  await expect(page.getByRole("dialog")).toBeHidden();
  await type(page, "x display");
  await type(page, "clock");
  await expect(speech).toContainText("Just the clock");
  await type(page, "x display");
  await type(page, "1");
  await expect(speech).toContainText("paper");
  await type(page, "x display");
  await type(page, "n");
  await expect(page.locator("#room")).toHaveText("Central Hub");
  await type(page, "undo");
  await expect(page.locator("#room")).toHaveText("Observation Deck");
  await type(page, "undo");
  await expect(speech).toContainText("Nothing to undo");

  await run(page, ["i", "l", "exits", "help"]);
  await page.keyboard.type("read ter");
  await key("ArrowUp");
  await expect(input).toHaveValue("help");
  await key("ArrowUp");
  await expect(input).toHaveValue("exits");
  await key("ArrowDown");
  await key("ArrowDown");
  await expect(input).toHaveValue("read ter");
  await key("PageUp");
  await expect(input).toHaveValue("read ter");
  const pos = await log.evaluate((e) => e.scrollTop);
  await page.keyboard.type("minal");
  await input.dispatchEvent("compositionstart");
  await key("Enter");
  await expect(input).toHaveValue("read terminal");
  await input.dispatchEvent("compositionend");
  await key("Enter");
  await expect(speech).toContainText("Captain Vale");
  expect(await log.evaluate((e) => e.scrollTop)).toBeCloseTo(pos, 0);
  await key("PageDown");
  await expect(input).toBeFocused();
  await key("Escape");
  await expect(page.locator("#heading")).toHaveText("Paused");
  await expect(page.locator("#content")).toContainText("Turn 1");
  await key("Tab");
  await expect(page.getByRole("button", { name: "Field guide" })).toBeFocused();
  await key("Shift+Tab");
  await expect(page.getByRole("button", { name: "Resume" })).toBeFocused();
  await key("Escape");
  await expect(input).toBeFocused();
  await type(page, "history");
  await expect(page.locator("#content")).toContainText("Captain Vale");
  await key("Escape");
  await expect(input).toBeFocused();
  await key("F1");
  await expect(page.locator("#heading")).toHaveText("Field guide");
  await key("Escape");
  await expect(input).toBeFocused();
});

test("Field Guide vocabulary is free, preserves clarifications and never advances hints", async ({
  page,
}) => {
  await startGame(page);
  const speech = page.locator("#announcement");
  await page.keyboard.press("F1");
  await expect(page.locator("#content")).toHaveText(/ACTIONS.*VERBS/s);
  await page.keyboard.press("Escape");
  await type(page, "help");
  await expect(speech).toHaveText(/ACTIONS.*VERBS/s);
  await run(page, ["hint", "x display", "AcTiOnS?"]);
  await expect(speech).toHaveText(/EXAMINE.*READ/);
  await type(page, "verbs");
  await expect(speech).toContainText("No special verbs yet");
  await type(page, "clock");
  await expect(speech).toContainText("Just the clock");
  await type(page, "hint");
  await expect(speech).toContainText("workbench");
  await page.keyboard.press("Escape");
  await expect(page.locator("#content")).toContainText("Turn 0");
});

test("Hints are free and escalate for just the pending objective", async ({ page }) => {
  await startGame(page);
  const speech = page.locator("#announcement");
  for (const clue of ["conducts", "workbench", "TAKE JUMPER", "TAKE JUMPER"]) {
    await type(page, "hint");
    await expect(speech).toContainText(clue);
  }
  await run(page, ["north", "undo", "hint"]);
  await expect(speech).toContainText("TAKE JUMPER");
  await run(page, ["north", "west", "get jumper", "hint"]);
  await expect(speech).toContainText("contacts");
  await page.keyboard.press("Escape");
  await expect(page.locator("#content")).toContainText("Turn 3");
});

test("U02 | follow oversized answers unless the player is reviewing older text", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 320 });
  await startGame(page);
  const log = page.locator("#log");
  await type(page, "help");
  const latest = page.locator("#latest");
  await expect(latest).toHaveText("↓ More");
  await expect(latest).toBeVisible();
  await expect(log.locator("p").last()).toBeInViewport();
  await type(page, "i");
  await expect(latest).toBeHidden();
  await expect(log.locator("p").last()).toBeInViewport({ ratio: 0.99 });
  await run(page, proof.routes.expose_confided);
  await page.keyboard.press("Enter");
  await expect(latest).toHaveText("↓ More");
  await expect(latest).toBeVisible();
  await expect(log.locator(".credits")).not.toBeInViewport();
  await page.keyboard.press("Tab");
  await expect(latest).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(latest).toHaveText("↓ More");
  await page.keyboard.press("PageDown");
  await page.keyboard.press("PageDown");
  await expect(page.locator("#command")).toBeFocused();
  await expect(log.locator(".credits")).toBeInViewport({ ratio: 0.99 });
  await expect(log.locator("p").last()).toBeInViewport({ ratio: 0.99 });
});

test("U02 | reduced motion, system font, CRT and independent persistent preferences", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await startGame(page);
  const canvas = page.locator("canvas");
  const before = await canvas.evaluate((e) => (e as HTMLCanvasElement).toDataURL());
  await run(page, ["music off", "crt on", "look", "examine clock"]);
  await expect(page.locator("#art")).toHaveClass("crt");
  await expect(page.locator("html")).toHaveClass(/still/);
  await page.keyboard.press("F2");
  await expect(page.locator("#options button").nth(0)).toHaveAttribute("aria-pressed", "false");
  await expect(page.locator("#options button").nth(1)).toHaveAttribute("aria-pressed", "true");
  for (let i = 0; i < 3; i++) await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.locator("html")).toHaveClass(/system/);
  await expect(page.locator("#options button").nth(3)).toBeFocused();
  await expect(page.locator("#options button").nth(4)).toBeDisabled();
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  expect(await canvas.evaluate((e) => (e as HTMLCanvasElement).toDataURL())).toBe(before);
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/system/);
  await expect(page.locator("#art")).toHaveClass("crt");
  await page.keyboard.press("Escape");
  expect(await page.locator("#log").evaluate((e) => getComputedStyle(e).fontFamily)).toContain(
    "system-ui",
  );
  await type(page, "crt off");
  await expect(page.locator("#art")).not.toHaveClass("crt");
  await run(page, ["l", "l", "l", "l", "l", "read terminal"]);
  await page.keyboard.press("F2");
  for (let i = 0; i < 3; i++) await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await type(page, "x clock");
  await expect(page.locator("#log p").last()).toBeInViewport({ ratio: 0.99 });
  await expect(page.locator("#latest")).toBeHidden();
});

async function visiblePrompt(page: Page) {
  const metrics = await page.evaluate(() => {
    const input = document.querySelector("#command")!.getBoundingClientRect();
    const log = document.querySelector("#log")!;
    const css = getComputedStyle(log);
    const lines =
      (log.clientHeight - parseFloat(css.paddingTop) - parseFloat(css.paddingBottom)) /
      parseFloat(css.lineHeight);
    return {
      visible: input.top >= 0 && input.bottom <= window.innerHeight && input.width > 0,
      lines,
      wrap: log.scrollWidth <= log.clientWidth,
    };
  });
  expect(metrics.visible).toBe(true);
  expect(metrics.wrap).toBe(true);
  expect(metrics.lines).toBeGreaterThanOrEqual(4);
}
test("U02 | screenshots at each target and the equivalent 200% CSS viewports", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [w, h] of [
    [1440, 900],
    [1280, 720],
    [1024, 768],
    [720, 450],
    [640, 360],
    [512, 384],
  ] as const) {
    await page.setViewportSize({ width: w, height: h });
    await openDisk(page);
    const screenshot = async (name: string) =>
      page.screenshot({ path: info.outputPath(name + "-" + w + ".png") });
    await screenshot("title");
    await page.keyboard.press("Enter");
    await screenshot("box");
    await page.keyboard.press("Enter");
    await expect(page.locator("#command")).toBeFocused();
    await visiblePrompt(page);
    const scene = await page.locator("#art").boundingBox();
    const stage = await page.locator("#stage").boundingBox();
    if (w >= 1024) {
      expect(scene!.width).toBe(stage!.width);
      expect(scene!.width % 320).toBe(0);
    }
    if (w === 1440) expect(scene!.height / stage!.height).toBeCloseTo(0.6);
    await screenshot("deck");
    await type(page, "read terminal");
    await screenshot("read");
    await run(page, ["music off", "sound off", "help", "x".repeat(256), "x".repeat(257)]);
    await expect(page.locator("#announcement")).toContainText("256");
    await page.keyboard.type("partial command");
    await page.keyboard.press("PageUp");
    await visiblePrompt(page);
    await expect(page.locator("#command")).toHaveValue("partial command");
    await page.keyboard.press("PageDown");
    await visiblePrompt(page);
    await screenshot("long");
  }
});

test("Field guide pairs commands with descriptions and scrolls on narrow screens", async ({ page }) => {
  await startGame(page);
  await page.keyboard.press("F1");
  const content = page.locator("#content");
  await expect(content.locator("h3")).toHaveCount(4);
  await expect(content.locator("dt").first()).toHaveText("ACTIONS");
  await expect(content.locator("dd").first()).toContainText("verbs");
  await expect(content.getByText("RESTART", { exact: true })).toBeInViewport();
  await page.setViewportSize({ width: 420, height: 720 });
  await expect(content.getByText("RESTART", { exact: true })).not.toBeInViewport();
  await page.keyboard.press("ArrowDown");
  expect(await content.evaluate((el) => el.scrollTop)).toBeGreaterThan(0);
  await page.keyboard.press("End");
  await expect(content.getByText("RESTART", { exact: true })).toBeInViewport();
  await page.keyboard.press("Home");
  await expect(content.locator("dt").first()).toBeInViewport();
  await page.keyboard.press("Enter");
  await expect(page.locator("#command")).toBeFocused();
});
