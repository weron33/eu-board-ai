# Main Turn Structure (Struktura gry, rozdział 4)

Source: `files/bots/Instrukcja_EU_PL_TXT.pdf`, section "4. Struktura gry", pages 8-11.
This is the **base rulebook**'s round skeleton — it applies to every player and bot
alike. It is the outer "where are we in the round" context the skill should track;
the bot-specific decision logic (which card does what, who to attack, etc.) lives
one level down, inside Faza 2, and comes from the `bots-*.md` files in the project
root, not from this PDF (the PDF itself says the per-nation bot tables are in a
separate "Zasady gry solo i boty" booklet not present in this repo).

A game is divided into **epoki** (epochs), each made of **4 rundy** (rounds). Each
round has 5 phases, always in this order:

## Faza 1: Dobieranie kart (Draw phase)

A. **Odsłonięcie kart wydarzeń** — reveal event cards (count = players + 1).
B. **Dobieranie kart akcji** — each player/bot draws 3 action cards (mix of
   administrative / diplomatic / military, any combination).
C. **Opłacenie kart akcji** — pay 2 Dukaty per action card kept in hand; unpaid
   cards are discarded (cards already in hand before this step are not re-charged).
D. **Wybór/wymiana kart misji** — players with fewer than 2 mission cards draw
   back up to 2 from the deck.

→ For a bot, this is where its action card gets drawn and paid for when
`entry_mode = start_turn`. If the player already hands over a drawn card
(`entry_mode = resolve_drawn_card`), the skill does not re-walk this phase.

## Faza 2: Akcje (Action phase) — the bot's own turn lives here

Turn order is clockwise from the first-player marker. On its turn, each
player/bot performs **exactly one** basic action (`Akcje Podstawowe`) or plays
**one** card from hand. The phase ends only once everyone has passed.

Mandatory rule: every player/bot must perform the **Wydarzenie** (event) action
exactly once during the round before it is allowed to pass for good. Once the
last undrawn event of the round has been resolved by someone, remaining passes
skip straight through for everyone else.

Legal basic actions a bot's turn can resolve into (costs are in Punkty Władzy,
see `bots-state-description.md` for how BP are tracked):

- **Ogólne**: Wydarzenie (mandatory), Dyplomacja pomiędzy graczami, Opracowanie
  idei, Zmiana religii państwowej, Zmiana ambicji narodowych, Eksploracja.
- **Pomniejsze** (don't cost a turn): Zaciągnięcie/spłata pożyczki, Mianowanie
  doradcy/lidera, Wezwanie do broni, Odtworzenie wojska, Zerwanie więzi.
- **Administracyjne**: Zwiększenie poziomu Stabilności, Nawrócenie obszaru,
  Kolonizacja.
- **Dyplomatyczne**: Wpływ, Zawarcie sojuszu, Spreparowanie roszczeń, Handel.
- **Wojskowe**: Wypowiedzenie wojny, Aktywacja jednostek, Rekrutacja jednostek,
  Stłumienie niepokojów.

This is the menu a drawn card's printed action maps onto. The skill does not
pick from this menu itself — the card + the bot's per-nation target table
(external scenario brochure, not in this repo) determines which action applies;
the skill only needs this list to recognize what a resolved action should cost
and what kind of table result to expect (battle, siege, diplomacy, etc.).

## Faza 3: Pokój i bunty (Peace & rebellion phase)

Runs once everyone has passed in Faza 2. In order:

A. Remove all casus belli / rozejm tokens (truces expire → Prestiż penalty).
B. NK (Independent Kingdom) invasions, if applicable.
C. Sieges / rebel movement resolve.
D. **Rozmowy pokojowe** (peace talks) — only if wars are still open; see the
   full negotiation structure in section 10 of the rulebook (not duplicated
   here; out of scope for this skill unless the bot is a party to a live war
   being settled at round end).
E. Karny Prestiż (succession disputes, occupied-city prestige loss).
F. Bezkrólewie (interregnum), if a KG has no ruler.
G. Niepokoje religijne (religious unrest) added/removed per area.
H. Rzuty kością rebelii.

→ This is the "koniec rundy" bookkeeping the skill walks a human through when
the player says something like "koniec rundy" — see `bots-skill-description.md`
§1 for the player-facing framing ("Koniec rundy" vs "Pokaż stan").

## Faza 4: Dochód i utrzymanie (Income & upkeep phase)

All players/bots resolve this simultaneously: reduce costs (discard advisors,
disband units, return ships to port) if needed, collect income, pay upkeep,
resolve corruption, accumulate Punkty Władzy (split Administracyjna /
Dyplomatyczna / Wojskowa per the rules), and gain Prestiż.

→ Feeds the bot's `bp_available` for the *next* round — not something the
skill recalculates mid-turn.

## Faza 5: Porządkowanie (Cleanup phase)

A. Aktualizacja i odtwarzanie — refresh allied armies, update mobilization
   reserve, repair exhausted units (up to half, min 3, never more than 6).
B. Porządkowanie plansz — remove spent event/status tokens, players with 10+
   tax income lose buntownik units of inactive NKs, etc.
C. Odrzucanie kart z ręki — discard hand down to 5 cards.
D. Procedura zakończenia epoki — only on the last round of an epoch: shuffle a
   new event deck, lose non-matching kamienie milowe, etc. (rare; only
   relevant at scenario/epoch boundaries).

→ After Faza 5 the round is fully closed; this is the point at which the skill
should present each bot's full post-round state (BP available/spent, army,
wars, idee, focus, prestige) per `bots-skill-description.md` §5.
