"""Artist-independent checks on the story director and published game semantics."""

import json
from itertools import product
from pathlib import Path
import subprocess

import pytest

from studio.author import clean
from studio.comparison import (
    comparison,
    combinations_for,
    introduce,
    make_trial,
    plan_comparison,
)
from studio.compiler import Book
from studio.dialogue import confide, exchange, ground_topics, reply
from studio.decisions import settle, menu_commands, finish_choice, invitation
from studio.episodes import (
    leave_open,
    orient,
    transcript,
    upcoming,
    revise,
    script,
    repair_actions,
    points_to_choice,
)
from studio.freedom import (
    DEFAULT_FREEDOM,
    direct,
    latitude,
    constraints,
    invention,
    two_voices,
    without_reserve,
)
from studio.gestures import CONTROL, approve, available, ground_move, spoken_forms
from studio.journey import ARCS, FINISHED, learn_criteria_after, order, prerequisite
from studio.models import ROOT
from studio.stories import ROOMS, deduction
from studio.storyboard import company, completion, names_for, sketch, task_context


def test_specific_traditional_puzzle_precedes_random_draw_when_supported():
    for seed in range(10):
        assert deduction("modern", seed, "combination") == "combination"
        assert deduction("clockwork", seed, "clock") == "clock"
        assert deduction("clockwork", seed, "combination") == "combination"
        assert deduction("natural", seed, "patterns") == "patterns"
        assert deduction("natural", seed, "combination") in {"patterns", "echoes"}
        assert deduction("ancient", seed, "clock") == "symbols"
    assert len({deduction("modern", seed) for seed in range(30)}) == 3


def test_freedom_controls_departure_from_the_brief():
    assert DEFAULT_FREEDOM == 20
    assert [latitude(n, 27)[0] for n in range(101)] == (
        ["faithful"] + ["close"] * 34 + ["twist"] * 30 + ["bend"] * 20 + ["wild"] * 16
    )
    for n in (False, 1.5, None, "20", -1, 101):
        with pytest.raises(ValueError):
            latitude(n, 25)

    class Writer:
        seed = 25

        def write(self, name, context, task, fields, **options):
            assert name == "invention"
            return fields

    for level in (0, 20, 50, 75, 100):
        writer = Writer()
        request = "An evening at the theatre."
        for limit in ("", "Keep it strictly realistic."):
            story = {"realism": limit, "custom": ""}
            design = invention(writer, request, story, *latitude(level, 25))
            if level < 35:
                assert design == {}
            elif level < 65:
                assert "twist" in design
            elif level < 85:
                assert "second_genre" in design
            else:
                assert "new_goal" in design
                assert ("reversal" in design) == bool(limit)
                assert ("law" in design) == (not limit)


@pytest.mark.parametrize(
    ("words", "scope", "expected"),
    [
        ("REALISTIC plot", "realism required for events", "realistic plot"),
        ("realistic dialogue", "no restriction on events", ""),
        ("Realistic", "no restriction on events", ""),
        ("No magic", "realism required for events", ""),
        ("-", "realism required for events", ""),
    ],
)
def test_only_an_explicit_limit_on_events_constrains_wild_inventions(
    words, scope, expected
):
    brief = "A realistic plot with realistic dialogue."

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "constraints"
            assert context == {"request": brief}
            return dict(
                words=words,
                scope=scope,
                play="story led",
                puzzle="-",
                rule="A made-up requirement",
            )

    assert constraints(Reader(), brief) == (expected, False, "")


@pytest.mark.parametrize(
    ("text", "classic"),
    [("sensory puzzles", True), ("clock puzzle", False), ("-", False)],
)
def test_traditional_puzzles_require_an_explicit_request(text, classic):
    class Writer:
        seed = 92
        viewpoint = {"you": "A drifting light"}

        def write(self, name, context, task, fields, **options):
            if name == "constraints":
                assert self.viewpoint == {}
                return dict(
                    words="-",
                    scope="no restriction on events",
                    rule="-",
                    play="specific puzzle requested",
                    puzzle=text,
                )
            assert self.viewpoint == {"you": "A drifting light"}
            assert ("classic" in fields["structure"]) == classic
            if classic:
                assert fields["structure"] == ("classic",)
            return dict(structure=fields["structure"][0], handling="act")

        def report(self, design):
            assert design["handling"] == ("trail" if classic else "act")

    story = dict(
        identity="known",
        voices="pair",
        perspective=dict(handling="unaided", information="observations"),
    )
    direct(Writer(), "Give me a series of sensory puzzles.", story, 20)


def test_only_one_rule_survives_when_reinventing_a_world():
    class Writer:
        seed = 549

        def write(self, name, context, task, fields, **options):
            if name == "constraints":
                return dict(
                    words="-",
                    scope="no restriction on events",
                    rule="-",
                    play="story led",
                    puzzle="-",
                )
            if name == "invention":
                assert "It rains at night." not in str(context)
                return dict(law="Rain falls upwards at night.")
            assert context["custom"] == "Rain falls upwards at night."
            assert "anecdote" not in fields
            assert fields["structure"] == ("reprise",)
            assert "friend" not in context
            return dict(structure="reprise", handling="act")

        def report(self, design):
            assert design["band"] == "wild"

    story = dict(
        voices="pair",
        identity="known",
        friend="Ali",
        realism="",
        custom="It rains at night.",
    )
    direct(Writer(), "Invent a rule for a world of rain.", story, 100)
    assert story["custom"] == story["design"]["law"]


@pytest.mark.parametrize("level", [0, 20, 50, 75, 100])
def test_an_explicit_impossible_rule_survives_every_setting(level):
    class Writer:
        seed = 120

        def write(self, name, data, prompt, fields, **options):
            if name == "constraints":
                return dict(
                    words="-",
                    scope="no restriction on events",
                    rule="Time flows backwards",
                    play="story led",
                    puzzle="-",
                )
            if name == "invention":
                assert data["given_law"] == "Time flows backwards"
                if level == 100:
                    assert "law" not in fields
                    assert "consequence" in fields and "new_goal" in fields
                return dict.fromkeys(fields, "The end comes first.")
            assert name == "story_arc"
            assert data["custom"] == "Time flows backwards"
            assert data["revelations"] == ["My watch went missing."]
            return dict(structure="duet", handling="act")

        def report(self, design):
            pass

    story = dict(
        identity="known",
        voices="pair",
        custom="",
        revelations=["Time flows backwards.", "My watch went missing."],
    )
    direct(Writer(), "Time flows backwards. My watch went missing.", story, level)
    assert story["custom"] == story["design"]["law"] == "Time flows backwards"


def test_only_the_unclear_location_is_renamed():
    class Writer:
        def write(self, name, context, *args, **kwargs):
            assert name == "location"
            assert context["scene"]["beat"] == "Return for the evening show."
            return dict(here="theatre", nearby="Director's Box", another="Lobby")

    scenes = dict(
        start=dict(place="The Theatre"),
        dark=dict(place="Dark Room"),
        a=dict(beat="Speak."),
        end=dict(place="darkroom", beat="Return for the evening show."),
    )
    names_for(Writer(), {"world": "The performing arts."}, scenes)
    assert scenes["start"]["place"] == "Theatre"
    assert scenes["end"] == dict(
        place="Director's Box", beat="Return for the evening show."
    )


