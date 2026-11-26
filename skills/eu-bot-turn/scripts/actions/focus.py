"""FOCUS Action for a bot's turn, per Solo & Bot Rules p.14 (third of four
stacked diagrams on that page, below Unrest/Convert, above Idea).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 14, "Focus Action" flowchart. Subtitle under the banner:
"(Bot Cards, 2nd Action: 16, 17, 18, 19, 20, 21, 22, 23)" — Focus is always a
2nd action, reached when the 1st action (Convert on 16-19, Unrest on 20-23,
per `main_turn_structure.BOT_CARD_ACTIONS`) didn't take effect.

The four Focus areas on the Bot Mat correspond to the four Milestone types:
Economic, Expansion, Political, Warfare. The score threshold ("Now has 2/3
[BP] in this Focus area?") is difficulty-dependent — footnote 3 on the page
points to the Difficulty Level table on p.2, column "BP in Focus to score
Milestone": Easy = 3, Normal/Hard/Very Hard = 2. This module takes that
threshold as a plain `int` parameter (`score_threshold`) rather than
hardcoding one difficulty's number, the same way `main_turn_structure.py`
takes Bot Card costs as data instead of baking in one value.

This is a short diagram, but one junction genuinely cannot be read correctly
from a casual pass and was only confirmed by cropping the page at 400 DPI —
worth flagging because it changes the semantics noticeably from the
conversational summary this module was checked against beforehand (see
below):

  - The entry gate is "[BP] in ANY Focus area already?" — not "in THIS
    (the drawn card's named) Focus area already?". When some Focus area
    already holds BP from a previous turn, THIS turn's spent BP is added to
    THAT SAME already-active area ("Place the [BP] spent in this Focus
    area."), *regardless of which Focus type the newly drawn card names*.
    Only when ALL FOUR areas are currently empty does the BP go into the
    area named on the card ("Place the [BP] spent in the Focus area named on
    the card."). In other words, at most one Focus area is ever "live" at a
    time; a card naming a different type than the live area still feeds the
    live one. This contradicts a simpler earlier description of this action
    ("the bot places the BP into whichever Focus area the card names") —
    that is only true the first time a pool is started from empty.
  - The "fresh pool" branch above (no area was active) flows straight to
    "Put aside Bot Card. (Not reshuffled this Age)" — UNCONDITIONALLY, with
    no "Now has 2/3?" check at all. Traced at full native resolution
    (`.tmp_crop_focus/bottom_full_native.png` during reconstruction) to rule
    out a misread; the arrow really does bypass the threshold hexagon
    entirely. In practice this is moot for the printed cards (16-23 each
    cost exactly 1 BP, see `main_turn_structure.BOT_CARD_ACTIONS`, so a lone
    placement into an empty area can never itself clear a 2/3 threshold
    anyway) — but the function mirrors the drawn arrow literally rather than
    inserting a threshold check the diagram doesn't have on this branch.
  - "Now has 2/3 [BP]?" = NO (the *merge*-branch's threshold check) ALSO
    leads to "Put aside Bot Card" — not a quiet end of turn. So **any**
    Focus attempt that doesn't end in a scored Milestone sets that specific
    Bot Card aside for the rest of the Age; only reaching the threshold
    *and* successfully scoring a Milestone leaves the card in the deck. The
    BP total itself is only ever reset to 0 by "Discard all [BP] from Focus
    area", which is reached solely from the two threshold-met outcomes.
  - "Score (3)." (threshold met, no matching Milestone available) has TWO
    separate outgoing arrows, both unconditional: one into "Discard all [BP]
    from Focus area" (merging with the Milestone-scored path) and one into
    "Put aside Bot Card." Both happen together on that outcome.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class FocusType(str, Enum):
    ECONOMIC = "economic"
    EXPANSION = "expansion"
    POLITICAL = "political"
    WARFARE = "warfare"


# Which Focus type each Focus-capable Bot Card names as its 2nd Action
# (matches the "Focus (Economic/Expansion/Political/Warfare)" second_action
# strings in `main_turn_structure.BOT_CARD_ACTIONS` for cards 16-23).
FOCUS_CARD_TYPES: dict[str, FocusType] = {
    "16": FocusType.ECONOMIC,
    "17": FocusType.EXPANSION,
    "18": FocusType.POLITICAL,
    "19": FocusType.WARFARE,
    "20": FocusType.ECONOMIC,
    "21": FocusType.EXPANSION,
    "22": FocusType.POLITICAL,
    "23": FocusType.WARFARE,
}

# "BP in Focus to score Milestone" column, Difficulty Level table, p.2.
# `decide_focus_action` takes the threshold as a parameter; this table is
# just convenient reference data for a caller that knows the difficulty name.
FOCUS_SCORE_THRESHOLD_BY_DIFFICULTY: dict[str, int] = {
    "Easy": 3,
    "Normal": 2,
    "Hard": 2,
    "Very Hard": 2,
}


class FocusStep(str, Enum):
    SCORE_MILESTONE = "score_milestone"
    SCORE_THREE_SET_ASIDE = "score_three_set_aside"
    SET_ASIDE_NO_SCORE = "set_aside_no_score"


@dataclass(frozen=True)
class FocusFacts:
    """Persisted BP totals in each of the Bot's four Focus areas (before this
    turn's placement), plus the narrow facts this turn's Focus action
    branches on."""

    focus_economic: int
    focus_expansion: int
    focus_political: int
    focus_warfare: int
    card_focus_type: FocusType  # Focus type named on the just-drawn card
    bp_spent_on_card: int  # BP paid for the card (card_payment() in main_turn_structure.py)
    milestone_available: bool  # Milestone matching the *active* Focus type still available?
    score_threshold: int  # 3 on Easy, 2 on Normal/Hard/Very Hard — Difficulty table, p.2

    def value(self, focus_type: FocusType) -> int:
        return {
            FocusType.ECONOMIC: self.focus_economic,
            FocusType.EXPANSION: self.focus_expansion,
            FocusType.POLITICAL: self.focus_political,
            FocusType.WARFARE: self.focus_warfare,
        }[focus_type]


@dataclass(frozen=True)
class FocusDecision:
    step: FocusStep
    focus_type: FocusType  # which Focus area received this turn's BP
    focus_total_after: int  # that area's BP total once this decision is applied (0 if discarded)
    note: str = ""


def active_focus_type(f: FocusFacts) -> Optional[FocusType]:
    """Which Focus area (if any) already holds BP — "[BP] in any Focus area
    already?". Under normal play at most one is ever nonzero at once: every
    threshold-met outcome discards its area back to 0 before a new one can
    start (see module docstring). Raises if that invariant is violated by
    the caller's persisted state."""

    totals = {
        FocusType.ECONOMIC: f.focus_economic,
        FocusType.EXPANSION: f.focus_expansion,
        FocusType.POLITICAL: f.focus_political,
        FocusType.WARFARE: f.focus_warfare,
    }
    nonzero = [t for t, v in totals.items() if v > 0]
    if len(nonzero) > 1:
        raise ValueError(
            f"More than one Focus area holds BP at once: {nonzero} — "
            "invariant violated (every threshold-met outcome should discard "
            "its area to 0 before another can start)."
        )
    return nonzero[0] if nonzero else None


