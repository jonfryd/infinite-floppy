"""Read the whole story before sending the final draft to the artist."""

import re
from .continuity import STAKES
from .editing import core, line, says, spoken
from .outline import FINALS


def reminisce(person, words):
    """A third-person recollection belongs to the narrator."""
    action = re.match(
        r"^(?:he|she|they)\s+((?:recall|remember|explain|recount|describe|reminisce|tell|share)s?\b.*)",
        words,
        re.I,
    )
    if action:
        verb, _, line = action[1].partition(" ")
        return f"{person} {verb.removesuffix('s')}s {line}"
    return says(person, words)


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
        "who_you_are": a["you"],
        "occasion": a["occasion"],
        "arrival": o["places"]["arrival"],
        "before": a["opening"],
        "opening": one["opening"],
        "message": one["letter"],
        "obstacle": a["task"],
        "getting_in": one["opened"],
        "tool": o["item"],
        "need": one["request"],
        "meeting": two["entrance"],
        "conversation": two["exchange"],
        "optional": two["confide"],
        "picture": two["reply"],
        "evidence": o["token"],
        "inscription": a["sign"],
        "earlier_question": two["invitation"],
        "news": a["turn"],
        "eye_witness": three["show"],
        "next_conversation": three["ask"],
        "choice": endings["dilemma"],
        "alternative_futures": {k: endings[k]["epilogue"] for k in FINALS},
    }
    emergency = {
        "oath": "Name your people, your duty and the last place of safety. What was promised and to whom?",
        "reunion": "Say why you are alone. Let us SEE a figure approaching. You have no idea who's there.",
        "first date": "You show up for your first date. What's unusual about the date, tonight of all nights?",
        "rescue": "Name the specific emergency, who is in danger and the pressing constraint. This is desperate.",
        "investigation": "Set up the exact central mystery. Name the victim or the object of the search.",
    }.get(
        a["focus"],
        "State the exact situation from the brief before anything has been done about it.",
    )
    oath = (
        {
            "promise": "What exactly did you both swear? Name the people seeking refuge. Omit the law of magic, which we print next. Two sentences, 18 words."
        }
        if a["focus"] == "oath"
        else {}
    )
    script = writer.write(
        "read_through",
        context,
        f"""You're the story editor, reading the play from start to finish. Fix any drift away from what was asked for in the brief, especially the first few sentences. Time, relationship, place, motivation. A physical detail or joke late in the story should pay off something we see early. No stock phrases, explanations of emotions, or unexpected extra objects. Let every sentence do a job. Plain idiomatic English.
At the start you are alone. Set up the immediate problem without giving away anything that comes later. Don't act on behalf of the reader. Nothing is fixed yet. Keep the mystery alive.
Later the obstacle is behind you. You meet {hero} at {o["places"]["meeting"]}, have the conversation above and ask about a picture. {hero} offers you a {o["token"]}. You carry it alone to {ally} who recognizes the inscription. Only THEN do you hear the news. Return to {hero} at the very SAME place. Nobody moves except you. No choices until after that.
Second person present, name the other people, never name the protagonist. For spoken lines give the words alone. Contractions in modern dialogue. People speak in their own voices. No grand declarations or talk of fate, judgment, silence, weight or fear. Keep people's speech untidy, as if they're in the middle of thinking. Don't quote anyone else. Make it specific to the encounter. Each line in dialogue is spoken directly, no speaker labels or quote marks. Respect what the speaker already knows.""",
        {
            "setup": f"First two sentences, plunging us into this scene. {emergency} Include the cause and any date in the brief, omit ages, jobs and invented dates. Say YOU. 22 words.",
            "opening": "One very short sentence. The first odd sight or sound. No commentary or repetitions. 10 words.",
            **oath,
            "item": f"On examining the {o['item']}, a tiny detail that hints at its use at {o['places']['gate']}. Nothing else yet. 12 words.",
            "entrance": f"You meet {hero} face to face. Name {hero} and your exact relationship, including their species if relevant. How do you know them? End before speaking or doing anything together. 18 words.",
            "memory": f"After your question about the {o['topics']['true']}, what does {hero} say to you? Begin with I. One tiny story about the picture in their own words. No narration, no news, 25 words.",
            "keepsake": f"Name the {o['token']} and describe it up close. One tactile detail only. No inscription, scene, location or action. 12 words.",
            "carry": f"{hero} is asking you to show the {o['token']} to {ally}. Why should you? Mention the object and {ally} by name. No directions or place names. 18 words.",
            "discovery": f"{ally} to you. Point out the inscription. Explain exactly what it tells us about {hero}. Include the news in full: {a['turn']} Ground it in the encounter. Spoken words alone. 38 words.",
            "question": f"Your voice, addressing {hero}. Ask a short question about the news we just heard. No speaker label. 8 words.",
            "reply": f"{hero} speaking to you in the first person. Answer the question directly. A personal admission referring to something you did or said to each other. 24 words.",
        },
        temperature=0.61,
    )
    opening = script["setup"] + " " + script["opening"]
    if re.search(r"\b(?:I|me|my|we|us|our)\b", opening):
        opening = one["opening"]
    if a["focus"] == "first date" and not re.search(
        r"\b(?:first|blind) date\b", opening, re.I
    ):
        opening = "Your first date. " + opening
    year = re.search(r"\b(?:19|20)[0-9]{2}\b", a["brief"])
    if year and year.group() not in opening:
        opening = year.group() + ". " + opening
    opening = re.sub(r"\bYOU\b", "You", opening)
    one["opening"] = re.sub(r"(?<=[a-z] )You\b", "you", opening)
    one["item"] = script["item"]
    if a["focus"] == "oath":
        one["letter"] += "\n" + script["promise"] + " " + a["custom"]
    two["entrance"] = script["entrance"]
    two["reply"] = reminisce(hero, script["memory"])
    two["present"] = script["keepsake"]
    if o["token"].split()[-1].lower() not in two["present"].lower():
        two["present"] = f"Turn the {o['token']} over. There's a mark on the back."
    if a["sign"].lower().rstrip(".") not in two["present"].lower():
        mark = a["sign"].strip().strip('"') or a["sign"]
        two["present"] += (
            " "
            + mark[0].upper()
            + mark[1:]
            + ("" if mark.endswith((".", "!", "?")) else ".")
        )
    for request in (script["carry"], two["carry"].removeprefix(hero + " says, ")):
        if (
            re.search(
                r"\b(?:at|by|in|outside|near|over at|inside) (?:the )?\w", request, re.I
            )
            and o["places"]["square"].lower() not in request.lower()
        ):
            continue
        if all(
            w.lower() in request.lower() for w in (o["token"], ally)
        ) and not re.search(r"\b" + re.escape(hero) + r"\b", request):
            two["carry"] = says(hero, request)
            break
    else:
        two["carry"] = says(
            hero,
            f"Could you show the {o['token']} to {ally} at {o['places']['square']}? I'd like to know what they think.",
        )
    three["show"] = says(ally, script["discovery"])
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
        "security camera": "The silent footage shows just ONE person outside in the minutes before knocking. They don't know they're being filmed. You are NOT visible or present. Something tender, funny or awkward.",
        "photo booth": "On the strip there is an extra picture of them alone, taken earlier. The picture mirrors what you just did together.",
        "projection room": "An earlier, recorded scene seen in a surprising new light.",
    }[a["device"]]

    def check_replay(record):
        if re.search(
            r"\b(?:you|yourself|your (?:hand|face|hair|arm|head|shoulder|eyes?)s?)\b",
            record["image"],
            re.I,
        ):
            raise ValueError(f"{hero} is alone in the frame. Use third person only.")

    result = writer.write(
        "second_look",
        dict(
            place=a["world"],
            person=hero,
            relationship=a["leadRole"],
            joke=two["answer"],
            news=three["show"],
            theirAnswer=three["ask"],
            reason=a["reason"],
            testReason=a["testReason"],
        ),
        f"""We have already met {hero}. We know the news and had a frank talk. Now an earlier moment at the {a["device"]} comes to light. {scene} Make this the moment we understand how much they care. Use the planned reasons for going there and moving on, keeping the timeline above. No new objects, names, errands or instructions. They are utterly alone. They cannot see YOU, touch you or speak to you in this image.  The player goes to the {a["device"]} alone.""",
        {
            "request": f"{hero} says why we should look. One short sentence in their own voice. Mention the {a['device']}. Keep the surprise.",
            "image": f"Begin with {hero}. What EXACTLY is {hero} doing, alone in this picture? Show a telling gesture and a visible detail linking this moment to {o['places']['trial']}, the next stop. Use third person. 24 words.",
        },
        temperature=0.75,
        check=check_replay,
    )
    three["order"] = line(spoken(result["request"]))
    surface = {
        "security camera": "The recording plays.",
        "photo booth": "The strip slides out. One extra picture.",
        "projection room": "The film flickers into life.",
    }
    three["second"] = surface[a["device"]] + " " + result["image"]


