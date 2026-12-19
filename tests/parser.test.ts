import test from "node:test";
import assert from "node:assert/strict";
import { start, step, view } from "@floppy/core";
import { normalize, parse, uiCommand } from "@floppy/parser";
import { fixture } from "../packages/verify/src/fixture.ts";
import { play } from "../packages/verify/src/proof.ts";
import proof from "../games/neptune/proof.json" with { type: "json" };

const g = fixture("neptune");
const initial = start(g, 317);
const deck = view(g, initial);
const route = proof.routes.rescue;
const before = (command: string) => play(g, route.slice(0, route.indexOf(command))).state;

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

test("P01 | generic number tokens, exact spent aliases, hidden items and direct callers", () => {
  const array = before("set dish to 217");
  for (const text of ["SET DISH TO 0217°", "set dish 217", "aim the antenna at 217 degrees"])
    assert.deepEqual(parse(text, view(g, array)), { kind: "act", verb: "set", args: ["dish", "217"] });
  const wrong = step(g, array, { kind: "act", verb: "set", args: ["dish", "37"] });
  assert.equal(wrong.state, array);
  assert.equal(wrong.status, "blocked");
  assert.match(JSON.stringify(wrong.events), /180/);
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
