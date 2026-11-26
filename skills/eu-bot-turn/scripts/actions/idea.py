"""IDEA Action for a bot's turn, per Solo & Bot Rules p.14 (bottommost of four
stacked diagrams on that page: Unrest / Convert / Focus / Idea).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 14, "Idea Action" flowchart (reached from Bot Card 24). Subtitle under
the banner reads "(Bot Card: 24)".

This is the shortest diagram on the page: a die roll selects a Focus type
(Administrative/Diplomatic/Military), and the Bot picks an Idea matching it.

Two distinct categorization schemes appear within a few inches of each other
on this page and must not be conflated:
  - The four FOCUS AREAS from the "Focus Action" diagram directly above this
    one on the same page -- Economic/Expansion/Political/Warfare -- tracked
    as `bot.focus.{economic,expansion,political,warfare}` per
    `bots-state-description.md`. This diagram's entry hexagon ("[token] in
    any Focus area other than Economic?") reuses the exact same cube/token
    icon as Focus Action's "[token] in any Focus area already?" hexagon
    (confirmed by cropping both at 400 DPI and comparing side by side) to ask
    whether the Bot already has a Focus token sitting in Expansion, Political,
    or Warfare.
  - The three IDEA FOCUS TYPES this diagram actually rolls/picks among --
    Administrative/Diplomatic/Military -- named `IdeaFocusType` below. These
    are a completely separate vocabulary from the Focus Action areas above,
    despite both being called "Focus" in the rulebook's prose.

Resolved ambiguity (user ruling, not drawn on the page): the entry hexagon's
YES arrow (Bot already has a token in a non-Economic Focus area) skips the
die roll and goes straight to "Any available Ideas matching this Focus
type?" -- but page 14 never prints which of Expansion/Political/Warfare
corresponds to which of Administrative/Diplomatic/Military, and neither
rulebook in `files/` states this mapping either (checked: the bot rules'
"the four Focus areas correspond with the four types of Milestones" is a
different correspondence entirely -- Milestones, not Idea types). Per the
user, the YES branch always resolves to a fixed priority order regardless
of which specific non-Economic area holds the token: Diplomatic, then
Military, then Administrative. Since `has_token_in_non_economic_focus_area`
is a single fact (not per-area), this means in practice: always Diplomatic
-- `IdeaActionState.set_focus_type_from_token` needs no argument and always
assigns `IdeaFocusType.DIPLOMATIC`. (If "Any available Ideas matching this
Focus type?" then comes back NO, the diagram's own drawn NO arrow re-rolls
the die as normal -- see below -- it does not cascade down this priority
list; the list only decides the initial YES-branch pick.)

One routing detail confirmed by cropping at 400 DPI (the two dashed arrows
visually cross right next to the die icon, so it is easy to mis-trace them
from the full-page thumbnail): BOTH "NO" arrows on this diagram -- the entry
hexagon's and "Any available Ideas matching this Focus type?"'s -- terminate
on the very same "Select Focus type" die-roll box, arriving from two
different directions (one horizontal-then-up, one straight up). They are not
one arrow reused twice; they are two separate NO exits that happen to share a
destination. Both are modeled below as `next_idea_step` returning
`IdeaStep.ROLL_FOCUS_DIE` -- the second case acting as a re-roll loop when no
Idea is available for the currently selected Focus type.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class IdeaFocusType(str, Enum):
    """The three Idea categories this diagram rolls/picks among. Distinct
    from the four Focus Action areas (Economic/Expansion/Political/Warfare --
    see module docstring) despite the shared word "Focus"."""

    ADMINISTRATIVE = "administrative"
    DIPLOMATIC = "diplomatic"
    MILITARY = "military"


def focus_type_for_roll(d6: int) -> IdeaFocusType:
    """"Select Focus type" box: 1-2 Administrative, 3-4 Diplomatic, 5-6 Military."""

    if d6 in (1, 2):
        return IdeaFocusType.ADMINISTRATIVE
    if d6 in (3, 4):
        return IdeaFocusType.DIPLOMATIC
    if d6 in (5, 6):
        return IdeaFocusType.MILITARY
    raise ValueError(f"d6 must be 1-6, got {d6}")


@dataclass(frozen=True)
class IdeaEntryFacts:
    """The facts the entry hexagon branches on: does the Bot already have a
    Focus token (bot.focus.*) sitting in a Focus area other than Economic?
    Economic is deliberately excluded -- the hexagon only asks about the
    other three areas."""

    focus_expansion: int  # bot.focus.expansion
    focus_political: int  # bot.focus.political
    focus_warfare: int  # bot.focus.warfare

    @property
    def has_token_in_non_economic_focus_area(self) -> bool:
        return self.focus_expansion > 0 or self.focus_political > 0 or self.focus_warfare > 0


class IdeaStep(str, Enum):
    ROLL_FOCUS_DIE = "roll_focus_die"
    PICK_IDEA = "pick_idea"


@dataclass
class IdeaActionState:
    """Resumable position within the IDEA flowchart for one Bot Card 24 draw.
    Mirrors `TradeDieRollState` in actions/explore.py: set a field via one of
    the two methods below, then call `next_idea_step` again."""

    entry: IdeaEntryFacts
    focus_type: Optional[IdeaFocusType] = None
    ideas_available_for_focus_type: Optional[bool] = None

    def set_focus_type_from_token(self) -> None:
        """Entry hexagon YES branch: Bot already has a token in a Focus area
        other than Economic, so the die roll is skipped. Raises if that
        precondition doesn't hold -- roll the die instead via
        `apply_focus_die_roll`. See module docstring: page 14 does not print
        which Focus area implies which `IdeaFocusType`; per the user's
        ruling this always resolves to Diplomatic (first in the stated
        priority order Diplomatic > Military > Administrative)."""

        if not self.entry.has_token_in_non_economic_focus_area:
            raise ValueError(
                "No Focus token in a non-Economic area; roll the die via "
                "apply_focus_die_roll() instead of calling this."
            )
        self.focus_type = IdeaFocusType.DIPLOMATIC
        self.ideas_available_for_focus_type = None

    def apply_focus_die_roll(self, d6: int) -> None:
        """"Select Focus type" box -- either the entry hexagon's NO branch,
        or a re-roll after "Any available Ideas matching this Focus type?"
        answered NO."""

        self.focus_type = focus_type_for_roll(d6)
        self.ideas_available_for_focus_type = None


def next_idea_step(s: IdeaActionState) -> IdeaStep:
    """Walk the IDEA flowchart (page 14) from wherever `s` currently is.

    - `s.focus_type is None`: the entry hexagon hasn't been resolved yet --
      returns ROLL_FOCUS_DIE. If `s.entry.has_token_in_non_economic_focus_area`
      is True, the caller should instead call `set_focus_type_from_token`
      (the YES branch) before calling this again.
    - `s.focus_type` set but `s.ideas_available_for_focus_type` unanswered:
      raises -- the caller must first answer "Any available Ideas matching
      this Focus type?".
    - answered True -> PICK_IDEA (terminal; see `describe_pick_idea`).
    - answered False -> ROLL_FOCUS_DIE again (the re-roll loop -- this
      hexagon's NO arrow converges on the same die box as the entry
      hexagon's NO arrow; see module docstring).
    """

    if s.focus_type is None:
        return IdeaStep.ROLL_FOCUS_DIE
    if s.ideas_available_for_focus_type is None:
        raise ValueError(
            "ideas_available_for_focus_type must be answered before calling next_idea_step again"
        )
    if s.ideas_available_for_focus_type:
        return IdeaStep.PICK_IDEA
    return IdeaStep.ROLL_FOCUS_DIE


def describe_pick_idea(focus_type: IdeaFocusType) -> str:
    """Plain-string rendering of the terminal action box, for the skill to
    state instead of composing the sentence by hand."""

    return (
        f"Pick an Idea matching the {focus_type.value.title()} Focus type. "
        "Tag this Idea and the appropriate slot on the Bot Mat's Idea Track "
        "with a chit. Score Prestige as normal. "
        "(Prefer unresearched Ideas, then random.)"
    )


if __name__ == "__main__":
    # Example 1: Bot has no Focus token outside Economic -> must roll the die,
    # and the first roll turns up a Focus type with nothing left to pick.
    facts_no_token = IdeaEntryFacts(focus_expansion=0, focus_political=0, focus_warfare=0)
    state = IdeaActionState(entry=facts_no_token)
    print(next_idea_step(state))  # IdeaStep.ROLL_FOCUS_DIE

    state.apply_focus_die_roll(3)  # rolled a 3 -> Diplomatic
    print(state.focus_type)  # IdeaFocusType.DIPLOMATIC

    state.ideas_available_for_focus_type = False  # no Diplomatic Ideas left
    print(next_idea_step(state))  # IdeaStep.ROLL_FOCUS_DIE (re-roll loop)

    state.apply_focus_die_roll(1)  # re-rolled a 1 -> Administrative
    state.ideas_available_for_focus_type = True
    print(next_idea_step(state))  # IdeaStep.PICK_IDEA
    print(describe_pick_idea(state.focus_type))
    # Pick an Idea matching the Administrative Focus type. Tag this Idea and
    # the appropriate slot on the Bot Mat's Idea Track with a chit. Score
    # Prestige as normal. (Prefer unresearched Ideas, then random.)

    # Example 2: Bot already has a token sitting in a non-Economic Focus area
    # (Political, say two cubes deep). Page 14 doesn't print which Idea Focus
    # type that implies (see module docstring), so this always resolves to
    # Diplomatic per the user's priority ruling, regardless of which area
    # the token sits in.
    facts_has_token = IdeaEntryFacts(focus_expansion=0, focus_political=2, focus_warfare=0)
    state2 = IdeaActionState(entry=facts_has_token)
    state2.set_focus_type_from_token()
    print(state2.focus_type)  # IdeaFocusType.DIPLOMATIC
    state2.ideas_available_for_focus_type = True
    print(next_idea_step(state2))  # IdeaStep.PICK_IDEA
