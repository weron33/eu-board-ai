---
name: eu-rules-lookup
description: Answer Europa Universalis The Price of Power (Cena władzy) board game rules questions fast, citing rule section and page, including solo and bot rules. Rules and board explanations only, never strategy advice.
---

# EU: The Price of Power — rules lookup

Goal: answer a rules question during play in under a minute, with the exact rule section and page, so the table can keep going.

## Scope: rules, never advice

This skill explains rules. It never coaches a player.

Allowed:
- Looking up and quoting rules.
- Explaining the board situation from the context the player gives: what is legal, what each option costs, what a rule makes happen next, and which rules interact.
- Listing every legal option when asked "what can I do?". Give them in rulebook order with their rule effects, with no ranking, no recommendation and no comment on which is better.

Not allowed, even when asked directly or framed as a hypothetical:
- Suggesting a move, a best move, a "good" or "strong" option, or a plan.
- Ranking or comparing options by how good they are, or calling any option a mistake.
- Predicting what opponents or bots will do, except where the bot flowcharts make it a rule (then cite the chart).

When asked for advice, decline in one line and offer the rules side instead, e.g.: "I can't advise on strategy, but here's what the rules say about each option: …" (in Polish: "Nie doradzam w kwestii strategii, ale mogę wyjaśnić, co mówią zasady o każdej z opcji: …").

## Sources

| Book | Path | Language | Pages |
|---|---|---|---|
| Main rules (Instrukcja, "Cena władzy") | `/mnt/project-files/files/general/Instrukcja_EU_PL_TXT.pdf` | Polish | 48 |
| Solo & Bot Rules 1.0 | `/mnt/project-files/files/bots/Europa_Universalis-Solo_and_Bot_Rules-1-0-single_pages.pdf` | English | 16 |

- Printed page numbers equal PDF page numbers in both books.
- The Polish rulebook uses the same pagination as the English one, so when the bot book says "see p. 22 of the main rules" that is page 22 of the Polish PDF too.
- If a path is missing, search for the file name (`find / -name "Instrukcja_EU_PL*" 2>/dev/null`). If the books can't be found, answer from the index below, say the answer is unverified, and ask for the PDF.

## Lookup procedure

1. **Find the page.** Map the question to a section with the tables below (English term → Polish term → page). Use the Polish index (Indeks, p. 47) for anything not listed: `pdftotext -f 47 -l 47 <main.pdf> -`.
2. **Read only those pages.** Use plain `pdftotext` (not `-layout`; plain mode reads the three-column layout in the right order):
   `pdftotext -f 22 -l 23 <main.pdf> -`
   For a keyword search across the whole book, extract once to a scratch file and grep it, e.g. `pdftotext <main.pdf> /tmp/eu_rules.txt; grep -n -i "rozejm" /tmp/eu_rules.txt`. Search with Polish stems (e.g. `rozej`, `sojusz`, `oblęż`), because Polish inflects nouns.
3. **Check for overrides.** Before answering, check:
   - exceptions listed right after the rule (look for "Wyjątki", "Ważne:", "chyba że", "Uwaga");
   - Advanced and optional rules ("Zasady zaawansowane", "Zasady opcjonalne"), which apply only if the table uses them;
   - if a bot is involved, the bot book, which overrides the main rules for bots ("Bots… do not always adhere to the same rules as human players");
   - card text, which beats the rulebook when the question is about a specific card.
4. **Answer.** Use the format below.

## Answer format

Reply in the language the question was asked in (Polish or English). Keep it short; the person is mid-game.

```
**Answer:** <one or two sentences: yes/no/the number/the procedure>

<optional: the deciding phrase quoted from the rule, in Polish, with an English translation if the question was in English>
<optional: **Exceptions / watch out:** only if relevant>

<sub><sup>Sources: [Rulebook §9.1 Wypowiedzenie wojny, p. 22](/mnt/project-files/files/pages/rulebook/p22.pdf) · [Bot rules: Diplomacy Action, p. 11](/mnt/project-files/files/pages/bots/p11.pdf)</sup></sub>
```

- Always end with the Sources line, set small with `<sub><sup>…</sup></sub>` so it renders as tiny text. Plain Markdown has no colour, so don't add colour styling; the small size is what sets it apart.
- One link per cited page: section number and name, then page. Name the book in each link (Rulebook or Bot rules) and separate links with ` · `.
- Quote the deciding phrase, not whole paragraphs.
- If the rules don't settle it, say so plainly, give the most reasonable reading, and mark it as a table ruling rather than a rule.
- Halves round up unless a rule or card says otherwise (§2.2, p. 2). Mention this whenever a halving is involved.

