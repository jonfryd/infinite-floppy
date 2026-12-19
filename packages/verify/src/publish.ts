import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { loadDirectory } from "./fixture.ts";
import { certify } from "./generated.ts";
import { transcript } from "./transcript.ts";

const directory = process.argv[2];
if (!directory) throw new Error("Provide a candidate directory.");
try {
  const game = loadDirectory(directory);
  const proof = certify(game);
  writeFileSync(join(directory, "proof.json"), JSON.stringify(proof, null, 2) + "\n");
  writeFileSync(join(directory, "transcript.txt"), transcript(game, Object.values(proof.routes)[0]!));
  console.log(JSON.stringify(proof));
} catch (error) {
  console.error(error instanceof Error ? error.message : "Invalid candidate.");
  process.exitCode = 1;
}
