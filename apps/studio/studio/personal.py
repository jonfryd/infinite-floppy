"""Write the optional exchange independently from the events it must not reveal."""

import re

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
    tone = (
        "Keep all three replies kind. Tease the situation, never the person. No insults, sadness or rejection. "
        if a["focus"] == "first date"
        else ""
    )
    letters = writer.write(
        "echoes",
        {
            "setting": a["world"],
            "cast": y["entrance"],
            "confidence": y["confide"],
            "choices": {k: (a[k]["command"], a[k]["price"]) for k in FINALS},
        },
        tone
        + f"""A short flashback after the ending: the narrator remembers {lead}'s last words to them, just as their choice was made. Reward the player for having shared their confidence. {lead} remembers one detail of that exact little story and brings it up in a new light. Reach back to what they actually said to each other. A warm, sly or aching line that works as a private joke. The same personal reference lands differently in three alternate futures. No props changing hands, actions, advice or moral. Even after a tragic outcome the memory of that conversation is with us. Real, simple words anyone could say without sounding like a poet. No speaker labels, quotes or descriptions. Use contractions in contemporary English.""",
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


def icebreaker(writer, disk):
    """Let the two speakers react to the same small detail, before the news breaks."""
    a, o, x, y = (disk[k] for k in ("plan", "props", "one", "two"))
    lead, ally, topic = a["lead"], a["friend"], o["secret"]
    message = {
        "genre": a["genre"],
        "reader": a["you"],
        "tonight": x["opening"],
        "witness": x["ally"],
        "writer": y["entrance"],
    }
    take = writer.write(
        "icebreaker",
        message,
        f"""Write a small story, just three very short lines of dialogue in a realistic romantic comedy. Two adults on a first date.
{lead} has left a short message for the reader, before either has arrived. They're nervous, trying to make a good impression. It's a note to make someone smile. It MUST include the ordinary word '{topic}'. Work it in literally and simply. Not a grand romantic gesture, not a punchline. One small, convincing personal detail. Nothing dramatic, surreal, tragic or scary. Absolutely no jokes comparing people with objects, no metaphors, no invented properties of things. They are strangers: no past dates, no touching, no love declarations.
Then write two separate short replies, as if to different questions.
One is also {lead}, speaking directly to the reader about that same detail. Give us one more small thing that happened with that {topic}. Keep it grounded. Don't explain the joke.
The other is a different person, {ally}, who is shown just the original message by the reader. {ally} is delighted for the reader and can tell the writer {lead} has a crush on them. Give them one real sounding, short, teasing reaction. Address the reader as you. Keep it about the reader's reaction, nothing more. No new facts.
Spoken lines only. Under 12 words per line. Use contractions. No stage directions, quotes, greetings, names, explanations, or actions outside what one person could actually tell another. No extra people, news, errands or orders.""",
        {
            "message": f"From {lead}, first person. Include '{topic}' exactly. Short enough to scribble on a matchbook.",
            "reply": f"Also {lead}, first person. One revealing detail. Ten words.",
            "guess": f"{ally} to you. You're grinning. A quick reaction, just five or six words. Start with You.",
        },
        temperature=0.68,
    )
    note, reply, guess = (spoken(take[k]) for k in ("message", "reply", "guess"))
    # This noun is a real parser topic. Keep the existing exchange intact
    # when the new one would lose the hook or imply a relationship.
    if not re.search(r"\b" + re.escape(topic) + r"\b", note, re.I):
        return
    if not all(0 < len(s) <= 144 for s in (note, reply, guess)) or re.search(
        r"\b(?:we|us|our|love|again|anniversary|remember|miss you)\b",
        note + " " + reply,
        re.I,
    ):
        return
    x["letter"] = line(note)
    y["wonder"] = says(lead, reply)
    x["ask"] = says(ally, guess)


def align_date_dialogue(writer, disk):
    """Repair a contradictory reference in the witness's optional dialogue.

    Follow explicit dialogue. Never infer pronouns from a name, job or portrait.
    Give the editor only the affected lines, so it can't leak the later news.
    """
    plan, opening = disk["plan"], disk["one"]
    references = (r"\b(?:he|him|his|himself)\b", r"\b(?:she|her|hers|herself)\b")

    def mentioned(words):
        return {p for p in references if re.search(p, words, re.I)}

    notes = [
        mentioned(plan.get(field, ""))
        for field in ("leadRole", "scene", "turn", "activity", "memory")
    ]
    consistent = set().union(*notes)
    if len(consistent) != 1 or sum(bool(note) for note in notes) < 2:
        return
    lines = {}
    for key in ("talk", "ask", "friendMemory"):
        used = mentioned(opening[key])
        if used and used.isdisjoint(consistent):
            lines[key] = opening[key]
    if not lines:
        return
    lead, ally = plan["lead"], plan["friend"]
    name = re.compile(r"\b" + re.escape(lead) + r"\b", re.I)

    forms = "he/him/his" if references[0] in consistent else "she/her/hers"

    def verify(take):
        for key, text in take.items():
            if mentioned(text) - consistent or len(name.findall(text)) > 1:
                raise ValueError(f"{key}: {lead} uses {forms}. Don't repeat the name.")

    corrected = writer.write(
        "witness_names",
        lines,
        f"""Correct the pronouns in each line. These lines are spoken by {ally} to you, about your date {lead}. The rest of the script uses {forms} for {lead}. Keep all other words exactly as spoken, including I and you. Preserve every detail. Don't add facts or other people. Never repeat the name. No quote marks, speaker labels or stage directions.""",
        {k: f"{ally}'s exact spoken words about {lead}, using {forms}." for k in lines},
        check=verify,
        temperature=0.25,
    )
    for key, words in corrected.items():
        opening[key] = says(ally, words)
