"""Write the player-facing exchanges, play them back and edit for continuity."""

from copy import copy
import re

from .comparison import introduce, plan_comparison
from .dialogue import VOICE, confide, exchange, ground_topics
from .editing import attribution
from .freedom import two_voices
from .decisions import settle, finish_choice, callbacks
from .journey import ARCS, learn_criteria_after, order, prerequisite
from .naming import mentions
from .outline import FINALS, anonymous
from .perspective import signals
from .gestures import approve, SLOTS
from .storyboard import company, completion, context, outline, rehearse, task_context

ACT = "A complete command the protagonist would type here. Verb, preposition if needed and target, or a gesture on its own. Two or three words."
LINE = "One sentence, up to 14 words."


def upcoming(plan, board, keys, lines):
    # Keep the companion's anecdote and confession out of the opening.
    return [
        v["beat"]
        for k, v in board.items()
        if k not in keys
        and k not in lines
        and not (k in {"square", "answer"} and two_voices(plan))
    ]


def opening_context(plan):
    """Keep the original brief, but withhold private dialogue and its explanation."""
    data = context(plan)
    if two_voices(plan) and plan.get("task_focus") == "personal":
        data["design"] = {
            k: v
            for k, v in plan["design"].items()
            if k not in {"truth", "payoff", "connection", "opportunity"}
        }
    return data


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
        },
        "square": {
            "scene": f"Describe a new change in {lead}'s manner, perhaps a sudden laugh or silence, that invites conversation. 16 words."
            if two_voices(plan)
            else f"Introduce {friend} by name and actual role. Only what we can tell here. 16 words.",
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
    finish = completion(plan, trial)
    if finish:
        fields[finish]["result"] = (
            "Start with You. We actually perform the final step of the requested activity right here. "
            f"Show the result that gives us three {trial['subject']} to compare. No judging yet. 24 words."
        )
    for key, step in board.items():
        if step.get("company") == "together":
            fields[key]["aside"] = (
                f"A short optional exchange with {lead} in this scene. A specific clue or moment of rapport. Direct speech. 16 words."
            )
            if key in ("supply", "gate", "memory"):
                fields[key]["observe"] = (
                    f"A short line of direct dialogue from {lead} suggesting your planned action without doing it for you. 14 words."
                )
            if trial.get("focus") == "personal":
                fields[key]["aside"] = (
                    f"A small gesture by {lead} when you pause here. A silent response. No dialogue, new facts or secrets. 10 words."
                )
                if key in ("supply", "memory") and plan["entry"] == "act":
                    fields[key]["result"] = (
                        "Start with You. Do the action yourself and tell us what you notice. "
                        "Stay in your own perspective. No comment or disclosure from the other person. 20 words."
                    )
        # The private exchanges have already been performed. Let the
        # narrator set the scene around them without changing the lines.
        for field in step.get("exchange", {}):
            del fields[key][field]
    fields["trial" if preparation else first]["later"] = (
        "One quiet image of this place after the moment passes, for a reader coming back here. No repeated action or new developments. 12 words."
    )
    parts = {k: f"part_{i + 1}" for i, k in enumerate(board)}
    # Split the performance just after the two interchangeable scenes.
    # The second writer gets the actual earlier choices and responses.
    task = f"""{VOICE}
Bring this exact short story to life in second person, present tense. Make this read like a scene in a novel, with natural sentences, pronouns and articles even if that means a few more words. Write the actual joke, gesture, awkward pause or uncomfortable question. No summaries of conversations, moralizing, filler, lists or compass directions. Give the characters their own voices. Use dialogue in double quotes, with the speaker identified in the line. {"Translate signals through the body that produces them. No human speech." if signals(plan) else "Use contractions where natural. No role labels. Avoid saying how someone feels."}
Continuity is essential. We have {plan["design"]["resource"]}. Use it for the activity. It cannot change, acquire unexpected properties or be replaced. The setting is one continuous moment. Respect the timeline. Never invent departure dates, times or deadlines. Events that take only an instant must start and finish in the same scene. Show the result before we leave.
At the start {"keep the stranger's identity secret until the encounter" if anonymous(plan) else "honour the relationships in the brief"}. {voices} {lead} first appears in {parts["meeting"]}. Show the planned connection at that first encounter without giving anything away. Honour the specific request even if it is unusual. Save any physical intimacy or commitments for the player's possible final decision. The conversation at {parts["square"]} and the revelation at {parts["answer"]} are written separately. Set the scene for the conversation and save the actual news for that revelation. Never reveal it in optional dialogue. Nobody reacts to a decision the protagonist has yet to make. The present field tells you who can act or speak with you in each scene. When alone, nobody else acts, speaks or reacts, even if the rough outline mentions them. Asides can be skipped. {parts[fork[0]]} and {parts[fork[1]]} may occur in either order. {"Take just the one required item and use it later, nothing else." if plan["entry"] == "combine" else "Act where you are. Avoid passing props between people or places."}
Write this as a series of exchanges. The protagonist types the command or then. Every other line is your reply. An observation should invite the action that follows it. A command expresses an intentional action by YOU in ordinary English. The next reply MUST show that action happening and its immediate effect. The reader needs to understand why the next step matters. Use each subject noun in the room where it belongs. The setting is described separately. Spend your words on intentions and behaviour. Avoid scenic filler or unlikely metaphors. Never give scenery a human emotion or let a thing urge us to act. Quote actual dialogue rather than saying what people talk about. If someone tells a joke or a lie, put their exact words on the page. A response must actually answer the question the protagonist asks. Actions must follow from what the protagonist can see or hear. Each one needs a different, tangible effect. Choose actions people really would attempt for this purpose. No pointless danger, repeated fiddling with props or arbitrary exercises to fill time. In a social scene you can joke, explain, demonstrate, ask or offer something. Let other people take the initiative too. Reread each previous result. Never do the same thing twice, change how a prop works, introduce someone before they arrive or preempt the final decision. Avoid references to plots or symbolism. Leave the final decision open. The criteria appear after {parts[learn_criteria_after(plan)]} and the selection is resolved in {parts["trial"]}. Do NOT repeat those lines or any instructions. No new revelations in optional lines. Never point to, rank or choose an individual candidate. The engine displays the alternatives. Do not anticipate the protagonist’s actions in scene descriptions."""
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
                **(
                    opening_context(plan)
                    if chapter == "opening_scenes"
                    else context(plan)
                ),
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
            {parts[k]: fields[k] for k in keys if k != "answer"},
            temperature=0.76 + plan["freedom"] * 0.0015,
        )
        for key in keys:
            if "exchange" in board[key]:
                story[parts[key]].update(board[key]["exchange"])
        # Keep the dialogue slot in chronological order even though
        # we write the conversation separately, after both chapters.
        lines.update({k: {} if k == "answer" else story[parts[k]] for k in keys})
    for key, field in SLOTS.values():
        if field in lines[key]:
            board[key][field] = lines[key].pop(field)
    return lines


