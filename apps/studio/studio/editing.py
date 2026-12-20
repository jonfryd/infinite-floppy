"""Edit key lines in the order a player encounters them, before staging the art."""

import re
from random import Random

from .naming import plain


def spoken(words):
    # Some authors add a stage direction after a line of direct speech.
    text = re.sub(
        r"^(?:you|I|s?he|they)\s+(?:say|ask|whisper|reply|mutter)s?[:,] *",
        "",
        words.strip(),
        flags=re.I,
    )
    if text.startswith("'") and text.rstrip(".").endswith("'"):
        text = text[1 : text.rfind("'")]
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
    if words and words[-1] not in ".!?…" and not words.endswith((".'", "!'", "?'")):
        words += "."
    return '"' + words + '"'


def says(person, words):
    text = re.sub(
        r"^" + re.escape(person) + r"(?: says| asks)?[:,] *", "", words, flags=re.I
    )
    words = spoken(text)
    # A model occasionally gives us an action as well as (or instead of)
    # the spoken line. Don't put "Ina points to the stamp" in Ina's mouth.
    if re.match(r"^" + re.escape(person) + r"\s+(?!says\b|asks\b)\w+", words, re.I):
        return words
    return f"{person} says, {line(words)}"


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
            "promise",
            "custom",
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
        f"""Write the FIRST three lines a player will read. One tiny scene. You are alone at {o["places"]["arrival"]}. Nothing has happened yet. We have no context beyond the title. Say who 'you' are, what you were expecting and what's happening instead. Name the occasion. Make your immediate goal clear using a concrete detail. Use second person present and spare, natural English. End just as the problem arrives.
Examples of rhythm:
'Your own face looks back at you from the wanted poster. You got a better shave than that for your wedding.'
'You arrive twenty minutes early for a blind date. Both tables have a single red carnation.'
'The fort is yours to keep until daybreak. Someone outside is whistling your mother's song.'
'First night alone. You have the whole couch, the whole pizza. On the porch, a pair of very large boots appears.'
Invent your own. Be specific.""",
        {
            "opening": "Begin with YOU. Who are you? The immediate problem, no dialogue or resolutions. Include the occasion. Never give YOU a name. At most 35 words."
        },
        temperature=0.70,
    )
    note = writer.write(
        "first_message",
        {
            "setting": a["world"],
            "from": lead,
            "object": o["secret"],
            "situation": scene["opening"],
        },
        f"""A {o["letter"]} has been left for you. It's a personal, funny or poignant confession about the {o["secret"]}, from someone you haven't seen today. A short handwritten line we will remember. Write from the sender to YOU. Don't use their own name as a greeting. No orders, errands, directions, or signature. For example 'I lied about the violin. I still play it.' or 'There's frosting on my shirt already.' Invent your own. Include the word {o["secret"]}.""",
        {
            "message": "Begin with I. An observation in the first person, under 14 words."
        },
        temperature=0.85,
    )
    scene["letter"] = line(note["message"])
    return scene


