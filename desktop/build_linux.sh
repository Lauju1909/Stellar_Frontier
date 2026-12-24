#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "Building Stellar Frontier for Linux..."
python3 -m pip install -r requirements.txt
python3 -m PyInstaller --noconfirm --clean --onefile \
    --name "Stellar_Frontier_Linux" \
    main.py

echo "Build complete: dist/Stellar_Frontier_Linux"
