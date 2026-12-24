"""A practical goal from the brief, with two necessary clues and one solution."""

from copy import copy
from itertools import combinations
from random import Random
import re

from .naming import distinct, mentions, plain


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


def examine_task(reader, context, question, trial):
    """Distinguish a practical deduction from making the reader's decision."""
    plan = context["design"]
    return reader.write(
        "examine_task",
        {
            "request": context["brief"],
            "pending_decision": question,
            "personal_stakes": plan["stakes"],
            "planned_activity": plan["means"],
            "examples": trial["subject"],
            "options": [row[1:] for row in trial["rows"]],
            "test": trial["question"],
            "only_correct_result": trial["result"],
        },
        """Imagine being the reader called YOU. You MUST do the planned activity and obtain this exact result. Only afterwards do you get to decide.
Does this force you to take a side on the pending personal decision or treat one answer to it as correct? If so, classify as decided. It is fine to uncover facts, hear someone ELSE'S decision, practise, or reach a required goal before deciding what to do next.
Otherwise check that each option describes one of the examples and that the result picks one of those, not something else. Use mismatch only for a clear substitution or impossible combination. A partial description or different wording is fine. Respect the rules of the story even if strange.""",
        {
            "action": "What do YOU have to do or say before deciding? Ten words.",
            "verdict": ("open", "decided", "mismatch"),
        },
        temperature=0.1,
        tokens=160,
    )


def plan_comparison(writer, context, question):
    trial = comparison(writer, context)
    # Revise here, before the comparison becomes a fixed fact in the
    # outline, conversations and endings. Keep later scene seeds stable.
    reader = copy(writer)
    check = examine_task(reader, context, question, trial)
    if check["verdict"] == "open":
        return trial
    if check["verdict"] == "mismatch":
        # The table is sound. Keep it and describe what we picked,
        # without the distracting suggestions of the original plan.
        pair = next(row[1:] for row in trial["rows"] if row[0] == trial["answer"])
        trial.update(
            reader.write(
                "selection",
                {
                    "setting": context["world"],
                    "subject": trial["subject"],
                    "features": pair,
                    "purpose": trial["question"],
                },
                "The reader selects one example of SUBJECT with both features. What does it look or feel like? Stick to these exact features of this exact subject. Do not select or use a different tool. No more action or personal choice.",
                {
                    "result": "Second person. Recognise this example in one sentence. 15 words."
                },
                temperature=0.25,
                tokens=128,
            )
        )
        return trial
    # When the activity itself is a decision, give the reader a
    # chance to learn something relevant before having to respond.
    plan = context["design"]
    lead = context["lead"]
    situation = {
        "request": context["brief"],
        "world": context["world"],
        "lead": lead,
        "role": context["leadRole"],
        "situation": plan["setup"],
        "discovery": plan["truth"],
        "rules": plan.get("law", context["custom"]),
        "save_for_the_ending": question,
    }

    def check_subject(data):
        data["examples"] = plain(data["examples"]).lower()
        distinct(data["examples"], lead)

    alternative = reader.write(
        "defer_choice",
        situation,
        """The protagonist has not made the personal decision yet. Instead we learn about the other person. What concrete thing matters to them in the request? The reader can identify this particular one among three examples by recalling two details. The other person can tell us what to look for.
Choose a specific, tangible thing already central to the situation or an observable event when physical objects would be inappropriate. The reader needs to know which one they mean. Avoid incidental props and clues to emotions. No judgements of honesty or personality. Never grade an answer to the personal question, answer it, touch another person or make a commitment.""",
        {
            "resource": "The particular thing central to the request, in the other person's life. Four words.",
            "examples": "Concrete plural noun. The category of that thing. One or two words.",
            "means": "How can the protagonist find out why this one matters? Keep the personal question completely open. 20 words.",
            "business": "Three distinct actions we can take here to learn about this thing before any decision. 26 words.",
        },
        check=check_subject,
        temperature=0.47,
        tokens=320,
    )
    subject = alternative.pop("examples")
    # We need to meet the speaker before we can recall their description.
    plan.update(alternative, task="outcome")
    return comparison(
        reader,
        {
            **situation,
            "design": {"task": plan["task"], **alternative},
            "identify": subject,
        },
    )


