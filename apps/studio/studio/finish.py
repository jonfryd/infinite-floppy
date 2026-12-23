"""Read the whole story before sending the final draft to the artist."""

import re
from .continuity import on_stage
from .editing import line, says
from .outline import FINALS
from .perspective import trail


def reminisce(person, words, plan=None):
    """A third-person recollection belongs to the narrator."""
    action = re.match(
        r"^(?:he|she|they)\s+((?:recall|remember|explain|recount|describe|reminisce|tell|share)s?\b.*)",
        words,
        re.I,
    )
    if action:
        verb, _, line = action[1].partition(" ")
        return f"{person} {verb.removesuffix('s')}s {line}"
    return says(person, words, plan)


def decision_scene(writer, disk):
    """The final text establishes the remaining possibilities before any options."""
    a, o, three = (disk[k] for k in ("plan", "props", "three"))
    final = writer.write(
        "final_scene",
        {
            **{k: a[k] for k in ("brief", "world", "you", "question", "constraints")},
            **({} if trail(a) else {"payoff": a["payoff"]}),
            "events": on_stage(disk),
            "people_elsewhere": {
                a["lead"]: o["places"]["meeting"],
                a["friend"]: o["places"]["square"],
            },
        },
        f"""You reach {o["places"]["finale"]} alone. The {o["decision"]} is here. The situation in the conversation is still true. Describe only what is here. Give the player something specific to act on later. Identify where there is help or safety, and where others are now. Your body cannot control the environment. No solutions, decisions, suggestions, speculation, action, writing or quotes."""
        if trail(a)
        else f"""You have reached {o["places"]["finale"]}. The only thing left to do is read the {o["decision"]} and decide how to respond. It was already here before the events in the opening. It predates the problem. A routine entry from everyday life here. Give it a credible source. It CANNOT discuss what you just did or learned. Nobody is here to hand you anything. Which crucial claim from the conversation can the player check here? Corroborate it with a specific fact from an independent source. If an obstacle remains, show us an available way forward. Use an ordinary source the protagonist could credibly find here. A document already here can only say what its writer knew at the time. It cannot include a private conversation or hidden intentions. The actual events so far outweigh any proposed payoff. Preserve the cause of the incident, the timeline, the people and what the player can do. No new subplot, shock reversal, invented deadline, threats or list of options. No presumption that you have acted yet.""",
        {
            "arrival": f"Name the {o['decision']} where you find it. One specific sensory image. Under 16 words."
            if trail(a)
            else f"Introduce the {o['decision']} by name. How did it get here or who wrote it? One sentence under 16 words.",
            "document": f"What observable detail of the {o['decision']} confirms the explanation? A second detail suggests a safe place. No locations or directions that could contradict the account. Second person present. 25 words."
            if trail(a)
            else f"Exact words of the {o['decision']}. One short authentic entry. Give a detail recorded before the incident that now matters. No hindsight, investigations, conclusions or instructions. Under 28 words.",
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
    if trail(plan):
        context["cannot_change"] = plan["fixed"]
        context["must_resolve"] = plan["need"]
        context["intent"] = (
            "Respect the physical limits even in the final action. Never grant extra strength or tools to make a plan work. "
            "Signs convey information. Only living things can respond. The environment is indifferent. No control over physical forces. "
            "Show where everyone ends up. Keep the locations consistent. No explanations of the physics or technical jargon. "
            "The two witnesses can communicate, never change the environment. No one new arrives. "
            "Meet the need in every version. Let each ending deliver a different future. "
            "Close with a vivid sensory detail specific to this way of living. No slogan or moral."
        )

    def scene(k):
        title = "Short title from a concrete image in this ending. Up to four words."
        if trail(plan):
            # One continuous scene. A separate resolution and closing can
            # tell us the same thing three times in slightly different words.
            return {
                "title": title,
                "action": f"You choose to {plan[k]['command']}. Show how you do it. Start with You. One sentence, 12 words.",
                "epilogue": (
                    f"Now show the {k} future unfolding in three flowing sentences, 40 words. "
                    f"Here is the need to resolve. {plan['need']} "
                    "Follow the response through to a real change for them. Finish with one small detail you perceive that proves it worked. "
                    "Use fresh words. No explanations, fragments or repetition."
                ),
            }
        return {
            "title": title,
            "action": f"You choose to {plan[k]['command']}. Show the precise moment you act. A gesture or spoken words. Don't repeat the menu. Start with You. 12 words.",
            "epilogue": f"Intent: {plan[k]['price']} Plan: {plan[k]['outcome']} Show the practical steps and their consequence. Two sentences, 26 words.",
            "resolution": "Finish the scene by showing how things change for the person or group at the heart of must_resolve, even if they are elsewhere. One visible detail in a full sentence. Never list people's fates. 16 words.",
            "closing": "One specific gesture or spoken line from the person most affected by this decision. No summary, lesson or explanation. 10 words.",
        }

    outcomes = writer.write(
        "endings",
        context,
        """Write the last playable moment for each of the THREE alternative decisions. They start at the same instant in last_scene. Carry out exactly the action on the menu. Keep the intent. Check the planned consequence against history and the brief. These take precedence over a proposed outcome. Show how the choice changes something for the people involved, including the response of anyone whose cooperation you need. Let the player see the practical steps. If the wider outcome is uncertain, make the immediate result clear and let it stand. A clue gives someone something to check. It cannot alone settle a dispute. A good choice may work without solving every problem.
All three versions share the same past. Preserve what happened, who did it and why. Everyone you spoke to is still present, alive and free to act at the start of each version. Keep track of people elsewhere. Stay within the same physical constraints, available resources and relationships. Nobody can wish an obstacle away. Never turn suspicion into a confession or change someone's past conduct to justify the decision. No twists, miraculous escapes, extra penalties, new resources or new names.
Write like a storyteller. Second person present tense. Natural, complete sentences with articles. Give each future its own closing image. No recap, moral, summary, speeches, jargon or vague promises.""",
        {k: scene(k) for k in FINALS},
        temperature=0.56,
    )
    if not trail(plan):
        for event in outcomes.values():
            event["epilogue"] = " ".join(
                [event["epilogue"], event.pop("resolution"), event.pop("closing")]
            )
    return {
        "arrival": three["arrival"],
        "dilemma": three["document"] if trail(plan) else line(three["document"]),
        **outcomes,
    }
