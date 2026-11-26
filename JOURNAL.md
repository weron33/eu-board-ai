# Journal

## 2026-11-24 — Resolved military_action.py's footnotes 1-5 (last open question in the skill)

The user transcribed the footnote text directly from the physical page and
clarified the key structural fact that made this hard to parse: p.11's
bottom margin holds TWO separate boxed footnote lists side by side, not
one. The LEFT box (items 1-5, generic) is `military_action.py`'s own
footnote text (p.10 prints the markers but not the text — it lives here
instead); the RIGHT box (items "2" and "3" only) is `diplomacy_action.py`'s
own, smaller, separate box that happens to reuse the same two numerals.
Re-rendered both p.10 and p.11 at 400 DPI to confirm the exact attachment
point of each of the 5 markers on p.10 before writing anything down:

  1. "See DoW restrictions on page 22 of the main rules to determine target
     eligibility." → `npr_target_eligible` ("Has <4 army units in NPR
     target's Areas, and target is eligible?¹").
  2. "Realm's strength: NPR = Tax Income; PR = number of Deployed Units +
     Available BP." → every strength comparison/selection on the page
     (`target_strength_at_least_2x_bot`, `WarConductState.target_strength`,
     "Select Enemy Realm with greatest strength²").
  3. "Bot must remove one fewer army unit if it has a Royal Marriage on
     target Realm." → "For each such Ally: remove 2 army units from NPR's
     Areas...³" in the DoW box. **This one was a real behavior gap, not
     just missing documentation** — the original port always removed 2
     units unconditionally, never modeling the Royal-Marriage discount.
  4. "Number of Units recruited per BP spent is determined by the chosen
     Difficulty Level." → already correctly inferred during the initial
     port, now confirmed verbatim.
  5. "Adjust Unit availability in Army based on MAC (see p.5)." → every
     "Check for MAC⁵" box and "Hostile Units or Area <=2 spaces away (incl.
     Naval Bridge⁵)?".

Code changes in `military_action.py` (both copies): added `DeclareWarState.
has_royal_marriage_on_target: Optional[bool]`, and `describe_declare_war_
step`'s `RESOLVE_ALLIES_CTAS_AND_REMOVE_UNITS` text now removes 1 army unit
per qualifying Ally instead of a hardcoded 2 when that fact is True (raises
if left unanswered, matching this project's established pattern for
required-before-describing facts). Module docstring rewritten with the full
confirmed footnote list; field/text comments for footnotes 1, 2, and 5
added at each of their attachment points. `diplomacy_action.py`'s own
docstring corrected too — it had mischaracterized its 2-item box as "items
2 and 3 of the same 5-item glossary"; now documents them as two genuinely
separate boxes that happen to share numerals. Self-test passes under
`python3 -I` (all four affected files, both copies each).

`SKILL.md`'s "Known open questions" section (both copies) now reads "none
currently" — this closes the last remaining item from the entire
2026-11-23 porting pass. Every ambiguity flagged across all 13 ported
modules has been confirmed against the physical page, the main rulebook, or
the user directly.

## 2026-11-24 — Fixed spy_action.py's "military dice" misidentification

