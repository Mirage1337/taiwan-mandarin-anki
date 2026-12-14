import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import audio  # noqa: E402
from deck import entries  # noqa: E402


def entry(id_, zh, en, dialogue=False):
    return entries.Entry(id=id_, kind="supplement", level="1", forms=[entries.Form("不會", "búhuì")],
                         meaning="", sentence_zh=zh, sentence_pinyin="", sentence_en=en,
                         status="drafted", changed=dt.date(2026, 12, 14), dialogue=dialogue)


class Plan(unittest.TestCase):
    def test_voices_alternate_by_id(self):
        self.assertEqual(audio.voices(entry("s008", "", ""))["note"], "Neil Chuang")
        self.assertEqual(audio.voices(entry("s009", "", ""))["note"], "Chen Mandarin Chinese")

    def test_dialogue_reply_in_note_voice(self):
        p = audio.plan(entry("s008", "謝謝你！不會。", "Thank you! — **No problem.**", dialogue=True))
        self.assertEqual(p["word"], [("不會", "Neil Chuang")])
        self.assertEqual(p["sentence"], [("謝謝你！", "Chen Mandarin Chinese"), ("不會。", "Neil Chuang")])

    def test_sources_pass_validation(self):
        one = audio.source(["Neil Chuang"])
        both = audio.source(["Chen Mandarin Chinese", "Neil Chuang"])
        self.assertEqual(one, "TTS: ElevenLabs, Neil Chuang (synthetic)")
        self.assertEqual(entries.source_problems(one), [])
        self.assertEqual(entries.source_problems(both, dialogue=True), [])


if __name__ == "__main__":
    unittest.main()
