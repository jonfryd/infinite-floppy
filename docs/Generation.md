# Disk Studio

**Create a keyboard adventure in about three minutes on an RTX 5080.** Give Studio a short English premise. Local ML models write the story and paint the scenes. The game engine checks the puzzles, choices and endings before Studio puts a playable HTML file on your shelf.

In the [four-brief comparison](../benchmarks/premises/README.md), the original and revised versions both took a median of 168.7 seconds. Across 23 new disks, including the three starter prompts, the slowest took 189.0 seconds. Measurements exclude installation and downloads. Other systems may take longer or hit the five-minute job limit. See the [original 30 runs](../benchmarks/README.md) for the earlier measurements.

[Play a generated adventure now](https://jonfryd.github.io/infinite-floppy/carousel-deck-sunset.html?play) · [Install Studio](#install-studio-on-a-new-system) · [Connect from a Mac or another computer](#use-studio-over-ssh) · [Troubleshooting](#troubleshooting)

![Disk Studio with Creative freedom set to 20%](review/studio-creative-freedom.png)

## Try it without a GPU

For the [online Disk Box](https://jonfryd.github.io/infinite-floppy/), all you need is a desktop browser and keyboard. To build the three generated examples locally, install Git, Node.js 22.18 or newer and npm, then run

```sh
git clone https://github.com/jonfryd/infinite-floppy.git
cd infinite-floppy
npm ci
npm run build:showcase
```

Open `playtest/Romance.html`, `playtest/High-Fantasy.html` or `playtest/Christmas-2026.html`. The examples are the original measured game packages with the current player. See the [spoiler-free player sheet](StudioPlaytesting.md).

To browse the same three games in the Studio interface on Linux, use the smaller Python environment below. This path skips all model downloads. Generation requires the full setup.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r apps/studio/requirements-test.txt
npm run studio
```

## Install Studio on a new system

### 1. Check the generation host

Use a Linux x86-64 machine with an NVIDIA GPU. You can run the browser on a different computer. The following is the **tested configuration**. Minimum hardware requirements have not been established.

| Component | Reference system |
| --- | --- |
| GPU | One RTX 5080, 16 GB VRAM, NVIDIA driver 580.196.07 |
| Host | Intel Core i7-13700K, 62.3 GiB usable RAM |
| Runtime | Git, Node.js 24.21.0 with npm, Python 3.13.5 with pip and venv |
| CUDA | PyTorch 2.14.1 with CUDA 13.0 wheels for illustration. The bundled llama.cpp server still needs the CUDA 12 runtime and cuBLAS for its CUDA 12.8 build. |
| Disk and network | Allow about 23 GB for downloaded data plus space for the Python environment, npm dependencies and generated games. Setup fetches packages, GitHub releases and Hugging Face model files. |

Install the host driver and CUDA libraries for your Linux distribution first. Run these checks in a shell on the GPU host. Confirm that the expected board appears and other jobs have released its memory.

```sh
uname -m
nvidia-smi
node --version
npm --version
python3 --version
df -h .
```

### 2. Install dependencies once

If you already cloned the repository, start in its root and skip the first two lines. Stop any running Studio with **Ctrl+C** before changing its Python environment.

```sh
git clone https://github.com/jonfryd/infinite-floppy.git
cd infinite-floppy
npm ci
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu130
python3 -m pip install -r apps/studio/requirements.txt
python3 -m pip check
python3 -c 'import torch; assert torch.cuda.is_available(), "CUDA unavailable"; print(torch.__version__, torch.cuda.get_device_name(0))'
```

**Upgrading an existing installation?** Check that your NVIDIA driver supports CUDA 13.0. Run the two pip install commands in a fresh virtual environment and restart Studio from that environment. Keep the CUDA 12 libraries for llama.cpp. You can reuse the same model files and saved disks. The browser demo and exported games need no Python packages.

### 3. Fetch and verify the models

The [installer](../apps/studio/studio/models.py) pins the llama.cpp executable and weights for Qwen, SDXL Lightning, the pixel art adapter and CLIP. It checks SHA-256 digests before use. Review the upstream model terms for your intended use. No hosted inference account or API key is needed.

By default everything goes under `.floppy/` in this checkout. To store weights on a larger disk, set `FLOPPY_MODELS` to an absolute path **before setup** and use that setting in every subsequent shell.

```sh
npm run studio:setup
.floppy/bin/llama-server --version
ldd .floppy/bin/libggml-cuda.so | grep -E 'cudart|cublas|not found'
```

The last check is for the default native build. Check that the CUDA libraries resolve to files. If you supplied your own server with `FLOPPY_LLAMA_SERVER`, check that executable and its libraries instead.

### 4. Start Studio

From the repository root, repeat these commands whenever you want to run Studio. The startup script rebuilds the three sample games locally.

```sh
. .venv/bin/activate
npm run studio
```

Leave this terminal running. Open [Disk Studio](http://127.0.0.1:8318/) on the host or use the tunnel below. Your shelf and receipts survive a restart. To update a clean checkout, stop Studio, run `git pull --ff-only` on `main`, rerun the dependency and setup steps, then restart.

### Use Studio over SSH

If the GPU host is remote, run Studio there. On your **own computer**, open a separate terminal and replace `user@gpu-host` with your normal SSH destination.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8318:127.0.0.1:8318 user@gpu-host
```

Open [127.0.0.1:8318](http://127.0.0.1:8318/) locally. Keep the tunnel open while using Studio. **Ctrl+C** closes the tunnel and leaves Studio running on the host. Studio assumes trusted local access. Keep both ends on loopback and avoid exposing its API to the network.

## Write your first adventure

Try a place your character can explore, a personal relationship and a choice with consequences.

> My brother has one night to save our family cinema. Someone left an unlabeled reel in the projection booth, and the mayor wants it destroyed before the midnight screening.

For an unusual protagonist, tell Studio how you move, what you sense and how you communicate. Mention any physical limits that matter. Use the same **New disk** screen for all of these.

> I’m a tiny silver fish on a coral reef. Since the storm, the current that carried food into our cove has stopped. Find out why and help my school survive. Stay underwater. No people or machines.

> I drift in the atmosphere of a gas giant. I have no limbs. I can change my buoyancy and flash patterns of violet light. Something beneath the storm layer is copying my distress call.

You can also give a character tools and a reason to use them. A four-armed botanist who works in a seed vault can read the logs and operate the equipment. Studio infers abilities from the premise. You don’t have to choose a species or a game mode.

Choose **New disk**, paste the idea or edit a starter, then adjust **Creative freedom** and press **Ctrl+Enter** or **Write disk**. Reusing an idea can produce a different disk.

### Creative freedom

The slider sets how far Studio can stray from your idea. For a first date at the pier, start at **20%**. The characters might surprise you, but the date should stay central. For a dream where the audience is the ocean and every lie becomes a brass bird, you can choose **0%** and ask for exactly that dream.

| Setting | What Studio asks the writer to do |
| --- | --- |
| 0% | Follow your brief. Fill in the missing details. |
| 1–34% | Stay close to the genre. Add a small surprise that follows from someone’s behaviour. |
| 35–64% | Add a twist that changes how you pursue the goal. |
| 65–84% | Blend in another genre and let that change what you do. |
| 85–100% | Reimagine the world, the story structure and what counts as success. |

Spell out any hard limits. Even at **100%**, “keep it realistic” asks for surprising motives within ordinary life. Without that constraint, the writer can give the world an impossible new rule. The percentage is a direction for the writer. It doesn’t set difficulty or the probability of a particular event. Every setting has the same publication checks.

### While the disk is writing

Studio shows progress, time and the number of generated text tokens. As soon as the opening scene is edited, its text appears on the writing screen. Its first illustration follows while the artist finishes the other rooms. These previews stay out of the shelf and the cost receipt. You can browse the shelf during writing. Reloading the page reconnects to an active job. **Cancel generation** stops the worker and its children. The local process accepts one job at a time and rejects a second submission immediately. A file lock also keeps a second instance in this checkout from starting work on the same board. There is no queue. A five-minute deadline ends an overrun as a failed attempt. No partial disk appears on the shelf.

![The disk box with three measured sample adventures](review/studio.png)

**Play adventure** opens the disk on the local server. **Offline HTML** saves a single file containing the player, game, fonts, art, sound and notices. **Game data** downloads a ZIP containing `game.json`, the referenced PNGs and `LICENSES.txt`. **Receipt** includes the private prompt and timing information. Keep receipts and QA transcripts away from first-time players. Each game has its own ID. Saves are local to the browser and origin. Use the player's export and import for moving a save between browsers or machines.

In the game, **F1** opens the Field Guide for this disk. You may see **SWIM NORTH** or **DRIFT NORTH** alongside the usual compass directions. **SIGNAL** lets you start a conversation through gestures, light or other cues. Type **ACTIONS** for verbs to try in this room and **VERBS** for the special commands you’ve learned. An earlier observation can be useful later. When **RECALL** appears, use it with the name of the clue.

### Sharing a game

Send the standalone HTML file to a friend or host it on a static website. You can choose a license for your own contributions. Keep the included credits and notices for the player, fonts and shared art, and check any restrictions on the material you used. If you shared an older export, download it again from the updated Studio for a copy with the new notices. See the [licensing guide](../README.md#licensing).

### Local settings

Set these variables in the same shell before setup, server launch or measurement. Absolute paths avoid ambiguity when npm changes directories.

| Variable | Default | Purpose |
| --- | --- | --- |
| `FLOPPY_MODELS` | `.floppy/models` | Download and read the complete set of pinned weights here |
| `FLOPPY_LLAMA_SERVER` | `.floppy/bin/llama-server` | Optional path to an existing compatible local executable |
| `FLOPPY_LIBRARY` | `.floppy` | Directory containing `disks/` and `attempts/` |
| `FLOPPY_USD_PER_KWH` | `0.30` | Nonnegative price used to estimate GPU electricity for each recorded attempt |

To change the loopback port, run `npm run studio -- --port 8317`. After setup, the worker loads models locally and talks to its own authenticated loopback model server. The game has no connection to that server.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| The sample shelf works but generation is unavailable | Activate the full environment, check `FLOPPY_MODELS` and `FLOPPY_LLAMA_SERVER`, and run `npm run studio:setup` in the same shell. |
| A download fails | Check disk space and network access. Rerun setup to verify existing files and retry incomplete downloads. If an existing model fails its digest check, move that file aside and rerun setup. |
| PyTorch reports CUDA unavailable | Check `nvidia-smi`, the active Python environment and the CUDA wheel command in step 2. |
| The native server cannot load CUDA or cuBLAS | Check the `ldd` output in step 3. If the libraries are in `/usr/local/cuda/lib64`, run `export LD_LIBRARY_PATH="/usr/local/cuda/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"` before restarting. |
| The drive is busy | One job runs at a time. Wait or cancel the current job. Additional requests receive HTTP 409 and must be submitted again. |
| Generation runs out of memory or times out | Check for other processes using the GPU. Inspect the attempt receipt and `npm run studio:costs`. A timeout leaves the shelf unchanged. |
| The SSH tunnel reports a local port conflict | Change only the first port to 8319 and open `http://127.0.0.1:8319/` locally. |

## What gets written

1. **Read the request.** The three editable [examples](../apps/studio/studio/examples.py) belong to the Studio interface. Every request goes through the same [planner](../apps/studio/studio/outline.py). A short [first pass](../apps/studio/studio/perspective.py) describes the protagonist’s body, reach, surroundings, senses and means of communication. The planner separates information the player knows at the start from later revelations and writing instructions. It identifies the place, roles and question to resolve. Constraints come from whole sentences selected from the request, keeping the original wording and qualifications. If a character’s identity is meant to be a surprise, the introduction, early hints and command vocabulary withhold it until you meet.
2. **Plan the story.** The [director](../apps/studio/studio/freedom.py) asks the same local model for motivations, a turning point and a question the player can answer. At higher settings it first asks for a specific change to the premise. The [sequence of encounters](../apps/studio/studio/journey.py) can bring the characters together immediately, build up to a meeting, start with a consequence, revisit an earlier situation or preserve a surprise identity. Two scenes can be played in either order. When a relationship can carry the story on its own, the same person can tell a story and confide in you later. Studio can also cast a witness when your premise needs one. For an explicit request for traditional inventory puzzles, locks, codes or sensory riddles, Studio can use its [original puzzle system](../apps/studio/studio/stories.py).
3. **Make it playable.** The [storyboard](../apps/studio/studio/storyboard.py) starts with a practical question. Who can do what here, and why? The [scene writer](../apps/studio/studio/episodes.py) turns this outline into actions, dialogue and discoveries. The player might act in place, carry a useful object or learn something through a conversation. A [comparison](../apps/studio/studio/comparison.py) asks you to choose what you need before an activity or to recognise its result afterwards. Two clues distinguish one possibility from two close alternatives. The writer plans three outcomes from what the player actually did. A separate reading of the script can revise the prose for motivation, continuity, dialogue and endings. The clue table and commands are outside the editor’s control. One optional confidence has a different callback in each ending.
4. **Choose the music.** The local language model reads the request, title, tone, opening, conversation and turning point. It picks a sound or gesture from the story to inspire the theme. It chooses the mood, energy, rhythm, instrumentation, harmonic character and melodic shape independently. Studio saves these six choices under `music` in the generation receipt.
5. **Illustrate and compose.** The text server releases the GPU before diffusion starts. The artist renders four alternatives for each of 14 subjects and two extra takes for each portrait. In a two-person story you meet the same person again. The second conversation shows the view you share and the artist spends the spare takes on the picture of you together. For distinctive body shapes, the artist uses a description of the organism and its surroundings in place of conventional portrait framing. A local CLIP image ranker scores the subject match, with additional tests for flat backgrounds, repeated artwork and split frames. The selected pictures are indexed against Neptune's 32 colours. The result has nine location plates, a shared scene, two lit room variants, three ending illustrations and four shell screens. The cover and title appear on the disk label. The [composer](../apps/studio/studio/music.py) writes a four-note theme for the insertion jingle and arranges it for the title, exploration, tension and ending.
6. **Compile and prove.** The [compiler](../apps/studio/studio/compiler.py) assembles inert v0.1 data. The [directory reader](../packages/verify/src/fixture.ts) runs the ordinary M1 validator. The [publisher](../packages/verify/src/publish.ts) uses the same parser, state transitions and proof machinery as the player. Publication also requires nine reachable rooms, three endings, six terminal variants, no lost ending, a usable third hint from every reachable unfinished state and no route shorter than 28 accepted commands. All six proofs are replayed through confirmation, undo and save restoration. An independent [clue reader](../packages/verify/src/deduction.ts) solves the deduction from the text shown in play. For a comparison it must find exactly one matching alternative, and each clue must matter. No puzzle depends on seeing the art or hearing the score. Publication fails if the derived command disagrees with the verified one.
7. **Publish.** The trusted Vite build bundles the normal player against the validated disk. A successful candidate is moved into the local library in one rename. The prompt, raw drafts, command transcript and proof are excluded from both downloads.

This is a constrained authoring system. Each disk has nine locations and uses one of a small number of story structures. Text, cast, artwork, physical actions, music and consequences vary. The story still needs at least one other character who can exchange information with you. Studio can translate signals into dialogue. The engine forbids generated scripts. The generator can still make an awkward joke, paint a character inconsistently or miss a detail from a prompt. Solvability and replay checks cannot judge those subtleties.

## Directing the soundtrack

You can add a sentence to your premise, such as “Give it a wistful music-box waltz in harmonic minor with a falling melody.” Leave the music up to Studio if you prefer. It treats requests as guidance and chooses from a finite palette.

Mood shapes the chord progression, energy changes the pace and density, and rhythm sets the metre and accents. Harmony picks the scale. The melodic shape guides the four-note theme. The composer uses the seed, premise, title and opening to vary the key, phrasing and answering melody. A repeated seed can give two different stories different tunes.

The player still uses two pulse voices, triangle bass and noise. Studio evokes instruments such as plucked strings or bells by changing register, note length, pulse width and the way the two melodies interact. Each disk carries the notes and timing, so the music works offline. Generating a new disk leaves the scores on your shelf unchanged. See the [composer measurements](../benchmarks/music/).

## Files and receipts

The private receipt records `freedom`, the seed, the selected story structure and how the player can act. Older receipts may omit those settings. Each new receipt lists the assumed movement, handling, information, communication, composition and scenery under `capabilities`. If a character acts out of place, check these assumptions and make the relevant ability explicit in the next prompt.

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
  -d '{"prompt":"At dusk the last ferry brings a letter from my future self.","seed":73,"freedom":50}' \
  http://127.0.0.1:8318/api/jobs
```

| Request | Result |
| --- | --- |
| `GET /api/studio` | Installation state, editable examples, active ID and published shelf |
| `POST /api/jobs` | 202 with ID and progress. Prompt length 3–1000 after trimming. Optional unsigned 32-bit integer `seed` and integer `freedom` from 0 to 100 (default 20). 409 when busy |
| `GET /api/jobs/<id>` | Progress or the final receipt. Status is running, ready, cancelled, failed or timeout |
| `POST /api/jobs/<id>/cancel` | Send an empty JSON object to request cancellation |
| `GET /disks/<id>/play.html` | Play in the browser. Add `?download=true` to save a copy |
| `GET /disks/<id>/cover.png` | Disk box art |
| `GET /disks/<id>/package.zip` | M1 package and notices, without the player |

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
npm run studio:benchmark -- --cases benchmarks/freedom/prompts.json --rounds 1 --seed 96001 --freedom 0,20,50,75,100
npm run studio:benchmark -- --cases benchmarks/embodiment/prompts.json --rounds 3 --seed 73100
npm run studio:benchmark -- --cases benchmarks/embodiment/holdout.json --rounds 1 --seed 93420
npm run studio:benchmark -- --cases benchmarks/premises/prompts.json --rounds 3 --seed 42100
npm run studio:benchmark -- --cases benchmarks/custom.json --rounds 1 --seed 31800
npm run studio:benchmark -- --cases benchmarks/short-prompts.json --rounds 1 --seed 31900
npm run studio:benchmark -- --cases benchmarks/fresh-prompts.json --rounds 1 --seed 16674979
npm run studio:benchmark -- --cases benchmarks/holdout.json --rounds 1 --seed 19053980
npm run studio:benchmark -- --rounds 1 --seed 73 --prompt "The last ferry brings a letter from my future self."
```

The default schedule rotates the three starters for five rounds at 20%. The second command compares five settings for each of seven prompts. It keeps the prompt and seed fixed within a group and rotates which setting runs first. Use `--offset 5 --limit 5` to run just the second group. You can also give `--freedom` a single percentage.

Every timed job writes from scratch. Playwright records a separate timestamp for the first illustrated preview. The time limit applies to reaching the first playable room. During playthrough, the clue reader solves the deduction directly from the browser transcript. The scripts save the schedule before the first run, update `results.json` after each attempt and exit unsuccessfully if any adventure fails, exceeds 300 seconds or misses a browser route. Seeds let you replay a test plan. GPU and library differences can change generated text and pixels. Use the archived game package for exact replay.

### Compare play after generation

Run the following checks after building the showcase. The first replays each route in the three examples and Neptune and counts non-movement actions, distinct passages and words. The second uses Python and Pillow to compare the maps, commands, indexed scenes and scores for exact repetition. It also compares the first four notes of each title tune across keys, tempos and lead voices. The third runs the examples offline in Chromium, Firefox and WebKit and checks the opening and every ending at four desktop sizes. It fails on missing credits, a clipped reply or replay instructions, lost input focus and external HTTP requests.

```sh
npm run --silent studio:compare
npm run --silent studio:variety
npm run --silent studio:layouts
```

Add `--hints` to the layout command to try one ending using only what a player can see. Before loading the game data and certified routes, the test opens the Field Guide, asks for the three levels of `HINT` and follows `EXITS` to find each destination. It uses the character’s own movement verb where available. The report lists each browser’s results under `guided`.

Add `--latency` to the layout command to measure offline responses. After warming up each disk, Playwright enters 100 commands per browser, including local movement, inspection, `ACTIONS` and `VERBS`. It waits two animation frames after the response appears and records the samples in the layout report. A response outside the log or a 95th percentile of 100 ms or more fails the check. Run this separately from generation.

To review story continuity, add `--stories` to the comparison. The report shows only the passages a player sees, alongside room names and commands. The first path is followed by new text from the alternate endings and the optional confidence. Exact repeats are omitted. **Contains spoilers.**

Append `--` and the directories printed by one or more benchmarks to check their finished disks instead of the samples. For example, if `RUN` is a benchmark directory, these commands save the measurements and the story text.

```sh
npm run --silent studio:compare -- "$RUN" > comparison.json
npm run --silent studio:compare -- --stories "$RUN" > stories.txt
npm run --silent studio:variety -- "$RUN" > variety.json
npm run --silent studio:layouts -- "$RUN" > layout.json
```

## Sources

[Model and server revisions](../apps/studio/studio/models.py) and [file digests](../apps/studio/studio/weights.sha256) are checked into the repository. Model weights stay local. The generation stack uses [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13514), [Qwen3.6-27B in GGUF](https://huggingface.co/unsloth/Qwen3.6-27B-GGUF), [SDXL base](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0), [SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning), [Pixel Art XL](https://huggingface.co/nerijs/pixel-art-xl) and [CLIP ViT-B/32](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K). See the individual model cards for terms. The [Studio poster](../apps/studio/studio/web/studio.png) was created separately with the built-in image generation tool using the supplied Infinite Floppy reference. It combines the three settings into a single landscape. The disk shell and original palette come from [Echoes of Neptune](Art.md).