@pytest.mark.parametrize("level", [0, 20, 50, 75, 100])
def test_director_keeps_hidden_identities_and_physical_limits(level):
    class Writer:
        seed = 124
        style = ""
        calls = []

        def write(self, name, context, task, fields, **options):
            self.calls.append(name)
            if name == "constraints":
                return dict(
                    words="-",
                    scope="no restriction on events",
                    rule="-",
                    play="story led",
                    puzzle="-",
                )
            if name == "invention":
                return {"change": "Reverse the journey."}
            assert context["request"] == "A stranger in a dream."
            assert ("change" in context["mandatory_invention"]) == (level >= 35)
            assert fields["structure"] == ("discovery",)
            assert fields["handling"] == ("act",)
            return dict(structure="discovery", handling="act")

        def report(self, design):
            assert design == {
                "band": latitude(level, self.seed)[0],
                "structure": "discovery",
                "handling": "act",
            }

    writer = Writer()
    story = dict(
        identity="withheld",
        realism="",
        custom="",
        perspective={"handling": "unaided", "information": "observations"},
    )
    design = direct(writer, "A stranger in a dream.", story, level)
    assert story["design"] == design and story["freedom"] == level
    assert writer.calls == (
        ["constraints", "invention", "story_arc"]
        if level >= 35
        else ["constraints", "story_arc"]
    )
    assert "stranger" not in writer.style


def test_contextual_inventory_needs_hands_or_tools_but_no_paperwork():
    class Writer:
        seed = 198

        def write(self, name, context, task, fields, **options):
            if name == "constraints":
                return dict(
                    words="-",
                    scope="no restriction on events",
                    rule="-",
                    play="story led",
                    puzzle="-",
                )
            assert name == "story_arc"
            assert "classic" not in fields["structure"]
            assert fields["handling"] == ("act", "combine")
            return dict(structure="together", handling="combine")

        def report(self, design):
            assert design["handling"] == "combine"

    story = dict(
        identity="known",
        realism="",
        perspective=dict(handling="tools", information="observations"),
    )
    direct(Writer(), "Repair a wheel with a spare part.", story, 20)


def test_a_cramped_setting_can_revisit_the_same_landmark():
    class Writer:
        def write(self, *args, **kwargs):
            return dict(here="Stage", nearby="Stage", another="Stage")

    scenes = {key: dict(place="Stage") for key in ROOMS}
    names_for(Writer(), {"world": "The theatre."}, scenes)
    names = {s["place"] for s in scenes.values()}
    assert len(names) == len(ROOMS)
    assert all(n.endswith("Stage") for n in names)


@pytest.mark.parametrize("use", ["preparation", "outcome", "recognition", "evidence"])
@pytest.mark.parametrize(
    "question", ["Which stone fits?", "Which stone is dry?", "Choose two stones."]
)
def test_reader_sees_all_three_combinations_before_selecting_the_pair(use, question):
    axes = {
        "one": dict(want="curved", other="flat"),
        "two": dict(want="Curved", other="flat"),
        "three": dict(want="blue", other="blue"),
        "four": dict(want="dry", other="wet"),
    }

    class Writer:
        seed = 12

        def write(self, name, context, task, fields, **options):
            if name == "observations":
                data = dict(
                    subject="The stones",
                    question=question,
                    basis="The old wall needs a cap.",
                    memory="wall",
                    display="side by side",
                    **axes,
                )
                options["check"](data)
                return data
            if name == "criterion":
                assert use not in {"recognition", "evidence"}
                assert context["needed_together"] == ["curved", "dry"]
                assert context["basis"] == "The old wall needs a cap."
                assert "question" not in fields
                assert "flat" not in str(context)
                assert ("hammer" in str(context)) == (use == "outcome")
                return dict(
                    reason="Curved and dry.",
                    result="Fits.",
                )
            assert name == "comparison"
            assert fields["selection"] == ("one_four", "two_four")
            assert context["possible_sets"]["one_four"] == [
                ["curved", "dry"],
                ["curved", "wet"],
                ["flat", "dry"],
            ]
            return dict(selection="one_four")

    trial = comparison(
        Writer(),
        {
            "design": {
                "task": "preparation" if use == "preparation" else "outcome",
                "tool": "hammer",
                "payoff": "Ali used to collect these.",
            },
            "world": "A cottage.",
            "goal": "Repair a wall.",
            "lead": "Ali",
            **({"identify": "stones"} if use == "recognition" else {}),
        },
        evidence=use == "evidence",
    )
    assert trial["subject"] == "stones"
    assert trial["focus"] == {"evidence": "evidence", "recognition": "personal"}.get(
        use, "activity"
    )
    assert "curved" not in trial["question"] and "dry" not in trial["question"]
    assert "curved" in trial["reason"].lower() and "dry" in trial["reason"].lower()
    if use in {"recognition", "evidence"}:
        assert "Ali" in trial["question"] and "Ali" in trial["result"]
        assert ("collect" in trial["result"]) == (use == "recognition")
        assert "stones" in trial["question"]
    elif question == "Which stone fits?":
        assert trial["question"] == question
    else:
        assert trial["question"] == "Which of these stones fits both clues?"
    assert next(row for row in trial["rows"] if row[0] == trial["answer"])[1:] == [
        "curved",
        "dry",
    ]
    with pytest.raises(ValueError, match="independent"):
        combinations_for({**axes, "four": dict(want="a!", other="b!")})


@pytest.mark.parametrize("verdict", ["open", "decided", "mismatch"])
def test_comparison_keeps_the_decision_open_and_uses_consistent_evidence(
    monkeypatch, verdict
):
    question = "Do you recommend the new route?"
    plan = {
        "stakes": "A shorter trip.",
        "means": "You approve the route.",
        "setup": "Ali wants to leave early.",
        "truth": "A storm is coming.",
        "task": "preparation",
    }
    context = {
        "brief": "A tour guide in the mountains.",
        "design": plan,
        "world": "A peak",
        "custom": "",
        "lead": "Ali",
        "leadRole": "guide",
    }
    draft = {
        "subject": "recommendations",
        "question": "Which plan wins?",
        "result": "You recommend taking the new route.",
        "rows": [
            ["left", "uphill", "short"],
            ["right", "uphill", "long"],
            ["middle", "downhill", "short"],
        ],
        "answer": "left",
    }
    replacement = {"subject": "footpaths"}
    calls = []

    class Writer:
        index = 0

        def write(self, name, data, *args, **kwargs):
            self.index += 1
            calls.append(name)
            if name == "examine_task":
                assert data["pending_decision"] == question
                assert data["only_correct_result"] == draft["result"]
                assert data["options"][0] == ["uphill", "short"]
                return {"action": "Give your recommendation.", "verdict": verdict}
            if name == "selection":
                assert data["features"] == ["uphill", "short"]
                return {"result": "A short, steep climb."}
            assert name == "defer_choice"
            assert data["save_for_the_ending"] == question
            return {
                "means": "Look for footprints.",
                "business": "Follow fresh tracks.",
                "examples": "paths",
            }

    def compose(writer, data):
        writer.index += 1
        calls.append("comparison")
        if "identify" not in data:
            return draft
        assert data["identify"] == "paths"
        assert data["design"]["means"] == "Look for footprints."
        assert data["design"]["task"] == "outcome"
        return replacement

    monkeypatch.setattr("studio.comparison.comparison", compose)
    writer = Writer()
    trial = plan_comparison(writer, context, question)
    assert writer.index == 1
    assert calls[:2] == ["comparison", "examine_task"]
    assert ("defer_choice" in calls) == (verdict == "decided")
    assert ("resource" in plan) == (verdict == "decided")
    assert calls.count("comparison") == (2 if verdict == "decided" else 1)
    assert trial is (replacement if verdict == "decided" else draft)
    if verdict == "mismatch":
        assert trial["result"] == "A short, steep climb."


