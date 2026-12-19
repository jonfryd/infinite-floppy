# Infinite Floppy
## Core engine and first playable adventure

**Technical specification • Draft 0.1 • 19 December 2026**  
**One disk. Infinite adventures.**

The first release should answer two questions. Can a player discover a satisfying story by typing commands for 20–30 minutes? Can we change the genre by replacing the game data alone? Build one complete original adventure and one tiny contrasting test fixture. A later milestone will test whether a model can reliably author the same data within a reasonable time and cost.

The engine and browser stack follow the agreed direction. Story details, limits, file formats and testing thresholds below are proposed defaults. The accompanying Neptune-Model.mjs is an executable design check. Implementation, artwork, audio and human playtesting remain ahead.

## 1 • The first minute

The title screen shows a labeled disk in a drive. Press Enter to insert it. The disk clicks, a four-note motif plays, and the observation deck fills the upper screen. Escape skips the introduction. Restore the last session only on explicit selection.

> **OBSERVATION DECK   /   03:17**  
> Neptune turns below the glass. The station clock has been stuck on 03:17 since you came out of maintenance sleep. A terminal prints a fresh line every twelve seconds. Someone has scratched DON'T TRUST ELENA into its casing.  
>  
> **North** leads to the hub. The **east** hatch has no docking signal.  
>  
> **› read terminal**  
> Three messages from Captain Vale. Same time stamp. Same cough. In the last one he says, “If Elena calls, don't answer.”  
>  
> **› go north**

The opening must teach reading, examining and navigation without a tutorial modal. A player can ignore the terminal, explore, and come back. If a later puzzle depends on that message, its failure text points back to the deck.

## 2 • Delivery boundary

| Milestone | Demonstration | Exit condition |
|---|---|---|
| M0 — Contract | Schema, fixtures and the design model | Every example loads or is explicitly labeled a fragment. Each rule has a defined failure path. |
| M1 — Core | Run both fixtures under Node with no browser | Reachability, replay, rejection, undo and save tests in §9 pass. |
| M2 — Browser PoC | Play Echoes of Neptune from title to credits by keyboard | Offline, presentation, accessibility and playtest checks in §9 pass. |
| M3 — Generation, deferred | Local Python/FastAPI service turns a prompt into a package | Candidate packages use exactly the M1 loader and validator. Benchmark generation separately. |

No API key, account, model request, Python process or hosted service is required for M1–M2. No native shell, multiplayer, marketplace, live improvised dialogue or arbitrary scripting. Use handwritten JSON for content and a build step for bundling. Defer a public .floppy archive format until a second complete adventure establishes the actual portability requirements.

## 3 • System boundaries

Use a TypeScript workspace with strict checks and an explicit dependency direction.

| Unit | Owns | Permitted dependencies |
|---|---|---|
| packages/format | JSON Schema 2020-12, generated types, structural and reference validation | Schema validator and generated types |
| packages/core | Initial state, legal intents, pure transitions, observations and presentation events | format |
| packages/parser | Local English grammar, aliases and disambiguation | Public core view and format types |
| packages/verify | State exploration, replay, diagnostics and solution transcripts | core, parser, format |
| apps/player | Vite, HTML/CSS, Canvas 2D, Web Audio, IndexedDB and keyboard interaction | core, parser, format |
| games/neptune | Game data, pixel art, scores, expected transcripts | No executable logic |
| games/trial | Small football fixture for proving portability | Same contract as Neptune |

Run the exact same transition function in the verifier and the browser. No DOM, filesystem, network, clock, global randomness or mutable singleton in core. Presentation consumes events after a successful transaction. A missing sound or failed storage write can never change a puzzle outcome.

### Public surface

~~~ts
type Intent =
  | { kind: "go"; direction: Direction }
  | { kind: "act"; verb: string; args: readonly string[] }
  | { kind: "observe"; subject?: string };

type Result =
  | { status: "changed"; state: State; events: readonly GameEvent[] }
  | { status: "observed" | "blocked"; state: State; events: readonly GameEvent[] };

compile(input: unknown): CompiledGame | Diagnostics;
start(game: CompiledGame, seed: number): State;
view(game: CompiledGame, state: State): PlayerView;
parse(text: string, view: PlayerView): Intent | Clarification | ParseError;
step(game: CompiledGame, state: State, intent: Intent): Result;
enumerate(game: CompiledGame, state: State): readonly Intent[];
~~~

These are interface signatures. Use a tagged compile result in the implementation. PlayerView exposes room text, known exits, visible nouns, carried items and learned topics. Keep undiscovered facts, author notes, future actions and hidden endings out of this view. The verifier may enumerate all authored actions, including undiscovered solutions. The player interface never displays this list.

