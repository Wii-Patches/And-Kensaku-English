"""The WIMG codec and the redrawn textures (no game files needed)."""
import hashlib
import json
import os
import struct
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import wimg
from PIL import Image


def template(w, h, fmt=2):
    n = 256 if fmt == 2 else 16
    pix = w * h if fmt == 2 else w * h // 2
    return b"WIMG" + struct.pack(">I2HB3BII", 0x20, w, h, fmt, 3, 1, 0, 0x20, 0x20 + pix) + bytes(8) + bytes(pix + 4 * n)


class Wimg(unittest.TestCase):
    def test_roundtrip(self):
        for fmt in (1, 2):
            t = template(16, 8, fmt)
            img = Image.new("RGBA", (16, 8), (0, 0, 0, 0))
            for i in range(16):
                img.putpixel((i, i % 8), (200 - i * 10, 50 + i * 5, 90, 255 - i * 8))
            idx, pal = wimg.quantize(img, 256 if fmt == 2 else 16)
            blob = wimg.encode(t, idx, pal)
            self.assertEqual(len(blob), len(t))
            out, idx2, pal2 = wimg.decode(blob)
            self.assertEqual(idx2, idx)
            self.assertEqual(out.getpixel((0, 0)), pal[idx[0][0]])
            self.assertEqual(wimg.encode(blob, idx2, pal2), blob)

    def test_palette_planes(self):  # plane 1 = (G, R), plane 2 = (A, B)
        t = template(8, 4)
        blob = wimg.encode(t, [[1] * 8] * 4, [(0, 0, 0, 0), (10, 20, 30, 40)])
        poff = 0x20 + 32
        self.assertEqual(blob[poff + 2:poff + 4], bytes((20, 10)))
        self.assertEqual(blob[poff + 512 + 2:poff + 512 + 4], bytes((40, 30)))

    def test_redrawn_textures_are_listed(self):
        gfx = os.path.join(ROOT, "graphics")
        index = json.load(open(os.path.join(gfx, "index.json")))
        self.assertTrue(index)
        for key in index:
            b = open(os.path.join(gfx, key + ".wimg"), "rb").read()
            self.assertEqual(b[:4], b"WIMG")
            self.assertEqual(wimg.header(b)[2], 2)


if __name__ == "__main__":
    unittest.main()
