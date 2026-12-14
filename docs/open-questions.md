# Open questions

Running list from the planning ("grill") session. Settled items move to an ADR or `GLOSSARY.md` and get struck through here with a pointer.

## Facts found while skimming the source (2026-12-14)

- The official xlsx holds **no zhuyin text**. The vocabulary column is set in the font 王漢宗中楷體注音, which draws zhuyin beside each character. Any zhuyin we ship must be generated, for example from pinyin.
- The official pinyin has typos: 1,990 of 7,517 rows use breve letters (ŏ, ă, ĭ) where tone marks (ǒ, ǎ, ǐ) belong, plus trailing spaces.
- The official pinyin uses citation tones (一定 = yīdìng), per the PDF. Tone sandhi is not written.
- Beginner (Novice 1 + Novice 2 + Level 1) = 741 entries in 12 topic contexts (個人資料 164, 教育 96, 旅行 72, …). Levels 3 and up have no topic context and are sorted by pinyin.
- 72 of the 741 beginner entries pack variants into one cell: `你/妳`, `爸爸/爸`, `姊姊/姐姐/姊/姐`, `小孩(子)`, `名字(˙ㄗ)`.
- 8 beginner headwords appear twice with a different part of speech or level (得, 過, 在, 還, 哪, 長, 行, 地). Across all levels, 301 headwords repeat.
- 5 beginner entries have no part of speech. 30 have a compound POS such as `M / N`.
- The xlsx has a sheet 兩岸常用詞語差異表 that pairs Taiwan and mainland terms (計程車 vs 出租車).

## Facts from the licensing research (2026-12-14)

- **The TOCFL 8000 list is frozen.** The download page now offers `8000zhuyin_202611.zip` (xlsx dated 20240923), marked 2026.11起停止更新. It has been merged into the **TBCL 華語文詞表 2026修訂版** by NAER, and TOCFL item writing follows TBCL from 2027.
- **TOCFL list license:** none published. The site footer reads "All rights reserved", and there is no data.gov.tw listing. Single words aren't copyrightable (著作權法 §9), but the graded selection may be protected as a compilation (§7). Do not redistribute the zhuyin fonts.
- **TBCL 2026 is CC BY 4.0.** Source: https://coct.naer.edu.tw/page.jsp?ID=4. It has 13,290 rows with columns 序號, 詞語, 等級, 注音, 漢語拼音, 參考詞（異形詞）. It **has real zhuyin text**, marks neutral tones (爸爸 = ㄅㄚˋ ˙ㄅㄚ / bàba), and splits senses with numbers (本1). It has **no part of speech, no topic grouping, and no English**.
  - Levels: 1 (183) + 1* (217), 2 (200) + 2* (202), 3 (230) + 3* (237), 4 (699) + 4* (741), 5 (2,642), 6 (3,854), 7 (4,085).
  - What the `*` means is not yet confirmed.
- **MOE dictionaries:** CC BY-ND 3.0 TW. The text may not be modified, and the usage notes must be kept. They have no English. Usable for checking, but risky to ship verbatim inside a CC BY deck.
- **CC-CEDICT:** CC BY-SA 4.0 (confirmed). Using its glosses would force the deck to be BY-SA.
- **ElevenLabs:**
  - Free plan: non-commercial only, and requires credit.
  - Paid plan: commercial use allowed indefinitely.
  - A Taiwanese-accent voice is unverified.
- **Azure zh-TW neural voices** (HsiaoChen, HsiaoYu, YunJhe): output may be used commercially on the paid tier only. Synthetic voice must be disclosed.
- **Google cmn-TW voices:** output usable under the GCP terms. No specific restriction found.
- **AnkiWeb:**
  - Default shared-deck license is personal use only. The author may grant extra rights in the description, such as a CC license.
  - Media files up to 100 MB each. No official limit on shared-deck size.
  - Low-download decks are removed after 3 months.

## Facts: Anki mechanics (research 2026-12-14, partly tested with anki 26.11)

- **JS in templates** runs on desktop, AnkiDroid, AnkiMobile and AnkiWeb. AnkiWeb no longer ships jQuery.
- **`localStorage` persistence differs by platform:**
  - Desktop: not kept across restarts.
  - AnkiDroid 2.21–2.25: only with the setting Advanced → "localStorage in Study Screen" turned on. It's expected to persist by default from 2.26.
  - AnkiMobile: reportedly unsupported.
  - AnkiWeb: per browser.
  - So a JS toggle is per device and best-effort.
