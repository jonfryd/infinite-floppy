"""A writing pass per dramatic beat. Fix speaker attribution in the compiler."""

from .continuity import STAKES
from .editing import polish, fair_clue, says, line
from .outline import FINALS, PHYSICAL
from .stories import plan_disk
from .visuals import paint_list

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
        f"How can you make the device requested in this brief? Explain that the {o['item']} will work when attached to the {keeper}. 16 words."
        if a["entry"] == "build"
        else f"What exactly is wrong with the {keeper}? Why would the {o['item']} help? Explicitly name the {o['item']}. 20 words."
    )
    context = {
        k: a[k]
        for k in (
            "brief",
            "world",
            "you",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "spark",
            "task",
            "direction",
            "opening",
        )
    }
    text = writer.write(
        "opening",
        context,
        STYLE
        + f"""Four separate scenes. You are alone at {p["arrival"]}. You came to meet {lead}. You see a {o["letter"]}, a private communication that mentions {o["secret"]}. Do not reveal the twist. You can freely visit {p["square"]} where {friend} waits, {p["supply"]} where you find the {o["item"]}, and {p["gate"]} in ANY order. The story is just beginning. Nobody except {friend} is at {p["square"]}. At {p["gate"]} the only obstacle is {keeper}. Your action here is to {a["entry"]} using the {o["item"]}. No other objects to obtain.""",
        {
            "opening": f"Adapt the opening. {lead} is absent, YOU are here alone. Why are you here? A sensory detail and an immediate problem. No names or spoilers. 24 words.",
            "letter": f"The exact message you read, in the writer's voice including a signature and a private reference to {o['secret']}. Short and intriguing. No narration. 25 words.",
            "ally": f"Introduce {friend} by name AND role, doing something distinctive. {LINE}",
            "talk": f"{friend}'s greeting must work before OR after you meet {lead}. A striking observation about {lead} that hints at the story. No directions or instructions. {VOICE}",
            "ask": f"{friend}'s possibly mistaken opinion when you ask about {o['secret']}. {VOICE}",
            "friendMemory": f"{friend} recalls a specific occasion with {lead} when you ask about them. {VOICE}",
            "find": f"Locate the {o['item']} here. Use that exact noun. You can take it freely. {LINE}",
            "item": f"Examining the {o['item']} up close hints at its use. {LINE}",
            "take": f"You pick up the {o['item']}. Only this item, no other discoveries. {LINE}",
            "gate": f"Name {keeper} and the obstacle here, blocking access to {p['meeting']}. No solution yet. {LINE}",
            "request": (
                f"{keeper} explains exactly why you must {a['entry']} them the {o['item']}. {VOICE}"
                if living
                else problem
            ),
            "opened": f"You {a['entry']} using the {o['item']}. Show how that earns access. No change of location. Max 25 words.",
            "after": f"The changed scene here after the problem is solved. {LINE}",
        },
    )
    text["letter"] = line(text["letter"])
    # Establish the role and motive while the people are still apart.
    if a["focus"] == "first date" and "first date" not in text["opening"].lower():
        text["opening"] = f"Your first date with {lead}. " + text["opening"]
    if (
        "christmas eve" in a["brief"].lower()
        and "christmas" not in text["opening"].lower()
    ):
        text["opening"] = "Christmas Eve. " + text["opening"]
    for k in ("talk", "ask", "friendMemory"):
        text[k] = says(friend, text[k])
    if living:
        text["request"] = says(keeper, text["request"])
    return text


