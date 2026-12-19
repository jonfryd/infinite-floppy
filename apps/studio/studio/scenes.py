"""Write the on-screen story and scene descriptions in continuity order."""

from .stories import FINALS, ROOMS, VISUAL, plan_disk

BEAT = "One scene in 24 to 40 words. Direct speech and a physical action."
LINE = "One sharp sentence, max 15 words."


def first_act(writer, context):
    a, o = context["plan"], context["props"]
    p = o["places"]
    keeper = o["keeper"]
    gate = (
        f"At {p['gate']} describe the fault in the {keeper}. Your {o['item']} will fix it."
        if a["entry"] == "repair"
        else f"At {p['gate']} an attendant called {keeper} insists you {a['entry']} them the {o['item']}."
    )
    return writer.write(
        "opening",
        context,
        f"""Write the actual first scenes. This is the player's first minute. Make the situation, period, goal and who you are immediately clear. Give the reader an irresistible reason to meet {a["lead"]} and care. Don't reveal the twist yet. Be faithful to the brief. Place characters only where specified. Use the exact prop names naturally. No characters speak until addressed. No commands or directions in the prose.
At {p["arrival"]} you arrive alone to find a {o["letter"]} you can read. No items in your pockets. You may then visit any of {p["square"]} where your ally {a["friend"]} waits, {p["supply"]} where you find the {o["item"]}, and {p["gate"]} in any order. {gate}
The following are event responses to be printed verbatim in different scenes. No labels. Address YOU. Connect observations to someone, a memory or a custom. Show why the objects matter.""",
        {
            "opening": f"Opening hook in three short sentences. What's happening to you? Mention {a['lead']} and the {o['letter']}. Max 40 words.",
            "letter": f"Give the text you read on this {o['letter']}, its author, and a private reference to {o['secret']}. It will mean something different later. {BEAT}",
            "ally": f"Introduce {a['friend']} at {p['square']} doing something characteristic, no dialogue. {LINE}",
            "talk": f"When you talk to {a['friend']}, they ask you to bring back evidence from {a['lead']}. Hint at the first task. {BEAT}",
            "ask": f"{a['friend']}'s theory when you ask about {o['secret']}. Specific, plausible and wrong. {BEAT}",
            "find": f"One short sentence locating the exact {o['item']} here. You can pick it up freely.",
            "item": f"When you examine the {o['item']}, a telling physical detail suggests how it can help. {LINE}",
            "take": f"You pick up the {o['item']}. A small surprise. {LINE}",
            "gate": f"Introduce {keeper} and the obstacle here. No solution yet. {LINE}",
            "request": f"After you {'examine' if a['entry'] == 'repair' else 'speak to'} {keeper}, explain exactly why the {o['item']} would help. {BEAT}",
            "opened": f"You {a['entry']} using the {o['item']}. The way to {p['meeting']} opens. Give the moment character. {BEAT}",
            "after": f"The scene at {p['gate']} after you solve the problem, on returning. {LINE}",
        },
    )


