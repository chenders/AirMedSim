# AirMedSim Linux deployment

Production operator tooling, not the development `make up` stack. No command
implicitly SSHes to a server. **Megadude has not been inventoried or deployed.**
Installing tools, activating containers, changing DNS/proxy/firewall or provisioning
credentials there requires specific owner authorization.

## Supported baseline and boundaries

- Linux Docker Engine, Compose **2.24+**, Python **3.12+**, Bash, GNU `readlink`;
  systemd for boot/timers. Rootful local Unix-socket Docker context only. Docker
  access is effectively root authority; never grant it to untrusted PR jobs.
- Default builds target `linux/amd64`; application/OSRM can also target arm64.
  The pinned Debian PostGIS 16/3.4 image is **amd64-only**, including in an arm64
  rehearsal under emulation. Native amd64 host acceptance remains outstanding.
- Containers: PostgreSQL/PostGIS, MLD OSRM, one Uvicorn worker, static Nginx proxy.
  Memory limits total approximately 8.25 GiB; limits are ceilings, not measured
  reservations. Host CPU/RAM/storage sizing must be tested before live deployment.
- Only `127.0.0.1:<ingress_port>` is published. No database/API/OSRM host ports,
  host networking, privileged monitoring or Docker socket in application containers.
- No application authentication is added. Remote access requires an approved
  TLS + authentication/allowlist/VPN boundary. CORS and TLS alone are not access
  control. Do not expose unauthenticated mutation routes publicly.
- Maintenance windows are required: upgrades interrupt synchronous simulations.
  No HA, zero downtime, PITR, zero-loss recovery or clinical/PHI-hosting claim.

## Prepare a release on a trusted build machine

Use a **clean checkout**, including untracked files, of the desired reviewed commit.
Do not stash or delete owner work to make it clean; use a separate clone/worktree.
The output directory must be new, canonical, absolute and outside the checkout.

```sh
python3 deploy/deployment.py prepare --repo "$PWD" \
  --out /srv/builds/airmedsim-release-001 --platform linux/amd64
```

This explicitly builds images, pulls pinned dependencies and writes `manifest.json`,
`images.tar`, `archive.json` and checksummed release tooling. It does **not** activate.
It reports trusted SHA-256 values for both manifest and image archive. Send these
hashes through a trusted channel separately from the payload. Local unique tags
are validated against immutable image content IDs before every apply. Builds from
one commit can differ: exact image IDs, not source SHA alone, identify the payload.

Optional `--browser-key-file /private/maps-browser-key` embeds a **public browser
Maps key**, not a server credential. Restrict it to approved website origins and
Maps APIs, set quotas and keep server geocoding keys separate. The key is visible
in JavaScript by design. Creating keys/cloud policy/paid calls is not authorized by
this tooling. Without a browser key the frontend displays its existing map-key
warning; API and simulation deployment still works.

Before loading an archive on the target, verify its trusted checksum:

```sh
printf '%s  %s\n' "$TRUSTED_ARCHIVE_SHA256" /srv/incoming/release/images.tar | sha256sum -c -
docker load -i /srv/incoming/release/images.tar
```

Archive loading is explicit and mutating. Preflight/apply never load or pull images.
The manifest checksum authenticates release code; never execute an untrusted bundle
as root. `archive.json` alone is not authentication.

## First installation — after host inventory and authorization

1. Inventory OS/architecture, local Docker context/tool versions, services/listeners,
   storage/RAM, existing proxy and legacy AirMedSim volumes. No automatic adoption,
   deletion, Docker daemon changes, custom subnet or global firewall modifications.
2. Review `deploy/install.sh` and invoke `sudo bash deploy/install.sh --confirm`.
   It installs `/opt/airmedsim/tools` and unit definitions; it does not activate or
   enable them. It refuses existing tools/units rather than overwriting host work.
