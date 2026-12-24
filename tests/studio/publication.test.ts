import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, mkdtempSync, rmSync, mkdirSync, writeFileSync, symlinkSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { join, resolve } from "node:path";
import { tmpdir } from "node:os";
import { hint, step, view } from "@floppy/core";
import { compile, type Game } from "@floppy/format";
import { parse } from "@floppy/parser";
import { loadDirectory } from "../../packages/verify/src/fixture.ts";
import { play } from "../../packages/verify/src/proof.ts";
import { explore } from "../../packages/verify/src/explore.ts";
import { deduce } from "../../packages/verify/src/deduction.ts";
import { certify } from "../../packages/verify/src/generated.ts";
import { transcript } from "../../packages/verify/src/transcript.ts";

const samples = "benchmarks/showcase/";
const ids = new Set<string>();
for (const genre of ["romance", "fantasy", "christmas"]) {
  const dir = samples + genre;
  const game = loadDirectory(dir);
  const proof = JSON.parse(readFileSync(dir + "/proof.json", "utf8"));
  const receipt = JSON.parse(readFileSync(dir + "/receipt.json", "utf8"));
  test(genre + " · real M1 checks, graph, variants, transcript and receipt", () => {
    assert.ok(!ids.has(game.gameId));
    ids.add(game.gameId);
    assert.deepEqual(certify(game), proof);
    assert.equal(proof.lostEndings, 0);
    assert.equal(transcript(game, proof.routes.first), readFileSync(dir + "/transcript.txt", "utf8"));
    assert.deepEqual(Object.keys(proof.routes).sort(), [
      "first",
      "first_confided",
      "second",
      "second_confided",
      "third",
      "third_confided",
    ]);
    assert.equal(receipt.game_id, game.gameId);
    assert.equal(receipt.cost.api_usd, 0);
    assert.ok(receipt.elapsed_seconds < 300);
    for (const k of ["input_tokens", "output_tokens"]) {
      assert.equal(
        receipt[k],
        receipt.calls.reduce((sum: number, c: Record<string, number>) => sum + c[k]!, 0),
      );
    }
  });

  test(genre + " · both ways to present evidence and a wrong answer are safe", () => {
    const route: string[] = proof.routes.first;
    const session = play(game, route);
    const index = session.entries.findIndex(
      (e) => e.intent.kind === "act" && e.intent.verb === "show" && e.intent.args[0] === "token",
    );
    assert.ok(index >= 0);
    const alternate = route.slice();
    alternate[index] = route[index]!.replace(/^show /, "give ");
    assert.deepEqual(play(game, alternate).state, session.state);
    const i = session.entries.findIndex(
      (e) => e.intent.kind === "act" && ["select", "set"].includes(e.intent.verb),
    );
    assert.ok(i >= 0);
    const state = session.entries[i]!.before;
    assert.equal(hint(game, state)?.id, "solved");
    const wrongChoice = game.rules.find((r) => r.id.startsWith("try_"));
    const text = wrongChoice
      ? "choose " + game.entities[wrongChoice.trigger.args[0]!]!.name
      : route[i]!.replace(/\d+$/, "999");
    const intent = parse(text, view(game, state));
    assert.equal(intent.kind, "act");
    const result = step(game, state, intent);
    assert.notEqual(result.status, "changed");
    assert.equal(result.state, state);
    assert.ok(result.events.some((e) => e.kind === "text" && e.text.length > 10));
    assert.equal(hint(game, result.state)?.id, "solved");
  });
}

const raw = readFileSync(samples + "romance/game.json", "utf8");
function edited(edit: (game: Game) => void) {
  const game: Game = JSON.parse(raw);
  edit(game);
  const result = compile(JSON.stringify(game));
  assert.ok(result.ok, !result.ok ? JSON.stringify(result.errors) : "");
  return result.game;
}

test("A story comparison needs three different choices and two independently useful clues", () => {
  const options = [
    "SLOOP  —  eyes shut  ·  still",
    "TEA CUPS  —  eyes shut  ·  blurred",
    "BIG WHEEL  —  eyes open  ·  blurred",
  ];
  const question = "CHOOSE one that fits both clues.\n";
  for (const first of ["Keep  ·  eyes shut", "Avoid  ·  eyes open"]) {
    for (const second of ["Keep  ·  blurred", "Avoid  ·  still"]) {
      for (const rows of [options, [...options].reverse()]) {
        const log =
          "Pick a print.\n" + rows.join("\n") + "\nRecall the bet.\n" + question + first + "\n" + second;
        const solved = { puzzle: "comparison", command: "choose tea cups" };
        assert.deepEqual(deduce(log), solved);
        const recall = rows.join("\n") + "\n" + question + first + "   /   " + second;
        assert.deepEqual(deduce(recall), solved);
        assert.deepEqual(deduce(rows.join("\n") + "\nRecall the bet.\n" + recall), solved);
      }
    }
  }
  const log = options.join("\n") + "\n" + question + "Keep  ·  eyes shut\nAvoid  ·  still";
  assert.throws(() => deduce(log.split("Avoid")[0]!), /Two comparison/);
  assert.throws(() => deduce(log.replace("SLOOP", "BIG WHEEL")), /distinct/);
  assert.throws(() => deduce(log.replace("eyes open", "eyes shut")), /eliminate/);
  assert.throws(() => deduce(log.replace("Avoid  ·  still", "Avoid  ·  eyes open")), /one match/);
  assert.throws(() => deduce(log.replace("Avoid  ·  still", "Keep  ·  still")), /eliminate/);
});

