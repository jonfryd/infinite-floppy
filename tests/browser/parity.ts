// Bundled only by the parity test. The production app never exports private state.
import { compile } from "@floppy/format";
import { begin, submit, view } from "@floppy/core";
import { parse } from "@floppy/parser";

export function trace(json: string, lines: string[], seed: number) {
  const pkg = compile(json);
  if (!pkg.ok) throw new Error(JSON.stringify(pkg.errors));
  let session = begin(pkg.game, seed);
  for (const line of lines) {
    const action = parse(line, view(pkg.game, session.state));
    if (action.kind === "error" || action.kind === "clarify") throw new Error(action.message);
    const next = submit(pkg.game, session, action, line);
    if (next.result.status !== "changed") throw new Error(line);
    session = next.session;
  }
  return JSON.stringify(session);
}
