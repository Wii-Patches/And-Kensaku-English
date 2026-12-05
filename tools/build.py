"""Build the English patch from an extracted disc (wit x game.wbfs disc --psel=data).

    python3 tools/build.py <extracted disc> <out dir>

The English quiz questions in quiz/ (from yawfc, tools/andkensaku_quiz.py) go into Phrase.tr2 before the
phrase translations. Writes every changed game file to <out dir>/files/<path> (the Riivolution file tree), then links in the rest
of the disc as <out dir>/disc/ so Dolphin can boot <out dir>/disc/sys/main.dol and wit can pack it.
"""
import os
import shutil
import subprocess
import sys

import andkensaku_quiz
import crossword_en
import lz
import graphics
import shiritori_en
import text
from tr2 import Tr2

# quiz/ and text/ sit next to tools/ in the repo and next to the executable in a frozen (PyInstaller) app
ROOT = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Phrase serial of the patched update data. A save keeps its own copy of the disc's update data and uses it
# while its word and phrase serials are both >= the disc's (updateWordSerialOnNAND, 0x8008bad8). The disc's
# phrase serial is WordUpdate_PhraseSerial in conf/app_env.conf (2010040601), so raising it there makes
# existing saves take the English tables. yawfc's downloads use dated serials above this.
SERIAL = 2010040604


def update_files(files, out, offline=False):
    """Translate the update data in files/upd and sign it again; the paths written, relative to files."""
    upd = {n: open(os.path.join(files, "upd", n + ".tr2"), "rb").read() for n in text.UPD}
    size = {n: len(d) for n, d in upd.items()}
    quiz = os.path.join(ROOT, "quiz")
    qfiles = [os.path.join(quiz, f) for f in sorted(os.listdir(quiz)) if f.endswith(".json") and f not in ("hits.json", "shiritori.json", "crossword.json", "kana.json")]
    tmp = os.path.join(out, "quiz")
    andkensaku_quiz.run(os.path.join(files, "upd"), tmp, qfiles, offline)
    upd["Phrase"] = open(os.path.join(tmp, "Phrase.tr2"), "rb").read()
    tr = text.translations(os.path.join(ROOT, "text"))
    for n in text.UPD_TEXT:
        t = Tr2(upd[n])
        text.translate(t, tr.get("upd_" + n, {}), text.UPD_SKIPS.get(n, text.UPD_SKIP))
        if n == "Puzzle":
            crossword_en.puzzle(t)
            crossword_en.puzzle_more(t, ROOT)
            crossword_en.areas(t)
            shiritori_en.puzzle(t, ROOT)
        for s in t.sections:
            for e in s.entries:
                if (s.name, e[0]) == ("PHRASE_SERIAL", 1):
                    e[1] = str(SERIAL)
        upd[n] = t.build(size[n])  # the game reads and signs them at full size
    upd["Sign"] = text.sign(upd)
    written = []
    for n, d in upd.items():
        rel = f"upd/{n}.dat" if n == "Sign" else f"upd/{n}.tr2"
        if d != open(os.path.join(files, rel), "rb").read():
            os.makedirs(os.path.join(out, "files", "upd"), exist_ok=True)
            with open(os.path.join(out, "files", rel), "wb") as f:
                f.write(d)
            written.append(rel)
            print(rel)
    rel = "conf/app_env.conf"  # the disc's phrase serial, compared with the save's
    conf = open(os.path.join(files, rel), "rb").read()
    old = b"\t\t2010040601,"
    assert conf.count(old) == 1, "WordUpdate_PhraseSerial not found in app_env.conf"
    os.makedirs(os.path.join(out, "files", "conf"), exist_ok=True)
    with open(os.path.join(out, "files", rel), "wb") as f:
        f.write(conf.replace(old, b"\t\t%d," % SERIAL))
    written.append(rel)
    print(rel)
    return written


def patch_dol(data):
    """https:// -> http:// in the game's strings (the Wii's servers for it no longer speak the old TLS).
    Each string keeps its address: it shrinks by one byte and gets an extra NUL."""
    data = bytearray(data)
    i = data.find(b"https://")
    while i >= 0:
        end = data.index(0, i)
        data[i:end] = b"http://" + data[i + 8:end] + b"\0"
        i = data.find(b"https://", i + 1)
    return bytes(data)


def build(disc, out, full=True, offline=False, log=print):
    """Write every changed file to <out>/files/; full also links the rest of the disc into <out>/disc (needs rsync).
    Returns the changed paths, relative to the disc's files/. offline: never touch the network (the patcher's mode)."""
    files = os.path.join(disc, "files")
    tr = text.translations(os.path.join(ROOT, "text"))
    changed = []
    for rel in text.res_files(files):
        p = text.load(os.path.join(files, rel))
        drawn = graphics.apply(rel, p)
        if rel.endswith("504_crossword.res.rz"):
            t = Tr2(p.get("ID504_crossword_char", "tr2"))
            crossword_en.chars(t)
            p.set("ID504_crossword_char", "tr2", t.build(len(p.get("ID504_crossword_char", "tr2"))))
            drawn = True
        if not text.apply(p, tr) and not drawn:
            continue
        data = p.build()
        dst = os.path.join(out, "files", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(lz.compress(data) if rel.endswith(".rz") else data)
        changed.append(rel)
        log(rel)
    changed += update_files(files, out, offline)
    with open(os.path.join(disc, "sys", "main.dol"), "rb") as f:
        dol = patch_dol(f.read())
    os.makedirs(os.path.join(out, "sys"), exist_ok=True)
    with open(os.path.join(out, "sys", "main.dol"), "wb") as f:
        f.write(dol)
    if full:
        # A bootable copy: changed files plus hard links to the rest of the disc.
        tree = os.path.join(out, "disc")
        shutil.rmtree(tree, ignore_errors=True)
        subprocess.run(["rsync", "-a", f"--link-dest={os.path.abspath(disc)}", disc + "/", tree + "/"], check=True)
        for rel in changed:
            dst = os.path.join(tree, "files", rel)
            os.remove(dst)
            os.link(os.path.join(out, "files", rel), dst)
        os.remove(os.path.join(tree, "sys", "main.dol"))
        os.link(os.path.join(out, "sys", "main.dol"), os.path.join(tree, "sys", "main.dol"))
    log(f"{len(changed)} files changed")
    return changed


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(*sys.argv[1:])
