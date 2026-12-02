"""Redraw the crossword title (504_crossword.res.rz, member "title", a 96x256 CI8 WIMG) in English.

    python3 tools/make_crossword_title.py <disc files dir> <font.otf>

The Japanese banner 検索クロスワード is erased and "CROSSWORD" / "SEARCH" are drawn down the banner in the
same palette ink (index 255), set in the Humming font. It writes graphics/504_crossword_title.wimg, which
build.py puts into the archive with graphics.apply(). Keep the palette and the 96x256 size: Pres.set then
overwrites the member in place.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz
from pres import Pres
from PIL import Image, ImageDraw, ImageFont

W, H, OFF = 96, 256, 32
INK = 255                    # the banner's own lettering colour in the palette
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "graphics", "504_crossword_title.wimg")


def make(files, font_path):
    orig = Pres(lz.decompress(open(os.path.join(files, "src/504_crossword/504_crossword.res.rz"), "rb").read())).get("title", "wimg")
    assert struct.unpack_from(">2H", orig, 8) == (W, H) and orig[0x0C] == 2, "unexpected title texture"
    base = OFF + W * H
    pal = [orig[base + 4 * i: base + 4 * i + 4] for i in range(256)]
    idx = [0] * (W * H)  # erase the Japanese glyphs: everything starts transparent (index 0)
    font = ImageFont.truetype(font_path, 27)
    mask = Image.new("L", (W, H), 0)

    def vtext(txt, x):
        tmp = Image.new("L", (260, 40), 0)
        ImageDraw.Draw(tmp).text((0, 0), txt, font=font, fill=255)
        tmp = tmp.crop(tmp.getbbox()).rotate(90, expand=True)
        mask.paste(tmp, (x, (H - tmp.height) // 2), tmp)

    vtext("CROSSWORD", 4)
    vtext("SEARCH", 52)
    for y in range(H):
        for x in range(W):
            if mask.getpixel((x, y)) > 127:
                idx[y * W + x] = INK
    pix = bytearray(W * H)
    n = 0
    for ty in range(0, H, 4):          # GX 8x4 tiles, the same order the decoder reads
        for tx in range(0, W, 8):
            for j in range(4):
                for i in range(8):
                    pix[n] = idx[(ty + j) * W + tx + i]
                    n += 1
    blob = bytes(orig[:OFF]) + bytes(pix) + b"".join(pal)
    assert len(blob) == len(orig)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "wb").write(blob)
    print(OUT)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    make(*sys.argv[1:])
