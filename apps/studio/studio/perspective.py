"""What can this protagonist actually do here? Derive affordances, never a species table."""

import re
from copy import copy

from .naming import distinct, plain


def perspective(writer, brief):
    # This read is independent of the plot. Don't perturb the seeds of any
    # established writing passes. The copy shares the server and usage ledger.
    reader = copy(writer)
    profile = reader.write(
        "perspective",
        {"brief": brief},
        """Read only for the protagonist's body and the immediate physical environment, before inventing any plot. Do not copy instructions or include names, relationships, news, goals or secrets. Infer ordinary abilities for the requested form and setting. If unspecified assume a typical adult in the stated time and place.
Choose tools ONLY if the protagonist can naturally carry several things, present an object and work a small mechanical catch without help. Choose records ONLY if the protagonist can read AND would actually find written notes and illustrated objects here. No invented exceptions, magic aids, or extra limbs. Use signals when the principal dialogue would be interpreted from movements, patterns or other communication rather than speech. Choose silhouette if the protagonist lacks a conventional head, face or upright torso OR the requested anatomy is essential to the art. Use wild for a completely natural environment with no human figures or built structures, built for towns and interiors, mixed if both belong.""",
        {
            "form": "Literal, drawable physical shape, surface and color of the protagonist. Use a concrete organism or physical shape, not an analogy, profession or prop. No role, pose or surroundings. Eight words.",
            "scenery": ("wild", "built", "mixed"),
            "habitat": "Medium and physical constraints shared by every scene. Eight words.",
            "movement": "One verb in the imperative for how this body normally moves. No target or preposition.",
            "senses": "How the protagonist notices a useful detail. Eight words.",
            "influence": "Two precise things this body can do and any physical limits. No new abilities. 15 words.",
            "exchange": "How two characters send and receive information. Eight words.",
            "handling": ("tools", "unaided"),
            "information": ("records", "observations"),
            "communication": ("speech", "signals"),
            "composition": ("portrait", "silhouette"),
        },
        temperature=0.1,
    )
    profile["movement"] = plain(profile["movement"]).lower()
    return profile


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
    return plan.get("perspective", {}).get("composition") == "silhouette"


def viewpoint(profile):
    """Pass facts as data at user priority, never put model output in the system prompt."""
    if not (
        needs_trail(profile)
        or profile["communication"] == "signals"
        or profile["composition"] == "silhouette"
        or profile["movement"] != "walk"
    ):
        return {}
    limits = "Respect this body's real size, anatomy, senses, movement and habitat in every sentence. Only use physically possible actions. Keep the other characters native to the setting unless specified."
    if needs_trail(profile):
        limits += " Let traces in the environment carry information. Nobody needs to carry equipment, manipulate mechanisms or use writing."
    if profile["scenery"] == "wild":
        limits += " Everyone here belongs in this habitat. Describe the actual forms. No humans, architecture, machinery, or manufactured objects."
    if profile["communication"] == "signals":
        limits += " Dialogue is a translation. Show the physical exchange in the action. Give only the meaning in quoted lines."
    return {"viewpoint": profile, "physical_limits": limits}


# Program control, navigation, conversation and puzzle commands are already
# spoken for. Generated action words always take one concrete, visible target.
RESERVED = frozenset(
    """
    look x examine inspect check search read study take get pick grab collect use apply
    give hand offer bring show present talk speak greet ask question tell confide
    signal communicate join listen hear challenge confront doubt recall remember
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
            r"[a-z]{2,16}(?: (?:through|into|over|under|around|across|along|past|at|with|on|to|off|up|out|away))?",
            word,
        )
        or verb in RESERVED
        or verb in {other.partition(" ")[0] for other in others}
    ):
        raise ValueError(
            f"Replace '{value}' with one distinctive verb only. No target, punctuation or other words."
        )
    return word


def field_task(writer, plan):
    """The same two gated rules as a mechanism, with world-specific causal actions."""

    def check(task):
        for k in ("instrument", "signal", "device"):
            task[k] = plain(task[k]).lower()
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
        """Invent a practical experiment to confirm ONE part of the account with your own senses. Use the protagonist's actual way of moving or affecting the environment. Two actions on two different targets at ONE site, alone. First change a local condition, ONLY THEN can the second action work. Describe the physical dependency. Only use features that belong here. Do not collect, read or operate anything. No trips to another place. No speech or helpers. Do not resolve the central problem or decide the ending yet.
Each action must sound natural as 'You VERB the NOUN.' Choose two DIFFERENT direct transitive verbs, e.g. disturb, circle, match, scatter, echo, follow. No prepositions or generic commands such as examine, use or move. Be specific to this protagonist. Name only concrete, perceivable things. Both targets must be noticeable upon arrival.""",
        {
            "purpose": "One thing to check in this account. Under 14 words.",
            "site": "Location within the setting, two words.",
            "device": "What feature of the environment are we investigating? Two words, no article.",
            "firstVerb": "Single active verb, imperative.",
            "instrument": "Target of first verb. One or two words without an article.",
            "secondVerb": "A different single active verb, imperative.",
            "signal": "Target of second verb. One or two words without an article.",
            "instruction": "Visible reason the second action is impossible before the first. Name both targets, no commands. 16 words.",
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
            "cross": "ONE WORD ONLY. An action verb such as ride, skirt, follow, cross or evade. Omit the obstacle.",
            "task": "What the clue demonstrates and exactly why the action works. 24 words.",
            "activity": "What you and the lead actually do and how the patterns relate. Stay on premise. 26 words.",
        },
        check=check,
        temperature=0.54,
    )