## 4 • Game contract

Store each adventure in game.json alongside relative assets and separate test transcripts. The schema is the source of truth. Reject unknown keys, duplicate identifiers, duplicate JSON object keys at import, broken references and unsupported versions. IDs are lowercase ASCII letters, digits and underscores, beginning with a letter. Localized display names never serve as IDs.

| Root field | Required contents |
|---|---|
| formatVersion, gameId, revision | Exact format "0.1", stable ID and positive integer content revision |
| title, language, startRoom | Plain text title, "en" and room ID |
| rooms | ID-indexed descriptions, scene IDs, score IDs and directional exits with target, conditions and blocked text |
| entities | Objects and people with aliases, description, initial placement, portability and optional visibility conditions |
| facts, stats | Named booleans with defaults and bounded integers with min, max and initial value |
| topics, verbs | Learned vocabulary with conditions, verb phrases and argument patterns |
| rules | Ordered author records with unique IDs, canonical triggers, conditions, effects, success and failure text |
| hints | Ordered pending objectives with eligibility conditions and three escalating clues each |
| endings | IDs, titles, epilogues and optional conditional text variants |
| assets | Scene, sprite, sound and score IDs mapped to local files or structured score data |

Every condition list is a conjunction. Empty means true. Conditions are tagged records for at(room), has(item), visible(entity), fact(id,value) and stat(id,comparison,value). Comparisons are eq, ge or le. Visibility tests use placement and simple facts only, preventing recursive visibility. Alternative solutions use separate triggers. Effects are setFact, addStat, moveEntity, cue and end. Placement is exactly one room, inventory or offstage. Moving an item replaces its old placement. Only portable items can enter inventory. No containers, dynamic scripts, effect callbacks or recursive events in v0.1.

**Rule fragment** — IDs refer to the package tables. In JSON, condition and effect records use an op tag and named arguments.

~~~json
{
  "id": "bridge_bypass",
  "room": "power",
  "trigger": {"verb": "use", "args": ["jumper", "bypass"]},
  "when": [
    {"op": "has", "item": "jumper"},
    {"op": "fact", "id": "circuit", "value": true},
    {"op": "fact", "id": "bypass_ready", "value": false}
  ],
  "effects": [
    {"op": "moveEntity", "entity": "jumper", "to": "offstage"},
    {"op": "setFact", "id": "bypass_ready", "value": true},
    {"op": "cue", "asset": "relay_click"}
  ],
  "success": "The jumper seats with a click. The breaker lamp turns amber.",
  "blocked": "Check the wiring diagram before bridging the black terminals.",
  "repeat": "The bridge is already in place."
}
~~~

Scope each trigger to a room. Reject duplicate canonical triggers in a room. Use explicit authored rules for taking items, inspecting clues and learning facts. Ordinary scenery falls back to its description. Repeat text is optional and applies to previously completed one-shot rules, even if a consumed argument has disappeared. Keep those exact aliases available for repeats only when no current visible match exists. Never allow this path to execute effects.

The loader accepts data only. Render strings as text. Restrict resource paths to declared files inside the package and reject URLs, absolute paths and traversal. Initial limits are 1 MiB JSON, 32 rooms, 256 entities, 512 rules and 16 effects per rule. Return a JSON path, error code and actionable explanation for every rejected record. Reconsider limits after measuring generated packages.

## 5 • What happens when the player presses Enter

1. Trim whitespace, normalize Unicode to NFC, case-fold English, collapse spaces and strip trailing sentence punctuation. Limit input to 256 characters. Support one action per line. Record original text for the transcript.
2. Handle UI commands locally. Otherwise match the longest authored verb phrase and resolve arguments by exact alias in scope. Support optional articles and prepositions. Directions accept N, NORTH and GO NORTH. Accept GET for TAKE, X for EXAMINE, I for INVENTORY and L for LOOK.
3. For ambiguity, present numbered visible candidates. Accept a number, a distinguishing noun or Escape to cancel. A fresh complete command cancels clarification. Unknown input suggests a visible noun or HELP. Never guess a consequential action.
4. Recheck room, ending status, scope and prerequisites inside step, even for direct callers. Resolve an authored action before falling back to an ordinary observation. Blocked movement explains the obstruction. A known missing object must not reveal a hidden location.
5. Apply effects in order to a draft. Reject the entire draft on any invariant violation, including exceeding numeric bounds. At most one end effect, always last. Emit narration and presentation cues only after validation. If no world value changed, treat the result as observation.
6. On change, increment turn once, record the intent and emit the resulting view. One-shot rules record completion as part of the same transaction. Repeating a solved puzzle must never award points again. Movement stays repeatable. After an ending only history, reading, settings, restart and restore controls remain available.

