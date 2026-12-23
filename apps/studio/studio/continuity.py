"""A continuity pass with the actual cast, props and movement rules in hand."""

import re
from copy import copy

from .perspective import trail
from .naming import distinct, mentions, plain
from .outline import ENCOUNTERS, FINALS, PHYSICAL


def admission(plan, p):
    """The actual first puzzle. Keep its solution separate from the later gift."""
    key, keeper = p["item"], p["keeper"]
    if trail(plan):
        return f"You remember the {key} and {plan['cross']} the {keeper}. The way is clear."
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
        "take": f"You recognize the pattern of the {present}."
        if trail(plan)
        else f"You pick up the {present}.",
        "item": f"Just the thing for getting into {p['places']['meeting']}.",
        "opened": admission(plan, p),
        "after": f"The way to {p['places']['meeting']} is clear.",
    }
    for k, line in backup.items():
        if mentions_gift(opening[k], p):
            opening[k] = line
    if trail(plan):
        # The clue stays at the observation site. Don't make it the object
        # of the proposed action or a tool at the crossing. A comparison
        # with the clue's rhythm or shape is still a useful hint.
        clue = present.rsplit(" ", 1)[-1]
        if not mentions(p["keeper"], clue):
            target = rf"(?:the |a |an |this |your )?(?:{re.escape(present)}|{re.escape(clue)})\b(?!['’]s)"
            if re.search(rf"\byou (?:could|can) \w+ {target}", opening["take"], re.I):
                opening["take"] = (
                    f"You could {plan['cross']} the {p['keeper']} using what you learned here."
                )
            if re.search(
                rf"\b(?:with|using|carrying) {target}", opening["opened"], re.I
            ):
                opening["opened"] = backup["opened"]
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
    names = (p["keeper"],) if trail(plan) else (p["item"], p["keeper"])
    switched_person = trail(plan) and re.search(
        r"\b(?:I|my|me)\b", opening["opened"], re.I
    )
    if switched_person or not all(
        mentions(opening["opened"], name.split()[-1]) for name in names
    ):
        opening["opened"] = backup["opened"]


def physical_review(writer, plan, o, one):
    """Check physical actions before the next scene uses them as facts."""
    # The reader must distinguish the speaker from the player, with no
    # protagonist instructions or changes to the seeds for later scenes.
    reader = copy(writer)
    reader.viewpoint = {}
    review = reader.write(
        "physical_review",
        {
            "traveler": plan["perspective"]["form"],
            "observed_elsewhere": o["item"],
            "obstacle": o["keeper"],
            "plan": plan["task"],
            "directions_and_result": [one[k] for k in ("take", "request", "opened")],
            "speaker_later": [plan["roles"]["lead"], plan["leadRole"]],
            "speaker_words": plan["memory"],
        },
        """Check two independent physical facts in these scenes.
1. Only the traveler should move. The traveler remembers an observation from a different place. Is there an explicit instruction or action carrying material from that place, manipulating the obstacle, or using a tool? Select manipulation only for a physical intervention. Passing through, following a current, waiting and changing your own motion or body are all travel. Obstacles can move naturally. Metaphors and comparisons are harmless.
2. The speaker later is a DIFFERENT being. Check their own words alone. Do they claim a body part their own form cannot have? Mark impossible only for a literal first-person claim of incompatible anatomy. Treat fictional anatomy or a lack of description as plausible.""",
        {
            "crossing": ("travel", "manipulation"),
            "speaker": ("plausible", "impossible"),
        },
        temperature=0.1,
    )

    if review["speaker"] == "impossible" and mentions(plan["memory"], "my"):
        plan["memory"] = f"I noticed the {o['token']} near the {o['topics']['true']}."
    if review["crossing"] == "travel":
        return

    # Keep the action verb. It may need a preposition when the player
    # passes the obstacle instead of acting on it. Use only a memory.
    stem = plan["cross"].split()[0]
    repair = reader.write(
        "passage_revision",
        {
            "traveler": plan["perspective"]["form"],
            "observed_elsewhere": o["item"],
            "method": plan["task"],
            "phrase": f"You {stem} ... the {o['keeper']}.",
        },
        """Only you move. Leave both the clue and the obstacle exactly as they are. Fit the movement to this body and to the method. The traveler carries only a memory. No tools, repairs, objects or people. Restore the natural English preposition in the phrase. Pick direct if the verb takes a direct object.""",
        {
            "link": (
                "direct",
                "through",
                "over",
                "past",
                "under",
                "across",
                "along",
                "around",
            ),
            "lesson": "What possible movement does this clue suggest? Start with 'You could'. Give the physical detail from the method. Omit the obstacle's name. 14 words.",
        },
        temperature=0.25,
    )
    link = repair["link"]
    plan["cross"] = stem if link == "direct" else f"{stem} {link}"
    one.update(
        take=repair["lesson"],
        request=f"You could {plan['cross']} the {o['keeper']}.",
        opened=admission(plan, o),
        after=f"You still know how to pass the {o['keeper']}.",
    )
    guard_gate(plan, o, one)


