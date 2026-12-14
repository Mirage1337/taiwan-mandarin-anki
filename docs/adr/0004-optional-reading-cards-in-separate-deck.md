# Reading cards live in a separate top-level deck

Speaking is the deck's purpose, so Listening and Speaking are the default card types. Some users want a Reading card (characters → meaning), but card types can't be added after release without breaking updates. So the Reading card type ships from day one.

To keep it out of the way, every Reading card sits in its own top-level deck, `Taiwan Mandarin – Reading (optional)`. Studying the main deck never shows them. Users who want Reading study that deck.

## Considered options

- **Reading subdeck with a "0 new/day" preset.** Rejected: by default Anki imports without deck presets, so Reading would arrive switched on.
- **On/off switch in a field, tag or template.** Rejected: updates overwrite all three.
- **Suspended Reading cards.** Rejected: suspension is dropped on a default import.

All three were tested with anki 26.11.

## Consequences

- Each note's cards live in two decks. A deck-based export, which is what AnkiWeb "Share" uses, still includes both decks.
- The Reading deck shows an unstudied card count. The description should say that's expected.
