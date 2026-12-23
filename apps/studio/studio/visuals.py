"""Stage distinct set pieces. Never put a required clue only in the art."""

from copy import copy
import re

from .stories import ROOMS, FINALS
from .outline import VISUAL
from .freedom import two_voices, without_reserve
from .perspective import silhouette, trail

# These locations show one specific cast member. Reuse the character
# sheet directly, including for ranking and alt text.
PORTRAITS = {"meeting": "lead", "square": "friend"}


def is_portrait(plan, scene):
    # The second conversation may be with the same person. Give that
    # exchange its own location shot, not a second version of their face.
    return scene in PORTRAITS and (scene != "square" or not two_voices(plan))


def draw_body(writer, profile):
    artist = copy(writer)
    artist.viewpoint = {}
    words = re.findall(r"\b[a-z]{3,24}\b", profile["form"].lower())
    return artist.write(
        "character_design",
        {"subject": profile["form"], "environment": profile["habitat"]},
        """You are an illustrator. Translate a one-line description into an unambiguous visual prompt.
1. Which word in the subject normally names a manufactured object? Even if used as part of a creature's name or shape, select that word. For instance select umbrella for an umbrella creature. Otherwise select none. Never select an animal, color, material, body part or weather term.
2. Now classify the subject itself. Describe its literal appearance, colors and markings. Omit comparisons, technical words and negatives. For a real animal or machine keep its own name.
3. For the background, imagine a tiny close-up of what's directly around this subject. Show just the immediate physical medium and textures, never the whole landscape.""",
        {
            "comparison": tuple(dict.fromkeys([*words, "none"])),
            "nature": ("real organism", "imaginary organism", "machine", "immaterial"),
            "reference": "Name one real living creature with this silhouette. Whole animal, no organs or body parts. One or two words.",
            "anatomy": "The subject's actual name or shape, surface, color and markings. No comparisons or negatives. Eight words.",
            "medium": "Visible surrounding matter. Include the medium, with its color, movement, texture. Five concrete words.",
        },
        temperature=0.0,
    )


