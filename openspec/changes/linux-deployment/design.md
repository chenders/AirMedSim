# Design: Linux deployment

## Decision 1: Compose payload, systemd lifecycle, small operator scripts

Keep the supported stack rather than translate it into native Python/Node units.
Use `deploy/compose.yml` as the canonical production definition, packaged in a
release. A tracked `deploy/systemd/airmedsim.service` reconciles the current release
at boot with bounded `compose up --wait`, no build, pull or migration on reboot;
Compose restart policies recover individual processes. Stop preserves volumes.
Unit state is lifecycle evidence only; status checks containers and real probes.
The unit/helper runtime paths will be explicit, not `$HOME` expansion.

Proposed entry point: `deploy/airmedsim-deploy` (new, not an existing command),
with `prepare`, `preflight`, `apply`, `status`, `logs`, `stop`, `rollback`, `backup`
and `verify-restore`. Prefer shell plus Python standard library for structured
manifests/tests; no new deployment framework. `preflight` is read-only: no pulls,
containers, file writes, migrations or restarts. `prepare` is explicitly mutating
local work: builds/loads a bundle, never activates it. `apply` requires explicit
confirmation and a single host lock; remote execution is not implicit.

Alternatives: native units duplicate dependency/setup behavior; Kubernetes adds
unjustified single-host complexity; copying AnxietyWatch2's Rust/ARM64 helper
couples us to a different runtime. Raw `compose up --build` on a mutable checkout
has inadequate provenance and rollback boundaries.

## Decision 2: immutable releases with explicit state roots

Proposed layout, subject to host approval:

- `/opt/airmedsim/releases/<commit>-<bundle-id>/`: root-owned, immutable Compose,
  config, scripts and release manifest; exact OCI image IDs/digests.
- `/opt/airmedsim/current`: atomic pointer to the accepted release.
- `/etc/airmedsim/`: non-secret configuration and restricted secret files.
- `/var/lib/airmedsim/`: persistent database, CMS/cache/results, deployment receipts
  and versioned OSRM datasets; state never lives under a release.
- Operator-selected backup location, preferably encrypted/off-host; local-only
  backup is explicitly not protection from loss of megadude.

Bundle identifies clean source commit, architecture, image identities, payload
hashes, expected schema head and OSRM dataset/preprocessor identity. Builds use
locked dependencies, matching Python support, root context with deliberate
exclusions, packaged `src/`, `config/`, backend migrations and PDF libraries.
Choose one canonical production Dockerfile path; retire or redirect contradictory
ones. No source binds, dev reload, anonymous mutable dependency directories or
runtime `latest` tags. Offline promotion can use checksummed image archives;
registry delivery is optional and must resolve exact digests before apply.

Preserve the source-relative paths currently used for cache/config/results by
packaging the repository shape and mounting state at the matching locations.
Mount OSRM read-only; preparation generates a new versioned dataset outside the
active tree using the pinned runtime and MLD. Never preprocess in boot/apply or
run destructive cleanup over a mounted dataset.

## Decision 3: private ingress, optional verified external proxy

Internal database/API/OSRM ports are not published. A single non-root-capable
static/proxy container exposes a configurable loopback high port; no fixed
container names or custom subnet. Compose project name and external state
identities are explicit and stable across releases. No Docker socket, privileged
monitoring container or host networking is granted to application containers.

Default ingress remains local. Remote LAN/VPN/public access uses an existing or
separately approved TLS/access-control proxy. Do not install Caddy or seize 80/443
without inventory. Publicly exposing the application's unauthenticated mutations
is not acceptable; TLS alone does not supply authorization. No new auth API in
this change. If the host proxy cannot provide the chosen access boundary, live
remote delivery remains blocked and the owner selects a follow-up.

Serve SPA, `/api/`, `/health/live`, `/health/ready` and diagnostic docs intentionally.
Use exact same-origin behavior on standard ports. For custom-port access, set and
test the current `VITE_API_URL` contract (including loopback) or propose a narrowly
scoped same-origin correction before implementing it. Validate routing so the SPA
fallback cannot make an API/probe failure look like HTTP 200.