def orient(writer, plan, scene):
    """The player who opens an exported disk never saw the author's brief."""
    design = plan["design"]
    opening = copy(writer).write(
        "first_lines",
        {
            "who_you_are": plan["roles"]["you"],
            "your_situation": plan["you"],
            "occasion": plan["occasion"],
            "starting_facts": plan["public"],
            "how_the_world_works": design.get("law", plan["custom"]),
            "first_draft": scene["scene"],
            "observation_that_follows": scene["result"],
            **({} if anonymous(plan) else {"other_person": plan["lead"]}),
        },
        """Copyedit the first paragraph of this story. It must stand on its own. Preserve the actual situation and the exact occasion in the opening sentence. Make sure a reader can tell who they are, what they're here to do, who they are doing it with and why. Include the precise role or kind of being where it matters. Preserve what YOU are hiding or pretending but never let on what anyone else is hiding, knows or intends. Include any unusual rule in force here. No new information. Do not invent an obstacle, action, job, motivation, name or deadline. Do not predict a decision or ending. Keep the observation for later. Plain, specific English, second person present tense. No quotation marks."""
        + (
            " Show the exact extraordinary effect in how_the_world_works happening in this paragraph."
            if design.get("law")
            else ""
        ),
        {
            "opening": f"Make the exact role or relationship clear. Include the words '{plan['roles']['you']}' naturally in the first sentence. Begin with You. Keep the specific challenge from the occasion. Make the immediate problem clear. Three short sentences, under 44 words."
        },
        temperature=0.16,
        tokens=160,
    )
    scene["scene"] = opening["opening"]


