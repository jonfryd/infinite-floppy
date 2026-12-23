"""Turn a dramatic question into playable encounters before writing any dialogue."""

import re

from .comparison import comparison
from .continuity import check_commands
from .journey import ARCS, SUBJECT, order, steps, prerequisite
from .naming import distinct, plain, mentions
from .outline import FINALS, anonymous
from .perspective import signals
from .gestures import approve, SLOTS
from .stories import is_person

NOUN = "One or two everyday words. No article, no names or punctuation."
ACT = "A complete command the protagonist would type here. Verb, preposition if needed and target, or a gesture on its own. Two or three words."
LINE = "One sentence, 10-16 words."


def context(plan):
    return {
        k: plan[k]
        for k in (
            "brief",
            "world",
            "you",
            "goal",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "identity",
            "custom",
            "direction",
            "design",
        )
    }


def names_for(writer, plan, scenes):
    """Repair a repeated place name without throwing away the story."""
    taken = {}

    def name(text):
        return re.sub(r"'S\b", "'s", plain(text).title())

    def compact(value):
        return re.sub(r"[^a-z0-9]", "", value.lower())

    def usable(value):
        return (
            0 < len(value) <= 24 and value[0].isalpha() and compact(value) not in taken
        )

    for scene in scenes.values():
        if "place" not in scene:
            continue
        place = name(scene["place"])
        if not usable(place):
            options = writer.write(
                "location",
                {
                    "setting": plan["world"],
                    "scene": scene,
                    "unavailable": sorted(taken.values()),
                },
                "Give three alternative short names for the spot where this action takes place. Different from all names in unavailable. Use a smaller nearby part of the place if sensible.",
                {
                    k: "Unique location. Two short words."
                    for k in ("here", "nearby", "another")
                },
                temperature=0.66,
            )
            # Several moments can happen at the same spot in a confined
            # setting. Distinguish nearby positions if even the suggested
            # landmarks are already spoken for.
            base = place if place and place[0].isalpha() else "View"
            candidates = [name(v) for v in options.values()]
            candidates.extend(
                f"{side} {base[: 23 - len(side)].strip()}"
                for side in (
                    "Near",
                    "Far",
                    "Left",
                    "Right",
                    "Upper",
                    "Lower",
                    "Inner",
                    "Outer",
                    "Central",
                )
            )
            place = next(v for v in candidates if usable(v))
        scene["place"] = place
        taken[compact(place)] = place


def company(plan, key, scene):
    """Make the people available in the parser explicit to the scene writer."""
    if key == "square":
        return plan["friend"]
    if key in ("meeting", "answer", "finale") or scene.get("company") == "together":
        return plan["lead"]
    return None


