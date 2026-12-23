"""Edit key lines in the order a player encounters them, before staging the art."""

import re
from random import Random

from .continuity import early_exchange
from .naming import mentions, plain
from .outline import anonymous
from .perspective import trail, signals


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


def attribution(person, plan):
    return f"{person} {'signals' if signals(plan) else 'says'}, "


def respond(plan, words):
    return ("You signal, " if signals(plan) else "You say, ") + line(words)


def says(person, words, plan=None):
    text = re.sub(
        r"^" + re.escape(person) + r"(?: says| asks)?[:,] *", "", words, flags=re.I
    )
    words = spoken(text)
    words = re.sub(
        r"(?<=[.!?]) " + re.escape(person) + r" (?:says|asks|replies)\. ?",
        " ",
        words,
        flags=re.I,
    ).strip()
    # A model occasionally gives us an action as well as (or instead of)
    # the spoken line. Don't put "Ina points to the stamp" in Ina's mouth.
    if re.match(r"^" + re.escape(person) + r"\s+(?!says\b|asks\b)\w+", words, re.I):
        return words
    return attribution(person, plan or {}) + line(words)


def fair_clue(writer, o, dialogue, *, pattern_only=False):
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
                "Look for the one that glows around the edge.",
                "a glowing rim",
                "a dark center",
                "three small dots",
            ),
            (
                "Which one has a second shape inside it?",
                "a smaller copy inside",
                "a bright tip",
                "a ragged edge",
            ),
            ("Look for a pair of spots.", "two spots", "one spot", "a streak"),
        )
        if pattern_only
        else (
            (
                "Look for the mark of sunrise.",
                "a red half sun",
                "a full moon",
                "two stars",
            ),
            (
                "The one we need has a burnt edge.",
                "a scorch mark",
                "a drop of ink",
                "a dotted line",
            ),
            (
                "There is a smear of ink beside it.",
                "a blue smear",
                "two cuts",
                "a scorch mark",
            ),
            (
                "Look for the one with the thumbprint.",
                "tiny whorls",
                "a clean edge",
                "a little star",
            ),
            (
                "The right one has a sliver of moonlight beside it.",
                "a silver crescent",
                "a red cross",
                "a star",
            ),
            (
                "Look for two marks side by side.",
                "twin dashes",
                "one dot",
                "three circles",
            ),
        )
    )
    dialogue["clue"] = f"Look at the {o['souvenir']} at {o['places']['memory']}. {clue}"
    dialogue["annotations"] = dict(true=mark, other=left, last=right)
    # Any follow-up hint was written for the discarded clue. Answer a
    # wrong guess with a detail that is actually on the revised page.
    for key in ("other", "last"):
        detail = dialogue["annotations"][key]
        dialogue[key] = f"The {topics[key]} has {detail}. {clue}"


def prologue(writer, a, o):
    """Neither the solution nor a hidden identity is available to this writer."""
    setting = {k: a[k] for k in ("world", "you", "direction", "venue")}
    setting["starting_location"] = o["places"]["arrival"]
    # A surprise identity need not hide the incident that brings the
    # characters together. Keep the known lines unless they name the visitor.
    known = a["public"]
    if anonymous(a) and any(
        mentions(known, word) for word in (a["lead"], a["roles"]["lead"])
    ):
        known = ""
    setting["occasion"] = known or a["occasion"]
    if not anonymous(a):
        setting.update(sender=a["lead"], role=a["roles"]["lead"])
    message = (
        "Convey a signal sent in this medium. Translate its meaning for us."
        if trail(a)
        else "Write what that person would actually leave for you to read."
    )
    scene = writer.write(
        "prologue",
        setting,
        f"""Write the opening scene for someone who has never seen the pitch. The room heading already says {o["places"]["arrival"]}. Locate the protagonist there and nowhere else. They have not yet met anyone or crossed an obstacle. Adapt only the facts in occasion to second person present. Preserve the event that sets things in motion. Do not invent a deadline or an intention. The protagonist is free to move and starts empty-handed. Keep the time, location, cause and who is in trouble exactly right. Make the specific central problem and goal obvious. Ordinary spoken English in complete sentences with articles and verbs. One memorable detail. No first names, story spoilers or dialogue.
There is also a short {o["letter"]} about the {o["secret"]} from someone you will meet. {message} A short invitation to talk about the central problem, without any new facts. No names, riddles or instructions.""",
        {
            "opening": f"Begin with You. Include the exact words '{a['roles']['you']}' and the setting. What just happened? Who needs help and what must you find out? Include a detail felt through your own body. 35-48 words."
            if trail(a)
            else f"Begin with You. Name the setting, the role {a['roles']['you']} and the central difficulty. Preserve all facts of the occasion but no instructions about writing. What has just happened? Who needs what? 35-48 words.",
            "letter": f"The translated invitation, mentioning the {o['secret']}. Under 12 words."
            if trail(a)
            else f"A personal note that mentions the {o['secret']}. Use only facts from the opening. Plain everyday words. Under 12 words.",
        },
        temperature=0.56,
    )
    if not mentions(scene["letter"], o["secret"]):
        scene["letter"] = f"About the {o['secret']}... Can we talk?"
    scene["letter"] = line(scene["letter"])
    if trail(a):
        scene["letter"] = f"You make out the {o['letter']}. " + scene["letter"]
    return scene


