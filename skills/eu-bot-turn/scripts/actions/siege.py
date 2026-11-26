"""SIEGE Action for a bot's turn, per Solo & Bot Rules p.8 (bottom half).

Source: `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`,
page 8, "Siege Action" flowchart — the bottom half of the page. ("Defend
Action" occupies the top half of the same page; that is a separate diagram
ported by a separate module.) Subtitle printed under the banner:
"(from Main Turn Structure + from DEFEND and MILITARY Actions)" — three
different diagrams (Main Turn Structure p.7, Defend Action p.8 top, Military
Action p.10) each hand off here as a terminal "Go to: SIEGE" step; this
module is the actual implementation they are deferring to.

Two of those call sites also award BP on top of what happens here (Defend
Action: flat "Gain 1 BP"; Military Action: "Gain BP = BP spent on drawn Bot
Card - 1"). That gain belongs to the *caller*: the Siege Action diagram
itself (page 8) never mentions a BP gain, only a BP spend, so it is out of
scope for `resolve_siege` below.

This is the shortest diagram in the booklet: one action box computes how
much gets Sieged, then a single yes/no hex decides whether the Bot's Army
stays on the map in this Area or is removed, then END TURN either way.
Nothing on this half-page needed cropping to resolve an ambiguous arrow —
both arrows out of the hex ("At War, or has [Province] with [Unrest] or
[Rebels] on them in this Area?") are unambiguous: green solid YES goes
straight to END TURN (Army stays); red dashed NO loops up to "Remove Army
from map." first, then down into the same END TURN. The one thing that
*did* need cross-checking was the hex's wording itself: the PDF's extracted
text layer renders the icon-font glyphs
for "Province", "Unrest" and "Rebels" as the bare letters "t", "u" and "R".
That trio is resolved unambiguously by an almost word-for-word sentence
elsewhere in the booklet (page 2, Peace & Rebels Phase, step D): "If a Bot
is now at Peace, remove the Bot's Army from the map, unless the Bot has any
[t] with [u] or [R] on them in the Area where their Army is located" -- spelled
out in prose a few lines earlier on that same page as Province / Unrest /
Rebels tokens. That cross-reference, not a guess from the glyphs alone, is
what fixes the hex's question as "At War, or has Province(s) with Unrest or
Rebels on them in this Area?".

Footnote 3 (the only footnote on this half of the page) is folded into
`resolve_siege`'s BP/Tax Value math (the "3+ Military Ideas" doubling, cap
of 3 BP spent / 6 Tax Value sieged — this matches the "Military Ideas"
bonus row on page 3: "3+ Ideas: Siege 2 Tax Value per BP spent during SIEGE
Action"). The rest of footnote 3 (Island Provinces needing an adjacent Bot
Ship; falling back to a Large Province when the Bot has only 1 BP and no
Small Province to Siege) is a *province-selection* rule that depends on
which Provinces are actually available on the physical board, the same way
"(Prefer own Core Provinces Occupied by Enemy, then any Opponents'
Provinces, then NPRs)" is -- both are left as the prose `note` on
`SiegeOutcome` rather than modeled as logic, matching how other modules in
this port (e.g. `actions/explore.py`'s "(Prefer adjacent to...)" hints) treat
board-dependent target selection.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ArmyDisposition(str, Enum):
    """What happens to the Bot's Army in this Area after the Siege resolves,
    per the diagram's one hex ("At War, or has Province(s) with Unrest or
    Rebels on them in this Area?"). Both outcomes are followed by END TURN."""

    KEEP_ARMY_IN_AREA = "keep_army_in_area"  # hex = YES: Army stays, straight to END TURN
    REMOVE_ARMY_FROM_MAP = "remove_army_from_map"  # hex = NO: "Remove Army from map." box, then END TURN


@dataclass(frozen=True)
class SiegeFacts:
    """The narrow facts the Siege Action flowchart branches on."""

    bp_available: int  # bot.bp_available ("🪙 left")
    has_3plus_military_ideas: bool  # page 3 "Military Ideas" bonus row, footnote 3
    at_war: bool  # len(bot.enemies) > 0
    area_has_province_with_unrest_or_rebels: bool
    # "At War, or has Province(s) with Unrest or Rebels on them in this Area?"
    # (page 2 step D uses the identical phrase for the equivalent Peace-time check)


