"""SPY Action for a bot's turn, per Solo & Bot Rules p.13 (bottom half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 13, "Spy Action" flowchart — the bottom portion of the page. ("Explore
Action" occupies the top/majority of the same page; that is a separate
diagram ported by a separate module, `actions/explore.py`.) Subtitle printed
under the banner: "(from DEFEND Action + Bot Cards, 2nd Action: 13, 14; Bot
Cards, War Action: 13, 14)" — reached from the DEFEND Action diagram (p.8),
and from Bot Cards 13 ("Unrest") and 14 ("Papal Curia") when their 2nd/War
Action is "Spy" (see `BOT_CARD_ACTIONS` in `main_turn_structure.py`).

This is the shortest diagram in the booklet after Siege Action. START (SPY)
leads into exactly two yes/no hexes and two "Covert Action" boxes, with one
terminal hand-off:

  "At War with any Opponent?"
    YES -> "Select such Opponent." -> "Opponent has 3+ [Unrest]?"
           YES -> "Covert Action: Opponent must roll Rebel Dice." -> END TURN
           NO  -> "Covert Action: Add 2 [Unrest] to Opponent's
                   [Town]." -> END TURN
    NO  -> "At War with NPR?"
           YES -> "10 Go to: MILITARY" (terminal hand-off, page 10)
           NO  -> "Select Opponent." -> straight into the SAME "Covert
                  Action: Add 2 [Unrest] to Opponent's Town..." box as above
                  (no 3+ check on this path) -> END TURN

Two things worth flagging:

  - "Opponent" and "NPR" are deliberately different concepts here, matching
    the distinction already used in `bots-state-description.md` for
    `bot.enemies[].type`: an "Opponent" is another human/bot realm, while an
    "NPR" is an independent/non-player realm. "At War with any Opponent?" =
    NO does not necessarily mean the Bot is at peace outright — it still
    checks "At War with NPR?" separately, and if that is also NO, the Bot is
    at peace with everyone and still performs a baseline Covert Action
    against an arbitrarily selected Opponent.
  - The icons printed in the hex ("Opponent has 3+ [icon]?") and in the box
    ("Add 2 [icon] to Opponent's [icon]") don't survive the PDF's text layer
    as words (icon-font glyphs, same issue `actions/siege.py` ran into with
    Province/Unrest/Rebels). Originally merged into a single guessed
    "military dice" resource; re-checked against the main rulebook's own
    icon legend (`files/general/Instrukcja_EU_PL_TXT.pdf`, p.2) at 400 DPI
    and that merge was wrong — they are two distinct, confirmed icons:
    the crossed torch-and-pitchfork glyph (both in the hex and in "Add 2
    [icon]") is Niepokój (Unrest), pixel-for-pixel identical to the
    legend's own Unrest icon; "Opponent's [icon]" is a separate disc/token
    glyph that is Miasto (Town), also pixel-for-pixel confirmed against the
    legend. The hex only prints "Opponent has 3+ Unrest?" (no Town named
    there), but the action box names the Town explicitly: "Add 2 Unrest to
    Opponent's Town" -- read together, both are about the Unrest sitting on
    whichever Town this Covert Action targets on the selected Opponent.
    This fits the established Unrest mechanic (high Unrest forces a Rebel
    Dice roll) far better than a "military dice" guess ever did. Modeled
    below as a single `opponent_town_unrest: int` count.

Nothing in this half-page needed a second crop pass to resolve a crossing —
both hexes have one straightforward green-YES/red-dashed-NO pair each, and
the convergence of the two "Add 2 Unrest..." arrows (from the hex's
NO branch, and from the peacetime "Select Opponent." box) onto the same
box is unambiguous in the source image: both incoming arrows are solid
black "move on" arrows into the same box, not a YES/NO pair.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class SpyStep(str, Enum):
    COVERT_ACTION_REBEL_DICE = "covert_action_rebel_dice"
    COVERT_ACTION_ADD_UNREST = "covert_action_add_unrest"
    GO_TO_MILITARY = "go_to_military"  # terminal hand-off, page 10 - not resolved here


@dataclass(frozen=True)
class SpyFacts:
    """The narrow facts the Spy Action flowchart branches on."""

    at_war_with_opponent: bool  # "At War with any Opponent?" (Opponent = human/bot realm)
    at_war_with_npr: bool
    # "At War with NPR?" - only consulted when at_war_with_opponent is False.
    # NPR = independent/non-player realm, per bot.enemies[].type == "npr"
    # in bots-state-description.md.
    opponent_town_unrest: int
    # Unrest already on the Town this Covert Action targets on the selected
    # Opponent (see module docstring). Only consulted along the
    # at_war_with_opponent branch ("Opponent has 3+ [Unrest]?"); irrelevant
    # (pass 0) on the other two branches.


@dataclass(frozen=True)
class SpyDecision:
    step: SpyStep
    note: str = ""


def decide_spy_action(f: SpyFacts) -> SpyDecision:
    """Walk the Spy Action flowchart (page 13, bottom half) end to end and
    return the single next step. COVERT_ACTION_* steps both end the turn;
    GO_TO_MILITARY is a terminal hand-off to the Military Action diagram
    (page 10), which this module does not resolve."""

    if f.at_war_with_opponent:
        if f.opponent_town_unrest >= 3:
            return SpyDecision(
                SpyStep.COVERT_ACTION_REBEL_DICE,
                "Select the Opponent Bot is at War with. Opponent must roll Rebel Dice.",
            )
        return SpyDecision(
            SpyStep.COVERT_ACTION_ADD_UNREST,
            "Select the Opponent Bot is at War with. Add 2 Unrest to Opponent's Town.",
        )

    if f.at_war_with_npr:
        return SpyDecision(SpyStep.GO_TO_MILITARY)

    return SpyDecision(
        SpyStep.COVERT_ACTION_ADD_UNREST,
        "Select any Opponent. Add 2 Unrest to Opponent's Town.",
    )


if __name__ == "__main__":
    # At War with an Opponent whose Town already has 3+ Unrest -> escalates
    # to forcing a Rebel Dice roll instead of adding more Unrest.
    facts = SpyFacts(
        at_war_with_opponent=True,
        at_war_with_npr=False,
        opponent_town_unrest=3,
    )
    decision = decide_spy_action(facts)
    print(decision)
    # SpyDecision(step=<SpyStep.COVERT_ACTION_REBEL_DICE>,
    #             note='Select the Opponent Bot is at War with. Opponent must roll Rebel Dice.')

    # At War with that same Opponent, but their Town only has 1 Unrest so
    # far -> just add 2 more.
    facts2 = SpyFacts(
        at_war_with_opponent=True,
        at_war_with_npr=False,
        opponent_town_unrest=1,
    )
    print(decide_spy_action(facts2))
    # SpyDecision(step=<SpyStep.COVERT_ACTION_ADD_UNREST>,
    #             note="Select the Opponent Bot is at War with. Add 2 Unrest to Opponent's Town.")

    # Not at War with any Opponent, but at War with an NPR -> this is a
    # military matter, hand off to MILITARY instead of spying.
    facts3 = SpyFacts(
        at_war_with_opponent=False,
        at_war_with_npr=True,
        opponent_town_unrest=0,
    )
    print(decide_spy_action(facts3))
    # SpyDecision(step=<SpyStep.GO_TO_MILITARY>, note='')

    # At peace with everyone -> still pick an Opponent and run the baseline
    # Covert Action (no 3+ check on this path).
    facts4 = SpyFacts(
        at_war_with_opponent=False,
        at_war_with_npr=False,
        opponent_town_unrest=0,
    )
    print(decide_spy_action(facts4))
    # SpyDecision(step=<SpyStep.COVERT_ACTION_ADD_UNREST>,
    #             note="Select any Opponent. Add 2 Unrest to Opponent's Town.")
