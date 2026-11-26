"""EVENT Action for a bot's turn, per Solo & Bot Rules p.9 (bottom half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 9, "Event Action" flowchart. Subtitle under the banner:
"(from Main Turn Structure + Bot Card: 01)".

Reached from the Main Turn Structure (page 7) whenever the bot takes the
mandatory Event action for the round (`Action.EVENT` in
`main_turn_structure.py`).

This module ports three pieces of the page:
  1. `decide_event_entry` — the "Already taken Event Action?" gate.
  2. `decide_event_pick` — the d6 cascade ("1" / "2" / "3" / "4" / "5-6") that
     picks which revealed Event to use and whether to resolve option A) or
     option B) on it.
  3. `decide_event_end` — the closing "Has 10+ BP and < 8 Large provinces?"
     check after Secondary Effects are resolved.

The "General Event Rules" and "Secondary Effects" reference blocks printed
below the flowchart are long lists of one-line rules a human applies by name
when a specific situation comes up (e.g. "Pirates: Use auto-resolution
rules"). The flowchart itself never branches on which rule applies, so — the
same way `BOT_CARD_ACTIONS` in `main_turn_structure.py` is a plain data
lookup rather than control flow — they are ported here as two
`dict[str, str]` tables (`GENERAL_EVENT_RULES`, `SECONDARY_EFFECTS`) keyed by
short slugs, for a caller to look up by name. No branching logic was invented
for them.

Three arrow routings were not obvious from a casual read and were confirmed
by cropping the PDF page at 400 DPI:
  - On a roll of "4" ("Opponent Event is revealed?"), the YES arrow goes
    straight down into "Pick such Event", completely bypassing the "At War
    with Opponent whose Event is revealed?" diamond. That diamond is only
    reached via the NO branch of "Own Event is revealed?" (i.e. from a "5-6"
    roll, or from a "4" roll that fell through because no Opponent Event was
    revealed either).
  - "At War with Opponent whose Event is revealed?" = NO loops all the way
    back to the "Pick leftmost revealed Event" box (same node a roll of "1"
    uses) — not to the "Is this an Opponent's Event?" diamond directly. The
    red dashed arrow was traced crossing underneath the "1"/"2"/"3" pick
    boxes to confirm this.
  - "Pick this Event" (reached when "Own Event is revealed?" = YES) wraps
    around the entire bottom edge of the diagram and re-enters "Resolve
    option A) on Event" from the left — it does not pass back through "Is
    this an Opponent's Event?" (that's unnecessary: an own Event can't be an
    Opponent's Event). This is the same "shared terminal node reached from
    two different places" pattern already seen in `actions/explore.py`.

Icon-identification caveat (affects `GENERAL_EVENT_RULES` text only, not any
control-flow decision): several one-letter/pictogram icons in the General
Event Rules list could not be identified with full confidence from the
printed glyphs — the crown icon ("Gaining/losing [crown]"), the circled "(d)"
icon, the scale icon, and the bust/crossed-axes pair. Best-guess identities
(Monarch Power, Ducats, Stability, Imperial Authority/Casus Belli
respectively) are noted in parentheses in the corresponding dict values. The
fork-and-knife icon is used consistently across this page (both in the
"Develop a Small into a Large province" box and in the General Event Rules)
and is read with higher confidence as "Famine". The shield-with-leaf icon in
"Gaining [shield]: Gain [province token] instead" reads as the Colonial
marker token (`colonial_markers` elsewhere in this project).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


# ---------------------------------------------------------------------------
# General Event Rules / Secondary Effects (page 9, bottom reference lists).
# Plain data lookups, not control flow — mirrors how BOT_CARD_ACTIONS is used
# in main_turn_structure.py. Icons that couldn't be pinned down with
# confidence are spelled out with a parenthetical best guess.
# ---------------------------------------------------------------------------

GENERAL_EVENT_RULES: dict[str, str] = {
    "use_choice_processes": "Use Choice Processes (page 3).",
    "pick_a_when_not_active_player": "Pick option A) when not Active Player.",
    "pick_first_suboption": "Pick the first option on all suboptions.",
    "gaining_losing_monarch_power": (
        "Gaining/losing Monarch Power (crown icon, presumably Monarch "
        "Power): gain/lose BP."
    ),
    "gaining_losing_d": (
        "Gaining/losing (d) [circled 'd' icon, presumably Ducats]: gain/"
        "lose 1 BP per 10 (d), rounded up. Maximum 3 BP."
    ),
    "gaining_stability": (
        "Gaining Stability (scale icon, presumed): remove 1 Famine marker "
        "per step. Gain 2 BP per step if Bot has no Famine markers."
    ),
    "losing_stability": (
        "Losing Stability (scale icon, presumed): gain 1 Famine marker per "
        "step."
    ),
    "gaining_losing_imperial_authority": (
        "Gaining/losing Imperial Authority / Casus Belli (bust / crossed-"
        "axes icon pair, uncertain): pick the NPR with, respectively, the "
        "highest (gain) or lowest (lose) Tax Income possible."
    ),
    "gaining_colonial_marker": (
        "Gaining a Colonial marker (shield icon): gain a (Small) province "
        "token instead."
    ),
    "may_declare_war": (
        "May Declare War: only if at Peace and Available BP > Spent BP."
    ),
    "activation": "Activation: treat as a MILITARY Action.",
    "declare_war_action": (
        "Declare War Action: treat as a MILITARY Action. Proceed directly "
        "to the Declare War step."
    ),
    "recruit_action": "Recruit Action: pay 1 BP to recruit all Manpower.",
    "trade_action": "Trade Action: gain 2 BP.",
    "exhaust_units": "Exhaust Units: lose Units from Army.",
    "pay_x_to_do_y": "Pay X to do Y: if able to pay the cost, do it.",
    "adopt_new_state_religion": (
        "Adopting new State Religion: also change Religion of the Capital "
        "Area and one more of the Bot's Areas to the same Religion."
    ),
    "ignore_non_applicable_effects": "Ignore non-applicable effects.",
    "no_applicable_effects": (
        "Event/option has no applicable effects: gain 1 BP and resolve "
        "Secondary Effects."
    ),
}

SECONDARY_EFFECTS: dict[str, str] = {
    "attrition": "Attrition: resolved as normal.",
    "unrest_rebellion": "Unrest/Rebellion: as above (resolved as normal).",
    "activate_power_struggle": (
        "Activate Power Struggle: as above (resolved as normal)."
    ),
    "character_mortality": (
        "Character Mortality: resolved as normal, but does not affect "
        "Bots."
    ),
    "disloyal_vassals": (
        "Disloyal Vassals: as above (resolved as normal, does not affect "
        "Bots)."
    ),
    "pirates": "Pirates: use auto-resolution rules.",
    "lost_at_sea": (
        "Lost at Sea: Bots are not affected. Use auto-resolution rules for "
        "human players."
    ),
    "cardinal_dies": (
        "Cardinal Dies: use auto-resolution rules, but ignore the Bot's "
        "own Cardinal."
    ),
    "native_uprising": (
        "Native Uprising: Bots always ignore Famine. The resolving Bot "
        "also ignores loss of colonists. Human players suffer effects as "
        "normal."
    ),
    "dnpr_expansion": (
        "DNPR Expansion: use auto-resolution rules, but ignore Areas where "
        "the resolving Bot owns any Provinces."
    ),
    "spread_of_religious_ideas": (
        "Spread of Religious Ideas: use auto-resolution rules, except: "
        "1. spread own State Religion first (if applicable); 2. prefer "
        "options that would NOT cause Religious Dissent for the resolving "
        "Bot; 3. prefer options that would remove Religious Dissent."
    ),
    "spread_of_the_revolution": (
        "Spread of the Revolution: as above (same rules as Spread of "
        "Religious Ideas)."
    ),
}


# ---------------------------------------------------------------------------
# Entry: EVENT -> "Already taken Event Action?"
# ---------------------------------------------------------------------------


class EventEntryStep(str, Enum):
    DISCARD_CARD_RESTART_MAIN_TURN = "discard_card_restart_main_turn"
    ROLL_EVENT_DIE = "roll_event_die"


def decide_event_entry(already_taken_event_action: bool) -> EventEntryStep:
    """'Already taken Event Action?' (page 9, top). YES: discard the EVENT
    Bot Card and restart at the Main Turn Structure (page 7, callout '7')
    instead of resolving an Event again. NO: roll the Event die and resolve
    via `decide_event_pick`."""

    if already_taken_event_action:
        return EventEntryStep.DISCARD_CARD_RESTART_MAIN_TURN
    return EventEntryStep.ROLL_EVENT_DIE


# ---------------------------------------------------------------------------
# Die-roll cascade: which Event gets picked, and option A) or B)?
# ---------------------------------------------------------------------------


class EventDieFace(int, Enum):
    """The Event die has 6 faces; faces 5 and 6 share one branch ('5-6')."""

    ONE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6


class EventPick(str, Enum):
    LEFTMOST = "leftmost"  # "Pick leftmost revealed Event" (roll 1, or At-War-fallback loop)
    SECOND_FROM_LEFT = "second_from_left"  # "Pick second from left revealed Event" (roll 2)
    RIGHTMOST = "rightmost"  # "Pick rightmost revealed Event" (roll 3)
    OPPONENTS_EVENT = "opponents_event"  # "Pick such Event" (opponent's, roll 4 or At-War fallback)
    OWN_EVENT = "own_event"  # "Pick this Event" (own Event revealed, roll 5-6 or roll-4 fallback)


class ResolveOption(str, Enum):
    A = "A"
    B = "B"


@dataclass(frozen=True)
class EventPickFacts:
    """Facts the die-roll cascade branches on. Which fields are actually
    consulted depends on `face` — see `decide_event_pick`."""

    face: EventDieFace
    opponent_event_revealed: bool = False  # only consulted when face == 4
    own_event_revealed: bool = False  # consulted when face in (5, 6), or as the
    # fallback when face == 4 and no Opponent Event is revealed
    at_war_with_opponent_whose_event_revealed: bool = False  # fallback when
    # "Own Event is revealed?" == NO
    is_opponents_event: bool = False  # only consulted for picks made by
    # position (LEFTMOST / SECOND_FROM_LEFT / RIGHTMOST)
    event_has_d_icon: bool = False  # whether the picked Event card shows the
    # (d) icon referenced by GENERAL_EVENT_RULES["gaining_losing_d"]


@dataclass(frozen=True)
class EventPickDecision:
    pick: EventPick
    resolve_option: ResolveOption
    gain_bp: int = 1  # every terminal pick box says "Gain 1 BP"
    note: str = ""


def decide_event_pick(f: EventPickFacts) -> EventPickDecision:
    """Walk the die-roll half of the EVENT Action flowchart (rows '1'
    through '5-6') and return which Event to pick and whether to resolve
    option A) or option B) on it."""

    if f.face is EventDieFace.FOUR:
        if f.opponent_event_revealed:
            return _terminal(
                EventPick.OPPONENTS_EVENT,
                ResolveOption.B,
                f,
                "Opponent Event revealed on roll of 4 -> pick it directly.",
            )
        return _own_event_check(f)

    if f.face in (EventDieFace.FIVE, EventDieFace.SIX):
        return _own_event_check(f)

    pick_by_face = {
        EventDieFace.ONE: EventPick.LEFTMOST,
        EventDieFace.TWO: EventPick.SECOND_FROM_LEFT,
        EventDieFace.THREE: EventPick.RIGHTMOST,
    }
    return _resolve_picked_from_row(pick_by_face[f.face], f)


def _own_event_check(f: EventPickFacts) -> EventPickDecision:
    """'Own Event is revealed?' — reached directly on a '5-6' roll, or as
    the fallback when a '4' roll's Opponent Event check is NO."""

    if f.own_event_revealed:
        return _terminal(
            EventPick.OWN_EVENT,
            ResolveOption.A,
            f,
            "Own Event revealed -> always option A) (it can't be an "
            "Opponent's Event).",
        )
    return _at_war_fallback(f)


