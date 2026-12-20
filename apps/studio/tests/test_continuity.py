"""A player can read and talk in many different orders. Keep the roles straight."""

import json
from pathlib import Path


from studio.compiler import Book
from studio.continuity import choices
from studio.editing import revelation
from studio.finish import edit_date_outcomes, label_choices, reprise
from studio.scenes import endings, reveal
from studio.personal import icebreaker, personal, align_date_dialogue
from studio.voices import discovery
from studio.staging import visitor, stage_business, empty_hands


def story():
    return json.loads(Path(__file__).with_name("draft.json").read_text())


def test_puzzle_motives_reach_the_scenes_that_explain_them():
    disk = story()
    plan = disk["plan"]
    plan.update(custom="Worst selfie wins.", promise="A first date at the pier.")
    contexts = {}

    class Reader:
        def write(self, name, context, task, fields, **options):
            contexts[name] = context
            return dict.fromkeys(fields, "News")

    writer = Reader()
    disk["three"] = reveal(writer, plan, disk["props"], disk["one"], disk["two"])
    revelation(writer, disk)
    reprise(writer, disk)

    # The lead can point us to the device without knowing the final puzzle.
    assert contexts["reckoning"]["reason"] == plan["reason"]
    assert "testReason" not in contexts["reckoning"]
    for stage in ("revelation", "second_look"):
        assert contexts[stage]["reason"] == plan["reason"]
        assert contexts[stage]["testReason"] == plan["testReason"]


def test_early_speakers_and_later_memory():
    disk = story()
    disk["plan"].update(focus="first date", lead="Pip", meeting="investigate")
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
    assert disk["one"]["letter"].endswith("A law we must obey.")
    assert (
        disk["two"]["confide"]
        == 'You say, "I lost my compass last year."\nPip says, "Here, take mine."'
    )
    assert disk["one"]["ask"] == 'Nora says, "North, I guess."'
    endings = [disk["endings"][k]["callback"] for k in ("first", "second", "third")]
    assert len(set(endings)) == 3
    assert all(t.startswith("You remember") for t in endings)


def test_reunion_delays_the_visitors_identity():
    disk = story()
    disk["plan"].update(
        focus="reunion",
        brief="Christmas Eve 2026. A mix-up at the airport. You see a visitor on the doorbell camera.",
        lead="Pip",
    )
    disk["one"]["request"] = "When Pip turns the handle, the bells will ring."

    class Reader:
        def write(self, name, context, task, fields, **options):
            return dict(
                arrival="Pip sits on your sofa.", talk="Your brother Pip is here."
            )

    visitor(Reader(), disk)
    page = disk["one"]
    assert all(
        word in page["opening"]
        for word in ("2026", "Christmas Eve", "airport", "doorbell camera")
    )
    assert not any("Pip" in page[k] for k in ("opening", "request", "talk"))
    book = Book(disk, 7)
    book.opening()
    book.relationship()
    rules = {r["id"]: r for r in book.rules}
    assert "PIP" not in rules["read_note"]["success"]
    assert "TELL PIP ABOUT COMPASS" in rules["met"]["success"]
    assert book.topics["acquaintance"]["when"][0]["id"] == "met"


def test_unknown_intruder_is_also_a_surprise_in_the_hints_and_inventory():
    disk = story()
    disk["plan"].update(
        focus="investigation",
        brief="I'm home alone at Christmas 2026. Someone is trying to break in.",
        lead="Pip",
    )
    disk["one"].update(
        item="The holder says PIP in tiny letters.", letter='"Pip was here."'
    )

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert "alone" in context["must_include"]
            return dict(
                arrival="You see your brother outside.", talk="Your brother is here."
            )

    visitor(Reader(), disk)
    page = disk["one"]
    assert "2026" in page["opening"] and "alone" in page["opening"]
    assert all("brother" not in page[k] for k in ("talk", "opening"))
    assert "pip" not in page["item"].lower()
    book = Book(disk, 7)
    book.opening()
    assert "pip" not in json.dumps(book.hints).lower()
    book.relationship()
    rules = {r["id"]: r for r in book.rules}
    assert "pip" not in rules["read_note"]["success"].lower()
    assert "TELL PIP ABOUT COMPASS" in rules["met"]["success"]


def test_icebreaker_preserves_the_parser_hook_and_the_two_speakers():
    disk = story()
    disk["plan"].update(lead="Pip", turn="Spoiler", brief="Spoiler")

    class Reader:
        note = "I brought a compass. I'm still lost."

        def write(self, name, context, task, fields, **options):
            assert "Spoiler" not in json.dumps(context) + task
            return dict(
                message=self.note, reply="I walked in circles.", guess="You're smiling."
            )

    reader = Reader()
    icebreaker(reader, disk)
    assert disk["one"]["letter"] == '"' + reader.note + '"'
    assert disk["one"]["ask"] == 'Nora says, "You\'re smiling."'
    assert disk["two"]["wonder"] == 'Pip says, "I walked in circles."'
    expected = json.dumps(disk)
    for reader.note in ("I bought a map.", "Remember our compass?"):
        icebreaker(reader, disk)
        assert json.dumps(disk) == expected


def test_revised_witness_cannot_change_speakers_or_use_an_absent_topic():
    disk = story()
    disk["plan"]["custom"] = "One last photograph before closing."
    old = disk["three"]
    old.update(topic="ghost", show='Nora says, "Pip accepted a job in Oslo."')

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "breaking_news"
            return dict(
                witness="Nora looks at Pip.",
                subject="keys",
                challenge="Why?",
                reply="Look.",
            )

    discovery(Reader(), disk)
    assert old["show"] == 'Nora says, "Pip accepted a job in Oslo."'
    assert old["topic"] == "truth"
    old["show"] = 'Nora says, "Pip gave the ship to Nora."'
    discovery(Reader(), disk)
    assert not old["show"].startswith("Nora says")
    assert old["show"].endswith(disk["plan"]["turn"])
    old["show"] = 'Nora says, "It was you, Pip. You did it!"'
    discovery(Reader(), disk)
    assert old["show"].endswith(disk["plan"]["turn"])


