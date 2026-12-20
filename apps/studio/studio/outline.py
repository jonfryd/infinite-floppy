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
        "Close the curtain against glare before taking a picture. An earlier frame on the strip shows a telling detail.",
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
        "Select the right record before lowering the needle. You hear a recording.",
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
        "Scroll the recording back before playing it. The video shows an earlier event.",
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
    "light table": (
        "place",
        "sheet",
        "switch on",
        "lamp",
        "Place the sheet flat before backlighting it. Light reveals a hidden detail.",
    ),
    "hoist": (
        "engage",
        "chain",
        "turn",
        "crank",
        "Engage the chain before winding the crank. The load lifts clear.",
    ),
    "workbench": (
        "clamp",
        "sample",
        "brush",
        "surface",
        "Secure the sample before brushing off the dirt. A pattern is visible beneath it.",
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
    "join": "You join the lead in a shared activity. Perform a task together.",
    "witness": "You listen to the lead tell a story, an old law, or testimony.",
    "investigate": "You ask the lead about the opening message. Their explanation contains the clue.",
    "challenge": "You openly challenge the lead's version of the past. They give a clue in reply.",
}


PHYSICAL = ("repair", "build")


def anonymous(plan):
    """Should we withhold the lead’s identity until the first meeting?"""
    return plan.get("identity") == "withheld"


def read_pitch(writer, brief):
    """Extract obligations before inventing people, props or solutions."""
    return writer.write(
        "premise",
        {"pitch": brief},
        """Read the pitch as a storyteller. Separate what the reader knows at the start from what they must discover or decide. Honour every explicit role and constraint, including exclusions. For a short pitch invent a single playable situation in that spirit.
There are three principal adults. YOU are the unnamed protagonist, LEAD is the person most important to your decision, FRIEND is an independent witness who can recognize something. They need not be your friends. All are present, alive and reachable. Include every requested people or species explicitly in the roles of different characters. Never assign a role that the pitch says is absent. Other people can exist offstage. The encounter may be a surprise. Withhold the lead's identity only if recognizing them when you meet is itself a reveal.""",
        {
            "promise": "Required facts, events and actions. Preserve who does what to whom, where and when. 45 words.",
            "direction": "Tone, scale and pace. What does the player care about? 16 words.",
            "roles": {
                k: f"Short noun phrase for {k.upper()}, including required species or profession. No names, articles or ages. One to three words."
                for k in ("you", "lead", "friend")
            },
            "identity": ("known", "withheld"),
            "occasion": "ONLY the opening incident, location, time, cause and immediate problem in second person. Include any stated year. No names, solutions or surprises. Under 32 words.",
            "constraints": "What must remain true in every ending? Physical limits, authority, obligations, and explicit boundaries. 30 words.",
            "question": "The one question a player expects this story to answer. Be specific. 16 words.",
        },
        temperature=0.36,
    )


def treatment(writer, brief):
    reading = read_pitch(writer, brief)
    rng = Random(writer.seed)
    lead, ally = rng.sample("ABCDEFGHIJKLMNPRSTVWYZ", k=2)

    def validate(story):
        story.update(reading)
        cast(story)

    return writer.write(
        "treatment",
        {"pitch": brief, **reading},
        """Plan one short, original story. Everything takes place within walking distance in one continuous stretch of time. Stay literal and respect the facts of the pitch. Be specific where it leaves room. Give the player a concrete goal. Let one discovery change how to reach it. Build toward a decision the protagonist can actually make. Keep the stakes in proportion. Don't force a betrayal, a disaster, a love story or a sacrifice.
Work backwards from the answer. Establish exactly what happened, who did it, how and why. If the pitch asks for a solution, explain every part of it in plain language. No unexplained coincidence. Keep each person's identity constant and distinguish what each knows from what they want. A character can help solve a problem without causing it. Use the exact role phrases supplied.""",
        {
            "world": "Specific place, scale, period, weather and light. Keep the stated time. 16 words.",
            "you": "Your exact role, adult age and reason for being here. No name. 12 words.",
            "lead": f"One given name for LEAD, starting with {lead} if possible. Respect any name requested.",
            "leadRole": "Start with name. Exact role, adult age, relationship to you and motive. Keep any secret separate. 18 words.",
            "friend": f"One given name for FRIEND, starting with {ally} unless specified.",
            "friendRole": "Start with name. Exact role, adult age, how they know you, what they can recognize. 18 words.",
            "portraits": {
                k: "One person. Species if relevant, distinctive facial features, hair, adult age, period dress and colour. No names. 12 words."
                for k in ("you", "lead", "friend")
            },
            "goal": "Your immediate attainable objective as you arrive. No spoilers. 12 words.",
            "custom": "One public fact, habit or rule that matters to this decision. If a law is requested state its exact terms here. No secret. 21 words.",
            "keepsake": "If the pitch specifies a small INANIMATE thing the lead brings, copy its exact noun. Otherwise none.",
            "scene": "What you actually do together at the meeting. Deliver the requested activity. Establish a telling detail that will mean something later. 28 words.",
            "turn": "The truth. Precise chain of cause and effect behind the central problem or hidden news. Respect all stated facts. No new subplot. 45 words.",
            "decision": "What is still up to you after you know the truth? Three distinct, realistic responses to the same situation. 32 words.",
        },
        check=validate,
        temperature=0.78,
    )


