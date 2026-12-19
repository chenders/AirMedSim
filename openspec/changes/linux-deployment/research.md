# Deployment research and evidence

Inspected 2026-12-16. This is source/configuration inspection and documentation
research, not a production build or live megadude audit. No SSH connection,
credential read, host install or live mutation was performed.

## AirMedSim source findings

| Evidence | Observation and implication |
| --- | --- |
| `docker-compose.yml`, `scripts/setup_osrm.sh`, `scripts/setup_osrm_region.sh` | Supported dev stack uses MLD routing and generated map data. Production must use matching preprocessing/runtime versions and algorithm; preserve datasets outside release cleanup. |
| `docker-compose.prod.yml` | Publishes 5432, 5000 and 8000 on unspecified interfaces; reserves host 80/443; uses CH instead of MLD, `./configs` instead of repository `config/`, `latest` images, fixed names/subnet and an OSRM wget probe. It is not a safe drop-in production deployment. Its comments about missing Dockerfiles are stale: both service Dockerfiles exist. |
| `web/backend/Dockerfile`, `web/backend/pyproject.toml` | Python 3.11 image conflicts with backend `^3.12`; exports with Poetry 2.1.3 without explicitly installing the export plugin; backend-only context cannot supply the local `../..` engine dependency. Production CMD does not run `db_bootstrap.py`. These are source-level build/start gaps, not claims of a build run. |
| `Dockerfile.backend`, root `pyproject.toml` | Alternative root Dockerfile uses Python 3.14, older Poetry CLI flags and a separate dependency path. Select one tested production packaging path instead of maintaining contradictory commands. |
| `web/frontend/Dockerfile`, `web/frontend/nginx.conf` | Static build exists, but non-root Nginx must be tested against PID/temp path permissions and listening port. Do not assume `USER nginx` alone makes the image runnable. |
| `.dockerignore` | Does not explicitly exclude `.env`/nested credentials. Root-context packaging must use a verified exclusion policy, including deploy-local state; nested build contexts need equivalent protection. |
| `web/backend/db_bootstrap.py`, `web/backend/alembic/versions/20251204_0002_add_hospital_location_geography.py` | Bootstrap recognizes empty/versioned/legacy table sets and refuses unknown partial schemas. Observed latest revision is `a1b2c3d4e5f6`; implementation must derive the head, not hardcode this observation. Migrations must run once before API traffic. |
| `web/backend/api.py`, `src/airmedsim/data/cms_hospitals.py` | Startup can load/geocode hospitals and write caches relative to the packaged engine; config/results paths are derived from the API file. Preserve repository shape and explicitly mount writable cache/results locations. Cold startup needs a seeded cache/data plan and must not silently trigger paid geocoding. |
| `web/backend/routers/health.py` | `/health/live` tests liveness; `/health/ready` tests DB access. `/health` can report HTTP 200 even with unavailable/degraded OSRM. Deployment acceptance must separately require a valid routing response. |
| `web/frontend/src/services/apiUrl.ts` | Standard ports select same origin; custom ports without `VITE_API_URL` fall back to hostname:9000. Custom ingress must supply/test the correct URL without accidentally baking localhost into public builds. |
| `web/backend/api.py`, `web/backend/routers/configs.py` | Inspected mutation routes have no auth dependency; CORS is not access control. Default to loopback. Remote ingress requires an explicit trusted-access boundary, not unauthenticated public exposure. |
| `.github/workflows/deploy.yml` | Build/validation workflow ends in a placeholder, not an actual deploy. Replace misleading success with artifact/validation semantics; do not attach a privileged host runner. |

Working tree at start: modified `web/frontend/vite.config.ts` and two untracked
fleet CSVs. They are owner work, not deployment inputs or part of this proposal.
Branch created from observed HEAD `8fa0b6616dd20e3d114776faa396cb9490eba813`:
`feat/linux-deploy-system`. No pull, push or commit was requested/performed.

## AnxietyWatch2: patterns to adopt, not code to clone

- `../AnxietyWatch2/deploy/README.md`: tracked units remove hand-edited host drift,
  but captured definitions alone do not prove deployed parity. It explicitly
  records stale binaries, permissions and misleading running status.
- `../AnxietyWatch2/deploy/vitals-console.service`: explicit account, paths,
  credentials and hardening. For AirMedSim, apply hardening to compatible helpers
  and containers; do not copy a native daemon sandbox onto Docker access blindly.
- `../AnxietyWatch2/crates/vitals-deploy/src/main.rs`: manifest hashes, observed
  state, explicit activation, a deployment lock, receipts and rollback boundaries.
  Adopt those principles with small Compose-oriented scripts rather than a new
  Rust deployment application.
- `../AnxietyWatch2/scripts/install-deploy-helper.sh`: source hash/architecture,
  owner/permission checks, recovery gate and atomic helper replacement.
- `../AnxietyWatch2/deploy/restore-verification/`: isolated restoration, scheduled
  verification and staleness checks. AirMedSim does not need to copy Pi-specific
  spool, Bluetooth, ARM64, pgBackRest or clinical-retention machinery.

## Primary-source best practices

Sources were fetched, not just inferred from search snippets.

1. [Docker: Compose in production](https://docs.docker.com/compose/how-tos/production/)
   recommends production-specific config, removing source-code bind mounts,
   appropriate restart policies and different ports/environment. Supports a
   separate production stack while preserving development.
2. [Docker: startup/shutdown order](https://docs.docker.com/compose/how-tos/startup-order/)
   distinguishes started from ready and supports health/completion dependencies.
   Use a completed migration job and bounded real readiness probes; ordering is
   not continuous dependency recovery.
3. [Docker: Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
   describes per-service file mounts under `/run/secrets` and image-specific
   `_FILE` conventions. Local Compose secrets are bind mounts, not an encrypted
   secret store. Host permissions and backend compatibility still matter.
4. [Docker: firewall behavior](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
   explicitly warns published ports bypass normal UFW processing. Avoid publishing
   internal services; do not promise UFW alone protects them or disable Docker's
   firewall rules globally.
5. [Docker: build best practices](https://docs.docker.com/build/building/best-practices/)
   covers multistage builds, small trusted bases, context exclusion, non-root users
   and digest pinning. Exact pins require a deliberate update/security process.
6. [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
   defines oneshot/RemainAfterExit semantics. A Compose boot wrapper can be active
   after its command exits; independent container/application status is required.
7. [PostgreSQL 16 backup approaches](https://www.postgresql.org/docs/16/backup.html)
   and [SQL dump](https://www.postgresql.org/docs/16/backup-dump.html) distinguish
   logical dumps, filesystem backups and continuous archiving. For an initial
   small single-host simulation deployment, custom-format logical dumps plus
   isolated restores are a bounded baseline, not PITR or zero-data-loss recovery.
8. [Google Maps API security](https://developers.google.com/maps/api-security-best-practices)
   recommends application/API restrictions and separate keys. A browser Maps key
   is visible by design; distinguish it from server geocoding credentials and set
   quotas. Creating keys, changing cloud policy or making paid calls requires
   separate authorization.

## Megadude evidence boundary

The requested host name is known only from the owner request. Linux distribution,
CPU architecture, Docker/Compose/systemd versions, available RAM/disk, active
services, existing proxy, ports, storage/backups, DNS and access restrictions have
not been inspected. No resource non-overlap or deploy readiness is claimed.
A separately authorized read-only host inventory is the next host diagnostic;
implementation can first be tested on disposable Linux infrastructure.
