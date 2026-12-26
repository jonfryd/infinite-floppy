"""Keep a conversation's speaker, subject and answer together."""

from copy import copy
from random import Random
import re

from .editing import attribution, line as quote, respond
from .freedom import two_voices
from .naming import mentions, plain


VOICE = """Write for the ear. Short, ordinary sentences, with room for a surprising detail. Match this story's period, tone and sense of humour. People can hesitate, tease, dodge a question or change the subject. They speak to each other, not to an audience. Try saying it aloud. Use contractions. Cut explanations after the action, especially trailing clauses beginning with an -ing word. Let a gesture or a few words carry the emotion. No speeches about connection or closure. Word counts are ceilings. Stop early."""


def reply(plan, response, person=None):
    """Make it clear whose secret this is, even after returning to the room."""
    speaker = person or plan["lead"]
    spoken = re.findall(r'"([^"]+)"', response)
    if spoken:
        words = " ".join(spoken)
    elif re.match(re.escape(speaker) + r"\b", response, re.I):
        # A physical description of a signal may already name its source.
        return response
    else:
        words = response.strip("'")
    return attribution(speaker, plan) + quote(words)


def interlude(writer, plan, subject, sequence):
    """Write the two playable conversations without knowledge of the secret.

    The same two people will talk about the central dilemma later. Giving
    these exchanges a subject of their own keeps that decision open.
    """
    lead = plan["lead"]
    design = plan["design"]
    turns = {
        "intent": "What do you do in this line? A short imperative a reader could type, such as tease, bluff, joke, suggest, challenge or interrupt. One to three words.",
        "you": "Your exact words. Make the move you just named. Ten words.",
        "reply": f"How {lead} answers. Respond to what was just said. Twelve words.",
    }
    scenes = {
        key: {
            "opening": f"A remark by {lead} that invites a response. Ten words.",
            "move": turns,
            **({"follow_up": turns} if key == "stage" else {}),
        }
        for key in sequence
        if key in ("gate", "stage")
    }
    labels = dict(zip(scenes, ("early", "later"), strict=True))
    dialogue = copy(writer).write(
        "interlude",
        {
            "setting": plan["world"],
            "tone": plan["direction"],
            "relationship": design["parties"],
            "local_rules": design.get("law", plan["custom"]),
            "subject": subject,
        },
        f"""{VOICE}
Two moments in a conversation with {lead}. Stay in this setting. They bring up the subject. Make them curious about each other. Give them a difference of opinion about a specific, striking detail of the subject. Have a little fun with it where appropriate. In the later exchange, return to that detail in a surprising way. Give the reader an actual reason to take each action. Each intent is a different social move. No generic 'say', 'talk', 'ask', 'tell', 'reply' or quoted dialogue as commands. The opening and replies are {lead}'s own words. Write just the words. Translate signals if necessary. No speaker labels or stage directions. No promises, decisions, revelations, guessing a secret, personal histories, rankings or selecting objects.""",
        {labels[k]: v for k, v in scenes.items()},
        temperature=0.76,
        tokens=480,
    )
    result = {}
    for key, label in labels.items():
        scene = dialogue[label]
        row = {"observe": reply(plan, scene["opening"])}
        for part, command, field in (
            ("move", "command", "first" if key == "stage" else "result"),
            ("follow_up", "then", "result"),
        ):
            if part in scene:
                turn = scene[part]
                row[command] = turn["intent"]
                row[field] = (
                    respond(plan, turn["you"]) + " " + reply(plan, turn["reply"])
                )
        result[key] = row
    return result