def points_to_choice(text):
    """Do not let earlier prose choose an option on the player's behalf."""
    return bool(
        re.search(
            r"\b(?:pick|choos(?:e|ing)|select|point|indicate|prefer|slide|reach for|take|grab|lift|hand)(?:s|ed|ing)?(?: (?:out|at|to|toward|the|that)){0,3} "
            r"(?:leftmost|middle|rightmost|cent(?:er|re)|(?:left|right|first|second|third) (?:one|option|example))\b",
            text,
            re.I,
        )
    )


def normalized(text):
    """Treat both styles of quotation marks and punctuation as equivalent."""
    return " ".join(re.findall(r"\w+", text.casefold()))


def action_fragments(text):
    """Detect an action replayed verbatim in a later scene, ignoring punctuation."""
    words = re.findall(r"[a-z']+", text.lower())
    return {tuple(words[i : i + 6]) for i in range(len(words) - 5)}


def _action_issues(board, lines):
    """Catch an early selection, someone else acting for us, or a repeated beat."""
    fixes = {}
    repeats = {}
    earlier = {}
    written = {}
    premature = {}
    selection_seen = False
    for scene, record in lines.items():
        selection_seen |= scene == "trial"
        for field in ("scene", "observe", "first", "result", "aside", "after", "later"):
            if field not in record:
                continue
            text = record[field]
            move = board[scene].get(
                "then" if field == "result" and "then" in board[scene] else "command"
            )
            actor = move and field in ("result", "first")
            key = f"{scene}.{field}"
            words = normalized(text)
            # If a scene description already performs the next command,
            # repair the setup, preserving the actual payoff for the player.
            same_setup = False
            if actor and words:
                for setup in ("scene", "observe"):
                    if words == normalized(record.get(setup, "")):
                        same_setup = True
                        before = f"{scene}.{setup}"
                        premature[before] = text
                        fixes[before] = (record, setup, "")
            if len(words.split()) >= 4:
                if words in written and not same_setup:
                    repeats[key] = written[words]
                written[words] = text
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
                or (not selection_seen and points_to_choice(text))
            ):
                fixes[key] = (record, field, move if actor else "")
    return fixes, repeats, premature


def _repair_requests(board, fixes, repeats, premature):
    # Don't put a line to replace into the context three times. For
    # scenery, show just the place. Seeing the whole preceding action
    # here can make a trip back to the room replay it.
    requests = {}
    fields = {}
    for key, (record, field, move) in fixes.items():
        step = board[key.partition(".")[0]]
        requests[key] = {k: step[k] for k in ("place", "subject") if k in step}
        if field in {"after", "later"}:
            fields[key] = (
                "A quiet detail of this place after everyone leaves. No people, actions or new events. Ten words."
            )
            continue
        requests[key].update(
            scene={k: v for k, v in record.items() if k != field},
            suggested_action=move,
            replace=field,
        )
        if field == "aside":
            fields[key] = (
                "A quiet gesture of acknowledgement from the companion. No dialogue or new facts. 12 words."
            )
            continue
        if key in repeats:
            requests[key]["already_done"] = repeats[key]
        if key in premature:
            requests[key]["save_for_after_command"] = premature[key]
        fields[key] = (
            "Begin with You. Perform the next action with a new result. 18 words."
            if move
            else "A fresh detail or clue. No action by the protagonist. 14 words."
        )
    return requests, fields


