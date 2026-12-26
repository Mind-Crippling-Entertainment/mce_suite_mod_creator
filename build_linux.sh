#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "============================================================================"
echo "  MCE: The Suite — Mod Creator Standalone Linux Binary Builder"
echo "============================================================================"

if ! command -v python3 >/dev/null 2>&1; then
    echo "[ERROR] python3 is required. Install via: sudo apt install -y python3 python3-venv python3-tk"
    exit 1
fi

if [ ! -x ".build_venv/bin/python" ]; then
    echo "[1/3] Creating temporary build virtual environment..."
    python3 -m venv .build_venv
fi

echo "[2/3] Installing / updating PyInstaller..."
.build_venv/bin/python -m pip install --upgrade pip pyinstaller

echo "[3/3] Compiling standalone Linux binary (dist/MCE-TheSuite-ModCreator)..."
.build_venv/bin/pyinstaller \
    --noconfirm \
    --clean \
    --onefile \
    --windowed \
    --name "MCE-TheSuite-ModCreator" \
    --hidden-import "mce_mod_core" \
    mod_creator.py

cp -f LICENSE dist/LICENSE.txt
cp -f README.md dist/README.md

echo ""
echo "SUCCESS! Standalone Linux binary created at: $PWD/dist/MCE-TheSuite-ModCreator"
