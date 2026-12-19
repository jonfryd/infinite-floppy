"""A continuity pass with the actual cast, props and movement rules in hand."""

from .outline import ENCOUNTERS, FINALS


def edit(writer, plan, props):
    p = props
    hero = plan["lead"]
    ally = plan["friend"]
    visit = {
        "repair": f"use the {p['item']} on the {p['keeper']}",
        "give": f"give the {p['item']} to a third person, {p['keeper']}",
        "show": f"show the {p['item']} to a third person, {p['keeper']}",
    }[plan["entry"]]
    # The first draft proposed actions before their objects were cast. From
    # here on the fixed tangible props win over any earlier suggestions.
    events = {
        "spark": f"At {p['places']['arrival']}, alone with the {p['letter']}. Who wrote it? It mentions {p['secret']}. What does it say? What do you (plausibly) misunderstand?",
        "task": f"Find the {p['item']} at {p['places']['supply']}, then {visit}. Explain ONLY why that opens the path to {hero}.",
        "activity": f"Alone together at {p['places']['meeting']}. {ENCOUNTERS[plan['meeting']]} What do you actually do? Keep this the emotional centre of the brief.",
        "memory": f"The {p['souvenir']} elsewhere depicts {', '.join(p['topics'].values())}. Why does {p['topics']['true']} recall a particular moment for {hero}?",
        "turn": f"{hero} entrusts you with the {p['token']}. What does {ally} recognize and why does it change the meaning of the opening {p['letter']}? Explain the revelation fully.",
        "reason": f"Why do you need the {plan['device']} at {p['places']['stage']}? {plan['sequence']} The {p['proof']} helps you understand it.",
        "testReason": f"At {p['places']['trial']}, the {p['test']} has a {plan['trial']} problem. What useful thing can you do as a result that helps you find the {p['decision']}?",
        "dilemma": f"At {p['places']['finale']}, reading the {p['decision']} gives you a choice. Why now? Stick to the original decision and present ALL three viable courses.",
    }
    source_keys = (
        "brief",
        "world",
        "you",
        "lead",
        "leadRole",
        "friend",
        "friendRole",
        "spark",
        "direction",
        "scene",
        "turn",
        "decision",
    )
    record = writer.write(
        "continuity",
        {key: plan[key] for key in source_keys},
        f"""You're the script editor. Reconcile this rough pitch against the ACTUAL events below. Write a new clean synopsis, replacing any implausible plot point and making the events follow each other in time. Keep the requested genre and period exact, and make the relationships and motivations credible. The premise in 'brief' outranks the rough pitch. This is one short evening. No character moves, except you. {ally} is only ever at {p["places"]["square"]}. {hero} is only at {p["places"]["meeting"]}. The opening, first task, meeting, proof and finale must all matter. Never invent extra objects, characters or tasks to solve the problem. Physical events are literal and practical. There is no symbolism to explain. Use 20 to 35 words for each event.""",
        events,
        temperature=0.46,
    )
    plan.pop("decision")
    plan.update(record)
    choices(writer, plan, props)


# Three directions for a relationship. Each is a constraint for the author,
# never a command, character, place, line of dialogue or ending in a disk.
STAKES = {
    "first date": (
        "Pursue a second date at a distance. An actual plan to see each other. Both continue their careers.",
        "A tender goodbye with no promises. Enjoy what remains of this night.",
        "Choose friendship or a creative partnership instead of romance.",
    ),
    "reunion": (
        "Keep the reunion private for now and welcome the visitor to stay.",
        "Involve the rest of the family now. Lose a private moment.",
        "Set a boundary, help the visitor in another way and plan to talk later.",
    ),
    "oath": (
        "Apply the law even though someone you love is caught in it.",
        "Protect the person who broke it and accept a concrete penalty yourself.",
        "Replace the old bargain with a new one. What does each side give up?",
    ),
}


def choices(writer, plan, props):
    context = {
        k: plan[k]
        for k in ("brief", "direction", "you", "lead", "leadRole", "turn", "dilemma")
    }
    paths = STAKES.get(
        plan["focus"],
        (
            "The first course of action.",
            "An incompatible second course.",
            "A third way requiring a real concession.",
        ),
    )

    def action(goal):
        return {
            "command": f"{goal} Give a natural imperative of two or three words. E.g. 'Book passage'. Avoid ask, tell, take, give, show and go.",
            "price": f"Follow this exact choice. {goal} What happens next? One benefit, one concrete cost. 15 words in second person.",
        }

    if plan["focus"] in STAKES:
        context.pop("dilemma")

    def check(final):
        labels = [final[k]["command"].lower() for k in FINALS]
        if len(set(labels)) != 3 or any(
            len(label.split()) < 2 or len(label) > 34 for label in labels
        ):
            raise ValueError(
                "Write three different short commands with both a verb and an object."
            )

    final = writer.write(
        "decision",
        context,
        f"""What could you do at {props["places"]["finale"]} right now? Three EQUALLY compelling and mutually exclusive directions for the main relationship. Follow the exact brief.
Imagine tomorrow morning. What did your choice change? Write what you're committing to. Example 'Catch the train' costs 'You go home for your sister’s wedding. Someone else gets the part.' Invent your own. Concrete and unambiguous. Different commands starting with different verbs.""",
        {k: action(goal) for k, goal in zip(FINALS, paths, strict=True)},
        check=check,
        temperature=0.7,
    )
    plan.update(final)
    plan.pop("dilemma")