def _at_war_fallback(f: EventPickFacts) -> EventPickDecision:
    """'At War with Opponent whose Event is revealed?' — reached when 'Own
    Event is revealed?' == NO."""

    if f.at_war_with_opponent_whose_event_revealed:
        return _terminal(
            EventPick.OPPONENTS_EVENT,
            ResolveOption.B,
            f,
            "At War with that Opponent -> pick their Event, resolve "
            "option B).",
        )
    # NO loops back to the very first die-roll pick: 'Pick leftmost revealed
    # Event' (same node as a roll of '1'), confirmed by tracing the dashed
    # arrow underneath the '1'/'2'/'3' pick boxes.
    return _resolve_picked_from_row(EventPick.LEFTMOST, f)


def _resolve_picked_from_row(pick: EventPick, f: EventPickFacts) -> EventPickDecision:
    """Shared tail for picks made by position (LEFTMOST / SECOND_FROM_LEFT /
    RIGHTMOST, including the At-War-fallback loop back to LEFTMOST): check
    'Is this an Opponent's Event?' to choose option A) or B)."""

    option = ResolveOption.B if f.is_opponents_event else ResolveOption.A
    return _terminal(pick, option, f, "Picked by position from the revealed row.")


def _terminal(
    pick: EventPick, option: ResolveOption, f: EventPickFacts, note: str
) -> EventPickDecision:
    if f.event_has_d_icon:
        note += (
            " Event card shows the (d) icon -> also apply "
            "GENERAL_EVENT_RULES['gaining_losing_d']: "
            f"{GENERAL_EVENT_RULES['gaining_losing_d']}"
        )
    return EventPickDecision(pick=pick, resolve_option=option, note=note)


