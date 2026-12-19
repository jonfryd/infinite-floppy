"""Edit key lines in the order a player encounters them, before staging the art."""

import re


def line(words):
    words = words.strip(' "')
    if words and words[-1] not in ".!?…":
        words += "."
    return '"' + words + '"'


def says(person, words):
    text = re.sub(
        r"^" + re.escape(person) + r"(?: says| asks)?[:,] *", "", words, flags=re.I
    )
    return f"{person} says, {line(text)}"


def fair_clue(writer, a, o, dialogue):
    """The first clue must leave a deduction to make. Keep explicit solutions for HINT."""
    topics = o["topics"]
    answer = topics["true"]
    pattern = re.compile(r"\b" + re.escape(answer) + r"(?:s|es)?\b", re.I)

    def check(data):
        if pattern.search(data["clue"]):
            raise ValueError(
                f"Omit the word {answer}. Describe a unique physical trait instead."
            )

    if pattern.search(dialogue["clue"]):
        dialogue.update(
            writer.write(
                "clue",
                {"picture": answer, "alternatives": [topics["other"], topics["last"]]},
                """Describe the picture so someone could pick it out of three. Never name it. Give one short, unmistakable physical detail like 'the one with eight legs' or 'the one that rings on the hour'. Avoid the words in the answer.""",
                {
                    "clue": f"{a['lead']} asks you to look at the {o['souvenir']} and describes one feature of the picture. Spoken words only."
                },
                check=check,
                temperature=0.6,
            )
        )
    if o["souvenir"].lower() not in dialogue["clue"].lower():
        dialogue["clue"] = f"Look at the {o['souvenir']}. " + dialogue["clue"]


def polish(writer, disk):
    a, o, one, two, three = (disk[k] for k in ("plan", "props", "one", "two", "three"))
    lead, friend = a["lead"], a["friend"]
    context = {
        k: a[k]
        for k in (
            "brief",
            "direction",
            "world",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "you",
            "turn",
            "occasion",
            "sign",
            "scene",
        )
    }
    context.update(
        message_from_lead=one["letter"],
        suggested_opening=one["opening"],
        encounter=two["exchange"],
        recognition=three["show"],
        object=two["present"],
    )
    # Write the spine in one pass so each line can build on what was actually said.
    revised = writer.write(
        "script_edit",
        context,
        f"""You're the final screenwriter. Dramatic, simple, terse. The brief is the truth, even if some of the suggestions don't fit. The revelation IS the central news of this brief. Deliver every promise of the brief. Keep the two characters very different. No new names or subplots. The main character is always 'you'. Write the following small scenes in sequence.
1. At {o["places"]["arrival"]}, you are alone. We have no context beyond the title. Start right in the action at the very start of the brief. Make the situation, period and occasion clear. We need to know why we are here. A sentence or two with an odd tactile detail to pull us in. A {o["letter"]} from {lead} that sounds innocent for now.
2. On the way you talk to {friend}. Their comment works both before and after the meeting.
3. At {o["places"]["meeting"]}, {lead} and you finally meet. A comic or dramatic set piece SPECIFICALLY requested in the brief, complete with very particular dialogue. Show what you both do, here and now. Take a risk. If funny, make it really funny. If ancient, make us believe in the world and its laws. A real, intimate detail, like recognizing a relative by the way they tie their shoes.
4. After the puzzle, {lead} asks you to show their {o["token"]} to {friend}. Later you do. {friend} recognizes it and reveals what {lead} couldn't tell you. Pay off the {o["letter"]}. Do not ask the reader to do anything else. Avoid talking to {lead} here, they're in a different room.
The voice fields are ONLY the words a person spoke, without quote marks, stage directions or speaker names. Let them stumble and interrupt. Don't talk like an assistant. Here's an example of a tiny exchange in another game:
"action": "He moves sideways. You move the same way. You do it again. The coffin is getting very heavy.",
"you_say": "How long have you been a professional?",
"they_reply": "What's the time?" 
Invent your own. No commentary or explanations.""",
        {
            "opening": "State the occasion clearly. Who are you and why are you alone? Name your role. Tell us the problem and who you are expecting. Begin with the brief, second person present. 36 words.",
            "letter": f"The actual {o['letter']} from {lead}. A striking detail. Mention {o['secret']}. Keep it ambiguous. 14 words.",
            "talk": f"{friend}'s voice. A playful or pointed comment about {lead} that sounds different in retrospect. No instructions. 14 words.",
            "entrance": f"You recognize {lead}. Include their name, species, relationship to you, clothing and the first thing you see them doing. 20 words.",
            "action": "What you do together. Make the situation specific to this brief. ONE small memorable incident. Show the physical comedy or drama. No speech. 25 words.",
            "you_say": "Your voice. A short witty, barbed or tender comment on it.",
            "they_reply": f"{lead}'s immediate reply in their own voice. Punchline or moment of recognition.",
            "carry": f"{lead}'s voice. Ask you to SHOW the {o['token']} to {friend}. Make it sound casual and plausible. 14 words.",
            "show": f"Narration. {friend} recognizes the {o['token']}. A tiny telling detail. One sentence. No dialogue.",
        },
        temperature=0.82,
    )
    one.update(
        opening=revised["opening"],
        letter=line(revised["letter"]),
        talk=says(friend, revised["talk"]),
    )
    two.update(
        entrance=revised["entrance"],
        activity=revised["action"],
        quip=revised["you_say"],
        answer=revised["they_reply"],
    )
    two["exchange"] = (
        f"{two['activity']}\nYou say, {line(two['quip'])} {says(lead, two['answer'])}"
    )
    two["carry"] = says(lead, revised["carry"])
    news = writer.write(
        "recognition",
        {
            "brief": a["brief"],
            "evidence": o["token"],
            "owner": lead,
            "detail": a["sign"],
            "theTruth": a["turn"],
            "earlierMessage": one["letter"],
            "speaker": friend,
            "speakerRole": a["friendRole"],
        },
        f"""You're {friend}. A stranger just showed you an object belonging to {lead}. You know the truth. Tell the stranger what {lead} has done. Name {lead} in the third person. Explain theTruth in full including any place or job. Give the tiny detail which convinced you. Link it to the earlier message. The stranger has done nothing. {lead} is absent.
Keep it human. For example, 'Wait. They only put a red stripe on those when the runner drops out. Bram's knee has gone again. That's why he kept asking about the lift.' Invent your own. No commentary or quotes.""",
        {
            "words": f"One line of dialogue. Say exactly what happened to {lead}, and why. Include the name {lead}. 30 to 42 words."
        },
        temperature=0.56,
    )
    three["show"] = revised["show"] + " " + says(friend, news["words"])
