# Disk Studio · generation benchmark

**30 of 30 new adventures were playable in under five minutes.** The median wait was 175.2 seconds and the slowest was 181.5 seconds. We started the clock on **Write disk** and stopped it when the first room was painted and the command line had focus. Every published adventure passed six browser playthroughs. Those tests ran after the timer stopped.

See the [four new Studio briefs](premises/) for the later tests of storytelling beyond the three starter themes. The [soundtrack comparison](music/) covers the new composer and two fresh generation runs. The [non-human protagonist tests](embodiment/) follow a reef fish and a drifting alien through the same engine.

## Play the measured disks

From a clean checkout, run `npm ci` and `npm run build:showcase`. The builds only need Node. Open any of the three HTML files directly. The games work offline without the generator. See the [Studio guide](../docs/Generation.md) for controls, new prompts, setup and costs.

| Disk | Brief | Seed | Playable | GPU USD | File |
| --- | --- | ---: | ---: | ---: | --- |
| **The Worst Photo** | Romance | 31705 | 177.5 s | $0.0038012 | `playtest/Romance.html` |
| **The Iron Pass Key** | High fantasy | 31712 | 180.5 s | $0.0038764 | `playtest/High-Fantasy.html` |
| **Star at Snowy Steps** | Christmas 2026 | 31706 | 173.0 s | $0.0036406 | `playtest/Christmas-2026.html` |

These are three selections from the 15 starter runs. We chose the seeds for their writing, player choices and artwork before repeating the entire schedule. We did not edit their generated content. Rebuilding checks the M1 package and solution proof before packaging the player. The [showcase directories](showcase/) contain the original packages and receipts, **including solutions**. Give first-time players only the HTML and the [spoiler-free player sheet](../docs/StudioPlaytesting.md).

| [The Worst Photo](../docs/review/romance.png) | [The Iron Pass Key](../docs/review/fantasy.png) | [Star at Snowy Steps](../docs/review/christmas.png) |
| --- | --- | --- |
| [![A summer night at the amusement pier](../docs/review/romance.png)](../docs/review/romance.png) | [![Sunset over the snowbound pass](../docs/review/fantasy.png)](../docs/review/fantasy.png) | [![Snow falling on a lit porch](../docs/review/christmas.png)](../docs/review/christmas.png) |

## How much is there to play?

We replayed all six shortest routes in each adventure, including Neptune, through the same parser and reducer. Every disk has nine rooms, four scores, three endings and a personal variation of each ending. Here are the ranges across the routes.

| Disk | Commands | Actions apart from walking | Words | Hint stages | Scenes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Echoes of Neptune | 32–36 | 17–18 | 957–1021 | 17 | 23 |
| The Worst Photo | 36–37 | 20–21 | 845–892 | 20 | 19 |
| The Iron Pass Key | 35–36 | 20–21 | 855–906 | 20 | 19 |
| Star at Snowy Steps | 33–34 | 20–21 | 829–876 | 20 | 19 |

Across all 30 generated adventures, the routes take 33–37 commands, with 20–21 actions apart from walking and 779–1054 words of text. The [counts](comparison.json) include descriptions, dialogue, in-story clues and epilogues. We count each identical text event once per route, excluding the exit list, headings, typed commands and interface. Scenes include title and disk art. Each hint stage offers three levels of help. Run `npm run --silent studio:compare` for the four disks in the table.

The generated examples have more interactions and less text on their shortest paths than Neptune. They also have fewer illustrations of changes within rooms. None of these counts can tell us whether the story holds a first-time player's attention for 20–30 minutes.

### What varies across disks

The [repetition check](variety.json) found three maps, used 15, 8 and 7 times. It compared directed exits between room roles, ignoring place names. There were nine different pairs of verbs for operating a device. The most frequent appeared nine times. Ten stories asked you to join someone, 11 to listen to a witness and nine to ask about evidence. The last puzzle asked players to choose between three symbols 17 times, a combination eight times and a clock five times. **All five runs of the fantasy starter used symbols.** People replaying a favourite premise may recognise the puzzle structure, even when the answer, dialogue and setting change.

All 450 in-game illustrations had different indexed pixels at 320 × 120 using the Neptune palette. This count includes changed lighting and omits the four shell screens per disk. Each of the four music cues had 30 different scores when comparing note and timing data. These are checks for exact repetition. A repeated face can still change across scenes, and a familiar tune can reappear with a new rhythm. Run `npm run --silent studio:variety` for the samples.

