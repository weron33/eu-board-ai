"""UNREST Action for a bot's turn, per Solo & Bot Rules p.14 (topmost of four
stacked diagrams on that page).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 14, "Unrest Action" flowchart — the first (topmost) of four diagrams
stacked on that page (Unrest, Convert, Focus, Idea; the other three are
handled elsewhere). Subtitle under the banner: "(Bot Cards: 13, 20, 21, 22,
23)".

Two bot-owned tokens appear in this diagram and must not be confused, even
though both are drawn as a shield:

  - The flaming torch-and-pitchfork icon ("Owns any Provinces with [X]?",
    "Remove [X] from 2 Provinces...") is the **Unrest token**, placed on
    individual Provinces. This is the same concept the rest of this project
    calls Unrest.
  - The shield-with-a-white-heart icon used throughout the rest of the
    diagram ("Has < 2 [X] in play...", "Remove/Place [X]...") is the **Core**
    token — confirmed by cropping page 4's "Claims & Core Tokens" section at
    400 DPI: "The Bot will only use the [solid black shield] numbered 1-6 as
    [Claim token], while those numbered 7-8 will only be used for the
    [shield-with-white-heart] on their reverse side [Core token]." The solid
    black shield (Claim token, no heart) is a *different* token that only
    shows up in this diagram's footnote (below), never as a branch condition
    here. `core_tokens` below refers to the heart-shield Core token, not the
    Claim token.

Footnote 1 on the Core-token "Place" action ("Place [Core] in eligible Area
with highest total Tax Value.¹"): "Remove all other Bots' [Claim token]
from Areas where [Core token] are placed." This is a side effect of placing a
Core token, not a branch condition, so it is only carried in `note` text
below, not modeled as a separate fact/step.

One arrow routing was not obvious from a casual read and was confirmed by
cropping the PDF page at 400 DPI: the "Has < 2 Core tokens in play, and can
place a Core token?" question's YES arrow goes *directly* to the "Place Core
in eligible Area with highest total Tax Value" box, bypassing the "Remove
Core from Area with lowest total Tax Value" box entirely. That removal box is
reached only from the *other* question below it ("Owns all Provinces in
eligible Area with higher total Tax Value than any current Core Area?" =
YES), whose arrow flows up into the removal box, which then flows on
(unconditional, black) into the same "Place" box. In other words, the
"remove lowest, then place highest" pair only runs when the Bot must first
free up a Core token by giving up its worst current Area; if the Bot still
has a token to spare (< 2 in play) it skips straight to placing.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class UnrestStep(str, Enum):
    REMOVE_UNREST_FROM_TWO_PROVINCES = "remove_unrest_from_two_provinces"
    REMOVE_CORE_FROM_LOWEST_TAX_AREA = "remove_core_from_lowest_tax_area"
    PLACE_CORE_IN_HIGHEST_TAX_AREA = "place_core_in_highest_tax_area"
    PERFORM_SECOND_ACTION = "perform_second_action"


@dataclass(frozen=True)
class UnrestFacts:
    """The narrow facts the UNREST flowchart (p.14) branches on."""

    owns_provinces_with_unrest: bool  # "Owns any Provinces with Unrest token?"
    core_tokens_in_play: int  # Bot's Core tokens currently placed on Areas
    can_place_core_token: bool  # a Core token is available (off-board) AND an eligible Area exists for it — "and can place a Core?"
    owns_all_provinces_in_eligible_higher_tax_area: bool  # "Owns all Provinces in eligible Area with higher total Tax Value than any current Core Area?"


@dataclass(frozen=True)
class UnrestDecision:
    """`steps` are unconditional once reached — no intermediate "did it take
    effect?" check exists in this diagram, unlike e.g. the Bot Card cascade
    in `main_turn_structure.py` — so the whole chain to END TURN can be
    returned at once."""

    steps: tuple[UnrestStep, ...]
    note: str = ""


def decide_unrest_action(f: UnrestFacts) -> UnrestDecision:
    """Walk the UNREST flowchart (page 14, top diagram) from START to the
    end of this card's action, returning every step to perform in order."""

    if f.owns_provinces_with_unrest:
        return UnrestDecision(
            (UnrestStep.REMOVE_UNREST_FROM_TWO_PROVINCES,),
            "Remove Unrest tokens from 2 Provinces Owned by Bot "
            "(prefer Capital, then Large Area).",
        )

    if f.core_tokens_in_play < 2 and f.can_place_core_token:
        return UnrestDecision(
            (UnrestStep.PLACE_CORE_IN_HIGHEST_TAX_AREA,),
            "Place Core token in eligible Area with highest total Tax Value "
            "(remove all other Bots' Claim tokens from that Area).",
        )

    if f.owns_all_provinces_in_eligible_higher_tax_area:
        return UnrestDecision(
            (
                UnrestStep.REMOVE_CORE_FROM_LOWEST_TAX_AREA,
                UnrestStep.PLACE_CORE_IN_HIGHEST_TAX_AREA,
            ),
            "Remove Core token from Area with lowest total Tax Value, then "
            "place it in the eligible Area with highest total Tax Value "
            "(remove all other Bots' Claim tokens from that Area).",
        )

    return UnrestDecision(
        (UnrestStep.PERFORM_SECOND_ACTION,),
        "No Unrest/Core action available — perform the second Action on the "
        "drawn Bot Card instead.",
    )