### Single-page PDFs for source links

The file viewer ignores `#page=N`, so each source link points to a one-page PDF of the cited page instead of the whole book.

- Cache folder: `/mnt/project-files/files/pages/rulebook/pN.pdf` for the main rules and `/mnt/project-files/files/pages/bots/pN.pdf` for the bot rules, where N is the page number (printed page = PDF page).
- Every page of both books is already in the cache. Before linking, check that the file exists (`ls <path>`) and reuse it.
- If it's missing, create only that page, then link it:
  `mkdir -p /mnt/project-files/files/pages/rulebook && pdfseparate -f 22 -l 22 /mnt/project-files/files/general/Instrukcja_EU_PL_TXT.pdf /mnt/project-files/files/pages/rulebook/p22.pdf 2>/dev/null`
  (same pattern for the bot book into `pages/bots/`). Never overwrite a file that already exists.
- If the page file can't be made, link the whole book instead and add "(p. N)" to the link text.

## Main rules: table of contents

| § | Polish | English | Page |
|---|---|---|---|
| 1 | Wprowadzenie | Introduction | 1 |
| 2 | Omówienie gry (2.1 Zwycięstwo, 2.2 Uwagi ogólne: zaokrąglanie, limity żetonów) | Overview (victory, rounding, component limits) | 2 |
| — | Symbole i skróty; Pojęcia występujące w grze | Symbols; key concepts | 2–3 |
| — | Ważne terminy | Important terms (adjacency, control, areas…) | 4 |
| — | Plansza do gry; Osobliwe miejsca | Game board; special locations | 5 |
| 3 | Przygotowanie do gry | Game setup | 6 |
| 4 | Struktura gry | Game structure | 8 |
| 4.1 | Faza 1: Dobieranie kart | Draw Cards Phase | 8 |
| 4.2 | Faza 2: Akcje | Action Phase | 8 |
| 4.3 | Faza 3: Pokój i bunty | Peace & Rebels Phase | 9 |
| 4.4 | Faza 4: Dochód i utrzymanie | Income & Upkeep Phase | 10 |
| 4.5 | Faza 5: Porządkowanie | Cleanup Phase | 10 |
| 4.6 | Procedura zakończenia epoki | End of Age procedure | 11 |
| 4.7 | Punktacja końcowa | Final scoring | 11 |
| 5 | Akcje podstawowe | Basic Actions | 12 |
| 5.1 | Akcje ogólne | General Actions | 12 |
| 5.2 | Akcje pomniejsze | Minor Actions | 13 |
| 5.3 | Akcje administracyjne | Administrative Actions | 14 |
| 5.4 | Akcje dyplomatyczne | Diplomatic Actions | 15 |
| 5.5 | Akcje wojskowe | Military Actions | 16 |
| 6 | Karty akcji (6.1 Trzy talie, 6.2 Karty specjalne, Anatomia) | Action Cards | 18 |
| 7 | Zarządzanie królestwem gracza (KG) | Managing your Realm | 19 |
| 7.1 | Punkty Władzy | Monarch Power | 19 |
| 7.2 | Postacie (liderzy i doradcy) | Characters (leaders, advisors) | 19 |
| 7.3 | Stabilność | Stability | 20 |
| 7.4 | Ekonomia | Economy | 20 |
| 7.5 | Miasta | Towns | 21 |
| 7.6 | Prowincje rdzenne | Core Provinces | 21 |
| 8 | Idee | Ideas | 21 |
| 9 | Wojny | Wars | 22 |
| 9.1 | Wypowiedzenie wojny (WW) | Declaring War (DoW) | 22 |
| 9.2 | Limity wojenne; Casus Belli | War limits; Casus Belli | 22 |
| 9.3 | Potencjał mobilizacyjny | Manpower | 23 |
| 9.4 | Dowódcy wojskowi; Jednostki, Armie i Floty | Commanders; Units, Armies, Fleets | 23–24 |
| 9.5 | Ruch | Movement | 25 |
| 9.6 | Struktura bitwy | Battle structure | 26 |
| 9.7 | Bitwy lądowe | Land Battles | 27 |
| 9.8 | Oblężenia i okupacje | Sieges & Occupation | 28 |
| 9.9 | Bitwy morskie | Naval Battles | 28 |
| 10 | Rozmowy pokojowe | Peace Negotiations | 28 |
| 10.1 | Struktura rozmów pokojowych | Peace structure | 28 |
| 10.2 | Zwycięstwo albo porażka | Victory or defeat | 29 |
| 10.3 | Pokój a sojusznicy | Peace and allies | 30 |
| 10.4 | Rozejmy; Warunki pokoju | Truces; Peace terms | 30 |
| 11 | Stosunki dyplomatyczne | Diplomatic Relations | 30 |
| 11.1 | Wpływ | Influence | 30 |
| 11.2 | Mariaże | Royal Marriages | 32 |
| 11.3 | Sojusze | Alliances | 32 |
| 11.4 | Wasale | Vassals | 33 |
| 12 | Handel (12.1 Karty handlu … 12.6 Odległe kontynenty) | Trade (cards, nodes, protection, merchants, trade power, distant continents) | 34–35 |
| 13 | Niezależne królestwa (NK) (13.1–13.5) | Non-Player Realms (NPRs): relations, with vassals, expansionist, war vs NPR, invasions | 35–36 |
| 14 | Buntownicy (14.1 Niepokoje, 14.2 Kości rebelii, 14.3 Jednostki, 14.4 Oblężenie miasta buntowników) | Rebels (unrest, rebel dice, units, rebel town siege) | 37 |
| 15 | Religia i wiara (15.1 Wiary zaraźliwe, 15.2 Religia państwowa, 15.3 Religia obszarów) | Religion (contagious faiths, state religion, area religion) | 38 |
| 16 | Wydarzenia (16.1–16.5) | Events (types, event area, guidelines, unchosen event, secondary effects) | 38–41 |
| 17 | Zwycięstwo i prestiż (17.1 Tor, 17.2 Misje, 17.3 Kamienie milowe, 17.4 Konflikty o władzę) | Victory & Prestige (track, missions, milestones, power struggles) | 42–43 |
| 18 | Święte Cesarstwo Rzymskie (HRE) (18.1–18.9) | HRE (Imperial Authority, influence, lands, defence, internal wars, leaving, religion, NPR emperor, election) | 43–45 |
| 19 | Kuria papieska (19.1 Kardynałowie, 19.2 Zarządca, 19.3 Akcje papieskie) | Papal Curia (cardinals, controller, papal actions) | 45–46 |
| 20 | Gra dwuosobowa (20.1 z botami, 20.2 bez botów) | Two-player game | 46 |
| 21 | Eliminacja KG | Player elimination | 46 |
| — | Indeks | Index | 47 |
| — | Wykaz komponentów | Component list | 48 |

