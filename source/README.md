# Source material

Downloaded 2026-12-14. Third-party material; licenses not yet confirmed (see open questions).

## tocfl-official/
Official TOCFL vocabulary list ("華語八千詞", 2023-07 version) from https://tocfl.edu.tw/
- `8000zhuyin_202307.zip` — https://tocfl.edu.tw/assets/files/vocabulary/8000zhuyin_202307.zip
  Contains `華語八千詞表202307.xlsx` plus zhuyin font files (`wp*-08.ttf`); the zhuyin in the sheet may depend on those fonts.
- `8000_description_202204.pdf` — explanation of levels and part-of-speech codes.
- Terms of use for redistribution: unknown, not checked yet.

## ankiweb-956460973/
"Taiwan TOCFL 2023 wordlist with audio (Traditional)", https://ankiweb.net/shared/info/956460973 (17 up / 2 down at download time).
Built by its author from the official list above. No public source repo found.
- `Taiwan_TOCFL_2023_wordlist_with_audio.apkg` — the original deck (7,517 notes, 7,132 neural-TTS mp3s with a Taiwanese voice).
- `notes.tsv` — all notes exported as tab-separated text (fields: ID, Traditional, Simplified, Pinyin, POS, Meaning, Variants, Audio, tags).
- `audio-samples/` — 5 sample mp3s from the deck.

Findings from a first look:
- Levels via ID prefix/tag: L0 = Novice 1+2 (pre-A1, 394), L1 = A1 (347), L2 = A2 (485), L3 = B1 (1173), L4 = B2 (2342), L5 = C1+ (2776). L0+L1 = 741 beginner words, all with audio.
- Pinyin follows Taiwanese pronunciation (喜歡 xǐhuān, 成績 chéngjī). No zhuyin field.
- Meaning comes from CC-CEDICT (CC-BY-SA 4.0): verbose, classifier markup like `CL:條|条[tiao2]`, mainland-leaning, unrelated senses ("surname Yu").
- No example sentences. One card template (TOCFL).

## tbcl/
TBCL 華語文詞表 2026修訂版 (1130 version) and its revision notes, from https://coct.naer.edu.tw/page.jsp?ID=4 (CC BY 4.0), downloaded 2026-12-14. `tools/import_tbcl.py` extracts it into `data/tbcl/`.

## naer-frequency/
NAER 通用詞頻表 (定稿1141208), same page (CC BY 4.0). `tools/spoken_freq.py` writes the spoken ranks to `spoken.tsv`, used to pick supplement items and order levels.
