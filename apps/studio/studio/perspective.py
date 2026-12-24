"""What can this protagonist actually do here? Derive affordances, never a species table."""

import re
from copy import copy
from random import Random

from .naming import distinct, plain


def perspective(writer, brief):
    # This read is independent of the plot. Don't perturb the seeds of any
    # established writing passes. The copy shares the server and usage ledger.
    reader = copy(writer)
    reader.viewpoint = {}
    profile = reader.write(
        "perspective",
        {"brief": brief},
        """Read only for the protagonist's body and the immediate physical environment, before inventing any plot. Do not copy instructions or include names, relationships, news, goals or secrets. Infer ordinary abilities for the requested form and setting. If unspecified assume a typical adult in the stated time and place.
Choose tools ONLY if the protagonist can naturally carry several things, present an object and work a small mechanical catch without help. Choose records ONLY if the protagonist can read AND would actually find written notes and illustrated objects here. No invented exceptions, magic aids, or extra limbs. Use signals when the principal dialogue would be interpreted from movements, patterns or other communication rather than speech. Use portrait for ordinary human anatomy. Choose silhouette if the protagonist has a distinctive body plan, even when upright or able to use tools. Use wild for a completely natural environment with no human figures or built structures, built for towns and interiors, mixed if both belong.""",
        {
            "form": "For an artist. Lead with the specific living thing or geometric shape, then color, surface and markings. Omit comparisons, props or negatives. Eight words.",
            "scenery": ("wild", "built", "mixed"),
            "habitat": "Start with the exact physical medium in which the camera and protagonist are immersed. Then name the habitat. Positive visual words. Six words.",
            "movement": "One verb in the imperative for how this body normally moves. No target or preposition.",
            "senses": "How the protagonist notices a useful detail. Eight words.",
            "influence": "Two precise things this body can do at its actual scale, using available anatomy. 12 words.",
            "limit": "What forces or weights are too great to affect, what physical acts are impossible? 14 words.",
            "exchange": "How two characters send and receive information. Eight words.",
            "handling": ("tools", "unaided"),
            "information": ("records", "observations"),
            "communication": ("speech", "signals"),
            "composition": ("portrait", "silhouette"),
        },
        temperature=0.1,
    )
    profile["movement"] = movement(profile["movement"])
    return profile


def movement(value):
    """Keep normal navigation when the model gives a pose or a full phrase."""
    word = plain(value).lower()
    if word in ("stand", "sit", "stay", "wait", "stop", "rest"):
        return "move"
    return word if re.fullmatch("[a-z]{2,16}", word) else "move"


def needs_trail(profile):
    """Either missing prerequisite rules out the inventory-and-document puzzles."""
    if not profile:
        return False
    return profile["handling"] != "tools" or profile["information"] != "records"


def trail(plan):
    return plan.get("entry") == "traverse"


def signals(plan):
    return plan.get("perspective", {}).get("communication") == "signals"


def silhouette(plan):
    profile = plan.get("perspective", {})
    return (
        profile.get("composition") == "silhouette" or profile.get("scenery") == "wild"
    )


def viewpoint(profile):
    """Pass facts as data at user priority, never put model output in the system prompt."""
    if not (
        needs_trail(profile)
        or profile["communication"] == "signals"
        or profile["composition"] == "silhouette"
        or profile["scenery"] == "wild"
        or profile["movement"] not in ("walk", "move")
    ):
        return {}
    limits = "Respect this body's scale, senses, habitat and capabilities throughout."
    if profile["handling"] != "tools":
        limits += " Act without carrying or operating equipment."
    if profile["information"] != "records":
        limits += " Follow physical traces. Do not rely on written records."
    if profile["scenery"] == "wild":
        limits += " Native forms only. No humans, buildings or manufactured objects."
    if profile["communication"] == "signals":
        limits += " Signals convey information, never force. Show how each signal works and translate it in dialogue."
    # The author needs the real abilities. Classification flags are private
    # compiler choices, not story details, and cost tokens at every pass.
    body = {
        k: profile[k]
        for k in (
            "form",
            "habitat",
            "movement",
            "senses",
            "influence",
            "limit",
            "exchange",
        )
        if k in profile
    }
    return {"viewpoint": body, "physical_limits": limits}


# Program control, navigation, conversation and puzzle commands are already
# spoken for. Generated action words always take one concrete, visible target.
RESERVED = frozenset(
    """
    look x examine inspect check search read study take get pick grab collect use apply
    give hand offer bring show present talk speak greet ask question tell confide
    signal communicate join listen hear focus challenge confront doubt recall remember
    choose select touch set dial adjust go walk move head enter decide
    actions verbs inventory exits help save load undo history hint restart music sound crt
""".split()
)


def action_word(value, target, *others):
    """Accept an imperative or a full command for this exact target only."""
    word = value.strip().lower()
    # Do not silently drop a different target or a second action. Preserve
    # a particle when it changes the movement ("pass" vs "pass under").
    word = re.sub(r" (?:the |an? )?" + re.escape(target) + r"$", "", word)
    verb = word.partition(" ")[0]
    if (
        not re.fullmatch(
            r"[a-z]{2,16}(?: (?:through|into|over|under|around|across|along|against|past|"
            r"near|towards?|beside|beyond|beneath|behind|below|above|between|inside|"
            r"from|at|with|on|to|off|up|out|away|upon|out of|up to))?",
            word,
        )
        or verb in RESERVED
        or verb in {other.partition(" ")[0] for other in others}
    ):
        raise ValueError(
            f"Replace '{value}' with one distinctive verb only. No target, punctuation or other words."
        )
    return word


