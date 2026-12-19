"""Read the whole story before sending the final draft to the artist."""

import re
from .editing import core, line, says, spoken
from .outline import FINALS


def witness_line(ally, words):
    """Keep a witness's stage directions outside their own quotation."""
    if re.match(r"^" + re.escape(ally) + r"\s+(?!says\b|asks\b)\w+", words, re.I):
        return words
    return says(ally, words)


def tighten(writer, disk):
    # The author of the opening had no access to the endings. This editor
    # sees all three, to set up a payoff without foreclosing any choice.
    a, o, one, two, three, endings = (
        disk[k] for k in ("plan", "props", "one", "two", "three", "endings")
    )
    hero, ally = a["lead"], a["friend"]
    context = {
        **core(a),
        "time": a["label"],
        "arrival": o["places"]["arrival"],
        "before": a["opening"],
        "opening": one["opening"],
        "message": one["letter"],
        "obstacle": a["task"],
        "getting_in": one["opened"],
        "meeting": two["entrance"],
        "conversation": two["exchange"],
        "optional": two["confide"],
        "picture": two["reply"],
        "evidence": o["token"],
        "inscription": a["sign"],
        "news": a["turn"],
        "eye_witness": three["show"],
        "next_conversation": three["ask"],
        "choice": endings["dilemma"],
        "alternative_futures": {k: endings[k]["epilogue"] for k in FINALS},
    }
    script = writer.write(
        "read_through",
        context,
        f"""You're the story editor, reading the play from start to finish. Fix any drift away from what was asked for in the brief, especially the first few sentences. Time, relationship, place, motivation. A physical detail or joke late in the story should pay off something we see early. No stock phrases, explanations of emotions, or unexpected extra objects. Let every sentence do a job. Plain idiomatic English.
At the start you are alone. Set up the immediate problem without giving away anything that comes later. Don't act on behalf of the reader. Nothing is fixed yet. Keep the mystery alive.
Later the obstacle is behind you. You meet {hero} at {o["places"]["meeting"]}, have the conversation above and ask about a picture. {hero} offers you a {o["token"]}. You carry it alone to {ally} who recognizes the inscription. Only THEN do you hear the news. Return to {hero} at the very SAME place. Nobody moves except you. No choices until after that.
Second person present, name the other people, never name the protagonist. For spoken lines give the words alone. Contractions in modern dialogue. People speak in their own voices. No grand declarations or talk of fate, judgment, silence, weight or fear. When the truth comes out, people can fumble. Be concrete. For instance, instead of 'I feared ruining everything' try 'I had the whole speech ready. Then you gave me that hat.' Invent your own.""",
        {
            "setup": f"Your first line. Keep the specific facts and the cause of the situation in this sentence: {a['occasion']} Use YOU. No names for you. 20 words.",
            "opening": "Continue from that first line. Without repeating it, show us the very first sign of trouble, up close. One or two short sentences, no dialogue or resolutions. 17 words.",
            "item": f"When examining the {o['item']}, a telling physical detail. Exactly how is this good for getting past {o['keeper']} tonight? No other information. 12 words.",
            "entrance": f"You meet {hero} face to face. Name {hero} and your exact relationship, including their species if relevant. Show us a physical gesture of recognition. 18 words.",
            "memory": f"After your question about the {o['topics']['true']}, what does {hero} say to you? A vivid small moment from their life that explains why the picture is special. Do not reveal the news. 25 words.",
            "keepsake": f"Describe only the {o['token']} when examined. Include the precise inscription {a['sign']}. A single sentence. No scene or action.",
            "carry": f"A natural request from {hero} in their own words. Ask you to show the {o['token']} to {ally}, for a believable reason. Name both. 15 words.",
            "discovery": f"Direct speech. {ally} recognizes the {o['token']}. Give just their words to you. Explain the inscription and reveal the exact news about {hero} in everyday words. How does {ally} know? {hero} is still waiting for YOU to return. 35 words.",
            "question": f"Back with {hero}. You ask them about {three['topic']}. A pointed question in your own words. Under nine words.",
            "reply": f"How does {hero} respond to you? A personal admission. Make an earlier detail take on new meaning. No further requests. 24 words.",
        },
        temperature=0.61,
    )
    opening = script["setup"] + " " + script["opening"]
    if a["focus"] == "first date" and "first date" not in opening.lower():
        opening = "Your first date. " + opening
    year = re.search(r"\b(?:19|20)[0-9]{2}\b", a["brief"])
    if year and year.group() not in opening:
        opening = year.group() + ". " + opening
    one["opening"] = opening
    one["item"] = script["item"]
    if a["focus"] == "oath":
        one["letter"] += "\n" + a["custom"]
    two["entrance"] = script["entrance"]
    two["reply"] = says(hero, script["memory"])
    two["present"] = script["keepsake"]
    if a["sign"].lower() not in two["present"].lower():
        two["present"] += " A mark on the back. " + line(a["sign"])
    for request in (script["carry"], two["carry"].removeprefix(hero + " says, ")):
        if all(
            w.lower() in request.lower() for w in (o["token"], ally)
        ) and not re.search(r"\b" + re.escape(hero) + r"\b", request):
            two["carry"] = says(hero, request)
            break
    else:
        two["carry"] = says(
            hero,
            f"Could you show the {o['token']} to {ally}? I'd like to know what they think.",
        )
    three["show"] = witness_line(ally, script["discovery"])
    three["ask"] = (
        f"You say, {line(spoken(script['question']))} {says(hero, script['reply'])}"
    )
    if a["device"] in ("security camera", "photo booth", "projection room"):
        reprise(writer, disk)


