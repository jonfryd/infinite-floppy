"""Story planning and the writing room. The model never emits engine opcodes."""

import re
import random

from .author import Author
from .outline import treatment, approach

BRIEFS = {
    "romance": (
        "A playful, tender romantic dating story for adults. You're on a very real first date "
        "with someone you like at a seaside amusement pier on the last night of summer. "
        "Build attraction through flirting, awkward jokes and small acts of attention. Give "
        "both people desires beyond romance. Your date has a new job on the far side of the ocean but has yet to break the news. Let the final decision define the relationship."
    ),
    "fantasy": (
        "Original high fantasy with the depth of a northern epic. Elves and orcs must share "
        "a mountain pass threatened by the breaking of an ancient oath. Give both peoples "
        "honour, grief, competing claims and distinctive customs. A friendship across the "
        "divide is at stake. Winter is closing in and both peoples need shelter. Invent all names, history and magic. Make it feel very old."
    ),
    "christmas": (
        "A realistic Christmas Eve family drama on 24 December 2026. A mix-up leaves you, "
        "the youngest adult sibling, alone at home while everyone travels. Someone keeps "
        "coming up the snowy driveway. Mix the resourcefulness and comic suspense of being "
        "home alone with a credible family misunderstanding, then earn the reunion. "
        "You learn a neighbour is secretly caring for an estranged relative. Ordinary suburban neighbours, phones and practical problems. No magic."
    ),
}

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
FINALS = ("first", "second", "third")
PRACTICAL = ("repair", "give", "show")
TRIALS = ("symbols", "clock", "combination")
PERSON = "One simple first name only, ASCII letters."
NOUN = "Short concrete noun, one or two plain words, no article, real item."
SYMBOL = "One distinct common noun, plain letters only. Easy to type."
STYLES = ("waltz", "ballad", "procession", "nocturne", "swing")
VISUAL = (
    "Describe this single panoramic illustration in 16-23 words. Start with the visible subject, "
    "then specific architecture, light and weather. Use visual descriptions instead of names. "
    "Focus on one place or silhouette. No letters, signs, UI or style words."
)


def check_words(*words):
    for word in words:
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z' -]{0,32}", word):
            raise ValueError(
                f"{word!r} must use short plain English words with no punctuation."
            )
    seen = set()
    for word in words:
        if word.lower() in seen:
            raise ValueError(
                f"{word!r} occurs twice. Give each object a distinct name."
            )
        seen.add(word.lower())


def design(writer: Author, brief: str):
    def validate(d):
        check_words(d["lead"], d["friend"])
        if any(
            len(d[k]) > limit
            for k, limit in (("title", 26), ("genre", 28), ("label", 12))
        ):
            raise ValueError(
                "Shorten the title to two or three words, genre to two words, label to 8 characters."
            )
        check_words(*(d[k]["command"] for k in FINALS))

    choices = {
        "command": "A unique imperative action, 2 or 3 simple words with no punctuation. Verb first.",
        "price": "A distinct concrete gain AND an irrevocable sacrifice, second person, exactly one short sentence.",
    }
    outline = treatment(writer, brief)
    plan = writer.write(
        "design",
        {"brief": brief, "story": outline},
        """Adapt this exact story. Keep its specifics. Use the same names and situation. The protagonist is YOU. LEAD is the most important relationship and FRIEND is the ally who sees something differently. They never swap roles. All nine places are within walking distance. No actual time limit. Stick closely to the requested genre and period. End with three hard mutually exclusive actions you can take right there, to decide this story's central conflict. Keep all three appealing.""",
        {
            "title": "Punchy, specific story title, max 20 characters. Avoid 'The Last'.",
            "genre": "Two words of genre, at most 22 characters.",
            "label": "Appropriate short time, weather or date for status bar. Max 8 characters.",
            "music": STYLES,
            "map": ("courtyard", "terraces", "quays"),
            "world": "Where and when in one sentence. Explain how nine different nearby spaces fit.",
            "you": "Your personal need and one bad assumption. Address you. Never give the player a proper name.",
            "lead": PERSON,
            "leadRole": "Who this person is, age and clothing, need, distinctive way of talking.",
            "friend": PERSON,
            "friendRole": "This ally's very different role, age, appearance and manner of speech.",
            "spark": "Concrete event that just happened. Include a small private detail that could change its meaning.",
            "intimacy": "A specific memory LEAD wants you to understand and why it matters now.",
            "turn": "What new evidence changes the meaning of the event? Who was wrong and why?",
            "dilemma": "Why only one of three different final choices is possible, physically or emotionally.",
            **{name: choices for name in FINALS},
            "cover": VISUAL,
        },
        check=validate,
        temperature=0.63,
    )
    plan["scene"] = outline["scene"]
    plan["brief"] = brief
    plan.update(approach(writer, brief, plan))
    return plan


def stage_props(kind):
    if kind == "symbols":
        return {
            "test": "Object with three pictured symbols in a row. " + NOUN,
            "marks": {s: SYMBOL for s in ("a", "b", "c")},
        }
    return {
        "test": (
            "Name the twelve hour clock. "
            if kind == "clock"
            else "Object with a three-digit lock. "
        )
        + NOUN
    }


