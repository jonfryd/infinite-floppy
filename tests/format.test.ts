import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { compile, readJSON, type Game } from "@floppy/format";

const read = (game: string) => readFileSync("games/" + game + "/game.json", "utf8");
const source = read("neptune");

test("F01 | load both v0.1 packages, with immutable output", () => {
  for (const id of ["neptune", "trial"]) {
    const result = compile(read(id));
    if (!result.ok) assert.fail(JSON.stringify(result.errors));
    assert.equal(result.game.gameId, id);
    assert.ok(Object.isFrozen(result.game.rules[0]?.effects));
  }
});

test("F01 | programmatic input cannot invoke getters or serialization callbacks", () => {
  let calls = 0;
  const callback = () => {
    calls++;
    return "title";
  };
  const getter = Object.defineProperty({}, "label", { get: callback, enumerable: true });
  const cycle: Record<string, unknown> = {};
  cycle.self = cycle;
  for (const [presentation, path] of [
    [getter, "$.presentation.label"],
    [{ toJSON: callback }, "$.presentation.toJSON"],
    [{ label: undefined }, "$.presentation.label"],
    [new Date(0), "$.presentation"],
    [cycle, "$.presentation.self"],
    [Number.NaN, "$.presentation"],
  ] as const) {
    const result = compile({ ...JSON.parse(source), presentation });
    assert.ok(!result.ok);
    assert.deepEqual(result.errors, [{ path, code: "INVALID_DATA", message: "Supply JSON data only." }]);
  }
  assert.equal(calls, 0);
});

const failures: [string, string, (draft: Game) => void][] = [
  [
    "MISSING_ROOM",
    "$.rooms.deck.exits.north.target",
    (g) => (g.rooms.deck!.exits.north!.target = "nowhere"),
  ],
  ["PLACEMENT", "$.entities.jumper.placement", (g) => (g.entities.jumper!.placement = "orbit")],
  ["NOT_PORTABLE", "$.entities.elena.placement", (g) => (g.entities.elena!.placement = "inventory")],
  ["MISSING_SCORE", "$.rooms.deck.score", (g) => (g.rooms.deck!.score = "jazz")],
  ["INSPECTION_VERB", "$.rules[2].trigger.verb", (g) => (g.entities.diagram!.inspectAs = "read")],
  [
    "DUPLICATE_TRIGGER",
    "$.rules[1].trigger",
    (g) => {
      g.rules[1]!.room = "deck";
      g.rules[1]!.trigger = g.rules[0]!.trigger;
    },
  ],
  ["DUPLICATE_ID", "$.rules[1].id", (g) => (g.rules[1]!.id = g.rules[0]!.id)],
  [
    "UNKNOWN_EFFECT",
    "$.rules[1].effects[0].op",
    (g) => Object.assign(g.rules[1]!.effects[0]!, { op: "run" }),
  ],
  [
    "UNKNOWN_CONDITION",
    "$.rules[3].when[0].op",
    (g) => Object.assign(g.rules[3]!.when[0]!, { op: "guess" }),
  ],
  ["UNKNOWN_KEY", "$.rooms.deck.script", (g) => Object.assign(g.rooms.deck!, { script: "no" })],
  ["UNSAFE_PATH", "$.assets.scenes.deck.file", (g) => (g.assets.scenes.deck!.file = "../elsewhere.png")],
  ["UNSAFE_PATH", "$.assets.scenes.deck.file", (g) => (g.assets.scenes.deck!.file = "/root.png")],
  [
    "UNSAFE_PATH",
    "$.assets.scenes.deck.file",
    (g) => (g.assets.scenes.deck!.file = "https://invalid/foo.png"),
  ],
  ["REVISION", "$.revision", (g) => (g.revision = 0)],
  ["FORMAT", "$.formatVersion", (g) => Object.assign(g, { formatVersion: "1.0" })],
  [
    "MISSING_FACT",
    "$.rules[3].when[1].id",
    (g) => Object.assign(g.rules[3]!.when[1]!, { id: "made_up" }),
  ],
  [
    "END_ORDER",
    "$.rules[0].effects[0]",
    (g) => g.rules[0]!.effects.unshift({ op: "end", id: "escape" }),
  ],
  [
    "SCHEMA",
    "$.rules[0].effects",
    (g) => (g.rules[0]!.effects = Array(17).fill({ op: "cue", asset: "signal" })),
  ],
  [
    "NOTE_RANGE",
    "$.assets.scores.title.notes[0]",
    (g) => (g.assets.scores.title!.notes[0]!.duration = 300),
  ],
  [
    "SCHEMA",
    "$.entities.elena.visibleWhen[0].op",
    (g) =>
      Object.assign(g.entities.elena!, { visibleWhen: [{ op: "visible", id: "warning", value: true }] }),
  ],
];
for (const [i, [code, path, edit]] of failures.entries()) {
  test("F01." + (i + 1) + " | " + code + " @ " + path, () => {
    const game = JSON.parse(source) as Game;
    edit(game);
    const result = compile(game);
    assert.ok(!result.ok);
    assert.deepEqual(
      result.errors.map(({ code, path }) => ({ code, path })),
      [{ code, path }],
    );
    assert.ok(result.errors[0]!.message);
  });
}

test("F01 | raw import rejects duplicates, syntax, undeclared files and oversized packages", () => {
  const duplicate = compile(source.replace('"gameId":', '"gameId":"other","gameId":'));
  assert.ok(!duplicate.ok);
  assert.deepEqual(duplicate.errors, [
    { code: "DUPLICATE_KEY", path: "$.gameId", message: "Use this key only once." },
  ]);
  for (const raw of ['{"a":1,"\\u0061":2}', '{"trailing":true,}', "/* comment */{}", ""])
    assert.equal(readJSON(raw).ok, false);
  const large = compile(source + " ".repeat(1_048_576));
  assert.ok(!large.ok && large.errors[0]!.code === "TOO_LARGE");
  const missing = compile(read("trial"), new Set(["assets/pitch.png"]));
  assert.ok(!missing.ok);
  assert.deepEqual(
    missing.errors.map((e) => e.code),
    ["MISSING_FILE"],
  );
});
