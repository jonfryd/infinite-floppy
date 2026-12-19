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
    plan, props = disk["plan"], disk["props"]
    p = props["places"]
    one, two, three = (disk[k] for k in ("one", "two", "three"))
    lead, friend = plan["lead"], plan["friend"]
    context = {
        k: plan[k]
        for k in (
            "brief",
            "world",
            "you",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "spark",
            "turn",
            "dilemma",
        )
    }
    context.update(
        arrival=one["opening"],
        message=one["letter"],
        greeting=one["talk"],
        encounter=[two[k] for k in ("invitation", "exchange", "reply", "present")],
        reveal=three["show"],
        later=three["second"],
    )
    # The scene writers have limited knowledge to avoid leaking upcoming events.
    # This pass can see the actual words used by all three of them.
    revised = writer.write(
        "script_edit",
        context,
        f"""Edit the dialogue and narration across these finished scenes. Fix contradictions, make the revelation land and the brief come alive. Use a real conversational voice with rhythm and contractions. No phrases like 'the truth', 'it all makes sense', 'the weight of', 'more than just', 'not just' or 'a symbol'. Make the moment specific. A joke should actually be funny. Use the existing names and props below and the exact circumstances in the brief, which outrank everything else. The order of events below is fixed. Keep it short. Give the reader an active role. All speech is plain spoken words, no quotes, labels or narration.
You arrive alone at {p["arrival"]}. You don't know what's really going on yet. After exploring, you meet {lead} in {p["meeting"]}. After your encounter, you take the {props["token"]} to {friend} at {p["square"]}. Only then should you learn the news. Nobody needs to find {lead} anymore. {lead} stays there until the ending and {friend} is only ever at {p["square"]}. No one follows you. No other tasks, people or travel.""",
        {
            "opening": f"Set the hook. Who are you? Where and when? Make the first scene unforgettable. Include the {props['letter']} by name, still unread. No spoilers. 38 words.",
            "letter": f"The exact text of the {props['letter']}. Mention {props['secret']}. Something easily misread, hinting at the reveal without naming it. No directives except to meet {lead}. Sign it. 22 words.",
            "talk": f"{friend}'s own words. First impression, a meaningful comment about {lead} that sounds different in retrospect. No instructions. 18 words.",
            "ask": f"{friend}'s own words about {props['secret']}. A different telling detail. Still avoid the reveal. 20 words.",
            "carry": f"{lead} puts the {props['token']} in your hand. Their exact request for you to SHOW it to {friend}. Include the reason. 18 words.",
            "show": f"Now {friend} sees the {props['token']}. What they actually say. They recognize it. How? Explain the revelation in the brief EXACTLY. Tell us what the {props['letter']} really meant. Make it emotional. 45-60 words.",
        },
        temperature=0.67,
    )
    one.update(
        opening=revised["opening"],
        letter=line(revised["letter"]),
        talk=says(friend, revised["talk"]),
        ask=says(friend, revised["ask"]),
    )
    two["carry"] = says(lead, revised["carry"])
    three["show"] = says(friend, revised["show"])
    operations(writer, disk)


def operations(writer, disk):
    a, o = disk["plan"], disk["props"]
    p = o["places"]
    three = disk["three"]
    revised = writer.write(
        "causality",
        {
            "premise": a["brief"],
            "setting": a["world"],
            "role": a["you"],
            "news": three["show"],
            "situation": a["dilemma"],
            "first_draft": [a["reason"], a["testReason"]],
            "actions": a["sequence"],
        },
        f"""Fix the physical logic of the last scenes and write the text the player sees. The player has just met {a["lead"]} and shown the {o["token"]} to {a["friend"]}. Everyone is safe, nobody has to find or meet anyone. {a["friend"]} tells you WHY to use the {a["device"]} to learn the location of the {o["decision"]}. 
You will then go ALONE to {p["stage"]} and use the {a["device"]} there. It operates independently of all other challenges. You need NO other objects or knowledge. It points you to {p["trial"]}, where solving the {a["trial"]} on the {o["test"]} lets you go to {p["finale"]} to read the {o["decision"]}. You have no tools, key, or assistance. Use the real actions from the fields. No directions or explanations of the {a["trial"]} problem. Every line after 'order' is narration in second person present, no dialogue or quotes.""",
        {
            "order": f"{a['friend']}'s exact spoken words. Name the {a['device']}. Explain WHY you need it now. No instructions, no speaker tag. 18 words.",
            "stage": f"One sentence with the {o['proof']}, {o['instrument']} and {o['signal']} at {p['stage']}. Mention all three by name. 16 words.",
            "proof": f"The {o['proof']} hints at the correct order. Explain the practical reason why {o['firstVerb']} must precede {o['secondVerb']}. A simple physical fact, 18 words.",
            "first": f"You {o['firstVerb']} the {o['instrument']}. Immediate sensory result, one sentence. 13 words.",
            "second": f"You {o['secondVerb']} the {o['signal']}. Show how that reveals why you need to go to {p['trial']}. No one else is here. 25 words.",
            "trial": f"One sentence explaining why the {o['test']} is in the way of going to {p['finale']}. Name the {o['test']}.",
            "instruction": f"A tactile detail when examining the {o['test']}. No symbols, numbers, commands or other objects. 12 words.",
            "solved": f"The {o['test']} gives way. You now have a clear path to {p['finale']}. You have not read or seen the {o['decision']} yet. 12 words.",
        },
        temperature=0.46,
    )
    revised["order"] = line(revised["order"])
    three.update(revised)
