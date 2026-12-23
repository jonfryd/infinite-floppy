/** Find one ending with no access to the game, map, proof or internal state.
 * Follow the Field Guide, destination in the second hint and exact third hint. */
import assert from "node:assert/strict";

export async function followHints(page) {
  await page.keyboard.press("F1");
  await page.waitForSelector("#content dt");
  const terms = await page.locator("#content dt").allTextContents();
  assert.ok(terms.includes("HINT") && terms.includes("EXITS"));
  const movement = terms.find((term) => /^[A-Z]+ N$/.test(term))?.slice(0, -2) ?? "GO";
  await page.keyboard.press("Enter");
  await page.waitForSelector("#command:focus");

  const visited = new Set();
  const objectives = new Set();
  let moves = 0;
  const room = () => page.locator("#room").textContent();
  async function type(command) {
    await page.keyboard.insertText(command);
    await page.keyboard.press("Enter");
    return page.locator("#log p:last-child").textContent();
  }

  // Explore again for each hint. A new action may have opened a locked exit.
  // Studio maps have two-way paths, so we can backtrack using named exits.
  async function explore(destination, seen = new Set()) {
    const here = await room();
    visited.add(here);
    if (here === destination) return true;
    seen.add(here);
    const ways = (await type("EXITS"))
      .split(/\s*·\s*/)
      .filter((exit) => !exit.endsWith("(locked)"))
      .map((exit) => exit.split(" → "));
    ways.sort((a, b) => Number(b[1] === destination) - Number(a[1] === destination));
    for (const [direction, name] of ways) {
      if (!name || seen.has(name)) continue;
      await type(movement + " " + direction);
      moves++;
      assert.equal(await room(), name);
      if (await explore(destination, seen)) return true;
      await type("GO TO " + here);
      moves++;
      assert.equal(await room(), here);
    }
    return false;
  }

  while (objectives.size < 32) {
    const nudge = await type("HINT");
    const focus = await type("HINT");
    const exact = await type("HINT");
    assert.ok(nudge && focus.includes("·") && exact, "Incomplete hint ladder");
    const destination = focus.split("·")[0].trim();
    const key = destination + " · " + exact;
    assert.ok(!objectives.has(key), "Hint repeated without progress at " + key);
    objectives.add(key);
    assert.ok(await explore(destination), "No open route to " + destination);
    const choices = exact.split(" / ");
    await type(choices[0]);
    if (choices.length === 3) {
      await page.waitForSelector('#heading:text-is("Final choice")');
      await page.keyboard.press("Enter");
      await page.waitForSelector("#log .credits");
      return { movement, rooms: visited.size, objectives: objectives.size, moves };
    }
  }
  assert.fail("Still no ending after following 32 hints");
}
