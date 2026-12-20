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
    "challenge": "You question the lead's opinion about what to do next. They give a clue in reply.",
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
Cast three different reachable adults. YOU are the unnamed protagonist, LEAD is the main person you must meet, FRIEND is an independent observer who can help interpret something. Use the actual people named or described in the pitch wherever possible. Pick the people with first-hand knowledge of the central question. Invent a role only for an unfilled place. Keep other people offstage, especially anyone absent or out of reach. Account for requested groups or species with distinct roles. Never include a group the pitch excludes. Withhold the lead's identity only if recognizing them when you meet is itself a reveal.
For limits, select keep for every sentence that imposes a condition on what could happen. Include practical constraints on how, when or where someone can act. Keep requests about the outcome. A character's wish is their wish, not necessarily the protagonist's goal.
For invent_rule pick the sentence number ONLY if the writer is explicitly asked to invent a rule governing this world. Pick none for an existing constraint, a request to respect a period or to make the story realistic, or if no such invention was requested.""",
        {
            "visibility": {k: ("known", "later", "instruction") for k in excerpts},
            "invent_rule": ("none", *excerpts),
            "venue": "Name the whole building, vessel, site or district the player can explore on foot. The enclosing location, NOT a single room. Time and place. Under 14 words.",
            "occasion": "The EXACT situation at the start. State time, location, cause and who is where. No names, deductions, spoilers or added facts. 35 words.",
            "roles": {
                k: f"Short lower-case noun for {k.upper()}, including required species or profession. Natural everyday word or relationship people would use. No names, articles, ages, word adult or spoilers. One to three words."
                for k in ("you", "lead", "friend")
            },
            "identity": ("known", "withheld"),
            "subject": "One ordinary concrete noun from the known opening situation. A safe topic for the opening message. No names, places, secret news or identity. Just one word.",
            "limits": {k: ("keep", "other") for k in excerpts},
            "question": "What does this protagonist want to find out or decide? Keep the actual request. No assumptions. 18 words.",
            "direction": "Requested tone, scale, stakes and pace. 12 words.",
        },
        temperature=0.18,
    )
    # Reuse whole sentences including qualifications and negations. A
    # guess about a missing detail must not constrain the rest of the story.
    limits = reading.pop("limits")
    reading["constraints"] = (
        " ".join(text for k, text in excerpts.items() if limits[k] == "keep") or brief
    )
    visible = reading.pop("visibility")
    # New rules need a direct request. Asking the author to fill this
    # field unconditionally can introduce a second cause for the incident.
    reading["rule_request"] = excerpts.get(reading.pop("invent_rule"), "")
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
    rule_request = reading.pop("rule_request")
    rng = Random(writer.seed)
    lead, ally = rng.sample("ABCDEFGHIJKLMNPRSTVWYZ", k=2)

    def validate(story):
        story.update(reading)
        if not rule_request:
            story["custom"] = ""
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
        """Set up a short story in one continuous stretch of time. Stay literal and true to the pitch. Keep the three cast members separate from any other people. You can walk to LEAD and FRIEND. They stay at two different accessible places. Everyone else stays where the pitch put them. Preserve the difference between a fact, a claim and a wish. Do not invent the solution yet. The public cast descriptions must be safe to show a reader right after their introduction. Give each a distinct point of view. There may be others in the story, including people who are out of reach.""",
        {
            "world": "A view from INSIDE the venue where the player is now. Exact place, period, weather and light. 16 words.",
            "you": "Your role and reason for being here. No age, name or backstory. 12 words.",
            "lead": f"One given name for LEAD, starting with {lead} if possible. Respect any name requested.",
            "leadRole": "Role, adult age and relationship to you. No secrets. 14 words.",
            "friend": f"One given name for FRIEND, starting with {ally} unless specified.",
            "friendRole": "Role, adult age and relationship to you. No secrets. 14 words.",
            "portraits": {
                k: "One person. Species if relevant, distinctive facial features, hair, adult age, period dress and colour. No names. 12 words."
                for k in ("you", "lead", "friend")
            },
            "goal": "Your immediate attainable objective as you arrive. No spoilers. 12 words.",
            **(
                {
                    "custom": f"Fulfil this request: {rule_request} Give one simple rule and its exact terms. 18 words."
                }
                if rule_request
                else {}
            ),
            "keepsake": "If the pitch specifies a small INANIMATE thing the lead brings, copy its exact noun. Otherwise none.",
            "scene": "What requested activity do you actually do with LEAD on first meeting? Before news, evidence or resolutions. No speculation, trades or other characters. 24 words.",
        },
        check=validate,
        temperature=0.6,
    )


def direction(writer, brief, story):
    chosen = writer.write(
        "direction",
        {"pitch": brief, **story},
        f"""Choose the mechanics that need the least explanation in this exact situation. Match the technology and resources available here. Think about what a person in your role would naturally have to do.
