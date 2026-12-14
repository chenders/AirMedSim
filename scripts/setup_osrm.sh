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

OSRM_IMAGE=ghcr.io/project-osrm/osrm-backend:latest
OSRM_PREFIX="montana-latest.osrm"

# Docker must work before anything is judged or touched: a daemon/pull failure
# must never be mistaken for incompatible data.
if ! docker info >/dev/null 2>&1; then
    echo "✗ Docker is not running; existing OSRM artifacts were not changed." >&2
    exit 1
fi
docker image inspect "$OSRM_IMAGE" >/dev/null 2>&1 || docker pull -q "$OSRM_IMAGE" >/dev/null

# Detect artifacts left by an older OSRM image. OSRM validates a fingerprint
# written at extract time; artifacts from a different build fail with
# "osrm_fingerprint.meta: Datatype size does not match file size". Such data is
# unusable by the current image and must be re-extracted, not merely re-used.
#
# Note: OSRM uses "montana-latest.osrm" purely as a filename PREFIX - there is
# no bare file by that name. Presence is checked via .edges (written by
# osrm-extract). `--trial=1` makes osrm-routed load the data and exit.
FORCE_REBUILD=0
if [ "${1:-}" = "--force" ]; then
    FORCE_REBUILD=1
    echo "→ --force: rebuilding OSRM data from the cached map extract"
fi

trial() {
    docker run --rm -v "${PWD}:/data" "$OSRM_IMAGE" \
        osrm-routed --algorithm mld --trial=1 "/data/${OSRM_PREFIX}" >/dev/null 2>&1
}

if [ "$FORCE_REBUILD" -eq 0 ] && [ -f "${OSRM_PREFIX}.edges" ]; then
    set +e; trial; rc=$?; set -e
    # 125-127 are `docker run` failures (daemon, mount, exec), not data verdicts.
    if [ "$rc" -ge 125 ] && [ "$rc" -le 127 ]; then
        echo "✗ Could not run the OSRM container (exit $rc); existing OSRM artifacts were not changed." >&2
        exit 1
    elif [ "$rc" -ne 0 ]; then
        echo "→ Existing OSRM artifacts are incompatible with the current image."
        echo "  Rebuilding from the cached map extract."
        FORCE_REBUILD=1
    fi
fi

# Stale artifacts are moved aside, not deleted, and restored if the rebuild
# fails, so a failed rebuild never leaves you worse off than before.
BACKUP=""
restore_backup() {
    if [ -n "$BACKUP" ] && [ -d "$BACKUP" ]; then
        echo "✗ Rebuild failed; restoring previous OSRM artifacts." >&2
        rm -f "${OSRM_PREFIX}".*
        mv "$BACKUP"/* . 2>/dev/null || true
        rmdir "$BACKUP"
    fi
}
# Back up whenever a re-extract will run (forced, stale, or .edges missing),
# so partial artifacts from an earlier run are never deleted unrecoverably.
if { [ "$FORCE_REBUILD" -eq 1 ] || [ ! -f "${OSRM_PREFIX}.edges" ]; } \
        && compgen -G "${OSRM_PREFIX}.*" >/dev/null; then
    BACKUP=".osrm-previous-$$"
    mkdir "$BACKUP"
    mv "${OSRM_PREFIX}".* "$BACKUP"/
    trap restore_backup EXIT
fi

# Extract road network. A fresh extract invalidates every downstream artifact,
# so partition/customize outputs from an older extract can never be mixed in.
if [ ! -f "${OSRM_PREFIX}.edges" ]; then
    echo "  [1/3] Extracting road network..."
    rm -f "${OSRM_PREFIX}.partition" "${OSRM_PREFIX}.cells" "${OSRM_PREFIX}.mldgr"
    docker run --rm -v "${PWD}:/data" "$OSRM_IMAGE" \
        osrm-extract -p /opt/car.lua /data/montana-latest.osm.pbf
    echo "  ✓ Extraction complete"
else
    echo "  ✓ Road network already extracted"
fi

# Partition the graph (MLD - Multi-Level Dijkstra)
# .partition and .cells are both written by osrm-partition; re-partitioning
# invalidates the customized graph.
if [ ! -f "${OSRM_PREFIX}.partition" ] || [ ! -f "${OSRM_PREFIX}.cells" ]; then
    rm -f "${OSRM_PREFIX}.mldgr"
    echo "  [2/3] Partitioning graph..."
    docker run --rm -v "${PWD}:/data" "$OSRM_IMAGE" \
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
    docker run --rm -v "${PWD}:/data" "$OSRM_IMAGE" \
        osrm-customize /data/montana-latest.osrm
    echo "  ✓ Customization complete"
else
    echo "  ✓ Graph already customized"
fi

# Validate the finished dataset before discarding the previous one.
trial || { echo "✗ Built dataset failed validation." >&2; exit 1; }
if [ -n "$BACKUP" ]; then
    trap - EXIT
    rm -rf "$BACKUP"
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
