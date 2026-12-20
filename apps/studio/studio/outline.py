"""Make the dramatic question and the movement of evidence explicit before writing."""

from random import Random

from .naming import cast

FINALS = ("first", "second", "third")
STYLES = ("waltz", "ballad", "procession", "nocturne", "swing")
VISUAL = (
    "A composition for one panoramic illustration. 18 words. Concrete visible subject, "
    "clothing, architecture, landscape and light. No names, lettering or style words."
)

# Physical constraints the author can cast in different settings. The nouns,
# verbs and order here also become the real grammar and third puzzle.
DEVICES = {
    "photo booth": (
        "draw",
        "curtain",
        "press",
        "shutter",
        "Keep out the glare before taking a picture. There's an extra photo on the strip. Who was in here before you? The background gives away where they went.",
    ),
    "projection room": (
        "thread",
        "film",
        "start",
        "projector",
        "Feed the reel through before turning on the lamp. The film reveals the next place.",
    ),
    "jukebox": (
        "select",
        "record",
        "drop",
        "needle",
        "Select the right record before lowering the needle. The song is a personal message.",
    ),
    "signal tower": (
        "raise",
        "banner",
        "sound",
        "horn",
        "The watchers must see your colours before the call. They grant passage.",
    ),
    "crossing": (
        "lower",
        "bridge",
        "lift",
        "barrier",
        "Set the bridge in place before lifting the safety bar. This opens a crossing.",
    ),
    "ceremony": (
        "light",
        "brazier",
        "strike",
        "gong",
        "The flame must catch before the ceremony starts. The sound calls the witnesses.",
    ),
    "security camera": (
        "rewind",
        "footage",
        "press",
        "play button",
        "Scroll the recording back before playing it. The video reveals what the lead did just BEFORE meeting you. You already know who arrived.",
    ),
    "power cut": (
        "unplug",
        "heater",
        "reset",
        "breaker",
        "Reduce the load before restoring the lights. That lets you see what is next.",
    ),
    "intercom": (
        "hold",
        "button",
        "speak",
        "password",
        "Keep the channel open as you speak. A person at the other end lets you through.",
    ),
    "radio": (
        "extend",
        "aerial",
        "tune",
        "radio",
        "Pull up the antenna before tuning in. The new transmission tells you where to go.",
    ),
    "telescope": (
        "uncover",
        "lens",
        "focus",
        "eyepiece",
        "Take the cap off before bringing the view into focus. You can now see where to go.",
    ),
    "printing press": (
        "ink",
        "plate",
        "pull",
        "handle",
        "Apply ink before you make a print. The new page gives a missing location.",
    ),
    "boat": (
        "untie",
        "rope",
        "raise",
        "sail",
        "Cast off before you catch the wind. You can now cross the water.",
    ),
    "stage show": (
        "dim",
        "lights",
        "open",
        "curtain",
        "Darken the house before revealing the stage. An audience can see the next act.",
    ),
    "archive": (
        "slide",
        "latch",
        "turn",
        "wheel",
        "Disengage the latch before turning the wheel. The shelves part to reveal a passage.",
    ),
}

# Each mode changes the second puzzle, the point at which the player can
# solve it, and which encounter is needed to reach the next part of the map.
ENCOUNTERS = {
    "join": "You join the lead in a shared activity. Perfect for a date, a game or an outing.",
    "witness": "You listen to the lead tell a story, an old law, or testimony.",
    "investigate": "You ask the lead about the opening message. Their explanation contains the clue.",
    "challenge": "You openly challenge the lead's version of the past. They give a clue in reply.",
}


# These describe relationship dynamics and plausible *kinds* of obstacles.
# All locations, individuals, stakes, dialogue and outcomes come from the brief.
FOCUS = {
    "first date": "It is your very first date. Nobody owes anyone anything. Chemistry, wit, a joke you invent together, an awkward discovery. Let one ending include an actual kiss, a happy surprise for you both. The choice is the future of this connection. Let both people keep their own aspirations. You might agree to a second date, to friendship, or to treasure just this evening.",
    "reunion": "The unexpected visitor IS the lead. The object they give you reveals why they're here. The reunion happens halfway through the story. You still have to decide what you owe one another. The stakes are small and emotional. The secret is a thoughtful act or family ritual. Leave careers, money and property out of it. Lean into practical family comedy.",
    "oath": "The oath-breaker is the lead. Specify the exact words of one strange law and the price of breaking it. Give us people on both sides worth saving. Show an old friend's disloyalty through an object you recognize, and let us understand why they did it.",
    "investigation": "A mundane detail throws a different light on a crime or mystery. There must be a consequence to letting a secret out.",
    "rescue": "An urgent, physical crisis. The people you care about are in immediate danger. Every solution has human consequences.",
    "other": "Stay true to the exact brief. A distinctive shared activity, a startling revelation and a choice with a real cost.",
}