def exchange(writer, plan, board, lines, props):
    """Play both sides in order, then assign ASK topics from the spoken text."""
    meeting, conversation, news = (lines[k] for k in ("meeting", "square", "answer"))
    lead = plan["lead"]
    pair = two_voices(plan)
    speaker = lead if pair else plan["friend"]
    truth = plan["design"]["truth"]
    requested = plan.get("revelations", [])
    voice = f"""{VOICE}
Write only the other person's exact words in the first person. No narration, speaker tags, stage directions or quotation marks. If communication is nonverbal, translate the signals. Do not speak for the protagonist. Match the intensity of these words to how well these people know each other."""
    question = f"""First {speaker} remarks on something THEY did or noticed. Keep possessions with their owners. Make us curious enough to ask about it. Then {speaker} answers the question about that exact thing in their own voice. Both lines must follow the situation in the first exchange. Copy the topic exactly from the preceding words, before the answer. Use a short concrete noun phrase. No names, articles, pronouns or punctuation."""
    disclosure = f"""Now {lead} explains. Say what happened, to whom and why it matters right now. Give priority to the request and facts. A reader who has not seen the request must learn the facts from you. Give the news plainly in your FIRST sentence. Do not assume the reader admitted, promised or decided anything, or that they already know what happened. No new deadlines, demands or explanations of the plot or anyone's psychology."""
    topics = {
        "remark": f"{speaker}'s opening remark. Give a sign of what is on their mind. Up to 16 words.",
        "ask": "Noun phrase from remark, one to three words.",
    }
    news_field = {
        "explanation": f"{lead} gives the news in literal terms. What exactly happened to you? If there is no secret, be frank about a small wish. Up to 30 words.",
    }
    if pair:
        # Keep the actual news out of the first exchange. An instruction
        # to hold something back often prompted the author to say it twice.
        chronology = list(board)
        dialogue = copy(writer).write(
            "conversation",
            {
                "speaker": lead,
                "what_you_just_did": conversation["scene"],
                "setting": plan.get("world", ""),
                "tone": plan.get("direction", ""),
                "actions_so_far": [
                    lines[k]["result"]
                    for k in chronology[: chronology.index("square")]
                    if "result" in lines[k]
                ],
            },
            f"""{voice}
{question}
These two are sharing a moment. Recall what YOU, {lead}, just did. Bring up one concrete detail of YOUR OWN action in the first person. Imagine being asked 'What about it?' by the protagonist. Give a personal reason in your reply. Keep the same subject and perspective in both lines. Never switch who did what. Stay playful if appropriate. Make sense on first reading. No literary language, philosophy, hypothetical events, news or guesses about the future.""",
            {
                "ask": "Copy a noun from your action, or from the events above. One or two words.",
                "remark": f"Speaking as {lead}, bring up this topic by name. Start with I or My. Give us half the story. Ten words.",
                "reply": "What about it? Finish the thought in your own words. Be specific. 14 words.",
            },
            temperature=0.66,
            tokens=192,
        )
        dialogue.update(
            writer.write(
                "revelation",
                {
                    "speaker": lead,
                    "setting": plan.get("world", ""),
                    "tone": plan.get("direction", ""),
                    "relationship_now": plan["design"].get("parties", ""),
                    "your_role": plan.get("leadRole", ""),
                    "draft_news": truth,
                    "requested_revelations": requested,
                    "just_said": [dialogue["remark"], dialogue["reply"]],
                },
                f"{voice}\n{disclosure} Keep only the actual events from the draft. Prefer the requested facts. Respect the current relationship. Discard any exaggerated feelings or declarations that the author didn't ask for. No speeches. Speak ONLY about yourself, in the first person. You know nothing about the other's secrets or intentions. Don't recap.",
                news_field,
                temperature=0.52,
                tokens=160,
            )
        )
    else:
        # A separate witness must give a clue that can be used to ask
        # the lead a specific question. Write those two replies together.
        dialogue = writer.write(
            "conversation",
            {
                "first_speaker": speaker,
                "first_exchange": conversation["scene"],
                "first_meeting_with_second_speaker": {
                    k: meeting[k] for k in ("scene", "observe", "result")
                },
                "request": plan["brief"],
                "second_speaker": lead,
                "connection": plan["design"].get("connection", ""),
                "facts_the_reader_must_learn": truth,
                "requested_revelations": requested,
                "witness": plan["design"].get("witness", ""),
                "witness_role": plan.get("roles", {}).get("friend", ""),
                "second_role": plan.get("roles", {}).get("lead", ""),
                "chronology": list(board),
            },
            f"""{voice}
{question}
Later we will ask {lead} for an explanation of what {speaker} told us. Both speakers must mention the clue in their reply. The subject should be a cause, a person or a consequence. Give the requested witness information priority. {speaker}'s opening remark and answer must both be about the very same incident in witness. Never reveal the second speaker's news in this exchange.
{disclosure}""",
            {
                **topics,
                "reply": "Tell us exactly what the witness knows, in their own voice. Explain the cause. Up to 24 words.",
                **news_field,
                "news": "What natural subject would you ask the second speaker about to get this explanation? One noun or short noun phrase ALREADY mentioned in the first speaker's reply. Copy the words exactly from reply. Include necessary modifiers. No pronouns or verbs.",
            },
            temperature=0.54,
        )
    conversation["observe"] = reply(plan, dialogue["remark"], speaker)
    conversation["result"] = reply(plan, dialogue["reply"], speaker)
    news["result"] = reply(plan, dialogue["explanation"])
    if pair:
        props.pop("news", None)
        board["answer"].pop("topic", None)
    for key, scene in (("ask", "square"), ("news", "answer")):
        if key not in dialogue:
            continue
        # Reserve even a missing topic for ground_topics to repair.
        phrase = plain(dialogue[key]).lower()
        board[scene]["topic"] = props[key] = (
            phrase if phrase and phrase[0].isalpha() and len(phrase) <= 34 else ""
        )


