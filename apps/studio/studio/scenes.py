"""A writing pass per dramatic beat. Fix speaker attribution in the compiler."""

from .editing import polish, fair_clue, says, line
from .outline import FINALS
from .stories import plan_disk
from .visuals import paint_list

VOICE = "Spoken words only. No narration, quotes or speaker label. 15 to 25 words."
LINE = "Short sentence. 8 to 16 words."
STYLE = (
    "Write the actual lines the reader will see, in the second person present. The voice should fit the genre. "
    "Give the people distinct turns of phrase, with private jokes, interruptions or unexpected tenderness. "
    "Use ordinary contractions in modern settings. Give us new information with each reply. Keep it brief. "
    "When asked for spoken words give ONLY what a person would say out loud, no quotes or labels. "
    "Be specific. 'Your tea has frozen to the saucer' instead of 'You feel cold'. No generalities about "
    "truth, fate, memories, hope, a heavy silence, destiny or the weight of decisions. "
    "No other characters, instructions or compass directions. No actions out of order.\n"
)


def first_act(writer, a, o):
    p = o["places"]
    keeper, friend, lead = o["keeper"], a["friend"], a["lead"]
    living = a["entry"] != "repair"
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
        )
    }
    text = writer.write(
        "opening",
        context,
        STYLE
        + f"""Four separate scenes. You are alone at {p["arrival"]}. You came to meet {lead}. You see a {o["letter"]}, a private communication that mentions {o["secret"]}. Do not reveal the twist. You can freely visit {p["square"]} where {friend} waits, {p["supply"]} where you find the {o["item"]}, and {p["gate"]} in ANY order. The story is just beginning. Nobody except {friend} is at {p["square"]}. At {p["gate"]} the only obstacle is {keeper}. Your action here is to {a["entry"]} using the {o["item"]}. No other objects to obtain.""",
        {
            "opening": f"Strong opening. Immediately tell us who you are, where and when, why you're here, and what's at stake. Mention {lead} by name and the {o['letter']}. Max 40 words.",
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
                else f"What exactly is wrong with the {keeper}? Why would the {o['item']} help? Explicitly name the {o['item']}. 20 words."
            ),
            "opened": f"You {a['entry']} using the {o['item']}. Show how that earns access. No change of location. Max 25 words.",
            "after": f"The changed scene here after the problem is solved. {LINE}",
        },
    )
    text["letter"] = line(text["letter"])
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
            "activity",
            "memory",
        )
    }
    story["earlierMessage"] = act1["letter"]
    texts = writer.write(
        "dialogue",
        story,
        STYLE
        + f"""The most memorable scene in this story. Keep the promise of the brief. You are alone with {lead} at {p["meeting"]}. {friend} is elsewhere, out of earshot. Write a whole scene with real chemistry. Nobody moves to another location in this scene. {meeting}
A {o["souvenir"]} elsewhere at {p["memory"]} shows {", ".join(t.values())}. {lead} should suggest you go look at it. They remember the picture of the {t["true"]}. Give a precise fair clue to that one without naming it. When you ask about it, they give you a {o["token"]} to show to {friend}. No other quest items. Keep the later revelation for the next scene. Each field is printed in response to a different action, sometimes in different orders.""",
        {
            "entrance": f"Introduce {lead} by name, exactly what they're wearing and doing, and who they are to YOU. {LINE}",
            "invitation": f"{lead}'s first words to you. {meeting} {VOICE}",
            "activity": "Show what you do together, right here. A specific physical activity and an unexpected personal detail, fitting the brief. No dialogue, no new items. Max 30 words.",
            "quip": "Your own short reply, something surprising and very human under these circumstances. Spoken words only, at most 12 words.",
            "answer": f"{lead}'s immediate reply to that. {VOICE}",
            "clue": f"{lead} asks you to look at the {o['souvenir']} at {p['memory']}, and describes a unique feature of {t['true']} that neither of the others has. Don't use that word. {VOICE}",
            "souvenir": f"Where the {o['souvenir']} sits at {p['memory']}, far from {lead}. {LINE}",
            "details": f"On closer inspection of the {o['souvenir']}, a detail of its material or origin. DON'T describe the three pictures. The reader sees these separately. {LINE}",
            "other": f"{lead} reacts to your guess of {t['other']}, giving an indirect hint toward {t['true']}. {VOICE}",
            "last": f"{lead} reacts to your guess of {t['last']}, with a little of their personal history. {VOICE}",
            "reply": f"Right! You ask about {t['true']}. {lead} tells a vivid personal anecdote explaining that picture. Write their own words, 35-45 words. Do not speak for YOU.",
            "offer": f"{lead} holds out a {o['token']}. You haven't taken it yet. Include the exact noun. {LINE}",
            "present": f"Physical description of this {o['token']} with one meaningful mark on it, no location. {LINE}",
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
            "world",
            "you",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "turn",
            "reason",
            "sequence",
            "trial",
            "testReason",
        )
    }
    story["message"] = one["letter"]
    story["object"] = two["present"]
    texts = writer.write(
        "revelation",
        story,
        STYLE
        + f"""The last two challenges. At {p["square"]} you show {friend} the {o["token"]}. {friend} recognizes it and explains EXACTLY what happened. They never accompany you. They know the {a["device"]} well. {a["sequence"]}
In a DIFFERENT location at {p["stage"]} you are alone with the {a["device"]}. The {o["proof"]} here can be examined BEFORE or AFTER the conversation. These physical actions must make sense without any other props.
Next go alone to {p["trial"]}. Deal with the {o["test"]}. The engine supplies ALL numbers, instructions and symbols so do not volunteer any. The only speech in this act comes from {friend} in the first two fields. Everything else is your solitary observations. Do not mention anyone else or say that you've moved on.""",
        {
            "show": f"Big reveal! {friend} tells you what they recognize about the {o['token']}, what you misunderstood about the {o['letter']} and why it matters. Direct speech, 45-60 words.",
            "order": f"{friend} tells you why you need the {a['device']}. Why this order exactly? Include the two exact action verbs. {VOICE}",
            "stage": f"At {p['stage']}, ground the {o['proof']}, {o['instrument']} and {o['signal']} in one sentence at the {a['device']}. Include all three nouns.",
            "proof": f"How the {o['proof']} shows you to {o['firstVerb']} before you {o['secondVerb']}. A practical rule. {LINE}",
            "instrument": f"What the {o['instrument']} looks like and why it's there. {LINE}",
            "signal": f"Examine the {o['signal']}. Why can't you start there? {LINE}",
            "first": f"You {o['firstVerb']} the {o['instrument']}. A tactile detail of the immediate result. {LINE}",
            "second": f"Then you {o['secondVerb']} the {o['signal']}. Show the specific result of using the {a['device']}, including why you need to go to {p['trial']}. 25 words.",
            "after": f"The changed scene at {p['stage']} after your success here. {LINE}",
            "trial": f"Name the {o['test']} here and explain what you need it for, one sentence.",
            "instruction": f"Examining the {o['test']} reveals how it works. Brief context, no instructions, symbols or numbers. {LINE}",
            "solved": f"You solve the {o['test']}. You now have a clear path to {p['finale']}. No new items, you have not seen the {o['decision']} yet. 15 words.",
        },
    )
    texts["show"] = says(friend, texts["show"])
    texts["order"] = line(texts["order"])
    return texts


