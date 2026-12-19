"""Check the props, gestures and identity of a visitor before handing off to the artist."""

import re

from .editing import says
from .outline import surprise_visitor
from .naming import both_requested, identity, people


def stage_business(writer, disk):
    a, o, x, y = (disk[k] for k in ("plan", "props", "one", "two"))
    places = o["places"]
    friend, lead, item, keeper, token = (
        a["friend"],
        a["lead"],
        o["item"],
        o["keeper"],
        o["token"],
    )
    physical = a["entry"] in ("build", "repair")
    intended = {
        "repair": f"use the {item} on the {keeper}",
        "build": f"attach the {item} to the {keeper}",
        "give": f"give the {item} to {keeper}",
        "show": f"show the {item} to {keeper} without giving it away",
    }[a["entry"]]
    result = writer.write(
        "blocking",
        {
            "setting": a["world"],
            "arrival": x["opening"],
            "friend": a["friendRole"],
            "meeting": y["entrance"],
            "old_friend_line": x["ally"],
            "arrival_at_meeting": y["entrance"],
            "obstacle": x["gate"],
            "find": x["find"],
            "pick_up": x["take"],
            "tool": x["item"],
            "explanation": x["request"],
            "use": x["opened"],
            "after": x["after"],
        },
        f"""You're the continuity editor. Some draft actions happen before they're possible. Rewrite only these little details, keeping any you like if they meet the requirements exactly. Strictly consistent with time and place. Each field takes place on a separate visit. No event happens until WE say. Second person present, plain spare English. In dialogue just give that person's own words in the first person, no quotes or labels. No new objects. Never explain how people feel.
At {places["square"]} you can visit {friend} any time. You find the portable {item} in {places["supply"]}. Only at {places["gate"]} can you {intended}. A completely different object, the {token}, comes into play much later when you've finally met {lead} in {places["meeting"]}. Never confuse the two objects.""",
        {
            "ally": f"Include the name {friend} AND the exact relationship or role. A small ongoing action that doesn't give anything away about the story. Under 16 words.",
            "find": f"Describe the {item} in a specific spot here, within reach. Include the exact name. No actions by the reader. 12 words.",
            "take": f"You pick up the {item} from that spot. Touch or sound. 11 words.",
            "item": f"Close examination of the {item} by itself. A sensory detail making the use clear. You haven't used it yet. 12 words.",
            **(
                {
                    "request": f"Just examining the obstacle. Why would you want to {intended}? It's not done yet! Suggest the solution. Use the words 'You could {intended}'. 20 words."
                }
                if physical
                else {}
            ),
            "opened": f"Only now do you {intended}. Describe what happens physically, bringing that action to life. No change of location. Under 23 words.",
            "after": f"On a later visit to {places['gate']}, the {keeper} no longer blocks your way. What you see, no new action. 13 words.",
            "later": f"When the {token} has gone, an ongoing gesture or habit of {lead} alone at {places['meeting']}. Name {lead}. No object in their hands. 12 words.",
        },
        temperature=0.56,
    )

    def mentions(key, *names):
        return all(
            re.search(r"\b" + re.escape(w) + r"\b", result[key], re.I) for w in names
        )

    if mentions("ally", friend):
        x["ally"] = result["ally"]
    if mentions("find", item):
        for k in ("find", "take", "item"):
            x[k] = result[k]
    if (
        physical
        and mentions("request", item, keeper)
        and "could" in result["request"].lower()
    ):
        x["request"] = result["request"]
    if mentions("opened", item, keeper):
        x["opened"] = result["opened"]
    x["after"] = result["after"]
    if mentions("later", lead) and not mentions("later", token):
        y["later"] = result["later"]
    if re.search(
        r"\b(?:He|She|They) (?:asks?|wants?|says?|tells?|insists?)\b", y["carry"], re.I
    ):
        y["carry"] = says(
            lead, f"Could you show the {token} to {friend}? They might know something."
        )
    if a["device"] == "photo booth" and re.search(
        r"\b(?:back|open|aside|reveals?|revealing)\b", disk["three"]["first"], re.I
    ):
        disk["three"]["first"] = (
            "The rings rattle along the rail. The last sliver of glare disappears."
        )


