"""Write the player-facing exchanges, play them back and edit for continuity."""

import re

from .comparison import comparison
from .editing import attribution, line as quote
from .freedom import two_voices
from .continuity import check_commands
from .journey import ARCS, learn_criteria_after, order, prerequisite
from .naming import mentions, plain
from .outline import FINALS, anonymous
from .perspective import signals
from .gestures import approve, SLOTS
from .storyboard import company, context, outline, rehearse, task_context

ACT = "A complete command the protagonist would type here. Verb, preposition if needed and target, or a gesture on its own. Two or three words."
LINE = "One sentence, up to 14 words."

VOICE = """Write for the ear. Short, ordinary sentences, with room for a surprising detail. Match this story's period, tone and sense of humour. People can hesitate, tease, dodge a question or change the subject. They speak to each other, not to an audience. Try saying it aloud. Use contractions. Cut explanations after the action, especially trailing clauses beginning with an -ing word. Let a gesture or a few words carry the emotion. No speeches about connection or closure. Word counts are ceilings. Stop early."""


def upcoming(plan, board, keys, lines):
    # Keep a later conversation out of the opening even if inspired
    # by an earlier gesture.
    return [
        v["beat"]
        for k, v in board.items()
        if k not in keys and k not in lines and not (k == "square" and two_voices(plan))
    ]


