# Dialogue sentences use both voices

Some example sentences are a line and a reply (謝謝你！不會。). Read by one voice, they sound like one person talking to themself, and the text reads the same way.

A sentence marked `dialogue: true` has two turns. The reply starts after the first 。！？ in `zh`, and after ` — ` in `en`.

- **Audio:** the turn holding the note's word is read in the note's voice (ADR 0009), the other turn in the other voice. The two clips are joined, with a short pause, into the note's one sentence file. ADR 0011 adds a second reading with the speakers swapped.
- **Card:** the reply starts on a new line after a dash, in the characters, pinyin and English.

## Consequences

- No new field (ADR 0008): the build marks the turns inside the existing sentence fields.
- `deck.entries.turns()` gives each turn with its voice, for the audio script.
