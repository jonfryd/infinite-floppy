"""Translate a bounded set of story designs into ordinary v0.1 records."""

import re
from .naming import spellings
from .perspective import trail
from .editing import attribution
from .stories import ROOMS

# Each map keeps the supply and the first obstacle accessible in either order.
MAPS = {
    "courtyard": [
        ("arrival", "north", "square"),
        ("square", "west", "supply"),
        ("square", "east", "gate"),
        ("square", "north", "meeting"),
        ("meeting", "east", "memory"),
        ("meeting", "west", "stage"),
        ("stage", "north", "trial"),
        ("trial", "east", "finale"),
    ],
    "terraces": [
        ("arrival", "east", "square"),
        ("arrival", "west", "supply"),
        ("square", "north", "gate"),
        ("square", "east", "meeting"),
        ("meeting", "north", "memory"),
        ("gate", "north", "stage"),
        ("stage", "east", "trial"),
        ("trial", "north", "finale"),
    ],
    "quays": [
        ("arrival", "north", "square"),
        ("square", "north", "supply"),
        ("square", "west", "gate"),
        ("gate", "north", "meeting"),
        ("meeting", "west", "memory"),
        ("square", "east", "stage"),
        ("stage", "south", "trial"),
        ("trial", "east", "finale"),
    ],
}
BACK = {"north": "south", "south": "north", "west": "east", "east": "west"}
STEPS = {
    "meeting": "opened",
    "stage": "answered",
    "trial": "performed",
    "finale": "solved",
}


def fact(key, value=True, blocked=None):
    result = {"op": "fact", "id": key, "value": value}
    if blocked:
        result["blocked"] = blocked
    return result


def move(entity, to):
    return {"op": "moveEntity", "entity": entity, "to": to}


def cue(sound):
    return {"op": "cue", "asset": sound}


def names(name):
    """Put the unambiguous full name first. Add familiar short forms."""
    noun = re.sub(r"^(?:an?|the) ", "", name.lower())
    words = noun.split()
    short = words[-1].strip(".,!?")
    forms = [noun, short, noun.replace("-", " "), *spellings(noun)]
    if len(words) > 2:
        forms.append(" ".join(words[-2:]))
    if short.endswith("s") and len(short) > 4 and not short.endswith("ss"):
        forms.append(short[:-1])
    if len(words) > 1 and words[0].endswith("'s"):
        forms.append(words[0][:-2])
    return list(dict.fromkeys(f for f in forms if f))


# Common ways the writer and players refer to the same physical object.
# Scoped to props, never to people, topics, destinations or final choices.
EQUIVALENTS = [
    ("photo", "photograph", "polaroid", "snapshot", "picture"),
    ("film", "film roll", "roll of film", "film canister"),
    ("cloth", "rag"),
    ("flashlight", "torch"),
    ("play button", "play"),
    ("ornament", "bauble", "decoration"),
    ("pass key", "passkey", "key"),
    ("doorknob", "knob", "door handle", "handle"),
    ("footage", "video", "recording", "tape"),
    ("aerial", "antenna"),
    ("sketchbook", "sketch book", "book"),
    ("shutter", "shutter button", "button"),
    ("barrier", "bar", "safety bar"),
    ("phone", "mobile", "cellphone", "smartphone"),
    ("lock", "combination lock", "padlock"),
]


def prop_names(label, text):
    """Expand a physical noun in the data. Keep the M1 grammar unchanged."""
    base = label.lower()
    words = set(names(base))
    result = []
    for group in EQUIVALENTS:
        if group[0] in words or base in group:
            result.extend(group)
    # Also accept the container alone if the prose describes a packaged item.
    for container in (
        "case",
        "box",
        "frame",
        "tube",
        "reel",
        "strip",
        "card",
        "badge",
        "roll",
        "canister",
    ):
        phrase = base + " " + container
        if re.search(r"\b" + re.escape(phrase) + r"\b", text, re.I):
            result.extend((phrase, container))
    # Accept a visible adjective, including on the other side of a
    # preposition ("tape the spoons to the brass doorknob").
    for form in dict.fromkeys([base, *result]):
        if not form:
            continue
        pattern = r"\b(?:the|your|an?) ([a-z-]+ " + re.escape(form) + r")\b"
        for match in re.finditer(pattern, text, re.I):
            result.append(match[1].lower())
    return list(dict.fromkeys(result))


