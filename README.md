# Infinite Floppy

**[▶ Play in your browser](https://jonfryd.github.io/infinite-floppy/)** · [Create an adventure](docs/Generation.md) · [Player guide](docs/Playtesting.md) · [Benchmarks](benchmarks/README.md)

*One disk. Infinite adventures.* Play illustrated text adventures with pixel art, original music and three endings per game. Type a command, follow the clues and decide who to trust. All you need is a browser and a keyboard.

## Project status

I made Infinite Floppy for fun and I’m sharing it as-is. I might come back to it when inspiration strikes. I don’t provide support or commit to maintenance, bug fixes or future releases.

Issues and pull requests are welcome. [I may take a long time to reply or review a change, and I can’t promise a response.](https://github.com/jonfryd/infinite-floppy/issues/5)

[![Open the Disk Box with Echoes of Neptune and Carousel Deck Sunset](docs/review/public-disk-box.png)](https://jonfryd.github.io/infinite-floppy/)

## Pick a disk

| Play now | Your first few minutes |
| --- | --- |
| [Echoes of Neptune](https://jonfryd.github.io/infinite-floppy/echoes-of-neptune.html?play) | A space station, a stopped clock and a message that keeps arriving. Start with `READ TERMINAL`. |
| [Carousel Deck Sunset](https://jonfryd.github.io/infinite-floppy/carousel-deck-sunset.html?play) | A first date on the pier, one last summer sunset and a contest to take the worst holiday picture. Start with `READ MAP`. |

At the gold prompt, type one action and press **Enter**. Try `ACTIONS` for verbs that work here, `VERBS` for special commands discovered so far, or **F1** for the Field Guide. `HINT` gives a nudge. Repeat it for stronger clues. **Esc** opens the menu. You can `UNDO` even after an ending.

**Play offline.** Choose **Download** in the [Disk Box](https://jonfryd.github.io/infinite-floppy/) and open the saved HTML file in a desktop browser. Press **Enter** twice or **Esc** to skip the intro. Each file includes the entire game. Neither adventure needs an account, API key or GPU.

**Resume.** Type `SAVE` to keep a manual slot and `LOAD` to choose that slot or your autosave. Browser saves are local. Use **Export save** and **Import save** to move progress between the website and a downloaded copy of the same edition.

## Make your own adventure in about 3 minutes with local ML

Give **[Disk Studio](docs/Generation.md)** a few sentences in English. For example, try this premise.

> The last ferry brings a letter from my future self. My sister is on the quay with a suitcase, and the letter says I must keep her here until dawn.

A local language model writes the story and dialogue. A diffusion model illustrates it, a procedural composer scores it and the engine checks that all three endings are reachable. Download a single HTML file to share the result. The models run only during creation.

**[Set up Studio on Linux →](docs/Generation.md#install-studio-on-a-new-system)**

On one RTX 5080 with 16 GB of VRAM, [30 measured adventures](benchmarks/README.md) took **175.2 seconds at the median** and **181.5 seconds at the slowest** from **Write disk** to the first playable room. That excludes the one-time setup and model downloads. Times vary with hardware. GPU electricity averaged about $0.0038 per disk at $0.30/kWh.

[![Disk Studio with Creative freedom set to 20%](docs/review/studio-creative-freedom.png)](docs/Generation.md)

## Run locally

Install Git, Node.js 22.18 or newer and npm. Development and deployment use Node 24. From a terminal, run

```sh
git clone https://github.com/jonfryd/infinite-floppy.git
cd infinite-floppy
npm ci
npm run build:pages
```

Open `_site/index.html` to play both adventures. See the [development guide](docs/Development.md) for more builds, tests, architecture and deployment.

<details>
<summary>Technical documentation (contains spoilers)</summary>

- [Technical specification](docs/Infinite-Floppy-Spec-v0.1.md)
- [Game package format](docs/Packages.md)
- [Art direction and generation prompts](docs/Art.md)
- [QA and testing report](docs/QA.md)

</details>

## Licensing

Have fun making games, remixing the examples and sharing what you build.

- **Code and technical documentation** use the [MIT license](LICENSE). Keep the copyright and permission notice when you distribute the software or substantial portions of it.
- **Bundled adventures and shared creative assets** use [CC BY 4.0](CONTENT-LICENSE.md) to the extent we hold the rights. This covers the original content in *Echoes of Neptune*, *The Trial*, *Carousel Deck Sunset*, *The Worst Photo*, *The Iron Pass Key* and *Star at Snowy Steps*. Credit the source and note changes when remixing.
- **Your adventures** can use terms you choose for your contributions. Studio embeds notices in the offline HTML and includes them in the game data ZIP. Keep those notices with the game. Check [third-party terms](THIRD-PARTY-NOTICES.md), including model terms and rights in your inputs.
- **Name and logo** are reserved for project identification. You can keep the original player branding and say “Made with Infinite Floppy”. See [brand guidelines](TRADEMARKS.md).
