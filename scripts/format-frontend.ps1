# PowerShell script to format frontend files with Prettier
# Called from Claude Code hooks

param(
    [Parameter(Position=0)]
    [string]$FilePath
)

# Check if file is in web/frontend directory
if ($FilePath -notmatch 'web[/\\]frontend[/\\]') {
    exit 0
}

# Check if file has a supported extension
$SupportedExtensions = @('.ts', '.tsx', '.js', '.jsx', '.json', '.css', '.scss', '.html', '.md', '.yml', '.yaml')
$Extension = [System.IO.Path]::GetExtension($FilePath)

if ($Extension -notin $SupportedExtensions) {
    exit 0
}

# Get the script directory and navigate to frontend
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendDir = Join-Path (Split-Path -Parent $ScriptDir) "web" "frontend"

if (Test-Path $FrontendDir) {
    Push-Location $FrontendDir
    try {
        npx prettier --write $FilePath 2>$null
    } catch {
        # Silently ignore errors
    }
    Pop-Location
}
