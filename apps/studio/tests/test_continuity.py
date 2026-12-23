"""A player can read and talk in many different orders. Keep the roles straight."""

import json
from pathlib import Path

import pytest


from studio.compiler import Book
from studio.continuity import choices, early_exchange
from studio.editing import discovery, encounter, prologue, revelation
from studio.finish import decision_scene, endings
from studio.outline import direction
from studio.scenes import first_act, relationship, reveal
from studio.personal import personal, echoes, align_dialogue
from studio.staging import protect_identity, empty_hands


def story():
    draft = json.loads(Path(__file__).with_name("draft.json").read_text())
    plan = draft["plan"]
    plan.pop("focus")
    plan.update(
        roles={"you": "photographer", "lead": "artist", "friend": "boatman"},
        goal="Meet at the pier.",
        public="Meet at the pier.",
        occasion="A visit to the pier.",
        venue="The pier.",
        instruction="This keeps the glare out.",
        effect="You get the picture.",
        sequence="Draw the curtain then press the shutter. This keeps the glare out.",
        custom="Worst selfie wins.",
        promise="A first date at the pier.",
        question="Shall we meet again?",
        constraints="Both have travel plans.",
        observation="Nora saw the ferry leave.",
        origin="The ticket belongs to Pip.",
        connection="Nora works on the boat.",
        confirmation="The crew have clocked off.",
        payoff="The ferry is gone.",
    )
    draft["three"].update(arrival="A slip of paper.", document="Last departure.")
    return draft


def test_picture_response_preserves_the_original_account():
    disk = story()
    plan = disk["plan"]
    plan.update(lead="Pip", meeting="investigate", memory="I use it for the ferry.")

    class Reader:
        seed = 8

        def write(self, name, context, task, fields, **options):
            if name == "solve_picture":
                return {"choice": "ambiguous"}
            if name == "dialogue":
                assert "memory" not in context and "reply" not in fields
                assert "I use it for the ferry." not in json.dumps(context)
            return dict.fromkeys(fields, "I did something else.")

    scene = relationship(Reader(), plan, disk["props"], disk["one"])
    assert scene["reply"] == 'Pip says, "I use it for the ferry."'
    assert plan["memory"] not in scene["exchange"]

    plan["memory"] = "I see Pip's old badge. He kept it after the voyage."
    scene = relationship(Reader(), plan, disk["props"], disk["one"])
    assert "Pip's" not in scene["reply"]
    assert disk["props"]["topics"]["true"] in scene["reply"]


def test_only_choose_a_second_encounter_when_it_fits_the_pitch():
    class Reader:
        def __init__(self, seed, option):
            self.seed = seed
            self.option = option

        def write(self, name, context, task, fields, **options):
            assert name == "direction"
            assert self.option in fields["alternative"]
            return {"meeting": "join", "alternative": self.option}

    def choose(seed, option):
        result = direction(Reader(seed, option), "A visit to a farm.", {"lead": "Ana"})
        assert "alternative" not in result
        return result["meeting"]

    assert {choose(seed, "none") for seed in range(20)} == {"join"}
    assert {choose(seed, "witness") for seed in range(20)} == {"join", "witness"}
    assert choose(42, "witness") == choose(42, "witness")


