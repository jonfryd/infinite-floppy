import assert from "node:assert/strict";

/** Rebuild the comparison using only what was printed for the player.
 * Each clue alone must leave two candidates. Only together can they win. */
function comparison(log: string) {
  const text = log.toLowerCase();
  const table = text.match(/(?:^[a-z][a-z0-9' -]* +— +[a-z0-9' -]+ +· +[a-z0-9' -]+(?:\n|$)){3}/m);
  assert.ok(table, "Missing three comparable options.");
  const rows = table[0]
    .trim()
    .split("\n")
    .map((line) => line.split(/ +[—·] +/));
  assert.equal(new Set(rows.map((row) => row[0])).size, 3, "Names must be distinct.");
  const clues = text.match(
    /choose one that fits both clues\.\n(keep|avoid) +· +([a-z0-9' -]+?)(?:\n| +\/ +)(keep|avoid) +· +([a-z0-9' -]+)/,
  );
  assert.ok(clues, "Two comparison clues are required.");
  const matches = [1, 3].map((i) => {
    const candidates = rows.filter(
      ([, ...traits]) => traits.includes(clues[i + 1]!) === (clues[i] === "keep"),
    );
    assert.equal(candidates.length, 2, "Each clue must eliminate exactly one option.");
    return candidates;
  });
  const solution = matches[0]!.filter((row) => matches[1]!.includes(row));
  assert.equal(solution.length, 1, "There must be exactly one match.");
  return { puzzle: "comparison", command: "choose " + solution[0]![0] };
}

/**
 * Independently reconstruct the deduction from the two on-screen clues.
 * The decoder has no access to the manifest, seed, proof, hint or answer.
 * A missing or ambiguous clue should fail the publication check.
 */
export function deduce(log: string) {
  if (log.includes("CHOOSE one that fits both clues.")) return comparison(log);
  const dots = log
    .match(/(?:row of small dots, evenly spaced|cluster of little dots)\.([\s*]+)/)?.[1]
    ?.match(/\*/g)?.length;
  const target = log.match(/\bSET ([A-Z0-9 '-]+) TO the /)?.[1];
  if (target) {
    assert.ok(dots, "The mark on the keepsake has no readable dots.");
    const clock = log.match(/hands stopped at (\d+)/i);
    if (clock) {
      assert.match(log, /hour forward for every dot/i);
      let hour = Number(clock[1]);
      for (let i = 0; i < dots; i++) hour = hour === 12 ? 1 : hour + 1;
      return { puzzle: "clock", command: "set " + target.toLowerCase() + " to " + hour };
    }
    const lock = log.match(/Add (\d+) for the second digit\. Subtract (\d+) from that/);
    assert.ok(lock && /number of dots/i.test(log), "No instructions for the second or third digit.");
    const middle = dots + Number(lock[1]);
    const digits = [dots, middle, middle - Number(lock[2])].join("");
    assert.match(digits, /^\d{3}$/);
    return { puzzle: "combination", command: "set " + target.toLowerCase() + " to " + digits };
  }
  if (log.includes("CHOOSE the signal common to both pairs.")) {
    const text = log.toLowerCase();
    const seen = text.match(/you remember the earlier pair\. the first pair of signals is ([^.]+)\./);
    const here = text.match(/the second pair of signals is ([^.]+)\./);
    assert.ok(seen && here, "Missing a pair of signals.");
    const earlier = seen[1]!.split(" and ");
    const now = here[1]!.split(" and ");
    for (const pair of [earlier, now]) {
      assert.ok(pair.length === 2 && new Set(pair).size === 2, "Expected two distinct signals.");
    }
    const matches = earlier.filter((s) => now.includes(s));
    assert.equal(matches.length, 1, "The pairs must have one signal in common.");
    return { puzzle: "echoes", command: "choose " + matches[0] };
  }
  // The same constraint puzzle can describe a spatial arrangement or
  // a sequence in time. Keep both pieces of evidence in the same medium.
  const temporal = log.includes("CHOOSE the last signal.");
  const text = log.toLowerCase();
  if (!temporal) assert.match(log, /CHOOSE the last emblem\./);
  const emblems = temporal
    ? text.match(
        /(?:three signals, in no particular order|one burst of three signals), ([^.]+)\. ([^.]+) and ([^.]+) never follow each other directly\./,
      )
    : text.match(/three emblems, ([^.]+)\. ([^.]+) and ([^.]+) never touch/);
  const mark = temporal
    ? text.match(/you remember the order\. ([^.]+) comes before ([^.]+)\./)
    : text.match(/arrow\. ([^.]+) comes before ([^.]+)\./);
  assert.ok(emblems && mark, temporal ? "Missing signal clues." : "Missing emblem clues.");
  const names = emblems[1]!.split(", ");
  assert.equal(names.length, 3);
  assert.equal(new Set(names).size, 3);
  for (const clue of [emblems[2], emblems[3], mark[1], mark[2]]) assert.ok(names.includes(clue!));
  const options = [];
  for (const first of names) {
    for (const second of names) {
      if (first === second) continue;
      const last = names.find((n) => n !== first && n !== second)!;
      const order = [first, second, last];
      if (Math.abs(order.indexOf(emblems[2]!) - order.indexOf(emblems[3]!)) !== 2) continue;
      if (order.indexOf(mark[1]!) < order.indexOf(mark[2]!)) options.push(last);
    }
  }
  assert.equal(options.length, 1, "The clues must identify one order.");
  return { puzzle: temporal ? "patterns" : "symbols", command: "choose " + options[0] };
}
