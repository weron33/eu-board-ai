"""DEFEND Action for a bot's turn, per Solo & Bot Rules p.8 (top half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 8, "Defend Action" flowchart — the TOP half of the page. Subtitle
printed under the banner: "(from Main Turn Structure)" — this is the
flowchart `main_turn_structure.decide_main_turn_action` hands off to via
`Action.DEFEND` when `board_status.under_attack` is true.

"Siege Action" (bottom half of the same page) is a different diagram, ported
separately as `actions/siege.py` — its own module docstring already explains
the page split. This module's three "Go to: SIEGE" boxes (badge "8") are
terminal handoffs to that module, not re-implemented here, exactly like
"Go to: LAND BATTLE" / "Go to: NAVAL BATTLE" (badge "16", page 16) and
"Go to: SPY" (badge "13", page 13).

Field names mirror `bots-state-description.md` wherever a 1:1 field already
exists: `can_siege_here` and `army_on_map` are literally `board_status
.can_siege_here` and `bot.army.on_map`; `bp_available` is `bot.bp_available`.
Everything else is a per-hex existence/comparison fact named after the
printed question, the same way `actions/explore.py` names
`vacant_territory_adjacent_own_areas` — e.g. `army_size_at_least_2x_invading
_force` for the hex "Army ≥ 2x any Invading force?", per the base rulebook's
own page-8 footnote definition "Invaders = Hostile Units in Areas with Bot's
Army."

This is the densest diagram ported so far: three dice, ~15 hexagons, and
several long arrows that cross or run parallel to unrelated lines. Every
arrow below was traced to its actual destination by cropping the page at
400 DPI across more than a dozen overlapping tiles (not a casual read), and
six points are worth flagging explicitly for anyone checking this against
the physical page:

  1. CORRECTION (confirmed by the user against the physical page, and
     re-verified here by pixel-tracing the rendered PDF at 400 DPI): the
     entry hex "Has 2+ [BP] left, and Army in an Area where it can Siege
     Provinces?" has a NO arrow — a short dashed line, bending once — that
     lands squarely on "Army ≥ 2x any Invading force?", the SAME hex the 5-6
     die-roll branch above also feeds (its arrowhead sits immediately beside
     the die's own "5-6" arrowhead, both entering that hex's top-left point).
     It does NOT skip the Army-buildup cluster to land on "Can placing a Ship
     sufficiently increase MAC in Area with Invaders?" as an earlier pass at
     this page concluded — that reading mistook a difference in where two
     dashed lines happened to separate (see point 4) for where this one
     actually ends. `decide_defend_action` reuses `_army_buildup_chain` for
     this NO, same as the 5-6 roll, just without needing a roll first.

  2. "Any Areas with Bot's Army where Army would not trigger a Battle?" has a
     NO arrow drawn as a long dashed line that runs along the very top of
     the page, then straight down the full right margin, passing directly
     along the top-right corner of "Invaders in any Area where Bot's MAC ≥
     Invading force?" close enough to look connected. A tight crop of just
     that corner shows a clean gap: the line passes the hex without
     touching it, continues down, and only bends left at the very bottom of
     the page into "Place Army in the Area with the smallest Invading
     force."

  3. "Triggers Naval Battle?" has its own, separate NO arrow that crosses
     (not joins) the long line from point 2 roughly two-thirds of the way
     down the right margin — the two dashed lines run side by side for a
     stretch and look like one. A continuous vertical-strip crop of that
     whole margin shows they stay separate: point 2's line ends at "Place
     Army in the Area with the smallest Invading force", this one continues
     straight down to END TURN.

  4. "Invaders in any Area where Bot's MAC ≥ Invading force?" has a drawn
     YES arrow (-> "Place Army in the Area with the largest Invading force
     that qualifies" -> Go to: LAND BATTLE). Its NO arrow (confirmed by the
     table) feeds "Can placing a Ship sufficiently increase MAC in Area with
     Invaders?" — the same hex `_ship_naval_chain` already implements for
     the entry hex's own NO (point 1). `_army_on_map_chain` below reuses
     that function rather than re-walking the ship/naval cluster a second
     time.

  5. The second icon in "Has 2+ [BP] left and more [icon]?" is a small
     soldier figure with a star, not a colonist or Idea icon. Read as "Units
     available in the recruitment supply" (`bot.army.reserve` per
     `bots-state-description.md`: "rezerwa do rekrutacji" / "Potencjał
     mobilizacyjny"), matching the very next box, "Spend 2 [BP] to recruit
     7/9/11 Units." Confirmed by the user against the physical icon.

  6. The bottom-most hex, "Any Area with Enemy Army, where Army would not
     trigger a Battle, which is adjacent by land or connected via Naval
     Bridge to Bot's Realm?", only has a drawn green YES arrow. Its
     fallthrough is a plain solid BLACK line straight to END TURN — not a
     red dashed NO, as the page-7 legend would suggest. The routing itself
     is unambiguous (there is only one other line leaving that hex and it
     runs straight to END TURN along the page's bottom border); only the
     line's color deviates from the legend, which reads as a minor printing
     inconsistency rather than a second branch to resolve.

Two hexes that *look* like duplicates are intentionally treated as the same
underlying fact: "Has 2+ [BP] left, and Army in an Area where it can Siege
Provinces?" (asked right after DEFEND, when there are Invaders) and the plain
"Army Deployed in an Area where it can Siege Provinces?" (asked when there
are no Invaders, and again in the Army-buildup loop below) both reduce to
`board_status.can_siege_here` — the first just adds a BP clause on top.
`decide_defend_action` reuses the single `can_siege_here` field for both.

Two action boxes feed back into a question already answered earlier in the
same walk with a fact that the action itself changes ("Spend 2 [BP] to
recruit 7/9/11 Units" changes Army size, which the "Army ≥ 2x/any Invading
force?" hexes already consumed). Resolving that for real requires the table
to be re-checked, so — mirroring `next_card_step` / `next_die_roll_step` in
the sibling modules — `decide_defend_action` returns `DefendStep.RECRUIT
_UNITS` as its own result; the caller performs the recruit on the board and
calls `decide_defend_action` again with refreshed `army_size_at_least_2x
_invading_force` (and, if it changed, `can_siege_here`) to continue. "If
Army < 3 Units: Increase Army size to 3 Units." by contrast does NOT feed
back into any already-asked fact (the next hex, "Any Area with Bot's Army
that are Occupied, and no Invaders?", does not depend on Army size), so it
is folded into the returned `note` instead of its own pausable step.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class DefendStep(str, Enum):
    """Where `decide_defend_action` landed. The `GO_TO_*` members are
    terminal handoffs to another module's own flowchart (not resolved here);
    every other member is itself the end of this Action (turn ends after
    it), except `RECRUIT_UNITS`, which pauses for the caller to re-derive
    facts and call `decide_defend_action` again (see module docstring)."""

    GO_TO_SIEGE = "go_to_siege"  # badge "8": actions/siege.py. Gain 1 BP (per this diagram's own box).
    GO_TO_LAND_BATTLE = "go_to_land_battle"  # badge "16", page 16. Gain 1 BP if victorious.
    GO_TO_NAVAL_BATTLE = "go_to_naval_battle"  # badge "16", page 16. Gain 1 BP if victorious.
    GO_TO_SPY = "go_to_spy"  # badge "13", page 13.

    RECRUIT_UNITS = "recruit_units"  # non-terminal: see module docstring.

    PLACE_ARMY_NO_HOSTILE_UNITS = "place_army_no_hostile_units"
    PLACE_ARMY_SMALLEST_INVADING_FORCE = "place_army_smallest_invading_force"
    PLACE_ARMY_HIGHEST_TAX_ENEMY_AREA = "place_army_highest_tax_enemy_area"
    PLACE_SHIP_EXTEND_NAVAL_BRIDGE = "place_ship_extend_naval_bridge"

    END_TURN = "end_turn"


@dataclass(frozen=True)
class DefendFacts:
    """The narrow facts the Defend Action flowchart branches on."""

    bp_available: int  # bot.bp_available ("🪙 left")

    any_area_with_invaders: bool
    # "Any Area with Invaders?" (footnote, printed on this half of the page:
    # "Invaders = Hostile Units in Areas with Bot's Army.")

    can_siege_here: bool  # board_status.can_siege_here
    # Backs BOTH "Has 2+ [BP] left, and Army in an Area where it can Siege
    # Provinces?" (combined below with bp_available >= 2) and the plain
    # "Army Deployed in an Area where it can Siege Provinces?" — see module
    # docstring for why these are the same fact.

    army_size_at_least_2x_invading_force: bool  # "Army ≥ 2x any Invading force?"
    army_size_at_least_invading_force: bool  # "Army ≥ any Invader's force?"

    has_units_in_reserve: bool
    # "Has 2+ [BP] left and more [Units]?" (combined below with bp_available
    # >= 2) — icon identification for "[Units]" is best-effort; see docstring
    # point 5.

    army_on_map: bool  # bot.army.on_map — "Army is on the map?"

    any_own_area_avoids_battle: bool
    # "Any Areas with Bot's Army where Army would not trigger a Battle?"

    any_invaders_where_mac_covers_force: bool
    # "Invaders in any Area where Bot's MAC ≥ Invading force?" (MAC =
    # board_status.local_army_capacity, Maximum Army Capacity, footnote on
    # this half of the page; see p.5).

    has_occupied_own_area_without_invaders: bool
    # "Any Area with Bot's Army that are Occupied, and no Invaders?"

    can_ship_increase_mac_enough_for_invaders: bool
    # "Can placing a Ship sufficiently increase MAC in Area with Invaders?"

    has_enemy_area_reachable_without_battle: bool
    # "Any Area with Enemy Army, where Army would not trigger a Battle, which
    # is adjacent by land or connected via Naval Bridge to Bot's Realm?"

    # Physical dice: only read when the corresponding branch is actually
    # reached, same resumable-input shape as `TradeDieRollState` in
    # actions/explore.py. `_require_roll` raises if one is missing.
    siege_or_buildup_roll: Optional[int] = None  # 1-4 / 5-6, after the entry "Has 2+ BP..." hex
    ship_placement_roll: Optional[int] = None  # 1-4 / 5-6, after "Can placing a Ship..." hex
    k_fallback_roll: Optional[int] = None  # 1-2 / 3-4 / 5-6, after "...Occupied, and no Invaders?"


@dataclass(frozen=True)
class DefendOutcome:
    step: DefendStep
    needs_naval_battle_check: bool = False  # True after PLACE_SHIP_EXTEND_NAVAL_BRIDGE: resolve via naval_battle_outcome()
    note: str = ""


def _require_roll(roll: Optional[int], field_name: str) -> int:
    if roll is None:
        raise ValueError(f"{field_name} must be supplied (1-6) to resolve this branch")
    if not 1 <= roll <= 6:
        raise ValueError(f"{field_name} must be a value from 1 to 6, got {roll}")
    return roll


def decide_defend_action(f: DefendFacts) -> DefendOutcome:
    """Walk the Defend Action flowchart (page 8, top half) from START to a
    terminal step. Does not resolve SIEGE/LAND BATTLE/NAVAL BATTLE/SPY
    internally — those are separate flowcharts the caller hands off to once
    the matching `DefendStep.GO_TO_*` comes back."""

    if f.any_area_with_invaders:
        if f.bp_available >= 2 and f.can_siege_here:
            roll = _require_roll(f.siege_or_buildup_roll, "siege_or_buildup_roll")
            if roll <= 4:
                return DefendOutcome(DefendStep.GO_TO_SIEGE, note="Gain 1 BP.")
            return _army_buildup_chain(f)
        # NO (confirmed by the user against the physical page, pixel-traced):
        # lands directly on "Army ≥ 2x any Invading force?" -- the same hex
        # the 5-6 die roll above also feeds -- not on the ship/naval cluster.
        return _army_buildup_chain(f)

    return _army_deployed_can_siege_chain(f)


def _army_deployed_can_siege_chain(f: DefendFacts) -> DefendOutcome:
    """"Army Deployed in an Area where it can Siege Provinces?" — reached
    both from "Any Area with Invaders?" = NO (entry) and from the Army-buildup
    loop's "Army ≥ any Invader's force?" = NO (shared node, same hex)."""

    if f.can_siege_here:
        return DefendOutcome(DefendStep.GO_TO_SIEGE, note="Gain 1 BP.")
    return _k_occupied_area_chain(
        f, note_prefix="If Army < 3 Units, increase Army size to 3 Units first. "
    )


