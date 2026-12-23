import { guideCommands, type Direction, type Intent, type Noun, type PlayerView } from "@floppy/core";
import type { Argument } from "@floppy/format";

type Action = Extract<Intent, { kind: "act" }>;
type Choice = { name: string; aliases: readonly string[]; intent: Action };
export interface Clarification {
  kind: "clarify";
  choices: readonly Choice[];
  message: string;
}
export interface ParseError {
  kind: "error";
  message: string;
}
export type Parsed = Intent | Clarification | ParseError;
const directions: Record<string, Direction> = {
  n: "north",
  north: "north",
  e: "east",
  east: "east",
  s: "south",
  south: "south",
  w: "west",
  west: "west",
  u: "up",
  up: "up",
  d: "down",
  down: "down",
};
const observations = {
  l: "look",
  look: "look",
  "look around": "look",
  i: "inventory",
  inventory: "inventory",
  exits: "exits",
  help: "help",
  "?": "help",
} as const;
const uiCommands = [
  "verbs",
  "actions",
  "undo",
  "save",
  "load",
  "restart",
  "hint",
  "history",
  "music on",
  "music off",
  "sound on",
  "sound off",
  "crt on",
  "crt off",
  "export",
  "import",
  "settings",
  "credits",
  "menu",
] as const;
export type UICommand = (typeof uiCommands)[number];

export function normalize(raw: string) {
  const clean = raw.normalize("NFC").trim().toLowerCase().replaceAll("’", "'").replace(/\s+/gu, " ");
  return clean === "?" ? clean : clean.replace(/[.!?,…]+$/u, "").trimEnd();
}
function valid(raw: string) {
  return raw.length <= 256 && !/[\r\n;\u2028\u2029]/.test(raw);
}
export function uiCommand(raw: string): UICommand | undefined {
  const text = normalize(raw);
  return valid(raw) ? uiCommands.find((cmd) => text === cmd) : undefined;
}
const error = (message: string): ParseError => ({ kind: "error", message });
const withoutArticle = (text: string) => text.replace(/^(?:an?|the)\s+/, "");
function alias(n: Pick<Noun, "name" | "aliases">, text: string) {
  return [n.name, ...n.aliases].some((a) => withoutArticle(normalize(a)) === text);
}
function strip(text: string, arg: Argument) {
  const prep = arg.prepositions
    ?.map(normalize)
    .sort((a, b) => b.length - a.length)
    .find((p) => text === p || text.startsWith(p + " "));
  return withoutArticle(prep ? text.slice(prep.length).trim() : text);
}
function resolve(v: PlayerView, arg: Argument, text: string): Noun[] {
  if (arg.kind === "number") {
    const number = text.match(/^(\d+)(?:\s*°|\s*degrees?)?$/)?.[1]?.replace(/^0+(?=\d)/, "");
    return number && number.length <= 64 ? [{ id: number, name: number, aliases: [number] }] : [];
  }
  const scope = arg.kind === "entity" ? [...v.visible, ...v.inventory] : v.topics;
  return scope.filter((n) => alias(n, text));
}
function splits(rest: string, count: number): string[][] {
  if (count === 0) return rest ? [] : [[]];
  if (count === 1) return [[rest]];
  const words = rest.split(" ");
  return words.slice(1).map((_, i) => [words.slice(0, i + 1).join(" "), words.slice(i + 1).join(" ")]);
}

function choose(verb: string, groups: Noun[][]): Action | Clarification {
  const choices: Choice[] = groups.map((group) => {
    const differing = group.filter((n, i) => groups.some((g) => g[i]!.id !== n.id));
    const inspect = group.length === 1 && (verb === "read" || verb === "examine");
    const canonical = inspect ? (group[0]!.inspectAs ?? verb) : verb;
    return {
      name: differing.map((n) => n.name).join(" / "),
      aliases: differing.flatMap((n) => [n.name, ...n.aliases]),
      intent: { kind: "act", verb: canonical, args: group.map((n) => n.id) },
    };
  });
  if (choices.length === 1) return choices[0]!.intent;
  return {
    kind: "clarify",
    choices,
    message:
      "Which do you mean? " +
      choices.map((c, i) => i + 1 + ". " + c.name).join("   ") +
      "   (Esc cancels)",
  };
}