3. Create `/etc/airmedsim/config.json` from `config.example.json`, root-owned **0600**.
   Create the database password file owned by UID **10001**, mode **0600** — not
   root-owned. Compose file secrets keep host ownership, and both the API and the
   migration job run as UID 10001, so a root-owned secret is unreadable and the
   deployment fails at migration. On Linux the tool enforces this ownership before
   activation; do not instead widen the mode. Postgres reads the same file as root.

   ```sh
   install -o 10001 -g 10001 -m 600 /dev/null /etc/airmedsim/db-password
   # Write the password into it without shell history or terminal echo:
   systemd-ask-password "AirMedSim database password:" \
     | tr -d '\n' | sudo tee /etc/airmedsim/db-password >/dev/null
   ```

   Any password characters are supported, including `+`, `/` and `%`. Never print
   the password or a secret-expanded `compose config`.
4. Choose distinct state, releases and map roots. Defaults use `/var/lib/airmedsim`,
   `/opt/airmedsim/releases`, `/srv/airmedsim-maps/<version>`. `initialize --confirm`
   requires new state/release roots and creates an identity marker; never rerun it
   to adopt an existing database. Results directory is owned by UID 10001.
5. Provision **complete offline** `cms_hospitals_MT.csv` and
   `geocoded_hospitals.csv` in `<state>/cache`, readable by UID 10001. The API
   entrypoint verifies coverage before startup; it does not contact geocoders to
   fill gaps. Do not silently spend API quota or use incomplete downloaded data.
6. Prepare a **new** versioned Montana dataset using the manifest's exact OSRM
   image and `osrm-extract` (car profile), `osrm-partition`, `osrm-customize`, all
   with `montana-latest.osrm` prefix. Obtain the PBF explicitly; do not overwrite
   a mounted dataset or assume dev `latest` data matches production. Then seal it:

```sh
sudo /opt/airmedsim/tools/airmedsim-deploy initialize --confirm
sudo /opt/airmedsim/tools/airmedsim-deploy seal-dataset --confirm \
  --dataset /srv/airmedsim-maps/montana-2026-12 --image "$OSRM_IMAGE_ID"
sudo /opt/airmedsim/tools/airmedsim-deploy preflight \
  --bundle /srv/incoming/release --manifest-sha256 "$TRUSTED_MANIFEST_SHA256"
sudo /opt/airmedsim/tools/airmedsim-deploy apply --confirm \
  --bundle /srv/incoming/release --manifest-sha256 "$TRUSTED_MANIFEST_SHA256"
```

`OSRM_IMAGE_ID` is the manifest `image_ids.osrm`, not a mutable registry tag.
Preflight validates hashes, local images/platform, state identities, credential
permissions, dataset files, basic cache presence, free storage and Compose config.
It creates no files/containers and does not pull, migrate or restart. API startup
performs the stronger cache coverage check. Initial state must be empty; unknown
partial schemas are refused. The first API starts only after the migration job
succeeds. `/health/ready`, OSRM JSON route response, HTML and `/api/config` must pass.

Then run `status`, take/verify the first backup, and only after acceptance enable:

```sh
sudo systemctl enable --now airmedsim.service
sudo systemctl enable --now airmedsim-backup.timer airmedsim-recovery-status.timer
```

The boot command uses the accepted release with no build/pull/migration. systemd
`active (exited)` only records lifecycle success; `status` independently probes the
application. Logs can contain application data; restrict operator access.

## Upgrade, failure and rollback

Prepare/load a new reviewed bundle; keep the same state/config/dataset identity.
Run preflight, then apply with confirmation. All mutating operations share one
state lock. Schema-changing upgrades require a fresh **verified** backup. API
traffic is stopped before migration. Routine apply does not change Postgres major.

The accepted pointer is `<state>/current.json`; release directories are immutable
payloads. Failure records `<state>/receipts/deployment.json` with the failed phase;
the current pointer is not advanced. Running containers may nevertheless have
changed after migration/startup: **pointer preservation is not database rollback**.
Inspect status/restricted logs, then explicitly choose recovery. No automatic
schema downgrade or database restore occurs.

```sh
sudo /opt/airmedsim/tools/airmedsim-deploy rollback --confirm \
  --bundle /opt/airmedsim/releases/KNOWN-RELEASE --manifest-sha256 "$KNOWN_SHA256"
sudo /opt/airmedsim/tools/airmedsim-deploy stop --confirm
sudo /opt/airmedsim/tools/airmedsim-deploy status
sudo /opt/airmedsim/tools/airmedsim-deploy logs
```

### A first installation that fails before acceptance

