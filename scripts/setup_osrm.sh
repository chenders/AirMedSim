#!/bin/bash
# Script to download and prepare OSRM data for Montana
# This sets up the Open Source Routing Machine with Montana road network data

set -e

echo "========================================="
echo "OSRM Setup for AirMedSim - Montana"
echo "========================================="
echo ""

# Create data directory
mkdir -p data/osrm
cd data/osrm

# Check if Montana OSM data already exists
if [ -f "montana-latest.osm.pbf" ]; then
    echo "✓ Montana OSM data already downloaded"
else
    echo "→ Downloading Montana OSM data from Geofabrik..."
    curl -L "https://download.geofabrik.de/north-america/us/montana-latest.osm.pbf" \
         -o montana-latest.osm.pbf
    echo "✓ Downloaded Montana OSM data ($(du -h montana-latest.osm.pbf | cut -f1))"
fi

echo ""
echo "→ Processing OSM data for OSRM..."
echo "  This will take a few minutes on first run..."
echo ""

# Extract road network
if [ ! -f "montana-latest.osrm" ]; then
    echo "  [1/3] Extracting road network..."
    docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
        osrm-extract -p /opt/car.lua /data/montana-latest.osm.pbf
    echo "  ✓ Extraction complete"
else
    echo "  ✓ Road network already extracted"
fi

# Partition the graph (MLD - Multi-Level Dijkstra)
if [ ! -f "montana-latest.osrm.partition" ]; then
    echo "  [2/3] Partitioning graph..."
    docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
        osrm-partition /data/montana-latest.osrm
    echo "  ✓ Partitioning complete"
else
    echo "  ✓ Graph already partitioned"
fi

# Customize the graph
if [ ! -f "montana-latest.osrm.cells" ]; then
    echo "  [3/3] Customizing graph..."
    docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
        osrm-customize /data/montana-latest.osrm
    echo "  ✓ Customization complete"
else
    echo "  ✓ Graph already customized"
fi

echo ""
echo "========================================="
echo "✓ OSRM Setup Complete!"
echo "========================================="
echo ""
echo "You can now start the OSRM server with:"
echo "  docker-compose -f docker-compose.osrm.yml up -d"
echo ""
echo "Test the server with:"
echo "  curl 'http://localhost:5000/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721'"
echo ""
echo "To use OSRM in simulations, update config/montana_simulation.yaml:"
echo "  routing:"
echo "    method: osrm"
echo ""
