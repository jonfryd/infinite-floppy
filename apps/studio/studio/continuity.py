"""A continuity pass with the actual cast, props and movement rules in hand."""

from .naming import distinct, plain
from .outline import ENCOUNTERS, FINALS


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
        plan["entry"] in ("show", "give")
        and p["keeper"].lower() not in opening["opened"].lower()
    ):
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
    events = {
        "title": "Short memorable title using a detail already in this story. Two to four words, max 22 characters. No spoilers.",
        "task": f"Find the {p['item']} at {p['places']['supply']}, then {visit}. Explain exactly how that lets you approach {hero}.",
        "activity": f"At {p['places']['meeting']}. {ENCOUNTERS[plan['meeting']]} What do you actually do? Keep the central action of the brief. BEFORE obtaining evidence. No items change hands. No mention of the device, token or truth yet.",
        "memory": f"The {p['souvenir']} elsewhere depicts {', '.join(p['topics'].values())}. Connect the picture of the {p['topics']['true']} to why {hero} gives you the {p['token']}.",
        "reason": f"You showed {ally} the {p['token']}. Why does {hero} send you to the {plan['device']} at {p['places']['stage']} after that? {plan['sequence']} What purpose does this serve? Keep this result exactly: {plan['effect']}",
        "testReason": f"At {p['places']['trial']}, the {p['test']} has a {plan['trial']} problem. What explains its link to the mark on the {p['token']}? Why does solving it lead to the {p['decision']}?",
        "payoff": f"At {p['places']['finale']} what must you finally know from the {p['decision']} to act on your original goal? Give the answer and how we know it.",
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
        "sign",
        "decision",
        "task",
        "activity",
        "reason",
        "testReason",
    )
    record = writer.write(
        "continuity",
        {key: plan[key] for key in source_keys},
        f"""Edit the outline to fit the ACTUAL places, objects and actions below. The premise outranks any draft. Preserve its cause, priorities and timeline. Every step must be a practical thing someone in this situation would do. Keep the chain of evidence simple enough to retell. Explain how each action causes the next. Drop distractions.
{ally} stays at {p["places"]["square"]}. {hero} stays at {p["places"]["meeting"]}. No new characters, tools or obstacles. All characters are available until the decision. You never acquire anything except the {p["item"]} and the {p["token"]}. Each event under 30 words.""",
        events,
        temperature=0.4,
    )
    if len(record["title"]) > 24:
        record["title"] = record["title"][:25].rsplit(" ", 1)[0][:24]
    job = record["task"].lower()
    if p["item"] not in job or p["token"] in job.replace(p["item"], ""):
        record["task"] = admission(plan, p)
    plan.update(record)


def on_stage(scenes):
    """Mandatory story beats, as they actually appear to the player."""
    one, two, three = (scenes[k] for k in ("one", "two", "three"))
    return {
        "opening": one["opening"],
        "note": one["letter"],
        "entry": one["opened"],
        "meeting": two["entrance"],
        "together": two["exchange"],
        "clue": two["reply"],
        "evidence": two["present"],
        "discovery": three["show"],
        "conversation": three["ask"],
        "request": three["order"],
        **({"what_happened_next": three["second"]} if "second" in three else {}),
    }


def choices(writer, plan, props, *, scenes):
    """Write all commitments from the finished scenes before drafting outcomes."""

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
    final = writer.write(
        "decision",
        context,
        f"""At {props["places"]["finale"]} you have read the last document. Answer the question raised by the premise. Consider ONLY what is still in your power, from the facts you've learned. You are the protagonist, not the other people. What are three genuinely different, useful things you could do NOW? Respect your role, the setting and physical limits. Don't undo established events, predict someone else's choice or change a fact to fit a branch.
Offer a genuine choice of priorities. Each option leads somewhere different and answers the SAME question. Do not offer extra inspections or busywork after the answer is known. Include the most natural direct response first. Then give two equally plausible alternatives, not synonyms. Match any requested outcomes. A small choice can stay small. A real risk should be visible before committing. No artificial penalties, surprise villains, extra resources, instructions to read another clue, invented deadlines or arbitrary opposites. Only consequential trade-offs. Keep every option intelligible on its own.""",
        {
            k: {
                "command": "A short literal action you can take. Imperative verb and object. Two or three words. Different verb for each.",
                "price": "What exactly do I commit to? State the action and why I could want to do it, or one concrete opportunity I forgo. Plain words, under 14 words. No ending spoilers.",
            }
            for k in FINALS
        },
        check=check,
        temperature=0.55,
    )
    plan.update(final)
