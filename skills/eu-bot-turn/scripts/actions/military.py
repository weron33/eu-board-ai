"""Military Action for a bot's turn, per Solo & Bot Rules p.10 (Military Action).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 10, "Military Action" flowchart. Subtitle under the banner: "(from PAPAL
and SPY Actions + Bot Cards: 02, 03, 04; Bot Cards, War Action: 05, 06, 12,
15)".

This is the densest diagram reconstructed so far (denser than EXPLORE on
p.13), and was walked in four coherent sub-chains, each with its own
resumable state, mirroring the `TradeDieRollState`/`next_die_roll_step` and
`CardResolutionState`/`next_card_step` pattern from the other two modules:

  1. `decide_military_entry` / `MilitaryEntryFacts` -- the very top of the
     chart: is the Bot already At War (continue against its strongest enemy
     Realm), or does it need to find a target (via a spare target marker +
     die roll, via an adjacent area/token shortcut, or by falling back to
     the external Military Target Chart)?
  2. `next_target_eligibility_step` / `TargetEligibilityState` -- once a
     target is known, walk Target is an Opponent? -> Has Casus Belli? ->
     eligibility -> Target's strength >= 2x Bot's strength?, retrying via
     the Military Target Chart on any failure, until it's safe to declare
     war. "Has Casus Belli?" NO does not retry the chart directly: it first
     offers the Papal Crusade as an alternate way into Declare War (see
     "Papal Crusade" below), falling through to a CB-marker/army-
     repositioning consolation action (no war this Action) only if Crusade
     isn't available either.
  3. `next_declare_war_step` / `DeclareWarState` -- the yellow "DoW" box:
     Declare War, process qualifying NPR Allies, resolve Defensive CtAs,
     then check whether the DoW itself immediately triggers a Naval and/or
     Land Battle.
  4. `next_war_conduct_step` / `WarConductState` -- the large common tail
     (army sizing/recruiting, MAC check, Siege, and the move-to-contact /
     Naval-Bridge logic) that both "already at war" and "just declared war,
     no immediate battle" flow into.

`GO_TO_SIEGE`, `GO_TO_LAND_BATTLE`, `GO_TO_NAVAL_BATTLE` and
`ROLL_MILITARY_TARGET_CHART` are modeled as the single shared `Handoff`
enum and are terminal from this module's point of view: SIEGE/LAND
BATTLE/NAVAL BATTLE are resolved by other modules, and the Military Target
Chart is an external, per-scenario reference table -- this module never
invents target-selection logic for it, it only ever says "go roll against
the physical chart" and then treats the result (which Realm, whether it is
an Opponent or an NPR) as an opaque fact reported back in by the caller.

Icons this page uses that are *not* shared with the other reconstructed
pages (unlike BP/colonists/colonial markers, whose names are reused as-is):
army-strength cubes stationed in an Area (`*_army_units_in_area` facts,
footnote 1) and a recruit-pool icon next to "Has 4+ [BP] left and more
[icon]?" (`more_units_available_to_recruit`, no footnote visible on this
page -- might be glossed on a shared legend page not included in this PDF).

Two further icons in the top-left cluster were identified against the main
rulebook's own icon key (`files/general/Instrukcja_EU_PL_TXT.pdf`, p.2
"Symbole i skróty"), not guessed: the crown-with-flame token is Sporna
Sukcesja (Disputed/Contested Succession -- the flipped side of the Royal
Marriage token), confirmed by the user directly. The crosier/staff-like
token -- initially misread as a bishop's crosier -- is in fact Pole Bitwy
(Battlefield), confirmed by a pixel-for-pixel match against p.2's icon
legend after the user flagged the original guess as wrong: it is a sword
planted in a jagged (torn-map-shaped) area, not a staff. Per the rulebook
(section 17.4, "Konflikty o władzę" / Power Struggle), Battlefield tokens
only score Prestige under that *advanced, optional* rule -- the user does
not play with it personally, said to model it anyway, and specified it
only matters at the Bot's highest difficulty level; below that, this hex's
condition does not apply and the skill should assume `False` rather than
ask the player.

Open ambiguities, each resolved by cropping the page at 400 DPI (several
passes, progressively tighter) -- re-verify against the physical page if
this module's behavior looks wrong in play:

  - "Has <4 [army units] in NPR target's Areas, and target is eligible?"
    receives two separate inputs that visually converge into a single
    arrowhead on the page (making it look, at first glance, like a single
    line): "Target is an Opponent?" NO *and* the unconditional path from
    "Select Realm for which this marker is valid" both land here. Confirmed
    by cropping the merge point at 8x zoom: two independent dashed segments
    share one arrowhead.
  - That same hex's own NO-output (no arrowhead at its end, i.e. it is the
    source, not a destination) was traced, separately, running near-parallel
    to the two inputs described above for a long stretch before reaching
    "Go to: Military Target Chart" -- easy to mistake for a third input at
    low zoom; confirmed by tracing the line's full path end to end.
  - "Has Casus Belli?" YES was confirmed (via a tightly-cropped arrowhead
    close-up) to point *up* into "Has <4 units..." -- i.e. Casus Belli is
    checked *before* the eligibility/unit-count condition, not after -- by
    checking the arrowhead's triangle orientation at high zoom, since at
    normal zoom it was easy to misread the direction of travel.
  - The red-dashed rectangle enclosing the whole lower-left "War Conduct"
    region, and the yellow rectangle labeled "DoW", are both grouping
    frames (no arrowheads anywhere along their straight runs), not flow
    arrows -- confirmed by tracing their corners, which close into clean
    right angles.
  - "Can place a Ship that would help...?" NO was confirmed (by cropping the
    arrow's full path in two steps) to go directly to "Move Army up to 4
    spaces to non-Hostile Area closest to Enemy" -- *not* to "Place [marker]
    on target" as initially suspected from a wider, lower-resolution crop.

Papal Crusade (re-traced from the physical page at 400 DPI after the initial
port guessed wrong -- see below): "Is Papal Controller, can Call Crusade,
and target is Muslim?" is NOT part of War Conduct and is NOT reached from
"Can Siege in current Area?" NO (that hex's NO goes directly to "Hostile
Units or Area <= 2 spaces away?", confirmed by a clean dashed arrow with no
other fork). Its one and only input is a long dashed line that runs the
entire left margin of the page, down from "Has Casus Belli?" NO -- traced
continuously from the hex's bottom-left vertex, confirmed by its bend
exactly matching the dash pattern (not a crossing with an unrelated line,
unlike the look-alike crossing near "Hostile Units..." a few hexes to the
right). Both of its own outputs stay inside section 2 (`next_target_
eligibility_step`), not section 4:

  - YES -> "Place Crusade token and [CB marker] on target's Area. Score 1
    Prestige. Recruit 2 Units." -- the "[marker]" icon placed here *is* the
    Casus Belli marker, not a generic target marker. This box's one
    outgoing arrow goes directly into "Declare War": Calling a Crusade is
    an alternate way to manufacture Casus Belli and declare war the same
    Action, not a consolation action.
  - NO -> "Place [CB marker] on target. (Prefer adjacent, then Capital)" --
    same CB-marker icon, confirmed by a dashed arrow straight from the
    hex's own bottom-left vertex (running parallel to, but distinct from,
    the unrelated "Hostile Units..." NO -> "Can place a Ship...?" dashed
    line a few hexes over -- confirmed separate by zooming on each
    arrowhead individually, not just the lines' general direction). This
    box's solid black exit line feeds directly into the already-modeled
    "Move Army up to 4 spaces to non-Hostile Area closest to Enemy" (the
    same shared terminal action `WarConductStep.PLACE_TARGET_MARKER_AND_
    MOVE_ARMY` already describes) -- Bot gives up on this target for this
    Action (no Declare War, no Military Target Chart retry) and just
    repositions.

This also resolves what was previously flagged as an unidentified source
for the long vertical arrow into "Declare War": it is the Crusade action
box above, not an orphaned connection.
  - Both "Triggers Battle?" hexes (one after "Place Ship to extend Naval
    Bridge", one after "Move Army to Enemy Area in range") were confirmed,
    by viewing them side by side, to feed the Naval/Land Battle hand-off
    matching their own branch (Naval-Bridge one -> NAVAL BATTLE, Army-move
    one -> LAND BATTLE) and NOT to be the same hex reused -- these are two
    distinct hexes with two distinct NO destinations: the Naval-Bridge one
    loops back up to "Hostile Units or Area <= 2 spaces away?" (confirmed by
    a visible dashed arrowhead re-entering that hex), while the Army-move
    one goes straight to END TURN (confirmed by a clean, short arrow).

Footnote markers (1-5) are printed on this page, but their text is not --
it lives in a shared footnote box printed once at the bottom of p.11
(Diplomacy Action), alongside -- but NOT the same as -- Diplomacy's own
local 2-item footnote box (see `actions/diplomacy.py`'s module docstring;
the two boxes sit side by side and reuse overlapping numbers for
unrelated text, which is what made this easy to miss on a first pass).
Confirmed by the user and cross-checked against the physical page:

  1. "See DoW restrictions on page 22 of the main rules to determine
     target eligibility." -- attached to "Has <4 army units in NPR
     target's Areas, and target is eligible?¹" (`npr_target_eligible`).
  2. "Realm's strength: NPR = Tax Income; PR = number of Deployed Units +
     Available BP." -- attached to every strength comparison/selection on
     this page (`target_strength_at_least_2x_bot`, `WarConductState.
     target_strength`, "Select Enemy Realm with greatest strength²").
  3. "Bot must remove one fewer army unit if it has a Royal Marriage on
     target Realm." -- attached to "For each such Ally: remove 2 army
     units from NPR's Areas...³" in the DoW box. This is a real rule the
     initial port missed entirely (always removed 2, unconditionally);
     now modeled via `DeclareWarState.has_royal_marriage_on_target`.
  4. "Number of Units recruited per BP spent is determined by the chosen
     Difficulty Level." -- attached to "Spend 1 BP to recruit 7/9/11
     Units⁴" (`DeclareWarState.units_to_recruit`); this one was already
     correctly inferred during the initial port.
  5. "Adjust Unit availability in Army based on MAC (see p.5)." --
     attached to every "Check for MAC⁵" box and to "Hostile Units or
     Area <= 2 spaces away (incl. Naval Bridge⁵)?".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Union


# ---------------------------------------------------------------------------
# Shared terminal hand-offs (never resolved by this module).
# ---------------------------------------------------------------------------


class Handoff(str, Enum):
    """Terminal steps owned by other modules/tables, reused across every
    sub-chain below instead of being duplicated per `*Step` enum."""

    ROLL_MILITARY_TARGET_CHART = "roll_military_target_chart"
    GO_TO_SIEGE = "go_to_siege"
    GO_TO_LAND_BATTLE = "go_to_land_battle"
    GO_TO_NAVAL_BATTLE = "go_to_naval_battle"


# ---------------------------------------------------------------------------
# 1. Entry: At War? -> continue the existing war, or go hunting for a target.
# ---------------------------------------------------------------------------


class EntryStep(str, Enum):
    CONTINUE_EXISTING_WAR = "continue_existing_war"
    PLACE_TARGET_MARKER_DICE_MATCH = "place_target_marker_dice_match"
    PLACE_TARGET_MARKER_ADJACENT_AREA = "place_target_marker_adjacent_area"
    PLACE_TARGET_MARKER_ADJACENT_SUCCESSION = "place_target_marker_adjacent_succession"


@dataclass(frozen=True)
class MilitaryEntryFacts:
    """Facts the very top of the flowchart branches on, before any target
    has been chosen."""

    at_war: bool  # "At War?"

    has_target_marker: bool  # "Has [marker]?"
    # Only consulted when `has_target_marker` is True: "Does roll match # on
    # a non-Colonial [marker]-eligible Realm?"
    marker_roll_matches_noncolonial_realm: bool

    # "Any Area with [token] adjacent to Bot?" -- the Pole Bitwy (Battlefield)
    # token, confirmed against the main rulebook's icon legend (see module
    # docstring). Only matters under the optional "Konflikty o władzę" /
    # Power Struggle rule, and only at the Bot's highest difficulty level;
    # below that, always pass `False` here rather than asking the player.
    adjacent_area_has_battlefield_token: bool
    # "Bot has [token] with [flame] side up, in Area adjacent to Bot?" --
    # the Sporna Sukcesja (Disputed/Contested Succession) token, flipped
    # side of the Royal Marriage token, confirmed by the user.
    adjacent_area_has_disputed_succession_token: bool


def decide_military_entry(f: MilitaryEntryFacts) -> Union[EntryStep, Handoff]:
    """Walk the flowchart from START to the point a target realm is either
    already known (continuing a war) or about to be chosen (one of the
    PLACE_TARGET_MARKER_* steps, or the Military Target Chart fallback)."""

    if f.at_war:
        return EntryStep.CONTINUE_EXISTING_WAR

    if f.has_target_marker and f.marker_roll_matches_noncolonial_realm:
        return EntryStep.PLACE_TARGET_MARKER_DICE_MATCH

    # "Has [marker]?" NO, and "Does roll match #..." NO, both fall through
    # to the same two adjacency shortcuts before the Military Target Chart.
    if f.adjacent_area_has_battlefield_token:
        return EntryStep.PLACE_TARGET_MARKER_ADJACENT_AREA
    if f.adjacent_area_has_disputed_succession_token:
        return EntryStep.PLACE_TARGET_MARKER_ADJACENT_SUCCESSION

    return Handoff.ROLL_MILITARY_TARGET_CHART


def describe_entry_step(step: Union[EntryStep, Handoff]) -> str:
    """Plain-string rendering of `decide_military_entry`'s result."""

    if step is EntryStep.CONTINUE_EXISTING_WAR:
        return (
            "Already at War: select Enemy Realm with greatest strength "
            "(footnote 2: NPR = Tax Income; PR = Deployed Units + Available BP) "
            "(prefer Opponent)."
        )
    if step is EntryStep.PLACE_TARGET_MARKER_DICE_MATCH:
        return "Place marker on Realm for which it is valid (prefer Opponent, then highest Tax Income)."
    if step is EntryStep.PLACE_TARGET_MARKER_ADJACENT_AREA:
        return "Place marker on Realm for which it is valid (prefer Opponent)."
    if step is EntryStep.PLACE_TARGET_MARKER_ADJACENT_SUCCESSION:
        return "Place marker on Realm for which it is valid (prefer Opponent)."
    return "Go to: Military Target Chart (roll for target; if an NPR, place a marker)."


