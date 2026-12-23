"""Let a protagonist perform a particular gesture, alone or with a target."""

import re

from .layout import names, noun, verb
from .naming import plain
from .perspective import RESERVED

# A question or a direction stays part of the engine grammar. Restore
# the simple gestures which the older evidence puzzles had reserved.
CONTROL = (
    RESERVED
    | frozenset(
        "export import settings credits menu north south east west up down".split()
    )
) - {
    "join",
    "listen",
    "hear",
    "focus",
    "challenge",
    "confront",
    "doubt",
    "touch",
}
SLOTS = {
    "participate": ("meeting", "command"),
    "act_supply": ("supply", "command"),
    "act_gate": ("gate", "command"),
    "act_memory": ("memory", "command"),
    "perform_one": ("stage", "command"),
    "perform_two": ("stage", "then"),
}


def phrasing(value):
    return plain(value).lower().removeprefix("you ")


def available(phrase, blocked, movement, destinations):
    head, _, rest = phrase.partition(" ")
    if head not in blocked:
        return True
    # M1 takes the longest phrase. Keep LOOK AROUND and LOOK AT ...,
    # but allow a gesture like LOOK AWAY. A movement verb can describe
    # an action in place provided it cannot mask an actual exit.
    if head == "look":
        return bool(rest) and rest.split()[0] not in ("at", "around")
    if head == movement:
        return (
            bool(rest)
            and rest.split()[0] not in ("into", "to", "the")
            and rest not in destinations
        )
    return False


def approve(writer, plan, board, lines):
    """Use whole imperatives. Never turn 'lean closer' into 'lean object'."""
    requests = {
        label: {
            "before": lines[key]["first" if field == "then" else "observe"],
            "result": lines[key]["first" if label == "perform_one" else "result"],
        }
        for label, (key, field) in SLOTS.items()
        if field in board[key]
        and not (key in ("supply", "gate") and plan["entry"] == "combine")
    }
    movement = plan.get("perspective", {}).get("movement", "")
    blocked = set(CONTROL)
    if movement:
        blocked.add(movement)
    destinations = set("n s e w u d north south east west up down".split())
    for step in board.values():
        if "place" in step:
            destinations.update(names(step["place"]))
    if plan["entry"] == "act":
        # These inventory verbs have no other meaning on a hands-free disk.
        blocked = blocked - {
            "take",
            "get",
            "grab",
            "give",
            "show",
            "offer",
            "hand",
            "bring",
            "present",
        }

    attempts = 0

    def check(commands):
        nonlocal attempts
        attempts += 1
        seen = set()
        for label, text in commands.items():
            phrase = phrasing(text)
            if not available(phrase, blocked, movement, destinations):
                if (
                    attempts < 3
                    or " " not in phrase
                    or phrase.split()[0]
                    in {
                        "go",
                        "head",
                        "walk",
                        "enter",
                        "move",
                        movement,
                        "music",
                        "sound",
                        "crt",
                    }
                ):
                    raise ValueError(
                        f"For {label} replace '{phrase}' with an action starting with a different verb."
                    )
                # Preserve a good multiword action without shadowing a
                # system command. This is also the form shown by VERBS.
                phrase = "try " + phrase
            if (
                not re.fullmatch(r"[a-z][a-z' -]{1,36}", phrase)
                or len(phrase.split()) > 6
                or phrase in seen
            ):
                raise ValueError(
                    f"For {label} replace '{phrase}' with a different short imperative starting with a new verb."
                )
            commands[label] = phrase
            seen.add(phrase)

    commands = writer.write(
        "actions",
        {"moves": requests, "unavailable": sorted(blocked)},
        """Restore the missing command BETWEEN the two lines of each exchange. Describe the intentional action 'you' actually perform in the RESULT, using the words in the scene. The last two exchanges are consecutive. The first must make the second possible. Do not anticipate the next move or describe someone else's actions. Use everyday English with any necessary article, object and preposition. If another person witnesses or shares an action, do not make that person its target. No abstract goals or multiple actions. Each command must be different and start with a verb outside unavailable. If a verb is unavailable, choose a concrete gesture that achieves the same thing. Use two to four words.""",
        {k: "Complete, natural imperative. Up to four words." for k in requests},
        check=check,
        temperature=0.46,
    )
    for label, phrase in commands.items():
        key, field = SLOTS[label]
        board[key][field] = phrase
    plan["moves"] = commands


def bind(book, label, key):
    """Preserve noun parsing for actions on visible people and objects.

    Gestures with no visible target can stand on their own. Full commands
    are unique. Never let a short form consume another action or direction.
    """
    moves = book.plan["moves"]
    command = moves[label]
    head = command.split()[0]
    unique = sum(text.split()[0] == head for text in moves.values()) == 1
    used = {phrase for v in book.verbs.values() for phrase in v["phrases"]}

    def variants(text):
        for phrase in dict.fromkeys(
            (
                text,
                re.sub(r" (?:the|a|an) ", " ", text),
                text.replace("-", " "),
            )
        ):
            if phrase not in used and phrase not in (set(moves.values()) - {command}):
                yield phrase

    if (
        unique
        and head not in CONTROL
        and head != book.plan.get("perspective", {}).get("movement")
    ):
        for target, entity in book.entities.items():
            if entity["placement"] != key:
                continue
            suffix = " " + entity["aliases"][0]
            if command.endswith(suffix):
                verb_part = re.sub(r" (?:the|a|an)$", "", command[: -len(suffix)])
                if verb_part not in used:
                    book.verbs[label] = verb(list(variants(verb_part)), noun())
                    return [target]
    book.verbs[label] = verb(list(variants(command)))
    return []