def test_puzzle_motives_reach_the_scenes_that_explain_them():
    disk = story()
    plan = disk["plan"]
    contexts = {}

    class Reader:
        def write(self, name, context, task, fields, **options):
            contexts[name] = context
            return dict.fromkeys(fields, "News")

    writer = Reader()
    disk["three"] = revelation(writer, disk)
    reveal(writer, disk)
    decision_scene(writer, disk)

    # The lead can point us to the device without knowing the final puzzle.
    assert contexts["reckoning"]["reason"] == plan["reason"]
    assert "testReason" not in contexts["reckoning"]
    assert contexts["recognition"]["next_sentence"] == plan["observation"]
    assert "confirmation" not in contexts["recognition"]
    assert disk["three"]["show"].endswith(plan["observation"])
    assert disk["three"]["ask"].endswith(plan["confirmation"])
    assert contexts["reckoning"]["whatYouJustHeard"] == disk["three"]["ask"]
    assert "testReason" not in contexts["recognition"]
    assert contexts["revelation"]["reason"] == plan["reason"]
    assert "discovery" not in contexts
    assert disk["three"]["second"] == plan["effect"]
    assert contexts["revelation"]["testReason"] == plan["testReason"]
    assert contexts["revelation"]["history"]["conversation"] == disk["three"]["ask"]
    assert (
        contexts["final_scene"]["events"]["what_happened_next"]
        == disk["three"]["second"]
    )
    assert contexts["final_scene"]["payoff"] == plan["payoff"]
    assert contexts["final_scene"]["events"]["greeting"] == disk["one"]["talk"]


def test_only_report_observable_evidence_after_the_two_step_operation():
    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "revelation"
            assert "brief" not in context and "proposal" not in context
            assert "second" not in fields
            return dict.fromkeys(fields, "Someone claims the shelf is empty.")

    disk = story()
    disk["plan"]["effect"] = "The shelf holds two tickets."
    reveal(Reader(), disk)
    assert disk["three"]["second"] == "The shelf holds two tickets."


def test_meeting_cannot_transfer_an_object_reserved_for_the_picture_puzzle():
    assert early_exchange("You hand Pip the brass bell.", "bell")
    assert early_exchange("Pip gives you the bell.", "brass bell")
    assert not early_exchange("Pip keeps the bell in one hand.", "bell")
    assert not early_exchange("Pip waves without handing over the bell.", "bell")
    assert not early_exchange("You hand over a bellows.", "bell")
    assert not early_exchange("Pip passes the door. A bell rings.", "bell")
    disk = story()
    disk["props"]["token"] = "brass bell"

    class Reader:
        def write(self, name, context, task, fields, **options):
            return dict(
                entrance="Pip is here.",
                invitation="Shall we talk?",
                activity="You hand over the bell.",
                quip="What about the tide?",
            )

    result = encounter(Reader(), disk["plan"], disk["props"], disk["one"])
    assert "bell" not in result["exchange"]
    assert result["activity"] in result["exchange"]
    assert "What about the tide?" in result["exchange"]


def test_first_exchange_uses_the_final_room_and_the_revised_activity():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    plan.update(
        meeting="investigate", scene="Obsolete location.", activity="Compare our maps."
    )
    props["places"]["meeting"] = "The Jetty"
    props["secret"] = "tide"

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "encounter"
            assert context["activity"] == "Compare our maps."
            assert context["meetingPlace"] == "The Jetty"
            assert context["left_elsewhere"] == {
                props["souvenir"]: props["places"]["memory"]
            }
            assert "Obsolete" not in json.dumps(context)
            return dict(
                entrance="Pip is here.",
                invitation="Did you get my note?",
                activity="The two maps overlap.",
                quip="Has the tide turned?",
            )

    result = encounter(Reader(), plan, props, disk["one"])
    assert "tide" in result["invitation"]
    assert "Has the tide turned?" in result["exchange"]
    disk["one"]["letter"] = '"Has the tide turned?"'
    result = encounter(Reader(), plan, props, disk["one"])
    assert result["exchange"] == "The two maps overlap."


