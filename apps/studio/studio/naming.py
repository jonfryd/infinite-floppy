"""Normalize names before any player-facing prose is written."""

import re
import unicodedata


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


def first_name(value):
    name = plain(value).split(" ")[0]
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
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z'-]{1,15}", name) or name.lower() in reserved:
        raise ValueError(
            f"{name!r} must be a full first name of 2-16 letters, never an initial, role or pronoun."
        )
    return name[0].upper() + name[1:]


def cast(story):
    for k in ("lead", "friend"):
        story[k] = first_name(story[k])
    distinct(story["lead"], story["friend"])
