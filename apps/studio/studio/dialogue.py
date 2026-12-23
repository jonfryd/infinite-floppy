"""Keep a conversation's speaker, subject and answer together."""

import re

from .editing import attribution, line as quote
from .freedom import two_voices
from .journey import prerequisite
from .naming import mentions, plain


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
    speaker = lead if two_voices(plan) else plan["friend"]
    follows = prerequisite(plan, "answer") == ("square",)
    link = (
        "The second question comes next. In the first reply let a personal detail slip that naturally prompts us to ask the second question."
        if follows
        else "The second question comes after we meet the lead. It must concern a specific detail we noticed during the first meeting with them."
    )
    dialogue = writer.write(
        "conversation",
        {
            "request": plan["brief"],
            "first_speaker": speaker,
            "first_exchange": conversation,
            "second_speaker": lead,
            "first_meeting_with_second_speaker": {
                k: meeting[k] for k in ("scene", "observe", "result")
            },
            "second_reply": news["result"],
            "chronology": list(board),
            "topic_to_avoid": props["secret"],
        },
        f"""Rehearse two questions in this story. For each, the protagonist asks about a concrete noun heard or seen just before asking. Write only the OTHER person's exact words in the first person. No narration, speaker tags, stage directions or quotation marks. Speak naturally in short sentences with contractions. If communication is nonverbal, translate the signals. Do not speak for the protagonist.
First {speaker} gives an opening remark that makes us curious enough to ask a question. Give a clear answer from {speaker} about that very detail. It must follow the situation in the first exchange. {link}
Then we ask {lead} for an explanation. Answer directly. Why does that detail matter? Reveal the specific truth in second_reply and explain why it took until now to share it. Respect the request. Never reveal that news in the first exchange. No new facts, deadlines or demands. No vague references to what people feel.
Copy each topic exactly from the preceding words, before the answer. Use two different short noun phrases. No names, articles or punctuation. No topics about the background or terms like question, truth or detail.""",
        {
            "remark": f"{speaker}'s opening remark. Make the detail concrete. Up to 16 words.",
            "ask": "Noun phrase from remark, one to three words.",
            "reply": f"{speaker} answers the question about that exact thing. Up to 24 words.",
            "news": "Different noun phrase from "
            + ("reply." if follows else "the first meeting.")
            + " One to three words.",
            "explanation": f"{lead} explains why, in their own voice. Up to 32 words.",
        },
        temperature=0.54,
    )
    conversation["observe"] = reply(plan, dialogue["remark"], speaker)
    conversation["result"] = reply(plan, dialogue["reply"], speaker)
    news["result"] = reply(plan, dialogue["explanation"])
    for key, scene in (("ask", "square"), ("news", "answer")):
        phrase = plain(dialogue[key]).lower()
        if phrase and phrase[0].isalpha() and len(phrase) <= 34:
            board[scene]["topic"] = props[key] = phrase


def ground_topics(writer, lines, trial, props, cast=(), *, follows=False):
    """Resolve topics against the final script. Never use an unseen answer."""
    meet, ally = lines["meeting"], lines["square"]
    ignore = set(
        "i a an the me he my she her him his who we you your their our this it these that they them those us yours mine".split()
    )
    ignore.update(name.lower() for name in cast)
    source = {
        "ask": ally["scene"] + " " + ally["observe"],
        "news": ally["result"]
        if follows
        else " ".join(meet[k] for k in ("scene", "observe", "result")),
        "secret": meet["confidence"],
    }
    used = {trial["memory"]}
    for key, heard in source.items():

        def available(word):
            return (
                word
                and word[0].isalpha()
                and len(word) <= 34
                and word not in ignore
                and word not in used
                and mentions(heard, word)
            )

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
            inferred = (plain(value).lower() for value in choices.values())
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
