# QuantPulse v2.0 — One-Command Windows Launcher
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = "python" }

Write-Host "Starting QuantPulse Institutional Terminal on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$env:PYTHONPATH = Join-Path $Root "backend"
& $Python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
