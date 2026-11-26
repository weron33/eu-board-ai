---
name: eu-bot-turn
description: Run a bot-controlled nation's turn in the board game "Europa Universalis: Cena władzy" (Price of Power) while the human plays it at a physical table. Use this whenever the user reports table events for a bot in plain language — e.g. "tura Francji", "karta 05", "tak, w zasięgu", "bot przegrał, dwie straty", "koniec rundy", "pokaż stan", "dodaj bota", or shows a photo of a drawn action card. Also use when the user asks to track or resume a bot's digital state (BP, army, under_attack, pending_step) across a session, even mid-battle. Trigger on any mention of running, resolving, or continuing a bot's turn in this specific game — don't wait for the user to name the skill explicitly.
---

# Running an EU: Cena władzy bot turn

A player shows a card or reports a table result. This skill decides what the
bot does, tells the player what to physically do on the board, and asks a
question only when the answer changes the next step. The player never needs
to know the bot's internal scheme or speak in a special format — "karta 05",
"tak, w zasięgu", "bot wygrał, dwie straty" is enough.

**Division of labor**: the physical board remains the source of truth for
*where* things are. This skill remembers what the bot does and where it is in
its own turn/round. The rulebook decides what is legal. Never invent a move
the agent thinks is "better" — always carry out the scheme for the bot's
nation, the drawn card, and the current situation, as sourced from the files
below.

## Required reading before acting

This skill is self-contained: the bot logic lives in this folder —
`scripts/main_turn_structure.py` (which action the turn resolves into, and
the card-resolution cascade) and `scripts/schema.py` (the `turn` state
shape and `describe_action`), plus the guidance below for everything those
two modules don't cover (conversational contract, what to ask vs. decide,
full state schema). `references/main-turn-structure.md` in this skill folder
condenses the base rulebook's round structure (section 4, pages 8-11 of
`files/bots/Instrukcja_EU_PL_TXT.pdf`); read it when you need the outer
round/phase context (see below).

Per-nation target tables, the card catalog (which `card_id` means what, and
its cost), and exact combat/siege resolution tables are **external reference
data** this skill does not bundle — they come from the scenario brochure and
card catalog the user has separately (physical booklet, photos, or another
file). If a step needs one of these and it isn't available, say so and ask for
the specific fact needed, not for the whole table.

## The outer skeleton: where are we in the round?

A round always runs **Faza 1 → 2 → 3 → 4 → 5** (full detail in
`references/main-turn-structure.md`). Map what the player says to a phase so
you know what bookkeeping is implied and what isn't:

| Player says / shows | Phase | What the skill does |
|---|---|---|
| "Nowa gra" / "Dodaj bota" | Faza 1 (setup) | Load scenario, nation, difficulty; seed state from the starting setup. |
| "Tura Francji" (no card yet) | Faza 1 → 2, `entry_mode: start_turn` | Run the bot's main turn scheme from stored state (`under_attack`, BP, siege options, etc.) before asking for a card. |
| Shows/names a drawn card | Faza 2, `entry_mode: resolve_drawn_card` | Jump straight to resolving that card — do not re-run the start-of-turn checks that already happened. |
| "Tak" / "4" / "bot przegrał, 3 straty" | Faza 2 (mid-action) | Treat as the answer to the stored `pending_step`; resume exactly where the action paused. |
| Correction ("od teraz bot jest atakowany") | any | Update the named fact or correct a prior resolution. This does **not** start a new turn. [files](../../files)|
| "Koniec rundy" | Faza 3 → 4 → 5 | Walk through peace/rebellion bookkeeping, income/upkeep, and cleanup per `references/main-turn-structure.md`, *then* show the resulting state. Finishing one bot's action never implies the round is over. |
| "Pokaż stan" | — | Just display the stored state; no phase advances. |

If an action is still pending (e.g. awaiting a battle result) and the player
shows a new card, do not silently drop the open one — say which bot/turn is
still waiting and ask whether the new card belongs to a different bot. With
multiple bots, every pending answer must be tied to a specific `turn_id` and
nation.

## Resolving a card (inside Faza 2)

1. **Identify the card and read its rule from the catalog.** A photo/number
   identifies the card; it does not substitute for reading a rule you can't
   see. (Example from the source doc: card 05 costs 3 BP, normally triggers
   diplomacy, but triggers a military action during wartime.)
2. **Pay the cost once.** Record how many BP were actually paid
   (`card_cost_paid`). If the bot has fewer BP than the cost, it pays what it
   has and still performs the action. Resuming after a question never
   re-charges the cost.
3. **Walk the scheme as far as the data allows.** Do the math yourself, check
   owned idee, war status, army size, and what already happened this turn. If
   the first action had no effect, follow the scheme's own continuation — do
   not freelance by drawing another card.
4. **Issue a table instruction or ask a question — these are different
   things.** "Put a marker on the capital of the target" is an instruction; no
   need to ask "what's the capital's name?" if the name isn't needed later.
   "Did this move trigger a battle?" is a question, because the answer picks
   the next step.
5. **Only close out after the consequence is resolved.** After instructing
   "play out the battle", do not record a win/loss or end the turn — wait for
   the result first.

