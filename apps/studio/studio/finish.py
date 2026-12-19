"""Copy editing after writing the endings. Do not change puzzle solutions."""

import re
from .editing import core, line, spoken
from .outline import FINALS


def tighten(writer, disk):
    a, o, one, two, three = (disk[k] for k in ("plan", "props", "one", "two", "three"))
    hero, ally = a["lead"], a["friend"]
    script = writer.write(
        "copy_edit",
        {
            **core(a),
            "situation": one["opening"],
            "message": one["letter"],
            "meeting": two["entrance"],
            "conversation": two["exchange"],
            "evidence": o["token"],
            "inscription": a["sign"],
            "news": a["turn"],
            "topic": three["topic"],
            "nextConversation": three["ask"],
        },
        f"""You're the final story editor. Check time, chronology, whose possession, who has met whom, and the promise of the brief. People speak in their own voices. Keep the scene intimate, grounded, a little surprising. Every word should earn its space.
The sequence is fixed. Arrival ALONE at {o["places"]["arrival"]}. Later you meet {hero}, receive their {o["token"]}, then go alone to {ally} who recognizes the inscription. Only then is the news revealed. You return to {hero} for nextConversation, already written. Keep the moments separate. All in second person present. The protagonist is YOU and has no name. No dialogue in the two narrative passages.""",
        {
            "keepsake": f"Describe only the {o['token']} when I examine it, including the precise inscription {a['sign']}. A single sentence. No scene or action.",
            "discovery": f"Narration. {ally} spots the inscription on the {o['token']}. What do YOU suddenly understand about {hero} and the earlier message? State the precise news. 32 words, a little jolt.",
        },
        temperature=0.61,
    )
    if a["focus"] == "first date" and "first date" not in one["opening"].lower():
        one["opening"] = f"Your first date with {hero}. " + one["opening"]
    year = re.search(r"\b(?:19|20)[0-9]{2}\b", a["brief"])
    if year and year.group() not in one["opening"]:
        one["opening"] = year.group() + ". " + one["opening"]
    two["present"] = script["keepsake"]
    if a["sign"].lower() not in two["present"].lower():
        two["present"] += " A mark on the back. " + line(a["sign"])
    three["show"] = script["discovery"]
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
    """Fit the three costs on a single screen at the default text size."""
    plan = disk["plan"]
    scenes = disk["endings"]
    context = {
        k: dict(
            command=plan[k]["command"],
            action=scenes[k]["action"],
            cost=plan[k]["price"],
        )
        for k in FINALS
    }
    compact = writer.write(
        "choice_labels",
        context,
        """We are choosing between three different actions. Write a one-line description of EACH trade-off, under eleven words each. What do we stand to gain and lose? Be concrete. No invented outcomes or moral judgments. Give the benefit first, then the price. Fragments are fine. Examples from other games:
'See your sister. Miss the audition.'
'Save his reputation, lose your only proof.'
'A perfect goodbye. No promises.'
No numbering, quotes, commands or explanations.""",
        {k: "Gain and loss in one short line." for k in FINALS},
        temperature=0.58,
    )
    for k in FINALS:
        phrase = compact[k].strip('" ')
        if phrase and len(phrase) < len(plan[k]["price"]):
            plan[k]["price"] = phrase