# ---------------------------------------------------------------------------
# 2. Target eligibility: Target is an Opponent? -> Has Casus Belli? ->
#    eligible? -> Target's strength >= 2x Bot's strength?
# ---------------------------------------------------------------------------


class TargetDecisionStep(str, Enum):
    ASK_TARGET_IS_OPPONENT = "ask_target_is_opponent"
    ASK_HAS_CASUS_BELLI = "ask_has_casus_belli"
    ASK_IS_PAPAL_CRUSADE_OPPORTUNITY = "ask_is_papal_crusade_opportunity"
    PROCEED_TO_DECLARE_WAR_VIA_CRUSADE = "proceed_to_declare_war_via_crusade"
    END_TURN_PLACE_CB_AND_MOVE_ARMY = "end_turn_place_cb_and_move_army"
    ASK_NPR_TARGET_ELIGIBLE = "ask_npr_target_eligible"
    ASK_TARGET_STRENGTH_VS_BOT = "ask_target_strength_vs_bot"
    PROCEED_TO_DECLARE_WAR = "proceed_to_declare_war"


@dataclass
class TargetEligibilityState:
    """Resumable position in the target-eligibility cascade. Set `entry_via_
    military_target_chart=False` for the two "place a marker" entries (which
    always target an NPR and skip straight to the eligibility check,
    bypassing both Target-is-an-Opponent and Has-Casus-Belli); set it True
    for the `Handoff.ROLL_MILITARY_TARGET_CHART` entry.

    `npr_target_eligible` corresponds to the hex "Has <4 [army units] in
    NPR target's Areas, and target is eligible?" (footnote 1: "See DoW
    restrictions on page 22 of the main rules to determine target
    eligibility" -- an external cross-reference, not derivable from this
    page alone) -- report it as a single combined fact.

    `is_papal_crusade_opportunity` only matters when `has_casus_belli` is
    False -- see module docstring's "Papal Crusade" section. YES
    manufactures Casus Belli via the Crusade and still declares war this
    Action (`PROCEED_TO_DECLARE_WAR_VIA_CRUSADE`, treat exactly like
    `PROCEED_TO_DECLARE_WAR` for the handoff into `DeclareWarState`, just
    with its own one-time action first); NO gives up on declaring war this
    Action entirely (`END_TURN_PLACE_CB_AND_MOVE_ARMY`, a terminal result --
    there is no Military Target Chart retry on this path).
    """

    entry_via_military_target_chart: bool
    target_is_opponent: Optional[bool] = None
    has_casus_belli: Optional[bool] = None
    is_papal_crusade_opportunity: Optional[bool] = None
    npr_target_eligible: Optional[bool] = None
    # "Target's strength >= 2x Bot's strength?" (footnote 2: "Realm's
    # strength: NPR = Tax Income; PR = number of Deployed Units + Available
    # BP" -- same definition `WarConductState.target_strength` uses).
    target_strength_at_least_2x_bot: Optional[bool] = None


