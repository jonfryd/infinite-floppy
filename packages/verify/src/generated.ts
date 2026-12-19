/** Extra publication gates for the local studio. All game semantics come from M1. */
import assert from "node:assert/strict";
import { confirmation, hint, restore, save, step, undo, view, type State } from "@floppy/core";
import { parse } from "@floppy/parser";
import type { CompiledGame } from "@floppy/format";
import { Counterexample, explore } from "./explore.ts";
import { deduce } from "./deduction.ts";
import { play, prove } from "./proof.ts";

export function certify(game: CompiledGame) {
  const search = explore(game);
  const proof = prove(game, search);
  assert.equal(proof.endings, 3, "Expected three different endings.");
  assert.equal(proof.terminalStates, 6, "Each choice needs a personal variant.");
  const visited = new Set<string>();
  const scenes = new Set<string>();
  const checked = new Set<string>();
  for (const [id, { state }] of search.nodes) {
    visited.add(state.room);
    scenes.add(view(game, state).scene);
    if (state.ending || checked.has(id)) continue;

    // From any position the third hint must work after walking through open
    // exits alone. Visit each connected set of equal objectives only once.
    const objective = hint(game, state);
    if (!objective) throw new Counterexample(search.route(id), "No available hint.");
    const pending = new Set(objective.clues[2]!.split(" / "));
    const rooms = new Set([id]);
    for (const room of rooms) {
      const current = search.nodes.get(room)!.state;
      if (hint(game, current)?.id === objective.id) checked.add(room);
      for (const text of pending) {
        const action = parse(text, view(game, current));
        if (action.kind !== "act") continue;
        const next = step(game, current, action);
        if (next.status === "changed" && hint(game, next.state)?.id !== objective.id)
          pending.delete(text);
      }
      for (const [command, to] of search.edges.get(room)!) if (command.startsWith("go ")) rooms.add(to);
    }
    if (pending.size)
      throw new Counterexample(
        search.route(id),
        "Hint cannot advance the story: " + [...pending].join(", "),
      );
  }
  assert.equal(visited.size, Object.keys(game.rooms).length);
  assert.ok(visited.size >= 9, "Adventure needs nine rooms.");
  assert.ok(
    new Set(Object.values(game.rooms).map((room) => room.scene)).size === visited.size,
    "Repeated room art",
  );
  assert.ok(scenes.size >= visited.size + 3, "Expected distinct ending art.");
  for (const id of Object.keys(game.endings)) {
    const seen: State[] = [];
    for (const route of [proof.routes[id], proof.routes[id + "_confided"]]) {
      assert.ok(route, "Missing personal variant for " + id);
      assert.ok(route.length >= 28, "Shortcut bypasses the story.");
      const session = play(game, route);
      const trial = session.entries.filter((e) => e.before.room === "trial" && e.intent.kind === "act");
      const action = trial.at(-1)!;
      const readings = trial
        .slice(0, -1)
        .flatMap((e) => e.events.flatMap((ev) => (ev.kind === "text" ? [ev.text] : [])));
      const { command } = deduce(readings.join("\n"));
      assert.deepEqual(
        parse(command, view(game, action.before)),
        action.intent,
        "The printed clues lead to a different solution.",
      );
      const last = session.entries.at(-1)!;
      assert.ok(confirmation(game, last.before, last.intent));
      // Every advertised alternative must submit the same intent. Check
      // the normal parser so overlaps with ordinary verbs stay visible.
      assert.equal(last.intent.kind, "act");
      for (const phrase of game.verbs[last.intent.verb]!.phrases)
        assert.deepEqual(parse(phrase, view(game, last.before)), last.intent, phrase);
      assert.equal(session.state.ending, id);
      assert.deepEqual(undo(session).state, last.before);
      const replay = restore(game, "test", save(game, "test", session));
      assert.ok(replay.ok);
      assert.deepEqual(replay.session, session);
      const endingText = last.events.filter((e) => e.kind === "text");
      assert.equal(endingText.length, seen.length ? 3 : 2);
      seen.push(session.state);
    }
  }
  return proof;
}