The 2026-11-23 port of `spy_action.py` (p.13 bottom half) couldn't read two
icon-font glyphs as text ("Opponent has 3+ [icon]?" and "Add 2 [icon] to
Opponent's [icon]") and merged both into one guessed `opponent_military_
dice: int` fact, reasoning that the hex's and the box's quantity-icon must
be the same resource. Re-checked both icons at 400 DPI against the main
rulebook's own icon legend (`files/general/Instrukcja_EU_PL_TXT.pdf`, p.2)
before touching code: the merge itself was fine (the hex's icon and the
box's "Add 2" icon are the same glyph, pixel-for-pixel), but the resource
identity was wrong — it's a crossed torch-and-pitchfork, which is Niepokój
(Unrest), not military dice. The box's SEPARATE "Opponent's [icon]" (a
disc/token shape) is also now identified, pixel-for-pixel: Miasto (Town) --
the Unrest sits on the Opponent's Town, it isn't a second count.

This reading fits the game far better than the original guess: high Unrest
forcing a mandatory Rebel Dice roll is exactly how Unrest already works
elsewhere, whereas "3+ military dice forces a Rebel Dice roll" never made
mechanical sense. `opponent_military_dice` renamed to `opponent_town_
unrest` throughout both copies (field, note strings, `SpyStep.COVERT_
ACTION_ADD_MILITARY_DICE` -> `COVERT_ACTION_ADD_UNREST`, module docstring,
`__main__` examples). `SKILL.md` (both copies) open-questions bullet for
this file removed entirely — `spy_action.py` has no remaining open
questions. Self-test passes under `python3 -I` (both copies).

With this, the only open item left across the whole skill is
`military_action.py`'s missing footnote *text* (1-5 are printed on p.10 but
their definitions are on a glossary page outside this PDF excerpt) -- not
something crop-tracing or the main rulebook can resolve, since the
footnotes themselves are simply absent from both source PDFs.

## 2026-11-24 — Resolved both of papal_curia_action.py's open questions via the main rulebook

`papal_curia_action.py` (p.12) had two flagged uncertainties the original
port couldn't resolve from the bot-rules page alone. Both closed by
searching the main rulebook (`files/general/Instrukcja_EU_PL_TXT.pdf`),
section 19.1 "Kardynałowie":

- "Uncontested Papal Controller" vs. plain "Papal Controller": the text
  defines them precisely. A Realm with strictly MORE Cardinals (min. 2)
  than every other Realm is the uncontested one ("zaufany zarządca
  papieski") and gets every Papal bonus including Prestige. If 2+ Realms
  TIE for the most Cardinals, the tiebreak winner (leftmost Cardinal on the
  Curia track) is the plain Papal Controller ("zarządca papieski") and gets
  every bonus EXCEPT Prestige, "ponieważ przysługuje ona wyłącznie
  zaufanemu zarządcy" ("since that one belongs exclusively to the trusted
  administrator"). `is_uncontested_papal_controller` and
  `is_papal_controller` stay as two separate caller-supplied bools (the
  diagram only needs which bucket applies, not raw Cardinal counts), but
  their field comments and the module docstring now quote this confirmed
  definition instead of flagging it as unresolved.
- The "must discard 4 [icon] from Catholic Areas" icon, previously guessed
  as "possibly a trade/resource cube type": the same rulebook section's
  Excommunicate-the-ruler rule text matches verbatim — "musi odrzucić swoje
  4 I z obszarów katolickich" ("must discard their 4 Influence from
  Catholic areas"). It's Wpływ (Influence, legend letter "I"), not a cube.
  Both `PapalCuriaDecision.note` strings (in `_decide`/entry and
  `_uncontested_controller_chain`) updated from "[cube icon, exact token
  type unconfirmed]" to "Influence".

`SKILL.md` (both copies) open-questions bullet for this file removed —
`papal_curia_action.py` has no remaining open questions except the
already-acceptable `capacity` parameter (Curia track slot count isn't
printed on this page, so it's taken as an argument rather than hard-coded;
not treated as "open" since there's nothing to guess). Self-test passes
under `python3 -I` (both copies).

## 2026-11-24 — Resolved idea_action.py's Focus-area-to-IdeaType ambiguity (user ruling)

`idea_action.py`'s entry hexagon YES branch (Bot already has a token in a
non-Economic Focus area) skips the die roll, but page 14 never states which
of Expansion/Political/Warfare implies which of Administrative/Diplomatic/
Military. Searched both rulebooks in `files/` for an explicit mapping
before asking the user: found a decoy in the bot rules ("the four Focus
areas correspond with the four types of Milestones in the game") which is a
*different* correspondence (Milestones, not Idea types) and doesn't answer
the question. No explicit area-to-IdeaType mapping exists in either
document.

User ruling: resolve via a fixed priority — Diplomatic, then Military, then
Administrative — regardless of which specific non-Economic area holds the
token. Since the entry fact (`has_token_in_non_economic_focus_area`) is a
single aggregate bool, not per-area, this means in practice: always
Diplomatic. `IdeaActionState.set_focus_type_from_token` (both copies) no
longer takes a caller-supplied `IdeaFocusType` argument; it always assigns
`IdeaFocusType.DIPLOMATIC`. If "Any available Ideas matching this Focus
type?" then comes back NO, the diagram's own drawn NO arrow still re-rolls
the die as normal (unchanged, diagram-confirmed) — the priority list only
decides the initial YES-branch pick, it does not cascade through the
re-roll loop. `SKILL.md` (both copies) open-questions bullet removed —
`idea_action.py` has no remaining open questions. Self-test passes under
`python3 -I` (both copies).

## 2026-11-24 — Fixed diplomacy_action.py's Alliance hex "B" false negative

The 2026-11-23 port flagged Alliance hex "B" (`alliance_b_outcome`, p.11) as
having no drawn NO arrow anywhere on the page after an "exhaustive" check of
its bounding box, and returned `AllianceOutcome.UNRESOLVED_NO_BRANCH` rather
than guess. The user named the real destination directly: "Any free space
in target's Areas?" (the same hex `relations_placement_step` already
models). Re-cropped p.11 at 400 DPI to verify before touching code — the
first check's "exhaustive" sweep had landed exactly on a gap in the dash
pattern at the hex's own top edge, making it look unconnected; a tighter
re-crop of that precise point showed the dash resumes cleanly on the other
side. It runs parallel to, and close alongside, Alliance hex "A"'s own
dashed NO line for a long stretch (the two look like one at low zoom,
matching this page's established pattern of near-parallel crossing lines),
which is what caused the original miss.

Fix: `AllianceOutcome.UNRESOLVED_NO_BRANCH` renamed to `REJOIN_RELATIONS_
PLACEMENT`; `alliance_b_outcome`'s NO now returns that instead, matching the
existing `TargetFlagCheckStep.REJOIN_RELATIONS_PLACEMENT` naming already
used elsewhere in this module for the identical loop-back pattern. Caller
should re-enter `relations_placement_step` on this result. Module docstring
and `SKILL.md` (both copies) updated; the open-questions entry for this
file is gone — `diplomacy_action.py` has no remaining open questions.
Self-test passes under `python3 -I` (both copies).

## 2026-11-24 — Identified military_action.py's two remaining unnamed icons

`MilitaryEntryFacts`'s two entry-hex icons (top-left cluster, p.10) were
modeled as opaque booleans named after their literal appearance, since the
bot-rules PDF alone never names them. Cross-referenced against the main
rulebook's own icon key (`files/general/Instrukcja_EU_PL_TXT.pdf`, p.2
"Symbole i skróty", rendered at 300 DPI to compare icon shapes):

- Crown-with-flame token = **Sporna Sukcesja** (Disputed/Contested
  Succession, flip side of the Royal Marriage token) — confirmed directly
  by the user. Field renamed `adjacent_area_has_active_claim_token` ->
  `adjacent_area_has_disputed_succession_token`.
- Crosier/staff-like token: first guessed as "G Roszczenie" (Claim) by
  matching the *order* of names in the main rulebook's text extraction —
  wrong, because that ordering is an artifact of each PDF's own custom
  icon font and doesn't carry across different PDF files. The user caught
  this ("Nie, to pole bitwy") and a pixel-for-pixel crop comparison against
  p.2 confirmed it: the icon is a sword planted in a jagged/torn-map
  shape, which is **Pole Bitwy** (Battlefield), not a crosier at all.
  Field renamed `adjacent_area_has_staff_token` ->
  `adjacent_area_has_battlefield_token`; `EntryStep.PLACE_TARGET_MARKER_
  ADJACENT_CLAIM` renamed to `..._ADJACENT_SUCCESSION` to match (it was
  always the succession-token branch, never a claim-token one — the old
  name was a leftover from the same mis-guess).

Per the user: Battlefield tokens only score Prestige under the optional
"Konflikty o władzę" (Power Struggle) rule from section 17.4, which they
don't personally play with, but asked to keep modeled anyway. It only
matters at the Bot's highest difficulty level — below that, the skill
should assume `False` for `adjacent_area_has_battlefield_token` rather than
asking the player, since the token may not even be in play. Documented in
the module docstring, the field's own comment, and `SKILL.md` (both
copies). Self-test passes under `python3 -I` (both copies).

## 2026-11-24 — Restructured military_action.py's Papal Crusade check (confirmed by user + re-traced PDF)

The 2026-11-23 port of `military_action.py` guessed the Papal Crusade check
("Is Papal Controller, can Call Crusade, and target is Muslim?") was part of
War Conduct (section 4), triggered right after "Can Siege in current Area?"
= NO. The user flagged this as wrong and, after re-cropping p.10 at 400 DPI
(images saved under a throwaway `.tmp_crop/`, not committed) to trace the
actual ink, this is confirmed: "Can Siege in current Area?" NO goes
directly to "Hostile Units or Area <= 2 spaces away?", bypassing the
Crusade hex entirely. The Crusade hex's one real input is a long dashed
line running the entire left margin of the page, down from "Has Casus
Belli?" NO — i.e. it belongs to `next_target_eligibility_step` (section 2),
not War Conduct.

Also corrected mid-conversation (first misread, then fixed after the user's
correction): the "[marker]" icon in "Place Crusade token and [marker] on
target's Area" *is* the Casus Belli marker, not a generic target marker.
YES on the Crusade check places a Crusade token + CB marker, scores 1
Prestige, recruits 2 Units, and its one outgoing arrow goes directly into
"Declare War" — resolving the previously-flagged "unidentified source"
mystery arrow from the first porting pass. NO places a plain CB marker on
the target and joins the already-modeled `WarConductStep.PLACE_TARGET_
MARKER_AND_MOVE_ARMY` tail (no Declare War, no Military Target Chart retry
— this target is given up on for this Action).

Code changes in `military_action.py` (both copies):
- `TargetDecisionStep` gained `ASK_IS_PAPAL_CRUSADE_OPPORTUNITY`,
  `PROCEED_TO_DECLARE_WAR_VIA_CRUSADE`, `END_TURN_PLACE_CB_AND_MOVE_ARMY`;
  `next_target_eligibility_step` now branches on these when `has_casus_
  belli` is False instead of going straight to `Handoff.ROLL_MILITARY_
  TARGET_CHART`. Added `describe_target_decision_step` (section 2 had no
  describe helper before).
- `WarConductStep`/`WarConductState`/`next_war_conduct_step` had
  `ASK_IS_PAPAL_CRUSADE_OPPORTUNITY`/`PLACE_CRUSADE_AND_SCORE`/
  `is_papal_crusade_opportunity` removed entirely — that hex was never
  reachable from this section.
- Module docstring's "Open ambiguities" rewritten: removed the now-resolved
  Papal Crusade trigger question and the "unidentified arrow into Declare
  War" question (same resolution answers both), added a "Papal Crusade"
  section documenting the confirmed trace.
- `SKILL.md` (both copies) open-questions bullet updated to match.

Self-test passes under `python3 -I` (both copies).

## 2026-11-24 — Fixed defend_action.py's "missing NO arrow" (confirmed by user)

The 2026-11-23 port of `defend_action.py` flagged "Invaders in any Area
where Bot's MAC ≥ Invading force?" as having no drawn NO arrow on p.8, and
guessed it fell back to `PLACE_ARMY_SMALLEST_INVADING_FORCE` (same as its
sibling hex). The user checked the physical page: the NO arrow exists and
feeds "Can placing a Ship sufficiently increase MAC in Area with Invaders?"
— the same hex `_ship_naval_chain` already implements for the entry hex's
own NO. `_army_on_map_chain` in `defend_action.py` (both copies) now calls
`_ship_naval_chain(f)` on that NO instead of the guessed fallback; module
docstring point 4 and `SKILL.md`'s open-questions table (both copies)
updated to match. Self-test still passes under `python3 -I`.

The user also confirmed the "Has 2+ BP left and more [icon]?" icon (point
5): it is "Potencjał mobilizacyjny" — matches the existing recruitment-
reserve-units reading, so no code change needed there, just the docstring's
"best-effort" hedge removed. `defend_action.py` now has no open questions;
both `SKILL.md` copies' open-questions table had its bullet for this file
removed entirely.

## 2026-11-23 — Ported every Bot Action diagram to Python

All 13 remaining Bot Action flowcharts from `files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf`
were ported to Python, one agent per diagram, matching the style already
established by `main_turn_structure.py` (p.7) and `explore_action.py` (p.13):
frozen-dataclass facts in, `Enum` step out, resumable state for anything
needing a dice roll or a table-reported result.

New files (`skills/eu-bot-turn/scripts/`, mirrored verbatim into
`.claude/skills/eu-bot-turn/scripts/`): `defend_action.py`, `siege_action.py`,
`colonize_action.py`, `event_action.py`, `military_action.py`,
`diplomacy_action.py`, `naval_action.py`, `papal_curia_action.py`,
`spy_action.py`, `unrest_action.py`, `convert_action.py`, `focus_action.py`,
`idea_action.py`. Every one runs cleanly under `python3 -I` (each module's
`__main__` self-test).

`SKILL.md` (both copies) now has a table mapping every Bot Action to its
module, entry point, and where it hands off to (e.g. Papal Curia → Military
enters straight into the Declare War step, not from the top; Explore ↔
Colonize hand off to each other).

### Not ported (out of scope — not "Bot Actions")

Land Battle Resolution, Naval Battle Resolution (p.16), and Bot Peace
Resolution (p.15). Every `GO_TO_LAND_BATTLE`/`GO_TO_NAVAL_BATTLE` in the new
modules is a real terminal step, but until these get their own module the
skill still asks the player to play the battle out at the table and report
the result.

### Known open questions — flagged by the porting agents, not guessed at

- **defend_action.py** — "Invaders in any Area where Bot's MAC ≥ Invading
  force?" has no drawn NO arrow on p.8; routed the same as the sibling hex's
  NO (`PLACE_ARMY_SMALLEST_INVADING_FORCE`). "Has 2+ BP left and more
  [icon]?" assumes recruitment-reserve units, not glyph-confirmed.
- **military_action.py** — the Papal Crusade check's upstream trigger was
  resolved as "Can Siege? NO" by layout position, not a confirmed arrow; one
  vertical arrow into "Declare War" has an unidentified source box; two icons
  are named only by literal appearance (`adjacent_area_has_active_claim_token`,
  `adjacent_area_has_staff_token`); footnote markers 1-5 are printed but their
  text isn't on this page (likely a shared glossary page outside this PDF
  excerpt).
- **diplomacy_action.py** — Alliance hex "B" has no drawn NO arrow on p.11;
  `alliance_b_outcome` returns `AllianceOutcome.UNRESOLVED_NO_BRANCH` instead
  of guessing.
- **idea_action.py** — when the entry check is YES (token already in a
  non-Economic Focus area), the diagram never states which Idea Focus type
  that implies; `IdeaActionState.set_focus_type_from_token` requires the
  caller to supply it rather than inventing a mapping.
- **papal_curia_action.py** — "uncontested Papal Controller" vs. plain "is
  Papal Controller" are never distinguished in prose; modeled as two
  independent bools. One icon ("discard 4 [icon] from Catholic Areas") is
  carried as free text only.
- **spy_action.py** — the "military dice" icon in the question hex and the
  icon in "Opponent's [X]" are visually distinct glyphs, merged into one
  `opponent_military_dice` fact on the task's framing rather than independent
  textual confirmation.

If any of these becomes load-bearing during a real turn, ask the player the
narrow question rather than trusting the guess.
