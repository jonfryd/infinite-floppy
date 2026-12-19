import { readFileSync } from "node:fs";
import { build } from "esbuild";
import { test, expect, openDisk, type } from "./support.ts";
import { trace } from "./parity.ts";
import { begin, view } from "@floppy/core";
import { fixture } from "../../packages/verify/src/fixture.ts";
import { play } from "../../packages/verify/src/proof.ts";
import proof from "../../games/neptune/proof.json" with { type: "json" };
import trial from "../../games/trial/proof.json" with { type: "json" };

const g = fixture("neptune");

test("C01 | replay every route twice in Node and this browser", async ({ page }) => {
  const code = await build({
    entryPoints: ["tests/browser/parity.ts"],
    bundle: true,
    format: "iife",
    write: false,
    globalName: "parity",
  });
  await page.addScriptTag({ content: code.outputFiles[0]!.text });
  for (const [name, report] of [
    ["neptune", proof],
    ["trial", trial],
  ] as const) {
    const json = readFileSync("games/" + name + "/game.json", "utf8");
    for (const lines of Object.values(report.routes)) {
      const expected = trace(json, lines, 317);
      for (let i = 0; i < 2; i++) {
        const actual = await page.evaluate(
          ({ json, lines }) => {
            const { parity } = window as unknown as { parity: { trace: typeof trace } };
            return parity.trace(json, lines, 317);
          },
          { json, lines },
        );
        expect(actual).toBe(expected);
        expect(trace(json, lines, 317)).toBe(expected);
      }
    }
  }
});

for (const [ending, commands] of Object.entries(proof.routes)) {
  test("U01 | keys only · " + ending, async ({ page, context, browserName }, info) => {
    const offline = ending === "rescue" && browserName === "chromium";
    const silent = ending.endsWith("_confided");
    if (silent) await page.emulateMedia({ reducedMotion: "reduce" });
    await openDisk(page);
    if (offline) {
      await expect(page.locator("html")).toHaveAttribute("data-offline", "ready");
      const cache = await page.evaluate(async () => {
        const keys = await caches.keys();
        const match = keys.find((k) => k.startsWith("infinite-floppy-"))!;
        const stored = await caches.open(match);
        return (await stored.keys()).map((r) => new URL(r.url).pathname);
      });
      expect(cache.filter((path) => path.endsWith(".png"))).toHaveLength(
        Object.keys(g.assets.scenes).length,
      );
      expect(cache).toContain("/index.html");
      await context.setOffline(true);
      await page.reload();
      await expect(page.locator("canvas")).toHaveAttribute("data-scene", "title");
      await expect(page.locator("#enter")).toBeFocused();
    }
    await page.keyboard.press("Enter");
    await expect(page.locator("#start")).toBeFocused();
    if (silent) {
      await page.keyboard.press("F2");
      await page.keyboard.press("Enter");
      await page.keyboard.press("Tab");
      await page.keyboard.press("Enter");
      const options = page.locator("#options");
      await expect(options).toContainText("Music / Off");
      await expect(options).toContainText("Sound effects / Off");
      await page.keyboard.press("Escape");
    }
    await page.keyboard.press("Enter");
    if (!silent) {
      await expect(page.locator("#intro")).toBeVisible();
      if (ending !== "rescue") await page.keyboard.press("Escape");
    }
    await expect(page.locator("#command")).toBeFocused();
    const log = page.locator("#log"),
      canvas = page.locator("canvas");
    let session = begin(g, 317);
    for (const [i, line] of commands.entries()) {
      const final = i === commands.length - 1;
      const before = final ? await log.innerText() : "";
      await type(page, line);
      if (final) {
        await expect(page.locator("#heading")).toHaveText("Final transmission");
        await expect(log).toHaveText(before, { useInnerText: true });
        await page.keyboard.press("Escape");
        await expect(page.locator("#command")).toBeFocused();
        expect(await log.innerText()).toBe(before);
        await type(page, line);
        await page.keyboard.press(silent ? "y" : "Enter");
      }
      session = play(g, [line], session);
      const current = view(g, session.state);
      await expect(page.locator("#room")).toHaveText(current.ending ?? current.name);
      await expect(canvas).toHaveAttribute("data-scene", current.scene);
      const text = session.entries.at(-1)!.events.filter((e) => "text" in e);
      for (const row of text) await expect(log).toContainText(row.text);
    }
    await expect(log.locator(".credits")).toContainText("End of disk");
    await expect(log.locator(".credits")).toBeInViewport({ ratio: 0.99 });
    await expect(log.locator("p").last()).toBeInViewport({ ratio: 0.99 });
    await expect(page.locator("#latest")).toBeHidden();
    await expect(page.locator("#command")).toBeFocused();
    await expect(page.locator("html")).toHaveAttribute("data-offline", "ready");
    if (browserName === "chromium" && !silent)
      await page.screenshot({ path: info.outputPath(ending + ".png") });
    await type(page, "undo");
    await expect(log.locator(".credits")).toHaveCount(0);
    await expect(canvas).toHaveAttribute("data-scene", ending.startsWith("expose") ? "radio" : "dock");
  });
}