@pytest.mark.parametrize("focus", ["personal", "activity", "evidence"])
def test_choose_an_activity_before_inventing_a_reason_to_sort_incidental_props(
    monkeypatch, focus
):
    question = "Will you own up?"
    plan = dict(
        handling="act",
        task="outcome",
        means="We talk.",
        payoff="You admit it.",
        stakes="Will Ali stay?",
        development="Your admission makes Ali smile.",
        setup="Ali picks up a book.",
        truth="Ali pretended too.",
        law="Lies take flight.",
        new_goal="Catch the words.",
    )
    context = dict(
        brief="We both pretend to have read a novel.",
        design=plan,
        world="A bookshop",
        custom="",
        lead="Ali",
        leadRole="date",
    )
    calls = []

    class Writer:
        def write(self, name, data, *args, **kwargs):
            calls.append(name)
            if name == "objective":
                assert data["last_question"] == question
                assert "options" not in data
                return {"focus": focus}
            if name == "examine_task":
                return {"verdict": "open"}
            assert name == "defer_choice"
            assert data["rules"] == plan["law"]
            assert data["invention_to_keep"]["new_goal"] == plan["new_goal"]
            revision = dict(
                examples="The books",
                payoff="Ali used to read it aloud.",
                truth="Ali guesses from the cover.",
            )
            kwargs["check"](revision)
            return revision

    def compose(writer, data, *, evidence=False):
        calls.append("comparison")
        assert evidence == (focus == "evidence")
        if focus == "personal":
            assert data["identify"] == "books"
            assert "admission" not in str(data)
        else:
            assert "identify" not in data
        return dict(subject="books", rows=[], question="Which book?", result="Found.")

    monkeypatch.setattr("studio.comparison.comparison", compose)
    plan_comparison(Writer(), context, question)
    if focus == "personal":
        assert calls == ["objective", "defer_choice", "comparison"]
        assert "development" not in plan
        assert plan["resource"] == "books"
        assert plan["stakes"] == question
        assert plan["truth"] == "Ali guesses from the cover."
        assert plan["payoff"] == "Ali used to read it aloud."
    else:
        expected = ["objective", "comparison"]
        if focus == "activity":
            expected.append("examine_task")
        assert calls == expected
        assert plan["development"] == "Your admission makes Ali smile."


@pytest.mark.parametrize(
    ("text", "revision", "expected"),
    [
        ("Three tall trees.", "", "Three tall trees."),
        (
            "Three trees: a fir, a pine, an elm.",
            "Three trees sway.",
            "Three trees sway.",
        ),
        (
            "You see three paths.",
            "An empty meadow.",
            "You have three trees to compare.",
        ),
    ],
)
def test_trial_does_not_invent_another_list_of_candidates(text, revision, expected):
    class Writer:
        def write(self, name, data, *args, **kwargs):
            assert revision and name == "introduce_options"
            assert data["subject"] == "trees"
            assert "options" not in data and "result" not in data
            return {"scene": revision}

    trial = {"subject": "trees", "question": "Where is there shade?"}
    plan = {"world": "The woods", "design": {"resource": "Eyesight"}}
    assert introduce(Writer(), plan, "Grove", trial, text) == expected


@pytest.mark.parametrize(
    "display,reserved,first",
    [
        ("side by side", "Ali", "left"),
        ("one after another", "Ali", "first"),
        ("one after another", "First", "left"),
        ("side by side", "Left", "first"),
    ],
)
def test_selection_names_never_collide_or_expose_a_property(display, reserved, first):
    seen = set()
    for seed in range(10):
        trial = make_trial(
            dict(
                subject="cards",
                display=display,
                a="red",
                b="rough",
                c="blue",
                d="smooth",
                question="Which card?",
                memory="tip",
                reason="Red and rough.",
                result="It fits.",
            ),
            seed,
            (reserved,),
        )
        assert trial["rows"][0][0] == first
        picked = next(r for r in trial["rows"] if r[0] == trial["answer"])
        assert picked[1:] == ["red", "rough"]
        seen.add(trial["answer"])
    assert len(seen) == 3


def test_ask_topics_must_come_from_the_encounter_not_the_secret():
    class Writer:
        def write(self, name, context, task, fields, **options):
            assert name == "topic"
            assert "move" not in context["encounter"]
            if context["encounter"] == "The curtain is stuck.":
                return dict(topic="piano", alternative="curtain", detail="stuck")
            assert context["encounter"] == "She left the red letter there."
            return dict(
                topic="she left",
                alternative="left the red letter there",
                detail="red letter",
            )

    meet = dict(
        scene="Ali smiles.",
        observe="A red letter sticks out.",
        result="You laugh.",
        confidence="You share your dream of an orchestra.",
    )
    ally = dict(
        scene="Lou scowls at the piano.",
        observe="The curtain is stuck.",
        result="She left the red letter there.",
    )
    props = dict(news="move", ask="piano", secret="dream")
    ground_topics(
        Writer(),
        dict(meeting=meet, square=ally),
        dict(memory="score"),
        props,
        meet["confidence"],
    )
    assert props == dict(news="red letter", ask="curtain", secret="dream")


def test_topics_use_the_listeners_point_of_view():
    class Writer:
        def write(self, name, data, *args, **kwargs):
            assert name == "topic"
            assert data["encounter"] == 'Chris says, "I tapped my finger."'
            return dict(topic="tapped my finger", alternative="my finger", detail="I")

    props = dict(ask="this rim", news="tapped my finger", secret="my red coat")
    lines = dict(
        square=dict(
            observe='Chris says, "Look at this rim."',
            result='Chris says, "I tapped my finger."',
        )
    )
    ground_topics(Writer(), lines, {"memory": "tip"}, props, "I wore my red coat.")
    assert props == dict(ask="rim", news="finger", secret="red coat")


@pytest.mark.parametrize("pair", [False, True])
def test_let_a_companion_talk_or_follow_up_on_a_witness_clue(pair):
    class Reader:
        def write(self, name, data, task, fields, **options):
            if name == "revelation":
                assert pair
                assert data["speaker"] == "Liv"
                assert data["draft_news"] == "Liv has a journey ahead."
                assert data["just_said"][-1] == "It hides a train ticket."
                return dict(explanation="I leave at dawn. I was scared to tell you.")
            assert name == "conversation"
            if pair:
                assert data["speaker"] == "Liv"
                assert "first_meeting_with_second_speaker" not in data
            else:
                assert data["first_speaker"] == "Chris"
                assert data["second_speaker"] == "Liv"
            assert ("news" in fields) != pair
            assert ("witness" in data) != pair
            if pair:
                assert data["actions_so_far"] == ["You wave."]
                assert "journey" not in str(data)
                assert "request" not in data and "explanation" not in fields
            return dict(
                remark="Look at that camera strap.",
                ask="camera strap",
                reply="It hides a train ticket.",
                **(
                    {}
                    if pair
                    else dict(
                        news="train ticket",
                        explanation="I leave at dawn. I was scared to tell you.",
                    )
                ),
            )

    plan = dict(
        brief="A walk.",
        lead="Liv",
        friend="Chris",
        design={
            "structure": "duet" if pair else "discovery",
            "truth": "Liv has a journey ahead.",
        },
    )
    props = dict(ask="camera strap", news="camera strap", secret="journey")
    board = dict(meeting={}, square={}, answer={"topic": "camera strap"})
    meeting = dict(
        scene="Liv holds a camera strap.",
        observe="Hello.",
        result="You wave.",
        confidence="You talk about your journey.",
    )
    lines = dict(
        meeting=meeting,
        square=dict(scene="Liv turns."),
        answer=dict(result="She must leave."),
    )
    exchange(Reader(), plan, board, lines, props)
    ground_topics(Reader(), lines, {"memory": "picture"}, props, meeting["confidence"])
    assert props["ask"] == "camera strap"
    if pair:
        assert "news" not in props and "topic" not in board["answer"]
        assert lines["square"]["result"] == 'Liv says, "It hides a train ticket."'
    else:
        assert props["news"] == board["answer"]["topic"] == "train ticket"
        assert lines["square"]["result"] == 'Chris says, "It hides a train ticket."'
    assert lines["answer"]["result"].startswith('Liv says, "I leave')


