#!/usr/bin/env bash
#
# Preflight checks for the Docker stack (`make up`).
#
# Keeps the Makefile recipe tiny and checkable, and fails with a clear,
# actionable message instead of a confusing compose error.
#
# Checks, in order:
#   1. Docker engine is reachable
#   2. OSRM map data exists (volume-mounted prerequisite)
#   3. .env exists (copies .env.example if not)
#
# Exit non-zero with a readable reason on failure. Read-only apart from
# creating .env from .env.example when .env is absent.

set -euo pipefail

cd "$(dirname "$0")/.."

fail() {
    echo "ERROR: $1" >&2
    shift
    for line in "$@"; do
        echo "       $line" >&2
    done
    exit 1
}

# 1. Docker engine
if ! docker info >/dev/null 2>&1; then
    fail "Docker is not running." \
        "Start Docker Desktop (or the daemon) and retry."
fi

# 2. OSRM map data (MLD artifacts: partition + cells are files, not dirs).
# There is no bare "montana-latest.osrm" file; the base name is a prefix only.
OSRM_DIR="data/osrm"
OSRM_PREFIX="${OSRM_DIR}/montana-latest.osrm"
if [ ! -f "${OSRM_PREFIX}.partition" ] || [ ! -f "${OSRM_PREFIX}.cells" ]; then
    if [ -f "${OSRM_PREFIX}.hsgr" ]; then
        fail "OSRM data exists but looks like a CH build (found .hsgr, no .partition/.cells)." \
            "This stack runs osrm-routed --algorithm mld." \
            "Rebuild the MLD artifacts with 'make setup-osrm'."
    fi
    fail "OSRM map data missing in ${OSRM_DIR}/." \
        "Run 'make setup-osrm' once (~5 min, downloads Montana OSM data)."
fi

# 3. .env
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        echo "Note: no .env found - copying .env.example (fill in API keys as needed)."
        cp .env.example .env
    else
        echo "Warning: no .env and no .env.example - continuing with compose defaults."
    fi
fi

echo "Preflight OK: Docker reachable, OSRM data present, .env ready."
