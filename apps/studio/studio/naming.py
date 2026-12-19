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


def cast(story):
    for k in ("lead", "friend"):
        story[k] = plain(story[k]).split(" ")[0]
    distinct(story["lead"], story["friend"])
    if any(len(story[k]) > 16 for k in ("lead", "friend")):
        raise ValueError("Give each character one short first name.")