First earn access to meet {story["lead"]}. Use show for a pass, give for a needed object, build to attach one part to a fixture (especially if construction is requested), repair to clear a blockage or fix something with one tool. Choose how you would meet from {ENCOUNTERS}. Pick the best fit. If another approach would also feel natural to the characters, offer it as an alternative. If the pitch requests a specific activity, preserve it and select none as the alternative.
The last obstacle depends on local technology. Choose ancient when mechanical clocks would be out of place, clockwork if they exist but keypads don't, modern if both are credible.""",
        {
            "label": "In-world time, date or period. Use the stated date if given. No invented deadline or countdown. Max 8 characters.",
            "genre": "Two words of genre, at most 22 characters.",
            "music": STYLES,
            "entry": ("show", "give", "repair", "build"),
            "meeting": tuple(ENCOUNTERS),
            "alternative": ("none", *ENCOUNTERS),
            "technology": ("modern", "clockwork", "ancient"),
        },
        temperature=0.58,
    )
    # Vary the encounter only when the writer found two credible ways
    # to meet. Keep that draw independent of map and puzzle selection.
    other = chosen.pop("alternative")
    if other != "none":
        chosen["meeting"] = Random(f"meeting:{writer.seed}").choice(
            (chosen["meeting"], other)
        )
    return chosen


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
        distinct(task["device"], plan["token"])
        if mentions(task["effect"], plan["token"]):
            raise ValueError(
                f"You already carry the {plan['token']}. Reveal a different object, place or clue."
            )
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
                    "confirmation",
                    "token",
                    "observation",
                    "constraints",
                    "technology",
                )
            },
            "possible_actions": patterns,
        },
        """You need to see or reach something specific in this setting to follow up the discovery. Choose a simple physical obstruction from possible_actions that would actually be there. Match the technology and resources available here. Each action needs just one hand on one part. Follow the selected description exactly. You have no tools. Only name things that remain here, never the token or anything you carry. Pick two different, concrete nouns. Say each command aloud with its chosen noun. Both must be physically possible. Name the part being moved, never what it uncovers.
Give the player a useful observation or access to a place, not another complicated mechanism. The result should bring us closer to our goal. No deduction about someone's intent. Do not solve the original problem, take the final decision, bring in another person or add a new errand.""",
        {
            "purpose": "What do I hope to see or reach here? One sentence.",
            "pattern": tuple(patterns),
            "device": "What stationary feature of the setting has these parts? Two words, no article.",
            "site": "Suitable work area for this device within the location. A place, not furniture. Two words.",
            "instrument": "The part the FIRST verb acts on, as described in the pattern. Noun only, no article.",
            "signal": "The DIFFERENT part the SECOND verb acts on, as in the pattern. Noun only, no article.",
            "instruction": "One short sentence describing how the first part physically blocks the second one. No outcome. 14 words.",
            "effect": "The first action has already happened. Describe ONLY what moving the second part reveals. One visible result supporting what we heard. No new facts or conclusions. Present tense, 16 words.",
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
        "show": "Show your own identification or ticket to an attendant, appropriate to your exact role. You keep it.",
        "give": "Find a needed supply and give it to the attendant.",
        "build": "Build something by attaching ONE portable component to ONE stationary fixture. Explain how it works.",
        "repair": "Use a small tool to fix something that blocks access.",
    }[plan["entry"]]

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
        {
            k: plan[k]
            for k in (
                "brief",
                "occasion",
                "roles",
                "lead",
                "scene",
                "token",
                "origin",
                "technology",
            )
        },
        f"""Design only the first two tasks. Use objects and technology a person in this exact situation would have.
1. {entry} You must do this alone before you can meet {plan["lead"]}. Explain what blocks your way and how you get through. Do not involve the {plan["token"]} yet.
2. {ENCOUNTERS[plan["meeting"]]} A nearby illustrated object shows three pictures. One reminds them of something that explains why they offer you the {plan["token"]}. Keep to the requested activity.""",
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
        },
        check=validate,
        temperature=0.52,
    )
