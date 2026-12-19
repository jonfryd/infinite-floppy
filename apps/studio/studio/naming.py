"""Normalize names before any player-facing prose is written."""

import re
import unicodedata


def roman(value):
    # NFKD separates accents, but letters such as ø do not decompose.
    table = str.maketrans(
        {
            "ø": "o",
            "Ø": "O",
            "æ": "ae",
            "Æ": "Ae",
            "œ": "oe",
            "Œ": "Oe",
            "ł": "l",
            "Ł": "L",
            "ß": "ss",
            "ð": "d",
            "Ð": "D",
        }
    )
    letters = value.translate(table)
    return unicodedata.normalize("NFKD", letters).encode("ascii", "ignore").decode()


def spellings(name):
    """Allow a keyboard without the accents of the displayed name."""
    name = name.lower()
    if name.isascii():
        return ()
    alternate = name.translate(
        str.maketrans({"ø": "oe", "å": "aa", "ä": "ae", "ö": "oe", "ü": "ue"})
    )
    return (roman(name), roman(alternate))


def plain(value):
    ascii_name = roman(value)
    text = " ".join(re.sub("[^A-Za-z0-9' -]", " ", ascii_name).split())
    return re.sub(r"^(?:an?|the) ", "", text, flags=re.I).strip(" '-")


def distinct(*words):
    seen = set()
    for word in words:
        if not word or len(word) > 34 or not word[0].isalpha():
            raise ValueError(f"{word!r} must be a short plain English name.")
        variants = {word.lower(), *spellings(word)}
        if variants & seen:
            raise ValueError(
                f"{word!r} occurs twice. Use a different name for the second object."
            )
        seen.update(variants)


def first_name(value):
    value = unicodedata.normalize("NFC", value).replace("’", "'")
    value = re.sub(r"^(?:an?|the) ", "", value.strip(), flags=re.I)
    name = re.split(r"[^\w'-]", value.strip(" '\"-"))[0].strip("'-")
    reserved = {
        "i",
        "me",
        "you",
        "he",
        "she",
        "they",
        "we",
        "lead",
        "friend",
        "player",
        "protagonist",
        "none",
        "npc",
        "unknown",
        "name",
    }
    latin = all(
        c in "'-" or (c.isalpha() and "LATIN" in unicodedata.name(c, "")) for c in name
    )
    if (
        not latin
        or not 2 <= len(name) <= 16
        or not name[0].isalpha()
        or roman(name).lower() in reserved
    ):
        raise ValueError(
            f"{name!r} must be a full first name of 2-16 letters, never an initial, role or pronoun."
        )
    return name[0].upper() + name[1:]


# The illustrator and the writer share the same reading of the cast. Use
# word boundaries so e.g. "orchard" and "shelf" never count as characters.
SPECIES = re.compile(r"\b(?:orc(?:ish|s)?|elves|elfs?|elven|elvish)\b", re.I)


def people(text):
    return {
        "orc" if m[0].lower().startswith("o") else "elf" for m in SPECIES.finditer(text)
    }


def identity(role):
    # A description can also mention the other side. The illustrator uses
    # the first identifier on the character sheet for a portrait.
    first = SPECIES.search(role)
    if first:
        return "orc" if first[0].lower().startswith("o") else "elf"
    return None


def both_requested(brief):
    requested = set()
    for clause in re.split(r"[.,;!?\n]", brief):
        # A pitch may deliberately leave a group absent or in the past.
        if not re.search(
            r"\b(?:no|not|never|without|avoid|except|neither|exclude|extinct|vanished|gone)\b",
            clause,
            re.I,
        ):
            requested.update(people(clause))
    return len(requested) == 2


def cast(story, brief=""):
    for k in ("lead", "friend"):
        story[k] = first_name(story[k])
    distinct(story["lead"], story["friend"])
    if both_requested(brief):
        # A mention in the setting, the title or the artist's notes doesn't
        # put a character in the cast. Ask the same writer to recast the scene.
        roles = {identity(story[k]) for k in ("you", "leadRole", "friendRole")}
        if not {"elf", "orc"} <= roles:
            raise ValueError(
                "The cast must include an elf AND an orc. Explicitly put the word 'elf' in one role and 'orc' in a different role among you, leadRole and friendRole. Follow the roles in the pitch."
            )