def next_target_eligibility_step(
    s: TargetEligibilityState,
) -> Union[TargetDecisionStep, Handoff]:
    """Return the next step to resolve, or `Handoff.ROLL_MILITARY_TARGET_
    CHART` to abandon this target and retry, or one of `PROCEED_TO_DECLARE_
    WAR`/`PROCEED_TO_DECLARE_WAR_VIA_CRUSADE` once the target is acceptable
    (both mean: build a `DeclareWarState` and call `next_declare_war_step`),
    or `END_TURN_PLACE_CB_AND_MOVE_ARMY` (terminal: no war this Action) if
    neither a normal Casus Belli nor a Crusade panned out. Safe to call
    again after filling in whatever fact was last asked for."""

    if s.entry_via_military_target_chart:
        if s.target_is_opponent is None:
            return TargetDecisionStep.ASK_TARGET_IS_OPPONENT
        if s.target_is_opponent:
            if s.has_casus_belli is None:
                return TargetDecisionStep.ASK_HAS_CASUS_BELLI
            if not s.has_casus_belli:
                if s.is_papal_crusade_opportunity is None:
                    return TargetDecisionStep.ASK_IS_PAPAL_CRUSADE_OPPORTUNITY
                if s.is_papal_crusade_opportunity:
                    return TargetDecisionStep.PROCEED_TO_DECLARE_WAR_VIA_CRUSADE
                return TargetDecisionStep.END_TURN_PLACE_CB_AND_MOVE_ARMY
        # Target is an Opponent? NO (it's an NPR), or Has Casus Belli YES:
        # both fall through to the shared eligibility check below.

    if s.npr_target_eligible is None:
        return TargetDecisionStep.ASK_NPR_TARGET_ELIGIBLE
    if not s.npr_target_eligible:
        return Handoff.ROLL_MILITARY_TARGET_CHART

    if s.target_strength_at_least_2x_bot is None:
        return TargetDecisionStep.ASK_TARGET_STRENGTH_VS_BOT
    if s.target_strength_at_least_2x_bot:
        return Handoff.ROLL_MILITARY_TARGET_CHART

    return TargetDecisionStep.PROCEED_TO_DECLARE_WAR


