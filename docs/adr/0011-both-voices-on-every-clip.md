# Every clip is read by both voices

Hearing the same word and sentence from two speakers trains listening better than one voice per note (ADR 0009).

Each word and sentence clip holds two readings, 0.8 s apart: the note's voice first (still alternating by note ID), then the other voice. In a dialogue (ADR 0010), the second reading swaps the speakers, so each turn is heard in both voices.

## Consequences

- One file per field, so the card keeps one Word and one Sentence button. No new field (ADR 0008).
- Twice the ElevenLabs characters, and each review takes longer.
- Every TTS source names both voices.
- `tools/audio.py` keeps the readings in `audio-parts/`; the first readings of the test batch are reused.
