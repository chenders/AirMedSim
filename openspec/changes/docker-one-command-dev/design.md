# Design — docker-one-command-dev

## Decisions (proposed; adjustable on approval)

### D1. Make as the operator UX

Expose `make up` / `make down` as primary; implement via `docker compose`.
Keep `docker-up` / `docker-down` as aliases for muscle memory.

**Alt:** Document only `docker compose up -d`. Rejected for owner request to
keep a simple Makefile.

### D2. OSRM data is a prerequisite step, not baked into the image

Map data stays volume-mounted from `data/osrm/` (gitignored). `make up` should
fail with a clear message or offer `make setup-osrm` rather than downloading
silently every time.

### D3. Algorithm match

`scripts/setup_osrm.sh` builds MLD (`partition` / `customize`). Default compose
service should use `osrm-routed --algorithm mld` unless we standardize on CH
and change the setup script. Prefer matching the setup script (MLD).

### D4. Migrations on start

Dev backend entrypoint: `alembic upgrade head` then uvicorn. Accept slightly
slower start for correct empty-volume behavior.

### D5. No product code change without G-APPLY

This design is not authorization to edit files.
