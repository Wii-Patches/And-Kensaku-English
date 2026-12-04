"""English replacements for the textures that carry Japanese text (members of the disc's Pres archives).

graphics/index.json (written by text_graphics.py) lists every redrawn banner: key -> {name, orig, archives}, where
orig is the md5 of the original texture and graphics/<key>.wimg its English replacement. A texture is replaced in
every archive that holds that exact original under that member name. The blobs keep the original size, so Pres.set
writes them in place. make_crossword_title.py makes the crossword title (graphics/504_crossword_title.wimg).
"""
import hashlib
import json
import os
import sys

ROOT = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GFX = os.path.join(ROOT, "graphics")

TITLE = ("src/504_crossword/504_crossword.res.rz", "title", "504_crossword_title.wimg")


def _index():
    path = os.path.join(GFX, "index.json")
    return json.load(open(path)) if os.path.exists(path) else {}


def apply(rel, p):
    """Replace the graphics for the archive rel in p; True if p changed."""
    changed = False
    if rel == TITLE[0]:
        p.set(TITLE[1], "wimg", open(os.path.join(GFX, TITLE[2]), "rb").read())
        changed = True
    for key, v in _index().items():
        if (v["name"], "wimg") in p.members and rel in v["archives"]:
            if hashlib.md5(p.get(v["name"], "wimg")).hexdigest() == v["orig"]:
                p.set(v["name"], "wimg", open(os.path.join(GFX, key + ".wimg"), "rb").read())
                changed = True
    return changed