if __name__ == "__main__":
    # Example 1: Bot owns a Province with an Unrest token -> clear it directly.
    facts = UnrestFacts(
        owns_provinces_with_unrest=True,
        core_tokens_in_play=1,
        can_place_core_token=True,
        owns_all_provinces_in_eligible_higher_tax_area=False,
    )
    print(decide_unrest_action(facts))
    # UnrestDecision(steps=(<UnrestStep.REMOVE_UNREST_FROM_TWO_PROVINCES>,),
    #                note='Remove Unrest tokens from 2 Provinces Owned by Bot ...')

    # Example 2: no Unrest, Bot already has 2 Core tokens in play, but it owns
    # every Province of a higher-Tax-Value eligible Area -> swap worst for best.
    facts = UnrestFacts(
        owns_provinces_with_unrest=False,
        core_tokens_in_play=2,
        can_place_core_token=False,
        owns_all_provinces_in_eligible_higher_tax_area=True,
    )
    print(decide_unrest_action(facts))
    # UnrestDecision(steps=(<UnrestStep.REMOVE_CORE_FROM_LOWEST_TAX_AREA>,
    #                       <UnrestStep.PLACE_CORE_IN_HIGHEST_TAX_AREA>),
    #                note='Remove Core token from Area with lowest total Tax Value, ...')

    # Example 3: no Unrest, room for a new Core token, and can place one ->
    # place directly without needing to remove an existing one first.
    facts = UnrestFacts(
        owns_provinces_with_unrest=False,
        core_tokens_in_play=1,
        can_place_core_token=True,
        owns_all_provinces_in_eligible_higher_tax_area=False,
    )
    print(decide_unrest_action(facts))
    # UnrestDecision(steps=(<UnrestStep.PLACE_CORE_IN_HIGHEST_TAX_AREA>,),
    #                note='Place Core token in eligible Area with highest total Tax Value ...')

    # Example 4: dead end -> fall back to the card's second Action.
    facts = UnrestFacts(
        owns_provinces_with_unrest=False,
        core_tokens_in_play=2,
        can_place_core_token=False,
        owns_all_provinces_in_eligible_higher_tax_area=False,
    )
    print(decide_unrest_action(facts))
    # UnrestDecision(steps=(<UnrestStep.PERFORM_SECOND_ACTION>,),
    #                note='No Unrest/Core action available ...')
