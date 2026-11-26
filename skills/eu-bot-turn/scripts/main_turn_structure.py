"""Main Turn Structure for a bot's turn, per Solo & Bot Rules p.7 (Bot Actions).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 7, "Bot Actions / Main Turn Structure" flowchart, plus the "Bot Card
Actions" table printed on the same page.

This replaces walking the flowchart by eye/prose: `decide_main_turn_action`
takes the narrow facts the flowchart actually branches on (matching the field
names in `bots-state-description.md` — `bp_available`, `bp_spent`,
`under_attack`, `can_siege_here`, `event_taken_this_round`) and returns the
single next action, exactly as the diagram would. `next_card_step` walks the
right-hand half of the same diagram (War/first/second action cascade on a
drawn Bot Card) one resumable step at a time, mirroring how `TurnState.step` /
`pending_step` in `schema.py` already persists where a turn paused.

Two branches are not obvious from a casual read of the printed diagram and
were confirmed by cropping the PDF page at 400 DPI to trace the arrows:
  - "Spent > left?" NO goes straight to "Has any Bot cards left?" (skipping
    the "At War, has 4+ left?" check entirely).
  - "At War, and has 4+ left?" NO loops back up to "Has picked Event?", not
    down to "Has any Bot cards left?".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Bot Card Actions table (page 7, bottom-right)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CardDef:
    """One row of the 'BOT CARD ACTIONS' table. `second_action`/`war_action`
    are None where the table prints '–'."""

    first_action: str
    second_action: Optional[str]
    war_action: Optional[str]
    bp_cost: int


BOT_CARD_ACTIONS: dict[str, CardDef] = {
    "01": CardDef("Event", None, None, 0),
    "02": CardDef("Military", None, None, 1),
    "03": CardDef("Military", None, None, 1),
    "04": CardDef("Military", None, None, 2),
    "05": CardDef("Diplomacy", None, "Military", 3),
    "06": CardDef("Diplomacy", None, "Military", 3),
    "07": CardDef("Diplomacy", None, None, 2),
    "08": CardDef("Diplomacy", None, None, 2),
    "09": CardDef("Naval", None, None, 1),
    "10": CardDef("Naval", None, None, 2),
    "11": CardDef("Explore", None, "Naval", 2),
    "12": CardDef("Colonize", None, "Military", 3),
    "13": CardDef("Unrest", "Spy", "Spy", 2),
    "14": CardDef("Papal Curia", "Spy", "Spy", 2),
    "15": CardDef("Convert", "Papal Curia", "Military", 2),
    "16": CardDef("Convert", "Focus (Economic)", None, 1),
    "17": CardDef("Convert", "Focus (Expansion)", None, 1),
    "18": CardDef("Convert", "Focus (Political)", None, 1),
    "19": CardDef("Convert", "Focus (Warfare)", None, 1),
    "20": CardDef("Unrest", "Focus (Economic)", None, 1),
    "21": CardDef("Unrest", "Focus (Expansion)", None, 1),
    "22": CardDef("Unrest", "Focus (Political)", None, 1),
    "23": CardDef("Unrest", "Focus (Warfare)", None, 1),
    "24": CardDef("Idea", None, None, 3),
}


def card_payment(card_id: str, bp_available: int) -> int:
    """BP actually paid for a drawn card (footnote 2, page 7): pay the shown
    cost, or all remaining BP if less — the card is executed either way."""

    cost = BOT_CARD_ACTIONS[card_id].bp_cost
    return min(cost, bp_available)


# ---------------------------------------------------------------------------
# Outer flowchart: which basic action does this turn resolve into?
# ---------------------------------------------------------------------------


class Action(str, Enum):
    EVENT = "event"
    PASS = "pass"
    DEFEND = "defend"
    SIEGE = "siege"
    COLONIZE = "colonize"
    DRAW_CARD = "draw_card"
    SPEND_1_SCORE_1 = "spend_1_score_1"


@dataclass(frozen=True)
class MainTurnFacts:
    """The narrow facts the Main Turn Structure flowchart branches on, named
    to match the persisted `bot`/`board_status`/`game` groups in
    `bots-state-description.md` rather than re-deriving them from the board.
    """

    bp_available: int  # bot.bp_available ("🪙 left")
    bp_spent: int  # bot.bp_spent ("Spent 🪙" — cubes on the spent track)
    colonists: int  # bot.colonists
    action_phase_end_triggered: bool  # game.action_phase_end_triggered
    event_taken_this_round: bool  # bot.event_taken_this_round
    under_attack: bool  # board_status.under_attack
    can_siege_here: bool  # board_status.can_siege_here
    at_war: bool  # len(bot.enemies) > 0
    has_bot_cards_left: bool  # bot's own card deck not empty


@dataclass(frozen=True)
class OuterDecision:
    action: Action
    note: str = ""


def decide_main_turn_action(f: MainTurnFacts) -> OuterDecision:
    """Walk the Main Turn Structure flowchart (page 7) and return the single
    next action for this turn. Does not resolve DEFEND/SIEGE/COLONIZE/EVENT
    internally — those have their own flowcharts on pages 8-9."""

    if f.bp_available == 0 or f.action_phase_end_triggered:
        return _event_or_pass(f)

    if f.under_attack:
        return OuterDecision(Action.DEFEND, "Spend 1 BP.")

    if f.can_siege_here:
        return OuterDecision(Action.SIEGE, "Spend 1 BP per Tax Income sieged.")

    if f.bp_available >= 3 and f.colonists >= 1:
        return OuterDecision(Action.COLONIZE, "Spend 2 BP.")

    if f.bp_spent > f.bp_available:
        if f.at_war and f.bp_available >= 4:
            return OuterDecision(Action.DRAW_CARD)
        return _event_or_pass(f)

    if f.has_bot_cards_left:
        return OuterDecision(Action.DRAW_CARD)

    return OuterDecision(Action.SPEND_1_SCORE_1, "Spend 1 BP, score 1 Prestige.")


def _event_or_pass(f: MainTurnFacts) -> OuterDecision:
    if f.event_taken_this_round:
        return OuterDecision(
            Action.PASS,
            "First to pass this round: +2 BP. Second to pass: +1 BP.",
        )
    return OuterDecision(Action.EVENT, "Spend 0 BP.")


# ---------------------------------------------------------------------------
# Inner flowchart: resolving a drawn Bot Card (War/first/second action cascade)
# ---------------------------------------------------------------------------


class CardStep(str, Enum):
    PERFORM_WAR_ACTION = "perform_war_action"
    PERFORM_FIRST_ACTION = "perform_first_action"
    PERFORM_SECOND_ACTION = "perform_second_action"
    SCORE_CONSOLATION = "score_consolation"
    END_TURN = "end_turn"


@dataclass
class CardResolutionState:
    """Resumable position within the War/first/second action cascade for one
    drawn card. Each `*_result` is None until that action has been attempted
    and the table has reported whether it took effect; set it once, the way
    `pending_step` in `schema.py` is resolved exactly once."""

    card_id: str
    at_war: bool
    war_action_result: Optional[bool] = None
    first_action_result: Optional[bool] = None
    second_action_result: Optional[bool] = None

    @property
    def card(self) -> CardDef:
        return BOT_CARD_ACTIONS[self.card_id]

    @property
    def war_eligible(self) -> bool:
        return self.at_war and self.card.war_action is not None


def next_card_step(s: CardResolutionState) -> CardStep:
    """Return the next step to resolve for this card, or END_TURN /
    SCORE_CONSOLATION once nothing is left to try. Safe to call again after
    filling in the result of whatever step was last returned."""

    if s.war_eligible:
        if s.war_action_result is None:
            return CardStep.PERFORM_WAR_ACTION
        if s.war_action_result:
            return CardStep.END_TURN
        # War Action didn't take effect -> fall through to the normal first action.

    if s.first_action_result is None:
        return CardStep.PERFORM_FIRST_ACTION
    if s.first_action_result:
        return CardStep.END_TURN

    if s.card.second_action is not None:
        if s.second_action_result is None:
            return CardStep.PERFORM_SECOND_ACTION
        if s.second_action_result:
            return CardStep.END_TURN

    return CardStep.SCORE_CONSOLATION


def describe_card_step(s: CardResolutionState, step: CardStep) -> str:
    """Plain-string rendering of what `next_card_step` decided, for the skill
    to state instead of composing the sentence by hand."""

    card = s.card
    if step is CardStep.PERFORM_WAR_ACTION:
        return f"Card {s.card_id}: at war, perform War Action — {card.war_action}."
    if step is CardStep.PERFORM_FIRST_ACTION:
        return f"Card {s.card_id}: perform first Action — {card.first_action}."
    if step is CardStep.PERFORM_SECOND_ACTION:
        return f"Card {s.card_id}: perform second Action — {card.second_action}."
    if step is CardStep.SCORE_CONSOLATION:
        return f"Card {s.card_id}: no action took effect — score Prestige equal to BP spent on the card."
    return f"Card {s.card_id}: end turn."


if __name__ == "__main__":
    # Example from this session: Poland, 0 BP left, event not yet taken.
    facts = MainTurnFacts(
        bp_available=0,
        bp_spent=0,
        colonists=0,
        action_phase_end_triggered=False,
        event_taken_this_round=False,
        under_attack=False,
        can_siege_here=False,
        at_war=False,
        has_bot_cards_left=True,
    )
    decision = decide_main_turn_action(facts)
    print(decision)  # OuterDecision(action=<Action.EVENT>, note='Spend 0 BP.')

    # Example: card 15 (Convent) drawn at peace, Papal Curia (2nd action) succeeds.
    state = CardResolutionState(card_id="15", at_war=False)
    step = next_card_step(state)
    print(describe_card_step(state, step))  # perform first Action — Convert.
    state.first_action_result = False
    step = next_card_step(state)
    print(describe_card_step(state, step))  # perform second Action — Papal Curia.
    state.second_action_result = True
    step = next_card_step(state)
    print(describe_card_step(state, step))  # end turn.
