"""A continuity pass with the actual cast, props and movement rules in hand."""

import re

from .naming import distinct, mentions, plain
from .outline import ENCOUNTERS, FINALS, PHYSICAL


def admission(plan, p):
    """The actual first puzzle. Keep its solution separate from the later gift."""
    key, keeper = p["item"], p["keeper"]
    return {
        "build": f"You fasten the {key} to the {keeper}. It holds.",
        "repair": f"You use the {key} on the {keeper}. It moves a fraction, sticks, then gives way.",
        "give": f"You hand the {key} to {keeper}. A nod. You can pass.",
        "show": f"You show the {key} to {keeper}, then put it away. You're waved through.",
    }[plan["entry"]]


def mentions_gift(text, p):
    # A ring is not a spring. The full name of the early object wins
    # where both it and the gift end in the same word.
    early = r"(?<!\w)" + re.escape(p["item"]) + r"(?!\w)"
    return mentions(re.sub(early, " ", text, flags=re.I), p["token"])


def early_exchange(text, token):
    """The gift changes hands exactly once, after identifying the picture."""
    # A character may wear an object or tell us how they recognize it.
    # A transfer uses the noun as its object, sometimes without adjectives.
    noun = token.rsplit(" ", 1)[-1]
    return bool(
        re.search(
            r"(?<!without )\b(?:hands?|handing|pass(?:es|ing)?|giv(?:es?|ing)|lend(?:s|ing)?|"
            r"accept(?:s|ing)?|receiv(?:es?|ing))\b[^.!?\n]*?\b"
            + re.escape(noun)
            + r"\b",
            text,
            re.I,
        )
    )


def guard_gate(plan, p, opening):
    # The writer knows about both objects. The protagonist has only the
    # first one. Catch accidental substitutions even after the final edit.
    present = p["item"].lower()
    backup = {
        "find": f"You spot the {present} within reach.",
        "take": f"You pick up the {present}.",
        "item": f"Just the thing for getting into {p['places']['meeting']}.",
        "opened": admission(plan, p),
        "after": f"The way to {p['places']['meeting']} is clear.",
    }
    for k, line in backup.items():
        if mentions_gift(opening[k], p):
            opening[k] = line
    if (
        plan["entry"] not in PHYSICAL
        and "gate" in opening
        and not mentions(opening["gate"], p["keeper"])
    ):
        opening["gate"] = (
            f"{p['keeper']} stands between you and {p['places']['meeting']}."
        )
    # "You slide the wedge under the latch" explains how a repair
    # works even if the labels are "iron wedge" and "door latch".
    names = (p["item"], p["keeper"])
    if not all(mentions(opening["opened"], name.split()[-1]) for name in names):
        opening["opened"] = backup["opened"]


def edit(writer, plan, props):
    p = props
    hero = plan["lead"]
    ally = plan["friend"]
    visit = {
        "build": f"build the required device by attaching the {p['item']} to the {p['keeper']}",
        "repair": f"use the {p['item']} on the {p['keeper']}",
        "give": f"give the {p['item']} to a third person, {p['keeper']}",
        "show": f"show the {p['item']} to a third person, {p['keeper']}",
    }[plan["entry"]]
    # The first draft proposed actions before their objects were cast. From
    # here on the fixed tangible props win over any earlier suggestions.
    # Solving an index can tell you where to go. A hand on a clock or a
    # carved symbol needn't physically open a door in every setting.
    last_step = {
        "symbols": "The last emblem identifies where to find the document.",
        "clock": "Reconstructing the correct hour identifies the entry to look up.",
        "combination": "A three-digit combination gives access to the document.",
    }[plan["trial"]]
    events = {
        "title": "Short memorable title using a detail already in this story. Two to four words, max 22 characters. No spoilers.",
        "task": f"Find the {p['item']} at {p['places']['supply']}, then {visit}. Explain exactly how that lets you approach {hero}.",
        "activity": f"At {p['places']['meeting']}. {ENCOUNTERS[plan['meeting']]} What do you actually do? Keep the central action of the brief. Before obtaining evidence, a physical action involving only the two people. The {p['souvenir']} is somewhere else. No items change hands. No mention of the device, token or truth yet.",
        "memory": f"The {p['souvenir']} elsewhere depicts {', '.join(p['topics'].values())}. What does the {p['topics']['true']} identify that helps {hero} pick out the {p['token']}? A literal connection such as its owner, place of use or emblem. No analogy. Respect origin.",
        "reason": f"You carry the {p['token']}. What do you need to see or reach at {p['places']['stage']}? {plan['sequence']} This result only: {plan['effect']}. You take nothing.",
        "testReason": f"At {p['places']['trial']} is a {p['test']}. {last_step} Explain its modest purpose here.",
        "payoff": f"At {p['places']['finale']} what exact detail in a {p['decision']} could support what we heard, or clarify a choice? Use a credible original source. No twists.",
    }
    source_keys = (
        "brief",
        "world",
        "you",
        "lead",
        "leadRole",
        "friend",
        "friendRole",
        "goal",
        "constraints",
        "custom",
        "direction",
        "scene",
        "observation",
        "confirmation",
        "origin",
        "sign",
        "question",
        "task",
        "activity",
    )
    record = writer.write(
        "continuity",
        {key: plan[key] for key in source_keys},
        f"""Edit the outline to fit the ACTUAL places, objects and actions below. The premise outranks any draft. Preserve its cause, priorities and timeline. Every step must be a practical thing someone in this situation would do. Keep the chain of evidence simple enough to retell. Explain how each action causes the next. Drop distractions.
{ally} stays at {p["places"]["square"]}. {hero} stays at {p["places"]["meeting"]}. No new characters, tools or obstacles. All characters are available until the decision. You never acquire anything except the {p["item"]} and the {p["token"]}. Each event under 24 words.""",
        events,
        temperature=0.4,
    )
    if len(record["title"]) > 24:
        record["title"] = record["title"][:25].rsplit(" ", 1)[0][:24]
    if early_exchange(record["activity"], p["token"]):
        record["activity"] = ENCOUNTERS[plan["meeting"]]
    job = record["task"].lower()
    if not mentions(job, p["item"]) or mentions_gift(job, p):
        record["task"] = admission(plan, p)
    record["testReason"] = last_step + " " + record["testReason"]
    plan.update(record)


