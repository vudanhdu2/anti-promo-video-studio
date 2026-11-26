#!/usr/bin/env bash
set -euo pipefail

echo "=== Anti Promo Video Studio - Setup (macOS / Linux) ==="

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "[!] FFmpeg not found in PATH. Install via: brew install ffmpeg (macOS) or sudo apt install ffmpeg (Ubuntu)"
else
  echo "[OK] FFmpeg detected"
fi

if [ ! -d ".venv" ]; then
  echo "[1/3] Creating virtual environment .venv..."
  python3 -m venv .venv
fi

echo "[2/3] Installing Python dependencies (Playwright, VieNeu-TTS v3 Turbo ONNX, SciPy, Pillow)..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

echo "[3/3] Installing Playwright Chromium..."
.venv/bin/python -m playwright install chromium

echo ""
echo "[DONE] Try rendering the sample project:"
echo "  .venv/bin/python studio/run_pipeline.py --project examples/clb-ai-demo --formats 9x16"
