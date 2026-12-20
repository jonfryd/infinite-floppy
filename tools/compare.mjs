/** Count what the player actually encounters. Content volume aids comparison,
 * but cannot establish pacing, originality, or enjoyment. No GPU is needed. */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { look, start, view } from "@floppy/core";
import { loadDirectory } from "../packages/verify/src/fixture.ts";
import { measuredDisks } from "./measured-disks.mjs";
import { play } from "../packages/verify/src/proof.ts";

const read = (dir, filename) => JSON.parse(readFileSync(join(dir, filename), "utf8"));

function inspect(disk) {
  const game = loadDirectory(disk);
  const proof = read(disk, "proof.json");
  const routes = Object.values(proof.routes).map((commands) => {
    const session = play(game, commands);
    assert.ok(session.state.ending);
    const startText = look(view(game, start(game, session.state.seed)));
    const events = startText.concat(session.entries.flatMap((e) => e.events));
    // Counting the same room description every time a player walks through
    // the hub would reward extra walking. Ignore directions and interface text.
    const passages = new Set(events.filter((e) => e.kind === "text").map((e) => e.text));
    const words = [...passages].join("\n").match(/[\p{L}\d]+(?:[’'-][\p{L}\d]+)*/gu);
    return {
      commands: commands.length,
      actions: session.entries.filter((e) => e.intent.kind === "act").length,
      words: words.length,
    };
  });
  const range = (key) => {
    const values = routes.map((route) => route[key]);
    return [Math.min(...values), Math.max(...values)];
  };
  return {
    game: game.gameId,
    title: game.title,
    rooms: Object.keys(game.rooms).length,
    endings: proof.endings,
    routes: routes.length,
    scenes: Object.keys(game.assets.scenes).length,
    scores: Object.keys(game.assets.scores).length,
    hints: game.hints.length,
    commands: range("commands"),
    actions: range("actions"),
    words: range("words"),
  };
}

const disks = measuredDisks(process.argv.slice(2));
const comparisons = [inspect("games/neptune"), ...disks.map(({ folder }) => inspect(folder))];
console.log(JSON.stringify(comparisons, null, 2));
