# PROTOTYPE: card layouts (throwaway)

This prototype tests what a card should look like, how much fits on one card, and whether zhuyin can be shown or hidden for each user.

The deck `out/Taiwan-Mandarin-PROTOTYPE.apkg` holds 12 sample notes, built three times. Each build uses a different note type and has its own subdeck:

- **A · Classic.** The back shows everything: pinyin, zhuyin on its own line, the spoken-tone form, the meaning and the example sentence. It has three card types: Listening, Speaking and Reading.
- **B · Sentence-first.** The answer leads with the example sentence, with zhuyin drawn above the characters (Anki's built-in furigana filter). On the Speaking card you say the whole sentence from its English translation, and a hint can reveal the key word.
- **C · Minimal with toggles.** The back shows the word and its meaning. Pinyin, zhuyin and the example sit behind three buttons. Zhuyin sits beside each character, the way Taiwanese textbooks print it. The buttons remember your choice on that device.

The prototype has known gaps:

- Only 4 notes have word audio. Those clips are borrowed TTS samples from the old AnkiWeb deck, used here for private testing only. No note has sentence audio.
- Listening cards exist only for notes that have audio. This tests conditional card generation.
- All meanings, sentences and sentence readings are unreviewed drafts.

## Rebuild

```
python -I build_prototype.py ../../source/ankiweb-956460973/audio-samples out
```

This needs the `anki` package, version 26.11. The script writes a throwaway collection, `out/PROTOTYPE-wipe-me.anki2`, and a static `out/preview.html`.

## Testing

1. Import the `.apkg` on Anki for Linux, or on AnkiDroid.
2. Sync, and the deck appears on AnkiWeb.
3. Delete the deck when you're done.
