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


def objective(reader, context, question):
    plan = context["design"]
    return reader.write(
        "objective",
        {
            "request": context["brief"],
            "last_question": question,
            "task": plan["means"],
            "payoff": plan["payoff"],
            "discovery": plan["truth"],
        },
        """What is the protagonist trying to do BEFORE answering the last question? Look for a specific practical goal in the request.
Choose activity for a contest, game, rescue, shared task, making something or changing something in the world. This includes a request for a strange new goal or an extraordinary physical consequence of an ordinary act.
Choose evidence if our central task is investigating what happened, testing a claim or looking into someone's story. Match what they tell us to something we can actually observe.
Choose personal if the real activity is just getting to know someone, having a conversation, or if our planned task already commits the protagonist to one answer to the last question. Small gestures, incidental props or finding out how someone feels do not by themselves count as a practical goal. Keep every possible personal decision open.""",
        {
            "goal": "What concrete or impossible result apart from a personal choice does the author ask for? Eight words or none.",
            "focus": ("activity", "evidence", "personal"),
        },
        temperature=0.1,
        tokens=128,
    )


def plan_comparison(writer, context, question):
    plan = context["design"]
    if plan["task"] == "outcome" and plan["handling"] == "act":
        # A question about a relationship may be the *only* task.
        # Sorting incidental scenery can look perfectly logical once
        # we have written rules for it. Ask before there are any rules.
        purpose = objective(copy(writer), context, question)
        if purpose["focus"] == "personal":
            return recognition(copy(writer), context, question)
        if purpose["focus"] == "evidence":
            # Matching a description is a fair deduction. Inferring a
            # person's guilt or motive from two traits is not.
            return comparison(writer, context, evidence=True)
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
    return recognition(reader, context, question)


