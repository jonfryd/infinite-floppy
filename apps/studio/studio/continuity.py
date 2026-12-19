"""A continuity pass with the actual cast, props and movement rules in hand."""

from .naming import distinct, plain
from .outline import ENCOUNTERS, FINALS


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
        "spark": f"At {p['places']['arrival']}, alone with the {p['letter']}. It mentions {p['secret']}. The tiniest personal reference, a few words from someone shy or scared. How does it hint at the sign on the object without giving any news away?",
        "task": f"Find the {p['item']} at {p['places']['supply']}, then {visit}. Show the physical cause and effect. Why does that let you approach {hero}? If you build an alarm, tell us how your homemade contraption actually makes a racket.",
        "activity": f"Alone together at {p['places']['meeting']}. {ENCOUNTERS[plan['meeting']]} What do you actually do? Keep this the emotional centre of the brief.",
        "memory": f"The {p['souvenir']} elsewhere depicts {', '.join(p['topics'].values())}. Why does {p['topics']['true']} recall a particular moment for {hero}?",
        "reason": f"Why do you need the {plan['device']} at {p['places']['stage']}? {plan['sequence']} The {p['proof']} helps you understand it.",
        "testReason": f"At {p['places']['trial']}, the {p['test']} has a {plan['trial']} problem. Solve it without a separate tool. What path does that open to the {p['decision']}?",
        "dilemma": f"At {p['places']['finale']}, reading the {p['decision']} gives you a choice. Why now? Stick to the original decision and present ALL three viable courses.",
    }
    source_keys = (
        "brief",
        "world",
        "you",
        "lead",
        "leadRole",
        "promise",
        "custom",
        "task",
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
        "Arrange a second date. Risk a long wait or a long journey. Promise no more than that.",
        "Kiss goodnight. A happy one-night memory. No second date.",
        "Choose friendship. A promise to swap jokes, photos or letters as friends. No romance.",
    ),
    "reunion": (
        "Stay up with the visitor privately. Miss the call from the rest of the family.",
        "Bring in the rest of the family now. Lose the chance to talk one on one.",
        "End the evening early but make a plan to talk later. Miss tonight together.",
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
        for k in (
            "brief",
            "direction",
            "you",
            "lead",
            "leadRole",
            "turn",
            "custom",
            "dilemma",
        )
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
            "command": f"{goal} What verb and object would a person naturally type? Two or three words. E.g. 'Book passage'. Avoid ask, tell, take, give, show and go.",
            "price": f"{goal} A gain and sacrifice. One concrete short sentence beginning 'You'. What exactly do you give up TONIGHT?",
        }

    if plan["focus"] in STAKES:
        context.pop("dilemma")

    def check(final):
        for k in FINALS:
            final[k]["command"] = plain(final[k]["command"])
        labels = [final[k]["command"].lower() for k in FINALS]
        distinct(*labels)
        if any(len(label.split()) < 2 or len(label) > 34 for label in labels):
            raise ValueError(
                "Write three different short commands with both a verb and an object."
            )

    final = writer.write(
        "decision",
        context,
        f"""You have ALREADY met {plan["lead"]} and heard the full story. The issue now is what you do about that. Don't suggest opening or closing a door or investigating any further. What could you do at {props["places"]["finale"]} right now? Three EQUALLY compelling and mutually exclusive directions for the main relationship. Follow the exact brief.
Imagine tomorrow morning. What did your choice change? Write what you're committing to. Example 'Catch the train' costs 'You go home for your sister’s wedding. Someone else gets the part.' Invent your own. Let the cost be some small thing happening now. Never predict the whole future or talk about abstract pain or loss. Concrete and unambiguous. Something you can actually DO in this moment. Keep BOTH the gain and the sacrifice about the relationship in this story. No arbitrary loss of possessions, fare payments or sleeping arrangements. Don't invent another opportunity to miss. If the person must leave tomorrow, that still happens in every ending. The cost cannot be money unless the premise is about money. Choose plain words for your actions, for example "Book a ticket", "Call Dad", "Take the blame". Never use abstract actions like preserve, delay or forge. Different commands starting with different verbs.""",
        {k: action(goal) for k, goal in zip(FINALS, paths, strict=True)},
        check=check,
        temperature=0.7,
    )
    plan.update(final)
    plan.pop("dilemma")
