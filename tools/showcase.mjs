/** Rebuild the three measured examples using this checkout's player. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { copyFile, mkdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { loadDirectory } from "../packages/verify/src/fixture.ts";
import { certify } from "../packages/verify/src/generated.ts";

for (const [genre, filename] of Object.entries({
  romance: "Romance.html",
  fantasy: "High-Fantasy.html",
  christmas: "Christmas-2026.html",
})) {
  const disk = join("benchmarks", "showcase", genre);
  const read = async (name) => JSON.parse(await readFile(join(disk, name), "utf8"));
  const receipt = await read("receipt.json");
  assert.match(receipt.id, /^[a-f0-9]{32}$/);
  const game = loadDirectory(disk);
  assert.equal(game.gameId, receipt.game_id);
  assert.deepEqual(certify(game), await read("proof.json"));
  const file = join("playtest", filename);
  execFileSync(process.execPath, ["tools/playtest.mjs", "--disk", disk, file], { stdio: "inherit" });
  const shelf = join("playtest", "samples", receipt.id);
  await mkdir(join(shelf, "assets"), { recursive: true });
  await copyFile(file, join(shelf, "play.html"));
  for (const part of [
    "receipt.json",
    "game.json",
    ...new Set(Object.values(game.assets.scenes).map((scene) => scene.file)),
  ])
    await copyFile(join(disk, part), join(shelf, part));
}