@dataclass(frozen=True)
class SiegeOutcome:
    bp_spent: int
    tax_value_sieged: int
    disposition: ArmyDisposition
    note: str = ""


def compute_siege_spend(f: SiegeFacts) -> tuple[int, int]:
    """(bp_spent, tax_value_sieged) per the action box: "Siege Hostile
    Provinces of up to 3 Tax Value (Bot ignores Siege Strength). Spend 1 BP
    per Tax Value sieged." With 3+ Military Ideas (footnote 3 / p.3 table),
    the ratio doubles to 2 Tax Value per BP, up to 6 Tax Value total — in
    both cases the Bot spends at most 3 BP here.

    This returns the *maximum* the Bot is willing to commit, mirroring how
    `card_payment` in `main_turn_structure.py` computes intended spend
    rather than board-verified availability: the actual Tax Value sieged
    may be lower if the board does not offer that much to besiege in this
    Area.
    """

    bp_spent = min(f.bp_available, 3)
    tax_value_per_bp = 2 if f.has_3plus_military_ideas else 1
    return bp_spent, bp_spent * tax_value_per_bp


def decide_army_disposition(f: SiegeFacts) -> ArmyDisposition:
    """Walk the diagram's single hex: "At War, or has Province(s) with
    Unrest or Rebels on them in this Area?" Green YES keeps the Army in the
    Area (straight to END TURN); red dashed NO removes the Army from the
    map first (then END TURN)."""

    if f.at_war or f.area_has_province_with_unrest_or_rebels:
        return ArmyDisposition.KEEP_ARMY_IN_AREA
    return ArmyDisposition.REMOVE_ARMY_FROM_MAP


def resolve_siege(f: SiegeFacts) -> SiegeOutcome:
    """Walk the whole Siege Action flowchart (page 8, bottom half) end to
    end: compute the BP spend / Tax Value Sieged, then decide whether the
    Army stays in the Area or is removed from the map. Both paths end the
    turn."""

    bp_spent, tax_value_sieged = compute_siege_spend(f)
    disposition = decide_army_disposition(f)
    note = (
        "Prefer own Core Provinces Occupied by Enemy, then any Opponents' "
        "Provinces, then NPRs. Bot ignores Siege Strength. Island Provinces "
        "require a Bot Ship in an adjacent Sea Zone; with only 1 BP "
        "available and no Small Province to Siege, Siege a Large Province "
        "instead."
    )
    return SiegeOutcome(bp_spent, tax_value_sieged, disposition, note)


if __name__ == "__main__":
    # Example: Bot has 2 BP, no 3+ Military Ideas, at war -> sieges 2 Tax
    # Value for 2 BP, Army stays in the Area (it's needed: still at War).
    facts = SiegeFacts(
        bp_available=2,
        has_3plus_military_ideas=False,
        at_war=True,
        area_has_province_with_unrest_or_rebels=False,
    )
    outcome = resolve_siege(facts)
    print(outcome)
    # SiegeOutcome(bp_spent=2, tax_value_sieged=2,
    #              disposition=<ArmyDisposition.KEEP_ARMY_IN_AREA>, note='...')

    # Example: Bot has 5 BP and 3+ Military Ideas, not at war, Area is
    # clean of Unrest/Rebels -> caps at 3 BP spent / 6 Tax Value sieged,
    # Army is removed from the map.
    facts2 = SiegeFacts(
        bp_available=5,
        has_3plus_military_ideas=True,
        at_war=False,
        area_has_province_with_unrest_or_rebels=False,
    )
    outcome2 = resolve_siege(facts2)
    print(outcome2)
    # SiegeOutcome(bp_spent=3, tax_value_sieged=6,
    #              disposition=<ArmyDisposition.REMOVE_ARMY_FROM_MAP>, note='...')

    # Example: Bot has only 1 BP -> spends 1, sieges 1 Tax Value (no 3+
    # Military Ideas); not at war but Province in the Area has Rebels on
    # it -> Army stays.
    facts3 = SiegeFacts(
        bp_available=1,
        has_3plus_military_ideas=False,
        at_war=False,
        area_has_province_with_unrest_or_rebels=True,
    )
    outcome3 = resolve_siege(facts3)
    print(outcome3)
    # SiegeOutcome(bp_spent=1, tax_value_sieged=1,
    #              disposition=<ArmyDisposition.KEEP_ARMY_IN_AREA>, note='...')