def reprise(writer, disk):
    # These devices can show a moment from BEFORE the encounter. Force the
    # timeline here so the evidence cannot appear to be in two places at once.
    a, o, two, three = (disk[k] for k in ("plan", "props", "two", "three"))
    hero = a["lead"]
    scene = {
        "security camera": "The footage shows what they did outside for several minutes before knocking. Something tender, funny or awkward. Rehearsing a speech perhaps.",
        "photo booth": "On the strip there is an extra picture of them alone, taken earlier. The picture mirrors what you just did together.",
        "projection room": "An earlier, recorded scene seen in a surprising new light.",
    }[a["device"]]
    result = writer.write(
        "second_look",
        dict(
            place=a["world"],
            person=hero,
            relationship=a["leadRole"],
            shared=two["exchange"],
            news=three["show"],
            theirAnswer=three["ask"],
        ),
        f"""We have already met {hero}. We know the news and had a frank talk. Now an earlier moment at the {a["device"]} comes to light. {scene} Make this the moment we understand how much they care. Close observation and one telling detail. No new objects, names, errands, clues or instructions. The player goes to the {a["device"]} alone.""",
        {
            "request": f"What does {hero} say to make us go look? Their words alone. Mention the {a['device']}. A very short line, no spoilers.",
            "image": f"As you {o['secondVerb']} the {o['signal']}, what EXACTLY do you see {hero} doing in that earlier image? One physical gesture that changes everything. No interpretation or dialogue, 24 words.",
        },
        temperature=0.75,
    )
    three["order"] = line(spoken(result["request"]))
    surface = {
        "security camera": "The recording plays.",
        "photo booth": "The strip slides out. One extra picture.",
        "projection room": "The film flickers into life.",
    }
    three["second"] = surface[a["device"]] + " " + result["image"]


def label_choices(writer, disk):
    """Explain the actual three futures before asking for a commitment."""
    a, o, endings = disk["plan"], disk["props"], disk["endings"]
    context = {
        **core(a),
        "news": disk["three"]["show"],
        "conversation": disk["three"]["ask"],
        "evidence": disk["three"]["second"],
        "decision": endings["dilemma"],
        "outcomes": {
            k: dict(
                command=a[k]["command"],
                action=endings[k]["action"],
                outcome=endings[k]["epilogue"],
            )
            for k in FINALS
        },
    }
    compact = writer.write(
        "choice_labels",
        context,
        f"""Read the end of this game. We're at {o["places"]["finale"]} just after the conversation. We've done everything except make our decision. We find a {o["decision"]}. Before committing, the reader must know what they are doing and what they are giving up in EACH of the three outcomes. Find the actual trade-off in those outcomes. Explain it using the fewest possible words. Verbs. Be specific. Give the benefit first, then the price. What would one person say to another? No clichés, abstract nouns or moral judgements. No invented outcomes. No numbering or instructions.
Examples from other games:
'See your sister. Miss the audition.'
'Save his reputation, lose your only proof.'
'A perfect goodbye. No promises.'""",
        {
            "arrival": f"Name the {o['decision']}. Where do you see it? One arresting detail, 12 words. No metaphors.",
            "deadline": f"Actual words of the {o['decision']}. What forces us to choose tonight? Be clear who is speaking. No instructions. 18 words.",
            **{k: "Gain and loss, 9 words or fewer." for k in FINALS},
        },
        temperature=0.54,
    )
    endings["arrival"] = compact["arrival"]
    endings["dilemma"] = line(compact["deadline"])
    for k in FINALS:
        phrase = compact[k].strip('" ')
        if phrase and len(phrase) <= max(72, len(a[k]["price"])):
            a[k]["price"] = phrase