def relationship(writer, a, o, act1):
    p, t = o["places"], o["topics"]
    lead, friend = a["lead"], a["friend"]
    meeting = {
        "join": f"{lead} invites you to join in an activity. You join in.",
        "investigate": f"{lead} asks if you saw the {o['letter']}. You ask about {o['secret']}.",
        "witness": f"{lead} wants a willing ear. You listen to the story.",
        "challenge": f"{lead} makes a provocative claim. You challenge it directly.",
    }[a["meeting"]]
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
    story["earlierMessage"] = act1["letter"]
    texts = writer.write(
        "dialogue",
        story,
        STYLE
        + f"""The most memorable scene in this story. Use the best details and dialogue from the original scene. Keep the promise of the brief. You are alone with {lead} at {p["meeting"]}. {friend} is elsewhere, out of earshot. Write a whole scene with real chemistry. Nobody moves to another location in this scene. {meeting}
A {o["souvenir"]} elsewhere at {p["memory"]} shows {", ".join(t.values())}. {lead} should suggest you go look at it. They remember the picture of the {t["true"]}. Give a precise fair clue to that one without naming it. When you ask about it, they give you a {o["token"]} to show to {friend}. No other quest items. Keep the later revelation for the next scene. Each field is printed in response to a different action, sometimes in different orders.""",
        {
            "entrance": f"Introduce {lead} by name, exactly what they're wearing and doing, and who they are to YOU. {LINE}",
            "invitation": f"{lead}'s first words to you. {meeting} {VOICE}",
            "activity": "Show what you do together, right here. A specific physical activity, a gesture and an unexpected personal detail from the brief. No dialogue, no new items. Max 30 words.",
            "quip": "Your own short reply, something surprising and very human under these circumstances. Spoken words only, at most 12 words.",
            "answer": f"{lead}'s immediate reply to that. {VOICE}",
            "clue": f"{lead} asks you to look at the {o['souvenir']} at {p['memory']}, and describes a unique feature of {t['true']} that neither of the others has. Don't use that word. {VOICE}",
            "souvenir": f"Where the {o['souvenir']} sits at {p['memory']}, far from {lead}. {LINE}",
            "details": f"On closer inspection of the {o['souvenir']}, a detail of its material or origin. DON'T describe the three pictures. The reader sees these separately. {LINE}",
            "other": f"{lead} reacts to your guess of {t['other']}, giving an indirect hint toward {t['true']}. {VOICE}",
            "last": f"{lead} reacts to your guess of {t['last']}, with a little of their personal history. {VOICE}",
            "reply": f"Right! You ask about {t['true']}. {lead} tells a vivid personal anecdote explaining that picture. Write their own words, 35-45 words. Do not speak for YOU.",
            "offer": f"{lead} holds out a {o['token']}. You haven't taken it yet. Include the exact noun. {LINE}",
            "present": f"Physical description of this {o['token']} including that visible sign, no explanation or location. {LINE}",
            "carry": f"After you take it, {lead} asks you to SHOW it to {friend}, who is waiting at {p['square']}. {VOICE}",
            "wonder": f"You ask about {o['secret']}. Give {lead}'s answer without spoiling the surprise. Be as funny or grave as the setting warrants. {VOICE}",
            "trust": f"You confide a private fear about {o['secret']} in {lead}. What do YOU say? {VOICE}",
            "confide": f"{lead} responds to that fear with a private phrase of their own for just the two of you. No other objects. {VOICE}",
            "later": f"If you return a minute later, what {lead} is doing, still here. {LINE}",
        },
    )
    fair_clue(writer, a, o, texts)
    for name in (
        "invitation",
        "reply",
        "confide",
        "carry",
        "other",
        "last",
        "clue",
        "wonder",
    ):
        texts[name] = says(lead, texts[name])
    texts["confide"] = f"You say, {line(texts['trust'])}\n{texts['confide']}"
    texts["exchange"] = (
        f"{texts['activity']}\nYou say, {line(texts['quip'])} {says(lead, texts['answer'])}"
    )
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
            "reason",
            "sequence",
            "testReason",
        )
    }
    story.update(message=one["letter"], object=two["present"])
    function = {
        "symbols": "You must identify the last emblem to pick the right route out of three.",
        "clock": "The clock controls a timer. You must correct the clock to proceed.",
        "combination": "A three digit code opens a lock.",
    }[a["trial"]]
    texts = writer.write(
        "revelation",
        story,
        STYLE
        + f"""You just saw {a["lead"]}. Now you show {friend} the {o["token"]}. It belongs to {a["lead"]}. After this conversation you travel alone. Nobody accompanies you.
You go to {p["stage"]} and use the {a["device"]}. {a["sequence"]} You have no tools. The result tells you how to get to {p["trial"]}. In that separate location you solve the {o["test"]}. {function} The engine supplies ALL numbers, instructions and symbols. Then you are free to go to {p["finale"]} to read the {o["decision"]}. You have not seen it yet. No one else is here.""",
        {
            "show": f"Big reveal! {friend} tells you what they recognize about the {o['token']}, what you misunderstood about the {o['letter']} and why it matters. Direct speech, 45-60 words.",
            "order": f"{friend} suggests YOU, alone, should try the {a['device']} at {p['stage']} and why it matters. {VOICE}",
            "stage": f"Describe the {a['device']}. Where are the {o['proof']}, {o['instrument']} and {o['signal']}? All three nouns. No actions.",
            "proof": f"A physical detail on the {o['proof']} explaining why the order matters. {LINE}",
            "instrument": f"What the {o['instrument']} looks like and why it's there. {LINE}",
            "signal": f"Examine the {o['signal']}. Why can't you start there? {LINE}",
            "first": f"You {o['firstVerb']} the {o['instrument']}. Immediate sensory result, one sentence. 13 words.",
            "second": f"You {o['secondVerb']} the {o['signal']}. This tells you why you need to go to {p['trial']}. 25 words.",
            "after": f"The changed scene here after your success. {LINE}",
            "instruction": f"A tactile detail when examining the {o['test']}. No symbols, numbers, commands or other objects. 12 words.",
            "solved": f"The {o['test']} gives way. You now have a clear path to {p['finale']}. No new items. 12 words.",
        },
    )
    texts["show"] = says(friend, texts["show"])
    texts["order"] = line(texts["order"])
    return texts