def endings(writer, a, o, private, turn):
    def choice(key):
        d = a[key]
        return {
            "title": "Short poetic title. Up to four words.",
            "action": f"You choose to {d['command']}. Show what you actually do, in one vivid sentence. Keep agency with YOU.",
            "epilogue": f"Consequence: {d['price']} Give a very specific, moving scene that makes this cost real. Write 55 to 80 words. End on a concrete image.",
            "callback": f"Extra line if you shared that private moment. A few personal words from {a['lead']} calling that phrase back in this new context. Spoken words only. 12-18 words.",
        }

    text = writer.write(
        "endings",
        {**a, "privateMoment": private, "whatYouLearned": turn},
        STYLE
        + f"""Give this adventure three equally compelling endings. You are at {o["places"]["finale"]}. You must read the {o["decision"]} to make a decision. Explain clearly why only one course is possible before anything is irrevocable. The engine lists all three commands and prices. Then write THREE ALTERNATIVE FUTURES, each picking up from the SAME moment. Be faithful to each choice's gain and sacrifice. Show what happened to the people we care about. Unsentimental, specific, human. No preaching or summaries of the moral. Use second person present, even in a flash forward. Only the optional callback may refer to the private moment. Make the three closing images visually distinct. Stay faithful to the brief. No new names or characters.""",
        {
            "arrival": f"Introduce the {o['decision']} by name. Suggest its importance. {LINE}",
            "dilemma": f"Reading the {o['decision']}, you understand the stakes and why you cannot do all three things. Show what it actually says. Don't list the options. 40 words.",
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
        writer, a, o, disk["two"]["confide"], disk["three"]["show"]
    )
    report(stage="Scouting nine locations", progress=58)
    paint_list(writer, disk)
    return disk
