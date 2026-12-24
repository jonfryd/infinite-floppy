"""Executable author/asset contracts. No network calls, models or CUDA."""

import json
import re
import subprocess
from copy import deepcopy
from itertools import permutations
from pathlib import Path

import pytest
from PIL import Image

from studio.art import label_lines, palette, typeset
from studio.author import Author, clean, schema
from studio.compiler import Book
from studio.editing import fair_clue, says
from studio.finish import reminisce
from studio.continuity import admission, guard_gate, on_stage
from studio.visuals import paint_list, prompts_for
from studio.selector import divider, quality
from studio.layout import (
    MAPS,
    names,
    reserve_names,
    prop_names,
    kinship,
    dynamic_verb,
    choice_phrases,
    vocabulary,
)
from studio.models import HASHES, ROOT, sources
from studio.outline import OPERATIONS, ENCOUNTERS, operation, mechanisms
from studio.examples import BRIEFS
from studio.stories import (
    prepare,
    roll_trial,
    separate_symbols,
    deduction,
    inventory_review,
    check_pickup,
    evidence,
    is_person,
    account,
)
from studio.naming import cast, first_name, mentions
from studio.staging import introduce

SAMPLES = ROOT / "benchmarks" / "showcase"
DRAFT = Path(__file__).with_name("draft.json")


def test_pinned_setup_manifest():
    sources_by_name = dict(sources())
    assert sources_by_name.keys() == HASHES.keys()
    for name, url in sources_by_name.items():
        assert re.search(r"/resolve/[0-9a-f]{40}/", url)
        assert re.fullmatch(r"[a-f0-9]{64}", HASHES[name])


def test_schema_retry_and_usage(monkeypatch):
    seen = []
    writer = Author("http://unused", "", 22, lambda **e: seen.append(e))
    fields = {"character": {"name": "first name", "costume": ("black", "blue")}}

    def fake(path, body, **opts):
        assert path == "/v1/chat/completions"
        assert body["chat_template_kwargs"]["enable_thinking"] is False
        assert body["response_format"]["json_schema"]["schema"] == schema(fields)
        if seen:
            assert "$.character.name" in body["messages"][-1]["content"]
        content = json.dumps(
            dict(character=dict(name="Jane" if seen else "", costume="blue"))
        )
        return dict(
            choices=[dict(message=dict(content=content), finish_reason="stop")],
            usage=dict(prompt_tokens=52, completion_tokens=13),
        )

    monkeypatch.setattr(writer, "request", fake)
    assert writer.write("cast", {}, "write", fields)["character"] == dict(
        name="Jane", costume="blue"
    )
    assert len(seen) == 2 and seen[0]["rejected"] and "rejected" not in seen[1]
    assert sum(item["output_tokens"] for item in seen) == 26
    with pytest.raises(ValueError):
        clean({"x": "<script>"}, {"x": "text"})
    with pytest.raises(ValueError):
        clean("red", ("blue", "green"))


def test_planning_sees_the_premise_without_game_objects_and_bills_all_tokens(
    monkeypatch,
):
    events = []
    writer = Author("http://unused", "", 11, lambda **e: events.append(e))

    def complete(path, body, **kwargs):
        raw = body["messages"][-1]["content"].splitlines()[0]
        step = body["response_format"]["json_schema"]["name"]
        if step == "account":
            assert body["chat_template_kwargs"] == {"enable_thinking": True}
            assert json.loads(raw) == {
                "request": "A lost kite.",
                "protagonist": "tailor",
                "talking_to_me_now": {"Pat": "carpenter", "Ann": "baker"},
                "question": "What took the kite?",
                "limits": "A lost kite.",
            }
            result = dict(
                opportunity="Pat can inspect the broken string.",
                confirmation="Pat explains that the wind tore the frayed string.",
            )
            count = 330
        else:
            assert step == "evidence"
            assert body["chat_template_kwargs"] == {"enable_thinking": False}
            context = json.loads(raw)
            assert (
                context["later_explanation"]
                == "Pat explains that the wind tore the frayed string."
            )
            assert "opportunity" not in context
            assert context["constraints"] == "A lost kite."
            assert context["question"] == "What took the kite?"
            assert "local_rule" not in context
            result = dict(
                observation="A gust took the kite.",
                token="string",
                sign="A knot",
                origin="Offcut from the spool.",
            )
            count = 131
        return dict(
            choices=[
                dict(message=dict(content=json.dumps(result)), finish_reason="stop")
            ],
            usage=dict(prompt_tokens=188, completion_tokens=count),
        )

    monkeypatch.setattr(writer, "request", complete)
    pitch = "A lost kite."
    story = dict(
        lead="Pat",
        friend="Ann",
        keepsake="none",
        roles=dict(lead="carpenter", friend="baker", you="tailor"),
        custom="",
        constraints=pitch,
        question="What took the kite?",
    )
    story["confirmation"] = account(writer, pitch, story)["confirmation"]
    clues = evidence(writer, pitch, story)
    assert clues["observation"] == "A gust took the kite."
    assert clues["sign"] == "a knot"
    assert "confirmation" not in clues
    assert [row["output_tokens"] for row in events] == [330, 131]


