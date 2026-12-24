"""Give the protagonist three commitments and play out exactly those choices."""

from .continuity import check_commands
from .dialogue import VOICE
from .editing import line as quote
from .outline import FINALS


def menu_commands(writer, options):
    """Shorten an overlong command without inventing three new futures."""
    try:
        check_commands(options)
        return
    except ValueError as exc:
        problem = str(exc)
    fixed = writer.write(
        "short_choices",
        {"choices": options, "problem": problem},
        "Keep all three commitments. Give each a different short verb phrase describing only the action, in the imperative. Use a simple verb and a specific object. No names unless necessary. Each phrase must read naturally after You.",
        {
            key: {"command": "Two or three words. Less than 30 characters."}
            for key in FINALS
        },
        check=check_commands,
        temperature=0.25,
    )
    for k in FINALS:
        options[k]["command"] = fixed[k]["command"]


def settle(writer, plan, journey):
    """Treat the question as a choice the protagonist alone can make."""
    lead = plan["lead"]
    design = plan["design"]
    # Don't prime the choice with all the incidental movements we have
    # already made. Keep the actual news, accomplishments and final scene.
    scene = {
        "request": plan["brief"],
        "protagonist": plan["you"],
        "other_person": {lead: plan["leadRole"]},
        "parties_to_keep": design["parties"],
        "law_of_this_world": design.get("law", plan["custom"]),
        "timing": design["timeline"],
        "story": {
            k: {key: step[key] for key in ("scene", "result") if key in step}
            for k, step in journey.items()
            if k in ("arrival", "answer", "gate", "trial", "finale")
        },
        "opportunity_in_one_ending": design["opportunity"],
        "stakes": design["stakes"],
        "question_from_the_request": plan["question"],
    }
    instructions = {
        "first": "Take the direct path. Say YES if possible. Explicitly invite the optional moment in this line if there is one.",
        "second": "Take the opposite path. Say NO if possible. A defensible refusal that still respects the other person's plans.",
        "third": "Another way forward. Do not say yes or no again. Offer an entirely DIFFERENT activity or relationship that fits this moment and leaves the original offer open.",
    }
    options = writer.write(
        "decisions",
        scene,
        f"""You're the protagonist. {lead} is a separate person. You control your own words and actions, never theirs. Identify the decision the author left to YOU. If the author asks a question about a possible choice or future event, you MUST address exactly that question. Anyone else's news, existing commitments and plans are FIXED. Do not offer to change, accept, decline or take them over. A question about a past event has already been resolved. In that case choose how to respond now.
Give the reader three different decisions. Each answers the question directly in words a real person in their position might actually say. No surprise sacrifices, new relationships, resources or deadlines. Match the size and timescale of the decision to the situation. No sudden commitments or demands that someone else change their life. Keep every option plausible and specific. No choices between incidental gestures, ways of saying the same thing or different methods of executing the same plan.
Each command must be the literal decision in the reply. Make it an imperative with a direct object. Use articles and prepositions as necessary. 'You <command>.' is how it will appear. Use plain, natural English. No first person pronouns in commands.""",
        {
            "fixed": f"Which events, obligations and opportunities already belong to {lead} or others and are off limits for YOU? 18 words.",
            "dilemma": "Ask the precise unresolved question from the request in your own words, addressing YOU. Ask about only one thing. No names. 12 words. End in a question mark.",
            **{
                k: {
                    "price": f"{instructions[k]} The protagonist's exact spoken reply. First person, conversational English. Up to 10 words. No narration.",
                    "command": "What do YOU decide in that reply? State that same decision as a short verb phrase. Two to four words. No punctuation.",
                }
                for k in FINALS
            },
        },
        deliberate=True,
        temperature=0.51,
        tokens=1280,
    )
    menu_commands(writer, options)
    dilemma = options["dilemma"].strip(' "').rstrip("?.!, ") + "?"
    starts = {}
    for key in FINALS:
        option = options[key]
        option["price"] = quote(option["price"])
        plan[key] = option
        action = option["command"]
        starts[key] = f"You {action[0].lower()}{action[1:]}."

    outcomes = writer.write(
        "resolution",
        {
            **scene,
            "fixed_for_every_ending": options["fixed"],
            "dilemma": dilemma,
            "decisions": {
                k: {
                    "already_printed": starts[k],
                    "words_from_protagonist": plan[k]["price"],
                }
                for k in FINALS
            },
        },
        f"""{VOICE}
Write three separate last scenes. Each begins immediately AFTER the protagonist performed the printed action and spoke the quoted line. Keep that promise. Never undo, repeat or overrule their action. Respect the other person's agency. {lead} is with you now. The other two choices have NOT been made. No intimate contact the reader didn't choose. Only include any intimate contact in response to an explicit invitation in the chosen line. Do not let the other person accept a decision that is not theirs to make. Keep track of who is going where.
Make the answer to the original question unmistakable in all three endings. Show what happens to anyone who needs help. Keep the same people, obligations, plans and abilities in every ending. Carry the established physical rules to their natural consequence. No new encounter, deadline, dilemma, contrived sacrifice, miracle or prize. Keep it immediate. Second person present tense. No summary, moral or generalizations.""",
        {
            k: {
                "response": f"{lead}'s immediate reply to the protagonist's exact words. Give a clear answer, in double quotes. 12 words.",
                "title": "Short evocative title, up to three words.",
                "epilogue": "Show the consequence AFTER the action and response. What happens to those involved? End with a specific image. Never restate a decision. 20 words.",
            }
            for k in FINALS
        },
        temperature=0.68,
    )
    for k in FINALS:
        outcomes[k]["action"] = starts[k]
    outcomes["dilemma"] = dilemma
    return outcomes


def finish_choice(ending):
    """Keep the chosen action once, even if the epilogue restates it."""
    action = ending["action"]
    response = ending.pop("response")

    # Only remove a whole repeated sentence. An echo in dialogue,
    # an intentional reprise or a very short epilogue can stand.
    def continuation(text):
        if text.casefold().startswith(action.casefold() + " "):
            return text[len(action) :].lstrip() or text
        return text

    ending["action"] = action + " " + continuation(response)
    ending["epilogue"] = continuation(ending["epilogue"])


def callbacks(writer, plan, lines, endings):
    extra = writer.write(
        "callbacks",
        {
            "earlier_conversation": lines["meeting"]["confidence"],
            "lead": plan["lead"],
            "last_words": {k: endings[k]["epilogue"] for k in FINALS},
        },
        """These readers shared an optional confidence earlier. Add ONE different, concrete last sentence immediately after each alternative ending. Use a little detail from the earlier conversation to reward them. Three different moments, keep the same tense and outcome. No new encounter, predictions, moral, advice, summary or abstract feelings. No repetition.""",
        {
            k: "One short image, gesture or phrase you remember. Second person present. Eight words."
            for k in FINALS
        },
        temperature=0.88,
    )
    for k in FINALS:
        endings[k]["callback"] = extra[k]