def script(writer, plan, board, trial):
    lead, friend = plan["lead"], plan["friend"]
    first, fork, *_ = ARCS[plan["design"]["structure"]]
    preparation = trial["timing"] == "preparation"
    voices = (
        f"Only you and {lead} take part in the story. Save the personal exchange for {board['square']['place']}."
        if two_voices(plan)
        else f"Only {friend} is present at {board['square']['place']}. Respect the information they are meant to contribute."
    )
    fields = {
        "arrival": {
            "scene": "Three sentences. We know nothing. Place us in the exact situation of the request. What have you come here to do, who with and why? Bring in the subject. Start in the middle of the action. 34 words.",
            "result": f"What you discover about this exact subject. An observation, NOT an instruction, that motivates going to {board[first]['place']}. 18 words.",
        },
        "meeting": {
            "scene": f"Introduce {lead} by name and relationship naturally, without a bio or age. One telling gesture. 18 words.",
            "observe": f"Show the setup of this encounter. Quote {lead}'s line from the design directly. Invite ONE distinct action that begins the requested activity. No unrelated gestures. Keep the news private. 22 words.",
            "command": ACT,
            "result": f"Start with You. Begin the requested activity with {lead} by doing something purposeful together. Show {lead} responding. Do not advance to a later event. 26 words.",
            "confidence": "OPTIONAL. You confide something personal about the private topic and get a warm specific response. No plot or new facts. 25 words.",
        },
        "square": {
            "scene": f"Describe a new change in {lead}'s manner, perhaps a sudden laugh or silence, that invites conversation. 16 words.",
            "observe": f"Direct quote from {lead} mentioning the exact words '{board['square']['topic']}' naturally, tempting us to ask more. 14 words.",
            "result": f"Direct quote from {lead}. Answer our question about {board['square']['topic']} by referring to what you just did together. Give us a reason to care about them. Let a private thought slip out. No major revelations. 24 words.",
        }
        if two_voices(plan)
        else {
            "scene": f"Introduce {friend} by name and actual role. Only what we can tell here. 16 words.",
            "observe": f"A remark in {friend}'s own words including the exact phrase '{board['square']['topic']}'. Direct speech only. 18 words.",
            "result": f"Direct quotation from {friend}, answering your question about {board['square']['topic']}. Give one USEFUL FACT they saw or know. No advice, platitudes, or repeating the question. 26 words.",
        },
        "answer": {
            "result": f"You have just asked {lead} about {board['answer']['topic']}. Give only {lead}'s answer in their own words, in first person. No narration, stage direction, speaker tags or question. React to the detail. Reveal what HAS happened and what may still happen. Why wait to tell me? Natural English. No new dates or times. 34 words.",
        },
        "stage": {
            "scene": "Set up the requested task, naming the subject. The protagonist has not taken either action yet. 18 words.",
            "observe": "Why would a person here want to take the first action? A concrete detail that suggests it without performing it. 16 words.",
            "command": ACT,
            "first": "Show us actually completing the FIRST action. What changes so we can do the second? No delay, hesitation or anticipation. 15 words.",
            "then": "A second, different action. " + ACT,
            "result": "Begin with You. You do the SECOND action yourself. What changes? Connect the result to your goal. 20 words.",
            "after": "What this place looks like once that is done. " + LINE,
        },
        "trial": {
            "scene": "Where did these three possibilities come from? Name them as a set, using the subject noun. Never describe or enumerate the individual examples. We have not yet made our selection. 18 words."
        },
        "finale": {
            "scene": f"Name the feature here. {lead} now joins you. Describe their reaction before any decision or dialogue. 20 words."
        },
    }
    for key in ("supply", "gate", "memory"):
        fields[key] = {
            "scene": "Establish the named subject and the immediate reason to notice it here. "
            + LINE,
            "observe": "Closer inspection. A clue to the specific action without doing it. "
            + LINE,
            **({} if "command" in board[key] else {"command": ACT}),
            "result": "Start the sentence with You. Perform the exact command yourself. Show a concrete consequence that tells us why it mattered. 22 words.",
        }
    fields["gate"]["after"] = "One detail of this place after the change. " + LINE
    for key, step in board.items():
        if step.get("company") == "together":
            fields[key]["aside"] = (
                f"A short optional exchange with {lead} in this scene. A specific clue or moment of rapport. Direct speech. 16 words."
            )
            if key in ("supply", "gate", "memory"):
                fields[key]["observe"] = (
                    f"A short line of direct dialogue from {lead} suggesting your planned action without doing it for you. 14 words."
                )
    fields["trial" if preparation else first]["later"] = (
        "One quiet image of this place after the moment passes, for a reader coming back here. No repeated action or new developments. 12 words."
    )
    parts = {k: f"part_{i + 1}" for i, k in enumerate(board)}
    # Split the performance just after the two interchangeable scenes.
    # The second writer gets the actual earlier choices and responses.
    task = f"""{VOICE}
Bring this exact short story to life in second person, present tense. Make this read like a scene in a novel, with natural sentences, pronouns and articles even if that means a few more words. Write the actual joke, gesture, awkward pause or uncomfortable question. No summaries of conversations, moralizing, filler, lists or compass directions. Give the characters their own voices. Use dialogue in double quotes, with the speaker identified in the line. {"Translate signals through the body that produces them. No human speech." if signals(plan) else "Use contractions where natural. No role labels. Avoid saying how someone feels."}
Continuity is essential. We have {plan["design"]["resource"]}. Use it for the activity. It cannot change, acquire unexpected properties or be replaced. The setting is one continuous moment. Respect the timeline. Never invent departure dates, times or deadlines. Events that take only an instant must start and finish in the same scene. Show the result before we leave.
At the start {"keep the stranger's identity secret until the encounter" if anonymous(plan) else "honour the relationships in the brief"}. {voices} {lead} first appears in {parts["meeting"]}. Include the exact words '{board["answer"]["topic"]}' as a visible detail at that first encounter. Honour the specific request even if it is unusual. Save any physical intimacy or commitments for the player's possible final decision. Keep the news itself secret until {parts["answer"]}. The present field tells you who can act or speak with you in each scene. When alone, nobody else acts, speaks or reacts, even if the rough outline mentions them. Optional confidence and asides can be skipped. {parts[fork[0]]} and {parts[fork[1]]} may occur in either order. {"Take just the one required item and use it later, nothing else." if plan["entry"] == "combine" else "Act where you are. Avoid passing props between people or places."}
Write this as a series of exchanges. The protagonist types the command or then. Every other line is your reply. An observation should invite the action that follows it. A command expresses an intentional action by YOU in ordinary English. The next reply MUST show that action happening and its immediate effect. The reader needs to understand why the next step matters. Use each subject noun in the room where it belongs. The setting is described separately. Spend your words on intentions and behaviour. Avoid scenic filler or unlikely metaphors. Never give scenery a human emotion or let a thing urge us to act. Quote actual dialogue rather than saying what people talk about. If someone tells a joke or a lie, put their exact words on the page. A response must actually answer the question the protagonist asks. Actions must follow from what the protagonist can see or hear. Each one needs a different, tangible effect. Reread each previous result. Never do the same thing twice, change how a prop works, introduce someone before they arrive or preempt the final decision. Avoid references to plots or symbolism. Leave the final decision open. The criteria appear after {parts[first] if preparation else parts["answer"]} and the selection is resolved in {parts["trial"]}. Do NOT repeat those lines or any instructions. No new revelations in optional lines. Never point to, rank or choose an individual candidate. The engine displays the alternatives. Do not anticipate the protagonist’s actions in scene descriptions."""
    intro = tuple(board)[: order(plan).index(fork[-1]) + 1]
    lines = {}
    for chapter, keys, direction in (
        (
            "opening_scenes",
            intro,
            "Introduce the actual problem and stakes immediately. The audience has not seen the request. Do not anticipate events in coming scenes. The two independent scenes must work in either order. End with a reason to continue.",
        ),
        (
            "later_scenes",
            [k for k in board if k not in intro],
            "Continue from the actual earlier text. Count each scene and its actions in that text as ALREADY finished, even those that could be done in a different order. Let us SEE the payoff of our efforts before the final choice. Anything prepared or promised needs a consequence. Do not repeat discoveries or introduce any new objective. Leave the final choice open.",
        ),
    ):
        story = writer.write(
            chapter,
            {
                **context(plan),
                "opening_facts": plan["public"],
                "upcoming_events_to_save_for_later": upcoming(plan, board, keys, lines),
                "earlier_text": {parts[k]: v for k, v in lines.items()},
                "outline_in_order": {
                    parts[k]: {**v, "present": company(plan, k, v) or "alone"}
                    for k, v in board.items()
                    if k in keys
                },
                "selection_for_the_player": task_context(trial),
            },
            task + "\n" + direction,
            {parts[k]: fields[k] for k in keys},
            temperature=0.76 + plan["freedom"] * 0.0015,
        )
        lines.update({k: story[parts[k]] for k in keys})
    lines["answer"]["result"] = reply(plan, lines["answer"]["result"])
    for key, field in SLOTS.values():
        if field in lines[key]:
            board[key][field] = lines[key].pop(field)
    return lines