- **Updates overwrite user customizations:**
  - Re-importing an updated deck overwrites the whole note (fields and tags) when the package copy is newer.
  - It overwrites the whole note type, including the user's CSS and template edits, when the author's copy is newer.
  - Only card state survives: scheduling, suspension, and which deck a card is in.
  - So per-user switches can't live in fields, tags or template config lines.
- **Adding or removing fields or card types breaks updates.**
  - Without "merge note types", Anki creates a new note type and existing notes stop updating.
  - With merge, it works, but notes must be imported with "Always" and a full sync follows.
  - So **the field list and card types must be fixed before the first public release.**
- **Moving notes between subdecks:** cards a user already has are not moved when the author moves a note to another subdeck. New cards go to the subdeck named in the package.
- **Modification times decide what updates.** A rebuild that stamps every note "now" overwrites user edits on unchanged notes. A rebuild with a fixed timestamp skips changed notes. So each note's modification time must reflect its last real content change.
- **Audio file names:** replacing an audio file under the same name causes duplicate renamed files. New audio needs a new name, for example one that includes a content hash.
- **AnkiWeb in a browser:**
  - It renders templates and runs JS.
  - It doesn't autoplay audio or support `{{type:}}`.
  - It can't import an `.apkg` or edit note types.
  - So the reviewer gets the deck via sync from the user's account or her own.
- **Zhuyin display:**
  - `{{furigana:}}` puts zhuyin above characters and works everywhere.
  - CSS for vertical zhuyin to the right (`ruby-position: inter-character`) isn't supported in Chromium or WebView. Zhuyin beside the characters needs custom HTML or a zhuyin font (several MB, licenses unverified).
- **Card types a user doesn't want** can be suspended in the browser, and the suspension survives updates. But new notes added by later updates arrive unsuspended.
- **TBCL spoken forms:** TBCL also gives spoken tone variants marked (變), such as 一定 yīdìng (變) yídìng and 晚上 wǎnshàng (變) wǎnshang.
- **pypinyin isn't reliable for Taiwan readings.** It gave 爸爸 bà bà (should be bàba) and 還你 hái (should be huán). Sentence readings need checking.

## Facts: TBCL levels and spoken coverage (research 2026-12-14)

- **Level structure.** TBCL has 三等七級: 基礎 (levels 1–3), 進階 (4–5), 精熟 (6–7).
  - A `*` marks the harder half of a level. Each level 1–4 holds roughly 400 entries in total.
  - Approximate mapping: 1/1* ≈ pre-A1 (TOCFL Novice 1/2), 2/2* ≈ A1, 3/3* ≈ A2, 4 ≈ B1, 5 ≈ B2, 6 ≈ C1, 7 ≈ C2. NAER's own CEFR charts disagree slightly.
  - Sources: NAER 參考指引 p.26 and Appendix 2, and the FAQ.
- **How levels are set.** Frequency in written text comes first. Spoken frequency and textbook vocabulary are secondary references, and expert meetings decide the final level.
- **What TBCL leaves out on purpose:**
  - Predictable words: 不可能, 看完, 看看, X店.
  - Place and country names: **台灣 is not in the 2026 main list**; only 臺灣人 is.
  - 了, which is covered by the grammar list instead.
  - Appendices list affix patterns and "extension words": animals, plants, currencies, language names (台語, 英文).
- **Other CC BY 4.0 data from NAER.** The 通用詞頻表 gives frequencies for 163,701 words from three corpora: written, spoken and news.
  - The spoken part is TV programme transcripts, not real conversation. Da Ai TV words such as 慈濟 and 志工 rank high.
- **How much spoken language TBCL covers.** Measured against the NAER spoken list:

  | TBCL levels | Share of word occurrences covered |
  |---|---|
  | 1–1* | 81% of the top-300 spoken words |
  | 1–2* | 89% of the top 300 |
  | 1–3* | 93% of the top 300, 86% of the top 1000 |

  - It's a solid core, but **Taiwan conversational items are missing or arrive late**.
  - Arriving at level 4: 喔, 嗯, 拜拜, 厲害, 抱歉, 不行, 而已.
  - Not in the list at all: 不會 (as a reply), 就是, 這樣子, 耶, 嘛, 欸, 對啊, 真的假的, 好啊, 沒事, 你好, 掰掰, 超 ("very"), 蠻, 有夠, 怎樣, 囉, 齁, 蛤.
  - NAER itself says materials need not stick to the list (FAQ Q9).
