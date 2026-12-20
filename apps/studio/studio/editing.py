"""Edit key lines in the order a player encounters them, before staging the art."""

import re
from random import Random

from .naming import mentions, plain
from .outline import anonymous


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


def prologue(writer, a, o):
    """Neither the solution nor a hidden identity is available to this writer."""
    setting = {k: a[k] for k in ("world", "you", "direction", "venue")}
    setting["starting_location"] = o["places"]["arrival"]
    setting["occasion"] = (
        a["occasion"] if anonymous(a) else a["public"] or a["occasion"]
    )
    if not anonymous(a):
        setting.update(sender=a["lead"], role=a["roles"]["lead"])
    scene = writer.write(
        "prologue",
        setting,
        f"""Write the opening scene for someone who has never seen the pitch. The room heading already says {o["places"]["arrival"]}. Locate the protagonist there and nowhere else. They have not yet met anyone or crossed an obstacle. Adapt the facts in occasion to second person present. The protagonist is free to move and starts empty-handed. Keep the time, location, cause and who is in trouble exactly right. Make the specific central problem and goal obvious. Ordinary spoken English in complete sentences with articles and verbs. One memorable detail. No first names, story spoilers or dialogue.
There is also a short {o["letter"]} about the {o["secret"]} from someone you will meet. One question or doubt we share about the opening. It is an invitation to talk, without any new facts. No names or instructions.""",
        {
            "opening": f"Begin with You. Name the setting, the role {a['roles']['you']} and the central difficulty. Preserve all facts of the occasion but no instructions about writing. What has just happened? Who needs what? 35-48 words.",
            "letter": f"A question that mentions the {o['secret']}. Use only facts from the opening. No extra information or instructions. Under 13 words.",
        },
        temperature=0.56,
    )
    if not mentions(scene["letter"], o["secret"]):
        scene["letter"] = f"About the {o['secret']}... Can we talk?"
    scene["letter"] = line(scene["letter"])
    return scene


def encounter(writer, a, o, one):
    """The first exchange is a single scene performed in response to a command."""
    lead = a["lead"]
    meeting = {
        "join": "Invite me to join you in the activity. I agree.",
        "investigate": f"You wrote the {o['letter']}. Ask ONLY whether I received it. Mention {o['secret']}.",
        "witness": "Ask me to listen to something specific you remember.",
        "challenge": "Make a specific claim I can challenge.",
    }[a["meeting"]]
    fixed = a["meeting"] == "investigate"
    invitation = f"Did you get my {o['letter']} about the {o['secret']}?"
    question = f"What do you make of the {o['secret']}?"
    result = writer.write(
        "encounter",
        {
            **{
                k: a[k]
                for k in ("public", "direction", "world", "roles", "lead", "custom")
            },
            "arrival": one["opening"],
            "message": one["letter"],
            **(
                {"their_first_line": invitation, "your_question": question}
                if fixed
                else {}
            ),
            "meetingPlace": o["places"]["meeting"],
            "incident": a["scene"],
            "speaker": a["leadRole"],
            "public_goal": a["goal"],
        },
        f"""You and {lead} are face to face, alone. Nobody else is present. No objects change hands. Write this bit of the story as a real conversation in this particular time and culture. Perform the requested activity right here. If it is an urgent situation face the problem without a diversion. Let one physical detail do the work. This is only the first encounter. Do not explain anything yet. No spoilers or mention of what they will lend you later. The other person wrote the message to you. Don't change locations, take anything, assume a resolution or settle the final question. Use the tone of the brief. If lighthearted let us enjoy a joke. If urgent, keep us on task.
Each dialogue field is JUST the spoken words, no quotation marks or descriptions of speaking. No 'she said'. No other characters, instructions or change of location. In narration call the player YOU. In dialogue the player can say I.""",
        {
            "entrance": f"Narration. You meet {lead}. Name {lead}, their role {a['roles']['lead']}, relationship to you and a posture. No exchange of objects or change in the scene. 20 words.",
            **(
                {}
                if fixed
                else {"invitation": f"Voice of {lead}. {meeting} ONE sentence only."}
            ),
            "activity": "Narration. Do the planned activity right now. A human detail. No dialogue, at most 28 words.",
            **(
                {}
                if fixed
                else {
                    "quip": "Your voice. Respond directly to what they just said or did. 12 words."
                }
            ),
            "answer": f"{lead} speaking as the {a['roles']['lead']}. Respond to the actual question or remark. A small personal reaction about how you feel right now. No claims, facts, instructions or mention of a message. 16 words.",
        },
        temperature=0.72,
    )
    if fixed:
        result.update(invitation=invitation, quip=question)
    return {
        "entrance": result["entrance"],
        "invitation": says(lead, result["invitation"]),
        "activity": result["activity"],
        "exchange": f"{result['activity']}\nYou say, {line(spoken(result['quip']))} {says(lead, result['answer'])}",
    }