PHYSICAL = ("repair", "build")


def surprise_visitor(plan):
    """Some mysteries start with an unknown visitor, even outside a reunion."""
    return plan["focus"] == "reunion" or (
        plan["focus"] == "investigation" and "home alone" in plan["brief"].lower()
    )


def makes_alarm(plan):
    return plan["entry"] == "build" and "alarm" in plan["brief"].lower()


def treatment(writer, brief):
    rng = Random(writer.seed)
    lead, ally = rng.sample("ABCDEFGHIJKLMNPRSTVWYZ", k=2)
    colour = rng.choice(
        (
            "rust red",
            "forest green",
            "indigo",
            "violet",
            "sky blue",
            "snow white",
            "orange",
            "burgundy",
            "plum",
            "copper",
            "teal",
        )
    )
    setting = {
        "pitch": brief,
        "costume": f"A {colour} garment suits this character, if it fits the pitch.",
    }
    if "abroad" in brief.lower():
        setting["journey"] = (
            f"If the destination is unspecified, use a real city starting with {rng.choice('ABCDFGHLMPQRSTV')}. Give the traveller a very particular line of work there."
        )
    return writer.write(
        "treatment",
        setting,
        """Write the spine of a small personal adventure. Follow the pitch literally. The revelation IS the central news specified in it. Build the whole story round the object in the pitch if it names one. Play it straight. No secret missions, inheritance, relocation or crime subplot unless requested. Give YOU one concrete goal a newcomer can explain in a sentence. Let the news complicate that goal and the final choice settle it. Match the stakes to the pitch. An awkward date can stay an awkward date. Keep the style intimate and conversational. Show emotions through actions. If it's a comedy put a real joke in it.
For example 'You arrive twenty minutes early. So has he. Neither of you mentions it.'
Or 'There are two mugs by the sink. You live alone.'
Or 'You recognise the shield pattern. You taught him to paint it.'
It's all about precise details, like finding your own handwriting on a ransom note. Come up with your own! Make the player care in the very first line. Include the requested key scenes. Include the year and occasion if given. One evening, a small setting. The two people you meet are LEAD (the main relationship, even if they are called a friend or a family member in the pitch) and FRIEND (a second opinion). You're the protagonist. No name for you.""",
        {
            "focus": tuple(FOCUS),
            "keepsake": "Only if the pitch names a small INANIMATE keepsake that fits in one hand, copy that exact noun. For people, groups, locations or anything else use none.",
            "promise": "State the two or three concrete things a reader of this pitch would expect to experience. Include the premise and physical actions. No abstractions.",
            "custom": "One unusual rule of this world. For an oath write the EXACT law of magic, who is bound by it and the concrete price of breaking it. Otherwise a private joke or an intimate habit. 20 words.",
            "you": "Your role and age in the story, 10 words.",
            "lead": f"Full given name for your visitor or the person you came to meet. At least 3 letters. Start with the letter {lead} if possible.",
            "leadRole": "Begin with their exact name. A specific occupation, relationship to YOU, age, species if relevant, one distinctive garment, hair and a personal hope rooted in this relationship. No unrelated career or backstory. 24 words.",
            "friend": f"A third party who saw something. First name starting with {ally} unless specified.",
            "friendRole": "Begin with their exact name. How they know you, their age and distinctive clothes. 18 words.",
            "world": "Specific place name, geography, date, time and weather. Keep all events here.",
            "opening": "You have just arrived ALONE. Why are you here? What do you want to do now, and what gets in the way? Start before you meet anyone. No spoilers. 32 words.",
            "spark": "A short personal message about something you expect to see or use here. Quote it. No spoilers.",
            "scene": "A moment with the person named earlier. Use their exact name. A gesture and two lines of dialogue that work only in this particular encounter, 55 words.",
            "turn": "What exactly do we learn about LEAD, and how? Stick to the pitch. One sentence.",
            "decision": "What question naturally arises from what you learn? Give three ways to respond. Only use a deadline already in the premise.",
        },
        check=lambda story: cast(story, brief),
        temperature=0.92,
    )


