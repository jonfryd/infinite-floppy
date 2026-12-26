/** Count what the player actually encounters. Content volume aids comparison,
 * but cannot establish pacing, originality, or enjoyment. No GPU is needed. */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { look, start, view } from "@floppy/core";
import { loadDirectory } from "../packages/verify/src/fixture.ts";
import { measuredDisks } from "./measured-disks.mjs";
import { play } from "../packages/verify/src/proof.ts";

const read = (dir, filename) => JSON.parse(readFileSync(join(dir, filename), "utf8"));

const { values, positionals } = parseArgs({
  options: { stories: { type: "boolean" } },
  allowPositionals: true,
});

// Show the common path once, then the passages that change in other
// endings. Keep commands and locations so a reader can check cause and
// effect without seeing private drafts or the author's intended solution.
function readChanges(game, opening, session, seen) {
  const turns = [{ events: opening, original: "" }, ...session.entries];
  for (const { events, original, before, intent } of turns) {
    const room = events.find((e) => e.kind === "view")?.room ?? before?.room;
    const fresh = [];
    for (const e of events) {
      if (e.kind !== "text") continue;
      // Suppress repeated visits and paths shared by multiple endings.
      // Identical replies to different actions are useful evidence for a reader.
      const key = intent?.kind === "act" ? JSON.stringify([room, original, e.text]) : e.text;
      if (seen.has(key)) continue;
      seen.add(key);
      fresh.push(e.text);
    }
    if (!fresh.length) continue;
    console.log("[" + game.rooms[room].name + "]" + (original ? " › " + original : ""));
    console.log(fresh.join("\n") + "\n");
  }
}

function inspect(disk, seed, freedom) {
  const game = loadDirectory(disk);
  const proof = read(disk, "proof.json");
  const seen = new Set();
  if (values.stories) {
    const level = freedom === undefined ? "" : " · freedom " + freedom + "%";
    console.log("\n# " + game.title + " · seed " + seed + level + " (spoilers)");
  }
  const routes = Object.entries(proof.routes).map(([name, commands]) => {
    const session = play(game, commands);
    assert.ok(session.state.ending);
    const startText = look(view(game, start(game, session.state.seed)));
    const events = startText.concat(session.entries.flatMap((e) => e.events));
    // Counting the same room description every time a player walks through
    // the hub would reward extra walking. Ignore directions and interface text.
    const passages = new Set(events.filter((e) => e.kind === "text").map((e) => e.text));
    if (values.stories) {
      console.log("## " + name + "\n");
      readChanges(game, startText, session, seen);
    }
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
    ...(freedom !== undefined ? { freedom } : {}),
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

const disks = measuredDisks(positionals);
if (values.stories) {
  for (const { folder, seed, freedom } of disks) inspect(folder, seed, freedom);
} else {
  const comparisons = [
    inspect("games/neptune"),
    ...disks.map(({ folder, seed, freedom }) => inspect(folder, seed, freedom)),
  ];
  console.log(JSON.stringify(comparisons, null, 2));
}
