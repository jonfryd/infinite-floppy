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
        )
    }
    context.update(
        opening=one["opening"],
        object=two["present"],
        message=one["letter"],
        encounter=two["exchange"],
        account=three["show"],
    )
    # The scene writers have limited knowledge to avoid leaking upcoming events.
    # This pass can read the words of both characters and the opening message.
    revised = writer.write(
        "script_edit",
        context,
        f"""You're doing a dialogue edit. Get the events in order. Fix timing errors. Keep the news in the brief, exactly. Never add deaths, journeys or new characters. We don't know what's going on at first. We think the opening {o["letter"]} means one thing. After meeting {lead} we take the {o["token"]} to {friend} and only then do we understand. Make that revelation the one requested in the brief, without adding any subplots. Stick to the brief even if the current account has drifted. Don't direct us to meet {lead} again.
What would actual people say? Some might get cross, be foolish, make a joke, or put their foot in it. All speech is the exact words alone. No quotes, names of speakers or narration.""",
        {
            "letter": f"Rewrite the original {o['letter']} to leave a very specific detail which will pay off in the reveal. Mention {o['secret']}. Keep it ambiguous. 18 words.",
            "talk": f"{friend}'s own words on meeting you. A comment about {lead} that sounds different in retrospect. No instructions. 18 words.",
            "carry": f"{lead} puts the {o['token']} in your hand. Their request to SHOW it to {friend}. Include the reason. 18 words.",
            "show": f"{friend} sees the {o['token']}. What they actually say. They recognize it. How? Explain the revelation in the brief. Refer back to the exact detail in the message. Give us a little shock. Echo the precise news from the pitch including the job or occupation if given. No instructions. 42 words.",
        },
        temperature=0.76,
    )
    one.update(letter=line(revised["letter"]), talk=says(friend, revised["talk"]))
    two["carry"] = says(lead, revised["carry"])
    three["show"] = says(friend, revised["show"])
