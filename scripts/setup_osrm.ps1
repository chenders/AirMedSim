# PowerShell script to download and prepare OSRM data for Montana
# This sets up the Open Source Routing Machine with Montana road network data

$ErrorActionPreference = "Stop"

Write-Host "========================================="
Write-Host "OSRM Setup for AirMedSim - Montana"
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

# Check if Montana OSM data already exists
if (Test-Path "montana-latest.osm.pbf") {
    Write-Host "$(([char]0x2713)) Montana OSM data already downloaded" -ForegroundColor Green
} else {
    Write-Host "-> Downloading Montana OSM data from Geofabrik..."
    $Url = "https://download.geofabrik.de/north-america/us/montana-latest.osm.pbf"
    Invoke-WebRequest -Uri $Url -OutFile "montana-latest.osm.pbf" -UseBasicParsing
    $FileSize = [math]::Round((Get-Item "montana-latest.osm.pbf").Length / 1MB, 1)
    Write-Host "$(([char]0x2713)) Downloaded Montana OSM data ($FileSize MB)" -ForegroundColor Green
}

Write-Host ""
Write-Host "-> Processing OSM data for OSRM..."
Write-Host "  This will take a few minutes on first run..."
Write-Host ""

# Get the current directory in a format Docker can use
$DockerDataDir = (Get-Location).Path -replace '\\', '/'
# Convert Windows path to Docker format (e.g., C:/Users/... -> /c/Users/...)
if ($DockerDataDir -match '^([A-Za-z]):(.*)$') {
    $DockerDataDir = "/" + $Matches[1].ToLower() + $Matches[2]
}

# Extract road network
if (-not (Test-Path "montana-latest.osrm")) {
    Write-Host "  [1/3] Extracting road network..."
    docker run --rm -v "${DockerDataDir}:/data" ghcr.io/project-osrm/osrm-backend:latest `
        osrm-extract -p /opt/car.lua /data/montana-latest.osm.pbf
    Write-Host "  $(([char]0x2713)) Extraction complete" -ForegroundColor Green
} else {
    Write-Host "  $(([char]0x2713)) Road network already extracted" -ForegroundColor Green
}

# Partition the graph (MLD - Multi-Level Dijkstra)
if (-not (Test-Path "montana-latest.osrm.partition")) {
    Write-Host "  [2/3] Partitioning graph..."
    docker run --rm -v "${DockerDataDir}:/data" ghcr.io/project-osrm/osrm-backend:latest `
        osrm-partition /data/montana-latest.osrm
    Write-Host "  $(([char]0x2713)) Partitioning complete" -ForegroundColor Green
} else {
    Write-Host "  $(([char]0x2713)) Graph already partitioned" -ForegroundColor Green
}

# Customize the graph
if (-not (Test-Path "montana-latest.osrm.cells")) {
    Write-Host "  [3/3] Customizing graph..."
    docker run --rm -v "${DockerDataDir}:/data" ghcr.io/project-osrm/osrm-backend:latest `
        osrm-customize /data/montana-latest.osrm
    Write-Host "  $(([char]0x2713)) Customization complete" -ForegroundColor Green
} else {
    Write-Host "  $(([char]0x2713)) Graph already customized" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================="
Write-Host "$(([char]0x2713)) OSRM Setup Complete!" -ForegroundColor Green
Write-Host "========================================="
Write-Host ""
Write-Host "You can now start the OSRM server with:"
Write-Host "  docker-compose -f docker-compose.osrm.yml up -d"
Write-Host ""
Write-Host "Test the server with:"
Write-Host "  curl 'http://localhost:5000/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721'"
Write-Host ""
Write-Host "To use OSRM in simulations, update config/montana_simulation.yaml:"
Write-Host "  routing:"
Write-Host "    method: osrm"
Write-Host ""