def describe_target_decision_step(step: Union[TargetDecisionStep, Handoff]) -> str:
    """Plain-string rendering of `next_target_eligibility_step`'s result."""

    texts = {
        TargetDecisionStep.ASK_TARGET_IS_OPPONENT: "Is the target an Opponent?",
        TargetDecisionStep.ASK_HAS_CASUS_BELLI: "Has Casus Belli?",
        TargetDecisionStep.ASK_IS_PAPAL_CRUSADE_OPPORTUNITY: (
            "Is Papal Controller, can Call Crusade, and target is Muslim?"
        ),
        TargetDecisionStep.PROCEED_TO_DECLARE_WAR_VIA_CRUSADE: (
            "Place Crusade token and Casus Belli marker on target's Area. "
            "Score 1 Prestige. Recruit 2 Units. Then: Declare War."
        ),
        TargetDecisionStep.END_TURN_PLACE_CB_AND_MOVE_ARMY: (
            "Place Casus Belli marker on target (prefer adjacent, then "
            "Capital). Move Army up to 4 spaces to non-Hostile Area "
            "closest to Enemy. End Turn (no Declare War this Action)."
        ),
        TargetDecisionStep.ASK_NPR_TARGET_ELIGIBLE: (
            "Has < 4 army units in NPR target's Areas, and target is eligible?"
        ),
        TargetDecisionStep.ASK_TARGET_STRENGTH_VS_BOT: (
            "Is target's strength >= 2x Bot's strength?"
        ),
        TargetDecisionStep.PROCEED_TO_DECLARE_WAR: "Proceed to Declare War.",
        Handoff.ROLL_MILITARY_TARGET_CHART: (
            "Go to: Military Target Chart (roll for target; if an NPR, place a marker)."
        ),
    }
    return texts[step]


