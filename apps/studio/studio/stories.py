"""Story planning. Refine dramatic beats before naming clickable world objects."""

import random
import re


from .author import Author
from .continuity import edit
from .naming import distinct, first_name, plain
from .outline import FINALS as FINALS
from .outline import (
    DEVICES,
    PHYSICAL,
    FOCUS,
    direction,
    makes_alarm,
    mechanics,
    treatment,
)

BRIEFS = {
    "romance": (
        "A tender, funny first date between adults at a fading amusement pier on the final night "
        "of summer. Compete to take the worst holiday photo together. Your date just got a dream job "
        "abroad and hasn't worked out how to tell you. Let the joke lead to a possible first kiss. "
        "Will there be a second date? Nobody should have to give up that job."
    ),
    "fantasy": (
        "An original northern high fantasy epic. You are an elven keeper of a mountain pass. "
        "Your oldest friend is an orc who has broken a sacred oath by bringing refugees here. "
        "The first snow is falling and the last refuge was promised to the elves. Give both peoples "
        "honour, grief and a claim to safety. Invent a strange law of magic that governs the shelter."
    ),
    "christmas": (
        "Christmas Eve 2026. A mix-up at the airport leaves you, the youngest adult sibling, home alone. "
        "The doorbell camera shows someone sneaking up the snowy driveway. Build a ridiculous homemade alarm. "
        "The visitor turns out to be your estranged sibling carrying a familiar Christmas ornament. "
        "A neighbour knows why they came back. A realistic family comedy-drama. Whom will you spend tonight with?"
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


PEOPLE = frozenset(
    """
    people person refugee refugees child children kid kids infant infants family families
    clan clans tribe tribes elder elders orc orcs elves elf stranger strangers companion
    companions friend friends sister sisters brother brothers sibling siblings father
    mother baby babies cousin cousins guest guests passenger passengers survivor survivors
    men women girls boys man woman girl boy orphan orphans villagers crowd army warriors
    visitors hostages victims everyone him her them
""".split()
)


def is_person(name, cast):
    # A pitch may say someone brings a child, an army or their own sister.
    # Such a noun must never be forced into the schema as a portable prop.
    return name.lower().rsplit(" ", 1)[-1] in PEOPLE or name.lower() in {
        cast["lead"].lower(),
        cast["friend"].lower(),
    }


def evidence(writer, brief, story):
    def validate(items):
        items["token"] = plain(items["token"]).lower()
        distinct(items["token"])
        if is_person(items["token"], story):
            raise ValueError(
                "A keepsake must be an inanimate object. Use a little brooch or medal carried by the person instead."
            )
        if len(items["token"].split()) > 3:
            raise ValueError("The token must be one or two short words.")

    lead = story["lead"]
    keepsake = plain(story["keepsake"]).lower()
    named = (
        keepsake
        and keepsake != "none"
        and not is_person(keepsake, story)
        and len(keepsake.split()) <= 3
        and len(keepsake) <= 30
        and keepsake[0].isalpha()
        and re.search(r"\b" + re.escape(keepsake) + r"\b", brief, re.I)
    )
    return writer.write(
        "evidence",
        dict(
            brief=brief,
            **{
                k: story[k]
                for k in (
                    "you",
                    "lead",
                    "leadRole",
                    "friend",
                    "friendRole",
                    "world",
                    "turn",
                    "promise",
                    "custom",
                )
            },
        ),
        f"""{FOCUS[story["focus"]]} What is the one thing that {lead} cannot bear to tell you? Keep this story about the central problem in the brief, without unrelated careers, childhood traumas or new people. If family members are reconnecting, make this a simple act of kindness after a long silence. Use the specific custom of this world. What small, tangible thing gives it away? Distil the exact central revelation requested by the brief. The token is a small inanimate object that fits in one hand. If the brief names such a keepsake, use it. If someone carries another person, invent a small possession of theirs instead. If free to invent it, pick something mundane and VERY specific to {lead}'s life or occupation, such as a skater's medal, a chipped tooth or a pilot's badge. Avoid keys, maps, compasses and letters. The token must give a clue to the news. Realistic mystery, no extra subplots. For example a sprinter hasn't told you she's quitting. She offers you her running shoes and someone sees the hospital tag still tied to the laces. Invent your own.""",
        {
            "turn": f"The central news. In one sentence, what has {lead} done, and why? Begin with the name {lead}.",
            "token": (keepsake,)
            if named
            else f"The object that {lead} hands you. One or two words. Omit the article.",
            "sign": "The object bears a telltale inscription, up to 5 words. Copy the exact inscription ONLY. A flight date, an affectionate dedication, an official seal. No description or interpretation.",
            "occasion": "One short sentence in the second person. Your role and the specific incident that put you here alone before anyone arrives. Include any cause named in the brief, the occasion and year.",
        },
        check=validate,
        temperature=0.82,
    )


def deduction(technology, seed):
    # The author decides what belongs in this world. A seeded draw avoids
    # always choosing the same kind of device for otherwise different tales.
    available = {
        "ancient": ("symbols",),
        "clockwork": ("symbols", "clock"),
        "modern": ("symbols", "clock", "combination"),
    }
    return random.Random(f"trial:{seed}").choice(available[technology])


def design(writer: Author, brief: str):
    story = treatment(writer, brief)
    chosen = direction(writer, brief, story)
    chosen["trial"] = deduction(chosen.pop("technology"), writer.seed)
    # Anchor the mechanics in tangible facts. Keep the evidence, its owner
    # and the dramatic news together for every subsequent writer.
    story.update(evidence(writer, brief, story))
    for k, n in (("title", 24), ("label", 12), ("genre", 24)):
        if len(chosen[k]) > n:
            chosen[k] = chosen[k][: n + 1].rsplit(" ", 1)[0][:n]
    v1, one, v2, two, effect = DEVICES[chosen["device"]]
    plan = dict(brief=brief, **story, **chosen)
    plan.pop("keepsake")
    plan["direction"] = FOCUS[story["focus"]]
    if plan["focus"] == "oath" and plan["meeting"] == "investigate":
        plan["meeting"] = random.Random(writer.seed + 7).choice(
            ("challenge", "witness")
        )
    plan["map"] = random.Random(writer.seed).choice(("courtyard", "terraces", "quays"))
    plan["sequence"] = f"{v1.title()} the {one} then {v2} the {two}. {effect}"
    year = re.search(r"\b(?:19|20)[0-9]{2}\b", brief)
    if re.search(r"\bfirst snow\b", brief, re.I):
        plan["label"] = "FIRST SNOW"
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
            "The name of a clock, must end in clock. "
            if kind == "clock"
            else "Device with a three-digit lock. "
        )
        + NOUN
    }


