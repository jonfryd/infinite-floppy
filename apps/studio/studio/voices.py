"""Try the encounter as spoken dialogue, then check it against the scene."""

import re
from .editing import spoken, line, says
from .naming import plain


def rehearse(writer, disk):
    """The cast reads the pivotal lines out loud in order, without the synopsis."""
    a, o, x, y, z = (disk[k] for k in ("plan", "props", "one", "two", "three"))
    lead, friend = a["lead"], a["friend"]
    brief = {
        "story": a["brief"],
        "world": a["world"],
        "yourRole": a["you"],
        "otherPlayer": a["leadRole"],
        "witness": a["friendRole"],
        "tradition": a["custom"],
        "arrival": x["opening"],
        "note": x["letter"],
        "obstacle": x["gate"],
        "gesture": y["activity"],
        "you_said": y["quip"],
        "response": y["answer"],
        "inscription": {o["token"]: a["sign"]},
        "truth": a["turn"],
        "witnessAccount": z["show"],
        "confrontation": z["ask"],
    }
    # Exclude advice, examples and drafting notes. The actors must rely on
    # what their characters have seen, and on nothing else.
    pages = writer.write(
        "rehearsal",
        brief,
        f"""You're the dialogue writer of a critically acclaimed, very small adventure. Three actors are playing these scenes out loud. The draft above is too formal. Give their lines a final polish. In their shoes, what would YOU say? People can hesitate, change their mind, crack a joke when nervous. One of them is trying very hard to keep something to themselves. Let the listener do the work.
First person speech only. Treat the other speaker as YOU. No stage directions. No quotations from someone else, no labels.
You and {lead} meet at {o["places"]["meeting"]}. You've just done the gesture. Sharpen the joke, a moment unique to THESE two people. {lead} has not told you the truth yet. No hints about the news in these two lines!
Later, {lead} gives you a {o["token"]}. You show it to {friend}. Only you and {friend} are present. {lead} cannot hear this conversation. Your job is to make witnessAccount sound human in the fewest words possible. Keep the actual facts of the account. What does {friend} notice about the inscription? We must learn the full truth here. Only now do we go back to {lead}. Don't repeat what we heard. Give us a question and a straight answer, one specific thing they found hard to say. Give their answer a distinct voice. How little can you get away with? Use contractions where natural. No directions or stage business in dialogue.
No abstract emotions, no formal explanations, life lessons, metaphors, speeches, bargains or promises. Avoid 'silence', 'fear', 'felt' and 'weight'. People don't describe themselves like therapists. Follow the plot. Don't suggest new objects. Every spoken line must be short and easy to say, natural in this particular time and place.""",
        {
            "quip": "Your voice teasingly or wryly addressing them about the gesture. Under twelve words.",
            "answer": f"{lead} parries in their own way. Make it land. Under fourteen words.",
            "witness": f"Speak to the player. Name {lead} in THIRD PERSON, never speak as them. Reveal the exact truth about them, in {friend}'s own voice. How can you tell? Under 30 words.",
            "question": f"You speaking to {lead}, a few pointed words. Ask about the news.",
            "admission": f"{lead} answering you. A small, honest thing with a detail that goes right to the heart of this story. Under 22 words.",
        },
        temperature=0.78,
    )
    exchange = f"{y['activity']}\nYou say, {line(spoken(pages['quip']))} {says(lead, pages['answer'])}"
    show = says(friend, pages["witness"])
    reply = (
        f"You say, {line(spoken(pages['question']))} {says(lead, pages['admission'])}"
    )
    # Pick complete exchanges. Mixing a punchline with the wrong setup can
    # produce a perfectly grammatical answer to a completely different question.
    vote = writer.write(
        "casting_vote",
        {
            "brief": a["brief"],
            "leads": [a["leadRole"], a["friendRole"]],
            "known_facts": a["turn"],
            "evidence": {o["token"]: a["sign"]},
            "meeting": {"A": y["exchange"], "B": exchange},
            "discovery": {"A": [z["show"], z["ask"]], "B": [show, reply]},
        },
        f"""Pick the better take of each dialogue. Factual accuracy first, then voice. Real, concise spoken language. The gesture at the meeting must match the words. No disclosure of the news at that point. Later, {friend} tells us the news. Only the player is present. We return to {lead} for an honest answer. Eliminate a take if anyone speaks as the wrong person, changes pronouns, changes the facts, mentions a new object or would leave us confused about the truth. Choose the most natural, lively and intelligible take. Actors should sound like the people in the premise.""",
        {"meeting": ("A", "B"), "discovery": ("A", "B")},
        temperature=0.18,
    )
    if vote["meeting"] == "B":
        y.update(quip=pages["quip"], answer=pages["answer"], exchange=exchange)
    if vote["discovery"] == "B":
        z.update(show=show, ask=reply)