def test_observers_can_report_a_call_without_claiming_to_be_the_sender():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    plan.update(
        meeting="investigate",
        entry="traverse",
        encounter="A complete stranger.",
        portraits={"lead": "A tall stranger."},
        perspective={"communication": "signals"},
        lead="Pip",
        friend="Nora",
        device="ridge",
    )
    props["secret"] = "call"

    class Reader:
        def write(self, name, context, task, fields, **options):
            if name == "encounter":
                scene = dict(
                    entrance="You see Pip.",
                    invitation="Was that mine?",
                    activity="You move closer.",
                    quip="I know that sound.",
                )
                options["check"](scene)
                with pytest.raises(ValueError, match="entrance"):
                    options["check"](dict(scene, entrance="I have never met Pip."))
                return scene
            if name == "recognition":
                return dict(news="That is our family.", topic="ferry")
            assert name == "reckoning"
            return dict(order="Find our family at the ridge.")

    meeting = encounter(Reader(), plan, props, disk["one"])
    assert "notice about the call" in meeting["invitation"]
    assert "I know that sound." in meeting["exchange"]
    result = revelation(Reader(), disk)
    assert "our family" not in result["show"] + result["order"]
    assert "ridge" in result["order"]
    assert result["show"].endswith(plan["observation"])


def test_last_puzzle_response_uses_the_actual_answer_and_document():
    class Reader:
        def write(self, name, context, task, fields, **options):
            assert "solved" not in fields
            assert "found" not in context.get("history", {})
            return dict.fromkeys(fields, "The surface shines.")

    for kind, answer in [("symbols", "owl"), ("clock", "11"), ("combination", "401")]:
        disk = story()
        disk["plan"]["trial"] = kind
        disk["trial"]["answer"] = answer
        disk["three"] = revelation(Reader(), disk)
        reveal(Reader(), disk)
        result = disk["three"]["solved"]
        assert answer in result
        assert disk["props"]["decision"] in result
        assert answer not in disk["three"]["link"]


def test_early_speakers_and_later_memory():
    disk = story()
    disk["plan"].update(lead="Pip", meeting="investigate")
    disk["plan"]["turn"] = "A confidential development."
    disk["plan"]["brief"] = "A confidential development."
    disk["plan"]["leadRole"] = "A confidential development."
    disk["one"]["letter"] = '"Look at the compass."\nA law we must obey.'

    class Reader:
        def write(self, name, context, task, fields, **options):
            if name == "confidence":
                assert "confidential" not in json.dumps(context) + task
                return dict(
                    confession="I lost my compass last year.",
                    reply="Here, take mine.",
                    aside="Have you read my message?",
                    guess="North, I guess.",
                )
            assert name == "echoes"
            assert "Here, take mine." in json.dumps(context)
            return dict(
                first="North, then?", second="Goodbye, explorer.", third="Keep it."
            )

    personal(Reader(), disk)
    echoes(Reader(), disk)
    assert disk["one"]["letter"].endswith("A law we must obey.")
    assert (
        disk["two"]["confide"]
        == 'You say, "I lost my compass last year."\nPip says, "Here, take mine."'
    )
    assert disk["one"]["ask"] == 'Nora says, "North, I guess."'
    endings = [disk["endings"][k]["callback"] for k in ("first", "second", "third")]
    assert len(set(endings)) == 3
    assert all(t.startswith("You remember") for t in endings)


def test_withheld_identity_is_protected_in_hints_inventory_and_early_dialogue():
    disk = story()
    disk["plan"].update(
        identity="withheld", lead="Pip", occasion="An unexpected visitor."
    )
    disk["one"].update(
        opening="You are alone. Pip waves.",
        request="When Pip turns the handle, the bells will ring.",
        item="The holder says PIP in tiny letters.",
        letter='"Pip was here."',
        talk="I saw an artist on the balcony.",
        friendMemory="Pip showed me a portrait.",
    )
    protect_identity(disk)
    page = disk["one"]
    assert all(
        "pip" not in text.lower() and "artist" not in text.lower()
        for k, text in page.items()
        if k != "friendMemory"
    )
    assert "Pip" in page["friendMemory"]
    book = Book(disk, 7)
    book.opening()
    assert "pip" not in json.dumps(book.hints).lower()
    book.relationship()
    rules = {r["id"]: r for r in book.rules}
    assert "pip" not in rules["read_note"]["success"].lower()
    assert "TELL PIP ABOUT COMPASS" in rules["met"]["success"]
    assert book.topics["acquaintance"]["when"][0]["id"] == "met"


