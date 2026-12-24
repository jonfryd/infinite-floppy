"""Compile model choices to inert JSON. Only @floppy/format can accept a disk."""

import hashlib
import random
import re

from .author import compact
from .editing import attribution
from . import encounters
from .layout import (
    connect,
    choice_phrases,
    cue,
    dynamic_verb,
    fact,
    move,
    kinship,
    names,
    prop_names,
    reserve_names,
    noun,
    rooms_for,
    verb,
    vocabulary,
)
from .outline import FINALS, PHYSICAL, anonymous
from .naming import plain
from .perspective import RESERVED, trail, signals


class Book:
    def __init__(self, draft, seed):
        self.draft = draft
        self.plan = draft["plan"]
        self.props = draft["props"]
        self.places = self.props["places"]
        self.seed = seed
        self.episodes = "script" in draft
        self.rooms = encounters.locations(draft) if self.episodes else rooms_for(draft)
        self.verbs = vocabulary()
        self.trail = trail(self.plan)
        self.inspect = "examine" if self.trail else "read"
        if self.trail or self.plan["entry"] == "act":
            self.verbs["read"]["phrases"] = ["study", "read"]
            for action in ("take", "use", "give", "show"):
                del self.verbs[action]
        if self.trail or self.episodes:
            self.verbs["recall"] = verb(["recall", "remember"], noun(kind="topic"))
        if self.trail:
            self.verbs["traverse"] = verb([self.plan["cross"]], noun())
        self.greet = "Signal" if signals(self.plan) else "Talk to"
        self.speak = "Signal" if signals(self.plan) else "Speak to"
        if signals(self.plan):
            self.verbs["talk"]["phrases"][:0] = [
                "signal",
                "signal to",
                "communicate with",
            ]
        # A movement alias is purely syntactic. Keep GO available and let
        # explicitly authored actions win if they use the same word.
        travel = self.plan.get("perspective", {}).get("movement", "")
        actions = {self.plan.get(key) for key in ("firstVerb", "secondVerb", "cross")}
        if re.fullmatch("[a-z]{2,16}", travel) and travel not in RESERVED | actions:
            self.verbs["go"] = verb([travel])
        self.entities = {}
        self.topics = {}
        self.facts = {}
        self.rules = []
        self.endings = {}
        self.hints = []

    def object(
        self,
        key,
        room,
        description,
        *,
        name=None,
        inspect=None,
        portable=False,
        visible=None,
        aliases=(),
    ):
        name = name or self.props[key]
        on_stage = (
            {}
            if self.episodes
            else {
                "item": self.draft["one"]["find"],
                "token": self.draft["two"]["offer"],
                "keeper": self.draft["one"]["request"]
                if self.plan["entry"] in PHYSICAL
                else "",
                "souvenir": self.draft["two"]["souvenir"],
                "instrument": self.draft["three"]["stage"],
                "signal": self.draft["three"]["stage"],
                "test": self.draft["three"]["instruction"],
            }
        )
        if on_stage.get(key):
            aliases = [*aliases, *prop_names(name, description + " " + on_stage[key])]
        item = self.entities[key] = dict(
            name=name,
            aliases=list(dict.fromkeys(names(name) + list(aliases)))[:32],
            placement=room,
            portable=portable,
            description=description,
        )
        # Keep the original field order for disks that carry the clue.
        if visible:
            item["visibleWhen"] = [fact(visible)]
        if inspect:
            item["inspectAs"] = inspect

    def topic(self, key, text, learned):
        self.topics[key] = dict(name=text, aliases=names(text), when=[fact(learned)])

    def rule(
        self,
        key,
        room,
        action,
        args,
        response,
        *,
        needs=(),
        effects=(),
        hint=None,
        repeat=None,
        cue_name=None,
        ending=False,
    ):
        changes = list(effects)
        if hint:
            self.facts[key] = False
            changes.append(dict(op="setFact", id=key, value=True))
            if cue_name:
                changes.append(cue(cue_name))
            nudge, focus = hint
            self.hints.append(
                dict(
                    id=key,
                    when=[fact(key, False)],
                    clues=[
                        nudge,
                        f"{self.places[room]}  ·  {focus}",
                        self.command(action, args).upper(),
                    ],
                )
            )
        rule = dict(
            id=key,
            room=room,
            trigger=dict(verb=action, args=list(args)),
            when=list(needs),
            effects=changes,
            success=response,
            blocked="Something is missing here. Try examining the scene again.",
        )
        if not changes:
            rule["once"] = False
        elif not ending:
            rule["repeat"] = repeat or response
        self.rules.append(rule)

    def command(self, action, args):
        form = self.verbs[action]
        parts = [form["phrases"][0]]
        for arg, key in zip(form["args"], args, strict=True):
            if "prepositions" in arg:
                parts.append(arg["prepositions"][0])
            record = (
                self.entities.get(key)
                if arg["kind"] == "entity"
                else self.topics.get(key)
            )
            parts.append(record["aliases"][0] if record else key)
        return " ".join(parts)

    def alternative(self, identifier, action, args):
        # Alternate phrasings share a fact, so the two rules together can
        # only fire once. Both preserve the same inventory and story history.
        rule = self.rules[-1]
        rule["once"] = False
        rule["when"].insert(0, fact(rule["id"], False, blocked=rule.pop("repeat")))
        self.rules.append(
            {
                **rule,
                "id": identifier,
                "trigger": dict(verb=action, args=args),
            }
        )

    def confidence(self):
        return f"\nYou could TELL {self.plan['lead'].upper()} ABOUT {self.props['secret'].upper()}."

    def opening(self):
        a, o, p = self.plan, self.props, self.places
        one = self.draft["one"]
        friend, lead = a["friend"], a["lead"]
        surprise = anonymous(a)
        self.object(
            "letter",
            "arrival",
            one["letter"],
            inspect=self.inspect,
            aliases=("message",),
        )
        self.topic("secret", o["secret"], "read_note")
        self.rule(
            "read_note",
            "arrival",
            self.inspect,
            ["letter"],
            one["letter"] + ("" if surprise else self.confidence()),
            hint=(
                "What was waiting for you when you arrived?",
                f"{self.inspect.capitalize()} the {o['letter']}.",
            ),
        )
        self.object("friend", "square", one["ally"], name=friend)
        self.rule(
            "introduced",
            "square",
            "talk",
            ["friend"],
            one["talk"],
            hint=(
                "Find someone who sees things differently.",
                f"{self.speak} {friend}.",
            ),
        )
        self.rule("theory", "square", "ask", ["friend", "secret"], one["ask"])
        if lead.lower() not in {
            o["secret"],
            *(x.lower() for x in o["topics"].values()),
        }:
            self.topic("acquaintance", lead, "met" if surprise else "introduced")
            self.rule(
                "history",
                "square",
                "ask",
                ["friend", "acquaintance"],
                one["friendMemory"],
            )

        self.object(
            "item",
            "supply",
            one["item"],
            portable=not self.trail,
            inspect="examine" if self.trail else None,
        )
        # A sensory clue stays here. Describe the observation before the
        # imagined crossing so the reader knows where the action occurs.
        discovery = one["take"]
        if self.trail:
            discovery = f"{one['item']}\nYou picture the crossing. {discovery}"
        self.rule(
            "collected",
            "supply",
            "examine" if self.trail else "take",
            ["item"],
            discovery,
            effects=[] if self.trail else [move("item", "inventory")],
            cue_name="pickup",
            repeat=discovery
            if self.trail
            else f"You've already picked up the {o['item']}.",
            hint=(
                f"Look for something that could get you into {p['meeting']}.",
                f"Examine the {o['item']}."
                if self.trail
                else f"You can take the {o['item']}.",
            ),
        )
        physical = a["entry"] in PHYSICAL
        keeper = o["keeper"]
        self.object(
            "keeper", "gate", one["gate"], inspect="examine" if physical else None
        )
        self.rule(
            "requested",
            "gate",
            "examine" if physical else "talk",
            ["keeper"],
            one["request"],
            hint=(
                "What blocks your way to the meeting?"
                if surprise
                else f"What's stopping you from meeting {lead}?",
                f"Inspect the {keeper}." if physical else f"{self.greet} {keeper}.",
            ),
        )
        if self.trail:
            self.rule(
                "opened",
                "gate",
                "traverse",
                ["keeper"],
                one["opened"] + f"  ·  {p['meeting']} is open.",
                needs=[
                    fact("requested", blocked=f"Examine the {keeper} first."),
                    fact(
                        "collected",
                        blocked=f"Examine the {o['item']} at {p['supply']} first.",
                    ),
                ],
                repeat=one["after"],
                cue_name="solve",
                hint=(f"Remember what you learned at {p['supply']}.", one["request"]),
            )
            return
        if a["entry"] == "build":
            self.verbs["use"]["phrases"].extend(
                [
                    "attach",
                    "fit",
                    "fasten",
                    "tie",
                    "hang",
                    "hook",
                    "tape",
                    "strap",
                    "secure",
                    "wrap",
                    "string",
                    "loop",
                    "twine",
                    "suspend",
                    "drape",
                    "lash",
                    "bind",
                    "knot",
                    "dangle",
                    "clip",
                ]
            )
        action = "use" if physical else a["entry"]
        self.rule(
            "opened",
            "gate",
            action,
            ["item", "keeper"],
            one["opened"] + f"  ·  {p['meeting']} is open.",
            needs=[
                fact(
                    "requested",
                    blocked=f"Examine the {keeper} first."
                    if physical
                    else f"{self.greet} {keeper} first.",
                ),
                dict(op="has", item="item", blocked=f"Look in {p['supply']}."),
            ],
            effects=[] if action == "show" else [move("item", "offstage")],
            repeat=one["after"],
            cue_name="solve",
            hint=(
                f"The {o['item']} should come in useful here.",
                f"{action.capitalize()} the {o['item']} {'on' if physical else 'to'} {keeper}.",
            ),
        )

        # Give a player following the brief a literal BUILD <thing>
        # shortcut. It shares all prerequisites and effects with USE.
        if a["entry"] == "build":
            product = plain(a["construction"]).lower()
            if product:
                self.verbs["construct"] = verb(
                    [
                        f"{v} {article}{product}"
                        for v in ("build", "make", "rig")
                        for article in ("", "the ")
                    ]
                )
                self.alternative("built", "construct", [])

    def relationship(self):
        a, o = self.plan, self.props
        two = self.draft["two"]
        lead = a["lead"]
        self.object(
            "lead",
            "meeting",
            two["entrance"],
            name=lead,
            aliases=kinship(two["entrance"]),
        )
        action, args = self.encounter(a["meeting"])
        invitation = two["invitation"] + "  ·  " + self.command(action, args).upper()
        # Keep even the optional command free of spoilers.
        surprise = anonymous(a)
        if surprise:
            invitation += self.confidence()
        if a["meeting"] != "investigate":
            self.rule("wonder", "meeting", "ask", ["lead", "secret"], two["wonder"])
        self.rule(
            "met",
            "meeting",
            "talk",
            ["lead"],
            invitation,
            needs=[
                fact(
                    "read_note",
                    blocked=f"You still need to {self.inspect} the {o['letter']} at {self.places['arrival']}.",
                )
            ]
            if surprise or a["meeting"] == "investigate"
            else [],
            repeat=f"Try asking {lead} about something you've learned. HINT can help.",
            hint=("Now for the reason you came here.", f"{self.greet} {lead}."),
        )
        self.rule(
            "shared",
            "meeting",
            action,
            args,
            two["exchange"] + "\n" + two["clue"],
            needs=[fact("met", blocked=f"{self.speak} {lead} first.")],
            repeat=two["clue"],
            cue_name="pickup",
            hint=(two["invitation"], f"Answer {lead}'s invitation."),
        )
        self.facts["confided"] = False
        self.rule(
            "confided",
            "meeting",
            "tell",
            ["lead", "secret"],
            two["confide"],
            needs=[
                fact("met", blocked=f"{self.greet} {lead} before sharing a confidence.")
            ],
            effects=[dict(op="setFact", id="confided", value=True), cue("pickup")],
            repeat=f"You've trusted {lead} with that story.",
        )
        annotations = two.get("annotations", {})
        topics = [
            f"{value} ({annotations[key]})" if key in annotations else value
            for key, value in o["topics"].items()
        ]
        random.Random(self.seed).shuffle(topics)
        for key, word in o["topics"].items():
            self.topic(key, word, "remembered")
        subject = "pattern" if self.trail else "picture"
        inscription = (
            two["details"]
            + f"  ·  Ask {lead} about a {subject}.  "
            + "  /  ".join(topics)
        )
        self.object("souvenir", "memory", inscription, inspect="examine")
        self.rule(
            "remembered",
            "memory",
            "examine",
            ["souvenir"],
            inscription,
            hint=(
                "Look for a clue to the past."
                if self.trail
                else "Look for a record of the past.",
                f"Study the {o['souvenir']}.",
            ),
        )
        for key in ("other", "last"):
            self.rule(
                "guess_" + key,
                "meeting",
                "ask",
                ["lead", key],
                two[key],
                needs=[
                    fact("met", blocked=two["entrance"]),
                    fact("shared", blocked=invitation),
                ],
            )
        offer = two["offer"]
        # The keepsake is evidence. Don't promise it unlocks a room that
        # the player has already visited, such as the study with the picture.
        if o["token"].lower() not in offer.lower() or re.search(
            r"\b(?:enter|unlock|access|open|reach)\b", offer, re.I
        ):
            offer = (
                f"{lead} draws your attention to the {o['token']}."
                if self.trail
                else f"{lead} holds out the {o['token']}."
            )
        self.rule(
            "invited",
            "meeting",
            "ask",
            ["lead", "true"],
            two["reply"] + " " + offer,
            needs=[
                fact(
                    "met",
                    blocked=f"Signal {lead} first."
                    if signals(self.plan)
                    else f"Listen to {lead}'s question first.",
                ),
                fact("shared", blocked=invitation),
                fact("remembered"),
            ],
            repeat=two["present"],
            cue_name="solve",
            hint=(
                two["clue"],
                f"ASK {lead.upper()} ABOUT one of the {subject}s on the {o['souvenir']}.",
            ),
        )
        observation = two["present"]
        if self.trail:
            # Give the reader the sensory clue at the original encounter.
            # RECALL at the trial repeats the clue, without adding information.
            observation += (
                " You catch part of a pattern. " + self.draft["trial"]["stamp"]
            )
        self.object(
            "token",
            "meeting",
            observation,
            portable=not self.trail,
            visible="invited",
            inspect="examine",
        )
        self.rule(
            "trusted",
            "meeting",
            "examine" if self.trail else "take",
            ["token"],
            observation + "\n" + two["carry"],
            effects=[] if self.trail else [move("token", "inventory")],
            cue_name="pickup",
            repeat=observation,
            hint=(
                "What detail can you remember for later?",
                f"Examine the {o['token']}.",
            )
            if self.trail
            else ("Take something back to your ally.", f"Pick up the {o['token']}."),
        )

        if self.trail:
            self.topic("trace", o["token"], "trusted")

    def encounter(self, mode, actor="lead"):
        if mode == "investigate":
            return "ask", [actor, "secret"]
        phrases = {
            "join": ["join", "join in with"],
            "witness": ["listen to", "listen", "hear"],
            "challenge": ["challenge", "confront", "doubt"],
        }
        if mode == "witness" and signals(self.plan):
            phrases[mode].insert(0, "focus on")
        self.verbs[mode] = verb(phrases[mode], noun())
        return mode, [actor]

    def sequence(self):
        a, o, p = self.plan, self.props, self.places
        three = self.draft["three"]
        verbs = [
            dynamic_verb(
                self.verbs, "perform_one", o["firstVerb"], reserve=o["secondVerb"]
            ),
            dynamic_verb(self.verbs, "perform_two", o["secondVerb"]),
        ]
        first = self.command_text(o["firstVerb"], o["instrument"])
        second = self.command_text(o["secondVerb"], o["signal"])
        self.topic("news", three["topic"], "revealed")
        if "truth" not in {
            alias for t in self.topics.values() for alias in t["aliases"]
        }:
            self.topics["news"]["aliases"].append("truth")
        question = self.command("ask", ["lead", "news"]).upper()
        response = three["show"] + "\n" + question
        self.rule(
            "revealed",
            "square",
            "tell" if self.trail else "show",
            ["friend", "trace"] if self.trail else ["token", "friend"],
            response,
            needs=[
                fact("introduced", blocked=f"{self.greet} {a['friend']} first."),
                fact(
                    "read_note",
                    blocked=f"{self.inspect.capitalize()} the {o['letter']} at {p['arrival']} first.",
                ),
                fact("trusted") if self.trail else dict(op="has", item="token"),
            ],
            cue_name="solve",
            hint=(
                "Compare what you've learned with a second opinion.",
                f"Tell {a['friend']} about the {o['token']}."
                if self.trail
                else f"Show the {o['token']} to {a['friend']}.",
            ),
        )
        # A player may offer the evidence instead of explicitly showing it.
        # The two phrasings must lead to the same history and inventory.
        if self.trail:
            self.alternative("compared", "ask", ["friend", "trace"])
        else:
            self.alternative("offered", "give", ["token", "friend"])
        self.rule(
            "answered",
            "meeting",
            "ask",
            ["lead", "news"],
            three["ask"]
            + "\n"
            + (attribution(a["lead"], a) if signals(a) else "")
            + three["order"]
            + f"  ·  {p['stage']} is open.",
            needs=[fact("revealed")],
            cue_name="solve",
            hint=(
                f"There's another side to {a['friend']}'s story.",
                f"Ask {a['lead']} about {three['topic']}.",
            ),
        )
        diagram = three["proof"] + f"\n{first.capitalize()}. Then {second}."
        self.object("proof", "stage", diagram, inspect="examine")
        self.rule(
            "inspected",
            "stage",
            "examine",
            ["proof"],
            diagram,
            hint=(
                "Check the evidence for yourself."
                if self.trail
                else "Check the evidence with your own eyes.",
                f"Examine the {o['proof']}.",
            ),
        )
        self.object("instrument", "stage", three["instrument"])
        self.object("signal", "stage", three["signal"])
        self.rule(
            "prepared",
            "stage",
            verbs[0],
            ["instrument"],
            three["first"],
            needs=[
                fact(
                    "answered",
                    blocked=f"You need {a['lead']}'s advice.",
                ),
                fact("inspected", blocked=f"Check the {o['proof']} before you act."),
            ],
            repeat=three["instrument"],
            cue_name="pickup",
            hint=(
                f"Remember what the {o['proof']} revealed."
                if self.trail
                else f"Remember the order on the {o['proof']}.",
                first.capitalize() + " first.",
            ),
        )
        self.rule(
            "performed",
            "stage",
            verbs[1],
            ["signal"],
            three["second"] + f"  ·  {p['trial']} is open.",
            needs=[fact("prepared", blocked=three["signal"])],
            cue_name="solve",
            repeat=three["after"],
            hint=("Finish what you started.", second.capitalize() + " now."),
        )

    @staticmethod
    def command_text(verb_name, subject):
        return f"{verb_name} the {subject}"

    def trial(self):
        o, p = self.props, self.places
        three, puzzle = self.draft["three"], self.draft["trial"]
        if self.trail:
            memory = (
                "You remember the earlier pair."
                if self.plan["trial"] == "echoes"
                else "You remember the order."
            )
            evidence = memory + " " + puzzle["stamp"]
            examine = f"Recall the {o['token']} that {self.plan['lead']} showed you."
        else:
            evidence = (
                f"In this light you see a second mark on the back of the {o['token']}. "
                + puzzle["stamp"]
            )
            examine = f"Compare the {o['token']} that {self.plan['lead']} gave you."
        text = " ".join(
            [three["instruction"], puzzle["clue"], puzzle["instruction"], examine]
        )
        self.object("test", "trial", text, inspect="examine")
        self.rule(
            "considered",
            "trial",
            "examine",
            ["test"],
            text,
            hint=(
                "Study the obstacle before committing.",
                f"{self.inspect.capitalize()} the {o['test']}.",
            ),
        )
        self.rule(
            "matched",
            "trial",
            "recall" if self.trail else "examine",
            ["trace"] if self.trail else ["token"],
            evidence,
            hint=("Compare this with a detail you remember.", examine)
            if self.trail
            else (
                "You brought something from your encounter.",
                f"Examine the {o['token']} in the light here.",
            ),
        )
        must_read = [
            fact("considered", blocked=f"Examine the {o['test']} for instructions."),
            fact("matched", blocked=examine),
        ]
        if "marks" in o:
            used = {phrase for v in self.verbs.values() for phrase in v["phrases"]}
            self.verbs["select"] = verb(
                [x for x in ["choose", "pick", "select", "touch"] if x not in used],
                noun(),
            )
            for key, symbol in o["marks"].items():
                self.object(key, "trial", text, name=symbol, visible="considered")
                if symbol == puzzle["answer"]:
                    args = [key]
                else:
                    self.rule(
                        "try_" + key,
                        "trial",
                        "select",
                        [key],
                        puzzle["wrong"],
                        needs=must_read,
                    )
            action = "select"
        else:
            self.verbs["set"] = dict(
                **verb(
                    ["set", "dial", "adjust"], noun(), noun("to", "at", kind="number")
                ),
                wrongNumber=puzzle["wrong"],
            )
            action, args = "set", ["test", puzzle["answer"]]
        self.rule(
            "solved",
            "trial",
            action,
            args,
            three["solved"] + f"  ·  {p['finale']} is open.",
            needs=must_read,
            cue_name="solve",
            repeat=three["solved"],
            hint=(puzzle["wrong"], puzzle["instruction"]),
        )

    def finale(self):
        o = self.props
        endings = self.draft["endings"]
        if self.episodes:
            action, subject = "talk", encounters.character(self, "finale")
            focus = f"{self.greet} {self.plan['lead']}."
            self.object("decision", "finale", endings["arrival"])
        else:
            action, subject = self.inspect, "decision"
            focus = f"{self.inspect.capitalize()} the {o['decision']}."
            self.object("decision", "finale", endings["dilemma"], inspect=self.inspect)
        answers = []
        options = [endings["dilemma"]]
        # A longer verb must never consume the start of an existing
        # action such as TAKE KEY, including a player's shorter aliases.
        nouns = [
            text
            for record in (*self.entities.values(), *self.topics.values())
            for text in (record["name"], *record["aliases"])
        ]
        nouns.extend(room["feature"] for room in self.draft["rooms"].values())
        for key in FINALS:
            plan, words = self.plan[key], endings[key]
            phrases = choice_phrases(plan["command"].lower(), self.verbs, nouns)
            command = phrases[0]
            self.verbs[key] = verb(phrases)
            answers.append(command.upper())
            options.append(command.upper() + " — " + plan["price"])
            self.endings[key] = dict(
                title=words["title"],
                confirm=f"{plan['command'][0].upper() + plan['command'][1:]}? {plan['price']}",
                epilogue=words["epilogue"],
                scene=key,
                score="resolution",
                variants=[dict(when=[fact("confided")], text=words["callback"])],
            )
            self.rule(
                "choose_" + key,
                "finale",
                key,
                [],
                words["action"],
                needs=[
                    fact(
                        "decided",
                        blocked=focus
                        if self.episodes
                        else f"{self.inspect.capitalize()} the {o['decision']} first.",
                    )
                ],
                effects=[dict(op="end", id=key)],
                ending=True,
            )
        summary = "\n".join(options)
        self.rule(
            "decided",
            "finale",
            action,
            [subject],
            summary,
            hint=(
                "Find out what's at stake before choosing.",
                focus,
            ),
        )
        self.hints.append(
            dict(
                id="choice",
                when=[fact("decided")],
                clues=[
                    "You can reread the choices as often as you like.",
                    self.places["finale"] + "  ·  " + endings["dilemma"],
                    " / ".join(answers),
                ],
            )
        )
        self.rooms["finale"]["variants"] = [
            dict(when=[fact("decided")], description=summary)
        ]

    def assemble(self, assets):
        if self.episodes:
            encounters.compile_scenes(self)
        else:
            self.opening()
            self.relationship()
            self.sequence()
            self.trial()
        self.finale()
        for room, details in self.draft["rooms"].items():
            feature = details["feature"]
            if not any(feature.lower() in e["aliases"] for e in self.entities.values()):
                # The writer may name a group in the room and give us a
                # singular noun in the scenery list, e.g. a bell and bells.
                plural = feature + "s"
                description = self.rooms[room]["description"]
                forms = (
                    [plural]
                    if re.search(r"\b" + re.escape(plural) + r"\b", description, re.I)
                    else []
                )
                self.object(
                    "scenery_" + room,
                    room,
                    details["detail"],
                    name=feature,
                    aliases=forms,
                )
        reserve_names(self.entities)
        reserve_names(self.topics)
        if not self.episodes:
            self.connect()
        return self.manifest(assets)

    def connect(self):
        reference = "the person you met" if anonymous(self.plan) else self.plan["lead"]
        connect(
            self.rooms,
            self.plan["map"],
            {
                "opened": f"Something at {self.places['gate']} is holding things up. {self.draft['one']['gate']}",
                "answered": f"You'll need to compare what {self.plan['friend']} and {reference} have to say first.",
                "performed": f"Check the {self.props['proof']} and follow {reference}'s advice.",
                "solved": f"The {self.props['test']} is still waiting for an answer.",
            },
        )

    def manifest(self, assets):
        label = self.plan["title"]
        code = hashlib.sha256(compact([self.draft, self.seed]).encode()).hexdigest()[
            :16
        ]
        return dict(
            formatVersion="0.1",
            gameId="disk_" + code,
            revision=1,
            title=label,
            language="en",
            startRoom="arrival",
            rooms=self.rooms,
            facts=self.facts,
            stats={},
            topics=self.topics,
            verbs=self.verbs,
            entities=self.entities,
            rules=self.rules,
            hints=self.hints,
            endings=self.endings,
            assets=assets,
            presentation=dict(
                titleScene="title",
                boxScene="box",
                driveScene="drive",
                insertedScene="inserted",
                titleScore="title",
                insertSound="insert",
                label=self.plan["label"],
                genre=self.plan["genre"],
                duration="Three endings",
                credits=label + "  /  Infinite Floppy Studio  /  Local edition",
            ),
        )
