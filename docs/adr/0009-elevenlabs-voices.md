# Synthetic audio uses two ElevenLabs voices

The reviewer and the user blind-tested 15 voices from ElevenLabs, Google Wavenet and Gemini TTS. The two chosen ones are ElevenLabs Voice Library voices:

- **Neil Chuang** (male), voice ID `auoHciLZJwKTwYUoRTYz`
- **Chen Mandarin Chinese** (female), voice ID `4NQthjVhIGGVfL3Si000`

Each note uses one of the two, alternating by note ID, so a learner hears both. Since ADR 0011, both voices read every clip and this voice goes first. Model: Eleven v4, default settings, normal speed.

## Consequences

- AudioCredit names the voices and says they are synthetic. Cards don't show it; it's in Browse and the AnkiWeb description. The paid ElevenLabs plan needs no attribution.
- Slower audio was rejected: v4 has no speed setting, and both time-stretching and the older v2 model sounded worse.
- A native recording still replaces the synthetic clip for that note.
