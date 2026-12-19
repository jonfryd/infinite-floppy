import assert from "node:assert/strict";
import { mkdirSync, writeFileSync } from "node:fs";
import test from "node:test";
import {
  begin,
  confirmation,
  enumerate,
  hint,
  restore,
  save,
  step,
  submit,
  undo,
  view,
  type State,
} from "@floppy/core";
import { parse } from "@floppy/parser";
import { fixture } from "../packages/verify/src/fixture.ts";
import { compare, explore } from "../packages/verify/src/explore.ts";
import { play, prove } from "../packages/verify/src/proof.ts";
import neptune from "../games/neptune/proof.json" with { type: "json" };
import trial from "../games/trial/proof.json" with { type: "json" };

const g = fixture("neptune");
const football = fixture("trial");

test("C04 | bidirectional labeled graph, breadth-first bound and counterexample", () => {
  assert.deepEqual(prove(g), neptune);
  assert.deepEqual(prove(football), trial);
  const truncated = explore(g, 2);
  assert.equal(truncated.status, "INCONCLUSIVE");
  if (truncated.status === "INCONCLUSIVE") assert.deepEqual(truncated.prefix, ["read terminal"]);
  const paths = new Map([
    ["start", []],
    ["other", ["step"]],
  ]);
  const empty = new Map<string, Map<string, string>>();
  const extra = new Map([
    ["other", new Map<string, string>()],
    ["start", new Map<string, string>()],
  ]);
  assert.throws(() => compare(extra, empty, paths, paths), /initial state/);
  assert.throws(() => compare(empty, extra, paths, paths), /initial state/);
});

test("C04 | endings and Elena's last lines are distinct, with confirmations before commitment", () => {
  const lines = new Set<string>();
  for (const [name, path] of Object.entries(neptune.routes)) {
    const before = play(g, path.slice(0, -1));
    const intent = parse(path.at(-1)!, view(g, before.state));
    assert.ok(intent.kind === "act");
    const id = name.split("_")[0]!;
    assert.equal(confirmation(g, before.state, intent), g.endings[id]!.confirm);
    assert.equal(before.state.ending, null);
    const final = play(g, path.slice(-1), before);
    assert.equal(final.state.ending, id);
    assert.equal(final.state.facts.confided, name.endsWith("_confided"));
    assert.deepEqual(undo(final), before);
    assert.deepEqual(enumerate(g, final.state), []);
    assert.equal(step(g, final.state, intent).status, "blocked");
    const events = final.entries.at(-1)!.events;
    const line = events.at(-2)!;
    assert.ok(line.kind === "text");
    lines.add(line.text);
    assert.equal(events.at(-1)?.kind, "ending");
  }
  assert.equal(lines.size, 6);
});

test("C04 | every Neptune hint leads to a usable command through currently open exits", () => {
  const search = explore(g);
  assert.equal(search.status, "COMPLETE");
  const objectives = new Set<string>();
  for (const [id, { state }] of search.nodes) {
    const tip = hint(g, state);
    if (state.ending) {
      assert.equal(tip, undefined);
      continue;
    }
    assert.ok(tip);
    objectives.add(tip.id);
    const open = new Set([id]);
    const actions = new Set<string>();
    for (const room of open) {
      for (const [command, target] of search.edges.get(room)!) {
        if (command.startsWith("go ")) open.add(target);
        else if (tip.clues[2]!.includes(command.toUpperCase())) {
          const next = search.nodes.get(target)!.state;
          assert.notEqual(hint(g, next)?.id, tip.id);
          actions.add(command);
        }
      }
    }
    assert.equal(
      actions.size,
      tip.id === "choice" ? 3 : 1,
      tip.id + " after " + search.route(id).join(" → "),
    );
  }
  assert.deepEqual(objectives, new Set(g.hints.map((h) => h.id)));
});

test("C04 | a missed threshold leaves The Trial winnable and points are single use", () => {
  const half = play(football, ["go north", "practice"]);
  assert.equal(half.state.stats.confidence, 1);
  const shot = step(football, half.state, { kind: "act", verb: "shoot", args: [] });
  assert.equal(shot.status, "blocked");
  assert.match(JSON.stringify(shot.events), /Coach/);
  assert.equal(shot.state, half.state);
  assert.equal(
    step(football, half.state, { kind: "act", verb: "practice", args: [] }).state,
    half.state,
  );
  const back = play(football, ["south", "talk to coach", "north"], half);
  assert.equal(back.state.stats.confidence, 2);
  for (const [text, ending] of [
    ["pass to kim", "assist"],
    ["shoot", "goal"],
  ] as const)
    assert.equal(play(football, [text], back).state.ending, ending);
});

test("C01 | twice per route, byte-identical Node state and ordered events", () => {
  for (const [game, proof] of [
    [g, neptune],
    [football, trial],
  ] as const) {
    for (const path of Object.values(proof.routes)) {
      const a = play(game, path),
        b = play(game, path);
      assert.equal(JSON.stringify(a), JSON.stringify(b));
      const saved = save(game, "digest", a);
      const replayed = restore(game, "digest", saved);
      assert.ok(replayed.ok);
      assert.equal(JSON.stringify(replayed.session), JSON.stringify(a));
    }
  }
});

