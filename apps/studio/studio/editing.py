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
            "goal",
            "constraints",
            "custom",
            "direction",
            "question",
        )
    }


def prologue(writer, a, o):
    """Neither the solution nor a hidden identity is available to this writer."""
    setting = {k: a[k] for k in ("public", "occasion", "world", "you", "direction")}
    if not anonymous(a):
        setting.update(sender=a["lead"], role=a["roles"]["lead"])
    scene = writer.write(
        "prologue",
        setting,
        f"""Write the opening scene of an adventure at {o["places"]["arrival"]} for someone who has never seen the pitch. Adapt the facts in public to second person present. The protagonist is free to move and starts empty-handed. Keep the time, location, cause and who is in trouble exactly right. Make the specific central problem and goal obvious. Ordinary spoken English in complete sentences with articles and verbs. One memorable detail. No first names, story spoilers or dialogue.
There is also a short {o["letter"]} about the {o["secret"]} from someone you will meet. A detail that gives you a reason to talk to them. No names, promises, orders, locations or other errands.""",
        {
            "opening": f"Begin with You. Include the role {a['roles']['you']}. What has just happened? Who needs what? Give us three flowing sentences. 35-45 words.",
            "letter": f"Only the message as written. Include the exact word {o['secret']}. Under 15 words.",
        },
        temperature=0.56,
    )
    if not mentions(scene["letter"], o["secret"]):
        scene["letter"] = f"About the {o['secret']}. " + scene["letter"]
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
    result = writer.write(
        "encounter",
        {
            **{
                k: a[k]
                for k in ("public", "direction", "world", "roles", "lead", "custom")
            },
            "arrival": one["opening"],
            "message": one["letter"],
            "meetingPlace": o["places"]["meeting"],
            "incident": a["scene"],
            "speaker": a["leadRole"],
            "public_goal": a["goal"],
        },
        f"""You and {lead} are face to face, alone. Nobody else is present. No objects change hands. Write this bit of the story as a real conversation in this particular time and culture. Perform the requested activity right here. If it is an urgent situation face the problem without a diversion. Let one physical detail do the work. This is only the first encounter. Do not explain anything yet. No spoilers or mention of what they will lend you later. The other person wrote the message to you. Don't change locations, take anything, assume a resolution or settle the final question. Use the tone of the brief. If lighthearted let us enjoy a joke. If urgent, keep us on task.
Each dialogue field is JUST the spoken words, no quotation marks or descriptions of speaking. No 'she said'. No other characters, instructions or change of location. In narration call the player YOU. In dialogue the player can say I.""",
        {
            "entrance": f"Narration. You meet {lead}. Name {lead}, their role {a['roles']['lead']}, relationship to you and a posture. No exchange of objects or change in the scene. 20 words.",
            "invitation": f"Voice of {lead}. {meeting} ONE sentence only.",
            "activity": "Narration. Do the planned activity right now. A human detail. No dialogue, at most 28 words.",
            "quip": (
                f"You received that {o['letter']}. Ask what {lead} meant by the {o['secret']}."
                if a["meeting"] == "investigate"
                else "Your voice. Respond directly to what they just said or did. 12 words."
            ),
            "answer": f"{lead} speaking. Answer the exact question, remark or challenge. 16 words.",
        },
        temperature=0.72,
    )
    # The author of the opening note is fixed. Keep this direction of
    # address even when the writer swaps first and second person.
    if a["meeting"] == "investigate":
        result["invitation"] = f"Did you read my {o['letter']} about the {o['secret']}?"
        result["quip"] = f"What did you mean about the {o['secret']}?"
    return {
        "entrance": result["entrance"],
        "invitation": says(lead, result["invitation"]),
        "activity": result["activity"],
        "exchange": f"{result['activity']}\nYou say, {line(spoken(result['quip']))} {says(lead, result['answer'])}",
    }


