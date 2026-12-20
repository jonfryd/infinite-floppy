# Four new Studio briefs

These [four requests](prompts.json) were fixed before generation. The labels only identify rows in a benchmark. The writer receives the text in the prompt box. None of the four requests is a Studio preset.

## Baseline

[5a77233](https://github.com/jonfryd/infinite-floppy/commit/5a7723330b56ad85458ba857c7dbbc71c66a4735) is the original generator. All 12 attempts produced playable disks. The table shows the time from pressing **Write disk** to the first painted room with keyboard focus, including loading both models. Electricity is an estimate based on one RTX 5080's energy counter at $0.30 per kWh. It excludes the rest of the machine. No hosted API was used.

| Brief | Seeds | Median | Slowest | Mean GPU cost |
| --- | --- | ---: | ---: | ---: |
| Arctic submarine | 42100, 42107, 42110 | 163.4 s | 177.5 s | $0.003638 |
| Fraud trial | 42101, 42104, 42111 | 170.9 s | 173.9 s | $0.003781 |
| Greenland expedition | 42102, 42105, 42108 | 169.4 s | 172.9 s | $0.003776 |
| Alpine sleeper | 42103, 42106, 42109 | 164.9 s | 175.5 s | $0.003725 |
| All 12 |  | **168.7 s** | **177.5 s** | **$0.003730** |

The [receipts](before/results.json) include every attempt and all 72 timed-batch playthroughs. Playback starts after the timer stops. The [route comparison](before/compare.json) also includes *Echoes of Neptune*. The [variation report](before/variety.json) found three maps, four two-step puzzles and 180 distinct non-shell scenes. Six games used the same two-step puzzle. The [offline report](before/layouts.json) covers all six routes in Chromium, Firefox and WebKit. It checks arrival and the six endings at four desktop sizes, giving 1,008 layout checks.

The control used driver 580.196.07. Before the driver upgrade, the [same 12 games on 580.82.07](previous-driver.json) had a median of 169.4 seconds. The game data matched byte for byte for every seed, including all player-facing text. Only the new driver measurements count toward the comparison.

## Starter prompts

The [three existing examples](original-starters/results.json) were also generated on the same driver using the original code and seeds 31700–31702. All three passed. They took 166.9, 173.5 and 170.4 seconds in the order shown in Studio. These are separate from the four new briefs.

## Reading the stories

The graph proof can tell us that a person can finish a game. It cannot tell us whether the player understands what is happening. For each disk, read the opening, interviews, physical discovery and last document in order. Then compare what the three commands promise with their consequences. Can you describe what you learned, how the characters knew it and why it changes what you can do? Could you make the choice without reading the author's private plan? Do all three outcomes respect the same facts?

<details>
<summary>Baseline observations and examples (spoilers)</summary>

Read the game text for the [four new requests](before/stories.txt) or the [original examples](original-starters/stories.txt). The report shows a solved route, then only the new passages from the other five routes.

- In the submarine story, do we know what happens to both people aft and what the ice means for surfacing? In 42100 the captain jettisoned the crew, then they were alive aboard the submarine. In 42107 they were declared dead before any rescue choice.
- In the courtroom, whose signature is in dispute, and what made the witness change their account? In 42111 the signature became the lawyer's own. In 42104 opposing counsel paid the client to forge it. The original witness question went unanswered.
- On the expedition, can players connect the traces of previous visitors and their remaining supplies to a decision about travelling on? In 42102 the conflict became burning provisions for heat. In 42105 every option dealt with blame for a deception.
- On the sleeper, can a reader explain the death, the lock and the culprit before making a decision? In 42103 the explanation depended on an unspecified trick involving a vent. In 42109 the clues pointed to a document being withheld and never explained the murder.

These are readings of the generated text. No first-time player study is implied.

</details>

## Repeat the comparison

Follow the [Studio setup](../../docs/Generation.md). Use the same software, browser, weights, single GPU and price for each revision. Keep a copy of the prompts outside the checkout when testing the older commit. The benchmark rotates the starting case each round. It writes to a new local library and reports its path on the first line. Keep unsuccessful attempts too.

```sh
export CUDA_VISIBLE_DEVICES=0
npm run --silent studio:benchmark -- --cases benchmarks/premises/prompts.json --seed 42100 --rounds 3

# Set RUN to the directory printed by the benchmark.
npm run --silent studio:compare -- "$RUN"
npm run --silent studio:compare -- --stories "$RUN" > stories.txt
npm run --silent studio:variety -- "$RUN"
npm run --silent studio:layouts -- "$RUN"
npm run --silent studio:costs -- --benchmark "$RUN"
```

Open `disks/<id>/play.html` without a server to try a disk. The first solved path is in `transcript.txt`, and all six command lists are in `proof.json`. A fixed seed controls the schedule and sampling. Model output can still vary. Three runs per prompt give a small paired comparison. They cannot establish a maximum wait for every prompt.
