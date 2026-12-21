import type { CompiledGame, Condition, Entity, TextVariant, Topic } from "@floppy/format";
import type { Direction, GameEvent, Noun, PlayerView, State } from "./types.ts";

export function start(g: CompiledGame, seed: number): State {
  if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff)
    throw new RangeError("Seed must be uint32");
  return {
    room: g.startRoom,
    placements: Object.fromEntries(Object.entries(g.entities).map(([id, e]) => [id, e.placement])),
    facts: { ...g.facts },
    stats: Object.fromEntries(Object.entries(g.stats).map(([id, s]) => [id, s.initial])),
    completed: [],
    ending: null,
    turn: 0,
    seed,
  };
}

function visible(g: CompiledGame, s: State, id: string): boolean {
  const place = s.placements[id];
  return (
    (place === s.room || place === "inventory") &&
    (g.entities[id]!.visibleWhen ?? []).every((c) => s.facts[c.id] === c.value)
  );
}

export function matches(g: CompiledGame, s: State, c: Condition): boolean {
  switch (c.op) {
    case "fact":
      return s.facts[c.id] === c.value;
    case "stat": {
      const stat = s.stats[c.id]!;
      return c.comparison === "eq"
        ? stat === c.value
        : c.comparison === "ge"
          ? stat >= c.value
          : stat <= c.value;
    }
    case "visible":
      return visible(g, s, c.entity);
    case "at":
      return s.room === c.room;
    case "has":
      return s.placements[c.item] === "inventory";
  }
}
export function eligible(g: CompiledGame, s: State, list: readonly Condition[]) {
  return list.every((c) => matches(g, s, c));
}
export function variant(g: CompiledGame, s: State, variants?: readonly TextVariant[]) {
  return variants?.find((v) => eligible(g, s, v.when))?.text;
}
export function hint(g: CompiledGame, s: State) {
  return s.ending ? undefined : g.hints.find((h) => eligible(g, s, h.when));
}
export function inScope(g: CompiledGame, s: State, verb: string, index: number, arg: string) {
  switch (g.verbs[verb]?.args[index]?.kind) {
    case "entity":
      return Object.hasOwn(g.entities, arg) && visible(g, s, arg);
    case "topic":
      return Object.hasOwn(g.topics, arg) && eligible(g, s, g.topics[arg]!.when);
    case "number":
      return /^(?:0|[1-9]\d*)$/.test(arg) && arg.length <= 64;
    default:
      return false;
  }
}
function noun(id: string, record: Entity | Topic): Noun {
  const noun: Noun = { id, name: record.name, aliases: record.aliases };
  if ("inspectAs" in record) noun.inspectAs = record.inspectAs;
  return noun;
}
export function view(g: CompiledGame, s: State): PlayerView {
  const room = g.rooms[s.room]!;
  const changes = room.variants?.find((v) => eligible(g, s, v.when));
  const ending = s.ending ? g.endings[s.ending] : undefined;
  const visibleHere: Noun[] = [],
    inventory: Noun[] = [],
    topics: Noun[] = [];
  for (const [id, e] of Object.entries(g.entities)) {
    if (visible(g, s, id))
      (s.placements[id] === "inventory" ? inventory : visibleHere).push(noun(id, e));
  }
  for (const [id, t] of Object.entries(g.topics)) if (eligible(g, s, t.when)) topics.push(noun(id, t));
  const remembered: PlayerView["remembered"][number][] = [];
  for (const {
    id,
    trigger: { verb, args },
  } of g.roomRules[s.room]!) {
    if (!s.completed.includes(id) || args.every((arg, i) => inScope(g, s, verb, i, arg))) continue;
    remembered.push({
      verb,
      args: args.map((arg, i) => {
        const kind = g.verbs[verb]!.args[i]!.kind;
        if (kind === "number") return { id: arg, name: arg, aliases: [arg] };
        return noun(arg, kind === "entity" ? g.entities[arg]! : g.topics[arg]!);
      }),
    });
  }
  const exits = Object.entries(room.exits).map(([direction, e]) => ({
    direction: direction as Direction,
    name: g.rooms[e.target]!.name,
    aliases: g.rooms[e.target]!.aliases ?? [],
    locked: !eligible(g, s, e.when),
  }));
  return {
    room: s.room,
    name: room.name,
    description: changes?.description ?? room.description,
    scene: ending?.scene ?? changes?.scene ?? room.scene,
    score: ending?.score ?? changes?.score ?? room.score,
    exits,
    visible: visibleHere,
    inventory,
    topics,
    remembered,
    ending: ending?.title ?? null,
    grammar: Object.fromEntries(
      Object.entries(g.verbs).map(([verb, { phrases, args }]) => [verb, { phrases, args }]),
    ),
  };
}

export function present(v: PlayerView): GameEvent {
  return { kind: "view", room: v.room, scene: v.scene, score: v.score };
}
export const commonVerbs = {
  examine: "EXAMINE (X)",
  read: "READ",
  take: "TAKE",
  use: "USE … ON …",
  talk: "TALK TO",
  ask: "ASK … ABOUT …",
  tell: "TELL … ABOUT …",
};
// HELP and the graphical Field Guide share the disk's own vocabulary.
// INVENTORY still works on disks where there is nothing to carry.
export function guideCommands(v: PlayerView) {
  const { go, take, read, talk } = v.grammar;
  return {
    movement: go?.args.length === 0 ? go.phrases[0]?.toUpperCase() : undefined,
    inventory: !!take || v.inventory.length > 0,
    read: read?.phrases[0]?.toUpperCase() ?? commonVerbs.read,
    talk: talk?.phrases[0]?.toUpperCase() ?? commonVerbs.talk,
  };
}
export function help(v: PlayerView) {
  const { movement, inventory, read, talk } = guideCommands(v);
  const verbs = Object.entries({ ...commonVerbs, read, talk })
    .filter(([id]) => Object.hasOwn(v.grammar, id))
    .map(([, label]) => label);
  return [
    "ACTIONS suggests verbs you can try here.",
    "VERBS lists special commands discovered so far.",
    "LOOK (L)  ·  EXITS" + (inventory ? "  ·  INVENTORY (I)" : ""),
    "Move with N, E, S, W, " + (movement ?? "GO") + " NORTH or GO TO an exit.",
    verbs.length ? "Try " + verbs.join(", ") + "." : "",
    "HINT builds from a nudge to an exact command.",
    "HISTORY shows your steps. UNDO reverses a turn.",
  ]
    .filter(Boolean)
    .join("\n");
}
export function exits(v: PlayerView): GameEvent {
  const labels = v.exits.map(
    (e) =>
      e.direction[0]!.toUpperCase() +
      e.direction.slice(1) +
      " → " +
      e.name +
      (e.locked ? " (locked)" : ""),
  );
  return { kind: "exits", text: labels.join("  ·  ") || "No visible exits." };
}
export function look(v: PlayerView): GameEvent[] {
  return [present(v), { kind: "text", text: v.description }, exits(v)];
}