def test_known_lead_is_available_from_the_note_even_in_a_surprise_setting():
    disk = story()
    disk["plan"].update(
        identity="known", lead="Pip", brief="An intruder on Christmas Eve."
    )
    disk["one"]["letter"] = "Pip sends a message."
    protect_identity(disk)
    book = Book(disk, 7)
    book.opening()
    assert book.topics["acquaintance"]["when"][0]["id"] == "introduced"
    assert "Pip" in disk["one"]["letter"]


def test_revised_witness_cannot_change_speakers_or_use_an_absent_topic():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    for words in (
        "Nora looks at Pip.",
        "Pip gave the ship to Nora.",
        "I saw you board the ferry.",
        "I saw your ship leave.",
        "It was you, Pip. You did it!",
        "I went out. Pip, that was a mistake.",
    ):
        result = discovery(plan, props, dict(news=words, topic="keys"))
        assert result["topic"] == "truth"
        assert not result["show"].startswith("Nora says")
        assert result["show"].endswith(plan["observation"])
        assert plan["turn"] not in result["show"]
    result = discovery(plan, props, dict(news="Pip took the ship.", topic="ship"))
    assert result == {
        "show": 'Nora says, "Pip took the ship."\n' + plan["observation"],
        "topic": "ship",
    }
    for topic in ("pip", "compass", "whale"):
        assert (
            discovery(plan, props, dict(news=f"I saw the {topic}.", topic=topic))[
                "topic"
            ]
            == "truth"
        )


def test_second_interview_is_the_exact_account_used_to_design_the_puzzles():
    disk = story()
    disk["plan"].update(lead="Pip", friend="Nora")

    class Reader:
        def write(self, name, *args, **kwargs):
            if name == "recognition":
                return dict(
                    news="I saw the boat.", topic="boat", answer="Nora, you were right."
                )
            assert name == "reckoning"
            return dict(order="Try the next room.")

    result = revelation(Reader(), disk)
    assert 'Nora says, "I saw the boat."' in result["show"]
    assert result["show"].endswith(disk["plan"]["observation"])
    assert result["ask"].endswith(disk["plan"]["confirmation"])
    assert "you were right" not in result["ask"]


def test_edited_props_follow_the_actual_actions():
    disk = story()
    disk["plan"]["entry"] = "show"

    disk["plan"]["turn"] = "A confidential development."

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert "confidential" not in json.dumps(context) + task
            if name == "prologue":
                return dict(opening="You are outdoors.", letter="Hello.")
            assert name == "opening"
            assert "show the coin to Milo" in task
            return dict(
                ally="Nora waits.",
                talk="Hi!",
                friendMemory="In the rain.",
                find="A coin is here.",
                take="You lift it.",
                item="It's old.",
                gate="Milo greets you.",
                request="Show me the coin.",
                opened="You show Milo the coin.",
                after="It's open.",
            )

    text = first_act(Reader(), disk["plan"], disk["props"])
    assert text["find"] == "A coin is here."
    assert text["opened"] == "You show Milo the coin."


def test_witness_uses_only_unambiguous_references_already_in_the_story():
    disk = story()
    disk["plan"].update(
        lead="Pip",
        friend="Ivy",
        leadRole="A chef.",
        turn="Pip forgot her secret recipe.",
        scene="She did it twice.",
        activity="She burned the cake.",
        memory="",
    )
    disk["one"].update(
        talk='Ivy says, "She always burns the cake."',
        ask='Ivy says, "He likes you."',
        friendMemory='Ivy says, "We made a mess."',
    )

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "witness_names" and list(context) == ["ask"]
            assert "secret" not in json.dumps(context) + task
            assert "she/her/hers" in task
            answer = {"ask": "She likes you."}
            options["check"](answer)
            return answer

    align_dialogue(Reader(), disk)
    assert disk["one"]["ask"] == 'Ivy says, "She likes you."'
    assert disk["one"]["talk"] == 'Ivy says, "She always burns the cake."'
    # Don't spend a call on an unambiguous line, or guess from a mixed cast.
    align_dialogue(None, disk)
    disk["plan"]["memory"] = "He left the key."
    disk["one"]["ask"] = 'Ivy says, "He likes you."'
    align_dialogue(None, disk)