## Time and cost

| Brief | Passed | Min (s) | Median (s) | Mean (s) | P95 (s) | Max (s) | Mean Wh | Mean GPU USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Romance | 9/9 | 173.5 | 176.5 | 176.5 | 181.5 | 181.5 | 12.53 | 0.003759 |
| High fantasy | 9/9 | 170.4 | 174.5 | 175.1 | 180.5 | 180.5 | 12.55 | 0.003765 |
| Christmas 2026 | 9/9 | 170.4 | 175.5 | 175.0 | 179.0 | 179.0 | 12.47 | 0.003742 |
| Other briefs | 3/3 | 171.4 | 172.0 | 174.5 | 179.9 | 179.9 | 12.44 | 0.003733 |
| **All** | 30/30 | 170.4 | 175.2 | 175.4 | 180.5 | 181.5 | 12.51 | 0.003753 |

Each job had a fresh local text model process, new image renders, generated music, a complete M1 check and a fresh player build. The writer rejected eight drafts across 30 attempts. Retry time and electricity count toward the disk. Writing and startup took 125.4 seconds on average, illustration 47.5, music through packaging 1.6 and browser overhead 1.0. The illustrated preview became visible at a median of 142.8 seconds. P95 uses nearest rank. Values in the tables are rounded.

Total GPU energy was **375.307 Wh**. At the example rate of $0.30 per kWh the estimate is **$0.1125920 total**, averaging **$0.0037531 per disk**. All model calls ran locally, for **$0 in API charges**. These measurements cover the GPU board during the service job, including any background activity there. They exclude one-time setup, CPU, other host power, hardware and development. The ledger uses the change in the NVIDIA energy counter divided by 3,600,000 to obtain Wh. Multiply by USD per kWh and divide by 1,000 to estimate the bill. Unknown energy stays blank. Set `FLOPPY_USD_PER_KWH` before starting Studio to change the rate for new disks.