def recognition(reader, context, question):
    # When the activity itself is a decision, give the reader a
    # chance to learn something relevant before having to respond.
    plan = context["design"]
    lead = context["lead"]
    situation = {
        "request": context["brief"],
        "lead": lead,
        "role": context["leadRole"],
        "draft_to_correct": plan["truth"],
        "rules": plan.get("law", context["custom"]),
        "invention_to_keep": {
            k: plan[k]
            for k in ("new_goal", "reversal", "crossover", "law")
            if k in plan
        },
        "save_for_the_ending": question,
    }

    def check_subject(data):
        data["examples"] = plain(data["examples"]).lower()
        distinct(data["examples"], lead)

    alternative = reader.write(
        "defer_choice",
        situation,
        f"""{lead} speaks FIRST. The protagonist has not made the personal decision or said anything about it. Remove any such assumption from the draft. Preserve the facts of the request. Let us find out something personal by listening to {lead}.
What one specific thing mentioned in the request matters to {lead}? Find that particular one among three examples by recalling two details they tell us. Choose the simplest thing named in the request. Use an observable event when physical objects would be inappropriate. Honour any extraordinary rules and make the invention part of what we do. Keep the scale and tone. Avoid incidental props, tragic backstories, clues to emotions and judgements of character. Never grade an answer to the personal question, answer it, touch another person or make a commitment.""",
        {
            "truth": f"What does {lead} reveal about THEMSELVES before we say a word? State their news explicitly. Omit motivations. 15 words.",
            "examples": "The object of the request. Prefer a noun taken directly from the author's words or invention. Concrete countable plural. One or two words.",
            "payoff": f"What once happened to {lead} involving this particular example? A small, personal detail. One sentence with their name. No interpretations. 12 words.",
            "means": "What light topic involving these examples could the protagonist bring up BEFORE the news? Unrelated to anyone's secret or decision. 16 words.",
            "business": "Three specific things the protagonist can notice, wonder or joke about without knowing anything private yet. No comparison, disclosure or handling props. 24 words.",
        },
        check=check_subject,
        temperature=0.47,
        tokens=448,
    )
    subject = alternative.pop("examples")
    # The discarded activity may already have assumed an answer. Don't
    # feed it back to the scene writer as the expected outcome.
    plan.pop("development", None)
    plan.update(alternative, resource=subject, task="outcome", stakes=question)
    return comparison(
        reader,
        {
            **situation,
            "world": context["world"],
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


def comparison(writer, context, *, evidence=False):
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
    if recognize or evidence:
        purpose = (
            f"RECOGNITION. Which one of three {recognize or 'pieces of evidence'} is the one {context['lead']} described to us? "
            "Identify something concrete from their account by its observable features. No ranking, judgement or inference about what it proves. "
            "Keep every answer to the personal decision entirely open."
        )
    # For recognition we already know the subject. Details about the
    # speaker's appearance or an unrelated action can leak into the clues.
    setting = (
        {
            "subject": recognize,
            "setting": context["world"],
            "rules": context.get("rules", ""),
        }
        if recognize
        else context
    )
    outline = writer.write(
        "observations",
        setting,
        purpose
        + """\nMake this integral to the requested story. Use its unique logic and its people. No side errands, new rules, technology or paperwork. Never turn a personal choice into a correct answer.
Picture THREE real alternatives. Choose a subject so that we can match ONE example to a description or practical requirement we know. Never give the player a test of another person's honesty or feelings. Don't infer a cause from appearances. Instead identify which concrete example was seen, heard or handled. Stay within the available means. If obtaining or comparing physical samples takes too long for this story, consider whether we could observe three different approaches, appearances or moments in place. Why would we have three of them here? Use only ordinary resources of the setting, or the wonderful and impossible where requested. No new equipment. Never assume an ability we do not have.
Suggest FOUR unrelated ways of telling the examples apart. Each describes a DIFFERENT part of the subject itself. Give an actual observable value, never just the name of a property. A stranger should be able to picture both versions of each part. Every combination should be physically possible. The reader can see, hear or feel a difference without having to infer anyone's thoughts, judge a person's honesty or know how something will turn out. Don't just rephrase one clue. No names or positions.""",
        {
            "subject": (recognize,)
            if recognize
            else "Name the three comparable things from the activity. Concrete plural noun. One or two words.",
            "basis": "What clue from the story lets us recognise ONE particular example? A description, preference, agreement or physical need, directly related to the subject. 12 words.",
            "question": "Ask which ONE is a match for the purpose or description. Use the singular form of the subject. Omit the clues, details, numbers and properties. 12 words.",
            "memory": "One noun. What early event, agreement or idea establishes these criteria? A topic to recall.",
            "display": ("side by side", "one after another"),
            **{
                k: {
                    "want": "What does this part actually look, sound or feel like in the example we want? Adjective and noun. Two words, no punctuation.",
                    "other": "A different state of that same part. Change the adjective. Two words.",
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
        {**setting, **subject, "basis": outline["basis"], "possible_sets": choices},
        purpose
        + """\nRead these possible sets. The first example in each set is the intended solution and the other two miss by one detail each. Which set works best? Imagine all three side by side. Discard sets where the observations clash, repeat, name a category with no value or describe a bystander. Both details must be observable in this story. Choose two practical details that directly serve the goal.""",
        {
            "audit": "Which details do NOT describe the subject itself, repeat each other, or make an impossible combination? 12 words or none.",
            "selection": tuple(choices),
        },
        temperature=0.28,
    )
    (a, b), (_, d), (c, _) = choices[selection["selection"]]
    question = subject.pop("question")
    if recognize or evidence:
        # Keep the solution literal. A fresh interpretation here can
        # put words into our mouth and make the decision for us again.
        lead = context["lead"]
        significance = context["design"].get("payoff", "") if recognize else ""
        response = {
            "reason": f"{lead} gives you two details to remember — {a} and {b}.",
            "question": f"Which of these {subject['subject']} did {lead} describe?",
            "result": f"This is the one {lead} meant. {significance}".strip(),
        }
    else:
        response = criterion(
            writer, context, purpose, subject["subject"], outline["basis"], a, b
        )
        # Ask the question the author wrote BEFORE seeing the answers.
        # Asking afresh with both clues in view can give either away.
        response["question"] = question
        if any(mentions(question, feature) for feature in (a, b)) or re.search(
            r"\b(?:pick|choose|select|find|which) (?:two|both|(?:a )?pair)\b",
            question,
            re.I,
        ):
            response["question"] = (
                f"Which of these {subject['subject']} fits both clues?"
            )
    trial = make_trial(
        dict(subject, **response, a=a, b=b, c=c, d=d, timing=timing),
        writer.seed,
        (context["lead"],),
    )
    trial["focus"] = "personal" if recognize else "evidence" if evidence else "activity"
    return trial


def criterion(writer, context, purpose, subject, basis, a, b):
    timing = context["design"]["task"]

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
        {**evidence, "subject": subject, "basis": basis, "needed_together": [a, b]},
        purpose
        + """\nIn the voice of the story, establish the clue. How do we KNOW to look for both these details? Quote a preference, recollection, description or a plan that actually specifies them both. The basis gives the kind of clue, but needed_together defines its exact content. Both matter. Nothing else.
No explanation or rationalisation of why these features work. No invented science. The only conclusion is that this is a match. Appearances cannot prove who is right, what happened, or what someone feels. No judgements, labels, positions, moral, symbolism, rankings or technical jargon. Keep this personal and direct. Use natural sentences with articles. The engine prints the options and both clues.""",
        {
            "reason": "Where do our two clues come from? Give us the actual description, preference or agreement, with both details. 16 words.",
            "result": "Begin with You select. Name this exact subject and both features. No explanation, other tool, use or action yet. 16 words."
            if timing == "preparation"
            else "You find the match. Name the subject with both details in a fresh image. No explanations, deductions or new actions. 16 words.",
        },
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
