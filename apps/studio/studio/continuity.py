"""A continuity pass with the actual cast, props and movement rules in hand."""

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


def guard_gate(plan, p, opening):
    # The writer knows about both objects. The protagonist has only the
    # first one. Catch accidental substitutions even after the final edit.
    late = p["token"].lower()
    present = p["item"].lower()

    def has_gift(text):
        return late in text.lower().replace(present, "")

    backup = {
        "find": f"You spot the {present} within reach.",
        "take": f"You pick up the {present}.",
        "item": f"Just the thing for getting into {p['places']['meeting']}.",
        "opened": admission(plan, p),
        "after": f"The way to {p['places']['meeting']} is clear.",
    }
    for k, line in backup.items():
        if has_gift(opening[k]):
            opening[k] = line
    if (
        plan["entry"] not in PHYSICAL
        and "gate" in opening
        and not mentions(opening["gate"], p["keeper"])
    ):
        opening["gate"] = (
            f"{p['keeper']} stands between you and {p['places']['meeting']}."
        )
    if not all(mentions(opening["opened"], name) for name in (p["item"], p["keeper"])):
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
        "activity": f"At {p['places']['meeting']}. {ENCOUNTERS[plan['meeting']]} What do you actually do? Keep the central action of the brief. BEFORE obtaining evidence. No items change hands. No mention of the device, token or truth yet.",
        "memory": f"The {p['souvenir']} elsewhere depicts {', '.join(p['topics'].values())}. Why does the picture of the {p['topics']['true']} remind {hero} to lend you the {p['token']}? Use the known origin. Do not involve the observer yet.",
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
        "turn",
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
    job = record["task"].lower()
    if p["item"] not in job or p["token"] in job.replace(p["item"], ""):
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
        "first": "Take the most natural direct option to accomplish the player's original goal.",
        "second": "Consider someone else who cares about the outcome. What if I make their concern my priority as well? Commit to a second approach which gives a different result for someone.",
        "third": "Find a different, practical response. Give the player another way to use what they've learned. Consider a compromise, a graceful exit or a creative solution.",
    }
    final = writer.write(
        "decision",
        context,
        f"""You have read the last document at {props["places"]["finale"]}. Design the last three choices for a player who has seen all these scenes and is ready to act. Give three concrete courses of action, all consistent with what we learned. Start from the outcomes. Imagine I play again to see what would change. What would bring me back? Each choice must favour a different priority. Take into account the actual responsibility of my role, my limits and my duties to the people involved. Resolve every part of the central question with each. A useful decision changes what actually happens to us or the other people. Give three honest, useful responses you might actually want to choose in that situation. Consider which actions are within the protagonist's power. Include the most natural direct option and all options expressly requested. Respect other people's agency, established relationships, physical constraints and the player's goal. Keep the scale right. Do not take away the obstacle that made this a difficult decision. Harmless fun can stay light. Be specific. Don't force heroics or sacrifices. No busywork like checking one more thing. No new facts, options that only differ by delay, reversals, punishments or invented deadlines. Ensure all three differ in substance as well as wording. No two versions of the same outcome. Do not assign anyone a new role or assume guilt without proof.""",
        {
            k: {
                "outcome": priorities[k]
                + " State the distinct result and how we get there. 25 words.",
                "intent": "Complete the sentence: You ... State exactly what you do. No judgement, prediction or outcome. 10 words.",
                "command": "A short imperative. Repeat the main verb and object from intent, omitting the articles. Two to four words.",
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
