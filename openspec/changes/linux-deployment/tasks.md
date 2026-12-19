# Implementation tasks

G1 owner approval/apply is cleared by the owner's request to implement, review
and merge. Repository implementation and local rehearsal are underway. G2/G3
still block megadude inventory/activation. Task checkboxes mean the deliverable
exists; outstanding host/hosted acceptance is recorded below, not implied by them.

## Implementation evidence and remaining acceptance

- Production backend/frontend images built locally; API/engine/Alembic imports and
  an application `generate_executive_report` PDF render pass. Deployment safety
  tests: **15 passing**.
- Disposable Docker Desktop Linux/arm64 with pinned amd64 Debian PostGIS passes
  failed-first-install reconciliation, fresh install, DB/OSRM/SPA/API readiness,
  simulation routing through the packaged `osrm-montana` hostname, a report render,
  a punctuation-bearing credential, backup/isolated restore, stop/boot,
  same-schema upgrade/rollback and representative simulation record retention.
- Independent review round 1 (`openai-codex/gpt-6.1-sol`, high) found seven P2
  defects against head `1f580bf`; all seven are fixed with regression coverage:
  container-readable credential ownership enforced on Linux, CI unit `ExecStop`
  substitution, `web/backend/reports` packaged, root-relative SPA API base,
  `osrm-montana` network alias, Alembic percent-escape interpolation, and a
  guarded failed-first-install diagnostic/reconciliation path.
- Alpine PostGIS under local emulation repeatedly killed pg_restore (exit 137);
  no claim of root cause. Pinned Debian PostGIS succeeds.
- True Linux systemd reboot, native amd64 and megadude are not yet accepted.
  Hosted Linux workflow provides further evidence but is not live deployment.
- No SSH, credential provisioning, DNS/firewall changes or live deployment occurred.
  Full cache/data procurement and legacy-state adoption remain explicit operators'
  responsibilities, not hidden network calls inside apply.
- Independent review and hosted checks are required before merge.

## 0. Proposal preparation

- [x] 0.1 Inspect AirMedSim and AnxietyWatch2 source, research primary documentation,
  create branch and proposal/spec/design artifacts.
  Reads: `research.md` evidence table and cited sources.
  Do: record source observations separately from host/build evidence.
  Verify: `openspec validate linux-deployment --strict --no-interactive`.

## 1. Canonical production packaging

- [x] 1.1 Build production images with locked dependencies and complete application.
  Reads: root/backend Poetry files and Dockerfiles, frontend Dockerfile/Nginx,
  `.dockerignore`, `web/backend/api.py`, CMS loader, migration bootstrap.
  Do: select canonical root-context backend packaging with Python 3.12-compatible
  dependencies, engine/config/migrations and PDF libraries; test non-root writable
  paths; protect all build contexts from credentials; resolve frontend custom-port
  API behavior. Include a seed/cache path that avoids unapproved paid calls.
  Verify: build from a clean temporary checkout; import API/engine/Alembic/PDF
  modules in images; render a synthetic PDF; inspect image/context for secret
  fixtures; serve SPA/assets as non-root. Record actual commands/image identities.

- [x] 1.2 Add canonical production Compose and explicit configuration examples.
  Reads: both Compose files, `nginx.prod.conf`, OSRM setup scripts and design.
  Do: add `deploy/compose.yml`, private loopback ingress, internal DB/API/OSRM,
  persistent state mounts, versioned MLD datasets, completed migration dependency,
  bounded probes, tested limits/restart/log rotation and minimal privileges.
  No fixed subnet/names, dev binds or privileged monitoring default. Pin images.
  Verify: resolved config tests assert exact published ports, mounts, image IDs
  and forbidden privileges; fresh-volume start with prepared synthetic/cache data;
  valid OSRM route and DB readiness. Never print secret-expanded configuration.

## 2. Guarded release lifecycle

