# Content is YAML per level, built with the official anki package

**Storage.** Content lives as one YAML file per level. Each entry holds the TBCL data, meaning, sentence, readings, audio and its source, review status, and a `changed` date. That gives clean diffs and lets people fix entries on the GitHub web editor. A CSV or spreadsheet was rejected for its noisy diffs and awkward multi-line text.

**Build.** The build uses Anki's official Python package, not genanki. The official package writes field and template IDs and the current package format.

Three rules keep updates safe (tested with anki 26.11):
- A note's modification time comes from its `changed` date. Rebuilds then overwrite only notes that really changed.
- The note type's modification time changes only when the templates change.
- Audio file names include a content hash, because replacing a file under the same name creates duplicates.

The build also checks the sentence-level rule and flags words above the note's level.
