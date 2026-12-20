import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { compile } from "@floppy/format";
export function fixture(id: string) {
  if (id !== "neptune" && id !== "trial") throw new Error("Choose neptune or trial.");
  return loadDirectory(join("games", id));
}

/** Take a trusted directory from the build process, never a path from game data. */
export function loadDirectory(root: string) {
  const files = new Set(
    readdirSync(join(root, "assets"), { withFileTypes: true })
      .filter((entry) => entry.isFile())
      .map((entry) => "assets/" + entry.name),
  );
  const result = compile(readFileSync(join(root, "game.json"), "utf8"), files);
  if (!result.ok) throw new Error(JSON.stringify(result.errors));
  return result.game;
}
