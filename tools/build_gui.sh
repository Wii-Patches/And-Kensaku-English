#!/bin/zsh
# Build the standalone GUI patcher app with PyInstaller (bundles the wit found on PATH).
# Output: tools/dist/And-Kensaku-Patcher.app (macOS) or dist/And-Kensaku-Patcher/ (other OSes).
set -eu
cd "${0:a:h}"
command -v pyinstaller >/dev/null || { echo "pyinstaller not found (pip install pyinstaller tkinterdnd2)"; exit 1; }
command -v wit >/dev/null || echo "warning: wit not on PATH, so it will not be bundled"
pyinstaller --noconfirm And-Kensaku-Patcher.spec
echo "built: tools/dist/And-Kensaku-Patcher"
