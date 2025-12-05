# PowerShell script to setup git hooks for AirMedSim development
# Run this script after cloning the repository to enable pre-push quality checks

$ErrorActionPreference = "Stop"

Write-Host "Setting up git hooks for AirMedSim..."
Write-Host ""

# Get the git root directory
$GitRoot = git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0) {
    Write-Host "X Error: Not in a git repository" -ForegroundColor Red
    exit 1
}

$HooksDir = Join-Path $GitRoot ".git" "hooks"
$SourceHook = Join-Path $GitRoot "hooks" "pre-push"
$DestHook = Join-Path $HooksDir "pre-push"

# Check if pre-push hook already exists
if (Test-Path $DestHook) {
    Write-Host "Warning: Pre-push hook already exists. Replacing..." -ForegroundColor Yellow
    Remove-Item $DestHook -Force
}

# Copy the hook file (Windows doesn't support Unix symlinks reliably)
if (Test-Path $SourceHook) {
    Copy-Item $SourceHook $DestHook -Force
    Write-Host "$(([char]0x2713)) Pre-push hook installed!" -ForegroundColor Green
} else {
    Write-Host "X Error: hooks/pre-push not found at $SourceHook" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "The hook will run these checks before every push:"
Write-Host "  * Black formatting check"
Write-Host "  * Flake8 linting"
Write-Host "  * Unused variables check"
Write-Host "  * Unused imports check"
Write-Host "  * Mypy type checking"
Write-Host ""
Write-Host "To bypass the hook (not recommended), use: git push --no-verify"
Write-Host ""