def discovery(writer, disk):
    a, o, y, z = (disk[k] for k in ("plan", "props", "two", "three"))
    lead, ally, token = a["lead"], a["friend"], o["token"]
    # Nothing from the rough draft of the conversation, especially not
    # a prop suggested before casting. Only the object the reader can see.
    scene = {
        "story": a["brief"],
        "world": a["world"],
        "listener_is_unnamed": a["you"],
        "about": a["leadRole"],
        "speaker": a["friendRole"],
        "custom": a["custom"],
        "earlier": y["exchange"],
        "what_i_show": y["present"],
        "what_the_witness_knows": a["turn"],
    }
    beat = {
        "first date": "We need to hear the actual job, where and when. A dream come true. The job offer and the difficulty of breaking the news are two separate things."
        if "abroad" in a["brief"].lower()
        else "Tell the listener why this person behaves the way they do. No job offer or invented news.",
        "reunion": "The witness knows who fixed what, and what it means to our family. Just say so. No technology or story about how they mended it.",
        "oath": "How do you know who's responsible? Name the oath and the people they've chosen to protect. No modern language.",
    }.get(a["focus"], "We must know exactly what the person did and why it matters.")
    truth = writer.write(
        "breaking_news",
        scene,
        f"""Spoken lines only. No stage directions or explanations. A listener with no name. Don't use speaker labels, quotes or your own name. Only what these people would actually say. No metaphors, speeches, talk of fate, judgement or fear. Use the rhythms of ordinary speech. Short words. In modern settings use contractions.
You are {ally}. I just showed you the {token}. You know the whole truth. {lead} isn't here. Tell me the news about {lead} simply. What tipped you off? No introductory words. No new facts, deaths, laws, objects, backstory or names. Use only what the witness knows. {beat}
Then the listener goes back to {lead}. {ally} isn't there. The listener asks {lead} a pointed question about the news. {lead} answers honestly. The decision is yet to come.""",
        {
            "witness": f"Address the unnamed listener. What made you recognise this {token}? Say {lead}'s name. Say what happened. Two or three very short sentences. No narration. 28 words.",
            "subject": "One important noun or place you just named. Just the word, the subject I should ask about.",
            "challenge": f"The listener's question to {lead} now. No more than 8 words.",
            "reply": f"{lead} answers the listener. Say I and YOU. One true admission with something specific you noticed. No clichés or abstractions. 20 words.",
        },
        temperature=0.73,
    )
    voice = spoken(truth["witness"])
    if (
        re.search(r"\b" + re.escape(lead) + r"\b", voice, re.I)
        and not re.search(r"\b" + re.escape(ally) + r"\b", voice, re.I)
        and not re.search(r"\b" + re.escape(lead) + r",", voice, re.I)
        and not re.search(r"\b" + re.escape(lead) + r"\b", truth["reply"], re.I)
        and not re.search(r"\b(?:says|said|mutters|admits)\b", voice)
    ):
        later = says(ally, voice)
        point = (
            f"You say, {line(spoken(truth['challenge']))} {says(lead, truth['reply'])}"
        )
        picks = writer.write(
            "reading",
            {
                **scene,
                "old": [z["show"], z["ask"]],
                "new": [later, point],
            },
            f"""Two drafts, old and new. Which dialogue lets us understand what_the_witness_knows most accurately? {ally} talks to the listener ABOUT {lead}. Then the listener asks {lead} a question and {lead} answers. Respect the cast, relationships, exact sign, and the truth above. No new facts or confusing changes of name or speaker. Prefer the new, more spoken version if it is faithful to the core of what happened. Choose old if the new version is confusing, contradicts the facts, makes a significant addition or omits key news.""",
            {"most_faithful": ("new", "old")},
            temperature=0.16,
        )
        if picks["most_faithful"] == "new":
            z.update(show=later, ask=point)
    # A witness referred to by name in both drafts belongs in narration.
    # Keep the actual news even if dialogue formatting ate a stage direction.
    speaker = f"{ally} says, "
    account = z["show"].removeprefix(speaker)
    if (
        not z["show"].startswith(speaker)
        or re.search(r"\b" + re.escape(ally) + r"\b", account, re.I)
        or re.search(r'(?:^"|, )' + re.escape(lead) + r"(?:,|[.!?])", account, re.I)
    ):
        z["show"] = (
            f"{ally} studies the {token} and tells you what happened.\n{a['turn']}"
        )
    # A revision can remove the topic the author proposed much earlier.
    reserved = {
        o["secret"].lower(),
        lead.lower(),
        ally.lower(),
        *(w.lower() for w in o["topics"].values()),
    }
    options = (
        plain(truth["subject"]).lower(),
        z["topic"],
        "truth",
        "news",
        "story",
        "past",
        "future",
        "decision",
    )
    for topic in options:
        if not re.fullmatch(r"[a-z][a-z' -]{1,23}", topic) or topic in reserved:
            continue
        if topic in options[2:] or re.search(
            r"\b" + re.escape(topic) + r"\b", z["show"], re.I
        ):
            z["topic"] = topic
            break