def endings(writer, a, o, private, turn, encounter):
    def choice(key):
        d = a[key]
        intent = STAKES.get(a["focus"], [a[n]["price"] for n in FINALS])[
            FINALS.index(key)
        ]
        return {
            "title": "Short poetic title. Up to four words.",
            "action": f"{intent} You choose to {d['command']}. Show what you actually do, in one vivid sentence. Keep agency with YOU.",
            "epilogue": f"Consequence: {d['price']} Jump to a scene that makes both the gain and the cost real. Let something good happen in this ending. Include a line of conversation. 40 to 65 words. End on a concrete image.",
            "callback": f"Required variant line for the private moment. A few personal words from {a['lead']} calling that phrase back in this new context. Spoken words only. 12-18 words.",
        }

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
                    "friend",
                    *FINALS,
                )
            },
            "privateMoment": private,
            "whatYouLearned": turn,
            "encounter": encounter,
        },
        STYLE
        + f"""Give this adventure three equally compelling endings. You are at {o["places"]["finale"]}. You must read the {o["decision"]} to make a decision. Quote what it says. The deadline must be apparent. The engine lists all three commands and prices. Then write THREE ALTERNATIVE FUTURES, each picking up from the SAME moment. Be faithful to each choice's gain and sacrifice. Show what happened to the people we care about. Unsentimental, specific, human. No preaching or summaries of the moral. Use second person present, even in a flash forward. Only the required callback field may refer to the private moment. Make the three closing images visually distinct. Stay faithful to the brief. No new names or characters. Finish on an image that calls back to the encounter. Capture the joy, relief or humour of getting the thing you wanted, as well as the price. Avoid years of solitude, watching a screen go dark, permanent exile, or melodramatic suffering. These are three VALID choices.
For example: 'Three weeks later you see the same cab parked outside the hospital. The driver has written a sign and taped it to the back seat. "No more babies in here." You show him the photograph anyway.' Invent your own. Keep it intimate.""",
        {
            "arrival": f"Introduce the {o['decision']} by name. Suggest its importance. {LINE}",
            "dilemma": f"What does the {o['decision']} say, word for word? Include a detail about the deadline which leaves you with a decision to make. Keep these words in-world, no options. 28 words.",
            **{name: choice(name) for name in FINALS},
        },
        temperature=0.82,
    )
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
    polish(writer, disk)
    report(stage="Writing three endings", progress=51)
    disk["endings"] = endings(
        writer,
        a,
        o,
        disk["two"]["confide"],
        disk["three"]["show"],
        disk["two"]["exchange"],
    )
    report(stage="Scouting nine locations", progress=58)
    paint_list(writer, disk)
    return disk
