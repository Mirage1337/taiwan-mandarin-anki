# Taiwan Mandarin Anki deck

A free Anki deck for **speaking and listening** to Taiwan Mandarin (華語), with Traditional characters, zhuyin and audio.

**Status:** Release 1 (TBCL Level 1 + 1*, 442 notes) drafted, not yet reviewed. Audio: ElevenLabs (synthetic).

- Vocabulary: [TBCL 2026](https://coct.naer.edu.tw/) (NAER, CC BY 4.0), plus spoken Taiwan extras
- Terms: [GLOSSARY.md](GLOSSARY.md)
- Decisions: [docs/adr](docs/adr)
- Data: [data/](data) (one YAML file per level)
- Still open: [docs/open-questions.md](docs/open-questions.md)

## Build

```
python3 -m venv .venv && .venv/bin/pip install anki==26.11 PyYAML
.venv/bin/python -I build.py --version 1.0.0 --require-audio   # writes out/taiwan-mandarin-1.0.0.apkg
```

Content CC BY-SA 4.0, code MIT (ADR 0003).

Corrections are welcome as issues.
