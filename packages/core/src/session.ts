import { readJSON, type CompiledGame } from "@floppy/format";
import type { GameEvent, Intent, Result, State } from "./types.ts";
import { start } from "./view.ts";
import { step } from "./step.ts";

export interface Entry {
  before: State;
  intent: Intent;
  original: string;
  events: readonly GameEvent[];
}
export interface Session {
  state: State;
  entries: readonly Entry[];
}

export function begin(g: CompiledGame, seed: number): Session {
  return { state: start(g, seed), entries: [] };
}

export function submit(
  g: CompiledGame,
  session: Session,
  intent: Intent,
  original: string,
): { session: Session; result: Result } {
  const result = step(g, session.state, intent);
  if (result.status !== "changed") return { session, result };
  const entry: Entry = { before: session.state, intent, original, events: result.events };
  return { session: { state: result.state, entries: [...session.entries, entry] }, result };
}

export function undo(session: Session): Session {
  const last = session.entries.at(-1);
  return last ? { state: last.before, entries: session.entries.slice(0, -1) } : session;
}

export function save(g: CompiledGame, digest: string, session: Session): string {
  return JSON.stringify({
    version: 1,
    gameId: g.gameId,
    revision: g.revision,
    digest,
    seed: session.state.seed,
    log: session.entries.map(({ intent, original }) => ({ intent, original })),
  });
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function keys(obj: Record<string, unknown>, fields: string[]) {
  return Object.keys(obj).length === fields.length && fields.every((key) => Object.hasOwn(obj, key));
}
function validIntent(o: unknown): o is Intent {
  if (!record(o)) return false;
  if (o.kind === "go")
    return (
      keys(o, ["kind", "direction"]) &&
      typeof o.direction === "string" &&
      ["north", "east", "south", "west", "up", "down"].includes(o.direction)
    );
  return (
    o.kind === "act" &&
    keys(o, ["kind", "verb", "args"]) &&
    typeof o.verb === "string" &&
    Array.isArray(o.args) &&
    o.args.length <= 2 &&
    o.args.every((a) => typeof a === "string")
  );
}

export type RestoreResult = { ok: true; session: Session } | { ok: false; error: string };
const invalid = (error: string): RestoreResult => ({ ok: false, error });

/** Rebuild independently. Never deserialize state, events, or a proposed ending. */
export function restore(
  g: CompiledGame,
  digest: string,
  raw: string,
  previous: { revision: number; digest: string } | null = null,
): RestoreResult {
  const parsed = readJSON(raw, 8 * 1024 * 1024);
  if (!parsed.ok) return invalid("Invalid save file. " + parsed.errors[0]!.message);
  const input = parsed.value;
  if (
    !record(input) ||
    !keys(input, ["version", "gameId", "revision", "digest", "seed", "log"]) ||
    !Array.isArray(input.log) ||
    typeof input.seed !== "number" ||
    !Number.isInteger(input.seed) ||
    input.seed < 0 ||
    input.seed > 0xffffffff
  )
    return invalid("Malformed save. Check the file and try again.");
  // The host can pin one compatible release. Both identities require a full replay.
  const current = input.revision === g.revision && input.digest === digest;
  const upgrade = previous && input.revision === previous.revision && input.digest === previous.digest;
  if (input.version !== 1 || input.gameId !== g.gameId || !(current || upgrade))
    return invalid("This save belongs to a different game or revision.");
  let state = start(g, input.seed);
  const entries: Entry[] = [];
  for (const [i, item] of input.log.entries()) {
    if (
      !record(item) ||
      !keys(item, ["intent", "original"]) ||
      !validIntent(item.intent) ||
      typeof item.original !== "string" ||
      !item.original.trim() ||
      item.original.length > 256 ||
      /[\n\r]/.test(item.original)
    )
      return invalid("Malformed command on turn " + (i + 1) + ".");
    const result = step(g, state, item.intent);
    if (result.status !== "changed") return invalid("Impossible action on turn " + (i + 1) + ".");
    entries.push({ before: state, intent: item.intent, original: item.original, events: result.events });
    state = result.state;
  }
  return { ok: true, session: { state, entries } };
}