function select(text: string, pending: Clarification): Action | undefined {
  if (/^\d+$/.test(text)) return pending.choices[Number(text) - 1]?.intent;
  const noun = withoutArticle(text);
  const matches = pending.choices.filter((c) =>
    c.aliases.some((a) => normalize(a) === noun || normalize(a).split(" ").includes(noun)),
  );
  return matches.length === 1 ? matches[0]!.intent : undefined;
}

function travel(target: string, v: PlayerView): Intent | ParseError | undefined {
  const name = target.replace(/^(?:to|into) /, "");
  if (Object.hasOwn(directions, name)) return { kind: "go", direction: directions[name]! };
  const exits = v.exits.filter((exit) => alias(exit, withoutArticle(name)));
  if (exits.length === 1) return { kind: "go", direction: exits[0]!.direction };
  if (exits.length > 1) return error("More than one exit leads there. Use a direction from EXITS.");
}

export function parse(raw: string, v: PlayerView, pending?: Clarification): Parsed {
  if (!valid(raw)) return error("One command per line, up to 256 characters.");
  const text = normalize(raw);
  if (!text) return error("Type a command, or HELP.");
  if (Object.hasOwn(directions, text)) return { kind: "go", direction: directions[text]! };
  const destination = text.replace(/^(?:go|walk|move|head|enter) /, "");
  if (destination !== text) {
    const move = travel(destination, v);
    if (move) return move;
  }
  if (Object.hasOwn(observations, text))
    return { kind: "observe", subject: observations[text as keyof typeof observations] };

  let verb = "",
    phrase = "";
  for (const [id, form] of Object.entries(v.grammar)) {
    for (const entry of form.phrases) {
      const prefix = normalize(entry);
      if (prefix.length > phrase.length && (text === prefix || text.startsWith(prefix + " "))) {
        verb = id;
        phrase = prefix;
      }
    }
  }
  if (!verb) {
    if (pending) return select(text, pending) ?? pending;
    const example = v.visible[0]?.name;
    return error(
      example
        ? "Try EXAMINE " + example.toUpperCase() + " or HELP."
        : "I don't know that command. Try HELP.",
    );
  }
  const { args } = v.grammar[verb]!;
  const rest = text.slice(phrase.length).trimStart();
  // An optional zero-argument GO entry supplies local movement synonyms.
  // Match longer authored phrases first. No additional destinations or rules.
  if (verb === "go" && !args.length)
    return travel(rest, v) ?? error("Where to? Try a direction or EXITS.");
  const possible = new Map<string, Noun[]>();
  const spent = new Map<string, Noun[]>();
  for (const parts of splits(rest, args.length)) {
    const words = parts.map((p, i) => strip(p, args[i]!));
    if (words.some((w) => !w)) continue;
    const groups = words.map((w, i) => resolve(v, args[i]!, w));
    if (groups.every((g) => g.length > 0)) {
      const combinations = groups.reduce<Noun[][]>(
        (sets, g) => sets.flatMap((a) => g.map((n) => [...a, n])),
        [[]],
      );
      for (const set of combinations) possible.set(set.map((n) => n.id).join("/"), set);
    } else {
      // Spent aliases have no independent scope. The entire previous trigger
      // must match, with no competing, currently visible meaning at any position.
      for (const memory of v.remembered) {
        if (
          memory.verb !== verb ||
          !memory.args.every(
            (n, i) =>
              alias(n, words[i]!) &&
              (!groups[i]!.length || groups[i]!.some((candidate) => candidate.id === n.id)),
          )
        )
          continue;
        spent.set(memory.args.map((n) => n.id).join("/"), [...memory.args]);
      }
    }
  }
  if (possible.size || spent.size) return choose(verb, [...(possible.size ? possible : spent).values()]);
  if (!rest && args.length)
    return error(phrase[0]!.toUpperCase() + phrase.slice(1) + " what? Try LOOK.");
  const last = args.at(-1);
  if (args.length === 2 && resolve(v, args[0]!, strip(rest, args[0]!)).length)
    return error(
      "What should follow " + (last!.prepositions?.[0]?.toUpperCase() ?? "that") + "? Try HELP.",
    );
  if (last?.kind === "topic")
    return error("That topic isn't clear yet. Try a conversation or look for a clue.");
  if (last?.kind === "number") return error("Use a number, with or without a degree sign.");
  return error(
    guideCommands(v).inventory
      ? "I can't match that here. Check LOOK or INVENTORY, or type HELP."
      : "I can't match that here. Try LOOK or HELP.",
  );
}