def encounter(writer, a, o):
    """Write all the dialogue of the central encounter in chronological order."""
    lead = a["lead"]
    meeting = {
        "join": "Invite me to join you in the activity from the brief. I agree.",
        "investigate": "Ask me if I read your message. I ask you about what you meant.",
        "witness": "Ask me to listen and tell me something you remember in the next exchange.",
        "challenge": "Try to justify yourself. I challenge your claim. Give a personal reason in your answer.",
    }[a["meeting"]]
    activity = "Pay off the physical action from the brief, right now."
    if a["focus"] == "first date" and "photo" in a["brief"].lower():
        activity = "You both pose for and take the photo requested in the brief, together. Describe the outrageous pose and the flash."
    result = writer.write(
        "encounter",
        {
            **core(a),
            "messageTopic": o["secret"],
            "meetingPlace": o["places"]["meeting"],
            "incident": a["activity"],
            "stillSecret": a["turn"],
        },
        """We are face to face. You are the dialogue editor. Write this bit of the story as a real conversation between two people who are unsure how the other will respond. Write with the flavour of this particular time and culture. Enjoy one small, physical activity together. This early encounter must NOT disclose any news in stillSecret. No mention of a future destination or job yet. No moving, unlocking doors, taking items, sharing a kiss or settling the final question. Stay here, face to face. Let a joke or a barb land. People's answers should be short enough to surprise. If it's modern, use contractions. No explanations or summaries.
Example of a tiny exchange in a different adventure:
"invitation": "Give me a hand? The others are stuck in traffic.",
"action": "He moves sideways. You move the same way. You do it again. The coffin is getting very heavy.",
"you_say": "How long have you been a professional?",
"they_reply": "What's the time?"
Invent your own. Each dialogue field is JUST the words spoken, no quotation marks or descriptions of speaking. No 'she said'. No other characters, instructions or change of location. In narration call the player YOU. In dialogue the player can say I.""",
        {
            "entrance": f"Narration. You recognize {lead}. Include their name, relationship to you, species if relevant, clothing and a gesture. 20 words.",
            "invitation": f"Voice of {lead}. {meeting}",
            "activity": f"Narration. {activity} A human detail. No dialogue, at most 28 words.",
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
            "earlierMessage": one["letter"],
        },
        f"""First, {lead} asks you to show their {o["token"]} to {friend}. Later you do. It's a shock. {friend} recognizes the sign. We now learn theTruth, in full. What did that earlier message really mean? Keep this VERY simple. No subplots. No new names. {lead} is absent from the revelation. Give only the words each person says. No quote marks or speaker labels.
This witness knows both of you well. Give them one intimate detail that lets them read the sign and understand what was hidden from you. Speak plainly.""",
        {
            "carry": f"{lead}'s own words. Ask you to SHOW the {o['token']} to {friend}, at {o['places']['square']}. A casual, plausible reason. Keep the news private. 16 words.",
            "news": f"{friend}'s own words. Name {lead} in the third person. Explain the sign on the {o['token']}. What has {lead} done and why? Pay off the exact earlier message about {o['secret']}. 38 words.",
            "topic": "One short noun naming the important news. Use a word that actually appears in the preceding speech.",
        },
        temperature=0.64,
    )
    two["carry"] = says(lead, news["carry"])
    three["show"] = says(friend, news["news"])
    # Let players take the news back to the person whose life it affects.
    # No other character gets the final word about their motives.
    reserved = {o["secret"], lead.lower(), *(w.lower() for w in o["topics"].values())}
    options = (
        plain(news["topic"]).lower(),
        "truth",
        "news",
        "story",
        "secret",
        "past",
        "future",
    )
    topic = next(
        word
        for word in options
        if word and word[0].isalpha() and len(word) <= 24 and word not in reserved
    )
    three["topic"] = topic
    reply = writer.write(
        "reckoning",
        {
            **core(a),
            "earlier": two["exchange"],
            "evidence": o["token"],
            "message": one["letter"],
            "theTruth": a["turn"],
            "whatYouJustHeard": three["show"],
            "nextStep": a["sequence"],
            "reason": a["reason"],
        },
        f"""We have returned to {lead} at {o["places"]["meeting"]}. {friend} has stayed behind. The topic is {topic}. Let us ask {lead} about the news and hear their side. The news is true. What held them back from saying so? Make them brave, complicated and human. Don't retell the news. Let a detail from the earlier encounter take on new meaning. Keep all future decisions open.
Then {lead} asks you to do something very specific. You're to go to {o["places"]["stage"]} alone to use the {a["device"]}. Say what I can find out there and why it matters to us. Keep the outcome a surprise. Never suggest checking their identity, you've already met in person. Give dialogue only, without names of speakers, quotation marks or explanations.""",
        {
            "question": f"Your question to {lead} about {topic}. Eight words.",
            "answer": f"{lead} speaking to you in the first person. A personal admission in two short sentences, no instructions.",
            "order": f"{lead} asks you to use the {a['device']} alone. What remains to see? One concrete, specific sentence under 16 words.",
        },
        temperature=0.73,
    )
    three["ask"] = (
        f"You say, {line(spoken(reply['question']))} {says(lead, reply['answer'])}"
    )
    directive = spoken(reply["order"])
    keywords = (a["device"], o["instrument"], o["signal"], o["places"]["stage"])
    if not any(w.lower() in directive.lower() for w in keywords):
        directive = f"Try the {a['device']} at {o['places']['stage']}. I'll wait here."
    three["order"] = line(directive)