@pytest.mark.parametrize("arc", ARCS)
@pytest.mark.parametrize(
    ("timing", "focus"),
    [
        ("preparation", "activity"),
        ("outcome", "activity"),
        ("outcome", "personal"),
        ("outcome", "evidence"),
    ],
)
def test_stage_the_actual_task_and_leave_the_news_to_the_speaker(
    monkeypatch, arc, timing, focus
):
    plan = dict(
        lead="Liv",
        world="By the river.",
        direction="Playful",
        custom="",
        friend="Chris",
        public="An evening walk.",
        entry="act",
        design=dict(
            structure=arc,
            handling="act",
            truth="Liv missed the train.",
            resource="A watch.",
            parties="Two old friends.",
        ),
        task_timing=timing,
        task_focus=focus,
        brief="Meet a friend.",
        freedom=20,
    )
    trial = dict(
        timing=timing,
        focus=focus,
        subject="paths",
        question="Which is fastest?",
        result="The hill path.",
    )
    monkeypatch.setattr("studio.storyboard.context", lambda plan: {})
    monkeypatch.setattr("studio.episodes.context", lambda plan: {})
    sequence = order(plan)
    moment = sequence.index("answer") + 1
    square = sequence.index("square") + 1
    finish = completion(plan, trial)
    if timing == "outcome" and focus == "activity":
        assert finish == max(("gate", "stage"), key=sequence.index)
    else:
        assert finish is None
    conversation = focus == "personal" and two_voices(plan)
    if conversation:
        assert learn_criteria_after(plan) == sequence[sequence.index("trial") - 1]
    elif timing == "outcome":
        assert learn_criteria_after(plan) == "answer"
    if focus in ("personal", "evidence"):
        assert trial["question"] not in str(task_context(trial))

    def label_for(key):
        return f"scene_{sequence.index(key) + 1}"

    class Writer:
        def write(self, name, data, prompt, fields, **options):
            if name == "interlude":
                assert conversation
                assert data["subject"] == trial["subject"]
                assert plan["design"]["truth"] not in str(data) and plan[
                    "brief"
                ] not in str(data)
                return {
                    k: dict(
                        opening="Do you like it?",
                        **{
                            f: dict(
                                you="Really?", reply="Yes.", intent="express surprise"
                            )
                            for f in slots
                            if f != "opening"
                        },
                    )
                    for k, slots in fields.items()
                }
            if name == "short_story":
                label = f"scene_{moment}"
                assert data["fixed_scene"][label] == dict(
                    speaker="Liv", reveals=plan["design"]["truth"]
                )
                assert label not in fields
                if finish:
                    assert "three paths" in fields[label_for(finish)]["beat"]
                if conversation:
                    for part in ("gate", "stage"):
                        assert fields[label_for(part)]["company"] == ("together",)
                        assert sequence.index(part) > sequence.index("meeting")
                        assert "beat" not in fields[label_for(part)]
                        assert (
                            "Really?"
                            in data["fixed_dialogue"][label_for(part)]["result"]
                        )
                return {
                    k: dict(
                        place="Hill " + k.split("_")[-1],
                        beat="Walk.",
                        **({"company": "together"} if "company" in v else {}),
                    )
                    for k, v in fields.items()
                }
            if name == "revelation":
                assert two_voices(plan)
                assert data["draft_news"] == plan["design"]["truth"]
                return dict(explanation="I missed the train.")
            if name == "conversation":
                assert "second_reply" not in data
                if two_voices(plan):
                    assert plan["design"]["truth"] not in str(data)
                    assert "explanation" not in fields
                else:
                    assert (
                        data["facts_the_reader_must_learn"] == plan["design"]["truth"]
                    )
                return dict(
                    remark="A bell.",
                    ask="bell",
                    reply="The station is closed.",
                    explanation="I missed the train.",
                    **({} if two_voices(plan) else dict(news="station")),
                )
            assert name in {"opening_scenes", "later_scenes"}
            assert f"part_{moment}" not in fields
            if conversation and name == "opening_scenes":
                assert plan["design"]["truth"] not in str(data)
                assert data["design"]["resource"] == "A watch."
            for key, field in fields.items():
                action = sequence[int(key.split("_")[1]) - 1]
                if action == finish:
                    assert "three paths" in field["result"]
                if action == "stage" and conversation:
                    assert data["outline_in_order"][key]["present"] == "Liv"
                    assert "first" not in field and "result" not in field
            if f"part_{square}" in fields:
                assert not ({"observe", "result"} & fields[f"part_{square}"].keys())
            return {k: dict.fromkeys(v, "You walk.") for k, v in fields.items()}

    writer = Writer()
    board = sketch(writer, plan, trial)
    lines = script(writer, plan, board, trial)
    assert list(lines) == sequence
    assert lines["answer"] == {}
    if conversation:
        for record, slot in [
            ("gate", "result"),
            ("stage", "first"),
            ("stage", "result"),
        ]:
            assert lines[record][slot] == 'You say, "Really?" Liv says, "Yes."'
    props = {}
    exchange(writer, plan, board, lines, props)
    assert props == (
        {"ask": "bell"} if two_voices(plan) else {"ask": "bell", "news": "station"}
    )
    assert lines["answer"] == {"result": 'Liv says, "I missed the train."'}


def test_optional_confidence_can_only_draw_on_events_the_reader_knows():
    class Reader:
        seed = 833

        def write(self, name, data, task, fields, **options):
            assert "train" not in str(data)
            if name == "personal":
                assert data["other_person"] == "Liv"
                return dict(
                    topic="tulip",
                    confidence="I always lose my keys.",
                    reply="I hide mine under the tulip.",
                )
            assert name == "topic"
            assert data["encounter"] == "I always lose my keys."
            return dict(topic="tulip", alternative="keys", detail="train")

    props = dict(ask="sky")
    lines = dict(
        arrival=dict(scene="A cold evening."),
        meeting=dict(scene="Liv smiles.", observe="Hello.", result="You wave."),
        square=dict(observe="The sky is dark.", result="The train runs at dusk."),
        answer=dict(result="I leave on that train."),
    )
    writer = Reader()
    confided = confide(
        writer, {"lead": "Liv", "goal": "Catch the train."}, lines, props
    )
    ground_topics(writer, lines, {"memory": "sunset"}, props, confided, ("Liv",))
    assert props["secret"] == "keys"
    assert (
        lines["meeting"]["confidence"]
        == 'You say, "I always lose my keys." Liv says, "I hide mine under the tulip."'
    )


