"""EXPLORE Action for a bot's turn, per Solo & Bot Rules p.13 (top half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 13, "Explore Action" flowchart (reached from NAVAL and COLONIZE Actions,
or Bot Card 11).

Two distinct bot resources appear throughout this diagram and must not be
confused: `colonial_markers` (the shield/flag token placed on a Province or
Territory to claim it for the Bot — "Has 3+ Colonial [marker]?", "Place
[marker] on...") and `colonists` (the population token spent by the COLONIZE
action and checked by "Has 2+ [colonist]?" here). `bp_available` is the same
BP field as in `main_turn_structure.py`.

This diagram is considerably denser than the Main Turn Structure (p.7) — it
was reconstructed by cropping the PDF page at 400 DPI in several passes to
resolve genuinely ambiguous arrow crossings. Two points are worth flagging
for anyone checking this against the physical page:

  - There are TWO distinct "Vacant Territory with a '1' adjacent to..." hexes
    in sequence — one checking adjacency to the Bot's own Areas, one checking
    adjacency to the Bot's Ships (`vacant_territory_adjacent_own_areas` /
    `vacant_territory_adjacent_ships` below) — not one hex reused twice.
  - "Could placing a Ship bring Bot closer to establishing a connection?" and
    the "Score = 2 + colonists, discard" action are each reached from two
    different places in the chart (dead end of the ship/connection branch
    *and* dead end of the distant-discovery/die-roll branch) and converge on
    the same next step — this is intentional node reuse, matching the same
    pattern already seen on p.7 with "Has picked Event?".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ExploreStep(str, Enum):
    ROLL_TRADE_DIE = "roll_trade_die"
    PLACE_SHIP_NEW_TRADE_NODE = "place_ship_new_trade_node"
    PLACE_SHIP_SHORTEST_ROUTE = "place_ship_shortest_route"
    RESEARCH_QFTNW_FREE = "research_qftnw_free"
    GO_TO_COLONIZE = "go_to_colonize"
    SCORE_AND_DISCARD_COLONISTS = "score_and_discard_colonists"


@dataclass(frozen=True)
class ExploreFacts:
    """The narrow facts the entry portion of the flowchart (before any trade
    die roll) branches on."""

    has_3plus_colonial_markers: bool  # "Has 3+ Colonial [marker]?"
    vacant_territory_adjacent_own_areas: bool
    vacant_territory_adjacent_ships: bool
    can_place_ship_to_explore: bool  # "Can place a Ship in a Sea Zone where it can Explore?"
    ship_could_reach_new_explorable_sea_zone: bool
    has_qftnw_idea: bool  # Researched "Quest for the New World"
    colonial_connected_to_capital: bool  # chain of Areas/Ships to Capital
    ship_could_help_establish_connection: bool
    colonists: int


@dataclass(frozen=True)
class EntryDecision:
    step: ExploreStep
    needs_naval_battle_check: bool = False  # True after placing a Ship: resolve via naval_battle_outcome()
    note: str = ""


def decide_explore_entry(f: ExploreFacts) -> EntryDecision:
    """Walk the EXPLORE flowchart from START up to the first action/handoff —
    either triggering the trade die roll, placing a Ship (caller must then
    call `naval_battle_outcome`), researching QftNW for free, handing off to
    COLONIZE, or the colonist/marker consolation score."""

    if f.has_3plus_colonial_markers:
        return EntryDecision(ExploreStep.ROLL_TRADE_DIE)

    if f.vacant_territory_adjacent_own_areas:
        if f.vacant_territory_adjacent_ships:
            return EntryDecision(ExploreStep.ROLL_TRADE_DIE)
        return _ship_chain(f)

    if f.has_qftnw_idea:
        return _connection_chain(f)
    return EntryDecision(
        ExploreStep.RESEARCH_QFTNW_FREE,
        note="Score Prestige as normal and update Bot's Idea Track.",
    )


def _ship_chain(f: ExploreFacts) -> EntryDecision:
    """'Vacant Territory adj. own Areas' = YES, 'adj. Ships' = NO branch:
    try to place a Ship toward a new Sea Zone to explore, else fall through
    to the shared connection-building chain."""

    if f.can_place_ship_to_explore:
        return EntryDecision(
            ExploreStep.PLACE_SHIP_NEW_TRADE_NODE,
            needs_naval_battle_check=True,
            note="Prefer adjacent to new Distant Trade Node when possible.",
        )
    if f.ship_could_reach_new_explorable_sea_zone:
        return EntryDecision(
            ExploreStep.PLACE_SHIP_SHORTEST_ROUTE,
            needs_naval_battle_check=True,
            note="Prefer shortest route.",
        )
    return _connection_chain(f)


def _connection_chain(f: ExploreFacts) -> EntryDecision:
    """Shared tail reached both from the ship chain's dead end and from
    'Has QftNW idea?' = YES: is the Bot's colonial network connected to its
    Capital, and if so/not, can it still make progress?"""

    if f.colonial_connected_to_capital:
        if f.colonists >= 2:
            return EntryDecision(ExploreStep.GO_TO_COLONIZE)
        return EntryDecision(
            ExploreStep.SCORE_AND_DISCARD_COLONISTS,
            note=f"Score Prestige = 2 + {f.colonists}. Discard Bot's colonists + Colonial marker.",
        )

    if f.ship_could_help_establish_connection:
        return EntryDecision(
            ExploreStep.PLACE_SHIP_SHORTEST_ROUTE,
            needs_naval_battle_check=True,
            note="Prefer shortest route.",
        )
    return EntryDecision(
        ExploreStep.SCORE_AND_DISCARD_COLONISTS,
        note=f"Score Prestige = 2 + {f.colonists}. Discard Bot's colonists + Colonial marker.",
    )


# ---------------------------------------------------------------------------
# After placing a Ship (either PLACE_SHIP_* step above): does it trigger a
# Naval Battle?
# ---------------------------------------------------------------------------


class AfterShipStep(str, Enum):
    GO_TO_NAVAL_BATTLE = "go_to_naval_battle"  # gain 1 BP if victorious, then end turn
    GAIN_BP_AND_COLONIST = "gain_bp_and_colonist"  # Gain 1 BP + 1 colonist, then end turn


def naval_battle_outcome(triggers_naval_battle: bool) -> AfterShipStep:
    if triggers_naval_battle:
        return AfterShipStep.GO_TO_NAVAL_BATTLE
    return AfterShipStep.GAIN_BP_AND_COLONIST


# ---------------------------------------------------------------------------
# Trade die roll cascade (ROLL_TRADE_DIE): resumable, with a pay-the-toll
# re-roll loop.
# ---------------------------------------------------------------------------


class RollFace(str, Enum):
    """The trade die has 4 distinct face values; '1'/'2' are plain results,
    the other two carry a pirate symbol."""

    ONE = "1"
    TWO = "2"
    TWO_PIRATE = "2_pirate"
    THREE_PIRATE = "3_pirate"


class DieRollStep(str, Enum):
    PLACE_MARKER_EXACT_MATCH = "place_marker_exact_match"  # Score 2, then add trade cards, end turn
    PLACE_MARKER_ANY_ELIGIBLE = "place_marker_any_eligible"  # then add trade cards, end turn
    FALL_THROUGH_TO_CONNECTION_CHAIN = "fall_through_to_connection_chain"  # call _connection_chain
    SPEND_1_BP_AND_REROLL = "spend_1_bp_and_reroll"  # pay toll, re-roll (call again)
    REMOVE_SHIP_PIRATE_TOLL = "remove_ship_pirate_toll"  # then add trade cards, end turn


@dataclass
class TradeDieRollState:
    """One trade die roll and its resolution. `roll_matches_eligible_territory`
    / `any_eligible_distant_provinces` are only asked for plain ('1'/'2')
    results — footnote 2: a Distant Province/Territory must be adjacent to
    the Bot's own Area or Ship, and must match the rolled number."""

    face: RollFace
    bp_available: int
    roll_matches_eligible_territory: Optional[bool] = None
    any_eligible_distant_provinces: Optional[bool] = None