- **No openly licensed conversational Taiwan frequency list was found.**
  - The Sinica TMC corpus and NCCU spoken corpus are behind a login or have unclear terms.
  - SUBTLEX-CH is mainland.
  - OpenSubtitles zh_tw (CC BY-SA) is noisy.
- **What learners praise in top Chinese Anki decks:** native audio, short natural sentences that add one new word at a time, and frequency order.
- **What they complain about:** odd or AI-sounding sentences, wrong audio, simplified characters only.

## Facts: discoverability (research 2026-12-14)

**How AnkiWeb search works**
- It matches the **title** or **one deck tag**. The query is a single string, not split on spaces. Descriptions don't appear to be searched.
- The "Chinese" category is just a search for `chinese`.
- Results are ranked by thumbs up/down (Wilson score). There is no sort by downloads.
- Field limits:
  - Title: at most 60 characters.
  - Tags field: at most 60 characters in total, space-separated.
  - Description: up to 65k characters, HTML allowed.
  - Support URL: one link.

**Competing decks**
- The leading deck is 956460973 (17/2). It's built on the frozen TOCFL list and has no zhuyin; reviewers ask for zhuyin.
- No deck uses TBCL 2026. The one TBCL deck (404078529, 1 rating) uses the pre-2026 list and has no audio.
- Every TOCFL-8000 deck is going stale now that the list is frozen.
- Most-rated Chinese deck with zhuyin: an HSK 1 deck (55/4).

**What learners call the language**
- English Wikipedia views per year, as a rough guide: "Traditional Chinese characters" 295k, "Bopomofo" 170k, "Taiwanese Mandarin" 86k, "TOCFL" 20k. "TBCL" has no article, so it's a niche term.
- Bare "Taiwanese" usually means Hokkien (Taigi decks use it). Mandarin decks tell themselves apart with "Mandarin", "Traditional" and "華語".

**Using the names**
- Existing decks and apps use "TOCFL" in titles without disclaimers. SC-TOP publishes no trademark policy.
- NAER requires attribution under CC BY but gives no set wording.

**Other channels**
- Google ranks AnkiWeb deck pages well.
- Also: r/Anki, r/ChineseLanguage, the AnkiWeb forum's #shared-decks category, GitHub topics (`anki-deck`, `zhuyin`, `bopomofo`, `tocfl`), and blog roundups (Migaku, Languages on Fire).

## Settled

