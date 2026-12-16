"""DIPLOMACY Action for a bot's turn, per Solo & Bot Rules p.11 (Diplomacy Action).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 11, "Diplomacy Action" flowchart. Subtitle under the banner:
"(Bot Cards: 05, 06, 07, 08)".

This is the densest diagram ported so far (denser than Explore, p.13): it has
two separate "Go to: Diplomatic Target Chart" entry points, several reused
hexagons, and two separate pairs of footnotes stacked on the same page. The
external "Diplomatic Target Chart" (per-nation targeting data from a separate
scenario booklet) is NOT modeled here — it is a terminal step meaning "ask the
player to roll for a target against the physical chart"; the resulting target
realm is taken as an opaque fact from then on. `RollDiplomaticTargetStep` /
`resolve_diplomatic_target_roll` model the one piece of chart-adjacent logic
that *is* part of this flowchart: the second roll re-rolls if the new target
is the same as any target already rolled this Turn.

Icon identification (confirmed by zooming the PDF at 400 DPI, since two of
these are easy to mis-read at normal resolution):
  - A 3D cube icon = "Diplomatic Relations" marker (field name `relations`
    below) — placed in NPR Areas, removed on annexation (footnote 2), boosted
    by researched Diplomatic Ideas (footnote 3).
  - A crossed-flags icon (initially misread as crossed axes until a tight
    crop confirmed the banner/pole shape) = the Bot's "Alliance" marker,
    placed on an NPR to represent an existing alliance ("has_alliance_..."
    facts below; footnote 1's "< 3 [icon] in play" caps how many alliances
    the Bot may hold before forming a new one).
  - A crown icon = the Bot's "Royal Marriage" marker, placed directly on an
    NPR's Capital ("Can enter Royal Marriage?" hexes / "Place [crown] on
    target's Capital" action).
  - A shield icon = `colonial_markers` (same resource as in
    `actions/explore.py`), an owl-faced icon = `bp_available` (same as
    `main_turn_structure.py`), matching existing project naming.

Footnotes print as THREE separate things at the bottom of this page, and
reusing overlapping numerals across them is a real trap (confirmed by the
user after an initial misreading treated two of these as one shared list):
  - A short, diagram-specific note directly under the chart (NOT boxed):
    "¹ Alliance requires: Bot is at Peace and has < 3 [alliance flag] in
    play, target is at Peace and is not Bot's Ally, and any Ally of target
    has fewer [relations cubes] than Bot in target's Areas." This is what
    every "Alliance possible?¹" hex on this page actually means, and is
    bundled into the single `alliance_possible: bool` fact per the task
    brief (it is read off the board/table, not computed from other facts).
  - A BOXED, 5-item generic glossary (items 1-5), printed in its own frame
    to the left of a second, smaller box -- this is `actions/military.py`'s
    (p.10) footnote box, reprinted here because that's apparently where the
    rulebook put the physical text; see that module's own docstring for the
    full list (DoW-restrictions cross-reference, Realm's-strength
    definition, Royal-Marriage Ally-removal discount, Difficulty-Level
    recruit counts, MAC). None of its 5 items are this diagram's own.
  - A SEPARATE, smaller boxed list to the right of that one, with its own
    frame, holding only items "2" and "3" -- THIS is the box the "Annex
    this NPR...²" and "Add 2 [cubes]³" boxes on this page point to (the
    shared numerals with the 5-item box alongside it are a coincidence of
    layout, not the same list):
      2: "Bot must remove one fewer [cube] if it has a [crown] on target
         Realm. Vassals of target are released as independent NPRs."
      3: "If the Bot has researched any Diplomatic Ideas, it places
         additional [cube] if it has [cube] in its Supply (Bot ignores limit
         of placing max. 2 [cubes] in the same Area): 1-2 Dip. Ideas: +1
         cube, 3+ Dip. Ideas: +2 cubes."
    ("Realm's strength: NPR = Tax Income; PR = number of Deployed Units +
    Available [star]" is cited verbatim as a doc-comment on
    `bot_relations_ge_realm_strength` below, per the task brief -- it's
    item 2 of the OTHER (5-item, actions/military.py's) box, not this one.)
  - The ANNEX_CHECK hex's own parenthetical, "(Ignore >Papal States and
    Imperial [cube])", is a board-counting exclusion, not a branch; it is
    documented as a comment on the relevant fact instead of modeled as code.

Ambiguous arrow routings resolved by cropping the PDF at 400 DPI (several
passes each — this page earned the warning that it would):
  - TWO distinct "Alliance possible?" hexagons exist (not one reused twice):
    one reached from the annexation/"Add 2 cubes" branch (`alliance_a_outcome`
    below) and one reached from the "2+ relations cubes adjacent" branch
    (`alliance_b_outcome`). They sit diagonally offset and very close
    together with several lines crossing between them; each had to be
    isolated in its own tight crop (including re-cropping its full bounding
    box in isolation) to be sure which arrows actually touched which hex.
  - The first ("A") instance's YES and the second ("B") instance's YES both
    converge on the SAME "Place [alliance flag] on target's Capital, and add
    1 [relations cube] there if space" action box — confirmed by tracing
    each arrowhead into that box individually from opposite sides.
  - The "A" instance's YES output is a long, multiply-bent green line that
    visually crosses several other lines (including the diagonal "Has double
    Tax Income of NPR?" YES line) before bending down far to the right; it
    had to be traced through five separate crops to confirm it terminates at
    the THIRD "Select such NPR with highest Tax Income" box (the one with no
    "(Prefer ...)" qualifier, feeding the second die icon) rather than at the
    "Any free space in target's Areas?" hex or the "A" alliance hex it passes
    directly beside.
  - The "B" instance's (`alliance_b_outcome`) NO was initially read as having
    no drawn arrow at all, after a check of its full bounding box landed
    right on a gap in the dash pattern at the hex's own top edge. The user
    caught this; a tighter re-crop of exactly that point showed the dash
    resumes cleanly on the far side, unbroken, and traces up to "Any free
    space in target's Areas?" (the same hex `relations_placement_step`
    already models) — it runs close enough alongside the "A" cluster's own
    dashed line for a long stretch to look like one line at low zoom, which
    is what caused the first miss.
  - TWO distinct "Can enter Royal Marriage?" hexagons exist: one ("A") fed by
    "Has double Tax Income of NPR?" = NO, whose own NO rejoins the "2+
    relations cubes adjacent" hex; and one ("B") fed by BOTH "[alliance flag]
    on target NPR?" = YES and alliance hex "A"'s NO. Resolved by tracing each
    hex's full distinct input/output set in isolation.
  - "B"'s NO output goes directly to the SAME "Add 2 [cubes] in Areas where
    no [cube] has been placed this Turn" box that the post-marriage die
    roll's "1-2" result also reaches — confirmed, not assumed, since the two
    inputs to that box (one dashed, one from a die-split arrow) look like
    they could easily be two different boxes at a glance.
  - The "Has [relations cubes] ≥ NPR's Tax Income + Opponent [cubes]..."
    (annexation check) hex has two converging green YES-inputs (from "Has
    higher Tax Income than NPR?" and "Has double Tax Income of NPR?") whose
    lines cross each other diagonally just below the hex; resolved with a
    tight crop isolating the two near-parallel arrowheads.
  - TWO independent red-dashed NO-arrows (from "[alliance flag] on target
    NPR?" = NO, and from alliance hex "B" = NO) both rejoin the FIRST "Any
    free space in target's Areas?" hex from below, running near-parallel for
    a long stretch before diverging; resolved by cropping specifically at
    their divergence point.
  - "At Peace and has 6+ [BP] left?" was traced twice, independently (its
    green YES arrow and its red-dashed NO arrow), and BOTH were confirmed to
    terminate at the SAME "Go to: Diplomatic Target Chart (re-roll...)" box.
    This looked redundant enough that it was re-checked before accepting it;
    see `post_marriage_step`'s docstring. The fact is still threaded through
    because it is explicitly asked on the page, even though it does not
    currently change the outcome in either observed branch.

Two distinct bot resources that must not be confused with existing fields:
`relations` (the Diplomatic Relations cube — new) is unrelated to
`colonial_markers` (the distant-province claim shield, same meaning as in
`actions/explore.py`) and to `colonists`/`bp_available` (unchanged from
`main_turn_structure.py`).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple


# ---------------------------------------------------------------------------
# Footnote-derived helpers (apply at several points in the chart; cited where
# each is used instead of being re-derived from other facts).
# ---------------------------------------------------------------------------


def diplomatic_ideas_relations_bonus(
    diplomatic_ideas_count: int, has_relations_cube_in_supply: bool
) -> int:
    """Boxed footnote 3 (page 11): extra Diplomatic Relations cubes placed
    alongside a printed 'Add 2 [cubes]³' amount, when the Bot has researched
    any Diplomatic Ideas and still has cubes in its Supply (Bot ignores the
    normal max-2-per-Area limit when placing the bonus). Only applies to
    actions whose box text carries the superscript 3 on this page (the "Add 2
    ... in target's Areas" action reached after free space is found, and the
    final "Spend 2 BP to add 2 ... in Areas of target Realm" action) — NOT
    the mid-chart "Add 2 ... in Areas where no ... has been placed this Turn"
    action, whose box has no superscript 3.
    """
    if not has_relations_cube_in_supply or diplomatic_ideas_count <= 0:
        return 0
    return 1 if diplomatic_ideas_count < 3 else 2


def annexation_relations_removed(
    target_tax_income: int,
    opponent_relations_in_npr_areas: int,
    bot_has_marriage_on_target: bool,
) -> int:
    """Boxed footnote 2 (page 11): Diplomatic Relations cubes the Bot removes
    from its Supply when annexing an NPR = target's Tax Income + Opponent
    cubes present in the target's Areas, minus one if the Bot already has a
    Royal Marriage (crown) on the target Realm. Vassals of the target are
    released as independent NPRs as a side effect (not modeled here — it
    doesn't feed back into any later branch on this page).
    """
    total = target_tax_income + opponent_relations_in_npr_areas
    return max(0, total - 1) if bot_has_marriage_on_target else total


# ---------------------------------------------------------------------------
# Entry ladder: progressively weaker standards of existing diplomatic
# presence on an NPR adjacent to the Bot, checked top to bottom until one
# matches. Mirrors actions/explore.py's `decide_explore_entry`.
# ---------------------------------------------------------------------------


class LadderStep(str, Enum):
    READY_TO_ANNEX = "ready_to_annex"  # -> annex_check()
    TRY_ROYAL_MARRIAGE_ON_ALLIED_NPR = "try_royal_marriage_on_allied_npr"
    SELECT_MARRIED_NPR_FOR_ALLIANCE = "select_married_npr_for_alliance"  # -> alliance_b_outcome()
    SELECT_ALLIED_NPR_FOR_RELATIONS = "select_allied_npr_for_relations"  # -> relations_placement_step()
    ROLL_DIPLOMATIC_TARGET = "roll_diplomatic_target"  # -> RollDiplomaticTargetStep.ROLL_INITIAL


@dataclass(frozen=True)
class LadderFacts:
    """Facts for the adjacent-NPR entry ladder at the top of the Diplomacy
    Action (page 11, left column of hexagons). All are board/table reads.
    """

    has_alliance_and_marriage_adjacent_npr: bool  # "[flag]+[crown] on any NPR adjacent to Bot?"
    bot_has_higher_tax_income_than_npr: bool  # "Has higher Tax Income than NPR?"
    has_alliance_adjacent_npr: bool  # "[flag] on any NPR adjacent to Bot?"
    bot_has_double_tax_income_of_npr: bool  # "Has double Tax Income of NPR?"
    can_enter_royal_marriage_on_allied_npr: bool  # "Can enter Royal Marriage?" (hex "A")
    has_2plus_relations_adjacent_npr: bool  # "2+ [cubes] in any NPR adjacent to Bot?"
    has_alliance_adjacent_npr_with_lt_2_relations: bool  # "[flag] on any NPR, with < 2 [cubes]?"


@dataclass(frozen=True)
class LadderDecision:
    step: LadderStep
    note: str = ""


def decide_entry_ladder(f: LadderFacts) -> LadderDecision:
    """Walk the entry ladder (page 11) from DIPLOMACY down to the first
    action/handoff. Does not resolve the annexation, alliance, relations, or
    royal-marriage sub-chains themselves — call the matching function below
    with the step this returns.
    """

    if f.has_alliance_and_marriage_adjacent_npr and f.bot_has_higher_tax_income_than_npr:
        return LadderDecision(LadderStep.READY_TO_ANNEX)

    if f.has_alliance_adjacent_npr:
        if f.bot_has_double_tax_income_of_npr:
            return LadderDecision(LadderStep.READY_TO_ANNEX)
        if f.can_enter_royal_marriage_on_allied_npr:
            return LadderDecision(
                LadderStep.TRY_ROYAL_MARRIAGE_ON_ALLIED_NPR,
                note="Select such NPR with highest Tax Income, then roll for Royal Marriage outcome (marriage_die_outcome).",
            )
        # "Can enter Royal Marriage?" (A) = NO rejoins the ladder below.

    if f.has_2plus_relations_adjacent_npr:
        return LadderDecision(
            LadderStep.SELECT_MARRIED_NPR_FOR_ALLIANCE,
            note="Select such NPR with highest Tax Income (prefer NPR married to Bot), then check alliance_b_outcome.",
        )

    if f.has_alliance_adjacent_npr_with_lt_2_relations:
        return LadderDecision(
            LadderStep.SELECT_ALLIED_NPR_FOR_RELATIONS,
            note="Select such NPR with highest Tax Income (prefer adjacent to Bot), then check relations_placement_step.",
        )

    return LadderDecision(
        LadderStep.ROLL_DIPLOMATIC_TARGET,
        note="Go to: Diplomatic Target Chart (roll for target).",
    )


# ---------------------------------------------------------------------------
# NPR annexation sub-chain.
# ---------------------------------------------------------------------------


class AnnexCheckStep(str, Enum):
    ANNEX = "annex"
    SELECT_ALLIED_NPR_FOR_RELATIONS = "select_allied_npr_for_relations"


def annex_check(bot_relations_ge_realm_strength: bool) -> AnnexCheckStep:
    """"Has [relations cubes] >= NPR's Tax Income + Opponent [cubes] in NPR's
    Areas? (Ignore cubes belonging to the Papal States and Imperial-tier
    realms per the hex's own parenthetical — a board-counting exclusion, not
    a branch.)" Boxed footnote 2 on this page defines Realm's strength as
    "NPR = Tax Income; PR = number of Deployed Units + Available [star]" —
    for an NPR target this collapses to its Tax Income, which is exactly what
    the hex compares against.
    """
    if bot_relations_ge_realm_strength:
        return AnnexCheckStep.ANNEX
    return AnnexCheckStep.SELECT_ALLIED_NPR_FOR_RELATIONS


class AnnexAftermathStep(str, Enum):
    PLACE_COLONIAL_MARKER = "place_colonial_marker"
    END_TURN = "end_turn"


def annex_aftermath(
    now_owns_all_provinces_in_new_area_and_lt_2_colonial_markers: bool,
) -> AnnexAftermathStep:
    """After "Annex this NPR... Score 3 Prestige": "Now Owns all Provinces in
    a new Area, and has < 2 [colonial_markers] in play?" YES places a new
    colonial marker (if able, spending 1 BP, removing all other Bots'
    markers from that Area); NO ends the turn directly — both confirmed by
    cropping to end at END TURN with no further branch.
    """
    if now_owns_all_provinces_in_new_area_and_lt_2_colonial_markers:
        return AnnexAftermathStep.PLACE_COLONIAL_MARKER
    return AnnexAftermathStep.END_TURN


# ---------------------------------------------------------------------------
# Relations-placement / Covert Action sub-chain (reached from
# LadderStep.SELECT_ALLIED_NPR_FOR_RELATIONS *and* from AnnexCheckStep's NO,
# *and* rejoined later from the royal-marriage sub-chain below — this hex is
# reused from three different places in the chart).
# ---------------------------------------------------------------------------


class RelationsPlacementStep(str, Enum):
    ADD_RELATIONS_THEN_CHECK_ALLIANCE = "add_relations_then_check_alliance"
    COVERT_ACTION = "covert_action"


def relations_placement_step(any_free_space_in_npr_areas: bool) -> RelationsPlacementStep:
    """"Any free space in target's Areas?" YES: "Add 2 [relations cubes]³ in
    target's Areas (prefer target's Capital)" then check `alliance_a_outcome`.
    NO: "Covert Action: Replace 2 Opponent [relations cubes] with 2 of Bot's
    [relations cubes] in target's Areas (prefer target's Capital)", then end
    turn directly (confirmed by cropping all the way to END TURN).
    """
    if any_free_space_in_npr_areas:
        return RelationsPlacementStep.ADD_RELATIONS_THEN_CHECK_ALLIANCE
    return RelationsPlacementStep.COVERT_ACTION


# ---------------------------------------------------------------------------
# Alliance sub-chain. Two distinct "Alliance possible?" hexagons on the page
# (see module docstring) share the same footnote-1 definition but have
# different NO destinations — "A" tries Royal Marriage on a fresh target,
# "B" rejoins `relations_placement_step`.
# ---------------------------------------------------------------------------


class AllianceOutcome(str, Enum):
    PLACE_ALLIANCE_FLAG = "place_alliance_flag"
    TRY_ROYAL_MARRIAGE_ON_NEW_TARGET = "try_royal_marriage_on_new_target"  # "A" NO only
    REJOIN_RELATIONS_PLACEMENT = "rejoin_relations_placement"  # "B" NO only


def alliance_a_outcome(alliance_possible: bool) -> AllianceOutcome:
    """Alliance hex "A" (reached after "Add 2 relations cubes" following the
    FIRST "Any free space in target's Areas?" = YES). `alliance_possible`
    bundles the page's own footnote 1 verbatim: "Alliance requires: Bot is at
    Peace and has < 3 [alliance flags] in play, target is at Peace and is not
    Bot's Ally, and any Ally of target has fewer [relations cubes] than Bot
    in target's Areas." YES places the alliance flag and ends the turn
    directly (`AllianceOutcome.PLACE_ALLIANCE_FLAG` is a plain action box,
    not a branch -- confirmed by the user against the physical page: it has
    no NO output of its own); NO tries Royal Marriage with a freshly-rolled
    target instead (`royal_marriage_b_outcome`).
    """
    if alliance_possible:
        return AllianceOutcome.PLACE_ALLIANCE_FLAG
    return AllianceOutcome.TRY_ROYAL_MARRIAGE_ON_NEW_TARGET


def alliance_b_outcome(alliance_possible: bool) -> AllianceOutcome:
    """Alliance hex "B" (reached after "Select such NPR with highest Tax
    Income (prefer NPR married to Bot)" following "2+ relations cubes
    adjacent to Bot" = YES). Same `alliance_possible` definition as hex "A"
    (footnote 1). YES places the alliance flag and ends the turn directly
    (same action/box as hex "A"'s YES; see that function's docstring).

    NO rejoins `relations_placement_step` (the FIRST "Any free space in
    target's Areas?" hex) -- confirmed by the user against the physical
    page after an initial pass mistook a gap in the dash pattern, right at
    the hex's own top edge, for a missing arrow; re-cropped tightly on that
    exact point and the dash resumes on the other side, unbroken, arrowing
    up into that hex alongside the Area A-cluster's own dashed line (the two
    run close enough in parallel to look like one at low zoom).
    """
    if alliance_possible:
        return AllianceOutcome.PLACE_ALLIANCE_FLAG
    return AllianceOutcome.REJOIN_RELATIONS_PLACEMENT


# ---------------------------------------------------------------------------
# Royal Marriage sub-chain. "Place [alliance flag] on target's Capital, and
# add 1 [relations cube] there if space" (AllianceOutcome.PLACE_ALLIANCE_FLAG,
# from either alliance hex) is a plain action box with no NO output -- it
# ends the turn directly (confirmed by the user against the physical page)
# and does NOT feed into target_flag_check below. Only the FIRST "Go to:
# Diplomatic Target Chart (roll for target)" (LadderStep's
# ROLL_DIPLOMATIC_TARGET) leads into target_flag_check.
# ---------------------------------------------------------------------------


class TargetFlagCheckStep(str, Enum):
    CHECK_ROYAL_MARRIAGE = "check_royal_marriage"
    REJOIN_RELATIONS_PLACEMENT = "rejoin_relations_placement"


def target_flag_check(has_alliance_flag_on_target_npr: bool) -> TargetFlagCheckStep:
    """"[Alliance flag] on target NPR?" — reached only from the FIRST "Go to:
    Diplomatic Target Chart (roll for target)" (the freshly rolled NPR's
    alliance-flag status is genuinely uncertain here). YES proceeds to
    `royal_marriage_b_outcome`; NO rejoins `relations_placement_step` (the
    FIRST "Any free space in target's Areas?" hex — confirmed by tracing a
    long near-parallel dashed line back to it).
    """
    if has_alliance_flag_on_target_npr:
        return TargetFlagCheckStep.CHECK_ROYAL_MARRIAGE
    return TargetFlagCheckStep.REJOIN_RELATIONS_PLACEMENT


class RoyalMarriageOutcome(str, Enum):
    ROLL_MARRIAGE_DIE = "roll_marriage_die"
    ADD_RELATIONS_NO_DUPLICATE_AREAS = "add_relations_no_duplicate_areas"


def royal_marriage_b_outcome(can_enter_royal_marriage: bool) -> RoyalMarriageOutcome:
    """"Can enter Royal Marriage?" hex "B" (reached from `target_flag_check`
    YES, and from `alliance_a_outcome`'s NO). YES rolls 1d6 for the marriage
    outcome (`marriage_die_outcome`); NO goes DIRECTLY to the SAME "Add 2
    [relations cubes] in Areas where no [cube] has been placed this Turn
    (prefer target's Areas, then adjacent to Bot)" action that a die roll of
    1-2 also reaches (confirmed, not assumed).
    """
    if can_enter_royal_marriage:
        return RoyalMarriageOutcome.ROLL_MARRIAGE_DIE
    return RoyalMarriageOutcome.ADD_RELATIONS_NO_DUPLICATE_AREAS


class MarriageDieOutcome(str, Enum):
    ADD_RELATIONS_NO_DUPLICATE_AREAS = "add_relations_no_duplicate_areas"  # roll 1-2
    PLACE_MARRIAGE_ON_CAPITAL = "place_marriage_on_capital"  # roll 3-6


def marriage_die_outcome(roll: int) -> MarriageDieOutcome:
    """1d6 split under `RoyalMarriageOutcome.ROLL_MARRIAGE_DIE`: 1-2 -> "Add 2
    [relations cubes] in Areas where no [cube] has been placed this Turn
    (prefer target's Areas, then adjacent to Bot)"; 3-6 -> "Place [crown] on
    target's Capital." Both outcomes feed into `post_marriage_step` next.
    """
    if not 1 <= roll <= 6:
        raise ValueError(f"roll must be 1-6, got {roll}")
    if roll <= 2:
        return MarriageDieOutcome.ADD_RELATIONS_NO_DUPLICATE_AREAS
    return MarriageDieOutcome.PLACE_MARRIAGE_ON_CAPITAL


def post_marriage_step(at_peace_and_6plus_bp: bool) -> "RollDiplomaticTargetStep":
    """"At Peace and has 6+ [BP] left?" — checked after either
    `MarriageDieOutcome`. UNUSUAL BUT CONFIRMED (traced its YES and NO arrows
    independently, twice, specifically because this looked like a mistake):
    both YES and NO terminate at the SAME "Go to: Diplomatic Target Chart
    (roll for target, re-roll if same as any previous target this Turn)" box.
    The fact is still accepted as a parameter (it IS asked on the page) even
    though it does not change the return value here; this may read naturally
    once the physical booklet's intent is confirmed (e.g. it may matter for a
    condition not visible on this page), so it is deliberately not
    discarded.
    """
    return RollDiplomaticTargetStep.ROLL_WITH_REROLL


# ---------------------------------------------------------------------------
# External "Diplomatic Target Chart" roll (terminal step; NOT modeled beyond
# the re-roll-on-duplicate rule, which IS part of this flowchart).
# ---------------------------------------------------------------------------


class RollDiplomaticTargetStep(str, Enum):
    ROLL_INITIAL = "roll_initial"  # first roll this Turn: nothing to collide with yet
    ROLL_WITH_REROLL = "roll_with_reroll"  # re-roll if same as any previous target this Turn


@dataclass(frozen=True)
class TargetRollResult:
    target: str
    needs_reroll: bool


def resolve_diplomatic_target_roll(
    step: RollDiplomaticTargetStep,
    rolled_target: str,
    previous_targets_this_turn: Tuple[str, ...] = (),
) -> TargetRollResult:
    """Ask the player to roll against the physical Diplomatic Target Chart
    and report `rolled_target` (an opaque NPR identifier from a separate
    scenario booklet, not modeled here). If `needs_reroll` comes back True,
    the caller must roll again (same `previous_targets_this_turn`) and call
    this again — only `RollDiplomaticTargetStep.ROLL_WITH_REROLL` can ever
    need a re-roll, since `ROLL_INITIAL` has no previous target to collide
    with.
    """
    needs_reroll = (
        step is RollDiplomaticTargetStep.ROLL_WITH_REROLL
        and rolled_target in previous_targets_this_turn
    )
    return TargetRollResult(target=rolled_target, needs_reroll=needs_reroll)


# ---------------------------------------------------------------------------
# Final free-space / tax-income loop (reached from `post_marriage_step` via a
# fresh Diplomatic Target Chart roll). Re-rolls the target until one has free
# space AND a big enough Tax Income gap, or gives up only by the player
# choosing to stop rolling (the chart itself has no explicit exit).
# ---------------------------------------------------------------------------


class RerollLoopOutcome(str, Enum):
    SPEND_BP_ADD_RELATIONS = "spend_bp_add_relations"
    ROLL_NEW_TARGET = "roll_new_target"


@dataclass(frozen=True)
class RerollLoopFacts:
    any_free_space_in_target_areas: bool  # the SECOND "Any free space..." hex
    bot_relations_lt_target_tax_income: bool  # "Has [relations cubes] < target's Tax Income?"


def reroll_loop_step(f: RerollLoopFacts) -> RerollLoopOutcome:
    """Both hexes' NO re-roll (`RollDiplomaticTargetStep.ROLL_WITH_REROLL`,
    confirmed by tracing both dashed lines back to that same gray box). Only
    reaching YES on both ends the loop: "Spend 2 BP to add 2 [relations
    cubes]³ in Areas of target Realm", then end turn.
    """
    if f.any_free_space_in_target_areas and f.bot_relations_lt_target_tax_income:
        return RerollLoopOutcome.SPEND_BP_ADD_RELATIONS
    return RerollLoopOutcome.ROLL_NEW_TARGET


if __name__ == "__main__":
    # Path 1: Bot has a lone alliance flag (no marriage) on an adjacent NPR
    # with less than double its Tax Income, and Royal Marriage isn't
    # currently possible with it -> falls through to the 2+ relations check,
    # which also fails -> falls through to the "alliance flag, <2 relations"
    # check, which succeeds -> select NPR, go check relations placement.
    facts = LadderFacts(
        has_alliance_and_marriage_adjacent_npr=False,
        bot_has_higher_tax_income_than_npr=False,
        has_alliance_adjacent_npr=True,
        bot_has_double_tax_income_of_npr=False,
        can_enter_royal_marriage_on_allied_npr=False,
        has_2plus_relations_adjacent_npr=False,
        has_alliance_adjacent_npr_with_lt_2_relations=True,
    )
    decision = decide_entry_ladder(facts)
    print(decision)  # LadderDecision(step=SELECT_ALLIED_NPR_FOR_RELATIONS, ...)

    step = relations_placement_step(any_free_space_in_npr_areas=True)
    print(step)  # RelationsPlacementStep.ADD_RELATIONS_THEN_CHECK_ALLIANCE

    bonus = diplomatic_ideas_relations_bonus(diplomatic_ideas_count=3, has_relations_cube_in_supply=True)
    print(bonus)  # 2 (3+ Diplomatic Ideas -> +2 cubes on top of the printed 2)

    alliance = alliance_a_outcome(alliance_possible=True)
    print(alliance)  # AllianceOutcome.PLACE_ALLIANCE_FLAG -- ends the turn directly

    # Alliance hex "B": NO rejoins `relations_placement_step` (the FIRST
    # "Any free space in target's Areas?" hex), not a dead end.
    alliance_b = alliance_b_outcome(alliance_possible=False)
    print(alliance_b)  # AllianceOutcome.REJOIN_RELATIONS_PLACEMENT
    print(relations_placement_step(any_free_space_in_npr_areas=False))
    # RelationsPlacementStep.COVERT_ACTION

    # target_flag_check is reached only via a fresh "Go to: Diplomatic Target
    # Chart" roll -- never from alliance_a/b_outcome's PLACE_ALLIANCE_FLAG,
    # which ends the turn on its own.
    flag_check = target_flag_check(has_alliance_flag_on_target_npr=True)
    print(flag_check)  # TargetFlagCheckStep.CHECK_ROYAL_MARRIAGE

    marriage = royal_marriage_b_outcome(can_enter_royal_marriage=True)
    print(marriage)  # RoyalMarriageOutcome.ROLL_MARRIAGE_DIE
    print(marriage_die_outcome(5))  # MarriageDieOutcome.PLACE_MARRIAGE_ON_CAPITAL

    reroll = post_marriage_step(at_peace_and_6plus_bp=True)
    print(reroll)  # RollDiplomaticTargetStep.ROLL_WITH_REROLL

    # Path 2: Bot is strong enough to annex an adjacent, already-allied-and-
    # married NPR outright.
    facts2 = LadderFacts(
        has_alliance_and_marriage_adjacent_npr=True,
        bot_has_higher_tax_income_than_npr=True,
        has_alliance_adjacent_npr=True,
        bot_has_double_tax_income_of_npr=True,
        can_enter_royal_marriage_on_allied_npr=False,
        has_2plus_relations_adjacent_npr=False,
        has_alliance_adjacent_npr_with_lt_2_relations=False,
    )
    decision2 = decide_entry_ladder(facts2)
    print(decision2)  # LadderDecision(step=READY_TO_ANNEX, note='')
    print(annex_check(bot_relations_ge_realm_strength=True))  # AnnexCheckStep.ANNEX
    removed = annexation_relations_removed(
        target_tax_income=4, opponent_relations_in_npr_areas=1, bot_has_marriage_on_target=True
    )
    print(removed)  # 4  (4 + 1 - 1 for the Royal Marriage discount)
    print(
        annex_aftermath(now_owns_all_provinces_in_new_area_and_lt_2_colonial_markers=False)
    )  # AnnexAftermathStep.END_TURN

    # Diplomatic Target Chart roll with a forced re-roll on duplicate.
    first = resolve_diplomatic_target_roll(
        RollDiplomaticTargetStep.ROLL_WITH_REROLL, "France", previous_targets_this_turn=("France",)
    )
    print(first)  # TargetRollResult(target='France', needs_reroll=True)
    second = resolve_diplomatic_target_roll(
        RollDiplomaticTargetStep.ROLL_WITH_REROLL, "Castile", previous_targets_this_turn=("France",)
    )
    print(second)  # TargetRollResult(target='Castile', needs_reroll=False)

    print(
        reroll_loop_step(
            RerollLoopFacts(any_free_space_in_target_areas=True, bot_relations_lt_target_tax_income=False)
        )
    )  # RerollLoopOutcome.ROLL_NEW_TARGET