LOOK, INVENTORY, HELP, EXITS, HISTORY, HINT and ordinary descriptions are free. READ or EXAMINE can advance the story exactly once when they reveal a new clue. A blocked or ambiguous command never consumes a turn or changes undo history. HINT advances only the UI's clue level for the first eligible unsolved objective. Show a nudge, then a location or object, then an exact command. Reset on objective change.

### State, saves and replay

State contains room ID, entity placements, facts, stats, completed one-shot IDs, ending ID or null, turn and initial unsigned 32-bit seed. Derive exits, objectives, inventory and dialogue variants from these fields. No random outcomes in the first adventure. Reserve seed for later deterministic variants. Sound and decorative animation use separate presentation timing.

Keep a session log of accepted canonical intents and the resulting narrative events. UNDO reverses the last changed intent, including a final choice, and restores the previous scene and score. A new accepted action after undo discards the abandoned future. Keep the whole short session. Store command recall separately from the active story transcript. Explicit RESTART asks for confirmation.

SAVE writes a manual slot. Autosave after each change and undo to a separate slot. LOAD previews the selected save and asks before replacing progress. Use IndexedDB transactions and serialize writes per session so a late autosave cannot overwrite a newer position. Store save version, game ID, content revision, package digest, seed, accepted intents and optional transcript text. Regenerate state by replay on load. Reject incompatible packages, malformed logs and impossible steps without touching the current session. Offer JSON export/import if storage is unavailable. Keep audio, CRT and accessibility preferences outside world state.

## 6 • Browser player

Build a single responsive screen. The illustrated panel should occupy about 60% of the usable height at 1440 × 900. Keep room name, transcript and input in normal HTML. Reserve space for at least four readable lines plus the command prompt by shrinking the scene first. Keep text readable at 200% zoom. Render a 320 × 200 square-pixel canvas with nearest-neighbor scaling, integer scale when it fits and letterboxing. Do not bake instructions or clues into pixels.

| Control | Behavior |
|---|---|
| Enter | Submit, start, or confirm an explicitly selected menu item |
| Up / Down | Search command history and restore the unfinished draft |
| Page Up / Down | Scroll transcript without losing the draft |
| Escape | Cancel a clarification, skip an intro or toggle the pause menu |
| Tab / Shift+Tab | Traverse settings and controls without trapping focus |
| MUSIC OFF / ON, SOUND OFF / ON | Control score and effects independently |
| CRT ON / OFF | Toggle optional scanlines on artwork only |
| SAVE, LOAD, UNDO, RESTART | Manage the active session |

Use a real labeled text input, visible focus, native editing shortcuts and composition-aware submission. Announce new narrative lines through a polite live region. Respect reduced motion, offer a readable system font and avoid conveying any clue solely through sound, color or animation. Keep the prompt visible when the transcript scrolls. Preserve scroll position when reviewing earlier lines.

Each scene has an original indexed-color background, up to three lightweight animated layers and optional portraits. Use a shared 32-color palette, cold blue station interiors and amber instrument lights. Power restoration changes at least the hub and deck artwork. The dish visibly locks. Provide text equivalents for each change.

Start Web Audio on user input. Use original looping scores with tempo, steps per beat, loop range and note events giving voice, start step, duration, MIDI pitch and gain. Use two pulse voices, triangle bass and a noise channel. Reuse the opening motif in four arrangements — title, exploration, signal and resolution. Crossfade over 500 ms when the score changes. Never restart an unchanged loop on every command. Suspend on hidden tab and resume only if previously enabled. Audio failure leaves the transcript usable.

Cache the production shell and all reference assets under a revision-specific service worker cache on localhost or HTTPS. Show offline readiness only after successful installation. Keep the current revision active through a session. Test offline reload after initial installation. A first visit to an uncached remote URL still needs a connection. Local distribution can serve the complete production build from localhost without internet access.

## 7 • Echoes of Neptune — author and QA section

**Spoilers below.** The player is the station's maintenance engineer. A fault has trapped three crew members in a shielded survey tug. Station transmissions repeat fragments of earlier conversations every twelve seconds. The scratched warning came from an engineer who mistook a recorded instruction for a live one. Elena is the only person still answering in real time. The central question is how to establish which voice is live.

