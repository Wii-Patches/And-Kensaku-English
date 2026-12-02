"""Build the English patch from an extracted disc (wit x game.wbfs disc --psel=data).

    python3 tools/build.py <extracted disc> <out dir>

Writes every changed game file to <out dir>/files/<path> (the Riivolution file tree), then links in the rest
of the disc as <out dir>/disc/ so Dolphin can boot <out dir>/disc/sys/main.dol and wit can pack it.
"""
import os
import shutil
import subprocess
import sys

import lz
import text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(disc, out):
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
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2])