def reported(words, speaker, absent, fallback, introduction):
    """Keep the interviewee, the absent person and the reader distinct.

    These two statements concern third parties. If a voice addresses
    someone elsewhere, use its original attributed observation instead.
    """
    speech = spoken(words)
    quote = says(speaker, speech)
    if (
        mentions(speech, speaker)
        or not quote.startswith(f"{speaker} says, ")
        or re.search(r"\b(?:you|yours?|yourself)\b", speech, re.I)
        or re.search(r"(?:^|, )" + re.escape(absent) + r"(?:,|[.!?])", speech, re.I)
    ):
        return f"{introduction}\n{fallback}"
    return quote


def discovery(plan, props, news):
    """The witness speaks to you about someone who is elsewhere."""
    witness, lead = plan["friend"], plan["lead"]
    text = reported(
        news["news"],
        witness,
        lead,
        plan["observation"],
        f"{witness} studies the {props['token']} and tells you what happened.",
    )
    reserved = {
        props["secret"].lower(),
        lead.lower(),
        witness.lower(),
        *(w.lower() for w in props["topics"].values()),
    }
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
    context = {
        "request": a["brief"],
        "protagonist": a["roles"]["you"],
        "speakers": {lead: a["roles"]["lead"], friend: a["roles"]["friend"]},
        "opening": disk["one"]["opening"],
        "message": disk["one"]["letter"],
        "whatLeadSaid": two["reply"],
        "object_in_your_hands": two["present"],
        "draft": a["turn"],
        "observation": a["observation"],
        "confirmation": a["confirmation"],
    }
    news = writer.write(
        "recognition",
        context,
        f"""Write the crucial exchange for a reader who has ONLY seen the opening, the message and what {lead} said. Use the private draft for ideas but correct anything that conflicts with the request, the timeline or common sense. Keep {lead} and {friend} separate from people who are absent or out of reach. Make it clear how the new facts change what we understood. Keep the stakes in proportion to this story.
The unnamed player is the {a["roles"]["you"]}. Neither speaker has this role. Never address a person directly or use "you" or "your". Use their names. Say "I" for yourself. Include all the actual facts of observation and confirmation without changing the details, people or motives.
First {friend} recognizes the {o["token"]} and tells you what they know from personal experience. Later you report this to {lead}, who fills in the missing piece. They speak to you separately. Never speak for the other person. Use names before using pronouns. Give the actual spoken words only. No labels or narration. Let them sound human, in natural complete sentences. Each line should give us a new fact or say something personal that matters.""",
        {
            "news": f"{friend} the {a['roles']['friend']} speaking. Say exactly what observation says in your own words. Use I for yourself and the name {lead} for the {a['roles']['lead']}. No deduction or inference. Under 28 words.",
            "topic": "One concrete noun from the spoken line. Neither a name nor a pronoun.",
            "answer": f"{lead} the {a['roles']['lead']} replies honestly to the news. State the confirmation in your own words. Use I for yourself and the name {friend} for the {a['roles']['friend']}. Why did it happen? Under 32 words.",
        },
        temperature=0.52,
    )
    two["carry"] = says(
        lead, f"Could you show the {o['token']} to {friend} at {o['places']['square']}?"
    )
    three = discovery(a, o, news)
    reply = reported(
        news["answer"],
        lead,
        friend,
        a["confirmation"],
        f"{lead} fills in the missing piece.",
    )
    three["ask"] = f"You tell {lead} what {friend} said. {reply}"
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
            "order": f"Start with 'Try the {a['device']}' and give the purpose. Under 17 words."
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
    three["order"] = line(directive)
    return three
