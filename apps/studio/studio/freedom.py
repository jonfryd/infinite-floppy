"""Direct the fiction separately from the mechanics, seed and proof budget."""

from copy import copy
from random import Random

from .perspective import needs_trail

DEFAULT_FREEDOM = 20

# These describe the distance from the brief, not the strangeness of the
# brief itself. A faithful dream can be more surreal than a wild true story.
BANDS = (
    (
        0,
        "faithful",
        "Dramatize exactly what was requested. Add only details needed to bring it to life. No extra twist or sub-genre.",
    ),
    (
        34,
        "close",
        "Stay in the expected genre and scale. Add one small, specific surprise that grows out of someone's behaviour. Keep the requested goal central.",
    ),
    (
        64,
        "twist",
        "Plant one unexpected, credible turn in what someone wants or understands. Pay it off by changing how we pursue the goal.",
    ),
    (
        84,
        "bend",
        "Blend in a surprising second genre and let it change the form of play. Set this up early. Keep the original stakes recognizable.",
    ),
    (
        100,
        "wild",
        "Be audacious. Transform the setting or its governing logic, the shape of the story AND what success means. A coherent fever dream is welcome. Let the player discover an unexpected new goal through play.",
    ),
)

# A writing constraint, never a plot, a prop or a word to insert in a scene.
ANGLES = (
    "Change what an everyday ritual means the second time it happens.",
    "Make the apparent obstacle the one thing worth saving.",
    "Let the consequences of an action appear before we understand its cause.",
    "Take a figure of speech unexpectedly seriously.",
    "Let two people think they're doing the same thing for opposite reasons.",
    "Make the most insignificant act change how the ending works.",
    "Have one character try to lose something everyone else wants to win.",
    "Let the same event tell a different story when seen from another position.",
)

# Choose a kind of change. Its trigger, consequences and dramatic use
# still come from the writer. This prevents a single familiar metaphor
# from becoming the premise of every adventurous story.
DEPARTURES = (
    "Change scale. What becomes unimaginably big or small, and when?",
    "Change the order of events. What can we see happen before its cause?",
    "Change geometry. What two things can occupy the same space or touch from far apart?",
    "Change the way information travels. Which surprising sense must somebody use?",
    "Change identity. What can two people exchange that cannot normally be exchanged?",
    "Change the cost of a familiar action. What would somebody have to give or give up?",
    "Change the relationship between a thing and its image, trace or echo.",
    "Change who is able to influence something. What gains an extraordinary agency of its own?",
)

# The compiler implements a different dependency graph for each structure.
PAIR_ARCS = ("duet", "reprise")
STRUCTURES = {
    "duet": "Meet LEAD at once. Do the activity together. Get to know one another through an exchange of stories. Discover the truth and respond together. Nobody else speaks.",
    "reprise": "Start with a puzzling consequence on your own. Meet LEAD while pursuing it. Recreate it together with a difference, discover the truth and change its meaning. Nobody else speaks.",
    "together": "Meet LEAD immediately. Work together, notice something amiss, ask LEAD for the truth, then act on it.",
    "pursuit": "Start with FRIEND. Follow separate leads and overcome a practical obstacle BEFORE reaching LEAD. Learn the truth upon meeting and act on it.",
    "reversal": "Begin with a puzzling consequence. Visit both characters in either order. Reconstruct how it happened, hear the truth, then change its course.",
    "return": "Try something alone. Meet the characters in either order. Repeat the initial situation with a difference, then confront LEAD just before deciding.",
    "discovery": "Investigate alone. Prepare in two independent steps. Put your work to use and see its effect. Only then identify and meet LEAD. Ask FRIEND for context afterwards. Return to LEAD for an explanation before deciding.",
    "classic": "Only for an explicit request for a traditional chain of inventory puzzles, locks, codes, ordered symbols or a sequence of sensory riddles.",
}


def two_voices(plan):
    return plan.get("design", {}).get("structure") in PAIR_ARCS


def without_reserve(context):
    """Remove the optional witness before writing or illustrating a two-person story."""
    selected = {k: v for k, v in context.items() if k not in ("friend", "friendRole")}
    for k in ("roles", "portraits"):
        if k in selected:
            selected[k] = {
                person: v for person, v in selected[k].items() if person != "friend"
            }
    return selected


