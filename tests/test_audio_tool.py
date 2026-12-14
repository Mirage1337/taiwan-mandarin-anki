import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import audio  # noqa: E402
from deck import entries  # noqa: E402


def entry(id_, zh, en, dialogue=False):
    return entries.Entry(id=id_, kind="supplement", level="1", forms=[entries.Form("不會", "búhuì")],
                         meaning="", sentence_zh=zh, sentence_pinyin="", sentence_en=en,
                         status="drafted", changed=dt.date(2026, 12, 14), dialogue=dialogue)


NEIL, CHEN = "Neil Chuang", "Chen Mandarin Chinese"


class Plan(unittest.TestCase):
    def test_voices_alternate_by_id(self):
        self.assertEqual(audio.voices(entry("s008", "", ""))["note"], NEIL)
        self.assertEqual(audio.voices(entry("s009", "", ""))["note"], CHEN)

    def test_word_read_by_both_voices_note_voice_first(self):
        self.assertEqual(audio.plan(entry("s008", "不會。", ""))["word"], [[("不會", NEIL)], [("不會", CHEN)]])
        self.assertEqual(audio.plan(entry("s009", "不會。", ""))["word"], [[("不會", CHEN)], [("不會", NEIL)]])

    def test_sentence_read_by_both_voices(self):
        self.assertEqual(audio.plan(entry("s008", "不會。", ""))["sentence"], [[("不會。", NEIL)], [("不會。", CHEN)]])

    def test_dialogue_second_reading_swaps_speakers(self):
        p = audio.plan(entry("s008", "謝謝你！不會。", "Thank you! — **No problem.**", dialogue=True))
        self.assertEqual(p["sentence"], [[("謝謝你！", CHEN), ("不會。", NEIL)],
                                         [("謝謝你！", NEIL), ("不會。", CHEN)]])

    def test_source_names_both_voices_and_passes_validation(self):
        p = audio.plan(entry("s008", "不會。", ""))
        src = audio.source([v for reading in p["word"] for _, v in reading])
        self.assertEqual(src, "TTS: ElevenLabs, Neil Chuang and Chen Mandarin Chinese (synthetic)")
        self.assertEqual(entries.source_problems(src), [])


class Parts(unittest.TestCase):
    """Which part files a clip still needs, so existing readings are reused."""

    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.parts, self.audio = tmp / "parts", tmp / "audio"
        self.parts.mkdir()
        self.audio.mkdir()
        for patch in (mock.patch.object(audio, "PARTS", self.parts), mock.patch.object(entries, "AUDIO", self.audio)):
            patch.start()
            self.addCleanup(patch.stop)

    def names(self, e, kind):
        return [(p.name, v, t) for p, v, t in audio.todo_parts(e, kind)]

    def test_existing_first_reading_is_kept(self):
        e = entry("s008", "不會。", "")
        (self.parts / "s008-word-1.mp3").touch()
        self.assertEqual(self.names(e, "word"), [("s008-word-2.mp3", CHEN, "不會")])

    def test_dialogue_turns(self):
        e = entry("s008", "謝謝你！不會。", "Thank you! — **No problem.**", dialogue=True)
        (self.parts / "s008-sentence-1.mp3").touch()
        self.assertEqual(self.names(e, "sentence"), [("s008-sentence-2-1.mp3", NEIL, "謝謝你！"),
                                                     ("s008-sentence-2-2.mp3", CHEN, "不會。")])

    def test_finished_clip_needs_nothing_unless_fresh(self):
        e = entry("s008", "不會。", "")
        (self.audio / "s008-word.mp3").touch()
        self.assertEqual(self.names(e, "word"), [])
        self.assertEqual(len(audio.todo_parts(e, "word", fresh=True)), 2)


if __name__ == "__main__":
    unittest.main()
