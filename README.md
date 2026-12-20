# Infinite Floppy

**[▶ Play in your browser](https://jonfryd.github.io/infinite-floppy/)** · [Create an adventure](docs/Generation.md) · [Player guide](docs/Playtesting.md) · [Benchmarks](benchmarks/README.md)

*One disk. Infinite adventures.* Play illustrated text adventures with pixel art, original music and three endings per game. Type a command, follow the clues and decide who to trust. All you need is a browser and a keyboard.

## Project status

I made Infinite Floppy for fun and I’m sharing it as-is. I might come back to it when inspiration strikes. I don’t provide support or commit to maintenance, bug fixes or future releases.

Issues and pull requests are closed. If you have an idea, you’re welcome to fork the project, remix the adventures and take it in your own direction. Enjoy the games!

[![Open the Disk Box with Echoes of Neptune and The Worst Photo](docs/review/public-disk-box.png)](https://jonfryd.github.io/infinite-floppy/)

## Pick a disk

| Play now | Your first few minutes |
| --- | --- |
| [Echoes of Neptune](https://jonfryd.github.io/infinite-floppy/echoes-of-neptune.html?play) | A space station, a stopped clock and a message that keeps arriving. Start with `READ TERMINAL`. |
| [The Worst Photo](https://jonfryd.github.io/infinite-floppy/the-worst-photo.html?play) | A first date on the pier, one last summer sunset and a contest to take the worst holiday picture. Start with `LOOK`. |

At the gold prompt, type one action and press **Enter**. Try `ACTIONS` for verbs that work here, `VERBS` for special commands discovered so far, or **F1** for the Field Guide. `HINT` gives a nudge. Repeat it for stronger clues. **Esc** opens the menu. You can `UNDO` even after an ending.

**Play offline.** Choose **Download** in the [Disk Box](https://jonfryd.github.io/infinite-floppy/) and open the saved HTML file in a desktop browser. Press **Enter** twice or **Esc** to skip the intro. Each file includes the entire game. Neither adventure needs an account, API key or GPU.

**Resume.** Type `SAVE` to keep a manual slot and `LOAD` to choose that slot or your autosave. Browser saves are local. Use **Export save** and **Import save** to move progress between the website and a downloaded copy of the same edition.

## Make your own adventure in about 3 minutes with local ML

Give **[Disk Studio](docs/Generation.md)** a few sentences in English. For example, try this premise.

> The last ferry brings a letter from my future self. My sister is on the quay with a suitcase, and the letter says I must keep her here until dawn.

A local language model writes the story and dialogue. A diffusion model illustrates it, a procedural composer scores it and the engine checks that all three endings are reachable. Download a single HTML file to share the result. The models run only during creation.

**[Set up Studio on Linux →](docs/Generation.md#install-studio-on-a-new-system)**

On one RTX 5080 with 16 GB of VRAM, [30 measured adventures](benchmarks/README.md) took **175.2 seconds at the median** and **181.5 seconds at the slowest** from **Write disk** to the first playable room. That excludes the one-time setup and model downloads. Times vary with hardware. GPU electricity averaged about $0.0038 per disk at $0.30/kWh.

[![Write a new adventure in Disk Studio](docs/review/write-disk.png)](docs/Generation.md)

## Run locally

Install Git, Node.js 22.18 or newer and npm. Development and deployment use Node 24. From a terminal, run

```sh
git clone https://github.com/jonfryd/infinite-floppy.git
cd infinite-floppy
npm ci
npm run build:pages
```

Open `_site/index.html` for the two-game Disk Box. For the other generated examples, run `npm run build:showcase` and open `playtest/Romance.html`, `playtest/High-Fantasy.html` or `playtest/Christmas-2026.html`. See the [Studio player guide](docs/StudioPlaytesting.md).

For the Neptune player with offline caching, run `npm run build` then `npm run preview -- --host 127.0.0.1`. Open the address printed by Vite. **Ready offline** appears in the pause menu once the service worker caches the game. Keep the same address for saves and cache. Close all game tabs to pick up a waiting release.

## How the public demo updates

The [Disk Box workflow](.github/workflows/pages.yml) builds from the two checked-in adventure packages. Each push to `main` runs type checks, Node tests and Chromium playthroughs. The workflow deploys a successful build to [GitHub Pages](https://jonfryd.github.io/infinite-floppy/). [Check a deployment](https://github.com/jonfryd/infinite-floppy/actions/workflows/pages.yml) or rerun it on `main` from Actions.

The landing page lives in [apps/disk-box](apps/disk-box). The [packager](tools/pages.mjs) copies just the public assets and the two standalone games into `_site/`. The demo never runs Studio or reads a local library. A new clone needs no generated files. For a fork, select **GitHub Actions** as the Pages source and update the project URLs in the landing page and documentation.

## Licensing

Have fun making games, remixing the examples and sharing what you build.

- **Code and technical documentation** use the [MIT license](LICENSE). Keep the copyright and permission notice when you distribute the software or substantial portions of it.
- **Bundled adventures and shared creative assets** use [CC BY 4.0](CONTENT-LICENSE.md) to the extent we hold the rights. This covers the original content in *Echoes of Neptune*, *The Trial*, *The Worst Photo*, *The Iron Pass Key* and *Star at Snowy Steps*. Credit the source and note changes when remixing.
- **Your adventures** can use terms you choose for your contributions. Studio embeds notices in the offline HTML and includes them in the game data ZIP. Keep those notices with the game. Check [third-party terms](THIRD-PARTY-NOTICES.md), including model terms and rights in your inputs.
- **Name and logo** are reserved for project identification. You can keep the original player branding and say “Made with Infinite Floppy”. See [brand guidelines](TRADEMARKS.md).

## Development

| Command | Result |
| --- | --- |
| `npm run build:pages` | Build the public landing page and both offline files |
| `npm run test:pages` | Test the built site, downloads, keyboard controls and all ending paths in three browsers |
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
npm run build:pages
npm run test:pages
```

The player tests use port 4180 and the Disk Box uses 4182. Run the suites one at a time. Screenshots, timing samples, failure traces and a JSON report go to `test-results/`. Generated builds and test output stay out of Git. The production build includes dependency notices in `dist/licenses.md`. The single-file builds embed the notices.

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