def _army_buildup_chain(f: DefendFacts) -> DefendOutcome:
    """"Army ≥ 2x any Invading force?" down through the recruit loop and
    "Army ≥ any Invader's force?", reached both after the entry die rolls
    5-6 AND directly from the entry hex's own NO (docstring point 1) --
    the two inputs land on the same hex, one via the die, one without."""

    if f.army_size_at_least_2x_invading_force:
        return _army_on_map_chain(f)

    if f.bp_available >= 2 and f.has_units_in_reserve:
        return DefendOutcome(
            DefendStep.RECRUIT_UNITS,
            note=(
                "Spend 2 BP to recruit 7/9/11 Units (count set by Difficulty "
                "Level, footnote 1). Then call decide_defend_action again "
                "with refreshed army_size_at_least_2x_invading_force to "
                "re-check 'Army ≥ 2x any Invading force?'."
            ),
        )

    if f.army_size_at_least_invading_force:
        return _army_on_map_chain(f)

    # "Army ≥ any Invader's force?" = NO loops back to the same
    # "Army Deployed in an Area where it can Siege Provinces?" hex as entry.
    return _army_deployed_can_siege_chain(f)


def _army_on_map_chain(f: DefendFacts) -> DefendOutcome:
    """"Army is on the map?" -> (YES) "Invaders in any Area where Bot's
    MAC ≥ Invading force?"; (NO) the no-safe-area / fallback cluster."""

    if not f.army_on_map:
        return _no_safe_area_chain(f)

    if f.any_invaders_where_mac_covers_force:
        return DefendOutcome(
            DefendStep.GO_TO_LAND_BATTLE,
            note=(
                "Place Army in the Area with the largest Invading force "
                "that qualifies (prefer PR Enemy); check for MAC. Gain 1 BP "
                "if victorious."
            ),
        )

    # Confirmed by the table: this hex's NO feeds "Can placing a Ship
    # sufficiently increase MAC in Area with Invaders?" — the same hex
    # `_ship_naval_chain` already implements for the entry hex's own NO.
    return _ship_naval_chain(f)


