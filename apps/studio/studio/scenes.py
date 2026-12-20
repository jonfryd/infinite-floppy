"""A writing pass per dramatic beat. Fix speaker attribution in the compiler."""

from .continuity import SCENE_CHOICES, STAKES, choices, guard_gate
from .finish import edit_date_outcomes, tighten, label_choices
from .editing import prologue, encounter, revelation, fair_clue, says, line
from .outline import FINALS, PHYSICAL, DEVICES, surprise_visitor
from .stories import plan_disk
from .visuals import paint_list
from .voices import discovery, rehearse
from .personal import personal, icebreaker, align_date_dialogue
from .staging import stage_business, visitor, introduce, empty_hands

VOICE = "Spoken words only. No narration, quotes or speaker label. 12-18 words."
LINE = "One crisp sentence, 8 to 16 words."
STYLE = (
    "Write what we see and hear. Extremely specific details. Sharp, surprising dialogue. Straight to the point. "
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
        **{
            k: a[k]
            for k in (
                "world",
                "you",
                "lead",
                "leadRole",
                "friend",
                "friendRole",
                "task",
                "promise",
            )
        },
        **start,
    }
    text = writer.write(
        "opening",
        context,
        STYLE
        + f"""Three separate scenes after this opening. Do not reveal anything about the later plot. You can freely visit {p["square"]} where {friend} waits, {p["supply"]} where you find the {o["item"]}, and {p["gate"]} in ANY order. The story is just beginning. Nobody except {friend} is at {p["square"]}. At {p["gate"]} the only obstacle is {keeper}. Your action here is to {a["entry"]} using the {o["item"]}. No other objects to obtain.""",
        {
            "ally": f"Introduce {friend} by name AND role, doing something distinctive. {LINE}",
            "talk": f"{friend}'s greeting must work before OR after you meet {lead}. A striking observation about {lead} that hints at the story. No directions or instructions. {VOICE}",
            "ask": f"{friend}'s possibly mistaken opinion when you ask about {o['secret']}. {VOICE}",
            "friendMemory": f"{friend} recalls a specific occasion with {lead} when you ask about them. {VOICE}",
            "find": f"Locate the {o['item']} here. Use that exact noun. You can take it freely. {LINE}",
            "item": f"Examining the {o['item']} up close hints at its use. {LINE}",
            "take": f"You pick up the {o['item']}. Only this item, no other discoveries. {LINE}",
            "gate": (
                f"You don't dare go any further without the device. Name the {keeper}. What's moving on the other side? {LINE}"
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
    for k in ("talk", "ask", "friendMemory"):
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
    scene = encounter(writer, a, o)
    story = {
        k: a[k]
        for k in (
            "brief",
            "world",
            "you",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "sign",
            "activity",
            "memory",
            "scene",
            "direction",
        )
    }
    story.update(earlierMessage=act1["letter"], conversation=scene["exchange"])
    texts = writer.write(
        "dialogue",
        story,
        STYLE
        + f"""Continue the conversation. You are alone with {lead} at {p["meeting"]}. A {o["souvenir"]} elsewhere at {p["memory"]} shows {", ".join(t.values())}. {lead} should suggest you go look at it. They remember the picture of the {t["true"]}. Give a precise fair clue to that one without naming it. When you ask about it, they offer their {o["token"]}. No other quest items. Keep the later revelation for the next scene. Each field is printed in response to a different action, sometimes in different orders.""",
        {
            "clue": f"{lead} asks you to look at the {o['souvenir']} at {p['memory']}, and describes a unique feature of {t['true']} that neither of the others has. Don't use that word. {VOICE}",
            "souvenir": f"Where the {o['souvenir']} sits at {p['memory']}, far from {lead}. {LINE}",
            "details": f"On closer inspection of the {o['souvenir']}, a detail of its material or origin. DON'T describe the three pictures. The reader sees these separately. {LINE}",
            "other": f"{lead} reacts to your guess of {t['other']}, giving an indirect hint toward {t['true']}. {VOICE}",
            "last": f"{lead} reacts to your guess of {t['last']}, with a little of their personal history. {VOICE}",
            "reply": f"Right! You ask about {t['true']}. {lead} tells a vivid personal anecdote explaining that picture. Write their own words, 35-45 words. Do not speak for YOU.",
            "offer": f"{lead} holds out a {o['token']}. You haven't taken it yet. Include the exact noun. {LINE}",
            "present": f"Physical description of this {o['token']} including that visible sign, no explanation or location. {LINE}",
            "wonder": f"You ask about {o['secret']}. Give {lead}'s answer without spoiling the surprise. Be as funny or grave as the setting warrants. {VOICE}",
            "trust": f"You confide a private fear about {o['secret']} in {lead}. What do YOU say? {VOICE}",
            "confide": f"{lead} responds to that fear with a private phrase of their own for just the two of you. No other objects. {VOICE}",
            "later": f"If you return a minute later, what {lead} is doing, still here. {LINE}",
        },
    )
    texts.update(scene)
    fair_clue(writer, o, texts)
    for name in (
        "reply",
        "confide",
        "other",
        "last",
        "clue",
        "wonder",
    ):
        texts[name] = says(lead, texts[name])
    texts["confide"] = f"You say, {line(texts['trust'])}\n{texts['confide']}"
    return texts


def reveal(writer, a, o, one, two):
    p, friend = o["places"], a["friend"]
    story = {
        k: a[k]
        for k in (
            "brief",
            "direction",
            "you",
            "lead",
            "friend",
            "friendRole",
            "turn",
            "sign",
            "sequence",
            "reason",
            "testReason",
        )
    }
    story.update(message=one["letter"], object=two["present"], local_custom=a["custom"])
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
You go to {p["stage"]} and use the {a["device"]}. {a["sequence"]} You have no tools. The result tells you how to get to {p["trial"]}. In that separate location you solve the {o["test"]}. {function} The engine supplies ALL numbers, instructions and symbols. Reveal a direct sight line or an actual scene. No secret compartments, keys or other puzzles. Then you are free to go to {p["finale"]} to read the {o["decision"]}. You have not seen it yet. No one else is here.""",
        {
            "stage": f"Describe the {a['device']}. Where are the {o['proof']}, {o['instrument']} and {o['signal']}? All three nouns. No actions.",
            "instrument": f"What the {o['instrument']} looks like and why it's there. {LINE}",
            "signal": f"Examine the {o['signal']}. Why must you {o['firstVerb']} the {o['instrument']} first? {LINE}",
            "first": f"You {o['firstVerb']} the {o['instrument']}. Immediate sensory result, one sentence. 13 words.",
            "second": f"You {o['secondVerb']} the {o['signal']}. Show the result and explain in plain words why it sends you to {p['trial']}. Follow the planned reason and testReason. 25 words.",
            "after": f"The changed scene here after your success. {LINE}",
            "link": f"Why would the {o['token']} fit a puzzle on the {o['test']} here? A plausible shared tradition, game or real-world system from THIS setting. Explain the link in one short, playful sentence. No numbers, symbols, instructions or actions.",
            "instruction": f"What the {o['test']} looks like. No actions, solutions, symbols, numbers, commands or other objects. 12 words.",
            "solved": f"The {o['test']} gives way. You now have a clear path to {p['finale']}. No new items. 12 words.",
        },
    )
    texts["proof"] = DEVICES[a["device"]][-1].partition(".")[0] + "."
    return texts


def endings(writer, a, o, private, turn, encounter):
    date = a["focus"] == "first date"
    stakes = STAKES.get(a["focus"])

    def choice(key):
        d = a[key]
        intent = stakes[FINALS.index(key)] if stakes else d["price"]
        action = "Perform the chosen action itself, not a symbolic gesture with the document."
        consequence = "Show how the action brings about the stated gain and cost."
        if date:
            if key == "second":
                action = "Ask for a kiss, hear an enthusiastic yes, then kiss. Show that order explicitly."
            consequence = {
                "first": "Agree on one specific, practical plan for the next date that fits the news.",
                "second": "The kiss was mutual. Share a small joke afterwards. Leave tomorrow open.",
                "third": "Acknowledge the boundary kindly and suggest a friendly way to keep in touch.",
            }[key] + " Show the immediate response. No gifts, vows, new props or changes of career."
        return {
            "title": "Short poetic title. Up to four words.",
            "action": f"{intent} You choose to {d['command']}. Begin with You. {action} One short line.",
            "epilogue": f"Consequence: {intent} {consequence} No summary or predictions. 40 to 65 words. End on a concrete image.",
            "callback": f"Required variant line for the private moment. A few personal words from {a['lead']} calling that phrase back in this new context. Spoken words only. 12-18 words.",
        }

    dilemma = (
        f"A short first-person message from {a['lead']} to you. Recall the shared joke and ask one open question about us. No options, demands or countdown. 20 words."
        if date
        else f"Exact words on the {o['decision']}. Show the stakes without listing choices or inventing deadlines. 20 words."
    )
    arrival = (
        f"{a['lead']} is waiting here and hands you the {o['decision']}. Name both. {LINE}"
        if date
        else f"Introduce the {o['decision']} by name. Suggest its importance. {LINE}"
    )
    family = (
        "If the family is away they stay away. A call means an actual phone call. "
        if a["focus"] == "reunion"
        else ""
    )
    text = writer.write(
        "endings",
        {
            **{
                k: a[k]
                for k in (
                    "brief",
                    "direction",
                    "lead",
                    "leadRole",
                    "you",
                    "world",
                    "custom",
                    "promise",
                    "friend",
                    *FINALS,
                )
            },
            "privateMoment": private,
            "whatYouLearned": turn,
            "encounter": encounter,
        },
        STYLE
        + family
        + f"""Give this adventure three equally compelling endings. You already met {a["lead"]} and talked face to face at {o["places"]["meeting"]}. No more entrances or actions involving door locks. You are now at {o["places"]["finale"]}. You must read the {o["decision"]} to make a decision. Quote what it says. Let the news give a new meaning to the encounter. Write something the characters would actually read, even if it's just one line. For modern stories a final message from {a["lead"]} in their actual voice is best. No formal contracts or officials. The engine lists the options separately. Then write THREE ALTERNATIVE FUTURES, each picking up from the SAME moment. Deliver exactly what the chosen command promises. No extra penalties. Show what happened to the people we care about. Unsentimental, specific, human. No preaching or summaries of the moral. Use second person present, even in a flash forward. Each callback must be DIFFERENT, a specific answer to what you've chosen, in the moment of choosing. Only the callback may refer to the private moment. Make the three closing images visually distinct. Stay faithful to the brief. No new names or characters. Finish on an image that calls back to the encounter. Capture the joy, relief or humour of getting the thing you wanted. Avoid years of solitude, watching a screen go dark, permanent exile, or melodramatic suffering. These are three VALID choices.
Keep it intimate. Avoid all summaries. Close on an action we can see. Stay in the time and place of the brief.""",
        {
            "arrival": arrival,
            "dilemma": dilemma,
            **{name: choice(name) for name in FINALS},
        },
        temperature=0.82,
    )
    if date:
        text["dilemma"] = line(text["dilemma"])
    for k in FINALS:
        text[k]["callback"] = says(a["lead"], text[k]["callback"])
    return text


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
    report(stage="Connecting the clues", progress=39)
    disk["three"] = reveal(writer, a, o, disk["one"], disk["two"])
    report(stage="Checking the story", progress=44)
    revelation(writer, disk)
    if a["focus"] in SCENE_CHOICES:
        choices(writer, a, o, scenes=disk)
    report(stage="Writing three endings", progress=51)
    disk["endings"] = endings(
        writer,
        a,
        o,
        disk["two"]["confide"],
        disk["three"]["show"] + " " + disk["three"]["ask"],
        disk["two"]["exchange"],
    )
    report(stage="Editing the dialogue", progress=55)
    tighten(writer, disk)
    rehearse(writer, disk)
    label_choices(writer, disk)
    report(stage="Scouting nine locations", progress=57)

    # Keep the story preview consistent with the final opening. A surprise
    # visitor gets a separate check for premature identification.
    def preview():
        empty_hands(writer, disk)
        disk["one"]["opening"] = introduce(writer, a, "you", disk["one"]["opening"])
        report(
            preview={"place": o["places"]["arrival"], "line": disk["one"]["opening"]}
        )

    if not surprise_visitor(a):
        preview()
    paint_list(writer, disk)
    report(stage="Writing a private memory", progress=59)
    personal(writer, disk)
    report(stage="Checking the cast and props", progress=61)
    stage_business(writer, disk)
    discovery(writer, disk)
    if surprise_visitor(a):
        visitor(writer, disk)
        preview()
    disk["one"]["ally"] = introduce(writer, a, "friend", disk["one"]["ally"])
    disk["two"]["entrance"] = introduce(writer, a, "lead", disk["two"]["entrance"])
    guard_gate(a, o, disk["one"])
    if a["focus"] == "first date":
        icebreaker(writer, disk)
        align_date_dialogue(writer, disk)
        edit_date_outcomes(writer, disk)
    return disk
