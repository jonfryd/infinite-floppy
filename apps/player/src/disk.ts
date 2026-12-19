import { compile } from "@floppy/format";
import json from "@disk/game.json?raw";

declare const __PACKAGE_HASH__: string;
declare const __STANDALONE__: boolean;
export const digest = __PACKAGE_HASH__;
const atlas = import.meta.glob<string>("@disk/assets/*.png", {
  eager: true,
  query: "?url",
  import: "default",
});
export const urls = new Map(
  Object.entries(atlas).map(([file, url]) => [file.slice(file.lastIndexOf("assets/")), url]),
);
const checked = compile(json, new Set(urls.keys()));
if (!checked.ok) throw new Error(checked.errors.map((e) => e.path + " " + e.message).join("\n"));
export const game = checked.game;

export async function cacheDisk() {
  if (
    __STANDALONE__ ||
    !import.meta.env.PROD ||
    location.protocol === "file:" ||
    !("serviceWorker" in navigator)
  )
    return;
  try {
    await navigator.serviceWorker.register("./sw.js");
    const ready = await navigator.serviceWorker.ready;
    if (ready.active) document.documentElement.dataset.offline = "ready";
  } catch {
    /* Installation is optional. Do not claim offline readiness on failure. */
  }
}
