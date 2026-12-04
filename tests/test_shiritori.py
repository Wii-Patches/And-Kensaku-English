"""quiz/shiritori.json, the English Word Chain stages, is complete and playable."""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import shiritori_gen
from andkensaku_hits import from_g16


class Shiritori(unittest.TestCase):
    def test_stages(self):
        with open(os.path.join(ROOT, 'quiz', 'shiritori.json'), encoding='utf-8') as f:
            stages = json.load(f)['stages']
        self.assertEqual([s['n'] for s in stages], list(range(1, shiritori_gen.STAGES + 1)))
        for s in stages:
            n = len(s['cards'])
            self.assertEqual(len(set(s['cards'])), n, s['n'])
            self.assertTrue(1 <= s['hub'] <= n and s['title'].isascii(), s['n'])
            self.assertEqual(len(s['kumi']), len(s['hits']), s['n'])
            self.assertTrue(all(1 <= i <= n for c in s['kumi'] for i in c), s['n'])
            self.assertLessEqual(max(len(c) for c in s['kumi']), 4)
            self.assertGreater(s['norma'], 0, s['n'])
            by_cards = {tuple(c): from_g16(h) for c, h in zip(s['kumi'], s['hits'])}
            # every neighbouring pair of the layout is a phrase the game knows, so the layout can be completed
            for run in shiritori_gen.lines(s['field']):
                for pair in shiritori_gen.sub_lines(run):
                    if len(pair) == 2:
                        self.assertGreater(by_cards[tuple(pair)], 0, (s['n'], pair))


if __name__ == '__main__':
    unittest.main()