def confide(writer, plan, lines, props):
    # A confidant can only respond to what the player knows on arrival.
    encounter = lines["meeting"]
    lead = plan["lead"]
    suggestion = Random(f"confidence:{writer.seed}").choice(
        (
            "An early memory of something right here.",
            "A small mishap you've never told anyone about.",
            "Something a little embarrassing you have in common.",
            "A reason to laugh at yourself.",
            "What you were secretly looking forward to.",
            "Something here you have a soft spot for.",
            "A funny mistake you once made about something you see here.",
            "A small admission about something you just did or almost did.",
        )
    )
    aside = writer.write(
        "personal",
        {
            "opening": lines["arrival"]["scene"],
            "first_encounter": {
                k: encounter[k] for k in ("scene", "observe", "result")
            },
            "other_person": lead,
        },
        """Write an optional exchange for just after the first encounter. Imagine the protagonist alone with the other person. Pick one thing we can see, hear or sense right here. Share a small, specific thought about it. """
        + suggestion
        + """ Make this a quick aside we would only ever hear in THIS story. Humour is welcome where it fits. The other person answers that thought in their own voice with something equally concrete. Speak to each other. Use contractions. Translate signals into dialogue for us. Respect the limits of this character and world. Avoid nervous habits, decisions, revelations, new people, philosophical reflections, metaphors, praise or simply agreeing. Dialogue only, no quotes or narration.""",
        {
            "topic": "Something distinctive just encountered. Concrete noun phrase. One or two words. No verbs, names, articles, pronouns or punctuation.",
            "confidence": "The protagonist speaks to their companion about that topic. First person, a telling detail in 14 words.",
            "reply": "Their companion's immediate response in their words. 12 words.",
        },
        temperature=0.76,
        tokens=196,
    )
    props["secret"] = plain(aside["topic"]).lower()
    encounter["confidence"] = (
        respond(plan, aside["confidence"]) + " " + reply(plan, aside["reply"])
    )
    return aside["confidence"]


def ground_topics(writer, lines, trial, props, confidence, cast=()):
    """Resolve topics against the final script. Never use an unseen answer."""
    ally = lines["square"]
    ignore = set(
        "i a an the me he my she her him his who we you your their our this it these that they them those us yours mine".split()
    )
    ignore.update(name.lower() for name in cast)
    source = {
        # A nearby feature mentioned in the room description might have
        # nothing to do with the speaker's words or the answer to ASK.
        "ask": ally["observe"],
        "news": ally["result"],
        # A TELL topic must come from the player, not the listener's reply.
        "secret": confidence,
    }
    used = {trial["memory"]}
    for key, heard in source.items():
        if key not in props:
            continue

        def candidate(raw):
            # A speaker's "my" turns into the player's "my" in an ASK
            # command. Keep the noun from the spoken line instead.
            word = plain(raw).lower()
            head, _, noun = word.partition(" ")
            if head in {"this", "that", "these", "those", "my", "our", "your"}:
                word = noun
            return word

        def available(word):
            words = word.split()
            return (
                word
                and word[0].isalpha()
                and len(word) <= 34
                and len(words) <= 3
                and all(part.partition("'")[0] not in ignore for part in words)
                and word not in used
                and mentions(heard, word)
            )

        props[key] = candidate(props[key])
        if not available(props[key]):
            # Only re-read the line in question. Rewriting the whole
            # outline can't resolve two people mentioning the same thing.
            choices = writer.write(
                "topic",
                {
                    "encounter": heard,
                    "reserved": sorted(used),
                    **({"reply": ally["result"]} if key == "ask" else {}),
                    **(
                        {"reply": lines["answer"]["result"]}
                        if key == "news" and "answer" in lines
                        else {}
                    ),
                },
                "Which exact noun phrase from the encounter is the natural topic here? What could we ask about to get the reply? What did we notice about their behaviour? Avoid background scenery and reserved topics. Copy the noun itself, with any necessary adjective. No names, articles or punctuation. Use ONLY words from the encounter. Give three possibilities in order of preference.",
                {
                    k: "Exact phrase from encounter. One to three words."
                    for k in ("topic", "alternative", "detail")
                },
                temperature=0.15,
            )
            # An elliptical reply may have no unused noun at all. The
            # conversation itself is still fair to ask about. These
            # references don't reveal a fact we haven't heard yet.
            inferred = (candidate(value) for value in choices.values())
            fallback = (
                ("my story", "myself", "my past", "my experience")
                if key == "secret"
                else ("what happened", "what you said", "your story", "that")
            )
            props[key] = next(
                (word for word in inferred if available(word)),
                next(word for word in fallback if word not in used),
            )
        used.add(props[key])
