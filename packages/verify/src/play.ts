import { createInterface } from "node:readline";
import {
  begin,
  confirmation,
  hint,
  look,
  submit,
  undo,
  view,
  vocabulary,
  type GameEvent,
  type Intent,
} from "@floppy/core";
import { parse, uiCommand, type Clarification } from "@floppy/parser";
import { fixture } from "./fixture.ts";

const g = fixture(process.argv[2] ?? "neptune");
let session = begin(g, 317);
const current = () => view(g, session.state);
function display(events: readonly GameEvent[]) {
  for (const e of events) {
    if ("text" in e) console.log(e.text);
    if (e.kind === "ending") console.log(e.title + "\n" + e.credits + "\nUNDO to try another choice.");
  }
}
function room() {
  console.log("\n" + current().name + "  /  Turn " + session.state.turn);
  display(look(current()));
}
let pending: Clarification | undefined;
let choice: { intent: Intent; line: string } | undefined;
let level = 0,
  objective = "";
function run(line: string) {
  if (choice) {
    if (!/^y(es)?$/i.test(line.trim())) {
      choice = undefined;
      console.log("Cancelled.");
      return;
    }
    accept(choice.intent, choice.line);
    choice = undefined;
    return;
  }
  if (line === "\x1b" || line === "cancel") {
    pending = undefined;
    return;
  }
  const ui = uiCommand(line);
  if (ui === "verbs" || ui === "actions") {
    console.log(vocabulary(g, session, ui));
    return;
  }
  if (ui) {
    pending = undefined;
    if (ui === "undo") {
      session = undo(session);
      room();
    } else if (ui === "hint") {
      const next = hint(g, session.state);
      if (next) {
        if (objective !== next.id) level = 0;
        objective = next.id;
        console.log(next.clues[Math.min(level++, 2)]);
      }
    } else if (ui === "history") console.log(session.entries.map((e) => e.original).join("\n"));
    else console.log("Use the browser for this control.");
    return;
  }
  const action = parse(line, current(), pending);
  pending = action.kind === "clarify" ? action : undefined;
  if (action.kind === "error" || action.kind === "clarify") {
    console.log(action.message);
    return;
  }
  const prompt = confirmation(g, session.state, action);
  if (prompt) {
    choice = { intent: action, line };
    console.log(prompt + " [y/N]");
    return;
  }
  accept(action, line);
}
function accept(intent: Intent, line: string) {
  const applied = submit(g, session, intent, line);
  session = applied.session;
  if (intent.kind === "go" && applied.result.status === "changed") console.log("\n" + current().name);
  display(applied.result.events);
}
const input = createInterface({ input: process.stdin, output: process.stdout, prompt: "> " });
console.log(g.title + "  •  Type HELP, HINT or UNDO. Ctrl-D quits.");
room();
input.prompt();
input.on("line", (line) => {
  run(line);
  input.prompt();
});