The [cost report](../docs/Generation.md#files-and-receipts) can read these jobs with `npm run --silent studio:costs -- --benchmark`. Append `--rate 0.45` to see the same usage at $0.45 per kWh without changing any receipts.

### Every measured attempt

| Seed | Brief | Title | Preview (s) | Service (s) | Playable (s) | Redrafts | GPU Wh | GPU USD | Routes |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 31700 | Romance | Velvet Dunes Twilight | 145.4 | 176.8 | 177.5 | 0 | 12.5444 | 0.0037633 | 6 |
| 31701 | High fantasy | The Antechamber Oath | 137.8 | 169.6 | 170.4 | 0 | 12.2112 | 0.0036634 | 6 |
| 31702 | Christmas 2026 | The Melting Candle | 143.3 | 174.9 | 176.0 | 0 | 12.5291 | 0.0037587 | 6 |
| 31703 | High fantasy | The Hearth Room Oath | 141.8 | 173.5 | 174.5 | 0 | 12.3821 | 0.0037146 | 6 |
| 31704 | Christmas 2026 | The Cracked Ornament | 142.8 | 174.3 | 175.5 | 0 | 12.5089 | 0.0037527 | 6 |
| 31705 | Romance | **The Worst Photo** | 144.8 | 176.4 | 177.5 | 0 | 12.6707 | 0.0038012 | 6 |
| 31706 | Christmas 2026 | **Star at Snowy Steps** | 140.3 | 171.9 | 173.0 | 0 | 12.1355 | 0.0036406 | 6 |
| 31707 | Romance | Velvet Dusk Film | 144.9 | 176.3 | 177.0 | 0 | 12.7225 | 0.0038167 | 6 |
| 31708 | High fantasy | Stone Hall Oath | 142.8 | 174.4 | 175.5 | 0 | 12.6067 | 0.0037820 | 6 |
| 31709 | Romance | Salt Ridge Grimaces | 148.9 | 180.4 | 181.5 | 2 | 12.9167 | 0.0038750 | 6 |
| 31710 | High fantasy | Whisper Peak Oath | 142.9 | 174.3 | 175.0 | 0 | 12.5509 | 0.0037653 | 6 |
| 31711 | Christmas 2026 | The Ornament Alarm | 144.4 | 175.9 | 177.0 | 0 | 12.6324 | 0.0037897 | 6 |
| 31712 | High fantasy | **The Iron Pass Key** | 147.9 | 179.5 | 180.5 | 0 | 12.9212 | 0.0038764 | 6 |
| 31713 | Christmas 2026 | The Blue Ornament | 144.4 | 176.0 | 177.0 | 1 | 12.6785 | 0.0038035 | 6 |
| 31714 | Romance | Neon Nook Flash | 142.9 | 174.3 | 175.5 | 2 | 12.5146 | 0.0037544 | 6 |
| 31800 | Blind date | Salt at Counter Nook | 142.4 | 173.9 | 175.0 | 0 | 12.4197 | 0.0037259 | 6 |
| 31801 | Stolen star | Star at Sky Edge | 146.9 | 178.2 | 179.0 | 0 | 12.8824 | 0.0038647 | 6 |
| 31802 | Holiday in Denmark | Warm Hallway | 137.8 | 169.5 | 170.4 | 0 | 12.1143 | 0.0036343 | 6 |
| 31803 | New Orleans noir | Soot Alley Silence | 139.3 | 170.9 | 172.0 | 0 | 12.1606 | 0.0036482 | 6 |
| 31804 | Underwater rescue | The Hydro Lab Wrench | 147.3 | 179.2 | 179.9 | 0 | 12.9124 | 0.0038737 | 6 |
| 31805 | Museum comedy | Marble Hall Watch | 139.3 | 170.7 | 171.4 | 0 | 12.2538 | 0.0036761 | 6 |
| 31900 | Short · Romance | Rainy Alley | 141.9 | 173.4 | 174.5 | 0 | 12.3111 | 0.0036933 | 6 |
| 31901 | Short · High fantasy | Echo Chamber's Song | 141.3 | 173.0 | 173.9 | 1 | 12.4888 | 0.0037466 | 6 |
| 31902 | Short · Christmas 2026 | Quiet Hearth | 140.3 | 171.6 | 172.4 | 2 | 12.2977 | 0.0036893 | 6 |
| 16674979 | Variation · Romance | The Borrowed Scarf | 143.9 | 175.5 | 176.5 | 0 | 12.5165 | 0.0037550 | 6 |
| 16674980 | Variation · High fantasy | The Smoker's Silence | 141.8 | 173.2 | 174.0 | 0 | 12.4709 | 0.0037413 | 6 |
| 16674981 | Variation · Christmas 2026 | Tea in the Muddy Garden | 146.9 | 178.2 | 179.0 | 0 | 12.8903 | 0.0038671 | 6 |
| 19053980 | Holdout · Romance | The Red Mitten Spin | 140.9 | 172.5 | 173.5 | 0 | 12.1424 | 0.0036427 | 6 |
| 19053981 | Holdout · High fantasy | Chisel at Mist Ridge | 140.8 | 172.5 | 173.4 | 0 | 12.4363 | 0.0037309 | 6 |
| 19053982 | Holdout · Christmas 2026 | Key in Warm Kitchen | 142.4 | 173.8 | 175.0 | 0 | 12.4845 | 0.0037454 | 6 |

### Playback and display

We played all six paths on each measured disk using offline keyboard input in Chromium, Firefox and WebKit. The opening and each ending were checked at 1440 × 900, 1280 × 720, 1024 × 768 and 1920 × 1080. All **2,520** [layout checks](layout.json) found a readable header and a visible, focused prompt. All openings fit with their exits. The start of each final reply, credits and replay instructions fit together. Narrow windows and high zoom still allow paging. These checks are separate from the generation timer.

The [same U03 test](../tests/browser/latency.ts) measured Enter to visible text over 100 warmed commands on each sample in each engine. It waits two animation frames as a conservative estimate. The three generated samples ran from local HTML with the browser offline. Neptune ran in the regular acceptance suite against its production build on the same host. The target is below 100 ms. See [individual samples](playback.json) in milliseconds.

| 95th percentile | Chromium 161 | Firefox 162 | WebKit 27.2 |
| --- | ---: | ---: | ---: |
| The Worst Photo | 29.6 ms | 27 ms | 29 ms |
| The Iron Pass Key | 29.3 ms | 28 ms | 30 ms |
| Star at Snowy Steps | 29.6 ms | 28 ms | 30 ms |
| Echoes of Neptune | 29.1 ms | 29 ms | 32 ms |

## Studio dependency update

We regenerated the three showcase games from their original prompts and seeds on the same RTX 5080 with [the updated dependencies and worker](https://github.com/jonfryd/infinite-floppy/commit/09c6693affd143aa5b22921b5503735ed6952c13). Studio now imports the illustration libraries while the author writes. It waits for the author to release the GPU before loading the illustration models. The weights, prompts, render settings and number of candidates are unchanged.

| Disk and raw result | Seed | Original | Updated | Change | Updated GPU USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| [The Worst Photo](dependency-update/romance.json) | 31705 | 177.5 s | 176.0 s | -1.5 s | $0.0037670 |
| [The Iron Pass Key](dependency-update/fantasy.json) | 31712 | 180.5 s | 184.5 s | +4.0 s | $0.0039099 |
| [Star at Snowy Steps](dependency-update/christmas.json) | 31706 | 173.0 s | 171.0 s | -2.0 s | $0.0036419 |

The mean wait from **Write disk** to the first playable room went from 177.0 to 177.2 seconds. Each row represents one fresh generation on PyTorch 2.14.1 with CUDA 13.0 compared with its original run. Caches and disk I/O can affect individual timings. The estimates cover GPU electricity at $0.30/kWh. There were no API charges. These three checks are separate from the original 30 runs.

All three transcripts and solution proofs matched the originals byte for byte. The story, map, puzzles and music were unchanged. We compared the 45 story scenes side by side. The pixel patterns and animated highlights vary, and the romance control room uses a different rendering. Every scene kept the original dimensions and palette. All six routes per game passed offline in Chromium, Firefox and WebKit, including 252 layout checks.

To repeat the comparison, follow the [Studio setup guide](../docs/Generation.md#install-studio-on-a-new-system) and run the jobs one at a time.

```sh
npm run studio:benchmark -- --genre romance --rounds 1 --seed 31705
npm run studio:benchmark -- --genre fantasy --rounds 1 --seed 31712
npm run studio:benchmark -- --genre christmas --rounds 1 --seed 31706
```

## Reproduction and limits

The [raw results](runs/) were captured on clean commit [6e22b83](https://github.com/jonfryd/infinite-floppy/commit/6e22b83e64a285b854981911f26694d526270f53). Each JSON file includes the exact prompts, seed order, job-level token totals, stage times, SHA-256 of game.json, graph sizes, route lengths and cost breakdown.

- **Machine.** Linux x86-64, 13th Gen Intel(R) Core(TM) i7-13700K, 62.3 GiB system memory, NVIDIA GeForce RTX 5080 with 16 GB VRAM. NVIDIA driver 580.82.07. PyTorch 2.11.0+cu128. Python 3.13.5. Node v24.21.0. Chromium 161.0.8219.4.
- **Models.** Local `Qwen3.6-27B-UD-Q3_K_XL.gguf` with llama.cpp b13514. SDXL Lightning with Pixel Art XL. CLIP ViT-B/32 selects from 60 candidates for 14 illustrated subjects per adventure. [Model sources and hashes](../apps/studio/studio/models.py) are pinned. Models are already installed. File caches can be warm. The title and drive use the shared Infinite Floppy shell. Each attempt runs from a brief and seed, with no cached game, generated prose or scene artwork.
- **Schedule.** Five rounds rotate the three editable starters, 15/15 successful. The [six additional briefs](custom.json) cover different takes on each category, a noir disappearance, an underwater rescue and a museum comedy, 6/6 successful. We also ran [three short prompts](short-prompts.json), [three variations](fresh-prompts.json) and [three premises](holdout.json) that had been new in the [preceding run of 30](development/screen-review/). We fixed the schedule of 18 different briefs and 30 seeds before the final test, starting with those last three to check the revised dialogue and controls. The summary groups all four variations for each requested genre with its five starters. Only noir, rescue and comedy make up Other briefs. The browser only injects the seed into the real UI submission. Publishing uses one GPU at a time. A busy service rejects new work immediately. There is no queue. This is a measurement on one machine. Other prompts, slower storage, GPU contention or different hardware may miss the target. An overrun is stopped and reported as a failure. No partially written game becomes playable.
- **Timing.** New Chromium page for each job. The preview timestamp waits for a decoded first illustration. The service time covers working from the request through the offline build. The playable time includes submission, status polling, opening **Play adventure**, pressing Escape to skip the intro, checking the arrival scene, waiting for fonts and two animation frames. It excludes user thinking time, optional title animation and subsequent browser QA.
- **Verification.** All 180 browser routes used the normal keyboard interface with no external requests. Each disk has nine reachable rooms and three endings, each with a separate variation after a personal disclosure. The shortest verified routes used 33–37 accepted commands across the set. The test replays the certified routes with a separate deduction for the last puzzle taken from the visible transcript. It checks the choices, confirms them and verifies the credits. When two routes share every command before the choice, the browser uses UNDO to return to the decision. Routes with a different prefix start again. The separate offline tests also replay each sample route from a fresh page. A proven path says nothing about whether a first-time player would think of those commands.

Run the schedules after [local setup](../docs/Generation.md). We split them into batches of three for the command runner. Offsets slice the same schedule without changing the order or seeds. To run uninterrupted, omit both `--offset` and `--limit`.

```sh
npm run studio:benchmark -- --cases benchmarks/holdout.json --rounds 1 --seed 19053980
for offset in 0 3 6 9 12
do
  npm run studio:benchmark -- --offset "$offset" --limit 3
done
for offset in 0 3
do
  npm run studio:benchmark -- --cases benchmarks/custom.json --rounds 1 --seed 31800 --offset "$offset" --limit 3
done
npm run studio:benchmark -- --cases benchmarks/short-prompts.json --rounds 1 --seed 31900
npm run studio:benchmark -- --cases benchmarks/fresh-prompts.json --rounds 1 --seed 16674979
```

The timing command and screen check share the [route replay helper](../tools/studio-replay.mjs). The screen check inspects the opening and every ending at each viewport. See the [reproduction commands](../docs/Generation.md#tests-and-measurement) for all three post-run reports.

Exact words and pixels can vary across generation runs. Use the archived disks for repeatable gameplay.

## Development runs

These were separate experiments on earlier commits. They are excluded from the final table. GPU dollar amounts cover only jobs with final energy readings.

| Snapshot | Jobs with measurements | Slowest completed (s) | GPU USD | Observation |
| --- | ---: | ---: | ---: | --- |
| [First full benchmark](baseline.json) | 15 | 163.623 | 0.0473706 | All routes passed. Some premises drifted and the last puzzle had little variety. |
| [First interruption](interrupted.json) | 1 | 159.886 | 0.0033464 | The command exited with signal 15 during the second job, before a final reading. |
| [Second interruption](interrupted-second.json) | 5 | 172.453 | 0.0169497 | Signal 15 during job six. A provisional [receipt](unfinished-receipt.json) preserves that job with unknown totals. |
| [Playability check](preflight.json) | 3 | 172.955 | 0.0104272 | A text-led playthrough of the romance exposed missing names and verb alternatives. |
| [Third interruption](interrupted-third.json) | 1 | 166.452 | 0.0034114 | Another signal 15 during the second job. A second [unfinished receipt](unfinished-third.json) records the missing values. |
| [Seven diagnostic batches](development/) | 21 | 186.988 | 0.0723633 | 126 routes passed. Reading the stories exposed an inventory problem and awkward dialogue. |
| [Dialogue review](development/dialogue/) | 21 | 181.960 | 0.0738745 | 126 routes passed. The optional confidence swapped the speakers’ roles in a romance. |
| [Earlier full set](development/first-release/) | 21 | 182.517 | 0.0787398 | 126 routes passed. The screen check found three cases where the player had to page down to see the credits. |
| [Short prompts](short-first.json) | 3 | 176.953 | 0.0110300 | All three games worked. The fantasy had elves but no orc in the cast. |
| [Fantasy recast](cast-short.json) and [player introduction](cast-star.json) | 2 | 181.556 | 0.0076244 | Both revised games named the two peoples in playable text. |
| [End-command review](development/commands/) | 9 | 180.988 | 0.0336960 | All 54 routes passed. Trying natural phrasings exposed a conflict between final choices and ordinary verbs. |
| [First 27 jobs](development/edition/) | 27 | 187.500 | 0.1013442 | All 162 routes passed. Two witnesses used inconsistent pronouns, two openings gave away an item too early and two adventures had the same score. |
| [First pass on the two witnesses](development/witness/) | 2 | 183.018 | 0.0074609 | The witness used the right name but repeated it three times in one sentence. |
| [Witness edit](witness/) | 2 | 177.519 | 0.0074212 | Only the conflicting lines and the two disk IDs changed. |
| [First 30 games](development/screen-review/) | 30 | 182.052 | 0.1127238 | All 180 browser routes passed. Trying the three new prompts independently exposed missing commands and new facts in the final choices. |

Three interrupted jobs have no completion time, browser result or final cost. The cause of the shell terminations could not be established. The diagnostic and final measurements used independent batches of three with an attached terminal. The full schedules in the interrupted reports show what we planned to run. The results arrays contain only the completed measurements.

During the romance playthrough the text mentioned a film canister, but only **TAKE FILM** worked. The generator now records more of the names and verbs a reader might try. We finished a browser playthrough using **GET CANISTER**, **TAKE POLAROID** and **CLOSE CURTAIN** and added a regression check that these expressions reach the same ending. The shared parser and core still use the same format as Neptune.

Four earlier drafts treated people, an action or a full-size statue as a portable object. The revised writer restricts the objects it can name and checks both pickups before writing the story. We [rechecked all 21 earlier inventories](development/inventory-review.json). The check changed the four unsuitable ones and kept the other 17. A separate dialogue pass compares two readings of a scene for consistency with the story. The two relationship scenarios with fixed choices now explain the consequences of those choices in the confirmation text.

The next [dialogue review](development/dialogue/) caught a problem the solver could not detect. One first date had the player admitting to a move that was actually their date’s news. The writer of this exchange now gets the player’s role and the opening message without seeing the secret. We tried four readings on the stored drafts, with the same M1 proofs. The last pass used a past memory, then returned to it in each ending as a remembered line. For a surprise visitor the personal command appears only after the two characters meet. The spelling of Bjørn in the Denmark test also led to [tests for accented names](../apps/studio/tests/test_writer.py) with and without a Danish keyboard.

We also checked whether requested roles survived a short prompt. The first run of **Echo Cavern's Song** (31901) passed the engine, but reading the story turned up a missing orc. The author now checks for an elf and an orc in separate roles when the brief requests both. It introduces them in the story, including when the player is one of them. A [check of 24 stored casts](cast-audit.json) and two same-seed reruns caught both the missing character and an introduction where the player's identity was unclear.

In one Christmas mystery a suggested command named the person outside before they appeared. In one romance the player's sister talked as if she were going on the date. The last writing changes cover hints, names and the first exchange. A note and two reactions on a first date now share a small detail the player can ask about. We tried these writing changes on stored drafts before generating the full set from scratch. Those partial writing trials fall outside the timed jobs and totals above.

A longer romance ending also exposed a display issue in the earlier full set. At 1440 × 900 the credits were in the transcript but required **Page Down**. We [adjusted the ending typography](https://github.com/jonfryd/infinite-floppy/commit/8684219) and rebuilt those 21 disks. Removing the stylesheet from each pair left identical HTML, including the player script, game, art, fonts and scores. The checks for the final set use the original measured HTML files.

When we tried typing the last choices as dialogue, **TALK PRIVATELY** and **ASK FOR ANOTHER DATE** failed. The solver had typed the exact, awkward **DECIDE** phrasing. Nine games had finished the [next benchmark](development/commands/) by then. We stopped scheduling jobs, saved all nine timings and adjusted the generated grammar. Multiword choices now coexist with shorter verbs wherever doing so leaves those verbs usable. For example, **TAKE FILM** must still pick up the film. We checked 430 combinations of ending forms and personal variants against 24 stored stories. The verifier now checks every ending phrase and the complete schedule was rerun on the revised compiler.

### Follow-up on the two dates

Two dates passed every route even though the witness used inconsistent pronouns in three lines. Using the date’s name everywhere made one sentence repeat “Wren” three times. The editor now matches just the affected lines to the pronouns already used throughout the story. It only requests an edit when several story notes agree. It never infers pronouns from a name or portrait.

We [made that change](https://github.com/jonfryd/infinite-floppy/commit/6f4762d72d9ff67c0800a48722ca8d45045a1590) after the [first 27 jobs](development/edition/). We checked all 27 drafts for the condition and regenerated both affected disks from their prompts with the original seeds. The table below keeps their first timings. These repeat measurements include the extra editing call.

| Disk | Seed | First run (s) | New run (s) | GPU Wh | GPU USD | Routes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Neon Nook Flash](witness/31714.json) | 31714 | 174.956 | 177.519 | 12.3020 | 0.0036906 | 6 |
| [Salt at Counter Nook](witness/31800.json) | 31800 | 174.610 | 176.501 | 12.4353 | 0.0037306 | 6 |

Both reruns passed. Comparing the complete games showed that only the three dialogue rules and the resulting game IDs changed. All artwork, scores, commands and other story data were unchanged. The three showcase disks had no conflicting line.

```sh
npm run studio:benchmark -- --offset 14 --limit 1
npm run studio:benchmark -- --cases benchmarks/custom.json --rounds 1 --seed 31800 --limit 1
```

### What the playthroughs changed

The two earlier sets with 21 and 27 games turned up issues that the route solver couldn't see. In one opening you held a stolen star long before anyone offered it to you. In another the player wore a scarf that the brief had put on a dog. The opening now checks the timing of both pickups. The first 27 games also included one pair with exactly the same four scores. The composer now varies the rhythm and the answer to the four-note insertion motif. We replayed 162 routes with those arrangements before testing them from scratch.

In the [first set of 30](development/screen-review/), the last three prompts were new. We tried to finish each using only text in the offline browser, without consulting the game data, solution or hints. We reached the credits on all three. This was an additional test by the developer, with prior knowledge of the mechanics. It cannot count toward H01.

- **The Red Mitten Spin.** The text called a cloth a rag. A picture of a mitten reserved the shorter name for an emblem. That made `GET RAG` and `TAKE MITTEN` fail. We now accept the printed synonym and prevent the emblem collision before writing the clues. The ending also mentioned a forgery that hadn't been explained.
- **Chisel at Mist Ridge.** The player could present a permit to the gatekeeper too early with no hint about what to do. The response now points to the missing conversation. The final choice about who should get credit for the map introduced an unexpected reward. For mysteries and open-ended briefs the writer now plans the three choices after reading the mandatory exchange and the discovery. It doesn't see the optional confidence.
- **Key in Warm Kitchen.** The game accepted the mother's name but missed `TALK TO MUM`. It needed the full `PRESS PLAY BUTTON` even though `PRESS PLAY` made sense. We added both alternatives and checked for premature references to the visitor.

We recompiled the 30 stored drafts and checked every route in M1, including new wordings on the three additional games. We kept the first [screen check](development/edition-layout-before.json), where nine of 2,520 views needed Page Down for the replay instructions. Those were the three personal endings on the laundrette disk at 1440 × 900 in each of the three browsers. Changing just the vertical padding made another full line fit without reducing type size. We [verified all 2,520 views again](development/screen-review-layout.json) after rebuilding the same games. Stripping the style tag left the HTML byte-for-byte identical for all 30.

In the final run we checked all 180 routes again. We also replayed the shorter commands above against the three new packages and confirmed they reached the same states as the full names. The seven stories with revised decision planning produced different drafts. The other 23, including the three sample games, retained the same story and artwork. On the revised valley disk the decision is now about giving credit for the map. Some open prompts still need human editing. One laundrette ending describes the date folding socks with the player's fingers, an awkward way to convey intimacy.

## Human evaluation

The measurements establish time, cost and mechanical reachability. They cannot establish that a new disk is as enjoyable as *Echoes of Neptune*. The three examples are generated within one story structure and can repeat a style of puzzle. Some lines sound formal, props can change names, and a character’s appearance can vary from scene to scene. Review how much the brief survives in each story, especially the warmth or humour of the dialogue, consistency of the cast, legibility of clues, and what each ending asks the player to give up.

Use the [playtest protocol](../docs/QA.md#h01--five-independent-first-sessions) with five first-time players and no walkthrough. Give each the [player sheet](../docs/StudioPlaytesting.md). Keep cohorts for different disks separate. **H01 is pending.** Record active time, hints, misunderstood commands and the moment each player understood the final trade-off. The targets are a 20–30 minute median, at least four independent completions and no unrecoverable stalls. Manual Safari testing on macOS remains open. Browser automation uses Playwright WebKit.