def test_first_room_cannot_grant_a_later_pickup():
    disk = story()
    disk["plan"].update(brief="A cold evening with a dog.")
    disk["props"].update(item="brass key", token="wool scarf")
    disk["one"]["opening"] = "You arrive at the dock, clutching a borrowed scarf."

    class Reader:
        owner = "dog"
        opening = "On the dock you see a dog shaking rain from a borrowed scarf."

        def write(self, name, context, task, fields, **options):
            assert name == "empty_hands"
            assert context["later"] == ["brass key", "wool scarf"]
            assert "looking for a borrowed scarf" in context["opening"]
            return {"owner": self.owner, "opening": self.opening}

    reader = Reader()
    empty_hands(reader, disk)
    assert disk["one"]["opening"] == reader.opening
    empty_hands(None, disk)
    for reader.opening in (
        "You clutch the scarf as a dog runs by.",
        "A dog sleeps in the snow.",
        "You wait for the wrong stranger.",
    ):
        disk["one"]["opening"] = "You arrive at the dock, clutching a borrowed scarf."
        empty_hands(reader, disk)
        assert "looking for a borrowed scarf" in disk["one"]["opening"]
    for line in (
        "You hold your breath. A scarf floats downriver.",
        "You see a dog wearing a scarf.",
    ):
        disk["one"]["opening"] = line
        empty_hands(None, disk)
        assert disk["one"]["opening"] == line


def test_opening_edit_does_not_name_the_person_outside():
    disk = story()
    disk["plan"].update(identity="withheld", lead="Pip", brief="Pip comes home.")
    disk["props"].update(item="key", token="scarf")
    disk["one"]["opening"] = "You grasp the key."
    empty_hands(None, disk)
    assert disk["one"]["opening"] == "You seek the key."


def test_prologue_sees_original_incident_without_the_hidden_identity_or_solution():
    disk = story()
    plan = disk["plan"]
    plan.update(
        identity="withheld",
        lead="Pip",
        brief="A storm stops the train. A figure waves. Pip is the visitor.",
        public="A storm stops the train. A figure waves.",
        occasion="A storm has stopped the last train.",
        turn="The butler did it.",
    )

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert context["occasion"] == self.expected
            assert context["starting_location"] == disk["props"]["places"]["arrival"]
            assert "meeting" not in context
            text = json.dumps(context) + task
            assert "Pip" not in text and "butler" not in text
            assert "compass" in task
            return dict(
                opening="The last train is cancelled. A figure waves.",
                letter="Keep your compass.",
            )

    reader = Reader()
    reader.expected = "A storm stops the train. A figure waves."
    scene = prologue(reader, plan, disk["props"])
    assert "train" in scene["opening"]
    # A misclassified line must not give away the name or occupation.
    reader.expected = plan["occasion"]
    for leak in ("Pip waves.", "The artist is waiting."):
        plan["public"] = "A storm stops the train. " + leak
        prologue(reader, plan, disk["props"])
    assert scene["letter"] == '"Keep your compass."'


def test_observation_at_the_end_does_not_inherit_a_premature_solution():
    disk = story()
    disk["plan"]["entry"] = "traverse"

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "final_scene"
            assert "payoff" not in context
            assert disk["three"]["ask"] in context["events"].values()
            return dict(arrival="A ridge.", document="A trail of fine dust.")

    decision_scene(Reader(), disk)
    assert disk["three"]["document"] == "A trail of fine dust."


