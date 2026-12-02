"""Build the English patch from an extracted disc (wit x game.wbfs disc --psel=data).

    python3 tools/build.py <extracted disc> <out dir> [<Phrase.tr2>]

The optional Phrase.tr2 is one with yawfc's English quiz questions (tools/andkensaku_quiz.py there), used in
place of the disc's before the phrase translations go in. Writes every changed game file to <out dir>/files/<path> (the Riivolution file tree), then links in the rest
of the disc as <out dir>/disc/ so Dolphin can boot <out dir>/disc/sys/main.dol and wit can pack it.
"""
import os
import shutil
import subprocess
import sys

import lz
import text
from tr2 import Tr2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Phrase serial of the patched update data. A save keeps its own copy of the disc's update data and uses it
# while its word and phrase serials are both >= the disc's (updateWordSerialOnNAND, 0x8008bad8). The disc's
# phrase serial is WordUpdate_PhraseSerial in conf/app_env.conf (2010040601), so raising it there makes
# existing saves take the English tables. yawfc's downloads use dated serials above this.
SERIAL = 2010040602


def update_files(files, out, phrase=None):
    """Translate the update data in files/upd and sign it again; the paths written, relative to files."""
    upd = {n: open(os.path.join(files, "upd", n + ".tr2"), "rb").read() for n in text.UPD}
    size = {n: len(d) for n, d in upd.items()}
    if phrase:
        upd["Phrase"] = open(phrase, "rb").read()
    tr = text.translations(os.path.join(ROOT, "text"))
    for n in text.UPD_TEXT:
        t = Tr2(upd[n])
        text.translate(t, tr.get("upd_" + n, {}), text.UPD_SKIP)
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


def build(disc, out, phrase=None):
    files = os.path.join(disc, "files")
    tr = text.translations(os.path.join(ROOT, "text"))
    changed = []
    for rel in text.res_files(files):
        p = text.load(os.path.join(files, rel))
        if not text.apply(p, tr):
            continue
        data = p.build()
        dst = os.path.join(out, "files", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(lz.compress(data) if rel.endswith(".rz") else data)
        changed.append(rel)
        print(rel)
    changed += update_files(files, out, phrase)
    # A bootable copy: changed files plus hard links to the rest of the disc.
    full = os.path.join(out, "disc")
    shutil.rmtree(full, ignore_errors=True)
    subprocess.run(["rsync", "-a", f"--link-dest={os.path.abspath(disc)}", disc + "/", full + "/"], check=True)
    for rel in changed:
        dst = os.path.join(full, "files", rel)
        os.remove(dst)
        os.link(os.path.join(out, "files", rel), dst)
    print(f"{len(changed)} files changed")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    build(*sys.argv[1:])