def test_topic_reuse_or_a_secret_alone_cannot_be_a_parser_collision():
    class Reader:
        def write(self, name, context, task, fields, **opts):
            assert name == "topic"
            return dict(topic="secret", alternative="tide", detail="you")

    props = dict(ask="tide", news="tide", secret="tide")
    lines = dict(
        meeting=dict(confidence="I remember the tide."),
        square=dict(scene="A wave.", observe="The tide.", result="The tide."),
        answer=dict(result="My secret."),
    )
    ground_topics(
        Reader(), lines, {"memory": "tide"}, props, lines["meeting"]["confidence"]
    )
    assert len(set(props.values()) | {"tide"}) == 4
    assert "secret" not in props.values()


def test_only_the_menu_changes_when_a_command_wont_fit():
    class Reader:
        def write(self, name, data, task, fields, **options):
            assert name == "short_choices"
            assert "34" in data["problem"]
            choices = {
                k: {"command": text}
                for k, text in zip(
                    fields,
                    ["Accept the invitation", "Decline the invitation", "Request time"],
                    strict=True,
                )
            }
            options["check"](choices)
            return choices

    answer = dict(
        first=dict(
            command="Accept the invitation to the garden party", price="You agree."
        ),
        second=dict(command="Decline gracefully", price="You decline."),
        third=dict(command="Wait here", price="You pause."),
    )
    menu_commands(Reader(), answer)
    assert answer["first"] == dict(command="Accept the invitation", price="You agree.")
    assert answer["third"] == dict(command="Request time", price="You pause.")


@pytest.mark.parametrize(
    ("source", "ask", "expected"),
    [
        ("a possible duet", "Sing with me?", " Sing with me?"),
        ("a possible duet", "Can I call?", ""),
        ("a possible duet", "We sing together.", ""),
        ("an encore", "Another song?", ""),
        ("Sing a song.", "Sing with me?", ""),
        ("Will we keep in touch?", "Want to stay in touch?", ""),
        ("-", "Another song?", ""),
    ],
)
def test_optional_moment_needs_an_invitation_and_a_quote(source, ask, expected):
    class Reader:
        def write(self, name, data, prompt, fields, **options):
            assert name == "invitation"
            return dict(source=source, ask=ask)

    plan = dict(
        brief="Sing a song. Give us a possible duet. Will we keep in touch?",
        lead="Liv",
        design=dict(opportunity="A duet."),
    )
    choice = dict(command="Call Liv tomorrow", price="Can I call?")
    assert invitation(Reader(), plan, choice) == expected


@pytest.mark.parametrize("asked", [True, False])
def test_last_choices_start_with_exact_actions_decided_from_played_events(asked):
    class Reader:
        def write(self, name, context, task, fields, **opts):
            assert "plane" not in str(context)
            if name == "last_words":
                assert context["my_name"] == "Liv"
                assert context["their_decisions"]["second"] == "Write a letter"
                assert context["my_earlier_words"] == 'Liv says, "I am leaving."'
                assert (
                    context["what_the_other_person_says_to_me"]["first"]
                    == '"Can I call?"'
                )
                assert "protagonist" not in context and "request" not in context
                return dict(first="Of course.", second="Please do.", third="Goodbye.")
            assert context["story"]["finale"]["scene"] == "The last night of summer."
            if name == "decisions":
                # Settle the main decision before offering an optional moment.
                assert "A call." not in str(context)
                assert context["story"]["stage"]["result"] == "The show is over."
                if asked:
                    assert "stakes" not in context
                    assert (
                        context["question_from_the_request"] == "Will we keep in touch?"
                    )
                else:
                    assert "question_from_the_request" not in context
                    assert context["stakes"] == "A connection."
                assert list(fields["first"]) == ["command", "price"]
                labels = dict(
                    fixed="Liv is leaving.",
                    dilemma="How will you stay in touch",
                    first=dict(command="Call Liv tomorrow", price="Can I call?"),
                    second=dict(command="Write a letter", price="I'll write."),
                    third=dict(command="Say goodbye", price="Goodbye."),
                )
                return labels
            assert name == "resolution"
            assert context["decisions"]["first"] == dict(
                already_printed="You call Liv tomorrow.",
                words_from_protagonist='"Can I call?"',
                answer_from_Liv='"Of course."',
            )
            assert "action" not in fields["first"]
            assert "response" not in fields["first"]
            return {k: {"epilogue": "Liv smiles."} for k in fields}

    plan = dict(
        brief="An evening. Will we keep in touch?" if asked else "Perform together.",
        question="Will we keep in touch?",
        unused="A plane ticket.",
        you="One member of a travelling band.",
        world="A theatre.",
        leadRole="Our former manager.",
        custom="",
        lead="Liv",
        design=dict(
            stakes="A connection.",
            opportunity="A call.",
            parties="Liv",
            timeline="Tonight.",
        ),
    )
    endings = settle(
        Reader(),
        plan,
        {
            "answer": {"result": 'Liv says, "I am leaving."'},
            "stage": {"result": "The show is over."},
            "finale": {"scene": "The last night of summer."},
        },
    )
    assert endings["first"]["response"] == '"Of course."'
    assert plan["first"]["command"] == "Call Liv tomorrow"
    assert endings["dilemma"] == "How will you stay in touch?"
    assert endings["first"]["action"] == "You call Liv tomorrow."
    assert endings["second"]["action"] == "You write a letter."
    assert endings["third"]["action"] == "You say goodbye."


def test_only_the_protagonists_early_commitment_is_deferred():
    class Reader:
        def write(self, name, data, task, fields, **options):
            if name == "agency":
                assert data["question_at_end"] == "Should I tell?"
                assert "act_supply" not in data["prior_actions"]
                assert data["prior_actions"]["perform_one"] == "You tell the truth."
                return dict(
                    pending="Tell the truth.",
                    lines={
                        "perform_one": {"judgment": "too soon"},
                        "perform_two": {"judgment": "too soon"},
                        "participate": {"judgment": "still open"},
                    },
                )
            assert name == "defer"
            assert "You tell the truth." not in str(data)
            assert list(fields) == ["perform_one"]
            return {"perform_one": "You set the cup down and meet their gaze."}

    plan = dict(
        brief="A secret.",
        you="A friend.",
        question="Should I tell?",
        world="A theatre.",
        design={"stakes": "Whether to tell the truth."},
        first={"command": "Tell the truth"},
        second={"command": "Keep the secret"},
        third={"command": "Defer the answer"},
        entry="combine",
    )
    lines = dict(
        stage=dict(first="You tell the truth.", result="You push the book away."),
        meeting=dict(result="You introduce yourself."),
        memory=dict(result="You wave."),
    )
    leave_open(Reader(), plan, lines)
    assert lines["stage"] == dict(
        first="You set the cup down and meet their gaze.",
        result="You push the book away.",
    )
    assert lines["meeting"]["result"] == "You introduce yourself."


