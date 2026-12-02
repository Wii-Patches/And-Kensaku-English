"""English replacements for the textures that carry Japanese text (members of the disc's Pres archives).

Each entry maps an archive (relative to the disc's files/ folder) to (member name, type, blob file in graphics/).
The blobs keep the original size, so Pres.set writes them in place. make_crossword_title.py makes the title.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REPLACE = {
    "src/504_crossword/504_crossword.res.rz": ("title", "wimg", "504_crossword_title.wimg"),
}


def apply(rel, p):
    """Replace the graphics for the archive rel in p; True if p changed."""
    if rel not in REPLACE:
        return False
    name, typ, blob = REPLACE[rel]
    p.set(name, typ, open(os.path.join(ROOT, "graphics", blob), "rb").read())
    return True
