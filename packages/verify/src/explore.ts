import type { CompiledGame } from "@floppy/format";
import { enumerate, start, step, view, type Intent, type State } from "@floppy/core";
import { parse } from "@floppy/parser";

export type Graph = Map<string, Map<string, string>>;
export type Paths = Map<string, string[]>;
type Node = { state: State; parent: string | null; command: string };
type Search = { nodes: Map<string, Node>; edges: Graph; route: (id: string) => string[] };
export type Exploration = Search &
  ({ status: "COMPLETE" } | { status: "INCONCLUSIVE"; prefix: string[] });

function key(s: State): string {
  // History order and turn number never affect transitions.
  return JSON.stringify([s.room, s.placements, s.facts, s.stats, [...s.completed].sort(), s.ending]);
}
function command(g: CompiledGame, intent: Intent) {
  if (intent.kind === "go") return "go " + intent.direction;
  if (intent.kind !== "act") throw new Error("Cannot enumerate observations");
  const v = g.verbs[intent.verb]!;
  return [
    v.phrases[0],
    ...intent.args.flatMap((id, i) => {
      const arg = v.args[i]!;
      const record =
        arg.kind === "topic" ? g.topics[id] : arg.kind === "entity" ? g.entities[id] : undefined;
      return [arg.prepositions?.[0], record?.aliases[0] ?? id];
    }),
  ]
    .filter(Boolean)
    .join(" ");
}

export class Counterexample extends Error {
  constructor(
    public readonly prefix: string[],
    reason: string,
  ) {
    super(reason + "\nShortest counterexample: " + (prefix.join(" → ") || "(initial state)"));
  }
}

export function explore(g: CompiledGame, limit = 50000): Exploration {
  const initial = start(g, 317);
  const nodes = new Map<string, Node>([[key(initial), { state: initial, parent: null, command: "" }]]);
  const edges: Graph = new Map();
  function route(id: string) {
    const commands: string[] = [];
    for (let n = nodes.get(id)!; n.parent !== null; n = nodes.get(n.parent)!) commands.push(n.command);
    return commands.reverse();
  }
  for (const [id, { state }] of nodes) {
    const out = new Map<string, string>();
    edges.set(id, out);
    for (const action of enumerate(g, state)) {
      const line = command(g, action);
      const parsed = parse(line, view(g, state));
      if (JSON.stringify(parsed) !== JSON.stringify(action))
        throw new Counterexample(
          [...route(id), line],
          "Parser disagrees with authored intent " +
            JSON.stringify(action) +
            " → " +
            JSON.stringify(parsed),
        );
      const next = step(g, state, action).state;
      const to = key(next);
      if (out.has(line)) throw new Counterexample([...route(id), line], "Duplicate command label");
      out.set(line, to);
      if (!nodes.has(to)) {
        if (nodes.size >= limit)
          return { status: "INCONCLUSIVE", prefix: [...route(id), line], nodes, edges, route };
        nodes.set(to, { state: next, parent: id, command: line });
      }
    }
  }
  return { status: "COMPLETE", nodes, edges, route };
}

/** Walk backwards from all variants of each ending over the unprojected graph. */
export function proveReachable(g: CompiledGame, search: Exploration) {
  if (search.status !== "COMPLETE") throw new Error("INCONCLUSIVE at " + search.nodes.size + " states");
  const incoming = new Map([...search.nodes.keys()].map((k) => [k, new Set<string>()]));
  for (const [source, edges] of search.edges)
    for (const to of edges.values()) incoming.get(to)!.add(source);
  const paths: Paths = new Map();
  for (const ending of Object.keys(g.endings)) {
    const seen = new Set<string>();
    for (const [id, { state }] of search.nodes)
      if (state.ending === ending) {
        seen.add(id);
        if (!paths.has(ending)) paths.set(ending, search.route(id));
      }
    for (const id of seen) for (const source of incoming.get(id)!) seen.add(source);
    for (const [id, { state }] of search.nodes)
      if (!state.ending && !seen.has(id))
        throw new Counterexample(search.route(id), "Lost access to " + ending);
  }
  return paths;
}

export function compare(actual: Graph, expected: Graph, actualPaths: Paths, expectedPaths: Paths) {
  const errors: Counterexample[] = [];
  function check(a: Graph, b: Graph, paths: Paths, side: string) {
    for (const [id, edges] of a) {
      const other = b.get(id);
      if (!other) errors.push(new Counterexample(paths.get(id)!, side + " only state: " + id));
      else
        for (const [line, target] of edges) {
          if (other.get(line) !== target)
            errors.push(
              new Counterexample(
                [...paths.get(id)!, line],
                side +
                  " transition: " +
                  id +
                  " → " +
                  target +
                  "; other: " +
                  (other.get(line) ?? "missing"),
              ),
            );
        }
    }
  }
  check(actual, expected, actualPaths, "Engine");
  check(expected, actual, expectedPaths, expectedPaths === actualPaths ? "Reference" : "Model");
  if (errors.length) throw errors.sort((a, b) => a.prefix.length - b.prefix.length)[0];
}
