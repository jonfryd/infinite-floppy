import test from "node:test";
import assert from "node:assert/strict";
import { begin, restore, save, undo, vocabulary } from "@floppy/core";
import { uiCommand } from "@floppy/parser";
import { fixture, loadDirectory } from "../packages/verify/src/fixture.ts";
import { play } from "../packages/verify/src/proof.ts";
import proof from "../games/neptune/proof.json" with { type: "json" };
import romance from "../benchmarks/showcase/romance/proof.json" with { type: "json" };
import christmas from "../benchmarks/showcase/christmas/proof.json" with { type: "json" };

test("Vocabulary queries are whole-line controls, never game actions", () => {
  assert.equal(uiCommand("  VeRbS? "), "verbs");
  assert.equal(uiCommand("ACTIONS!"), "actions");
  for (const text of ["actions now", "verbs; undo", "actions\n", "verbs on"]) {
    assert.equal(uiCommand(text), undefined);
  }
});

test("ACTIONS respects clues, inventory, visibility and numeric gates without revealing answers", () => {
  const g = fixture("neptune");
  const route = proof.routes.rescue;
  const before = (command: string) => {
    const index = route.indexOf(command);
    assert.ok(index >= 0);
    return play(g, route.slice(0, index));
  };
  assert.equal(vocabulary(g, begin(g, 317), "actions"), "Try here  ·  EXAMINE  ·  READ");
  const empty = play(g, ["n", "w", "n", "x diagram"]);
  assert.doesNotMatch(vocabulary(g, empty, "actions"), /USE|PULL/);
  assert.match(vocabulary(g, empty, "verbs"), /PULL/);
  const wired = before("pull breaker");
  assert.match(vocabulary(g, wired, "actions"), /PULL/);
  assert.doesNotMatch(vocabulary(g, wired, "actions"), /USE|JUMPER|BREAKER/);
  assert.doesNotMatch(
    vocabulary(g, before("ask elena about lullaby"), "actions"),
    /TAKE|KEY|ELENA|LULLABY/,
  );
  assert.match(vocabulary(g, before("take key"), "actions"), /TAKE/);
  const dish = before("set dish to 217");
  assert.match(vocabulary(g, dish, "actions"), /SET/);
  assert.doesNotMatch(vocabulary(g, dish, "actions"), /DISH|217|LOCK|BROADCAST/);
  assert.match(vocabulary(g, before("lock dish"), "actions"), /LOCK/);
  assert.doesNotMatch(vocabulary(g, before("read manifest"), "verbs"), /SIGNAL|LAUNCH|BROADCAST/);
  const choice = before("signal tug");
  assert.match(vocabulary(g, choice, "verbs"), /BROADCAST/);
  assert.doesNotMatch(vocabulary(g, choice, "actions"), /BROADCAST|TUG|SHUTTLE/);
  assert.match(vocabulary(g, play(g, route), "actions"), /UNDO/);
});

test("The Trial learns PASS from the coach but offers only the currently playable moves", () => {
  const g = fixture("trial");
  const practice = play(g, ["north"]);
  assert.equal(vocabulary(g, practice, "verbs"), "Discovered  ·  PRACTICE");
  assert.doesNotMatch(vocabulary(g, practice, "actions"), /PASS|SHOOT/);
  const advice = play(g, ["talk to coach"]);
  assert.match(vocabulary(g, advice, "verbs"), /PASS/);
  assert.doesNotMatch(vocabulary(g, advice, "actions"), /PASS/);
  assert.match(vocabulary(g, play(g, ["n", "practice"], advice), "actions"), /SHOOT/);
});

test("VERBS follows the active story and quoted instructions, never guesses or abandoned branches", () => {
  const g = loadDirectory("benchmarks/showcase/romance");
  const route = romance.routes.first;
  const index = route.indexOf("examine diagram");
  const before = play(g, route.slice(0, index));
  const result = play(g, ["x diagram"], before);
  const after = play(g, ["close curtain"], result);
  const record = save(g, "digest", after);
  assert.doesNotMatch(vocabulary(g, before, "verbs"), /DRAW|PRESS|KISS/);
  assert.match(vocabulary(g, result, "verbs"), /DRAW.*PRESS/);
  assert.match(vocabulary(g, result, "actions"), /DRAW/);
  assert.doesNotMatch(vocabulary(g, result, "actions"), /PRESS|CURTAIN|SHUTTER/);
  assert.match(vocabulary(g, after, "actions"), /PRESS/);
  assert.doesNotMatch(vocabulary(g, after, "actions"), /DRAW/);
  assert.equal(save(g, "digest", after), record);
  const restored = restore(g, "digest", record);
  assert.ok(restored.ok);
  assert.equal(vocabulary(g, restored.session, "verbs"), vocabulary(g, after, "verbs"));
  const back = undo(undo(restored.session));
  assert.equal(vocabulary(g, back, "verbs"), vocabulary(g, before, "verbs"));
  assert.doesNotMatch(vocabulary(g, play(g, ["west"], back), "verbs"), /DRAW|PRESS/);
  const forged = {
    ...before,
    entries: before.entries.map((e) => ({ ...e, original: "press shutter" })),
  };
  assert.doesNotMatch(vocabulary(g, forged, "verbs"), /PRESS/);
  const deciding = play(g, route.slice(0, -1));
  assert.match(vocabulary(g, deciding, "verbs"), /KISS GOODNIGHT/);
  assert.doesNotMatch(vocabulary(g, undo(deciding), "verbs"), /KISS|PLAN ANOTHER DATE/);
});

test("ACTIONS drops a solved puzzle even when its wrong answers still have responses", () => {
  const g = loadDirectory("benchmarks/showcase/romance");
  const route = romance.routes.first;
  const solved = play(g, route.slice(0, route.indexOf("choose seagull") + 1));
  assert.match(vocabulary(g, undo(solved), "actions"), /CHOOSE/);
  assert.doesNotMatch(vocabulary(g, solved, "actions"), /CHOOSE/);
  assert.match(vocabulary(g, solved, "verbs"), /CHOOSE/);
});

test("ACTIONS hides embedded targets in standalone phrases", () => {
  const g = loadDirectory("benchmarks/showcase/christmas");
  const route = christmas.routes.first;
  const index = route.indexOf("examine doorknob");
  assert.ok(index >= 0);
  const gate = play(g, route.slice(0, index + 1));
  assert.match(vocabulary(g, gate, "actions"), /BUILD …/);
  assert.doesNotMatch(vocabulary(g, gate, "actions"), /ALARM|BELLS|DOORKNOB|GAVIN/);
  assert.doesNotMatch(vocabulary(g, undo(gate), "verbs"), /BUILD/);
});