def _no_safe_area_chain(f: DefendFacts) -> DefendOutcome:
    """"Any Areas with Bot's Army where Army would not trigger a Battle?" —
    reached when the Army is not on the map."""

    if f.any_own_area_avoids_battle:
        return DefendOutcome(
            DefendStep.PLACE_ARMY_NO_HOSTILE_UNITS,
            note=(
                "Check for MAC. Prefer Area with the highest Tax Value of "
                "own Areas Occupied by Enemies/Rebels, then own Capital "
                "Area."
            ),
        )
    return DefendOutcome(
        DefendStep.PLACE_ARMY_SMALLEST_INVADING_FORCE,
        note="Check for MAC. Prefer PR Enemy force.",
    )


def _ship_naval_chain(f: DefendFacts) -> DefendOutcome:
    """"Can placing a Ship sufficiently increase MAC in Area with
    Invaders?" — reached only from `_army_on_map_chain`'s "Invaders in any
    Area where Bot's MAC ≥ Invading force?" = NO (docstring point 4); NOT
    from the entry hex's own NO (docstring point 1 -- that lands on the
    Army-buildup cluster instead, same as the 5-6 die roll)."""

    if f.can_ship_increase_mac_enough_for_invaders:
        roll = _require_roll(f.ship_placement_roll, "ship_placement_roll")
        if roll <= 4:
            return _k_occupied_area_chain(f)
        return DefendOutcome(
            DefendStep.PLACE_SHIP_EXTEND_NAVAL_BRIDGE,
            needs_naval_battle_check=True,
            note="Prefer Area with PR Enemy.",
        )

    return _k_occupied_area_chain(f)