def paint_list(writer, disk):
    a, o = disk["plan"], disk["props"]
    p = o["places"]
    context = {
        k: a[k]
        for k in (
            "portraits",
            "venue",
            "world",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "you",
            "device",
        )
    }
    if two_voices(a):
        context = without_reserve(context)
    context["first_impression"] = disk["one"]["opening"]
    if "design" in a:
        context["motif"] = a["design"]["motif"]
    organic = silhouette(a) or trail(a)
    medium = (
        "Give each location a vivid physical detail belonging to the setting. Keep the environment physically consistent, seen at the protagonist's scale from inside the medium. No props, characters, actions, clues, messages, directions or metaphors. One enduring feature per location. Let the player notice a fresh detail on closer inspection. Use concrete sensory language, vary the type of feature and sense used from scene to scene."
        if organic
        else """Give each of the nine locations in this small walkable world a sense of place. One memorable, HUMAN detail of permanent scenery to examine in each place. Give only static surroundings. No player actions, clues, messages, effects, puzzles, claims about the plot or other people. People and story props are described elsewhere. Don't mention anyone by name or introduce objects the player would want to pick up. Be specific. For instance, for 'railing' the room sentence might be 'The railing is worn smooth at one end.' and closer inspection 'Only the underside still has flecks of paint.' Invent your own. No new locations or directions. No metaphor, no general statements about the air or about memories."""
    )
    if organic:
        # Passing the entire opener for each location can cause a second
        # model to quote it almost verbatim. Give only the reserved nouns.
        medium += (
            " Write about background features only. Avoid the following foreground subjects, which have their own descriptions: "
            + ", ".join(
                o[k]
                for k in (
                    "item",
                    "keeper",
                    "souvenir",
                    "instrument",
                    "signal",
                    "proof",
                    "test",
                    "decision",
                )
                if k in o
            )
        )
    if "script" in disk:
        # The description and the encounter are read in one breath.
        # Avoid echoing its most prominent detail as new scenery.
        context["foreground"] = {k: disk["script"][k]["scene"] for k in ROOMS}
        medium += " The foreground is already written. Give us a different detail in the background. Never repeat the description we already have."
    disk["rooms"] = writer.write(
        "locations",
        context,
        medium,
        {
            k: {
                "feature": "Something already named in first_impression, one concrete noun. No article."
                if k == "arrival"
                else f"One permanent feature at {p[k]}. One short concrete noun. No article.",
                "texture": f"At {p[k]}. One sensory detail naming this feature. A sentence of 8 to 10 words."
                if organic
                else f"Describe a sensory detail at {p[k]} including this EXACT feature. One crisp sentence, 10 to 15 words.",
                "detail": "A different detail only noticed up close. One sentence, 10 words."
                if organic
                else "A sign of ordinary use visible on closer inspection. Something only noticed up close. One sentence, 12 to 18 words.",
            }
            for k in ROOMS
        },
    )
    direction = (
        """Direct panoramic pixel illustrations for an artist who sees each image in isolation. Show a continuous habitat from INSIDE the environment. State the actual setting in every image. Describe only what is visible. Use literal physical nouns for the subjects, shape, distinctive anatomy, colors, material, light and scale. Never substitute a job, character name, emotion, human gesture or costume for the actual anatomy. Preserve the same silhouette and markings when someone appears again. Translate any figurative comparisons to literal geometry and texture. Give living things organic details that distinguish them from objects. Show only the immediate medium around the camera, never an outside view or a distant horizon. Depict activity by posture and motion within this medium. Use varied camera angles and contrast. Show only the described subject in each scene. The cast appears only when requested. No signage, lettering, captions, borders, UI or style words. 12-15 words per scene."""
        if organic
        else """Describe the scenery, shared event and endings of one adventure to an artist who can only see ONE description at a time. Include concrete era, culture, weather, colors, lighting and architecture directly in each prompt. Draw each location from where the player stands, within the venue. If the characters are confined indoors, keep the camera inside. Emphasize the materials, light and objects of the interior. Only an ending may take us elsewhere. Vary scale between wide shots and close-ups at the actual locations. If a character is present specify their physical appearance including clothing, adult age and species, never a name. Show an inhabited world. Keep the same cast and match the setting, season, clothing and species throughout. Never show a person whose identity has not yet been revealed in an early scene. The two solo portraits already use the character sheets. Reuse those physical details when they appear again. Use only visible subjects. No letters, signs, UI, borders, captions, abstractions, character names or descriptions of emotions. Don't describe art style. 16-23 words per illustrated scene."""
    )
    shot = (
        "Concrete, descriptive image. Keep the protagonist's recognizable physical form. No names or lettering."
        if organic
        else VISUAL
    )
    art = writer.write(
        "art_direction",
        {
            **context,
            "locations": p,
            "shared_event": disk["two"]["activity"],
            "last_room": disk["endings"]["arrival"],
            "features": {k: r["feature"] for k, r in disk["rooms"].items()},
            "ending_scenes": {k: disk["endings"][k]["epilogue"] for k in FINALS},
        },
        direction
        + (
            " Echo the motif subtly through framing and light. Choose daring perspectives and surprising contrasts within this world."
            if a.get("freedom", 0) >= 65
            else ""
        ),
        {
            "palette": "Materials and light visible from inside this setting. Convey the period. Six concrete words.",
            "cover": "Striking key art illustrating the opening situation. Central character prominently framed against the landmark. "
            + shot,
            "arrival": f"Establishing shot of {p['arrival']} with a strong focal point.",
            **(
                {
                    "square": f"The view you share from {p['square']}. Frame the setting through the {disk['rooms']['square']['feature']}. Capture the light and mood, no people or faces."
                }
                if two_voices(a)
                else {}
            ),
            "supply": f"Close view of the {o['item']} at {p['supply']} in its surroundings."
            if organic or "script" in disk
            else f"Close-up on a {o['item']} at {p['supply']}. Use the table or shelf to frame a view.",
            "gate": f"Low angle at {p['gate']}. Show the setting surrounding {o['keeper']}.",
            "memory": f"View across {p['memory']}, focus on the {o['souvenir']}.",
            "stage": f"Side view of the {a['device']} at {p['stage']} in its surroundings.",
            "trial": f"Dramatic view of {p['trial']}, the {o['test']} in bright light.",
            "finale": f"View from inside {p['finale']} before choosing. Show the {o['decision']} and the lead as described in last_room."
            if "script" in disk
            else f"View from the protagonist’s eyes at {p['finale']} before choosing. Show the {o['decision']} where it rests in last_room. No people or legible text.",
            "shared": "A close-up of the protagonist and the lead interacting, two distinct silhouettes. "
            + shot
            if organic
            else "A close-up of both adults during shared_event. Use their exact appearance and clothing. "
            + shot,
            **{
                k: "A visually distinct final image for this ending. " + shot
                for k in FINALS
            },
        },
        temperature=0.68 + a.get("freedom", 20) * 0.0025,
    )
    a.update(cover=art["cover"], shared=art["shared"], palette=art["palette"])
    if silhouette(a):
        profile = a["perspective"]
        design = draw_body(writer, profile)
        a.update(anatomy=design["anatomy"], medium=design["medium"])
        a["nature"] = design["nature"]
        if design["nature"] == "imaginary organism" and design["comparison"] != "none":
            a["comparison"] = design["comparison"]
            if design["reference"].lower() != "none":
                a["anatomy"] = design["reference"] + " shape, " + a["anatomy"]
    for k in ROOMS:
        disk["rooms"][k]["visual"] = portrait(k, disk) if is_portrait(a, k) else art[k]
    for k in FINALS:
        disk["endings"][k]["visual"] = art[k]


