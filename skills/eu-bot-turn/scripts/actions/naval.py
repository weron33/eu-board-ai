"""Naval Action for a bot's turn, per Solo & Bot Rules p.12 (top half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 12, "Naval Action" flowchart (top half of the page; the bottom half,
"Papal Curia Action", is a separate, unrelated diagram ported elsewhere).
Subtitle printed under the banner: "(Bot Cards: 09, 10; Bot Cards, War
Action: 11)".

Two terminal hand-offs in this diagram are modeled as terminal steps only,
not re-implemented here:
  - "Go to: NAVAL BATTLE" (small "16" page tag) -> `NavalStep.GO_TO_NAVAL_BATTLE`.
    Resolving the battle, and granting "Gain 1 BP if victorious", happens
    wherever that flowchart lives; this module just stops there.
  - "Go to: EXPLORE" (small "13" page tag) -> `NavalStep.GO_TO_EXPLORE`. The
    actual Explore Action is already ported at
    `skills/eu-bot-turn/scripts/actions/explore.py` (page 13) — do not call
    into it from here, just hand off.

This diagram's arrow routing required cropping the page at 400 DPI in
several passes to resolve real ambiguity:

  - THREE different hexagons all have a YES (green) arrow that converges on
    the same "Place Ship in such Sea Zone (prefer most Trade Nodes, then
    alphabetical)" box: "Any Sea Zone without Bot's Ships adjacent to Bot's
    Ports?", "Has 5+ Ships on Main Map?", and "Any Main Map Sea Zone without
    Bot's Ships adjacent to any of Bot's Ships?". The three green lines run
    close together and cross other arrows near that box, so each one was
    traced from its source hexagon's vertex at high zoom to confirm none of
    them actually terminates somewhere else. This is the same "shared
    convergence point" pattern already used in `actions/explore.py` ("Score =
    2 + colonists, discard" reached from two places) and `main_turn_structure.py`
    ("Has picked Event?").
  - "Has Ship adjacent to any Pirates?" (NO) and "Any Main Map Sea Zone
    without Bot's Ships adjacent to any of Bot's Ships?" (NO) are two
    *different* dashed-red arrows that independently land on the same "Draw a
    Trade Card" box, from different directions (one straight down, one a
    bent line arriving from the left) — confirmed by tracing each dash
    pattern separately at the crossing point above that box.
  - "Go to: NAVAL BATTLE" and "Remove all Pirates from such Trade Node" each
    have their own separate, nearly-parallel black arrow running straight
    down into "END TURN" — traced individually to confirm they don't
    actually cross/swap destinations.
  - "Has placed a Ship this Turn?" YES goes straight to END TURN, bypassing
    the Explore check entirely; only the NO branch falls through to "Has < 3
    Colonial marker and any Ship in, or adjacent to, an Explorable Sea Zone?".

Bot resources named consistently with the rest of the project: BP is
`bp_available` (not used by this diagram — no "Spend BP" gate appears on this
page), colonist tokens are `colonists` (not used by this diagram either), and
the distant-province claim marker is `colonial_markers`. "Ships", "Ports",
"Trade Nodes" and "Pirates" are named facts exactly as the diagram prints
them.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


# ---------------------------------------------------------------------------
# "Draw a Trade Card" box: human-adjudicated table lookup, not a decision.
# ---------------------------------------------------------------------------

DRAW_TRADE_CARD_RULES = """\
Draw a Trade Card (page 12 box text, footnotes 2 & 3): all Bots eligible to
trade in any node listed on the drawn card trade in the topmost node they
qualify for (Inland Nodes additionally require an adjacent Port). The
resolving Bot gains 3 BP if that node is a Distant Node, 2 BP otherwise —
reduced by 1 per Pirate present in that node (footnote 2). Every human player
with a Merchant in an eligible node on the card may also collect Trade
Income there; the resolving Bot then gains 2 Prestige per human player who
does so (footnote 3: 0 Prestige to Bots if playing without Missions for
human players). Which Realms/Bots are eligible for which node, and where
Merchants currently sit, is a board-state table lookup made by the human
running the session — it is not represented as control flow here."""


class NavalStep(str, Enum):
    """The terminal this Naval Action resolves to."""

    GO_TO_NAVAL_BATTLE = "go_to_naval_battle"  # Gain 1 BP if victorious, then end turn.
    GO_TO_EXPLORE = "go_to_explore"
    END_TURN = "end_turn"


@dataclass(frozen=True)
class NavalFacts:
    """The narrow facts the Naval Action flowchart branches on, named after
    the diagram's own hexagon text."""

    # "Any Hostile Sea Zone adjacent to Bot's Ports or Ships?" (footnote 1:
    # ignore Distant Sea Zones here if the Bot does not have "QftNW" — bake
    # that filter into this fact).
    any_hostile_sea_zone_adjacent_ports_or_ships: bool

    # "Any Sea Zone without Bot's Ships adjacent to Bot's Ports?"
    any_sea_zone_without_ships_adjacent_to_ports: bool

    # "Has 5+ Ships on Main Map?"
    has_5plus_ships_on_main_map: bool

    # "Any Main Map Sea Zone without Bot's Ships adjacent to any of Bot's
    # Ships?" — only consulted if the two checks above were both NO.
    any_main_map_sea_zone_without_ships_adjacent_to_ships: bool

    # "Has Ship adjacent to any Pirates?" — only consulted after a Ship was
    # actually placed via the shared "prefer most Trade Nodes" box (i.e. one
    # of the three YES branches above fired).
    ship_adjacent_to_pirates: bool

    # "Has placed a Ship this Turn?" — asked again after Draw a Trade Card /
    # Move Merchant, regardless of which path got there. The diagram treats
    # this as its own fact rather than something this function infers, so a
    # ship placed earlier in the round by other means can also make this
    # True even on a path that itself placed no Ship.
    has_placed_ship_this_turn: bool

    # "Has < 3 Colonial [marker] and any Ship in, or adjacent to, an
    # Explorable Sea Zone?" — single hexagon combining both conditions with
    # "and", exactly as printed.
    has_lt3_colonial_markers_and_ship_near_explorable_zone: bool