## Frequent lookups (English → Polish → page)

| Topic | Polish search term | Page |
|---|---|---|
| Who you can't declare war on | Ograniczenia wypowiadania wojen | 22 |
| Call to Arms (offensive/defensive, accept/refuse) | Wezwanie do broni (WDB) | 13, 32 |
| Truce | Rozejm | 30 |
| White peace / automatic white peace | Biały pokój / Automatyczny biały pokój | 29–30 |
| Capitulation, humiliation | Kapitulacja, Upokorzenie | 30 |
| Land / naval recruitment limit | Limit rekrutacji (LRL / LRM) | 22–23 |
| Recruiting units, cost | Rekrutacja jednostek, Koszt rekrutacji | 16–17 |
| Mercenaries | Najemnicy | 17, 25 |
| Retreat | Odwrót | 27–28 |
| Assigning hits | Przydzielanie trafień | 27–28 |
| Fighting multiple enemies | Walka z wieloma wrogami | 27 |
| Military access | Dostęp militarny | 25, 44 |
| Naval transport | Transport morski | 16, 26 |
| Loans, interest, bankruptcy | Pożyczki, Odsetki, Bankructwo | 13–14, 21 |
| Corruption | Korupcja | 10 |
| Hand limit, discarding | Limit kart na ręce, Odrzucanie | 11, 18 |
| Max 10 power of each type | Punkty Władzy | 19 |
| Monarch death, interregnum | Śmierć, Bezkrólewie | 20, 41; 9, 20 |
| Disputed succession | Sporna sukcesja | 22, 32 |
| Claims, fabricate claims | Roszczenia, Spreparowanie roszczeń | 15, 22 |
| Colonization, colonial claims | Kolonizacja, Roszczenia kolonialne | 14, 10, 12 |
| Exploration | Eksploracja | 12 |
| Spy network, covert actions, counter-espionage | Sieć szpiegów, Akcje tajne, Kontrwywiad | 15, 19 |
| Reactions, battle actions | Reakcje, Akcje bitewne | 13, 19; 18, 27 |
| Vassalize, integrate, break ties | Wasalizacja, Integracja ziem, Zerwanie więzi | 31, 33; 21; 14 |
| Break alliance, conflicting alliances | Zerwanie sojuszu, Sprzeczne sojusze | 14, 33 |
| Unchosen event | Niewybrane wydarzenie | 40 |
| Pirates | Piraci | 25, 35, 41 |
| Crusade, excommunication | Krucjata, Ekskomunika | 46 |
| Imperial election | Elekcja cesarska | 45 |
| Negative prestige | Prestiż ujemny | 42 |
| Changing state religion | Zmiana religii państwowej | 13 |