def sketch(writer, plan, trial):
    """The story exists before we extract locations, props or commands."""
    design = plan["design"]
    combine = design["handling"] == "combine"
    lead, friend = plan["lead"], plan["friend"]
    groups = steps(plan)
    both = next(g for g in groups if len(g) == 2)
    action = {
        "arrival": "Begin with the specific event the author requested. Show what you want and why. No secrets yet. Give the reader an immediate stake in it.",
        "meeting": f"Meet {lead}. They say the line in the plan. Let us do one thing together. Add a visible tell that will mean more later.",
        "square": f"A brief encounter with {friend}. Give us one useful specific fact from personal experience, in their own voice. Respect the timing of this encounter relative to the main event. Respect their precise role in the request.",
        "supply": "Pick up the one small thing we will use later."
        if combine
        else "A first attempt at something you WANT to do. A specific small success or setback to build on.",
        "gate": "Put the carried thing to use here."
        if combine
        else "You act on what just happened. Make something change that matters to someone. No literal barrier.",
        "memory": "An intentional deed that makes you notice a detail which influences your next action. Describe the deed, and what you notice.",
        "answer": f"Ask {lead} about the visible tell from your encounter. Now give us the truth in their own unguarded words. Why have they waited?",
        "stage": "You take action. Give two CONSECUTIVE, intentional physical or social actions by the protagonist. One makes the other possible. Use the specific event requested. Keep both actions in the protagonist's hands or natural abilities.",
        "trial": "Get ready to act by choosing the single example given in the task. This happens now, before the main activity. Do nothing more with it yet."
        if trial["timing"] == "preparation"
        else "Pay off the task by identifying the right one of the three results of your previous efforts. Leave the big personal question open.",
        "finale": f"An intimate final moment with {lead}. Their actual question. No answer yet.",
    }
    # Keep compiler names such as gate or stage out of the storytelling
    # context. Even a field name can prompt an unrelated locked door.
    labels = {key: f"scene_{i + 1}" for i, key in enumerate(order(plan))}
    pivot = next(group for group in groups if "meeting" in group)
    nearby = [
        k
        for k in ("supply", "gate", "stage", "memory", "trial")
        if next(i for i, g in enumerate(groups) if k in g) > groups.index(pivot)
    ]
    fields = {
        labels[key]: {
            **(
                {}
                if key == "answer"
                else {
                    "place": "A new spot within this setting where someone could meet you. Use the actual place, not a feature, piece of furniture or body part. Two words."
                }
            ),
            **({"company": ("together", "alone")} if key in nearby else {}),
            "beat": (
                (
                    "Act on your own before the encounter. "
                    if key not in nearby
                    and key in ("memory", "supply", "gate", "stage", "trial")
                    else ""
                )
                + action[key]
                + " 25-35 words."
            ),
        }
        for key in labels
    }

    scenes = writer.write(
        "short_story",
        {
            **context(plan),
            "task": {
                k: trial[k]
                for k in ("timing", "subject", "question", "reason", "result")
            },
        },
        f"""Write a captivating short story for a reader who knows nothing in advance. Open with the exact situation and goal from the request. The practical task is in service of this goal. Write in second person with direct speech. Give the reader an actual scene to remember, a specific image and a line they might quote to a friend. Respect the brief. If asked to be funny, make an actual joke. If there is a new law, make it happen before our eyes straight away.
Build a causal chain around the requested activity. Establish the task early. Resolve it in {labels["trial"]} ONLY. Before that nobody can act on its result. After that nobody repeats it. Stick to the available means. Work out who has what, what they can do with it, and how the results can be seen in time. Establish those facts early. Decide on ONE consistent set of objects, people and physical rules. Give each character a voice and a reason to do what they do. Include at least one memorable, specific exchange of direct dialogue. If this is a comedy make us laugh with a joke we can actually hear. Respect the protagonist’s agency. No commitments or decisions on their behalf. Leave any intimate physical contact for a possible ending. No decisions for the protagonist. Prioritise the activity the reader requested. Keep the requested relationship and its current stage in mind. No references to games or puzzles. No scavenger hunt, random errands, mysterious messages, generic metaphors or filler. Show the planned payoff on the page before the decision. Every major action needs a consequence, including things we build or prepare. Let us see that consequence at the right moment. Just once. Save the central event for when there has been time to set it up. Never act like a person you have just met hasn't arrived yet. Each action needs a reason someone in this situation would actually care about. Let ordinary stakes stay ordinary. Avoid re-stating feelings.
Two independent short scenes, {labels[both[0]]} and {labels[both[1]]}, may be read in EITHER order. Neither depends on the other. {friend} appears ONLY in {labels["square"]}. Before {labels["meeting"]}, do NOT interact with {lead} at all. Show only your own actions. Any scene before the meeting should make sense in their absence. Keep the truth hidden until {labels["answer"]}. Where company is offered, choose together for {lead} to accompany you and contribute. You may do things by yourself too. Keep facts consistent across the arc, from how a device works to who is holding it. Keep characters true to themselves. {"One small object travels between scenes." if combine else "Act in place. Choose distinct, purposeful actions. No collecting things or inventing a tool for each step."}""",
        fields,
        temperature=0.82 + plan["freedom"] * 0.0015,
        deliberate=True,
    )
    names_for(writer, plan, scenes)
    return {k: scenes[label] for k, label in labels.items()}


