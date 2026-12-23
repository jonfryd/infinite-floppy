"""A practical goal from the brief, with two necessary clues and one solution."""

from itertools import combinations
from random import Random
import re

from .naming import distinct, plain


def combinations_for(data):
    """Let the reader compare the three *actual* alternatives before committing.

    One observation alone does not distinguish the right choice. The two
    observations must describe independent differences, so even the near
    misses can exist.
    """
    axes = {}
    for key in ("one", "two", "three", "four"):
        axis = data[key]
        yes, no = (axis[k].strip(" .\"'").lower() for k in ("want", "other"))
        if yes != no and all(
            re.fullmatch(r"[a-z0-9][a-z0-9' -]{0,30}", v) for v in (yes, no)
        ):
            axes[key] = (yes, no)
    choices = {}
    for (first, (a, c)), (second, (b, d)) in combinations(axes.items(), 2):
        if len(set((a, b, c, d))) == 4:
            choices[first + "_" + second] = [[a, b], [a, d], [c, b]]
    if not choices:
        raise ValueError(
            "Use independent observations. Each feature needs two different short plain English details with no punctuation."
        )
    return choices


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
        combinations_for(data)

    timing = context["design"]["task"]
    purpose = (
        "PREPARATION. What do we have to choose to be ABLE to do the requested activity? Select one useful item or route. We do this early, after our first encounter but before any revelation. No carrying or doing the task itself yet."
        if timing == "preparation"
        else "OUTCOME. Let us recognize the result of the central activity AFTER we have done it. Compare the results of our efforts. Which one best meets the goal, shows how to help or provides the right evidence? This is the last thing we do before the personal decision. It must bring the main task to a satisfying conclusion."
    )
    outline = writer.write(
        "observations",
        context,
        purpose
        + """\nMake this integral to the requested story. Use its unique logic and its people. No side errands, new rules, technology or paperwork. Never turn a personal choice into a correct answer.
Picture THREE real alternatives. Require a clear, practical reason to choose. Stay within the available means. If obtaining or comparing physical samples takes too long for this story, consider whether we could observe three different approaches, appearances or moments in place. Why would we have three of them here? Use only ordinary resources of the setting, or the wonderful and impossible where requested. No new equipment. Never assume an ability we do not have.
Suggest FOUR unrelated ways of telling them apart. Each is a property of a DIFFERENT part, something the protagonist can directly observe. For each, describe the detail that best fits our practical goal, then ONE alternative on that axis. Use precise sensory details. No evaluations or abstract qualities. Each should vary independently of the other three. Don't just rephrase one clue. The two best tests will be selected by a reader. No reference to order or names of individual examples. We will label them by position.""",
        {
            "subject": "Name the three comparable things from the activity. Concrete plural noun. One or two words.",
            "question": "Ask which ONE we need and why. Use a singular noun. No numbers, answers or properties. 14 words.",
            "memory": "One noun. What early event, agreement or idea establishes these criteria? A topic to recall.",
            "display": ("side by side", "one after another"),
            **{
                k: {
                    "want": "One telling detail. One to three words. Plain text, no punctuation.",
                    "other": "A contrasting detail about this same part. Same form.",
                }
                for k in ("one", "two", "three", "four")
            },
        },
        check=check,
        temperature=0.68,
    )
    choices = combinations_for(outline)
    subject = {k: outline[k] for k in ("subject", "memory", "question", "display")}
    response = writer.write(
        "comparison",
        {**context, **subject, "possible_sets": choices},
        purpose
        + """\nRead these possible sets. In each, we want the FIRST example, and the next two each miss by one detail. Pick the best set. Imagine all three examples side by side. Could each one exist? Discard sets with contradictory or redundant details. Prefer two specific, independent observations a protagonist in this story could genuinely make. Both must matter to this story and make sense together.
Do not mention any labels, order or how the comparison works. The engine shuffles the examples and prints the details and instructions.""",
        {
            "selection": tuple(choices),
            "reason": "State why we want BOTH details of the first example. Use an actual request, preference or agreed standard from this particular activity. No need to prove a feeling, a moral, a relationship or worthiness. For preparation use only facts known at the start. For outcome this line follows the revelation. Concrete language. No names, positions, instructions or backstory. 20 words.",
            "result": "You pick ONE example. For preparation simply identify the suitable example. No interaction with anyone else. For outcome show the particular detail that won. No claims about emotion or meaning. No new task or personal decision. Second person present. 16 words.",
        },
        temperature=0.28,
    )
    (a, b), (_, d), (c, _) = choices[response.pop("selection")]
    return make_trial(
        dict(subject, **response, a=a, b=b, c=c, d=d, timing=timing),
        writer.seed,
        (context["lead"],),
    )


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