def separate_symbols(p):
    """Keep puzzle emblems distinct from the things the player can carry.

    "Mitten" must still work for a portable "red mitten". If there were
    also a mitten emblem, the player would have to disambiguate both.
    """
    marks = p.get("marks", {})
    objects = {p[k].lower().split()[-1] for k in ("item", "token")}
    used = objects | {p["test"].lower(), *(s.lower() for s in marks.values())}
    spare = (
        m for m in ("sun", "moon", "leaf", "fox", "oak", "owl", "bee") if m not in used
    )
    for key, name in marks.items():
        if name.lower() in objects:
            marks[key] = next(spare)


def prepare(p, plan):
    # Normalize before writing any prose, so the exact same names drive text,
    # aliases, testing and rendering. Invented names never become package IDs.
    for key, value in p.items():
        if isinstance(value, dict):
            for field, text in value.items():
                value[field] = plain(text)
            distinct(*value.values())
        elif key != "match":
            p[key] = (
                first_name(value)
                if key == "keeper" and plan["entry"] not in PHYSICAL
                else plain(value)
            )
            if (
                key == "test"
                and plan["trial"] == "clock"
                and "clock" not in p[key].lower().split()
            ):
                p[key] = "clock"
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
    if plan["entry"] in PHYSICAL:
        p["keeper"] = p["keeper"].lower()
    else:
        keeper = p["keeper"].lower()
        if any(keeper[-3:] == plan[k].lower()[-3:] for k in ("lead", "friend")):
            p["keeper"] = "Steward" if plan["focus"] == "oath" else "Attendant"
    while p["secret"] in [v.lower() for v in p["topics"].values()]:
        p["secret"] = "old " + p["secret"]
    if p["letter"] == p["decision"]:
        p["decision"] = "sealed " + p["decision"]
    if p["souvenir"] == p["token"].split()[-1]:
        p["souvenir"] = "sketchbook" if p["souvenir"] == "album" else "album"
    if "marks" in p:
        separate_symbols(p)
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
        while p[key] in [name.lower() for name in fixed]:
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
    def validate(items):
        if is_person(plain(items["item"]), plan):
            raise ValueError(
                "Your first item must be a physical tool or object you can pick up, never a person."
            )
        if (
            plain(items["item"]).lower().split(" ")[-1]
            == plan["token"].lower().split(" ")[-1]
        ):
            if plan["entry"] == "show":
                items["item"] = (
                    "entry permit" if plan["token"].endswith("pass") else "gate pass"
                )
            else:
                raise ValueError(
                    f"{plan['token']} is reserved for later. Invent a different first item, with a different noun."
                )
        prepare(items, plan)

    human = plan["entry"] not in PHYSICAL
    item = "Thing you pick up for the initial task. Different noun from token. " + NOUN
    if plan["entry"] == "show":
        item = "An appropriate admission ticket or practical pass. " + NOUN
    if makes_alarm(plan):
        # The part has to make a sound by itself when the door moves.
        noises = (
            "bells",
            "spoons",
            "measuring cups",
            "wind chimes",
            "tin cans",
            "keys",
        )
        item = tuple(x for x in noises if x.split()[-1] != plan["token"].split()[-1])
    return writer.write(
        "props",
        plan,
        f"""Set the exact story just described. This is a simple inventory of short, concrete, distinct nouns. No articles, no descriptions, no punctuation. Name nine places in two words each. Use familiar terms for places you would naturally find together here. Make their purpose easy to recognise. Do not echo the JSON field names. Use a different last noun for every prop and name every place differently. The rest of the names are already fixed. All characters stay put, only you move between rooms.
The opening message is readable. Your first item enables access at GATE. At MEMORY a flat object clearly shows three pictures. The one correct image is directly related to {plan["lead"]}'s experience. Make all three choices pictures of real physical things, easy to name and distinguish. At MEETING you learn about an entirely separate token. You take it to SQUARE to show {plan["friend"]}. At STAGE use the {plan["device"]}. Finally deal with the {plan["trial"]} at TRIAL and read the document at FINALE. Do not mix up the four obstacles.""",
        {
            "places": {
                "arrival": "Atmospheric starting place.",
                "square": "A small hub where FRIEND waits.",
                "supply": "Where you find your first item.",
                "gate": "First physical obstacle, a person or device.",
                "meeting": "Where you and LEAD have a personal encounter.",
                "memory": "A space with an illustrated memento, near the encounter.",
                "stage": f"Location of the {plan['device']}.",
                "trial": "A separate attraction where visitors play a game together. Public access, no staff areas."
                if plan["focus"] == "first date"
                else "A separate place the protagonist would normally use, with the last small obstacle.",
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
            "secret": "A familiar object from the promised activity to discuss with LEAD. A common noun a newcomer would understand. Keep the central news secret.",
            "item": item,
            "keeper": "Attendant. New first name only."
            if human
            else ("doorknob", "door handle", "door latch")
            if makes_alarm(plan)
            else (
                "Fixed object to build onto. "
                if plan["entry"] == "build"
                else "The gate device to fix. "
            )
            + NOUN,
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
            "token": (plan["token"],),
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
            "decision": ("message", "note", "postcard", "card")
            if plan["focus"] == "first date"
            else (
                "invitation",
                "letter",
                "pledge",
                "decree",
                "notice",
                "card",
                "message",
                "appeal",
                "vow",
                "note",
                "schedule",
                "telegram",
                "postcard",
            ),
        },
        check=validate,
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
            left, right = rng.sample([first, end], k=2)
            early, late = rng.choice([(first, center), (center, end)])
            return dict(
                clue=f"Three emblems, {', '.join(rng.sample(marks, k=3))}. {left.capitalize()} and {right.lower()} never touch.",
                stamp=f"Two emblems joined by a tiny arrow. {early.capitalize()} comes before {late.lower()}.",
                instruction="CHOOSE the last emblem.",
                wrong=f"{end.capitalize()} and {first.lower()} go at opposite ends. Which comes after {center.lower()}?",
                answer=end,
            )


def inventory_review(writer, plan, objects):
    """Review both pickups without seeing the author's proposed solution."""
    keys = ("item", "token")
    options = ("object", "living", "place", "idea", "oversized")
    kinds = writer.write(
        "inventory_review",
        {k: objects[k] for k in keys},
        f"""Classify each English noun phrase FOR THE THING IT ACTUALLY NAMES. Use object for an inanimate thing a person could carry. A blueprint or photograph is an object. In a magical setting a fallen star can also be a handheld object. People, groups and animals are living. Locations are places. Actions, jobs, promises and memories are ideas. Buildings and full-size statues are oversized. This is the setting: {plan.get("genre", "fiction")}.""",
        {k: options for k in keys},
        temperature=0.1,
    )
    choices = {
        "show": ("pass", "ticket", "badge"),
        "give": ("coin", "button", "ribbon"),
        "repair": ("wedge", "file", "pick"),
        "build": ("bells", "wire", "chain"),
    }
    keepsakes = {
        "rescue": ("name tag", "badge", "whistle"),
        "investigation": ("receipt", "ticket", "photograph"),
        "first date": ("print", "photo strip", "ticket"),
        "reunion": ("locket", "ornament", "bracelet"),
    }
    # The next continuity pass and all dialogue see only the final names.
    for key in keys:
        if kinds[key] == "object" and not is_person(objects[key], plan):
            continue
        candidates = (
            choices[plan["entry"]]
            if key == "item"
            else keepsakes.get(
                plan.get("focus"), ("brooch", "locket", "medal", "bracelet")
            )
        )
        used = {value.lower() for value in objects.values() if isinstance(value, str)}
        used.update(name.lower() for name in objects.get("marks", {}).values())
        used.update((plan["lead"].lower(), plan["friend"].lower()))
        name = next((noun for noun in candidates if noun not in used), candidates[0])
        while name in used:
            name = "old " + name
        objects[key] = name
        if key == "token":
            plan[key] = objects[key]


def plan_disk(writer, brief, seed):
    plan = design(writer, brief)
    writer.report(stage="Casting the story", progress=14)
    objects = props(writer, plan)
    inventory_review(writer, plan, objects)
    edit(writer, plan, objects)
    writer.report(title=plan["title"])
    return dict(plan=plan, props=objects, trial=roll_trial(plan, objects, seed))
