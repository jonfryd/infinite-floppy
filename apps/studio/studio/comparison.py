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
            re.fullmatch(r"[a-z0-9][a-z0-9' -]{0,23}", v) for v in (yes, no)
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
        combinations_for(data)

    def check_question(data):
        if re.search(
            r"\b(?:pick|choose|select|find|which) (?:two|both|(?:a )?pair)\b",
            data["question"],
            re.I,
        ):
            raise ValueError("Ask which ONE of three works. Give no numbers or pairs.")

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
    selection = writer.write(
        "comparison",
        {**context, **subject, "possible_sets": choices},
        purpose
        + """\nRead these possible sets. The first example in each set is the intended solution and the other two miss by one detail each. Which set works best? Imagine all three side by side. Discard sets with contradictory or redundant details. Both observations must be possible in this story. Choose two practical details that directly serve the goal.""",
        {"selection": tuple(choices)},
        temperature=0.28,
    )
    (a, b), (_, d), (c, _) = choices[selection["selection"]]
    # The voice explaining the criterion sees only the chosen pair. Handing
    # all four axes to one writer led to contradictory player-facing clues.
    response = writer.write(
        "criterion",
        {**context, "subject": subject["subject"], "needed_together": [a, b]},
        purpose
        + """\nThe protagonist remembers a specific reason to look for these two details together. They are equally important. Write in the immediate voice of the story. What would help a person in this situation or make them laugh? Speak plainly. No symbolic meanings, justifications about emotions, proof of a relationship, or official sounding regulations. Keep the stakes in proportion. Do not rank the two details or mention other qualities, positions or labels. The engine prints the options and both clues.""",
        {
            "reason": "A natural sentence about why these two details would work here. A concrete preference or a physical need. 16 words.",
            "question": "Which one fits our purpose? Ask the specific practical question with no answers. Singular noun. Ten words.",
            "result": "Second person. You select the example and recognise what makes it useful. Do not start using it yet. 16 words."
            if timing == "preparation"
            else "You pick out the winning example from the three available. Describe it with both details in the present tense. The activity is over. No new events. 16 words.",
        },
        check=check_question,
        temperature=0.42,
    )
    subject.pop("question")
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
    separator = "   /   " if sum(map(len, clues)) <= 58 else "\n"
    return {
        "timing": data.get("timing", "outcome"),
        "subject": data["subject"],
        "question": data["question"],
        "memory": data["memory"],
        "reason": data["reason"],
        "rows": rows,
        "options": rows_text,
        "instruction": "CHOOSE one that fits both clues.\n" + separator.join(clues),
        "answer": labels[pairs.index("ab")],
        "result": data["result"],
    }
