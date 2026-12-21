import type { PlayerView } from "@floppy/core";

type Row = [string, string];

export function fieldGuide(view: PlayerView) {
  const guide = document.createElement("div");
  guide.className = "guide";
  function group(title: string, rows: Row[]) {
    if (!rows.length) return;
    const section = document.createElement("section");
    const heading = document.createElement("h3");
    heading.textContent = title;
    const list = document.createElement("dl");
    for (const [command, description] of rows) {
      const term = document.createElement("dt");
      term.textContent = command;
      const detail = document.createElement("dd");
      detail.textContent = description;
      list.append(term, detail);
    }
    section.append(heading, list);
    guide.append(section);
  }

  group("Help & history", [
    ["ACTIONS", "Show verbs to try here"],
    ["VERBS", "Special verbs found so far"],
    ["HINT", "Repeat for a stronger clue"],
    ["HISTORY", "Review your steps"],
    ["UNDO", "Undo a turn or an ending"],
  ]);
  const movement =
    view.grammar.go?.args.length === 0 ? view.grammar.go.phrases[0]?.toUpperCase() : undefined;
  group("Exploring", [
    ["LOOK (L)", "Describe the room"],
    ["EXITS", "Show ways out"],
    ["N E S W", "Move in a direction"],
    ["GO TO", "Follow a named exit"],
    ...(movement ? [[movement + " N", "Move north"] as Row] : []),
    ["INVENTORY (I)", "What you carry"],
  ]);
  const patterns: Record<string, Row> = {
    examine: ["EXAMINE (X)", "an object"],
    read: view.grammar.read?.phrases[0] === "study" ? ["STUDY", "a detail"] : ["READ", "a message"],
    take: ["TAKE", "an item"],
    use: ["USE", "item ON target"],
    talk: [view.grammar.talk?.phrases[0]?.toUpperCase() ?? "TALK TO", "someone nearby"],
    ask: ["ASK", "person ABOUT topic"],
    tell: ["TELL", "person ABOUT topic"],
  };
  group(
    "Objects & people",
    Object.entries(patterns)
      .filter(([id]) => Object.hasOwn(view.grammar, id))
      .map(([, row]) => row),
  );
  group("Controls", [
    ["↑ ↓", "Recall commands"],
    ["Page Up / Down", "Scroll the story"],
    ["Esc", "Cancel or open menu"],
    ["F2", "Open settings"],
    ["SAVE", "Store your progress"],
    ["LOAD", "Restore a save"],
    ["RESTART", "Start over"],
  ]);
  return guide;
}
