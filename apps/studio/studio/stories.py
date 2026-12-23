"""Story planning. Refine dramatic beats before naming clickable world objects."""

import random
import re

from .author import Author
from .perspective import perspective, viewpoint, needs_trail, trail
from .continuity import edit
from .naming import distinct, first_name, mentions, plain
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


def account(writer, brief, story):
    """What does the player need to learn before deciding how to act?"""
    revelations = story.get("revelations")
    discovery = (
        "What facts does the protagonist learn before making a decision? "
        "Reveal the requested news explicitly now, including the reason it matters. "
        "Keep all future commitments and decisions open for the player. "
        "Answer questions about the past only."
        if revelations
        else "What simple discovery answers the question?"
    )
    facts = {
        "request": brief,
        **({"encounter": story["encounter"]} if "encounter" in story else {}),
        "protagonist": story["roles"]["you"],
        "talking_to_me_now": {story[k]: story["roles"][k] for k in ("lead", "friend")},
        "question": story["question"],
        **({"news_to_reveal": revelations} if revelations else {}),
        "limits": story["constraints"],
        **({"local_rule": story["custom"]} if story["custom"] else {}),
    }
    if needs_trail(story.get("perspective")):
        # Keep the direction of travel and the origin of a clue straight.
        # Write the constraints before asking for the in-game explanation.
        return writer.write(
            "account",
            facts,
            f"""{discovery} Write the passage where {story["lead"]} shares what they know at first hand. Answer only what was asked. If the question is WHO, identify them and their reason. If it is WHY, give one concrete cause. Stick to the original event. When the request already gives the situation, show us what it looks like up close. No extra incident, new danger or technical explanation. Preserve relative positions and who belongs to which group. Both witnesses are in reach. Any missing individuals are elsewhere.
Narrator, plain everyday English. Address the protagonist as 'you', their group as 'your'. Only established facts, no advice, solutions, dialogue or instructions. Stop before anyone decides how to respond.""",
            {
                "positions": "Where is the trouble relative to you? Keep the exact directions from the request. 12 words.",
                "answer": "Direct answer in one sentence. If there is a message, who deliberately sent it and why? 14 words.",
                "need": "Give the current situation of whoever needs help in the brief, or just your own if this is a personal journey. What is missing? No solution. 14 words.",
                "confirmation": f"Begin with {story['lead']} and what they observed. Retell the answer IN FULL including the cause or sender, where those affected are now and what they lack. The reader already knows how you communicate. No gestures, new powers or new groups. Three complete sentences in plain language, 40 words.",
            },
            temperature=0.36,
            deliberate=True,
        )
    return writer.write(
        "account",
        facts,
        f"""{discovery} Work backwards from the actual request. What would one of these people be able to do as part of their normal routine? Use ordinary means as intended. No tricks, coincidences, new machinery, subplot, punishment or extra complication. Both people talking to me are alive and here now. Anyone absent or out of reach is a different person.
If someone needs help, find an ordinary way of helping them within the limits. Do not mistake someone else's wish for the protagonist's objective. When the question is what happened, explain the whole event in time order. Give a deliberate act one cause and a name. Include the person's motivation and what made the event possible as well as anything that seemed puzzling. Stop before the protagonist decides what to do next.
Write the actual passage the reader will see. {story["lead"]} tells us the answer. What does this person know at first hand? Third person narration. No quotations or stage directions. Names and everyday English.""",
        {
            "opportunity": "One routine thing someone here can do. Who can normally do this and what means are already at their disposal? 16 words.",
            "confirmation": (
                f"Begin with {story['lead']}. Give the complete explanation. Include who, why, how. "
                + (
                    "Include the news in full. Nothing is agreed or decided yet. "
                    if revelations
                    else "This passage must answer the entire question on its own. "
                )
                + "Two sentences, 42 words."
            ),
        },
        temperature=0.38,
        deliberate=True,
    )