def discovery(plan, props, news):
    """The witness speaks to you about someone who is elsewhere."""
    witness, lead = plan["friend"], plan["lead"]
    account = spoken(news["news"])
    text = says(witness, account)
    if (
        mentions(account, witness)
        or not text.startswith(f"{witness} says, ")
        or re.search(r"(?:^|, )" + re.escape(lead) + r"(?:,|[.!?])", account, re.I)
    ):
        text = f"{witness} studies the {props['token']} and tells you what happened.\n{plan['observation']} {plan['turn']}"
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
    a, o, one, two = (disk[k] for k in ("plan", "props", "one", "two"))
    lead, friend = a["lead"], a["friend"]
    context = {
        **core(a),
        "earlierMessage": one["letter"],
        "encounter": two["exchange"],
        "whatLeadSaid": two["reply"],
        "token": two["present"],
        "sign": a["sign"],
        "observation": a["observation"],
        "truth": a["turn"],
    }
    news = writer.write(
        "recognition",
        context,
        f"""Two separate conversations. First {lead} asks you to show their {o["token"]} to {friend}. Later you do. {lead} is absent. {friend} recognizes the actual mark. For the first time we learn the key observation. Establish what {friend} saw first hand and what that means. Let the reader put two and two together. Respect the cause of the original incident. Don't assign blame unless warranted. No subplots, new names or new events. Each speaker is addressing the unnamed player. Say the other person’s name when referring to what they did. Never say YOU for another character. Give only the words each person says. No quote marks or speaker labels.""",
        {
            "carry": f"{lead}'s own words. Ask you to SHOW the {o['token']} to {friend} at {o['places']['square']}. A plausible reason. 16 words.",
            "news": f"{friend} to the unnamed reader, first person. Explain the sign on the {o['token']}. What do you know and HOW? Speak plainly. 35 words.",
            "topic": "One important noun you actually just said that I should ask about. Neither a name nor a pronoun.",
        },
        temperature=0.54,
    )
    carry = spoken(news["carry"])
    if (
        not all(mentions(carry, word) for word in (friend, o["token"]))
        or mentions(carry, lead)
        or re.match(
            r"^(?:he|she|they) (?:asks?|wants?|says?|tells?|insists?)\b", carry, re.I
        )
    ):
        carry = (
            f"Could you show the {o['token']} to {friend} at {o['places']['square']}?"
        )
    two["carry"] = says(lead, carry)
    three = discovery(a, o, news)
    reply = writer.write(
        "reckoning",
        {
            **context,
            "whatYouJustHeard": three["show"],
            "nextStep": a["sequence"],
            "reason": a["reason"],
        },
        f"""You return to {lead} at {o["places"]["meeting"]}. {friend} has stayed behind. Ask {lead} about the discovery and get an honest answer. Between what you just heard and this answer, make the WHOLE truth understandable now, even to someone new to this world. What happened, how and why? Pay off the earlier message. State the actual facts of any revelation. No new complication, people or motives. Keep future decisions open.
Then {lead} asks you to check one fact or take the next step alone. Say what can be done there and why it matters. Stay faithful to the concrete effects of the device. Spoken words only, no quotes or labels.""",
        {
            "question": f"An open question about {three['topic']} based ONLY on whatYouJustHeard. You cannot know any of the truth yet. Eight words.",
            "answer": f"{lead} answers you in the first person. State the missing facts and explain why they matter. Up to 38 words.",
            "order": f"{lead} asks you to use the {a['device']} at {o['places']['stage']}. Why? No more than 18 words.",
        },
        temperature=0.56,
    )
    three["ask"] = (
        f"You say, {line(spoken(reply['question']))} {says(lead, reply['answer'])}"
    )
    directive = spoken(reply["order"])
    keywords = (a["device"], o["instrument"], o["signal"], o["places"]["stage"])
    if not any(mentions(directive, w) for w in keywords):
        directive = f"Try the {a['device']} at {o['places']['stage']}. I'll wait here."
    three["order"] = line(directive)
    return three
