"""A writing pass per dramatic beat. Fix speaker attribution in the compiler."""

import re

from .continuity import choices, guard_gate, on_stage
from .finish import decision_scene, endings, reminisce
from .editing import prologue, encounter, revelation, fair_clue, says
from .naming import mentions
from .outline import PHYSICAL, anonymous
from .stories import plan_disk
from .visuals import paint_list
from .personal import personal, echoes, align_dialogue
from .staging import protect_identity, introduce, empty_hands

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
    intended = {
        "repair": f"use the {o['item']} on the {keeper}",
        "build": f"attach the {o['item']} to the {keeper}",
        "give": f"give the {o['item']} to {keeper}",
        "show": f"show the {o['item']} to {keeper} without giving it away",
    }[a["entry"]]
    start = prologue(writer, a, o)
    context = {
        **{k: a[k] for k in ("world", "you", "friend", "friendRole", "direction")},
        **start,
    }
    if anonymous(a):
        greeting = "Stay with what you see now. Nobody knows the stranger's name, gender, role or relationship."
    else:
        context.update(lead=lead, lead_role=a["roles"]["lead"], task=a["task"])
        greeting = f"An observation that works before or after you meet {lead}."
    text = writer.write(
        "opening",
        context,
        STYLE
        + f"""Three separate scenes after this opening. Do not reveal anything about the later plot. You can freely visit {p["square"]} where {friend} waits, {p["supply"]} where you find the {o["item"]}, and {p["gate"]} in ANY order. The story is just beginning. Nobody except {friend} is at {p["square"]}. At {p["gate"]} the only obstacle is {keeper}. Only here can you {intended}. The protagonist is a {a["roles"]["you"]}. If identification is needed, it belongs to the protagonist in that role. Never impersonate anyone. Nothing else to collect. Show each step separately, never act ahead of the player.""",
        {
            "ally": f"Introduce {friend} by name AND role {a['roles']['friend']}, doing something distinctive. {LINE}",
            "talk": f"{friend}'s greeting. {greeting} No directions or instructions. {VOICE}",
            "friendMemory": f"{friend} recalls something about the person you meet later. One observed gesture or habit. {VOICE}",
            "find": f"Describe the {o['item']} at {p['supply']}, within reach. Use the exact noun. Explain why it's here. No actions by the reader. {LINE}",
            "item": f"Examining the {o['item']} up close hints at its use. {LINE}",
            "take": f"You pick up the {o['item']} from that spot. Touch or sound. No other discoveries. {LINE}",
            "gate": (
                f"You still need to build the {a['construction']}. Name the {keeper}. What blocks your way? {LINE}"
                if a["entry"] == "build"
                else f"Name {keeper} and the obstacle here, blocking access to {p['meeting']}. No solution yet. {LINE}"
            ),
            "request": (
                f"Begin with '{a['entry'].capitalize()} me the {o['item']}'. {keeper} explains why this matters. {VOICE}"
                if living
                else f"What's wrong? Why would you want to {intended}? Suggest the solution. Use the words 'You could {intended}'. 20 words."
            ),
            "opened": f"Only now do you {intended}. Use the exact nouns. Show how that earns access. No change of location. Max 25 words.",
            "after": f"On a later visit to {p['gate']}, the {keeper} no longer blocks your way. What you see, no new action. {LINE}",
        },
    )
    text.update(start)
    if o["item"] not in text["find"].lower():
        text["find"] = f"You see the {o['item']} within reach."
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
        greeting=scene["invitation"],
        conversation=scene["exchange"],
        origin=a["origin"],
    )
    texts = writer.write(
        "dialogue",
        story,
        STYLE
        + f"""Continue the conversation. You are alone with {lead} at {p["meeting"]}. A {o["souvenir"]} elsewhere at {p["memory"]} shows {", ".join(t.values())}. {lead} should suggest you go look at it. They remember the picture of the {t["true"]}. Give a precise fair clue to that one without naming it. When you ask about it, they offer their {o["token"]}. No other quest items. The observer is absent. Respect the specified origin, never an inference about what the object proves. It is too soon to know or confess the truth. Give no explanation of the mark yet. Do not ask us to do anything else yet. Stay focused on the goal in this situation. Give the player a concrete reason to connect this picture to the object. Each field is printed in response to a different action, sometimes in different orders.""",
        {
            "response": f"{lead}'s immediate reply to our last words. Why must we identify a picture first? One short line of uncertainty or curiosity. No new facts, answer, metaphor or named picture. Under 14 words.",
            "clue": f"{lead} asks you to look at the {o['souvenir']} at {p['memory']}, and describes a well-known characteristic of a {t['true']} that neither of the others has. The player has ONLY the names of the pictures. No invented visual details. Don't use that word. {VOICE}",
            "souvenir": f"Where the {o['souvenir']} sits at {p['memory']}, far from {lead}. {LINE}",
            "details": f"On closer inspection of the {o['souvenir']}, a detail of its material or origin. DON'T describe the three pictures. The reader sees these separately. {LINE}",
            "other": f"{lead} reacts to your guess of {t['other']}, giving an indirect hint toward the right picture without naming it. {VOICE}",
            "last": f"{lead} reacts to your guess of {t['last']}, explaining why that picture does not fit. {VOICE}",
            "reply": f"You ask about {t['true']}. {lead} tells us the literal connection from memory. What does the picture identify and how does that help locate the {o['token']}? Use the known origin. No comparisons, metaphors, claims of proof or conclusions yet. Spoken words only. 22 words.",
            "offer": f"{lead} holds out a {o['token']}. You haven't taken it yet. Include the exact noun. {LINE}",
            "present": f"Describe the {o['token']} with this exact physical detail: {a['sign']}. No text or inscriptions. {LINE}",
            "later": f"An ongoing gesture of {lead} still at {p['meeting']}, alone and empty-handed. Name {lead}. {LINE}",
        },
    )
    if (
        a["sign"].lower() not in texts["present"].lower()
        or "inscription" in texts["present"].lower()
    ):
        texts["present"] = (
            f"On the {o['token']} you notice " + a["sign"].rstrip(".") + "."
        )
    if o["token"] in texts["later"].lower() or lead not in texts["later"]:
        texts["later"] = f"{lead} is still here."
    texts.update(scene)
    # Only reply once the reason for looking at the picture is known.
    # A reply that names the right picture would spoil the deduction.
    response = texts.pop("response")
    if not any(mentions(response, word) for word in t.values()):
        texts["exchange"] += " " + says(lead, response)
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
    texts = writer.write(
        "revelation",
        story,
        STYLE
        + f"""You have already met {a["lead"]}, shown the {o["token"]} to {friend} and discussed the truth with {a["lead"]}. Now you travel alone. Nobody accompanies you.
At {p["stage"]}, use the {a["device"]}. {a["sequence"]} You have no tools. The only result is this: {a["effect"]}. You do not collect anything. Describe what you can actually see. Do not draw any conclusions about past events here.
Next is the {o["test"]} at {p["trial"]}. Follow testReason. The engine supplies ALL numbers, instructions, links, symbols and clues. You have not yet read the {o["decision"]}. Remain alone throughout.""",
        {
            "stage": f"Name the {a['device']}. Show how its parts fit together here at {p['stage']}. Where are the {o['proof']}, {o['instrument']} and {o['signal']}? All three nouns. No actions.",
            "instrument": f"What the {o['instrument']} looks like and why it's there. {LINE}",
            "signal": f"Examine the {o['signal']}. Why must you {o['firstVerb']} the {o['instrument']} first? {LINE}",
            "first": f"You {o['firstVerb']} the {o['instrument']}. Immediate sensory result, one sentence. 13 words.",
            "second": f"You {o['secondVerb']} the {o['signal']}. Show the result with a useful physical detail, without speculating about anyone. No instructions. 22 words.",
            "after": f"The changed scene here after your success. {LINE}",
            "instruction": f"What the {o['test']} looks like. No actions, solutions, symbols, numbers, commands or other objects. 12 words.",
        },
    )
    # Do not let a narrator invent a fourth emblem, an impossible hour
    # or a different document. The solution only appears after success.
    answer = disk["trial"]["answer"]
    texts["solved"] = {
        "symbols": f"The {answer} comes last. Its emblem marks the way to the {o['decision']}.",
        "clock": f"At {answer} o'clock, the hands point to the entry for the {o['decision']}.",
        "combination": f"On {answer} the lock clicks open. You can reach the {o['decision']} now.",
    }[a["trial"]]
    texts["proof"] = a["instruction"]
    texts["link"] = {
        "symbols": f"One of the emblems will tell you where to find the {o['decision']}.",
        "clock": f"Work out the hour and you'll know which {o['decision']} to look for.",
        "combination": f"With the right code you can get to the {o['decision']}.",
    }[a["trial"]]
    # Connect the observed detail to what we heard. A separate reader
    # should never have to guess who a first-person pronoun refers to.
    insight = writer.write(
        "discovery",
        {
            "question": a["question"],
            "unnamed_protagonist": a["roles"]["you"],
            "people": {a["lead"]: a["roles"]["lead"], friend: a["roles"]["friend"]},
            "events": on_stage(disk),
            "current_observation": texts["second"],
        },
        """You are a reader with only these events to go on. Write the one conclusion an attentive reader could now draw, in plain third person. Give a clear answer to the question where possible. If a decision remains, name the practical implication of the new information. Stay strictly within what the two people actually said and what we just saw. A witness is not necessarily the person who acted. Keep names and roles straight. Mention a motive or cause only if the speakers established it. Say what is still uncertain rather than guessing. No judgement, recommendations, abstract morals or labels. Use names and roles, never 'you', 'your' or 'I'.""",
        {
            "insight": "What do these facts tell us? One or two short sentences, no more than 30 words."
        },
        temperature=0.38,
    )["insight"]
    # This optional summary follows the actual observation. Omit an
    # aside addressed to the reader or describing the fiction from outside.
    if not re.search(
        r"\b(?:i|you|your|protagonist|narrator|player|reader|storyline|plot twist)\b",
        insight,
        re.I,
    ):
        texts["second"] += "\n" + insight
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
