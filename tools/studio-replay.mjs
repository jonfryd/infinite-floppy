/** Play the certified routes with a real keyboard and solve the final puzzle
 * using only the player's transcript. Timing and offline display audits share this path. */
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { deduce } from "../packages/verify/src/deduction.ts";

export async function start(page) {
  await page.waitForSelector("#enter:focus");
  await page.keyboard.press("Escape");
  await page.waitForSelector("#command:focus");
  await page.waitForSelector('canvas[data-scene="arrival"]');
  await page.evaluate(async () => {
    await document.fonts.ready;
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  });
}

export async function exercise(page, folder, { onEnding, onFirstRoute } = {}) {
  const { routes } = JSON.parse(await readFile(join(folder, "proof.json"), "utf8"));
  assert.equal(Object.keys(routes).length, 6);
  let previous = [];
  const verified = [];
  let puzzle;
  for (const [name, route] of Object.entries(routes)) {
    if (previous.length) {
      if (JSON.stringify(previous.slice(0, -1)) === JSON.stringify(route.slice(0, -1))) {
        await page.keyboard.insertText("undo");
        await page.keyboard.press("Enter");
        await page.waitForSelector('canvas[data-scene="finale"]');
      } else {
        await page.reload();
        await start(page);
        previous = [];
      }
    }
    for (const command of previous.length ? route.slice(-1) : route) {
      let typed = command;
      if (
        /^(choose|set) /i.test(command) &&
        (await page.locator('canvas[data-scene="trial"]').count())
      ) {
        const solution = deduce(await page.locator("#log").innerText());
        puzzle = solution.puzzle;
        typed = solution.command;
      }
      if (onFirstRoute && !verified.length) await onFirstRoute(typed);
      await page.keyboard.insertText(typed);
      await page.keyboard.press("Enter");
    }
    await page.waitForSelector('#heading:text-is("Final choice")');
    await page.keyboard.press("Enter");
    await page.waitForSelector("#log .credits");
    assert.equal(await page.locator("canvas").getAttribute("data-scene"), name.split("_")[0]);
    if (onEnding) await onEnding(name);
    previous = route;
    verified.push(name);
  }
  assert.ok(puzzle, "No puzzle deductions performed.");
  return { routes_tested: verified.length, puzzle };
}
