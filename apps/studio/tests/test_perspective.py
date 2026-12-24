"""Physical constraints independent of the protagonist's identity or setting."""

import json
from pathlib import Path

import pytest

from studio.author import Author
from studio.continuity import guard_gate, physical_review
from studio.layout import with_scenery
from studio.outline import direction
from studio.perspective import (
    action_word,
    complete_label,
    movement,
    needs_trail,
    perspective,
    signals,
    silhouette,
    viewpoint,
)
from studio.stories import roll_trial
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
    directions = viewpoint(profile)
    assert directions["viewpoint"]["movement"] == "glide"
    assert ("without carrying" in directions["physical_limits"]) == (
        handling != "tools"
    )
    assert ("written records" in directions["physical_limits"]) == (
        information != "records"
    )
    direction(Reader(), "An unnamed visitor.", plan)
    profile.update(communication="speech", composition="portrait", movement="walk")
    assert not signals(plan) and not silhouette(plan)
    assert bool(viewpoint(profile)) == observe
    direction(Reader(), "An unnamed visitor.", plan)


def test_transitive_commands_can_only_repeat_their_declared_target():
    assert action_word("Ride the eddy", "eddy") == "ride"
    assert action_word("thread a kelp tangle", "kelp tangle") == "thread"
    assert action_word("Slip Through", "gap") == "slip through"
    assert action_word("Glide beneath the arch", "arch") == "glide beneath"
    assert action_word("Rise up to", "ledge") == "rise up to"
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
        perspective={
            "composition": "silhouette",
            "form": "bright ribbon",
            "habitat": "an open sky",
        },
        portraits={"lead": "a pale ring", "friend": "an amber coil"},
    )

    class Painter:
        def write(self, name, context, task, fields, **options):
            assert isinstance(task, str)
            if name == "character_design":
                return dict(
                    nature="immaterial",
                    comparison="ribbon",
                    reference="a living thing",
                    anatomy="bright ribbon",
                    medium="cool night air",
                )
            if name == "locations":
                return {k: {"feature": "mist"} for k in fields}
            return {k: "cold blue light" for k in fields}

    paint_list(Painter(), draft)
    assert "comparison" not in plan
    for prompt in prompts_for("arrival", "A bright ribbon", draft):
        assert "bright ribbon" in prompt
        assert "Living creature" not in prompt
    assert "a pale ring" in draft["rooms"]["meeting"]["visual"]
    assert "an amber coil" in draft["rooms"]["square"]["visual"]
    assert "cold blue light" in draft["rooms"]["meeting"]["visual"]


def test_independent_read_keeps_the_seed_and_bills_every_call(monkeypatch):
    usage = []
    calls = []
    author = Author("http://unused", "", 101, lambda **e: usage.append(e))
    body = {
        "form": "a weightless membrane",
        "scenery": "wild",
        "habitat": "an endless ocean",
        "movement": "Drift.",
        "senses": "pressure",
        "influence": "deform the membrane",
        "limit": "cannot lift stones",
        "exchange": "changes in pressure",
        "handling": "unaided",
        "information": "observations",
        "communication": "signals",
        "composition": "silhouette",
    }

    def answer(path, data, **kw):
        calls.append(data)
        name = data["response_format"]["json_schema"]["name"]
        result = body if name == "perspective" else {"note": "ripples"}
        return {
            "choices": [
                {"message": {"content": json.dumps(result)}, "finish_reason": "stop"}
            ],
            "usage": {"prompt_tokens": 23, "completion_tokens": 8},
        }

    monkeypatch.setattr(author, "request", answer)
    profile = perspective(author, "I move by riding waves.")
    assert profile["movement"] == "drift"
    author.viewpoint = viewpoint(profile)
    author.write("premise", {"request": "Test"}, "Read.", {"note": "One word."})
    assert author.index == 1
    assert calls[-1]["seed"] == 101 + 7919
    assert [row["call"] for row in usage] == ["perspective", "premise"]
    assert sum(row["input_tokens"] for row in usage) == 46
    system, request = calls[-1]["messages"]
    assert body["limit"] not in system["content"]
    context = json.loads(request["content"].splitlines()[0])
    assert context["viewpoint"]["limit"] == body["limit"]
    assert context["viewpoint"]["movement"] == "drift"
    assert context["request"] == "Test"
    assert "handling" not in context["viewpoint"]