def test_the_ending_carries_the_action_exactly_once():
    plan = {"lead": "Liv"}
    ending = dict(
        action="You wave goodbye.",
        response="You wave goodbye. Liv waves too.",
        epilogue="You wave goodbye. The train pulls away.",
    )
    finish_choice(ending, plan)
    assert ending == dict(
        action="You wave goodbye. Liv waves too.", epilogue="The train pulls away."
    )
    ending = dict(
        action="You wave goodbye.",
        response="Liv waves too.",
        epilogue="You wave goodbye again through the window.",
    )
    finish_choice(ending, plan)
    assert ending["epilogue"] == "You wave goodbye again through the window."
    for words in ('"I was just leaving."', "I was just leaving."):
        ending = dict(
            action="You wave.", response=words, epilogue="The train pulls away."
        )
        finish_choice(ending, plan)
        assert ending["action"] == 'You wave. Liv says, "I was just leaving."'


def test_edit_cannot_rewrite_command_clue_or_bring_in_an_absent_character():
    class Editor:
        def write(self, name, context, task, fields, **options):
            assert options["deliberate"] and options["tokens"] == 1280
            assert "trial.question" not in fields["edit0"]["line"]
            assert "arrival.scene" not in fields["edit0"]["line"]
            assert "stage.command" not in fields["edit0"]["line"]
            assert "first.action" not in fields["edit0"]["line"]
            assert "dilemma" not in fields["edit0"]["line"]
            assert "first.response" in fields["edit0"]["line"]
            assert context["decisions"]["first"]["command"] == "Play the encore"
            return {
                k: dict(issue="continuity", line=k, replacement=v)
                for k, v in (
                    ("arrival.scene", "You sit on the stage."),
                    ("stage.result", "You sit through the whole performance."),
                    ("stage.scene", "Chris takes the bow."),
                    ("gate.scene", 'Ali says, "Hello!"'),
                    ("trial.question", "Do something else."),
                    ("meeting.scene", "Ali waves from the back row."),
                )
            }

        def report(self, review):
            assert review == {"edits": 1, "reasons": ["continuity"]}

    plan = dict(
        brief="At a concert.",
        design={"structure": "pursuit"},
        first={"command": "Play the encore"},
        second={},
        third={},
        lead="Ali",
        friend="Chris",
        freedom=50,
    )
    board = {key: {} for key in (*ROOMS, "answer")}
    board["stage"] = dict(subject="bow", command="play", then="bow")
    lines = {key: {} for key in board}
    lines["arrival"] = dict(scene="You promised to perform a lost concerto.")
    lines["stage"] = dict(scene="You see the bow.", result="You bow and smile.")
    lines["meeting"] = dict(scene="Ali waves.")
    lines["gate"] = dict(scene="At the exit.", observe="Ali says, 'Hello!'")
    trial = dict(
        reason="Be heard.", question="Which one?", answer="red", result="Music."
    )
    revise(
        Editor(),
        plan,
        board,
        lines,
        trial,
        dict(
            first={
                "action": "You play the encore.",
                "response": "The audience cheers.",
            },
            second={},
            third={},
            dilemma="Now?",
        ),
    )
    assert lines["stage"] == dict(scene="You see the bow.", result="You bow and smile.")
    assert lines["arrival"]["scene"] == "You promised to perform a lost concerto."
    assert lines["meeting"]["scene"] == "Ali waves from the back row."
    assert lines["gate"]["scene"] == "At the exit."
    assert trial["question"] == "Which one?"


def test_reveal_names_the_speaker_and_keeps_the_whole_answer():
    plan = {"lead": "Ali"}
    assert (
        reply(plan, 'You wait. "I heard," Ali says. "I cannot stay."')
        == 'Ali says, "I heard, I cannot stay."'
    )
    plan["perspective"] = {"communication": "signals"}
    assert reply(plan, "I have been waiting.") == 'Ali signals, "I have been waiting."'
    assert reply(plan, "Ali flashes twice.") == "Ali flashes twice."


def test_spoken_lines_preserve_articles_and_close_unfinished_speech():
    assert set(spoken_forms("close eyes", {"scene": "You close your eyes."})) == {
        "close your eyes",
        "close my eyes",
    }
    assert list(
        spoken_forms("rest against wall", {"result": "You rest against the wall."})
    ) == ["rest against the wall"]
    assert not list(spoken_forms("back away", {"result": "You take a step."}))
    assert clean('She says, "Leave!', "Short speech.") == 'She says, "Leave!"'
    assert clean('"Hold on,', "Speech.") == '"Hold on."'
    assert clean('A 6" ruler.', "Subject.") == 'A 6" ruler.'


def test_preparation_does_not_give_away_the_chosen_option():
    trial = dict(
        timing="outcome",
        question="Which one?",
        subject="stones",
        result="A heavy one.",
        answer="right",
    )
    assert task_context(trial) == {
        "timing": "outcome",
        "purpose": "Which one?",
        "compare": "stones",
    }
    assert points_to_choice("Point to the middle stone.")
    assert points_to_choice("You slide the middle book towards her.")
    assert points_to_choice("You reach for the leftmost novel.")
    assert not points_to_choice("You take the right turn.")
    assert not points_to_choice("You pick the right moment to speak.")
    assert not points_to_choice("You point to the sky.")


def test_fix_a_premature_selection_and_another_actor_doing_the_work(monkeypatch):
    class Writer:
        def write(self, name, data, prompt, fields, **kw):
            assert name == "repair_actions"
            assert set(fields) == {"stage.first", "stage.result"}
            with pytest.raises(ValueError):
                kw["check"]({"stage.first": "You choose the middle one."})
            with pytest.raises(ValueError):
                kw["check"]({"stage.result": "Ben opened the box."})
            return {
                "stage.first": "You unpack the samples.",
                "stage.result": "You lift the lid.",
            }

    monkeypatch.setattr("studio.episodes.context", lambda plan: {})
    lines = {
        "stage": {
            "scene": "A box.",
            "first": "You point to the middle stone.",
            "result": "Ben lifts the lid.",
        },
        "trial": {"scene": "The stones."},
        "finale": {"scene": "You point to the middle one."},
    }
    repair_actions(
        Writer(),
        {},
        {"stage": {"command": "unpack", "then": "lift lid"}, "trial": {}, "finale": {}},
        lines,
    )
    assert lines["stage"]["first"] == "You unpack the samples."
    assert lines["stage"]["result"] == "You lift the lid."
    assert lines["finale"]["scene"] == "You point to the middle one."


def test_repeated_beats_get_new_actions_without_changing_the_first_scene(monkeypatch):
    earlier = "You lift the flag. The crowd roars its approval."
    reply = "You whistle and the team runs on."

    class Writer:
        def write(self, name, data, prompt, fields, **kw):
            assert name == "repair_actions"
            assert set(fields) == {"stage.first", "stage.aside"}
            assert data["exchanges"]["stage.first"]["already_done"] == earlier
            # An echo can stay. An exact replay needs a new attempt.
            with pytest.raises(ValueError, match="entire line"):
                kw["check"]({"stage.first": earlier.upper()})
            with pytest.raises(ValueError, match="entire line"):
                kw["check"]({"stage.first": reply, "stage.aside": reply})
            kw["check"]({"stage.first": "You lift the flag. The crowd roars louder."})
            kw["check"]({"stage.first": reply})
            return {"stage.first": reply, "stage.aside": "They cheer your team."}

    monkeypatch.setattr("studio.episodes.context", lambda plan: {})
    lines = {
        "meeting": {"result": earlier, "observe": 'They shout, "Go team!"'},
        "stage": {
            "first": "You raise the flag, the crowd roars its approval.",
            "aside": "They shout, 'Go team!'",
            "result": "You signal to start.",
        },
    }
    repair_actions(
        Writer(),
        {},
        {
            "meeting": {"command": "lift flag"},
            "stage": {"command": "raise flag", "then": "signal"},
        },
        lines,
    )
    assert lines["meeting"]["result"] == earlier
    assert lines["stage"]["first"] == reply
    assert lines["stage"]["aside"] == "They cheer your team."


