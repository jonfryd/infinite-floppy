"""Edit key lines in the order a player encounters them, before staging the art."""

import re
from random import Random


def spoken(words):
    # Some authors add a stage direction after a line of direct speech.
    text = words.strip()
    match = re.match(r'^"([^"]+)"', text)
    if match:
        text = match[1]
    return re.split(
        r"[, ]+\b(?:he|she|they) (?:whispers?|says?|asks?|mumbles?|adds?|replies|mutters?|laughs?|grins?)\b",
        text,
        flags=re.I,
    )[0].strip(" ,")


def line(words):
    words = words.strip(' "')
    if words and words[-1] not in ".!?…":
        words += "."
    return '"' + words + '"'


def says(person, words):
    text = re.sub(
        r"^" + re.escape(person) + r"(?: says| asks)?[:,] *", "", words, flags=re.I
    )
    return f"{person} says, {line(spoken(text))}"


def fair_clue(writer, o, dialogue):
    """Test a deduction without showing the author its original answer.

    If the picture would give itself away or the clue is too ambiguous, use
    a second, solvable clue based on physical marks beside the pictures.
    """
    topics = o["topics"]
    answer = topics["true"]
    pattern = re.compile(r"\b" + re.escape(answer) + r"(?:s|es)?\b", re.I)
    words = spoken(dialogue["clue"])
    rng = Random(writer.seed + 7)
    options = list(topics.values())
    rng.shuffle(options)
    clear = False
    if words and not pattern.search(words) and "ambiguous" not in options:
        verdict = writer.write(
            "solve_picture",
            {"words": words, "choices": options},
            "Which picture does the speaker mean? You only have the words and the three possible pictures. If more than one could fit, reply ambiguous. Never guess.",
            {"choice": tuple([*options, "ambiguous"])},
            temperature=0.15,
        )
        clear = verdict["choice"] == answer
    if clear:
        if o["souvenir"].lower() not in words.lower():
            words = f"Look at the {o['souvenir']}. " + words[0].upper() + words[1:]
        dialogue["clue"] = words
        return
    clue, mark, left, right = rng.choice(
        (
            (
                "I drew sunrise over the one I liked.",
                "a red half sun",
                "a full moon",
                "two stars",
            ),
            (
                "I nearly set fire to mine.",
                "a scorch mark",
                "a drop of ink",
                "a dotted line",
            ),
            (
                "I tried to hide mine with ink.",
                "a blue smear",
                "two cuts",
                "a scorch mark",
            ),
            (
                "I left a thumbprint in my favourite.",
                "tiny whorls",
                "a clean edge",
                "a little star",
            ),
            (
                "I drew the last sliver of moonlight beside mine.",
                "a silver crescent",
                "a red cross",
                "a star",
            ),
            (
                "I gave mine the same mark twice.",
                "twin dashes",
                "one dot",
                "three circles",
            ),
        )
    )
    dialogue["clue"] = f"Look at the {o['souvenir']} at {o['places']['memory']}. {clue}"
    dialogue["annotations"] = dict(true=mark, other=left, last=right)


def core(plan):
    return {
        k: plan[k]
        for k in (
            "brief",
            "world",
            "you",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "direction",
        )
    }


def prologue(writer, a, o):
    """The opening writer knows the situation but cannot see the proof or decision."""
    lead = a["lead"]
    scene = writer.write(
        "prologue",
        {k: a[k] for k in ("world", "occasion", "you", "opening")},
        f"""Write the FIRST three lines a player will read. One tiny scene. You are alone at {o["places"]["arrival"]}. Nothing has happened yet. We have no context beyond the title. Say who 'you' are, what you were expecting and what's happening instead. Name the occasion. Anchor the situation in a concrete, slightly odd detail. Use second person present and spare, natural English. End just as the problem arrives.
Examples of rhythm:
'Your own face looks back at you from the wanted poster. You got a better shave than that for your wedding.'
'You arrive twenty minutes early for a blind date. Both tables have a single red carnation.'
'The fort is yours to keep until daybreak. Someone outside is whistling your mother's song.'
'First night alone. You have the whole couch, the whole pizza. On the porch, a pair of very large boots appears.'
Invent your own. Be specific.""",
        {"opening": "The scene, no dialogue or resolutions. At most 35 words."},
        temperature=0.85,
    )
    note = writer.write(
        "first_message",
        {
            "setting": a["world"],
            "from": lead,
            "object": o["secret"],
            "situation": scene["opening"],
        },
        f"""A {o["letter"]} has been left for you. It's a personal, funny or poignant confession about the {o["secret"]}, from someone you haven't seen today. A short handwritten line we will remember. No orders, errands, directions, or signature. For example 'I lied about the violin. I still play it.' or 'There's frosting on my shirt already.' Invent your own. Include the word {o["secret"]}.""",
        {
            "message": "Begin with I. An observation in the first person, under 14 words."
        },
        temperature=0.85,
    )
    scene["letter"] = line(note["message"])
    if a["focus"] == "first date" and "first date" not in scene["opening"].lower():
        scene["opening"] = f"Your first date with {lead}. " + scene["opening"]
    year = re.search(r"\b(?:19|20)[0-9]{2}\b", a["brief"])
    if year and year.group() not in scene["opening"]:
        scene["opening"] = year.group() + ". " + scene["opening"]
    return scene


