import { createHash } from "node:crypto";
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";
import { compile } from "@floppy/format";
import upgrades from "../../games/save-upgrades.json" with { type: "json" };

function packageHash(root: string) {
  const json = readFileSync(join(root, "game.json"), "utf8");
  const files = readdirSync(join(root, "assets"), { withFileTypes: true })
    .filter((e) => e.isFile())
    .map((e) => "assets/" + e.name)
    .sort();
  const result = compile(json, new Set(files));
  if (!result.ok) throw new Error(JSON.stringify(result.errors, null, 2));
  const digest = createHash("sha256").update(json);
  for (const path of files) digest.update(path).update(readFileSync(join(root, path)));
  return digest.digest("hex");
}

// Keep image keys relative to the assets folder in every build.
// Neither the library path nor a temporary job id belongs in the player.
// The module is supplied here. No JavaScript is ever loaded from a disk.
function atlas(root: string): Plugin {
  const id = join(root, "assets", "__floppy_atlas.js");
  return {
    name: "disk-atlas",
    enforce: "pre",
    resolveId(source) {
      if (source === "virtual:disk-atlas") return id;
    },
    load(file) {
      if (file === id)
        return 'export default import.meta.glob("./*.png", {eager:true,query:"?url",import:"default"})';
    },
  };
}

// Extend Vite's notices before the service worker hashes them or the
// standalone packager embeds them. Never read license text from game data.
function projectNotices(): Plugin {
  return {
    name: "project-notices",
    apply: "build",
    generateBundle: {
      order: "post",
      handler(_, bundle) {
        const notices = bundle["licenses.md"];
        if (notices?.type !== "asset" || typeof notices.source !== "string") {
          throw new Error("Missing player dependency notices");
        }
        const project = ["LICENSE", "CONTENT-LICENSE.md", "TRADEMARKS.md", "THIRD-PARTY-NOTICES.md"]
          .map((file) => readFileSync(new URL("../../" + file, import.meta.url), "utf8"))
          .join("\n");
        notices.source = project + "\n" + notices.source;
      },
    },
  };
}

// Generate the precache list from actual production files, including content-hashed fonts.
function offline(): Plugin {
  return {
    name: "offline-disk",
    apply: "build",
    writeBundle(output) {
      const dir = output.dir!;
      const manifest = readdirSync(dir, { recursive: true, withFileTypes: true })
        .filter((e) => e.isFile() && e.name !== "sw.js")
        .map((e) =>
          join(e.parentPath, e.name)
            .slice(dir.length + 1)
            .replaceAll("\\", "/"),
        )
        .sort();
      const worker = readFileSync(fileURLToPath(new URL("worker.js", import.meta.url)), "utf8");
      const hash = createHash("sha256").update(worker);
      for (const path of manifest) hash.update(path).update(readFileSync(join(dir, path)));
      const revision = hash.digest("hex").slice(0, 20);
      writeFileSync(
        join(dir, "sw.js"),
        "const REVISION=" +
          JSON.stringify(revision) +
          ";\nconst FILES=" +
          JSON.stringify(manifest) +
          ";\n" +
          worker,
      );
    },
  };
}

export default defineConfig(({ mode }) => {
  // Select exactly one package at build time. The fixture stays separate from the adventure.
  const folder = mode === "trial" || mode === "trial-playtest" ? "trial" : "neptune";
  const root =
    mode === "studio" && process.env.FLOPPY_DISK
      ? resolve(process.env.FLOPPY_DISK)
      : fileURLToPath(new URL("../../games/" + folder, import.meta.url));
  // Only an exact, reviewed release can inherit a previous disk's saves.
  const hash = packageHash(root);
  const previous = new Map(Object.entries(upgrades)).get(hash);
  return {
    base: "./",
    resolve: { alias: { "@disk": root } },
    define: {
      __PACKAGE_HASH__: JSON.stringify(hash),
      __PREVIOUS_PACKAGE__: JSON.stringify(previous ?? null),
      __STANDALONE__: JSON.stringify(["studio", "playtest", "trial-playtest"].includes(mode)),
    },
    build: {
      outDir: "../../dist",
      emptyOutDir: true,
      assetsInlineLimit: 0,
      target: "es2022",
      license: { fileName: "licenses.md" },
    },
    plugins: [atlas(root), projectNotices(), offline()],
  };
});
