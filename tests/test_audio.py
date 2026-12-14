import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build  # noqa: E402
from deck import entries, notetype  # noqa: E402

NEIL = "TTS: ElevenLabs, Neil Chuang and Chen Mandarin Chinese (synthetic)"   # both voices (ADR 0011)


def entry(word=entries.Clip(), sentence=entries.Clip(), dialogue=False):
    return entries.Entry(id="s999", kind="supplement", level="1", forms=[entries.Form("爸爸", "bàba")],
                         meaning="", sentence_zh="", sentence_pinyin="", sentence_en="",
                         status="drafted", changed=dt.date(2026, 12, 14), dialogue=dialogue,
                         word_audio=word, sentence_audio=sentence, file="level-1.yaml")


def problems(e):
    with mock.patch.object(Path, "is_file", return_value=True):
        return [p for p in entries.validate(e, draft_ok=True) if "audio" in p]


class Validation(unittest.TestCase):
    def test_good_tts_source(self):
        self.assertEqual(problems(entry(entries.Clip("s999-word.mp3", NEIL))), [])

    def test_file_needs_source(self):
        self.assertEqual(problems(entry(entries.Clip("s999-word.mp3", ""))), ["audio s999-word.mp3 has no source"])

    def test_tts_must_name_both_voices(self):
        for src in ("TTS: ElevenLabs (synthetic)", "TTS: ElevenLabs, Neil Chuang (synthetic)"):
            ps = problems(entry(entries.Clip("s999-word.mp3", src)))
            self.assertEqual(len(ps), 1, src)
            self.assertIn("both voices", ps[0])

    def test_tts_must_say_synthetic(self):
        ps = problems(entry(entries.Clip("s999-word.mp3", NEIL.removesuffix(" (synthetic)"))))
        self.assertEqual(len(ps), 1)
        self.assertIn("(synthetic)", ps[0])

    def test_recording_needs_no_voice(self):
        self.assertEqual(problems(entry(entries.Clip("s999-word.mp3", "Recording: anonymous"))), [])

    def test_missing_file(self):
        e = entry(entries.Clip("does-not-exist.mp3", NEIL))
        self.assertEqual([p for p in entries.validate(e, draft_ok=True) if "audio" in p],
                         ["audio file missing: audio/does-not-exist.mp3"])


class RequireAudio(unittest.TestCase):
    def test_complete_entry_passes(self):
        e = entry(entries.Clip("w.mp3", NEIL), entries.Clip("s.mp3", NEIL))
        self.assertEqual(build.missing_audio([e]), [])

    def test_lists_missing_clips(self):
        self.assertEqual(build.missing_audio([entry(entries.Clip("w.mp3", NEIL))]),
                         ["level-1.yaml s999 爸爸: no sentence audio"])
        self.assertEqual(build.missing_audio([entry()]), ["level-1.yaml s999 爸爸: no word or sentence audio"])

    def test_option_fails_build(self):
        argv = ["build.py", "--require-audio"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(build.entries, "load", return_value=[entry()]), \
                mock.patch.object(build, "check", return_value=0), mock.patch.object(build, "build") as b, \
                mock.patch("builtins.print"):
            with self.assertRaises(SystemExit):
                build.main()
            b.assert_not_called()


class Autoplay(unittest.TestCase):
    """Only the word autoplays: the sentence clip is an <audio> tag, not a [sound:] tag."""

    def test_fields(self):
        e = entry(entries.Clip("w.mp3", NEIL), entries.Clip("s.mp3", NEIL))
        e.sentence_zh, e.sentence_pinyin = "爸爸", "bàba"
        with mock.patch.object(build, "media_name", side_effect=lambda e, kind, c: f"{kind}.mp3"):
            media = {"word": "word.mp3", "sentence": "sentence.mp3"}
            f = build.fields(e, media)
        self.assertEqual(f["WordAudio"], "[sound:word.mp3]")
        self.assertEqual(f["SentenceAudio"], '<audio preload="none" src="sentence.mp3"></audio>')

    def test_cards_label_both_clips(self):
        for name, front, back in notetype.CARD_TYPES:
            side = front + back
            self.assertIn('clip-word"><span class="clip-label">Word</span>', side, name)
            self.assertIn("{{WordAudio}}", side, name)
            self.assertIn("{{SentenceAudio}}", side, name)
            self.assertNotIn("[sound:", side, name)

    def test_css_hides_only_sentence_audio(self):
        # AnkiWeb renders [sound:] as <audio controls>: hide it only where our word button replaces it.
        self.assertNotIn(".clip audio", notetype.CSS)
        self.assertIn(".clip-btn + audio", notetype.CSS)
        self.assertIn(".clip-word:has(audio):not(:has(.replay-button)) > .clip-btn", notetype.CSS)


class OnlyAudio(unittest.TestCase):
    def test_keeps_entries_with_both_clips(self):
        full = entry(entries.Clip("w.mp3", NEIL), entries.Clip("s.mp3", NEIL))
        half = entry(entries.Clip("w.mp3", NEIL))
        self.assertEqual(build.only_audio([full, half, entry()]), [full])

    def test_option_builds_only_those(self):
        full = entry(entries.Clip("w.mp3", NEIL), entries.Clip("s.mp3", NEIL))
        argv = ["build.py", "--only-audio"]
        with mock.patch.object(sys, "argv", argv), mock.patch.object(build.entries, "load", return_value=[full, entry()]), \
                mock.patch.object(build, "check", return_value=0), mock.patch.object(build, "build") as b, \
                mock.patch("builtins.print"):
            build.main()
            self.assertEqual(b.call_args.args[0], [full])


if __name__ == "__main__":
    unittest.main()