def test_observation_account_keeps_the_witnesses_separate_from_a_distant_call():
    brief = "A call for help comes from the far bank."
    story = dict(
        lead="Rue",
        friend="Al",
        roles=dict(you="traveller", lead="guide", friend="observer"),
        question="Who is calling?",
        custom="",
        constraints=brief,
        perspective=dict(handling="unaided", information="observations"),
    )

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "account"
            assert options["deliberate"]
            assert context["limits"] == brief
            assert context["talking_to_me_now"] == {"Rue": "guide", "Al": "observer"}
            assert context["question"] == story["question"]
            assert list(fields) == ["positions", "answer", "need", "confirmation"]
            return {"confirmation": "Rue saw a stranger calling from the far bank."}

    assert "stranger" in account(Reader(), brief, story)["confirmation"]


def test_hidden_news_is_revealed_before_the_actual_decision():
    news = "Your brother is the lighthouse keeper."
    question = "Will you sign on for the winter?"

    class Reader:
        def write(self, name, context, task, fields, **options):
            assert name == "account"
            assert context["news_to_reveal"] == [news]
            assert context["question"] == question
            assert "Nothing is agreed or decided yet" in fields["confirmation"]
            return {"confirmation": "Hal explains that he tends the light."}

    account(
        Reader(),
        "A coastal walk.",
        dict(
            roles=dict(you="visitor", lead="brother", friend="cook"),
            lead="Hal",
            friend="Sue",
            custom="",
            constraints="On a small island.",
            revelations=[news],
            question=question,
        ),
    )


def test_unresolved_object_is_not_already_in_the_players_inventory():
    story = dict(
        goal="Get my lost kite back.",
        subject="wind",
        question="Where is the kite?",
        lead="Kit",
        friend="Jo",
        roles=dict(lead="carpenter", friend="baker", you="tailor"),
        keepsake="none",
        confirmation="Kit saw it caught in a tree.",
        constraints="The kite is missing.",
        custom="",
    )

    class Reader:
        def write(self, name, context, task, fields, *, check=None, **kwargs):
            if name == "possession":
                assert context["proposed_pickup"] == "green kite"
                assert context["later_account"] == story["confirmation"]
                return {
                    "status": "unavailable"
                    if "lost" in context["objective"]
                    else "available"
                }
            assert name == "evidence"
            clue = dict(observation="Jo saw the torn sail.", sign="a knot")
            if isinstance(fields["token"], str):
                with pytest.raises(ValueError, match="unresolved goal"):
                    check(dict(clue, token="green kite"))
                check(dict(clue, token="broken string"))
            else:
                check(dict(clue, token=fields["token"][0]))
            return fields["token"]

    assert isinstance(evidence(Reader(), "I lost my kite.", story), str)
    story.update(keepsake="kite", goal="Fly the kite.", question="Can we fly the kite?")
    assert evidence(Reader(), "Kit brings a kite.", story) == ("kite",)
    story.update(
        subject="kite", question="Who threw it?", confirmation="Kit saw us fly it."
    )
    check_pickup(Reader(), story, "green kite")
    story["goal"] = "Find my lost kite."
    with pytest.raises(ValueError, match="unresolved goal"):
        check_pickup(Reader(), story, "green kite")
    check_pickup(Reader(), story, "kite string")
    check_pickup(Reader(), story, "kit")


def test_actor_check_retries_a_reversed_handover_and_counts_the_review(monkeypatch):
    events = []
    writer = Author("http://unused", "", 7, lambda **e: events.append(e))
    story = dict(
        lead="Kit",
        friend="Jo",
        roles=dict(you="reader", lead="librarian", friend="messenger"),
        keepsake="none",
        confirmation="Kit explains how Jo mailed the book.",
        constraints="One book only.",
        question="What happened to the book?",
        custom="",
    )

    def complete(path, body, **kwargs):
        name = body["response_format"]["json_schema"]["name"]
        if name == "attribution":
            context = json.loads(body["messages"][-1]["content"].splitlines()[0])
            assert context == {
                "earlier": "Jo saw Kit mail the book.",
                "later": story["confirmation"],
            }
            assert body["chat_template_kwargs"]["enable_thinking"]
            result = dict(action="mail book", earlier="Kit", later="Jo")
        else:
            assert name == "evidence"
            result = dict(
                observation="Jo saw the book at the depot."
                if events
                else "Jo saw Kit mail the book.",
                token="old book",
                sign="a torn cover",
                origin="Returned to sender.",
            )
        return dict(
            choices=[
                dict(message=dict(content=json.dumps(result)), finish_reason="stop")
            ],
            usage=dict(prompt_tokens=42, completion_tokens=17),
        )

    monkeypatch.setattr(writer, "request", complete)
    assert evidence(writer, "A day at work.", story)["observation"] == (
        "Jo saw the book at the depot."
    )
    assert sorted(e["call"] for e in events) == ["attribution", "evidence", "evidence"]
    assert sum(bool(e.get("rejected")) for e in events) == 1
    assert sum(e["output_tokens"] for e in events) == 51


def test_external_word_counts_do_not_change_punctuation():
    assert clean("The door clicked. (3 words)", "line") == "The door clicked."
    assert clean("The door clicked..", "line") == "The door clicked."
    assert clean("Wait... what? (2 words)", "line") == "Wait... what?"


