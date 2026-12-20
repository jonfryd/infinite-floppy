# Studio beyond the starter prompts

Studio uses the same planning and writing steps for every request. The three starter prompts live in the [interface](../../apps/studio/studio/examples.py). The writer receives just the player's words. See [how Studio makes a disk](../../docs/Generation.md#what-gets-written).

## Same prompts, same machine

The [four briefs](prompts.json) were fixed before generation. The original generator [`5a77233`](https://github.com/jonfryd/infinite-floppy/commit/5a7723330b56ad85458ba857c7dbbc71c66a4735) and the revised generator `bec7dbb` each produced 12 disks. Both runs used the same RTX 5080, driver 580.196.07, model weights, llama.cpp build, Chromium version and rotating seed schedule. Every attempt included loading the models. The timer runs from clicking **Write disk** to the first painted room with keyboard focus. Playback starts afterwards.

**Both versions completed 12 of 12 attempts.** Every disk had nine reachable rooms, three endings and six playable variants including the optional conversation. All 72 routes passed on each revision. The median wait was unchanged to the nearest tenth of a second. The submarine median rose by about ten seconds. Three observations per brief are too few to establish a trend.

| Brief | Seeds | Original median | Revised median | Original maximum | Revised maximum | Revised mean GPU cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Arctic submarine | 42100, 42107, 42110 | 163.4 s | 173.9 s | 177.5 s | 175.0 s | $0.003857 |
| Fraud trial | 42101, 42104, 42111 | 170.9 s | 167.4 s | 173.9 s | 167.9 s | $0.003691 |
| Greenland expedition | 42102, 42105, 42108 | 169.4 s | 171.0 s | 172.9 s | 171.4 s | $0.003793 |
| Alpine sleeper | 42103, 42106, 42109 | 164.9 s | 164.9 s | 175.5 s | 165.9 s | $0.003649 |
| **All 12** | | **168.7 s** | **168.7 s** | **177.5 s** | **175.0 s** | **$0.003747** |

At $0.30 per kWh, mean estimated electricity for the GPU went from $0.003730 to $0.003747 per disk. The counter recorded 149.20 Wh and 149.89 Wh for the two batches. These figures exclude the rest of the machine, installation and downloads. Hosted API spend was $0. The original writer retried three text calls and the revised writer retried two. Those retries are included in time and cost.

The [same 12 games generated on 580.82.07](previous-driver.json) had a median of 169.4 seconds. All 12 game data files matched the new-driver control byte for byte, including the player text. Only measurements on 580.196.07 enter the comparison.

Both versions used three map layouts, required 33–37 commands and included 20–21 actions other than movement on a solved route. The revised set used seven pairs of physical actions, up from four. The most common pair appeared on three disks, down from six. The conversations still often follow the same pattern. Counting each distinct passage once per route, the revised games contained 729–886 words, compared with 764–938 before and 957–1,021 in *Echoes of Neptune*.

## Additional games

After the matched run, Studio made four more disks from the same briefs with seeds 51700–51703, then four with seeds 61700–61703 that had never been tried during development. Their medians were 171.7 and 177.2 seconds. That gives **20 of 20 playable games** across the four briefs, with a median of **171.0 seconds** and a maximum of **189.0 seconds**. The slowest run included two rewrites and a check of who performed an action in two accounts. The prompts were familiar, so the new seeds test variation within each request.

Each brief now has five runs on the revised generator. The suggested first games were chosen after reading the transcripts. The figures include every attempt.

| Brief | Median | Slowest | Mean GPU electricity | Suggested first game |
| --- | ---: | ---: | ---: | --- |
| Arctic submarine | 171.4 s | 175.0 s | $0.003814 | *The Red Tag* (61700) |
| Fraud trial | 167.9 s | 183.5 s | $0.003802 | *The Cracked Lens* (42111) |
| Greenland expedition | 171.0 s | 180.0 s | $0.003843 | *The Notched Blade* (42105) |
| Alpine sleeper | 165.9 s | 189.0 s | $0.003802 | *Alpine Locked Door* (42103) |

The three original Studio prompts ran separately on both revisions with seeds 31700–31702. The median for those prompts went from 170.4 to 173.4 seconds. The revised date, fantasy and Christmas games took 174.0, 167.9 and 173.4 seconds respectively. The three historical showcase games are unchanged.

**Across all 23 revised games** the timer ranged from 161.9 to 189.0 seconds. The GPU used 292.51 Wh in total, an estimated $0.00382 per game at the same price. Every HTML file was under 800,000 bytes. The [combined check](variety.json) found 345 distinct scene images outside the shared disk screens and 23 distinct soundtracks. Pixel differences alone cannot establish artistic quality. The benchmark also replayed all 138 routes successfully after the timer stopped. The separate offline tests played them in Chromium, Firefox and WebKit. Each browser checked arrival and the six ending variants at four desktop sizes, giving 414 offline playthroughs and 1,932 layout checks.

## Reading the stories

The reports show one solved route and the new passages from the other five routes. They include commands and replies, with no private notes from the writer. For each story, check the opening problem against the ending. How does each character know what they tell you? Does the physical discovery fit their account? Could you anticipate the consequences of the three commands from what you learned?

<details>
<summary>Receipts, playthroughs and measurements (spoilers)</summary>

| Batch | Attempts | Commands and text | Route lengths | Art, music and mechanics | Offline browsers |
| --- | --- | --- | --- | --- | --- |
| Original, four briefs | [Receipts](before/results.json) | [Read](before/stories.txt) | [Compare](before/compare.json) | [Variety](before/variety.json) | [Layouts](before/layouts.json) |
| Revised, four briefs | [Receipts](after/results.json) | [Read](after/stories.txt) | [Compare](after/compare.json) | [Variety](after/variety.json) | [Layouts](after/layouts.json) |
| Additional round | [Receipts](repeat/results.json) | [Read](repeat/stories.txt) | [Compare](repeat/compare.json) | [Variety](repeat/variety.json) | [Layouts](repeat/layouts.json) |
| New seeds | [Receipts](fresh/results.json) | [Read](fresh/stories.txt) | [Compare](fresh/compare.json) | [Variety](fresh/variety.json) | [Layouts](fresh/layouts.json) |
| Original examples | [Receipts](original-starters/results.json) | [Read](original-starters/stories.txt) | [Compare](original-starters/compare.json) | [Variety](original-starters/variety.json) | [Layouts](original-starters/layouts.json) |
| Revised examples | [Receipts](starters/results.json) | [Read](starters/stories.txt) | [Compare](starters/compare.json) | [Variety](starters/variety.json) | [Layouts](starters/layouts.json) |

</details>

<details>
<summary>What changed in play (spoilers)</summary>

- In the original **submarine** game 42100 the captain jettisoned the crew, then they were alive aboard. In 42107 they were declared dead before any rescue choice. In the revised 42100 the engineer can free them first, crank the ballast override or steer for open water with the crew still aft. In 42110 the damaged hinges, available clearance and broken breaker all matter. The three approaches have similar consequences. Some engineering is dubious, particularly melting thick ice with battery power in 42107.
- In the **trial**, the original 42111 turned the signature into the lawyer's own. In 42104 opposing counsel paid the client to forge it. Neither answered the witness question. The new accounts give reasons for the change. In 42104 Elena signed an earlier draft before someone changed the terms. A torn page and a filing record support her account. In 42111 Amara noticed smudged ink under magnification. You can confront the witness, request analysis or negotiate a plea. The model still overstates what a smudge or a cracked pen cap can prove, and the court can act implausibly fast.
- The original **Viking expedition** in 42102 turned into burning provisions for heat. In 42105 every option dealt with assigning blame. Now the cache of dried fish and cheese in 42102 gives a reason to wait. In 42105 a carved marker, an old map and the previous crew's log suggest a way inland. The player can set off, retreat or send scouts. In 42108 the log supports the inland route more directly than the reason given for waiting.
- On the **sleeper**, the original 42103 relied on an unspecified trick involving a vent. The original 42109 never explained the murder. In all three revised games the player learns who used a master key to lock the door from outside. In 42103 the passenger points to the conductor, but the register puts the key in the passenger's own hands. Two endings describe a sealed compartment after the player unlatched it. In 42106 the roster places the attendant at the scene. The link to the poison is less certain. The solution tends to come from a character explaining it and all three mysteries use a similar method.
- The **additional round** included a convincing reason to trust the sonar operator in 51700. She had surveyed the area before the collision. Forcing a way through 18 metres of ice strains belief. In 51701 a tremor is treated as conclusive evidence, and one choice reveals a missing clause too late. In 51702 the settlement's stores give the crew a reason to trade. In 51703 the same key stays with the same person in the accounts and log. The motive for murder is an unusually strong preference for a quiet berth.
- Among the **new seeds**, 61700 uses earlier drills to explain how the captain knows where to find the manual crank. One choice frees the trapped crew by lighting the corridor. Two other choices change pressure or buoyancy. In 61701 the witness recognizes an earlier draft. Both accounts agree on who held the pen and whose hand moved. The evidence about ink viscosity has little bearing on what follows. In 61702 axe cuts point to provisions, but one ending rations meat after finding empty meat skins. In 61703 the conductor's accusation can be read as a lie once you learn who had the key. All three choices lead to a confession. The motive only appears at the end.
- Among the **Studio examples**, the date in 31700 reveals the job overseas, then leaves you free to arrange another evening, say goodbye or try long distance. The job survives all three outcomes. The story skips the suggested kiss, and the photographer seems to mix up two envelopes. In 31701 a shelter rule links carved grooves to breaths. You can house the groups together or separately. In 31702 the visitor's identity stays out of the opening, but he comes to retrieve a star he was seen carrying. The account of who chipped it is also muddled.

These are readings of the generated text, including the alternatives. First-time players still need to judge whether they can follow the clues without a solution, anticipate the stakes of each decision and find the outcomes satisfying. A graph proof cannot answer those questions.

</details>

<details>
<summary>Development runs and why we repeated the comparison (spoilers)</summary>

The same set of twelve ran on four intermediate builds. These measurements stay separate from the comparison.

- [`b4dfede`](candidate.json) had a second account of a discovery that changed the culprit in 42106. In 42100 a character tried to hand over a wrench before the player had received it.
- [`9d11d08`](intermediate.json) kept the physical discovery intact. Another pass over a picture clue still had the conductor claim to have locked the door himself. A process interruption during the first illustration left no completed timing. The whole batch was restarted on the same commit.
- [`6c9be45`](review.json) kept the original picture explanation. A stone slab could still be unrolled in 42108 and a rescue could finish without saying what happened to the people still trapped. The next revision pairs verbs with parts they can move and asks what happens to the people involved.
- [`6b5db7d`](pre-after.json) improved both scenes. The [extra round](pre-fresh.json) had the player find a second version of a key they already held. In the [starter prompts](pre-starters.json), the date was effectively agreed before the player could choose. Studio now checks for changed descriptions of a carried prop, checks who handled it when two accounts might disagree, and asks the writer to keep decisions open after revealing news.

The figures cover complete benchmark batches. Short writing experiments, driver diagnostics and the interrupted job are excluded. The cost per disk is for generating that disk.

</details>

## Repeat the comparison

Follow the [Studio setup](../../docs/Generation.md). Use the same software, browser, weights, single GPU and price for each revision. Keep a copy of the prompts outside the checkout when testing the older commit. For the original generator, replay only the paired comparison and starter examples. The benchmark rotates the starting case each round. It writes to a new local library and reports its path on the first line. Keep unsuccessful attempts too.

```sh
export CUDA_VISIBLE_DEVICES=0
cases=benchmarks/premises/prompts.json
npm run --silent studio:benchmark -- --cases "$cases" --seed 42100 --rounds 3
npm run --silent studio:benchmark -- --seed 31700 --rounds 1
npm run --silent studio:benchmark -- --cases "$cases" --seed 51700 --rounds 1
npm run --silent studio:benchmark -- --cases "$cases" --seed 61700 --rounds 1

# Set RUN to the directory printed by the benchmark.
npm run --silent studio:compare -- "$RUN"
npm run --silent studio:compare -- --stories "$RUN" > stories.txt
npm run --silent studio:variety -- "$RUN"
npm run --silent studio:layouts -- "$RUN"
npm run --silent studio:costs -- --benchmark "$RUN"
```

Open `disks/<id>/play.html` without a server to try a disk. The first solved path is in `transcript.txt`, and all six command lists are in `proof.json`. A fixed seed controls the schedule and sampling. Model output can still vary. Three runs per prompt give a small paired comparison. They cannot establish a maximum wait for every prompt.