def outline(writer, plan, trial):
    board = sketch(writer, plan, trial)
    combine = plan["design"]["handling"] == "combine"
    roles = {
        "arrival": {"subject": "Something to examine that sets up the story. " + NOUN},
        "square": {"topic": "What we ask the witness. " + NOUN},
        "meeting": {
            "private": "A personal anecdote we might share. Just a topic. " + NOUN,
        },
        "supply": {"subject": "The small object we take. " + NOUN}
        if combine
        else {"subject": "Visible focus of the activity. " + NOUN},
        "gate": {"subject": "The fixture on which we use the object. " + NOUN}
        if combine
        else {"subject": "Visible focus of the activity. " + NOUN},
        "memory": {"subject": "What catches our eye here. " + NOUN},
        "answer": {
            "topic": "A visible gesture or detail that we noticed at our first encounter. No secrets. "
            + NOUN
        },
        "stage": {
            "subject": "What draws our attention first. " + NOUN,
        },
        "finale": {"subject": "A landmark or feature of this setting. " + NOUN},
    }
    parts = {k: f"part_{i + 1}" for i, k in enumerate(board)}

    def check(data):
        for k in roles:
            for field, text in data[parts[k]].items():
                if field not in ("command", "then"):
                    value = plain(text).lower()
                    if field == "subject":
                        distinct(value, plan["lead"], plan["friend"])
                    else:
                        distinct(value)
                    data[parts[k]][field] = value

        def get(k, field):
            return data[parts[k]][field]

        distinct(
            get("square", "topic"),
            get("meeting", "private"),
            get("answer", "topic"),
            trial["memory"],
        )
        if combine:
            item = get("supply", "subject")
            if is_person(item, plan):
                raise ValueError(
                    "The item to pick up must be a small inanimate object."
                )
            for k in SUBJECT:
                if k not in ("supply", "trial"):
                    distinct(item, get(k, "subject"))
            distinct(item, trial["subject"], *(row[0] for row in trial["rows"]))

    data = writer.write(
        "staging",
        {
            "story": {parts[k]: v for k, v in board.items()},
            "lead": plan["lead"],
            "friend": plan["friend"],
            "reserved_topic": trial["memory"],
        },
        """Pick specific nouns a reader can picture. A subject locates the action. It need not be the target of the action. No abstract subjects, people or proper names for objects. Use three distinct topics, different from reserved_topic. A topic can only be something we have ALREADY noticed. Never name the news before it breaks.""",
        {
            **{parts[k]: roles[k] for k in board if k in roles},
            "title": "Intriguing book title drawn from a distinctive detail of these events. No spoilers. Two or three words, under 24 characters.",
            "label": "Time or period of the story. No invented calendar year. Eight characters.",
            "genre": "Story genre in two words.",
        },
        check=check,
        temperature=0.49,
    )
    for k, n in (("title", 24), ("label", 12), ("genre", 24)):
        plan[k] = (
            data[k] if len(data[k]) <= n else data[k][: n + 1].rsplit(" ", 1)[0][:n]
        )
    for k in roles:
        board[k].update(data[parts[k]])
    board["trial"]["subject"] = trial["subject"]
    plan["entry"] = plan["design"]["handling"]
    writer.report(title=plan["title"])
    props = {
        "places": {k: v["place"] for k, v in board.items() if "place" in v},
        **{v: board[k]["subject"] for k, v in SUBJECT.items()},
        "secret": board["meeting"]["private"],
        "ask": board["square"]["topic"],
        "news": board["answer"]["topic"],
    }
    if combine:
        board["supply"]["command"] = "take " + props["item"]
        board["gate"]["command"] = f"use {props['item']} on {props['keeper']}"
    plan["device"] = props["instrument"]
    return props, board


