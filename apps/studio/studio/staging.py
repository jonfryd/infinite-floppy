"""Check the props, gestures and timing of an introduction before handing off to the artist."""

import re

from .outline import anonymous
from .naming import mentions as names_role


def missing_item(text, item):
    """Only change the player's own action, e.g. 'You clutch the lost key'."""
    noun = r"\b" + re.escape(item.split()[-1]) + r"\b"
    subject = r"(?P<who>\byou(?:, [^,.;!?]{1,48},)? )"
    action = r"(?:grip|clutch|carry|wear|hold|bring|grasp)"
    ongoing = r"(?:gripping|clutching|carrying|wearing|holding|bringing|grasping)"
    object_ahead = r"(?= [^.;!?]{0,40}" + noun + ")"
    text = re.sub(subject + action + object_ahead, r"\g<who>seek", text, flags=re.I)
    return re.sub(
        r"(?P<who>\byou(?:'re| are|[^.;!?]{0,100},) )" + ongoing + object_ahead,
        r"\g<who>looking for",
        text,
        flags=re.I,
    )


def empty_hands(writer, disk):
    """A later gift or tool can motivate the search, but you don't own it yet."""
    a, o, x = (disk[k] for k in ("plan", "props", "one"))
    props = (o["item"], o["token"])

    def corrected(text):
        for item in props:
            text = missing_item(text, item)
        return text

    scene = corrected(x["opening"])
    if scene == x["opening"]:
        return
    x["opening"] = scene
    if anonymous(a):
        return
    result = writer.write(
        "empty_hands",
        {"opening": scene, "later": list(props), "premise": a["brief"]},
        """Read the premise closely. Who really has or wears this object? If the premise specifies an owner, show that detail in one vivid image. Otherwise copy the opening exactly. You have never had the object yourself. Keep the time, place, occasion, role and existing names. Don't reveal any new explanations, names, spoilers or solutions. Second person present, plain spare English. No dialogue.""",
        {
            "owner": "Who has this object in the premise? Use the exact noun. If unknown, write absent.",
            "opening": "One opening scene. Include that owner with the object as in the premise, in the same sentence. Under 35 words.",
        },
        temperature=0.4,
    )
    owner = result["owner"].lower()
    revision = result["opening"]
    if (
        owner != "absent"
        and owner in a["brief"].lower()
        and owner in revision.lower()
        and re.search(r"\byou\b", revision, re.I)
        and len(revision.split()) <= 40
        and corrected(revision) == revision
    ):
        x["opening"] = revision


def protect_identity(disk):
    """Cover an accidental early reference, including via re-examination."""
    plan, opening = disk["plan"], disk["one"]
    if not anonymous(plan):
        return
    words = [plan["lead"]]
    role = plan["roles"]["lead"]
    if not names_role(plan["occasion"], role):
        words.append(role)
    pattern = r"(?<!\w)(?:" + "|".join(re.escape(w) for w in words) + r")(?!\w)"
    for key, text in opening.items():
        # This one topic only becomes available once you have met.
        if key != "friendMemory":
            opening[key] = re.sub(pattern, "the stranger", text, flags=re.I)


def introduce(writer, plan, actor, line):
    """Make roles explicit even if the player cannot see the portrait."""
    role = plan["roles"][actor]
    name = "you" if actor == "you" else plan[actor]

    def addressed_to_reader(text):
        return actor != "you" and re.match(
            r"^You(?: are|[ ,]+(?:the )?"
            + re.escape(role)
            + r")?[, ]+(?:the )?"
            + re.escape(name)
            + r"\b",
            text,
            re.I,
        )

    if addressed_to_reader(line):
        line = f"{name}, the {role}, waits here."
    if names_role(line, role) and names_role(line, name):
        return line
    edit = writer.write(
        "introduce_" + actor,
        {"person": name, "original": line, "role": role},
        f"Copy the original narration making one tiny change. Identify {name} as the {role} by working that phrase naturally into the sentence. Keep the name {name}, all events, times and places. Don't add facts, dialogue, labels or explanations.",
        {
            "line": f"The same scene with the words {name} and {role}. Do not change the subject."
        },
        temperature=0.25,
    )["line"]
    if addressed_to_reader(edit):
        return f"{name}, the {role}, waits here."
    # This is a copy edit, not a rewrite. A role-only introduction can
    # otherwise replace the whole opening, including the player's goal.
    if len(edit.split()) < len(line.split()) * 0.75:
        return line
    return edit if names_role(edit, name) and names_role(edit, role) else line