- [x] 2.1 Add operator interface, manifest and dry-run safety tests.
  Reads: design, AnxietyWatch2 manifest/activation source and install helper.
  Do: implement planned `deploy/airmedsim-deploy` commands, clean-commit prepare,
  payload hashes/architecture, read-only preflight, positive state identity,
  explicit apply confirmation, lock, bounded acceptance and atomic receipts/current
  pointer. Reject invalid paths/symlinks and mismatched artifacts. Recheck after lock.
  Verify: planned `bash -n deploy/airmedsim-deploy`; ShellCheck for shell files;
  planned `python3 -m unittest discover -s deploy/tests`; tests prove preflight has
  no mutation and cover dirty source, hash mismatch, wrong architecture, secret
  redaction, missing ports/data/credentials, concurrent apply and failed readiness.

- [x] 2.2 Add boot lifecycle units and safe upgrade/rollback semantics.
  Reads: systemd documentation, current health routes, bootstrap and design.
  Do: tracked unit/install helper, explicit runtime paths, boot without build/pull/
  migration, state-preserving stop, schema-aware rollback and accurate status/logs.
  Apply once-only migration and fresh-install/upgrade backup distinction. Record
  failure phases; do not infer rollback after an incompatible migration.
  Verify: `systemd-analyze verify` on rendered units in disposable Linux; run fresh
  install, restart/reboot, compatible upgrade/rollback, incompatible-schema refusal,
  API-success/OSRM-failure and failed-candidate scenarios; confirm state retention.

## 3. Backup and recovery

- [x] 3.1 Add protected backups and isolated restore verification with timers.
  Reads: PostgreSQL 16 backup docs, AnxietyWatch2 restore verification, design.
  Do: atomic custom-format dump/global metadata, backup manifest, explicit off-host
  copy/freshness, isolated PostGIS restore with positive resource identity checks,
  representative schema/data verification, restricted cleanup and scheduled units.
  Document configurable retention/RPO/RTO and no PITR/zero-loss claim.
  Verify: isolated data round-trip; interrupted dump leaves no valid receipt;
  unavailable off-host target/stale verification fail; active-target/symlink/unknown
  identity tests refuse before writes; cleanup touches only verified test resources.

## 4. Integration and repository delivery

- [x] 4.1 Integrate operator docs/Makefile and truthful CI artifacts.
  Reads: `Makefile`, `README.md`, `.github/workflows/deploy.yml`, archived dev spec.
  Do: add deploy runbook/examples, first-install/upgrade/recovery instructions,
  minimum tested tooling, optional external proxy/access-control seam, key handling,
  host coexistence and explicit T3 gates. Retire/redirect contradictory production
  files. Replace placeholder live success with validation/artifact preparation;
  do not install runners or trigger live deployment.
  Verify: documented commands tested on disposable Linux; deploy checks wired into
  CI; existing development startup/shutdown and relevant regression suites pass;
  record unrelated pre-existing failures without masking them.

- [ ] 4.2 Perform independent scoped PR review and record merge evidence.
  Reads: actual complete final diff, owner review rules, live PR head and checks.
  Do: authorized independent reviewer with verified non-Anthropic model/tool/host;
  fix in-scope P1/P2 findings, rerun after material fixes, comment with provider/model,
  reasoning and exact reviewed head. Do not merge an unreviewed changed head.
  Verify: review has no unresolved in-scope P1/P2; required hosted checks pass;
  evidence comment SHA equals final PR head. Merge only within owner authority.

## 5. Megadude acceptance — separate live gates

- [ ] 5.1 Obtain and record host inventory and deployment choices.
  **BLOCKED: G2 authorized read-only host inventory + owner decisions.**
  Reads: actual megadude OS/architecture/tool versions, services, ports, mounts,
  RAM/disk, existing state/proxy and backup capability after access is authorized.
  Do: record exact verified prerequisites, choose paths/access boundary/retention/
  off-host backup/RPO/RTO and classify shared-resource overlap. No host writes.
  Verify: signed-off inventory and read-only deploy preflight on the target.

- [ ] 5.2 Install and rehearse on megadude only with specific authorization.
  **BLOCKED: G3 explicit T3 install/deploy authorization + G2 + G4.**
  Reads: approved inventory, final release identities and runbook.
  Do: authorized install, credential provisioning and controlled first deployment;
  reboot/readiness check and isolated recovery rehearsal. Live DB restore, DNS,
  firewall or paid API changes require specific authorization if needed.
  Verify: target receipts, selected ingress/access restrictions, real routing/API/
  frontend readiness, reboot, data retention and restore evidence. Until then,
  report megadude acceptance as unverified, not complete.