def script(writer, plan, board, trial):
    lead, friend = plan["lead"], plan["friend"]
    first, fork, *_ = ARCS[plan["design"]["structure"]]
    preparation = trial["timing"] == "preparation"
    fields = {
        "arrival": {
            "scene": "Write the opening three sentences of a novel. We have no context. Tell us where and who you are and exactly what happened. Give us YOUR immediate goal and why it matters. Use the subject. No secrets. 32 words.",
            "result": f"What you discover about this exact subject. An observation, NOT an instruction, that motivates going to {board[first]['place']}. 18 words.",
        },
        "meeting": {
            "scene": f"Introduce {lead} by name and relationship naturally, without a bio or age. One telling gesture. 18 words.",
            "observe": f"Show the setup of this encounter. Quote {lead}'s line from the design directly. Invite ONE action by you described in the beat. Keep the news private. 22 words.",
            "command": ACT,
            "result": f"You perform that ONE action in this beat. Show {lead} responding. Do not advance to a later event. 26 words.",
            "confidence": "OPTIONAL. You confide something personal about the private topic and get a warm specific response. No plot or new facts. 25 words.",
        },
        "square": {
            "scene": f"Introduce {friend} by name and actual role. Only what we can tell here. 16 words.",
            "observe": f"{friend} speaks. Include the exact words '{board['square']['topic']}' and give us a reason to ask about them. 18 words.",
            "result": f"Direct quotation from {friend}, answering your question about {board['square']['topic']}. Give one USEFUL FACT they saw or know. No advice, platitudes, or repeating the question. 26 words.",
        },
        "answer": {
            "result": f"You have already asked {lead} about {board['answer']['topic']}. Do not repeat the question. Give their FULL REPLY in quotation marks. In their own words they tell you the news for the first time and why they waited. 38 words.",
        },
        "stage": {
            "scene": "What new situation do you face here? Name the subject. Focus on the central activity. 18 words.",
            "observe": "A concrete detail of this subject that makes the first action both tempting and obvious. 16 words.",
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
            "result": "Start with You. Perform the exact command yourself. Show a concrete consequence that tells us why it mattered. 22 words.",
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
    task = f"""Bring this exact short story to life in second person, present tense. Make this read like a scene in a novel, with natural sentences, pronouns and articles even if that means a few more words. Write the actual joke, gesture, awkward pause or uncomfortable question. No summaries of conversations, moralizing, filler, lists or compass directions. Give the characters their own voices. Use dialogue in double quotes, with the speaker identified in the line. {"Translate signals through the body that produces them. No human speech." if signals(plan) else "Use contractions where natural. No role labels. Avoid saying how someone feels."}
At the start {"keep the stranger's identity secret until the encounter" if anonymous(plan) else "honour the relationships in the brief"}. Only {friend} is present at {parts["square"]}. {lead} first appears in {parts["meeting"]}. Include the exact words '{board["answer"]["topic"]}' as a visible detail at that first encounter. Use witness for the information {friend} contributes. Honour the specific request even if it is unusual. Save any physical intimacy or commitments for the player's possible final decision. Keep the news itself secret until {parts["answer"]}. The present field tells you who can act or speak with you in each scene. When alone, nobody else acts, speaks or reacts, even if the rough outline mentions them. Optional confidence and asides can be skipped. {parts[fork[0]]} and {parts[fork[1]]} may occur in either order. {"Take just the one required item and use it later, nothing else." if plan["entry"] == "combine" else "Act where you are. Avoid passing props between people or places."}
Write this as a series of exchanges. The protagonist types the command or then. Every other line is your reply. An observation should invite the action that follows it. A command expresses an intentional action by YOU in ordinary English. The next reply MUST show that action happening and its immediate effect. The reader needs to understand why the next step matters. Use each subject noun in the room where it belongs. The setting is described separately. Spend your words on intentions and behaviour. Avoid scenic filler or unlikely metaphors. Never give scenery a human emotion or let a thing urge us to act. Quote actual dialogue rather than saying what people talk about. If someone tells a joke or a lie, put their exact words on the page. Reread each previous result. Never do the same thing twice, change how a prop works, introduce someone before they arrive or preempt the final decision. Avoid references to plots or symbolism. Leave the final decision open. The criteria appear after {parts[first] if preparation else parts["answer"]} and the selection is resolved in {parts["trial"]}. Do NOT repeat those lines or any instructions. No new revelations in optional lines."""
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
                "upcoming_events_to_save_for_later": [
                    v["beat"]
                    for k, v in board.items()
                    if k not in keys and k not in lines
                ],
                "earlier_text": {parts[k]: v for k, v in lines.items()},
                "outline_in_order": {
                    parts[k]: {**v, "present": company(plan, k, v) or "alone"}
                    for k, v in board.items()
                    if k in keys
                },
                "criteria": trial["reason"],
                "selecting": trial["question"],
                "after_trial": trial["result"],
            },
            task + "\n" + direction,
            {parts[k]: fields[k] for k in keys},
            temperature=0.76 + plan["freedom"] * 0.0015,
        )
        lines.update({k: story[parts[k]] for k in keys})
    for key, field in SLOTS.values():
        if field in lines[key]:
            board[key][field] = lines[key].pop(field)
    return lines


