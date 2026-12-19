import type { CompiledGame, Rule } from "@floppy/format";
import type { GameEvent, Intent, Result, State } from "./types.ts";
import { eligible, exits, inScope, look, matches, present, variant, view } from "./view.ts";

function message(s: State, text: string, status: Result["status"] = "observed"): Result {
  return { status, state: s, events: [{ kind: "text", text }] };
}
function blocked(s: State, text: string) {
  return message(s, text, "blocked");
}
function invalid(s: State) {
  return blocked(s, "That action could not be completed. Nothing changed.");
}

function observe(
  g: CompiledGame,
  s: State,
  subject: Extract<Intent, { kind: "observe" }>["subject"],
): Result {
  const v = view(g, s);
  switch (subject) {
    case "inventory":
      return message(
        s,
        v.inventory.length
          ? "Carrying: " + v.inventory.map((n) => n.name).join(", ") + "."
          : "You aren't carrying anything.",
      );
    case "exits":
      return { status: "observed", state: s, events: [exits(v)] };
    case "help":
      return message(
        s,
        "Type one action at a time. LOOK (L), EXAMINE (X) a thing, READ, TAKE, TALK TO someone, INVENTORY (I), EXITS. Move with NORTH, EAST, SOUTH, WEST or N E S W. HINT offers three levels of help. HISTORY, SAVE, LOAD, UNDO. Esc opens the menu.",
      );
    case undefined:
    case "look":
      return { status: "observed", state: s, events: look(v) };
    default:
      return blocked(s, "Try LOOK or HELP.");
  }
}

function sameValues<T>(a: Readonly<Record<string, T>>, b: Record<string, T>) {
  return Object.keys(a).every((k) => a[k] === b[k]);
}

/** A draft owns every new value and cue until the last effect succeeds. */
function apply(g: CompiledGame, s: State, r: Rule): Result {
  const failed = r.when.find((c) => !matches(g, s, c));
  if (failed) return blocked(s, failed.blocked ?? r.blocked);
  const facts = { ...s.facts },
    stats = { ...s.stats },
    placements = { ...s.placements };
  const events: GameEvent[] = [{ kind: "text", text: r.success }];
  let ending: string | null = null;
  for (const effect of r.effects) {
    if (ending) return invalid(s);
    switch (effect.op) {
      case "setFact":
        if (!Object.hasOwn(g.facts, effect.id) || typeof effect.value !== "boolean") return invalid(s);
        facts[effect.id] = effect.value;
        break;
      case "addStat": {
        if (!Object.hasOwn(g.stats, effect.id)) return invalid(s);
        const limits = g.stats[effect.id]!;
        const value = stats[effect.id]! + effect.amount;
        if (!Number.isInteger(value) || value < limits.min || value > limits.max) return invalid(s);
        stats[effect.id] = value;
        break;
      }
      case "moveEntity": {
        const { entity, to } = effect;
        if (!Object.hasOwn(g.entities, entity)) return invalid(s);
        if (
          to === "inventory"
            ? !g.entities[entity]!.portable
            : to !== "offstage" && !Object.hasOwn(g.rooms, to)
        )
          return invalid(s);
        placements[entity] = to;
        break;
      }
      case "cue":
        if (!Object.hasOwn(g.assets.sounds, effect.asset)) return invalid(s);
        events.push({ kind: "cue", asset: effect.asset });
        break;
      case "end":
        if (!Object.hasOwn(g.endings, effect.id)) return invalid(s);
        ending = effect.id;
        break;
      default:
        return invalid(s);
    }
  }
  if (
    !ending &&
    sameValues(s.facts, facts) &&
    sameValues(s.placements, placements) &&
    sameValues(s.stats, stats)
  )
    return { status: "observed", state: s, events };
  const state: State = {
    ...s,
    placements,
    facts,
    stats,
    ending,
    turn: s.turn + 1,
    completed: r.once === false ? s.completed : [...s.completed, r.id],
  };
  events.push(present(view(g, state)));
  if (ending) {
    const finale = g.endings[ending]!;
    events.push({ kind: "text", text: finale.epilogue });
    const line = variant(g, state, finale.variants);
    if (line) events.push({ kind: "text", text: line });
    events.push({ kind: "ending", title: finale.title, credits: g.presentation?.credits ?? g.title });
  }
  return { status: "changed", state, events };
}