test("Perceived signals require both clues, in either inspection order", () => {
  const pattern =
    "One burst of three signals, red, blue, gold. Blue and red never follow each other directly. CHOOSE the last signal.";
  const memory = "You remember the order. Gold comes before blue.";
  for (const log of [pattern + "\n" + memory, memory + "\n" + pattern]) {
    assert.deepEqual(deduce(log), { puzzle: "patterns", command: "choose blue" });
  }
  assert.throws(() => deduce(pattern), /Missing signal clues/);
  assert.throws(() => deduce(pattern + " An arrow. Gold comes before blue."), /Missing signal clues/);
  assert.throws(() => deduce(pattern + " " + memory.replace("blue", "gold")), /one order/);
});

test("A shared signal needs two distinct pairs and one match", () => {
  const first = "You remember the earlier pair. The first pair of signals is grey and gold.";
  const second = "The second pair of signals is red and grey. CHOOSE the signal common to both pairs.";
  for (const log of [first + " " + second, second + " " + first]) {
    assert.deepEqual(deduce(log), { puzzle: "echoes", command: "choose grey" });
  }
  assert.throws(() => deduce(second), /Missing a pair/);
  assert.throws(() => deduce(first + second.replace("red", "grey")), /distinct signals/);
  assert.throws(() => deduce(first + second.replace("red", "gold")), /one signal in common/);
  assert.throws(() => deduce(first + second.replace("grey", "blue")), /one signal in common/);
});

test("Published clues need a mark and a unique solution", () => {
  const clue = "Three emblems, star, blue moon, sun. Star and sun never touch. CHOOSE the last emblem.";
  const mark = "Two emblems joined by a tiny arrow. Blue moon comes before star.";
  assert.equal(deduce(clue + " " + mark).command, "choose star");
  assert.throws(() => deduce(clue), /Missing emblem clues/);
  assert.throws(() => deduce(clue + " " + mark.replace("star", "blue moon")), /one order/);
  assert.throws(() => deduce("SET CLOCK TO the new hour."), /dots/);
});

test("A schema-valid game with a broken hint or no route to one ending is withheld", () => {
  assert.throws(
    () =>
      certify(
        edited((g) => {
          g.hints[0]!.clues[2] = "FIND THE HOLY GRAIL";
        }),
      ),
    /Hint cannot advance the story.*\nShortest counterexample/,
  );
  assert.throws(
    () =>
      certify(
        edited((g) => {
          g.rules
            .find((r) => r.id === "choose_second")!
            .when.push({ op: "fact", id: "decided", value: false });
        }),
      ),
    /Lost access to second.*\nShortest counterexample/,
  );
});

test("Candidate files use exactly M1 diagnostics, including missing images, without following symlinks", () => {
  const dir = mkdtempSync(join(tmpdir(), "floppy-reject-"));
  try {
    mkdirSync(join(dir, "assets"));
    symlinkSync(resolve(samples + "romance/assets/arrival.png"), join(dir, "assets", "arrival.png"));
    for (const candidate of [
      raw,
      raw.replace("assets/arrival.png", "../arrival.png"),
      '{"bad":1,"bad":2}',
    ]) {
      const result = compile(candidate, new Set());
      assert.equal(result.ok, false);
      writeFileSync(join(dir, "game.json"), candidate);
      assert.throws(() => loadDirectory(dir), { message: JSON.stringify(result.errors) });
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("The four available disks reproduce the recorded route comparisons", () => {
  const local = JSON.parse(
    execFileSync(process.execPath, ["--import", "tsx", "tools/compare.mjs"], { encoding: "utf8" }),
  );
  const corpus = JSON.parse(readFileSync("benchmarks/comparison.json", "utf8"));
  assert.equal(local.length, 4);
  for (const profile of local) {
    assert.deepEqual(
      profile,
      corpus.find((p: { game: string }) => p.game === profile.game),
    );
  }
});

test("The Christmas mystery keeps the visitor anonymous before the alarm is built", () => {
  const game = loadDirectory(samples + "christmas");
  const name = new RegExp("\\b" + game.entities.lead!.name + "\\b", "iu");
  const search = explore(game);
  assert.equal(search.status, "COMPLETE");
  let checked = 0;
  for (const { state } of search.nodes.values()) {
    if (state.facts.opened) continue;
    checked++;
    const room = view(game, state);
    assert.doesNotMatch(room.description, name);
    for (const clue of hint(game, state)!.clues) assert.doesNotMatch(clue, name);
    const commands = new Set<string>(["look", "inventory", ...room.exits.map((e) => e.direction)]);
    for (const noun of [...room.visible, ...room.inventory]) {
      for (const verb of ["examine", "take", "read", "talk to"]) commands.add(verb + " " + noun.name);
      for (const topic of room.topics) commands.add("ask " + noun.name + " about " + topic.name);
    }
    for (const command of commands) {
      const intent = parse(command, room);
      if (intent.kind === "error" || intent.kind === "clarify") continue;
      for (const event of step(game, state, intent).events)
        if ("text" in event) assert.doesNotMatch(event.text, name, command);
    }
  }
  assert.ok(checked > 1);
});
