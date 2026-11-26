"""Papal Curia Action for a bot's turn, per Solo & Bot Rules p.12 (bottom half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 12, "Papal Curia Action" flowchart (bottom half of the page — "Naval
Action" occupies the top half and is a separate diagram/module). Subtitle
under the banner: "(Bot Card: 14; Bot Card, 2nd Action: 15)" — this chart is
entered either as Bot Card 14's first Action, or as Bot Card 15's second
Action (see `BOT_CARD_ACTIONS` in `main_turn_structure.py`, where card 15 is
`CardDef("Convert", "Papal Curia", "Military", 2)`).

This diagram terminates in one of three ways: an in-place action that simply
ends the turn (gaining a Cardinal, or Excommunicating an Opponent), a
hand-off to Bot Card resolution's second-action fallback (reuses the
`PERFORM_SECOND_ACTION`/`SCORE_CONSOLATION` concept already modeled in
`main_turn_structure.py`'s `CardStep`), or — launching a Crusade — a hand-off
to the MILITARY flowchart, modeled here as the terminal
`PapalCuriaAction.GO_TO_MILITARY_CRUSADE` per this task's instructions ("Go
to: MILITARY / Select valid Crusade target, and skip directly to Declare War
step"); Military Action itself is a separate module/diagram and is not
reimplemented here.

The page was dense enough (five diamonds, two converging chains, one shared
status fact) that several things were only confirmed by cropping the PDF at
400 DPI:

  - "Has Catholic State Religion?" = NO drops straight down to "Perform
    second Action on card instead" — it bypasses the entire Papal
    Controller / Crusade / Excommunication subtree below it, not just the
    neighboring "Is uncontested Papal Controller?" diamond.
  - "Age I or II?" (the one reached only after "Is uncontested Papal
    Controller?" = YES) has a NO arrow that visually passes directly behind
    the "Any Catholic Opponents and no active Excom./Crusade?" diamond
    without touching it, continuing straight down to "Perform second Action
    on card instead". This mirrors the already-documented
    "Spent > left? NO skips a sibling check" pattern in
    `main_turn_structure.py` — easy to misread as feeding the diamond it
    passes behind.
  - "Excommunicate Opponent." is genuine node reuse (same pattern as
    `main_turn_structure.py`'s "Has picked Event?" and
    `actions/explore.py`'s ship/connection convergence): it is reached both
    from "Any Catholic Opponents and no active Excom./Crusade?" = YES (the
    uncontested-Papal-Controller chain) and from "Is Papal Controller, in
    Age I or II, and can use Excommunication to remove an Opponent's
    Cardinal?" = YES (the NOT-uncontested chain) — both arrows merge into
    one shared action box, then one shared END TURN.
  - "Place [Cardinal] in the leftmost regular Papal Curia slot." has its own
    independent black/solid (unconditional) arrow into END TURN; it does
    *not* feed "Perform second Action on card instead" — two NO-branch
    dashed lines happen to run visually alongside/behind it on their way to
    that box, which at normal zoom looks like a shared exit.
  - Icon identification: the small hat-shaped icon ("an Opponent's [icon]",
    "Place [icon] in the leftmost...slot", "...and 1 [icon]") is the
    Cardinal piece — modeled as the `cardinal` resource throughout. The
    shield icon in "Place Crusade token and a [icon] on such Area" was
    cross-checked against the *Naval Action* diamond on the top half of
    this same page ("Has < 3 Colonial [icon]...") and is the same shape —
    i.e. it is a `colonial_markers` token (per this project's existing
    naming from `actions/explore.py`), reused here to mark the Crusade's
    target Area rather than a distant province.

Resolved via the main rulebook (`files/general/Instrukcja_EU_PL_TXT.pdf`,
section 19.1 "Kardynałowie"), not just this page in isolation:
  - "Uncontested Papal Controller" ("zaufany zarządca papieski", lit.
    "trusted Papal administrator") vs. plain "Papal Controller" ("zarządca
    papieski"): a Realm with strictly MORE Cardinals (minimum 2) than every
    other Realm is the uncontested one and gets every Papal bonus,
    including the Prestige one. If 2+ Realms TIE for the most Cardinals,
    the tiebreak winner (whoever's Cardinal sits furthest left on the Curia
    track) is the plain Papal Controller and gets every Papal bonus EXCEPT
    the Prestige one -- "ponieważ przysługuje ona wyłącznie zaufanemu
    zarządcy" ("since that one belongs exclusively to the trusted
    administrator"). `is_uncontested_papal_controller` and
    `is_papal_controller` remain two separate caller-supplied facts (this
    diagram doesn't need the raw Cardinal counts, just which bucket the Bot
    falls into), but their meaning is now textually confirmed, not guessed.
  - The icon in "must discard 4 [icon] from Catholic Areas" is Wpływ
    (Influence, legend letter "I") -- confirmed by the same rulebook
    section's Excommunicate-the-ruler text matching verbatim: "musi
    odrzucić swoje 4 I z obszarów katolickich" ("must discard their 4
    Influence from Catholic areas"). Surfaced as free text in
    `PapalCuriaDecision.note` rather than a named fact/resource, since nothing
    in this flowchart ever branches on it -- it's a flat consequence of
    Excommunication.

Still open:
  - The regular Papal Curia track's slot capacity (how many cardinals it
    holds before one falls off into supply) is not printed on this page;
    `place_cardinal_on_track` below takes it as a `capacity` parameter
    rather than hard-coding a number.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class PapalCuriaAction(str, Enum):
    GAIN_CARDINAL = "gain_cardinal"
    EXCOMMUNICATE_OPPONENT = "excommunicate_opponent"
    GO_TO_MILITARY_CRUSADE = "go_to_military_crusade"
    PERFORM_SECOND_ACTION = "perform_second_action"


@dataclass(frozen=True)
class PapalCuriaFacts:
    """The narrow facts the Papal Curia Action flowchart (p.12, bottom half)
    branches on. Field names follow each diamond's wording; `age_I_or_II`
    and `has_active_excommunication_or_crusade` are each asked about from
    two different diamonds on the page and are modeled as single shared
    facts rather than duplicated ones (see module docstring)."""

    has_catholic_state_religion: bool  # "Has Catholic State Religion?"
    # "Is uncontested Papal Controller?" -- Bot has strictly MORE Cardinals
    # (min. 2) than every other Realm (Instrukcja 19.1: "zaufany zarządca
    # papieski"). Gets every Papal bonus, including Prestige.
    is_uncontested_papal_controller: bool
    age_I_or_II: bool  # "Age I or II?" (shared with the lower diamond's compound condition)
    adjacent_to_muslim_2plus_provinces: bool  # "...Area with 2+ Provinces Owned by Muslim Realms..."
    has_active_excommunication_or_crusade: bool  # Bot already has an active Excom./Crusade in play
    has_catholic_opponents: bool  # "Any Catholic Opponents..."
    # "Is Papal Controller" (unqualified) -- Bot won the leftmost-on-track
    # tiebreak among 2+ Realms tied for the most Cardinals (Instrukcja
    # 19.1: "zarządca papieski"). Gets every Papal bonus EXCEPT Prestige.
    # Mutually exclusive with `is_uncontested_papal_controller`.
    is_papal_controller: bool
    can_excommunicate_opponent_cardinal: bool  # "...can use Excommunication to remove an Opponent's Cardinal?"


@dataclass(frozen=True)
class PapalCuriaDecision:
    action: PapalCuriaAction
    note: str = ""


def decide_papal_curia_action(f: PapalCuriaFacts) -> PapalCuriaDecision:
    """Walk the Papal Curia Action flowchart (page 12, bottom half) from
    START to its terminal action. Does not resolve MILITARY/Crusade target
    selection internally (separate module/diagram) — callers that receive
    `GO_TO_MILITARY_CRUSADE` hand off there directly, skipping to the
    Declare War step as the diagram instructs."""

    if not f.has_catholic_state_religion:
        return PapalCuriaDecision(PapalCuriaAction.PERFORM_SECOND_ACTION)

    if f.is_uncontested_papal_controller:
        return _uncontested_controller_chain(f)

    # NOT uncontested Papal Controller: the only other path to acting is the
    # (possibly-contested) Papal Controller + Age I/II + valid Excommunication
    # target check; otherwise fall back to just gaining a Cardinal.
    if f.is_papal_controller and f.age_I_or_II and f.can_excommunicate_opponent_cardinal:
        return PapalCuriaDecision(
            PapalCuriaAction.EXCOMMUNICATE_OPPONENT,
            note=(
                "Excommunicate Opponent. Opponent loses 1 Prestige and 1 Cardinal, "
                "and must discard 4 Influence from Catholic Areas."
            ),
        )

    return PapalCuriaDecision(
        PapalCuriaAction.GAIN_CARDINAL,
        note=(
            "Place a Cardinal in the leftmost regular Papal Curia slot. "
            "If Bot is now Papal Controller: remove Excommunication on own Realm, if any."
        ),
    )


def _uncontested_controller_chain(f: PapalCuriaFacts) -> PapalCuriaDecision:
    """Reached when `is_uncontested_papal_controller` is True: Age I/II check,
    then either launch a Crusade, Excommunicate a Catholic Opponent, or (if
    Age I/II fails) fall straight through to the second-action fallback —
    confirmed by cropping that this NO arrow does not touch the "Any
    Catholic Opponents" diamond it passes behind."""

    if not f.age_I_or_II:
        return PapalCuriaDecision(PapalCuriaAction.PERFORM_SECOND_ACTION)

    if f.adjacent_to_muslim_2plus_provinces and not f.has_active_excommunication_or_crusade:
        return PapalCuriaDecision(
            PapalCuriaAction.GO_TO_MILITARY_CRUSADE,
            note=(
                "Place Crusade token and a colonial marker on such Area. Score 1 "
                "Prestige. Recruit 2 Units if able (prefer Area where Bot has a "
                "Merchant). Select valid Crusade target, and skip directly to the "
                "Declare War step."
            ),
        )

    if f.has_catholic_opponents and not f.has_active_excommunication_or_crusade:
        return PapalCuriaDecision(
            PapalCuriaAction.EXCOMMUNICATE_OPPONENT,
            note=(
                "Excommunicate Opponent. Opponent loses 1 Prestige and 1 Cardinal, "
                "and must discard 4 Influence from Catholic Areas."
            ),
        )

    return PapalCuriaDecision(PapalCuriaAction.PERFORM_SECOND_ACTION)


