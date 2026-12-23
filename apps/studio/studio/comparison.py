"""A practical goal from the brief, with two necessary clues and one solution."""

from random import Random
import re

from .naming import distinct, plain


def comparison(writer, context):
    # Plan this before staging the scenes. Selecting a tool is preparation,
    # judging the work you did is a payoff. They come at opposite ends.
    def check(data):
        for key in ("subject", "memory"):
            data[key] = plain(data[key]).lower()
            distinct(data[key])
        distinct(data["subject"], context["lead"])
        if re.search(
            r"\b(?:pick|choose|select|find|which) (?:two|both|(?:a )?pair)\b",
            data["question"],
            re.I,
        ):
            raise ValueError("Ask which ONE of three works. Give no numbers or pairs.")
        traits = []
        for key in ("a", "b", "c", "d"):
            text = data[key].strip(" .\"'").lower()
            if len(text) > 31 or not re.fullmatch(r"[a-z0-9][a-z0-9' -]*", text):
                raise ValueError(
                    f"{key} must be a short plain English detail without punctuation."
                )
            data[key] = text
            traits.append(text)
        if len(set(traits)) != 4:
            raise ValueError(
                "Give four different details. The first pair contrasts, the second pair contrasts."
            )

    timing = context["design"]["task"]
    purpose = (
        "PREPARATION. What do we have to choose to be ABLE to do the requested activity? Select one useful item or route. We do this early, after our first encounter but before any revelation. No carrying or doing the task itself yet."
        if timing == "preparation"
        else "OUTCOME. Let us recognize the result of the central activity AFTER we have done it. Compare the results of our efforts. Which one best meets the goal, shows how to help or provides the right evidence? This is the last thing we do before the personal decision. It must bring the main task to a satisfying conclusion."
    )
    outline = writer.write(
        "comparison",
        context,
        purpose
        + """\nMake this integral to the requested story. Use its unique logic and its people. No side errands, new rules, technology or paperwork. Never turn a personal choice into a correct answer.
Picture THREE examples of the same kind. Why would we have three of them here? How would we tell them apart with two senses or features? Use the ordinary resources of the setting. The selection can compare the wonderful or impossible if the request or invention calls for it. Never assume an ability we do not have.
Of three possible examples, only one has features A and B. One near miss has A and D. The other has C and B. C is the opposite of A, D the opposite of B. Make every pairing plausible. Check that the protagonist can see, hear or sense both features and has a reason to care about each. We select exactly one example. No mention of order, position or names of individual examples. The engine shows the three options and their properties.""",
        {
            "subject": "Name the three comparable things from the activity. Concrete plural noun. One or two words.",
            "question": "Ask which ONE we need and why. Use a singular noun. No numbers, answers or properties. 14 words.",
            "memory": "One noun. What early event, agreement or idea establishes these criteria? A topic to recall.",
            "a": "First required feature. One or two words. Plain text, no punctuation.",
            "c": "Clear opposite of A. Same form.",
            "b": "Second required feature, on a different axis. One or two words.",
            "d": "Clear opposite of B.",
            "reason": "Why you need A and B. For preparation use only facts known at the start. For outcome this line follows the revelation. Plain English, second person. No names, spoilers, instructions or backstory. 18 words.",
            "display": ("side by side", "one after another"),
            "result": "You pick ONE example. For preparation simply identify the suitable example. No interaction with anyone else. For outcome acknowledge the success you already achieved. No new task or personal decision. Second person present. 16 words.",
        },
        check=check,
        temperature=0.56,
        deliberate=True,
    )
    return make_trial({**outline, "timing": timing}, writer.seed, (context["lead"],))


def make_trial(data, seed, unavailable=()):
    rng = Random(f"comparison:{seed}")
    # Label by position after shuffling. Invented names like "straight
    # edge" can accidentally reveal or contradict a property of that row.
    sets = [("left", "middle", "right"), ("first", "second", "third")]
    if data["display"] == "one after another":
        sets.reverse()
    reserved = {k.lower() for k in (data["subject"], *unavailable)}
    labels = next(
        group
        for group in (*sets, ("one", "two", "three"))
        if reserved.isdisjoint(group)
    )
    pairs = ["ab", "ad", "cb"]
    rng.shuffle(pairs)
    rows = [
        [label, data[first], data[second]]
        for label, (first, second) in zip(labels, pairs, strict=True)
    ]
    rows_text = "\n".join(f"{key.upper()}  —  {x}  ·  {y}" for key, x, y in rows)
    clues = [
        "Keep  ·  " + data[yes] if rng.getrandbits(1) else "Avoid  ·  " + data[no]
        for yes, no in (("a", "c"), ("b", "d"))
    ]
    rng.shuffle(clues)
    return {
        "timing": data.get("timing", "outcome"),
        "subject": data["subject"],
        "question": data["question"],
        "memory": data["memory"],
        "reason": data["reason"],
        "rows": rows,
        "options": rows_text,
        "instruction": "CHOOSE one that fits both clues.\n" + "\n".join(clues),
        "answer": labels[pairs.index("ab")],
        "result": data["result"],
    }