def direction(writer, brief, story):
    return writer.write(
        "direction",
        {"pitch": brief, **story},
        f"""Choose the mechanics that need the least explanation in this exact situation. Match the technology and resources available here. Think about what a person in your role would naturally have to do.
First earn access to meet {story["lead"]}. Use show for a pass, give for a needed object, build to attach one part to a fixture (especially if construction is requested), repair to clear a blockage or fix something with one tool. Pick the most apt meeting from {ENCOUNTERS}.
After learning the news you operate one device to check a fact or reach the last area. Choose one you would actually find and have permission to use here. These are the effects: { {k: v[-1] for k, v in DEVICES.items()} }
The last obstacle depends on local technology. Choose ancient when mechanical clocks would be out of place, clockwork if they exist but keypads don't, modern if both are credible.""",
        {
            "label": "In-world time or date for status bar. Max 8 characters.",
            "genre": "Two words of genre, at most 22 characters.",
            "music": STYLES,
            "entry": ("show", "give", "repair", "build"),
            "meeting": tuple(ENCOUNTERS),
            "device": tuple(DEVICES),
            "technology": ("modern", "clockwork", "ancient"),
        },
        temperature=0.58,
    )


def mechanics(writer, plan):
    entry = {
        "show": "Find a pass to show an attendant. You keep it.",
        "give": "Find a needed supply and give it to the attendant.",
        "build": "Build something by attaching ONE portable component to ONE stationary fixture. Explain how it works.",
        "repair": "Use a small tool to fix something that blocks access.",
    }[plan["entry"]]
    trial = {
        "clock": "A stopped mechanical clock. A mark on the token tells how far to advance it.",
        "combination": "A three digit lock. A mark on the token gives part of the combination.",
        "symbols": "Choose the last of three emblems in sequence. A mark on the token shows their relative order.",
    }[plan["trial"]]
    return writer.write(
        "connections",
        plan,
        f"""Design a single causal chain using the given facts and props. Work like a practical stage manager. Your reader starts empty-handed, meets {plan["lead"]}, takes the {plan["token"]} to {plan["friend"]}, returns for an explanation and then acts alone.
1. {entry} It gets you to the encounter. Don't use the token yet.
2. {ENCOUNTERS[plan["meeting"]]} A nearby illustrated object shows three pictures. One reminds them of something that explains why they offer you the {plan["token"]}.
3. {plan["sequence"]} This MUST serve your original goal, either by corroborating the news or by opening the path ahead.
4. {trial} Integrate this into a normal activity in the setting. The token must have a plausible link to this system. A test can be a custom, a game or a practical task. Never introduce a separate quest, character or second secret. Finally read one document before deciding.""",
        {
            "task": "Which component or object, what it acts on, why it is needed and the immediate result. 24 words.",
            **(
                {
                    "construction": "What you build. Short noun only, no article. One or two words."
                }
                if plan["entry"] == "build"
                else {}
            ),
            "activity": "What you and the lead actually do and how the pictures relate. Stay on premise. 26 words.",
            "reason": "Why use this device? What exactly will happen when you do? 22 words.",
            "testReason": "Why is the last obstacle here? Connect the token's mark, the test and the final text. 25 words.",
        },
        temperature=0.52,
    )