def decide_focus_action(f: FocusFacts) -> FocusDecision:
    """Walk the FOCUS flowchart (page 14) for one drawn card's 2nd Action and
    return the single outcome — score the Milestone, score 3 Prestige
    consolation and set the card aside, or just set the card aside with the
    Focus area's BP total carried forward."""

    active = active_focus_type(f)

    if active is None:
        # "[BP] in any Focus area already?" = NO: start a fresh pool in the
        # area named on the card. The diagram routes this straight to
        # "Put aside Bot Card" with no threshold check at all.
        focus_type = f.card_focus_type
        new_total = f.value(focus_type) + f.bp_spent_on_card
        return FocusDecision(
            FocusStep.SET_ASIDE_NO_SCORE,
            focus_type,
            new_total,
            note=(
                f"First {new_total} BP placed in {focus_type.value.title()} Focus — "
                "put this Bot Card aside (not reshuffled this Age)."
            ),
        )

    # "[BP] in any Focus area already?" = YES: merge this turn's BP into the
    # ALREADY-active area, even if the drawn card names a different type.
    focus_type = active
    new_total = f.value(active) + f.bp_spent_on_card

    if new_total < f.score_threshold:
        return FocusDecision(
            FocusStep.SET_ASIDE_NO_SCORE,
            focus_type,
            new_total,
            note=(
                f"{focus_type.value.title()} Focus at {new_total}/{f.score_threshold} BP — "
                "put this Bot Card aside (not reshuffled this Age); BP stays in the Focus area."
            ),
        )

    if f.milestone_available:
        return FocusDecision(
            FocusStep.SCORE_MILESTONE,
            focus_type,
            0,
            note=(
                f"Score the {focus_type.value.title()} Milestone. Gain 2 BP and score "
                "Prestige as normal; discard all BP from the Focus area."
            ),
        )

    return FocusDecision(
        FocusStep.SCORE_THREE_SET_ASIDE,
        focus_type,
        0,
        note=(
            f"No {focus_type.value.title()} Milestone available: score 3 Prestige, "
            "discard all BP from the Focus area, and put this Bot Card aside "
            "(not reshuffled this Age)."
        ),
    )


