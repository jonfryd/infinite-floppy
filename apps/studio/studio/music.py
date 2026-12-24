"""Compose four linked arrangements for the two pulses, triangle and noise."""

from random import Random
from typing import NamedTuple


# Scale degrees are zero based. Keep the hook on strong chord tones, using
# neighbours as passing notes. The last bar returns to the tonic for looping.
SCALES = {
    "bright major": (0, 2, 4, 5, 7, 9, 11),
    "natural minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "harmonic minor": (0, 2, 3, 5, 7, 8, 11),
}

# The arc of a four-bar statement and its contrasting bridge.
PROGRESSIONS = {
    "playful": ((0, 3, 1, 4), (5, 1, 4, 0)),
    "tender": ((0, 2, 3, 4), (3, 2, 1, 4)),
    "wistful": ((0, 5, 3, 2), (1, 5, 3, 4)),
    "eerie": ((0, 1, 0, 5), (5, 1, 2, 1)),
    "suspenseful": ((0, 0, 5, 4), (3, 1, 5, 4)),
    "resolute": ((0, 4, 5, 3), (3, 0, 1, 4)),
    "awe": ((0, 4, 1, 3), (5, 2, 3, 4)),
}

CONTOURS = {
    "climb": ((0, 1, 2, 4), (0, 2, 4, 7), (-3, -1, 0, 2)),
    "fall": ((7, 5, 4, 2), (4, 3, 2, 0), (4, 2, 0, -3)),
    "arch": ((0, 2, 5, 4), (2, 4, 7, 5), (0, 4, 2, 0)),
    "dip and rise": ((4, 2, 0, 2), (7, 4, 2, 4), (2, -1, 0, 4)),
    "leap and return": ((0, 4, 3, 2), (2, 7, 5, 4), (4, 0, 1, 2)),
    "rocking": ((0, 2, 0, 4), (4, 2, 4, 0), (2, 4, 2, 5)),
    "repeated call": ((0, 0, 2, 4), (4, 4, 5, 2), (2, 2, 4, 0)),
}

TEMPOS = {
    "still": 64,
    "gentle": 76,
    "flowing": 90,
    "brisk": 106,
    "driving": 122,
    "frantic": 139,
}


class Groove(NamedTuple):
    beats: int
    steps: int
    accents: tuple[int, ...]
    # Two four-note phrases. Swing uses a six-step beat for true triplets.
    call: tuple[int, ...]
    reply: tuple[int, ...]

    @property
    def length(self):
        return self.beats * self.steps


GROOVES = {
    "waltz": Groove(3, 4, (0, 4, 8), (0, 4, 6, 8), (0, 2, 4, 8)),
    "swing": Groove(4, 6, (0, 6, 12, 18), (0, 4, 6, 16), (0, 6, 10, 12)),
    "march": Groove(4, 4, (0, 4, 8, 12), (0, 3, 4, 8), (0, 4, 8, 10)),
    "rolling 6/8": Groove(2, 6, (0, 6), (0, 2, 4, 6), (0, 4, 6, 10)),
    "backbeat": Groove(4, 4, (0, 4, 8, 12), (0, 4, 6, 10), (2, 6, 8, 12)),
    "heartbeat": Groove(4, 4, (0, 3, 8, 11), (0, 3, 8, 11), (0, 2, 5, 8)),
    "syncopated 3+3+2": Groove(4, 4, (0, 6, 12), (0, 3, 6, 12), (0, 6, 9, 12)),
    "uneven 5/4": Groove(5, 4, (0, 4, 8, 12, 16), (0, 4, 10, 12), (0, 6, 12, 16)),
}


class Instrument(NamedTuple):
    lead: str
    octave: int
    gate: float
    gain: float


# Emulate instruments with register, pulse width, articulation and the
# relationship between the two pulse lines. Triangle and noise stay separate.
INSTRUMENTS = {
    "music box": Instrument("pulse1", 1, 0.40, 0.037),
    "plucked strings": Instrument("pulse2", 0, 0.48, 0.048),
    "reed duet": Instrument("pulse2", 0, 0.88, 0.041),
    "brass fanfare": Instrument("pulse1", 0, 0.72, 0.052),
    "soft organ": Instrument("pulse2", 0, 1, 0.037),
    "echoing bells": Instrument("pulse1", 1, 0.68, 0.035),
    "pulsing synth": Instrument("pulse1", 0, 0.60, 0.047),
}