def relationship(writer, context, act1):
    a, o = context["plan"], context["props"]
    p, topic = o["places"], o["topics"]
    lead, ally = a["lead"], a["friend"]
    return writer.write(
        "dialogue",
        {**context, "previous": act1},
        f"""Write the heart of this story, the scene with {lead}. Don't race past it. Two adults making a connection, in the requested genre. Give {lead} a distinct voice and let them want something. Bring the brief's main activity to life, including a funny or awkward moment if appropriate. Use direct dialogue with speaker attribution, concision, actions and subtext. All these segments will print verbatim in separate turns.
At {p["meeting"]} you speak to {lead}. Nearby, at {p["memory"]}, is the {o["souvenir"]} showing {", ".join(topic.values())}. You can examine it before or after speaking. They will talk more when asked about the right image. {lead} needs to give a precise, fair and memorable indirect clue to {topic["true"]}. Use a physical or sensory attribute exclusive to it. Do not name the answer. Right answer gives access to the {o["token"]} to take back to {ally}. Wrong answers invite another try without penalty. No character moves. No commands. Do not reveal the final twist yet.""",
        {
            "entrance": f"{lead} is here. Introduce their current activity vividly with name and clothing. {LINE}",
            "dialogue": f"A real exchange, three lines over 55 words, between you and {lead}. Act out the most memorable scene from the brief here. End with an unresolved question.",
            "clue": f"{lead} refers to the {o['souvenir']} by name and tells you which picture matters most to them using a clue unique to {topic['true']}. Do not say the answer. {BEAT}",
            "souvenir": f"One short sentence locating the {o['souvenir']}.",
            "details": "When you examine this souvenir, its history falls into place. A striking new detail. The three picture names will be printed separately. Max 25 words.",
            "other": f"{lead} responds to the wrong guess {topic['other']}, giving a new hint. {LINE}",
            "last": f"{lead} responds to the wrong guess {topic['last']}, with a little of their personal history. {LINE}",
            "reply": f"Right. You ask about {topic['true']}. {lead} tells you why it matters. Make this a scene the reader will remember, in their own voice. They offer you the {o['token']} for {ally}. About 55 words.",
            "present": f"Describe the {o['token']} and its provenance in one sentence, no location.",
            "carry": f"When you take the {o['token']}, {lead} asks you to show it to {ally}. {LINE}",
            "confide": f"Independently, if you tell {lead} about the opening {o['secret']}, you share a private moment with them. A specific gesture to return to in the endings. {BEAT}",
            "later": f"On a later visit to {lead}, after accepting the token. No change of location. {LINE}",
        },
    )


def reveal(writer, context, one, two):
    a, o = context["plan"], context["props"]
    p, ally = o["places"], a["friend"]
    start = f"{o['firstVerb']} the {o['instrument']}"
    next_action = f"{o['secondVerb']} the {o['signal']}"
    return writer.write(
        "revelation",
        {**context, "openingMessage": one["letter"], "recentEvents": two},
        f"""Complete the last two challenges of this story. Respond to the player's actions in the second person. Bring back specific details from the opening. The connection must be crystal clear. The reader needs to feel why the revelation matters to the people in this story.
At {p["square"]}, {ally} finally understands what happened when you show them the {o["token"]}. You keep it. At {p["stage"]} you can examine a {o["proof"]} either before or after this conversation. To reach {p["trial"]} you must {start} and then {next_action}. Both props are already there. Don't invent more tasks, commands, objects to collect or directions. At {p["trial"]} comes the final small {a["trial"]} problem. The engine supplies ALL numbers, instructions and symbols so don't volunteer any. The only other person here is {ally} who stays at {p["square"]}. Each field will be shown separately.""",
        {
            "show": f"The big reveal. {ally} sees the {o['token']} and reinterprets the {o['letter']}. Explain precisely why you were wrong and what hangs in the balance. Use dialogue. About 60 words.",
            "order": f"{ally} tells you why you must {start} before you {next_action}. Make this a memorable rule of thumb or saying. Work in both verbs. {BEAT}",
            "stage": f"Ground the {o['proof']}, {o['instrument']} and {o['signal']} in a single short sentence at their shared location. Include each exact name.",
            "proof": f"Examining the {o['proof']} gives you a piece of concrete physical evidence. Suggest what the two controls do. {BEAT}",
            "instrument": f"What the {o['instrument']} does when you {o['firstVerb']} it. Description only. {LINE}",
            "signal": f"Examine the {o['signal']}. Why can't you start there? {LINE}",
            "first": f"You {start}. Describe the immediate effect only. {LINE}",
            "second": f"Then you {next_action}. A slight setback then a breakthrough that opens the way to {p['trial']}. {BEAT}",
            "after": f"The changed scene at {p['stage']} after your success. {LINE}",
            "trial": f"Introduce the {o['test']} here and explain why it matters, one short sentence.",
            "instruction": f"Examining the {o['test']} reveals how it works. Brief context only, no instructions, symbols or numbers. {LINE}",
            "solved": f"You solve the {o['test']} and may now proceed to {p['finale']}. Give a dramatic payoff. {BEAT}",
        },
    )