Four speaking roles have distinct knowledge. Elena, the medic, can respond to a challenge. Captain Vale survives only in the player's available recordings until contact with the tug. Survey pilot Ivo left an annotated beacon guide. Engineer Mara scratched the warning and recorded a correction that the player can recover. The protagonist is separate. Give all four a recognizable verbal habit and a reason to be wrong about something. The station clock is atmosphere. No real-time deadline or unwinnable timeout.

### Topology

Every listed link works in reverse. An unlocked gate stays open. Use the short IDs from the model in fixtures.

| From | Direction | To | Gate |
|---|---|---|---|
| Observation deck (deck) | North | Central hub (hub) | Open |
| Workshop (shop) | East | Central hub | Open |
| Workshop | North | Power room (power) | Open |
| Central hub | East | Infirmary (med) | Power online |
| Infirmary | North | Crew quarters (bunks) | Open |
| Central hub | North | Radio room (radio) | Power online |
| Radio room | North | Antenna platform (array) | Loop decoded |
| Observation deck | East | Dock (dock) | Dish locked |

Give all nine rooms unique silhouettes. Budget 19 interactable props — terminal, scratches, clock, hub map, fuse cabinet, jumper, tool rack, diagram, bypass, breaker, key, medical monitor, log, photograph, recorder, console, beacon, dish and manifest. Dock controls also accept the two finale commands. Display reachable exits even when locked, with a reason on attempted entry.

### Four puzzles

| Puzzle | Evidence and solution | Recovery and consequences |
|---|---|---|
| Restore power | TAKE JUMPER in shop. EXAMINE DIAGRAM in power identifies the bypass. USE JUMPER ON BYPASS, then PULL BREAKER. | A premature pull indicates an open circuit. Returning to the shop is always possible. Install the jumper once. |
| Authenticate Elena | TALK TO ELENA in med for a challenge. READ LOG in bunks reveals a private lullaby. ASK ELENA ABOUT LULLABY in med prompts the missing verse. TAKE KEY. | Accept either discovery order. TELL ELENA ABOUT WARNING after reading the terminal and hearing her request unlocks an optional personal epilogue line. |
| Separate the recordings | READ TERMINAL on deck establishes repetition. LISTEN TO RECORDER in radio reveals a backwards correction. USE KEY ON CONSOLE and REVERSE LOOP in radio. | Let players unlock or listen first. If the warning is unknown, the console asks for the deck message. Mara's correction exposes the false instruction and opens array access. |
| Locate the tug | EXAMINE BEACON in array gives Ivo's reciprocal bearing rule and 037°. SET DISH TO 217, then LOCK DISH. READ MANIFEST in dock. | Explain that a reciprocal bearing differs by 180°. Accept degree symbols and leading zeroes. Wrong settings give feedback without changing state. The manifest identifies the crew and explains the final trade-off. |

The correct bearing is authored data in the rule vocabulary. The parser normalizes a numeric argument to a token. No special bearing arithmetic belongs in core. Likewise, the console and lullaby use ordinary facts and topics. Observing the recorder must print a transcript including the reversed-audio clue.

### Finale

The manifest explains that one charged transmitter can guide the tug, launch the shuttle or send evidence to Earth. State all three choices, their locations and costs before a commitment. Require a keyboard confirmation outside the reducer. On cancel, nothing changes. On confirmation, submit one canonical action. The verified routes count this action once.

| Ending | Command after reading manifest | Consequence |
|---|---|---|
| Home signal | SIGNAL TUG at dock | The tug returns. The crew survive, but the fault log is overwritten. |
| Last seat | LAUNCH SHUTTLE at dock | The player reaches safety. The tug remains beyond contact. |
| The record | BROADCAST EVIDENCE in radio | Earth receives the fault log and can warn other stations. The crew must await external rescue. |

Confiding in Elena changes her last line in every ending. The choice should be audible in her wording even with the score muted. Never silently force an ending. Display credits and make UNDO available immediately.

## 8 • Executable design check

Run **node Neptune-Model.mjs** with a current Node.js installation. The companion uses only the Node standard library. It enumerates the reachable graph breadth-first from deck and walks edges backwards from each ending. It fails if any reachable nonterminal state loses access to any ending. It also prints shortest command transcripts.

| Measured on the accompanying model | Result |
|---|---:|
| Reachable nonterminal states | 390 |
| Terminal classes | 3 |
| Shortest rescue / escape | 32 actions each |
| Shortest evidence route | 35 actions |
| Nonterminal states losing an ending | 0 |

This checks the puzzle design in isolation. It collapses terminal variants, treats inventory acquisition as monotone milestones and omits observations, failure text, parsing, confirmation dialogs and rendering. For example, jumper in the model means “ever acquired”, with bypass recording installation. The actual engine removes the installed item from inventory. Map bypass to bypass_ready in the example rule. Compare projected facts and location, excluding turn count, log, audio and preferences. Compare epilogue variants separately. Never use these counts as estimates of playtime.

