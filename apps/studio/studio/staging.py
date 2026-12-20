"""Check the props, gestures and timing of an introduction before handing off to the artist."""

import re

from .outline import anonymous
from .naming import mentions as names_role


def stage_business(writer, disk):
    a, o, x, y = (disk[k] for k in ("plan", "props", "one", "two"))
    places = o["places"]
    friend, lead, item, keeper, token = (
        a["friend"],
        a["lead"],
        o["item"],
        o["keeper"],
        o["token"],
    )
    physical = a["entry"] in ("build", "repair")
    intended = {
        "repair": f"use the {item} on the {keeper}",
        "build": f"attach the {item} to the {keeper}",
        "give": f"give the {item} to {keeper}",
        "show": f"show the {item} to {keeper} without giving it away",
    }[a["entry"]]
    result = writer.write(
        "blocking",
        {
            "setting": a["world"],
            "arrival": x["opening"],
            "friend": a["friendRole"],
            "meeting": y["entrance"],
            "old_friend_line": x["ally"],
            "access": a["task"],
            "obstacle": x["gate"],
            "find": x["find"],
            "pick_up": x["take"],
            "tool": x["item"],
            "explanation": x["request"],
            "use": x["opened"],
            "after": x["after"],
        },
        f"""You're the continuity editor. Some draft actions happen before they're possible. Rewrite only these little details, keeping any you like if they meet the requirements exactly. Strictly consistent with time and place. Each field takes place on a separate visit. No event happens until WE say. Second person present, plain spare English. In dialogue just give that person's own words in the first person, no quotes or labels. No new objects. Never explain how people feel.
At {places["square"]} you can visit {friend} any time. You find the portable {item} in {places["supply"]}. Only at {places["gate"]} can you {intended}. A completely different object, the {token}, comes into play much later when you've finally met {lead} in {places["meeting"]}. Never confuse the two objects.""",
        {
            "ally": f"Include the name {friend} AND the exact relationship or role. A small ongoing action that doesn't give anything away about the story. Under 16 words.",
            "find": f"Describe the {item} in a specific spot here, within reach. Include the exact name. No actions by the reader. 12 words.",
            "take": f"You pick up the {item} from that spot. Touch or sound. 11 words.",
            "item": f"Close examination of the {item} by itself. A sensory detail making the use clear. You haven't used it yet. 12 words.",
            **(
                {
                    "request": f"Just examining the obstacle. Why would you want to {intended}? It's not done yet! Suggest the solution. Use the words 'You could {intended}'. 20 words."
                }
                if physical
                else {}
            ),
            "opened": f"Only now do you {intended}. Describe what happens physically, bringing that action to life. No change of location. Under 23 words.",
            "after": f"On a later visit to {places['gate']}, the {keeper} no longer blocks your way. What you see, no new action. 13 words.",
            "later": f"When the {token} has gone, an ongoing gesture or habit of {lead} alone at {places['meeting']}. Name {lead}. No object in their hands. 12 words.",
        },
        temperature=0.56,
    )

    def mentions(key, *names):
        return all(
            re.search(r"\b" + re.escape(w) + r"\b", result[key], re.I) for w in names
        )

    if mentions("ally", friend):
        x["ally"] = result["ally"]
    if mentions("find", item):
        for k in ("find", "take", "item"):
            x[k] = result[k]
    if (
        physical
        and mentions("request", item, keeper)
        and "could" in result["request"].lower()
    ):
        x["request"] = result["request"]
    if mentions("opened", item, keeper):
        x["opened"] = result["opened"]
    x["after"] = result["after"]
    if mentions("later", lead) and not mentions("later", token):
        y["later"] = result["later"]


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
    if names_role(line, role) and names_role(line, name):
        return line
    edit = writer.write(
        "introduce_" + actor,
        {"person": name, "original": line, "role": role},
        f"Copy the original narration making one tiny change. Identify {name} as the {role} by working that phrase naturally into the sentence. Keep the name {name}, all events, times and places. Don't add facts, dialogue, labels or explanations.",
        {
            "line": f"The same scene with the words {name} and {role}. Keep second person."
        },
        temperature=0.25,
    )["line"]
    return edit if names_role(edit, name) and names_role(edit, role) else line