def next_die_roll_step(s: TradeDieRollState) -> DieRollStep:
    if s.face in (RollFace.ONE, RollFace.TWO):
        if s.roll_matches_eligible_territory:
            return DieRollStep.PLACE_MARKER_EXACT_MATCH
        if s.roll_matches_eligible_territory is False and s.any_eligible_distant_provinces:
            return DieRollStep.PLACE_MARKER_ANY_ELIGIBLE
        if s.roll_matches_eligible_territory is False and s.any_eligible_distant_provinces is False:
            return DieRollStep.FALL_THROUGH_TO_CONNECTION_CHAIN
        raise ValueError("roll_matches_eligible_territory must be answered first")

    # Pirate result (2_pirate / 3_pirate): pay a toll, or lose a Ship instead.
    if s.bp_available >= 2:
        return DieRollStep.SPEND_1_BP_AND_REROLL
    return DieRollStep.REMOVE_SHIP_PIRATE_TOLL


if __name__ == "__main__":
    # Entry: no 3+ markers, no vacant territory shortcuts, has QftNW,
    # connected to capital, 1 colonist left -> consolation score.
    facts = ExploreFacts(
        has_3plus_colonial_markers=False,
        vacant_territory_adjacent_own_areas=False,
        vacant_territory_adjacent_ships=False,
        can_place_ship_to_explore=False,
        ship_could_reach_new_explorable_sea_zone=False,
        has_qftnw_idea=True,
        colonial_connected_to_capital=True,
        ship_could_help_establish_connection=False,
        colonists=1,
    )
    decision = decide_explore_entry(facts)
    print(decision)  # EntryDecision(step=SCORE_AND_DISCARD_COLONISTS, ...)

    # Trade die: rolled "2", no exact match, but another eligible province exists.
    roll = TradeDieRollState(face=RollFace.TWO, bp_available=5)
    roll.roll_matches_eligible_territory = False
    roll.any_eligible_distant_provinces = True
    print(next_die_roll_step(roll))  # DieRollStep.PLACE_MARKER_ANY_ELIGIBLE

    # Pirate result, can afford the toll -> re-roll.
    pirate_roll = TradeDieRollState(face=RollFace.TWO_PIRATE, bp_available=3)
    print(next_die_roll_step(pirate_roll))  # DieRollStep.SPEND_1_BP_AND_REROLL
