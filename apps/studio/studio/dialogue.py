"""Keep a conversation's speaker, subject and answer together."""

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


def exchange(writer, plan, board, lines, props):
    """Play both sides in order, then assign ASK topics from the spoken text."""
    meeting, conversation, news = (lines[k] for k in ("meeting", "square", "answer"))
    lead = plan["lead"]
    pair = two_voices(plan)
    speaker = lead if pair else plan["friend"]
    # Let two people have a conversation. A second question about an
    # arbitrary nearby object makes a poor reason to reveal a secret.
    # After asking once, the reader can give their companion the floor.
    if pair:
        link = (
            "This same person is about to open up to us. Refer to a specific event from the actions_so_far, only something that actually happened. "
            "Let us enjoy the moment. Speak in character. End with a personal aside that makes them want to say more. "
            "The player can then choose to listen. Only THEN do you give your explanation. No part of the news itself before then, even if it slipped into the draft."
        )
        chronology = list(board)
        background = {
            "actions_so_far": [
                lines[k]["result"]
                for k in chronology[: chronology.index("square")]
                if "result" in lines[k]
            ]
        }
        follow_up = {}
    else:
        link = (
            f"Later we will ask {lead} for an explanation of what {speaker} told us. Both speakers must mention the clue in their reply. The subject should be a cause, a person or a consequence. Keep this about the central problem."
            f" Give the requested witness information priority. {speaker}'s opening remark and answer must both be about the very same incident in witness. Say what happened plainly. {lead} must speak in the first person about their own part in the events."
        )
        background = {
            "witness": plan["design"].get("witness", ""),
            "witness_role": plan.get("roles", {}).get("friend", ""),
            "second_role": plan.get("roles", {}).get("lead", ""),
        }
        follow_up = {
            "news": "What natural subject would you ask the second speaker about to get this explanation? One noun or short noun phrase ALREADY mentioned in the first speaker's reply. Copy the words exactly from reply. Include necessary modifiers. No pronouns or verbs."
        }
    dialogue = writer.write(
        "conversation",
        {
            "request": plan["brief"],
            "first_speaker": speaker,
            "first_exchange": conversation["scene"],
            **background,
            "second_speaker": lead,
            "first_meeting_with_second_speaker": {
                k: meeting[k] for k in ("scene", "observe", "result")
            },
            "connection": plan["design"].get("connection", ""),
            "facts_the_reader_must_learn": plan["design"]["truth"],
            "requested_revelations": plan.get("revelations", []),
            "chronology": list(board),
        },
        f"""{VOICE}
Rehearse a conversation in this story. For each question, the protagonist asks about a concrete noun heard or seen just before asking. Write only the OTHER person's exact words in the first person. No narration, speaker tags, stage directions or quotation marks. Speak naturally in short sentences with contractions. If communication is nonverbal, translate the signals. Do not speak for the protagonist.
Keep the intensity and intimacy in proportion to how well these people know each other. The revelation is theirs to give. The reader has not made the final choice. Do not assume they admitted, promised or decided anything, or that they already know what happened.
First {speaker} gives an opening remark in their own voice about something THEY did or noticed. Keep possessions with their owners. Make us curious enough to ask a question. Give a clear answer from {speaker} about that very detail. It must follow the situation in the first exchange. {link}
Then {lead} explains. Your first sentence MUST explicitly state the requested news itself. Say what happened, to whom and why. A reader who has not seen the request must learn the facts from you. Give priority to the request and facts over the topic. Then explain why now. Respect the request. Never reveal that news in the first exchange. No new facts, deadlines or demands. No vague references to what people feel. Use the language a person in their shoes would use when talking to someone they know, not an explanation of the plot or their psychology.
Copy each topic exactly from the preceding words, before the answer. Use short noun phrases. No names, articles or punctuation. No topics about the background or terms like question, truth or detail.""",
        {
            "remark": f"{speaker}'s opening remark. Give a sign of what is on their mind. Up to 16 words.",
            "ask": "Noun phrase from remark, one to three words.",
            "reply": f"{speaker} answers the question about that exact thing. "
            + (
                "About the moment we're sharing, in the present. Stop just short of telling them your news. Avoid generic requests to talk. "
                if pair
                else "Tell us exactly what the witness knows, in their own voice. Explain the cause. "
            )
            + "Up to 24 words.",
            "explanation": f"{lead} gives the news in literal terms for the first time. What exactly happened to you? What does it change for you now? If there is no secret, be frank about a small personal wish. Up to 32 words.",
            **follow_up,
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
