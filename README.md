# Infinite Floppy

*One disk. Infinite adventures.*

Infinite Floppy is a keyboard-driven adventure engine for the browser. The first planned adventure, **Echoes of Neptune**, opens on an observation deck where the station clock has stopped at 03:17.

## Project status

The [technical specification](docs/Infinite-Floppy-Spec-v0.1.md) describes the engine, game format and browser player. This initial commit includes an executable model of the puzzles. The playable game is still ahead.

## Check the puzzle design

Run the following command from the repository root with Node.js. No package installation is required.

```sh
node tools/Neptune-Model.mjs
```

The check verifies that all three endings remain reachable from every unfinished state in the model. Its output includes spoilers for each ending.
