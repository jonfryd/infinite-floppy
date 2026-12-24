"""Compile staged scenes. All semantics remain normal M1 facts and actions."""

from .gestures import bind
from .freedom import two_voices
from .journey import (
    FINISHED,
    SUBJECT,
    lead_in,
    learn_criteria_after,
    order,
    prerequisite,
    room,
    route,
    steps,
)
from .layout import (
    cue,
    fact,
    kinship,
    move,
    names,
    noun,
    prop_names,
    verb,
    with_scenery,
)
from .naming import mentions
from .perspective import signals
from .stories import ROOMS


def follow_up(plan, props):
    lead = plan["lead"]
    if two_voices(plan):
        return ("Focus on " if signals(plan) else "Listen to ") + lead + "."
    return f"Ask {lead} about {props['news']}."


def locations(draft):
    plan, props, script = draft["plan"], draft["props"], draft["script"]
    places, result = props["places"], {}
    for key in ROOMS:
        name, text = places[key], script[key]["scene"]
        target = (
            props[SUBJECT[key]]
            if key in SUBJECT
            else plan["lead" if key == "meeting" or two_voices(plan) else "friend"]
        )
        if "aside" in script[key] and not mentions(text, plan["lead"]):
            text += f"  ·  {plan['lead']}"
        if key == "arrival":
            text += f"\nExamine the {target}."
        else:
            if not mentions(text, target):
                text += "  ·  " + target
            text = with_scenery(draft["rooms"][key]["texture"], text)
        result[key] = dict(
            name=name,
            aliases=names(name),
            description=text,
            exits={},
            scene=key,
            score="tension" if key in ("stage", "trial", "finale") else "walk",
        )

    def changed(key, flag, description, scene=None):
        variant = dict(when=[fact(flag)], description=description)
        if scene:
            variant["scene"] = scene
        result[key].setdefault("variants", []).append(variant)

    lead = plan["lead"]
    reveal = room(plan, "answer")
    last = prerequisite(plan, "answer")[0]
    # Don't leave a second copy of the lead behind after they've gone
    # to the final encounter. Preserve any change to the illustration.
    finished_scenes = {
        "meeting": "shared",
        "gate": "open_gate",
        "stage": "performed",
    }
    for key in ROOMS:
        if (
            key == "meeting"
            or "aside" in script[key]
            or (key == "square" and two_voices(plan))
        ):
            changed(
                key,
                FINISHED[order(plan)[-2]],
                f"{lead} is at {places['finale']} now.",
                finished_scenes.get(key),
            )
    revealed_scene = finished_scenes.get(reveal)
    changed(reveal, "answered", script["answer"]["result"], revealed_scene)
    changed(
        reveal,
        FINISHED[last],
        follow_up(plan, props),
        revealed_scene,
    )
    changed("gate", "opened", script["gate"]["after"], "open_gate")
    changed("stage", "performed", script["stage"]["after"], "performed")
    if plan["entry"] == "combine":
        changed("supply", "collected", draft["rooms"]["supply"]["texture"])
    for key in ROOMS:
        if "later" in script[key]:
            changed(
                key,
                FINISHED[key],
                script[key]["later"],
                "shared" if key == "meeting" else None,
            )
    changed("meeting", "shared", script["meeting"]["result"], "shared")
    changed("trial", "solved", draft["trial"]["result"])
    return result


def afterwards(book, key):
    groups = steps(book.plan)
    i = next(i for i, group in enumerate(groups) if key in group)
    if len(groups[i]) > 1:
        return ""
    group = groups[i + 1]
    if group == ("answer",):
        return "\n" + follow_up(book.plan, book.props)
    if group == ("finale",):
        return f"\n{book.plan['lead']} will meet you at {book.places['finale']}."
    # A criterion for judging the results can depend on the very
    # secret we're investigating. Don't give it away in the first room.
    if key == learn_criteria_after(book.plan):
        trial = book.draft["trial"]
        return f"\n{trial['memory'].capitalize()}  ·  {trial['reason']}"
    return ""


