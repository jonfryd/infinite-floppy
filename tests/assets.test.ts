import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { fixture } from "../packages/verify/src/fixture.ts";

test("Every plate is local, indexed and shares a single 32-color palette", () => {
  let palette: Buffer | undefined;
  for (const name of ["neptune", "trial"]) {
    const game = fixture(name);
    const dir = "games/" + name + "/";
    const scenes = Object.values(game.assets.scenes);
    assert.deepEqual(
      new Set(scenes.map((s) => s.file)),
      new Set(readdirSync(dir + "assets").map((f) => "assets/" + f)),
    );
    for (const scene of scenes) {
      const png = readFileSync(dir + scene.file);
      assert.equal(png.subarray(1, 4).toString(), "PNG");
      assert.equal(png.readUInt32BE(16), 320);
      assert.equal(
        png.readUInt32BE(20),
        ["assets/title.png", "assets/box.png", "assets/drive.png", "assets/inserted.png"].includes(
          scene.file,
        )
          ? 200
          : 120,
      );
      assert.equal(png[25], 3, "indexed color");
      const offset = png.indexOf("PLTE");
      assert.equal(png.readUInt32BE(offset - 4), 32 * 3);
      const colors = png.subarray(offset + 4, offset + 4 + 32 * 3);
      palette ??= colors;
      assert.deepEqual(colors, palette);
      for (const layer of scene.layers ?? []) {
        assert.ok(layer.y < png.readUInt32BE(20));
        assert.ok(palette.toString("hex").match(/.{6}/g)!.includes(layer.color.slice(1).toLowerCase()));
      }
    }
  }
});
