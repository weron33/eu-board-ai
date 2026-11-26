"""Convert Action for a bot's turn, per Solo & Bot Rules p.14 (second of four
stacked diagrams on that page).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 14, "Convert Action" flowchart (page 14 stacks four short, independent
diagrams top to bottom: Unrest Action, Convert Action [this module], Focus
Action, Idea Action — each ported separately). Subtitle printed under the
banner: "(Bot Cards: 15, 16, 17, 18, 19)" — matches `BOT_CARD_ACTIONS["15"]`
through `["19"]` in `main_turn_structure.py`, where "Convert" is the first
Action on each of those cards.

This is a short, simple diagram (three yes/no questions, no loops), but one
genuine ambiguity was worth confirming by cropping the PDF at 400 DPI rather
than guessing from the inline render:

  - The "Perform second Action on card instead." box reached from the first
    and third questions' NO branches has **no drawn arrow to END TURN** in
    this diagram — unlike the textually identical box in the Unrest Action
    diagram directly above it on the same page, which *does* have a black
    "move on" arrow into its own END TURN. This isn't a missing step: handing
    off to "perform second Action" re-enters the second-action cascade
    already modeled as `CardStep.PERFORM_SECOND_ACTION` /
    `next_card_step()` in `main_turn_structure.py`, and that cascade already
    terminates in its own `CardStep.END_TURN`. The two diagrams simply drew
    the same handoff differently; `ConvertStep.PERFORM_SECOND_ACTION` below
    is a pointer into that existing cascade, not a dead end.

Three Religion-related terms appear and must not be confused:
  - "Religious Dissent" — the condition checked by the entry question ("Any
    Areas with Religious Dissent?"); this is the same Unrest-style marker
    used elsewhere in the rules (e.g. the "Owns any Provinces with [Unrest]?"
    question in the Unrest Action diagram on the same page), not a separate
    per-Area counter tracked by this module.
  - "State Religion" — `bot.state_religion` (see `bots-state-description.md`),
    compared against the religion of a Bot's own Areas/Provinces.
  - The parenthetical mechanical detail on the "Change State Religion to
    majority Religion" box — "(Lose 3 Prestige and one [crown icon]. Move 5
    [icon]. Add Unrest and roll Rebel Dice.)" — is explicitly footnoted on
    the page: "Same procedure as the Change State Religion Action on page 13
    of the main rules." That "main rules" is the BASE game rulebook, a
    different PDF from the one this module is sourced from, and is out of
    scope here per the porting task. That full procedure is therefore not
    modeled as separate dataclass fields/logic — it is carried verbatim
    (icons described in brackets) in `ConvertDecision.note`, the same way
    `actions/colonize.py` carries its untracked Small/Large Colony token text
    verbatim rather than modeling it.

Resource/token note: the "Gain 1 [icon]" on the majority-religion box and the
"Score (2)" on the per-Area conversion box use the same BP and Prestige icons
established on page 7 (confirmed against the page 7 legend box and the
Bot Card Actions table, which uses the identical hex/face token for BP) and
in `main_turn_structure.py` / `actions/explore.py` — i.e. `bp_available` and
Prestige respectively. "Prefer Area with own [disc icon] of most Tax Value"
uses the same Small/Large Colony settlement-token icon documented in
`actions/colonize.py`'s module docstring ("Colony"), not `colonial_markers`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ConvertStep(str, Enum):
    PERFORM_SECOND_ACTION = "perform_second_action"
    CHANGE_STATE_RELIGION_TO_MAJORITY = "change_state_religion_to_majority"
    CONVERT_AREA_TO_STATE_RELIGION = "convert_area_to_state_religion"


@dataclass(frozen=True)
class ConvertFacts:
    """The narrow facts the Convert Action flowchart branches on, phrased to
    match the three diamond questions on the page."""

    has_areas_with_religious_dissent: bool  # "Any Areas with Religious Dissent?"

    catholic_all_areas_protestant_or_vice_versa: bool
    # "Is Catholic and all its Areas are Protestant, or vice versa?" — True
    # when the Bot's state_religion and the religion of *all* its Areas are
    # fully, uniformly flipped relative to each other.

    dissenting_area_all_provinces_owned_by_bot_or_same_religion: bool
    # "All Provinces in a dissenting Area Owned by Bot, or by Realms with
    # same State Religion?" — only consulted when the previous question is
    # False; picks one dissenting Area eligible for direct conversion.


@dataclass(frozen=True)
class ConvertDecision:
    step: ConvertStep
    note: str = ""


def decide_convert(f: ConvertFacts) -> ConvertDecision:
    """Walk the Convert Action flowchart (page 14) from CONVERT to its
    terminal step. Does not resolve the second-action handoff itself — see
    `CardStep.PERFORM_SECOND_ACTION` / `next_card_step()` in
    `main_turn_structure.py` for that cascade."""

    if not f.has_areas_with_religious_dissent:
        return ConvertDecision(
            ConvertStep.PERFORM_SECOND_ACTION,
            note="No Areas with Religious Dissent — perform the second "
            "Action on the drawn Bot Card instead.",
        )

    if f.catholic_all_areas_protestant_or_vice_versa:
        return ConvertDecision(
            ConvertStep.CHANGE_STATE_RELIGION_TO_MAJORITY,
            note="Change State Religion to majority Religion. Gain 1 BP. "
            "(Lose 3 Prestige and one [crown icon]. Move 5 [icon]. Add "
            "Unrest and roll Rebel Dice. Same procedure as the Change State "
            "Religion Action on page 13 of the base rulebook — out of scope "
            "here.)",
        )

    if f.dissenting_area_all_provinces_owned_by_bot_or_same_religion:
        return ConvertDecision(
            ConvertStep.CONVERT_AREA_TO_STATE_RELIGION,
            note="Convert Area to State Religion. Score 2 Prestige. (Prefer "
            "Area with own Colony of most Tax Value.)",
        )

    return ConvertDecision(
        ConvertStep.PERFORM_SECOND_ACTION,
        note="No dissenting Area is fully owned by the Bot or by Realms "
        "sharing its State Religion — perform the second Action on the "
        "drawn Bot Card instead.",
    )


if __name__ == "__main__":
    # Example 1: no Religious Dissent anywhere -> straight to second Action.
    facts_none = ConvertFacts(
        has_areas_with_religious_dissent=False,
        catholic_all_areas_protestant_or_vice_versa=False,
        dissenting_area_all_provinces_owned_by_bot_or_same_religion=False,
    )
    print(decide_convert(facts_none))
    # ConvertDecision(step=<ConvertStep.PERFORM_SECOND_ACTION>,
    #                  note='No Areas with Religious Dissent ... instead.')

    # Example 2: Dissent present, and the Bot's Areas are now uniformly the
    # opposite religion of its current State Religion -> flip State Religion.
    facts_flip = ConvertFacts(
        has_areas_with_religious_dissent=True,
        catholic_all_areas_protestant_or_vice_versa=True,
        dissenting_area_all_provinces_owned_by_bot_or_same_religion=False,
    )
    print(decide_convert(facts_flip))
    # ConvertDecision(step=<ConvertStep.CHANGE_STATE_RELIGION_TO_MAJORITY>,
    #                  note='Change State Religion to majority Religion. Gain 1 BP. ...')

    # Example 3: Dissent present, not a full flip, but one dissenting Area is
    # entirely owned by the Bot/same-religion Realms -> convert that Area.
    facts_area = ConvertFacts(
        has_areas_with_religious_dissent=True,
        catholic_all_areas_protestant_or_vice_versa=False,
        dissenting_area_all_provinces_owned_by_bot_or_same_religion=True,
    )
    print(decide_convert(facts_area))
    # ConvertDecision(step=<ConvertStep.CONVERT_AREA_TO_STATE_RELIGION>,
    #                  note='Convert Area to State Religion. Score 2 Prestige. ...')

    # Example 4: Dissent present, no full flip, and no eligible dissenting
    # Area -> fall through to second Action (same terminal step as Example 1,
    # reached via the third question's NO branch instead of the first).
    facts_fallthrough = ConvertFacts(
        has_areas_with_religious_dissent=True,
        catholic_all_areas_protestant_or_vice_versa=False,
        dissenting_area_all_provinces_owned_by_bot_or_same_religion=False,
    )
    print(decide_convert(facts_fallthrough))
    # ConvertDecision(step=<ConvertStep.PERFORM_SECOND_ACTION>,
    #                  note='No dissenting Area is fully owned ... instead.')