def transcript(plan, board, lines, trial):
    # This is what the player can actually experience, including the two
    # interchangeable scenes. Don't hand the ending writer unplayed plans.
    report = {}
    for key in order(plan):
        beat = board[key]
        report[key] = {
            **{k: v for k, v in beat.items() if k != "beat"},
            **lines[key],
        }
        if key == "trial":
            report[key].update(
                {k: trial[k] for k in ("question", "reason", "answer", "result")}
            )
    return report


def resolution(writer, plan, journey):
    lead = plan["lead"]
    return writer.write(
        "resolution",
        {
            "request": plan["brief"],
            "question": plan["question"],
            "stakes": plan["design"]["stakes"],
            "story": journey,
        },
        f"""Read the actual story. At the last location you and {lead} talk. Read question again. The AUTHOR'S requested decision is still yours. Base it on what the final location actually shows, including who is where and what has ALREADY happened. What would a real person in your circumstances want to do now? Give us those choices. Three genuinely different futures. Match the size and timescale of the decision to the situation. Answer the precise question, including anything the request leaves to the player. Keep our actions within our control. No sudden commitments, giving up a livelihood or other life changes unless requested. The alternatives must be clear about what will be decided. If the story has a strange physical rule, carry it into the consequences. If a question admits a yes and a no, one alternative MUST give a clear yes, another a clear no. Offer one intermediate or creative response. Stay focused on that question. Never require committing to years of consequences for a small decision. Respect other people's agency, established facts, constraints and physical limits. Keep established events, other people's plans and dates consistent across the three alternatives. Only our actions and their direct consequences should differ. No contrived sacrifice, new obstacle, sudden resources, miracle or reward. Do not equate kindness with surrender. If somebody needs help, address their fate.
Make each alternative defensible and easy to tell apart. The reader chooses what to DO, not how everything turns out. Show the protagonist doing that exact thing in action, preferably with quoted words. Then follow the choice to its consequence in epilogue. Answer every central question explicitly. If a desired event was left for the end, give us an ending where it actually happens. Do not fast forward years without a request for it. Keep the final note memorable and in genre. Second person. Omit the optional confidence and any asides. End on a specific, striking image or a line of direct dialogue. Avoid abstractions, platitudes and moralizing. The action and epilogue follow each other on a small display.""",
        {
            "dilemma": f"The last exchange with {lead}. Direct speech that ends in a question mark. Ask precisely the requested question. No hint of an answer. 16 words.",
            **{
                k: {
                    "intention": "What decision does the protagonist make right now? One specific answer to the question. 8 words.",
                    "action": "You put that intention into practice. Write what you say or do. 16 words.",
                    "title": "Short evocative title, up to three words.",
                    "epilogue": "The concrete, distinct result for the people in the request. Show what happened next. 20 words.",
                }
                for k in FINALS
            },
        },
        deliberate=True,
        temperature=0.68,
    )


