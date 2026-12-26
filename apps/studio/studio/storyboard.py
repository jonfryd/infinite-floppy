"""Stage a short story before extracting nouns and commands for the parser."""

import re

from .dialogue import interlude
from .freedom import two_voices, without_reserve
from .journey import SUBJECT, order, steps
from .naming import distinct, plain
from .stories import is_person

NOUN = "One or two everyday words. No article, no names or punctuation."


def context(plan):
    data = {
        k: plan[k]
        for k in (
            "brief",
            "world",
            "you",
            "goal",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "identity",
            "custom",
            "direction",
            "design",
        )
    }

    return without_reserve(data) if two_voices(plan) else data


def rehearse(writer, plan):
    """Check time, ability and ownership before inventing puzzles and props."""
    design = plan["design"]
    working = context(plan)
    # Start afresh. Equipment in a rough outline can bias all later scenes
    # even if it is useless on this timescale.
    working["design"] = {k: v for k, v in design.items() if k != "means"}
    working["explicit_limits"] = plan["constraints"]
    rehearsal = writer.write(
        "rehearsal",
        working,
        """You are the practical director staging this short story in one continuous scene. The request sets the rules of reality. Honour them even when fantastic. Aim for a situation a reader could follow without explanation.
Work backwards from the requested experience. Imagine accomplishing it here, in the time and place available, with these physical abilities. What would someone really do? Prefer the simplest means already to hand. No waiting for results, special equipment, technical procedures, unrelated props or bystanders unless the situation requires them. Use ordinary contemporary resources for a present-day setting. Check that the idea is practical and safe for the people here. Prefer harmless materials. Leave anything fixed, awkward, dangerous or large in place. If the task is a shared activity, have both protagonists actually participate. Build a single thread from the activity to the revelation. The ending belongs to the player. Preserve optional events as possibilities at the end.""",
        {
            "parties": "In the author's own words, what relationship do we have right now? List groups affected by the decision. No ages or invented history. 18 words.",
            "timeline": "Distinguish what HAS already happened from what is STILL to come. Include only dates and deadlines the author supplies. 24 words.",
            "pitfall": "What could prevent us from seeing results in the time and place available? 14 words.",
            "resource": "Name ONE everyday physical object or natural ability that makes immediate results possible. What exactly does the protagonist hold or use? Plain noun only, no procedure. One to three words.",
            "means": "Use exactly that resource. Who handles it? How does it work and how do we get immediate feedback without waiting, changing the tool or moving to a different location? 26 words.",
            "business": "Three different, specific things the protagonist can do without any knowledge of private motives or revelations. Make one a memorable interaction with the other character. 32 words.",
            "connection": "A detail the protagonist can notice about the other person. Why would asking about it bring the truth out now? 22 words.",
            "opportunity": "What optional moment did the author explicitly ask us to offer in one ending? Preserve it in their words. If none write none. 12 words.",
        },
        temperature=0.36,
    )
    rehearsal.pop("pitfall")
    design.update(rehearsal)


def completion(plan, trial):
    """The last action should deliver what the player came here to do.

    In one arc the two-part action finishes the activity. In another
    there is still a step to take after it. Don't manufacture results
    for a preparatory choice or a description we only have to match.
    """
    if trial["timing"] == "outcome" and trial.get("focus") == "activity":
        return next(key for key in reversed(order(plan)) if key in ("gate", "stage"))
    return None


def task_context(trial):
    """The writer prepares the options. Only the player gets to pick one."""
    if trial.get("focus") in ("personal", "evidence"):
        # The description and the actual question enter the story later.
        # Handing them to the author here invites a character to choose.
        return {"timing": trial["timing"], "introduce_later": trial["subject"]}
    return {
        "timing": trial["timing"],
        "compare": trial["subject"],
        "purpose": trial["question"],
        **({"selected": trial["result"]} if trial["timing"] == "preparation" else {}),
    }


