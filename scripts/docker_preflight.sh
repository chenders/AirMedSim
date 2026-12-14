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

# 2. OSRM map data. The base name is a filename prefix only (no bare file).
# A usable MLD dataset needs the extract (.edges), the partition (.partition,
# .cells) AND the customization (.mldgr); partition alone is not servable.
OSRM_DIR="data/osrm"
OSRM_PREFIX="${OSRM_DIR}/montana-latest.osrm"
missing=""
for ext in edges partition cells mldgr; do
    [ -f "${OSRM_PREFIX}.${ext}" ] || missing="${missing} .${ext}"
done
if [ -n "$missing" ]; then
    if [ -f "${OSRM_PREFIX}.edges" ]; then
        fail "OSRM data in ${OSRM_DIR}/ is incomplete (missing:${missing})." \
            "Run 'make setup-osrm' to finish or rebuild it."
    fi
    fail "OSRM map data missing in ${OSRM_DIR}/." \
        "Run 'make setup-osrm' once (~5 min, downloads Montana OSM data)."
fi

# Complete-looking data can still be from an incompatible OSRM build (the
# fingerprint check fails at load). Probe it the way the container will load it.
set +e
docker run --rm -v "${PWD}/${OSRM_DIR}:/data" ghcr.io/project-osrm/osrm-backend:latest \
    osrm-routed --algorithm mld --trial=1 /data/montana-latest.osrm >/dev/null 2>&1
rc=$?
set -e
if [ "$rc" -ge 125 ] && [ "$rc" -le 127 ]; then
    fail "Could not run the OSRM image to validate map data (docker exit $rc)."
elif [ "$rc" -ne 0 ]; then
    fail "OSRM map data in ${OSRM_DIR}/ is incompatible with the current OSRM image." \
        "Run 'make setup-osrm' (it detects this and rebuilds from the cached map)."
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

# 4. Google Maps key: the frontend map cannot load without one. Warn, do not
# fail - the API and simulation still work.
# Compose gives an exported shell variable (even an empty one) precedence over
# .env; strip quotes.
key="${GOOGLE_MAPS_API_KEY-$(sed -n 's/^GOOGLE_MAPS_API_KEY=//p' .env 2>/dev/null | tail -n 1)}"
key="${key//\"/}"
key="${key//\'/}"
case "$key" in ""|your_api_key_here|your_google_maps_api_key_here|your_real_key) placeholder=1 ;; *) placeholder=0 ;; esac
if [ "$placeholder" -eq 1 ]; then
    echo "Warning: GOOGLE_MAPS_API_KEY is not set in .env - the map UI will show an"
    echo "         error until you add a valid key and re-run 'make up'."
fi

echo "Preflight OK: Docker reachable, OSRM data complete, .env ready."