def test_edited_props_follow_the_actual_actions():
    disk = story()
    disk["plan"].update(device="photo booth")
    disk["two"]["carry"] = 'Pip says, "She asks you to show Nora the drive."'
    disk["three"]["first"] = "The curtain slides back, revealing a mirror."

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "blocking"
            return dict(
                ally="Nora waits.",
                find="A coin is here.",
                take="You lift it.",
                item="It's old.",
                opened="You show Milo the coin.",
                after="It's open.",
                later="Pip leans on the railing.",
            )

    stage_business(Reader(), disk)
    assert "She asks" not in disk["two"]["carry"]
    assert "Nora" in disk["two"]["carry"]
    assert "glare disappears" in disk["three"]["first"]
    assert disk["two"]["later"] == "Pip leans on the railing."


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

    align_date_dialogue(Reader(), disk)
    assert disk["one"]["ask"] == 'Ivy says, "She likes you."'
    assert disk["one"]["talk"] == 'Ivy says, "She always burns the cake."'
    # Don't spend a call on an unambiguous line, or guess from a mixed cast.
    align_date_dialogue(None, disk)
    disk["plan"]["memory"] = "He left the key."
    disk["one"]["ask"] = 'Ivy says, "He likes you."'
    align_date_dialogue(None, disk)


def test_first_room_cannot_grant_a_later_pickup():
    disk = story()
    disk["plan"].update(focus="first date", brief="A cold evening with a dog.")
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
    disk["plan"].update(focus="reunion", lead="Pip", brief="Pip comes home.")
    disk["props"].update(item="key", token="scarf")
    disk["one"]["opening"] = "You grasp the key."
    empty_hands(None, disk)
    assert disk["one"]["opening"] == "You seek the key."


def test_keep_the_visitor_unknown_while_restoring_the_incident():
    disk = story()
    disk["plan"].update(
        focus="reunion",
        lead="Pip",
        brief="A storm has stopped the last train.",
        opening="The last train was cancelled. Pip waits in the garden.",
    )

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert context["original_incident"] == "The last train was cancelled"
            return {
                "arrival": "The last train is cancelled. A figure waves.",
                "talk": "Did you see it?",
            }

    visitor(Reader(), disk)
    assert "train" in disk["one"]["opening"]


def test_first_date_invitation_and_promises_survive_through_confirmation():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    plan.update(focus="first date", custom="Worst selfie wins.", promise="A first date.")
    invitation = "I still want a rematch. How about you?"
    promises = {}

    class Reader:
        def write(self, name, context, task, fields, **options):
            if name == "date_outcomes":
                assert "private detail" not in json.dumps(context)
                assert context["already_discussed"] == disk["three"]["ask"]
                edited = {"invitation": invitation}
                for key, reply in context["replies"].items():
                    assert reply["promise"] == promises[key]
                    assert reply["action"] == disk["endings"][key]["action"]
                    assert reply["illustration"] == disk["endings"][key]["visual"]
                    edited[key] = dict(title=key, scene="A fitting reply.")
                return edited
            assert name == "endings"
            for key in ("first", "second", "third"):
                promises[key] = context[key]["price"]
                assert promises[key] in fields[key]["action"]
                assert promises[key] in fields[key]["epilogue"]
            return {**disk["endings"], "dilemma": "An early draft."}

    disk["two"]["confide"] = "A private detail."
    reader = Reader()
    choices(reader, plan, props)
    disk["endings"] = endings(
        reader,
        plan,
        props,
        disk["two"]["confide"],
        disk["three"]["show"],
        disk["two"]["exchange"],
    )
    label_choices(reader, disk)
    edit_date_outcomes(reader, disk)
    book = Book(disk, 7)
    book.finale()
    menu = next(r["success"] for r in book.rules if r["id"] == "decided")
    assert menu.startswith(f'"{invitation}"')
    assert "Leave future plans open" in promises["second"]
    for key, promise in promises.items():
        assert book.endings[key]["title"] == key
        assert promise in menu
        assert promise in book.endings[key]["confirm"]

    invitation = "Pip asks you to choose before midnight."
    edit_date_outcomes(reader, disk)
    assert disk["endings"]["dilemma"].endswith('see me again?"')


def test_open_choice_uses_the_mandatory_dialogue_not_the_draft_or_confidence():
    disk = story()
    plan, props = disk["plan"], disk["props"]
    plan.update(
        focus="other",
        turn="The polar bear wrote it.",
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
            public = context["what_you_have_seen"]
            assert public["discovery"] == "The ticket belongs to Irene."
            assert public["opening"] == disk["one"]["opening"]
            assert public["conversation"] == disk["three"]["ask"]
            assert public["what_happened_next"] == disk["three"]["second"]
            raw = json.dumps(context)
            for hidden in ("polar bear", "contract has arrived", "dangerous spy"):
                assert hidden not in raw
            result = {
                k: dict(command=action, price="You miss the train.")
                for k, action in zip(
                    fields, ["Stay here", "Leave alone", "Travel together"], strict=True
                )
            }
            options["check"](result)
            return result

    choices(Reader(), plan, props, scenes=disk)
    assert plan["third"]["command"] == "Travel together"