def latitude(amount, seed):
    if type(amount) is not int or not 0 <= amount <= 100:
        raise ValueError("Creative freedom must be an integer from 0 to 100.")
    _, band, instruction = next(level for level in BANDS if amount <= level[0])
    if amount >= 35:
        instruction += " Writing constraint: " + Random(f"angle:{seed}").choice(ANGLES)
    return band, instruction


def constraints(reader, brief):
    """Use only instructions backed up by words in the actual request."""
    reading = reader.write(
        "constraints",
        {"request": brief},
        """Does the author EXPLICITLY require events to be realistic? Only count direct requests for a realistic or grounded story or genre, real-world physics, historical accuracy, or a ban on magic or supernatural events. Do not infer this from genre, place, time period or ordinary events. A ban on a specific object, creature or technology is not a request for realism. Exclude negations and requests that concern dialogue, characterization or appearance alone. Preserve any specified exceptions.
Independently, does the author explicitly ask for traditional puzzles? Include ANY direct request for classic inventory puzzles, a combination lock puzzle, a clock puzzle, ordered symbols, sensory riddles or sensory puzzles. Ordinary actions, mysteries, using a tool, a locked door, a sensory ability, a general request for puzzles and restrictions AGAINST puzzles are insufficient.
Is there an explicit rule of this imaginary world? Look for a statement that describes an impossible phenomenon as a general fact. Include short sentences declaring that something abstract changes physically, even if they sound metaphorical. Take dream logic literally. Only a specific phenomenon that affects this world counts. Exclude descriptions of a character, their personal abilities or physical limitations, a setting, a single incident, a general tone or a request to invent a rule.""",
        {
            "words": "Copy ONLY the shortest exact phrase directly requiring realism in the plot. Include the adjective and the noun it qualifies. If there is no such phrase give a dash.",
            "scope": ("no restriction on events", "realism required for events"),
            "puzzle": "Quote the request for a puzzle of any kind. Exact words or a dash.",
            "play": ("story led", "specific puzzle requested"),
            "rule": "Copy only the words stating a particular impossible event that happens as a rule. Even a three word sentence is enough. Exact words or a dash.",
        },
        temperature=0.1,
        tokens=320,
    )

    source = " ".join(brief.split())

    def quote(key):
        words = reading[key].strip('" ')
        start = source.lower().find(words.lower())
        if start >= 0 and words not in ("", "-"):
            return source[start : start + len(words)]
        return ""

    realism = (
        quote("words") if reading["scope"] == "realism required for events" else ""
    )
    classic = reading["play"] == "specific puzzle requested" and bool(quote("puzzle"))
    return realism, classic, quote("rule")


