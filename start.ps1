$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path "$root\data\colleges.db")) {
    Write-Host "Building SQLite database from data/processed CSVs..." -ForegroundColor Yellow
    python "$root\pipeline\import_csv.py" "$root\data\processed"
}

if (-not (Test-Path "$root\frontend\node_modules")) {
    Write-Host "Installing frontend packages..." -ForegroundColor Yellow
    Push-Location "$root\frontend"
    npm install
    npm run build
    Pop-Location
}

Write-Host "Starting Maharashtra Engineering College Predictor..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run start"

Start-Sleep -Seconds 3
Start-Process "http://localhost:3000"
Write-Host "Backend running at http://127.0.0.1:8000 | Frontend running at http://localhost:3000" -ForegroundColor Green