def _k_occupied_area_chain(f: DefendFacts, note_prefix: str = "") -> DefendOutcome:
    """"Any Area with Bot's Army that are Occupied, and no Invaders?" —
    shared node reached from `_army_deployed_can_siege_chain` (NO) and
    `_ship_naval_chain` (both its branches)."""

    if f.has_occupied_own_area_without_invaders:
        return DefendOutcome(
            DefendStep.PLACE_ARMY_NO_HOSTILE_UNITS,
            note=(
                note_prefix
                + "Check for MAC. Prefer Area with the highest Tax Value of "
                "own Areas Occupied by Enemies/Rebels, then own Capital "
                "Area."
            ),
        )

    roll = _require_roll(f.k_fallback_roll, "k_fallback_roll")
    if roll <= 2:
        return DefendOutcome(
            DefendStep.PLACE_ARMY_SMALLEST_INVADING_FORCE,
            note=note_prefix + "Check for MAC. Prefer PR Enemy force.",
        )
    if roll <= 4:
        return DefendOutcome(DefendStep.GO_TO_SPY, note=note_prefix.strip())

    return _has_2bp_chain(f, note_prefix)


def _has_2bp_chain(f: DefendFacts, note_prefix: str = "") -> DefendOutcome:
    """"Has 2+ [BP]?" — plain BP threshold, reused rather than given its own
    field (consistent with how `main_turn_structure.py` reuses `bp_available`
    at each threshold check)."""

    if f.bp_available >= 2:
        return _enemy_area_chain(f, note_prefix)
    return DefendOutcome(DefendStep.GO_TO_SPY, note=note_prefix.strip())


