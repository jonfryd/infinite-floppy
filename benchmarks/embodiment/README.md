# Playing as a fish or an alien

Studio generated **18 of 18 adventures** from ten [fish and alien briefs](#the-games). All 108 routes reached their intended ending. Median time to the first playable room was **178.2 seconds** on one RTX 5080. The slowest took 185.0 seconds. Estimated GPU electricity averaged $0.003957 per adventure at $0.30 per kWh.

Fifteen games use sensory clues and three involve tools. Some protagonists speak and some signal. These choices depend on what each character can do and the evidence available in the setting. The generator has no list of species.

For a first playtest, try *The Low Thrum* (73103) and *The Rising Glow* (81401). In the first, you learn when to swim past an anemone. In the second, you communicate with flashes of light. For a very different body in a built environment, try *Shattered Lens* (92141).

## Same prompts and seeds

We ran the same [two prompts](prompts.json) with seeds 73100–73105 on the [original](before/results.json) (4f095d7) and [revised](after/results.json) (5717215) generators. Each build finished six disks and passed all 36 browser routes.

| Protagonist | Disks per build | Median before | Median after | Slowest after | Mean GPU cost after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reef fish | 3 | 172.0 s | 179.0 s | 181.0 s | $0.003973 |
| Drifting alien | 3 | 171.9 s | 177.5 s | 180.0 s | $0.003957 |
| Combined | 6 | 171.9 s | 178.3 s | 181.0 s | $0.003965 |

The median rose by 6.3 seconds (3.7%) across these six cases. Studio spends extra time interpreting the protagonist and describing its form to the illustrator. GPU electricity averaged $0.003965 per disk, up from $0.003822. These estimates exclude the rest of the system, hardware purchases and initial setup. There were no API fees.

Both versions took 33–36 commands, including 20–21 actions beyond movement. Word counts on solved paths went from 802–893 to 789–934. Similar lengths tell us little about the quality of the puzzles. We also read the stories and inspected the illustrations.

## The games

The [six matched games](after/results.json) and [four more seeds](repeat/results.json) use a small reef fish and a limbless alien living in the clouds. For two [additional games](additional/results.json) we asked for a salmon returning to its birth stream by smell and a four-armed alien botanist who can speak and use tools. See the [additional prompts](additional.json).

We next tried four one-line prompts. The [first two](short.json) took us to a garden pond and a railway station in Aarhus. The [last two](unseen.json) asked for a fish in a sunken village and an alien made of living fog. All four left Studio to infer what each body can do. We found problems in [both rounds](#development-runs) and revised the generator. These are the final results for the [first pair](short/results.json) and [last pair](unseen/results.json).

After freezing the generator we wrote [two more briefs](holdout.json) to test whether speech and tool use can vary independently. [Both games](holdout/results.json) worked on the first attempt. The carp speaks with a pike and relies on its lateral line to find a pressure drop. The engineer can use tools, read records and communicate by changing colour.

| Seed | Title | Time to play | GPU energy | Estimated GPU cost | Text retries | Last puzzle |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 73100 | Silver Scales Flash | 177.5 s | 13.10 Wh | $0.003929 | 0 | echoes |
| 73101 | Violet Pulse | 180.0 s | 13.31 Wh | $0.003993 | 0 | patterns |
| 73102 | Violet Shimmer | 177.5 s | 13.13 Wh | $0.003939 | 0 | patterns |
| 73103 | The Low Thrum | 179.0 s | 13.25 Wh | $0.003974 | 0 | echoes |
| 73104 | The Blocked Current | 181.0 s | 13.39 Wh | $0.004016 | 0 | patterns |
| 73105 | Violet Pulse | 177.5 s | 13.13 Wh | $0.003938 | 0 | patterns |
| 81400 | Stagnant Weight | 175.0 s | 12.94 Wh | $0.003881 | 0 | echoes |
| 81401 | The Rising Glow | 178.0 s | 13.09 Wh | $0.003928 | 0 | patterns |
| 81402 | The Rising Heat | 183.0 s | 13.58 Wh | $0.004075 | 1 | patterns |
| 81403 | The Heavy Weight | 179.5 s | 13.28 Wh | $0.003985 | 0 | patterns |
| 74900 | Silver Scented Path | 178.5 s | 13.17 Wh | $0.003952 | 1 | echoes |
| 74901 | The Cracked Lens | 171.0 s | 12.66 Wh | $0.003799 | 0 | combination |
| 63800 | The Stolen Moon | 181.5 s | 13.46 Wh | $0.004037 | 0 | echoes |
| 63801 | The Yellow Slip | 182.5 s | 13.38 Wh | $0.004015 | 2 | combination |
| 92140 | The Bronze Pulse | 185.0 s | 13.50 Wh | $0.004049 | 2 | patterns |
| 92141 | Shattered Lens | 178.0 s | 13.19 Wh | $0.003956 | 0 | echoes |
| 93420 | The Silent Eddy | 175.0 s | 12.68 Wh | $0.003803 | 0 | echoes |
| 93421 | Shade Override | 177.5 s | 13.21 Wh | $0.003964 | 0 | clock |

Each game has nine rooms and three endings. Sharing a confidence with a character changes the last lines of each ending. Solved routes used 33–37 commands and 20–21 actions other than movement. Story text on these paths ran to 778–934 words. The largest standalone HTML file was 877,236 bytes.

## What went wrong before

All six [control games](before/stories.txt) were solvable. In one, a little reef fish had to uncover a lens, focus an eyepiece and read a decree. A creature that drifts through gas and has no limbs needed to loosen a screw and remove a cover. The verifier could prove a route through those actions. It couldn't tell us whether the protagonist had the body to perform them.

Studio now asks the author to describe how the protagonist moves, senses things, communicates and affects this particular environment. The compiler chooses puzzles based on those capabilities and the kind of evidence available. A protagonist who cannot carry and manipulate objects, or who has no written records to work with, can instead remember a sensory clue, describe it to someone else and compare it with a later observation. The [four-armed visitor](additional.json) tests the other direction. An unusual body can still use tools and read a record.

## Reading the results

The most convincing moments connected a sense to a puzzle. A salmon tastes the mineral trace of its home stream. Living fog senses a pressure change at a broken window. Characters sometimes communicate through patterns and gestures. Their lines appear in English, so the player can solve the game with the sound off.

The framework still needs two characters who can exchange information. Most solutions follow a similar rhythm even when the verbs change. A short prompt can yield a very human-looking alien. The pictures sometimes drift away from the character description. Some endings are variations on one outcome, and two games share a title. The seeds distinguish them.

A first-time player still needs to judge whether the clues feel fair, the choices make sense and the protagonist feels like the one they asked for.

<details>
<summary>Story notes and transcripts for all 18 games (spoilers)</summary>

Read the [matched games](after/stories.txt), [four more seeds](repeat/stories.txt), [salmon and botanist](additional/stories.txt), [pond and train](short/stories.txt), [village and lighthouse](unseen/stories.txt) or [carp and engineer](holdout/stories.txt).

- *Silver Scales Flash* (73100) makes the blocked inlet matter. You can show the school a gap, teach it to find food in silt or show it how to read an eddy. The scene mentions the gap before you can choose it. The game takes some liberties with how well a fish can live on silt.
- In *Violet Pulse* (73101), Rook answers your flashes with vibrations. You can sink beneath a cloud veil to read a light, and share a story about a red flash mistaken for anger. In one ending the survivors settle in the depths. In another, they join your migration. The opening gives away the sender before you ask about the signal.
- In *Violet Shimmer* (73102), Luma replies to violet flashes with a red rhythm. You slip through a ridge by adjusting your buoyancy, then feel heat from a hidden shard. The distress call gets a clear explanation. The endings feel close together because they all bring the colony up out of danger.
- In *The Low Thrum* (73103) you learn when to slip past an anemone, compare a vibration with a shrimp’s clicks and feel for a blockage with your lateral line. The decision offers three feeding grounds, each with a reason to go there. The phrase about tapping a lateral line sounds odd.
- In *The Blocked Current* (73104), the early hint now suggests threading the kelp yourself. You remember a frond you examined elsewhere. The previous draft suggested using the frond to clear the way. Finn describes the same obstruction you detect later. The reason given for the third ending is a little vague.
- The other *Violet Pulse* (73105) starts in the High Drift. A reply in warm orange establishes contact with Nyx. You can show the missing colony how to stay below or help it rise. Two different signals both lead to an ascent. Use the seed to tell disks with the same title apart.
- In *Silver Scented Path* (74900), you swim past tangled roots and taste a mineral trace. The same scent identifies the spawning ground. Unlike the earlier draft, the protagonist reaches a personal decision and the two witnesses leave. The menu phrases, especially “Angle shield gravel”, are terse. The reasons underneath help.
- In *The Cracked Lens* (74901), chitinous fingers let the visiting botanist remove an access badge from a clip. The investigator can speak to humans, read the log and operate a lock. We learn who planted the bulb, the purpose of the experiment and why it bloomed on departure day. The last choice about sealing the ledger introduces a wax stamp with little warning.
- In *Stagnant Weight* (81400), you feel the blockage from a new vantage point. An earlier version introduced a turtle to move a boulder at the last minute. Now the blockage stays put. Iris and Cleo, whom you’ve already met, help you find fresh feeding grounds or teach the school to detect hidden currents.
- In *The Rising Glow* (81401), you flash violet and Jor taps a shell twice. The same exchange helps guide the colony to an updraft. The three futures let the colony rise with a guide, live below or learn to navigate the winds. How a limbless life form holds on to rock is left to the imagination.
- In *The Rising Heat* (81402), Caelum sends heat when you first meet. The rescue uses that ability again. The reference to a solid form in the account of the sinking is harder to place. Studio rewrote an instruction once during this run.
- In *The Heavy Weight* (81403), you feel the current drop behind the kelp. Nudging loose sediment is credible at the character’s scale and the boulder stays where it is. Calling the pressure change a vacuum is a stretch. Several fish stories make the same joke about chasing bubbles.
- In *The Stolen Moon* (63800) a water beetle copies the arc of your tail with his antennae. You angle your body between reeds and use a repeated vibration to find a mark in the mud. The story works best as a fable. It leaves you to connect a turtle’s shiny basking disc with the missing moon reflection. The kelp in a garden pond and a nymph feeling something in her bones are odd.
- In *The Yellow Slip* (63801) the alien visiting Aarhus looks human and can read, speak and carry things. The first draft had Elias give you the spaceship key you were still trying to find. Now you take his receipt, check its claim number with a witness and choose how to recover the key. The alternatives have clear consequences. The notice, the depot records and the wording of the morning ending still leave the timing of the transfer unclear.
- In *The Bronze Pulse* (92140), you detect a tremor in the flooded village through your lateral line. The bell, fresh scratches and an account of a turtle marking a migration route fit together. Communicating with the orca through a nudge and soft clicks feels right. The orca now describes the vibration without borrowing the fish’s scales. Water dripping from an underwater bell in one ending still sounds odd.
- In *Shattered Lens* (92141) the visitor is living fog. Condensing into a spiral on the glass to signal to the keeper is a lovely moment. The player seeps through tiny gaps without moving the bolts, senses a cold draft near the broken lens and can teach the keepers a new warning signal. The lighthouse stays dark and the detail about reading sea temperature from the air is a stretch.
- In *The Silent Eddy* (93420), Loric explains what happened to the minnows. As a talking carp, you can speak to him and still have to navigate by sensing a pressure drop through your lateral line. The three ways to help the school all use the warm current you find. Loric somehow nudges a cold shiver with his snout, and some pictures show the surface of the lake from above.
- In *Shade Override* (93421), you scuttle between the greenhouse and the controls, grip a badge with your pincers and question the crew with flashes of colour. You find out who overrode the schedule and why. The clock points to the log at four, but the entry records an action at 14:00. The distinction between an index and an event time could be clearer. All three courses of action save the seedlings.

</details>

## Regression checks

The [three original prompts](original-starters/results.json) ran again with [the updated Studio](starters/results.json), using the same seeds 31700–31702. Median time changed from 175.4 to 179.6 seconds (+4.1 s).
The three game data files (including the music), all 57 PNGs, the proof files and the three solution transcripts matched byte for byte. The offline HTML includes the updated player, so its bytes differ.

Across the 18 new adventures and three starter games we ran 126 browser routes when writing the disks. We repeated all six routes offline in Chromium, Firefox and WebKit for 378 more playthroughs and 1,764 layout checks. We measured 6,300 keyboard responses. The slowest per-disk, per-browser 95th percentile was 32.0 ms against a 100 ms budget.

In 63 additional playthroughs, one per game and browser, a script used the Field Guide, EXITS and the three levels of HINT. It explored all nine rooms and reached an ending each time without reading a proof or game data. This checks that the game gives enough directions to a player who asks for help.

We checked six versions of the Field Guide at widths from 320 to 1,280 pixels. All three browsers showed the movement and conversation commands for that character, hid irrelevant inventory controls and preserved an unfinished command when the guide closed.

We also exported saves from Chromium before the final puzzle. Firefox and WebKit each restored all 18 games and finished two different endings using UNDO. The same check restored old saves on the three regenerated starter games. One disk rejected a save from a different game with the same title.

The 315 story images all had distinct pixel data. All 21 complete soundtracks were different. There were 19 distinct opening motifs. The most common map appeared on 14 disks, with the other two on five and two disks.

See the [combined comparison of art, music, layouts and mechanics](variety.json) and the offline reports for the [matched games](after/layouts.json), [additional seeds](repeat/layouts.json), [salmon and botanist](additional/layouts.json), [pond and train](short/layouts.json), [village and lighthouse](unseen/layouts.json), [carp and engineer](holdout/layouts.json) and [three starters](starters/layouts.json).

## How to repeat the comparison

Use the [local Studio setup](../../docs/Generation.md). We ran one game at a time on a single RTX 5080 with driver 580.196.07. Every run loaded the same models. The timer starts with **Write disk** and stops when the opening room has painted and the command line has focus. It includes the generation checks, packaging and local model loading. It excludes initial installation and the subsequent six playthroughs. The rotating order gave each [matched prompt](prompts.json) the same three seeds before and after the change. We used eight briefs to refine Studio and ran two new ones once each after freezing the generator. This small sample does not predict the success rate for other prompts.

```bash
npm run studio:benchmark -- --cases benchmarks/embodiment/prompts.json --rounds 3 --seed 73100
npm run studio:benchmark -- --cases benchmarks/embodiment/prompts.json --rounds 2 --seed 81400
npm run studio:benchmark -- --cases benchmarks/embodiment/additional.json --rounds 1 --seed 74900
npm run studio:benchmark -- --rounds 1 --seed 31700
npm run studio:benchmark -- --cases benchmarks/embodiment/short.json --rounds 1 --seed 63800
npm run studio:benchmark -- --cases benchmarks/embodiment/unseen.json --rounds 1 --seed 92140
npm run studio:benchmark -- --cases benchmarks/embodiment/holdout.json --rounds 1 --seed 93420
```

We ran the revised schedules one disk per process using `--offset 0 --limit 1`, then offsets 1, 2 and so on. This kept an interruption to one disk. We combined complete slices in schedule order after checking the inputs, revision and host. The `slices` field records their start times and offsets. The commands above run the same schedules straight through.

Set `RUN` to a directory printed by a benchmark. Inspect the finished disks from that run with these commands.

```bash
npm run --silent studio:compare -- "$RUN"
npm run --silent studio:compare -- --stories "$RUN"
npm run --silent studio:variety -- "$RUN"
npm run --silent studio:layouts -- --hints --latency "$RUN"
```

For the combined art and music check, pass all seven revised run directories together to `studio:variety`.

Each `results.json` holds the exact prompts, revision, timings, retries and electricity estimate for every attempt. Each `stories.txt` shows the passages the player saw on the common path and the changes on other routes. It includes spoilers. The browser test solves the final deduction from text in the running game. It plays all three endings both with and without the optional confidence. The offline checks cover Chromium, Firefox and WebKit at four desktop sizes on arrival and after each ending.

The optional latency check warms up the opening area, then measures 100 keyboard commands on each disk in each browser. It records time from Enter through two animation frames after the response. This gives a conservative upper bound for text reaching the display. The latency runs were separate from generation.

## Development runs

<details>
<summary>Fourteen earlier rounds, including interrupted runs and rejected drafts</summary>

These were separate measurements taken while changing the generator. The paired comparison above uses only the clean builds shown there. An attempt counts as playable when Studio publishes the game and all six browser routes succeed. A mechanically successful game can still tell a poor story.

| Run | Playable | What we learned |
| --- | ---: | --- |
| [1](development/pass-1.json) | 0/2 | A verb came back with its target attached. The artist also needed the palette before drawing the cast. |
| [2](development/pass-2.json) | 2/2 | A small protagonist could still move a heavy obstruction. A visual comparison turned into a manufactured object. |
| [3](development/pass-3.json) | 1/2 | The writer used the same noun twice in one location. The obstacle and the thing under investigation need separate names. |
| [4](development/pass-4.json) | 2/2 | A new form of life could now take part in the first encounter. The artist still struggled to show a creature inside an atmosphere. |
| [5](development/pass-5.json) | 6/6 | Two locations sometimes repeated a sentence. Three different actions could lead to essentially the same rescue. |
| [6](development/pass-6.json) | 6/6 | An experiment sometimes changed the very thing the player wanted to observe. Moving to a better vantage point was more believable. |
| [7](development/pass-7.json) | 6/6 | One early observation narrated a crossing that had yet to happen. A stranger claimed the protagonist’s missing group as their own. |
| [8](development/pass-8.json) | 6/6 | Two clues could disagree about what blocked a route. A helper could suddenly become strong enough to shift an enormous obstruction. The author now sets out one cause and a physical constraint shared by all three endings. |
| [9](development/pass-9.json) | 6/6 | Two stories reversed the direction of travel between the explanation and the last scene. The writer now places the witnesses and the source of a message before writing the explanation. |
| [10](development/partial-10.json) | 2 completed | The runner stopped during the third attempt. A stranger referred to the player’s relatives as their own. The first meeting also switched from second to first person. We addressed both and restarted the full comparison on a new commit. |
| [11](development/matched-11.json), [additional](development/additional-11.json), [repeat](development/repeat-11.json), [partial](development/partial-11.json) | 11 completed | A helper appeared for the first time at the final decision. In another game the player could leave the very group they had set out to help. We revised the ending planner. The runner was interrupted during seed 81403 and left no measurement for it. |
| [12](development/matched-12.json), [additional](development/additional-12.json), [repeat](development/repeat-12.json), [starters](development/starters-12.json) | 15/15 completed schedules | All 90 routes succeeded. A hint treated a loose frond seen elsewhere as a tool. We checked for that mistake before compiling the game. We also restored the original field order for a clue in the JSON file. The runner was interrupted again on seed 81403. We kept the same seed and completed it in a separate process. |
| [13](development/matched-13.json), [additional](development/additional-13.json), [repeat](development/repeat-13.json), [short](development/short-13.json), [starters](development/starters-13.json) | 17/17 completed schedules | All 102 routes passed. Only the game with the misleading frond clue changed its story, illustrations or solution among the 15 repeats. The runner [stopped on 31700](development/partial-starters-13.json) before it could record a result. We reran that seed. In the [new Aarhus game](development/short-13.txt) you could pick up the key while you were still looking for it. |
| [14](development/short-14.json), [first village and lighthouse games](development/unseen-14.json) | 4/4 | A check caught the missing key. The writer gave the player a duplicate receipt instead. In the new games, a witness described a body part that belonged to the player. A form without physical strength pushed metal bolts. We added a reader to check the crossing and the witness’s line before those scenes can influence later events. |

</details>
