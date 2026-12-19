"""Story comes first. The physical challenges are designed around it later."""

from random import Random


def treatment(writer, brief):
    rng = Random(writer.seed)
    initials = rng.sample("ABCDEFGHIJKLMNPRSTVWYZ", k=2)
    return writer.write(
        "treatment",
        {"pitch": brief},
        """Develop the brief into an original, coherent short story. Think of one memorable scene you'd be dying to play. What happens to you tonight? Give each person something practical to do, something to want and something they'd rather not say. Write like a screenwriter describing events to the actors in plain English. You have ONE protagonist addressed as YOU and two NPCs. Never name YOU. LEAD is the most important relationship. FRIEND is a witness or ally. Adults only. Keep the requested tone and central activity in every scene.
Set everything within walking distance in one evening. Build to a human dilemma. The revelation changes what you thought about LEAD. The ending is a decision YOU can act on now, before the next scene, with three different costs.
Make it as concrete as 'Your landlord is the person you've just fallen for, and at midnight he's posting the notice to sell your building.' Invent your own situation. No generic secrets, abstract symbols, contrived tests of character or mechanical emergencies. Do not organize the story around an object. If a date, spend time actually having fun together. If a fantasy, give your lands history, invented place names and one tangible magical law with a cost. In modern settings make phone calls, transport and logistics credible.""",
        {
            "you": "Your role and what you want tonight. Two sentences. Never give YOU a name.",
            "lead": f"The other person this story is about. If a date, your date. First name starting with {initials[0]} unless specified.",
            "leadRole": "Who this person is. What they do for a living, age and clothing, ambition, distinctive manner of speech.",
            "friend": f"An ally separate from you and the lead. First name starting with {initials[1]} unless specified.",
            "friendRole": "Their history with you and present role, age, distinctive clothes and speech.",
            "opening": "A specific, dramatic event that starts this story right now. Where and when, who and what? 40 words.",
            "scene": "The scene that sells this story, exactly in the requested genre. Describe an encounter and give two lines of dialogue. 70 words.",
            "turningPoint": "A revelation that reinterprets the opening event. What happened and why? What did you get wrong? 45 words.",
            "decision": "What must YOU now choose? Three good actions with incompatible outcomes and real costs. No new information. 65 words.",
        },
        temperature=0.82,
    )


def approach(writer, brief, plan):
    return writer.write(
        "approach",
        {"brief": brief, "story": plan},
        f"""Fit two interactive scenes into this story. Keep everything grounded and appropriate to the time and place.
FIRST. You are on your way to see {plan["lead"]}. Pick a task. Choose 'show' to present an invitation, evidence or permission to a third person. Choose 'give' for a human favour, gift or trade with a third person. Pick 'repair' only for a safe, simple physical fix with a small item you find nearby. Prefer human encounters on social occasions. Neither {plan["lead"]} nor {plan["friend"]} can act as this third person.
LAST. Just before the big decision, you need one specific thing which lets you proceed. Pick a plausible, practical mechanism. Use 'symbols' to choose a design or sign among three at an exhibit, signpost, map, menu, trail or ceremony. Use 'combination' for a modern three-digit lock. Only use 'clock' to reset an actual stopped clock where that action has a practical effect. Nothing symbolic. Explain how your success reveals something you need for the final choice. Don't invent another story.""",
        {
            "task": "A reason to use one small item from a nearby place, and the result that lets you continue. Keep it simple.",
            "entry": ("give", "show", "repair"),
            "testReason": "Where and why you would need to pick a symbol, enter a combination or set a clock in this story.",
            "trial": ("symbols", "combination", "clock"),
        },
        temperature=0.69,
    )