def on_stage(scenes):
    """Mandatory story beats, as they actually appear to the player."""
    one, two, three = (scenes[k] for k in ("one", "two", "three"))
    return {
        "opening": one["opening"],
        "note": one["letter"],
        "observer": one["ally"],
        "greeting": one["talk"],
        "entry": one["opened"],
        "meeting": two["entrance"],
        "invitation": two["invitation"],
        "together": two["exchange"],
        "clue": two["reply"],
        "evidence": two["present"],
        "discovery": three["show"],
        "conversation": three["ask"],
        "request": three["order"],
        **({"what_happened_next": three["second"]} if "second" in three else {}),
        **({"found": three["solved"]} if "solved" in three else {}),
    }


def choices(writer, plan, props, *, scenes):
    """Plan all three outcomes from what the player was guaranteed to see."""

    def check(final):
        labels = []
        for k in FINALS:
            entry = final[k]
            entry["command"] = plain(entry["command"])
            label = entry["command"].lower()
            labels.append(label)
            if not 2 <= len(label.split()) <= 5 or len(label) > 34:
                raise ValueError(
                    "Use a short verb and object for each action. No more than 34 characters."
                )
        distinct(*labels)

    context = {
        k: plan[k]
        for k in (
            "brief",
            "direction",
            "you",
            "lead",
            "roles",
            "friend",
            "constraints",
            "question",
        )
    }
    context["what_you_have_seen"] = on_stage(scenes)
    context["last_scene"] = scenes["three"]["arrival"]
    context["last_document"] = scenes["three"]["document"]
    priorities = {
        "first": "Take the direct approach to the protagonist's goal. Show who gains what.",
        "second": "Find another defensible answer to the main question. Whose interests besides your own could you consider? Change who gets what or where we end up.",
        "third": "Find a practical third answer using what we learned. Consider a compromise or a different long-term goal. What changes for a person this time?",
    }
    final = writer.write(
        "decision",
        context,
        f"""After reading the document at {props["places"]["finale"]}, what decision could turn the story in three different directions? Think about the people, their original problem and what matters to them. The discovery and conversation establish what happened. Keep the people, actions and causes fixed across all three futures. Do not invent a twist or resolve any conflict by changing the facts. Honour what the brief asked the player to decide. Distinguish the protagonist's goal from what other people want. Each command must make a real difference to someone's future. Three techniques to achieve the same result are ONE choice. If one step is obviously necessary, let it happen in every ending. Decide what else to protect, where to go from there or how to treat someone. Imagine three distinct final scenes.
Each must be an honest option a person in this role could choose while fulfilling their responsibilities. Use only what is available. Don't force people to abandon someone or betray their trust unless the request calls for that conflict. Physical obstacles, unavailable equipment and obligations still apply at the end. Show a credible way around them using only what we have, or choose another course. Do not ignore a key character, assume guilt or promise someone else's consent. Show how each option addresses the original problem and what becomes of everyone affected. Keep the stakes in proportion to this story. Let a good idea work. No new facts, detours, arbitrary trade-offs, time penalties or punishment for playing.""",
        {
            k: {
                "outcome": priorities[k]
                + " Describe the action, its practical effect and the distinct result for the people in the brief. 30 words.",
                "command": "What does the protagonist do to bring this about? Short imperative with specific verb and object. Omit articles. Two to four words.",
                "intent": "Why pick it? State the priority this option protects. Start with a verb. No spoilers or guarantees. 10 words.",
            }
            for k in FINALS
        },
        check=check,
        temperature=0.55,
        deliberate=True,
    )
    # The legacy format uses "price" for the line shown at confirmation.
    for entry in final.values():
        entry["price"] = entry.pop("intent")
    plan.update(final)