def edit(writer, plan, props):
    p = props
    hero = plan["lead"]
    ally = plan["friend"]
    visit = (
        f"{plan['cross']} the {p['keeper']}"
        if trail(plan)
        else {
            "build": f"build the required device by attaching the {p['item']} to the {p['keeper']}",
            "repair": f"use the {p['item']} on the {p['keeper']}",
            "give": f"give the {p['item']} to a third person, {p['keeper']}",
            "show": f"show the {p['item']} to a third person, {p['keeper']}",
        }[plan["entry"]]
    )
    # The first draft proposed actions before their objects were cast. From
    # here on the fixed tangible props win over any earlier suggestions.
    # Solving an index can tell you where to go. A hand on a clock or a
    # carved symbol needn't physically open a door in every setting.
    last_step = {
        "patterns": "The last signal in a short burst leads to the final clue.",
        "echoes": "One signal is the same at both sites and leads to the final clue.",
        "symbols": "The last emblem identifies where to find the document.",
        "clock": "Reconstructing the correct hour identifies the entry to look up.",
        "combination": "A three-digit combination gives access to the document.",
    }[plan["trial"]]
    events = {
        "title": "Short memorable title using a detail already in this story. Two to four words, max 22 characters. No spoilers.",
        "task": f"Find the {p['item']} at {p['places']['supply']}, then {visit}. Explain exactly how that lets you approach {hero}.",
        "activity": f"At {p['places']['meeting']}. {ENCOUNTERS[plan['meeting']]} What do you actually do? Keep the central action of the brief. Before obtaining evidence, a physical action involving only the two people. The {p['souvenir']} is somewhere else. No items change hands. No mention of the device, token or truth yet.",
        "memory": f"{hero}'s actual spoken line after you identify the {p['topics']['true']} on the {p['souvenir']}. Why does that picture remind you of your {p['token']}? Name the {p['topics']['true']} and a specific link to the appearance, owner or use of the {p['token']}. Respect origin. Use I. No quotes, conclusion about what happened or claims of proof. 14 words.",
        "reason": f"You carry the {p['token']}. What do you need to see or reach at {p['places']['stage']}? {plan['sequence']} This result only: {plan['effect']}. You take nothing.",
        "testReason": f"At {p['places']['trial']} is a {p['test']}. {last_step} Explain its modest purpose here.",
        "payoff": f"What key fact is still missing after the two accounts? At {p['places']['finale']} an existing {p['decision']} should help us check it. Give one specific independent detail its author could have recorded at the time. This must help answer the central question. No twists.",
    }
    possessions = (
        f"You never acquire anything except the {p['item']} and the {p['token']}."
    )
    if trail(plan):
        possessions = "Nothing is portable. Remember sensory details and share them."
        # Keep the initial meeting independent of later discoveries. Let the
        # last scene reveal the evidence before the author proposes solutions.
        del events["activity"], events["payoff"]
        events.update(
            task=f"Examining the {p['item']} at {p['places']['supply']} teaches you how to {visit} at {p['places']['gate']}. Explain the exact lesson and why it works.",
            memory=f"{hero}'s own words. The {p['topics']['true']} is a landmark. What did you first notice about the {p['token']} near that landmark? Begin 'I'. Name both. No explanation, comparisons or conclusions. 15 words.",
            reason=f"You remember the {p['token']}. What needs checking at {p['places']['stage']}? {plan['sequence']} This result only: {plan['effect']}.",
            testReason=f"The {p['test']} and the {p['token']} each produce a pair of signals. {last_step} Explain their connection. No names of signals."
            if plan["trial"] == "echoes"
            else f"A {p['test']} produces three signals in one burst. {last_step} Explain why the order matters, tying it to the {p['token']} without specifying the order or naming the signals.",
        )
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
{ally} stays at {p["places"]["square"]}. {hero} stays at {p["places"]["meeting"]}. No new characters, tools or obstacles. All characters are available until the decision. {possessions} Each event under 24 words.""",
        events,
        temperature=0.4,
    )
    if len(record["title"]) > 24:
        record["title"] = record["title"][:25].rsplit(" ", 1)[0][:24]
    if "activity" in record and early_exchange(record["activity"], p["token"]):
        record["activity"] = ENCOUNTERS[plan["meeting"]]
    job = record["task"].lower()
    if not mentions(job, p["item"]) or mentions_gift(job, p):
        record["task"] = plan["task"] if trail(plan) else admission(plan, p)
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
    if plan.get("revelations"):
        context["after_the_news"] = (
            "The characters have just shared the news. Give the player different "
            "answers to the original question. If either yes or no is possible, "
            "include both. Leave each person free to decide."
        )
    context["what_you_have_seen"] = on_stage(scenes)
    context["last_scene"] = scenes["three"]["arrival"]
    context["last_observation" if trail(plan) else "last_document"] = scenes["three"][
        "document"
    ]
    priorities = {
        "first": "Pursue the protagonist's immediate goal as directly as possible.",
        "second": "Try another defensible answer. Consider another person's priority. Change who gets what or where we end up.",
        "third": "Find a practical third course. Consider a compromise or a different priority.",
    }
    planning = {}
    problem = "original" if trail(plan) else "human"
    if trail(plan):
        context["decision_limits"] = (
            "You are here alone. Your only possible helpers are the two witnesses you met. "
            "They can pass on news or show a route, never change the physical conditions. "
            "No new allies, new resources or control over natural forces, even through cooperation. "
            "A signal only conveys information. Explain who acts on it and how, within their limits. "
            "Name a concrete target or destination in each command. Use ordinary words."
        )
        # Treat the cause as a given. Plan three different futures for
        # the same beneficiary before writing the actions on the menu.
        planning["need"] = (
            "Name the individual or group in need from the brief. What do they still need? "
            "For a personal quest, you alone. One sentence, 14 words."
        )
        planning["fixed"] = (
            "Which physical condition is beyond EVERYONE's control? This stays exactly as it is. 12 words."
        )
        planning["futures"] = {
            "first": "Give them immediate relief using what is already here. Show the result in 10 words.",
            "second": "Help them adapt to different conditions. What is their new life like? 10 words.",
            "third": "What changes for them if you take a lasting role in their lives or pass on a skill? 12 words.",
        }
        priorities = {
            k: f"Bring about the {k} future for the SAME beneficiary. Meet their need now, with the cause left untouched."
            for k in FINALS
        }
    final = writer.write(
        "decision",
        context,
        f"""Read the story as the protagonist, {"now" if trail(plan) else "standing"} at {props["places"]["finale"]}. What have you learned? Answer the actual question in the brief with three different decisions a person in this role could make right now. Give each a distinct, plausible result for a person in the story. Three techniques to reach the same result are ONE option. Think of one moment we could play out for each. If a necessary step is obvious, make it common to all three options and vary what matters after that. Make each a defensible decision. Never force betrayal, abandonment or cruelty just to create a cost.