def check_attribution(writer, story, observation, token):
    """Check who handled the prop when both people describe each other."""
    noun = token.split()[-1]
    if not (
        mentions(observation, noun)
        and mentions(story["confirmation"], noun)
        and mentions(observation, story["lead"])
        and mentions(story["confirmation"], story["friend"])
    ):
        return
    actors = ("unstated", story["lead"], story["friend"])
    reading = writer.write(
        "attribution",
        {"earlier": observation, "later": story["confirmation"]},
        """Find a specific physical action explicitly described in BOTH accounts. Ignore who saw it or told us. Handling an object is different from looking at it. If the two passages describe different actions, answer none and unstated for both. Otherwise, for each passage identify who PERFORMED that one action. Follow pronouns and subordinate clauses carefully. Never infer a name from something only the other passage says.""",
        {
            "action": "The SAME transitive verb and object in both passages or none.",
            "earlier": actors,
            "later": actors,
        },
        temperature=0.12,
        deliberate=True,
    )
    if reading["action"].lower() != "none" and {
        reading["earlier"],
        reading["later"],
    } == {story["lead"], story["friend"]}:
        raise ValueError(
            "The accounts disagree on who did something. Only describe a physical detail "
            f"{story['friend']} noticed. Omit everyone else's name and actions."
        )


def check_pickup(writer, story, label, *, clue=False):
    """Keep a missing object distinct from things we can carry early on."""
    # A shared noun is a reason to check. The object might legitimately
    # be needed to do something, or it could be the very thing we seek.
    noun = label.rsplit(" ", 1)[-1]
    if not (
        noun
        and mentions(story.get("goal", ""), noun)
        and (
            mentions(story["question"], noun)
            or mentions(story.get("subject", ""), noun)
        )
    ):
        return
    reading = writer.write(
        "possession",
        {
            "situation": story["constraints"],
            "objective": story["goal"],
            "later_account": story["confirmation"],
            "proposed_pickup": label,
        },
        """Check continuity. Could the protagonist already be carrying this exact object BEFORE learning what happened, without changing the later account or resolving the objective? Choose unavailable if this is the missing object itself, must still be elsewhere, or has yet to be recovered. Choose available if the protagonist can plausibly have it now and the point is to use, fix, deliver or learn about it. A different object with a similar name can also be available.""",
        {"status": ("unavailable", "available")},
        temperature=0.1,
    )
    if reading["status"] == "unavailable":
        replacement = (
            f"Keep the observation about the {noun}. The lead lends their own separate record "
            f"of it, such as a duplicate receipt. This record never travels with the {noun}. "
            "Use a different noun for the token. Name it in origin and explain how the lead "
            "made or received a copy. Do not invent a second missing object."
            if clue
            else "Choose a different tool with a different noun for this task."
        )
        raise ValueError(
            f"The {noun} is central to the unresolved goal. Leave it where the account places it. "
            + replacement
        )


