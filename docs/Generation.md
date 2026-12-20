# Disk Studio · M3

Disk Studio turns an English premise into a self-contained, illustrated keyboard adventure. The only required input is the story idea. A seed is optional. The model runs during writing. After publication the disk can be played from a file on a different machine with the network disconnected.

![Write a new disk in the local Studio](review/write-disk.png)

## Try it without a GPU

Install Node.js 22.18 or newer, run `npm ci`, then `npm run build:showcase` in the repository root. Open any of the three generated HTML files in `playtest/`. The [benchmark notes](../benchmarks/README.md) identify their original runs. These are frozen, unedited game packages. Building them checks their original proofs and bundles the current player.

To browse those disks in Studio on Linux, also install the Python test dependencies described below and run `npm run studio`. If the local models are missing the disk box opens automatically. All models and CUDA are optional for playback. The [player sheet](StudioPlaytesting.md) includes spoiler-free introductions and controls.

## Generate a new disk

The tested writer runs on Linux x86-64 with Python 3.13, Node.js 24.21.0, a single NVIDIA RTX 5080 with 16 GB of VRAM and a CUDA 12.8 PyTorch build. The pinned llama.cpp build also needs CUDA 12 runtime and cuBLAS libraries on the dynamic linker path. The reference system has these under `/usr/local/cuda`. See the [measured results](../benchmarks/README.md) for what five minutes means on this machine. Allow about 23 GB for the local data, plus the Python environment, npm packages and free working space. The first install downloads public weights and native libraries. Set `FLOPPY_MODELS` before installation to place the large files on a separate local drive.

```sh
npm ci
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
python3 -m pip install -r apps/studio/requirements.txt
npm run studio:setup
npm run studio
```

