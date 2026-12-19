import { test, expect, startGame, type, run } from "./support.ts";

// An exploratory game, deliberately independent of the verifier's solutions.
// Miss a clue, try things out of order, inspect scenery, and double back.
test("P01/U01 | solve after missed clues, wrong guesses and a change of heart", async ({
  page,
}, info) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await startGame(page);
  const speech = page.locator("#announcement"),
    canvas = page.locator("canvas");
  const say = async (line: string, pattern: RegExp) => {
    await type(page, line);
    await expect(speech, line).toContainText(pattern);
  };
  const scene = async (name: string) => {
    await expect(canvas).toHaveAttribute("data-scene", name);
    await expect(canvas).toHaveAccessibleName(/.+/);
    if (info.project.name === "chromium")
      await page.screenshot({ path: info.outputPath(name + ".png") });
  };
  await run(page, ["sound off", "music off"]);
  await say("look at scratches", /Mara/);
  await say("enter the dock", /No docking signal/);
  await type(page, "go hub");
  await say("east", /power/);
  await say("read cabinet", /workshop/);
  await type(page, "walk into the workshop");
  await say("examine rack", /file/);
  await run(page, ["grab the wire", "go power"]);
  await say("flip the switch", /Open circuit/);
  await say("use wire on the terminals", /diagram/);
  await say("read diagram", /finger/);
  await say("attach copper to black bypass terminals", /amber/);
  await say("attach copper to black bypass terminals", /already/);
  await say("i", /aren't carrying/);
  await say("pull breaker", /Lights/);
  await scene("power_lit");
  await type(page, "undo");
  await scene("power");
  await run(page, ["pull breaker", "go shop", "e"]);
  await scene("hub_lit");
  await type(page, "enter infirmary");
  await say("get key", /glass/i);
  await say("answer Elena", /song/);
  await say("ask Elena about Mara", /pulse/);
  await say("ask the doctor about the tug", /shielded/);
  await say("ask Elena for the missing line", /topic/);
  await run(page, ["go quarters", "look at photo", "x crew log", "s"]);
  await say("ask Elena for the missing line", /live/);
  await run(page, ["take the brass key", "w", "n"]);
  await say("insert key into keyhole", /console/);
  await say("reverse loop", /Listen/);
  await say("play tape", /pool eht esreveR/);
  await say("reverse loop", /observation deck/);
  await run(page, ["s", "s"]);
  await scene("deck_lit");
  await say("read the printout", /Vale/);
  await run(page, ["n", "e"]);
  await say("tell Elena about the scratches", /telling me/);
  await run(page, ["w", "n"]);
  await say("reverse tape", /drill/);
  await type(page, "go to antenna platform");
  await say("set dish to 37", /beacon/);
  await expect(speech).not.toContainText("180");
  await say("read the guide", /180/);
  await say("set the dish to 037°", /static/);
  await say("set the dish bearing to 0217 degrees", /217/);
  await say("lock the dish", /All three alive/);
  await scene("array_locked");
  await run(page, ["s", "s", "s"]);
  await scene("deck_open");
  await type(page, "e");
  await say("launch shuttle", /manifest/);
  await expect(page.getByRole("dialog")).toBeHidden();
  await say("x manifest", /BROADCAST EVIDENCE/);
  await expect(speech).toContainText("SIGNAL TUG");
  await expect(speech).toContainText("LAUNCH SHUTTLE");
  await expect(page.locator("#latest")).toBeHidden();
  await scene("dock");
  await type(page, "launch shuttle");
  await expect(page.getByRole("dialog")).toHaveAccessibleDescription(/escape alone/);
  await page.keyboard.press("Escape");
  await run(page, ["w", "n", "e"]);
  await say("ask Elena about the choice", /stations/);
  await run(page, ["w", "n", "send the fault log to Earth"]);
  await expect(page.getByRole("dialog")).toHaveAccessibleDescription(/rescue/);
  await page.keyboard.press("y");
  await scene("expose");
  await expect(speech).toContainText("You told me the truth");
  await expect(page.locator("#latest")).toBeHidden();
});
