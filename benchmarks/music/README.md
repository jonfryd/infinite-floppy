# How Studio scores a story

Two games about the same date at a fairground, *The Worst Photo* and *Carousel Deck Sunset*, had exactly the same four pieces of music. Both used the same seed (31705) and the old writer picked the same preset. We tested the [new composer](../../apps/studio/studio/music.py) with these games, 23 earlier stories and two complete new generations on one RTX 5080.

## Two new games

We ran `npm run studio:benchmark` at revision `06f34ba` with one round per request. The wait includes loading the models, writing, art, verification, packaging and opening the first playable room. The music column measures the language model's direction call within that wait.

| Game | Seed | First room | Music | Offline HTML | GPU electricity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fading Neon Pier | 31705 | 172.954 s | 2.397 s | 770,445 bytes | 12.6793 Wh |
| Ice Ceiling | 42100 | 171.449 s | 2.328 s | 857,074 bytes | 12.6008 Wh |

*Fading Neon Pier* used the [romance starter](../../apps/studio/studio/examples.py) with no music instructions. The model chose a tender, gentle music-box waltz in bright major with an arching melody.

For *Ice Ceiling* we appended this sentence to the [submarine brief](../premises/prompts.json).

> For the soundtrack, give me an eerie, driving 5/4 rhythm, pulsing synths, Phrygian harmony and a descending melody.

Studio chose “suspenseful” for the mood and followed the other five directions. It used the five-beat metre, a driving pace, pulsing synths, the Phrygian scale and a descending hook. Both games passed all six routes offline in Chromium, Firefox and WebKit. All 168 layout checks passed. At $0.30 per kWh, GPU electricity was about $0.0038 per disk, excluding the rest of the machine. Two runs are a check on the whole process. They are too few to establish a new typical wait.

## Same stories, different scores

We held the [23 earlier drafts](../premises/) fixed and ran only the music step with the local Qwen model. Each request used the original seed and the story's next call number. We tested several ways to describe the palette on these drafts, so this measures variation on familiar stories. The model was already loaded. The median direction call took **2.262 seconds**, ranging from 2.074 to 2.411 seconds.

The biggest change was in the first bar. We compared the four lead notes on each title screen, measuring pitch in semitones relative to the first note and timing in beats. Changing key, tempo or lead voice alone cannot increase the count. Run `npm run --silent studio:variety -- "$RUN"` on a local benchmark directory to measure new disks.

| Distinct openings across 23 drafts | Original | Rescored |
| --- | ---: | ---: |
| Pitch patterns | 6 | 13 |
| Rhythms | 1 | 7 |
| Combinations of pitch and rhythm | 6 | 20 |

The old writer picked the nocturne preset for 19 of the 23 games. The new one chose seven rhythms, five instrument combinations and five scales. It made 22 distinct combinations of the six choices. *Split Stone Oath* and *The Carved Stone* shared all six, but got different tunes. There are still preferences. Eight stories got a march and 13 got a suspenseful mood. Twenty of the stories came from just four briefs. See the [choices and times per story](directions.csv).

For the two dating games we used the original romance brief, a short description of the tone and passages from each finished game in place of draft text. Both kept seed 31705. Both got swing in Mixolydian. *The Worst Photo* got a gentle music box with an arching melody at 79 BPM on the title screen. *Carousel Deck Sunset* got brisk plucked strings with a repeated call at 113 BPM.

We replaced the audio data in memory on these 25 games. All 150 routes passed the game verifier. We also rendered every cue with the [player synthesizer](../../apps/player/src/sound.ts) at 24 kHz. Each of the four loop types and the insertion jingle had 25 distinct waveforms. The highest absolute sample was below 0.22 on a scale where 1 is full scale. Different waveforms don't tell us how well a tune fits a story or how it feels after repeated listening. The [published Carousel Deck Sunset](https://jonfryd.github.io/infinite-floppy/carousel-deck-sunset.html?play) now uses the plucked-string arrangement from this comparison. The other games keep their original scores.
