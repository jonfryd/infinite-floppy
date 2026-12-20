import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { begin, view } from "@floppy/core";
import { loadDirectory } from "../../packages/verify/src/fixture.ts";
import { deduce } from "../../packages/verify/src/deduction.ts";
import { play } from "../../packages/verify/src/proof.ts";
import { measureCommands } from "../browser/latency.ts";
import { type, run } from "../browser/support.ts";

async function open(page: Page, url: string) {
  await page.goto(url);
  await expect(page.locator("#enter")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator("#command")).toBeFocused();
  await page.evaluate(() => document.fonts.ready);
}

test("standalone Return starts the disk and music even when the page loses button focus", async ({
  page,
  context,
}) => {
  await context.setOffline(true);
  await page.addInitScript(() => {
    const start = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function (...args) {
      if (this.loop) Object.assign(window, { score: this.context });
      return start.apply(this, args);
    };
  });
  await page.goto(pathToFileURL("playtest/Romance.html").href);
  const blur = () => page.evaluate(() => (document.activeElement as HTMLElement).blur());
  await expect(page.locator("#enter")).toBeFocused();
  await blur();
  await page.keyboard.down("Enter");
  await page.keyboard.down("Enter");
  await page.keyboard.up("Enter");
  await expect(page.locator("#box")).toBeVisible({ timeout: 1500 });
  await expect
    .poll(() =>
      page.evaluate(() => {
        const ctx = (window as Window & { score?: AudioContext }).score;
        return ctx?.state === "running" && ctx.currentTime > 0;
      }),
    )
    .toBe(true);
  await page.locator("#box-settings").focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#panel")).toBeVisible();
  await page.keyboard.press("Escape");
  await blur();
  await page.keyboard.press("NumpadEnter");
  await expect(page.locator("#command")).toBeFocused();
});

test("Offline vocabulary separates learned commands from the next usable verb", async ({
  page,
  context,
}) => {
  await context.setOffline(true);
  await open(page, pathToFileURL("playtest/Romance.html").href);
  const { routes } = JSON.parse(readFileSync("benchmarks/showcase/romance/proof.json", "utf8"));
  const speech = page.locator("#announcement");
  await run(page, routes.first.slice(0, routes.first.indexOf("examine diagram")));
  await type(page, "verbs");
  await expect(speech).not.toHaveText(/DRAW|PRESS|KISS/);
  await run(page, ["x diagram", "verbs"]);
  await expect(speech).toHaveText(/DRAW.*PRESS/);
  await type(page, "actions");
  await expect(speech).toHaveText(/DRAW/);
  await expect(speech).not.toHaveText(/PRESS|CURTAIN|SHUTTER/);
  await run(page, ["draw curtain", "actions"]);
  await expect(speech).toHaveText(/PRESS/);
  await run(page, ["undo", "undo", "verbs"]);
  await expect(speech).not.toHaveText(/DRAW|PRESS/);
  await expect(page.locator("#command")).toBeFocused();
});

