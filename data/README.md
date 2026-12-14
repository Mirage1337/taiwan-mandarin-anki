# Data

One file per level (ADR 0007). File order is study order: spoken frequency, nudged up to 20 places so sentences use words already learned.

```yaml
- id: t0004                    # permanent (ADR 0006). t = TBCL 2026 序號, s = supplement
  kind: tbcl                   # tbcl | early (TBCL, taught before its level) | supplement (not in TBCL)
  tbcl: {number: 4, level: '1'}  # TBCL reference; none for supplement
  spoken_rank: 132             # early/supplement: rank in NAER's spoken frequency list
  sense: '1'                   # TBCL sense number, if any
  forms:                       # first = headword. Pinyin in citation tones, as TBCL
  - {zh: 爸爸, pinyin: bàba}
  - {zh: 一定, pinyin: yīdìng, spoken: yídìng}   # spoken = TBCL (變) form
  spellings: [姊姊]             # TBCL 參考詞: same word, other characters
  meaning: dad, father
  sentence:
    zh: 你爸爸幾歲？
    pinyin: nǐ bàba jǐ suì      # one syllable per character, words split by spaces
    en: How old is your **dad**?
    target: 個                  # optional: word to mark, if not a form above
    gloss: [外人]               # optional: above-level words, explained in note
    dialogue: true             # optional: a line and a reply, two voices (ADR 0010)
  note: ''
  audio:
    word: {file: '', source: ''}      # file under audio/, e.g. "TTS: <service> <voice>"
    sentence: {file: '', source: ''}
  review: full                 # optional: the reviewer checks this one by one
  status: drafted              # drafted | spot-checked | reviewed
  changed: 2026-12-14          # bump on every content change, or users won't get it
```

`later.yaml` holds entries taken out of Release 1 for a later level. The build ignores it.

`tbcl/` holds the TBCL 2026 word list as published: 華語文詞表 2026修訂版, © NAER, CC BY 4.0, https://coct.naer.edu.tw/page.jsp?ID=4
