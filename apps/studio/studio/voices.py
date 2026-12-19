"""Try the encounter as spoken dialogue, then check it against the scene."""

from .editing import spoken, line, says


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