def reply(plan, response):
    """Make it clear whose secret this is, even after returning to the room."""
    lead = plan["lead"]
    spoken = re.findall(r'"([^"]+)"', response)
    if spoken:
        words = " ".join(spoken)
    elif re.match(re.escape(lead) + r"\b", response, re.I):
        # A physical description of a signal may already name its source.
        return response
    else:
        words = response.strip("'")
    return attribution(lead, plan) + quote(words)


def points_to_choice(text):
    """Do not let earlier prose choose an option on the player's behalf."""
    return bool(
        re.search(
            r"\b(?:pick|choos(?:e|ing)|select|point|indicate|prefer)(?:s|ed|ing)?(?: (?:out|at|to|toward|the|that)){0,3} "
            r"(?:leftmost|middle|rightmost|cent(?:er|re)|(?:left|right|first|second|third) (?:one|option|example))\b",
            text,
            re.I,
        )
    )


def action_fragments(text):
    """Detect an action replayed verbatim in a later scene, ignoring punctuation."""
    words = re.findall(r"[a-z']+", text.lower())
    return {tuple(words[i : i + 6]) for i in range(len(words) - 5)}


def repair_actions(writer, plan, board, lines):
    """Catch an early selection, someone else acting for us, or a repeated beat."""
    fixes = {}
    repeats = {}
    earlier = {}
    seen = False
    for scene, record in lines.items():
        seen |= scene == "trial"
        for field in ("scene", "observe", "first", "result"):
            if field not in record:
                continue
            text = record[field]
            move = board[scene].get(
                "then" if field == "result" and "then" in board[scene] else "command"
            )
            actor = move and field in ("result", "first")
            key = f"{scene}.{field}"
            if actor:
                fragments = action_fragments(text)
                # Same action, different words in the command. This can
                # happen when the second half echoes an earlier exchange.
                overlap = earlier.keys() & fragments
                if overlap:
                    repeats[key] = earlier[min(overlap)]
                earlier.update(dict.fromkeys(fragments, text))
            if (
                key in repeats
                or (actor and not mentions(text, "you"))
                or (not seen and points_to_choice(text))
            ):
                fixes[key] = (record, field, move if actor else "")
    if not fixes:
        return

    def check(data):
        for k, edited in data.items():
            # A repeated phrase invites a rewrite, but a required ritual
            # or physical action may legitimately share the same words.
            if points_to_choice(edited) or (
                fixes[k][2] and not mentions(edited, "you")
            ):
                raise ValueError(
                    f"{k} needs the protagonist's own action and cannot select a position."
                )

    edits = writer.write(
        "repair_actions",
        {
            **context(plan),
            "exchanges": {
                k: {
                    "scene": scene,
                    "suggested_action": action,
                    "replace": field,
                    **({"already_done": repeats[k]} if k in repeats else {}),
                }
                for k, (scene, field, action) in fixes.items()
            },
        },
        """Rewrite just the affected lines. Where there is a suggested action, start with You. Make the protagonist perform a simple action, followed by its visible consequence. If already_done is given, that action has happened in another scene. Give us a fresh action that follows naturally from the observation here. Keep any required item or tool in use. Show a different outcome. Where there is no action describe only the situation or the clue. If a draft singles out a particular choice or position, remove the selection. Help us SEE the entire set of possibilities instead. The protagonist has not yet picked anything. Keep the surrounding facts intact and write in the same voice, with all characters in place. No instructions.""",
        {k: "One corrected line. 18 words." for k in fixes},
        check=check,
        temperature=0.36,
    )
    for k, (record, field, _) in fixes.items():
        record[field] = edits[k]


