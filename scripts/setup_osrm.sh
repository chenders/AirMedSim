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

# Detect artifacts left by an older OSRM image. OSRM validates a fingerprint
# written at extract time; artifacts from a different build fail with
# "osrm_fingerprint.meta: Datatype size does not match file size". Such data is
# unusable by the current image and must be re-extracted, not merely re-used.
FORCE_REBUILD=0
if [ "${1:-}" = "--force" ]; then
    FORCE_REBUILD=1
    echo "→ --force: rebuilding OSRM data from scratch"
fi

# A stale build is detected by the current image failing to initialize its
# artifacts. `--trial=1` makes osrm-routed load the data then exit immediately
# (it takes a boolean value, not the data path).
#
# Note: OSRM uses "montana-latest.osrm" purely as a filename PREFIX - there is
# no bare file by that name. Presence is checked via .edges, which exists after
# osrm-extract and is present in both healthy and stale builds (unlike .mldgr,
# which only exists in a completed MLD build).
OSRM_PREFIX="montana-latest.osrm"
if [ "$FORCE_REBUILD" -eq 0 ] && [ -f "${OSRM_PREFIX}.edges" ]; then
    if ! docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
            osrm-routed --algorithm mld --trial=1 "/data/${OSRM_PREFIX}" >/dev/null 2>&1; then
        echo "→ Existing OSRM artifacts are incompatible with the current image."
        echo "  Rebuilding from scratch (this re-downloads the map data)."
        FORCE_REBUILD=1
    fi
fi

if [ "$FORCE_REBUILD" -eq 1 ]; then
    echo "→ Removing stale OSRM artifacts..."
    rm -f montana-latest.osrm montana-latest.osrm.*
fi

# Extract road network
if [ ! -f "${OSRM_PREFIX}.edges" ]; then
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
# Guard on .mldgr (written by osrm-customize), NOT .cells - osrm-partition also
# writes .cells, so guarding on it would skip customization on every clean run
# and leave an unusable half-MLD dataset (no .mldgr/.datasource_names).
if [ ! -f "${OSRM_PREFIX}.mldgr" ]; then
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