@dataclass(frozen=True)
class NavalDecision:
    """Result of walking the whole Naval Action flowchart. `placed_ship` /
    `removed_pirates` / `drew_trade_card` flag which of the diagram's action
    boxes fired along the way to `step`, since several different paths lead
    to the same terminal."""

    step: NavalStep
    placed_ship: bool = False
    removed_pirates: bool = False
    drew_trade_card: bool = False
    note: str = ""


def decide_naval_action(f: NavalFacts) -> NavalDecision:
    """Walk the Naval Action flowchart (page 12, top half) from START to a
    terminal step. Does not resolve NAVAL BATTLE or EXPLORE internally —
    those are separate flowcharts (pages 16 and 13 respectively); the caller
    hands off once `NavalStep.GO_TO_NAVAL_BATTLE` / `GO_TO_EXPLORE` comes
    back."""

    if f.any_hostile_sea_zone_adjacent_ports_or_ships:
        return NavalDecision(
            step=NavalStep.GO_TO_NAVAL_BATTLE,
            placed_ship=True,
            note=(
                "Place Ship in such Sea Zone (prefer adjacent to Bot's Port, "
                "then alphabetical). Gain 1 BP if victorious."
            ),
        )

    if (
        f.any_sea_zone_without_ships_adjacent_to_ports
        or f.has_5plus_ships_on_main_map
        or f.any_main_map_sea_zone_without_ships_adjacent_to_ships
    ):
        return _after_placing_ship_trade_nodes(f)

    # No eligible Sea Zone found by any of the three checks -> no Ship placed.
    return _draw_trade_card_and_continue(f, placed_ship=False)


def _after_placing_ship_trade_nodes(f: NavalFacts) -> NavalDecision:
    """Reached once a Ship has been placed via the box shared by three
    different YES branches: 'Place Ship in such Sea Zone (prefer most Trade
    Nodes, then alphabetical)'."""

    if f.ship_adjacent_to_pirates:
        return NavalDecision(
            step=NavalStep.END_TURN,
            placed_ship=True,
            removed_pirates=True,
            note=(
                "Remove all Pirates from such Trade Node (prefer node with "
                "own Merchant, then fewest Pirates)."
            ),
        )
    return _draw_trade_card_and_continue(f, placed_ship=True)