def edit_date_outcomes(writer, disk):
    """Match the closing text to the final dialogue without revealing optional memories."""
    a, e = disk["plan"], disk["endings"]
    lead = a["lead"]
    context = {
        "lead": lead,
        "shared_joke": disk["two"]["exchange"],
        "already_discussed": disk["three"]["ask"],
        "arrival": e["arrival"],
        "replies": {
            k: dict(promise=a[k]["price"], action=e[k]["action"], illustration=e[k]["visual"])
            for k in FINALS
        },
    }
    edited = writer.write(
        "date_outcomes",
        context,
        f"""Edit three alternate endings to a first date. {lead} has already told you the news.
One natural invitation before any reply. Mention the activity you enjoyed together.
Then write each scene to follow its own action literally. The action is already printed on screen. Start AFTER it. Never repeat the action or quote it.
Keep the visible details for the illustration. Use second person present. Give each scene a
small human response, not a moral or a prediction. No new facts, deadlines or gifts.
For a planned date confirm the arrangement. After the kiss leave plans open.
For friendship include a concrete plan to keep in touch as friends. No breakup.""",
        {
            "invitation": f"Speak as {lead} directly to me. Ask if I want to see you again. Use I and you. End with a question mark. No narration, names or labels. 16 words.",
            **{
                k: {
                    "scene": (
                        f"Begin with {lead} replying to your suggestion. Show how the two of you plan to keep in touch as friends. 35 to 50 words."
                        if k == "third"
                        else "The immediate response, 35 to 50 words. End on a concrete action."
                    ),
                    "title": "Name one visible object in the illustration. No dates, times or metaphors. Up to four words.",
                }
                for k in FINALS
            },
        },
        temperature=0.46,
    )
    question = spoken(edited["invitation"])
    if not question.endswith("?") or lead.lower() in question.lower().split():
        question = "I had a good time tonight. Would you like to see me again?"
    e["dilemma"] = line(question)
    for k in FINALS:
        e[k].update(title=edited[k]["title"], epilogue=edited[k]["scene"])