def test_backtracking_can_show_different_places_after_their_scene(monkeypatch):
    class Writer:
        def write(self, name, data, prompt, fields, **kw):
            assert list(fields) == ["gate.after"]
            return {"gate.after": "Rust clings to the bolts."}

    monkeypatch.setattr("studio.episodes.context", lambda plan: {})
    quiet = "A bird sings somewhere."
    lines = {"meeting": {"later": quiet}, "gate": {"after": quiet}}
    repair_actions(Writer(), {}, {"meeting": {}, "gate": {}}, lines)
    assert lines["meeting"]["later"] == quiet
    assert lines["gate"]["after"] == "Rust clings to the bolts."


@pytest.mark.parametrize("setup", ["scene", "observe"])
def test_repeated_action_in_the_setup_keeps_the_players_payoff(monkeypatch, setup):
    action = "You slide the book toward Liv."

    class Writer:
        def write(self, name, data, prompt, fields, **kw):
            key = f"stage.{setup}"
            assert list(fields) == [key]
            assert data["exchanges"][key]["save_for_after_command"] == action
            with pytest.raises(ValueError, match="set up"):
                kw["check"]({key: action.upper()})
            return {key: "Liv peers at the faded cover."}

    monkeypatch.setattr("studio.episodes.context", lambda plan: {})
    lines = {"stage": {setup: action, "first": action}}
    repair_actions(Writer(), {}, {"stage": {"command": "slide book"}}, lines)
    assert lines["stage"] == {setup: "Liv peers at the faded cover.", "first": action}


def test_orientation_uses_the_players_starting_knowledge():
    class Reader:
        def write(self, name, data, prompt, fields, **kwargs):
            assert name == "first_lines"
            assert (
                data["who_you_are"] == "stowaway"
                and data["how_the_world_works"] == "The ship can talk."
            )
            assert data["starting_facts"] == "I am hiding below deck."
            assert "storm" not in str(data)
            assert "other_person" not in data
            return {
                "opening": "You're a stowaway. The ship can talk. You need to hide."
            }

    plan = dict(
        roles=dict(you="stowaway"),
        you="Below deck.",
        identity="withheld",
        lead="Jack",
        occasion="Docked.",
        public="I am hiding below deck.",
        direction="Light",
        custom="",
        brief="A coming storm.",
        design={"law": "The ship can talk.", "truth": "Storm ahead."},
    )
    opening = dict(scene="A ship.", result="The hull creaks.")
    orient(Reader(), plan, opening)
    assert opening == {
        "scene": "You're a stowaway. The ship can talk. You need to hide.",
        "result": "The hull creaks.",
    }


def test_ground_moves_in_the_protagonists_own_actions():
    assert (
        ground_move("lean rail", "You lean against the rail.")
        == "lean against the rail"
    )
    assert ground_move("crinkleface", "You crinkle your face.") == "crinkle your face"
    assert ground_move("duck sign", "You duck under a sign.") == "duck under a sign"
    assert (
        ground_move("duck under", "You duck under the sign. It swings.")
        == "duck under the sign"
    )
    assert (
        ground_move("press your", "You press your palms and wait.")
        == "press your palms"
    )
    assert ground_move("lean against", "Pat leans against it.") == "lean against"
    assert ground_move("lean rail", "Pat will lean against the rail.") == "lean rail"
    assert ground_move("duck", "You duck under the bridge.") == "duck"


def test_opening_cannot_recall_an_anecdote_told_later():
    plan = {"design": {"structure": "duet"}}
    board = {
        "meeting": {"beat": "Meet Ali."},
        "square": {"beat": "Ali recalls a concert."},
        "answer": {"beat": "Ali admits to missing it."},
        "finale": {"beat": "An important decision."},
    }
    assert upcoming(plan, board, ["meeting"], {}) == ["An important decision."]


def test_second_exchange_can_stay_with_the_lead():
    plan = {
        "lead": "Sam",
        "friend": "Cass",
        "portraits": {"lead": "Sam", "friend": "Cass"},
        "design": {"structure": "duet"},
    }
    assert company(plan, "square", {}) == "Sam"
    assert "Cass" not in str(without_reserve(plan))
    assert plan["portraits"]["friend"] == "Cass"


def test_gestures_keep_the_whole_action_and_reserve_controls_and_travel():
    class Writer:
        def write(self, name, context, task, fields, check, **opts):
            assert name == "actions"
            for bad in ("save", "GO WEST", "menu", "act 1"):
                with pytest.raises(ValueError):
                    check({"participate": dict(command=bad, also=bad)})
            commands = dict(
                participate=dict(command="High-five Adi", also="Greet Adi"),
                perform_one=dict(command="Lean closer", also="Bend forward"),
                perform_two=dict(command="Salute the crowd", also="Take a bow"),
                act_memory=dict(command="Lean back", also="Bend back"),
            )
            check(commands)
            return commands

    plan = dict(entry="act", perspective={"movement": "drift"})
    board = {k: dict(beat="An action.", command="act") for k in ROOMS}
    lines = {
        k: dict(first="Start.", observe="Watch.", result="You act.") for k in board
    }
    board["stage"]["then"] = "wait"
    lines["stage"]["result"] = "You take a bow and the audience cheers."
    approve(Writer(), plan, board, lines)
    assert board["meeting"]["command"] == "high-five adi"
    assert board["stage"]["command"] == "lean closer"
    assert board["stage"]["then"] == "take a bow"
    assert plan["alternatives"] == {
        "perform_one": "bend forward",
        "perform_two": "salute the crowd",
    }


def test_only_matching_dialogue_can_suggest_verbs():
    class Reader:
        def write(self, name, data, task, fields, check, **opts):
            assert name == "actions"
            assert data["moves"]["perform_one"]["intent"] == "tease"
            assert "intent" not in data["moves"]["perform_two"]
            choices = {
                "perform_one": dict(command="tease", also="joke"),
                "perform_two": dict(command="lean rail", also="bend forward"),
            }
            check(choices)
            return choices

    plan = dict(entry="act")
    first = 'You say, "Pink again?"'
    board = {k: {} for k in ROOMS}
    board["stage"] = dict(
        command="tease",
        then="flatter",
        exchange=dict(
            command="tease", then="flatter", first=first, result='You say, "Very nice!"'
        ),
    )
    lines = dict(
        stage=dict(observe="A scarf.", first=first, result="You lean against the rail.")
    )
    approve(Reader(), plan, board, lines)
    assert plan["moves"] == {
        "perform_one": "tease",
        "perform_two": "lean against the rail",
    }


def test_unusual_movements_leave_navigation_and_examine_usable():
    def ok(phrase):
        return available(phrase, CONTROL | {"drift"}, "drift", {"north", "bridge", "n"})

    for action in (
        "look away",
        "look back",
        "drift sideways",
        "lean closer",
        "adjust buoyancy",
        "read the ribbon",
        "set the table",
    ):
        assert ok(action)
    for action in (
        "stand under",
        "bend beneath",
        "reach for",
        "press your",
        "aloud the passage",
        "drift north",
        "drift n",
        "drift bridge",
        "drift to bridge",
        "look at",
        "look around",
        "look",
        "read",
        "menu",
        "save",
        "ask adi",
    ):
        assert not ok(action)