### When to ask vs. when to decide

The bot never evaluates the whole board to "pick the best move" — the turn
scheme and the card already determine *what kind* of decision is needed; only
then does the bot check specific facts. Ask for the narrowest fact that
changes the next step, phrased so the player doesn't need the rulebook to
answer it:

- Don't ask "where are all enemy armies and how far away are they?" — ask "can
  the bot's army legally reach hostile units or a hostile area within 2 steps,
  including any naval bridge?"
- Don't ask "which region, and what were all the dice rolls?" — if the battle
  is played out at the table, ask "what's the result from the bot's side, and
  its losses?" Don't ask twice if the player already said it.
- Don't ask "is the bot under attack?" at the start of every turn — read
  stored `under_attack`; only ask if it's unknown, or a reported change might
  have invalidated it. Never reset it to `false` after a single won battle —
  another city may still be occupied.
- Instead of jargon like "podaj MAC", ask "how many bot units can fight in
  this area after the local limit applies?" or, if a yes/no suffices, "does
  the local limit allow at least 4 units?"

Which specific fact matters depends on the kind of decision — defend vs.
attack-target vs. diplomacy vs. siege/peace vs. naval/colonization vs. internal
action all need different, narrow inputs. Work it out from the card's action
type and the current situation; don't scan the whole board to guess at a
"best" move.

## State to persist before waiting for an answer

Keep a durable record outside the chat history, grouped into `game`, `bot`,
`board_status`, and `turn`. At minimum, before any question that pauses an
action, persist:

```yaml
bot_id: france
turn_id: france-r2-t3
card_id: "05"
action: military
card_cost_paid: 3
pending_step:
  id: france-r2-t3-battle-1
  expects: land_battle_result
  required: [outcome, bot_losses]
first_battle_win_rewarded: false
```

Two invariants matter most:

- **`pending_step` is resolved exactly once.** Applying the same answer twice
  must not remove units or award BP a second time.
- **"This turn" flags reset at the next turn, not at a sub-step transition.**
  If *Military* flows into a battle, it's still the same turn — this affects
  things like first-battle-win bonus and whether a ship was already placed
  this turn.

`card_cost_paid` starts at `null` (not `0`, since `0` can be a legitimate paid
cost) and is set once, at step 2 of card resolution above.

`scripts/schema.py` holds a `TurnState` dataclass matching this `turn` group,
plus `describe_action(turn)`, which renders what action was chosen as a plain
string (e.g. `"france chose action: military via card 05 (paid 3 BP) — target:
england. ... Waiting for: outcome, bot_losses."`). Use it to state the current
action mechanically instead of composing that summary by hand each time —
run it with the turn dict loaded from the persisted state.

## Deciding the action: run the code, don't re-derive the flowchart

`scripts/main_turn_structure.py` is a direct port of the "Main Turn Structure"
flowchart (Solo & Bot Rules p.7) to Python — `decide_main_turn_action(facts)`
returns which basic action (`event`, `pass`, `defend`, `siege`, `colonize`,
`draw_card`, `spend_1_score_1`) the bot takes this turn, and `next_card_step`
walks the War/first/second-action cascade for a drawn card one resumable step
at a time. It also bundles the "BOT CARD ACTIONS" table printed on the same
page as `BOT_CARD_ACTIONS` (card ID → first/second/war action + BP cost) —
**look up a card's action there instead of asking the player what the card
does.** Only ask the player for a card's action/cost if its `card_id` isn't in
this table (e.g. a later-age card set not yet transcribed).

Always run this module to decide the outer action and to walk a drawn card's
action cascade — do not re-derive the branch order from memory of the
diagram. Build its `MainTurnFacts`/
`CardResolutionState` inputs from the persisted `bot`/`board_status`/`game`
state (asking the player only for whichever single fact is missing), call the
function, and report its result. If the physical table's outcome ever seems to
require a different action than the code returns, that means a fact fed into
it was wrong or stale — fix the input, don't override the code's decision.

When the chosen action is `explore` (Main Turn Structure doesn't resolve this
itself — it's reached via a bot card's 1st/2nd/War Action being `Explore`, or
via NAVAL/COLONIZE), use `scripts/actions/explore.py` the same way:
`decide_explore_entry(facts)` walks the EXPLORE flowchart (p.13) down to its
first action or hand-off — rolling the trade die, placing a Ship (then call
`naval_battle_outcome`), researching "Quest for the New World" for free,
handing off to COLONIZE, or scoring the colonist/marker consolation. If it
returns `ROLL_TRADE_DIE`, have the player roll and feed the result into
`next_die_roll_step` (resumable — it may ask to pay a pirate toll and re-roll
before concluding). This diagram is denser and reuses nodes more than p.7's;
its module docstring explains the two points most likely to be misread.

## Every other Bot Action has its own module too

Every action name that can appear in `BOT_CARD_ACTIONS` (main_turn_structure.py)
or as a `Go to: X` box in another module now has a matching `scripts/actions/*.py` file,
ported from its own page of the Solo & Bot Rules PDF the same way as p.7 and
p.13 above — same conventions (frozen-dataclass facts in, `Enum` step out,
resumable state for anything needing a dice roll or table-reported result),
same rule: **run the code, don't re-derive the diagram from memory.**

