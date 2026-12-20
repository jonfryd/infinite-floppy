# Playtest handoff and acceptance evidence

**Spoilers for all endings.** Give first-time players only `playtest/Infinite-Floppy.html` and the [player sheet](Playtesting.md).

On 19 December 2026 a clean clone of the private branch at `80e3e78` passed **40 Node tests and 67 Playwright tests**. The build used Node 24.21.0, npm 11.19.0 and the lockfile. The [screenshots](review/) and [100 samples per engine](review/timing.json) are from that run. Reproduce the suite with the [testing instructions](Development.md#testing). The checks below apply to these two authored games. The design model and the real session reducer are independent.

## Acceptance record

| ID | Status | What was exercised |
| --- | --- | --- |
| F01 | Pass | [Package tests](../tests/format.test.ts) load both fixtures and assert diagnostic codes and JSON paths for invalid rooms, placements, scores, triggers, effects, paths and versions. Raw duplicate keys, input size, syntax and programmatic callbacks are covered. |
| C01 | Pass | [Parity tests](../tests/browser/routes.spec.ts) run every saved route twice under Node and in each browser engine. Serialized sessions include state, canonical actions and ordered events. A separate keyboard run checks the rendered results. |
| C02 | Pass | [Seeded runs](../tests/engine.test.ts) exercise 5,000 commands per game. Seeds are `0x3172026` and `0x90fc`. Check placement, bounds, blocked identity, turn counts and exact undo. Failures write the seed and command prefix to `test-results/`. |
| C03 | Pass | [Breaker checkpoint](../tests/checkpoint.test.ts) covers both missing prerequisites, installation, spent-item repeats, undo, replay and invalid effects inserted second and after the cue. A failed draft emits no cue. |
| C04 | Pass | [Graph proof](../packages/verify/src/proof.ts) checks states and labeled transitions in both directions. All six Neptune outcomes and both football outcomes replay. All 17 hint objectives lead to usable commands through open exits. |
| P01 | Pass | [Parser tests](../tests/parser.test.ts) cover aliases, names, ambiguity, hidden objects, numeric tokens and a full alternate phrasing. [Keyboard recovery](../tests/browser/exploration.spec.ts) skips a clue, reverses discovery order, tries wrong bearings, cancels and reconsiders. Escape cancellation is in [controls](../tests/browser/controls.spec.ts). |
| S01 | Pass | [Save tests](../tests/browser/saves.spec.ts) use separate IndexedDB slots, a fresh tab, load preview, a save before the bearing, corrupted imports, disabled storage and audio, export and branch-after-undo. [Standalone tests](../tests/browser/playtest.spec.ts) move an exported save into the served build. |
| U01 | Pass | All six variants ran by keyboard in each engine. Each engine finished one full route after an offline cached reload and a separate route from a local HTML file with networking off. Tests reject external traffic. [Cache tests](../tests/browser/cache.spec.ts) cover a missing asset and a waiting update. |
| U02 | Automated checks pass | [Layout checks](../tests/browser/controls.spec.ts) cover the three required viewports, half-size CSS viewports, reduced motion, draft recall, scrollback, focus, live narration, muted play and font changes. [Native Chromium zoom](../tests/browser/zoom.spec.ts) also ran at 200%. Manual macOS Safari verification remains open. |
| U03 | Pass | [Timing and audio](../tests/browser/performance.spec.ts) cover 100 warmed commands per engine, buffer peaks, crossfades, score continuity across load, independent muting and simulated tab visibility changes. [Asset checks](../tests/assets.test.ts) verify indexed art, the shared palette and four-voice arrangements. |
| H01 | Pending | No independent human sessions have been recorded. Use the protocol below. |

### Timing

The test ran headless on Linux x64, Intel Core i7-13700K, 24 logical CPUs. After warming the route it repeated a ten-command lap through four rooms ten times. Each lap includes six moves, three inspections and inventory. The test starts timing at Enter keydown, checks that the new text is inside the transcript, then samples on the second animation frame after the DOM change. This gives a conservative browser-side estimate of time to paint. Physical display latency is outside the measurement.

| Engine | Median | p95 | Maximum |
| --- | ---: | ---: | ---: |
| Chromium 161.0.8219.4 | 27.6 ms | 29 ms | 29.9 ms |
| Firefox 162.0.1 | 26 ms | 29 ms | 30 ms |
| WebKit 27.2 | 23 ms | 32 ms | 33 ms |

Every p95 is under 100 ms. The local test host used Playwright's browser binaries, with missing WebKit runtime libraries supplied from a temporary directory. The repository has no machine-specific path requirement.

### Screens and sound

The [title](review/title.png), [Disk Box](review/disk-box.png) and [observation deck](review/deck.png) are 1440 × 900 production screenshots. At this size the 320 × 200 logical surface is drawn at 4×. The scene takes 480 of 800 usable pixels. Checked the opening text, gates, command line and long replies at 1280 × 720 and 1024 × 768 as well. At high zoom a long reply starts at the top and **More** advances by a page with one line of overlap. Deliberate scrollback keeps its place.

The four scores share D–A–F–E. The radio repeats the phrase every twelve seconds over four variations. Try changing rooms, restoring a save in the same room and switching music and effects independently. The art, score and 03:17 clock never advance a puzzle by themselves.

## Routes for reviewers

The [Neptune transcript](../games/neptune/transcript.txt) follows a full run through confirmation and credits. The [Neptune proof](../games/neptune/proof.json) contains the six shortest command lists, including both versions of Elena's last line for each ending. After reading the terminal and hearing Elena's request, use `TELL ELENA ABOUT WARNING` in the infirmary for the personal variants. In-game clues, observations and cancelled prompts cost no turns.

| Ending | From the dock after reading the manifest | Shortest turns | With disclosure |
| --- | --- | ---: | ---: |
| Home Signal | `SIGNAL TUG` | 32 | 33 |
| Last Seat | `LAUNCH SHUTTLE` | 32 | 33 |
| The Record | `W`, `N`, `N`, `BROADCAST EVIDENCE` | 35 | 36 |

Confirm with **Y** or **Enter**. Try **Esc** first and check that the choice stays open to you. After the credits, `UNDO` reverses only the last commitment. If you are in Radio, return to the dock with `S`, `S`, `E`.

The model has **390 unfinished states, 781 labeled transitions and three terminal classes**. The engine retains six terminal states before projection. All unfinished states can still reach every ending. The [Trial transcript](../games/trial/transcript.txt) and [Trial proof](../games/trial/proof.json) cover the contrasting two-room fixture. Its eight unfinished states and 15 transitions allow both a three-turn assist and a four-turn goal. These counts measure game structure. Only people can establish playing time.

## Open human checks

### H01 · five independent first sessions

Use five people who have never seen the solutions. Give each person a fresh session and the same player sheet. Allow built-in hints. Withhold walkthroughs and live coaching. Start timing when the first scene appears and stop at first credits or when the player stops. Subtract pauses and setup. Record the first moment they understood the cost of the decision in their own words. If it was unclear, ask after the run. A save contains accepted actions, so the observer must note rejected phrases and hints separately. The game sends no telemetry.

| Session | Active min | Finished without outside help | Hints by room and level | Misunderstood commands | When the trade-off clicked | Stalls and recovery |
| --- | ---: | --- | --- | --- | --- | --- |
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |

Target a median of **20–30 active minutes**, **at least four independent completions** and **zero unrecoverable stalls**. Check exact command phrasing and missing affordances first if people get stuck. If play feels short, use the observations to strengthen interactions or choices. Keep this initial sample separate from later retests.

### U02 · Safari on macOS

Record macOS and Safari versions, screen size, zoom and keyboard settings. Play from the title, use Tab and Shift+Tab in the menus, try composition and command recall, and inspect text and focus at 100% and 200%. Check silent play, VoiceOver announcements, reduced motion, save and load, a cached reload offline and undo after the credits. Playwright WebKit on Linux passed. Native Safari support has yet to be verified.
