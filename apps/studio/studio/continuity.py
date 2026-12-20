"""A continuity pass with the actual cast, props and movement rules in hand."""

from .naming import distinct, plain
from .outline import ENCOUNTERS, FINALS, makes_alarm


def admission(plan, p):
    """The actual first puzzle. Keep its solution separate from the later gift."""
    key, keeper = p["item"], p["keeper"]
    if makes_alarm(plan):
        return f"You hang the {key} on the {keeper}. One small turn and the whole street can hear it."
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
        "title": f"Give the disk a vivid title under 22 characters. Use a word from one of the named places or objects: {p['item']}, {p['token']}, {p['places']['arrival']}, {p['places']['meeting']}, {p['places']['finale']}. No spoilers.",
        "spark": f"At {p['places']['arrival']}, alone with the {p['letter']}. It mentions {p['secret']}. The tiniest personal reference, a few words from someone shy or scared. How does it hint at the sign on the object without giving any news away?",
        "task": f"Find the {p['item']} at {p['places']['supply']}, then {visit}. Show the physical cause and effect. Why does that let you approach {hero}? If you build an alarm, tell us how your homemade contraption actually makes a racket.",
        "activity": f"Alone together at {p['places']['meeting']}. {ENCOUNTERS[plan['meeting']]} What do you actually do? Keep this the emotional centre of the brief.",
        "memory": f"The {p['souvenir']} elsewhere depicts {', '.join(p['topics'].values())}. Why does {p['topics']['true']} recall a particular moment for {hero}?",
        "reason": f"What question about {hero} is still open after the news? Why use the {plan['device']} at {p['places']['stage']} to answer it? {plan['sequence']} The {p['proof']} helps you understand it.",
        "testReason": f"At {p['places']['trial']}, the {p['test']} has a {plan['trial']} problem. Why is it here in everyday use? How does the previous discovery lead here and solving this without tools get you to the {p['decision']}?",
        "dilemma": f"At {p['places']['finale']}, reading the {p['decision']} gives you a choice. Why now? Stick to the original decision and present ALL three viable courses.",
    }
    if plan["focus"] in SCENE_CHOICES:
        events.pop("dilemma")
    source_keys = (
        "brief",
        "world",
        "you",
        "lead",
        "leadRole",
        "promise",
        "custom",
        "friend",
        "friendRole",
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
    if len(record["title"]) > 24 or len(record["title"].split()) < 2:
        del record["title"]
    job = record["task"].lower()
    if p["item"] not in job or p["token"] in job.replace(p["item"], ""):
        record["task"] = admission(plan, p)
    plan.pop("decision")
    plan.update(record)
    if plan["focus"] not in SCENE_CHOICES:
        choices(writer, plan, props)
    plan.pop("dilemma", None)


# Three directions for a relationship. Each is a constraint for the author,
# never a command, character, place, line of dialogue or ending in a disk.
STAKES = {
    "reunion": (
        "Sit down for a private talk with the visitor. Let the family call go unanswered.",
        "Make a video call to the family together. Give up the chance of a private talk.",
        "Arrange a meeting for tomorrow and say goodnight. Rest now. No celebration together tonight.",
    ),
    "oath": (
        "Apply the law even though someone you love is caught in it.",
        "Protect the person who broke it and accept a concrete penalty yourself.",
        "Replace the old bargain with a new one. What does each side give up?",
    ),
}


# Keep commands literal for recurring choices. A metaphor like
# "Switch lenses" is hard to discover and might mean a change of scene.
ACTIONS = {
    "reunion": (
        ("Talk privately", "Stay together", "Sit together"),
        ("Call the family", "Make a video call", "Phone home"),
        ("Say goodnight", "Meet tomorrow", "Talk tomorrow"),
    ),
}


# For a mystery or an open brief the question grows out of what was
# actually discovered. The stakes of a rescue are set up front.
SCENE_CHOICES = {"investigation", "other"}


# These are different answers to the same invitation. Use the same promise
# for writing the scene, displaying the option and confirming the command.
DATE_CHOICES = (
    ("Plan another date", "Agree on when to see each other again."),
    ("Kiss goodnight", "Share a kiss. Leave future plans open."),
    ("Choose friendship", "Say you would like to stay in touch as friends."),
)


def choices(writer, plan, props, *, scenes=None):
    if plan["focus"] == "first date":
        for key, (command, promise) in zip(FINALS, DATE_CHOICES, strict=True):
            plan[key] = dict(command=command, price=promise)
        return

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

    def action(i, goal):
        return {
            "command": ACTIONS[plan["focus"]][i]
            if plan["focus"] in ACTIONS
            else f"{goal} What verb and object would a person naturally type? Two or three words. E.g. 'Book passage'. Avoid ask, tell, take, give, show and go.",
            "price": f"{goal} A gain and sacrifice. One concrete short sentence beginning 'You'. What exactly do you give up TONIGHT?",
        }

    def check(final):
        for k in FINALS:
            final[k]["command"] = plain(final[k]["command"])
        labels = [final[k]["command"].lower() for k in FINALS]
        distinct(*labels)
        if any(len(label.split()) < 2 or len(label) > 34 for label in labels):
            raise ValueError(
                "Write three different short commands with both a verb and an object."
            )

    setting = (
        "The rest of the family is away. They can only join by phone."
        if plan["focus"] == "reunion"
        else ""
    )
    if scenes is None and plan["focus"] not in STAKES:
        context["dilemma"] = plan["dilemma"]
    if scenes is not None:
        paths = (
            "Give ONE side what they want. Deny the other side.",
            "Take the OPPOSITE side. Reverse who gets their wish and who goes without.",
            "Neither side wins outright. Find another way, with a specific concession on BOTH sides.",
        )
        # Only the public account. The optional confidence can be skipped.
        context.pop("turn")
        one, two, three = (scenes[k] for k in ("one", "two", "three"))
        context["what_you_have_seen"] = {
            "opening": one["opening"],
            "meeting": two["entrance"],
            "together": two["exchange"],
            "evidence": props["token"],
            "discovery": three["show"],
            "conversation": three["ask"],
            "what_happened_next": three["second"],
        }
        setting = """Use ONLY facts the reader has seen. Start from the actual situation in the opening, discovery and conversation. The final choice must be the one promised by the brief. If someone lied, the ONLY lie is the one already told. No new crime, documents, curse, reward, punishment, sponsor, official or deadline. No invented history or third-party demands. One question has to connect all three choices, each with a genuinely different answer. Make all three tempting. Each price takes at most 18 words. Don't award the same thing twice. An example in another story would be to credit yourself, credit the other musician, or present the composition anonymously."""
    final = writer.write(
        "decision",
        context,
        f"""You have ALREADY met {plan["lead"]} and heard the full story. The issue now is what you do about that. Don't suggest opening or closing a door or investigating any further. What could you do at {props["places"]["finale"]} right now? Three EQUALLY compelling and mutually exclusive directions for the main relationship. Follow the exact brief.
{setting} Never replace an ordinary human gesture with a symbolic act. Imagine tomorrow morning. What did your choice change? Write what you're committing to. Example 'Catch the train' costs 'You go home for your sister’s wedding. Someone else gets the part.' Invent your own. Let the cost be some small thing happening now. Never predict the whole future or talk about abstract pain or loss. Concrete and unambiguous. Something you can actually DO in this moment. Keep BOTH the gain and the sacrifice about the relationship in this story. No arbitrary loss of possessions, fare payments or sleeping arrangements. Don't invent another opportunity to miss. If the person must leave tomorrow, that still happens in every ending. The cost cannot be money unless the premise is about money. Choose plain words for your actions, for example "Book a ticket", "Call Dad", "Take the blame". Never use abstract actions like preserve, delay or forge. Different commands starting with different verbs.""",
        {k: action(i, paths[i]) for i, k in enumerate(FINALS)},
        check=check,
        temperature=0.7,
    )
    plan.update(final)
