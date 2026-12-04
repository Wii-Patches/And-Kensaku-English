import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import kana


class KanaTest(unittest.TestCase):
    def test_words(self):
        self.assertEqual(kana.kana("ice cream"), "アイス クリーム")
        self.assertEqual(kana.kana("truck"), "トラック")
        self.assertEqual(kana.kana("ひらがな"), "ひらがな")

    def test_cache_is_katakana(self):
        for w, k in kana._words.items():
            self.assertRegex(k, r"^[゠-ヿ]+$", w)


if __name__ == "__main__":
    unittest.main()
