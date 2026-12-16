# EU Board AI

Claude Code skills that act as a table companion for the board game
**Europa Universalis: The Price of Power** ("Cena władzy"), played physically.
They don't play the game for you — they run the bot-controlled nations and
answer rules questions, so a human can play solo or with fewer people than
the box needs.

## What's here

- **`skills/eu-bot-turn`** — runs a bot-controlled nation's turn. The player
  reports table events in plain language ("tura Francji", "karta 05", "bot
  przegrał, dwie straty"); the skill decides what the bot does per the
  Solo & Bot Rules flowcharts, tells the player what to do on the board, and
  persists the bot's state (BP, army, pending battle, etc.) across turns and
  sessions. The flowcharts are ported to Python under `scripts/` (one module
  per action) so turns are resolved by running code, not by re-reading a
  diagram from memory.
- **`skills/eu-rules-lookup`** — answers rules questions during play, citing
  the exact section and page from the rulebooks. Explains what's legal, what
  something costs, and what a rule triggers — it never recommends a move or
  evaluates options.
- **`files/`** — the two source rulebooks the skills read from: the main
  rulebook (Polish) and the Solo & Bot Rules 1.0 (English).
- **`game-state.json`** — example/working save file for an in-progress game.
- **`JOURNAL.md`** — running log of how ambiguous rules and flowchart details
  were resolved while porting the bot logic.

## Requirements

- [Claude Code](https://claude.com/claude-code)
- Python 3.12+ (for the bot-turn scripts, no external dependencies)
- The two rulebook PDFs in `files/general/` and `files/bots/`

## Using it

Open this project in Claude Code and talk to it in plain language while
playing at the table, e.g.:

- "Tura Polski" — start the bot's turn
- "Karta 05" — report the drawn action card
- "Bot wygrał, dwie straty" — report a battle result
- "Czy mogę wypowiedzieć wojnę X bez CB?" — ask a rules question

Claude picks the right skill automatically based on what you say.

## Status

Most bot action flowcharts are ported (see the table in
`skills/eu-bot-turn/SKILL.md`). Land/Naval Battle Resolution and Bot Peace
Resolution aren't ported yet — those are played out at the table and the
result is reported back.

## Copyright note on the rulebooks

This repo does **not** include the rulebook PDFs — `files/**/*.pdf` is
gitignored, since those are scans of commercially published, copyrighted
material (the EU: Price of Power rulebook and the Solo & Bot Rules
booklet) and aren't this project's to redistribute.

To use these skills you need your own legitimately obtained copies:

- If you own the physical game, scan or photograph your own rulebook and
  Solo & Bot Rules booklet.
- Otherwise, search for the official rulebook and the "Solo and Bot
  Rules" PDF for **Europa Universalis: The Price of Power** — the
  publisher or designer may offer them as a free download (many board
  games post rulebooks publicly for reference even if the game itself is
  paid).

Drop the PDFs into `files/general/` and `files/bots/` (matching the
existing `.gitkeep` placeholders) and the skills will read from there.
This project only contains original code that *references* page/section
numbers in those books — it doesn't reproduce their text or art.
