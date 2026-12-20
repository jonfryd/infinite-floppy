import { confirmation, look, start, view, type GameEvent } from "@floppy/core";
import type { CompiledGame } from "@floppy/format";
import { play } from "./proof.ts";

/** A readable reference run with the actual words and the explicit confirmation.
 * The proof also keeps every other shortest route as a command list. */
export function transcript(g: CompiledGame, commands: string[]) {
  const rows = [g.title + "  /  QA transcript (spoilers)", ""];
  let room = "";
  function display(events: readonly GameEvent[]) {
    for (const e of events) {
      if (e.kind === "view" && room !== e.room) {
        room = e.room;
        rows.push("[" + g.rooms[room]!.name + "]");
      }
      if ("text" in e) rows.push(e.text);
      if (e.kind === "ending") rows.push("◆ " + e.title + "  /  " + e.credits);
    }
  }
  const session = play(g, commands);
  display(look(view(g, start(g, session.state.seed))));
  for (const entry of session.entries) {
    rows.push("", "› " + entry.original);
    const prompt = confirmation(g, entry.before, entry.intent);
    if (prompt) rows.push(prompt, "[Confirmed]");
    display(entry.events);
  }
  return rows.join("\n") + "\n";
}