def names_for(writer, plan, scenes):
    """Repair a repeated place name without throwing away the story."""
    taken = {}

    def name(text):
        return re.sub(r"'S\b", "'s", plain(text).title())

    def compact(value):
        return re.sub(r"[^a-z0-9]", "", value.lower())

    def usable(value):
        return (
            0 < len(value) <= 24 and value[0].isalpha() and compact(value) not in taken
        )

    for scene in scenes.values():
        if "place" not in scene:
            continue
        place = name(scene["place"])
        if not usable(place):
            options = writer.write(
                "location",
                {
                    "setting": plan["world"],
                    "scene": scene,
                    "unavailable": sorted(taken.values()),
                },
                "Give three alternative short names for the spot where this action takes place. Different from all names in unavailable. Use a smaller nearby part of the place if sensible.",
                {
                    k: "Unique location. Two short words."
                    for k in ("here", "nearby", "another")
                },
                temperature=0.66,
            )
            # Several moments can happen at the same spot in a confined
            # setting. Distinguish nearby positions if even the suggested
            # landmarks are already spoken for.
            base = place if place and place[0].isalpha() else "View"
            candidates = [name(v) for v in options.values()]
            candidates.extend(
                f"{side} {base[: 23 - len(side)].strip()}"
                for side in (
                    "Near",
                    "Far",
                    "Left",
                    "Right",
                    "Upper",
                    "Lower",
                    "Inner",
                    "Outer",
                    "Central",
                )
            )
            place = next(v for v in candidates if usable(v))
        scene["place"] = place
        taken[compact(place)] = place


def company(plan, key, scene):
    """Make the people available in the parser explicit to the scene writer."""
    if key == "square":
        return plan["lead" if two_voices(plan) else "friend"]
    if key in ("meeting", "answer", "finale") or scene.get("company") == "together":
        return plan["lead"]
    return None


