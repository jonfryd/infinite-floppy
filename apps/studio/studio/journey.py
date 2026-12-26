"""A shared chronology for the writer, editor, hint order and playable map."""

from random import Random

from .freedom import two_voices
from .layout import BACK, fact

# Each fork is two independent scenes. Each may be played first. Returning
# to the lead is a conversation in an existing room, never a tenth room.
ARCS = {
    # Two people. The conversation after the shared activity leads straight
    # to the next question. A separate witness is unnecessary.
    "duet": ("meeting", ("memory", "supply"), "gate", "square", "answer", "stage"),
    "reprise": ("memory", ("supply", "meeting"), "stage", "square", "answer", "gate"),
    "together": ("meeting", ("square", "supply"), "gate", "memory", "answer", "stage"),
    "pursuit": ("square", ("supply", "memory"), "gate", "meeting", "answer", "stage"),
    "reversal": ("memory", ("meeting", "square"), "supply", "stage", "answer", "gate"),
    "return": ("supply", ("square", "meeting"), "stage", "memory", "gate", "answer"),
    # When recognition is the surprise, even an innocent conversation
    # with a witness who knows the stranger can ruin it.
    "discovery": ("memory", ("supply", "stage"), "gate", "meeting", "square", "answer"),
}
FINISHED = {
    "arrival": "read_note",
    "square": "revealed",
    "meeting": "shared",
    "supply": "collected",
    "memory": "remembered",
    "gate": "opened",
    "answer": "answered",
    "stage": "performed",
    "trial": "solved",
}
SUBJECT = {
    "arrival": "letter",
    "supply": "item",
    "gate": "keeper",
    "memory": "souvenir",
    "stage": "instrument",
    "trial": "test",
    "finale": "decision",
}


def steps(plan):
    first, fork, *tail = ARCS[plan["design"]["structure"]]
    story = [(first,), fork, *((k,) for k in tail)]
    # First establish a motive. Choosing the right means to do something
    # must precede doing it. Judging the work belongs afterwards.
    story.insert(
        1 if plan.get("task_timing") == "preparation" else len(story), ("trial",)
    )
    return (("arrival",), *story, ("finale",))


def order(plan):
    return [k for step in steps(plan) for k in step]


def learn_criteria_after(plan):
    """The observation must arrive before the test and after its motivation."""
    if plan.get("task_timing") == "preparation":
        return order(plan)[1]
    if (
        plan.get("task_focus") == "personal"
        and two_voices(plan)
        and plan.get("entry") == "act"
    ):
        # The pair are still together for one last exchange. Let it play
        # out before the companion introduces the examples to compare.
        return prerequisite(plan, "trial")[0]
    return "answer"


def room(plan, key):
    return plan.get("reveal", "meeting") if key == "answer" else key


def prerequisite(plan, key):
    groups = steps(plan)
    index = next(i for i, group in enumerate(groups) if key in group)
    return groups[index - 1] if index else ()


def route(book):
    # A fork with two short dead ends, followed by a spine. Place the next
    # scene off the room in which the player actually completed the last one.
    # Rotate the whole map without changing the order of the dramatic beats.
    groups = steps(book.plan)
    directions = ["north", "east", "south", "west"]
    rng = Random(f"map:{book.seed}")
    index = rng.randrange(4)
    forward, right, _, left = directions[index:] + directions[:index]

    def link(source, travel, dest, required):
        for start, direction, end in [
            (source, travel, dest),
            (dest, BACK[travel], source),
        ]:
            assert direction not in book.rooms[start]["exits"]
            book.rooms[start]["exits"][direction] = {
                "target": end,
                "when": [fact(FINISHED[k]) for k in required],
                "blocked": lead_in(book, required) if required else "The way is clear.",
            }

    previous = "arrival"
    for group in groups[1:]:
        if len(group) == 2:
            a, b = group if rng.getrandbits(1) else reversed(group)
            link(previous, left, a, (previous,))
            link(previous, right, b, (previous,))
            continue
        (key,) = group
        if key == "answer":
            # If we returned to a room on the main path, put the next
            # destination just beyond the scene that sent us back.
            where = room(book.plan, key)
            if forward not in book.rooms[where]["exits"]:
                previous = where
            continue
        # Players can return to their first observation in either order.
        required = () if previous == "arrival" else prerequisite(book.plan, key)
        link(previous, forward, key, required)
        previous = key


def lead_in(book, keys):
    places = [book.places[room(book.plan, k)] for k in keys]
    return "There's unfinished business at " + " and ".join(places) + "."
