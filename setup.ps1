# Setup script for Windows (PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "=== Anti Promo Video Studio - Setup (Windows) ===" -ForegroundColor Cyan

# Check FFmpeg
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "[!] Chua tim thay FFmpeg trong PATH. Hay cai bang: winget install Gyan.FFmpeg" -ForegroundColor Yellow
} else {
    Write-Host "[OK] Da co FFmpeg" -ForegroundColor Green
}

# Create virtual environment
if (-not (Test-Path ".venv")) {
    Write-Host "[1/3] Tao moi truong ao .venv..." -ForegroundColor Cyan
    python -m venv .venv
}

Write-Host "[2/3] Cai thu vien Python (Playwright, VieNeu-TTS v3 Turbo ONNX, SciPy, Pillow)..." -ForegroundColor Cyan
& ".venv\Scripts\python.exe" -m pip install --upgrade pip
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt

Write-Host "[3/3] Cai trinh duyet Chromium cho Playwright..." -ForegroundColor Cyan
& ".venv\Scripts\python.exe" -m playwright install chromium

Write-Host ""
Write-Host "[HOAN TAT] Chay thu du an mau bang lenh:" -ForegroundColor Green
Write-Host "  .\.venv\Scripts\python.exe studio\run_pipeline.py --project examples\clb-ai-demo --formats 9x16" -ForegroundColor White
