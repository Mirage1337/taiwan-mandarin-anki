import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build  # noqa: E402
from deck import entries  # noqa: E402

NEIL = "TTS: ElevenLabs, Neil Chuang (synthetic)"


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

    def test_tts_must_name_voice(self):
        ps = problems(entry(entries.Clip("s999-word.mp3", "TTS: ElevenLabs (synthetic)")))
        self.assertEqual(len(ps), 1)
        self.assertIn("names no voice", ps[0])

    def test_tts_must_say_synthetic(self):
        ps = problems(entry(entries.Clip("s999-word.mp3", "TTS: ElevenLabs, Neil Chuang")))
        self.assertEqual(len(ps), 1)
        self.assertIn("(synthetic)", ps[0])

    def test_dialogue_sentence_names_both_voices(self):
        one = entry(sentence=entries.Clip("s999-sentence.mp3", NEIL), dialogue=True)
        self.assertIn("both voices", problems(one)[0])
        both = entry(sentence=entries.Clip("s999-sentence.mp3",
                                           "TTS: ElevenLabs, Neil Chuang and Chen Mandarin Chinese (synthetic)"),
                     dialogue=True)
        self.assertEqual(problems(both), [])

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


if __name__ == "__main__":
    unittest.main()