def kinship(introduction):
    """Offer familiar forms only after a character is introduced as family."""
    relationship = re.search(
        r"\byour (?:\w+ ){0,2}(mother|mom|mum|father|dad|brother|sister|uncle|aunt|cousin|sibling)\b(?!'s)",
        introduction,
        re.I,
    )
    if not relationship:
        return []
    noun = relationship[1].lower()
    family = next(
        (
            group
            for group in (("mother", "mom", "mum"), ("father", "dad"))
            if noun in group
        ),
        (noun,),
    )
    return [prefix + word for prefix in ("", "my ") for word in family]


def reserve_names(table):
    """Keep shorthand only when it cannot mask another in-scope full name.

    Two objects fixed in different rooms never share scope. Portable props
    and learned topics may travel together for the entire rest of the story.
    """
    for key, item in table.items():
        reserved = {
            other["aliases"][0]
            for k, other in table.items()
            if k != key
            and (
                other.get("portable")
                or item.get("portable")
                or item.get("placement") == other.get("placement")
            )
        }
        full, *short = item["aliases"]
        if full in reserved:
            raise ValueError(f"Two objects share the name {full!r} in the same room.")
        item["aliases"] = [full, *(x for x in short if x not in reserved)]


def verb(phrases, *args):
    return {"phrases": phrases, "args": list(args)}


def noun(*preps, kind="entity"):
    return {"kind": kind, **({"prepositions": list(preps)} if preps else {})}


def vocabulary():
    return {
        "read": verb(["read", "study"], noun()),
        "examine": verb(
            ["examine", "x", "look at", "inspect", "check", "search"], noun()
        ),
        "take": verb(["take", "get", "pick up", "grab", "collect"], noun()),
        "use": verb(
            ["use", "apply"],
            noun(),
            noun("on", "with", "in", "to", "onto", "around", "from"),
        ),
        "give": verb(["give", "hand", "offer", "bring"], noun(), noun("to")),
        "show": verb(["show", "present"], noun(), noun("to")),
        "talk": verb(["talk to", "talk", "speak to", "speak with", "greet"], noun()),
        "ask": verb(["ask", "question"], noun(), noun("about", "on", kind="topic")),
        "tell": verb(["tell", "confide in"], noun(), noun("about", "of", kind="topic")),
    }


def choice_phrases(phrase, verbs, nouns):
    """Offer the plain choice whenever it can't hide another valid command."""
    used = {p for form in verbs.values() for p in form["phrases"]}
    qualified = [
        p for p in ("decide to " + phrase, "decide " + phrase) if p not in used
    ]
    # Movement, observation shortcuts, player settings and our escape prefix.
    reserved = {
        "go",
        "head",
        "walk",
        "enter",
        "move",
        "look",
        "decide",
        "music",
        "sound",
        "crt",
    }
    if " " not in phrase or phrase.split()[0] in reserved or phrase in used:
        return qualified
    # M1 takes the longest phrase. TALK PRIVATELY can safely coexist with
    # TALK TO and TALK. TAKE KEY would steal TAKE <object> if a key exists.
    for prefix in used:
        if phrase.startswith(prefix + " "):
            tail = phrase[len(prefix) + 1 :]
            head = re.sub(r"^(?:an?|the) ", "", tail).split()[0]
            if head.isdigit() or any(head in name.lower().split() for name in nouns):
                return qualified
    return [phrase, *qualified]


def dynamic_verb(verbs, identifier, phrase, *, reserve=None):
    synonyms = (
        ("draw", "close", "shut", "pull"),
        ("rewind", "wind back", "scroll back"),
        ("uncover", "unveil", "reveal"),
        ("raise", "lift"),
        ("lower", "drop"),
        ("turn", "twist", "rotate"),
        ("press", "push"),
        ("hit", "strike"),
        ("pull", "tug"),
        ("place", "put"),
        ("light", "ignite"),
        ("open", "unseal"),
        ("ring", "sound"),
    )
    phrase = phrase.lower()
    used = {p: key for key, v in verbs.items() for p in v["phrases"]}
    if phrase in used:
        return used[phrase]
    extra = [
        p
        for group in synonyms
        if phrase in group
        for p in group
        if p != phrase and p not in used and p != reserve
    ]
    verbs[identifier] = verb([phrase, *extra], noun())
    return identifier


