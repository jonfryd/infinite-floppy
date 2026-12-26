"""Give the protagonist three commitments and play out exactly those choices."""

from copy import copy
import re

from .continuity import check_commands
from .dialogue import VOICE, reply
from .editing import line as quote
from .outline import FINALS

# Only append a second question if the author actually offers a possibility.
# A mandatory task or the main question itself isn't an extra invitation.
OPTION = re.compile(
    r"\b(?:possible|possibility|option(?:al(?:ly)?)?|opportunity|chance|maybe|perhaps|might|could|may|one (?:ending|outcome))\b",
    re.I,
)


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


def invitation(writer, plan, first):
    """Offer an explicitly requested extra moment alongside the main decision."""
    moment = plan["design"]["opportunity"]
    if moment.lower().strip(". ") in {"none", "-"} or not OPTION.search(plan["brief"]):
        return ""
    extra = copy(writer).write(
        "invitation",
        {
            "request": plan["brief"],
            "possible_moment": moment,
            "already_said": first,
            "other_person": plan["lead"],
        },
        """The author may have asked for the possibility of a shared moment. Look for an explicit invitation to make a particular moment possible, e.g. something the two characters might do together. Copy the words expressing that possibility from the original request. Then ask the other person for that moment, as a natural continuation of what the protagonist has just said. Respect their choice. Don't repeat yourself. Ignore what is already happening, information to be revealed, ordinary activities and questions about the ending. Use a dash for both fields if the author offers no such possibility.""",
        {
            "source": "Which EXACT words in request make this moment a possibility? Include the word indicating possibility. Or a dash.",
            "ask": "Ask for that moment out loud. A short question in the protagonist's own words. Or a dash.",
        },
        temperature=0.16,
        tokens=144,
    )
    source, ask = (extra[k].strip(' "') for k in ("source", "ask"))
    if (
        not OPTION.search(source)
        or "?" in source
        or source.casefold() not in plan["brief"].casefold()
        or not ask.endswith("?")
        or ask.casefold() in first["price"].casefold()
    ):
        return ""
    return " " + ask


def answers(writer, plan, prior):
    """Reply as one character, without switching to second-person narration."""
    lead = plan["lead"]
    dialogue = copy(writer).write(
        "last_words",
        {
            "my_name": lead,
            "my_role": plan["leadRole"],
            "my_earlier_words": prior,
            "their_decisions": {k: plan[k]["command"] for k in FINALS},
            "what_the_other_person_says_to_me": {k: plan[k]["price"] for k in FINALS},
        },
        f"""Continue a conversation as {lead}. Speak in your own voice. Your earlier words are still true and describe YOUR own situation. Do not attribute your news to anyone else. There are three different things the other person MIGHT say to you. Give a direct verbal answer to each of the three. If asked something, answer the question. Use ordinary spoken English. Use contractions. Both people keep their own plans and responsibilities. Respond warmly where appropriate. Respect a refusal. Accept a sincere invitation where it fits your existing plans. No new commitments or arrangements unless invited. No new dates, times or places.
These are lines for an actor to read aloud. Write ONLY the actual dialogue between quotation marks. NO narration, thoughts, movements or stage directions. Do not describe what you do. Give the words themselves. Translate signals as direct speech.""",
        {
            k: f"{lead} says out loud, '...'. Just the spoken reply in double quotes, ten words or less."
            for k in FINALS
        },
        temperature=0.52,
        tokens=224,
    )
    return {k: quote(dialogue[k]) for k in FINALS}