def endings(writer, context, private, turn):
    a, o = context["plan"], context["props"]

    def choice(key):
        d = a[key]
        return {
            "title": "Short poetic title. Up to four words.",
            "action": f"You choose to {d['command']}. Show what you actually do, in one vivid sentence.",
            "epilogue": f"Consequence: {d['price']} Give a very specific, moving scene that makes this cost real. Write 55 to 80 words. End on a concrete image.",
            "callback": f"Extra line if you shared that private moment. A few personal words from {a['lead']} specific to this ending. {LINE}",
            "visual": VISUAL,
        }

    return writer.write(
        "endings",
        {**context, "privateMoment": private, "whatYouLearned": turn},
        f"""Give this adventure three equally compelling endings. The place is {o["places"]["finale"]}. You must read the {o["decision"]} to make a decision. Explain clearly why only one course is possible before anything is irrevocable. The engine lists all three commands and prices. Then write THREE ALTERNATIVE FUTURES, each picking up from the SAME moment. Be faithful to each choice's gain and sacrifice. Show what happened to the people we care about. Unsentimental, specific, human. No preaching or summaries of the moral. Use second person present, even in a flash forward. Only the optional callback may refer to the private moment. Make the three closing images visually distinct. No directions or player instructions.""",
        {
            "arrival": f"Introduce the {o['decision']} by name and the sense of an impending decision. {LINE}",
            "dilemma": f"Reading the {o['decision']}, you understand the stakes and why you cannot do all three things. Don't list the options. {BEAT}",
            **{name: choice(name) for name in FINALS},
        },
    )


def rooms(writer, context):
    a, o = context["plan"], context["props"]
    return writer.write(
        "locations",
        context,
        """Design a vivid illustrated location for each place. The nine spaces must be visually different while belonging to one walkable world. Give each a memorable silhouette and a small extra piece of permanent, local scenery for a curious player to examine. Avoid naming any story prop or person in the scenery prose, those will be printed separately. Use the EXACT setting, period, lighting and weather. Spaces should work even when revisited later. No actions, tasks, compass directions or doors to other locations. For visuals, if a named character is present describe their clothing and appearance. Every field is separate. Use sensory details in compact, direct prose, no ornate metaphors, no 'air smells of'.""",
        {
            key: {
                "feature": f"Name one extra physical feature of {o['places'][key]} in 1 or 2 words. Avoid story props.",
                "texture": "Set the scene in a fresh sentence including this feature by name. 10-17 words.",
                "detail": "On closer inspection of the feature, a detail humanizes the place or hints at its history. 15-24 words.",
                "visual": VISUAL
                + (" Include " + a["leadRole"] if key == "meeting" else ""),
            }
            for key in ROOMS
        },
        tokens=2600,
    )


def write_disk(writer, brief, seed):
    disk = plan_disk(writer, brief, seed)
    return write_scenes(writer, disk)


def write_scenes(writer, disk):
    report = writer.report
    context = {k: disk[k] for k in ("plan", "props")}
    report(stage="Writing the opening", progress=22)
    disk["one"] = first_act(writer, context)
    report(stage="Writing conversations", progress=30)
    disk["two"] = relationship(writer, context, disk["one"])
    report(stage="Connecting the clues", progress=39)
    disk["three"] = reveal(writer, context, disk["one"], disk["two"])
    report(stage="Writing three endings", progress=48)
    disk["endings"] = endings(
        writer, context, disk["two"]["confide"], disk["three"]["show"]
    )
    report(stage="Scouting nine locations", progress=58)
    disk["rooms"] = rooms(writer, context)
    return disk