def transcript(plan, board, lines, trial):
    # This is what the player can actually experience, including the two
    # interchangeable scenes. Don't hand the ending writer unplayed plans.
    report = {}
    reason_at = learn_criteria_after(plan)
    for key in order(plan):
        beat = board[key]
        report[key] = {
            **{k: v for k, v in beat.items() if k != "beat"},
            **lines[key],
        }
        if key == reason_at:
            report[key]["remember"] = trial["reason"]
        if key == "trial":
            report[key].update(
                {
                    k: trial[k]
                    for k in ("question", "options", "answer", "result")
                    if k in trial
                }
            )
    return report


def settle(writer, plan, journey):
    """Make commitments once, after the player has all the relevant facts."""
    lead = plan["lead"]
    scene = {
        "request": plan["brief"],
        "question": plan["question"],
        "stakes": plan["design"]["stakes"],
        "parties_to_keep": plan["design"]["parties"],
        "law_of_this_world": plan["custom"],
        "opportunity_to_include_in_one_ending": plan["design"]["opportunity"],
        "timing": plan["design"]["timeline"],
        "story": journey,
    }
    options = writer.write(
        "decisions",
        scene,
        f"""You and {lead} have just played out this story. Read the actual events, especially the last revelation, before offering the protagonist three distinct ways forward. What precise decision remains in the player's hands? Ask exactly that in {lead}'s own voice, even when the original request phrases it in the third person. Where the author has posed a question, answer it explicitly in the options, including the future of anyone involved. If a yes and a no are possible, offer a clear yes, a clear no and a third creative alternative. Three methods of doing the same thing are ONE choice. Address the opportunity in ONE option. If somebody needs help, address their fate.
Give the protagonist ONE path toward the requested opportunity. Leave the other two genuinely free to decline it. Make each alternative defensible and easy to tell apart. What would somebody in this position actually do right now? Choose the action, never the other person's response. Match the size and timescale of the decision to the situation. No sudden commitments, giving up a livelihood or other life changes unless requested. Never manufacture a schedule, deadline, sacrifice, additional crisis, character or resource. Keep established events, other people's plans, identities, locations and times consistent across the three alternatives. Respect other people's agency, established facts, constraints and physical limits. Let the protagonist decide what affects them. If the story is strange, let the options be strange.
The reader will type each command as an imperative. It must mean what the reader intends. Choose the decision itself, not an incidental movement that could apply to several outcomes. Use complete short phrases with articles and prepositions, no punctuation. The sentence 'You <command>.' will be printed verbatim in the story. Make it sound natural.""",
        {
            "dilemma": f"One short, open question from {lead} directly to YOU, in their own voice. No names or speaker tags. End in a question mark. 14 words.",
            **{
                k: {
                    "price": "State the decision itself, including what you accept or decline. No incidental movements or descriptions of mood. Start with You. No spoilers. 10 words.",
                    "command": "Express that exact decision with a distinct imperative verb and object. Two to five words, up to 34 characters. No punctuation.",
                }
                for k in FINALS
            },
        },
        check=check_commands,
        deliberate=True,
        temperature=0.56,
    )
    # The model sometimes omits the punctuation if the preceding
    # instruction about typing short commands dominates the question.
    dilemma = options["dilemma"].strip(' "').rstrip("?.!, ") + "?"
    starts = {}
    for key in FINALS:
        plan[key] = options[key]
        action = options[key]["command"]
        starts[key] = f"You {action[0].lower()}{action[1:]}."

    outcomes = writer.write(
        "resolution",
        {
            **scene,
            "dilemma": dilemma,
            "decisions": {
                k: {"already_printed": starts[k], "intent": plan[k]["price"]}
                for k in FINALS
            },
        },
        f"""{VOICE}
Write three separate last scenes in second person present tense. In each, start immediately AFTER the printed sentence. The protagonist has just performed that specific action. Never repeat, replace, expand or undo it. Show us a line of actual dialogue or a gesture in response. Respect everyone's agency. The other two choices have NOT been made. Never give the protagonist a reward or intimate contact they declined or didn't choose. If the decision offers a meeting or a moment of intimacy, show it taking place by mutual agreement in that ending only. Keep the scope of each choice small and distinct. {lead} is with you now. No sudden changes in the lives, plans or abilities of others. Carry the established physical rules to their natural consequence. Answer the question explicitly in that scene. Respect any choice the author leaves to the player. If someone needs help, show what happens to them. Use only the people, groups and resources already established. No new encounter, deadline, dilemma, contrived sacrifice, miracle or reward. Do not fast forward years.
Keep the final note memorable and in genre. Use the same voices and language as the story. Omit optional confidences and asides. End on a specific, striking image or a line of direct dialogue. Avoid abstractions, platitudes and moralizing. The response and epilogue follow each other on a small display.""",
        {
            k: {
                "response": f"{lead} responds to the printed action. Give us their exact words in double quotes, with a specific detail. 14 words.",
                "title": "Short evocative title, up to three words.",
                "epilogue": "Show the consequence AFTER the action and response. What happens to those involved? End with a specific image. Never restate a decision. 20 words.",
            }
            for k in FINALS
        },
        temperature=0.72,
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


def revise(writer, plan, board, lines, trial, ending):
    """A fresh read of the actual script. Only allow edits to prose."""
    targets = {
        f"{scene}.{key}": (record, key)
        for scene, record in (*lines.items(), *((k, ending[k]) for k in FINALS))
        for key in record
        if scene != "trial" and key not in {"command", "action", "title"}
    }
    review = writer.write(
        "readthrough",
        {
            "request": plan["brief"],
            "creative_freedom": plan["freedom"],
            "premise": plan["design"].get("contract", ""),
            "promised_event": plan["design"].get("payoff", ""),
            "timing_to_keep": plan["design"].get("timeline", ""),
            "resource_to_keep": plan["design"].get("resource", ""),
            "available_means": plan["design"].get("means", ""),
            "people_affected": plan["design"].get("parties", ""),
            "playthrough": transcript(plan, board, lines, trial),
            "decisions": {k: plan[k] for k in FINALS},
            "alternatives": ending,
            "editable_lines": list(targets),
        },
        """You are a new fiction editor playing this adventure cold. Read the events in order. Only the player-facing lines count. The purpose, plans and headings do not appear in the story. Check why a person would do this now, and what they would expect to happen next. First check that the right character gives the news and the time references in every line are credible and consistent. Do not restate a plan as a past event. Make the actual objects in the story work from beginning to end. Check chronology. A character can only refer back to something we have ALREADY seen or heard. An optional or later conversation cannot cause an earlier act. Don't let time run out between two adjacent actions. Fix premature or repeated actions, changes in what an object can do or who holds it, missing causes and consequences that contradict the prompt. If a conversation, joke or promise is summarized, put the actual words on the page. Prioritize a clear motivation for each action and any missing promised experience or central revelation. The decision and its exact action are fixed. Check that the THREE responses and epilogues deliver what each decision says and answer the real question. Keep an intentionally strange story strange. Even a dream needs internal logic.
You can replace up to five whole lines of prose. Each must fix a DIFFERENT problem on a DIFFERENT line. Never strip quotation marks from a line of direct dialogue. Do not just tweak punctuation. Each edit must fit the exact same moment, people, action, props, setting and facts. Keep the subject nouns and speaker names. Nobody may pick out, rank or point to a particular option before the reader selects one. Distinguish the protagonist from the other characters. Only the protagonist performs their commands. Preserve the identities of the people affected, including whole groups. Nobody can speak outside their scene. A confidence and its callbacks are optional. No extra decisions, added tasks or new information in the opening. Use the existing tense and voice. Do not edit for its own sake. For an unused slot give keep and a dash. No formatting.""",
        {
            f"edit{n}": {
                "issue": ("keep", "cause", "continuity", "prompt", "voice", "ending"),
                "line": ("-", *targets),
                "replacement": "Full new line of similar or shorter length. Plain text, under 24 words. Or a dash.",
            }
            for n in range(5)
        },
        temperature=0.46,
        deliberate=True,
    )
    changed = {}
    for patch in review.values():
        line, text, issue = patch["line"], patch["replacement"], patch["issue"]
        if (
            issue == "keep"
            or line not in targets
            or line in changed
            or points_to_choice(text)
        ):
            continue
        record, key = targets[line]
        if record[key].count('"') >= 2 and text.count('"') < 2:
            continue
        if line == "answer.result" and not text.startswith(
            attribution(plan["lead"], plan)
        ):
            continue
        # Don't let an edit move a person to a different scene or erase
        # the very thing the player typed. The clue matrix is read-only.
        scene = line.partition(".")[0]
        step = board.get(scene, {})
        command = step.get(
            "then" if key == "result" and "then" in step else "command", ""
        )
        required = [
            plan["lead"],
            plan["friend"],
            step.get("subject", ""),
            step.get("place", ""),
            step.get("topic", ""),
            step.get("private", ""),
        ]
        if key in ("first", "result") and command:
            fragments = action_fragments(text)
            if any(
                fragments & action_fragments(v)
                for other in lines.values()
                for v in (other.get("first", ""), other.get("result", ""))
                if v != record[key]
            ):
                continue
            required.extend(("you", command.split()[0]))
        if any(
            word and mentions(record[key], word) and not mentions(text, word)
            for word in required
        ):
            continue
        if scene in board and any(
            mentions(text, noun) and not mentions(" ".join(record.values()), noun)
            for noun in [
                plan["lead"],
                plan["friend"],
                *(b["place"] for k, b in board.items() if k != scene and "place" in b),
            ]
        ):
            continue
        if 5 <= len(text) <= max(100, len(record[key]) + 50) and text != record[key]:
            record[key] = text
            changed[line] = issue
    writer.report(review={"edits": len(changed), "reasons": list(changed.values())})


def ground_topics(writer, lines, trial, props, cast=()):
    """Offer topics the player has heard, without giving away the answer."""
    meet, ally = lines["meeting"], lines["square"]
    ignore = set(
        "i a an the me he my she her him his who we you your their our this it these that they them those us yours mine".split()
    )
    ignore.update(name.lower() for name in cast)
    source = {
        "news": " ".join(meet[k] for k in ("scene", "observe", "result")),
        "ask": ally["scene"] + " " + ally["observe"],
        "secret": meet["confidence"],
    }
    for key, heard in source.items():
        if props[key] not in ignore and mentions(heard, props[key]):
            continue
        reserved = {props[k] for k in source} | {trial["memory"]}
        # A phrase like "red paint" must survive intact. A single word
        # reader could leave the player asking a witness about "red".
        choices = writer.write(
            "topic",
            {
                "encounter": heard,
                **({"reply": ally["result"]} if key == "ask" else {}),
                **(
                    {"reply": lines["answer"]["result"]}
                    if key == "news" and "answer" in lines
                    else {}
                ),
            },
            "Which exact noun phrase from the encounter is the natural topic here? What could we ask about to get the reply? What did we notice about their behaviour? Avoid background scenery. Copy the noun itself, with any necessary adjective. No names, articles or punctuation. Use ONLY words from the encounter. Give three possibilities in order of preference.",
            {
                k: "Exact phrase from encounter. One to three words."
                for k in ("topic", "alternative", "detail")
            },
            temperature=0.15,
        )
        for value in choices.values():
            candidate = plain(value).lower()
            if (
                candidate
                and candidate[0].isalpha()
                and len(candidate) <= 34
                and candidate not in ignore
                and candidate not in reserved
                and mentions(heard, candidate)
            ):
                props[key] = candidate
                break


def dramatize(writer, brief, story):
    plan = {"brief": brief, **story}
    writer.report(stage="Designing the clues", progress=15)
    rehearse(writer, plan)
    trial = comparison(writer, context(plan))
    plan["task_timing"] = trial["timing"]
    writer.report(task_timing=trial["timing"])
    writer.report(stage="Staging the encounters", progress=19)
    props, board = outline(writer, plan, trial)
    before = prerequisite(plan, "answer")[0]
    plan["reveal"] = (
        before if company(plan, before, board[before]) == plan["lead"] else "meeting"
    )
    writer.report(stage="Writing conversations", progress=30)
    lines = script(writer, plan, board, trial)
    repair_actions(writer, plan, board, lines)
    writer.report(stage="Writing three endings", progress=43)
    played = transcript(plan, board, lines, trial)
    ending = settle(writer, plan, played)
    writer.report(stage="Reading the story back", progress=50)
    revise(writer, plan, board, lines, trial, ending)
    # Infer encounter phrases only after the editor has settled the actions
    # and dialogue the player will actually see.
    approve(writer, plan, board, lines)
    ground_topics(writer, lines, trial, props, (plan["lead"], plan["friend"]))
    for key in FINALS:
        finish_choice(ending[key])
    callbacks(writer, plan, lines, ending)
    writer.report(
        preview={"place": props["places"]["arrival"], "line": lines["arrival"]["scene"]}
    )
    ending["arrival"] = lines["finale"]["scene"]
    return {
        "plan": plan,
        "props": props,
        "script": lines,
        "trial": trial,
        "endings": ending,
        "one": {"opening": lines["arrival"]["scene"], "after": lines["gate"]["after"]},
        "two": {
            "activity": lines["meeting"]["result"],
            "exchange": lines["meeting"]["observe"],
        },
        "three": {"ask": lines["answer"]["result"], "after": lines["stage"]["after"]},
    }
