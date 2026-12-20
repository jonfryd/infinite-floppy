"""A writing pass per dramatic beat. Fix speaker attribution in the compiler."""

from .continuity import choices, guard_gate, on_stage
from .finish import decision_scene, endings, reminisce
from .editing import prologue, encounter, revelation, fair_clue, says
from .outline import PHYSICAL, anonymous
from .stories import plan_disk
from .visuals import paint_list
from .personal import personal, echoes, align_dialogue
from .staging import stage_business, protect_identity, introduce, empty_hands

VOICE = "Spoken words only. No narration, quotes or speaker label. 12-18 words."
LINE = "One crisp sentence, 8 to 16 words."
STYLE = (
    "Write in natural flowing English with articles and full sentences. Write what we see and hear. Extremely specific details. Sharp, surprising dialogue. Straight to the point. "
    "Show how people feel through their gestures. No abstract feelings or metaphors. "
    "If modern use contractions. No explanations of instructions or compass directions. No other characters. "
    "When asked for spoken words give ONLY what a person would say out loud, no quotes or labels.\n"
)


def first_act(writer, a, o):
    p = o["places"]
    keeper, friend, lead = o["keeper"], a["friend"], a["lead"]
    living = a["entry"] not in PHYSICAL
    problem = (
        f"How do we build the device? Name the {o['item']} and the {keeper}. Explain what happens when you attach them together. 22 words."
        if a["entry"] == "build"
        else f"What exactly is wrong with the {keeper}? Why would the {o['item']} help? Explicitly name the {o['item']}. 20 words."
    )
    recipient = (
        f"You {a['entry']} the {o['item']} to {keeper}. Name {keeper}."
        if living
        else f"You {a['entry']} using the {o['item']}."
    )
    start = prologue(writer, a, o)
    context = {
        **{k: a[k] for k in ("world", "you", "friend", "friendRole", "direction")},
        **start,
    }
    if anonymous(a):
        greeting = "Stay with what you see now. Nobody knows the stranger's name, gender, role or relationship."
    else:
        context.update(lead=lead, role=a["roles"]["lead"], task=a["task"])
        greeting = f"An observation that works before or after you meet {lead}."
    text = writer.write(
        "opening",
        context,
        STYLE
        + f"""Three separate scenes after this opening. Do not reveal anything about the later plot. You can freely visit {p["square"]} where {friend} waits, {p["supply"]} where you find the {o["item"]}, and {p["gate"]} in ANY order. The story is just beginning. Nobody except {friend} is at {p["square"]}. At {p["gate"]} the only obstacle is {keeper}. Your action here is to {a["entry"]} using the {o["item"]}. No other objects to obtain.""",
        {
            "ally": f"Introduce {friend} by name AND role, doing something distinctive. {LINE}",
            "talk": f"{friend}'s greeting. {greeting} No directions or instructions. {VOICE}",
            "friendMemory": f"{friend} recalls something about the person you meet later. One observed gesture or habit. {VOICE}",
            "find": f"Locate the {o['item']} here. Use that exact noun. You can take it freely. {LINE}",
            "item": f"Examining the {o['item']} up close hints at its use. {LINE}",
            "take": f"You pick up the {o['item']}. Only this item, no other discoveries. {LINE}",
            "gate": (
                f"You still need to build the {a['construction']}. Name the {keeper}. What blocks your way? {LINE}"
                if a["entry"] == "build"
                else f"Name {keeper} and the obstacle here, blocking access to {p['meeting']}. No solution yet. {LINE}"
            ),
            "request": (
                f"Begin with '{a['entry'].capitalize()} me the {o['item']}'. {keeper} explains why this matters. {VOICE}"
                if living
                else problem
            ),
            "opened": f"{recipient} Show how this earns access. No change of location. Max 25 words.",
            "after": f"The changed scene here after the problem is solved. {LINE}",
        },
    )
    text.update(start)
    for k in ("talk", "friendMemory"):
        text[k] = says(friend, text[k])
    # The first useful dialogue should suggest an action the parser knows.
    request = text["request"].lower()
    verbs = {"give": ("give", "bring", "offer", "hand"), "show": ("show", "present")}
    if o["item"].lower() not in request or (
        living and not any(verb in request.split() for verb in verbs[a["entry"]])
    ):
        text["request"] = {
            "give": f"Bring me the {o['item']} and I'll let you through.",
            "show": f"Show me your {o['item']} first.",
            "repair": f"The {keeper} is stuck. The {o['item']} might be just the thing.",
            "build": f"Try attaching the {o['item']} to the {keeper}.",
        }[a["entry"]]
    if living:
        text["request"] = says(keeper, text["request"])
    return text