def test_keep_canonical_parser_names():
    table = {
        "message": dict(aliases=names("note"), placement="arrival"),
        "token": dict(
            aliases=names("crumpled note"), placement="meeting", portable=True
        ),
        "other": dict(aliases=names("sheet music"), placement="square"),
    }
    reserve_names(table)
    assert table["token"]["aliases"] == ["crumpled note"]
    assert table["other"]["aliases"] == ["sheet music", "music"]
    table["token"]["aliases"] = ["note"]
    with pytest.raises(ValueError, match="same room"):
        reserve_names(table)


def test_cast_uses_the_given_name_when_the_role_is_also_supplied():
    story = dict(
        lead="Mentor Ada",
        friend="Cora",
        roles={"lead": "mentor"},
        leadRole="Your mentor",
    )
    cast(story)
    assert story["lead"] == "Ada"
    story["lead"] = "Mentor"
    with pytest.raises(ValueError, match="personal name"):
        cast(story)


def test_character_names_and_placeholder_text():
    assert first_name("Jonas Bell") == "Jonas"
    assert first_name("alba") == "Alba"
    assert first_name("bjørn Jensen") == "Bjørn"
    assert first_name("a\u030ase") == "Åse"
    assert set(names("Bjørn")) == {"bjørn", "bjorn", "bjoern"}
    with pytest.raises(ValueError, match="twice"):
        cast(dict(lead="Bjorn", friend="Bjørn"))
    for name in ("I", "Lead", "Player", "YOU", "N.P.C.", "1"):
        with pytest.raises(ValueError):
            first_name(name)
    with pytest.raises(ValueError, match="twice"):
        cast(dict(lead="Orin", friend="Orin Vale"))


@pytest.mark.parametrize("role", ["orc scout", "diver", "copper smith"])
def test_premise_roles_in_the_cast_and_introductions(role):
    assert not mentions("shelf in the orchard", "elf")
    story = dict(
        roles={"you": "bard", "lead": "mentor", "friend": role},
        you="A wandering bard",
        lead="Haelen",
        friend="Yara",
        leadRole="Haelen, elf mentor, knows the old orc songs.",
        friendRole="Yara, local guide.",
    )
    with pytest.raises(ValueError, match=role):
        cast(story)
    story["friendRole"] = f"Yara, {role} and local guide."
    cast(story)
    original = "Yara sharpens a dagger."
    assert (
        introduce(None, story, "lead", "Haelen is your mentor.")
        == "Haelen is your mentor."
    )
    assert introduce(None, story, "you", "You hum, a bard.") == "You hum, a bard."

    class Writer:
        result = original

        def write(self, name, context, task, fields, **args):
            assert context["original"] == original
            assert context["role"] == role
            return {"line": self.result}

    writer = Writer()
    writer.result = f"A {role} sharpens a dagger."
    assert introduce(writer, story, "friend", original) == original
    writer.result = f"Yara, the {role}, sharpens a dagger."
    assert introduce(writer, story, "friend", original) == writer.result
    writer.result = f"You, Yara, the {role}, sharpen a dagger."
    assert (
        introduce(writer, story, "friend", original) == f"Yara, the {role}, waits here."
    )


def test_editing_a_role_into_the_opener_cannot_erase_the_goal():
    class Reader:
        def write(self, name, context, task, fields, **options):
            return {"line": "You are a scout on the ridge."}

    text = (
        "You reach the ridge alone. A flash of light below marks the broken path. "
        "Two others are missing, and you must find them before dusk."
    )
    assert introduce(Reader(), {"roles": {"you": "scout"}}, "you", text) == text


def test_puzzles_vary_within_the_setting():
    def kinds(period):
        return {deduction(period, seed) for seed in range(40)}

    assert kinds("ancient") == {"symbols"}
    assert kinds("clockwork") == {"symbols", "clock"}
    assert kinds("modern") == {"symbols", "clock", "combination"}


def test_puzzle_proofs_from_the_player_text():
    # Recover the puzzle constraints from the actual displayed prose.
    for seed in range(100):
        for kind in ("symbols", "clock", "combination"):
            props = dict(test="dial", marks=dict(a="owl", b="ash", c="rain"))
            puzzle = roll_trial(dict(trial=kind), props, seed)
            clue = puzzle["clue"]
            dots = puzzle["stamp"].count("*")
            if kind == "symbols":
                ends = re.search(r"(\w+) and (\w+) never touch", clue.lower()).groups()
                early, late = re.search(
                    r"(\w+) comes before (\w+)", puzzle["stamp"].lower()
                ).groups()
                answers = [
                    order[-1]
                    for order in permutations(props["marks"].values())
                    if order[1] not in ends and order.index(early) < order.index(late)
                ]
                assert answers == [puzzle["answer"]]
            elif kind == "combination":
                add, subtract = map(int, re.findall(r"\d+", clue))
                result = f"{dots}{dots + add}{dots + add - subtract}"
                assert len(result) == 3 and result == puzzle["answer"]
            else:
                start = int(re.search(r"\d+", clue).group())
                assert (start + dots) % 12 == int(puzzle["answer"]) % 12