def portrait(name, draft):
    plan = draft["plan"]
    person = PORTRAITS[name]
    room = draft["props"]["places"][name]
    if silhouette(plan):
        return f"{plan['portraits'][person].rstrip('.')} at {room}, {plan['palette']}."
    return f"{plan['roles'][person]}, {plan['portraits'][person]} at {room}."


def visible_form(plan, text):
    # A comparison to a manufactured object can dominate a short image
    # prompt. Keep it in the prose but use the artist's anatomy for drawing.
    word = plan.get("comparison", "none").lower()
    if word != "none" and re.fullmatch("[a-z]{3,24}", word):
        text = re.sub(r"\b" + word + r"s?\b", "", text, flags=re.I)
    return " ".join(text.split())


def prompts_for(name, description, draft):
    """Furnish a background, including for portraits on very wide canvases."""
    plan = draft["plan"]
    setting = plan["palette"]
    if silhouette(plan):
        # Human portrait language can outweigh the character sheet in a
        # short diffusion prompt. Lead with the silhouette and its medium.
        subject = " ".join(description.split()[:19])
        if is_portrait(plan, name):
            subject = "Close view of one character, " + subject
        if name in ("cover", "arrival", "shared", *FINALS):
            framing = (
                "Distinct silhouette"
                if plan.get("nature") in ("machine", "immaterial")
                else "Living creature"
            )
            subject = (
                framing
                + ", "
                + plan.get("anatomy", plan["perspective"]["form"])
                + ", "
                + subject
            )
        subject = visible_form(plan, subject)
        medium = visible_form(
            plan, plan.get("medium", plan["perspective"].get("habitat", setting))
        )
        background = " ".join(visible_form(plan, setting).split()[:6])
        return (
            f"{medium}, macro shot, {subject}. {background}, luminous rim light, detailed pixel art",
            f"Detailed pixel art, {subject}, immersed in {medium}. Layered depth, {background}",
            f"{medium}, close up, {subject}. Surrounded by {medium}, vivid 16-bit pixel art",
            f"Retro pixel art, {subject}. {medium}, side light, {background}, high contrast",
        )
    foreground = ""
    if is_portrait(plan, name):
        foreground = "Detailed face, lit eyes, waist up, "
        background = draft["rooms"]["arrival"]["visual"]
        setting += ", far behind the person " + " ".join(background.split()[:6])
    if name == "shared":
        foreground = "Two people together at eye level, "
    subject = foreground + " ".join(description.split()[:26])
    setting = " ".join(setting.split()[:13])
    style = "pixel art, amber glow, indigo shadows"
    if name == "meeting":
        return (
            f"Portrait close up, {subject}. {style}, against {setting}",
            f"Half body portrait, {subject}, {setting}, detailed {style}",
            f"Cinematic close-up, {style}, {subject}. In the distance {setting}",
            f"Video game conversation portrait, {subject}, {style}, {setting}",
        )
    return (
        f"{subject}, {setting}, {style}, wide adventure game backdrop",
        f"Movie still, {subject}. Panoramic view of {setting}. {style}, dramatic lighting",
        f"Atmospheric environment, {subject} in {setting}, full bleed, {style}, 1990s pixel adventure",
        f"Cinematic perspective, {subject}. {setting}, {style}, detailed matte painting",
    )
