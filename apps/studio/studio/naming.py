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


def mentions(text, word):
    return bool(re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, re.I))


def cast(story):
    for k in ("lead", "friend"):
        # A writer may supply "Title Firstname". The parser needs a name
        # that still works if another person shares this occupation.
        name = first_name(story[k])
        role = story.get("roles", {}).get(k, "")
        if role and name.casefold() == role.split()[-1].casefold():
            rest = re.sub(
                r"^(?:the )?" + re.escape(name) + r"\b",
                "",
                story[k].strip(),
                flags=re.I,
            ).strip()
            if not rest:
                raise ValueError(f"{name} is the role. Give {k} a personal name.")
            name = first_name(rest)
        story[k] = name
    distinct(story["lead"], story["friend"])
    # These are concrete roles inferred from this premise before names were
    # chosen. They must be present in the cast, not just in the landscape.
    for person, role in (
        ("you", "you"),
        ("lead", "leadRole"),
        ("friend", "friendRole"),
    ):
        tag = story.get("roles", {}).get(person)
        if tag and not mentions(story[role], tag):
            raise ValueError(
                f"Use the exact role '{tag}' in {role}. Keep each role on its assigned person."
            )