def repair_actions(writer, plan, board, lines):
    """Ask the writer to change only the affected passages in one pass."""
    fixes, repeats, premature = _action_issues(board, lines)
    if not fixes:
        return

    kept = {
        normalized(text)
        for scene, record in lines.items()
        for field, text in record.items()
        if f"{scene}.{field}" not in fixes
    }

    requests, fields = _repair_requests(board, fixes, repeats, premature)
    attempts = 0

    def check(data):
        nonlocal attempts
        attempts += 1
        used = kept.copy()
        for k, edited in data.items():
            if k in premature and normalized(edited) == normalized(premature[k]):
                raise ValueError(f"{k} must set up the action without performing it.")
            words = normalized(edited)
            # A third phrasing can stand if the only issue is repetition.
            # Guard agency and puzzle integrity on every attempt.
            if attempts < 3 and len(words.split()) >= 4 and words in used:
                raise ValueError(
                    f"{k} copied an entire line. Describe a different consequence here."
                )
            used.add(words)
            if points_to_choice(edited) or (
                fixes[k][2] and not mentions(edited, "you")
            ):
                raise ValueError(
                    f"{k} needs the protagonist's own action and cannot select a position."
                )

    edits = writer.write(
        "repair_actions",
        {**context(plan), "exchanges": requests},
        """Rewrite just the affected lines. Where there is a suggested action, start with You. Make the protagonist perform a simple action, followed by its visible consequence. If already_done is given, that action has already happened. Show the next step and a new consequence. Keep any required item or tool in use. Without a suggested action describe only the situation or the clue, saving any action for the protagonist. For after or later, give a quiet detail from this place once the scene is over. Keep direct speech in character, on the same topic and in quotes. An aside is optional and cannot reveal any news. If a draft singles out a particular choice or position, remove the selection. Help us SEE the entire set of possibilities instead. The protagonist has not yet picked anything. Keep the surrounding facts intact and write in the same voice, with all characters in place. No instructions.""",
        fields,
        check=check,
        temperature=0.36,
    )
    for k, (record, field, _) in fixes.items():
        record[field] = edits[k]


def leave_open(writer, plan, lines):
    """Catch the player being made to choose in an earlier scene."""
    moves = {}
    locations = {}
    for label, (scene, _) in SLOTS.items():
        if plan["entry"] == "combine" and scene in ("supply", "gate"):
            continue
        text = lines[scene]
        key = "first" if label == "perform_one" else "result"
        moves[label] = text[key]
        locations[label] = (scene, key)
    check = writer.write(
        "agency",
        {
            "question_at_end": plan["question"],
            "whats_at_stake": plan["design"]["stakes"],
            "prior_actions": moves,
        },
        """Check each sentence of prior_actions independently. The reader plays the person called YOU. What have YOU actually done in that line? Do you literally perform the act reserved for the ending? If so, that one line must wait. Preparations, hesitation, trials, gathering facts, an intention, a ruse, and hearing someone else's news do NOT settle a decision. Judge only the protagonist's actions. Does this precise action prevent us from freely choosing later?""",
        {
            "pending": "What specific act is the protagonist contemplating? Six words.",
            "lines": {
                k: {
                    "reason": "Regarding this question, what have YOU done in this line? Eight words.",
                    "judgment": ("still open", "too soon"),
                }
                for k in moves
            },
        },
        temperature=0.1,
    )

    # Only intervene when an action shares actual terms with the
    # pending decision. An editor sometimes flags a related preparation.
    def terms(text):
        return set(re.findall(r"[a-z]{4,}", text.lower())) - {
            "they",
            "them",
            "with",
            "have",
            "will",
            "from",
            "your",
            "their",
            "this",
            "that",
            "into",
            "about",
            "what",
            "here",
            "there",
            "yourself",
        }

    reserved = terms(check["pending"])
    for key in FINALS:
        reserved.update(terms(plan[key]["command"]))
    early = [
        k
        for k, cue in check["lines"].items()
        if cue["judgment"] == "too soon" and reserved & terms(moves[k])
    ]
    if not early:
        return
    edited = writer.write(
        "defer",
        {
            "setting": plan["world"],
            "save_for_later": check["pending"],
            "before": {
                k: {
                    field: text
                    for field, text in lines[locations[k][0]].items()
                    if field in ("scene", "observe")
                }
                for k in early
            },
        },
        """Your protagonist needs time to think. Let them stall gracefully by doing something else. For each scene have them perform a different small, reversible physical gesture using the available objects or their body. Keep it silent. No dialogue, answers, revelations, selection or commitments. Any two steps in the same scene should build on each other. Keep the setting, people and physical limitations. Let the gesture be revealing or funny. Second person present tense.""",
        {
            k: "One different step that leaves the decision open. Start with You. Show us a small effect. 16 words."
            for k in early
        },
        temperature=0.43,
    )
    for k, text in edited.items():
        scene, field = locations[k]
        if mentions(text, "you") and not points_to_choice(text):
            lines[scene][field] = text


