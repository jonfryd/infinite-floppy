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
        "dilemma": f"At {p['places']['finale']}, reading the {p['decision']} gives you a choice. Why now? One concrete, unambiguous conflict.",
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
    for k in ("mistake", "scene", "decision"):
        plan.pop(k)
    plan.update(record)
    choices(writer, plan, props)


def choices(writer, plan, props):
    context = {k: v for k, v in plan.items() if k not in FINALS}
    action = {
        "command": "Two or three simple words. Direct imperative and its object, e.g. 'Book passage'. Avoid ask, tell, take, give, show or go.",
        "price": "A distinct, tangible gain AND a sacrifice in just one sentence of 12 to 18 words. Address YOU.",
    }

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
        f"""Now author three equally tempting but mutually exclusive ways to address the exact dilemma. You are alone at {props["places"]["finale"]}. They must be actions you can take immediately here. People can be reached from here. No new information. Respect other characters' agency. Do not invent romance, magic, danger or a crime that isn't in the premise. Use specific human consequences instead of abstractions, things you could recognize in a scene the next day. Imagine tomorrow morning. What did your choice change? Concrete actions like 'Open shelter', 'Exchange numbers', 'Set table', rather than 'Demand truth' or 'Embrace lies'. Avoid the words truth, lie, gain, lose, risk, magic, heart, preserve and sacrifice. Keep each command short, different and easy to type.""",
        {k: action for k in FINALS},
        check=check,
        temperature=0.7,
    )
    plan.update(final)
