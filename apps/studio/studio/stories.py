"""Story planning. Refine dramatic beats before naming clickable world objects."""

import random
import re
import unicodedata

from .author import Author
from .continuity import edit
from .outline import DEVICES, FINALS, FOCUS, direction, mechanics, treatment

BRIEFS = {
    "romance": (
        "A tender, funny first date between adults at a fading amusement pier on the final night "
        "of summer. Take photos together. Your date has landed a dream job abroad and hasn't "
        "found a way to tell you. Give us playful banter, a shared joke and a chance at a first kiss. "
        "Let the final choice define the relationship without asking anyone to give up that job."
    ),
    "fantasy": (
        "An original northern high fantasy epic. Elves and orcs must share a mountain pass "
        "as winter closes in. You are an elf. Your old friend, an orc, has broken a sacred oath. "
        "Give both peoples honour, grief and a claim to the last shelter. Invent the history and magic."
    ),
    "christmas": (
        "Christmas Eve 2026. A travel mix-up leaves you, the youngest adult sibling, alone at home. "
        "Someone keeps coming up the snowy driveway. Mix comic suspense, resourcefulness and a "
        "family reunion. Ground it in ordinary neighbours, a doorbell camera, a DIY alarm and an "
        "estranged relative who turns out to be the visitor. The decision is who to spend tonight "
        "with and whether to let the family know. No magic or money troubles."
    ),
}

ROOMS = (
    "arrival",
    "square",
    "supply",
    "gate",
    "meeting",
    "memory",
    "stage",
    "trial",
    "finale",
)
NOUN = "One or two simple English words. No article, no abbreviations."
SYMBOL = "A concrete object or animal. One short common noun you could draw."


def plain(value):
    ascii_name = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    text = " ".join(re.sub("[^A-Za-z0-9' -]", " ", ascii_name).split())
    return re.sub(r"^(?:an?|the) ", "", text, flags=re.I).strip(" '-")


def distinct(*words):
    seen = set()
    for word in words:
        if not word or len(word) > 34 or not re.match("[a-zA-Z]", word):
            raise ValueError(f"{word!r} must be a short plain English name.")
        if word.lower() in seen:
            raise ValueError(
                f"{word!r} occurs twice. Use a different name for the second object."
            )
        seen.add(word.lower())


def design(writer: Author, brief: str):
    story = treatment(writer, brief)
    for k in ("lead", "friend"):
        story[k] = plain(story[k]).split(" ")[0]
    distinct(story["lead"], story["friend"])
    chosen = direction(writer, brief, story)
    for k, n in (("title", 24), ("label", 12), ("genre", 24)):
        if len(chosen[k]) > n:
            chosen[k] = chosen[k][: n + 1].rsplit(" ", 1)[0][:n]
    v1, one, v2, two, effect = DEVICES[chosen["device"]]
    plan = dict(brief=brief, **story, **chosen)
    plan["direction"] = FOCUS[story["focus"]]
    if plan["focus"] == "oath" and plan["meeting"] == "investigate":
        plan["meeting"] = random.Random(writer.seed + 7).choice(
            ("challenge", "witness")
        )
    plan["map"] = random.Random(writer.seed).choice(("courtyard", "terraces", "quays"))
    plan["sequence"] = f"{v1.title()} the {one} then {v2} the {two}. {effect}"
    year = re.search(r"\b(?:19|20)[0-9]{2}\b", brief)
    if year:
        plan["label"] = (
            year.group()
            if not re.search("christmas", brief, re.I)
            else "DEC " + year.group()
        )
    plan.update(mechanics(writer, plan))
    return plan


def stage_props(kind):
    if kind == "symbols":
        return {
            "test": "Surface bearing 3 distinct emblems, e.g. a seal. " + NOUN,
            "marks": {s: SYMBOL for s in ("a", "b", "c")},
        }
    return {
        "test": (
            "Twelve-hour clock. "
            if kind == "clock"
            else "Device with a three-digit lock. "
        )
        + NOUN
    }


def prepare(p, plan):
    # Normalize before writing any prose, so the exact same names drive text,
    # aliases, testing and rendering. Invented names never become package IDs.
    for key, value in p.items():
        if isinstance(value, dict):
            for field, text in value.items():
                value[field] = plain(text)
            distinct(*value.values())
        elif key != "match":
            p[key] = plain(value)
            distinct(p[key])
    for key in (
        "letter",
        "secret",
        "item",
        "souvenir",
        "token",
        "proof",
        "test",
        "decision",
    ):
        p[key] = p[key].lower()
    if plan["entry"] == "repair":
        p["keeper"] = p["keeper"].lower()
    else:
        p["keeper"] = p["keeper"].split()[0].capitalize()
        if p["keeper"].lower() in (plan["lead"].lower(), plan["friend"].lower()):
            raise ValueError(
                f"The gate must be staffed by a new person. Never use {plan['lead']} or {plan['friend']}."
            )
    if p["secret"] in [v.lower() for v in p["topics"].values()]:
        p["secret"] = "old " + p["secret"]
    if p["letter"] == p["decision"]:
        p["decision"] = "sealed " + p["decision"]
    if "marks" in p:
        distinct(p["test"], *p["marks"].values())
    v1, one, v2, two, _ = DEVICES[plan["device"]]
    if p["proof"] in (one, two):
        p["proof"] = "diagram"
    p.update(firstVerb=v1, instrument=one, secondVerb=v2, signal=two)
    fixed = [plan["lead"], plan["friend"], one, two, *p.get("marks", {}).values()]
    fixed.extend(
        p[k] for k in ("letter", "keeper", "souvenir", "proof", "test", "decision")
    )
    for key, prefix in (("item", "spare"), ("token", "keepsake")):
        if p[key] in [name.lower() for name in fixed]:
            p[key] = prefix + " " + p[key]
        fixed.append(p[key])
    for key, room in p["places"].items():
        if room.lower() == key:
            room = {
                "arrival": "Entrance",
                "square": "Main Square",
                "supply": "Storeroom",
                "gate": "Outer Gate",
                "meeting": "Meeting Point",
                "memory": "Gallery",
                "stage": "Stage Wing",
                "trial": "Landing",
                "finale": "Overlook",
            }[key]
        p["places"][key] = room.title()
    distinct(*p["places"].values())
    if any(len(n) > 24 for n in p["places"].values()):
        raise ValueError("Use very short room names, two words each.")