def advance(book, key, action, args, *, requires, hint, effects=(), repeat=None):
    text = book.draft["script"][key]["result"]
    book.rule(
        FINISHED[key],
        room(book.plan, key),
        action,
        args,
        text + afterwards(book, key),
        needs=requires,
        effects=effects,
        hint=hint,
        repeat=repeat or text,
        cue_name="solve" if key in ("answer", "stage", "gate") else "pickup",
    )


def character(book, key):
    """The same character may be present in several scripted encounters."""
    lead = book.plan["lead"]
    if key == "meeting":
        return "lead"
    for identifier, record in book.entities.items():
        if record["placement"] == key and record["name"].casefold() == lead.casefold():
            return identifier
    actor = "companion_" + key
    book.object(
        actor,
        key,
        book.draft["script"][key]["scene"],
        name=lead,
        aliases=[
            book.plan["roles"]["lead"],
            *kinship(book.draft["script"]["meeting"]["scene"]),
        ],
    )
    return actor


def conversation(book, key):
    a, o = book.plan, book.props
    scene = book.draft["script"][key]
    lead = a["lead"]
    if key == "answer":
        before = prerequisite(a, key)[0]
        partner = character(book, room(a, "answer"))
        if two_voices(a):
            action, args = book.encounter("witness", partner)
        else:
            book.topic("news", o["news"], FINISHED[before])
            action, args = "ask", [partner, "news"]
        advance(
            book,
            key,
            action,
            args,
            requires=[fact(FINISHED[before])],
            hint=(f"Let {lead} explain.", follow_up(a, o)),
        )
        return
    is_lead = key == "meeting"
    trigger = "met" if is_lead else "introduced"
    if not is_lead and two_voices(a):
        name, who = lead, character(book, key)
    else:
        who = "lead" if is_lead else "friend"
        name = a[who]
        intro = scene["scene"]
        book.object(
            who, key, intro, name=name, aliases=[a["roles"][who], *kinship(intro)]
        )
    book.rule(
        trigger,
        key,
        "talk",
        [who],
        scene["observe"],
        needs=[fact("read_note", blocked=lead_in(book, ("arrival",)))],
        hint=("Find out what someone else sees.", f"{book.greet} {name}."),
    )
    talk = [fact(trigger, blocked=f"{book.greet} {name} first.")]
    if is_lead:
        book.topic("secret", o["secret"], "shared")
        book.facts["confided"] = False
        advance(
            book,
            key,
            "participate",
            bind(book, "participate", key),
            requires=talk,
            hint=(
                f"See what {lead} wants to do with you.",
                suggest(book, "participate"),
            ),
        )
        book.rules[-1]["success"] += book.confidence()
        book.rule(
            "confided",
            key,
            "tell",
            ["lead", "secret"],
            scene["confidence"],
            needs=[fact("shared")],
            effects=[dict(op="setFact", id="confided", value=True), cue("pickup")],
            repeat=f"You've told {lead} about that.",
        )
    else:
        book.topic("ask", o["ask"], "introduced")
        advance(
            book,
            key,
            "ask",
            [who, "ask"],
            requires=talk,
            hint=(f"Find out more from {name}.", f"Ask about {o['ask']}."),
        )


def suggest(book, label):
    word = book.plan["moves"][label].split()[0].upper()
    return f"Try the verb {word}."


