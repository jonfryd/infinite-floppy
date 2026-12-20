# Infinite Floppy

*One disk. Infinite adventures.*

The station clock says 03:17. Every twelve seconds the terminal prints another message. Something is wrong with the voices coming through the radio.

**Echoes of Neptune** is a complete keyboard adventure with nine rooms, four puzzles and three endings. It runs locally, including its English parser, indexed pixel art, four original musical arrangements and save system. No account, key or remote service is needed to play.

[![The title screen with a blue floppy in a loop of starlight](docs/review/title.png)](docs/Playtesting.md)

## Play

If you have the single-file build, open **Infinite-Floppy.html** in a desktop browser. Press **Enter** for the Disk Box, then **Enter** to insert the disk. **Esc** on the title jumps to the opening scene. Read the [spoiler-free player sheet](docs/Playtesting.md) for the controls.

To make that file from a clean checkout, use Node.js 22.18 or newer and npm in the repository root. Development and acceptance testing used Node 24.21.0.

```sh
npm ci
npm run build
```

Open `playtest/Infinite-Floppy.html` directly, or serve the production build locally.

```sh
npm run preview -- --host 127.0.0.1
```

Open the local address printed by Vite. In the production player, **Esc** during play opens the menu. **Ready offline** appears after the service worker installs the shell, art, fonts and scores. The first visit needs access to the server. Keep the same address to use the same saves and cache. Close all game tabs to pick up a waiting release.

[![The Disk Box](docs/review/disk-box.png)](docs/review/disk-box.png)
[![Opening scene on the observation deck](docs/review/deck.png)](docs/review/deck.png)

## Write or play another disk

The optional **[Disk Studio](docs/Generation.md)** runs separately from the player. Start from any short English brief or edit a starter for a date on a pier, a high fantasy journey or Christmas Eve 2026. Generation uses a local GPU. Every finished disk is playable offline without a model, account or API key.

To try the three generated adventures from the [benchmark](benchmarks/README.md), run this command after `npm ci`. No Python installation or GPU is necessary to build these examples.

```sh
npm run build:showcase
```

Open `playtest/Romance.html`, `playtest/High-Fantasy.html` or `playtest/Christmas-2026.html` in a desktop browser. Each has three endings and a personal variation of each ending. Press **Esc** on the title to skip straight to the opening.

Use **HELP** or **F1** for the Field Guide. **ACTIONS** suggests verbs you can try here and leaves you to choose the targets. **VERBS** recalls special commands that became available on your journey or appeared in instructions you uncovered. Both are free and follow the current save and undo history. **HINT** offers a nudge if you need more help.

See the [spoiler-free Studio player sheet](docs/StudioPlaytesting.md) for all three adventures.

[![Disk Studio with illustrated covers for all three samples](docs/review/studio.png)](docs/Generation.md)

## Development

| Command | Result |
| --- | --- |
| `npm run dev` | Vite development server without an offline worker |
| `npm run dev -- --mode trial` | Same browser code with the football fixture |
| `npm run play` or `npm run play -- trial` | Interactive Node runner. Type one command per line, answer confirmations with `y`, and use Ctrl+D to quit. |
| `npm run build:playtest` | Two separate offline HTML files in `playtest/` |
| `npm run types` | Regenerate TypeScript types from JSON Schema |
| `npm run check` | Strict TypeScript checks |
| `npm test` | Package, parser, core, save, art, music and graph tests |
| `npm run verify` | Compare reachable states, labeled transitions, saved routes and reference transcripts. Output contains spoilers. |
| `npm run studio` | Rebuild the three samples and start Disk Studio at http://127.0.0.1:8318 |
| `npm run test:studio` | Test Studio, the sample packages and offline play in three browser engines |
| `npm run studio:compare` | Compare interaction and text counts across the six routes in Neptune and each sample |
| `npm run studio:variety` | Check maps and mechanics for repetition and compare the indexed pixels and four scores on each disk |
| `npm run studio:layouts` | Replay each sample offline in three engines, checking four desktop sizes on arrival and after each ending |
| `npm run studio:benchmark` | Generate 15 new disks locally and measure the wait from click to first playable room |
| `npm run studio:costs` | Read token counts, time and energy from the local generation receipts. Use `-- --json` for all fields |
| `npm run test:browser` | Build and run Playwright against the production files |
| `npm run acceptance` | Check generated types, run Node tests, verify both packages, build and run Playwright |

For the browser suite, install the Playwright engines once after `npm ci`. On Linux, add `--with-deps` if system libraries are missing. The native zoom test uses full Chromium.

```sh
npx playwright install chromium firefox webkit
npm run acceptance
```

Playwright starts a local test server on port 4180. Screenshots, timing samples, failure traces and a JSON report go to `test-results/`. Generated builds and test output stay out of Git. The production build includes dependency notices in `dist/licenses.md`. The single-file builds embed the notices.

## How the disk works

- [format](packages/format/src) reads data, validates the schema and references, and freezes the result.
- [core](packages/core/src) computes the visible world, legal state changes, events, undo and replay. It has no browser or server dependency.
- [parser](packages/parser/src) resolves English commands against what the player can see or has learned.
- [verify](packages/verify/src) runs that same parser and reducer under Node and compares Neptune to the independent design model.
- [player](apps/player/src) owns the keyboard, HTML transcript, Canvas, Web Audio, IndexedDB and offline installation.
- [studio](apps/studio) writes data, illustrations and music, and asks the same validator and verifier to certify the disk before publishing it locally.

The two-room football fixture **The Trial** tests a change of genre using data alone. It has a separate `playtest/The-Trial.html` and starts in its first room. The main player continues to ship with Neptune. The Studio keeps a separate local shelf. Games run entirely from their packages, with no inference during play.

## Review

The automated M0–M3 checks pass. See the [generation measurements and playtest notes](benchmarks/README.md) for timing, costs and limits. **First-time playtesting and a manual Safari check on macOS remain open.** The 20–30 minutes printed on the disk is the design target.

The [QA report](docs/QA.md), [technical specification](docs/Infinite-Floppy-Spec-v0.1.md), [package notes](docs/Packages.md), and [art and source prompts](docs/Art.md) include spoilers. Keep them separate from a first playthrough.