COLORS = {
    "bright major": "major, open sunlight",
    "natural minor": "natural minor, brooding",
    "harmonic minor": "harmonic minor, exotic raised seventh",
    "dorian": "dorian, rugged or hopeful minor",
    "mixolydian": "mixolydian, earthy folk warmth",
    "lydian": "lydian, floating wonder",
    "phrygian": "phrygian, uneasy half steps",
    "waltz": "waltz, circular in three",
    "swing": "swing, skipping triplet shuffle",
    "march": "march, firm footsteps",
    "rolling 6/8": "rolling 6/8, a rocking swell",
    "backbeat": "backbeat, strong alternate beats",
    "heartbeat": "double pulse, long gaps",
    "syncopated 3+3+2": "syncopated 3+3+2, off-balance",
    "uneven 5/4": "uneven 5/4, clockwork stumble",
    "dip and rise": "dip then rise",
    "repeated call": "two repeated notes then move",
    "arch": "arch up and down",
    "climb": "ascending line",
    "fall": "descending line",
    "rocking": "alternating like a pendulum",
    "pulsing synth": "pulsing synth arpeggios",
    "soft organ": "soft organ, sustained chords",
}
DIRECTIONS = {
    "mood": tuple(PROGRESSIONS),
    "energy": tuple(TEMPOS),
    "rhythm": tuple(GROOVES),
    "instrumentation": tuple(INSTRUMENTS),
    "harmony": tuple(SCALES),
    "melody": tuple(CONTOURS),
}


def music_direction(writer, disk):
    plan = disk["plan"]
    rng = Random(f"music:{writer.seed}:{plan['title']}")
    # Audition the entire palette in a different order each time. Short
    # codes give even a multi-token option one token at the decision point.
    palette = {
        axis: {chr(65 + i): v for i, v in enumerate(rng.sample(options, len(options)))}
        for axis, options in DIRECTIONS.items()
    }
    selection = writer.write(
        "music",
        {
            "request": plan["brief"],
            "title": plan["title"],
            "tone": plan["direction"],
            "opening": disk["one"]["opening"],
            "encounter": disk["two"]["exchange"],
            "turning_point": disk["three"]["ask"],
            **(
                {
                    "motif": plan["design"]["motif"],
                    "approach": "Surprise us with contrasts in rhythm, harmony and colour while staying in character."
                    if plan["freedom"] >= 65
                    else "Keep the music true to the scene and the emotional arc.",
                }
                if "design" in plan
                else {}
            ),
            "palette": {
                axis: {key: COLORS.get(value, value) for key, value in choices.items()}
                for axis, choices in palette.items()
            },
        },
        """Score this specific adventure for a classic four-channel chiptune player. Honour explicit musical requests first. Pick one physical sound or gesture from the story, hear the pattern it makes and use that to inspire a theme worth humming during exploration. Capture the personality of this place, the speed of movement and the emotions beneath the dialogue. There is a separate tension cue for danger.
Think about a tune the protagonist might hum while exploring, and the beat of this particular place. Try an unexpected pairing of timbre and harmony. Choose ONE letter independently from EACH palette row. Mood sets the emotional arc, energy the tempo, rhythm the metre and accents. Instrumentation is the timbre to evoke with two pulse voices. Choose a harmonic colour and the melodic shape of a four-note hook.""",
        {
            "inspiration": "A specific detail from the scenes and the musical idea it suggests. 12 words.",
            **{k: tuple(v) for k, v in palette.items()},
        },
        temperature=1.0 + plan.get("freedom", 20) * 0.002,
        tokens=180,
    )
    return {key: choices[selection[key]] for key, choices in palette.items()}


def note(voice, start, duration, pitch, gain):
    return dict(
        voice=voice, start=start, duration=duration, pitch=pitch, gain=round(gain, 4)
    )


def track(tempo, steps, notes, subdivision=4):
    return dict(
        tempo=tempo, stepsPerBeat=subdivision, loopStart=0, loopEnd=steps, notes=notes
    )


