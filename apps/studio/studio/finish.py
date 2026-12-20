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
        f"""You have reached {o["places"]["finale"]}. The only thing left to do is read the {o["decision"]} and decide how to respond. It is already here, written before this adventure. Give it a credible source. It CANNOT discuss what you just did or learned. Nobody is here to hand you anything. Let it clarify what is still possible or settle the last uncertainty. Use an ordinary source the protagonist could credibly find here. A document already here can only say what its writer knew at the time. It cannot include a private conversation or hidden intentions. The actual events so far outweigh any proposed payoff. Preserve the cause of the incident, the timeline, the people and what the player can do. No new subplot, shock reversal, invented deadline, threats or list of options. No presumption that you have acted yet.""",
        {
            "arrival": f"Introduce the {o['decision']} by name. How did it get here or who wrote it? One sentence under 16 words.",
            "document": f"Exact words of the {o['decision']}. One short authentic entry, relevant and consistent. Evidence, never a conclusion or an instruction. Under 28 words.",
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
        """Write THREE alternative futures, each starting at the same moment in last_scene. Give each a different plausible consequence that follows from what you actually chose. Honour exactly the player's commitment. Show how that action causes the outcome and what becomes of the people and goals we care about. Pay off the central question of the brief. If an outcome requires someone's help or consent, show their response. Do not skip the practical steps. Don't assume someone else's wish is achievable. If a commitment conflicts with a fact or a physical obstacle, honour the intention in a way that respects the constraint. Keep the accounts in history fixed. What the characters already did, who did it and why must be identical across all three futures. At the point of decision everyone you spoke to is still present, alive and free to act. Never confuse them with offstage people they told you about. Every outcome must respect the same physical constraints, number of people and existing relationships. Let the characters sound like real people. No added penalties, sudden new resources, surprise reversals or new names. Let good choices work. No cheap disasters or miraculous escapes. Keep the stakes in proportion to this story. Let one ending be a partial success if that fits. Give each a different human result. Follow through on the decision instead of recapping it. No morals, speeches or vague promises. Give each its own closing image. Second person present, plain spare English.""",
        {
            k: {
                "title": "Short title from a concrete image in this ending. Up to four words.",
                "action": f"You choose to {plan[k]['command']}. Show the precise moment you act. A gesture or spoken words. Don't repeat the menu. Start with You. 12 words.",
                "epilogue": f"Intent: {plan[k]['price']} Show how this leads to the result: {plan[k]['outcome']} Answer must_resolve with concrete events. 32 words.",
                "closing": "One last small human detail in this future. Something a person actually does or says. No summary, lesson or explanation. 10 words.",
            }
            for k in FINALS
        },
        temperature=0.56,
    )
    for event in outcomes.values():
        event["epilogue"] += " " + event.pop("closing")
    return {"arrival": three["arrival"], "dilemma": line(three["document"]), **outcomes}
