import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from deck import entries  # noqa: E402


def entry(zh, en, word, dialogue=True):
    return entries.Entry(id="s999", kind="supplement", level="1", forms=[entries.Form(word, "")],
                         meaning="", sentence_zh=zh, sentence_pinyin="", sentence_en=en,
                         status="drafted", changed=dt.date(2026, 12, 14), dialogue=dialogue)


class Dialogue(unittest.TestCase):
    def test_word_in_reply_gets_note_voice(self):
        e = entry("謝謝你！不會。", "Thank you! — **No problem.**", "不會")
        self.assertEqual(entries.turns(e), [("謝謝你！", "other"), ("不會。", "note")])

    def test_word_in_first_turn_gets_note_voice(self):
        e = entry("你累嗎？還好。", "Are you **tired**? — Not really.", "累")
        self.assertEqual(entries.turns(e), [("你累嗎？", "note"), ("還好。", "other")])

    def test_plain_sentence_is_one_turn(self):
        e = entry("蛤？你說什麼？", "**Huh**? What did you say?", "蛤", dialogue=False)
        self.assertEqual(entries.turns(e), [("蛤？你說什麼？", "note")])


if __name__ == "__main__":
    unittest.main()
