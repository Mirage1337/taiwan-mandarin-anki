import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from deck import readings  # noqa: E402


class Readings(unittest.TestCase):
    def test_zhuyin(self):
        for py, zy in [("bàba / bà", "ㄅㄚˋ ˙ㄅㄚ / ㄅㄚˋ"), ("nǚ'ér", "ㄋㄩˇ ㄦˊ"), ("xuéshēng", "ㄒㄩㄝˊ ㄕㄥ"),
                       ("zhīdào", "ㄓ ㄉㄠˋ"), ("yái", "ㄧㄞˊ"), ("Táiwān", "ㄊㄞˊ ㄨㄢ")]:
            self.assertEqual(readings.to_zhuyin(py), zy)

    def test_split_needs_count(self):
        self.assertEqual([s.key for s in readings.syllables("kěnéng", 2)], ["ke3", "neng2"])
        self.assertEqual([s.key for s in readings.syllables("xiān", 1)], ["xian1"])

    def test_count_mismatch(self):
        with self.assertRaises(ValueError):
            readings.syllables("bàba", 3)


if __name__ == "__main__":
    unittest.main()