for (const [genre, filename] of Object.entries({
  romance: "Romance.html",
  fantasy: "High-Fantasy.html",
  christmas: "Christmas-2026.html",
})) {
  const disk = "benchmarks/showcase/" + genre;
  const game = loadDirectory(disk);
  const proof = JSON.parse(readFileSync(disk + "/proof.json", "utf8")) as {
    routes: Record<string, string[]>;
  };
  const url = pathToFileURL("playtest/" + filename).href;
  for (const [name, route] of Object.entries(proof.routes)) {
    test(genre + " · standalone · " + name, async ({ page, context, browserName }, info) => {
      const traffic: string[] = [],
        errors: string[] = [];
      page.on("pageerror", (err) => errors.push(err.message));
      page.on("request", (r) => {
        if (![url].includes(r.url()) && !/^(data:|blob:)/.test(r.url())) traffic.push(r.url());
      });
      await context.setOffline(true);
      await open(page, url);
      await expect(page.locator("canvas")).toHaveAttribute("data-scene", "arrival");
      let session = begin(game, 317);
      for (const [i, cmd] of route.entries()) {
        // Derive the last solution from the actual displayed text.
        if (session.state.room === "trial" && /^(choose|set) /i.test(cmd)) {
          const { command } = deduce(await page.locator("#log").innerText());
          expect(command).toBe(cmd.toLowerCase());
        }
        await type(page, cmd);
        if (i === route.length - 1) {
          await expect(page.locator("#heading")).toHaveText("Final choice");
          await page.keyboard.press("Escape");
          await expect(page.locator("#command")).toBeFocused();
          await expect(page.locator("canvas")).toHaveAttribute("data-scene", "finale");
          await type(page, cmd);
          await page.keyboard.press("Enter");
        }
        session = play(game, [cmd], session);
        const current = view(game, session.state);
        await expect(page.locator("#room")).toHaveText(current.ending ?? current.name);
        await expect(page.locator("canvas")).toHaveAttribute("data-scene", current.scene);
        for (const e of session.entries.at(-1)!.events) {
          if (e.kind === "text") await expect(page.locator("#log")).toContainText(e.text);
        }
      }
      expect(session.state.ending).toBe(name.split("_")[0]);
      if (browserName === "chromium" && name === "first")
        await page.screenshot({ path: info.outputPath(genre + ".png") });
      for (const [width, height] of [
        [1440, 900],
        [1280, 720],
        [1024, 768],
        [1920, 1080],
      ] as const) {
        await page.setViewportSize({ width, height });
        await expect(page.locator("#log .command + .text").last()).toBeInViewport({ ratio: 0.99 });
        await expect(page.locator("#log .credits")).toBeInViewport({ ratio: 0.99 });
        await expect(page.locator("#log p").last()).toBeInViewport({ ratio: 0.99 });
        await expect(page.locator("#command")).toBeInViewport({ ratio: 0.99 });
        await expect(page.locator("#command")).toBeFocused();
      }
      await type(page, "undo");
      await expect(page.locator("canvas")).toHaveAttribute("data-scene", "finale");
      expect(traffic).toEqual([]);
      expect(errors).toEqual([]);
    });
  }

  test(genre + " · offline command latency", async ({ page, context, browser }, info) => {
    await context.setOffline(true);
    await open(page, url);
    const [out, connection] = Object.entries(game.rooms[game.startRoom]!.exits)[0]!;
    const [back] = Object.entries(game.rooms[connection.target]!.exits).find(
      ([, exit]) => exit.target === game.startRoom,
    )!;
    const letter = "read " + game.entities.letter!.name;
    const lap = [out, "l", "exits", "i", back, letter, "look", "exits", "i", "l"];
    await run(page, [letter, ...lap]);
    await expect(page.locator("canvas")).toHaveAttribute("data-scene", "arrival");
    await measureCommands(page, browser, info, lap);
  });

  test(genre + " · Studio download and separate manual save", async ({ page, context, browserName }) => {
    const { id } = JSON.parse(readFileSync(disk + "/receipt.json", "utf8"));
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));
    await page.goto("/");
    await page.locator("#library").click();
    const sample = page.locator('#list button[data-id="' + id + '"]');
    const genreLabel = game.presentation!.genre!;
    await expect(sample).toContainText(genreLabel);
    await sample.click();
    await expect(page.locator("#play")).toBeFocused();
    await expect(page.locator("#genre")).toHaveText(genreLabel);
    await expect(page.locator("#price")).toContainText("GPU");
    await expect(page.locator("#receipt")).toHaveAttribute("href", "/api/jobs/" + id);
    await expect(page.locator("#package")).toHaveAttribute("href", "/disks/" + id + "/package.zip");
    const archive = await page.request.get("/disks/" + id + "/package.zip");
    expect(archive.headers()["content-type"]).toBe("application/zip");
    expect((await archive.body()).includes(readFileSync(disk + "/game.json"))).toBe(true);
    const file = await page.request.get("/disks/" + id + "/play.html?download=true");
    expect(file.headers()["content-disposition"]).toContain("attachment");
    expect((await file.body()).equals(readFileSync("playtest/" + filename))).toBe(true);
    await page.keyboard.press("Enter");
    await expect(page.locator("#enter")).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.locator("#disk")).toHaveText(game.title);
    await page.keyboard.press("Enter");
    await page.keyboard.press("Escape");
    await expect(page.locator("#command")).toBeFocused();
    const prefix = proof.routes.first!.slice(0, 6);
    await run(page, prefix);
    await type(page, "save");
    await expect(page.locator("#log")).toContainText("Saved to the manual slot.");
    const fresh = await context.newPage();
    await open(fresh, page.url());
    await type(fresh, "load");
    await expect(fresh.locator("#options button").first()).toHaveText(/Manual/);
    await fresh.keyboard.press("Enter");
    await fresh.keyboard.press("Enter");
    const { state } = play(game, prefix);
    await expect(fresh.locator("#room")).toHaveText(view(game, state).name);
    await type(fresh, "hint");
    await expect(fresh.locator("#log")).toContainText(/hint/i);
    await fresh.close();
    expect(errors, browserName).toEqual([]);
  });
}
