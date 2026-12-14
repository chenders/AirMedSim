# Change: docker-stack-readiness-audit (retroactive)

## Why

The owner asked why README prerequisites listed Python/Node/Poetry if Docker
could run everything, and whether one compose/Make command could start and stop
the stack. An investigation answered that question before any product change.

## What was done (read-only)

Inspected (no product code edits in this change):

- `README.md` Quick Start (host Poetry/npm path; Docker described as optional OSRM)
- `docker-compose.yml` full stack: redis, postgres, osrm-montana, backend,
  frontend, nginx (ports 6380, 9004, 9001, 9002, 9003, 9000)
- `Makefile` targets: `docker-up`, `docker-down`, hybrid `dev` / `dev-stop`
- `web/backend/Dockerfile.dev`, `web/frontend/Dockerfile.dev`
- `scripts/setup_osrm.sh`, local `data/osrm/montana-latest.osrm.*` presence
- `.env.example`, nginx proxy to frontend/backend
- Backend startup path (DB init; no automatic `alembic upgrade` observed in
  Dockerfile.dev CMD)
- OSRM algorithm note: main compose used `osrm-routed --algorithm ch` while
  `docker-compose.osrm.yml` / setup script path used MLD artifacts; both
  `hsgr` and `partition`/`cells` files exist on disk

## Findings (summary)

1. Full-stack Docker already exists; README understates it.
2. `make docker-up` / `make docker-down` already wrap compose.
3. Remaining gaps for true one-command UX (not fixed here): env bootstrap,
   OSRM data first-time setup, OSRM algorithm consistency, migrations on boot,
   docs/Makefile cleanup of hybrid host `dev`.

## Non-goals

- Any implementation (see `docker-one-command-dev`)

## Status

**Complete** as investigation. No approval needed to “apply” further; apply is
N/A. Product work requires a separate approved change.
