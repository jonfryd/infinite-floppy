"""Music must survive the existing four-channel player and package format."""

import json
from itertools import product

import pytest

from studio.music import (
    COLORS,
    DIRECTIONS,
    GROOVES,
    INSTRUMENTS,
    music_direction,
    soundtrack,
)
from studio.worker import compose


BASE = {k: options[0] for k, options in DIRECTIONS.items()}


def story(title):
    return {
        "plan": dict(
            brief="An overnight journey.", title=title, direction="Gentle.", music=BASE
        ),
        "one": {"opening": "Rain drums on the roof."},
        "two": {"exchange": "You both laugh."},
        "three": {"ask": "The driver admits the mistake."},
    }


def test_direction_uses_the_actual_scenes_and_decodes_every_choice():
    class Reader:
        seed = 12

        def write(self, name, context, task, fields, **options):
            assert name == "music"
            assert context["request"] == "An overnight journey."
            assert context["tone"] == "Gentle."
            assert context["opening"] == "Rain drums on the roof."
            assert context["encounter"] == "You both laugh."
            assert context["turning_point"] == "The driver admits the mistake."
            result = {"inspiration": "An alternating pulse like rain on the roof."}
            for axis, values in DIRECTIONS.items():
                palette = context["palette"][axis]
                assert tuple(palette) == fields[axis]
                assert set(palette.values()) == {COLORS.get(v, v) for v in values}
                result[axis] = next(
                    code
                    for code, description in palette.items()
                    if description == COLORS.get(values[-1], values[-1])
                )
            return result

    assert music_direction(Reader(), story("Last Bus")) == {
        axis: values[-1] for axis, values in DIRECTIONS.items()
    }


def test_reusing_seed_and_choices_in_another_story_changes_the_music():
    first = compose(story("Last Bus"), 31705)
    assert first == compose(story("Last Bus"), 31705)
    for other in (
        compose(story("First Train"), 31705),
        compose(story("Last Bus"), 31706),
    ):
        for part, track in first["scores"].items():
            assert track["notes"] != other["scores"][part]["notes"]


def test_a_shared_jingle_does_not_determine_the_arrangement():
    a, b = (soundtrack(BASE, seed, "test") for seed in (0, 3))
    assert a["sounds"]["insert"] == b["sounds"]["insert"]
    for part in a["scores"]:
        assert a["scores"][part]["notes"] != b["scores"][part]["notes"]


@pytest.mark.parametrize("axis", DIRECTIONS)
def test_each_direction_changes_the_score_independently(axis):
    scores = [
        soundtrack({**BASE, axis: value}, 77, "test")["scores"]["title"]
        for value in DIRECTIONS[axis]
    ]
    assert len({json.dumps(score) for score in scores}) == len(scores)
    if axis == "energy":
        assert [s["tempo"] for s in scores] == sorted(s["tempo"] for s in scores)
    if axis == "rhythm":
        assert len({tuple(n["start"] for n in s["notes"]) for s in scores}) == len(
            scores
        )
    if axis == "melody":
        assert len({tuple(n["pitch"] for n in s["notes"][:4]) for s in scores}) == len(
            scores
        )


@pytest.mark.parametrize(("rhythm", "color"), list(product(GROOVES, INSTRUMENTS)))
def test_four_voice_arrangements_loop_and_share_the_insert_hook(rhythm, color):
    seed = list(GROOVES).index(rhythm) * len(INSTRUMENTS) + list(INSTRUMENTS).index(
        color
    )
    direction = {k: choices[seed % len(choices)] for k, choices in DIRECTIONS.items()}
    direction.update(rhythm=rhythm, instrumentation=color)
    music = soundtrack(direction, seed, "Moonlit Ferry")
    scores = music["scores"]
    assert set(scores) == {"title", "walk", "tension", "resolution"}
    assert (
        scores["tension"]["tempo"]
        > scores["walk"]["tempo"]
        > scores["resolution"]["tempo"]
    )
    lead = INSTRUMENTS[color].lead
    hook = [
        n["pitch"] for n in music["sounds"]["insert"]["notes"] if n["voice"] == lead
    ]
    assert len(hook) == 4
    for song in scores.values():
        assert [n["pitch"] for n in song["notes"] if n["voice"] == lead][:4] == hook
        assert {n["voice"] for n in song["notes"]} == {
            "noise",
            "triangle",
            "pulse1",
            "pulse2",
        }
        assert song["loopEnd"] == GROOVES[rhythm].length * 16
    for song in [*scores.values(), *music["sounds"].values()]:
        assert 30 <= song["tempo"] <= 300
        assert 1 <= song["stepsPerBeat"] <= 16
        assert 0 == song["loopStart"] < song["loopEnd"] <= 4096
        assert 0 < len(song["notes"]) <= 4096
        end = {}
        for n in sorted(song["notes"], key=lambda n: n["start"]):
            assert 0 <= n["pitch"] <= 127 and 0 < n["gain"] <= 1
            assert n["duration"] > 0
            assert n["start"] >= end.get(n["voice"], 0)
            end[n["voice"]] = n["start"] + n["duration"]
        assert max(end.values()) <= song["loopEnd"]


def test_sparse_backbeat_keeps_the_snare_on_two_and_four():
    music = soundtrack({**BASE, "rhythm": "backbeat"}, 1, "Last Bus")
    walk = music["scores"]["walk"]
    hits = [n["start"] for n in walk["notes"] if n["voice"] == "noise"]
    assert hits == [bar * 16 + at for bar in range(16) for at in (4, 12)]