def invention(writer, brief, story, band, instruction, stated_rule=""):
    """Make one deliberate departure before deciding what the player does."""
    if band in ("faithful", "close"):
        return {}
    realism = bool(story["realism"])
    if band == "twist":
        change = {
            "twist": "A believable reversal within the original genre. Surprise us with an unexpected motive for an action in the brief. Preserve existing stakes and relationships. No new people, pre-existing ties, crises, histories or hidden evidence. What will we have to do differently? 30 words.",
        }
    elif band == "bend":
        change = {
            "second_genre": "A contrasting genre compatible with the period and physical rules in the request. Name it.",
            "crossover": "Borrow how this second genre tells a story. Give us an event that changes how we approach the original problem. Stay within the same era, technology and world. 30 words.",
        }
    elif realism:
        change = {
            "reversal": "A surprising but REALISTIC change in the intentions of someone already in the request. Something an ordinary person would actually do. No invented rules, laws or organizations. Never change WHO does a requested action. 26 words.",
            "demonstration": "Open with a startling but everyday consequence of the reversal. 16 words.",
            "new_goal": "A surprising new purpose for the original activity arising directly from the reversal. Keep this personal, possible and small in scale. 20 words.",
        }
    elif stated_rule:
        # The author already gave this world its law. Change what
        # success means by taking the consequences seriously.
        change = {
            "consequence": "A wildly unexpected but necessary consequence of the given law. Preserve the exact cause and effect. No other law. 18 words.",
            "demonstration": "Show this impossible event happening immediately. 16 words.",
            "new_goal": "How must the protagonist change the original goal because of that consequence? A surprising thing they must actually do. 20 words.",
        }
    else:
        direction = Random(f"world:{writer.seed}").choice(DEPARTURES)
        change = {
            "law": direction
            + " "
            + (
                "Fulfil the explicit request for a law with ONE spectacular impossibility that radically changes the environment and what success means. One simple rule with a visible consequence. No injury as a requirement. 26 words."
                if story["custom"]
                else "Invent one NEW impossible law of reality unique to this story. Turn something ordinary here into a literal, spectacular impossibility with a simple and consistent consequence. 26 words."
            ),
            "demonstration": "Show its strangest visible consequence happening immediately in the opening. 16 words.",
            "new_goal": "A completely unexpected new purpose for the original activity made necessary by this law. Give the player something specific to DO that nobody would predict. 20 words.",
        }
    if band in ("wild", "bend"):
        writer.style = (
            "The author requests a radical reinterpretation. Honour the original genre blended with an unexpected one. Preserve explicit constraints and period. "
            + (
                "Everything you add must be possible in real life. Respect any exceptions explicitly required in the original request."
                if realism
                else "Borrow a second genre's storytelling, keeping all the original physical rules."
                if band == "bend"
                else "Treat invented laws as physical facts. The extraordinary is normal here."
            )
        )
    if realism:
        # A reversal of perspective needn't escalate the conflict. Keep
        # the same consequences at stake even when borrowing another genre.
        instruction = {
            "twist": "Surprise us with one small, unexpected change in how we understand a person or action.",
            "bend": "Borrow the way another genre tells a story. Let this change HOW we approach the same task.",
            "wild": "Completely change our understanding of the people and what we should be trying to do.",
        }[band] + (
            " Keep this realistic. Draw the surprise from the needs of the people the author described. "
            "Stay within the scale, tone and actual stakes of that situation. Use only the people, institutions, "
            "resources and relationships already present. No new threats, crises, conspiracies, hidden evidence "
            "or invented rules. Don't turn a misunderstanding into a crime. "
            + instruction.split("Writing constraint:")[-1]
        )
    return writer.write(
        "invention",
        {
            "source": brief,
            "realism_required_by": story["realism"],
            **({"given_law": stated_rule} if stated_rule else {}),
        },
        instruction
        + " Keep the author's explicit requirements. Work within the cast, setting and physical abilities. Add a single new idea that shapes events all the way to the ending. A restatement of the source is a failure.",
        change,
        temperature=0.94,
    )


