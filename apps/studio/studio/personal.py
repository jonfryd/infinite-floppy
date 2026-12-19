"""Write the optional exchange independently from the events it must not reveal."""

from .editing import spoken, line, says
from .outline import FINALS


def personal(writer, disk):
    a, o, x, y = (disk[k] for k in ("plan", "props", "one", "two"))
    lead, ally, subject = a["lead"], a["friend"], o["secret"]
    # No brief, lead's biography, news or endings. These are all available to
    # a reader BEFORE any revelation. Neither speaker can assume it is known.
    context = {
        "setting": a["world"],
        "occasion": x["opening"],
        "role_of_speaker_A": a["you"],
        "role_of_speaker_B": y["entrance"],
        "message_from_B": x["letter"].splitlines()[0],
    }
    beat = {
        "first date": "It's your first date. Nervous humour. What embarrassing thing would let your guard down? No shared past or future plans.",
        "reunion": "The visitor wrote it before arriving. You are the one staying at home. Respect the exact relationship. Don't invent a shared history.",
        "oath": "Loyalty after a lifetime together. The keeper speaks first, the oathbreaker second. Neither of you knows what to do yet. An old story worth remembering in this moment of grief. No comedy.",
    }.get(a["focus"], "A moment of vulnerability even in a crisis. No new events.")
    private = writer.write(
        "confidence",
        context,
        f"""You're writing a small, optional moment between these two people. {beat}
Earlier, {lead} left a message about {subject}. You are speaker A. Tell {lead} a story the message reminded you of, a small thing in your OWN past that you wouldn't tell most people. It's about you, not them. A true-sounding, specific, very short anecdote. No injury or danger. Nothing about jobs, plans, leaving or any events from today. Don't assume you've met before unless the setting says so. Don't draw a moral. Speak the actual words you'd say in this situation. Give the other person an equally short, kind or teasing reply addressed to you.
Example from another setting:
"I hid in the back row my whole first year. That's why I know every word of your part."
"Better than I do, then."
Another example:
"Once, I spent a whole day making soup for a boy. He said it was fine."
"Give me his address."
Invent your own. No poetry, symbolism, grand statements or advice. Never define what something means. Write only the spoken words, no speaker names or narration. Let them sound like ordinary people. Use contractions in contemporary English.""",
        {
            "confession": f"You, speaker A, a short memory prompted by {subject}. First person, past tense. 22 words.",
            "reply": f"{lead} to you. Five or six words. Make it land.",
            "aside": f"If asked about {subject} INSTEAD of hearing this confidence, what does {lead} say about their original message? No reference to the confession. Under 15 words.",
            "guess": f"If we separately ask {ally} about {subject}, what is their guess about the message? They know nothing else. Under 16 words.",
        },
        temperature=0.82,
    )
    if a["meeting"] == "investigate" and subject.lower() not in y["invitation"].lower():
        y["invitation"] = says(
            lead, f"Did you get my {o['letter']}? I wasn't sure you'd see it."
        )
    y["trust"] = spoken(private["confession"])
    y["confide"] = f"You say, {line(y['trust'])}\n{says(lead, private['reply'])}"
    y["wonder"] = says(lead, private["aside"])
    x["ask"] = says(ally, private["guess"])
    echoes(writer, disk)


def echoes(writer, disk):
    a, y, e = (disk[k] for k in ("plan", "two", "endings"))
    lead = a["lead"]
    letters = writer.write(
        "echoes",
        {
            "setting": a["world"],
            "cast": y["entrance"],
            "confidence": y["confide"],
            "choices": {k: (a[k]["command"], a[k]["price"]) for k in FINALS},
        },
        f"""A short flashback after the ending: the narrator remembers {lead}'s last words to them, just as their choice was made. Reward the player for having shared their confidence. {lead} remembers one detail of that exact little story and brings it up in a new light. Reach back to what they actually said to each other. A warm, sly or aching line that works as a private joke. The same personal reference lands differently in three alternate futures. No props changing hands, actions, advice or moral. Even after a tragic outcome the memory of that conversation is with us. Real, simple words anyone could say without sounding like a poet. No speaker labels, quotes or descriptions. Use contractions in contemporary English.""",
        {
            k: f"{lead}'s own words at the moment you choose to {a[k]['command'].lower()}. A fresh response to your confidence. Under twelve words."
            for k in FINALS
        },
        temperature=0.73,
    )
    for k in FINALS:
        words = line(spoken(letters[k]))
        e[k]["callback"] = (
            f"You remember {lead}'s words at the moment you chose. " + words
        )