def label_choices(writer, plan, lines, endings):
    """Offer exactly the decisions the final scenes can deliver.

    A second reader sees what each protagonist actually does. Keep the
    writer's proposed intention, the plot outline and unused props out.
    """
    alternatives = {
        k: {key: endings[k][key] for key in ("action", "epilogue")} for k in FINALS
    }
    options = writer.write(
        "decisions",
        {
            "moment": lines["finale"]["scene"],
            "question_at_stake": plan["question"],
            "alternatives": alternatives,
        },
        """You have just read three alternative endings. Write the menu we must have seen BEFORE choosing one. What can we actually choose now? Name only the decision shown in each action. Never invent or assume an action, object, promise or commitment. If someone else takes an action, leave it to them. Match what the protagonist says or does. Label the relevant intention rather than an incidental movement that could apply to several outcomes. Read the epilogue to understand the difference, but do not reveal what happens later. Keep the scope of each choice small and distinct. Use everyday language in the voice of this story.""",
        {
            "question": "One short, open question that these three actions answer. Address the protagonist as you. No summary, answers or new facts. 12 words. End in a question mark.",
            **{
                k: {
                    "command": "What you do or say right now. A plain distinct imperative with object, two to four words. No punctuation.",
                    "price": "Clarify this specific intention. Short sentence beginning with You. No spoilers. Eight words.",
                }
                for k in FINALS
            },
        },
        temperature=0.32,
        check=check_commands,
    )
    if "?" not in endings["dilemma"]:
        endings["dilemma"] = options["question"]
    for k in FINALS:
        plan[k] = options[k]
        endings[k].pop("intention", None)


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
        if scene != "trial" and key not in {"command", "intention", "title"}
    }
    targets["dilemma"] = (ending, "dilemma")
    review = writer.write(
        "readthrough",
        {
            "request": plan["brief"],
            "creative_freedom": plan["freedom"],
            "premise": plan["design"].get("contract", ""),
            "promised_event": plan["design"].get("payoff", ""),
            "available_means": plan["design"].get("means", ""),
            "playthrough": transcript(plan, board, lines, trial),
            "alternatives": ending,
            "editable_lines": list(targets),
        },
        """You are a new fiction editor playing this adventure cold. Read the events in order. Only the player-facing lines count. The purpose, plans and headings do not appear in the story. Check why a person would do this now, and what they would expect to happen next. Fix missing causes, changes in what an object can do or who holds it, premature actions, canned or unnatural lines, goals or consequences that contradict the prompt. If a conversation, joke or promise is summarized, put the actual words on the page. Prioritize a clear motivation for each action and any missing promised experience or central revelation. Check that the THREE choices deliver what they say and answer the real question. Keep an intentionally strange story strange. Even a dream needs internal logic.
You can replace up to five whole lines of prose. Each must fix a DIFFERENT problem on a DIFFERENT line. Never strip quotation marks from a line of direct dialogue. Do not just tweak punctuation. Each edit must fit the exact same moment, people, action, props, setting and facts. Keep the subject nouns and speaker names. Nobody can speak outside their scene. A confidence and its callbacks are optional. No extra decisions, added tasks or new information in the opening. Use the existing tense and voice. Do not edit for its own sake. For an unused slot give keep and a dash. No formatting.""",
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
        if issue == "keep" or line not in targets or line in changed:
            continue
        record, key = targets[line]
        if record[key].count('"') >= 2 and text.count('"') < 2:
            continue
        if key == "dilemma" and "?" not in text:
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
            required.append(command.split()[0])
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
            {"encounter": heard, **({"reply": ally["result"]} if key == "ask" else {})},
            "Which exact noun phrase from the encounter is the natural topic here? What could we ask about to get the reply? Copy the noun itself, with any necessary adjective. No names, articles or punctuation. Use ONLY words from the encounter. Give three possibilities in order of preference.",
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
    trial = comparison(writer, context(plan))
    plan["task_timing"] = trial["timing"]
    writer.report(task_timing=trial["timing"])
    writer.report(stage="Staging the encounters", progress=19)
    props, board = outline(writer, plan, trial)
    before = prerequisite(plan, "answer")[0]
    plan["reveal"] = before if board[before].get("company") == "together" else "meeting"
    writer.report(stage="Writing conversations", progress=30)
    lines = script(writer, plan, board, trial)
    writer.report(stage="Writing three endings", progress=43)
    played = transcript(plan, board, lines, trial)
    ending = resolution(writer, plan, played)
    writer.report(stage="Reading the story back", progress=50)
    revise(writer, plan, board, lines, trial, ending)
    # Infer playable phrases only after the editor has settled the actions
    # and dialogue the player will actually see.
    approve(writer, plan, board, lines)
    ground_topics(writer, lines, trial, props, (plan["lead"], plan["friend"]))
    label_choices(writer, plan, lines, ending)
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