@pytest.mark.parametrize("genre", BRIEFS)
def test_indexed_art(genre):
    root = SAMPLES / genre
    game = json.loads((root / "game.json").read_text())
    ink = palette()
    assert len(ink) == 32 * 3
    images = set()
    scenes = game["assets"]["scenes"]
    for key, scene in scenes.items():
        with Image.open(root / scene["file"]) as art:
            assert art.mode == "P" and art.getpalette() == ink
            assert art.size == (
                320,
                200 if key in ("title", "box", "drive", "inserted") else 120,
            )
            assert len(art.getcolors()) >= 8
            for sparkle in scene.get("layers", []):
                assert 0 <= sparkle["x"] < art.width and 0 <= sparkle["y"] < art.height
            images.add(art.tobytes())
    assert len(images) == len(scenes) == 19


def test_title_label_boundaries():
    assert tuple(label_lines("The Knucklebone Oath")) == ("THE KNUCKLEBONE", "OATH")
    for name in (
        "X",
        "Winter's Promise",
        "A" * 24,
        "The longest winter night",
        "The Knucklebone Oath",
    ):
        sticker = Image.new("P", (75, 42), 28)
        typeset(sticker, name)
        points = [
            (x, y)
            for x in range(sticker.width)
            for y in range(sticker.height)
            if sticker.getpixel((x, y)) == 0
        ]
        assert points and all(2 < x < 60 and 1 < y < 16 for x, y in points)


def test_plain_final_actions_do_not_steal_an_existing_noun_or_shortcut():
    verbs = vocabulary()
    nouns = ["photo", "concert pass", "Rian"]
    for phrase in ("talk privately", "ask for another date", "take the blame"):
        assert choice_phrases(phrase, verbs, nouns)[0] == phrase
    for phrase in (
        "take the photo",
        "pick up concert pass",
        "talk to rian",
        "go home",
        "look around",
        "music off",
    ):
        forms = choice_phrases(phrase, verbs, nouns)
        assert forms[0] == "decide to " + phrase
        assert phrase not in forms


def test_new_action_pairs_are_bounded_and_use_different_local_targets():
    plan = dict(
        brief="Sort the letters.",
        world="Post office",
        you="sorter",
        goal="Find a letter.",
        confirmation="The post is late.",
        token="stamp",
        lead="Ana",
        friend="Jo",
        observation="No deliveries.",
        constraints="No power.",
        technology="clockwork",
    )

    class Reader:
        seed = 120

        def write(self, name, context, task, fields, **options):
            assert name == "operation"
            patterns = fields["pattern"]
            assert len(patterns) == 6 and list(patterns) == list(
                context["possible_actions"]
            )
            assert "signal" not in fields and "instrument" not in fields
            assert "instruction" not in fields
            assert {word for pair in OPERATIONS for word in pair}.isdisjoint(
                p for form in vocabulary().values() for p in form["phrases"]
            )
            result = dict(
                device="sorting bench",
                pattern=patterns[0],
                effect="A timestamp is visible.",
            )
            for wrong in (
                dict(device="!!"),
                dict(device=context["token"]),
                dict(effect="You find a faded stamp in the drawer."),
            ):
                with pytest.raises(ValueError):
                    options["check"]({**result, **wrong})
            options["check"](result)
            return result

    task = operation(Reader(), plan)
    operation(Reader(), {**plan, "token": "penny stamp"})
    first, second = task["firstVerb"], task["secondVerb"]
    parts = OPERATIONS[first, second]
    a, b = task["instrument"], task["signal"]
    assert a in parts.first and b in parts.second
    assert task["sequence"] == (
        f"{first.capitalize()} the {a} then {second} the {b}. "
        + parts.obstruction.format(a, b)
    )


def test_physical_commands_keep_their_parts_and_skip_reserved_objects():
    plan = dict(lead="Bår", friend="Düst", token="brass pin")
    seen = set()
    for seed in range(100):
        options = mechanisms(plan, seed)
        assert len(options) == 6 and options == mechanisms(plan, seed)
        for label, relation in options.items():
            first, a, join, second, b = label.split()
            assert join == "then"
            assert {a, b}.isdisjoint({"bar", "dust", "pin"})
            parts = OPERATIONS[first, second]
            assert a in parts.first and b in parts.second
            assert relation == parts.obstruction.format(a, b)
            if second == "unroll":
                assert b in ("mat", "scroll")
            seen.add((first, second))
    assert seen == set(OPERATIONS)


