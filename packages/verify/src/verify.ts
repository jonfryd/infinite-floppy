import { readFileSync, writeFileSync } from "node:fs";
import assert from "node:assert/strict";
import { fixture } from "./fixture.ts";
import { prove } from "./proof.ts";
import { Counterexample } from "./explore.ts";

for (const id of ["neptune", "trial"]) {
  try {
    const proof = prove(fixture(id));
    const file = "games/" + id + "/proof.json";
    if (process.argv.includes("--write")) writeFileSync(file, JSON.stringify(proof, null, 2) + "\n");
    else
      assert.deepEqual(
        proof,
        JSON.parse(readFileSync(file, "utf8")),
        "Proof changed. Inspect the graph before updating " + file,
      );
    console.log(
      id + ":",
      proof.nonterminal,
      "nonterminal states,",
      proof.labeledTransitions,
      "transitions,",
      proof.endings,
      "endings. No lost endings.",
    );
    for (const [ending, route] of Object.entries(proof.routes))
      console.log("  " + ending + ":", route.length, "commands");
  } catch (error) {
    if (error instanceof Counterexample) {
      const path = "test-results/" + id + "-counterexample.json";
      const { mkdirSync } = await import("node:fs");
      mkdirSync("test-results", { recursive: true });
      writeFileSync(path, JSON.stringify({ error: error.message, prefix: error.prefix }, null, 2));
    }
    throw error;
  }
}