def props(writer, plan):
    human = plan["entry"] != "repair"
    return writer.write(
        "props",
        plan,
        f"""Set the exact story just described. This is a simple inventory of short, concrete, distinct nouns. No articles, no descriptions, no punctuation. Invent nine atmospheric location names of two words apiece. Do not echo the JSON field names. Use a different last noun for every prop and name every place differently. The rest of the names are already fixed. All characters stay put, only you move between rooms.
The opening message is readable. Your first item enables access at GATE. At MEMORY a flat object clearly shows three pictures. The one correct image is directly related to {plan["lead"]}'s experience. Make all three choices pictures of real physical things, easy to name and distinguish. At MEETING you learn about an entirely separate token. You take it to SQUARE to show {plan["friend"]}. At STAGE use the {plan["device"]}. Finally deal with the {plan["trial"]} at TRIAL and read the document at FINALE. Do not mix up the four obstacles.""",
        {
            "places": {
                "arrival": "Atmospheric starting place.",
                "square": "A small hub where FRIEND waits.",
                "supply": "Room with your first item.",
                "gate": "First physical obstacle, a person or device.",
                "meeting": "Where you and LEAD have a personal encounter.",
                "memory": "A space with an illustrated memento, near the encounter.",
                "stage": f"Location of the {plan['device']}.",
                "trial": "A separate place with the last small obstacle.",
                "finale": "Where you face your decision.",
            },
            "letter": (
                "letter",
                "message",
                "note",
                "scroll",
                "postcard",
                "telegram",
                "invitation",
                "envelope",
                "text message",
                "map",
                "notice",
            ),
            "secret": "One private topic in that message to discuss with LEAD. A noun.",
            "item": (
                "An appropriate admission ticket or practical pass. "
                if plan["entry"] == "show"
                else "Thing you pick up for the initial task. "
            )
            + NOUN,
            "keeper": "Attendant. New first name only."
            if human
            else "The gate device to fix. " + NOUN,
            "souvenir": (
                "painting",
                "photo",
                "mural",
                "sketchbook",
                "tapestry",
                "carving",
                "poster",
                "album",
                "banner",
                "tile",
                "print",
                "guidebook",
            ),
            "topics": {key: SYMBOL for key in ("true", "other", "last")},
            "match": "What specific trait only the true picture has. Connect this feature to LEAD's personal experience.",
            "token": "Portable item from 'turn', different from first message or pass. No compasses. "
            + NOUN,
            "proof": (
                "diagram",
                "inscription",
                "instructions",
                "legend",
                "sketch",
                "manual",
                "plaque",
                "chart",
                "drawing",
            ),
            **stage_props(plan["trial"]),
            "decision": "Final written document. Different from the opening message, first tool or personal item. "
            + NOUN,
        },
        check=lambda p: prepare(p, plan),
        temperature=0.69,
    )


def roll_trial(plan, props, seed):
    rng = random.Random(seed)
    match plan["trial"]:
        case "clock":
            start = rng.randint(8, 11)
            hours = rng.randint(4, 8)
            answer = (start + hours - 1) % 12 + 1
            return dict(
                clue=f"The hands stopped at {start}. A line on the dial reads 'One hour forward for every dot.'",
                stamp="A row of small dots, evenly spaced.  " + "  ".join("*" * hours),
                instruction=f"SET {props['test'].upper()} TO the new hour on a twelve-hour face.",
                wrong=f"Count forward from {start}. After twelve comes one.",
                answer=str(answer),
            )
        case "combination":
            left = rng.randint(2, 5)
            middle = left + rng.randint(2, 4)
            right = middle - rng.randint(1, middle - 1)
            return dict(
                clue=f"Three digits. Start with the number of dots. Add {middle - left} for the second digit. Subtract {middle - right} from that for the last.",
                stamp="A cluster of little dots.  " + "  ".join("*" * left),
                instruction=f"SET {props['test'].upper()} TO the three digits in order.",
                wrong="Leave each digit in place as you work out the next.",
                answer=f"{left}{middle}{right}",
            )
        case "symbols":
            marks = list(props["marks"].values())
            first, center, end = rng.sample(marks, k=3)
            return dict(
                clue=f"Three emblems, {', '.join(rng.sample(marks, k=3))}. {end.capitalize()} and {first.lower()} never touch.",
                stamp=f"Two emblems joined by a tiny arrow. {first.capitalize()} comes before {center.lower()}.",
                instruction="CHOOSE the last emblem.",
                wrong=f"{end.capitalize()} and {first.lower()} go at opposite ends. Which comes after {center.lower()}?",
                answer=end,
            )


def plan_disk(writer, brief, seed):
    plan = design(writer, brief)
    writer.report(stage="Casting the story", title=plan["title"], progress=14)
    objects = props(writer, plan)
    edit(writer, plan, objects)
    for k in FINALS:
        plan[k]["command"] = plain(plan[k]["command"])
    distinct(*(plan[k]["command"] for k in FINALS))
    return dict(plan=plan, props=objects, trial=roll_trial(plan, objects, seed))
