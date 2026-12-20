"""Make the dramatic question and the movement of evidence explicit before writing."""

from random import Random
import re

from .naming import cast, distinct, mentions, plain

FINALS = ("first", "second", "third")
STYLES = ("waltz", "ballad", "procession", "nocturne", "swing")
VISUAL = (
    "A composition for one panoramic illustration. 18 words. Concrete visible subject, "
    "clothing, architecture, landscape and light. No names, lettering or style words."
)

# Causal pairs of single-object verbs. The writer supplies the actual nouns,
# purpose and effect. Pairing independently valid verbs at random can yield
# impossible tasks even when the resulting commands parse perfectly.
OPERATIONS = {
    ("untie", "unroll"): "A cord holds a flexible surface rolled up.",
    ("release", "lift"): "A catch holds a hinged lid shut.",
    ("open", "turn"): "A cover protects pages that can be turned.",
    ("loosen", "remove"): "A fastener holds a light cover in place.",
    ("raise", "slide"): "A safety bar blocks something that slides sideways.",
    ("pull", "unfold"): "A retaining pin holds a folding surface closed.",
    ("brush", "trace"): "A layer of dirt hides grooves you can follow by touch.",
    ("unhook", "lower"): "A hook keeps a hinged board raised.",
    ("uncover", "focus"): "A cap shields a lens with a focus ring.",
    ("lift", "draw"): "A flap covers a sliding bolt.",
    ("turn", "pull"): "A rotating catch holds a drawer shut.",
    ("press", "rotate"): "A spring-loaded stop prevents a wheel from turning.",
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
    # Classify excerpts, then use the original words. Do not let a synopsis
    # substitute invented events for the player's actual premise.
    lines = re.split(r"(?<=[.!?])\s+|[\r\n]+", brief.strip(), maxsplit=15)
    excerpts = {str(i): text for i, text in enumerate(lines) if text}
    reading = writer.write(
        "premise",
        {"pitch_in_order": excerpts},
        """You are the script supervisor, not yet writing the story. Record only what the pitch says. Separate what the protagonist KNOWS at the start from what the author wants the player to discover later. An uncertainty or a claim stays uncertain. Do not invent a solution, conflict, obstacle, deadline or choice.
Cast three different reachable adults. YOU are the unnamed protagonist, LEAD is the main person you must meet, FRIEND is an independent observer who can help interpret something. Prefer people explicitly mentioned in the pitch. Keep other people offstage, especially anyone absent or out of reach. Account for requested groups or species with distinct roles. Never include a group the pitch excludes. Withhold the lead's identity only if recognizing them when you meet is itself a reveal.""",
        {
            "visibility": {k: ("known", "later", "instruction") for k in excerpts},
            "occasion": "ONLY the opening situation. Copy the time, place, who did what to whom and who is where. Include the immediate problem. No names, future events, instructions or spoilers. 38 words.",
            "roles": {
                k: f"Short lower-case noun for {k.upper()}, including required species or profession. Natural everyday word or relationship people would use. No names, articles, ages, word adult or spoilers. One to three words."
                for k in ("you", "lead", "friend")
            },
            "identity": ("known", "withheld"),
            "subject": "One ordinary concrete noun from the opening situation. A safe topic for the opening message. No names, places, secret news or identity. Just one word.",
            "constraints": "What stated facts must all three endings respect? Track people not in the cast, quantities, physical limits and promises. No general writing rules. 30 words.",
            "question": "What does this protagonist want to find out or decide? Keep it open. Use the actual question if provided. 18 words.",
            "direction": "Requested tone, scale, stakes and pace. 12 words.",
        },
        temperature=0.18,
    )
    visible = reading.pop("visibility")
    reading["public"] = " ".join(
        text for k, text in excerpts.items() if visible[k] == "known"
    )
    # The topic is learned from the very first message. Keep the writer
    # who chooses it separate from the later evidence and resolution.
    topic = plain(reading["subject"]).lower()
    reading["subject"] = (
        topic if topic and topic[0].isalpha() and len(topic) <= 23 else "message"
    )
    return reading


def treatment(writer, brief):
    reading = read_pitch(writer, brief)
    rng = Random(writer.seed)
    lead, ally = rng.sample("ABCDEFGHIJKLMNPRSTVWYZ", k=2)

    def validate(story):
        story.update(reading)
        # Give every consumer the same role without spending another long
        # model call on a missing adjective or a plural.
        for person, key in (
            ("you", "you"),
            ("lead", "leadRole"),
            ("friend", "friendRole"),
        ):
            role = reading["roles"][person]
            if not mentions(story[key], role):
                story[key] = role + ". " + story[key]
        cast(story)

    return writer.write(
        "treatment",
        {"pitch": brief, **reading},
        """Set up a short story in one continuous stretch of time. Stay literal and true to the pitch. Keep the three cast members separate from any other people. You can walk to LEAD and FRIEND. They stay at two different accessible places. Everyone else stays where the pitch put them. Preserve the difference between a fact, a claim and a wish. Do not invent the solution yet. The public cast descriptions must be safe to show a reader right after their introduction. Give each a distinct point of view.""",
        {
            "world": "Specific place, scale, period, weather and light. Keep the stated time. 16 words.",
            "you": "Your role, age and reason for being here. No name, no backstory. 12 words.",
            "lead": f"One given name for LEAD, starting with {lead} if possible. Respect any name requested.",
            "leadRole": "Role, adult age and relationship to you. No secrets. 14 words.",
            "friend": f"One given name for FRIEND, starting with {ally} unless specified.",
            "friendRole": "Role, adult age and relationship to you. No secrets. 14 words.",
            "portraits": {
                k: "One person. Species if relevant, distinctive facial features, hair, adult age, period dress and colour. No names. 12 words."
                for k in ("you", "lead", "friend")
            },
            "goal": "Your immediate attainable objective as you arrive. No spoilers. 12 words.",
            "custom": "An established public fact or habit that matters throughout. Invent a rule only if expressly requested, and then give its exact terms. 18 words.",
            "keepsake": "If the pitch specifies a small INANIMATE thing the lead brings, copy its exact noun. Otherwise none.",
            "scene": "You and LEAD alone at first meeting, before you learn the truth. What do you actually do? Deliver any requested activity here. No other characters. 24 words.",
        },
        check=validate,
        temperature=0.6,
    )


def direction(writer, brief, story):
    return writer.write(
        "direction",
        {"pitch": brief, **story},
        f"""Choose the mechanics that need the least explanation in this exact situation. Match the technology and resources available here. Think about what a person in your role would naturally have to do.
First earn access to meet {story["lead"]}. Use show for a pass, give for a needed object, build to attach one part to a fixture (especially if construction is requested), repair to clear a blockage or fix something with one tool. Pick the most apt meeting from {ENCOUNTERS}.
The last obstacle depends on local technology. Choose ancient when mechanical clocks would be out of place, clockwork if they exist but keypads don't, modern if both are credible.""",
        {
            "label": "In-world time or date for status bar. Max 8 characters.",
            "genre": "Two words of genre, at most 22 characters.",
            "music": STYLES,
            "entry": ("show", "give", "repair", "build"),
            "meeting": tuple(ENCOUNTERS),
            "technology": ("modern", "clockwork", "ancient"),
        },
        temperature=0.58,
    )


def operation(writer, plan):
    """Design a practical two-step task from the discovery in this story."""

    # Offer a different mix each time, always including simple manual actions.
    rng = Random(f"actions:{writer.seed}")
    pairs = list(OPERATIONS)
    options = rng.sample(pairs[:8], k=4) + rng.sample(pairs[8:], k=2)
    patterns = {f"{x} then {y}": OPERATIONS[x, y] for x, y in options}

    def validate(task):
        for k in ("device", "instrument", "signal"):
            task[k] = plain(task[k]).lower()
            if len(task[k].split()) > 3 or not task[k] or not task[k][0].isalpha():
                raise ValueError(
                    f"{k} must name one concrete thing, in one or two words."
                )
        distinct(task["device"])
        distinct(
            task["instrument"],
            task["signal"],
            plan["token"],
            plan["lead"],
            plan["friend"],
        )

    task = writer.write(
        "operation",
        {
            **{
                k: plan[k]
                for k in (
                    "brief",
                    "world",
                    "you",
                    "goal",
                    "turn",
                    "token",
                    "observation",
                    "constraints",
                    "technology",
                )
            },
            "possible_actions": patterns,
        },
        """You need to see or reach something specific in this setting to follow up the discovery. Choose a simple physical obstruction from possible_actions that would actually be there. Match the technology and resources available here. Each action needs just one hand on one part. Follow the selected description exactly. You have no tools. Only name things that remain here, never the token or anything you carry. Pick two different, concrete nouns.
Give the player a useful observation or access to a place, not another complicated mechanism. The result should bring us closer to our goal. No deduction about someone's intent. Do not solve the original problem, take the final decision, bring in another person or add a new errand.""",
        {
            "purpose": "What do I hope to see or reach here? One sentence.",
            "pattern": tuple(patterns),
            "device": "What feature of the setting has these parts? Two words, no article.",
            "instrument": "The part the FIRST verb acts on, as described in the pattern. Noun only, no article.",
            "signal": "The DIFFERENT part the SECOND verb acts on, as in the pattern. Noun only, no article.",
            "instruction": "One short sentence describing how the first part physically blocks the second one. No outcome. 14 words.",
            "effect": "What changes when the second part moves? One useful fact or new access. 16 words.",
        },
        check=validate,
        temperature=0.56,
    )
    task["firstVerb"], task["secondVerb"] = task.pop("pattern").split(" then ")
    task["sequence"] = (
        f"{task['firstVerb'].capitalize()} the {task['instrument']} then {task['secondVerb']} the {task['signal']}. "
        + task["instruction"]
    )
    return task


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

    def validate(result):
        if "construction" in result:
            thing = plain(result["construction"]).lower()
            if (
                not thing
                or not thing[0].isalpha()
                or len(thing) > 24
                or len(thing.split()) > 3
            ):
                raise ValueError("Name what you build with one or two short words.")
            result["construction"] = thing

    return writer.write(
        "connections",
        plan,
        f"""Design a single causal chain using the given facts and props. Work like a practical stage manager. Your reader starts empty-handed, meets {plan["lead"]}, takes the {plan["token"]} to {plan["friend"]}, returns for an explanation and then acts alone.
1. {entry} It gets you to the encounter. Don't use the token yet.
2. {ENCOUNTERS[plan["meeting"]]} A nearby illustrated object shows three pictures. One reminds them of something that explains why they offer you the {plan["token"]}.
3. {plan["sequence"]} This MUST serve your original goal, either by corroborating the news or by opening the path ahead.
4. {trial} The mark for this puzzle is a DIFFERENT mark, a little reminder left on the reverse of the token by its owner. This is simply a way of finding or accessing the final document. It has no bearing on the truth of the story. Give it a modest purpose in the setting. Never introduce a separate quest, character or second secret. Finally read one document before deciding.""",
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
        check=validate,
        temperature=0.52,
    )