def test_possible_futures_are_separate_from_the_choices_the_player_sees():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    plan.update(entry="traverse", cross="pass")
    observation = "Three safe paths remain."
    need = "The travelers need shelter before nightfall."
    disk["three"]["document"] = observation
    futures = {
        "first": "We return home.",
        "second": "We settle here.",
        "third": "We join the visitors.",
    }

    class Reader:
        def write(self, name, context, task, fields, **options):
            if name == "endings":
                assert context["cannot_change"] == plan["fixed"]
                assert context["must_resolve"] == need
                assert set(context["commitments"]) == set(futures)
                assert all(need in f["epilogue"] for f in fields.values())
                return {
                    k: dict(
                        title=k,
                        action="You move on.",
                        epilogue=future,
                    )
                    for k, future in futures.items()
                }
            assert name == "decision"
            assert context["last_observation"] == observation
            assert "last_document" not in context
            assert list(fields) == ["need", "fixed", "futures", *futures]
            assert fields["futures"].keys() == futures.keys()
            results = {
                k: dict(command=v, outcome="Choose a path.", intent="I can help.")
                for k, v in zip(
                    futures, ["Head back", "Stay here", "Meet newcomers"], strict=True
                )
            }
            results["need"] = need
            results["fixed"] = "The cliff stays in place."
            results["futures"] = futures
            options["check"](results)
            return results

    choices(Reader(), plan, props, scenes=disk)
    assert plan["fixed"] == "The cliff stays in place."
    assert "futures" not in plan
    ending = endings(Reader(), disk)
    assert need not in json.dumps(ending)
    for key, future in futures.items():
        assert future in ending[key]["epilogue"]
        assert plan[key]["outcome"] == "Choose a path. " + future
        assert plan[key]["price"] == "I can help."


def test_promises_survive_through_confirmation_in_any_setting():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    invitation = "I still want a rematch. How about you?"
    disk["three"]["document"] = invitation
    disk["two"]["confide"] = "A private detail."
    promises = {}

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert "private detail" not in json.dumps(context)
            if name == "decision":
                assert context["last_document"] == invitation
                result = {
                    k: dict(command=v, intent=f"You choose {v}.", outcome=f"After {v}.")
                    for k, v in zip(
                        fields, ["Try again", "Offer peace", "Leave town"], strict=True
                    )
                }
                options["check"](result)
                return result
            assert name == "endings"
            assert context["must_resolve"] == plan["question"]
            assert context["last_scene"][1] == invitation
            for key, entry in context["commitments"].items():
                promises[key] = entry["price"]
                assert entry["command"] in fields[key]["action"]
                assert entry["price"] in fields[key]["epilogue"]
                assert entry["outcome"] in fields[key]["epilogue"]
            return {
                k: dict(
                    title=k,
                    action="You move.",
                    epilogue="You walk home.",
                    resolution="You agree to meet tomorrow.",
                    closing="She waves from the window.",
                )
                for k in fields
            }

    reader = Reader()
    choices(reader, plan, props, scenes=disk)
    disk["endings"] = endings(reader, disk)
    # Optional callbacks are attached after every unconditional ending.
    for key in promises:
        disk["endings"][key]["callback"] = "Remember?"
    book = Book(disk, 7)
    book.finale()
    menu = next(r["success"] for r in book.rules if r["id"] == "decided")
    assert menu.startswith(f'"{invitation}"')
    assert len(promises) == 3
    for key, promise in promises.items():
        assert book.endings[key]["title"] == key
        assert (
            book.endings[key]["epilogue"]
            == "You walk home. You agree to meet tomorrow. She waves from the window."
        )
        assert promise in menu
        assert promise in book.endings[key]["confirm"]


