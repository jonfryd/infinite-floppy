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
    "adjust",
    "dial",
    "set",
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
        used = set()
        for label, item in commands.items():
            phrases = [phrasing(p) for p in item.values()]
            good = []
            for word in phrases:
                if (
                    not re.fullmatch(r"[a-z][a-z' -]{1,36}", word)
                    or len(word.split()) > 6
                    or word in used
                ):
                    continue
                if available(word, blocked, movement, destinations):
                    good.append(word)
            if not good and attempts >= 3:
                # A natural phrase may still collide with a parser verb.
                # This is also the form shown by VERBS in the game.
                good = [
                    "try " + word
                    for word in phrases
                    if re.fullmatch(r"[a-z]+ [a-z' -]{1,25}", word)
                    and len(word.split()) <= 5
                    and "try " + word not in used
                    and word.split()[0]
                    not in {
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
                ]
            if not good:
                raise ValueError(
                    f"For {label} replace '{phrases[0]}' with a different short imperative starting with a new verb."
                )
            item["command"] = good[0]
            item["also"] = good[-1]
            used.add(good[0])

    commands = writer.write(
        "actions",
        {"moves": requests, "unavailable": sorted(blocked)},
        """Restore the missing command BETWEEN the two lines of each exchange. Describe the intentional action 'you' actually perform in the RESULT, using the words in the scene. The last two exchanges are consecutive. The first must make the second possible. Do not anticipate the next move or describe someone else's actions. Use the shortest everyday imperative a reader could guess from the BEFORE line. Prefer a simple common verb and noun. Omit adverbs, pronouns, adjectives and articles unless essential. If another person witnesses or shares an action, do not make that person its target. No abstract goals or multiple actions. Each command must be different and start with a verb outside unavailable. If a verb is unavailable, choose a concrete gesture that achieves the same thing. Aim for two words. Also suggest a second natural way to say exactly the same thing, using a familiar alternative verb with the same target. Give the most likely wording first.""",
        {
            k: {
                "command": "A natural imperative. Two or three words.",
                "also": "Same action and target with a different short verb.",
            }
            for k in requests
        },
        check=check,
        temperature=0.46,
    )
    plan["moves"] = {k: v["command"] for k, v in commands.items()}
    plan["alternatives"] = {}
    for label, item in commands.items():
        key, field = SLOTS[label]
        board[key][field] = item["command"]
        alternate = item["also"]
        # An alternative is optional. Only keep it if its first word is
        # free. That protects any shorter noun-taking verb in another room.
        if alternate.split()[0] not in blocked and alternate.split()[0] not in {
            w.split()[0]
            for w in (*plan["moves"].values(), *plan["alternatives"].values())
        }:
            plan["alternatives"][label] = alternate


def bind(book, label, key):
    """Preserve noun parsing for actions on visible people and objects.

    Gestures with no visible target can stand on their own. Full commands
    are unique. Never let a short form consume another action or direction.
    """
    moves = book.plan["moves"]
    command = moves[label]
    other = book.plan.get("alternatives", {}).get(label, "")
    head = command.split()[0]
    unique = sum(text.split()[0] == head for text in moves.values()) == 1
    used = {phrase for v in book.verbs.values() for phrase in v["phrases"]}

    def variants(text, alternate):
        for phrase in dict.fromkeys(
            (
                text,
                re.sub(r" (?:the|a|an) ", " ", text),
                text.replace("-", " "),
                alternate,
                re.sub(r" (?:the|a|an) ", " ", alternate),
            )
        ):
            if (
                phrase
                and phrase not in used
                and phrase not in (set(moves.values()) - {command})
            ):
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
                    alternate = (
                        re.sub(r" (?:the|a|an)$", "", other[: -len(suffix)])
                        if other.endswith(suffix)
                        else ""
                    )
                    book.verbs[label] = verb(
                        list(variants(verb_part, alternate)), noun()
                    )
                    return [target]
    book.verbs[label] = verb(list(variants(command, other)))
    return []