def line(voice, start, length, events, gate, gain):
    """Render a monophonic bar. A longer gap leaves breathing room after a note."""
    for i, (at, pitch) in enumerate(events):
        end = events[i + 1][0] if i + 1 < len(events) else length
        duration = max(1, round((end - at) * gate))
        yield note(voice, start + at, duration, pitch, gain if i == 0 else gain * 0.87)


def accompaniment(color, groove, lead, chord, busy, quiet):
    """A second pulse can harmonise, answer, echo, or play broken chords."""
    beats = groove.accents
    if color == "echoing bells":
        delay = groove.steps // 2
        return [
            (at + delay, p - 7) for at, p in lead if at + delay < groove.length
        ], 0.58
    if color == "reed duet":
        # Play below the lead in diatonic thirds or sixths (scale degrees).
        return [
            (at, p - 2 if i % 2 == 0 else p - 5) for i, (at, p) in enumerate(lead)
        ], 0.83
    if color == "soft organ":
        return [(0, chord[1]), (beats[len(beats) // 2], chord[2])], 1
    if color == "brass fanfare":
        return [(at, chord[i % 3]) for i, at in enumerate(beats)], 0.46
    # Leave space on the downbeat for the bass. Swing puts the offbeat on
    # the last triplet, while compound time splits each beat in three.
    offs = [at + (4 if groove.steps == 6 else 2) for at in beats]
    if color == "music box":
        return [(at, chord[i % 3] + 7) for i, at in enumerate(offs)], 0.3
    if color == "plucked strings" and not busy:
        return [(at, chord[(i + 1) % 3]) for i, at in enumerate(offs)], 0.43
    times = sorted(beats + tuple(offs)) if not quiet else offs
    return [
        (at, chord[(0, 2, 1, 2)[i % 4]]) for i, at in enumerate(times)
    ], 0.70 if busy else 0.48


def soundtrack(direction, seed, identity):
    # A re-used seed in a new adventure should not re-use the old tune.
    rng = Random(f"score:{seed}:{identity}")
    groove = GROOVES[direction["rhythm"]]
    backbeat = direction["rhythm"] == "backbeat"
    color = direction["instrumentation"]
    instrument = INSTRUMENTS[color]
    second = "pulse2" if instrument.lead == "pulse1" else "pulse1"
    scale = SCALES[direction["harmony"]]
    verse, bridge = PROGRESSIONS[direction["mood"]]
    tempo = TEMPOS[direction["energy"]] + rng.randint(-3, 3)
    root = rng.randrange(56, 62) if instrument.octave else rng.randrange(60, 67)

    def pitch(degree):
        octave, step = divmod(degree, 7)
        return root + octave * 12 + scale[step]

    motif = rng.choice(CONTOURS[direction["melody"]])
    # Give the answering bar its own shape, then bring back the opening
    # rhythm. Use the same materials for the insert cue and all four loops.
    answers = ((4, 2, 1, 0), (0, 1, 4, 2), (2, 4, 5, 4), (4, 0, 1, 2), (2, 1, -1, 0))
    reply = rng.choice([phrase for phrase in answers if phrase != motif])
    pickup = rng.choice((0, 2, 4))
    # Anticipate one beat or hold it back by a sixteenth, consistently
    # across reprises. Keep the main groove's accents in the bass.
    index = rng.choice((1, 2))
    skip = rng.choice((-1, 0, 1))
    turnaround = tuple(
        t + (skip if i == index else 0) for i, t in enumerate(groove.reply)
    )
    register = instrument.octave * 7
    cadence = 1 if direction["harmony"] == "phrygian" else 4

    def melody(bar, degree, part):
        if bar == 15:
            # Leave a little air before the loop repeats.
            return [(0, register)]
        shift = degree if degree < 4 else degree - 7
        pattern, times = motif, groove.call
        if bar % 4 == 2:
            pattern, times = reply, turnaround
        if bar % 2:
            times = groove.reply
            if part == "tension":
                pattern = (pickup, pickup, 2, 4)
            elif bar % 4 == 3 or part == "resolution":
                times, pattern = (0,), (2,)
            elif part == "walk":
                times, pattern = times[1:3], (2, 0)
            else:
                pattern = reply
        if 8 <= bar < 12:
            # Invert the phrase in the bridge.
            pattern = tuple(4 - step for step in pattern)
        elif bar in (4, 12):
            times = turnaround
        # Keep shifted phrases in singing range, including the high bells.
        if instrument.octave and shift + max(pattern) > 8:
            shift -= 7
        return [
            (at, register + shift + step)
            for at, step in zip(times, pattern, strict=True)
        ]

    def score(part):
        busy = part == "tension"
        restful = part == "resolution"
        verse_b = (0, verse[1], bridge[2], cadence)
        # Reharmonize the opening for danger without losing the hook.
        opening = (0, bridge[1], bridge[0], cadence) if busy else verse
        middle = verse if busy else bridge
        progression = opening + verse_b + middle + (0, verse[2], cadence, 0)
        bpm = tempo + {"title": 4, "walk": 0, "tension": 16, "resolution": -10}[part]
        # Compound bars have two dotted-quarter beats, not four quarters.
        bpm = max(40, round(bpm * {2: 0.71, 3: 0.96, 4: 1, 5: 1.13}[groove.beats]))
        notes = []
        size = groove.length
        for bar, degree in enumerate(progression):
            start = bar * size
            phrase = melody(bar, degree, part)
            chord = tuple(degree + third - 7 for third in (0, 2, 4))
            backing, gate = accompaniment(color, groove, phrase, chord, busy, restful)
            # In exploration leave whole bars to the accompaniment.
            if part != "walk" or bar % 4 != 3:
                lead = [(at, pitch(d)) for at, d in phrase]
                # A pluck decays even if the melody rests for a whole bar.
                end = size
                if color in ("plucked strings", "music box"):
                    end = min(size, lead[-1][0] + 2 * groove.steps)
                gain = instrument.gain * (0.84 if restful else 1)
                notes.extend(
                    line(instrument.lead, start, end, lead, instrument.gate, gain)
                )
            notes.extend(
                line(
                    second,
                    start,
                    size,
                    [(at, pitch(d)) for at, d in backing],
                    gate,
                    0.022,
                )
            )

            accents = groove.accents
            bass = degree - 14
            low = [(0, pitch(bass))]
            if not restful or bar % 2 == 0:
                low.append(
                    (accents[len(accents) // 2], pitch(bass + (4 if bar % 2 else 7)))
                )
            if busy or (part == "title" and tempo >= 110):
                low = [
                    (at, pitch(bass + (7 if i % 2 else 0)))
                    for i, at in enumerate(accents)
                ]
            notes.extend(
                line("triangle", start, size, low, 0.68 if busy else 0.78, 0.083)
            )
            for i, at in enumerate(accents):
                if restful and (i or bar % 2):
                    continue
                # Keep the snare on beats two and four in a sparse backbeat.
                accented = i % 2 == (1 if backbeat else 0)
                if (
                    not busy
                    and not restful
                    and not accented
                    and (part == "walk" or tempo < 80)
                ):
                    continue
                level = 0.040 if busy else 0.023
                if backbeat and not accented and not restful:
                    level *= 0.55
                notes.append(note("noise", start + at, 1, 37 if i == 0 else 76, level))
        return track(bpm, size * 16, notes, groove.steps)

    scores = {k: score(k) for k in ("title", "walk", "tension", "resolution")}
    sounds = {
        "insert": track(
            210,
            14,
            [
                note("noise", 0, 3, 28, 0.28),
                note("noise", 4, 1, 42, 0.24),
                *[
                    note(instrument.lead, 5 + i * 2, 2, pitch(n + register), 0.08)
                    for i, n in enumerate(motif)
                ],
            ],
        ),
        "pickup": track(
            225,
            4,
            [
                note("pulse2", 0, 2, pitch(4), 0.065),
                note("pulse2", 2, 2, pitch(7), 0.08),
            ],
        ),
        "solve": track(
            144,
            8,
            [
                note("pulse1", i * 2, 2, pitch(n), 0.085)
                for i, n in enumerate([0, 2, 4, 7])
            ],
        ),
    }
    return dict(scores=scores, sounds=sounds)