def introduce(writer, plan, place, trial, scene):
    """Keep the scene from inventing three options different from the table."""
    subject = trial["subject"]

    def usable(text):
        return (
            mentions(text, subject)
            and not re.search(r"[:;—]|\b(?:first|second|third)\b", text, re.I)
            and text.count(",") < 2
        )

    if usable(scene):
        return scene
    # The scene writer knows the rest of the plot, which can tempt it
    # to list people, props or outcomes. Only describe the set as a whole.
    lead = copy(writer).write(
        "introduce_options",
        {
            "setting": plan["world"],
            "location": place,
            "resource": plan["design"]["resource"],
            "subject": subject,
            "purpose": trial["question"],
        },
        "Set the scene just before we compare the three examples. Use the exact subject phrase. Where or how do we encounter the set? Present tense. One vivid image. No other objects, actions, dialogue, labels, differences, properties, lists or questions.",
        {
            "scene": "A single short sentence containing 'three "
            + subject
            + "'. 12 words."
        },
        temperature=0.36,
        tokens=128,
    )["scene"]
    return lead if usable(lead) else f"You have three {subject} to compare."


def comparison(writer, context):
    # Plan this before staging the scenes. Selecting a tool is preparation,
    # judging the work you did is a payoff. They come at opposite ends.
    def check(data):
        for key in ("subject", "memory"):
            data[key] = plain(data[key]).lower()
            distinct(data[key])
        distinct(data["subject"], context["lead"])
        combinations_for(data)

    timing = context["design"]["task"]
    purpose = (
        "PREPARATION. What do we have to choose to be ABLE to do the requested activity? Select one useful item or route. We do this early, after our first encounter but before any revelation. No carrying or doing the task itself yet."
        if timing == "preparation"
        else "OUTCOME. Let us recognize the result of the central activity AFTER we have done it. Compare the results of our efforts. Which one best meets the goal, shows how to help or provides the right evidence? This is the last thing we do before the personal decision. It must bring the main task to a satisfying conclusion."
    )
    recognize = context.get("identify")
    if recognize:
        purpose = (
            f"RECOGNITION. Which one of three {recognize} is the one {context['lead']} described to us? "
            "Choose traits distinguishing physical appearance only. No ranking or judgement. "
            "Keep every answer to the personal decision entirely open."
        )
    outline = writer.write(
        "observations",
        context,
        purpose
        + """\nMake this integral to the requested story. Use its unique logic and its people. No side errands, new rules, technology or paperwork. Never turn a personal choice into a correct answer.
Picture THREE real alternatives. Require a clear, practical reason to choose. Stay within the available means. If obtaining or comparing physical samples takes too long for this story, consider whether we could observe three different approaches, appearances or moments in place. Why would we have three of them here? Use only ordinary resources of the setting, or the wonderful and impossible where requested. No new equipment. Never assume an ability we do not have.
Suggest FOUR unrelated ways of telling them apart. Each is a property of a DIFFERENT part, something the protagonist can directly observe. For each, describe the detail that best fits our practical goal, then ONE alternative on that axis. Use precise sensory details. No evaluations or abstract qualities. Each should vary independently of the other three. Don't just rephrase one clue. The two best tests will be selected by a reader. No reference to order or names of individual examples. We will label them by position.""",
        {
            "subject": (recognize,)
            if recognize
            else "Name the three comparable things from the activity. Concrete plural noun. One or two words.",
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
    subject.pop("question")
    if recognize:
        # Keep the solution literal. A fresh interpretation here can
        # put words into our mouth and make the decision for us again.
        lead = context["lead"]
        response = {
            "reason": f"{lead} gives you two details to remember — {a} and {b}.",
            "question": f"Which of these {recognize} did {lead} describe?",
            "result": f"Both details match. This is the one {lead} meant.",
        }
    else:
        response = criterion(writer, context, purpose, subject["subject"], a, b)
        # Recall supplies both clues. Asking the player to choose an
        # example with those exact features would give them away early.
        if any(mentions(response["question"], feature) for feature in (a, b)):
            response["question"] = (
                f"Which of these {subject['subject']} fits both clues?"
            )
    return make_trial(
        dict(subject, **response, a=a, b=b, c=c, d=d, timing=timing),
        writer.seed,
        (context["lead"],),
    )


def criterion(writer, context, purpose, subject, a, b):
    timing = context["design"]["task"]

    def check_question(data):
        if re.search(
            r"\b(?:pick|choose|select|find|which) (?:two|both|(?:a )?pair)\b",
            data["question"],
            re.I,
        ):
            raise ValueError("Ask which ONE of three works. Give no numbers or pairs.")

    # The voice explaining the criterion sees only the chosen pair. Handing
    # all four axes to one writer led to contradictory player-facing clues.
    # For preparation, we still have to obtain and use the resource.
    # Showing the whole plan here can make the author select a tool
    # instead of one of the three materials on display.
    evidence = (
        {k: context[k] for k in ("world", "goal")}
        if timing == "preparation"
        else context
    )
    return writer.write(
        "criterion",
        {**evidence, "subject": subject, "needed_together": [a, b]},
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
