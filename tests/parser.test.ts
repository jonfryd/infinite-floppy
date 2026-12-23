import test from "node:test";
import assert from "node:assert/strict";
import { help, start, step, view } from "@floppy/core";
import { normalize, parse, uiCommand } from "@floppy/parser";
import { fixture } from "../packages/verify/src/fixture.ts";
import { play } from "../packages/verify/src/proof.ts";
import proof from "../games/neptune/proof.json" with { type: "json" };

const g = fixture("neptune");
const initial = start(g, 317);
const deck = view(g, initial);
const route = proof.routes.rescue;
const before = (command: string) => play(g, route.slice(0, route.indexOf(command))).state;

test("Movement aliases are local, respect exit scope and yield to longer commands", () => {
  const afloat = {
    ...deck,
    grammar: {
      ...deck.grammar,
      go: { phrases: ["drift", "glide"], args: [] },
      escape: { phrases: ["drift away"], args: [] },
    },
  };
  assert.deepEqual(parse("Drift north!", afloat), parse("N", deck));
  assert.deepEqual(parse("GLIDE into the central hub", afloat), parse("go north", deck));
  assert.deepEqual(parse("drift away", afloat), { kind: "act", verb: "escape", args: [] });
  for (const command of ["drift", "drift to the workshop"]) {
    const reply = parse(command, afloat);
    assert.ok(reply.kind === "error" && reply.message.includes("EXITS"));
  }
  assert.equal(parse("drift north", deck).kind, "error");
});

test("HELP describes the local way to move and communicate without suggesting gear", () => {
  const observer = {
    ...deck,
    grammar: {
      go: { phrases: ["glide"], args: [] },
      examine: deck.grammar.examine!,
      talk: { ...deck.grammar.talk!, phrases: ["signal"] },
      read: { ...deck.grammar.read!, phrases: ["study"] },
    },
  };
  const words = help(observer);
  const mismatch = parse("examine missing object", observer);
  assert.ok(mismatch.kind === "error" && mismatch.message.includes("LOOK or HELP"));
  const regular = parse("examine missing object", deck);
  assert.ok(regular.kind === "error" && regular.message.includes("INVENTORY"));
  assert.match(words, /GLIDE NORTH/);
  assert.match(words, /STUDY, SIGNAL/);
  assert.doesNotMatch(words, /INVENTORY|TAKE|TALK TO|READ/);
  assert.match(help(deck), /INVENTORY/);
});

test("P01 | scope, aliases, articles, whitespace, NFC, case and trailing punctuation", () => {
  for (const text of [" N ", "NORTH", " go   North! ", "\tWalk to NORTH..."])
    assert.deepEqual(parse(text, deck), { kind: "go", direction: "north" });
  assert.deepEqual(parse("  X  THE   Clock?!", deck), { kind: "act", verb: "examine", args: ["clock"] });
  assert.deepEqual(parse("look at the scratches", deck), {
    kind: "act",
    verb: "examine",
    args: ["scratches"],
  });
  assert.deepEqual(parse("I", deck), parse("inventory", deck));
  assert.deepEqual(parse("L", deck), parse("look", deck));
  assert.equal(normalize("CAFE\u0301"), "café");
  assert.equal(uiCommand("  cRt on! "), "crt on");
  const med = view(g, before("ask elena about lullaby"));
  for (const text of [
    "Ask ELENA about a lullaby.",
    "ask the medic song",
    "ask Elena Cruz about the missing verse",
  ])
    assert.deepEqual(parse(text, med), { kind: "act", verb: "ask", args: ["elena", "lullaby"] });
  const shop = view(g, before("take jumper"));
  assert.deepEqual(parse("get the copper jumper", shop), parse("take jumper", shop));
  assert.deepEqual(parse("pick up wire", shop), parse("take jumper", shop));
  for (const text of [
    " ",
    "take",
    "read notes",
    "talk to elena",
    "read recorder",
    "l\nn",
    "n; south",
    "hello friend",
    "x".repeat(257),
    "take key",
    "read terminal and go north",
  ])
    assert.equal(parse(text, deck).kind, "error", text);
  assert.equal(parse("ask elena about black hole", med).kind, "error");
  assert.equal(
    parse(
      "ask elena about lullaby",
      view(
        g,
        play(g, [
          "n",
          "w",
          "take jumper",
          "n",
          "x diagram",
          "use jumper bypass",
          "pull breaker",
          "s",
          "e",
          "e",
        ]).state,
      ),
    ).kind,
    "error",
  );
});

test("P01 | never guess. Number, unique noun and fresh command resolve clarification", () => {
  const question = parse("examine the display", deck);
  assert.equal(question.kind, "clarify");
  if (question.kind !== "clarify") return;
  assert.equal(question.choices.length, 2);
  assert.deepEqual(parse("2", deck, question), parse("x clock", deck));
  assert.deepEqual(parse("terminal", deck, question), parse("x terminal", deck));
  assert.equal(parse("3", deck, question), question);
  assert.deepEqual(parse("read terminal", deck, question), parse("read terminal", deck));
  assert.deepEqual(parse("n", deck, question), parse("go north", deck));
});

