import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { fixture } from "../packages/verify/src/fixture.ts";

test("Four arrangements share the four-note motif and stay within the four voices", () => {
  const { scores, sounds } = fixture("neptune").assets;
  assert.deepEqual(Object.keys(scores).sort(), ["exploration", "resolution", "signal", "title"]);
  const voices = ["pulse1", "pulse2", "triangle", "noise"];
  for (const score of [...Object.values(scores), ...Object.values(sounds)]) {
    for (const voice of voices) {
      const notes = score.notes.filter((n) => n.voice === voice).sort((a, b) => a.start - b.start);
      let end = 0;
      for (const note of notes) {
        assert.ok(note.start >= end, voice + " overlaps at step " + note.start);
        end = note.start + note.duration;
      }
    }
  }
  for (const [id, score] of Object.entries(scores)) {
    assert.deepEqual(new Set(score.notes.map((n) => n.voice)), new Set(voices));
    const lead = score.notes.filter((n) => n.voice === "pulse1");
    assert.deepEqual(
      lead.slice(0, 4).map((n) => n.pitch % 12),
      [2, 9, 5, 4],
      id,
    );
    if (id === "signal") {
      const echo = (score.tempo * score.stepsPerBeat * 12) / 60;
      assert.equal(score.loopEnd, 4 * echo);
      for (let i = 0; i < 4; i++) {
        const notes = lead.filter((n) => n.start >= i * echo).slice(0, 4);
        assert.deepEqual(
          notes.map((n) => [n.start - i * echo, n.pitch]),
          [
            [0, 62],
            [3, 69],
            [6, 65],
            [8, 64],
          ],
        );
      }
    }
  }
});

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