# ---------------------------------------------------------------------------
# After "Resolve option A)/B) on Event" -> "Resolve Secondary Effects on
# Event" (unconditional — look up the specific effect in SECONDARY_EFFECTS):
# the closing BP/Large-province check.
# ---------------------------------------------------------------------------


class EventEndStep(str, Enum):
    DEVELOP_SMALL_TO_LARGE = "develop_small_to_large"
    END_TURN = "end_turn"


@dataclass(frozen=True)
class EventEndFacts:
    bp_available: int  # bot.bp_available, after BP gained from the pick/Secondary Effects
    large_province_count: int  # count of Bot-owned Large provinces


@dataclass(frozen=True)
class EventEndDecision:
    step: EventEndStep
    note: str = ""


def decide_event_end(f: EventEndFacts) -> EventEndDecision:
    """Final check: 'Has 10+ BP and < 8 Large provinces?' after Secondary
    Effects have been resolved."""

    if f.bp_available >= 10 and f.large_province_count < 8:
        return EventEndDecision(
            EventEndStep.DEVELOP_SMALL_TO_LARGE,
            note=(
                "Spend 2 BP to develop a Small province into a Large one. "
                "Prefer a Core Province, then a Small province without "
                "Famine (fork-and-knife icon)."
            ),
        )
    return EventEndDecision(EventEndStep.END_TURN)