def _enemy_area_chain(f: DefendFacts, note_prefix: str = "") -> DefendOutcome:
    """"Any Area with Enemy Army, where Army would not trigger a Battle,
    which is adjacent by land or connected via Naval Bridge to Bot's
    Realm?" — the diagram's last hex; its fallthrough is a plain black line
    to END TURN (docstring point 6)."""

    if f.has_enemy_area_reachable_without_battle:
        return DefendOutcome(
            DefendStep.PLACE_ARMY_HIGHEST_TAX_ENEMY_AREA,
            note=note_prefix + "Check for MAC.",
        )
    return DefendOutcome(DefendStep.END_TURN, note=note_prefix.strip())


def naval_battle_outcome(triggers_naval_battle: bool) -> DefendOutcome:
    """After `DefendStep.PLACE_SHIP_EXTEND_NAVAL_BRIDGE`: "Triggers Naval
    Battle?" YES hands off to NAVAL BATTLE; NO ends the turn directly (a
    separate dashed line from the one hex A's NO uses — docstring point 3)."""

    if triggers_naval_battle:
        return DefendOutcome(
            DefendStep.GO_TO_NAVAL_BATTLE, note="Gain 1 BP if victorious."
        )
    return DefendOutcome(DefendStep.END_TURN)


if __name__ == "__main__":
    # Example 1: Invaders present, Bot can respond immediately — 2+ BP, Army
    # already where it can Siege, and the entry die rolls low (1-4).
    facts = DefendFacts(
        bp_available=3,
        any_area_with_invaders=True,
        can_siege_here=True,
        army_size_at_least_2x_invading_force=False,
        army_size_at_least_invading_force=False,
        has_units_in_reserve=False,
        army_on_map=True,
        any_own_area_avoids_battle=False,
        any_invaders_where_mac_covers_force=False,
        has_occupied_own_area_without_invaders=False,
        can_ship_increase_mac_enough_for_invaders=False,
        has_enemy_area_reachable_without_battle=False,
        siege_or_buildup_roll=3,
    )
    print(decide_defend_action(facts))
    # DefendOutcome(step=<DefendStep.GO_TO_SIEGE>, needs_naval_battle_check=False, note='Gain 1 BP.')

    # Example 2: same entry hex, but the die rolls high (5-6) and the Army
    # already covers the invaders outright -> Land Battle.
    facts2 = DefendFacts(
        bp_available=3,
        any_area_with_invaders=True,
        can_siege_here=True,
        army_size_at_least_2x_invading_force=True,
        army_size_at_least_invading_force=True,
        has_units_in_reserve=False,
        army_on_map=True,
        any_own_area_avoids_battle=False,
        any_invaders_where_mac_covers_force=True,
        has_occupied_own_area_without_invaders=False,
        can_ship_increase_mac_enough_for_invaders=False,
        has_enemy_area_reachable_without_battle=False,
        siege_or_buildup_roll=6,
    )
    print(decide_defend_action(facts2))
    # DefendOutcome(step=<DefendStep.GO_TO_LAND_BATTLE>, needs_naval_battle_check=False,
    #               note='Place Army in the Area with the largest Invading force ...')

    # Example 3: entry die rolls high (5-6) into the Army-buildup cluster,
    # Army is too weak (< 2x and < 1x the Invading force) and there are no
    # Units left to recruit -> "Army ≥ any Invader's force?" NO loops back to
    # the shared "Army Deployed..." hex, which is still True -> straight to
    # Siege after all.
    facts3 = DefendFacts(
        bp_available=3,
        any_area_with_invaders=True,
        can_siege_here=True,
        army_size_at_least_2x_invading_force=False,
        army_size_at_least_invading_force=False,
        has_units_in_reserve=False,
        army_on_map=True,
        any_own_area_avoids_battle=False,
        any_invaders_where_mac_covers_force=False,
        has_occupied_own_area_without_invaders=True,
        can_ship_increase_mac_enough_for_invaders=False,
        has_enemy_area_reachable_without_battle=False,
        siege_or_buildup_roll=5,
    )
    print(decide_defend_action(facts3))
    # DefendOutcome(step=<DefendStep.GO_TO_SIEGE>, ...) -- has_units_in_reserve
    # is False so the recruit branch is skipped, and the loop-back hex
    # ("Army Deployed...") reuses can_siege_here=True.

    # Example 4: has 2+ BP and Units in reserve -> pauses for a recruit,
    # caller performs it, then calls again with the Army now strong enough.
    facts4 = DefendFacts(
        bp_available=4,
        any_area_with_invaders=True,
        can_siege_here=True,
        army_size_at_least_2x_invading_force=False,
        army_size_at_least_invading_force=False,
        has_units_in_reserve=True,
        army_on_map=True,
        any_own_area_avoids_battle=False,
        any_invaders_where_mac_covers_force=False,
        has_occupied_own_area_without_invaders=False,
        can_ship_increase_mac_enough_for_invaders=False,
        has_enemy_area_reachable_without_battle=False,
        siege_or_buildup_roll=6,
    )
    step4 = decide_defend_action(facts4)
    print(step4)  # DefendOutcome(step=<DefendStep.RECRUIT_UNITS>, ...)
    import dataclasses

    facts4_after_recruit = dataclasses.replace(
        facts4, army_size_at_least_2x_invading_force=True, k_fallback_roll=4
    )
    print(decide_defend_action(facts4_after_recruit))
    # DefendOutcome(step=<DefendStep.GO_TO_SPY>, ...)
    # (army_on_map=True but any_invaders_where_mac_covers_force=False here,
    # so the confirmed NO arrow sends it into the ship/naval cluster —
    # docstring point 4 — which falls through to the k_fallback_roll die)

    # Example 5: entry hex NO (can't siege / not enough BP) -> straight into
    # the Army-buildup cluster (no die roll needed -- docstring point 1),
    # Army already ≥ 2x the Invading force so it skips the recruit loop, Army
    # is on the map but MAC doesn't cover the Invaders -> ship/naval cluster:
    # a ship can help, die rolls high (5-6) -> place it, which triggers a
    # Naval Battle.
    facts5 = DefendFacts(
        bp_available=1,
        any_area_with_invaders=True,
        can_siege_here=False,
        army_size_at_least_2x_invading_force=True,
        army_size_at_least_invading_force=True,
        has_units_in_reserve=False,
        army_on_map=True,
        any_own_area_avoids_battle=False,
        any_invaders_where_mac_covers_force=False,
        has_occupied_own_area_without_invaders=False,
        can_ship_increase_mac_enough_for_invaders=True,
        has_enemy_area_reachable_without_battle=False,
        ship_placement_roll=6,
    )
    step5 = decide_defend_action(facts5)
    print(step5)
    # DefendOutcome(step=<DefendStep.PLACE_SHIP_EXTEND_NAVAL_BRIDGE>,
    #               needs_naval_battle_check=True, note='Prefer Area with PR Enemy.')
    print(naval_battle_outcome(True))
    # DefendOutcome(step=<DefendStep.GO_TO_NAVAL_BATTLE>, note='Gain 1 BP if victorious.')

    # Example 6: no Invaders at all, Army not positioned to Siege, no
    # occupied-safe-area, die rolls 3-4 -> Go to: SPY.
    facts6 = DefendFacts(
        bp_available=2,
        any_area_with_invaders=False,
        can_siege_here=False,
        army_size_at_least_2x_invading_force=False,
        army_size_at_least_invading_force=False,
        has_units_in_reserve=False,
        army_on_map=True,
        any_own_area_avoids_battle=False,
        any_invaders_where_mac_covers_force=False,
        has_occupied_own_area_without_invaders=False,
        can_ship_increase_mac_enough_for_invaders=False,
        has_enemy_area_reachable_without_battle=False,
        k_fallback_roll=4,
    )
    print(decide_defend_action(facts6))
    # DefendOutcome(step=<DefendStep.GO_TO_SPY>, ...)