def direct(writer, brief, story, amount):
    band, instruction = latitude(amount, writer.seed)
    # Read the request without the fictional perspective. An independent
    # reader can retry without perturbing the story writer's seed.
    reader = copy(writer)
    reader.viewpoint = {}
    story["realism"], classic, stated_rule = constraints(reader, brief)
    variation = invention(writer, brief, story, band, instruction, stated_rule)
    if stated_rule:
        # A law in the request applies even at 0%. Don't leave it as
        # a secret to be disclosed by another person halfway through.
        story["custom"] = stated_rule
        if "revelations" in story:
            story["revelations"] = [
                item
                for item in story["revelations"]
                if item.strip(" .!?").casefold() != stated_rule.strip(" .!?").casefold()
            ]
    elif story.get("custom") and "law" in variation:
        # A rule invented on request is provisional. Give every writer
        # the same final rule if the story changes.
        story["custom"] = variation["law"]
    # First decide what changes and why. There are no required objects,
    # activities, or mechanisms in this pass.
    profile = story.get("perspective")
    # A contextual action can use an object even when there is no written
    # evidence. Only a classic inventory chain needs both capabilities.
    tools = not profile or profile["handling"] == "tools"
    pair = story.get("voices") == "pair" and story["identity"] != "withheld"
    if classic:
        structures = ("classic",)
    elif pair:
        structures = ("reprise",) if band == "wild" else PAIR_ARCS
    elif story["identity"] == "withheld":
        structures = ("discovery",)
    elif band == "wild":
        structures = ("reversal", "return")
    else:
        structures = tuple(
            key for key in STRUCTURES if key not in (*PAIR_ARCS, "classic")
        )
    if story["realism"] and band in ("wild", "bend"):
        instruction = (
            (
                "Reframe the story through the surprising but believable change of motives."
                if band == "wild"
                else "Borrow a contrasting genre's way of telling the story."
            )
            + " Keep the scale and stakes of the actual request. No supernatural events or invented laws."
        )
    if stated_rule:
        instruction += (
            " Show the supplied law in action early. Preserve the exact phenomenon."
        )
    if pair:
        casting = "Only the protagonist and LEAD speak. Keep this about the relationship between them right now. Save backstory for the dialogue."
    else:
        casting = "Give FRIEND a reason to know one useful thing without stealing LEAD's reveal."
        aside = "What exactly must FRIEND contribute according to the request? What can they tell us from experience without spoiling a later reveal? 22 words."
    background = {k: v for k, v in story.items() if k != "perspective"}
    if pair:
        background = without_reserve(background)
    design = writer.write(
        "story_arc",
        {
            "request": brief,
            **background,
            "mandatory_invention": variation,
            "available_structures": {k: STRUCTURES[k] for k in structures},
        },
        f"""Outline one short story as a fiction writer. First respect the author's explicit requirements, identities, period, physical limitations, promised events, exclusions and possible outcomes. Follow the internal logic of the requested world, including any impossible premise. Default to the usual conventions of its genre. If realism is explicit, even the boldest turn must be possible in real life. No unexplained coincidences.
Creative freedom {amount}/100. {instruction} Integrate the mandatory invention directly in the main action. Make it indispensable.
Keep cause and effect easy to follow. Decide what changes BETWEEN the people and what the protagonist can actually do about it. One conflict, no side quest. {casting} Use ordinary resources suited to the place, purpose and time available. An everyday activity rarely requires technical advice. Avoid choosing tools with limitations the story will have to ignore. Choose the story structure that best dramatizes this. Keep any requested invention or construction playable. Honour which character does each requested action, including the protagonist. Any ending, promise, commitment or intimacy left open in the request is a choice for the protagonist. Do not prescribe their decision.
Before selecting the task, picture exactly three things actually available to compare. For task, choose 'preparation' if the main activity REQUIRES building something, picking the right raw material or finding a route BEFORE the event. Otherwise choose 'outcome' to judge the result of the main activity, identify evidence or recognize success AFTER the event. No extra tasks.\nChoose 'combine' when the request involves carrying a small object and using it on a fixture, or that is necessary to the task. Otherwise choose 'act' for observation, behaviour and action in place.""",
        {
            "contract": "What kind of story did the author ask to experience? Name the unbreakable rules, even if strange. 24 words.",
            "motives": "What does each person want? What makes this difficult? Use their names. 32 words.",
            "means": "How to actually accomplish this here and now with the protagonist's abilities. Pick the simplest plausible means available. State what they can and cannot do and when the result becomes available. 30 words.",
            "development": "What action sets off the main activity and why does it change our objective? Make it specific to the people and place. 36 words.",
            "setup": "One concrete early sign that will make the change feel earned. 14 words.",
            **({} if pair else {"witness": aside}),
            "line": "An original line we will hear from LEAD in the first encounter. Speak like someone with their own agenda. Match the requested tone. If the story should be funny, make a joke with a punchline. No spoilers. 18 words.",
            "payoff": "What does the author expect to actually SEE happen? Give a physical or social consequence of the protagonist's effort before the final choice. 20 words.",
            "truth": "The later discovery, in literal terms. What will LEAD reveal to us and why now? 26 words.",
            "stakes": "One concrete decision the protagonist can make at the end. Why the answer matters. Respect others' agency. 24 words.",
            "motif": "A sight, sound or gesture for the illustrations and soundtrack. Eight words.",
            "structure": structures,
            "task": ("preparation", "outcome"),
            "handling": ("act", "combine") if tools else ("act",),
        },
        temperature=0.56 + 0.0035 * amount,
    )
    design.update(variation)
    if stated_rule:
        design["law"] = stated_rule
    story["freedom"] = amount
    story["design"] = design
    writer.report(
        design={
            "band": band,
            "structure": design["structure"],
            "handling": design["handling"]
            if design["structure"] != "classic"
            else "trail"
            if needs_trail(profile)
            else "inventory",
        }
    )
    return design