def sketch(writer, plan, trial):
    """The story exists before we extract locations, props or commands."""
    design = plan["design"]
    combine = design["handling"] == "combine"
    lead, friend = plan["lead"], plan["friend"]
    groups = steps(plan)
    both = next(g for g in groups if len(g) == 2)
    action = {
        "arrival": "Begin with the specific event the author requested. Show what you want and why. No secrets yet. Give the reader an immediate stake in it.",
        "meeting": f"Meet {lead}. They say the line in the plan. Let us do one thing together. Add a visible tell that will mean more later.",
        "square": f"You and {lead} take a moment for a personal exchange. Something you've JUST done prompts a very personal remark. One specific question you want to ask them about that remark and the little truth that slips out in reply. Give us their exact words. Stay in the moment. No backstory. Keep the main news private."
        if two_voices(plan)
        else f"A brief encounter with {friend}. Give us one useful specific fact from personal experience, in their own voice. Respect the timing of this encounter relative to the main event. Respect their precise role in the request.",
        "supply": "Pick up the one small thing we will use later."
        if combine
        else "A first attempt at something you WANT to do. A specific small success or setback to build on.",
        "gate": "Put the carried thing to use here."
        if combine
        else "You act on what just happened. Make something change that matters to someone. No literal barrier.",
        "memory": "An intentional deed that makes you notice a detail which influences your next action. Describe the deed, and what you notice.",
        "stage": "You take action. Give two CONSECUTIVE, intentional physical or social actions by the protagonist. One makes the other possible. Complete a specific part of the central activity. No choosing, comparing or pointing to a result.",
        "trial": "Get ready to act by choosing the single example given in the task. This happens now, before the main activity. Do nothing more with it yet."
        if trial["timing"] == "preparation"
        else "Let us see three results of our efforts. How did we get them? They must all be available already. We will identify the one that best fits. Leave the big personal question open.",
        "finale": f"An intimate final moment with {lead}. Their actual question. No answer yet.",
    }
    # When the task is getting to know another person, repeatedly
    # manipulating an object adds little. Act on what they say instead.
    shared = {}
    finish = completion(plan, trial)
    if finish:
        action[finish] += (
            f" Complete the activity the author requested ON THE PAGE here. How do we actually get our three {trial['subject']} to compare?"
            " Show this happening. Do more than just prepare for it."
        )
    if trial.get("focus") in ("personal", "evidence"):
        action["trial"] = (
            f"Only now do we encounter a set of three {trial['subject']}. How do we come across them here? "
            "No distinguishing details. Never compare or identify one."
        )
        if trial["focus"] == "personal" and two_voices(plan) and not combine:
            shared = interlude(writer, plan, trial["subject"], order(plan))
    # Keep compiler names such as gate or stage out of the storytelling
    # context. Even a field name can prompt an unrelated locked door.
    labels = {key: f"scene_{i + 1}" for i, key in enumerate(order(plan))}
    voices = (
        "Only two voices. Let their relationship develop through what they do and say."
        if two_voices(plan)
        else f"{friend} appears ONLY in {labels['square']}."
    )
    pivot = next(group for group in groups if "meeting" in group)
    nearby = [
        k
        for k in ("supply", "gate", "stage", "memory", "trial")
        if next(i for i, g in enumerate(groups) if k in g) > groups.index(pivot)
    ]
    fields = {
        labels[key]: {
            "place": "A distinct nearby spot within this setting. Two words. If space is tight, choose a different position in the same room.",
            **(
                {"company": ("together",) if key in shared else ("together", "alone")}
                if key in nearby
                else {}
            ),
            "beat": (
                (
                    "Act on your own before the encounter. "
                    if key not in nearby
                    and key in ("memory", "supply", "gate", "stage", "trial")
                    else ""
                )
                + action[key]
                + " 25-35 words."
            ),
        }
        for key in labels
        if key != "answer"
    }

    # The revelation happens in an existing room. Its content is
    # already fixed by the director. Only the conversation writer
    # needs to turn that fact into speech.
    reveal = labels["answer"]
    fixed = {}
    if shared:
        fixed["fixed_dialogue"] = {labels[k]: v for k, v in shared.items()}
        for key in shared:
            del fields[labels[key]]["beat"]
        voices += " The dialogue in fixed_dialogue is already written. Just choose where each of those exchanges takes place."
    scenes = writer.write(
        "short_story",
        {
            **context(plan),
            "task": task_context(trial),
            **fixed,
            "fixed_scene": {reveal: {"speaker": lead, "reveals": design["truth"]}},
        },
        f"""Write a captivating short story for a reader who knows nothing in advance. Open with the exact situation and goal from the request. The practical task is in service of this goal. Write in second person with direct speech. Give the reader an actual scene to remember, a specific image and a line they might quote to a friend. Respect the brief. If asked to be funny, make an actual joke. If there is a new law, make it happen before our eyes straight away.
Let the activity itself drive events. Use the specified resource, means, business and connection in the plan. Show the resource performing the central task. Use the same kind throughout. Honour the timeline. Don't invent more dates, schedules or deadlines. Establish the practical goal early. Only the reader can choose, in {labels["trial"]}. No earlier scene may identify, indicate, rank or point to a particular candidate. No positions, order or names for options. Make us actually do the activity that produces the alternatives. After the selection nobody repeats it. Work out who has what, what they can do with it, and how the results can be seen in time. Establish those facts early. Decide on ONE consistent set of objects, people and physical rules. Give each character a voice and a reason to do what they do. Include at least one memorable, specific exchange of direct dialogue. If this is a comedy make us laugh with a joke we can actually hear. Respect the protagonist’s agency. No commitments or decisions on their behalf. Leave any intimate physical contact for a possible ending. No decisions for the protagonist. Prioritise the activity the reader requested. Keep the requested relationship and its current stage in mind. Do not resolve the central conflict, even partially. Leave all alternatives physically possible. No references to games or puzzles. No scavenger hunt, random errands, mysterious messages, generic metaphors or filler. Show the planned payoff on the page before the decision. Every major action needs a consequence, including things we build or prepare. Let us see that consequence at the right moment. Just once. Save the central event for when there has been time to set it up. Never act like a person you have just met hasn't arrived yet. Each action needs a reason someone in this situation would actually care about. Let ordinary stakes stay ordinary. Avoid re-stating feelings.
Two independent short scenes, {labels[both[0]]} and {labels[both[1]]}, may be read in EITHER order. Neither depends on the other. {voices} Before {labels["meeting"]}, do NOT interact with {lead} at all. Show only your own actions. Any scene before the meeting should make sense in their absence. The missing scene {reveal} is already written. Keep the news hidden until then. React to it afterwards. Where company is offered, choose together for {lead} to accompany you and contribute. You may do things by yourself too. Keep facts consistent across the arc, from how a device works to who is holding it. Keep characters true to themselves. {"One small object travels between scenes." if combine else "Act in place. Choose distinct, purposeful actions. No collecting things or inventing a tool for each step."}""",
        fields,
        temperature=0.82 + plan["freedom"] * 0.0015,
        deliberate=True,
        tokens=1920,
    )
    scenes[reveal] = {"beat": design["truth"]}
    for key, exchange in shared.items():
        scenes[labels[key]].update(beat="A private exchange.", exchange=exchange)
    names_for(writer, plan, scenes)
    return {k: scenes[label] for k, label in labels.items()}