def label_choices(writer, disk):
    """Explain the actual three futures before asking for a commitment."""
    a, o, endings = disk["plan"], disk["props"], disk["endings"]
    if a["focus"] == "first date":
        # The invitation was written alongside its replies. A second pass
        # asking for a deadline turns it into an ultimatum.
        return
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
    paths = STAKES.get(a["focus"], [a[k]["price"] for k in FINALS])
    # Some choices have a fixed consequence by design. State the actual
    # commitment up front rather than making players infer it from a mood.
    lead = a["lead"]
    promises = {
        "reunion": (
            f"A quiet night with {lead}. Miss the family call.",
            f"Bring everyone together on screen. No time alone with {lead}.",
            "Get some rest. Leave the hard conversation until tomorrow.",
        ),
    }.get(a["focus"])
    instructions = (
        "The engine states the commitments. Only supply the last document."
        if promises
        else "Explain each actual trade-off, in two very short sentences. People and verbs. Give the benefit first, then the price. The choice should be clear without seeing the command or the outcome."
    )
    if a["focus"] == "investigation":
        instructions += " Say who acts. The reader decides what to do, but may have to leave the consequences to other people. A civilian can call the police but cannot act for them."
    compact = writer.write(
        "choice_labels",
        context,
        f"""Read the end of this game. We're at {o["places"]["finale"]} just after the conversation. We've done everything except make our decision. We find a {o["decision"]}. Before committing, the reader must know what they are doing and what they are giving up in EACH of the three outcomes. {instructions} Literal and specific. No abstractions or moral judgements. Don't spoil how it will play out. What exactly do YOU commit to right now?""",
        {
            "arrival": f"Name the {o['decision']}. Where do you see it? One arresting detail, 12 words. No metaphors.",
            "deadline": "The actual text we read. Give the established reason to act. Never invent urgency or list the options. No introductions, quotes or speaker labels. 18 words.",
            **(
                {}
                if promises
                else {
                    k: dict(
                        gain=f"{path} Start with a verb. What literally happens? Up to six words.",
                        cost="Start with a verb. What do you give up? Up to six words.",
                    )
                    for k, path in zip(FINALS, paths, strict=True)
                }
            ),
        },
        temperature=0.54,
    )
    endings["arrival"] = compact["arrival"]
    if o["decision"].split()[-1].lower() not in endings["arrival"].lower():
        endings["arrival"] = (
            f"You find the {o['decision']}. It has been waiting for you."
        )
    endings["dilemma"] = line(spoken(compact["deadline"]))
    if promises:
        for k, price in zip(FINALS, promises, strict=True):
            a[k]["price"] = price
        return
    for k in FINALS:
        gain, cost = (compact[k][key].strip(' ."') for key in ("gain", "cost"))
        phrase = f"{gain}. {cost}."
        if min(len(gain.split()), len(cost.split())) >= 2 and len(phrase) <= max(
            80, len(a[k]["price"])
        ):
            a[k]["price"] = phrase