Open [Disk Studio](http://127.0.0.1:8318). Choose **New disk**, pick a starter or write your own, then press **Ctrl+Enter** or **Write disk**. A small, walkable setting with a personal relationship, an incident and a difficult decision works well. Each preset is an editable text prompt. You can try the same brief again for a different disk.

Studio shows progress, time and the number of generated text tokens. As soon as the opening scene is edited, its text appears on the writing screen. Its first illustration follows while the artist finishes the other rooms. These previews stay out of the shelf and the cost receipt. You can browse the shelf during writing. Reloading the page reconnects to an active job. **Cancel generation** stops the worker and its children. The local process accepts one job at a time and rejects a second submission immediately. A file lock also keeps a second instance in this checkout from starting work on the same board. There is no queue. A five-minute deadline ends an overrun as a failed attempt. No partial disk appears on the shelf.

![The disk box with three measured sample adventures](review/studio.png)

**Play adventure** opens the disk on the local server. **Offline HTML** saves a single file containing the player, game, fonts, art, sound and notices. **Game data** downloads a ZIP containing only `game.json` and the referenced PNGs. **Receipt** includes the private prompt and timing information. Keep receipts and QA transcripts away from first-time players. Each game has its own ID. Saves are local to the browser and origin. Use the player's export and import for moving a save between browsers or machines.

### Local settings

Set these variables in the same shell before setup, server launch or measurement. Absolute paths avoid ambiguity when npm changes directories.

| Variable | Default | Purpose |
| --- | --- | --- |
| `FLOPPY_MODELS` | `.floppy/models` | Download and read the complete set of pinned weights here |
| `FLOPPY_LLAMA_SERVER` | `.floppy/bin/llama-server` | Optional path to an existing compatible local executable |
| `FLOPPY_LIBRARY` | `.floppy` | Directory containing `disks/` and `attempts/` |
| `FLOPPY_USD_PER_KWH` | `0.30` | Nonnegative price used to estimate GPU electricity for each recorded attempt |

`npm run studio -- --port 8317` changes the loopback port. The service binds to 127.0.0.1. It is for a trusted local machine. Avoid forwarding or exposing the port. No cloud API key is required. After setup, the worker loads models locally and talks only to its own authenticated loopback model server. The game has no connection to that server.

## What gets written

1. **Plan.** A local language model writes character and setting records, proposes a physical challenge, names places and objects, and describes what changes the player's understanding of the opening. The generator selects a connected map and gives the writer the actual play constraints. The author identifies which technology fits the setting. The seed then chooses from the supported deductions, so modern disks can use a clock or combination as well as a sequence of emblems. JSON-schema decoding and targeted retries keep text fields and command names bounded.
2. **Write.** Separate passes handle the opening, personal encounter, play clues, responses, three mutually exclusive choices and epilogues. The first message writer has limited knowledge of later events. When the story opens with a surprise visitor, the command that names them waits until you meet. This also covers the early hints in a home-alone mystery. A first date has a different opening exchange. The note, the writer’s reply and the witness’s response must share a usable topic. When several notes about the date agree but a witness refers to the date inconsistently, a final pass edits only the conflicting speech to match the pronouns already established in the story. If a brief asks for both elves and orcs, the author checks for two distinct roles and introduces them in the story. Names such as **Bjørn** also work as **Bjorn** and **Bjoern**. A separate attempt at the picture clue sees only the clue and three possible pictures. If it gives the answer away, or the check fails, physical marks provide a second way to make the deduction. A new topic lets you take the news back to the person it concerns. The writer of the optional confidence sees the player's role and the opening message, with the hidden news left out. A separate writer returns to that exchange in three different ways at the credits. A scene editor checks the physical sequence of finding a tool, picking it up and using it. It also checks for premature possession in the first scene, so a player can look for a keepsake without already carrying it. The final dialogue check uses the cast, the actual gift and an account of the news to compare alternate readings. For mysteries and open-ended premises the writer waits until the main conversation is complete before setting the final three commitments. A seeded puzzle builder keeps emblems distinct from inventory names and derives the last solution directly from two visible clues. No clue requires seeing the art or hearing audio.
3. **Illustrate and compose.** The text server releases the GPU before diffusion starts. The artist renders four alternatives for each of 14 subjects and two extra takes for each of the two portraits. A local CLIP image ranker scores the subject match, with additional tests for flat backgrounds, repeated artwork and split frames. The selected pictures are indexed against Neptune's 32 colours. The result has nine location plates, a shared scene, two lit room variants, three ending illustrations and four shell screens. The cover and title appear on the disk label. A seeded composer carries the insertion jingle through four scores, varying the answering phrase and its rhythm. The existing synth plays the scores and sound effects.
4. **Compile and prove.** The [compiler](../apps/studio/studio/compiler.py) assembles inert v0.1 data. The [directory reader](../packages/verify/src/fixture.ts) runs the ordinary M1 validator. The [publisher](../packages/verify/src/publish.ts) uses the same parser, state transitions and proof machinery as the player. Publication also requires nine reachable rooms, three endings, six terminal variants, no lost ending, a usable third hint from every reachable unfinished state and no route shorter than 28 accepted commands. All six proofs are replayed through confirmation, undo and save restoration. An independent [clue reader](../packages/verify/src/deduction.ts) reconstructs the last puzzle from the displayed words, dots and marks. Publication fails if the derived command disagrees with the verified one.
5. **Publish.** The trusted Vite build bundles the normal player against the validated disk. A successful candidate is moved into the local library in one rename. The prompt, raw drafts, command transcript and proof are excluded from both downloads.

This is a constrained authoring system. A disk has nine locations and a common dramatic structure. The map, entrance problem, conversation type, two-step device and final deduction come from a finite vocabulary. Text, cast, artwork, command nouns, music and consequences vary. The engine forbids generated scripts. The generator can still make an awkward joke, paint a character inconsistently or miss a detail from a prompt. Solvability and replay checks cannot judge those subtleties.

## Files and receipts

Each job has a 32-character ID. The local shelf contains `disks/<id>/`. The two files `proof.json` and `transcript.txt` contain solutions. The private directory `attempts/<id>/` contains diagnostics, intermediate story data if available and any incomplete candidate. A completed job's `receipt.json` lives alongside its disk. An unsuccessful job's receipt stays in the corresponding attempt directory. These directories and the downloaded models are ignored by Git.

```sh
npm run studio:costs
npm run --silent studio:costs -- --json
```

By default the cost report reads this library only, omitting bundled samples and prompts. It includes cancelled and failed attempts with receipts. A provisional receipt records the start before loading the models. The ledger displays `unfinished` and unknown totals for jobs still running or interrupted by a host shutdown. The completed receipt replaces it. The JSON form gives the raw counts and price for each. The model reports input and output tokens for completed calls, including rejected drafts. In-flight requests killed by a timeout may not report tokens.

To see costs without running a job, use `--benchmark` to read the published measurements. Supply one or more run directories or JSON files to see your own benchmarks. Paths are relative to the repository root. In this view the time column includes opening the playable disk. A failed attempt can have a cost even if it never produced a game. Use `--rate` to estimate costs at another electricity price in USD per kWh. This calculation uses the recorded, rounded watt-hours. It leaves receipts untouched. JSON keeps the original costs and adds a separate `projection` when you give a rate.

```sh
npm run --silent studio:costs -- --benchmark
npm run --silent studio:costs -- --benchmark --rate 0.45
npm run --silent studio:costs -- --benchmark "$RUN" --json
```

No hosted inference is billed. GPU watt-hours are the change in the NVIDIA board's cumulative energy counter in millijoules, divided by 3,600,000. Estimated USD is watt-hours × price per kWh ÷ 1,000. The reading covers the worker lifetime including model loading, retries and packaging. It includes idle and concurrent activity on the same board. The estimate excludes CPU, storage, other system power, hardware, setup and developer time. Missing or invalid counter readings are recorded as `null`. Benchmark on an otherwise quiet single GPU.

## Loopback API

```sh
curl -sS -H 'Content-Type: application/json' \
  -d '{"prompt":"At dusk the last ferry brings a letter from my future self.","seed":73}' \
  http://127.0.0.1:8318/api/jobs
```

| Request | Result |
| --- | --- |
| `GET /api/studio` | Installation state, editable examples, active ID and published shelf |
| `POST /api/jobs` | 202 with ID and progress. Prompt length 3–1000 after trimming. Optional unsigned 32-bit integer seed. 409 when busy |
| `GET /api/jobs/<id>` | Progress or the final receipt. Status is running, ready, cancelled, failed or timeout |
| `POST /api/jobs/<id>/cancel` | Send an empty JSON object to request cancellation |
| `GET /disks/<id>/play.html` | Play in the browser. Add `?download=true` to save a copy |
| `GET /disks/<id>/cover.png` | Disk box art |
| `GET /disks/<id>/package.zip` | Data-only M1 package |

## Tests and measurement

From the repository root with the Python environment active, install the smaller test stack. The three showcase disks ship with the checkout.

```sh
python3 -m pip install -r apps/studio/requirements-test.txt
npx playwright install chromium firefox webkit
npm run test:studio
npm run acceptance
```

Run the suites sequentially. Both write to `test-results/`. The first uses the recorded examples and needs no GPU. The second runs the existing Neptune and Trial acceptance checks. A real time-and-cost benchmark is a separate, GPU-intensive operation. Each run creates a private directory under `.floppy/benchmarks/` and reports its location.

```sh
npm run studio:benchmark
npm run studio:benchmark -- --cases benchmarks/custom.json --rounds 1 --seed 31800
npm run studio:benchmark -- --cases benchmarks/short-prompts.json --rounds 1 --seed 31900
npm run studio:benchmark -- --cases benchmarks/fresh-prompts.json --rounds 1 --seed 16674979
npm run studio:benchmark -- --cases benchmarks/holdout.json --rounds 1 --seed 19053980
npm run studio:benchmark -- --rounds 1 --seed 73 --prompt "The last ferry brings a letter from my future self."
```

The default schedule rotates the three starters for five rounds. Every timed job writes from scratch. Playwright records a separate timestamp for the first illustrated preview. The time limit applies to reaching the first playable room. During playthrough, the clue reader solves the last puzzle directly from the browser transcript. The scripts save the schedule before the first run, update `results.json` after each attempt and exit unsuccessfully if any adventure fails, exceeds 300 seconds or misses a browser route. Seeds let you replay a test plan. GPU and library differences can change generated text and pixels. Use the archived game package for exact replay.

### Compare play after generation

Run the following checks after building the showcase. The first replays each route in the three examples and Neptune and counts non-movement actions, distinct passages and words. The second uses Python and Pillow to compare the maps, commands, indexed scenes and scores for exact repetition. The third runs the examples offline in Chromium, Firefox and WebKit and checks the opening and every ending at four desktop sizes. It fails on missing credits, a clipped reply or replay instructions, lost input focus and external HTTP requests.

```sh
npm run --silent studio:compare
npm run --silent studio:variety
npm run --silent studio:layouts
```

Append `--` and the directories printed by one or more benchmarks to check their finished disks instead of the samples. For example, if `RUN` is a benchmark directory, these commands produce JSON reports.

```sh
npm run --silent studio:compare -- "$RUN" > comparison.json
npm run --silent studio:variety -- "$RUN" > variety.json
npm run --silent studio:layouts -- "$RUN" > layout.json
```

## Sources

[Model and server revisions](../apps/studio/studio/models.py) and [file digests](../apps/studio/studio/weights.sha256) are checked into the repository. Model weights stay local. The generation stack uses [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13514), [Qwen3.6-27B in GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF), [SDXL base](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0), [SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning), [Pixel Art XL](https://huggingface.co/nerijs/pixel-art-xl) and [CLIP ViT-B/32](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K). See the individual model cards for terms. The [Studio poster](../apps/studio/studio/web/studio.png) was created separately with the built-in image generation tool using the supplied Infinite Floppy reference. It combines the three settings into a single landscape. The disk shell and original palette come from [Echoes of Neptune](Art.md).