def outline(writer, plan, trial):
    board = sketch(writer, plan, trial)
    combine = plan["design"]["handling"] == "combine"
    roles = {
        "arrival": {"subject": "Something to examine that sets up the story. " + NOUN},
        "supply": {"subject": "The small object we take. " + NOUN}
        if combine
        else {"subject": "Visible focus of the activity. " + NOUN},
        "gate": {"subject": "The fixture on which we use the object. " + NOUN}
        if combine
        else {"subject": "Visible focus of the activity. " + NOUN},
        "memory": {"subject": "What catches our eye here. " + NOUN},
        "stage": {
            "subject": "What draws our attention first. " + NOUN,
        },
        "finale": {"subject": "A landmark or feature of this setting. " + NOUN},
    }
    parts = {k: f"part_{i + 1}" for i, k in enumerate(board)}

    def check(data):
        for k in roles:
            for field, text in data[parts[k]].items():
                value = plain(text).lower()
                distinct(value, plan["lead"], plan["friend"])
                data[parts[k]][field] = value

        def get(k, field):
            return data[parts[k]][field]

        if combine:
            item = get("supply", "subject")
            if is_person(item, plan):
                raise ValueError(
                    "The item to pick up must be a small inanimate object."
                )
            for k in SUBJECT:
                if k not in ("supply", "trial"):
                    distinct(item, get(k, "subject"))
            distinct(item, trial["subject"], *(row[0] for row in trial["rows"]))

    data = writer.write(
        "staging",
        {
            "story": {parts[k]: v for k, v in board.items()},
            "lead": plan["lead"],
            "other": company(plan, "square", board["square"]),
            "reserved_subject": trial["subject"],
        },
        """Pick specific nouns a reader can picture. A subject locates the action. It need not be the target of the action. No abstract subjects, people or proper names for objects. Keep subjects distinct from reserved_subject. A subject can only be something visible or perceptible before our action. Never name the news before it breaks.""",
        {
            **{parts[k]: roles[k] for k in board if k in roles},
            "title": "Intriguing book title drawn from a distinctive detail of these events. No spoilers. Two or three words, under 24 characters.",
            "label": "Time or period of the story. No invented calendar year. Eight characters.",
            "genre": "Story genre in two words.",
        },
        check=check,
        temperature=0.49,
    )
    for k, n in (("title", 24), ("label", 12), ("genre", 24)):
        plan[k] = (
            data[k] if len(data[k]) <= n else data[k][: n + 1].rsplit(" ", 1)[0][:n]
        )
    for k in roles:
        board[k].update(data[parts[k]])
    board["trial"]["subject"] = trial["subject"]
    plan["entry"] = plan["design"]["handling"]
    writer.report(title=plan["title"])
    props = {
        "places": {k: v["place"] for k, v in board.items() if "place" in v},
        **{v: board[k]["subject"] for k, v in SUBJECT.items()},
    }
    if combine:
        board["supply"]["command"] = "take " + props["item"]
        board["gate"]["command"] = f"use {props['item']} on {props['keeper']}"
    plan["device"] = props["instrument"]
    return props, board
