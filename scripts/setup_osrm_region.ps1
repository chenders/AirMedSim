# PowerShell script to download and prepare OSRM data for any US state
# Usage: .\setup_osrm_region.ps1 <state_code>
# Example: .\setup_osrm_region.ps1 PA

param(
    [Parameter(Position=0)]
    [string]$StateCode
)

$ErrorActionPreference = "Stop"

# Map state codes to Geofabrik names
$StateNames = @{
    "AL" = "alabama"; "AK" = "alaska"; "AZ" = "arizona"; "AR" = "arkansas"
    "CA" = "california"; "CO" = "colorado"; "CT" = "connecticut"; "DE" = "delaware"
    "FL" = "florida"; "GA" = "georgia"; "HI" = "hawaii"; "ID" = "idaho"
    "IL" = "illinois"; "IN" = "indiana"; "IA" = "iowa"; "KS" = "kansas"
    "KY" = "kentucky"; "LA" = "louisiana"; "ME" = "maine"; "MD" = "maryland"
    "MA" = "massachusetts"; "MI" = "michigan"; "MN" = "minnesota"; "MS" = "mississippi"
    "MO" = "missouri"; "MT" = "montana"; "NE" = "nebraska"; "NV" = "nevada"
    "NH" = "new-hampshire"; "NJ" = "new-jersey"; "NM" = "new-mexico"; "NY" = "new-york"
    "NC" = "north-carolina"; "ND" = "north-dakota"; "OH" = "ohio"; "OK" = "oklahoma"
    "OR" = "oregon"; "PA" = "pennsylvania"; "RI" = "rhode-island"; "SC" = "south-carolina"
    "SD" = "south-dakota"; "TN" = "tennessee"; "TX" = "texas"; "UT" = "utah"
    "VT" = "vermont"; "VA" = "virginia"; "WA" = "washington"; "WV" = "west-virginia"
    "WI" = "wisconsin"; "WY" = "wyoming"; "DC" = "district-of-columbia"
}

if ([string]::IsNullOrEmpty($StateCode)) {
    Write-Host "Usage: .\setup_osrm_region.ps1 <STATE_CODE>"
    Write-Host "Example: .\setup_osrm_region.ps1 PA"
    Write-Host ""
    Write-Host "Available states:"
    $StateNames.Keys | Sort-Object | ForEach-Object { Write-Host "  $_" -NoNewline; Write-Host " " -NoNewline }
    Write-Host ""
    exit 1
}

$StateCode = $StateCode.ToUpper()
$StateName = $StateNames[$StateCode]

if ([string]::IsNullOrEmpty($StateName)) {
    Write-Host "Error: Unknown state code '$StateCode'" -ForegroundColor Red
    exit 1
}

$StateNameTitle = (Get-Culture).TextInfo.ToTitleCase($StateName.Replace("-", " "))

Write-Host "========================================="
Write-Host "OSRM Setup for AirMedSim - $StateNameTitle"
Write-Host "========================================="
Write-Host ""

# Create data directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
$DataDir = Join-Path $ProjectDir "data" "osrm"

if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
}

Set-Location $DataDir

$OsmFile = "$StateName-latest.osm.pbf"
$OsrmFile = "$StateName-latest.osrm"

# Check if state OSM data already exists
if (Test-Path $OsmFile) {
    Write-Host "$(([char]0x2713)) $StateNameTitle OSM data already downloaded" -ForegroundColor Green
} else {
    Write-Host "-> Downloading $StateNameTitle OSM data from Geofabrik..."
    $Url = "https://download.geofabrik.de/north-america/us/$StateName-latest.osm.pbf"
    Invoke-WebRequest -Uri $Url -OutFile $OsmFile -UseBasicParsing
    $FileSize = (Get-Item $OsmFile).Length / 1MB
    Write-Host "$(([char]0x2713)) Downloaded $StateNameTitle OSM data ($([math]::Round($FileSize, 1)) MB)" -ForegroundColor Green
}

Write-Host ""
Write-Host "-> Processing OSM data for OSRM..."
Write-Host "  This may take several minutes depending on state size..."
Write-Host ""

# Get the current directory in a format Docker can use
$DockerDataDir = (Get-Location).Path -replace '\\', '/'
# Convert Windows path to Docker format (e.g., C:/Users/... -> /c/Users/...)
if ($DockerDataDir -match '^([A-Za-z]):(.*)$') {
    $DockerDataDir = "/" + $Matches[1].ToLower() + $Matches[2]
}

# Extract road network
if (-not (Test-Path $OsrmFile)) {
    Write-Host "  [1/3] Extracting road network..."
    docker run --rm -v "${DockerDataDir}:/data" ghcr.io/project-osrm/osrm-backend:latest `
        osrm-extract -p /opt/car.lua "/data/$OsmFile"
    Write-Host "  $(([char]0x2713)) Extraction complete" -ForegroundColor Green
} else {
    Write-Host "  $(([char]0x2713)) Road network already extracted" -ForegroundColor Green
}

# Partition the graph (MLD - Multi-Level Dijkstra)
if (-not (Test-Path "$OsrmFile.partition")) {
    Write-Host "  [2/3] Partitioning graph..."
    docker run --rm -v "${DockerDataDir}:/data" ghcr.io/project-osrm/osrm-backend:latest `
        osrm-partition "/data/$OsrmFile"
    Write-Host "  $(([char]0x2713)) Partitioning complete" -ForegroundColor Green
} else {
    Write-Host "  $(([char]0x2713)) Graph already partitioned" -ForegroundColor Green
}

# Customize the graph
if (-not (Test-Path "$OsrmFile.cells")) {
    Write-Host "  [3/3] Customizing graph..."
    docker run --rm -v "${DockerDataDir}:/data" ghcr.io/project-osrm/osrm-backend:latest `
        osrm-customize "/data/$OsrmFile"
    Write-Host "  $(([char]0x2713)) Customization complete" -ForegroundColor Green
} else {
    Write-Host "  $(([char]0x2713)) Graph already customized" -ForegroundColor Green
}

Write-Host ""
Write-Host "-> Cleaning up to save disk space..."
# Remove the original OSM PBF file (no longer needed after processing)
if (Test-Path $OsmFile) {
    $OsmSize = [math]::Round((Get-Item $OsmFile).Length / 1MB, 1)
    Remove-Item $OsmFile -Force
    Write-Host "  $(([char]0x2713)) Removed $OsmFile (saved $OsmSize MB)" -ForegroundColor Green
}

# Calculate final size
$FinalSize = [math]::Round((Get-ChildItem -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB, 1)
Write-Host "  $(([char]0x2713)) Final OSRM data size: $FinalSize MB" -ForegroundColor Green

Write-Host ""
Write-Host "========================================="
Write-Host "$(([char]0x2713)) OSRM Setup Complete for $StateNameTitle!" -ForegroundColor Green
Write-Host "========================================="
Write-Host ""
Write-Host "To use this data, update your docker-compose.yml to use:"
Write-Host "  command: osrm-routed --algorithm mld /data/$StateName-latest.osrm"
Write-Host ""
Write-Host "Or create a docker-compose.osrm-$($StateCode.ToLower()).yml with the appropriate config."
Write-Host ""
Write-Host "Then update your simulation config's routing section:"
Write-Host "  routing:"
Write-Host "    method: osrm"
Write-Host "    osrm_host: http://osrm-$StateName`:5000  # Use Docker service name for Docker setups"
Write-Host "    # Or use http://localhost:9001 for non-Docker setups"
Write-Host ""