def relationship(writer, a, o, act1):
    p, t = o["places"], o["topics"]
    lead = a["lead"]
    scene = encounter(writer, a, o, act1)
    story = {
        k: a[k]
        for k in (
            "public",
            "world",
            "you",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "sign",
            "activity",
            "memory",
            "goal",
            "direction",
        )
    }
    story.update(
        earlierMessage=act1["letter"],
        conversation=scene["exchange"],
        observerKnows=a["observation"],
    )
    texts = writer.write(
        "dialogue",
        story,
        STYLE
        + f"""Continue the conversation. You are alone with {lead} at {p["meeting"]}. A {o["souvenir"]} elsewhere at {p["memory"]} shows {", ".join(t.values())}. {lead} should suggest you go look at it. They remember the picture of the {t["true"]}. Give a precise fair clue to that one without naming it. When you ask about it, they offer their {o["token"]}. No other quest items. Only the observer knows observerKnows. They are NOT here. Preserve ownership of the object. It is too soon to know or confess the truth. Give no explanation of the mark yet. Do not ask us to do anything else yet. Stay focused on the goal in this situation. Give the player a concrete reason to connect this picture to the object. Each field is printed in response to a different action, sometimes in different orders.""",
        {
            "clue": f"{lead} asks you to look at the {o['souvenir']} at {p['memory']}, and describes a well-known characteristic of a {t['true']} that neither of the others has. The player has ONLY the names of the pictures. No invented visual details. Don't use that word. {VOICE}",
            "souvenir": f"Where the {o['souvenir']} sits at {p['memory']}, far from {lead}. {LINE}",
            "details": f"On closer inspection of the {o['souvenir']}, a detail of its material or origin. DON'T describe the three pictures. The reader sees these separately. {LINE}",
            "other": f"{lead} reacts to your guess of {t['other']}, giving an indirect hint toward the right picture without naming it. {VOICE}",
            "last": f"{lead} reacts to your guess of {t['last']}, explaining why that picture does not fit. {VOICE}",
            "reply": f"Right! You ask about {t['true']}. {lead} explains why this picture matters and how it relates to the {o['token']}. A concrete memory, directly relevant now. Write their own words, 24-32 words. Do not speak for YOU.",
            "offer": f"{lead} holds out a {o['token']}. You haven't taken it yet. Include the exact noun. {LINE}",
            "present": f"Physical description of this {o['token']} including the exact visible inscription {a['sign']}, no explanation or location. {LINE}",
            "later": f"If you return a minute later, what {lead} is doing, still here. {LINE}",
        },
    )
    if a["sign"].lower() not in texts["present"].lower():
        texts["present"] = (
            f"The {o['token']} bears a mark. " + a["sign"].rstrip(".") + "."
        )
    texts.update(scene)
    fair_clue(writer, o, texts)
    for name in ("other", "last", "clue"):
        texts[name] = says(lead, texts[name])
    texts["reply"] = reminisce(lead, texts["reply"])
    return texts