## Symbols (font glyphs in the extracted text)

pdftotext renders icons as single letters. Read them as:

`D` Ducats · `d` Monarch Power · `a` Admin · `b` Diplo · `c` Military · `t` Town · `v` Vassal · `A` Alliance · `K` Active Ally · `M` Royal Marriage · `L` Disputed Succession · `I` Influence · `G` Claim · `F` Core Area · `<` Colonist · `C` Cardinal · `z` cube · `0`/`1`/`2`… Prestige · `s` Stability · `m` Manpower · `=` Trade Power · `N` Trade Node · `E` Imperial Authority · `/` outside HRE · `H` Weakness · `,` Interest · `æ` Expansionist NPR token · `^` Revolution · `Q` Protestant/Counter-Reformation · `§` Battlefield · `?` Rebel unit · `R` Rebel Town · `u` Unrest · `B` Bot Power · `›` Diplomatic card (also marks realm names, e.g. ›Francja) · `ç` Military card · `£` Reaction · `€` Battle action · `™` Displayed card · `∞` Covert action.

Polish abbreviations: **KG** = Player Realm (PR) · **NK** = Non-Player Realm (NPR) · **ENK** = Expansionist NPR · **WW** = Declaration of War (DoW) · **WDB** = Call to Arms (CtA) · **CB** = Casus Belli · **LRL / LRM** = land / naval recruitment limit · **HRE** = Holy Roman Empire.

## Solo & Bot rules: contents (English book)

| Topic | Page |
|---|---|
| Solo games, multiplayer with bots, Bot Basics, Bot Setup, Bot Power, Bot Cards | 1 |
| Difficulty level | 2 |
| Sequence of play (bot behaviour in each of the 5 phases) | 2 |
| Choice processes (tie-breaks, picking targets) | 3 |
| Bots & Ideas | 3 |
| Token limitations, rebel dice rolls, bot trade, bots & alliances, covert actions | 4 |
| Bot warfare | 4–5 |
| Substitute bots (replacing a human mid-game), Bot realms | 6 |
| Main Turn Structure (flowchart) | 7 |
| Defend, Siege | 8 |
| Colonize, Event | 9 |
| Military | 10 |
| Diplomacy | 11 |
| Naval, Papal Curia | 12 |
| Explore, Spy | 13 |
| Unrest, Convert, Focus, Idea | 14 |
| Bot Peace Resolution | 15 |
| Land Battle Resolution, Naval Battle Resolution | 16 |

Bot-specific facts worth remembering: bots pay with Bot Power (`B`), not split by type; bots always have at least 3 Manpower; bot vassals are replaced by towns at setup; footnotes on the action charts (pages 7–16) carry many of the real conditions, so always read the footnotes of the chart you cite.

## Quick reference: round structure (§4, p. 8)

4 rounds per Age, 5 phases per round:

1. **Draw cards:** A reveal events · B draw action cards · C pay for action cards · D choose/swap missions
2. **Actions:** players alternate, 1 action per turn (minor actions don't count); phase ends when everyone has passed
3. **Peace & rebels:** A remove CB and truce tokens · B NPR invasions · C rebel sieges/moves · D peace negotiations · E penalty prestige · F interregnum · G religious unrest · H add/remove unrest · I rebel dice
4. **Income & upkeep:** A cost reduction · B collect income, pay costs · C corruption · D gain Monarch Power · E gain prestige
5. **Cleanup:** A refresh and restore · B tidy boards · C discard from hand

For any detail beyond this list, read p. 8–11 rather than relying on the summary.
