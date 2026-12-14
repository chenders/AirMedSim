# Tasks — docker-one-command-dev

**APPLIED 2026-12-14.** Owner authorized with "i approve of whatever needs to be
done to get this work were talking about done".

## Implementation queue — done 2026-12-14

- [x] 1. **Makefile simple up/down** — `make up` / `make down` / `make status` /
  `make logs`; `docker-up`/`docker-down` kept as aliases; preflight extracted to
  `scripts/docker_preflight.sh`; hybrid `dev` labelled and cross-referenced
- [x] 2. **OSRM algorithm + setup messaging** — main compose now uses
  `--algorithm mld` (matches MLD artifacts built by `osrm-partition`/
  `osrm-customize`); `scripts/setup_osrm_region.sh` guidance updated ch → mld
- [x] 3. **Backend migrate-on-start** — `Dockerfile.dev` entrypoint runs
  `alembic upgrade head` (idempotent) before uvicorn
- [x] 4. **README + dev docs Docker-first** — `README.md`, `docs/DEVELOPMENT.md`,
  `web/README.md` lead with `make up`; host toolchain moved under local dev
- [x] 5. **Smoke** — **done 2026-12-14** against a live stack. All 6 containers
  healthy; `:9000`, `:9003`, `:9002/docs`, `/api/hospitals`, `/health` all 200;
  OSRM routes Helena→Missoula at 182.3 km / 119 min; DB has 63 hospitals at
  alembic head `c84ec57ccc90`.

## Verification performed

- `make -n up`, `make -n down`, `make -n status`, `make -n logs`, `make -n dev`
  all parse and expand (exit 0)
- `bash -n scripts/docker_preflight.sh` clean; `shellcheck` clean
- `docker compose config` validated the OSRM algorithm change
- End-to-end: `make down` → `make up` → all containers healthy → endpoints 200
  → OSRM routing OK → migrations stamped and applied

## Defects found and fixed during the smoke test

These were **pre-existing**, exposed (not caused) by this change:

1. **Backend crash-looped on migrations.** `sql/init.sql` creates the tables on
   a fresh Postgres volume but leaves no `alembic_version`, so
   `alembic upgrade head` retried `CREATE TABLE hospitals` →
   `DuplicateTable`. Fixed with a baseline `alembic stamp daa1bdfee09a` in the
   entrypoint when no version is recorded.
2. **`setup_osrm.sh` could never repair stale data.** Guarded rebuilds on
   artifact presence, so a build produced by an older image was silently reused
   and OSRM crashed with `osrm_fingerprint.meta: Datatype size does not match`.
   Added an `osrm-routed --trial=1` compatibility probe plus `--force`.
3. **`osrm-customize` was skipped on every clean run.** Its guard tested
   `.cells`, which `osrm-partition` *also* writes, so customization never ran
   and `.mldgr`/`.datasource_names` were never produced. Guard moved to
   `.mldgr` (in both `setup_osrm.sh` and `setup_osrm_region.sh`).
4. **OSRM healthcheck could never pass.** The image has no `wget`/`curl`
   (`exit 127`), and `/health` is not an OSRM route (it 400s as a malformed
   route request). Replaced with a bash `/dev/tcp` port probe in both
   `docker-compose.yml` and `docker-compose.osrm.yml`.

Local build artifacts: `data/osrm/` was re-extracted from a freshly downloaded
Montana PBF (~102 MB). That directory is gitignored.

## Gate checklist

- [x] G-APPROVE — owner approved this proposal (2026-12-14)
- [x] G-APPLY — owner authorized the work (2026-12-14)