def evidence(writer, brief, story):
    trace = needs_trail(story.get("perspective"))

    def validate(items):
        items["token"] = plain(items["token"]).lower()
        # This phrase can appear in the middle of a sentence.
        items["sign"] = re.sub(r"^(?:A|An|The) ", lambda m: m[0].lower(), items["sign"])
        distinct(items["token"])
        if trace:
            distinct(items["token"], story["subject"], story["lead"], story["friend"])
        if is_person(items["token"], story):
            if trace:
                raise ValueError("Name an observable pattern, not a person.")
            raise ValueError(
                "A keepsake must be an inanimate object. Use a little brooch or medal carried by the person instead."
            )
        if len(items["token"].split()) > 3:
            raise ValueError("The token must be one or two short words.")
        # A trace stays in place. Also honour a specific keepsake the
        # player asked the lead to bring, which is fixed in the schema.
        if not trace and not named:
            check_pickup(writer, story, items["token"], clue=True)
        check_attribution(writer, story, items["observation"], items["token"])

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
    exchange = (
        f"{lead} points out a recurring sensation caused by this event. It can be perceived at a distance and remembered, long before you reach the actual site. Later we describe the sensation to {friend} who recognizes it. The cause itself remains out of sight. Nothing changes hands. Keep the answer hidden."
        if trace
        else f"{lead} lends us a small object to show {friend}. Use the exact thing in the pitch where specified. Otherwise use something present in the events above that {friend} would recognize. It can jog the memory. Never proof on its own. It stays in {lead}'s possession until the lending."
    )
    return writer.write(
        "evidence",
        {
            "pitch": brief,
            "you": story["roles"]["you"],
            "lead": [lead, story["roles"]["lead"]],
            "observer": [friend, story["roles"]["friend"]],
            "question": story["question"],
            "later_explanation": story["confirmation"],
            "constraints": story["constraints"],
            **({"local_rule": story["custom"]} if story["custom"] else {}),
        },
        f"""The reader will visit {friend} and {lead} in turn. We have already written the later explanation. Write the clue that comes just before it. Give the reader a fair chance to work something out before hearing the explanation. What did {friend} see or hear that links a particular person to a particular action, or shows a way forward? State the connection clearly. Keep it literal and simple. Do not introduce any other explanation, actors, subplot, times or dates. No conclusions or orders. Third person with actual names. No quotations or stage directions.
{exchange}""",
        {
            "observation": f"Begin with {friend}. The specific detail they noticed that now matters. Refer to people by name. One sentence. 20 words.",
            "token": "Name the distant effect only, such as a sound, a scent, a vibration or a glow. One or two words. Omit the article."
            if trace
            else (keepsake,)
            if named
            else "The small object. One or two words. Omit the article.",
            "sign": "A sensory detail, e.g. a rising pitch. Noun phrase with article, under five words."
            if trace
            else "One distinctive visible detail on that object. A noun phrase including the article. Under 5 words.",
            "origin": f"How {lead} can reveal this trace, and why {friend} would recognize it from a description."
            if trace
            else f"Why {lead} carries this and how {friend} would recognize it. One sentence.",
        },
        check=validate,
        temperature=0.42,
    )


def deduction(technology, seed, requested="any"):
    # The author decides what belongs in this world. A seeded draw avoids
    # always choosing the same kind of device for otherwise different tales.
    available = {
        "natural": ("patterns", "echoes"),
        "ancient": ("symbols",),
        "clockwork": ("symbols", "clock"),
        "modern": ("symbols", "clock", "combination"),
    }
    if requested in available[technology] or (
        technology == "clockwork" and requested == "combination"
    ):
        return requested
    return random.Random(f"trial:{seed}").choice(available[technology])


def premise(writer: Author, brief: str):
    profile = perspective(writer, brief)
    # Keep prompt-derived prose in the private draft. A receipt can show
    # how Studio interpreted the request without giving away the puzzles.
    writer.report(
        capabilities={
            key: profile[key]
            for key in (
                "handling",
                "information",
                "communication",
                "composition",
                "scenery",
                "movement",
            )
        }
    )
    writer.viewpoint = viewpoint(profile)
    story = treatment(writer, brief)
    if writer.viewpoint:
        story["perspective"] = profile
    return story


def design(writer: Author, brief: str, story):
    chosen = direction(writer, brief, story)
    chosen["trial"] = deduction(
        chosen["technology"], writer.seed, chosen.pop("requested_puzzle", "any")
    )
    # Anchor the mechanics in tangible facts. Keep the evidence, its owner
    # and the dramatic news together for every subsequent writer.
    story["confirmation"] = account(writer, brief, story)["confirmation"]
    story.update(evidence(writer, brief, story))
    for k, n in (("label", 12), ("genre", 24)):
        if len(chosen[k]) > n:
            chosen[k] = chosen[k][: n + 1].rsplit(" ", 1)[0][:n]
    plan = dict(brief=brief, **story, **chosen)
    plan.pop("keepsake")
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
    if kind in {"patterns", "echoes"}:
        count = "two" if kind == "echoes" else "three"
        return {
            "test": f"Where the SAME kind of sensory trace as the token is perceived. Name a source which produces {count} signals in one burst. "
            + NOUN,
            "marks": {
                s: "One short distinct English word for a color, sound or shape perceived in this trace. All three clearly different, of one kind and in the same sense as the token."
                for s in ("a", "b", "c")
            },
        }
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