@pytest.mark.parametrize(
    "line", ["Preserve Sara's news.", "Show the exact command.", "Mention the subject."]
)
def test_director_instructions_are_not_narration(line):
    with pytest.raises(ValueError, match="copied the instruction"):
        clean(line, "Describe the reaction.")


def test_writer_sees_the_cast_present_in_each_encounter():
    plan = {"lead": "Sam", "friend": "Cass"}
    assert company(plan, "arrival", {}) is None
    assert company(plan, "square", {}) == "Cass"
    for key in ("meeting", "answer", "finale"):
        assert company(plan, key, {}) == "Sam"
    for key in ("supply", "gate", "stage", "memory", "trial"):
        assert company(plan, key, {}) is None
        assert company(plan, key, {"company": "alone"}) is None
        assert company(plan, key, {"company": "together"}) == "Sam"


def test_single_copied_instruction_inside_a_longer_response():
    directions = "Place the named subject here. Why would you care? One sentence."
    with pytest.raises(ValueError, match="instruction"):
        clean("The pier shakes. Why would you care? It may collapse.", directions)
    assert clean("The pier shakes.", directions) == "The pier shakes."


def sample(arc, combine, together, timing, seed):
    # Reuse actual art / presentation fields. The compiler must adapt scene
    # order, inventory and conversation locations without changing the loader.
    draft = json.loads(Path(__file__).with_name("draft.json").read_text())
    plan, props = draft["plan"], draft["props"]
    plan.update(
        roles={"lead": "partner", "friend": "witness"},
        design={"structure": arc},
        task_timing=timing,
        alternatives=dict(perform_one="turn the dial", perform_two="join in"),
        entry="combine" if combine else "act",
        moves=dict(
            participate="sing with " + plan["lead"].lower(),
            act_memory="read the cover" if together else "flip cover",
            perform_one="tune dial",
            perform_two="play along",
        ),
    )
    plan.pop("cross", None)
    if two_voices(plan) and together:
        plan["perspective"] = {"communication": "signals"}
    if not combine:
        plan["moves"].update(act_supply="polish key", act_gate="swing on rail")
    last = prerequisite(plan, "answer")[0]
    plan["reveal"] = last if together else "meeting"
    props.update(
        ask="music",
        news="concert",
        secret="dream",
        test="tunes",
        item="key",
        keeper="rail",
        souvenir="cover",
        instrument="dial",
        signal="record",
    )
    draft["script"] = {
        key: dict(
            scene=f"Scene at {key}.",
            observe="Closer.",
            result=f"Result of {key}.",
            after="Done.",
            first="Halfway.",
            confidence="My dream.",
        )
        for key in (*ROOMS, "answer")
    }
    if together:
        for k in ("stage", "gate", "memory", "trial"):
            draft["script"][k]["aside"] = "Look at that."
    draft["trial"] = make_trial(
        dict(
            subject="tunes",
            a="fast",
            c="slow",
            b="loud",
            d="quiet",
            display="side by side",
            question="Which tune?",
            reason="We need volume and speed.",
            memory="request",
            result="It worked.",
        ),
        seed,
    )
    assets = json.loads((ROOT / "benchmarks/showcase/romance/game.json").read_text())[
        "assets"
    ]
    disk = Book(draft, seed).assemble(assets)
    assert disk["verbs"]["perform_one"]["phrases"] == ["tune", "turn"]
    assert disk["verbs"]["perform_two"]["phrases"] == ["play along", "join in"]
    assert ("take" in disk["verbs"]) == combine
    assert sum(e["portable"] for e in disk["entities"].values()) == int(combine)
    answer = next(r for r in disk["rules"] if r["id"] == "answered")
    assert answer["room"] == plan["reveal"]
    assert any(q.get("id") == FINISHED[last] for q in answer["when"])
    if two_voices(plan):
        assert "news" not in disk["topics"]
        assert answer["trigger"]["verb"] == "witness"
        phrase = "focus on" if together else "listen to"
        assert disk["verbs"]["witness"]["phrases"][0] == phrase
        assert any(
            phrase.capitalize() + " " + plan["lead"] in r["success"]
            for r in disk["rules"]
        )
    else:
        assert disk["topics"]["news"]["when"][0]["id"] == FINISHED[last]
        assert answer["trigger"]["verb"] == "ask"
    # The editor and the player should learn the reason at the same
    # point. It can motivate an early choice or depend on a late secret.
    record = transcript(
        plan, {k: {} for k in draft["script"]}, draft["script"], draft["trial"]
    )
    expected = ARCS[arc][0] if timing == "preparation" else "answer"
    assert [k for k, v in record.items() if "remember" in v] == [expected]
    assert [
        r["id"] for r in disk["rules"] if record[expected]["remember"] in r["success"]
    ] == [FINISHED[expected]]
    phases = [h["id"] for h in disk["hints"]]
    if timing == "preparation":
        assert phases.index("solved") < phases.index("answered")
    else:
        assert phases.index("solved") > phases.index("answered")
    if two_voices(plan):
        assert "friend" not in disk["entities"]
        partner = disk["entities"]["companion_square"]
        assert partner["name"] == plan["lead"]
        assert partner["visibleWhen"] == disk["entities"]["lead"]["visibleWhen"]
    assert disk["entities"]["companion_finale"]["placement"] == "finale"
    assert disk["entities"]["lead"]["visibleWhen"] == [
        dict(op="fact", id=phases[-3], value=False)
    ]
    return disk


def test_every_arc_with_both_handling_modes_and_reveal_locations():
    cases = [
        sample(*settings, seed)
        for seed, settings in enumerate(
            product(ARCS, (False, True), (False, True), ("preparation", "outcome"))
        )
    ]
    subprocess.run(
        [
            "node",
            "--import",
            "tsx",
            "--input-type=module",
            "-e",
            """
        import {compile} from "@floppy/format";
        import {certify} from "./packages/verify/src/generated.ts";
        import {play} from "./packages/verify/src/proof.ts";
        import {parse} from "@floppy/parser";
        import {step, view} from "@floppy/core";
        import assert from "node:assert/strict";
        import fs from "node:fs";
        for(const candidate of JSON.parse(fs.readFileSync(0,'utf8'))) {
          const loaded = compile(JSON.stringify(candidate));
          if(!loaded.ok) throw Error(JSON.stringify(loaded.errors));
          const g = loaded.game;
          const {routes} = certify(g);
          const path = routes.first;
          assert.equal(Object.keys(routes).length, 6);
          const aliases = {"tune dial":"turn the dial", "play along":"join in", "read the cover":"read cover"};
          assert.equal(play(g,path.map(x=>aliases[x] ?? x)).state.ending,"first");
          const i = path.findIndex(command=>command.startsWith("choose "));
          assert.ok(i > 1);
          const session = play(g,path.slice(0,i));
          for(const bad of ["choose left","choose middle","choose right"].filter(c=>c!==path[i])) {
            const intent = parse(bad, view(g,session.state));
            assert.equal(intent.kind,"act");
            assert.deepEqual(step(g,session.state,intent).state,session.state);
          }
          assert.equal(play(g,path.slice(i),session).state.ending,"first");
        }
        """,
        ],
        cwd=ROOT,
        input=json.dumps(cases),
        check=True,
        text=True,
    )