The first apply initializes PostgreSQL before the API can be accepted, so a
migration/readiness/acceptance failure leaves containers running with no accepted
pointer. That attempt is recorded in `<state>/receipts/attempt.json`, and `stop`,
`status` and `logs` operate on it, so the partial deployment stays inspectable:

```sh
sudo /opt/airmedsim/tools/airmedsim-deploy status
sudo /opt/airmedsim/tools/airmedsim-deploy logs
sudo /opt/airmedsim/tools/airmedsim-deploy stop --confirm
```

After fixing the cause (commonly credential ownership, cache coverage or the
dataset), rerun `apply` with the **same** bundle and manifest hash. Reconciliation
accepts only an identical verified payload whose schema is unversioned or already
at the release's revision; a different release, or any unexpected schema, is
refused rather than adopted. To start over instead, the operator must remove the
tool-created state explicitly; `initialize` never adopts existing data.

Rollback requires exact current schema equality with the previous release; other
compatibility claims are deliberately not inferred. State/cache/results/maps survive
stop. Do not prune release images until recovery no longer needs them. Dataset
replacement and legacy-state adoption are deliberately manual, separately reviewed
operations, not hidden mutations inside apply.

## Recovery and off-host storage

```sh
BACKUP=$(sudo /opt/airmedsim/tools/airmedsim-deploy backup --confirm)
sudo /opt/airmedsim/tools/airmedsim-deploy verify-restore --confirm --backup "$BACKUP"
sudo /opt/airmedsim/tools/airmedsim-deploy recovery-status
```

Custom-format dump (uncompressed for predictable compatibility), role metadata
without password hashes, checksums/schema/release identity and atomic completed
manifest. Incomplete dumps do not publish valid backup evidence. Restore creates
one UUID-labelled scratch Docker volume and a disconnected container, waits for
the image's initialization to complete (not merely `pg_isready`, which also
answers from the temporary bootstrap server that is later shut down), verifies
runtime identity before restore, restores into a database created empty from
`template0` so the image's preseeded PostGIS schemas cannot mask a restore
fault, checks schema and representative table queries, and removes only its own
resources. Globals are captured for operator recovery;
test restore uses the known deployment role. No automatic live database restoration.

The daily timer performs backup **and isolated verification**; hourly freshness
checks fail on stale/missing evidence. Default backup maximum age is 26 hours,
verification maximum age 192 hours. These are thresholds, not an SLA. Define and
approve RPO/RTO, retention, capacity and alert consumption before first live use.
No automatic deletion/retention policy destroys backups.

Optional `offhost_backup_dir` is an absolute pre-mounted destination independently
verified by the operator as encrypted/off-host. The tool copies/checksums to a new
partial folder then publishes atomically; failure/staleness is reported. It does
not mount disks, SSH, create cloud storage or prove that a path is physically on
another host. Local-only backups do not survive host loss. Back up cache/results,
configuration/secrets and map-source provenance separately if irreplaceable;
the automated database dump is not a whole-host backup. Restoring a live DB can
discard writes since the backup and requires specific authorization.

## Validation and current evidence

```sh
python3 -m unittest discover -s deploy/tests -v
shellcheck deploy/install.sh deploy/airmedsim-deploy deploy/airmedsim-backup
# Explicit disposable test: builds must exist and map source is copied read-only.
# On Linux it needs root to own the synthetic credential as UID 10001.
python3 deploy/tests/integration.py --confirm --osrm-data /absolute/prepared/data
```

Local Docker Desktop Linux/arm64 rehearsal with amd64 PostGIS passed failed-first-
install reconciliation, fresh install, DB/OSRM/SPA/API acceptance, simulation
routing through the packaged `osrm-montana` host, an application PDF report render,
a punctuation-bearing credential, dump/isolated restore, stop/boot reconciliation,
same-schema upgrade/rollback and record retention. This is **not a real Linux
host reboot, native amd64 proof or megadude acceptance**. Hosted Linux CI builds
and tests deployment artifacts without registry push or live deployment. Source
research and gates live in `openspec/changes/linux-deployment/` until completion.

Development `make up`/`make down` is unchanged. Legacy production files are retired;
use this directory rather than merging dev and prod Compose configurations.