test("C02 | 10,000 seeded commands, exact blocked equality, placement, bounds and undo", () => {
  for (const [game, commands, seed] of [
    [g, neptune.routes.expose_confided, 0x3172026],
    [football, trial.routes.goal, 0x90fc],
  ] as const) {
    let n = seed as number;
    function roll(size: number) {
      n = (Math.imul(n, 1664525) + 1013904223) >>> 0;
      return Math.floor((n / 2 ** 32) * size);
    }
    const pool = [
      ...commands,
      "LOOK",
      "inventory",
      "n",
      "e",
      "s",
      "w",
      "X display",
      "help",
      "huh?",
      "x",
      "use",
      "go up",
      "go down",
      "set dish to 37°",
      "shoot",
      "pass to kim",
      "ask Elena about secrets",
      "get key",
    ];
    let session = begin(game, seed);
    const prefix: string[] = [];
    const totals = { changed: 0, observed: 0, blocked: 0, invalid: 0 };
    try {
      for (let i = 0; i < 5000; i++) {
        if (session.state.ending || session.entries.length >= 80) session = begin(game, seed);
        const before = JSON.stringify(session);
        const choices = enumerate(game, session.state);
        const line = pool[roll(pool.length)]!;
        const input = roll(4) === 0 && choices.length ? choices[roll(choices.length)]! : line;
        prefix.push(typeof input === "string" ? input : JSON.stringify(input));
        const intent = typeof input === "string" ? parse(input, view(game, session.state)) : input;
        if (intent.kind === "error" || intent.kind === "clarify") {
          totals.invalid++;
          continue;
        }
        const applied = submit(game, session, intent, prefix.at(-1)!);
        totals[applied.result.status]++;
        assert.equal(JSON.stringify(session), before);
        const next = applied.session;
        if (applied.result.status === "changed") {
          assert.equal(JSON.stringify(undo(next)), before);
          assert.equal(next.state.turn, session.state.turn + 1);
        } else {
          assert.equal(next, session);
          assert.equal(applied.result.state, session.state);
          assert.equal(JSON.stringify(next), before);
        }
        checkState(next.state);
        session = next;
      }
      for (const count of Object.values(totals)) assert.ok(count > 0);
    } catch (error) {
      mkdirSync("test-results", { recursive: true });
      writeFileSync(
        "test-results/failing-" + game.gameId + ".json",
        JSON.stringify({ seed, prefix }, null, 2),
      );
      throw error;
    }
    function checkState(s: State) {
      assert.deepEqual(Object.keys(s.placements), Object.keys(game.entities));
      for (const [id, p] of Object.entries(s.placements)) {
        assert.ok(p === "inventory" || p === "offstage" || Object.hasOwn(game.rooms, p));
        if (p === "inventory") assert.ok(game.entities[id]!.portable);
      }
      for (const [id, { min, max }] of Object.entries(game.stats))
        assert.ok(Number.isInteger(s.stats[id]) && s.stats[id]! >= min && s.stats[id]! <= max);
      assert.equal(new Set(s.completed).size, s.completed.length);
      const v = view(game, s);
      assert.equal(
        new Set([...v.visible, ...v.inventory].map((n) => n.id)).size,
        v.visible.length + v.inventory.length,
      );
    }
  }
});

test("S01 | save before bearing, undo ending and choose another. Invalid logs cannot replace progress", () => {
  const route = neptune.routes.rescue;
  const split = route.indexOf("examine beacon");
  const session = play(g, route.slice(0, split));
  const raw = save(g, "digest", session);
  const ok = restore(g, "digest", raw);
  assert.ok(ok.ok);
  const final = play(g, route.slice(split), ok.session);
  const branch = play(g, ["launch shuttle"], undo(final));
  assert.equal(branch.state.ending, "escape");
  assert.equal(branch.entries.length, final.entries.length);
  assert.ok(!save(g, "digest", branch).includes("signal tug"));
  const file = JSON.parse(raw);
  for (const mutation of [
    { gameId: "other" },
    { version: 0 },
    { revision: 2 },
    { digest: "old" },
    { seed: 2 ** 32 },
    { seed: -1 },
    { log: {} },
    { state: {} },
    { log: [{ intent: { kind: "act", verb: "signal", args: ["tug"] }, original: "signal tug" }] },
    { log: [{ intent: { kind: "go", direction: "east" }, original: "e" }] },
    { log: [{ intent: { kind: "observe" }, original: "look" }] },
    { log: [file.log[0], file.log[0]] },
    { log: [null] },
    { log: [{ intent: { ...file.log[0].intent, hidden: true }, original: "n" }] },
  ]) {
    assert.equal(restore(g, "digest", JSON.stringify({ ...file, ...mutation })).ok, false);
    assert.equal(save(g, "digest", session), raw);
  }
  assert.equal(restore(g, "digest", "{").ok, false);
});

test("No spoilers in initial view. A player can skip the deck, recover the clue and solve in either order", () => {
  const initial = begin(g, 317);
  const publicView = JSON.stringify(view(g, initial.state));
  assert.doesNotMatch(publicView, /217|lullaby|expose|confided|bypass_ready|signal tug|fault log/i);
  assert.equal(hint(g, initial.state)?.id, "jumper");
  const alternate = [
    "n",
    "w",
    "take jumper",
    "n",
    "x diagram",
    "use jumper bypass",
    "pull breaker",
    "s",
    "e",
    "e",
    "talk elena",
    "n",
    "read log",
    "s",
    "ask elena about lullaby",
    "get key",
    "w",
    "n",
    "use key console",
    "listen to recorder",
  ];
  const first = play(g, alternate);
  const blocked = step(g, first.state, { kind: "act", verb: "reverse", args: ["loop"] });
  assert.equal(blocked.status, "blocked");
  assert.match(JSON.stringify(blocked.events), /observation deck/);
  const fixed = play(g, ["s", "s", "read terminal", "n", "n", "reverse loop"], first);
  assert.equal(fixed.state.facts.decoded, true);
});
