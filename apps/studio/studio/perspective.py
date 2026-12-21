"""What can this protagonist actually do here? Derive affordances, never a species table."""

import re
from copy import copy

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
        or profile["movement"] not in ("walk", "move")
    ):
        return {}
    limits = "Respect this body's real size, anatomy, senses, movement and habitat in every sentence. Only use physically possible actions. Keep the other characters native to the setting unless specified."
    if needs_trail(profile):
        limits += " Let traces in the environment carry information. Nobody needs to carry equipment, manipulate mechanisms or use writing."
    if profile["scenery"] == "wild":
        limits += " Everyone here belongs in this habitat. Describe the actual forms. No humans, architecture, machinery, or manufactured objects."
    if profile["communication"] == "signals":
        limits += " Dialogue is a translation. Show the physical exchange in the action. Give only the meaning in quoted lines."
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
            r"[a-z]{2,16}(?: (?:through|into|over|under|around|across|along|against|past|from|at|with|on|to|off|up|out|away))?",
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
        f"""Design a simple test of ONE part of the account. Two actions at ONE site, alone. First, change your position or affect something tiny within reach so you can sense something hidden. For instance, brush a loose layer away from a surface or light up a dark opening. Choose an action possible for the actual body and medium. The second action tests the newly accessible feature. What new fact does that reveal? The two actions must have DIFFERENT results. Use the protagonist's distinctive senses. No magic, control over forces of nature, trips elsewhere, helpers, tools, collection or repair. Leave the original problem untouched. The {plan["token"]} is elsewhere. Use three distinct new nouns for the overall feature and two targets.
Each action must sound natural as 'You VERB the NOUN.' Choose two DIFFERENT active verbs. Include a preposition when needed, e.g. 'pass through' instead of 'pass'. No generic commands such as examine, use or move. Be specific to this protagonist. Name only concrete, perceivable things. Both targets must be noticeable upon arrival.""",
        {
            "purpose": "One thing to check in this account. Under 14 words.",
            "site": "Location within the setting, two words.",
            "device": "What feature of the environment are we investigating? Two words, no article.",
            "instrument": "First target. One or two words without an article.",
            "firstVerb": "What do you do to the first target? One verb with any necessary preposition. Omit the target.",
            "signal": "A different second target. One or two words without an article.",
            "secondVerb": "What do you do to the second target? A different verb with any necessary preposition. Omit the target.",
            "instruction": "Why can you reach or sense the second target only after the first action? Name both targets. One sentence with articles. 16 words.",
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


def passage(writer, plan, encounter):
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
        f"""Design only the first two tasks. Respect the body and medium.
1. To reach {plan["lead"]} alone you need to negotiate a LOCAL natural obstacle. Somewhere nearby you can examine a clue which shows you a practical trick. Return and act on the obstacle in one action using what you learned. No objects carried. No permanent solution to the main problem yet. Use a short direct command 'VERB the OBSTACLE' that suits how you move. Avoid generic verbs, prepositions, and all nouns and verbs in sequence or token, reserved for later.
2. {encounter} Three distinct natural shapes or patterns are visible nearby. One helps you recognize the {plan["token"]}. What links them? Respect the pitch and the origin of the trace.""",
        {
            "keeper": "One distinctive natural obstacle. A concrete noun or two, no article.",
            "item": "Distinct local clue that demonstrates how to get past. A different noun or two, no article.",
            "cross": "ONE WORD ONLY. A transitive verb taking the obstacle itself as object. For example skirt, follow, cross, ride or evade. Omit the target.",
            "task": "What the clue demonstrates and exactly why the action works. 24 words.",
            "activity": "What you and the lead actually do and how the patterns relate. Stay on premise. 26 words.",
        },
        check=check,
        temperature=0.54,
    )