- ~~Vocabulary source~~: TBCL 2026 → [ADR 0001](adr/0001-tbcl-as-vocabulary-backbone.md).
- ~~Source of English meanings~~: written for this deck, not copied from CC-CEDICT → [ADR 0002](adr/0002-original-meanings-not-cedict.md).
- ~~Reading convention~~: follow TBCL (citation tones, TBCL's zhuyin and pinyin). See **Reading** in GLOSSARY.md.
- ~~Audience~~: no split audience. One card design for every learner. Characters are always present, even for learners who only want to speak. Optional extras can be hidden. *(Partly open: what is hideable and how comes from the prototype.)*

- ~~How to prototype~~: Claude builds a throwaway prototype `.apkg` without needing AnkiWeb access. The user tests it on Anki for Linux, AnkiDroid and AnkiWeb to compare how each renders it.
- ~~Quality gate~~: the user learns from drafts right away. A level goes public on AnkiWeb only after the native reviewer has spot-checked 30 random notes from it. More than about 2 real errors means a full pass of that level first. Each note records its review status. The AnkiWeb description says the content is AI-drafted and native-checked, and links to GitHub issues.
- ~~Choosing a voice~~: two ElevenLabs voices, one male and one female, both reading every clip → [ADR 0009](adr/0009-elevenlabs-voices.md), [ADR 0011](adr/0011-both-voices-on-every-clip.md).
- ~~Recordings~~: a native recording replaces the synthetic clip for that note. Each clip records its source.
  - The speaker agrees in writing to CC BY-SA and chooses to be credited by name or anonymously.
  - The bar is a clean recording. A recent phone (iPhone 16 Pro, Pixel 10 Pro Fold) is good enough; the room and technique matter more.
  - The build trims and normalizes clips.
  - Recordings are opportunistic, never a backlog.
- ~~Deck license~~: CC BY-SA 4.0 for content, MIT for code → [ADR 0003](adr/0003-content-cc-by-sa-code-mit.md).
- ~~Example sentence rules~~:
  - One spoken-style Taiwan sentence per note.
  - About 4–10 characters at L1, up to about 15 at L2.
  - Sentences use only words at or below the note's level; anything else is glossed. The build checks this.
  - Natural English translation.
  - No clichés and no real names.
- ~~Card types~~: Listening and Speaking by default, plus an optional Reading card that is off by default → [ADR 0004](adr/0004-optional-reading-cards-in-separate-deck.md).
- ~~Note unit~~: one note per TBCL entry. Senses are numbered, as in 還1/還2, with a cross-reference note. Variant forms appear as "also: …".
- ~~Toggles~~: pinyin and the example sentence are always shown. Zhuyin is the only toggle.
- ~~Supplement~~: a "Spoken Taiwan" supplement of about 50–150 conversational items ships from the first release.
  - Each item is placed in a TBCL level and tagged as supplement.
  - Claude drafts it from the research. The reviewer only reviews when asked; she isn't an active contributor.
- ~~First release scope~~: release 1 = TBCL Level 1 + 1* plus supplement (pre-A1, about 400 entries). Release 2 = Level 2 + 2* (A1). Small steps, one level at a time.
- ~~Reviewer role~~: occasional. She spot-checks and answers questions when the user asks, and is given no assigned tasks.

- ~~Discoverability and naming~~ → [ADR 0005](adr/0005-deck-naming-tocfl-labels-on-tbcl-levels.md). Launch posts go to r/ChineseLanguage, r/Anki and the AnkiWeb forum. The GitHub repo gets the topics `anki-deck`, `zhuyin` and `tocfl`.

- ~~Sentence audio~~: on the Listening card, the front plays the word and then the sentence. On the Speaking card, the back plays the word and then the sentence. There is no separate sentence card.
- ~~Note IDs~~ → [ADR 0006](adr/0006-permanent-note-ids.md).
- ~~Data format and build~~ → [ADR 0007](adr/0007-yaml-data-official-anki-build.md).
- ~~Releases~~:
  - Each release is a version number plus a GitHub Release containing the `.apkg` and a short changelog.
  - The user uploads it to AnkiWeb by hand.
  - There is no fixed schedule: release when a level passes its spot check or enough fixes pile up.
- ~~Repo~~: public GitHub repo. Planning docs go on `main`, the prototype on a throwaway branch, and third-party `source/` files stay out of git. All repo text is kept as short as possible.
- ~~Reading toggle~~: no deck presets needed. Reading cards live in a separate deck (ADR 0004, revised after testing that default imports skip presets).

- ~~Pinyin~~: shown on every answer side only. Nothing extra on the front.
- ~~Voice test logistics~~: run in a separate thread. Candidates are ElevenLabs Starter, Google Cloud TTS and Azure Speech. The user creates the API keys.
- ~~Deck preset~~: the package ships an opt-in preset "Taiwan Mandarin": 20 new cards/day (10 words; was 10, which gave 5 words), order gathered, siblings buried. Anki's default order would show all Listening cards of a level before any Speaking card.
- ~~Field list and card types~~ → [ADR 0008](adr/0008-note-fields-and-card-types.md).
- ~~Card layout~~: the prototype v2 layout is approved after testing on Linux, AnkiDroid and AnkiWeb. Pinyin and the example sentence are always shown, zhuyin is the only toggle, and the Speaking card asks for the word with the English sentence as context.

- ~~How supplement items are chosen~~:
  - Candidates come from NAER's spoken-frequency data (CC BY), filtered by hand to everyday Taiwan conversation.
  - The reviewer checks every supplement item.
  - TBCL words that arrive too late are pulled forward as early entries, keeping their TBCL ID. Only words missing from TBCL become new `s###` notes.
  - The user's own studying stays separate from building the deck: no suggestions are expected from them while they study.

## Open

None.