def settle(writer, plan, journey):
    """Treat the question as a choice the protagonist alone can make."""
    lead = plan["lead"]
    design = plan["design"]
    explicit = "?" in plan["brief"]
    # A suggested dilemma can replace a direct question with an incidental
    # gesture. Conversely, an inferred question can be a task we just did.
    # Hand the writer the actual results, including the final physical act.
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
            if k in ("arrival", "answer", "gate", "stage", "trial", "finale")
        },
    }
    if explicit:
        scene["question_from_the_request"] = plan["question"]
        focus = "Answer the question_from_the_request. It takes priority over an optional moment or gesture. Use the actual subject of that question in the decisions."
        instruction = "Repeat the original question verbatim, addressing YOU. Only change it if already resolved in play."
    else:
        scene["stakes"] = design["stakes"]
        focus = "The original request sets the goal. The events in story have happened. What can we do NOW with the results?"
        instruction = "Ask what you will do now, based on the stakes and what has just happened. Do not ask how to perform a task we just completed."
    directions = {
        "first": "Commit to the direct answer. Say YES where possible. Name the very thing in the question.",
        "second": "Refuse exactly what the first choice proposes. Say NO to the very same thing.",
        "third": "Offer a different way forward RIGHT HERE. A practical compromise or counterproposal. Never arrange the first option in another place or time.",
    }
    options = writer.write(
        "decisions",
        scene,
        f"""{VOICE}
You're the protagonist. {lead} is a separate person. You control your own words and actions, never theirs. Identify the decision the author left to YOU. {focus} Anyone else's news, existing commitments and plans are FIXED. Do not offer to change, accept, decline or take them over. Do not offer to do something we have already done, or undo it. If the question was about a mystery or task already resolved, choose how to act on what we learned or achieved.
Give the reader three different decisions. Respect how long they've known each other. Keep it simple. Be specific about what you do. Imagine what would happen next. A change of timing or location alone is NOT a different decision. No surprise sacrifices, new relationships, resources or deadlines. Match the size and timescale of the decision to the situation. No sudden commitments or demands that someone else change their life. Keep every option plausible and specific. No choices between incidental gestures, ways of saying the same thing or different methods of executing the same plan.
The first two commands must express the literal opposite decisions about the SAME thing, named explicitly in both. The third must be a different path. The line we speak must convey exactly the same decision. If you ask for something, the command is to ASK for that very thing. Never substitute a physical gesture or act out the answer on their behalf. Make it an imperative with a direct object. Use articles and prepositions as necessary. 'You <command>.' is how it will appear. Use plain, natural English. No first person pronouns in commands.""",
        {
            "fixed": f"What have we ALREADY accomplished? What plans belong to {lead} or others? These things are fixed in every ending. 22 words.",
            "dilemma": instruction
            + " Ask about one thing. 12 words. End in a question mark.",
            **{
                k: {
                    "command": f"{directions[k]} Answer the dilemma directly. A short imperative naming the decision. Two to four words. No punctuation.",
                    "price": "Speak that exact decision to the other person. First person, conversational English. Give your reason if it helps. No narration. Up to 12 words.",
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
    extra = invitation(writer, plan, options["first"])
    starts = {}
    for key in FINALS:
        option = options[key]
        words = quote(option["price"])
        option["price"] = quote(words[1:-1] + extra) if key == "first" else words
        plan[key] = option
        action = option["command"]
        starts[key] = f"You {action[0].lower()}{action[1:]}."

    replies = answers(writer, plan, journey["answer"]["result"])
    outcomes = writer.write(
        "resolution",
        {
            **scene,
            "fixed_for_every_ending": options["fixed"],
            "dilemma": dilemma,
            "where_we_are_now": {
                "setting": plan.get("world", ""),
                "spot": journey["finale"].get("place", ""),
            },
            "decisions": {
                k: {
                    "already_printed": starts[k],
                    "words_from_protagonist": plan[k]["price"],
                    f"answer_from_{lead}": replies[k],
                }
                for k in FINALS
            },
        },
        f"""{VOICE}
Write three separate last scenes as the narrator. Each begins immediately AFTER the protagonist performed the printed action, spoke the quoted line and heard the answer from {lead}. No more dialogue. Respect the exact answer. A refusal or hesitation cannot turn into acceptance. Never undo, repeat or overrule their action. Respect the other person's agency. {lead} is with you now. The other two choices have NOT been made. No intimate contact the reader didn't choose. Only include any intimate contact in response to an explicit invitation in the chosen line. Do not let the other person accept a decision that is not theirs to make. Keep track of who is going where. No new plans, trips or arrangements without a direct invitation.
Make the answer to the original question unmistakable in all three endings. Show what happens to anyone who needs help. Keep the same people, obligations, plans and abilities in every ending. Carry the established physical rules to their natural consequence. No new encounter, deadline, dilemma, contrived sacrifice, miracle or prize. Each epilogue is the NEXT TEN SECONDS in the SAME PLACE. Show the difference that decision makes here and now. No departure to another place, jump in time, later scene or prediction. Keep the same spot even if characters plan to travel soon. Show what they do while still together. Write about the protagonist in second person present tense. Refer to the other person by name. No summary, moral or generalizations.""",
        {
            k: {
                "title": "Short evocative title, up to three words.",
                "epilogue": f"Here, a moment later. Show the consequence and a final image. Name {lead}. Stay at this exact spot. 20 words.",
            }
            for k in FINALS
        },
        temperature=0.68,
    )
    for k in FINALS:
        outcomes[k]["action"] = starts[k]
        outcomes[k]["response"] = replies[k]
    outcomes["dilemma"] = dilemma
    return outcomes


def finish_choice(ending, plan):
    """Keep the chosen action once, even if the epilogue restates it."""
    action = ending["action"]
    response = ending.pop("response")

    # Only remove a whole repeated sentence. An echo in dialogue,
    # an intentional reprise or a very short epilogue can stand.
    def continuation(text):
        if text.casefold().startswith(action.casefold() + " "):
            return text[len(action) :].lstrip() or text
        return text

    response = continuation(response)
    # A bare reply right after "You ..." can read as if the player
    # answered themselves. Keep any stage directions around dialogue.
    if '"' not in response or (response.startswith('"') and response.endswith('"')):
        response = reply(plan, response)
    ending["action"] = action + " " + response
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
