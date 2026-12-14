#!/bin/bash
# Script to download and prepare OSRM data for any US state
# Usage: ./setup_osrm_region.sh <state_code>
# Example: ./setup_osrm_region.sh PA

set -e

# Map state codes to Geofabrik names
declare -A STATE_NAMES=(
    ["AL"]="alabama" ["AK"]="alaska" ["AZ"]="arizona" ["AR"]="arkansas"
    ["CA"]="california" ["CO"]="colorado" ["CT"]="connecticut" ["DE"]="delaware"
    ["FL"]="florida" ["GA"]="georgia" ["HI"]="hawaii" ["ID"]="idaho"
    ["IL"]="illinois" ["IN"]="indiana" ["IA"]="iowa" ["KS"]="kansas"
    ["KY"]="kentucky" ["LA"]="louisiana" ["ME"]="maine" ["MD"]="maryland"
    ["MA"]="massachusetts" ["MI"]="michigan" ["MN"]="minnesota" ["MS"]="mississippi"
    ["MO"]="missouri" ["MT"]="montana" ["NE"]="nebraska" ["NV"]="nevada"
    ["NH"]="new-hampshire" ["NJ"]="new-jersey" ["NM"]="new-mexico" ["NY"]="new-york"
    ["NC"]="north-carolina" ["ND"]="north-dakota" ["OH"]="ohio" ["OK"]="oklahoma"
    ["OR"]="oregon" ["PA"]="pennsylvania" ["RI"]="rhode-island" ["SC"]="south-carolina"
    ["SD"]="south-dakota" ["TN"]="tennessee" ["TX"]="texas" ["UT"]="utah"
    ["VT"]="vermont" ["VA"]="virginia" ["WA"]="washington" ["WV"]="west-virginia"
    ["WI"]="wisconsin" ["WY"]="wyoming" ["DC"]="district-of-columbia"
)

if [ -z "$1" ]; then
    echo "Usage: $0 <STATE_CODE>"
    echo "Example: $0 PA"
    echo ""
    echo "Available states:"
    echo "  ${!STATE_NAMES[*]}" | tr ' ' '\n' | sort | tr '\n' ' '
    echo ""
    exit 1
fi

STATE_CODE=$(echo "$1" | tr '[:lower:]' '[:upper:]')
STATE_NAME="${STATE_NAMES[$STATE_CODE]}"

if [ -z "$STATE_NAME" ]; then
    echo "Error: Unknown state code '$STATE_CODE'"
    exit 1
fi

echo "========================================="
echo "OSRM Setup for AirMedSim - ${STATE_NAME^}"
echo "========================================="
echo ""

# Create data directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
DATA_DIR="${PROJECT_DIR}/data/osrm"

mkdir -p "$DATA_DIR"
cd "$DATA_DIR"

OSM_FILE="${STATE_NAME}-latest.osm.pbf"
OSRM_FILE="${STATE_NAME}-latest.osrm"

# Check if state OSM data already exists
# OSRM_FILE is only a filename PREFIX (no bare file exists); .edges is written
# by osrm-extract and marks a completed extraction. The PBF is deleted after a
# successful build, so it is only (re)downloaded when extraction is needed.
if [ -f "${OSRM_FILE}.edges" ]; then
    echo "✓ ${STATE_NAME^} road network already extracted"
else
    if [ -f "$OSM_FILE" ]; then
        echo "✓ ${STATE_NAME^} OSM data already downloaded"
    else
        echo "→ Downloading ${STATE_NAME^} OSM data from Geofabrik..."
        curl -fL "https://download.geofabrik.de/north-america/us/${STATE_NAME}-latest.osm.pbf" \
             -o "$OSM_FILE"
        echo "✓ Downloaded ${STATE_NAME^} OSM data ($(du -h "$OSM_FILE" | cut -f1))"
    fi

    echo ""
    echo "→ Processing OSM data for OSRM..."
    echo "  This may take several minutes depending on state size..."
    echo ""

    # A fresh extract invalidates every downstream artifact, so a partition or
    # customized graph from an older map generation can never be mixed in.
    rm -f "${OSRM_FILE}.partition" "${OSRM_FILE}.cells" "${OSRM_FILE}.mldgr"
    echo "  [1/3] Extracting road network..."
    docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
        osrm-extract -p /opt/car.lua "/data/$OSM_FILE"
    echo "  ✓ Extraction complete"
