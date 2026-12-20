"""Seeded four-voice arrangements for the existing M2 sound engine."""

from random import Random

# Beat count, pulse, scale intervals, four-bar verse and bridge in scale degrees.
MODES = {
    "waltz": (3, 92, [0, 2, 4, 5, 7, 9, 11], [0, 5, 3, 4], [2, 3, 1, 4]),
    "ballad": (4, 76, [0, 2, 4, 5, 7, 9, 11], [0, 4, 5, 3], [5, 2, 3, 4]),
    "swing": (4, 104, [0, 2, 4, 5, 7, 9, 10], [0, 3, 0, 4], [5, 1, 3, 4]),
    "procession": (4, 88, [0, 2, 3, 5, 7, 9, 10], [0, 6, 3, 0], [2, 3, 5, 6]),
    "nocturne": (4, 70, [0, 2, 3, 5, 7, 8, 10], [0, 5, 2, 6], [3, 0, 5, 4]),
}


def note(voice, start, duration, pitch, gain):
    return dict(voice=voice, start=start, duration=duration, pitch=pitch, gain=gain)


def track(tempo, steps, notes):
    return dict(tempo=tempo, stepsPerBeat=4, loopStart=0, loopEnd=steps, notes=notes)


def soundtrack(style, seed):
    rng = Random(seed)
    beats, bpm, scale, verse, bridge = MODES[style]
    root = rng.choice([57, 58, 60, 62, 63, 65])
    motif = rng.choice(
        [[0, 2, 4, 1], [4, 2, 3, 0], [0, 4, 3, 2], [2, 0, 1, 4], [4, 3, 1, 2]]
    )
    pulse = rng.randint(-3, 3)
    # Keep the insertion jingle as the call. Its answer recurs in all four
    # movements, with a different pickup and resolution for each arrangement.
    opening, second, third, last = motif
    answer = rng.choice(
        [
            [opening, third, second, 0],
            [4, last, 1, 0],
            [2, opening, 3, 2],
            [0, second, 5, 4],
            [4, 2, opening, 0],
        ]
    )
    rhythm = rng.choice([(0, 3, 5, 8), (0, 2, 5, 8), (2, 4, 6, 8), (0, 4, 6, 8)])
    bar = beats * 4

    def pitch(degree):
        octave, step = divmod(degree, 7)
        return root + octave * 12 + scale[step]

    def score(part):
        busy = part == "tension"
        restful = part == "resolution"
        chords = bridge if busy else verse
        progression = (
            chords
            + [chords[0], chords[1], 3, 4]
            + (verse if busy else bridge)
            + [5, 3, 4, 0]
        )
        notes = []
        for measure, degree in enumerate(progression):
            start = bar * measure
            # Bass and a quieter offbeat pulse. Leave air between phrases.
            bass = pitch(degree) - (24 if degree > 2 else 12)
            notes.append(note("triangle", start, 6, bass, 0.095))
            notes.append(
                note(
                    "triangle",
                    start + 8,
                    bar - 9,
                    bass + (7 if measure % 2 == 0 else 0),
                    0.065,
                )
            )
            stride = 2 if busy else 4
            for i, t in enumerate(range(2, bar, stride)):
                if restful and measure % 2 and i % 2:
                    continue
                step = (0, 2, 4, 2)[(i + measure) % 4]
                when = t + 1 if style == "swing" and t % 4 == 2 else t
                notes.append(
                    note(
                        "pulse2",
                        start + when,
                        min(bar - when, stride - 1),
                        pitch(degree + step) - 12,
                        0.026,
                    )
                )
            if measure % 4 in (0, 2) or (part == "title" and measure % 4 == 1):
                call = measure % 4 == 0
                line = motif if call else answer
                times = (0, 3, 5, 8) if call else rhythm
                for i, (time, step) in enumerate(zip(times, line)):
                    at = time + (1 if style == "swing" and i == 2 else 0)
                    length = (3, 2, 2, bar - 9)[i]
                    if i < 3:
                        length = min(length, times[i + 1] - at)
                    notes.append(
                        note("pulse1", start + at, length, pitch(degree + step), 0.046)
                    )
            elif measure % 4 == 3:
                notes.append(
                    note(
                        "pulse1",
                        start,
                        beats * 2,
                        pitch(degree + (0 if measure == 15 else 2)),
                        0.036,
                    )
                )
            if busy or measure % 2 == 0:
                notes.append(note("noise", start, 1, 34, 0.045 if busy else 0.025))
            if not restful:
                notes.append(note("noise", start + bar - 2, 1, 74, 0.018))
        tempo = (
            bpm + pulse + {"title": 4, "walk": 0, "tension": 14, "resolution": -8}[part]
        )
        return track(tempo, bar * 16, notes)

    scores = {key: score(key) for key in ("title", "walk", "tension", "resolution")}
    sounds = {
        "insert": track(
            210,
            14,
            [
                note("noise", 0, 3, 28, 0.28),
                note("noise", 4, 1, 42, 0.24),
                *[
                    note("pulse1", 5 + i * 2, 2, pitch(n), 0.09)
                    for i, n in enumerate(motif)
                ],
            ],
        ),
        "pickup": track(
            225,
            4,
            [
                note("pulse2", 0, 1, pitch(4), 0.08),
                note("pulse2", 1, 3, pitch(7), 0.08),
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
