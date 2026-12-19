"""Make the dramatic question and the movement of evidence explicit before writing."""

from random import Random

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
        "Keep out the glare before taking a picture. The strip of photos points to the next place.",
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
        "Scroll the recording back before playing it. The video reveals who left something behind.",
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


def premise(writer, brief):
    return writer.write(
        "premise",
        {"player_request": brief},
        """Pitch just the specific story asked for. Distil what the reader came here for, then make it the central discovery and final choice. The story is intimate, not a detour into debt, property or an outside threat. For a first date, nobody is already in love and both keep their independence. For an epic, explain an original law of magic and its price. For a family reunion, build towards what happens when you open the door, not a family heirloom. For any other brief, stay fiercely faithful to its own world. One evening, a small setting. No brass objects or compasses, family fortunes, lost inheritances, secrets about money or new subplots unless specifically requested. Every story element should feel unique to THIS brief. Each answer is one crisp sentence.""",
        {
            "promise": "What particular events, relationships and tone does the player want? Keep every requested detail.",
            "incident": "What curious, perhaps funny, event brings these people into contact?",
            "fact": "What has actually happened? Make the core revelation EXACTLY what the player asked for.",
            "object": "A specific small tactile object someone would have here, proving that fact. Use a surprising material and one identifying detail.",
            "choice": "A concrete decision only YOU can make about the central relationship. Use a real deadline e.g. the last train or one empty seat. No generic moral dilemmas.",
            "alternate": "A third way beyond a simple yes or no, requiring a visible concession.",
        },
        temperature=0.92,
    )


def treatment(writer, brief):
    rng = Random(writer.seed)
    lead, ally = rng.sample("ABCDEFGHIJKLMNPRSTVWYZ", k=2)
    pitch = premise(writer, brief)
    return writer.write(
        "treatment",
        {"brief": brief, "approved_plot": pitch},
        """Develop this exact brief into a coherent, character-driven story. You have ONE protagonist addressed as YOU and two NPCs. Never name YOU. LEAD is the most important relationship. FRIEND is a witness or ally. Adults only. One evening, a compact walkable setting. Keep the requested tone and central activity in every scene.
An ambiguous opening message makes you wonder why LEAD is here. Meeting LEAD should pay off what the brief promises, be it a memorable date, a perilous adventure or a confrontation. LEAD hands you a personal object to show FRIEND. FRIEND recognizes it and explains the whole truth about the opening message. This leads to a human dilemma. Don't make the decision until the player chooses. Each course of action must be a reasonable thing to do. Nobody's personality changes abruptly.
A filmable predicament, like 'The man you've fallen for is the lawyer who will close your bakery on Monday.' Invent your own. No generic secrets, abstract symbols, contrived tests of character or mechanical emergencies. If modern make the phones, distances and time plausible. If a first date keep it playful. Avoid marriage, commitment declarations or expectations of a proposal. If Christmas use small, believable stakes. No inheritance or crime plots unless requested. If fantasy give the land customs and history. No time travel unless requested.""",
        {
            "you": "Your role, age, relationship to LEAD and why you care about tonight. For fantasy specify your people. Never name YOU.",
            "lead": f"First name of the lead only. If a date, your date. Start with {lead} unless specified.",
            "leadRole": "Who they are in relation to YOU, age, distinctive clothes, ambition, one thing they get wrong. 30 words.",
            "friend": f"Ally separate from you and the lead. First name starting with {ally} unless specified.",
            "friendRole": "How they know you, their age, distinctive clothes, motivation and why they can explain the truth.",
            "world": "Specific place name, geography, date, time and weather. Keep all events here.",
            "spark": "Concrete trouble right as you arrive. Who wrote the opening message and what did they want you to do?",
            "mistake": "The reasonable but wrong conclusion you draw from that message.",
            "scene": "Act out the encounter between just YOU and LEAD, including something to do together. Make us fall for this story in 65 words.",
            "turn": f"LEAD gives you this object. {pitch['object']} How does FRIEND recognize it? Explain this exact discovery. {pitch['fact']} No symbolism. 45 words.",
            "decision": f"What must YOU now choose? {pitch['choice']} Consider also this way. {pitch['alternate']} Three specific actions with incompatible outcomes and consequences you will see tomorrow. 65 words.",
        },
        temperature=0.83,
    )


