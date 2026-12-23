# Game packages

**Author notes with spoilers.** The [schema](../packages/format/src/game.schema.json) is authoritative. [Neptune](../games/neptune/game.json) and [The Trial](../games/trial/game.json) are complete examples. The illustration in §4 of the [specification](Infinite-Floppy-Spec-v0.1.md) is a rule fragment.

## From JSON to a turn

1. A fixture loader reads the UTF-8 source and lists the local PNGs under `assets/`. Pass the raw JSON and file set to `compile` to detect duplicate keys and missing resources. Version, size, shape, references and asset bounds are checked before the package is frozen. A rejected record includes a path, code and repair message.
2. `start` builds state for an unsigned 32-bit seed. Each entity has exactly one placement. State changes use explicit room-local triggers. A move replaces a placement. Convenience descriptions, topic visibility, score, artwork and exits derive from state.
3. `parse` uses only the public view. Room aliases allow commands like `GO TO HUB` only for adjacent destinations. For a diagram, log, beacon or manifest, `inspectAs` lets READ and EXAMINE resolve to the same canonical inspection. The terminal keeps the two meanings distinct. A consumed item can match only an exact previously completed action when no visible match wins.
4. `step` rechecks scope and gates. Conditions are ANDed. The first failing condition can supply its own `blocked` line. The rule's `blocked` line is required as a fallback. Effects operate on a private draft. Failure discards changes and sound cues. An unchanged world yields an observation. Elena's extra conversations have empty effects, so they cost no turns.
5. The UI previews a possible ending, then submits a single action on confirmation. The session keeps the previous state, original input, canonical intent and ordered events for every change. Undo removes the last accepted action. A save stores the seed, package identity and accepted command log. Load derives state by replay. UI settings, scrollback and command recall are separate.

## Authoring conventions

- Use lowercase IDs for references. The first verb phrase, preposition and noun alias form the verifier's printable command. It must round-trip unambiguously through the real parser.
- A disk can add travel words by declaring a zero-argument `go` verb, for example `"go": {"phrases": ["glide"], "args": []}`. The player can enter `GLIDE NORTH` or `GLIDE TO THE COVE`. The usual exit scope, locks, compass shortcuts and `GO` still apply. A longer authored phrase such as `GLIDE UNDER` takes precedence. The first phrase appears in the Field Guide. Other disks keep their own vocabulary.
- Put more specific text and room variants first. The first eligible one wins. Use simple facts for entity visibility. Every rule has a distinct trigger within its room.
- Use `once: false` for repeatable actions. One-shot completion is recorded on the same turn as a world change. A repeated one-shot can only return text.
- Give each hint exactly three clues in increasing order of specificity. The first eligible objective wins. Movement, mistakes and undo within that objective preserve the browser's clue level.
- A package can omit `presentation`. The player then opens directly in its first room, as in The Trial. The default browser build selects Neptune and Vite's `trial` mode selects the other package. Neither game contains scripts.
- A save is tied to the game ID, content revision and digest of the JSON source and assets. Editing even the source formatting changes the digest. Increase the revision when publishing changed content. Rebuild the player after changing a disk.
- For a soundtrack-only update, verify that the story, rules, artwork and route proofs are unchanged. The [save upgrade list](../games/save-upgrades.json) maps the exact new package digest to the previous revision and digest. The player still checks the game ID and replays every command. This lets *Carousel Deck Sunset* load first-edition saves. New saves use the current package identity.

## Checking changes

Run `npm run types` after editing the schema, then `npm run check`, `npm test` and `npm run verify`. To inspect the design model on its own, run `node tools/Neptune-Model.mjs`.

The explorer keys states by room, placements, facts, stats, sorted completion IDs and ending. It ignores turn count and history. Each edge represents one successful canonical action. Breadth-first exploration stops at 50,000 unique gameplay states per fixture and reports **INCONCLUSIVE** if another state is needed. The reverse search checks every unfinished position against every ending.

Neptune's independent model uses `bypass` for `bypass_ready` and treats a fitted jumper as already acquired. The comparison checks the actual placement separately, projects terminal variants onto the three ending classes and compares labeled edges in both directions. Tests also compare the six personal epilogues. On a mismatch the verifier writes a shortest counterexample to `test-results/`.

After reviewing an intentional difference, `npm run verify -- --write` refreshes the command lists and the first reference transcript for each game. Review the diff before committing. The command still requires the graph proof to succeed.