def action_scene(book, key):
    a, o = book.plan, book.props
    scene = book.draft["script"][key]
    target = SUBJECT[key]
    name = o[target]
    combine = a["entry"] == "combine"
    portable = key == "supply" and combine
    book.object(
        target,
        key,
        scene["observe"],
        inspect="examine",
        portable=portable,
        aliases=prop_names(name, scene["scene"] + " " + scene["observe"]),
    )
    check = "seen_" + target
    asked = "aside" in scene and key != "stage"
    inspect = "talk" if asked else "examine"
    inspect_name = character(book, key) if asked else target
    focus = f"{book.greet} {a['lead']}" if asked else f"Examine the {name}"
    book.rule(
        check,
        key,
        inspect,
        [inspect_name],
        scene["observe"],
        needs=[fact("read_note", blocked=lead_in(book, ("arrival",)))],
        hint=(
            "Hear what your companion thinks."
            if asked
            else "Look closer before you act.",
            focus + ".",
        ),
    )
    needs = [fact(check, blocked=focus + " first.")]
    if asked:
        book.rules[-1]["repeat"] = scene["aside"]
        # Examining the subject elicits this same line from the companion.
        # A player who has heard it can already act on it.
        book.alternative("examined_" + target, "examine", [target])
    if key == "stage":
        if "aside" in scene:
            character(book, key)
        book.rule(
            "prepared",
            key,
            "perform_one",
            bind(book, "perform_one", key),
            scene["first"],
            needs=needs,
            hint=(scene["observe"], suggest(book, "perform_one")),
        )
        advance(
            book,
            key,
            "perform_two",
            bind(book, "perform_two", key),
            requires=[fact("prepared", blocked=scene["observe"])],
            hint=(scene["first"], suggest(book, "perform_two")),
            repeat=scene["after"],
        )
    elif portable:
        advance(
            book,
            key,
            "take",
            [target],
            requires=needs,
            effects=[move(target, "inventory")],
            hint=(scene["observe"], f"Take the {name} along."),
            repeat="You already picked it up.",
        )
    elif key == "gate" and combine:
        advance(
            book,
            key,
            "use",
            ["item", target],
            requires=needs,
            effects=[move("item", "offstage")],
            hint=(scene["observe"], f"Use the {o['item']} here."),
            repeat=scene["after"],
        )
    else:
        label = "act_" + key
        advance(
            book,
            key,
            label,
            bind(book, label, key),
            requires=needs,
            hint=(scene["observe"], suggest(book, label)),
            repeat=scene.get("after"),
        )


def compare(book):
    trial, subject = book.draft["trial"], book.props["test"]
    memory = trial["memory"]
    book.topic("criteria", memory, "considered")
    book.verbs["select"] = verb(["choose", "pick", "select"], noun())
    clue = f"Recall {memory}."
    instruction = trial["question"] + "\n" + trial["options"] + "\n" + clue
    book.object("test", "trial", instruction, inspect="examine")
    book.rule(
        "considered",
        "trial",
        "examine",
        ["test"],
        instruction,
        needs=[fact("read_note", blocked=lead_in(book, ("arrival",)))],
        hint=("Compare the possibilities.", f"Examine the {subject}."),
    )
    book.rule(
        "matched",
        "trial",
        "recall",
        ["criteria"],
        # The reason was given when we learned the rule. Repeat all options
        # beside both clues so the player doesn't have to scroll to compare.
        trial["options"] + "\n" + trial["instruction"],
        needs=[fact("considered")],
        hint=("Think back to what mattered earlier.", clue),
    )
    needs = [fact("matched", blocked=clue)]
    for i, (name, first, second) in enumerate(trial["rows"]):
        identifier = f"option_{i}"
        text = f"{name.capitalize()}  —  {first}  ·  {second}"
        book.object(identifier, "trial", text, name=name, visible="considered")
        if name != trial["answer"]:
            book.rule(
                f"try_{i}",
                "trial",
                "select",
                [identifier],
                text + "\nThat fits just one clue. " + clue,
                needs=needs,
            )
            continue
        book.rule(
            "solved",
            "trial",
            "select",
            [identifier],
            trial["result"] + afterwards(book, "trial"),
            repeat=trial["result"],
            needs=needs,
            cue_name="solve",
            hint=("Only one fits both clues.", trial["instruction"]),
        )


def compile_scenes(book):
    a, o, script = book.plan, book.props, book.draft["script"]
    book.object("letter", "arrival", script["arrival"]["result"], inspect="examine")
    advance(
        book,
        "arrival",
        "examine",
        ["letter"],
        requires=[],
        hint=(
            "Look for the first sign of what's ahead.",
            f"Examine the {o['letter']}.",
        ),
    )
    for key in order(a)[1:-1]:
        if key == "trial":
            compare(book)
        elif key in ("meeting", "square", "answer"):
            conversation(book, key)
        else:
            action_scene(book, key)
    for key in ("stage", "trial"):
        if "aside" in script[key]:
            book.rule(
                "aside_" + key,
                key,
                "talk",
                [character(book, key)],
                script[key]["aside"],
            )
    last = FINISHED[order(a)[-2]]
    for key, actor in book.entities.items():
        if key == "lead" or key.startswith("companion_"):
            actor["visibleWhen"] = [fact(last, False)]
    route(book)