def connect(rooms, plan, obstacles):
    for source, direction, dest in MAPS[plan]:
        step = STEPS.get(dest)
        for start, travel, end in [
            (source, direction, dest),
            (dest, BACK[direction], source),
        ]:
            rooms[start]["exits"][travel] = {
                "target": end,
                "when": [fact(step)] if step else [],
                "blocked": obstacles[step] if step else "The way is clear.",
            }


def with_scenery(detail, event):
    """Keep the playable description intact if a scenery pass repeats it."""

    def words(text):
        return set(re.findall(r"[a-z]+", text.lower())) - {"the", "a", "an"}

    background = words(detail)
    overlap = background & words(event)
    # Two descriptions of the same view can use different adjectives or
    # word order. Keep the one that also tells the player what happens.
    content = {w for w in overlap if len(w) >= 4} - {
        "your",
        "from",
        "with",
        "into",
        "this",
        "that",
        "where",
        "they",
    }
    if (background and len(overlap) >= 0.8 * len(background)) or len(content) >= 3:
        return event
    return f"{detail} {event}"


def rooms_for(disk):
    props, rooms = disk["props"], disk["rooms"]
    one, two, three, endings = (disk[k] for k in ("one", "two", "three", "endings"))

    # Name every critical noun in text, including when a prose draft implied it.
    def anchored(line, *objects):
        missing = [obj for obj in objects if obj.lower() not in line.lower()]
        return line + ("  ·  " + "  ·  ".join(missing) if missing else "")

    cast = disk["plan"]
    examine = "Examine" if trail(cast) else "Read"
    text = {
        "arrival": one["opening"] + f"\n{examine} the {props['letter']}.",
        "square": anchored(one["ally"], cast["friend"]),
        "supply": anchored(one["find"], props["item"]),
        "gate": anchored(one["gate"], props["keeper"]),
        "meeting": anchored(two["entrance"], cast["lead"]),
        "memory": anchored(two["souvenir"], props["souvenir"]),
        "stage": anchored(
            three["stage"], props["proof"], props["instrument"], props["signal"]
        ),
        "trial": (
            f"The {props['test']} reminds you of the {props['token']}. "
            if trail(cast)
            else f"The {props['test']} bears a mark like the one on the back of your {props['token']}. "
        )
        + three.get("link", ""),
        "finale": anchored(endings["arrival"], props["decision"]),
    }
    result = {}
    for key in ROOMS:
        name = props["places"][key]
        texture = rooms[key]["texture"]
        result[key] = {
            "name": name,
            "aliases": names(name),
            "exits": {},
            "description": text[key]
            if key == "arrival"
            else with_scenery(texture, text[key]),
            "scene": key,
            "score": "tension" if key in ("stage", "trial", "finale") else "walk",
        }

    def changed(room, flag, description, scene=None):
        variant = {"when": [fact(flag)], "description": description}
        if scene:
            variant["scene"] = scene
        result[room].setdefault("variants", []).append(variant)

    changed(
        "arrival", "read_note", anchored(rooms["arrival"]["texture"], props["letter"])
    )
    if not trail(cast):
        changed("supply", "collected", rooms["supply"]["texture"])
    changed("square", "revealed", one["ally"])
    changed("gate", "opened", one["after"], "open_gate")
    changed("meeting", "answered", attribution(cast["lead"], cast) + three["order"])
    changed(
        "meeting",
        "revealed",
        anchored(two["later"], cast["lead"])
        + f"\nASK {cast['lead'].upper()} ABOUT {three['topic'].upper()}.",
    )
    changed("meeting", "trusted", anchored(two["later"], cast["lead"]))
    changed(
        "meeting", "invited", anchored(two["present"], cast["lead"], props["token"])
    )
    changed("meeting", "shared", anchored(two["clue"], cast["lead"]), "shared")
    changed("stage", "performed", three["after"], "performed")
    changed("trial", "solved", three["solved"])
    return result