def encounter(writer, a, o, one):
    """The first exchange is a single scene performed in response to a command."""
    lead = a["lead"]
    place = o["places"]["meeting"]
    subject = o["secret"]
    invitation, response = {
        "join": ("Invite me to join you in the activity.", "Accept the invitation."),
        "investigate": (
            f"Ask what I noticed about the {subject}. Just a question. No claim about who caused or sent it."
            if trail(a)
            else f"Ask me to discuss the {subject} in your message. Only a question. No claims.",
            f"Ask about the {subject}. A real question that follows from the message.",
        ),
        "witness": (
            "Ask me to focus on a memory you are about to share."
            if signals(a)
            else "Ask me to listen to something specific you remember.",
            "React to what you noticed." if signals(a) else "React to what you heard.",
        ),
        "challenge": (
            "Give a tentative opinion about what we should do next. No claims about past events.",
            "Ask why they think that is the best approach. No new facts or accusations.",
        ),
    }[a["meeting"]]

    def check_voice(scene):
        # The same response contains both narration and quoted dialogue.
        # Only the latter belongs to a first-person speaker.
        for key in ("entrance", "activity"):
            if re.search(r"\b(?:I|[Mm]e|[Mm]y|[Mm]yself)\b", scene[key]):
                raise ValueError(f"Use you and your throughout the narration in {key}.")

    sent = "sent" if trail(a) else "wrote"
    result = writer.write(
        "encounter",
        {
            **{k: a[k] for k in ("venue", "direction", "roles", "lead", "custom")},
            "earlier": one["opening"],
            "message": one["letter"],
            "meetingPlace": place,
            "left_elsewhere": {o["souvenir"]: o["places"]["memory"]},
            "activity": a["activity"],
            **(
                {
                    "requested_encounter": a["encounter"],
                    "form_of_contact": a["portraits"]["lead"],
                }
                if trail(a)
                else {}
            ),
            "speaker": a["leadRole"],
        },
        f"""You have left the starting area. The scene heading says {place}. You and {lead} are face to face here, alone. They {sent} the message to you. Nobody else is present. Anything left_elsewhere is out of sight. Nobody shows or hands over an object. Write a real conversation in this particular time and culture. Respond directly to each other. Perform the activity right here. If urgent stay on task. If lighthearted let us enjoy a joke. This is only the first encounter. No spoilers or mention of anything they might lend you. Keep your early conversation within what was said in the message and opening. Preserve every uncertainty. Ask open questions. Save any explanations for later.
Each dialogue field is JUST the spoken words, no quotation marks or descriptions of speaking. No 'she said'. No other characters, instructions or change of location. In narration call the player YOU. In dialogue the player can say I.""",
        {
            "entrance": f"Narration. Begin with You. Introduce {lead}, the {a['roles']['lead']}. Convey the requested encounter through one striking physical difference you notice at close range. No dialogue, first person or other location. 22 words."
            if trail(a)
            else f"Narration. You meet {lead}. Name {lead}, their role {a['roles']['lead']}, relationship to you and a posture. No other location or directions. 20 words.",
            "invitation": f"Voice of {lead}. {invitation} One short sentence.",
            "activity": "Begin 'You'. Show a simple greeting with your own body and how the other responds. What movement tells you they understand? No theory, explanations or dialogue. 18 words."
            if trail(a)
            else "Narration. Do the planned activity right now. One physical detail. No dialogue, at most 18 words.",
            "quip": f"You, the {a['roles']['you']}, answer {lead}. {response} Stay on the problem. No mention of either body. 10 words."
            if trail(a)
            else f"Your voice. {response} Don't repeat what the message said. 12 words.",
        },
        check=check_voice if trail(a) else None,
        temperature=0.63,
    )
    if a["meeting"] == "investigate" and not mentions(result["invitation"], subject):
        result["invitation"] = (
            f"What did you notice about the {subject}?"
            if trail(a)
            else f"Did you get my {o['letter']} about the {subject}?"
        )
    if early_exchange(result["activity"], o["token"]):
        result["activity"] = (
            f"{lead} pauses." if trail(a) else f"{lead} leans closer to hear you."
        )
    exchange = result["activity"]
    reply = spoken(result["quip"])
    if reply.casefold() != spoken(one["letter"]).casefold():
        exchange += "\n" + respond(a, reply)
    return {
        "entrance": result["entrance"],
        "invitation": says(lead, result["invitation"], a),
        "activity": result["activity"],
        "exchange": exchange,
    }


