import { graph as oracle, paths as oraclePaths } from "../../../tools/Neptune-Model.mjs";
import { begin, submit, view, type Session, type State } from "@floppy/core";
import { parse } from "@floppy/parser";
import type { CompiledGame } from "@floppy/format";
import {
  Counterexample,
  compare,
  explore,
  proveReachable,
  type Exploration,
  type Graph,
  type Paths,
} from "./explore.ts";

export function play(g: CompiledGame, commands: readonly string[], from = begin(g, 317)): Session {
  let session = from;
  for (const [i, text] of commands.entries()) {
    const action = parse(text, view(g, session.state));
    if (action.kind === "error" || action.kind === "clarify")
      throw new Counterexample(commands.slice(0, i + 1), action.message);
    const { session: next, result } = submit(g, session, action, text);
    if (result.status !== "changed")
      throw new Counterexample(commands.slice(0, i + 1), JSON.stringify(result.events));
    session = next;
  }
  return session;
}

function projection(s: State) {
  if (s.ending) return "!" + s.ending;
  const { bypass_ready, ...flags } = { ...s.facts };
  flags.bypass = bypass_ready!;
  flags.jumper = s.placements.jumper === "inventory" || flags.bypass;
  flags.key = s.placements.key === "inventory";
  return (
    s.room +
    "|" +
    Object.keys(flags)
      .filter((k) => flags[k])
      .sort()
      .join(",")
  );
}

export function compareNeptune(g: CompiledGame, search: Exploration) {
  const projected: Graph = new Map(),
    paths: Paths = new Map();
  for (const [id, { state: s }] of search.nodes) {
    const node = projection(s);
    if (!paths.has(node)) paths.set(node, search.route(id));
    if (!s.ending && projected.has(node))
      throw new Counterexample(search.route(id), "Unexpected projection collision");
    if (
      s.placements.jumper !==
        (s.facts.bypass_ready ? "offstage" : s.facts.jumper ? "inventory" : "shop") ||
      s.placements.key !== (s.facts.key ? "inventory" : "med")
    )
      throw new Counterexample(search.route(id), "Placement and milestone disagree");
    const edges = new Map<string, string>();
    for (const [line, to] of search.edges.get(id)!)
      edges.set(line, projection(search.nodes.get(to)!.state));
    projected.set(node, edges);
  }
  compare(projected, oracle, paths, oraclePaths);
  for (const ending of Object.keys(g.endings)) {
    const path = oraclePaths.get("!" + ending)!;
    const final = play(g, path);
    if (final.state.ending !== ending) throw new Counterexample(path, "Wrong ending");
  }
  return projected;
}

export function prove(g: CompiledGame) {
  const search = explore(g);
  if (search.status === "INCONCLUSIVE")
    throw new Counterexample(search.prefix, "INCONCLUSIVE: reached 50,000 unique gameplay states.");
  const solutions = proveReachable(g, search);
  const graph = g.gameId === "neptune" ? compareNeptune(g, search) : search.edges;
  const variants = new Map<string, string[]>();
  let nonterminal = 0;
  for (const [id, { state: s }] of search.nodes) {
    if (!s.ending) {
      nonterminal++;
      continue;
    }
    const name = s.ending + (s.facts.confided ? "_confided" : "");
    if (!variants.has(name)) variants.set(name, search.route(id));
  }
  for (const [ending, route] of solutions) {
    if (play(g, route).state.ending !== ending) throw new Counterexample(route, "Failed parser replay");
  }
  return {
    nonterminal,
    terminalStates: search.nodes.size - nonterminal,
    endings: solutions.size,
    labeledTransitions: [...graph.values()].reduce((count, out) => count + out.size, 0),
    lostEndings: 0,
    routes: Object.fromEntries(variants),
  };
}
