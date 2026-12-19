import { readFileSync } from "node:fs";
import { compile } from "@floppy/format";
export function fixture(id: string) {
  if (id !== "neptune" && id !== "trial") throw new Error("Choose neptune or trial.");
  const result = compile(readFileSync("games/" + id + "/game.json", "utf8"));
  if (!result.ok) throw new Error(JSON.stringify(result.errors));
  return result.game;
}
