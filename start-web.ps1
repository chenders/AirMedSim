# PowerShell script to start both backend and frontend servers for AirMedSim web visualization

$ErrorActionPreference = "Stop"

Write-Host "Starting AirMedSim Web Visualization..." -ForegroundColor Cyan
Write-Host ""

# Get script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Start backend in background
Write-Host "Starting FastAPI backend on port 8000..."
$BackendJob = Start-Job -ScriptBlock {
    param($Dir)
    Set-Location $Dir
    poetry run python web/backend/api.py
} -ArgumentList $ScriptDir

# Wait a moment for backend to start
Start-Sleep -Seconds 3

# Start frontend (this will run in foreground)
Write-Host "Starting React frontend on port 5173..."
Push-Location (Join-Path $ScriptDir "web" "frontend")

try {
    npm run dev
} finally {
    # Cleanup on exit
    Pop-Location
    Write-Host ""
    Write-Host "Stopping backend server..."
    Stop-Job $BackendJob -ErrorAction SilentlyContinue
    Remove-Job $BackendJob -ErrorAction SilentlyContinue
    Write-Host "Servers stopped."
}
