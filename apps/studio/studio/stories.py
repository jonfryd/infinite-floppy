"""Story planning. Refine dramatic beats before naming clickable world objects."""

import random
import re

from .author import Author
from .continuity import edit
from .naming import distinct, first_name, plain
from .outline import FINALS as FINALS
from .outline import (
    operation,
    PHYSICAL,
    direction,
    mechanics,
    treatment,
)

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
    clan clans tribe tribes elder elders stranger strangers companion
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


def account(writer, brief, protagonist):
    """Explain how we got here before planning what the player can do about it."""
    return writer.write(
        "account",
        {"request": brief, "protagonist": protagonist},
        """Give a simple, believable explanation of the events of this brief. Freeze time at the opening. The protagonist has not acted. Honour any answer the request gives away. Look at it as someone who knows this setting well. What is the most ordinary explanation that accounts for all the facts? No stunt, coincidence, blame, new subplot or elaborate contraption. If there is a mystery, solve it here. Give the perpetrator, motive and method, including the order of events. If it is a practical problem, show exactly what went wrong or which existing resource still works, while respecting the physical limits, equipment and period. Distinguish people's wishes from what is actually possible. Leave the final decision open. No names.""",
        {
            "proposal": "The missing fact that explains how or why. Specific people by role. Past events only. 30 words.",
            "limits": "What still stands in the protagonist's way? Preserve physical constraints and the actual goal. No action, speculation or solution. 16 words.",
        },
        temperature=0.46,
        deliberate=True,
    )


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
    friend = story["friend"]
    return writer.write(
        "evidence",
        {
            "pitch": brief,
            "you": story["roles"]["you"],
            "lead": [lead, story["roles"]["lead"]],
            "observer": [friend, story["roles"]["friend"]],
            "proposed_answer": story["proposal"],
            "remaining_obstacles": story["limits"],
            "constraints": story["constraints"],
            **({"local_rule": story["custom"]} if story["custom"] else {}),
        },
        f"""Check the idea against the original request, then give us the facts in the form of TWO eyewitness accounts. Discard anything inconsistent. Keep a practical problem focused on a way forward, not who caused it. Solve a mystery completely. Both witnesses must between them supply EVERY fact needed for the solution. The reader needs to understand every link in the chain, including who is involved, what each person did, when and above all WHY. Preserve timing, relationships and physical limits. Treat every obstacle as real. Do not make it weaker or harmless. Use ordinary means, no stunts or elaborate mechanisms. Where someone caused harm, include a real motive and a clear ordinary method. Where there is a practical problem, show a feasible way forward without solving it yet. The protagonist hasn't acted. The current situation is exactly as in the request.
{friend} and {lead} are here to help. Keep their jobs straight. Both are alive, well and free to speak. Do not confuse them with other people, especially people out of reach. Refer to anyone else by role. Each person tells something known to them firsthand. If either is implicated, give them a chance to explain their own actions. Distinguish what someone saw from what they inferred. Together they make the answer clear to an ordinary reader. Tell us what they actually saw or did. Write as a third person narrator. Use names and roles in place of pronouns.
Choose a small object {lead} lends the protagonist to show {friend}. Use the exact thing specified by the pitch if any. Otherwise something directly involved that both people can recognize. The object can be a reminder, never proof on its own.""",
        {
            "observation": f"Narration beginning with the name {friend}. What exactly did {friend} personally see or hear? Identify WHO did what WHEN by name. No conclusions. One sentence.",
            "confirmation": f"Narration beginning with the name {lead}. What else does {lead} know firsthand? Include the missing reason and complete the explanation. No repetition. 24 words.",
            "turn": "One clear conclusion supported by both accounts, before anyone has taken action or left. No options or guesses. Give the solution. If there is a culprit, identify them and explain exactly how they did it and why. Use names and roles. 26 words.",
            "token": (keepsake,)
            if named
            else "The small object. One or two words. Omit the article.",
            "sign": "One distinctive visible detail on that object. A noun phrase including the article. Under 5 words.",
            "origin": f"How {lead} has this object before our meeting. Whose is it? One sentence.",
        },
        check=validate,
        temperature=0.42,
        deliberate=True,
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
    chosen["trial"] = deduction(chosen["technology"], writer.seed)
    # Anchor the mechanics in tangible facts. Keep the evidence, its owner
    # and the dramatic news together for every subsequent writer.
    story.update(account(writer, brief, story["roles"]["you"]))
    story.update(evidence(writer, brief, story))
    for k, n in (("label", 12), ("genre", 24)):
        if len(chosen[k]) > n:
            chosen[k] = chosen[k][: n + 1].rsplit(" ", 1)[0][:n]
    plan = dict(brief=brief, **story, **chosen)
    plan.pop("keepsake")
    plan.pop("proposal")
    plan.pop("limits")
    plan["map"] = random.Random(writer.seed).choice(("courtyard", "terraces", "quays"))
    plan.update(operation(writer, plan))
    # Don't invent a calendar date. A single explicit year is useful even
    # when the era is too far in the past for a contemporary calendar.
    years = set(re.findall(r"\b[1-9]\d{3}\b", brief))
    if len(years) == 1 and next(iter(years)) in story["occasion"]:
        plan["label"] = years.pop()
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
        else:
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
            p["keeper"] = "Attendant"
    while p["secret"] in [
        plan["lead"].lower(),
        *(v.lower() for v in p["topics"].values()),
    ]:
        p["secret"] = "old " + p["secret"]
    if p["letter"] == p["decision"]:
        p["decision"] = "sealed " + p["decision"]
    if p["souvenir"] == p["token"].split()[-1]:
        p["souvenir"] = "sketchbook" if p["souvenir"] == "album" else "album"
    if "marks" in p:
        separate_symbols(p)
        distinct(p["test"], *p["marks"].values())
    one, two = plan["instrument"], plan["signal"]
    if p["proof"] in (one, two, p["souvenir"]):
        p["proof"] = next(
            n
            for n in ("instructions", "directions", "guide", "markings")
            if n not in (one, two, p["souvenir"])
        )
    p.update({k: plan[k] for k in ("firstVerb", "instrument", "secondVerb", "signal")})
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
        p["places"][key] = re.sub(r"'S\b", "'s", room.title())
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
        item = (
            "The protagonist's own identification or ticket appropriate to this role. "
            + NOUN
        )
    return writer.write(
        "props",
        {
            k: plan[k]
            for k in (
                "brief",
                "world",
                "venue",
                "roles",
                "lead",
                "friend",
                "entry",
                "task",
                "activity",
                "origin",
                "token",
                "device",
                "sequence",
                "effect",
                "technology",
            )
        },
        f"""Place all nine scenes inside this boundary: {plan["venue"]}. Keep everyone in the same place and period as the request. This is a simple inventory of short, concrete, distinct nouns. No articles, no descriptions, no punctuation. Name nine walkable areas within this ONE location, in one or two words each. Stay inside the actual setting in the pitch. Include only areas the protagonist can reach legitimately in the time and space available. Use a room or a distinct area, never a piece of furniture. Make their purpose easy to recognise. Do not echo the JSON field names. Use a different last noun for every prop and name every place differently. The rest of the names are already fixed. All characters stay put, only you move between rooms.
The opening message is readable. Your first item enables access at GATE. At MEMORY a flat object clearly shows three pictures. The one correct image is directly related to {plan["lead"]}'s experience. Make all three choices pictures of real physical things, easy to name and distinguish. At MEETING you learn about an entirely separate token. You take it to SQUARE to show {plan["friend"]}. At STAGE use the {plan["device"]}. Finally deal with the {plan["trial"]} at TRIAL and read the document at FINALE. Do not mix up the four obstacles.""",
        {
            "places": {
                "arrival": f"Central place inside {plan['venue']} before passing the obstacle. No character names.",
                "square": "A central area where FRIEND waits.",
                "supply": "Where you find your first item.",
                "gate": "First physical obstacle, a person or device.",
                "meeting": f"A private spot to talk with {plan['roles']['lead']}.",
                "memory": "A space with an illustrated memento, near the encounter.",
                "stage": f"Work area for the {plan['device']}, such as {plan['site']}.",
                "trial": "A different area the protagonist could freely use, with the last small obstacle.",
                "finale": f"Where a {plan['roles']['you']} can face this decision, still within {plan['venue']}.",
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
            "secret": (plan["subject"],),
            "item": item,
            "keeper": "Attendant. New first name only."
            if human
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
                "diagram",
                "chart",
                "sketch",
                "plan",
                "print",
                "guidebook",
            ),
            "topics": {
                "true": "Connected to the encounter. " + SYMBOL,
                "other": "A very different shape. " + SYMBOL,
                "last": "A third distinct shape. " + SYMBOL,
            },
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
            "decision": (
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
                "report",
                "log",
                "record",
                "display",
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
    # The next continuity pass and all dialogue see only the final names.
    for key in keys:
        if kinds[key] == "object" and not is_person(objects[key], plan):
            continue
        candidates = (
            choices[plan["entry"]]
            if key == "item"
            else ("brooch", "locket", "medal", "bracelet")
        )
        used = {value.lower() for value in objects.values() if isinstance(value, str)}
        used.update(name.lower() for name in objects.get("marks", {}).values())
        used.update((plan["lead"].lower(), plan["friend"].lower()))
        name = next((noun for noun in candidates if noun not in used), candidates[0])
        while name in used:
            name = "old " + name
        objects[key] = name
        if key == "token":
            # Never attribute the rejected object's appearance or history
            # to its replacement. All conversations are still unwritten.
            plan["origin"] = f"{plan['lead']} has brought a {name}."
            plan["sign"] = "a nick along the edge"
    plan["token"] = objects["token"]


def plan_disk(writer, brief, seed):
    plan = design(writer, brief)
    writer.report(stage="Casting the story", progress=14)
    objects = props(writer, plan)
    inventory_review(writer, plan, objects)
    edit(writer, plan, objects)
    writer.report(title=plan["title"])
    return dict(plan=plan, props=objects, trial=roll_trial(plan, objects, seed))