def encounter(writer, a, o, one):
    """Write all the dialogue of the central encounter in chronological order."""
    lead = a["lead"]
    meeting = {
        "join": "Invite me to join you in the activity from the brief. I agree.",
        "investigate": "Ask me if I read your message. I ask you about what you meant.",
        "witness": "Ask me to listen and tell me something you remember in the next exchange.",
        "challenge": "Try to justify yourself. I challenge your claim. Give a personal reason in your answer.",
    }[a["meeting"]]
    result = writer.write(
        "encounter",
        {
            **core(a),
            "yourMessage": one["letter"],
            "meetingPlace": o["places"]["meeting"],
            "incident": a["activity"],
            "possibleDialogue": a["scene"],
        },
        """We are face to face. You are the dialogue editor. Write this bit of the story as a real conversation between two people who are unsure how the other will respond. Write with the flavour of this particular time and culture. You MUST include the central action of the original brief, exactly. Let a joke or a barb land. People's answers should be short enough to surprise. If it's modern, use contractions. No explanations or summaries.
Example of a tiny exchange in a different adventure:
"invitation": "Give me a hand? The others are stuck in traffic.",
"action": "He moves sideways. You move the same way. You do it again. The coffin is getting very heavy.",
"you_say": "How long have you been a professional?",
"they_reply": "What's the time?"
Invent your own. Each dialogue field is JUST the words spoken, no quotation marks or descriptions of speaking. No 'she said'. No other characters, instructions or change of location. In narration call the player YOU. In dialogue the player can say I.""",
        {
            "entrance": f"Narration. You recognize {lead}. Include their name, relationship to you, species if relevant, clothing and a gesture. 20 words.",
            "invitation": f"Voice of {lead}. {meeting}",
            "activity": "Narration. What you both do, physically. Pay off the premise, right now. A human detail. No dialogue, at most 28 words.",
            "quip": "Your voice. A short witty, barbed or tender comment on it.",
            "answer": f"{lead} speaking. Punchline or moment of recognition. What do they come back with?",
        },
        temperature=0.9,
    )
    result["invitation"] = says(lead, result["invitation"])
    result["exchange"] = (
        f"{result['activity']}\nYou say, {line(spoken(result['quip']))} {says(lead, result['answer'])}"
    )
    return result


def revelation(writer, disk):
    a, o, one, two, three = (disk[k] for k in ("plan", "props", "one", "two", "three"))
    lead, friend = a["lead"], a["friend"]
    news = writer.write(
        "recognition",
        {
            **core(a),
            "evidence": o["token"],
            "owner": lead,
            "sign": a["sign"],
            "theTruth": a["turn"],
            "reasonToUseDevice": a["reason"],
            "earlierMessage": one["letter"],
        },
        f"""First, {lead} asks you to show their {o["token"]} to {friend}. Later you do. It's a shock. {friend} recognizes the sign. We now learn theTruth, in full. What did that earlier message really mean? Keep this VERY simple. No subplots. No new names. {lead} is absent from the revelation. Give only the words each person says. No quote marks or speaker labels.
For example: 'Wait. They only put a red stripe on those when the runner drops out. Bram's knee has gone again. That's why he kept asking about the lift.' Invent your own.""",
        {
            "carry": f"{lead}'s own words. Ask you to SHOW the {o['token']} to {friend}, at {o['places']['square']}. A casual, plausible reason. 16 words.",
            "news": f"{friend}'s own words. Name {lead} in the third person. Explain the sign on the {o['token']}. What has {lead} done and why? Pay off the exact earlier message about {o['secret']}. 38 words.",
            "order": f"{friend} suggests YOU should try the {a['device']} at {o['places']['stage']} alone and why that will help. Under 14 words.",
        },
        temperature=0.64,
    )
    two["carry"] = says(lead, news["carry"])
    three["show"] = says(friend, news["news"])
    three["order"] = line(spoken(news["order"]))
