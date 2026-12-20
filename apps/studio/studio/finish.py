"""Read the whole story before sending the final draft to the artist."""

import re
from .continuity import on_stage
from .editing import line, says
from .outline import FINALS


def reminisce(person, words):
    """A third-person recollection belongs to the narrator."""
    action = re.match(
        r"^(?:he|she|they)\s+((?:recall|remember|explain|recount|describe|reminisce|tell|share)s?\b.*)",
        words,
        re.I,
    )
    if action:
        verb, _, line = action[1].partition(" ")
        return f"{person} {verb.removesuffix('s')}s {line}"
    return says(person, words)


def decision_scene(writer, disk):
    """The final text establishes the remaining possibilities before any options."""
    a, o, three = (disk[k] for k in ("plan", "props", "three"))
    final = writer.write(
        "final_scene",
        {
            **{
                k: a[k]
                for k in ("brief", "world", "you", "question", "constraints", "payoff")
            },
            "events": on_stage(disk),
            "people_elsewhere": {
                a["lead"]: o["places"]["meeting"],
                a["friend"]: o["places"]["square"],
            },
        },
        f"""You have reached {o["places"]["finale"]}. The only thing left to do is read the {o["decision"]} and decide how to respond. It is already here, written before this adventure. Give it a credible source. It CANNOT discuss what you just did or learned. Nobody is here to hand you anything. Which crucial claim from the conversation can the player check here? Corroborate it with a specific fact from an independent source. If an obstacle remains, show us an available way forward. Use an ordinary source the protagonist could credibly find here. A document already here can only say what its writer knew at the time. It cannot include a private conversation or hidden intentions. The actual events so far outweigh any proposed payoff. Preserve the cause of the incident, the timeline, the people and what the player can do. No new subplot, shock reversal, invented deadline, threats or list of options. No presumption that you have acted yet.""",
        {
            "arrival": f"Introduce the {o['decision']} by name. How did it get here or who wrote it? One sentence under 16 words.",
            "document": f"Exact words of the {o['decision']}. One short authentic entry. Provide an independent reason to believe the most important thing we learned. No conclusions or instructions. Under 28 words.",
        },
        temperature=0.46,
    )
    three.update(final)


def endings(writer, disk):
    plan, three = disk["plan"], disk["three"]
    context = {
        **{
            k: plan[k]
            for k in (
                "brief",
                "world",
                "direction",
                "you",
                "lead",
                "friend",
                "roles",
                "constraints",
            )
        },
        "history": on_stage(disk),
        "must_resolve": plan["question"],
        "last_scene": [three["arrival"], three["document"]],
        "commitments": {k: plan[k] for k in FINALS},
    }
    outcomes = writer.write(
        "endings",
        context,
        """Write the last playable moment for each of the THREE alternative decisions. They start at the same instant in last_scene. Carry out exactly the action on the menu. Keep the intent. Check the planned consequence against history and the brief. These take precedence over a proposed outcome. Show how the choice changes something for the people involved, including the response of anyone whose cooperation you need. Let the player see the practical steps. If the wider outcome is uncertain, make the immediate result clear and let it stand. A clue gives someone something to check. It cannot alone settle a dispute. A good choice may work without solving every problem.
All three versions share the same past. Preserve what happened, who did it and why. Everyone you spoke to is still present, alive and free to act at the start of each version. Keep track of people elsewhere. Stay within the same physical constraints, available resources and relationships. Nobody can wish an obstacle away. No twists, miraculous escapes, extra penalties, new resources or new names.
Write like a storyteller. Second person present tense. Natural, complete sentences with articles. Give each future its own closing image. No recap, moral, summary, speeches, jargon or vague promises.""",
        {
            k: {
                "title": "Short title from a concrete image in this ending. Up to four words.",
                "action": f"You choose to {plan[k]['command']}. Show the precise moment you act. A gesture or spoken words. Don't repeat the menu. Start with You. 12 words.",
                "epilogue": f"Intent: {plan[k]['price']} Plan: {plan[k]['outcome']} Follow through on the decision. Answer must_resolve with concrete events. Three short sentences, 40 words.",
                "closing": "One last small human detail in this future. Something a person actually does or says. No summary, lesson or explanation. 10 words.",
            }
            for k in FINALS
        },
        temperature=0.56,
    )
    for event in outcomes.values():
        event["epilogue"] += " " + event.pop("closing")
    return {"arrival": three["arrival"], "dilemma": line(three["document"]), **outcomes}
