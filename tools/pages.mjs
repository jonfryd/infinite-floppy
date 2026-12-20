// Publish only the two standalone players and the assets used by the Disk Box.
import { copyFile, mkdir, readFile, writeFile } from "node:fs/promises";

await mkdir("_site", { recursive: true });
const assets = {
  "the-worst-photo.html": "apps/disk-box/romance-redirect.html",
  "index.html": "apps/disk-box/index.html",
  "box.css": "apps/disk-box/box.css",
  "floppy.svg": "apps/player/src/floppy.svg",
  "title.png": "games/neptune/assets/title.png",
  "deck.png": "games/neptune/assets/deck.png",
  "pier.png": "games/carousel/assets/arrival.png",
  "jersey.woff2": "node_modules/@fontsource/jersey-15/files/jersey-15-latin-400-normal.woff2",
  "font-license.txt": "node_modules/@fontsource/jersey-15/LICENSE",
  "echoes-of-neptune.html": "playtest/Infinite-Floppy.html",
  "carousel-deck-sunset.html": "playtest/Carousel-Deck-Sunset.html",
};
for (const [file, source] of Object.entries(assets)) await copyFile(source, "_site/" + file);

const notices = [
  "LICENSE",
  "CONTENT-LICENSE.md",
  "TRADEMARKS.md",
  "THIRD-PARTY-NOTICES.md",
  assets["font-license.txt"],
];
await writeFile(
  "_site/licenses.txt",
  (await Promise.all(notices.map((path) => readFile(path, "utf8")))).join("\n"),
);
