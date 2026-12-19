import type { Game, Condition, Entity, TextVariant, RoomVariant } from "./game.generated.ts";
import type { Diagnostic } from "./index.ts";

export function checkReferences(g: Game, files?: ReadonlySet<string>) {
  const errors: Diagnostic[] = [];
  function fail(path: string, code: string, message: string) {
    errors.push({ path, code, message });
  }
  function ref(table: object, key: string, path: string, kind: string) {
    if (Object.hasOwn(table, key)) return true;
    fail(
      path,
      "MISSING_" + kind.toUpperCase(),
      "Declare " + kind + " '" + key + "' or change this reference.",
    );
    return false;
  }
  function resource(file: string, path: string) {
    if (files && !files.has(file)) fail(path, "MISSING_FILE", "Include '" + file + "' in this package.");
  }
  function placement(to: string, entity: Entity, path: string) {
    if (to === "inventory" && !entity.portable)
      fail(path, "NOT_PORTABLE", "Only portable items can enter inventory.");
    else if (!["inventory", "offstage"].includes(to) && !Object.hasOwn(g.rooms, to))
      fail(path, "PLACEMENT", "Use a declared room, inventory or offstage.");
  }
  function conditions(list: Condition[], base: string) {
    list.forEach((c, i) => {
      const path = base + "[" + i + "].";
      switch (c.op) {
        case "at":
          ref(g.rooms, c.room, path + "room", "room");
          break;
        case "visible":
          ref(g.entities, c.entity, path + "entity", "entity");
          break;
        case "has":
          if (ref(g.entities, c.item, path + "item", "entity") && !g.entities[c.item]!.portable)
            fail(path + "item", "NOT_PORTABLE", "Require a portable item.");
          break;
        case "fact":
          ref(g.facts, c.id, path + "id", "fact");
          break;
        case "stat":
          if (ref(g.stats, c.id, path + "id", "stat")) {
            const { min, max } = g.stats[c.id]!;
            if (c.value < min || c.value > max)
              fail(path + "value", "STAT_RANGE", "Use a value within the stat bounds.");
          }
      }
    });
  }
  function art(record: { scene?: string; score?: string }, base: string) {
    if (record.scene) ref(g.assets.scenes, record.scene, base + ".scene", "scene");
    if (record.score) ref(g.assets.scores, record.score, base + ".score", "score");
  }
  function variants(list: (TextVariant | RoomVariant)[] | undefined, base: string) {
    list?.forEach((v, i) => {
      const path = base + ".variants[" + i + "]";
      conditions(v.when, path + ".when");
      if (!("text" in v)) art(v, path);
    });
  }
  ref(g.rooms, g.startRoom, "$.startRoom", "room");
  for (const [id, r] of Object.entries(g.rooms)) {
    const path = "$.rooms." + id;
    if (id === "offstage" || id === "inventory")
      fail(path, "RESERVED_ROOM", "Choose a name distinct from placement keywords.");
    art(r, path);
    variants(r.variants, path);
    for (const [dir, exit] of Object.entries(r.exits)) {
      const p = path + ".exits." + dir;
      ref(g.rooms, exit.target, p + ".target", "room");
      conditions(exit.when, p + ".when");
    }
  }
  for (const [id, e] of Object.entries(g.entities)) {
    const path = "$.entities." + id;
    placement(e.placement, e, path + ".placement");
    if (e.inspectAs) {
      for (const name of ["read", "examine"]) {
        const verb = g.verbs[name];
        if (verb?.args.length !== 1 || verb.args[0]?.kind !== "entity")
          fail(
            path + ".inspectAs",
            "INSPECTION_VERB",
            "Declare READ and EXAMINE with one entity argument each.",
          );
      }
    }
    conditions(e.visibleWhen ?? [], path + ".visibleWhen");
    variants(e.variants, path);
  }
  for (const [id, t] of Object.entries(g.topics)) conditions(t.when, "$.topics." + id + ".when");
  for (const [id, s] of Object.entries(g.stats)) {
    if (s.initial < s.min || s.initial > s.max)
      fail("$.stats." + id + ".initial", "STAT_RANGE", "Require min ≤ initial ≤ max.");
  }
  const phrases = new Set<string>();
  for (const [id, v] of Object.entries(g.verbs)) {
    for (const [i, phrase] of v.phrases.entries()) {
      const key = phrase.normalize("NFC").trim().toLowerCase().replace(/\s+/gu, " ");
      if (phrases.has(key))
        fail(
          "$.verbs." + id + ".phrases[" + i + "]",
          "DUPLICATE_PHRASE",
          "Assign each verb phrase once.",
        );
      phrases.add(key);
    }
  }
  const triggers = new Set<string>();
  function uniqueIds(records: { id: string }[], key: string) {
    const ids = new Set<string>();
    records.forEach(({ id }, i) => {
      if (ids.has(id))
        fail("$." + key + "[" + i + "].id", "DUPLICATE_ID", "Use a unique " + key + " ID.");
      ids.add(id);
    });
  }
  uniqueIds(g.rules, "rules");
  uniqueIds(g.hints, "hints");
  g.rules.forEach((r, i) => {
    const p = "$.rules[" + i + "]";
    ref(g.rooms, r.room, p + ".room", "room");
    const { verb, args } = r.trigger;
    const key = [r.room, verb, ...args].join("/");
    if (triggers.has(key))
      fail(p + ".trigger", "DUPLICATE_TRIGGER", "Use one canonical trigger per room.");
    triggers.add(key);
    if (ref(g.verbs, verb, p + ".trigger.verb", "verb")) {
      const pattern = g.verbs[verb]!.args;
      if (args.length !== pattern.length)
        fail(p + ".trigger.args", "ARGUMENT_COUNT", "Match the verb argument count.");
      args.forEach((arg, j) => {
        const path = p + ".trigger.args[" + j + "]";
        switch (pattern[j]?.kind) {
          case "entity":
            ref(g.entities, arg, path, "entity");
            if (verb === "read" || verb === "examine") {
              const canonical = g.entities[arg]?.inspectAs;
              if (canonical && verb !== canonical)
                fail(
                  p + ".trigger.verb",
                  "INSPECTION_VERB",
                  "Use the canonical inspection verb '" + canonical + "' for this entity.",
                );
            }
            break;
          case "topic":
            ref(g.topics, arg, path, "topic");
            break;
          case "number":
            if (!/^\d+$/.test(arg)) fail(path, "NUMBER", "Use a decimal token without leading zeroes.");
        }
      });
    }
    conditions(r.when, p + ".when");
    r.effects.forEach((e, j) => {
      const path = p + ".effects[" + j + "]";
      switch (e.op) {
        case "setFact":
          ref(g.facts, e.id, path + ".id", "fact");
          break;
        case "addStat":
          ref(g.stats, e.id, path + ".id", "stat");
          break;
        case "moveEntity":
          if (ref(g.entities, e.entity, path + ".entity", "entity"))
            placement(e.to, g.entities[e.entity]!, path + ".to");
          break;
        case "cue":
          ref(g.assets.sounds, e.asset, path + ".asset", "sound");
          break;
        case "end":
          ref(g.endings, e.id, path + ".id", "ending");
          if (j !== r.effects.length - 1)
            fail(path, "END_ORDER", "Use a single end effect as the final effect.");
      }
    });
  });
  g.hints.forEach((h, i) => conditions(h.when, "$.hints[" + i + "].when"));
  for (const [id, e] of Object.entries(g.endings)) {
    art(e, "$.endings." + id);
    variants(e.variants, "$.endings." + id);
  }
  for (const [id, scene] of Object.entries(g.assets.scenes)) {
    const path = "$.assets.scenes." + id;
    resource(scene.file, path + ".file");
    scene.layers?.forEach((layer, i) => {
      if (layer.x + layer.width > 320)
        fail(path + ".layers[" + i + "]", "LAYER_BOUNDS", "Keep the layer within 320 pixels.");
    });
  }
  for (const [id, file] of Object.entries(g.assets.sprites)) resource(file, "$.assets.sprites." + id);
  for (const bank of ["scores", "sounds"] as const) {
    for (const [id, s] of Object.entries(g.assets[bank])) {
      const p = "$.assets." + bank + "." + id;
      if (s.loopEnd <= s.loopStart) fail(p + ".loopEnd", "LOOP_RANGE", "End the loop after its start.");
      s.notes.forEach((note, i) => {
        if (note.start + note.duration > s.loopEnd)
          fail(p + ".notes[" + i + "]", "NOTE_RANGE", "End this note within the score.");
      });
    }
  }
  const ui = g.presentation;
  if (ui?.titleScene) ref(g.assets.scenes, ui.titleScene, "$.presentation.titleScene", "scene");
  if (ui?.boxScene) ref(g.assets.scenes, ui.boxScene, "$.presentation.boxScene", "scene");
  if (ui?.driveScene) ref(g.assets.scenes, ui.driveScene, "$.presentation.driveScene", "scene");
  if (ui?.insertedScene) ref(g.assets.scenes, ui.insertedScene, "$.presentation.insertedScene", "scene");
  if (ui?.titleScore) ref(g.assets.scores, ui.titleScore, "$.presentation.titleScore", "score");
  if (ui?.insertSound) ref(g.assets.sounds, ui.insertSound, "$.presentation.insertSound", "sound");
  return errors;
}