def test_every_grammar_family_reaches_all_endings_in_m1():
    # Rotate the mechanisms and map independently of the model. Reuse an
    # actual writing pass and real art records. This is a structural test,
    # never published or counted as a model-generated adventure.
    source = json.loads(DRAFT.read_text())
    assets = json.loads((SAMPLES / "romance" / "game.json").read_text())["assets"]
    cases = []
    # Exercise all the previously shipped forms plus newly authored pairs.
    pairs = [
        ("draw", "curtain", "press", "shutter"),
        ("thread", "film", "start", "projector"),
        ("select", "record", "drop", "needle"),
        ("raise", "banner", "sound", "horn"),
        ("lower", "bridge", "lift", "barrier"),
        ("light", "brazier", "strike", "gong"),
        ("rewind", "footage", "press", "play button"),
        ("unplug", "heater", "reset", "breaker"),
        ("hold", "button", "speak", "password"),
        ("extend", "aerial", "tune", "radio"),
        ("uncover", "lens", "focus", "eyepiece"),
        ("ink", "plate", "pull", "handle"),
        ("untie", "rope", "raise", "sail"),
        ("dim", "lights", "open", "curtain"),
        ("place", "sheet", "switch on", "lamp"),
        ("engage", "chain", "turn", "crank"),
        ("clamp", "sample", "brush", "surface"),
        ("slide", "latch", "turn", "wheel"),
        ("raise", "bar", "lift", "lid"),
        ("place", "sheet", "turn", "screw"),
    ]
    for (a, b), parts in OPERATIONS.items():
        pairs.extend((a, x, b, y) for x in parts.first for y in parts.second)
    for i, (first, instrument, second, signal) in enumerate(pairs):
        d = deepcopy(source)
        plan = d["plan"]
        p = d["props"]
        plan.update(
            firstVerb=first,
            instrument=instrument,
            secondVerb=second,
            signal=signal,
            entry=("show", "give", "repair", "build")[i % 4],
            map=list(MAPS)[(i // 5) % len(MAPS)],
            meeting=list(ENCOUNTERS)[i % len(ENCOUNTERS)],
            trial=("symbols", "combination", "clock")[(i // 2) % 3],
        )
        if plan["entry"] == "build":
            plan["construction"] = "alarm" if i == 3 else "kite"
        p.update(
            letter="note",
            token="crumpled note",
            item="concert pass",
            keeper="broken latch"
            if plan["entry"] in ("repair", "build")
            else "Augustine",
        )
        p.pop("marks", None)
        p.pop("match", None)  # Legacy treatment, unused by the player.
        if instrument == "curtain":
            plan.update(friend="Bjørn")
            plan["first"]["command"] = "Ask for another date"
            plan["second"]["command"] = "Talk privately"
            plan["third"]["command"] = "Take film"
            p.update(item="film", token="worst holiday photo", souvenir="sketchbook")
            d["one"]["find"] = "A rusted film canister sits on the counter."
            d["two"]["offer"] = "You are offered a Polaroid."
        if plan["trial"] == "symbols":
            p.update(test="plate", marks=dict(a="owl", b="ash", c="rain"))
        else:
            p.update(test="dial")
        p["places"]["arrival"] = "driver's cabin"
        prepare(p, plan)
        assert p["places"]["arrival"] == "Driver's Cabin"
        d["trial"] = roll_trial(plan, p, i)
        cases.append(
            dict(
                disk=Book(d, i).assemble(assets),
                common=on_stage(d),
                optional=d["two"]["confide"],
            )
        )
        # A non-speaking tool user should be able to meet a gatekeeper,
        # show evidence and perform each type of physical entrance puzzle.
        if i < 4:
            plan["perspective"] = {"communication": "signals", "movement": "scuttle"}
            game = Book(d, i).assemble(assets)
            assert game["verbs"]["talk"]["phrases"][0] == "signal"
            assert game["verbs"]["go"]["phrases"] == ["scuttle"]
            assert game["entities"]["item"]["portable"]
            cases.append(
                dict(disk=game, common=on_stage(d), optional=d["two"]["confide"])
            )
    # A trail uses the same engine, with conversation topics standing in
    # for physical evidence. Exercise every encounter and layout.
    for i, meeting in enumerate(ENCOUNTERS):
        d = deepcopy(source)
        plan, p = d["plan"], d["props"]
        plan.update(
            perspective={
                "communication": "signals" if i % 2 else "speech",
                "movement": "glide",
            },
            firstVerb="scatter",
            instrument="dust",
            secondVerb="trace",
            signal="arc",
            cross="ride",
            entry="traverse",
            meeting=meeting,
            trial="patterns" if i < 2 else "echoes",
            map=list(MAPS)[i % len(MAPS)],
        )
        p.pop("match", None)
        p.update(
            letter="call",
            keeper="updraft",
            item="plume",
            token="faint echo",
            souvenir="fringe",
            proof="ripples",
            decision="nest",
            test="wave",
            marks=dict(a="red", b="blue", c="gold"),
        )
        prepare(p, plan)
        d["trial"] = roll_trial(plan, p, i)
        game = Book(d, i).assemble(assets)
        assert not any(e["portable"] for e in game["entities"].values())
        assert not any("take" in v["phrases"] for v in game["verbs"].values())
        rules = {r["id"]: r for r in game["rules"]}
        for key in ("trusted", "matched"):
            assert d["trial"]["stamp"] in rules[key]["success"]
        clue = rules["collected"]["success"]
        assert d["one"]["item"] in clue and d["one"]["take"] in clue
        assert game["verbs"]["go"]["phrases"] == ["glide"]
        assert game["topics"]["trace"]["when"] == [
            {"op": "fact", "id": "trusted", "value": True}
        ]
        cases.append(dict(disk=game, common=on_stage(d), optional=d["two"]["confide"]))
    script = """
      import { compile } from "@floppy/format";
      import { certify } from "./packages/verify/src/generated.ts";
      import fs from "node:fs";
      import { play } from "./packages/verify/src/proof.ts";
      import assert from "node:assert/strict";
      import { transcript } from "./packages/verify/src/transcript.ts";
      for(const { disk, common, optional } of JSON.parse(fs.readFileSync(0,"utf8"))){
        const result=compile(JSON.stringify(disk));
        if(!result.ok)throw Error(JSON.stringify(result.errors));
        const game = result.game;
        const { routes } = certify(game);
        assert.ok(game.verbs.perform_one && game.verbs.perform_two);
        // Every line the decision writer treats as known must have appeared
        // before the decision, including for a player who never confided.
        for (const [name, route] of Object.entries(routes)) {
          const seen = transcript(game, route.slice(0, -1));
          for (const [beat, passage] of Object.entries(common))
            assert.ok(seen.includes(passage), name + " is missing " + beat);
          assert.equal(seen.includes(optional), name.includes("confided"), name);
        }
        if (game.verbs.talk.phrases[0] === "signal") {
          const route = routes.first;
          assert.ok(route.some(c => c.startsWith("signal ")));
          const alternative = route.map(c => c.replace(/^signal /, "talk to ")
            .replace(/^go /, game.verbs.go.phrases[0] + " "));
          assert.deepEqual(play(game, alternative).state, play(game, route).state);
        }
        if (game.verbs.traverse) {
          const route = routes.first;
          assert.ok(route.includes("examine plume") && route.includes("ride updraft"));
          assert.ok(route.includes("examine faint echo") && route.includes("recall faint echo"));
          assert.ok(route.includes("scatter dust") && route.includes("trace arc"));
          assert.ok(route.includes("examine nest") && route.includes("examine call"));
          const gliding = route.map(c => c.replace(/^go /, "glide "));
          assert.deepEqual(play(game, gliding).state, play(game, route).state);
          const other = route.map(c => c.replace(/^(ask|tell) (.+) about faint echo$/u,
            (_, verb, who) => (verb === "ask" ? "tell " : "ask ") + who + " about faint echo"));
          assert.notDeepEqual(route, other);
          assert.deepEqual(play(game, other).state, play(game, route).state);
        }
        if (game.entities.item.name === "film") {
          assert.equal(routes.first.at(-1), "ask for another date");
          assert.equal(routes.second.at(-1), "talk privately");
          assert.equal(routes.third.at(-1), "decide to take film");
          assert.ok(routes.third.includes("take film"));
          assert.ok(routes.first.some(c => c.includes("bjørn")));
          for (const spelling of ["bjorn", "bjoern"]) {
            const latin = routes.first.map(c => c.replaceAll("bjørn", spelling));
            assert.deepEqual(play(game, latin).state, play(game, routes.first).state);
          }
          const route = routes.first.map(c => c.replace("take film", "get canister")
            .replace("take worst holiday photo", "take polaroid")
            .replace("draw curtain", "close curtain"));
          for (const command of ["get canister", "take polaroid", "close curtain"])
            assert.ok(route.includes(command), command);
          assert.deepEqual(play(game, route).state, play(game, routes.first).state);
        }
        if (game.verbs.construct) {
          assert.ok(game.verbs.construct.phrases.some(p => /^build (alarm|kite)$/.test(p)));
          const index = routes.first.findIndex(line => line.startsWith("use ") || game.verbs.construct.phrases.includes(line));
          assert.ok(index >= 0);
          const before = play(game, routes.first.slice(0, index));
          for (const command of [...game.verbs.construct.phrases, "hang concert pass on broken latch", "tape concert pass to broken latch", "wrap concert pass around broken latch"]) {
            const alt = play(game, [command], before);
            assert.deepEqual(alt.state, play(game, routes.first.slice(0, index + 1)).state);
          }
        }
      }"""
    subprocess.run(
        ["node", "--import", "tsx", "--input-type=module", "-e", script],
        cwd=ROOT,
        check=True,
        input=json.dumps(cases),
        text=True,
    )


def test_check_speaker_and_untrusted_output():
    assert says("Ina", "Ina points at the date.") == "Ina points at the date."
    assert says("Ina", "Look at the date.") == 'Ina says, "Look at the date."'
    assert says("Ina", 'Ina says, "Hello."') == 'Ina says, "Hello."'
    assert says("Sam", "Sam: Hello!") == 'Sam says, "Hello!"'
    assert says("Pippa", "Wait, she whispers, shaking.") == 'Pippa says, "Wait."'
    assert clean("‘Snow’ is blue‑white, 12 words.", "line") == "'Snow' is blue-white."
    directions = "Give a name and a distinctive detail."
    with pytest.raises(ValueError, match="copied"):
        clean(directions, directions)
    with pytest.raises(ValueError, match="copied"):
        clean("Explain how Tara can help, no spoilers.", "line")


def test_picture_clue_second_opinion_without_key():
    class Reader:
        seed = 4

        def __init__(self, answer):
            self.answer = answer

        def write(self, name, context, task, fields, **kwargs):
            assert name == "solve_picture"
            assert set(context) == {"words", "choices"}
            assert set(context["choices"]) == {"crescent", "skiff", "cauldron"}
            assert context["words"] == "The one in the night sky."
            return {"choice": self.answer}

    props = dict(
        topics=dict(true="crescent", other="skiff", last="cauldron"),
        souvenir="mural",
        places=dict(memory="Grotto"),
    )
    match = {"clue": "The one in the night sky."}
    fair_clue(Reader("crescent"), props, match)
    assert match["clue"] == "Look at the mural. The one in the night sky."
    for clue in ("The one in the night sky.", "Guess the crescent!"):
        for guess in ("ambiguous", "skiff"):
            dialogue = {"clue": clue}
            fair_clue(Reader(guess), props, dialogue)
            assert "Grotto" in dialogue["clue"]
            assert "crescent" not in dialogue["clue"]
            assert len(set(dialogue["annotations"].values())) == 3
            for key in ("other", "last"):
                assert dialogue["annotations"][key] in dialogue[key]
                assert "crescent" not in dialogue[key]


def test_screen_out_flat_or_repeated_tiles():
    # A fixture with the same contrast and repeating halves should score
    # below a continuous picture of comparable overall luminance.
    image = Image.open(SAMPLES / "fantasy/assets/arrival.png").convert("RGB")
    tiled = Image.new("RGB", (image.width * 2, image.height))
    tiled.paste(image, (0, 0))
    tiled.paste(image, (image.width, 0))
    assert (
        quality(image) > quality(tiled) > quality(Image.new("RGB", (320, 120), "white"))
    )


def test_split_screen_penalty():
    scene = Image.new("RGB", (640, 96), "black")
    scene.paste("white", (319, 0, 321, 50))
    assert divider(scene) == 0
    scene.paste("white", (319, 50, 321, 96))
    assert divider(scene) > 5


def test_separate_narration_and_quote_punctuation():
    assert says("Ina", 'You ask, "Was that you?"') == 'Ina says, "Was that you?"'
    assert says("Ina", "'I saw the boat.'.") == 'Ina says, "I saw the boat."'
    assert says("Ina", "It reads 'too late.'") == '''Ina says, "It reads 'too late.'"'''
    assert (
        says("Ina", "I'm ready, aren't you?")
        == '''Ina says, "I'm ready, aren't you?"'''
    )
    assert reminisce("Parker", "He recalls the boat.") == "Parker recalls the boat."
    assert (
        reminisce("Parker", "They remember the boat.") == "Parker remembers the boat."
    )
    assert reminisce("Parker", "I remember it.") == 'Parker says, "I remember it."'


def test_gatekeeper_cannot_be_mistaken_for_the_observer():
    draft = json.loads(DRAFT.read_text())
    plan, p = draft["plan"], draft["props"]
    plan.update(entry="show", friend="Jo", roles={"friend": "gallery attendant"})
    p.pop("match")  # Historical draft note, no longer a prop.
    p["keeper"] = "Jo"
    with pytest.raises(ValueError, match="different first name"):
        prepare(p, plan)


def test_gate_never_consumes_the_later_gift_in_its_description():
    draft = json.loads(DRAFT.read_text())
    plan, p, text = draft["plan"], draft["props"], draft["one"]
    plan["entry"] = "show"
    p.update(keeper="Tor", item="pass key", token="iron ring")
    text["item"] = "The iron ring fits the gate lock."
    text["opened"] = "The iron ring clicks and the door opens."
    text["find"] = "The pass key is right here."
    guard_gate(plan, p, text)
    assert "iron ring" not in text["item"]
    assert text["opened"] == admission(plan, p)
    assert "Tor" in text["gate"]
    assert "pass key" in text["opened"]
    assert text["find"] == "The pass key is right here."
    # A perfectly legal first item may share the same last noun.
    p.update(token="key")
    guard_gate(plan, p, text)
    assert text["find"] == "The pass key is right here."


def test_gate_accepts_short_names_and_does_not_find_a_ring_in_a_spring():
    draft = json.loads(DRAFT.read_text())
    plan, p, text = draft["plan"], draft["props"], draft["one"]
    plan["entry"] = "repair"
    p.update(keeper="door latch", item="iron wedge", token="ring")
    opened = "You slide the wedge under the latch to release the spring."
    text.update(opened=opened)
    guard_gate(plan, p, text)
    assert text["opened"] == opened
    text["opened"] = "You slide the wedge through the ring in the latch."
    guard_gate(plan, p, text)
    assert text["opened"] == admission(plan, p)
    p.update(item="pin", token="spindle")
    text["opened"] = "You pull the pin and use the spindle on the latch."
    guard_gate(plan, p, text)
    assert text["opened"] == admission(plan, p)


def test_second_conversation_shows_the_view_when_only_one_person_is_present():
    draft = json.loads(DRAFT.read_text())
    draft["plan"].update(
        design={"structure": "duet", "motif": "Steam above a stage"},
        roles={"lead": "actor", "friend": "reserved"},
        portraits={"lead": "Actor in a blue jacket", "friend": "A bystander"},
        venue="An old theatre",
    )

    class Painter:
        def write(self, name, context, task, fields, **options):
            assert "friend" not in context["portraits"]
            if name == "locations":
                return {k: {"feature": "curtain"} for k in fields}
            assert name == "art_direction"
            assert "meeting" not in fields
            assert "curtain" in fields["square"]
            return {k: f"Evening theatre {k}" for k in fields}

    paint_list(Painter(), draft)
    assert "Actor in a blue jacket" in draft["rooms"]["meeting"]["visual"]
    view = draft["rooms"]["square"]["visual"]
    assert view == "Evening theatre square"
    for prompt in prompts_for("square", view, draft):
        assert view in prompt and "Detailed face" not in prompt


def test_portrait_uses_the_correct_character_sheet():
    draft = json.loads(DRAFT.read_text())
    draft["plan"].update(
        roles={"lead": "orc guide", "friend": "elf scout"},
        portraits={
            "lead": "Orc with green skin",
            "friend": "An elf with long pointed ears",
        },
        venue="A mountain refuge",
        palette="mountain winter snow",
    )

    class Painter:
        def write(self, name, context, task, fields, **options):
            assert context["venue"] == "A mountain refuge"
            if name == "locations":
                return {k: {"feature": "bench"} for k in fields}
            assert name == "art_direction"
            assert "square" not in fields and "meeting" not in fields
            assert context["last_room"] == draft["endings"]["arrival"]
            assert draft["props"]["decision"] in fields["finale"]
            return {k: f"The {k} in the snow." for k in fields}

    paint_list(Painter(), draft)
    friend = draft["rooms"]["square"]["visual"]
    for s in prompts_for("square", friend, draft):
        assert "An elf with long pointed ears" in s and "Orc with green skin" not in s
    lead = draft["rooms"]["meeting"]["visual"]
    for s in prompts_for("meeting", lead, draft):
        assert "Orc with green skin" in s and "An elf with long pointed ears" not in s
    assert draft["rooms"]["finale"]["visual"] == "The finale in the snow."


def test_printed_names_work_without_changing_shared_grammar():
    film = prop_names("film", "A rusted film canister sits on the counter.")
    assert {"rusted film canister", "canister", "film canister"}.issubset(film)
    assert "holiday photo" in names("worst holiday photo")
    assert "polaroid" in prop_names("worst holiday photo", "")
    assert "bauble" in prop_names("christmas ornament", "")
    assert "brass doorknob" in prop_names(
        "doorknob", "Tie the spoons to the brass doorknob."
    )
    verbs = vocabulary()
    key = dynamic_verb(verbs, "first", "draw")
    assert {"draw", "close", "shut", "pull"}.issubset(verbs[key]["phrases"])


def test_narrative_subjects_do_not_become_inventory():
    cast = {"lead": "Yarrok", "friend": "Mira"}
    for person in (
        "refugees",
        "the refugees",
        "orc refugees",
        "families",
        "child",
        "Mira",
    ):
        assert is_person(person, cast)
    for object_name in (
        "orcs' seal",
        "family photo",
        "refugee badge",
        "child's scarf",
        "",
    ):
        assert not is_person(object_name, cast)

    class Reviewer:
        def write(self, name, context, task, fields, **kwargs):
            assert name == "inventory_review"
            assert context == {
                "item": "trust",
                "token": {"name": "refugees", "visible_detail": "carrying bundles"},
            }
            return {"item": "idea", "token": "object"}

    plan = dict(**cast, entry="show", token="refugees", sign="carrying bundles")
    objects = dict(item="trust", keeper="keeper", token="refugees", letter="pass")
    inventory_review(Reviewer(), plan, objects)
    assert objects["item"] == "ticket"
    assert objects["token"] == plan["token"] == "brooch"
    assert "brooch" in plan["origin"] and "Yarrok" in plan["origin"]
    assert plan["sign"]


def test_named_keepsake_must_be_an_object_before_forcing_an_enum():
    class Reader:
        def write(
            self, name, context, task, fields, *, check, temperature, deliberate=False
        ):
            assert name == "evidence"
            assert not deliberate
            assert context["later_explanation"] == "The river rose."
            with pytest.raises(ValueError, match="inanimate"):
                check(dict(token="refugees", sign="a ribbon"))
            return fields["token"]

    story = {
        k: "background"
        for k in (
            "you",
            "leadRole",
            "friendRole",
            "world",
            "turn",
            "promise",
            "custom",
            "constraints",
            "question",
        )
    }
    story.update(
        lead="Oran",
        friend="Nel",
        keepsake="refugees",
        roles=dict(lead="visitor", friend="scout", you="guard"),
        confirmation="The river rose.",
    )
    brief = "An orc brings refugees to the fire. His ring bears a mark."
    assert isinstance(evidence(Reader(), brief, story), str)
    story["keepsake"] = "ring"
    assert evidence(Reader(), brief, story) == ("ring",)


def test_ordinary_words_for_people_props_and_pictures():
    assert "rag" in prop_names("cloth", "A gray rag lies on the rim.")
    assert "play" in prop_names("play button", "Press play.")
    assert "torch" in prop_names("flashlight", "")
    assert {"mum", "my mom"} <= set(
        kinship("Pernille, your mother, holds two shopping bags.")
    )
    assert "brother" in kinship("Gavin is your estranged brother.")
    assert not kinship("She carries your mother's locket.")
    assert not kinship("Your neighbor waves.")
    props = dict(
        item="cloth",
        token="red mitten",
        test="seal",
        marks=dict(a="leaf", b="mitten", c="owl"),
    )
    separate_symbols(props)
    assert len(set(props["marks"].values())) == 3
    assert "mitten" not in props["marks"].values()
    puzzle = roll_trial(dict(trial="symbols"), props, 3)
    assert puzzle["answer"] in props["marks"].values()
    assert "mitten" not in puzzle["clue"]