def discovery(plan, props, news):
    """The reaction belongs to the witness. The observation stays verbatim."""
    witness, lead = plan["friend"], plan["lead"]
    reaction = spoken(news["news"])
    text = says(witness, reaction, plan)
    if (
        mentions(reaction, witness)
        or re.search(r"(?:^|[.!?,]\s+)" + re.escape(lead) + r"[,.!?]", reaction, re.I)
        or not text.startswith(attribution(witness, plan))
        or re.search(r"\b(?:you|yours?|yourself)\b", reaction, re.I)
        # Recognizing a signal doesn't make a witness a member of its group.
        or (trail(plan) and re.search(r"\bours?\b", reaction, re.I))
    ):
        text = (
            f"{witness} recognizes your description of the {props['token']}."
            if trail(plan)
            else f"{witness} studies the {props['token']}."
        )
    text += "\n" + plan["observation"]
    reserved = {
        props["secret"].lower(),
        lead.lower(),
        witness.lower(),
        *(w.lower() for w in props["topics"].values()),
    }
    if trail(plan):
        reserved.add(props["token"].lower())
    candidate = plain(news["topic"]).lower()
    if not mentions(text, candidate):
        candidate = ""
    topic = next(
        word
        for word in (
            candidate,
            "truth",
            "news",
            "story",
            "past",
            "future",
            "decision",
            "discovery",
        )
        if re.fullmatch(r"[a-z][a-z' -]{1,23}", word) and word not in reserved
    )
    return {"show": text, "topic": topic}


def revelation(writer, disk):
    a, o, two = (disk[k] for k in ("plan", "props", "two"))
    lead, friend = a["lead"], a["friend"]
    # The answer is already written. Give the witness a voice and
    # choose a topic without a second telling that could change the facts.
    seen = "described" if trail(a) else "shown"
    news = writer.write(
        "recognition",
        {
            "speaker": a["roles"]["friend"],
            "opening": disk["one"]["opening"],
            "object": two["present"],
            "origin": a["origin"],
            "next_sentence": a["observation"],
        },
        f"""You're {friend}. You recognize the {o["token"]} {seen} to you. Speak one line in your own voice about how you know it, just before next_sentence. Don't repeat that sentence or draw conclusions. Use I for yourself. No names, quotations, narration, instructions or new information.""",
        {
            "news": "A sensation you remember in your own body. Everyday words, no theories, jargon or claims about anyone else. 10 words."
            if trail(a)
            else "Your actual words. A short personal reaction about the object. 10 words.",
            "topic": "One concrete noun copied from next_sentence. Neither a name nor a pronoun.",
        },
        temperature=0.56,
    )
    request = (
        f"Tell {friend} about the {o['token']} at {o['places']['square']}."
        if trail(a)
        else f"Could you show the {o['token']} to {friend} at {o['places']['square']}?"
    )
    two["carry"] = says(lead, request, a)
    three = discovery(a, o, news)
    verb = "noticed" if signals(a) else "said"
    three["ask"] = f"You tell {lead} what {friend} {verb}. {a['confirmation']}"
    # A separate request can point the player onward but cannot change
    # either account, teach the last puzzle or undo the exchange of objects.
    words = writer.write(
        "reckoning",
        {
            "whatYouJustHeard": three["ask"],
            "location": o["places"]["stage"],
            "device": a["device"],
            "reason": a["reason"],
            "effect": a["effect"],
        },
        f"""One spoken line from {lead} to you. Suggest a specific place to go next, mentioning the device and what we want to see there. Speak to the person directly. No names, quotations or narration. Don't tell them how to use it. Nothing to collect.""",
        {
            "order": f"Suggest exploring the {a['device']} at {o['places']['stage']}. Name a physical detail to look for. No people, groups or conclusions. Plain language. Under 17 words."
            if trail(a)
            else f"Start with 'Try the {a['device']}' and give the purpose. Under 17 words."
        },
        temperature=0.48,
    )
    directive = spoken(words["order"])
    keywords = (a["device"], o["instrument"], o["signal"], o["places"]["stage"])
    if (
        not any(mentions(directive, w) for w in keywords)
        or any(mentions(directive, w) for w in (lead, friend, o["token"]))
        or re.match(r"^(?:he|she|they) ", directive, re.I)
    ):
        directive = f"Try the {a['device']}. I'll wait here."
    if trail(a) and re.search(r"\bours?\b", directive, re.I):
        directive = f"Look for the {a['device']} at {o['places']['stage']}."
    three["order"] = line(directive)
    return three