export function step(g: CompiledGame, s: State, intent: Intent): Result {
  if (intent.kind === "observe") return observe(g, s, intent.subject);
  if (s.ending) return blocked(s, "The story has ended. UNDO the choice, LOAD a save or RESTART.");
  if (intent.kind === "go") {
    const available = g.rooms[s.room]!.exits;
    if (!Object.hasOwn(available, intent.direction)) return blocked(s, "No exit that way. Try EXITS.");
    const exit = available[intent.direction]!;
    if (!eligible(g, s, exit.when)) return blocked(s, exit.blocked);
    if (exit.target === s.room) return observe(g, s, "look");
    const state = { ...s, room: exit.target, turn: s.turn + 1 };
    return { status: "changed", state, events: look(view(g, state)) };
  }
  if (intent.kind !== "act" || !Object.hasOwn(g.verbs, intent.verb))
    return blocked(s, "Try HELP for available commands.");
  const { verb, args } = intent;
  const pattern = g.verbs[verb]!;
  if (
    !Array.isArray(args) ||
    args.length !== pattern.args.length ||
    !args.every((x) => typeof x === "string")
  )
    return blocked(s, "Check the command's objects.");
  const rules = g.roomRules[s.room]!;
  const rule = rules.find(
    (r) => r.trigger.verb === verb && r.trigger.args.every((a, i) => args[i] === a),
  );
  // Matches of a completed trigger are *always* read-only, even for spent items.
  if (rule && s.completed.includes(rule.id))
    return message(s, rule.repeat ?? "You've already done that.");
  if (!args.every((value, i) => inScope(g, s, verb, i, value)))
    return blocked(s, "That isn't available here. Try LOOK or INVENTORY.");
  if (rule) return apply(g, s, rule);
  if (pattern.wrongNumber) {
    const candidates = rules.filter(
      (r) =>
        r.trigger.verb === verb &&
        r.trigger.args.every((a, i) => pattern.args[i]!.kind === "number" || a === args[i]),
    );
    if (candidates.length) {
      // Numeric feedback can itself contain a clue. Check the same gates
      // as an exact match, without ever applying a near match's effects.
      const open = candidates.filter((r) => !s.completed.includes(r.id));
      if (!open.length) return blocked(s, candidates[0]!.repeat ?? "You've already done that.");
      if (open.some((r) => eligible(g, s, r.when))) return blocked(s, pattern.wrongNumber);
      const first = open[0]!;
      return blocked(s, first.when.find((c) => !matches(g, s, c))?.blocked ?? first.blocked);
    }
  }
  if ((verb === "examine" || verb === "read") && pattern.args[0]?.kind === "entity") {
    const entity = g.entities[args[0]!]!;
    return message(s, variant(g, s, entity.variants) ?? entity.description);
  }
  if (verb === "take" && s.placements[args[0]!] === "inventory")
    return message(s, "You're already carrying that.");
  return blocked(s, "That doesn't work here. Try examining the object, or type HINT.");
}

/** UI preview only. A confirmation never owns the transition or changes the save log. */
export function confirmation(g: CompiledGame, s: State, intent: Intent): string | undefined {
  if (s.ending || intent.kind !== "act") return;
  const ending = step(g, s, intent).state.ending;
  return ending ? g.endings[ending]!.confirm : undefined;
}

export function enumerate(g: CompiledGame, s: State): readonly Intent[] {
  if (s.ending) return [];
  const intents: Intent[] = [];
  for (const direction of Object.keys(
    g.rooms[s.room]!.exits,
  ) as (keyof (typeof g.rooms)[string]["exits"])[])
    intents.push({ kind: "go", direction });
  for (const { trigger } of g.roomRules[s.room]!) intents.push({ kind: "act", ...trigger });
  return intents.filter((intent) => step(g, s, intent).status === "changed");
}
