# Linux deployment

## Why

AirMedSim needs a reproducible, recoverable deployment on Linux, ultimately on
megadude. Its development stack works, but the existing production configuration
is not a verified deployment path; AnxietyWatch2 demonstrates useful declarative
units, explicit activation gates, artifact manifests and recovery verification.

## Status and authorization

T2 proposal, created at the owner's request on 2026-12-16. Research, a feature
branch and these planning artifacts are authorized. The owner approved the spec
and requested implementation through review and merge on 2026-12-17; **G1 is cleared**. Installing on or changing megadude is a separate T3 gate;
this proposal does not authorize deployment, credential provisioning, DNS changes,
firewall changes or paid API calls.

## What Changes

- Add a cohesive `deploy/` operator interface for prepare, read-only preflight,
  explicit apply, status, logs, stop, rollback, backup and isolated restore checks.
- Retain Docker Compose for PostgreSQL/PostGIS, OSRM, the packaged API and static
  frontend. Add a production-only stack, not development bind mounts or reload.
- Build from an identified clean commit; promote checksum-verified release bundles
  and exact image identities, with bounded readiness checks and deployment receipts.
- Add tracked systemd units for boot reconciliation and backup/verification timers;
  a running unit alone is not application acceptance evidence.
- Publish only a configurable loopback ingress by default. Use a verified external
  TLS/access-control proxy for remote access; do not silently take host ports 80/443.
- Persist database, caches, results and versioned OSRM data outside release trees.
  Gate migrations and separate application rollback from database recovery.
- Repair or retire conflicting legacy production files and the placeholder deploy
  workflow within this scope. Preserve `make up` / `make down` development behavior.
- Document Linux prerequisites, first install, upgrades, recovery, credential/key
  handling, host coexistence, and explicit megadude acceptance evidence.

## Capabilities

### New Capabilities

- `linux-deployment`: reproducible release lifecycle, private ingress, startup,
  diagnostics and host acceptance.
- `deployment-recovery`: persistent-state protection, backups, isolated restore
  verification and schema-aware rollback.

### Modified Capabilities

None. `openspec list --specs` reports no living specs. The archived
`docker-one-command-dev` change remains the development compatibility baseline.

## Impact

Planned additions under `deploy/`, deployment tests and documentation. Expected
integration edits include production Compose/Dockerfiles, `.dockerignore`,
`Makefile`, `README.md` and `.github/workflows/deploy.yml`. Deployment-related
backend dependency/path/bootstrap corrections are included where required to
package the current application; unrelated API or simulation refactors are not.
Exact image digests and host sizing will be selected and tested during implementation.

## Non-goals

Kubernetes, multi-host orchestration, HA/PITR claims, clinical/PHI hosting,
automatic deployment on push, a new application authentication system, a privileged
self-hosted CI runner, global Docker/firewall reconfiguration, deployment of
AnxietyWatch2, or broad repair of unrelated simulation/API defects. No zero-downtime
claim: upgrades can interrupt synchronous simulations and require a maintenance window.

## Completion criteria

1. Production images build from a clean checkout with locked dependencies and
   include engine code, configs, migrations and PDF runtime libraries.
2. Linux disposable-environment tests demonstrate fresh install, restart/reboot,
   upgrade, failed preflight/readiness, concurrent-apply refusal, data retention,
   compatible rollback and isolated backup restore.
3. Resolved production configuration publishes no database, API or OSRM host port;
   only the chosen loopback ingress is published by default.
4. Scripts pass syntax/static checks and negative-path regression tests; development
   checks still pass, with unrelated baseline failures recorded accurately.
5. Operator docs distinguish planned features from verified evidence. Independent
   PR review has no unresolved in-scope P1/P2 findings and records the exact head.
6. Repository delivery and live acceptance are separate: megadude stays explicitly
   unverified until host prerequisites and a separately authorized T3 rehearsal,
   reboot/readiness check and recovery exercise have passed.

## Research

See [research.md](research.md) for source evidence and [design.md](design.md) for
recommended architecture, alternatives and host-specific decisions.