Database password uses the Postgres `_FILE` convention. Backend secrets require a
small startup adapter to read files and construct/escape the existing
`DATABASE_URL` contract; never print it or write it into release manifests.
Compose file secrets are not encrypted-at-rest storage. Validate host ownership,
container readability and modes; no secret `config` output in logs. Browser Maps
key is public build input with website/API restrictions, not a server secret.
Keep separate server credentials and optional monitoring off by default.

## Decision 4: migration and acceptance are explicit transactions

Apply: read-only preflight -> acquire lock/recheck -> validate bundle/state/backup
-> stage artifacts -> start DB/OSRM -> run exactly one `db_bootstrap.py` migration
job -> start API/proxy -> bounded readiness and smoke checks -> commit current
pointer and receipt. Do not accept unknown partial schemas or upgrade the database
engine major automatically. A reboot never repeats migrations. Fresh install has
no previous DB to back up; record that exception, never fake backup evidence.
Existing schema upgrades require a recent verified backup and explicit schema
compatibility decision before traffic changes.

Acceptance checks DB-backed readiness and an OSRM route HTTP response plus valid
JSON route code/data. `/health` status alone is insufficient. Test frontend assets,
API config retrieval, PDF runtime imports/rendering, and a small synthetic simulation
in disposable tests. Production status is read-only: it does not run paid API
calls or create simulations. Provide an explicit seed/cache preparation step to
avoid cold boot downloading/geocoding unexpectedly. Bound waits and timeouts;
select worker count and connection budgets using tested host resources rather
than treating four workers as universally correct. Synchronous simulations impose
a documented maintenance/drain limitation; no new queue architecture here.

Failure before migration leaves the active release untouched. Failure after a
schema change records the actual phase and schema; automatically restart the prior
application only if compatibility was established in advance. Otherwise stop and
report recovery required. Deployment is not an atomic database rollback.

## Decision 5: recovery is proved, not inferred

Custom-format logical dumps plus necessary global-role metadata and a manifest
capture schema/release identity. Write to temporary files and rename only after
success; never call a partial dump valid. Protect backup credentials/material and
support an explicit off-host copy destination with success/freshness evidence.
A timer runs backup; a separate timer restores into a disposable PostGIS instance
with distinct project, state and networking, verifies schema and representative
records, removes only its own resources, and records evidence. Verify identity
before any destructive restore/cleanup. No arbitrary test isolation bypass.

Application rollback chooses a verified existing release and checks current
schema compatibility; no implicit Alembic downgrade or backup restore. Restoring
a database is separately authorized, can discard post-backup writes and is not
part of routine rollback. Initial target: daily backups, warning after 26 hours,
weekly isolated verification, warning after 8 days. These are proposed operating
thresholds, not a recovery SLA. Owner must choose retention/off-host destination,
acceptable data loss and downtime before first live acceptance. Defer PITR until
data value/volume justifies it; do not claim dump-only recovery is universal.

## Integration and migration path

Preserve development commands/config. Redirect the legacy production Compose
entry to the supported deploy path or retire it with clear migration docs;
identify legacy production volumes before any host switch, never auto-adopt/delete.
Change the placeholder CI deploy job into explicit validation/artifact preparation,
not a fake live deployment. No shared runner/credential changes. Tests run with
unique project/state identifiers and cleanup restricted to those identifiers.

## Risks and unresolved host choices

Megadude inventory is outstanding: distribution/architecture, supported Docker
Compose features and systemd, proxy/access boundary, free ports/disk/RAM, existing
state, filesystem mounts and backup destination. Do not fabricate minimum versions
or resource claims: implementation will record tested versions and preflight
checks. Container hardening must be tested for PostGIS/OSRM/Nginx and writable
paths; a Docker-capable operator has effectively root-level authority. Preserve
private source/credentials and prevent untrusted CI from acquiring that authority.

## Gates

- **G1 owner approval/apply:** implementation tasks are blocked until approved.
- **G2 host inventory/decisions:** explicitly authorized read-only inventory and
  owner choices for access, directories, coexistence and recovery targets.
- **G3 specific T3 install/deploy:** separate authorization before host writes,
  service activation, live migrations, DNS/firewall or secret changes.
- **G4 review/CI:** independent scoped PR review and required checks before merge.

Local implementation/testing follows G1 without requiring G2/G3. No production
acceptance claim until the separately authorized host exercises pass.