def reveal(writer, disk):
    a, o, three = (disk[k] for k in ("plan", "props", "three"))
    p, friend = o["places"], a["friend"]
    story = {
        **{
            k: a[k]
            for k in (
                "world",
                "you",
                "goal",
                "direction",
                "custom",
                "reason",
                "testReason",
            )
        },
        "history": on_stage(disk),
        "order": three["order"],
    }
    function = {
        "symbols": "You must identify the last emblem to pick the right route out of three.",
        "clock": "The clock controls a timer. You must correct the clock to proceed.",
        "combination": "A three digit code opens a lock.",
    }[a["trial"]]
    texts = writer.write(
        "revelation",
        story,
        STYLE
        + f"""You have already met {a["lead"]}, shown the {o["token"]} to {friend} and discussed the truth with {a["lead"]}. Now you travel alone. Nobody accompanies you.
You go to {p["stage"]} and use the {a["device"]}. {a["sequence"]} You have no tools. The practical result is separate from the later puzzle. Do exactly what you were sent here for. Show this result: {a["effect"]}. Connect it to {p["trial"]}. In that separate location you solve the {o["test"]}. {function} The engine supplies ALL numbers, instructions and symbols. The test only guards access to the final document. Its clue is a separate note on the reverse of the token, independent of the discovery. It never proves anything about the earlier events. Reveal a direct sight line or an actual scene. No secret compartments, keys or other puzzles. Then you are free to go to {p["finale"]} to read the {o["decision"]}. You have not seen it yet. No one else is here.""",
        {
            "stage": f"Describe the {a['device']}. Where are the {o['proof']}, {o['instrument']} and {o['signal']}? All three nouns. No actions.",
            "instrument": f"What the {o['instrument']} looks like and why it's there. {LINE}",
            "signal": f"Examine the {o['signal']}. Why must you {o['firstVerb']} the {o['instrument']} first? {LINE}",
            "first": f"You {o['firstVerb']} the {o['instrument']}. Immediate sensory result, one sentence. 13 words.",
            "second": f"You {o['secondVerb']} the {o['signal']}. Show the result and explain in plain words why it sends you to {p['trial']}. Follow the planned reason. No mention of a puzzle or action in another place. 25 words.",
            "after": f"The changed scene here after your success. {LINE}",
            "link": f"How would the owner of the {o['token']} remember how to access this {o['test']}? Hint at a personal reminder. No technical claims. One sentence. No numbers, symbols, instructions or actions.",
            "instruction": f"What the {o['test']} looks like. No actions, solutions, symbols, numbers, commands or other objects. 12 words.",
            "solved": f"The {o['test']} gives way. You now have a clear path to {p['finale']}. No new items. 12 words.",
        },
    )
    texts["proof"] = a["instruction"]
    three.update(texts)


def write_disk(writer, brief, seed):
    disk = plan_disk(writer, brief, seed)
    return write_scenes(writer, disk)


def write_scenes(writer, disk):
    report = writer.report
    a, o = disk["plan"], disk["props"]
    report(stage="Writing the opening", progress=22)
    disk["one"] = first_act(writer, a, o)
    report(stage="Writing conversations", progress=30)
    disk["two"] = relationship(writer, a, o, disk["one"])
    report(stage="Connecting the clues", progress=37)
    stage_business(writer, disk)
    disk["one"]["opening"] = introduce(writer, a, "you", disk["one"]["opening"])
    disk["one"]["ally"] = introduce(writer, a, "friend", disk["one"]["ally"])
    disk["two"]["entrance"] = introduce(writer, a, "lead", disk["two"]["entrance"])
    guard_gate(a, o, disk["one"])
    empty_hands(writer, disk)
    protect_identity(disk)
    report(preview={"place": o["places"]["arrival"], "line": disk["one"]["opening"]})
    personal(writer, disk)
    align_dialogue(writer, disk)
    protect_identity(disk)
    report(stage="Following the evidence", progress=41)
    disk["three"] = revelation(writer, disk)
    reveal(writer, disk)
    # No later writer changes the facts behind a decision or its price.
    report(stage="Checking the story", progress=46)
    decision_scene(writer, disk)
    choices(writer, a, o, scenes=disk)
    report(stage="Writing three endings", progress=51)
    disk["endings"] = endings(writer, disk)
    echoes(writer, disk)
    report(stage="Scouting nine locations", progress=57)
    paint_list(writer, disk)
    return disk
