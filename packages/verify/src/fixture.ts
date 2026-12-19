import { readFileSync, readdirSync } from "node:fs";
import { compile } from "@floppy/format";
export function fixture(id: string) {
  if (id !== "neptune" && id !== "trial") throw new Error("Choose neptune or trial.");
  const root = "games/" + id + "/";
  const files = new Set(
    readdirSync(root + "assets", { withFileTypes: true })
      .filter((entry) => entry.isFile())
      .map((entry) => "assets/" + entry.name),
  );
  const result = compile(readFileSync(root + "game.json", "utf8"), files);
  if (!result.ok) throw new Error(JSON.stringify(result.errors));
  return result.game;
}