def props(writer, plan):
    living = plan["entry"] != "repair"

    def validate(p):
        words = [
            p[k]
            for k in (
                "letter",
                "item",
                "keeper",
                "souvenir",
                "token",
                "proof",
                "test",
                "instrument",
                "signal",
                "decision",
            )
        ]
        for word in words:
            check_words(word)
        check_words(p["instrument"], p["signal"], p["proof"])
        check_words(p["test"], *p.get("marks", {}).values())
        # A writer often reuses a motif in two memories. Give it a distinct
        # full alias in the shared topic scope before writing the dialogue.
        if p["secret"].lower() in (name.lower() for name in p["topics"].values()):
            p["secret"] = "old " + p["secret"]
        check_words(p["secret"], *p["topics"].values())
        stationary = [plan["lead"], plan["friend"], *p.get("marks", {}).values()]
        stationary.extend(
            p[k]
            for k in (
                "letter",
                "keeper",
                "souvenir",
                "proof",
                "test",
                "instrument",
                "signal",
                "decision",
            )
        )
        for key, prefix in (("item", "spare"), ("token", "keepsake")):
            if p[key].lower() in (label.lower() for label in stationary):
                p[key] = prefix + " " + p[key]
            stationary.append(p[key])
        check_words(p["firstVerb"], p["secondVerb"])
        check_words(*p["places"].values())
        if any(len(n) > 24 for n in p["places"].values()):
            raise ValueError("Place names must be short, 1 or 2 words each.")
        for k in ("firstVerb", "secondVerb"):
            if not re.fullmatch("[a-zA-Z]+", p[k]) or p[k].lower() in {
                "openly",
                "read",
                "take",
                "use",
                "give",
                "show",
                "talk",
                "ask",
                "tell",
                "examine",
                "inspect",
                "look",
                "set",
                "go",
                "choose",
                "get",
                "check",
                "place",
                "find",
                "move",
            }:
                raise ValueError(
                    "Use two distinct active single-word physical verbs like strike or fold."
                )

    return writer.write(
        "props",
        plan,
        f"""Now stage this exact plot. Assign memorable short names to the nine places. Everything listed here is a physical object unless specifically called a person. Simple ASCII words. Use distinct final nouns so players can refer to things by one word. Omit articles. No names over two words.
At ARRIVAL you read a personal message about a topic (secret) that you can later confide to {plan["lead"]}. At SQUARE you meet {plan["friend"]}. Get an item at SUPPLY. At GATE, {"talk to a new attendant then " + plan["entry"] + " the item to them" if living else "examine a broken mechanism, then use the item to fix it"}. This lets you meet {plan["lead"]} at MEETING.
At MEMORY an old souvenir depicts three distinct simple topics. {plan["lead"]} will describe just ONE by an indirect clue. Make it clear which. Ask about it and they give you a token. Show this to {plan["friend"]} at SQUARE to understand the opening message and learn two actions in order. At STAGE you inspect proof, then perform those actions on two different physical props to reach TRIAL. These are concrete things you can do there in sequence, no more items required. A character should care about this. At TRIAL comes the {plan["trial"]} test, then read the final document at FINALE and choose. Ground everything in the story, no arbitrary hoops.""",
        {
            "places": {
                k: "Name a vivid specific space. Two words, max 20 characters. No labels like Final."
                for k in ROOMS
            },
            "letter": "Opening message you can read. " + NOUN,
            "secret": "Private memory in the message to discuss with LEAD. " + SYMBOL,
            "item": "Item to take. " + NOUN,
            "keeper": ("New attendant's first name. " + PERSON)
            if living
            else ("Broken device. " + NOUN),
            "souvenir": "Object depicting three things. " + NOUN,
            "topics": {k: SYMBOL for k in ("true", "other", "last")},
            "match": "How the right topic fits LEAD's personal experience. Unique indirect clue.",
            "token": "A second small object that LEAD entrusts to you. " + NOUN,
            "proof": "A physical clue to examine. " + NOUN,
            "firstVerb": "Single active transitive verb, e.g. raise. Not use, read or examine.",
            "instrument": "The object of firstVerb. " + NOUN,
            "secondVerb": "Another single active transitive verb. Not use, read or examine.",
            "signal": "The object of secondVerb. " + NOUN,
            "sequence": "Why must the first action happen before the second to resolve the problem?",
            **stage_props(plan["trial"]),
            "decision": "A specific final physical document you can read. No abstract labels or use of the word final. "
            + NOUN,
        },
        check=validate,
        temperature=0.62,
    )


def roll_trial(plan, props, seed):
    rng = random.Random(seed)
    match plan["trial"]:
        case "clock":
            start = rng.randint(8, 11)
            hours = rng.randint(4, 8)
            answer = (start + hours - 1) % 12 + 1
            return dict(
                clue=f"The hands stopped at {start}. Move them forward {hours} whole hours.",
                instruction=f"SET {props['test'].upper()} TO the new hour on a twelve-hour face.",
                wrong=f"Count forward from {start}. After twelve comes one.",
                answer=str(answer),
            )
        case "combination":
            left = rng.randint(2, 5)
            middle = left + rng.randint(2, 4)
            right = middle - rng.randint(1, middle - 1)
            return dict(
                clue=f"Three digits. Start with {left}. Add {middle - left} for the next. Subtract {middle - right} from that for the last.",
                instruction=f"SET {props['test'].upper()} TO the three digits in order.",
                wrong="Leave each digit in place as you work out the next.",
                answer=f"{left}{middle}{right}",
            )
        case "symbols":
            marks = list(props["marks"].values())
            first, center, end = rng.sample(marks, k=3)
            return dict(
                clue=(
                    f"Three emblems, {', '.join(rng.sample(marks, k=3))}. {end.capitalize()} and "
                    f"{first.lower()} never touch. {first.capitalize()} comes before {center.lower()}."
                ),
                instruction="CHOOSE the middle emblem.",
                wrong=f"If {end.lower()} and {first.lower()} cannot touch, what must be between them?",
                answer=center,
            )


def plan_disk(writer, brief, seed):
    plan = design(writer, brief)
    writer.report(stage="Casting the story", title=plan["title"], progress=14)
    objects = props(writer, plan)
    return dict(plan=plan, props=objects, trial=roll_trial(plan, objects, seed))
