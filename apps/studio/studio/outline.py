"""Make the dramatic question and the movement of evidence explicit before writing."""

from random import Random
import re
from typing import NamedTuple

from .perspective import field_task, needs_trail, passage, trail
from .naming import cast, distinct, mentions, plain, spellings

FINALS = ("first", "second", "third")
VISUAL = (
    "A composition for one panoramic illustration. 18 words. Concrete visible subject, "
    "clothing, architecture, landscape and light. No names, lettering or style words."
)


class Mechanism(NamedTuple):
    """The first part physically prevents moving the second one."""

    first: tuple[str, ...]
    second: tuple[str, ...]
    obstruction: str


# Each verb has a small set of parts it can actually move. Choosing the
# nouns independently of the verbs used to yield orders like "unroll slab".
OPERATIONS = {
    ("untie", "unroll"): Mechanism(
        ("cord", "string"), ("mat", "scroll"), "The {0} holds the {1} rolled up."
    ),
    ("release", "lift"): Mechanism(
        ("catch", "latch"), ("lid", "hatch"), "The {0} holds the {1} shut."
    ),
    ("open", "turn"): Mechanism(
        ("cover",), ("page",), "The {1} is tucked under the {0}."
    ),
    ("loosen", "remove"): Mechanism(
        ("screw", "nut"), ("plate", "cover"), "One tight {0} holds the {1} in place."
    ),
    ("raise", "slide"): Mechanism(
        ("bar", "latch"),
        ("panel", "shutter"),
        "The {0} blocks the track of the sliding {1}.",
    ),
    ("pull", "unfold"): Mechanism(
        ("tab", "loop"),
        ("flap", "sheet"),
        "The {0} sticks out of a slot that holds the {1} folded.",
    ),
    ("brush", "trace"): Mechanism(
        ("dust", "dirt"),
        ("grooves", "outline"),
        "A layer of {0} hides part of the {1}.",
    ),
    ("unhook", "lower"): Mechanism(
        ("chain", "strap"),
        ("board", "panel"),
        "The {1} hangs from a hook by a short {0}.",
    ),
    ("uncover", "focus"): Mechanism(
        ("lens",), ("eyepiece",), "The {0} is covered. No light reaches the {1}."
    ),
    ("lift", "draw"): Mechanism(
        ("flap", "guard"), ("bolt",), "The {0} covers the handle of the sliding {1}."
    ),
    ("turn", "pull"): Mechanism(
        ("catch", "knob"),
        ("drawer", "tray"),
        "The rotating {0} holds the {1} in place.",
    ),
    ("press", "rotate"): Mechanism(
        ("button", "pin"),
        ("wheel", "dial"),
        "The spring-loaded {0} keeps the {1} from turning.",
    ),
}


def mechanisms(plan, seed):
    """Offer different working arrangements, excluding props already cast."""
    rng = Random(f"actions:{seed}")
    reserved = set()
    for key in ("lead", "friend", "token"):
        noun = plan[key].lower().split()[-1]
        reserved.update((noun, *spellings(noun)))
    options = {}
    for verbs in rng.sample(list(OPERATIONS), k=len(OPERATIONS)):
        parts = OPERATIONS[verbs]
        first = [x for x in parts.first if x not in reserved]
        second = [x for x in parts.second if x not in reserved]
        if first and second:
            a, b = rng.choice(first), rng.choice(second)
            action = f"{verbs[0]} {a} then {verbs[1]} {b}"
            options[action] = parts.obstruction.format(a, b)
            if len(options) == 6:
                break
    return options


# Each mode changes the second puzzle, the point at which the player can
# solve it, and which encounter is needed to reach the next part of the map.
ENCOUNTERS = {
    "join": "You join the lead in a shared activity. Perform a task together.",
    "witness": "You listen to the lead tell a story, an old law, or testimony.",
    "investigate": "You ask the lead about the opening message. Their explanation contains the clue.",
    "challenge": "You question the lead's opinion about what to do next. They give a clue in reply.",
}


