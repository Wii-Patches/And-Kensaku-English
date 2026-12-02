"""Redraw the crossword title (504_crossword.res.rz, member "title", a 96x256 CI8 WIMG) in English.

    python3 tools/make_crossword_title.py <disc files dir> <font.otf>

The Japanese banner 検索クロスワード is erased and "CROSSWORD" / "SEARCH" are drawn down the banner in the banner's own
ink colour, anti-aliased: the new palette is quantized from the rendering (the original's is an alpha ramp of one
colour). It writes graphics/504_crossword_title.wimg, which graphics.apply() puts into the archive. Keeping the
96x256 size and the palette size lets Pres.set overwrite the member in place.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz
import wimg
from pres import Pres
from PIL import Image, ImageDraw, ImageFont

W, H = 96, 256
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "graphics", "504_crossword_title.wimg")


def make(files, font_path):
    orig = Pres(lz.decompress(open(os.path.join(files, "src/504_crossword/504_crossword.res.rz"), "rb").read())).get("title", "wimg")
    img, idx, pal = wimg.decode(orig)
    assert img.size == (W, H) and len(pal) == 256, "unexpected title texture"
    ink = max((p for p in pal if p[3]), key=lambda p: p[3])[:3]  # the banner's lettering colour
    font = ImageFont.truetype(font_path, 27)
    cov = Image.new("L", (W, H), 0)

    def vtext(txt, x):
        tmp = Image.new("L", (260, 40), 0)
        ImageDraw.Draw(tmp).text((0, 0), txt, font=font, fill=255)
        tmp = tmp.crop(tmp.getbbox()).rotate(90, expand=True)
        cov.paste(tmp, (x, (H - tmp.height) // 2), tmp)

    vtext("CROSSWORD", 4)
    vtext("SEARCH", 52)
    out = Image.new("RGBA", (W, H), ink + (0,))
    out.putalpha(cov)
    nidx, npal = wimg.quantize(out, 256)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "wb").write(wimg.encode(orig, nidx, npal))
    print(OUT)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    make(*sys.argv[1:])
