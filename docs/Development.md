# Development

[Back to Infinite Floppy](../README.md) · [Studio setup](Generation.md) · [Benchmarks](../benchmarks/README.md)

Run these commands from the repository root. You can build and play all the bundled adventures without a GPU.

## Run locally

Install Git, Node.js 22.18 or newer and npm. Development and deployment use Node 24. From a terminal, run

```sh
git clone https://github.com/jonfryd/infinite-floppy.git
cd infinite-floppy
npm ci
npm run build:pages
```

Open `_site/index.html` for the two-game Disk Box. Run `npm run dev` to work on the player with live reloading.

For the other generated examples, run `npm run build:showcase` and open `playtest/Romance.html`, `playtest/High-Fantasy.html` or `playtest/Christmas-2026.html`. See the [Studio player guide](StudioPlaytesting.md).

For the Neptune player with offline caching, run `npm run build` then `npm run preview -- --host 127.0.0.1`. Open the address printed by Vite. **Ready offline** appears in the pause menu once the service worker caches the game. Keep the same address for saves and cache. Close all game tabs to pick up a waiting release.

## Player and Disk Box

| Command | Result |
| --- | --- |
| `npm run dev` | Vite development server without an offline worker |
| `npm run dev -- --mode trial` | Same browser code with the football fixture |
| `npm run play` or `npm run play -- trial` | Interactive Node runner. Type one command per line, answer confirmations with `y`, and use Ctrl+D to quit. |
| `npm run build:playtest` | Two separate offline HTML files in `playtest/` |
| `npm run build:pages` | Build the Disk Box, both featured games and the previous release of Disk 02 |

The production build includes dependency notices in `dist/licenses.md`. The single-file builds embed the notices.

## Testing

For the browser suite, install the Playwright engines once after `npm ci`. On Linux, add `--with-deps` if system libraries are missing. The native zoom test uses full Chromium.

```sh
npx playwright install chromium firefox webkit
npm run acceptance
npm run build:pages
npm run test:pages
```

Run the suites one at a time. The player tests use port 4180, Studio uses 8319 and the Disk Box uses 4182. Look in `test-results/` for screenshots, timing samples, failure traces and test reports. Generated builds and test output stay out of Git.

| Command | Result |
| --- | --- |
| `npm run types` | Regenerate TypeScript types from JSON Schema |
| `npm run check` | Strict TypeScript checks |
| `npm test` | Package, parser, core, save, art, music and graph tests |
| `npm run verify` | Compare reachable states, labeled transitions, saved routes and reference transcripts. Output contains spoilers. |
| `npm run test:browser` | Build and run Playwright against the production files |
| `npm run acceptance` | Check generated types, run Node tests, verify both packages, build and run Playwright |
| `npm run test:pages` | Test the built site, downloads, keyboard controls and all ending paths in three browsers |

## Disk Studio

Follow the [Studio setup guide](Generation.md) for Python dependencies and local generation. The [measurement instructions](Generation.md#tests-and-measurement) explain how to reproduce the benchmarks.

| Command | Result |
| --- | --- |
| `npm run studio` | Rebuild the three samples and start Disk Studio at http://127.0.0.1:8318 |
| `npm run test:studio` | Test Studio, the sample packages and offline play in three browser engines |
| `npm run studio:compare` | Compare interaction and text counts across the six routes in Neptune and each sample |
| `npm run studio:variety` | Check maps and mechanics for repetition and compare the indexed pixels and four scores on each disk |
| `npm run studio:layouts` | Replay each sample offline in three engines, checking four desktop sizes on arrival and after each ending |
| `npm run studio:benchmark` | Generate 15 new disks locally and measure the wait from click to first playable room |
| `npm run studio:costs` | Read token counts, time and energy from the local generation receipts. Use `-- --json` for all fields |

## How the disk works

- [format](../packages/format/src) reads data, validates the schema and references, and freezes the result.
- [core](../packages/core/src) computes the visible world, legal state changes, events, undo and replay. It has no browser or server dependency.
- [parser](../packages/parser/src) resolves English commands against what the player can see or has learned.
- [verify](../packages/verify/src) runs that same parser and reducer under Node and compares Neptune to the independent design model.
- [player](../apps/player/src) owns the keyboard, HTML transcript, Canvas, Web Audio, IndexedDB and offline installation.
- [studio](../apps/studio) writes data, illustrations and music, and asks the same validator and verifier to certify the disk before publishing it locally.

The two-room football fixture **The Trial** tests a change of genre using data alone. It has a separate `playtest/The-Trial.html` and starts in its first room. The main player continues to ship with Neptune. The Studio keeps a separate local shelf. Games run entirely from their packages, with no inference during play.

## How the public demo updates

The [Disk Box workflow](../.github/workflows/pages.yml) builds from the checked-in adventure packages. Each push to `main` runs type checks, Node tests and Chromium playthroughs. The workflow deploys a successful build to [GitHub Pages](https://jonfryd.github.io/infinite-floppy/). [Check a deployment](https://github.com/jonfryd/infinite-floppy/actions/workflows/pages.yml) or rerun it on `main` from Actions.

The landing page lives in [apps/disk-box](../apps/disk-box). The [packager](../tools/pages.mjs) copies the public assets and standalone games into `_site/`. The Disk Box features *Echoes of Neptune* and *Fading Amber Light*. [Carousel Deck Sunset](https://jonfryd.github.io/infinite-floppy/carousel-deck-sunset.html?play) stays at its original address for existing saves. The demo never runs Studio or reads a local library. A new clone needs no generated files. For a fork, select **GitHub Actions** as the Pages source and update the project URLs in the landing page and documentation.