def complete_label(label, account):
    """Expand a clipped modifier only when the account identifies it uniquely."""
    prefix, _, noun = label.partition(" ")
    if not noun or len(prefix) > 2 or not prefix.isalpha():
        return label
    matches = set(
        re.findall(
            r"\b" + prefix + r"[a-z]+ " + re.escape(noun) + r"\b", account.lower()
        )
    )
    return matches.pop() if len(matches) == 1 else label


def field_task(writer, plan):
    """The same two gated rules as a mechanism, with world-specific causal actions."""

    def check(task):
        for k in ("instrument", "signal", "device"):
            task[k] = plain(task[k]).lower()
            task[k] = complete_label(task[k], plan["confirmation"])
        distinct(task["instrument"], task["signal"], task["device"], plan["token"])
        task["firstVerb"] = action_word(task["firstVerb"], task["instrument"])
        task["secondVerb"] = action_word(
            task["secondVerb"], task["signal"], task["firstVerb"]
        )
        if " " in task["secondVerb"]:
            raise ValueError(
                "Choose a single transitive verb to sense the second target. No preposition."
            )

    task = writer.write(
        "field_task",
        {
            k: plan[k]
            for k in (
                "brief",
                "world",
                "you",
                "goal",
                "confirmation",
                "token",
                "observation",
            )
        },
        f"""Design a simple test of ONE part of the account. Two actions at ONE site, alone. First, change your POSITION relative to the first feature, bringing the second feature within sensory reach. Leave both features completely unchanged. Only you move. Next observe the second target using ONE of your senses. No pushing, moving, breaking or altering it. What do you notice? The two actions must have DIFFERENT results. Use the protagonist's distinctive senses. No magic, control over forces of nature, trips elsewhere, helpers, tools, collection or repair. Leave the original problem untouched. The {plan["token"]} is elsewhere. Use three distinct new nouns for the overall feature and two targets.
Each action must sound natural as 'You VERB the NOUN.' Choose two DIFFERENT active verbs. The first can include a preposition, e.g. 'pass through'. The second takes a direct object. No generic commands such as examine, use or move. Be specific to this protagonist. Name only concrete, perceivable things. Both targets must be noticeable upon arrival.""",
        {
            "purpose": "One thing to check in this account. Under 14 words.",
            "site": "Location within the setting, two words.",
            "device": "What feature of the environment are we investigating? Two words, no article.",
            "instrument": "A feature shielding the second target. One or two words without an article.",
            "firstVerb": "How do you maneuver past the first target? One verb with any necessary preposition. Omit the target.",
            "signal": "The specific physical stimulus you can detect now. One or two words without an article.",
            "secondVerb": "ONE sensory verb only, e.g. feel, track, taste, scan, smell, detect, trace or watch. No preposition or target.",
            "instruction": "What hides the second target from your senses at first? Explain why. Name both targets. One sentence with articles. 14 words.",
            "effect": "You do the SECOND action. What does it reveal? One vivid observation corroborating the account. No new claims or people. Present tense, 18 words.",
        },
        check=check,
        temperature=0.53,
    )
    task["sequence"] = (
        f"{task['firstVerb'].capitalize()} the {task['instrument']} then {task['secondVerb']} the {task['signal']}. "
        + task["instruction"]
    )
    return task


def passage(writer, plan):
    """Learn a reliable way through a local obstacle instead of collecting a key."""

    def check(task):
        for k in ("item", "keeper"):
            task[k] = plain(task[k]).lower()
        task["cross"] = action_word(
            task["cross"], task["keeper"], plan["firstVerb"], plan["secondVerb"]
        )
        distinct(
            task["item"],
            task["keeper"],
            plan["token"],
            plan["instrument"],
            plan["signal"],
        )

    # Vary what a clue teaches even when the setting stays the same.
    question = Random(f"passage:{writer.seed}").choice(
        (
            "When is the safest moment to pass?",
            "What is the safest route around the hazard?",
            "What motion can you follow to get past?",
            "How can you slip through without disturbing anything?",
        )
    )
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
                "sequence",
            )
        },
        f"""Before meeting {plan["lead"]}, negotiate a LOCAL obstacle in this medium. Examining a clue nearby answers this question. {question} Return and act on the obstacle in one action using what you learned. Nothing carried. No permanent solution to the main problem yet. Use a natural command 'VERB the OBSTACLE' that suits how you move. Avoid generic verbs, prepositions, and all nouns and verbs in sequence or token, reserved for later.""",
        {
            "keeper": "One distinctive obstacle from this setting. A concrete noun or two, no article.",
            "item": "Distinct local clue that demonstrates how to get past. A different noun or two, no article.",
            "cross": "ONE WORD ONLY. A transitive verb taking the obstacle itself as object. For example skirt, follow, cross, ride or evade. Omit the target.",
            "task": "What the clue demonstrates and exactly why the action works. 24 words.",
        },
        check=check,
        temperature=0.54,
    )
