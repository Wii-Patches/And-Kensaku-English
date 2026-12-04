"""patch_dol turns https:// into http:// without moving anything."""
import os
import sys
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import build


class Dol(unittest.TestCase):
    def test_https(self):
        d = b"\0\0https://a.b/c\0\0\0\0x\0https://\0\0\0\0"
        o = build.patch_dol(d)
        self.assertEqual(o, b"\0\0http://a.b/c\0\0\0\0\0x\0http://\0\0\0\0\0")
        self.assertEqual(len(o), len(d))
        self.assertEqual(build.patch_dol(o), o)
