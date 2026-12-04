#!/usr/bin/env python3
"""Put the English translation into an And-Kensaku (Japan) disc image, as a .wbfs or .iso.

  patcher.py <in.wbfs|in.iso> [-o out.wbfs] [--in-place] [--wit /path/to/wit]

The image is extracted with Wiimms ISO Tool (wit), the translation in text/ and quiz/ is built from the
disc's own files (nothing of the game is stored here), the changed files are put back, and the disc is
rebuilt in the same format.  The original is never touched unless --in-place, which keeps it as <name>.bak.
Hit counts for the quiz come from quiz/hits.json: the patcher never uses the network.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build

DISC_ID = 'RK3J'                    # And-Kensaku (Japan): RK3J01


def find_wit():
    """A wit bundled with this app (PyInstaller build) wins over PATH.

    --add-binary'd files land next to sys._MEIPASS, not next to the executable: a plain onedir build puts them
    in _internal/, and a windowed macOS .app puts them in Contents/Frameworks/ instead of Contents/MacOS/.
    """
    name = 'wit.exe' if os.name == 'nt' else 'wit'
    if getattr(sys, 'frozen', False):
        for base in (getattr(sys, '_MEIPASS', None), os.path.dirname(sys.executable)):
            if base and os.path.isfile(os.path.join(base, name)):
                return os.path.join(base, name)
    return shutil.which('wit')


def read_disc_id(fst):
    try:
        with open(os.path.join(fst, 'sys', 'boot.bin'), 'rb') as f:
            head = f.read(8)
    except OSError:
        return None
    return head[:6].decode('ascii', 'replace'), head[7]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError('%s failed:\n%s' % (os.path.basename(cmd[0]) + ' ' + cmd[1], (r.stderr or r.stdout).strip()))


def default_output(src):
    stem, ext = os.path.splitext(src)
    return '%s (English)%s' % (stem, ext)


def patch_image(src, dst, wit=None, log=print):
    """Write the translated disc to dst (same format as dst's extension: .iso, else .wbfs). Returns dst."""
    wit = wit or find_wit()
    if wit is None:
        raise RuntimeError('wit (Wiimms ISO Tool) not found: it is not bundled with this build and not on PATH')
    if os.path.abspath(src) == os.path.abspath(dst):
        raise ValueError('the output must be a different file from the input')
    fmt = '--iso' if dst.lower().endswith('.iso') else '--wbfs'
    # work next to the output: a disc is ~1 GB unpacked, which may not fit the system temp
    with tempfile.TemporaryDirectory(prefix='andkensaku_', dir=os.path.dirname(os.path.abspath(dst))) as tmp:
        fst = os.path.join(tmp, 'fst')
        log('extracting %s...' % os.path.basename(src))
        run([wit, 'extract', src, '--dest', fst, '--psel', 'data', '--overwrite', '-q'])
        got = read_disc_id(fst)
        if not got:
            raise RuntimeError('could not read sys/boot.bin from the extracted disc')
        if not got[0].startswith(DISC_ID):
            raise ValueError('this is %s, not And-Kensaku (Japan, %s01)' % (got[0], DISC_ID))
        log('disc: %s v%d' % got)

        out = os.path.join(tmp, 'out')
        log('translating...')
        try:
            changed = build.build(fst, out, full=False, offline=True, log=lambda _: None)
        except AssertionError as e:                   # the build checks what it expects to find in the disc
            raise RuntimeError('this disc is not the stock And-Kensaku (already patched, or another version): %s' % e)
        for rel in changed:
            shutil.copyfile(os.path.join(out, 'files', rel), os.path.join(fst, 'files', rel))
        shutil.copyfile(os.path.join(out, 'sys', 'main.dol'), os.path.join(fst, 'sys', 'main.dol'))
        log('%d files translated' % len(changed))

        staged = os.path.join(tmp, 'patched' + ('.iso' if fmt == '--iso' else '.wbfs'))
        log('rebuilding...')
        run([wit, 'copy', fst, '--dest', staged, fmt, '--overwrite', '-q'])
        shutil.move(staged, dst)                        # only now is anything written to the final place
    log('done: %s' % dst)
    return dst


def patch_in_place(src, wit=None, log=print):
    """Replace src with the translated disc, keeping the original as <src>.bak (a USB loader needs the name)."""
    tmp_dst = os.path.join(os.path.dirname(os.path.abspath(src)), '.andkensaku-patched' + os.path.splitext(src)[1])
    try:
        patch_image(src, tmp_dst, wit, log)
        backup = src + '.bak'
        if os.path.exists(backup):
            log('backup already exists, keeping it: %s' % os.path.basename(backup))
        else:
            shutil.copyfile(src, backup)
            log('backed up original -> %s' % os.path.basename(backup))
        shutil.move(tmp_dst, src)
    finally:
        if os.path.exists(tmp_dst):
            os.remove(tmp_dst)
    log('done: patched in place, %s' % os.path.basename(src))
    return src


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('src')
    ap.add_argument('-o', '--output', help='where to write the patched disc (default: "<name> (English).<ext>")')
    ap.add_argument('--in-place', action='store_true', help='replace the input, keeping the original as <name>.bak')
    ap.add_argument('--wit', help='path to wit (default: the bundled one, else PATH)')
    a = ap.parse_args()
    try:
        if a.in_place:
            patch_in_place(a.src, a.wit)
        else:
            patch_image(a.src, a.output or default_output(a.src), a.wit)
    except (RuntimeError, ValueError) as e:
        sys.exit('ERROR: %s' % e)
