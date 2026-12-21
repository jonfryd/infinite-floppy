"""Physical constraints independent of the protagonist's identity or setting."""

import json
from pathlib import Path

import pytest

from studio.outline import direction
from studio.perspective import action_word, needs_trail, signals, silhouette, viewpoint
from studio.visuals import prompts_for, paint_list


@pytest.mark.parametrize(
    ("handling", "information", "observe"),
    [
        ("tools", "records", False),
        ("tools", "observations", True),
        ("unaided", "records", True),
        ("unaided", "observations", True),
    ],
)
def test_puzzles_depend_on_capability_and_available_evidence(
    handling, information, observe
):
    class Reader:
        seed = 0

        def write(self, name, context, task, fields, **options):
            assert name == "direction"
            if observe:
                assert fields["entry"] == ("traverse",)
                assert fields["technology"] == ("natural",)
            else:
                assert fields["entry"] == ("show", "give", "repair", "build")
            return {"meeting": "join", "alternative": "none"}

    profile = dict(
        handling=handling,
        information=information,
        composition="silhouette",
        communication="signals",
        movement="glide",
        scenery="mixed",
    )
    plan = {"lead": "Luz", "perspective": profile}
    assert needs_trail(profile) == observe
    assert signals(plan) and silhouette(plan)
    assert viewpoint(profile)["viewpoint"]["movement"] == "glide"
    direction(Reader(), "An unnamed visitor.", plan)
    profile.update(communication="speech", composition="portrait", movement="walk")
    assert not signals(plan) and not silhouette(plan)
    assert bool(viewpoint(profile)) == observe
    direction(Reader(), "An unnamed visitor.", plan)


def test_transitive_commands_can_only_repeat_their_declared_target():
    assert action_word("Ride the eddy", "eddy") == "ride"
    assert action_word("thread a kelp tangle", "kelp tangle") == "thread"
    assert action_word("Slip Through", "gap") == "slip through"
    assert action_word("slip through the gap", "gap") == "slip through"
    for text in (
        "ride the wave",
        "ride the eddy then return",
        "go",
        "take",
        "X",
        "tell",
        "signal",
        "recall",
        "history",
        "ask about",
        "circle",
        "turn",
    ):
        with pytest.raises(ValueError):
            action_word(text, "eddy", "circle", "turn over")


def test_silhouette_prompts_use_the_right_body_and_no_human_portrait_cues():
    draft = json.loads(Path(__file__).with_name("draft.json").read_text())
    draft["plan"].update(
        palette="green hills",
        perspective=dict(composition="silhouette", form="blue floating cube"),
    )
    for scene in (
        "cover",
        "arrival",
        "meeting",
        "square",
        "shared",
        "first",
        "second",
        "third",
    ):
        for prompt in prompts_for(scene, "glowing silver spiral", draft):
            assert "glowing silver spiral" in prompt
            assert ("blue floating cube" in prompt) == (
                scene not in ("meeting", "square")
            )
            for anatomy in ("face", "waist", "eyes", "people", "person"):
                assert anatomy not in prompt


def test_portraits_use_the_palette_selected_in_the_same_pass():
    draft = json.loads(Path(__file__).with_name("draft.json").read_text())
    plan = draft["plan"]
    plan.pop("palette", None)
    plan.update(
        venue="An open sky",
        perspective={"composition": "silhouette"},
        portraits={"lead": "a pale ring", "friend": "an amber coil"},
    )

    class Painter:
        def write(self, name, context, task, fields, **options):
            assert isinstance(task, str)
            if name == "locations":
                return {k: {"feature": "mist"} for k in fields}
            return {k: "cold blue light" for k in fields}

    paint_list(Painter(), draft)
    assert "a pale ring" in draft["rooms"]["meeting"]["visual"]
    assert "an amber coil" in draft["rooms"]["square"]["visual"]
    assert "cold blue light" in draft["rooms"]["meeting"]["visual"]