# ---------------------------------------------------------------------------
# 3. The "DoW" box: Declare War, process NPR Allies, resolve Defensive CtAs,
#    check whether the DoW itself triggers a Battle.
# ---------------------------------------------------------------------------


class DeclareWarStep(str, Enum):
    ASK_HAS_NPR_ALLIES = "ask_has_npr_allies"
    RESOLVE_ALLIES_CTAS_AND_REMOVE_UNITS = "resolve_allies_ctas_and_remove_units"
    ASK_DOW_TRIGGERS_NAVAL_BATTLE = "ask_dow_triggers_naval_battle"
    ASK_DOW_TRIGGERS_LAND_BATTLE = "ask_dow_triggers_land_battle"
    JOIN_WAR_CONDUCT = "join_war_conduct"


@dataclass
class DeclareWarState:
    """Resumable position within the yellow "DoW" box. `units_to_recruit`
    is the 7/9/11 figure (footnote 4, tied to Bot difficulty/level -- not
    derivable from this page alone) spent both on the Declare War action
    itself and, per qualifying Ally, during `RESOLVE_ALLIES_CTAS_AND_REMOVE_
    UNITS`.
    """

    units_to_recruit: int
    has_npr_allies_2plus_units_adjacent: Optional[bool] = None
    # Footnote 3: "Bot must remove one fewer army unit if it has a Royal
    # Marriage on target Realm." Only consulted when
    # `has_npr_allies_2plus_units_adjacent` is True -- removal is 1 army
    # unit per qualifying Ally instead of 2.
    has_royal_marriage_on_target: Optional[bool] = None
    ctas_resolved: bool = False
    dow_triggers_naval_battle: Optional[bool] = None
    dow_triggers_land_battle: Optional[bool] = None


def next_declare_war_step(s: DeclareWarState) -> Union[DeclareWarStep, Handoff]:
    """Return the next step to resolve for this Declare War sequence, or a
    Battle hand-off, or `JOIN_WAR_CONDUCT` once the DoW itself didn't
    immediately trigger a Battle (caller should then build a
    `WarConductState` for the same target and call `next_war_conduct_step`).
    """

    if s.has_npr_allies_2plus_units_adjacent is None:
        return DeclareWarStep.ASK_HAS_NPR_ALLIES

    if not s.ctas_resolved:
        return DeclareWarStep.RESOLVE_ALLIES_CTAS_AND_REMOVE_UNITS

    if s.dow_triggers_naval_battle is None:
        return DeclareWarStep.ASK_DOW_TRIGGERS_NAVAL_BATTLE
    if s.dow_triggers_naval_battle:
        return Handoff.GO_TO_NAVAL_BATTLE

    if s.dow_triggers_land_battle is None:
        return DeclareWarStep.ASK_DOW_TRIGGERS_LAND_BATTLE
    if s.dow_triggers_land_battle:
        return Handoff.GO_TO_LAND_BATTLE

    return DeclareWarStep.JOIN_WAR_CONDUCT