def _draw_trade_card_and_continue(f: NavalFacts, placed_ship: bool) -> NavalDecision:
    """Draw a Trade Card + Move Merchant (see `DRAW_TRADE_CARD_RULES` —
    bookkeeping, not a branch), then resolve 'Has placed a Ship this Turn?'
    and, if NO, the Explore hand-off check."""

    if f.has_placed_ship_this_turn:
        return NavalDecision(
            step=NavalStep.END_TURN,
            placed_ship=placed_ship,
            drew_trade_card=True,
            note="Move Merchant of Bots that gained BP to topmost valid node on the card.",
        )

    if f.has_lt3_colonial_markers_and_ship_near_explorable_zone:
        return NavalDecision(
            step=NavalStep.GO_TO_EXPLORE,
            placed_ship=placed_ship,
            drew_trade_card=True,
        )

    return NavalDecision(
        step=NavalStep.END_TURN,
        placed_ship=placed_ship,
        drew_trade_card=True,
    )


if __name__ == "__main__":
    # Example 1: a hostile Sea Zone is adjacent to a Port -> attack.
    facts = NavalFacts(
        any_hostile_sea_zone_adjacent_ports_or_ships=True,
        any_sea_zone_without_ships_adjacent_to_ports=False,
        has_5plus_ships_on_main_map=False,
        any_main_map_sea_zone_without_ships_adjacent_to_ships=False,
        ship_adjacent_to_pirates=False,
        has_placed_ship_this_turn=False,
        has_lt3_colonial_markers_and_ship_near_explorable_zone=False,
    )
    decision = decide_naval_action(facts)
    print(decision)
    # NavalDecision(step=<NavalStep.GO_TO_NAVAL_BATTLE>, placed_ship=True,
    #   removed_pirates=False, drew_trade_card=False, note="Place Ship in
    #   such Sea Zone (prefer adjacent to Bot's Port, then alphabetical).
    #   Gain 1 BP if victorious.")

    # Example 2: no hostile zone; an empty Sea Zone adjacent to a Port is
    # free, ship placed there finds Pirates adjacent -> remove them, end turn.
    facts = NavalFacts(
        any_hostile_sea_zone_adjacent_ports_or_ships=False,
        any_sea_zone_without_ships_adjacent_to_ports=True,
        has_5plus_ships_on_main_map=False,
        any_main_map_sea_zone_without_ships_adjacent_to_ships=False,
        ship_adjacent_to_pirates=True,
        has_placed_ship_this_turn=True,
        has_lt3_colonial_markers_and_ship_near_explorable_zone=False,
    )
    decision = decide_naval_action(facts)
    print(decision)
    # NavalDecision(step=<NavalStep.END_TURN>, placed_ship=True,
    #   removed_pirates=True, drew_trade_card=False, note="Remove all
    #   Pirates from such Trade Node (prefer node with own Merchant, then
    #   fewest Pirates).")

    # Example 3: no hostile zone, no empty zone near Ports, fewer than 5
    # Ships, no eligible Main Map zone either -> no Ship placed, draw Trade
    # Card, hasn't placed a Ship this turn, and qualifies for Explore.
    facts = NavalFacts(
        any_hostile_sea_zone_adjacent_ports_or_ships=False,
        any_sea_zone_without_ships_adjacent_to_ports=False,
        has_5plus_ships_on_main_map=False,
        any_main_map_sea_zone_without_ships_adjacent_to_ships=False,
        ship_adjacent_to_pirates=False,
        has_placed_ship_this_turn=False,
        has_lt3_colonial_markers_and_ship_near_explorable_zone=True,
    )
    decision = decide_naval_action(facts)
    print(decision)
    # NavalDecision(step=<NavalStep.GO_TO_EXPLORE>, placed_ship=False,
    #   removed_pirates=False, drew_trade_card=True, note='')

    # Example 4: same as 3 but doesn't qualify for Explore -> plain end turn.
    facts = NavalFacts(
        any_hostile_sea_zone_adjacent_ports_or_ships=False,
        any_sea_zone_without_ships_adjacent_to_ports=False,
        has_5plus_ships_on_main_map=False,
        any_main_map_sea_zone_without_ships_adjacent_to_ships=False,
        ship_adjacent_to_pirates=False,
        has_placed_ship_this_turn=False,
        has_lt3_colonial_markers_and_ship_near_explorable_zone=False,
    )
    decision = decide_naval_action(facts)
    print(decision)
    # NavalDecision(step=<NavalStep.END_TURN>, placed_ship=False,
    #   removed_pirates=False, drew_trade_card=True, note='')