def visitor(writer, disk):
    a, o, x = (disk[k] for k in ("plan", "props", "one"))
    if not surprise_visitor(a):
        return
    lead, ally, item, keeper = a["lead"], a["friend"], o["item"], o["keeper"]
    brief = a["brief"].lower()
    word = "airport" if "airport" in brief else ""
    screen = "doorbell camera" if "doorbell camera" in brief else ""
    year = re.search(r"\b(?:19|20)[0-9]{2}\b", brief)
    season = (
        "Christmas Eve"
        if "christmas eve" in brief
        else "Christmas"
        if "christmas" in brief
        else ""
    )
    when = " ".join(w for w in (season, year.group() if year else "") if w)
    required = [w for w in (word, screen, when) if w]
    if "home alone" in brief:
        required.append("alone")
    context = {
        "location": a["world"],
        "starting_situation": a["occasion"],
        "witness": x["ally"],
        "visitor": "identity unknown, outside the house",
        "where_you_are": o["places"]["arrival"],
        "must_include": required,
    }
    incident = "An airport mix-up leaves you home alone." if word else a["occasion"]
    if a["focus"] == "investigation":
        incident += " You're home alone. You think someone is trying to get in."
    incident += (
        " The doorbell camera shows someone sneaking up the driveway." if screen else ""
    )
    takes = writer.write(
        "arrival",
        context,
        f"""It's {when or "the very beginning"}. {incident} Who is out there? Keep it a mystery. Nobody knows the visitor's identity! Begin this domestic drama on a wry human detail. A moment the reader will want to see through. The protagonist is alone, indoors. It's the first half minute and you have not seen anyone's face. The visitor is still some distance away. Don't give a name, relationship or gender to the visitor. No direct quotes. Nothing built yet, no door has opened, no reference to a {item}, {keeper} or an alarm. No commentary or clichés. Concise, spare, present tense. No new locations. Give us cause and effect. Speak of the reader as you.""",
        {
            "arrival": f"How did you end up on your own? Someone approaches. A small visual surprise. Include these EXACT words or phrases: {', '.join(required)}. 35 words. Name country if known, occasion and year. Second person present.",
            "talk": f"{ally} to you. A funny or alarming thing they saw outside. Actual spoken words only. No idea who's there. No advice. 14 words.",
        },
        temperature=0.68,
    )

    def spoiled(line):
        return re.search(
            r"\b(?:"
            + re.escape(lead)
            + r"|brother|sister|sibling|cousin|friend|son|daughter|mother|father)\b",
            line,
            re.I,
        )

    before = takes["arrival"]
    if (
        when
        and when.lower() not in before.lower()
        and season
        and season.lower() not in before.lower()
    ):
        if year and year.group() in before:
            before = before.replace(year.group(), when, 1)
        else:
            before = when + ". " + before
    if all(w.lower() in before.lower() for w in required) and not spoiled(before):
        x["opening"] = before
    elif word and screen and when:
        # Keep the actual premise if an edit has jumped past the inciting incident.
        x["opening"] = (
            f"{when}. A mix-up at the airport has left you home alone. On the doorbell camera you see a figure approaching."
        )
    elif a["focus"] == "investigation":
        x["opening"] = (
            f"{when}. " if when else ""
        ) + "You're home alone. Someone outside is trying the door."
    x["talk"] = says(
        ally,
        takes["talk"]
        if not spoiled(takes["talk"])
        else "Did you see who was outside? I couldn't make out a face.",
    )
    # A name can also escape via the inventory or an examination.
    for key in (
        "gate",
        "after",
        "ally",
        "request",
        "opened",
        "ask",
        "talk",
        "letter",
        "find",
        "item",
        "take",
    ):
        x[key] = re.sub(
            r"\b" + re.escape(lead) + r"\b", "the visitor", x[key], flags=re.I
        )


def introduce(writer, plan, actor, line):
    """Keep both peoples in the narration even when players cannot see the art."""
    if not both_requested(plan["brief"]):
        return line
    role = plan["you" if actor == "you" else actor + "Role"]
    kind = identity(role)
    if not kind or kind in people(line):
        return line
    name = "you" if actor == "you" else plan[actor]

    def check(result):
        text = result["line"]
        if kind not in people(text) or not re.search(
            r"\b" + re.escape(name) + r"\b", text, re.I
        ):
            raise ValueError(f"Keep the name {name} and use the explicit word {kind}.")

    return writer.write(
        "introduce_" + actor,
        {"person": name, "original": line},
        f"Copy the original narration making one tiny change. Identify {name} as an {kind} by working the word {kind} naturally into a phrase. Preserve all events, roles, names, times and places. Don't add a new sentence, extra characters, dialogue, labels or explanations.",
        {
            "line": f"The same scene with {name} identified as an {kind}. Keep second person."
        },
        temperature=0.25,
        check=check,
    )["line"]