def test_open_choice_uses_the_mandatory_dialogue_not_the_draft_or_confidence():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    plan.update(
        turn="The polar bear wrote it.",
        revelations=["The sender is planning a journey."],
        custom="Irene always says goodbye twice.",
        dilemma="A contract has arrived.",
    )
    disk["two"]["confide"] = "I am a dangerous spy."
    disk["three"].update(
        show="The ticket belongs to Irene.",
        ask='Irene says, "I am leaving."',
        second="The film shows the night train.",
    )

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "decision"
            assert options["deliberate"]
            assert "after_the_news" in context
            assert plan["revelations"][0] not in json.dumps(context)
            public = context["what_you_have_seen"]
            assert public["discovery"] == "The ticket belongs to Irene."
            assert public["opening"] == disk["one"]["opening"]
            assert public["conversation"] == disk["three"]["ask"]
            assert public["what_happened_next"] == disk["three"]["second"]
            raw = json.dumps(context)
            for hidden in ("polar bear", "contract has arrived", "dangerous spy"):
                assert hidden not in raw
            result = {
                k: dict(
                    command=action,
                    intent="You miss the train.",
                    outcome="You walk home.",
                )
                for k, action in zip(
                    fields, ["Stay here", "Leave alone", "Travel together"], strict=True
                )
            }
            options["check"](result)
            return result

    choices(Reader(), plan, props, scenes=disk)
    assert plan["third"]["command"] == "Travel together"


def test_premise_reuses_visible_excerpts_verbatim():
    from studio.outline import read_pitch

    opening = "The bell rings twice."
    later = "The signal comes from your former mentor."

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "premise"
            assert context["pitch_in_order"]["0"] == opening
            assert context["pitch_in_order"]["1"] == later
            return dict(
                visibility={"0": "known", "1": "later", "2": "instruction"},
                limits={"0": "keep", "1": "keep", "2": "other"},
                invent_rule="none",
                occasion="A sound in the tower.",
                subject="The bell.",
            )

    record = read_pitch(Reader(), f"{opening} {later}\nKeep it funny.")
    assert record["public"] == opening
    assert record["revelations"] == [later]
    assert record["constraints"] == f"{opening} {later}"
    assert "limits" not in record
    assert record["rule_request"] == ""
    assert record["subject"] == "bell"


def test_identifying_mark_is_legible_on_the_main_path():
    disk = story()
    disk["two"]["present"] = "The drive bears a painted anchor."
    book = Book(disk, 7)
    book.relationship()
    pickup = next(r for r in book.rules if r["id"] == "trusted")
    assert disk["two"]["present"] in pickup["success"]
    assert disk["two"]["carry"] in pickup["success"]


def test_repeated_names_in_commitments_are_rejected_after_normalisation():
    import pytest

    disk = story()

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "decision"
            entries = {
                k: {"command": cmd}
                for k, cmd in zip(
                    fields, ("Find Liv", "Find Lív!", "Hire a car"), strict=True
                )
            }
            options["check"](entries)

    with pytest.raises(ValueError, match="twice"):
        choices(Reader(), disk["plan"], disk["props"], scenes=disk)


def test_inventing_a_rule_requires_an_explicit_sentence_in_the_pitch():
    from studio.outline import treatment

    class Writer:
        seed = 120
        requested = False

        def write(self, name, context, task, fields, **options):
            if name == "premise":
                assert fields["invent_rule"] == ("none", "0", "1")
                return dict(
                    visibility={"0": "known", "1": "instruction"},
                    limits={"0": "other", "1": "other"},
                    invent_rule="1" if self.requested else "none",
                    roles=dict(you="gardener", lead="teacher", friend="cook"),
                    subject="garden",
                )
            assert name == "treatment"
            assert context["constraints"] == context["pitch"]
            result = dict(
                you="gardener",
                lead="Beth",
                leadRole="teacher",
                friend="James",
                friendRole="cook",
            )
            if self.requested:
                assert "Invent a rule for entering." in fields["custom"]
                result["custom"] = "Everyone entering must bring a seed."
            else:
                assert "custom" not in fields
            options["check"](result)
            return result

    writer = Writer()
    assert treatment(writer, "The garden is shut. Keep it realistic.")["custom"] == ""
    writer.requested = True
    assert (
        treatment(writer, "The garden is shut. Invent a rule for entering.")["custom"]
        == "Everyone entering must bring a seed."
    )
