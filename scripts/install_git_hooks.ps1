# PowerShell script to install git hooks for AirMedSim development
# This script sets up pre-push hooks to run code quality checks

$ErrorActionPreference = "Stop"

$HooksDir = ".git\hooks"
$ProjectHooksDir = "hooks"

Write-Host "Installing AirMedSim git hooks..."
Write-Host ""

# Check if we're in a git repository
if (-not (Test-Path ".git")) {
    Write-Host "X Error: Not in a git repository" -ForegroundColor Red
    Write-Host "Please run this script from the project root directory"
    exit 1
}

# Create hooks directory if it doesn't exist
if (-not (Test-Path $HooksDir)) {
    New-Item -ItemType Directory -Path $HooksDir -Force | Out-Null
}

# Install pre-push hook
$SourceHook = Join-Path $ProjectHooksDir "pre-push"
$DestHook = Join-Path $HooksDir "pre-push"

if (Test-Path $SourceHook) {
    Write-Host "Installing pre-push hook..."
    Copy-Item $SourceHook $DestHook -Force
    # Fallback scanner so branches that predate scripts/pii_scan.py are gated.
    Copy-Item (Join-Path $PSScriptRoot "pii_scan.py") (Join-Path $HooksDir "pii_scan.py") -Force
    Write-Host "$(([char]0x2713)) Pre-push hook installed" -ForegroundColor Green
} else {
    Write-Host "X Error: hooks/pre-push not found" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "$(([char]0x2713)) Git hooks installed successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "The following checks will run before each push:"
Write-Host "  * black (code formatting)"
Write-Host "  * flake8 (code quality, unused imports, style)"
Write-Host "  * pyflakes (unused variables in tests)"
Write-Host "  * mypy (type checking)"
Write-Host "  * vulture (dead code detection)"
Write-Host ""
Write-Host "To bypass hooks (not recommended):"
Write-Host "  git push --no-verify"
Write-Host ""