Keep the model independent of the runtime. In M1, replay each shortest transcript through the actual parser and core. Compare all projected reachable states and labeled transitions in both directions. Bound exploration at 50,000 unique gameplay states per fixture and report INCONCLUSIVE on exhaustion. This bound is a development safeguard. It cannot certify arbitrary future games. Preserve the shortest counterexample on failure.

### Contrasting fixture — The Trial

Two rooms, a locker room and a pitch, connect north/south. Start with confidence 0 in range 0–2. In the locker room TALK TO COACH adds one point once and reveals the pass topic. On the pitch PRACTICE adds one point once. SHOOT requires confidence 2 and ends with a goal. PASS TO KIM requires the learned topic and ends with an assist. At confidence 1, an attempted shot gives a useful response without consuming the opportunity. Returning to the coach always works. Both outcomes must be reachable through the same parser and reducer without changing shared source. This tests dialogue, a numeric threshold and alternative goals without a physical key puzzle.

## 9 • Acceptance and evidence

| ID | Required test and evidence |
|---|---|
| F01 | Validate both packages. Reject a dangling room, invalid placement, missing score, duplicate trigger, unknown effect, unsafe path and unsupported revision with exact diagnostics. |
| C01 | Same package, seed and accepted intents produce identical serialized state and ordered semantic events under Node and in the browser. Run each route twice. |
| C02 | Exercise 10,000 seeded mixed commands across both fixtures. Assert unique placement, bounded stats, blocked-state equality and exact undo after each change. Store the failing seed and prefix. |
| C03 | Test the bridge with a missing jumper, missing clue, valid prerequisites, repeated command and injected invalid second effect. Verify no partial mutation or stray audio cue. |
| C04 | Walk the complete Neptune graph, compare with §8 and replay both football endings. Check all six Neptune ending and confiding-in-Elena combinations. |
| P01 | Cover abbreviations, proper names, mixed case, whitespace, ambiguous nouns, missing targets, unrelated commands, unknown topics and hidden-entity attempts. Include a clarification canceled with Escape. |
| S01 | Save before the dish puzzle, reload into a fresh tab, finish, undo the ending and choose another. Corrupt and incompatible imports preserve the live session. Simulate storage failure. |
| U01 | Playwright drives all three endings using only keys. Test one route each in Chromium, Firefox and WebKit. Include one full route offline after a cached reload. Assert no external API traffic. |
| U02 | Inspect screenshots at 1280 × 720, 1440 × 900 and 1024 × 768. Check prompt visibility, long text, 200% zoom, silent play, reduced motion and keyboard focus. Verify Safari manually on macOS before claiming support. |
| U03 | Target p95 below 100 ms from Enter to visible text over 100 warmed local commands. Record browser and hardware. Check music continuity, no duplicate playback after load, and all clues with sound disabled. |
| H01 | Five first-time players play independently without a walkthrough. Target median active duration 20–30 minutes, at least four completions without external help and no unrecoverable stalls. Log hints, misunderstood commands and the moment each player understood the final trade-off. |

Built-in hints count as part of the experience. Record them separately. Exclude pauses and setup time. If duration is short, add meaningful interactions or strengthen choices. Avoid padding the map with extra walks. If players stall, inspect missing affordances and vocabulary before adding more hints. Treat five sessions as an initial design signal.

## 10 • Build sequence and handoff

1. **First playable checkpoint.** Build the loader, pure reducer, English parser and a minimal terminal runner. Implement deck → hub → shop → power. Demonstrate the breaker changing state, UNDO reverting it and replay restoring it. Include a failure test for using the jumper too early.
2. **Complete M1.** Add all rooms, both fixtures, bounded verification, save replay and tests F01 through S01. Preserve proof transcripts and discrepancy reports. Keep one-shot authoring and repeat text easy to inspect in plain JSON.
3. **Complete the browser build.** Connect the same core to the keyboard player. Deliver all nine backgrounds, the four scores, accessibility options and offline installation. Run U01–U03. Document commands for clean install, build, verification and local serving.
4. **Review with humans.** Hand over a spoiler-free build and a separate QA transcript. Record H01 honestly as pending until actual players have tried it. Decide on changes before investing in AI generation.

For a long-running coding session, assign one checkpoint with its tests and require a runnable build, change summary, measured results and remaining failures. Keep generation out of this scope. The next design decision after the first playtest is whether a local parser covers enough real player phrasing to keep runtime inference optional.