# ---------------------------------------------------------------------------
# Papal Curia track mechanics for GAIN_CARDINAL (not pictured on this page as
# a diamond/box detail — the "leftmost regular slot" shift-and-overflow rule
# matches the Poland/card-15 example worked through earlier in this project).
# ---------------------------------------------------------------------------


def place_cardinal_on_track(
    track: tuple[str, ...], bot_id: str, capacity: int
) -> tuple[tuple[str, ...], Optional[str]]:
    """Place `bot_id`'s Cardinal in the leftmost (slot 1) regular Papal Curia
    slot; every existing Cardinal shifts one slot right. If that pushes a
    Cardinal off the far end of the track, it returns to supply — the second
    return value names whose Cardinal fell off (None if the track wasn't
    full). `capacity` (the track's regular slot count) is not printed on
    this page and must be supplied by the caller from the physical board /
    bot-state description.
    """

    new_track = (bot_id,) + tuple(track)
    if len(new_track) > capacity:
        return new_track[:capacity], new_track[capacity]
    return new_track, None


if __name__ == "__main__":
    # Sanity check from this session: Poland, Catholic, at peace, drew card
    # 15 (Convert fails -> Papal Curia 2nd action). Not uncontested Papal
    # Controller; also not even a (contested) Papal Controller, so the
    # Excommunicate branch's AND short-circuits to False regardless of the
    # other two facts -> falls to GAIN_CARDINAL.
    poland_facts = PapalCuriaFacts(
        has_catholic_state_religion=True,
        is_uncontested_papal_controller=False,
        age_I_or_II=True,
        adjacent_to_muslim_2plus_provinces=False,
        has_active_excommunication_or_crusade=False,
        has_catholic_opponents=True,
        is_papal_controller=False,
        can_excommunicate_opponent_cardinal=False,
    )
    decision = decide_papal_curia_action(poland_facts)
    print(decision)
    # PapalCuriaDecision(action=<PapalCuriaAction.GAIN_CARDINAL>, note='Place a
    # Cardinal in the leftmost regular Papal Curia slot. ...')

    # Apply the track mechanic from the same example: Poland (POL) gains a
    # cardinal; track already has 4 Cardinals and capacity is 4 regular slots
    # -> POL goes to slot 1, others shift right, the 4th (oldest) falls off.
    new_track, fell_off = place_cardinal_on_track(
        track=("FRA", "ENG", "CAS", "VEN"), bot_id="POL", capacity=4
    )
    print(new_track, fell_off)  # ('POL', 'FRA', 'ENG', 'CAS') VEN

    # Not Catholic at all -> second-action fallback, regardless of anything else.
    not_catholic = PapalCuriaFacts(
        has_catholic_state_religion=False,
        is_uncontested_papal_controller=True,
        age_I_or_II=True,
        adjacent_to_muslim_2plus_provinces=True,
        has_active_excommunication_or_crusade=False,
        has_catholic_opponents=True,
        is_papal_controller=True,
        can_excommunicate_opponent_cardinal=True,
    )
    print(decide_papal_curia_action(not_catholic))
    # PapalCuriaDecision(action=<PapalCuriaAction.PERFORM_SECOND_ACTION>, note='')

    # Uncontested Papal Controller, Age I/II, adjacent to 2+ Muslim-owned
    # Provinces, no active Excom./Crusade -> launch a Crusade, hand off to MILITARY.
    crusade_facts = PapalCuriaFacts(
        has_catholic_state_religion=True,
        is_uncontested_papal_controller=True,
        age_I_or_II=True,
        adjacent_to_muslim_2plus_provinces=True,
        has_active_excommunication_or_crusade=False,
        has_catholic_opponents=False,
        is_papal_controller=True,
        can_excommunicate_opponent_cardinal=False,
    )
    print(decide_papal_curia_action(crusade_facts))
    # PapalCuriaDecision(action=<PapalCuriaAction.GO_TO_MILITARY_CRUSADE>, note='Place
    # Crusade token and a colonial marker on such Area. ...')

    # Uncontested Papal Controller, Age I/II, not adjacent to 2+ Muslim Provinces,
    # but has Catholic Opponents and no active Excom./Crusade -> Excommunicate.
    excom_facts = PapalCuriaFacts(
        has_catholic_state_religion=True,
        is_uncontested_papal_controller=True,
        age_I_or_II=True,
        adjacent_to_muslim_2plus_provinces=False,
        has_active_excommunication_or_crusade=False,
        has_catholic_opponents=True,
        is_papal_controller=True,
        can_excommunicate_opponent_cardinal=False,
    )
    print(decide_papal_curia_action(excom_facts))
    # PapalCuriaDecision(action=<PapalCuriaAction.EXCOMMUNICATE_OPPONENT>, note='Excommunicate
    # Opponent. ...')

    # Uncontested Papal Controller but NOT Age I/II -> straight to second
    # action, bypassing the "Any Catholic Opponents" check entirely (the
    # arrow-routing point confirmed by cropping).
    not_age_facts = PapalCuriaFacts(
        has_catholic_state_religion=True,
        is_uncontested_papal_controller=True,
        age_I_or_II=False,
        adjacent_to_muslim_2plus_provinces=False,
        has_active_excommunication_or_crusade=False,
        has_catholic_opponents=True,
        is_papal_controller=True,
        can_excommunicate_opponent_cardinal=True,
    )
    print(decide_papal_curia_action(not_age_facts))
    # PapalCuriaDecision(action=<PapalCuriaAction.PERFORM_SECOND_ACTION>, note='')