def separate_inventory(p, plan):
    """Anything picked up can share scope with every object in the game."""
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
    fixed = [plan["lead"], plan["friend"], one, two, *p.get("marks", {}).values()]
    fixed.extend(
        p[k] for k in ("letter", "keeper", "souvenir", "proof", "test", "decision")
    )
    for key, prefix in (("item", "spare"), ("token", "keepsake")):
        while p[key] in [name.lower() for name in fixed]:
            p[key] = prefix + " " + p[key]
        fixed.append(p[key])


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
        # This person is neither of the people we interview. Don't call
        # them by another character's job when their names collide.
        taken = {plan[k].lower() for k in ("lead", "friend")}
        taken.update(
            role.lower().split()[-1] for role in plan.get("roles", {}).values()
        )
        if p["keeper"].lower() in taken:
            raise ValueError(
                "Give the person at the entrance a different first name. No job title or member of the cast."
            )
    while p["secret"] in [
        plan["lead"].lower(),
        *(v.lower() for v in p["topics"].values()),
    ]:
        p["secret"] = "old " + p["secret"]
    if trail(plan):
        # Information that travels by memory is a conversational topic.
        # It must resolve independently of every other learned topic.
        distinct(p["secret"], p["token"], plan["lead"], *p["topics"].values())
        if p["letter"] == p["decision"]:
            p["decision"] = f"{p['decision']} source"
        p["marks"] = {key: value.lower() for key, value in p["marks"].items()}
        # Don't give the signal and the experiment in the previous room
        # the same command. They supply different pieces of evidence.
        targets = (p["proof"], plan["instrument"], plan["signal"])
        if p["test"] in targets:
            p["test"] = "returning " + p["token"]
        distinct(p["test"], *p["marks"].values())
        distinct(*targets)
    else:
        separate_inventory(p, plan)
    p.update({k: plan[k] for k in ("firstVerb", "instrument", "secondVerb", "signal")})
    for key, room in p["places"].items():
        if room.lower() == key and trail(plan):
            raise ValueError(f"Name a real feature of the habitat instead of {key}.")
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
        if trail(plan):
            prepare(items, plan)
            return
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
        check_pickup(writer, plan, plain(items["item"]))
        prepare(items, plan)

    attended = plan["entry"] not in PHYSICAL
    item = "Thing you pick up for the initial task. Different noun from token. " + NOUN
    if plan["entry"] == "show":
        item = (
            "The protagonist's own identification or ticket appropriate to this role. "
            + NOUN
        )
    fields = {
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
        "keeper": "A third person at the entrance. A different first name only, no title."
        if attended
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
            "true": f"Something that belongs with the {plan['token']} or its owner. A literal connection. "
            + SYMBOL,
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
    }
    puzzle = f"""The opening message is readable. Your first item enables access at GATE. At MEMORY a flat object clearly shows three pictures. The one correct image is directly related to {plan["lead"]}'s experience. Make all three choices pictures of real physical things, easy to name and distinguish. At MEETING you learn about an entirely separate token. You take it to SQUARE to show {plan["friend"]}. At STAGE use the {plan["device"]}. Finally deal with the {plan["trial"]} at TRIAL and read the document at FINALE. Do not mix up the four obstacles."""
    if trail(plan):
        # The same nine locations serve both designs. Clues come directly
        # from the surroundings and are compared from memory.
        puzzle = f"""At ARRIVAL you perceive an invitation from the lead through this medium. At SUPPLY examining the {plan["item"]} teaches you to {plan["cross"]} the {plan["keeper"]} at GATE. At MEMORY a feature in this setting contains three distinct recognizable patterns. The right one marks where {plan["lead"]} first noticed the {plan["token"]}. You observe the same trace at MEETING and describe it from memory to {plan["friend"]}. At STAGE the {plan["device"]} can be investigated. At TRIAL compare another burst of signals with the token to find evidence at FINALE. Everything is perceived directly. No written clues or things to carry. Use unambiguous nouns from this environment, no abstract jargon. Never reuse the same name for two clues."""
        fields["places"].update(
            supply="Where you can perceive the first clue.",
            gate="Where a local obstacle blocks the way.",
            memory="Home of the three patterns, near the encounter.",
        )
        fields.update(
            letter="A trace of a call or invitation detectable in this medium, a short noun. "
            + NOUN,
            item=(plan["item"],),
            keeper=(plan["keeper"],),
            souvenir="Local surface or phenomenon in which three patterns appear. "
            + NOUN,
            topics={
                k: (
                    "A distinctive shape that serves as a landmark. "
                    if k == "true"
                    else "A different familiar shape. "
                )
                + "One easy concrete noun from this habitat, never the token or the opening topic."
                for k in ("true", "other", "last")
            },
            # Studying the feature itself teaches the experiment. Its name
            # was already disambiguated from both targets in field_task.
            proof=(plan["device"],),
            decision="A physical feature which will confirm some part of the central discovery when examined. "
            + NOUN,
        )
    areas = "reachable" if trail(plan) else "walkable"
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
        f"""Place all nine scenes inside this boundary: {plan["venue"]}. Keep everyone in the same place and period as the request. This is a simple inventory of short, concrete, distinct nouns. No articles, no descriptions, no punctuation. Name nine {areas} areas within this ONE location, in one or two words each. Stay inside the actual setting in the pitch. Include only areas the protagonist can reach legitimately in the time and space available. Use a room or a distinct area, never a piece of furniture. Make their purpose easy to recognise. Do not echo the JSON field names. Use a different last noun for every prop and name every place differently. The rest of the names are already fixed. All characters stay put, only you move between rooms.
{puzzle}""",
        fields,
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
        case "echoes":
            # Both observations are needed. Neither one alone identifies
            # which signal is common to the two sources.
            first, same, other = rng.sample(list(props["marks"].values()), 3)

            def pair(a, b):
                return " and ".join(rng.sample([a, b], 2))

            return dict(
                clue=f"The second pair of signals is {pair(other, same)}.",
                stamp=f"The first pair of signals is {pair(first, same)}.",
                instruction="CHOOSE the signal common to both pairs.",
                wrong="Compare the two pairs. Only one signal appears twice.",
                answer=same,
            )
        case "symbols" | "patterns":
            marks = list(props["marks"].values())
            first, center, end = rng.sample(marks, k=3)
            left, right = rng.sample([first, end], k=2)
            early, late = rng.choice([(first, center), (center, end)])
            names = ", ".join(rng.sample(marks, k=3))
            if plan["trial"] == "patterns":
                return dict(
                    clue=f"Three signals, in no particular order, {names}. {left.capitalize()} and {right.lower()} never follow each other directly.",
                    stamp=f"{early.capitalize()} comes before {late.lower()}.",
                    instruction="CHOOSE the last signal.",
                    wrong=f"{end.capitalize()} and {first.lower()} go at opposite ends. Which comes after {center.lower()}?",
                    answer=end,
                )
            return dict(
                clue=f"Three emblems, {names}. {left.capitalize()} and {right.lower()} never touch.",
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
        {
            "item": objects["item"],
            "token": {"name": objects["token"], "visible_detail": plan["sign"]},
        },
        f"""Classify each English noun phrase FOR THE THING IT ACTUALLY NAMES. Use object for an inanimate thing a person could carry. A handwritten or printed document is an object even when it records an abstract agreement. Use the visible detail to tell which sense of a word is meant. In a magical setting a fallen star can also be a handheld object. People, groups and animals are living. Locations are places. Actions, jobs, promises and memories are ideas. Buildings and full-size statues are oversized. This is the setting: {plan.get("genre", "fiction")}.""",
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


def plan_disk(writer, brief, seed, story):
    plan = design(writer, brief, story)
    writer.report(stage="Casting the story", progress=14)
    objects = props(writer, plan)
    if not trail(plan):
        inventory_review(writer, plan, objects)
    edit(writer, plan, objects)
    writer.report(title=plan["title"])
    return dict(plan=plan, props=objects, trial=roll_trial(plan, objects, seed))
