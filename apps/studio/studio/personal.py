"""Write the optional exchange independently from the events it must not reveal."""

import re

from .editing import spoken, line, says, respond
from .outline import FINALS
from .perspective import trail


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
    context["tone"] = a["direction"]
    private = writer.write(
        "confidence",
        context,
        f"""You're writing a small, optional moment between these two people. Respect the tone, the time available and how well they know each other.
Earlier, {lead} left a message about {subject}. You are speaker A. Tell {lead} a story the message reminded you of, a small thing in your OWN past that you wouldn't tell most people. It's about you, not them. A specific, very short memory that fits the moment and the urgency of the task. This could be a trick you learned, a doubt you share, a private joke. No injury or danger. Nothing about jobs, plans, leaving or any events from today. Don't assume you've met before unless the setting says so. Don't draw a moral. Speak the actual words you'd say in this situation. Give the other person an equally short, kind or teasing reply addressed to you.
Example from another setting:
"I hid in the back row my whole first year. That's why I know every word of your part."
"Better than I do, then."
Another example:
"Once, I spent a whole day making soup for a boy. He said it was fine."
"Give me his address."
Invent your own. No poetry, symbolism, grand statements or advice. Never define what something means. Write only the spoken words, no speaker names or narration. Let them sound like ordinary people. Use contractions in contemporary English.""",
        {
            "confession": f"A small mistake you made learning to move or find your way in this environment. A fond memory prompted by {subject}. First person, past tense. 17 words."
            if trail(a)
            else f"You, speaker A, a short memory prompted by {subject}. First person, past tense. 22 words.",
            "reply": f"{lead} to you. Five or six words. Make it land.",
            "aside": f"If asked about {subject} INSTEAD of hearing this confidence, what does {lead} say about their original message? No reference to the confession. Under 15 words.",
            "guess": f"If we separately ask {ally} about {subject}, what is their guess about the message? They know nothing else. Under 16 words.",
        },
        temperature=0.82,
    )
    y["trust"] = spoken(private["confession"])
    y["confide"] = f"{respond(a, y['trust'])}\n{says(lead, private['reply'], a)}"
    y["wonder"] = says(lead, private["aside"], a)
    x["ask"] = says(ally, private["guess"], a)


def echoes(writer, disk):
    a, y, e = (disk[k] for k in ("plan", "two", "endings"))
    lead = a["lead"]
    letters = writer.write(
        "echoes",
        {
            "setting": a["world"],
            "tone": a["direction"],
            "cast": y["entrance"],
            "confidence": y["confide"],
            "choices": {k: (a[k]["command"], e[k]["epilogue"]) for k in FINALS},
        },
        f"""A short flashback after the ending: the narrator remembers {lead}'s last words to them, just as their choice was made. Reward the player for having shared their confidence. {lead} remembers one detail of that exact little story and brings it up in a new light. Reach back to what they actually said to each other. One kind, personal reply grounded in this exchange. Do not insult the speaker or contradict the ending. The same personal reference lands differently in three alternate futures. No props changing hands, actions, advice or moral. Even after a tragic outcome the memory of that conversation is with us. Real, simple words anyone could say without sounding like a poet. No speaker labels, quotes or descriptions. Use contractions in contemporary English.""",
        {
            k: f"A personal, kind remark by {lead} about your old mistake, as you {a[k]['command'].lower()}. Don't suggest the memory caused this ending. Under twelve words."
            if trail(a)
            else f"{lead}'s own words at the moment you choose to {a[k]['command'].lower()}. A fresh response to your confidence. Under twelve words."
            for k in FINALS
        },
        temperature=0.73,
    )
    for k in FINALS:
        words = line(spoken(letters[k]))
        e[k]["callback"] = (
            f"You remember {lead}'s words at the moment you chose. " + words
        )


def align_dialogue(writer, disk):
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
        for field in ("leadRole", "scene", "confirmation", "activity", "memory")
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
        f"""Correct the pronouns in each line. These lines are spoken by {ally} to you, about {lead}. The rest of the script uses {forms} for {lead}. Keep all other words exactly as spoken, including I and you. Preserve every detail. Don't add facts or other people. Never repeat the name. No quote marks, speaker labels or stage directions.""",
        {k: f"{ally}'s exact spoken words about {lead}, using {forms}." for k in lines},
        check=verify,
        temperature=0.25,
    )
    for key, words in corrected.items():
        opening[key] = says(ally, words, plan)