def test_cold_design_pass_does_not_send_negative_sampling_temperatures(monkeypatch):
    temperatures = []
    author = Author("http://unused", "", 101, lambda **e: None)

    def answer(path, data, **kw):
        temperatures.append(data["temperature"])
        return {
            "choices": [
                {
                    "message": {"content": '{"detail":"A glassy surface."}'},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 23, "completion_tokens": 8},
        }

    def validate(data):
        if len(temperatures) < 3:
            raise ValueError("Try again.")

    monkeypatch.setattr(author, "request", answer)
    author.write(
        "character_design",
        {},
        "Read.",
        {"detail": "Form."},
        check=validate,
        temperature=0.0,
    )
    assert temperatures == [0, 0, 0]


def test_distinctive_body_can_use_records_and_tools_and_keep_its_appearance():
    profile = dict(
        handling="tools",
        information="records",
        composition="silhouette",
        communication="speech",
        movement="walk",
        scenery="built",
        form="a many-armed surveyor",
    )
    assert not needs_trail(profile)
    assert viewpoint(profile)["viewpoint"]["form"] == profile["form"]
    assert not signals({"perspective": profile})
    assert silhouette({"perspective": profile})


def test_illustrations_can_use_literal_anatomy_without_repeating_a_comparison():
    plan = dict(
        perspective=dict(
            composition="silhouette", form="shaped like a kite", habitat="high clouds"
        ),
        anatomy="translucent diamond-shaped membrane",
        comparison="kite",
        palette="amber kites",
    )
    for prompt in prompts_for(
        "arrival", "A kite in a burst of lightning", {"plan": plan}
    ):
        assert plan["anatomy"] in prompt and "kite" not in prompt
        assert "a burst of lightning" in prompt
        assert "high clouds" in prompt


def test_standing_still_is_not_a_command_to_travel():
    assert movement("Glide.") == "glide"
    assert movement("Stand") == "move"
    assert movement("walk to the gate") == "move"


def test_location_text_does_not_repeat_the_same_scene_or_lose_the_clue():
    event = "The dark ridge rises above the broken wall.  ·  pale spots"
    assert with_scenery("Dark ridge rises above the broken wall.", event) == event
    assert with_scenery("The dark ridge rises above the wall.", event) == event
    detail = "A trickle of warm air escapes from the ridge."
    assert with_scenery(detail, event) == f"{detail} {event}"
    echo = "The rusted ship swings gently in the warm breeze."
    assert (
        with_scenery("The rusted chain groans as the ship swings in the breeze.", echo)
        == echo
    )


def test_clipped_descriptions_only_expand_given_a_unique_match():
    assert complete_label("ir dust", "Iron dust settles in the gap.") == "iron dust"
    assert complete_label("ir dust", "Iron dust and iridium dust.") == "ir dust"
    assert complete_label("uv light", "The light fades.") == "uv light"


def test_crossing_uses_the_players_point_of_view():
    plan = {"entry": "traverse", "cross": "ride"}
    props = dict(item="curl", token="glow", keeper="draft", places={"meeting": "Sky"})
    scene = dict(
        find="A curl.",
        item="Light as air.",
        take="A little lift.",
        opened="I ride the draft.",
        after="Clear.",
    )
    guard_gate(plan, props, scene)
    assert (
        scene["opened"] == "You remember the curl and ride the draft. The way is clear."
    )


def test_crossing_leaves_the_observed_clue_at_its_original_location():
    plan = {"entry": "traverse", "cross": "thread"}
    props = dict(
        item="loose frond", token="glow", keeper="thicket", places={"meeting": "Bend"}
    )
    scene = dict(
        find="A loose frond.",
        item="It fits through the narrow spaces.",
        take="You could slip the frond through the gaps.",
        opened="You thread the thicket using the loose frond to clear a path.",
        after="Clear.",
    )
    guard_gate(plan, props, scene)
    assert "thread the thicket" in scene["take"] and "frond" not in scene["take"]
    assert (
        scene["opened"]
        == "You remember the loose frond and thread the thicket. The way is clear."
    )

    # Keep useful comparisons and actions that name the actual obstacle.
    scene.update(
        take="You could match the frond's rhythm.",
        opened="You thread the thicket with the current.",
    )
    before = scene.copy()
    guard_gate(plan, props, scene)
    assert scene == before
    props.update(keeper="hanging frond")
    scene.update(take="You could thread the frond.", opened="You thread the frond.")
    before = scene.copy()
    guard_gate(plan, props, scene)
    assert scene == before


def test_review_distinguishes_the_body_of_a_witness_and_a_traveler():
    plan = dict(
        entry="traverse",
        cross="glide",
        task="Fold your wings to fit between the bars.",
        roles={"lead": "stone pillar"},
        leadRole="A column with a resonant voice.",
        memory="I caught the hum on my yellow wings.",
        perspective={"form": "winged ribbon"},
    )
    props = dict(
        token="hum",
        topics={"true": "ridge"},
        keeper="grating",
        item="curl",
        places={"meeting": "Bend"},
    )
    scene = dict(
        find="A curl.",
        item="It folds over itself.",
        take="You could carry a tool.",
        request="You could glide the grating by shifting it.",
        opened="You use your tool to pry the grating free.",
        after="Open.",
    )
    calls = []

    class Reader:
        viewpoint = {"viewpoint": "winged ribbon"}
        index = 7

        def write(self, name, context, task, fields, **options):
            assert not self.viewpoint
            self.index += 1
            calls.append(name)
            if name == "physical_review":
                assert context["speaker_later"][0] == "stone pillar"
                assert context["traveler"] == "winged ribbon"
                return dict(crossing="manipulation", speaker="impossible")
            assert "speaker_words" not in context
            return dict(link="through", lesson="You could fold your wings.")

    writer = Reader()
    physical_review(writer, plan, props, scene)
    assert writer.index == 7 and writer.viewpoint
    assert calls == ["physical_review", "passage_revision"]
    assert plan["memory"] == "I noticed the hum near the ridge."
    assert plan["cross"] == "glide through"
    assert scene["request"] == "You could glide through the grating."
    assert scene["take"] == "You could fold your wings."
    assert "glide through the grating" in scene["opened"]
    assert "tool" not in scene["opened"]


def test_echoes_always_have_one_common_signal_in_both_pairs():
    marks = {"a": "deep", "b": "low", "c": "high"}
    answers = set()
    for seed in range(32):
        trial = roll_trial({"trial": "echoes"}, {"marks": marks}, seed)
        old, new = (
            {m for m in marks.values() if m in trial[key]} for key in ("stamp", "clue")
        )
        assert len(old) == len(new) == 2
        assert old & new == {trial["answer"]}
        answers.add(trial["answer"])
    assert answers == set(marks.values())