if __name__ == "__main__":
    # Entry: Event Action not yet taken this round -> roll the die.
    entry = decide_event_entry(already_taken_event_action=False)
    print(entry)  # EventEntryStep.ROLL_EVENT_DIE

    # Entry: Event Action already taken -> discard the card, restart Main
    # Turn Structure.
    entry2 = decide_event_entry(already_taken_event_action=True)
    print(entry2)  # EventEntryStep.DISCARD_CARD_RESTART_MAIN_TURN

    # Roll "2": pick second-from-left revealed Event; it happens to be an
    # Opponent's Event -> resolve option B).
    facts = EventPickFacts(
        face=EventDieFace.TWO,
        is_opponents_event=True,
        event_has_d_icon=False,
    )
    decision = decide_event_pick(facts)
    print(decision)
    # EventPickDecision(pick=<EventPick.SECOND_FROM_LEFT>,
    #                    resolve_option=<ResolveOption.B>, gain_bp=1,
    #                    note='Picked by position from the revealed row.')

    # Roll "4": no Opponent Event revealed, no Own Event revealed either,
    # not at war with the Opponent whose Event is revealed -> falls all the
    # way back to picking the leftmost revealed Event by position.
    facts2 = EventPickFacts(
        face=EventDieFace.FOUR,
        opponent_event_revealed=False,
        own_event_revealed=False,
        at_war_with_opponent_whose_event_revealed=False,
        is_opponents_event=False,
    )
    decision2 = decide_event_pick(facts2)
    print(decision2)  # pick=LEFTMOST, resolve_option=A

    # Roll "5": Own Event not revealed, but Bot IS at war with the Opponent
    # whose Event is revealed, and that Event shows the (d) icon.
    facts3 = EventPickFacts(
        face=EventDieFace.FIVE,
        own_event_revealed=False,
        at_war_with_opponent_whose_event_revealed=True,
        event_has_d_icon=True,
    )
    decision3 = decide_event_pick(facts3)
    print(decision3)
    # pick=OPPONENTS_EVENT, resolve_option=B, note mentions GENERAL_EVENT_RULES['gaining_losing_d']

    # Closing check: 11 BP available, 5 Large provinces -> develop a Small
    # province into a Large one.
    end = decide_event_end(EventEndFacts(bp_available=11, large_province_count=5))
    print(end)  # EventEndDecision(step=<EventEndStep.DEVELOP_SMALL_TO_LARGE>, ...)

    # Closing check: only 4 BP available -> straight to END TURN.
    end2 = decide_event_end(EventEndFacts(bp_available=4, large_province_count=5))
    print(end2)  # EventEndDecision(step=<EventEndStep.END_TURN>, note='')

    # Reference-data lookups (General Event Rules / Secondary Effects).
    print(GENERAL_EVENT_RULES["may_declare_war"])
    print(SECONDARY_EFFECTS["pirates"])
