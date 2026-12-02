# -*- mode: python ; coding: utf-8 -*-
# Local build: `tools/build_gui.sh`.  A wit found on PATH is bundled; CI bundles the official release instead.
import os
import shutil
from PyInstaller.utils.hooks import collect_all

ROOT = os.path.join(SPECPATH, '..')
ICON = os.path.join(ROOT, 'assets', 'icon.icns')

# tkinterdnd2 ships per-platform tkdnd Tcl binaries that must come along, or
# the frozen app silently loses drag-and-drop and falls back to click-to-browse.
dnd_datas, dnd_binaries, dnd_hidden = collect_all('tkinterdnd2')
wit = shutil.which('wit')

a = Analysis(
    ['gui.py'],
    pathex=[SPECPATH],
    binaries=dnd_binaries + ([(wit, '.')] if wit else []),
    datas=dnd_datas + [(os.path.join(ROOT, 'text'), 'text'), (os.path.join(ROOT, 'quiz'), 'quiz'),
                       (os.path.join(ROOT, 'graphics'), 'graphics'),
                       (os.path.join(ROOT, 'assets', 'logo.png'), 'assets')],
    hiddenimports=dnd_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='And-Kensaku-Patcher',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='And-Kensaku-Patcher',
)
app = BUNDLE(
    coll,
    name='And-Kensaku-Patcher.app',
    icon=ICON,
    bundle_identifier='net.quatric.and-kensaku-patcher',
)
