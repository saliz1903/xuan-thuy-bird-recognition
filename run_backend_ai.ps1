param(
    [int]$Port = 5000
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

# Require Python 3.11 via py launcher
try {
    $py311 = (& py -3.11 -c "import sys; print(sys.executable); print(sys.version)" 2>$null)
    if (-not $py311) { throw "Python 3.11 not found" }
} catch {
    Write-Host "[ERROR] Chưa có Python 3.11 trên máy." -ForegroundColor Red
    Write-Host "Cài Python 3.11.x (python.org) rồi chạy lại script này." -ForegroundColor Yellow
    Write-Host "Sau khi cài xong, kiểm tra: py -3.11 -V" -ForegroundColor Yellow
    exit 2
}

$venvPath = Join-Path $root ".venv311"
$pyExe = Join-Path $venvPath "Scripts\python.exe"

if (-not (Test-Path $pyExe)) {
    Write-Host "[INFO] Tạo venv .venv311 ..." -ForegroundColor Cyan
    & py -3.11 -m venv $venvPath
}

Write-Host "[INFO] Cập nhật pip ..." -ForegroundColor Cyan
& $pyExe -m pip install -U pip

Write-Host "[INFO] Cài dependencies web (Flask, SQLAlchemy, ...) ..." -ForegroundColor Cyan
& $pyExe -m pip install Flask==3.0.0 Flask-SQLAlchemy==3.1.1 Werkzeug==3.0.1 Pillow==10.1.0 requests==2.31.0 python-dotenv==1.0.0 opencv-python==4.8.1.78 numpy==1.24.3

Write-Host "[INFO] Cài torch/torchvision (CPU) ..." -ForegroundColor Cyan
& $pyExe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

Write-Host "[INFO] Chạy backend ..." -ForegroundColor Green
$env:FLASK_ENV = "development"
& $pyExe "back end\app.py"
