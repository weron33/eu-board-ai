"""Bot state schema for EU: Cena władzy, per bots-state-description.md.

Mirrors the four persisted groups (`game`, `bot`, `board_status`, `turn`) as
dataclasses so the skill can load/save plain dict (JSON/YAML) state without
re-deriving field meaning each time. Mechanical work — building the state,
stringifying what's pending — lives here in code; the agent reads the output
and decides what to say or ask next.

Only `turn` is modeled in enough depth for `describe_action`; `game`/`bot`/
`board_status` are included for completeness of the schema but kept as plain
dicts where bots-state-description.md doesn't need stricter typing yet.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class PendingStep:
    """An action paused mid-resolution, awaiting one fact from the table."""

    id: str
    expects: str
    required_fields: list[str] = field(default_factory=list)
    question: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Optional[dict[str, Any]]) -> Optional["PendingStep"]:
        if not data:
            return None
        return cls(
            id=data["id"],
            expects=data["expects"],
            required_fields=list(data.get("required_fields", [])),
            question=data.get("question"),
        )


@dataclass
class TurnState:
    """The `turn` group: where the skill paused and what it already did.

    `card_cost_paid` stays `None` until payment happens (step 2 of card
    resolution) — `0` is a valid paid cost and must stay distinguishable
    from "not charged yet".
    """

    turn_id: str
    entry_mode: str  # "start_turn" | "resolve_drawn_card"
    bot_id: Optional[str] = None
    card_id: Optional[str] = None
    action: Optional[str] = None  # e.g. "military", "diplomacy", "administrative", "event"
    step: Optional[str] = None
    target_realm_id: Optional[str] = None
    card_cost_paid: Optional[int] = None
    ship_placed_this_turn: bool = False
    first_battle_win_rewarded: bool = False
    targets_tried: list[str] = field(default_factory=list)
    observations: dict[str, Any] = field(default_factory=dict)
    pending_step: Optional[PendingStep] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TurnState":
        return cls(
            turn_id=data["turn_id"],
            entry_mode=data.get("entry_mode", "start_turn"),
            bot_id=data.get("bot_id"),
            card_id=data.get("card_id"),
            action=data.get("action"),
            step=data.get("step"),
            target_realm_id=data.get("target_realm_id"),
            card_cost_paid=data.get("card_cost_paid"),
            ship_placed_this_turn=data.get("ship_placed_this_turn", False),
            first_battle_win_rewarded=data.get("first_battle_win_rewarded", False),
            targets_tried=list(data.get("targets_tried", [])),
            observations=dict(data.get("observations", {})),
            pending_step=PendingStep.from_dict(data.get("pending_step")),
        )


def describe_action(turn: TurnState) -> str:
    """Return a short, human-readable summary of the action chosen this turn.

    Used wherever the skill needs to state (not decide) what's happening —
    e.g. in a turn report, or when resuming after a pending question. Does
    not invent anything: it only renders fields already present on `turn`.
    """
    who = turn.bot_id or "Bot"

    if turn.action is None:
        return f"{who}: no action chosen yet (turn {turn.turn_id})."

    parts = [f"{who} chose action: {turn.action}"]

    if turn.card_id is not None:
        parts.append(f"via card {turn.card_id}")

    if turn.card_cost_paid is not None:
        parts.append(f"(paid {turn.card_cost_paid} BP)")

    if turn.target_realm_id is not None:
        parts.append(f"— target: {turn.target_realm_id}")

    summary = " ".join(parts) + "."

    if turn.step:
        summary += f" Current step: {turn.step}."

    if turn.pending_step is not None:
        ps = turn.pending_step
        needed = ", ".join(ps.required_fields) if ps.required_fields else ps.expects
        summary += f" Waiting for: {needed}."

    return summary


if __name__ == "__main__":
    example = TurnState.from_dict(
        {
            "turn_id": "r2-france-t3",
            "entry_mode": "resolve_drawn_card",
            "bot_id": "france",
            "card_id": "05",
            "action": "military",
            "step": "land_battle.await_result",
            "target_realm_id": "england",
            "card_cost_paid": 3,
            "pending_step": {
                "id": "r2-france-t3-battle1",
                "expects": "land_battle_result",
                "required_fields": ["outcome", "bot_losses"],
                "question": "Jak zakończyła się bitwa dla bota i ile jego jednostek stracono?",
            },
        }
    )
    print(describe_action(example))