if __name__ == "__main__":
    # 1) Fresh start: all four areas empty, card 16 (Economic) drawn, 1 BP paid.
    #    -> no threshold check at all on this branch; card set aside.
    facts = FocusFacts(
        focus_economic=0,
        focus_expansion=0,
        focus_political=0,
        focus_warfare=0,
        card_focus_type=FOCUS_CARD_TYPES["16"],
        bp_spent_on_card=1,
        milestone_available=True,
        score_threshold=2,
    )
    print(decide_focus_action(facts))
    # FocusDecision(step=SET_ASIDE_NO_SCORE, focus_type=ECONOMIC, focus_total_after=1, ...)

    # 2) Economic Focus already has 1 BP from an earlier turn. Card 21 is drawn
    #    (Unrest, Focus(Expansion)) but Economic is the already-active area, so
    #    the new BP goes to Economic, not Expansion. Normal threshold (2) is
    #    now met and an Economic Milestone is available.
    facts = FocusFacts(
        focus_economic=1,
        focus_expansion=0,
        focus_political=0,
        focus_warfare=0,
        card_focus_type=FOCUS_CARD_TYPES["21"],
        bp_spent_on_card=1,
        milestone_available=True,
        score_threshold=FOCUS_SCORE_THRESHOLD_BY_DIFFICULTY["Normal"],
    )
    print(decide_focus_action(facts))
    # FocusDecision(step=SCORE_MILESTONE, focus_type=ECONOMIC, focus_total_after=0, ...)

    # 3) Political Focus has 2 BP already (Easy threshold = 3). Merging 1 more
    #    BP reaches the threshold, but no Political Milestone remains available.
    facts = FocusFacts(
        focus_economic=0,
        focus_expansion=0,
        focus_political=2,
        focus_warfare=0,
        card_focus_type=FOCUS_CARD_TYPES["18"],
        bp_spent_on_card=1,
        milestone_available=False,
        score_threshold=FOCUS_SCORE_THRESHOLD_BY_DIFFICULTY["Easy"],
    )
    print(decide_focus_action(facts))
    # FocusDecision(step=SCORE_THREE_SET_ASIDE, focus_type=POLITICAL, focus_total_after=0, ...)

    # 4) Warfare Focus has 1 BP already (Easy threshold = 3). Merging 1 more
    #    BP still leaves it below threshold.
    facts = FocusFacts(
        focus_economic=0,
        focus_expansion=0,
        focus_political=0,
        focus_warfare=1,
        card_focus_type=FOCUS_CARD_TYPES["19"],
        bp_spent_on_card=1,
        milestone_available=True,
        score_threshold=FOCUS_SCORE_THRESHOLD_BY_DIFFICULTY["Easy"],
    )
    print(decide_focus_action(facts))
    # FocusDecision(step=SET_ASIDE_NO_SCORE, focus_type=WARFARE, focus_total_after=2, ...)