| Action (card value) | Module | Entry point(s) | Hands off to |
|---|---|---|---|
| Defend (under attack) | `actions/defend.py` | `decide_defend_action` | `GO_TO_SIEGE` → actions/siege.py; `GO_TO_SPY` → actions/spy.py; `GO_TO_LAND_BATTLE`/`GO_TO_NAVAL_BATTLE` → p.16, not yet ported (see below); `RECRUIT_UNITS` pauses for the player to actually recruit, then re-derive facts and call again |
| Siege (from Defend/Military/Main Turn Structure) | `actions/siege.py` | `resolve_siege` | terminal (army stays or is removed from map) |
| Military | `actions/military.py` | `decide_military_entry`, then `next_target_eligibility_step` / `next_declare_war_step` / `next_war_conduct_step` as needed | `Handoff.ROLL_MILITARY_TARGET_CHART` → external per-nation chart (not bundled, ask the player to roll against the physical chart); `GO_TO_SIEGE`/`GO_TO_LAND_BATTLE`/`GO_TO_NAVAL_BATTLE` as above |
| Diplomacy | `actions/diplomacy.py` | `decide_entry_ladder`, then the matching sub-chain (`annex_check`/`alliance_a_outcome`/`royal_marriage_*`/`relations_placement_step`) | `RollDiplomaticTargetStep` → external Diplomatic Target Chart (same treatment as the Military one) |
| Naval | `actions/naval.py` | `decide_naval_action` | `GO_TO_EXPLORE` → actions/explore.py; `GO_TO_NAVAL_BATTLE` → p.16, not yet ported |
| Papal Curia | `actions/papal_curia.py` | `decide_papal_curia_action` | `GO_TO_MILITARY_CRUSADE` → actions/military.py, but **enters past target selection**, straight into the Declare War sub-chain (`next_declare_war_step`) — do not re-run `decide_military_entry` for this hand-off |
| Explore | `actions/explore.py` | `decide_explore_entry` | `GO_TO_COLONIZE` → actions/colonize.py; naval battle → p.16, not yet ported |
| Colonize | `actions/colonize.py` | `decide_colonize` | `GO_TO_EXPLORE` → actions/explore.py (mutual hand-off with Explore — each is the other's dead-end branch) |
| Spy | `actions/spy.py` | `decide_spy_action` | `GO_TO_MILITARY` → actions/military.py (normal entry, via `decide_military_entry`) |
| Unrest | `actions/unrest.py` | `decide_unrest_action` | terminal, or falls through to the card's own second Action |
| Convert | `actions/convert.py` | `decide_convert` | terminal, or falls through to the card's own second Action |
| Focus (card's 2nd Action) | `actions/focus.py` | `active_focus_type`, `decide_focus_action` | terminal |
| Idea (card 24) | `actions/idea.py` | `next_idea_step` | terminal |
| Event (card 01) | `actions/event.py` | `decide_event_entry`, `decide_event_pick`, `decide_event_end` | terminal; `GENERAL_EVENT_RULES`/`SECONDARY_EFFECTS` are reference-data lookups, not control flow — read the matching entry instead of asking the player what an effect means |

**Land Battle Resolution and Naval Battle Resolution (p.16) and Bot Peace
Resolution (p.15) are not ported yet** — every `GO_TO_LAND_BATTLE` /
`GO_TO_NAVAL_BATTLE` above is a real terminal step in its module, but until
those pages get their own module, ask the player to play the battle out at
the table and report the result (outcome, losses) the same way a pending
battle is already handled elsewhere in this skill.

### Known open questions — ask the player, don't guess

None currently. Every ambiguity flagged during the initial port (missing
arrows, undefined facts, unidentified icons, missing footnote text) has
since been confirmed against either the physical page, the main rulebook's
own icon legend/rules text, or the user directly — see `JOURNAL.md` for the
full resolution history. If a *new* diagram gets ported later and turns up
a genuine ambiguity, list it here the same way: flagged, not guessed at,
with the code returning an explicit "unresolved" marker or opaque fact so
nothing is silently assumed.

## What the player sees

Keep responses short: **decision → table instruction → question, if any.**
One sentence of rationale is enough; expand rules detail only on request.

Example, mid-battle:

> **Skill:** France — play out the land battle at the table. What's the
> result for the bot, and its losses?
> **Player:** Won, two losses.
> **Skill:** France won. Ready units: **6 → 4**. First win this turn: **+1
> BP**, BP available: **4 → 5**. Turn complete.

After a **turn**: show the move made and the changed numbers. After a
**round** (Faza 5 complete): show each bot's full post-round state — BP
available/spent, army and reserve, wars, idee, focus, prestige, and any other
tracked fields. Full state is also available on request ("pokaż stan") without
waiting for round end.

## Self-check

The scenario that proves this is working: interrupt the conversation while a
battle result is pending, resume later, and send only "wygrana, dwie straty".
If the turn completes correctly without re-asking for the card, nation,
region, or BP already paid, the skill is behaving as designed.