PHYSICAL = ("repair", "build", "traverse")


def anonymous(plan):
    """Should we withhold the lead’s identity until the first meeting?"""
    return plan.get("identity") == "withheld"


def read_pitch(writer, brief):
    """Extract obligations before inventing people, props or solutions."""
    # Classify excerpts, then use the original words. Do not let a synopsis
    # substitute invented events for the player's actual premise.
    lines = re.split(r"(?<=[.!?])\s+|[\r\n]+", brief.strip(), maxsplit=15)
    excerpts = {str(i): text for i, text in enumerate(lines) if text}
    adapted = bool(getattr(writer, "viewpoint", {}))
    travel = "reach" if adapted else "explore on foot"
    casting = (
        "Cast three distinct sentient individuals who can exchange information in this medium. YOU are the unnamed protagonist, LEAD is the main character you meet, FRIEND an independent observer. Start with the defining dramatic event of the requested story type. Who must we meet to experience it? Cast that individual as LEAD even if not previously mentioned. Distinguish an encounter with an unknown group from a reunion. Include requested characters, keeping anyone missing or out of reach offstage. Use what each individual physically IS, not a fictional title or occupation. No talking forces, objects, locations or magical guardians unless explicitly requested."
        if adapted
        else "Cast three different reachable adults. YOU are the unnamed protagonist, LEAD is the main person you must meet. Preserve the exact relationship. FRIEND is a minor speaking role. Use the actual people named or described in the pitch wherever possible. Invent a role only for an unfilled place. Pick someone already there for an ordinary reason of their own who could plausibly help in passing. No hired helper, chaperone or close confidant unless requested. Keep absent people offstage."
    )
    reading = writer.write(
        "premise",
        {"pitch_in_order": excerpts},
        f"""You are the script supervisor, not yet writing the story. Record only what the pitch says. Separate what the protagonist KNOWS at the start from what the author wants the player to discover later. An uncertainty or a claim stays uncertain. Do not invent a solution, conflict, obstacle, deadline or choice.
First decide how many voices the story needs from the pitch alone. Choose pair when this is about an encounter or relationship BETWEEN TWO PEOPLE OR BEINGS with no other necessary speaking role. Prefer pair if adding a bystander would be contrived. Choose ensemble when a third party participates in the request or the protagonist needs a witness, guide or other independent source. For casting, always include a reserve third person. In a pair story this reserve is not used.
{casting} Account for requested groups or species with distinct roles. Never include a group the pitch excludes. Choose known even for an unnamed character or someone we haven't met before. Withhold the lead's identity ONLY when the pitch makes their identity a mystery for the protagonist.
For limits, select keep for every sentence that imposes a condition on what could happen. Include practical constraints on how, when or where someone can act. Keep requests about the outcome. A character's wish is their wish, not necessarily the protagonist's goal.
For invent_rule pick the sentence number ONLY if the writer is explicitly asked to invent a rule governing this world. Pick none for an existing constraint, a request to respect a period or to make the story realistic, or if no such invention was requested.
For literal pick the sentence number ONLY if the user explicitly requires realism, historical accuracy, no magic or strict real-world physics. An ordinary setting or date alone does not count.""",
        {
            "voices": ("pair", "ensemble"),
            "visibility": {k: ("known", "later", "instruction") for k in excerpts},
            "invent_rule": ("none", *excerpts),
            "literal": ("none", *excerpts),
            "venue": f"Name the whole building, vessel, site or district the player can {travel}. The enclosing location, NOT a single room. Time and place. Under 14 words.",
            "occasion": "The EXACT situation at the start. State time, location, cause and who is where. No names, deductions, spoilers or added facts. 35 words.",
            **(
                {
                    "trope": "If a type of story or trope is requested, give that exact phrase. Otherwise none.",
                    "convention": "What is the definition of the trope in general? What groups must the protagonists come from? Ignore this specific plot. If none, none. 18 words.",
                    "encounter": "Without using anyone from the pitch, describe the kind of being the LEAD must be and how they must differ from YOU to satisfy the definition. Mention any differences in origin or identity explicitly. Preserve an explicitly requested relationship. 18 words.",
                }
                if adapted
                else {}
            ),
            "roles": {
                k: "A distinct individual fulfilling encounter. Omit names and abstract roles. Give a literal, concrete species or form. One to three lower-case words."
                if adapted and k != "you"
                else f"Short lower-case noun for {k.upper()}, including required species or profession. Natural everyday word or relationship people would use. No names, articles, ages, word adult or spoilers. One to three words."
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
    reading["realism"] = excerpts.get(reading.pop("literal", "none"), "")
    reading["public"] = " ".join(
        text for k, text in excerpts.items() if visible[k] == "known"
    )
    # A secret the player must learn belongs in the conversation.
    # It is different from the question the player still gets to decide.
    later = [text for k, text in excerpts.items() if visible[k] == "later"]
    if later:
        reading["revelations"] = later
    # The topic is learned from the very first message. Keep the writer
    # who chooses it separate from the later evidence and resolution.
    topic = plain(reading["subject"]).lower()
    reading["subject"] = (
        topic if topic and topic[0].isalpha() and len(topic) <= 23 else "message"
    )
    return reading


def treatment(writer, brief):
    reading = read_pitch(writer, brief)
    adapted = bool(getattr(writer, "viewpoint", {}))
    travel = "reach" if adapted else "walk to"
    portrait = (
        "Begin with the specific kind of living thing in simple English or a literal body shape. Then color, markings, anatomy and texture. Give each a different look. No props, jobs, names or actions. 12 words."
        if adapted
        else "One person. Species if relevant, distinctive facial features, hair, adult age, period dress and colour. No names. 12 words."
    )
    anatomy = (
        " Inhabit this medium literally. The encounter must happen on the page. Adapt ALL characters to the setting and show how communication is possible. Give each a concrete, physically credible form and preserve what they can and cannot do. Never add hands, faces, clothes or tools to a body that lacks them."
        if adapted
        else ""
    )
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
        f"""Set up a short story in one continuous stretch of time. Stay literal and true to the pitch. Keep the three cast members separate from any other people. You can {travel} LEAD and FRIEND. They stay at two different accessible places. Everyone else stays where the pitch put them. Preserve the difference between a fact, a claim and a wish. Do not invent the solution yet. Leave equipment and procedures unspecified unless the pitch names them. The public cast descriptions must be safe to show a reader right after their introduction. Give each a distinct point of view. There may be others in the story, including people who are out of reach.{anatomy}""",
        {
            "world": "A view from INSIDE the venue where the player is now. Exact place, period, weather and light. 16 words.",
            "you": "Your role and reason for being here. No extra props, age, name or backstory. 12 words.",
            "lead": f"One given name for LEAD, starting with {lead} if possible. Respect any name requested.",
            "leadRole": "Physical form and relationship to you. Match the requested encounter. No secrets. 14 words."
            if adapted
            else "Role, adult age and relationship to you. No secrets. 14 words.",
            "friend": f"One given name for FRIEND, starting with {ally} unless specified.",
            "friendRole": "Physical form and reason for being here. No secrets. 14 words."
            if adapted
            else "Their everyday reason for being here independent of you or LEAD. A minor encounter. No secrets. 14 words.",
            "portraits": {k: portrait for k in ("you", "lead", "friend")},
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
    observe = needs_trail(story.get("perspective"))
    approach = (
        "Learn to cross a local obstacle by observing the environment."
        if observe
        else "Use show for a pass, give for a needed object, build to attach one part to a fixture (especially if construction is requested), repair to clear a blockage or fix something with one tool."
    )
    trial = (
        "The last obstacle relies on recognizing natural signals."
        if observe
        else "The last obstacle depends on local technology. Choose ancient when mechanical clocks would be out of place, clockwork if they exist but keypads don't, modern if both are credible."
    )
    chosen = writer.write(
        "direction",
        {"pitch": brief, **{k: v for k, v in story.items() if k != "perspective"}},
        f"""Choose the mechanics that need the least explanation in this exact situation. Match the technology and resources available here. Think about what a person in your role would naturally have to do.
First earn access to meet {story["lead"]}. {approach} Choose how you would meet from {ENCOUNTERS}. Pick the best fit. If another approach would also feel natural to the characters, offer it as an alternative. If the pitch requests a specific activity, preserve it and select none as the alternative.
{trial}
For requested_puzzle choose 'any' unless the pitch explicitly requests one of the offered puzzles. With a specific requirement, prefer an available technology that can support it. Use combination for a numerical combination lock, clock for clock hands, symbols for an ordering of emblems, patterns for a sequence of signals or echoes for matching pairs of signals.""",
        {
            "label": "In-world time, date or period. Use the stated date if given. No invented deadline or countdown. Max 8 characters.",
            "genre": "Two words of genre, at most 22 characters.",
            "entry": ("traverse",) if observe else ("show", "give", "repair", "build"),
            "meeting": tuple(ENCOUNTERS),
            "alternative": ("none", *ENCOUNTERS),
            "technology": ("natural",)
            if observe
            else ("modern", "clockwork", "ancient"),
            "requested_puzzle": ("any", "patterns", "echoes")
            if observe
            else ("any", "symbols", "clock", "combination"),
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

    if trail(plan):
        return field_task(writer, plan)
    patterns = mechanisms(plan, writer.seed)

    def validate(task):
        task["device"] = plain(task["device"]).lower()
        if len(task["device"].split()) > 3:
            raise ValueError("Name the device in one or two words.")
        distinct(task["device"], plan["token"])
        # A change of adjective must not make us find our own prop again.
        if mentions(task["effect"], plan["token"].split()[-1]):
            raise ValueError(
                f"You already carry the {plan['token']}. Reveal a different object, place or clue."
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
        """You need to see or reach something specific in this setting to follow up the discovery. Pick a pair from possible_actions that would actually be there. Match the technology and resources available here. The exact verbs, parts and how they fit together are fixed. Imagine the spot where you could use them with your bare hands. Only name things that remain here, never the token or anything you carry.
Give the player a useful observation or access to a place, not another complicated mechanism. The result should bring us closer to our goal. No deduction about someone's intent. Do not solve the original problem, take the final decision, bring in another person or add a new errand.""",
        {
            "purpose": "What do I hope to see or reach here? One sentence.",
            "pattern": tuple(patterns),
            "device": "What stationary feature of the setting has these parts? Two words, no article.",
            "site": "Suitable work area for this device within the location. A place, not furniture. Two words.",
            "effect": "The first action has already happened. Describe ONLY what moving the second part reveals. One visible result supporting what we heard. No new facts or conclusions. Present tense, 16 words.",
        },
        check=validate,
        temperature=0.56,
    )
    pattern = task.pop("pattern")
    first, second = pattern.split(" then ")
    task["firstVerb"], task["instrument"] = first.split(" ", 1)
    task["secondVerb"], task["signal"] = second.split(" ", 1)
    task["instruction"] = patterns[pattern]
    task["sequence"] = (
        f"{task['firstVerb'].capitalize()} the {task['instrument']} then {task['secondVerb']} the {task['signal']}. "
        + task["instruction"]
    )
    return task


def mechanics(writer, plan):
    if trail(plan):
        # Their first exchange is already planned before any investigation.
        # Don't let the later experiment become their shared activity.
        return {"activity": plan["scene"], **passage(writer, plan)}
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