def direction(writer, brief, story):
    return writer.write(
        "direction",
        {"premise": brief, "canon": story},
        f"""Choose the best structure for this story. Keep the cast, situation and dilemma exactly as given. Use specific, plain language.
{FOCUS[story["focus"]]}
First you earn access to meet {story["lead"]}. Choose 'show' to show an attendant a pass, 'give' for a human favour or trade with an attendant, or 'build' if the brief includes building a device or alarm, or 'repair' to use a tool on a jammed device or broken gate. For a first date pick join and a photo booth where possible. For an investigation favour the camera or radio. For a home choose build if something needs making, or repair, plus a security camera or power cut. Favour witness or challenge when two peoples have a disagreement. Never reference modern technology in a pre-industrial world. Then choose a personal encounter from {ENCOUNTERS}.
After learning the truth from {story["friend"]}, use a two-action mechanism to reach the last area. Choose one plausible for this genre and period. Finally you find your way past a locked obstacle. Describe what technology is plausible in this world. Pick 'modern' for contemporary settings and later, 'clockwork' for historical settings with mechanical clocks and 'ancient' for older or magical settings without clocks.""",
        {
            "title": "Memorable title inspired by a main event of the pitch. Use words that actually occur in this story. Max 20 characters. Avoid secrets, shadows, echoes and whispers.",
            "label": "In-world time or date for status bar. Max 8 characters.",
            "genre": "Two words of genre, at most 22 characters.",
            "music": STYLES,
            "entry": ("show", "give", "repair", "build"),
            "meeting": tuple(ENCOUNTERS),
            "device": tuple(DEVICES),
            "technology": ("modern", "clockwork", "ancient"),
            "dilemma": "What makes these three responses different in this moment? Avoid forced trade-offs.",
            "cover": VISUAL
            + " A dramatic close-up of the central relationship against this setting.",
        },
        temperature=0.66,
    )


def mechanics(writer, plan):
    entry = {
        "show": "Find an appropriate pass or paper and show it to an attendant.",
        "give": "Find a gift or needed supply and give it to the attendant.",
        "build": "Build the device the premise asks for. Name ONE portable component and ONE stationary object you attach it to. Explain the physics. A home alarm can be as ridiculous as cutlery dangling from a moving doorknob to strike a frying pan.",
        "repair": "Find a small tool and use it to get a gate, door or first route open.",
    }[plan["entry"]]
    if makes_alarm(plan):
        entry = "An improvised door chime. Suspend something comically noisy from a moving doorknob. What rattles when someone tries the door? Use ordinary items and no electricity."
    trial = {
        "clock": "A twelve hour clock, stopped. A written correction tells you how many hours to advance the hands.",
        "combination": "A three digit lock with a short mathematical clue. No numbers in your prose, those come later.",
        "symbols": "Three emblems puzzle. Work out which is LAST to identify the right door, path or locker.",
    }[plan["trial"]]
    v1, one, v2, two, effect = DEVICES[plan["device"]]
    return writer.write(
        "connections",
        plan,
        f"""Make a continuity sheet. Every scene must fit this ONE evening. Keep things literal. Describe how each physical action causes the next part of the story. Stick to this exact order. No new actors, items or events.
1. {entry} This is a practical problem, never a metaphor. You start empty-handed.
2. {ENCOUNTERS[plan["meeting"]]} A specific physical activity. Look at an illustrated object in a nearby room for a clue to a memory. Ask about it and receive a separate personal item.
3. Show that item to {plan["friend"]} to learn the truth. Return to {plan["lead"]} to ask about it. That person sends you to the {plan["device"]}. At the {plan["device"]} you {v1} the {one} then {v2} the {two}. {effect}
4. {trial} Make it appropriate to the time and place. Finally read one document before deciding. Each mechanism opens a different path, no second opening of the same thing.""",
        {
            "task": "Name the tool or offering, who or what needs it, and why that opens the path to your meeting.",
            "activity": f"What you and {plan['lead']} do or talk about. A memorable incident, leading to a particular memory.",
            "reason": f"Why using the {plan['device']} is the natural next step after the revelation. What becomes accessible?",
            "testReason": "Where is the last test and why is it there? What document does it lead to and how does that document force a choice?",
        },
        temperature=0.54,
    )
