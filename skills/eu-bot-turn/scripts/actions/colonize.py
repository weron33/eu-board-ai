"""Colonize Action for a bot's turn, per Solo & Bot Rules p.9 (top half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 9, "Colonize Action" flowchart (top of the page — "Event Action" on the
bottom half of the same page is a different diagram, ported separately).
Subtitle printed under the banner: "(from Main Turn Structure + EXPLORE
Action + Bot Card: 12)".

This module is the actual implementation behind the terminal "Go to:
COLONIZE" handoff at the end of `actions/explore.py`'s entry chain
(`ExploreStep.GO_TO_COLONIZE`).

Three distinct resources/tokens appear in this diagram and must not be
confused:
  - `colonists` — the population token (cube+person icon), spent 3 at a time
    here ("Has 3+ [colonist]?", "Remove 3/all of Bot's [colonist] from the
    Colonist Pool").
  - `colonial_markers` — the shield-icon distant-province claim token
    ("any Colonial [marker] connected to Capital..."), named to match
    `actions/explore.py`'s use of the same term for the same shield icon.
  - the Small/Large Colony settlement token (a disc/coin icon) — a
    *different*, board-level concept: it is what a Colonial marker gets
    *replaced by* in the "Replace a Colonial [marker] with a Small [Colony]"
    action box, and the same disc icon is also used in "...continuous chain
    of Bot's [Colony] and/or Ships" to mean the Bot's own placed Colonies.
    Nothing downstream branches on this token's count, so it is not modeled
    as a dataclass field — the action box text is carried verbatim in the
    `note` field instead.

This page is short and reads cleanly at normal resolution; the only point
confirmed by cropping the PDF at 400 DPI was that the "Has 3+ [colonist]?"
NO branch and the "Has 2+ [colonist] and connected Colonial [marker]?" NO
branch are two *separate* dashed red arrows (one per decision — the lower
one bends down then right beneath the first), not a single shared arrow —
and that both the YES path (via "Remove 3... Gain 1 Prestige") and the NO
path (via "Remove all...", no Prestige) converge on the same "Replace a
Colonial [marker] with a Small [Colony]" box before END TURN. This is the
same shared-terminal-node pattern already documented in `main_turn_structure.py`
("Has picked Event?") and `actions/explore.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ColonizeStep(str, Enum):
    GO_TO_EXPLORE = "go_to_explore"
    REMOVE_3_GAIN_PRESTIGE_REPLACE_MARKER = "remove_3_gain_prestige_replace_marker"
    REMOVE_ALL_REPLACE_MARKER = "remove_all_replace_marker"


@dataclass(frozen=True)
class ColonizeFacts:
    """The narrow facts the Colonize Action flowchart branches on."""

    colonists: int  # bot.colonists ("[cube+person] Colonist" pool)
    has_connected_colonial_marker: bool
    # "Has 2+ [colonist] and any Colonial [marker] connected to Capital via a
    # continuous chain of Bot's [Colony] and/or Ships?" — the connectivity
    # half of that combined condition; `colonists` supplies the "2+" half.


@dataclass(frozen=True)
class ColonizeDecision:
    step: ColonizeStep
    note: str = ""


def decide_colonize(f: ColonizeFacts) -> ColonizeDecision:
    """Walk the Colonize Action flowchart (page 9, top) from COLONIZE to its
    terminal step: handing off to EXPLORE, or spending colonists and
    replacing a Colonial marker with a Small Colony before ending the turn.
    """

    if not (f.colonists >= 2 and f.has_connected_colonial_marker):
        return ColonizeDecision(
            ColonizeStep.GO_TO_EXPLORE,
            note="Fewer than 2 colonists, or no Colonial marker connected to Capital.",
        )

    if f.colonists >= 3:
        return ColonizeDecision(
            ColonizeStep.REMOVE_3_GAIN_PRESTIGE_REPLACE_MARKER,
            note=(
                "Remove 3 of Bot's colonists from the Colonist Pool. Gain 1 "
                "Prestige. Replace a Colonial marker with a Small Colony "
                "(prefer adjacent to Bot's Colony, then Ports). End turn."
            ),
        )

    return ColonizeDecision(
        ColonizeStep.REMOVE_ALL_REPLACE_MARKER,
        note=(
            "Remove all of Bot's colonists from the Colonist Pool. Replace a "
            "Colonial marker with a Small Colony (prefer adjacent to Bot's "
            "Colony, then Ports). End turn."
        ),
    )


if __name__ == "__main__":
    # Example 1: 2 colonists (not yet 3+), connected Colonial marker present
    # -> spend them all, no Prestige, still replace the marker.
    facts_two = ColonizeFacts(colonists=2, has_connected_colonial_marker=True)
    decision_two = decide_colonize(facts_two)
    print(decision_two)
    # ColonizeDecision(step=<ColonizeStep.REMOVE_ALL_REPLACE_MARKER>,
    #                   note='Remove all of Bot's colonists ... End turn.')

    # Example 2: 4 colonists, connected Colonial marker -> spend 3, gain 1
    # Prestige, replace the marker.
    facts_four = ColonizeFacts(colonists=4, has_connected_colonial_marker=True)
    decision_four = decide_colonize(facts_four)
    print(decision_four)
    # ColonizeDecision(step=<ColonizeStep.REMOVE_3_GAIN_PRESTIGE_REPLACE_MARKER>,
    #                   note='Remove 3 of Bot's colonists ... End turn.')

    # Example 3: only 1 colonist -> entry condition fails -> hand off to
    # EXPLORE (ExploreStep.GO_TO_COLONIZE's counterpart in the other
    # direction; this is where a bot with too few colonists goes instead).
    facts_one = ColonizeFacts(colonists=1, has_connected_colonial_marker=True)
    decision_one = decide_colonize(facts_one)
    print(decision_one)
    # ColonizeDecision(step=<ColonizeStep.GO_TO_EXPLORE>,
    #                   note='Fewer than 2 colonists, or no Colonial marker connected to Capital.')

    # Example 4: 3 colonists but no Colonial marker connected to Capital ->
    # also hand off to EXPLORE.
    facts_disconnected = ColonizeFacts(colonists=3, has_connected_colonial_marker=False)
    decision_disconnected = decide_colonize(facts_disconnected)
    print(decision_disconnected)
    # ColonizeDecision(step=<ColonizeStep.GO_TO_EXPLORE>, note='...')
