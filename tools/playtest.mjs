import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import { build } from "vite";

// Bundle the same player a second time for playtesters opening a local HTML
// file. Let Vite inline imports (images and fonts), then embed the entry files.
const fixture = process.argv[2] === "trial";
const { output } = await build({
  root: "apps/player",
  mode: fixture ? "trial" : "playtest",
  logLevel: "warn",
  build: { write: false, assetsInlineLimit: 1024 * 1024, modulePreload: false },
});
const find = (suffix) => {
  const files = output.filter((file) => file.fileName.endsWith(suffix));
  assert.equal(files.length, 1, "Expected a single " + suffix + " file");
  return files[0];
};
assert.equal(output.length, 5, "Check the playtest packager for new assets.");
const player = find(".js");
const sheet = find(".css");
const icon = find(".svg");
const notices = find("licenses.md");
const html = find("index.html")
  .source.replace(
    '<script type="module" crossorigin src="./' + player.fileName + '"></script>',
    () => '<script type="module">' + player.code.replace(/<\/script/gi, "<\\/script") + "</script>",
  )
  .replace(
    '<link rel="stylesheet" crossorigin href="./' + sheet.fileName + '">',
    () => "<style>" + sheet.source.replace(/<\/style/gi, "<\\/style") + "</style>",
  )
  .replace(
    "./" + icon.fileName,
    () => "data:image/svg+xml;base64," + Buffer.from(icon.source).toString("base64"),
  )
  .replace(
    "</body>",
    () =>
      '<script type="text/plain" id="licenses">' +
      notices.source.replace(/<\/script/gi, "<\\/script") +
      "</script>\n</body>",
  );
assert.ok(!html.includes("./assets/"), "Unresolved playtest resource.");
await mkdir("playtest", { recursive: true });
const file = fixture ? "playtest/The-Trial.html" : "playtest/Infinite-Floppy.html";
await writeFile(file, html);
console.log(file, Math.ceil(Buffer.byteLength(html) / 1024), "KiB");