def describe_declare_war_step(s: DeclareWarState, step: DeclareWarStep) -> str:
    """Plain-string rendering of what `next_declare_war_step` decided."""

    if step is DeclareWarStep.ASK_HAS_NPR_ALLIES:
        return (
            f"Declare War on target. Spend 1 BP to recruit {s.units_to_recruit} Units. "
            "Does Bot have NPR Allies with 2+ army units adjacent to target?"
        )
    if step is DeclareWarStep.RESOLVE_ALLIES_CTAS_AND_REMOVE_UNITS:
        ally_part = ""
        if s.has_npr_allies_2plus_units_adjacent:
            if s.has_royal_marriage_on_target is None:
                raise ValueError(
                    "has_royal_marriage_on_target must be answered before describing "
                    "RESOLVE_ALLIES_CTAS_AND_REMOVE_UNITS (footnote 3)"
                )
            units_removed = 1 if s.has_royal_marriage_on_target else 2
            ally_part = (
                f"For each such Ally: remove {units_removed} army unit"
                f"{'s' if units_removed != 1 else ''} from the NPR's Areas "
                "(footnote 3: one fewer with a Royal Marriage on target Realm), "
                "gain 2 BP, and flip its token to the active side. "
            )
        return (
            f"{ally_part}Targets may send Defensive CtAs (NPRs always do). "
            "Remove all of Bot's army units from all of target's Areas."
        )
    if step is DeclareWarStep.ASK_DOW_TRIGGERS_NAVAL_BATTLE:
        return "Does this Declaration of War trigger a Naval Battle?"
    if step is DeclareWarStep.ASK_DOW_TRIGGERS_LAND_BATTLE:
        return "Does this Declaration of War trigger a Land Battle?"
    return "No immediate Battle: join the common War Conduct sequence."


# ---------------------------------------------------------------------------
# 4. War Conduct: the common tail both "At War" and a just-declared war
#    (with no immediate Battle) flow into.
# ---------------------------------------------------------------------------


class WarConductStep(str, Enum):
    BUMP_ARMY_TO_3 = "bump_army_to_3"
    RECRUIT_UNITS_WITH_BP = "recruit_units_with_bp"
    ASK_ARMY_ON_MAP_BOARD = "ask_army_on_map_board"
    ASK_CAN_SIEGE_IN_CURRENT_AREA = "ask_can_siege_in_current_area"
    ASK_HOSTILE_UNITS_OR_AREA_WITHIN_2 = "ask_hostile_units_or_area_within_2"
    MOVE_ARMY_TO_ENEMY_AREA_IN_RANGE = "move_army_to_enemy_area_in_range"
    ASK_CAN_PLACE_HELPFUL_SHIP = "ask_can_place_helpful_ship"
    PLACE_SHIP_EXTEND_NAVAL_BRIDGE = "place_ship_extend_naval_bridge"
    RECHECK_HOSTILE_UNITS_OR_AREA = "recheck_hostile_units_or_area"
    PLACE_TARGET_MARKER_AND_MOVE_ARMY = "place_target_marker_and_move_army"
    END_TURN = "end_turn"


@dataclass
class WarConductState:
    """Resumable position within the common War Conduct tail.

    Entered either from `EntryStep.CONTINUE_EXISTING_WAR` (`target_strength`
    = the selected enemy Realm's strength) or from `DeclareWarStep.
    JOIN_WAR_CONDUCT` (`target_strength` = the Realm just declared war on).
    `target_strength` is footnote 2's definition: "Realm's strength: NPR =
    Tax Income; PR = number of Deployed Units + Available BP."
    `army_size`/`target_strength` are compared directly (army_size >= 2 *
    target_strength) rather than pre-reducing to a bool, to match this
    project's style of keeping raw countable facts where the flowchart
    itself does arithmetic (see `MainTurnFacts.bp_spent`/`bp_available`).

    To resolve the Naval-Bridge retry loop ("Triggers Battle?" NO loops
    back up to "Hostile Units or Area <= 2 spaces away?"), construct a new
    `WarConductState` with `hostile_units_or_area_within_2`, `can_place_
    helpful_ship` and `naval_bridge_triggers_battle` reset to `None`
    (keeping `army_size`/`bp_available`/etc. as they now stand) and call
    `next_war_conduct_step` again.
    """

    army_size: int
    target_strength: int
    bp_available: int
    more_units_available_to_recruit: bool  # "Has 4+ BP left and more [icon]?"
    units_to_recruit: int

    army_on_map_board: Optional[bool] = None
    can_siege_in_current_area: Optional[bool] = None  # "Check for MAC" (footnote 5)
    # "Hostile Units or Area <= 2 spaces away (incl. Naval Bridge)?"
    # (footnote 5: "Adjust Unit availability in Army based on MAC, see p.5")
    hostile_units_or_area_within_2: Optional[bool] = None
    land_move_triggers_battle: Optional[bool] = None
    can_place_helpful_ship: Optional[bool] = None
    naval_bridge_triggers_battle: Optional[bool] = None


