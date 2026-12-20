import type { CompiledGame } from "@floppy/format";
import type { Session } from "./session.ts";
import type { State } from "./types.ts";
import { commonVerbs, eligible, inScope, view } from "./view.ts";

// Use the same guards as step(), including learned topics and spent items.
// Never return a trigger, its arguments, or the order of the rules.
function available(g: CompiledGame, state: State, ids: Set<string>) {
  if (state.ending) return;
  const rules = g.roomRules[state.room]!;
  for (const { id, trigger, when, effects } of rules) {
    if (state.completed.includes(id) || !eligible(g, state, when)) continue;
    const { verb, args } = trigger;
    // Wrong answers can still produce feedback after the puzzle is solved.
    // Keep ordinary conversation available even when a topic is exhausted.
    if (
      !effects.length &&
      !Object.hasOwn(commonVerbs, verb) &&
      rules.some((r) => r.trigger.verb === verb && state.completed.includes(r.id))
    )
      continue;
    if (args.every((value, i) => inScope(g, state, verb, i, value))) ids.add(verb);
  }
}

// A diagram can teach both steps at once. Recognize direct instructions
// such as "press the shutter" in delivered story text, never in player input,
// future dialogue, hints or undiscovered room variants.
function taught(g: CompiledGame, session: Session, ids: Set<string>) {
  const opening = session.entries[0]?.before ?? session.state;
  const lines = [view(g, opening).description];
  for (const { events } of session.entries) {
    for (const event of events) if (event.kind === "text") lines.push(event.text);
  }
  const words = (s: string) => s.normalize("NFC").toLowerCase().replace(/\s+/gu, " ");
  // Keep word and sentence boundaries. A verb ending one line and a noun
  // starting the next must not become an instruction.
  const joined = lines.map(words).join("\n");
  const text = " " + joined.replace(/[^\p{L}\p{N}' -]+/gu, " | ") + " ";
  for (const {
    trigger: { verb, args },
  } of g.rules) {
    if (ids.has(verb) || Object.hasOwn(commonVerbs, verb)) continue;
    const form = g.verbs[verb]!;
    const arg = form.args[0];
    if (!arg || arg.kind === "number") continue;
    const phrase = words(form.phrases[0]!);
    if (!text.includes(" " + phrase + " ")) continue;
    const noun = (arg.kind === "entity" ? g.entities : g.topics)[args[0]!]!;
    for (const prep of ["", ...(arg.prepositions ?? [])]) {
      const prefix = " " + phrase + (prep ? " " + words(prep) : "") + " ";
      const matches = (name: string) => {
        const target = words(name) + " ";
        return text.includes(prefix + target) || text.includes(prefix + "the " + target);
      };
      if (matches(noun.name) || noun.aliases.some(matches)) {
        ids.add(verb);
        break;
      }
    }
  }
}

export function vocabulary(g: CompiledGame, session: Session, mode: "actions" | "verbs"): string {
  const { state } = session;
  const ids = new Set<string>();
  available(g, state, ids);
  if (mode === "actions") {
    if (state.ending) return "The story has ended. Try UNDO, LOAD or RESTART.";
    // Ordinary inspections also work without a dedicated rule.
    const here = view(g, state);
    if (g.verbs.examine && (here.visible.length || here.inventory.length)) ids.add("examine");
  } else {
    // Derive discoveries from the active history so saves, undo and branching
    // need no extra state and an abandoned path can't teach a future command.
    for (const { before } of session.entries) available(g, before, ids);
    taught(g, session, ids);
    for (const id of Object.keys(commonVerbs)) ids.delete(id);
  }

  const labels = new Set<string>();
  for (const id of ids) {
    const form = g.verbs[id]!;
    const phrase = form.phrases[0]!.toUpperCase();
    // Standalone phrases can embed objects ("BUILD ALARM").
    labels.add(mode === "actions" && !form.args.length ? phrase.replace(/\s.+$/u, " …") : phrase);
  }
  const list = [...labels].sort().join("  ·  ");
  if (mode === "actions") return list ? "Try here  ·  " + list : "Try LOOK or EXITS.";
  return list ? "Discovered  ·  " + list : "No special verbs yet. Try ACTIONS for this room.";
}
