"""Tests that need no game files: the compressor, the offline hit-count cache, and the translation data."""
import glob
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import andkensaku_hits
import lz
import patcher


class Lz(unittest.TestCase):
    def test_round_trip(self):
        for data in (b'', b'a', bytes(range(256)) * 40, b'abcabcabc' * 5000, os.urandom(3000) + bytes(70000)):
            self.assertEqual(lz.decompress(lz.compress(data)), data)


class Hits(unittest.TestCase):
    def test_offline_never_fetches_or_writes(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'hits.json')
            with open(path, 'w') as f:
                json.dump({'source': 'wikipedia', 'counts': {'cat': 5}}, f)
            os.environ['SERPAPI_KEY'] = 'ignored'                    # offline must not switch source because of it
            try:
                h = andkensaku_hits.Hits(path, offline=True)
                self.assertEqual(h['cat'], 5)
                with self.assertRaises(KeyError):
                    h['dog']
                h.counts['x'] = 1
                h.save()
            finally:
                del os.environ['SERPAPI_KEY']
            with open(path) as f:
                self.assertEqual(json.load(f)['counts'], {'cat': 5})

    def test_every_dotch_term_is_cached(self):
        """The patcher runs offline, so quiz/hits.json must cover every Dotch choice."""
        with open(os.path.join(ROOT, 'quiz', 'hits.json'), encoding='utf-8') as f:
            counts = json.load(f)['counts']
        missing = []
        for p in glob.glob(os.path.join(ROOT, 'quiz', 'dotch*.json')):
            with open(p, encoding='utf-8') as f:
                for st in json.load(f):
                    missing += [c for q in st['q'] for c in q[:2] if c not in counts]
        self.assertEqual(missing, [])


class Data(unittest.TestCase):
    def test_json_files_parse(self):
        files = glob.glob(os.path.join(ROOT, 'text', '*.json')) + glob.glob(os.path.join(ROOT, 'quiz', '*.json'))
        self.assertTrue(files)
        for p in files:
            with open(p, encoding='utf-8') as f:
                json.load(f)

    def test_default_output_name(self):
        self.assertEqual(patcher.default_output('/x/And-Kensaku (Japan).wbfs'), '/x/And-Kensaku (Japan) (English).wbfs')


if __name__ == '__main__':
    unittest.main()