def next_war_conduct_step(s: WarConductState) -> Union[WarConductStep, Handoff]:
    """Return the next step to resolve, or a Battle/Siege hand-off, or
    END_TURN. Safe to call again after performing whatever action was
    returned, or after filling in whatever fact was last asked for."""

    if s.army_size < 3:
        return WarConductStep.BUMP_ARMY_TO_3

    if s.army_size < 2 * s.target_strength:
        if s.bp_available >= 4 and s.more_units_available_to_recruit:
            return WarConductStep.RECRUIT_UNITS_WITH_BP
        # Has 4+ BP and more [icon]? NO -> fall through to Check-for-MAC/
        # Can-Siege chain, same as Army size >= 2x target's strength YES.

    if s.army_on_map_board is None:
        return WarConductStep.ASK_ARMY_ON_MAP_BOARD

    if s.can_siege_in_current_area is None:
        return WarConductStep.ASK_CAN_SIEGE_IN_CURRENT_AREA
    if s.can_siege_in_current_area:
        return Handoff.GO_TO_SIEGE

    if s.hostile_units_or_area_within_2 is None:
        return WarConductStep.ASK_HOSTILE_UNITS_OR_AREA_WITHIN_2

    if s.hostile_units_or_area_within_2:
        if s.land_move_triggers_battle is None:
            return WarConductStep.MOVE_ARMY_TO_ENEMY_AREA_IN_RANGE
        if s.land_move_triggers_battle:
            return Handoff.GO_TO_LAND_BATTLE
        return WarConductStep.END_TURN

    # Hostile Units or Area <= 2 spaces away? NO.
    if s.can_place_helpful_ship is None:
        return WarConductStep.ASK_CAN_PLACE_HELPFUL_SHIP
    if s.can_place_helpful_ship:
        if s.naval_bridge_triggers_battle is None:
            return WarConductStep.PLACE_SHIP_EXTEND_NAVAL_BRIDGE
        if s.naval_bridge_triggers_battle:
            return Handoff.GO_TO_NAVAL_BATTLE
        return WarConductStep.RECHECK_HOSTILE_UNITS_OR_AREA

    return WarConductStep.PLACE_TARGET_MARKER_AND_MOVE_ARMY


def describe_war_conduct_step(s: WarConductState, step: Union[WarConductStep, Handoff]) -> str:
    """Plain-string rendering of what `next_war_conduct_step` decided."""

    texts = {
        WarConductStep.BUMP_ARMY_TO_3: "Army < 3 Units: increase Army size to 3 Units.",
        WarConductStep.RECRUIT_UNITS_WITH_BP: (
            f"Spend 2 BP to recruit {s.units_to_recruit} Units."
        ),
        WarConductStep.ASK_ARMY_ON_MAP_BOARD: "Is the Army on the map board?",
        WarConductStep.ASK_CAN_SIEGE_IN_CURRENT_AREA: (
            "Check for MAC. Can Siege in current Area?"
        ),
        WarConductStep.ASK_HOSTILE_UNITS_OR_AREA_WITHIN_2: (
            "Hostile Units, or Area <= 2 spaces away (incl. Naval Bridge)?"
        ),
        WarConductStep.MOVE_ARMY_TO_ENEMY_AREA_IN_RANGE: (
            "Move Army to Enemy Area in range (prefer largest enemy force <= own Army, "
            "then Area with own marker). Does this trigger a Battle?"
        ),
        WarConductStep.ASK_CAN_PLACE_HELPFUL_SHIP: (
            "Can place a Ship that would help, and has not placed a Ship this Turn?"
        ),
        WarConductStep.PLACE_SHIP_EXTEND_NAVAL_BRIDGE: (
            "Place Ship to extend Naval Bridge. Does this trigger a Battle?"
        ),
        WarConductStep.RECHECK_HOSTILE_UNITS_OR_AREA: (
            "Naval Bridge placed but no Battle triggered: re-check Hostile Units/Area <= 2 "
            "spaces away."
        ),
        WarConductStep.PLACE_TARGET_MARKER_AND_MOVE_ARMY: (
            "Place marker on target (prefer adjacent, then Capital). Move Army up to 4 "
            "spaces to non-Hostile Area closest to Enemy."
        ),
        WarConductStep.END_TURN: "End Turn. Gain 1 BP if won a Battle this Turn.",
        Handoff.GO_TO_SIEGE: "Go to: SIEGE. Gain BP = BP spent on drawn Bot Card - 1.",
        Handoff.GO_TO_LAND_BATTLE: "Go to: LAND BATTLE.",
        Handoff.GO_TO_NAVAL_BATTLE: "Go to: NAVAL BATTLE.",
    }
    return texts[step]


