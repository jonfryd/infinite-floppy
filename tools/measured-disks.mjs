/** Select the recorded showcase disks by default or every successful game in
 * the supplied local benchmark batches. No model or service is required. */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";

function paths(row, root, source) {
  assert.match(row.id, /^[a-f0-9]{32}$/);
  const target = join(root, row.id);
  return {
    id: row.id,
    seed: row.seed,
    ...(row.freedom !== undefined ? { freedom: row.freedom } : {}),
    folder: source ?? target,
    file: join(target, "play.html"),
  };
}

export function measuredDisks(batches) {
  if (batches.length === 0)
    return ["romance", "fantasy", "christmas"].map((genre) => {
      const folder = join("benchmarks", "showcase", genre);
      const receipt = JSON.parse(readFileSync(join(folder, "receipt.json"), "utf8"));
      return paths(receipt, join("playtest", "samples"), folder);
    });
  const disks = batches.flatMap((dir) =>
    JSON.parse(readFileSync(join(dir, "results.json"), "utf8"))
      .results.filter((run) => run.status === "passed")
      .map((run) => paths(run, join(dir, "disks"))),
  );
  assert.ok(disks.length, "No successful benchmark results in these directories.");
  return disks;
}
