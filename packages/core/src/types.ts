import type { Room, Verb } from "@floppy/format";

export type Direction = keyof Room["exits"];
export type Intent =
  | { kind: "go"; direction: Direction }
  | { kind: "act"; verb: string; args: readonly string[] }
  | { kind: "observe"; subject?: "look" | "inventory" | "exits" | "help" };

export interface State {
  readonly room: string;
  readonly placements: Readonly<Record<string, string>>;
  readonly facts: Readonly<Record<string, boolean>>;
  readonly stats: Readonly<Record<string, number>>;
  readonly completed: readonly string[];
  readonly ending: string | null;
  readonly turn: number;
  readonly seed: number;
}

export type GameEvent =
  | { kind: "text" | "exits"; text: string }
  | { kind: "cue"; asset: string }
  | { kind: "view"; room: string; scene: string; score: string }
  | { kind: "ending"; title: string; credits: string };

export interface Result {
  status: "changed" | "blocked" | "observed";
  state: State;
  events: readonly GameEvent[];
}

export type Noun = {
  id: string;
  name: string;
  aliases: readonly string[];
  inspectAs?: "read" | "examine";
};
export type KnownExit = {
  direction: Direction;
  name: string;
  aliases: readonly string[];
  locked: boolean;
};
export interface PlayerView {
  room: string;
  name: string;
  description: string;
  scene: string;
  score: string;
  exits: readonly KnownExit[];
  visible: readonly Noun[];
  inventory: readonly Noun[];
  topics: readonly Noun[];
  // Unbound grammar only. Never include a solution, failure text or trigger here.
  grammar: Readonly<Record<string, Pick<Verb, "phrases" | "args">>>;
  // Exact vocabulary for spent one-shots. Never added to visible/inventory.
  remembered: readonly { verb: string; args: readonly Noun[] }[];
  ending: string | null;
}
