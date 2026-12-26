"""Let a protagonist perform a particular gesture, alone or with a target."""

import re

from .freedom import two_voices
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


NEEDS_OBJECT = frozenset(
    "against at beneath beside for into to toward towards under with your the my their his a an".split()
)


def phrasing(value):
    return plain(value).lower().removeprefix("you ")


def available(phrase, blocked, movement, destinations):
    head, _, rest = phrase.partition(" ")
    # When a verb is unavailable the writer can accidentally drop it
    # altogether ("aloud the passage"), or omit a required target.
    if (
        head in {"aloud", "closer", "toward", "towards", "against"}
        or phrase.rsplit(" ", 1)[-1] in NEEDS_OBJECT
    ):
        return False
    if head not in blocked:
        return True
    # M1 takes the longest phrase. Keep LOOK AROUND and LOOK AT ...,
    # but allow a gesture like LOOK AWAY. A movement verb can describe
    # an action in place provided it cannot mask an actual exit.
    # Scene-based adventures advance through EXAMINE. A specific phrase
    # like READ ALOUD can coexist with the generic READ <object>.
    if head in {"read", "study"}:
        return bool(rest)
    if head == "look":
        return bool(rest) and rest.split()[0] not in ("at", "around")
    if head == movement:
        return (
            bool(rest)
            and rest.split()[0] not in ("into", "to", "the")
            and rest not in destinations
        )
    return False


def ground_move(phrase, result):
    """Restore a missing object or preposition from the protagonist's own action."""
    parts = phrase.split()
    if len(parts) == 1 and len(phrase) > 5:
        # Occasionally the model runs a verb and its object together.
        for match in re.finditer(
            r"\byou (([a-z]+) (?:your |the |a |an )?([a-z]+))\b", result.lower()
        ):
            if phrase == match[2] + match[3]:
                return match[1]
    if parts and parts[-1] in NEEDS_OBJECT:
        # A clipped command like "duck under" sometimes leaves its
        # actual target right there in the next sentence.
        match = re.search(
            rf"\byou ({re.escape(phrase)} (?:the |a |an |your |his |her |their )?[a-z'-]+(?: [a-z'-]+)?)(?=$|[,.;!?]| and | but )",
            result.lower(),
        )
        return match[1] if match else phrase
    if len(parts) != 2:
        return phrase
    verb, target = map(re.escape, parts)
    match = re.search(
        rf"\byou ({verb} (?:at|against|beneath|beside|by|on|over|into|through|towards?|to|under|with|for) (?:the |a |an )?{target})\b",
        result.lower(),
    )
    return match[1] if match else phrase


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
    for label, request in requests.items():
        key, field = SLOTS[label]
        exchange = board[key].get("exchange")
        if (
            exchange
            and request["result"]
            == exchange["first" if label == "perform_one" else "result"]
        ):
            request["intent"] = exchange[field]
    movement = plan.get("perspective", {}).get("movement", "")
    blocked = set(CONTROL)
    if two_voices(plan):
        blocked.update(("listen", "hear", "focus"))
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
            result = requests[label]["result"].lower()
            phrases = [ground_move(phrasing(p), result) for p in item.values()]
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
                    "try to " + word
                    for word in phrases
                    if re.fullmatch(r"[a-z]+ [a-z' -]{1,25}", word)
                    and len(word.split()) <= 4
                    and word.split()[-1] not in NEEDS_OBJECT
                    and "try to " + word not in used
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
            # Prefer the words in the resulting action for VERBS and
            # HINT. The first suggestion wins ties.

            def rank(word):
                for i, part in enumerate((word, word.split()[0])):
                    if re.search(r"\b" + re.escape(part) + r"\b", result):
                        return i
                return 2

            good.sort(key=rank)
            item["command"] = good[0]
            item["also"] = good[-1]
            used.add(good[0])

    spoken = any("intent" in request for request in requests.values())
    commands = writer.write(
        "actions",
        {"moves": requests, "unavailable": sorted(blocked)},
        """Restore the missing command BETWEEN the two lines of each exchange. Describe the intentional action 'you' actually perform in the RESULT, using the words in the scene. The last two exchanges are consecutive. The first must make the second possible. Do not anticipate the next move or describe someone else's actions. Use a natural imperative a reader could guess from the BEFORE line. Use the BASE form of a common verb. No past tense. Say it aloud. If a reader could ask what, whom or where, include the object and any necessary preposition. Keep simple gestures short. Leave out unnecessary adjectives and adverbs. If another person witnesses or shares an action, do not make that person its target. No abstract goals or multiple actions. Each command must be different and start with a verb outside unavailable. If a verb is unavailable, choose a concrete gesture that achieves the same thing. Use complete, everyday phrases. Also suggest a second natural way to say exactly the same thing, using a familiar alternative verb with the same target. Give the most likely wording first."""
        + (
            " For spoken exchanges use the intent of the protagonist's line. Name their specific social move. Avoid vague commands such as say that or talk to them."
            if spoken
            else ""
        ),
        {
            k: {
                "command": "Verb and its object or direction. A complete instruction. Two to four words.",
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


def spoken_forms(phrase, scene):
    """Retain the articles players see even for a gesture with no noun slot."""
    # A phrase like "cross eyes" is atomic in M1. If the scene actually
    # says "your eyes", we can also recognize "cross my eyes".
    parts = phrase.split()
    if len(parts) < 2:
        return
    if parts[-2] in ("your", "my"):
        yield " ".join(parts[:-2] + [parts[-1]])
        yield " ".join(
            parts[:-2] + ["my" if parts[-2] == "your" else "your", parts[-1]]
        )
        return
    if len(parts) > 2 and parts[-2] not in (
        "at",
        "on",
        "in",
        "against",
        "to",
        "with",
        "over",
        "off",
        "under",
        "through",
        "from",
        "into",
    ):
        return
    words = " ".join(scene.values()).lower()
    for match in re.finditer(
        r"\b(the|an?|your|my|his|her|their) " + re.escape(parts[-1]) + r"\b", words
    ):
        determiner = match.group(1)
        yield " ".join(parts[:-1] + [determiner, parts[-1]])
        if determiner == "your":
            yield " ".join(parts[:-1] + ["my", parts[-1]])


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

    def variants(text, alternate, scene=None):
        for phrase in dict.fromkeys(
            (
                text,
                re.sub(r" (?:the|a|an) ", " ", text),
                text.replace("-", " "),
                alternate,
                re.sub(r" (?:the|a|an) ", " ", alternate),
                *(spoken_forms(text, scene) if scene else ()),
                *(spoken_forms(alternate, scene) if scene else ()),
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
    book.verbs[label] = verb(list(variants(command, other, book.draft["script"][key])))
    return []