def direction(writer, brief, story):
    return writer.write(
        "direction",
        {"premise": brief, "canon": story},
        f"""Choose the best structure for this story. Keep the cast, situation and dilemma exactly as given. Use specific, plain language.
First you earn access to meet {story["lead"]}. Choose 'show' to show an attendant a pass, 'give' for a human favour or trade with an attendant, or 'repair' to use a tool on a jammed device or broken gate. For a first date pick join and a photo booth where possible. For an investigation favour the camera or radio. Favour witness or challenge when two peoples have a disagreement. Never reference modern technology in a pre-industrial world. Then choose a personal encounter from {ENCOUNTERS}.
After learning the truth from {story["friend"]}, use a two-action mechanism to reach the last area. Choose one plausible for this genre and period from the available devices. Finally, one last lock. 'symbols' is picking one of three ordered emblems e.g. on a seal, map, menu or prize display. 'clock' is setting a real 12-hour clock, choose this only if it serves a practical purpose. 'combination' means three digits on a modern lock. These actions must lead directly to a final readable document presenting the choice.""",
        {
            "title": "Memorable title inspired by a specific place or incident. Max 20 characters. Avoid secrets, shadows, echoes and whispers.",
            "label": "In-world time or date for status bar. Max 8 characters.",
            "genre": "Two words of genre, at most 22 characters.",
            "music": STYLES,
            "entry": ("show", "give", "repair"),
            "meeting": tuple(ENCOUNTERS),
            "device": tuple(DEVICES),
            "trial": ("symbols", "combination", "clock"),
            "dilemma": "One practical reason the three possible choices are mutually exclusive. Be specific.",
            "cover": VISUAL
            + " A dramatic close-up of the central relationship against this setting.",
        },
        temperature=0.66,
    )


def mechanics(writer, plan):
    entry = {
        "show": "Find an appropriate pass or paper and show it to an attendant.",
        "give": "Find a gift or needed supply and give it to the attendant.",
        "repair": "Find a small tool and use it to get a gate, door or first route open.",
    }[plan["entry"]]
    trial = {
        "clock": "A twelve hour clock, stopped. A written correction tells you how many hours to advance the hands.",
        "combination": "A three digit lock with a short mathematical clue. No numbers in your prose, those come later.",
        "symbols": "A panel or sign with three emblems. You must work out which is in the middle to access the last area.",
    }[plan["trial"]]
    v1, one, v2, two, effect = DEVICES[plan["device"]]
    return writer.write(
        "connections",
        plan,
        f"""Make a continuity sheet. Every scene must fit this ONE evening. Keep things literal. Describe how each physical action causes the next part of the story. Stick to this exact order. No new actors, items or events.
1. {entry} This is a practical problem, never a metaphor. You start empty-handed.
2. {ENCOUNTERS[plan["meeting"]]} A specific physical activity. Look at an illustrated object in a nearby room for a clue to a memory. Ask about it and receive a separate personal item.
3. Show that item to {plan["friend"]} to learn the truth. That person tells you how to operate the {plan["device"]}. At the {plan["device"]} you {v1} the {one} then {v2} the {two}. {effect}
4. {trial} Make it appropriate to the time and place. Finally read one document before deciding. Each mechanism opens a different path, no second opening of the same thing.""",
        {
            "task": "Name the tool or offering, who or what needs it, and why that opens the path to your meeting.",
            "activity": f"What you and {plan['lead']} do or talk about. A memorable incident, leading to a particular memory.",
            "reason": f"Why using the {plan['device']} is the natural next step after the revelation. What becomes accessible?",
            "testReason": "Where is the last test and why is it there? What document does it lead to and how does that document force a choice?",
        },
        temperature=0.54,
    )
