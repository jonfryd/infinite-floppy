"""Stage distinct set pieces. Never put a required clue only in the art."""

import re

from .stories import ROOMS, FINALS
from .outline import VISUAL


def paint_list(writer, disk):
    a, o = disk["plan"], disk["props"]
    p = o["places"]
    context = {
        k: a[k]
        for k in (
            "brief",
            "world",
            "lead",
            "leadRole",
            "friend",
            "friendRole",
            "you",
            "device",
        )
    }
    context["first_impression"] = disk["one"]["opening"]
    disk["rooms"] = writer.write(
        "locations",
        context,
        """Give each of the nine locations in this small walkable world a sense of place. One memorable, HUMAN detail of permanent scenery to examine in each place. People and story props are described elsewhere. Don't mention anyone by name or introduce objects the player would want to pick up. Be specific. For instance, for 'railing' the room sentence might be 'The railing is sticky with candy floss.' and closer inspection 'Two sets of initials share a crooked heart. One set has been scratched out recently.' Invent your own. No new locations or directions. No metaphor, no general statements about the air or about memories.""",
        {
            k: {
                "feature": "Something already named in first_impression, one concrete noun. No article."
                if k == "arrival"
                else f"One permanent feature at {p[k]}. One short concrete noun. No article.",
                "texture": f"Describe a sensory detail at {p[k]} including this EXACT feature. One crisp sentence, 10 to 15 words.",
                "detail": "What you discover examining this feature. A telling surprise. 18 to 26 words.",
            }
            for k in ROOMS
        },
    )
    art = writer.write(
        "art_direction",
        {
            **context,
            "locations": p,
            "shared_event": disk["two"]["activity"],
            "features": {k: r["feature"] for k, r in disk["rooms"].items()},
            "ending_scenes": {k: disk["endings"][k]["epilogue"] for k in FINALS},
        },
        """Describe the 14 illustrated panels of one adventure to an artist who can only see ONE description at a time. Include concrete era, culture, weather, colors, lighting and architecture directly in each prompt. Each scene is wide, at eye level. Vary scale between wide environmental shots and close-ups of the cast at their actual locations. If a character is present specify their physical appearance including clothing, adult age and species, never a name. Show an inhabited world. If the setting has a holiday, include its decorations. Match the brief's era, season, clothing and species in every scene. Show the lead's face in the meeting and include their most recognizable physical details again in any later pictures. Use only visible subjects. No letters, signs, UI, borders, captions, abstractions, character names or descriptions of emotions. Don't describe art style. 16-23 words per illustrated scene.""",
        {
            "palette": "Four words conjuring this specific setting, era and season. E.g. Alpine village Christmas snow.",
            "cover": "Striking key art illustrating the brief. Central character prominently framed against the landmark. "
            + VISUAL,
            "arrival": f"Establishing shot of {p['arrival']} with a strong focal point.",
            "square": f"ONLY {a['friend']} at {p['square']}, {a['friendRole']}. Medium shot. Describe their exact appearance, costume and species.",
            "supply": f"Close-up on a {o['item']} at {p['supply']}. Use the table or shelf to frame a view.",
            "gate": f"Low angle at {p['gate']}. Show the setting surrounding {o['keeper']}.",
            "meeting": f"ONLY {a['lead']} at {p['meeting']}, {a['leadRole']}. Tight cinematic view, facing us. Describe costume, age and species.",
            "memory": f"Interior view across {p['memory']}, focus on the {o['souvenir']}.",
            "stage": f"Side view of the {a['device']} at {p['stage']} in its surroundings.",
            "trial": f"Dramatic view of {p['trial']}, the {o['test']} in bright light.",
            "finale": f"Cinematic vista around {p['finale']} with two adult figures seen from behind.",
            "shared": "A close-up of both adults during shared_event. Show both species and clothing. "
            + VISUAL,
            **{
                k: "A visually distinct final image for this ending. " + VISUAL
                for k in FINALS
            },
        },
        temperature=0.73,
    )
    for k in ROOMS:
        disk["rooms"][k]["visual"] = panel_for(k, art[k], disk)
    for k in FINALS:
        disk["endings"][k]["visual"] = art[k]
    a.update(cover=art["cover"], shared=art["shared"], palette=art["palette"])


SPECIES = re.compile(r"\b(?:orc(?:ish|s)?|elves|elf|elven|elvish)\b", re.I)


def panel_for(name, description, draft):
    # Use one description for the illustrator, visual ranker and alt text.
    # An orc and their elven friend can otherwise swap places.
    if name not in ("meeting", "square"):
        return description
    role = draft["plan"]["leadRole" if name == "meeting" else "friendRole"]
    cast, panel = SPECIES.search(role), SPECIES.search(description)
    if cast and (not panel or cast[0][0].lower() != panel[0][0].lower()):
        room = draft["props"]["places"][name]
        return f"{role} At {room}."
    return description


def prompts_for(name, description, draft):
    """Furnish a background, including for portraits on very wide canvases."""
    plan = draft["plan"]
    setting = plan["palette"]
    foreground = ""
    if name in ("shared", "meeting", "cover", "square"):
        depicted = SPECIES.search(description)
        if depicted and depicted[0].lower().startswith("orc"):
            foreground = "Orc with green skin, short lower tusks, pointed ears, "
        elif depicted:
            foreground = "An elf with long pointed ears, "
    if name in ("meeting", "square"):
        foreground = "Detailed face, lit eyes, waist up, " + foreground
        background = draft["rooms"]["arrival"]["visual"]
        setting += ", far behind the person " + " ".join(background.split()[:6])
    if name == "shared":
        foreground = "Two people together at eye level, " + foreground
    if "christmas" in plan["brief"].lower():
        setting = "Christmas lights, winter snow, " + setting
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