test("P01 | a route phrased in the story's own words has exactly the same canonical intents", () => {
  const alternate = [
    "read the printout",
    "walk to the central hub",
    "enter the workshop",
    "pick up the copper jumper",
    "go to power",
    "read the wiring diagram",
    "attach the copper wire to the black bypass terminals",
    "throw the breaker",
    "go to the shop",
    "go hub",
    "walk into the infirmary",
    "head to crew quarters",
    "examine the blue logbook",
    "enter the med bay",
    "speak to the doctor",
    "ask Elena for the missing line",
    "get the brass radio key",
    "go to hub",
    "head to radio",
    "listen to headphones",
    "insert key into keyhole",
    "reverse the tape",
    "go to the antenna array",
    "read Ivo’s notes",
    "set the dish bearing to 0217°",
    "engage the brake",
    "go to the radio room",
    "enter the hub",
    "go to the deck",
    "enter the dock",
    "x folded manifest",
    "signal the survey tug",
  ];
  const a = play(g, alternate);
  const b = play(g, route);
  assert.deepEqual(
    a.entries.map((e) => e.intent),
    b.entries.map((e) => e.intent),
  );
  assert.deepEqual(a.state, b.state);
  assert.equal(parse("go to radio", deck).kind, "error");
  assert.deepEqual(parse("go dock", deck), { kind: "go", direction: "east" });
  assert.equal(step(g, initial, { kind: "go", direction: "east" }).status, "blocked");
  assert.equal(parse("open the hatch and go north", deck).kind, "error");
});

test("P01 | optional conversation is in scope, spoiler-sensitive and free", () => {
  const med = before("ask elena about lullaby");
  const known = view(g, med);
  const questions = ["the crew", "the key", "Mara", "Ivo", "captain Vale", "isolation"];
  const answers = new Set<string>();
  for (const topic of questions) {
    const action = parse("ask Elena about " + topic, known);
    assert.ok(action.kind === "act");
    const answer = step(g, med, action);
    assert.equal(answer.state, med);
    assert.equal(answer.status, "observed");
    answers.add(JSON.stringify(answer.events));
  }
  assert.equal(answers.size, questions.length);
  assert.equal(parse("ask Elena about the choice", known).kind, "error");
  const late = play(g, [...route.slice(0, -1), "w", "n", "e"]).state;
  const choice = parse("ask Elena about the choice", view(g, late));
  assert.ok(choice.kind === "act");
  const answer = step(g, late, choice);
  assert.match(JSON.stringify(answer.events), /stations/);
  assert.equal(answer.state, late);
  assert.equal(answer.status, "observed");
});

test("P01 | generic number tokens, exact spent aliases, hidden items and direct callers", () => {
  const unseen = before("examine beacon");
  for (const number of ["37", "217"]) {
    const result = step(g, unseen, { kind: "act", verb: "set", args: ["dish", number] });
    assert.equal(result.status, "blocked");
    assert.equal(result.state, unseen);
    assert.match(JSON.stringify(result.events), /beacon/i);
    assert.doesNotMatch(JSON.stringify(result.events), /037|180|217/);
  }
  const array = before("set dish to 217");
  for (const text of ["SET DISH TO 0217°", "set dish 217", "aim the antenna at 217 degrees"])
    assert.deepEqual(parse(text, view(g, array)), { kind: "act", verb: "set", args: ["dish", "217"] });
  const wrong = step(g, array, { kind: "act", verb: "set", args: ["dish", "37"] });
  assert.equal(wrong.state, array);
  assert.equal(wrong.status, "blocked");
  assert.match(JSON.stringify(wrong.events), /180/);
  const aimed = before("lock dish");
  const again = step(g, aimed, { kind: "act", verb: "set", args: ["dish", "37"] });
  assert.equal(again.status, "blocked");
  assert.equal(again.state, aimed);
  assert.match(JSON.stringify(again.events), /already on 217/);
  const used = before("pull breaker");
  const power = view(g, used);
  assert.equal(parse("x jumper", power).kind, "error");
  assert.equal(parse("use jumper on breaker", power).kind, "error");
  assert.equal(parse("use wire on the black terminals", power).kind, "act");
  const competing = {
    ...power,
    visible: [...power.visible, { id: "other", name: "jumper", aliases: ["wire"] }],
  };
  assert.deepEqual(parse("use wire on bypass", competing), {
    kind: "act",
    verb: "use",
    args: ["other", "bypass"],
  });
  for (const [verb, args] of [
    ["take", ["key"]],
    ["use", ["jumper", "bypass"]],
    ["read", ["recorder"]],
    ["ask", ["elena", "lullaby"]],
    ["read", []],
    ["constructor", []],
  ] as const) {
    const out = step(g, initial, { kind: "act", verb, args });
    assert.equal(out.status, "blocked");
    assert.equal(out.state, initial);
    assert.doesNotMatch(JSON.stringify(out.events), /radio|infirmary|workshop/i);
  }
});