Start from the same facts, people and history each time. Respect the original reasons, obligations, scarce resources, and physical limits. Choose actions you can take with what we have actually seen. Don't add a way around an obstacle. A character's wish may still be impossible. No new problem, assumption, person, motive, relationship, supply or tool.
Whose fate or relationship is still undecided? Include people out of sight. Follow each choice far enough to change their situation. Answer the main question before you stop. If someone needs help, the decision is how to help them. Don't end with an intermediate task complete and the {problem} problem forgotten. Someone else agreeing, an accusation being true or a lucky break is never automatic. If a long-term outcome is uncertain, show what the people concerned actually gain now. Keep the stakes in proportion to this story.""",
        {
            **planning,
            **{
                k: {
                    "outcome": priorities[k]
                    + " Give the action, the known fact that makes it possible and what becomes of the people in the request, even if they are elsewhere. 32 words.",
                    "command": "What does the protagonist do to bring this about? Short imperative with specific verb and object. Omit articles. Two to four words.",
                    "intent": "Why might I do it? A specific reason in plain everyday English. No spoilers or promises. 10 words.",
                }
                for k in FINALS
            },
        },
        check=check,
        temperature=0.55,
        deliberate=True,
    )
    # The legacy format uses "price" for the line shown at confirmation.
    if "fixed" in final:
        plan["fixed"] = final.pop("fixed")
        plan["need"] = final.pop("need")
    futures = final.pop("futures", {})
    for key, entry in final.items():
        entry["price"] = entry.pop("intent")
        if key in futures:
            entry["outcome"] += " " + futures[key]
    plan.update(final)
