import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { begin, submit, restore, save, step, undo, view, type Session } from "@floppy/core";
import { parse } from "@floppy/parser";
import { compile, type CompiledGame, type Game } from "@floppy/format";
import { fixture } from "../packages/verify/src/fixture.ts";

const g = fixture("neptune");
function play(lines: string, game: CompiledGame = g, from: Session = begin(game, 317)) {
  let session = from;
  for (const line of lines.split("/")) {
    const intent = parse(line, view(game, session.state));
    if (intent.kind === "error" || intent.kind === "clarify") assert.fail(line + " " + intent.message);
    const out = submit(game, session, intent, line);
    assert.equal(out.result.status, "changed", line + " " + JSON.stringify(out.result.events));
    session = out.session;
  }
  return session;
}
const command = "use jumper on bypass";
const bridge = { kind: "act", verb: "use", args: ["jumper", "bypass"] } as const;
const route = "n/w/get jumper/n";
test("C03 | bridge prerequisites, transaction, repeat, breaker undo and replay", () => {
  for (const lines of ["n/w/n/x diagram", route]) {
    const s = play(lines);
    const before = JSON.stringify(s);
    const out = submit(g, s, bridge, command);
    assert.equal(out.result.status, "blocked");
    assert.equal(out.session, s);
    assert.equal(JSON.stringify(out.session), before);
    assert.equal(
      out.result.events.some((e) => e.kind === "cue"),
      false,
    );
  }
  const bridged = play(route + "/x diagram/" + command);
  assert.equal(bridged.state.placements.jumper, "offstage");
  assert.equal(bridged.state.facts.bypass_ready, true);
  assert.deepEqual(
    bridged.entries.at(-1)!.events.filter((e) => e.kind === "cue"),
    [{ kind: "cue", asset: "relay_click" }],
  );
  assert.deepEqual(parse(command, view(g, bridged.state)), bridge);
  const repeat = submit(g, bridged, bridge, command);
  assert.equal(repeat.session, bridged);
  assert.equal(repeat.result.status, "observed");
  assert.match(JSON.stringify(repeat.result.events), /already/);
  const online = play("pull breaker", g, bridged);
  assert.equal(online.state.facts.online, true);
  assert.equal(online.state.turn, 7);
  assert.deepEqual(undo(online), bridged);
  assert.deepEqual(restore(g, "test", save(g, "test", online)), { ok: true, session: online });
});
test("C03 | a bad effect rolls back every prior mutation and cue", () => {
  for (const index of [1, 3]) {
    const data = JSON.parse(readFileSync("games/neptune/game.json", "utf8")) as Game;
    data.stats.charge = { min: 0, max: 1, initial: 0 };
    data.rules
      .find((r) => r.id === "bridge_bypass")!
      .effects.splice(index, 0, { op: "addStat", id: "charge", amount: 2 });
    const result = compile(data);
    assert.ok(result.ok);
    const { state } = play(route + "/examine diagram", result.game);
    const before = JSON.stringify(state);
    const out = step(result.game, state, bridge);
    assert.equal(out.status, "blocked");
    assert.equal(out.state, state);
    assert.equal(JSON.stringify(out.state), before);
    assert.deepEqual(
      out.events.map((e) => e.kind),
      ["text"],
    );
  }
});