if __name__ == "__main__":
    # Example 1: already at war -> straight into War Conduct against the
    # strongest enemy Realm.
    entry = decide_military_entry(
        MilitaryEntryFacts(
            at_war=True,
            has_target_marker=False,
            marker_roll_matches_noncolonial_realm=False,
            adjacent_area_has_battlefield_token=False,
            adjacent_area_has_disputed_succession_token=False,
        )
    )
    print(entry)  # EntryStep.CONTINUE_EXISTING_WAR
    print(describe_entry_step(entry))

    # Example 2: not at war, no marker/adjacency shortcuts -> fall back to
    # the external Military Target Chart.
    entry2 = decide_military_entry(
        MilitaryEntryFacts(
            at_war=False,
            has_target_marker=False,
            marker_roll_matches_noncolonial_realm=False,
            adjacent_area_has_battlefield_token=False,
            adjacent_area_has_disputed_succession_token=False,
        )
    )
    print(entry2)  # Handoff.ROLL_MILITARY_TARGET_CHART

    # Example 3: target eligibility -- rolled an Opponent, has Casus Belli,
    # eligible, but target turns out too strong -> retry the chart.
    elig = TargetEligibilityState(entry_via_military_target_chart=True)
    step = next_target_eligibility_step(elig)
    print(step)  # TargetDecisionStep.ASK_TARGET_IS_OPPONENT
    elig.target_is_opponent = True
    step = next_target_eligibility_step(elig)
    print(step)  # TargetDecisionStep.ASK_HAS_CASUS_BELLI
    elig.has_casus_belli = True
    elig.npr_target_eligible = True
    elig.target_strength_at_least_2x_bot = True
    step = next_target_eligibility_step(elig)
    print(step)  # Handoff.ROLL_MILITARY_TARGET_CHART (target too strong)

    # Example 3b: an Opponent target, no Casus Belli, but Bot is Papal
    # Controller and can call a Crusade on this (Muslim) target -> declares
    # war anyway, via the Crusade.
    elig_crusade = TargetEligibilityState(entry_via_military_target_chart=True)
    elig_crusade.target_is_opponent = True
    elig_crusade.has_casus_belli = False
    step = next_target_eligibility_step(elig_crusade)
    print(step)  # TargetDecisionStep.ASK_IS_PAPAL_CRUSADE_OPPORTUNITY
    elig_crusade.is_papal_crusade_opportunity = True
    step = next_target_eligibility_step(elig_crusade)
    print(step)  # TargetDecisionStep.PROCEED_TO_DECLARE_WAR_VIA_CRUSADE
    print(describe_target_decision_step(step))

    # Example 3c: same, but Bot can't call a Crusade either -> gives up on
    # war this Action (no Military Target Chart retry), places a Casus
    # Belli marker and repositions instead.
    elig_no_cb = TargetEligibilityState(entry_via_military_target_chart=True)
    elig_no_cb.target_is_opponent = True
    elig_no_cb.has_casus_belli = False
    elig_no_cb.is_papal_crusade_opportunity = False
    step = next_target_eligibility_step(elig_no_cb)
    print(step)  # TargetDecisionStep.END_TURN_PLACE_CB_AND_MOVE_ARMY
    print(describe_target_decision_step(step))

    # Example 4: a beatable NPR target found via a placed marker (skips
    # Target-is-an-Opponent/Casus-Belli entirely) -> Declare War.
    elig2 = TargetEligibilityState(entry_via_military_target_chart=False)
    elig2.npr_target_eligible = True
    elig2.target_strength_at_least_2x_bot = False
    print(next_target_eligibility_step(elig2))  # TargetDecisionStep.PROCEED_TO_DECLARE_WAR

    # Example 5: Declare War sequence -- has a qualifying NPR Ally, DoW
    # doesn't immediately trigger a Battle -> join War Conduct.
    dow = DeclareWarState(units_to_recruit=9)
    step = next_declare_war_step(dow)
    print(describe_declare_war_step(dow, step))  # "...Does Bot have NPR Allies..."
    dow.has_npr_allies_2plus_units_adjacent = True
    dow.has_royal_marriage_on_target = False
    step = next_declare_war_step(dow)
    print(describe_declare_war_step(dow, step))  # "For each such Ally: remove 2 army units..."
    # Footnote 3: with a Royal Marriage on the target Realm, each qualifying
    # Ally only loses 1 army unit instead of 2.
    dow_rm = DeclareWarState(
        units_to_recruit=9,
        has_npr_allies_2plus_units_adjacent=True,
        has_royal_marriage_on_target=True,
    )
    print(describe_declare_war_step(dow_rm, DeclareWarStep.RESOLVE_ALLIES_CTAS_AND_REMOVE_UNITS))
    # "For each such Ally: remove 1 army unit from the NPR's Areas ..."

    dow.ctas_resolved = True
    dow.dow_triggers_naval_battle = False
    dow.dow_triggers_land_battle = False
    print(next_declare_war_step(dow))  # DeclareWarStep.JOIN_WAR_CONDUCT

    # Example 6: War Conduct -- strong enough army, on the map board, can
    # Siege here -> Go to: SIEGE.
    war = WarConductState(
        army_size=6,
        target_strength=2,
        bp_available=1,
        more_units_available_to_recruit=False,
        units_to_recruit=9,
        army_on_map_board=True,
        can_siege_in_current_area=True,
    )
    print(next_war_conduct_step(war))  # Handoff.GO_TO_SIEGE

    # Example 7: War Conduct -- can't Siege, no hostile units/area nearby,
    # no helpful Ship to place -> move up to 4 spaces and End Turn.
    war2 = WarConductState(
        army_size=6,
        target_strength=2,
        bp_available=1,
        more_units_available_to_recruit=False,
        units_to_recruit=9,
        army_on_map_board=True,
        can_siege_in_current_area=False,
        hostile_units_or_area_within_2=False,
        can_place_helpful_ship=False,
    )
    step = next_war_conduct_step(war2)
    print(step)  # WarConductStep.PLACE_TARGET_MARKER_AND_MOVE_ARMY
    print(describe_war_conduct_step(war2, step))