def transcript(plan, board, lines, trial):
    # This is what the player can actually experience, including the two
    # interchangeable scenes. Don't hand the ending writer unplayed plans.
    report = {}
    reason_at = learn_criteria_after(plan)
    for key in order(plan):
        beat = board[key]
        report[key] = {
            **{k: v for k, v in beat.items() if k not in ("beat", "exchange")},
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


def revise(writer, plan, board, lines, trial, ending):
    """A fresh read of the actual script. Only allow edits to prose."""
    targets = {
        f"{scene}.{key}": (record, key)
        for scene, record in (*lines.items(), *((k, ending[k]) for k in FINALS))
        for key in record
        if scene != "trial"
        # A separate pass with only starting knowledge grounds the opening.
        # A reader who knows the twist can mistake essential setup for a spoiler.
        and (scene, key) != ("arrival", "scene")
        and key not in {"command", "action", "title"}
        and not (
            two_voices(plan) and scene == "square" and key in {"observe", "result"}
        )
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
You can replace up to five whole lines of prose. Each must fix a DIFFERENT problem on a DIFFERENT line. Never strip quotation marks from a line of direct dialogue. Do not just tweak punctuation. Each edit must fit the exact same moment, people, action, props, setting and facts. Keep the subject nouns and speaker names. Nobody may pick out, rank or point to a particular option before the reader selects one. Distinguish the protagonist from the other characters. Only the protagonist performs their commands. Preserve the identities of the people affected, including whole groups. Nobody can speak outside their scene. No extra decisions, added tasks or new information in the opening. Use the existing tense and voice. Do not edit for its own sake. For an unused slot give keep and a dash. No formatting.""",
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
        # 720 reasoning tokens plus five short edits. Leave time to
        # retry a truncated draft and still render all the artwork.
        tokens=1280,
    )

    # Editors sometimes copy the next line of dialogue into the scene.
    existing = {
        normalized(text) for record in lines.values() for text in record.values()
    }
    changed = {}
    for patch in review.values():
        line, text, issue = patch["line"], patch["replacement"], patch["issue"]
        if (
            issue == "keep"
            or line not in targets
            or line in changed
            or normalized(text) in existing
            or points_to_choice(text)
        ):
            continue
        record, key = targets[line]
        if record[key].count('"') >= 2 and text.count('"') < 2:
            continue
        if line in {"answer.result", "square.observe", "square.result"}:
            speaker = plan[
                "friend"
                if line.startswith("square") and not two_voices(plan)
                else "lead"
            ]
            if not text.startswith(attribution(speaker, plan)):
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
            existing.add(normalized(text))
            changed[line] = issue
    writer.report(review={"edits": len(changed), "reasons": list(changed.values())})


def dramatize(writer, brief, story):
    plan = {"brief": brief, **story}
    writer.report(stage="Designing the clues", progress=15)
    rehearse(writer, plan)
    trial = plan_comparison(writer, context(plan), plan["question"])
    plan["task_timing"] = trial["timing"]
    plan["task_focus"] = trial["focus"]
    writer.report(task_timing=trial["timing"])
    writer.report(stage="Staging the encounters", progress=19)
    props, board = outline(writer, plan, trial)
    before = prerequisite(plan, "answer")[0]
    plan["reveal"] = (
        before if company(plan, before, board[before]) == plan["lead"] else "meeting"
    )
    writer.report(stage="Writing conversations", progress=30)
    lines = script(writer, plan, board, trial)
    orient(writer, plan, lines["arrival"])
    lines["trial"]["scene"] = introduce(
        writer, plan, board["trial"]["place"], trial, lines["trial"]["scene"]
    )
    repair_actions(writer, plan, board, lines)
    exchange(writer, plan, board, lines, props)
    writer.report(stage="Writing three endings", progress=43)
    played = transcript(plan, board, lines, trial)
    ending = settle(writer, plan, played)
    writer.report(stage="Reading the story back", progress=50)
    revise(writer, plan, board, lines, trial, ending)
    leave_open(writer, plan, lines)
    # Infer encounter phrases only after the editor has settled the actions
    # and dialogue the player will actually see.
    approve(writer, plan, board, lines)
    confidence = confide(writer, plan, lines, props)
    ground_topics(
        writer,
        lines,
        trial,
        props,
        confidence,
        (plan["lead"], plan["friend"]),
    )
    for key in FINALS:
        finish_choice(ending[key], plan)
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
