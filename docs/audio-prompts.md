# Audio generation prompts

Agent prompts for making the deck's audio with ElevenLabs. Run 1 (cheaper model), then 2 (stronger model) on the same branch. 3 makes the audio in the web app instead of the API, which a free account can't use with library voices.

The script writes the manifest format that build.py reads: `audio.file` and `audio.source` in `data/*.yaml`.

## 1. Build checks (cheaper model)

```text
Taiwan Mandarin Anki deck. New branch audio off the current release branch. No API calls, no audio generation.

Read: docs/adr/0009, 0010; data/README.md; deck/entries.py (Clip, AUDIO, validate); build.py (media_name, credit, the build loop).

Audio will be generated with ElevenLabs and committed under audio/, referenced from data/*.yaml as audio.word / audio.sentence {file, source}.

Do:
1. Validation (deck/entries.py validate): a clip with a file must have a source, and a TTS source must name the voice and say "(synthetic)" (ADR 0009).
2. build.py: a --require-audio option that fails the build if any entry lacks a word or sentence clip. Release builds use it.
3. Tests for both, in the style of tests/.

Commit with a short message. Don't touch tools/ or data/*.yaml.
```

## 2. Audio script (stronger model)

```text
Taiwan Mandarin Anki deck. Continue on branch audio (it already has the audio validation and --require-audio).

Read: docs/adr/0009, 0010; data/README.md; deck/entries.py (load, dump, turns); build.py (media_name); tests/; the "Audio file names" note in docs/open-questions.md.

Write tools/audio.py to generate audio with the ElevenLabs API:
- Key: Bitwarden Secrets Manager secret ELEVENLABS_API_KEY, via the using-bws-secrets skill. Never print or write the key.
- Voices (ADR 0009): Neil Chuang auoHciLZJwKTwYUoRTYz (male), Chen Mandarin Chinese 4NQthjVhIGGVfL3Si000 (female), alternating by note ID. Model eleven_v4, default settings, normal speed, language zh. Add the library voices to the account if the API requires that.
- Per note: one word clip (the headword) and one sentence clip. For dialogue sentences, turns() gives each turn's voice: join the two clips with a short pause (ADR 0010).
- Save clips under audio/ (e.g. audio/t0004-word.mp3) and write audio.{word,sentence}.{file,source} into data/*.yaml via entries.dump, keeping file order and formatting. Source e.g. "TTS: ElevenLabs, Neil Chuang (synthetic)". Bump `changed` on entries that get new audio.
- Skip clips that already exist, so it can resume. Print the credits used.
- Options: level (only Level 1 for now, not 1*), limit to N notes, dialogues only, one note ID, and --redo for one clip.

Also, for the 2 Level 1 dialogue sentences only, make a second version with the Text to Dialogue API (POST /v1/text-to-dialogue, model eleven_v4, one input per turn) into a gitignored folder, audio-compare/, so the user can compare it with the joined version.

Generate Level 1 only, not 1*. Run a test batch: the first 10 Level 1 notes plus its 2 dialogues. Report file paths and credits used, then stop so the user can listen before the full run (195 notes, ~1,600 characters). Don't commit audio until the user approves the test batch.
```

## 3. Web app (browser agent)

For the full run, drop `--limit 10` from steps 2 and 6.

```text
Taiwan Mandarin Anki deck, branch audio. Make the test batch of audio in the ElevenLabs web app using Claude in Chrome. The user is logged in to elevenlabs.io in Chrome. Never enter credentials, and don't touch billing or account settings.

Read: docs/adr/0009, 0010; tools/audio.py (docstring).

1. Credits: open the account's subscription page and note the credits left.

2. Worklist: run
   .venv/bin/python -I tools/audio.py --dry-run --limit 10
   .venv/bin/python -I tools/audio.py --dry-run --dialogues
   Each line is: file path, voice, text. Make exactly those files, using the voice given. Don't choose voices yourself.

3. Voices: Neil Chuang (voice ID auoHciLZJwKTwYUoRTYz) and Chen Mandarin Chinese (4NQthjVhIGGVfL3Si000). If they aren't in My Voices, add them from the Voice Library. Check that the voice ID matches.

4. Text to Speech, one line at a time:
   - Model Eleven v4. Leave stability, similarity, style and speed at their defaults. If there's a language setting, choose Chinese (Mandarin). If there's an output format, choose MP3 44.1 kHz 128 kbps.
   - Paste the text exactly, including punctuation. Generate it once and download it.
   - Move the newest .mp3 in ~/Downloads to the path from the worklist (audio/ or audio-parts/), then check it with ffprobe before starting the next line. Never have two downloads pending at once.
   - If a generation fails, skip that line and report it. Don't retry in a loop.

5. Compare versions (dialogues only): if the web app can make a two-speaker dialogue with Eleven v4, make one per dialogue, with turn 1 in the turn-1 voice and turn 2 in the turn-2 voice, and save it as audio-compare/<id>-sentence.mp3. If the web app can't do this, say so and skip it.

6. Record: run
   .venv/bin/python -I tools/audio.py --record --limit 10
   .venv/bin/python -I tools/audio.py --record --dialogues
   .venv/bin/python -I -m unittest discover -s tests
   --record joins the dialogue turns and writes data/*.yaml. Its output must not say "still missing".

7. Stop. Report: the credits used (before and after), the paths of the files made, and any lines you skipped. Don't commit. The user listens before the full run.
```