fi

# Partition the graph (MLD - Multi-Level Dijkstra)
# .partition and .cells are both written by osrm-partition; re-partitioning
# invalidates the customized graph.
if [ ! -f "${OSRM_FILE}.partition" ] || [ ! -f "${OSRM_FILE}.cells" ]; then
    rm -f "${OSRM_FILE}.mldgr"
    echo "  [2/3] Partitioning graph..."
    docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
        osrm-partition "/data/$OSRM_FILE"
    echo "  ✓ Partitioning complete"
else
    echo "  ✓ Graph already partitioned"
fi

# Customize the graph
# Guard on .mldgr (written by osrm-customize), NOT .cells - osrm-partition also
# writes .cells, so guarding on it would skip customization on every clean run
# and leave an unusable half-MLD dataset (no .mldgr/.datasource_names).
if [ ! -f "${OSRM_FILE}.mldgr" ]; then
    echo "  [3/3] Customizing graph..."
    docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
        osrm-customize "/data/$OSRM_FILE"
    echo "  ✓ Customization complete"
else
    echo "  ✓ Graph already customized"
fi

# Validate the finished dataset before deleting the source map: a dataset that
# osrm-routed cannot load must never be reported as complete.
set +e
docker run --rm -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend:latest \
    osrm-routed --algorithm mld --trial=1 "/data/$OSRM_FILE" >/dev/null 2>&1
rc=$?
set -e
# 125-127 are `docker run` failures (daemon, mount, exec), not a data verdict.
if [ "$rc" -ge 125 ] && [ "$rc" -le 127 ]; then
    echo "✗ Could not run the OSRM container to validate ${OSRM_FILE} (docker exit $rc)." >&2
    echo "  The dataset was not judged; fix Docker and re-run this script." >&2
    exit 1
elif [ "$rc" -ne 0 ]; then
    echo "✗ ${OSRM_FILE} failed validation (osrm-routed --trial=1)." >&2
    echo "  Remove ${OSRM_FILE}.* and re-run this script to rebuild from scratch." >&2
    exit 1
fi
echo "  ✓ Dataset validated"

echo ""
echo "→ Cleaning up to save disk space..."
# Remove the original OSM PBF file (no longer needed after processing)
if [ -f "$OSM_FILE" ]; then
    OSM_SIZE=$(du -h "$OSM_FILE" | cut -f1)
    rm -f "$OSM_FILE"
    echo "  ✓ Removed $OSM_FILE (saved ${OSM_SIZE})"
fi

# Calculate final size
FINAL_SIZE=$(du -sh . | cut -f1)
echo "  ✓ Final OSRM data size: ${FINAL_SIZE}"

echo ""
echo "========================================="
echo "✓ OSRM Setup Complete for ${STATE_NAME^}!"
echo "========================================="
echo ""
echo "To use this data, update your docker-compose.yml to use:"
echo "  command: osrm-routed --algorithm mld /data/${STATE_NAME}-latest.osrm"
echo ""
echo "Or create a docker-compose.osrm-${STATE_CODE,,}.yml with the appropriate config."
echo ""
echo "Then update your simulation config's routing section:"
echo "  routing:"
echo "    method: osrm"
echo "    osrm_host: http://osrm-${STATE_NAME}:5000  # Use Docker service name for Docker setups"
echo "    # Or use http://localhost:9001 for non-Docker setups"
echo ""
