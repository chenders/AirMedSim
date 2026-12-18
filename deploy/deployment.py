"""Guarded, single-host Compose release management. Python standard library only.

No remote execution. Preflight is read-only; preparation builds a clean commit.
The operator authenticates a bundle by its manifest SHA-256 from a trusted channel.
"""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path

POSTGRES = (
    "postgis/postgis@sha256:"
    "44126d872ac91993766c341e369c539e8196614321765d36a6f1bab0419a5fa5"
)
OSRM = (
    "ghcr.io/project-osrm/osrm-backend@sha256:"
    "e1929ae2818226284d7ef007329098a30851c11528ab3712bc9c8d68da78278b"
)
PAYLOAD = ("compose.yml", "deployment.py", "airmedsim-deploy")
ID = re.compile(r"sha256:[0-9a-f]{64}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")


class Blocked(RuntimeError):
    """An actionable prerequisite or guarded-operation failure.

    Captured stderr stays on the exception for trusted callers and is never
    printed by the CLI, because application output can contain DSNs.
    """

    stderr: bytes = b""

    def with_stderr(self, value):
        self.stderr = value
        return self


def parse_json(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError) as exc:
        raise Blocked("invalid JSON from configuration or command") from exc


def run(argv, *, env=None, timeout=300, output=None):
    # Never pass caller Docker/Compose overrides or proxy credentials implicitly.
    clean = {
        k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "DOCKER_CONTEXT")
    }
    if env:
        clean.update(env)
    result = subprocess.run(
        argv,
        env=clean,
        stdout=output or subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )
    if result.returncode:
        # Application stderr can contain DSNs; report the seam, not captured output.
        error = Blocked(
            f"command failed: {argv[0]} (exit {result.returncode}); inspect restricted service logs"
        )
        error.stderr = result.stderr  # available to trusted callers, never CLI output
        raise error
    return "" if output else result.stdout.decode().strip()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def regular(path, private=False):
    if path.is_symlink() or not path.is_file():
        raise Blocked(f"regular file required: {path}")
    s = path.stat()
    if s.st_uid not in (0, os.geteuid()) or s.st_mode & 0o022:
        raise Blocked(f"untrusted owner or writable file: {path}")
    if private and s.st_mode & 0o077:
        raise Blocked(f"private mode required: {path}")


def absolute(value):
    path = Path(value)
    if not path.is_absolute() or str(path) != str(path.resolve()):
        raise Blocked(f"absolute canonical non-symlink path required: {path}")
    for parent in (path, *path.parents):
        if parent.exists() and parent.is_symlink():
            raise Blocked(f"symlink path refused: {path}")
    return path


def atomic_json(path, value):
    if path.is_symlink():
        raise Blocked(f"symlink output refused: {path}")
    fd, name = tempfile.mkstemp(prefix=".receipt-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def read_json(path, private=False):
    regular(path, private)
    return parse_json(path.read_text())


def config(path, initialized=True):
    config_path = absolute(path)
    c = read_json(config_path, private=True)
    if config_path.stat().st_uid not in (0, os.geteuid()):
        raise Blocked("configuration owner is not trusted")
    required = {
        "state_dir",
        "releases_dir",
        "password_file",
        "osrm_dir",
        "ingress_port",
    }
    if not required <= c.keys():
        raise Blocked("configuration missing required paths/port")
    for key in required - {"ingress_port"}:
        c[key] = str(absolute(c[key]))
    roots = [Path(c[k]) for k in ("state_dir", "releases_dir", "osrm_dir")]
    if any(
        p == q or p in q.parents or q in p.parents
        for i, p in enumerate(roots)
        for q in roots[i + 1 :]
    ):
        raise Blocked("state, releases and dataset roots must not overlap")
    if any(p == Path("/") or len(p.parts) < 3 for p in roots):
        raise Blocked("unsafe deployment root")
    port = c["ingress_port"]
    if not isinstance(port, int) or isinstance(port, bool) or not 1024 <= port <= 65535:
        raise Blocked("ingress_port must be a high TCP port")
    credential = Path(c["password_file"])
    if credential.is_symlink() or not credential.is_file():
        raise Blocked("regular credential file required")
    if (
        credential.stat().st_uid not in (0, os.geteuid(), 10001)
        or credential.stat().st_mode & 0o077
    ):
        raise Blocked("private credential mode/owner required")
    if sys.platform == "linux" and (
        credential.stat().st_uid != 10001 or not credential.stat().st_mode & 0o400
    ):
        raise Blocked(
            "Linux credential must be readable by container UID 10001 (owner 10001, mode 0600)"
        )
    if not credential.read_text().strip():
        raise Blocked("empty database credential")
    if initialized:
        marker_path = Path(c["state_dir"]) / "identity.json"
        marker = read_json(marker_path, private=True)
        if marker_path.stat().st_uid not in (0, os.geteuid()):
            raise Blocked("state identity owner is not trusted")
        if (
            marker["state_dir"] != c["state_dir"]
            or marker["releases_dir"] != c["releases_dir"]
        ):
            raise Blocked("state identity mismatch")
        uuid.UUID(marker["id"])
        c["project"] = "airmedsim-" + marker["id"].replace("-", "")[:16]
        c["identity"] = marker["id"]
        for name in ("postgres", "cache", "results", "receipts", "backups"):
            p = absolute(str(Path(c["state_dir"]) / name))
            if not p.is_dir():
                raise Blocked(f"state directory missing: {p}")
        for root in (Path(c["state_dir"]), Path(c["releases_dir"])):
            if (
                root.stat().st_uid not in (0, os.geteuid())
                or root.stat().st_mode & 0o022
            ):
                raise Blocked(f"untrusted deployment root: {root}")
    return c


def initialize(path):
    c = config(path, initialized=False)
    state, releases = Path(c["state_dir"]), Path(c["releases_dir"])
    if state.exists() or releases.exists():
        raise Blocked(
            "initialize requires new state and release roots; never adopts existing data"
        )
    state.mkdir(mode=0o700, parents=True)
    releases.mkdir(mode=0o755, parents=True)
    for name in ("postgres", "cache", "results", "receipts", "backups"):
        (state / name).mkdir(mode=0o755 if name in ("cache", "results") else 0o700)
    if os.geteuid() == 0:
        os.chown(state / "results", 10001, 10001)
    atomic_json(
        state / "identity.json",
        {
            "id": str(uuid.uuid4()),
            "state_dir": str(state),
            "releases_dir": str(releases),
        },
    )
    print(
        "Initialized empty state; provision complete offline hospital cache before apply."
    )


def bundle(path, expected):
    root = absolute(path)
    if not SHA.fullmatch(expected or ""):
        raise Blocked("trusted manifest SHA-256 required")
    manifest_path = root / "manifest.json"
    regular(manifest_path)
    if digest(manifest_path) != expected:
        raise Blocked("manifest SHA-256 mismatch")
    m = read_json(manifest_path)
    if m["format"] != 1 or not re.fullmatch(r"[0-9a-f]{40}", m["commit"]):
        raise Blocked("unsupported manifest/source identity")
    if m["platform"] not in ("linux/amd64", "linux/arm64"):
        raise Blocked("unsupported release architecture")
    if set(m["files"]) != set(PAYLOAD):
        raise Blocked("unexpected release payload")
    for name, sha in m["files"].items():
        regular(root / name)
        if digest(root / name) != sha:
            raise Blocked(f"payload SHA-256 mismatch: {name}")
    if set(m["images"]) != {"backend", "frontend", "postgres", "osrm"}:
        raise Blocked("invalid image set")
    if set(m.get("image_ids", {})) != set(m["images"]):
        raise Blocked("image identity set mismatch")
    for name, image in m["images"].items():
        if not re.fullmatch(
            r"airmedsim-[a-z]+:[0-9a-f]{12}-linux-(amd64|arm64)", image
        ):
            raise Blocked("invalid immutable local image tag")
        if not ID.fullmatch(m["image_ids"][name]):
            raise Blocked("invalid image content identity")
    if not re.fullmatch(r"[a-zA-Z0-9_]+", m["schema"]):
        raise Blocked("invalid schema identity")
    return root, m


def docker_info():
    info = parse_json(run(["docker", "info", "--format", "{{json .}}"]))
    arch = str(
        {"aarch64": "arm64", "x86_64": "amd64"}.get(
            info["Architecture"], info["Architecture"]
        )
    )
    if info["OSType"] != "linux":
        raise Blocked("Linux Docker Engine required")
    # The host paths must refer to this machine, not a remote Docker daemon.
    context = parse_json(run(["docker", "context", "inspect"]))[0]
    if not context["Endpoints"]["docker"]["Host"].startswith(
        "unix://"
    ) or os.environ.get("DOCKER_HOST", "").startswith(("tcp:", "ssh:")):
        raise Blocked("local Unix-socket Docker context required")
    version = run(["docker", "compose", "version", "--short"]).lstrip("v").split(".")
    if tuple(map(int, version[:2])) < (2, 24):
        raise Blocked("Docker Compose >= 2.24 required")
    return "linux/" + arch


def compose(c, root, m, args, **kwargs):
    env = {
        "BACKEND_IMAGE": m["images"]["backend"],
        "FRONTEND_IMAGE": m["images"]["frontend"],
        "POSTGRES_IMAGE": m["images"]["postgres"],
        "OSRM_IMAGE": m["images"]["osrm"],
        "RELEASE_PLATFORM": m["platform"],
        "STATE_DIR": c["state_dir"],
        "OSRM_DIR": c["osrm_dir"],
        "PASSWORD_FILE": c["password_file"],
        "INGRESS_PORT": str(c["ingress_port"]),
    }
    return run(
        [
            "docker",
            "compose",
            "--project-name",
            c["project"],
            "--env-file",
            "/dev/null",
            "-f",
            str(root / "compose.yml"),
            *args,
        ],
        env=env,
        **kwargs,
    )


def dataset(c, m):
    root = Path(c["osrm_dir"])
    data = read_json(root / "dataset.json")
    if data["image"] != m["image_ids"]["osrm"] or data["algorithm"] != "mld":
        raise Blocked("OSRM dataset/runtime mismatch")
    for suffix in ("edges", "partition", "cells", "mldgr"):
        name = "montana-latest.osrm." + suffix
        if name not in data["files"]:
            raise Blocked(f"incomplete OSRM dataset: {suffix}")
    if not data["files"]:
        raise Blocked("dataset manifest empty")
    for name, sha in data["files"].items():
        if not re.fullmatch(r"montana-latest\.osrm\.[a-zA-Z0-9_]+", name):
            raise Blocked("invalid dataset filename")
        regular(root / name)
        if digest(root / name) != sha:
            raise Blocked(f"dataset changed: {name}")
    return digest(root / "dataset.json")


def preflight(c, root, m):
    platform = docker_info()
    if m["platform"] != platform:
        raise Blocked("release architecture differs from Docker Engine")
    for name, image in m["images"].items():
        meta = parse_json(run(["docker", "image", "inspect", image]))[0]
        expected = "amd64" if name == "postgres" else platform.split("/")[1]
        if meta["Id"] != m["image_ids"][name]:
            raise Blocked(f"image content identity mismatch: {name}")
        if meta["Architecture"] != expected or meta["Os"] != "linux":
            raise Blocked(f"image architecture mismatch: {name}")
    fingerprint = dataset(c, m)
    cache = Path(c["state_dir"]) / "cache"
    for name in ("cms_hospitals_MT.csv", "geocoded_hospitals.csv"):
        regular(cache / name)
    current = Path(c["state_dir"]) / "current.json"
    if not current.exists():
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", c["ingress_port"]))
            except OSError as exc:
                raise Blocked("ingress port unavailable") from exc
    compose(c, root, m, ["config", "--quiet"])
    if shutil.disk_usage(c["state_dir"]).free < c.get("min_free_bytes", 2 * 1024**3):
        raise Blocked("insufficient free state storage")
    return fingerprint


@contextlib.contextmanager
def lock(c):
    p = Path(c["state_dir"]) / "operation.lock"
    fd = os.open(p, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Blocked("another deployment operation holds the lock") from exc
        yield
    finally:
        os.close(fd)


def active(c):
    value = read_json(Path(c["state_dir"]) / "current.json", private=True)
    root, m = bundle(value["release"], value["manifest_sha256"])
    if value["identity"] != c["identity"]:
        raise Blocked("active state identity mismatch")
    if root.parent != Path(c["releases_dir"]):
        raise Blocked("active release outside configured release root")
    return root, m, value


def schema(c, root, m, *, allow_unversioned=False):
    sql = "SELECT CASE WHEN to_regclass('public.alembic_version') IS NULL THEN 'unversioned' ELSE 'versioned' END"
    kind = compose(
        c,
        root,
        m,
        [
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "airmedsim",
            "-d",
            "airmedsim",
            "-Atc",
            sql,
        ],
    )
    if kind != "versioned":
        if allow_unversioned:
            return "unversioned"
        raise Blocked(
            "existing database schema is unversioned; manual adoption required"
        )
    return compose(
        c,
        root,
        m,
        [
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "airmedsim",
            "-d",
            "airmedsim",
            "-Atc",
            "SELECT version_num FROM alembic_version",
        ],
    )


def acceptance(c, root, m):
    url = f"http://127.0.0.1:{c['ingress_port']}"
    with urllib.request.urlopen(url + "/health/ready", timeout=10) as response:  # noqa: S310 - validated port and fixed loopback HTTP scheme
        if parse_json(response.read()).get("status") != "ready":
            raise Blocked("API database readiness failed")
    # Validate routing from the API network, including the JSON, not merely TCP.
    probe = "import json,urllib.request as u; d=json.load(u.urlopen('http://osrm:5000/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721',timeout=10)); assert d['code']=='Ok' and d['routes']"
    compose(c, root, m, ["exec", "-T", "backend", "python", "-c", probe])
    for path in ("/", "/api/config"):
        with urllib.request.urlopen(url + path, timeout=10) as response:  # noqa: S310 - fixed loopback HTTP scheme and constant paths
            body = response.read()
            if path == "/" and b"<html" not in body.lower():
                raise Blocked("frontend HTML missing")
            if path != "/":
                parse_json(body)


def backup(c, root, m):
    state = Path(c["state_dir"])
    stamp = str(time.time_ns())
    folder = state / "backups" / stamp
    folder.mkdir(mode=0o700)
    for name, command in (
        (
            "database.dump",
            ["pg_dump", "-U", "airmedsim", "-d", "airmedsim", "-Fc", "--compress=0"],
        ),
        (
            "globals.sql",
            ["pg_dumpall", "-U", "airmedsim", "--globals-only", "--no-role-passwords"],
        ),
    ):
        p = folder / (name + ".partial")
        with p.open("xb") as stream:
            os.chmod(p, 0o600)
            compose(c, root, m, ["exec", "-T", "postgres", *command], output=stream)
        p.rename(folder / name)
    record = {
        "time": time.time(),
        "identity": c["identity"],
        "schema": schema(c, root, m),
        "release": str(root),
        "manifest_sha256": digest(root / "manifest.json"),
        "files": {
            name: digest(folder / name) for name in ("database.dump", "globals.sql")
        },
    }
    atomic_json(folder / "backup.json", record)
    destination = c.get("offhost_backup_dir")
    if destination:
        target = absolute(destination)
        if not target.is_dir() or target == state or state in target.parents:
            raise Blocked("off-host destination unavailable or overlaps active state")
        # The operator must establish that this mount is actually off-host.
        pending = target / (".partial-" + stamp)
        shutil.copytree(folder, pending)
        for name, sha in record["files"].items():
            if digest(pending / name) != sha:
                raise Blocked("off-host copy checksum mismatch")
        pending.rename(target / stamp)
        atomic_json(
            state / "receipts" / "offhost.json",
            {
                "time": time.time(),
                "identity": c["identity"],
                "backup": str(folder),
                "destination": str(target / stamp),
                "operator_verified_mount": True,
            },
        )
    return folder


def verified_backup(c, expected_schema):
    receipt = read_json(
        Path(c["state_dir"]) / "receipts" / "restore.json", private=True
    )
    if (
        receipt["identity"] != c["identity"]
        or receipt["schema"] != expected_schema
        or time.time() - receipt["time"]
        > c.get("verification_max_age_hours", 192) * 3600
    ):
        raise Blocked("missing/stale/mismatched verified backup")
    folder = absolute(receipt["backup"])
    record = read_json(folder / "backup.json", private=True)
    if (
        folder.parent != Path(c["state_dir"]) / "backups"
        or record["identity"] != c["identity"]
    ):
        raise Blocked("backup identity mismatch")
    if (
        set(record["files"]) != {"database.dump", "globals.sql"}
        or time.time() - record["time"] > c.get("backup_max_age_hours", 26) * 3600
    ):
        raise Blocked("backup missing or stale")
    for name, sha in record["files"].items():
        regular(folder / name, private=True)
        if digest(folder / name) != sha:
            raise Blocked("backup payload mismatch")
    return record


def verify_restore(c, root, m, folder):
    folder = absolute(folder)
    record = read_json(folder / "backup.json", private=True)
    if (
        folder.parent != Path(c["state_dir"]) / "backups"
        or record["identity"] != c["identity"]
    ):
        raise Blocked("restore source identity mismatch")
    if set(record["files"]) != {"database.dump", "globals.sql"}:
        raise Blocked("invalid backup payload set")
    for name, sha in record["files"].items():
        regular(folder / name, private=True)
        if digest(folder / name) != sha:
            raise Blocked("backup checksum mismatch")
    # Unique scratch volume and disconnected container; never active state.
    name = "airmedsim-restore-" + uuid.uuid4().hex
    label = "org.airmedsim.restore=" + c["identity"]
    run(["docker", "volume", "create", "--label", label, name])
    cid = run(
        [
            "docker",
            "create",
            "--name",
            name,
            "--label",
            label,
            "--platform",
            "linux/amd64",
            "--network",
            "none",
            "--mount",
            f"type=volume,src={name},dst=/var/lib/postgresql/data",
            "-e",
            "POSTGRES_HOST_AUTH_METHOD=trust",
            "-e",
            "POSTGRES_USER=airmedsim",
            "-e",
            "POSTGRES_DB=airmedsim",
            m["images"]["postgres"],
        ]
    )
    if not re.fullmatch(r"[0-9a-f]{64}", cid):
        raise Blocked("restore container identity invalid")
    try:
        meta = parse_json(run(["docker", "inspect", cid]))[0]
        if (
            meta["Config"]["Labels"].get("org.airmedsim.restore") != c["identity"]
            or meta["HostConfig"]["NetworkMode"] != "none"
            or len(meta["Mounts"]) != 1
            or meta["Mounts"][0]["Type"] != "volume"
            or meta["Mounts"][0]["Name"] != name
        ):
            raise Blocked("restore runtime isolation not verified")
        run(["docker", "start", cid])
        # The official image first runs a temporary bootstrap server, which it
        # then shuts down. pg_isready accepts connections to that server too, so
        # waiting on it alone lets pg_restore be killed mid-stream by the
        # changeover ("terminating connection due to administrator command").
        # Require the entrypoint's completion marker, then real readiness.
        deadline = time.monotonic() + 180
        while True:
            logs = run(["docker", "logs", cid], output=None)
            if "init process complete" in logs:
                break
            if time.monotonic() > deadline:
                raise Blocked("isolated restore initialization timed out")
            time.sleep(1)
        while True:
            try:
                run(
                    ["docker", "exec", cid, "pg_isready", "-U", "airmedsim"], timeout=10
                )
                break
            except Blocked:
                if time.monotonic() > deadline:
                    raise Blocked("isolated restore startup timed out") from None
                time.sleep(1)
        run(
            ["docker", "cp", str(folder / "database.dump"), cid + ":/tmp/database.dump"]
        )
        # The PostGIS image seeds template-provided schemas (tiger, topology)
        # into the default database, which collide with a full dump. Restore
        # into a database created empty from template0 so --exit-on-error
        # reports genuine restore faults rather than this preseeding.
        target = "airmedsim_restore_check"
        run(
            [
                "docker",
                "exec",
                cid,
                "psql",
                "-U",
                "airmedsim",
                "-d",
                "postgres",
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                f"CREATE DATABASE {target} TEMPLATE template0",
            ]
        )
        run(
            [
                "docker",
                "exec",
                cid,
                "pg_restore",
                "-U",
                "airmedsim",
                "-d",
                target,
                "--exit-on-error",
                "/tmp/database.dump",  # noqa: S108 - verified isolated container path
            ],
            timeout=600,
        )  # noqa: S108 - inside newly verified isolated container only
        observed = run(
            [
                "docker",
                "exec",
                cid,
                "psql",
                "-U",
                "airmedsim",
                "-d",
                target,
                "-Atc",
                "SELECT version_num FROM alembic_version",
            ]
        )
        run(
            [
                "docker",
                "exec",
                cid,
                "psql",
                "-U",
                "airmedsim",
                "-d",
                target,
                "-v",
                "ON_ERROR_STOP=1",
                "-Atc",
                "SELECT count(*) FROM hospitals; SELECT count(*) FROM simulation_runs",
            ]
        )
        if observed != record["schema"]:
            raise Blocked("restored schema identity mismatch")
        atomic_json(
            Path(c["state_dir"]) / "receipts" / "restore.json",
            {
                "time": time.time(),
                "identity": c["identity"],
                "schema": observed,
                "backup": str(folder),
            },
        )
    finally:
        run(["docker", "rm", "-f", "-v", cid])
        volume = parse_json(run(["docker", "volume", "inspect", name]))[0]
        if volume["Labels"].get("org.airmedsim.restore") != c["identity"]:
            raise Blocked("restore volume cleanup identity mismatch")
        run(["docker", "volume", "rm", name])


def attempted(c):
    """Resolve only this tool's verified partial first deployment."""
    record = read_json(Path(c["state_dir"]) / "receipts" / "attempt.json", private=True)
    if record["identity"] != c["identity"]:
        raise Blocked("attempt state identity mismatch")
    root = absolute(record["release"])
    if root.parent != Path(c["releases_dir"]):
        raise Blocked("attempt release outside managed releases")
    root, m = bundle(str(root), record["manifest_sha256"])
    if dataset(c, m) != record["dataset"]:
        raise Blocked("attempt dataset changed")
    return root, m, record


def diagnostic_target(c):
    if (Path(c["state_dir"]) / "current.json").exists():
        return active(c)
    return attempted(c)


def apply(c, source, m, expected, *, boot=False, rollback=False):
    fingerprint = preflight(c, source, m)
    state = Path(c["state_dir"])
    previous = active(c) if (state / "current.json").exists() else None
    current_schema = None
    if boot and (not previous or previous[2]["manifest_sha256"] != expected):
        raise Blocked("boot requires the accepted release")
    if previous:
        oldroot, oldm, _ = previous
        # Do not silently remap state, credentials or datasets on an upgrade.
        if previous[2]["dataset"] != fingerprint:
            raise Blocked("active dataset changed; explicit new installation required")
        compose(
            c,
            oldroot,
            oldm,
            ["up", "-d", "--wait", "--wait-timeout", "120", "postgres"],
        )
        current_schema = schema(c, oldroot, oldm)
        if boot or rollback:
            if current_schema != m["schema"]:
                raise Blocked("rollback/boot schema incompatible")
        elif current_schema != m["schema"]:
            verified_backup(c, current_schema)
    elif rollback or boot:
        raise Blocked("no accepted deployment")
    elif any((state / "postgres").iterdir()):
        # Only reconcile a tool-created first attempt of this exact payload.
        _, _, attempt = attempted(c)
        if attempt["manifest_sha256"] != expected:
            raise Blocked("partial first install requires the same verified release")
        compose(
            c, source, m, ["up", "-d", "--wait", "--wait-timeout", "120", "postgres"]
        )
        observed = schema(c, source, m, allow_unversioned=True)
        if observed not in ("unversioned", m["schema"]):
            raise Blocked("partial first install schema is incompatible")
    release = Path(c["releases_dir"]) / (m["commit"][:12] + "-" + expected[:12])
    if not release.exists():
        pending = Path(tempfile.mkdtemp(prefix=".stage-", dir=c["releases_dir"]))
        for name in (*PAYLOAD, "manifest.json"):
            shutil.copyfile(source / name, pending / name)
            os.chmod(pending / name, 0o755 if name == "airmedsim-deploy" else 0o644)
        bundle(str(pending), expected)
        os.chmod(pending, 0o755)  # noqa: S103 - public immutable release payload; no credentials
        pending.rename(release)
    bundle(str(release), expected)
    if not previous:
        atomic_json(
            state / "receipts" / "attempt.json",
            {
                "identity": c["identity"],
                "release": str(release),
                "manifest_sha256": expected,
                "dataset": fingerprint,
            },
        )
    phase = "infrastructure"
    try:
        compose(
            c,
            release,
            m,
            ["up", "-d", "--wait", "--wait-timeout", "120", "postgres", "osrm"],
        )
        if (
            not boot
            and not rollback
            and (not previous or current_schema != m["schema"])
        ):
            phase = "migration"
            # Stop API before changing an existing schema. Traffic is interrupted.
            if previous:
                compose(c, previous[0], previous[1], ["stop", "frontend", "backend"])
            compose(
                c,
                release,
                m,
                ["--profile", "migration", "run", "--rm", "-T", "migrate"],
                timeout=300,
            )
        phase = "readiness"
        compose(
            c,
            release,
            m,
            ["up", "-d", "--wait", "--wait-timeout", "180", "backend", "frontend"],
        )
        acceptance(c, release, m)
        value = {
            "time": time.time(),
            "release": str(release),
            "manifest_sha256": expected,
            "schema": schema(c, release, m),
            "dataset": fingerprint,
            "identity": c["identity"],
            "operation": "boot" if boot else "rollback" if rollback else "apply",
        }
        if value["schema"] != m["schema"]:
            raise Blocked("candidate schema differs from release")
        atomic_json(state / "current.json", value)
        atomic_json(state / "receipts" / "deployment.json", {**value, "accepted": True})
    except Exception:
        # Never automatically restore or downgrade a database.
        atomic_json(
            state / "receipts" / "deployment.json",
            {
                "time": time.time(),
                "identity": c["identity"],
                "accepted": False,
                "phase": phase,
                "candidate": str(release),
                "recovery_required": True,
            },
        )
        raise


def prepare(repo, out, platform, maps_key=""):
    repo, out = absolute(repo), absolute(out)
    if run(["git", "-C", str(repo), "status", "--porcelain"]):
        raise Blocked("prepare requires a clean checkout (including untracked files)")
    if out.exists() or out == repo or repo in out.parents:
        raise Blocked("new bundle output outside the checkout required")
    commit = run(["git", "-C", str(repo), "rev-parse", "HEAD"])
    build_id = uuid.uuid4().hex[:12]
    out.mkdir(mode=0o755, parents=True)
    images = {}
    for name, dockerfile in (
        ("backend", "deploy/Dockerfile.backend"),
        ("frontend", "deploy/Dockerfile.frontend"),
    ):
        tag = f"airmedsim-{name}:{build_id}-linux-{platform.split('/')[1]}"
        args = [
            "docker",
            "build",
            "--platform",
            platform,
            "-f",
            str(repo / dockerfile),
            "-t",
            tag,
        ]
        if name == "frontend" and maps_key:
            # Public browser key only; server credentials are never accepted here.
            args += ["--build-arg", "VITE_GOOGLE_MAPS_API_KEY=" + maps_key]
        run([*args, str(repo)], timeout=1800)
        images[name] = tag
    for name, reference, target in (
        ("postgres", POSTGRES, "linux/amd64"),
        ("osrm", OSRM, platform),
    ):
        run(["docker", "pull", "--platform", target, reference], timeout=600)
        tag = f"airmedsim-{name}:{build_id}-linux-{target.split('/')[-1]}"
        run(["docker", "image", "tag", reference, tag])
        images[name] = tag
    for name in PAYLOAD:
        shutil.copyfile(repo / "deploy" / name, out / name)
        os.chmod(out / name, 0o755 if name == "airmedsim-deploy" else 0o644)
    image_ids = {
        name: parse_json(run(["docker", "image", "inspect", ref]))[0]["Id"]
        for name, ref in images.items()
    }
    head = run(
        [
            "docker",
            "run",
            "--rm",
            "--platform",
            platform,
            "--entrypoint",
            "alembic",
            images["backend"],
            "heads",
        ]
    )
    if len(head.splitlines()) != 1:
        raise Blocked("single migration head required")
    atomic_json(
        out / "manifest.json",
        {
            "format": 1,
            "commit": commit,
            "platform": platform,
            "schema": head.split()[0],
            "images": images,
            "image_ids": image_ids,
            "files": {name: digest(out / name) for name in PAYLOAD},
        },
    )
    # Explicit load is required after transfer; apply/preflight never load archives.
    archive = out / "images.tar"
    run(["docker", "save", "-o", str(archive), *images.values()], timeout=600)
    os.chmod(archive, 0o600)
    atomic_json(out / "archive.json", {"sha256": digest(archive)})
    print("Trusted manifest SHA-256:", digest(out / "manifest.json"))
    print("Trusted image archive SHA-256:", digest(archive))


def seal_dataset(path, image):
    root = absolute(path)
    if not ID.fullmatch(image) or (root / "dataset.json").exists():
        raise Blocked("new dataset and exact OSRM image ID required")
    files = {
        p.name: digest(p)
        for p in root.glob("montana-latest.osrm.*")
        if p.is_file() and not p.is_symlink()
    }
    run(
        [
            "docker",
            "run",
            "--rm",
            "-v",
            str(root) + ":/data:ro",
            image,
            "osrm-routed",
            "--algorithm",
            "mld",
            "--trial=1",
            "/data/montana-latest.osrm",
        ],
        timeout=180,
    )
    atomic_json(
        root / "dataset.json", {"image": image, "algorithm": "mld", "files": files}
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "command",
        choices=[
            "prepare",
            "seal-dataset",
            "initialize",
            "preflight",
            "apply",
            "boot",
            "rollback",
            "stop",
            "status",
            "logs",
            "backup",
            "verify-restore",
            "recovery-status",
        ],
    )
    p.add_argument("--config", default="/etc/airmedsim/config.json")
    p.add_argument("--bundle")
    p.add_argument("--manifest-sha256")
    p.add_argument("--confirm", action="store_true")
    p.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    p.add_argument("--out")
    p.add_argument(
        "--platform", choices=["linux/amd64", "linux/arm64"], default="linux/amd64"
    )
    p.add_argument("--browser-key-file")
    p.add_argument("--dataset")
    p.add_argument("--image")
    p.add_argument("--backup")
    args = p.parse_args()
    try:
        if (
            args.command
            in (
                "initialize",
                "apply",
                "rollback",
                "stop",
                "backup",
                "verify-restore",
                "seal-dataset",
            )
            and not args.confirm
        ):
            raise Blocked("explicit --confirm required for mutation")
        if args.command == "prepare":
            key = (
                Path(args.browser_key_file).read_text().strip()
                if args.browser_key_file
                else ""
            )
            prepare(args.repo, args.out, args.platform, key)
            return 0
        if args.command == "seal-dataset":
            seal_dataset(args.dataset, args.image)
            return 0
        if args.command == "initialize":
            initialize(args.config)
            return 0
        c = config(args.config)
        if args.command in ("preflight", "apply", "rollback"):
            root, m = bundle(args.bundle, args.manifest_sha256)
        elif args.command in ("stop", "status", "logs"):
            root, m, value = diagnostic_target(c)
        else:
            root, m, value = active(c)
        if args.command == "preflight":
            preflight(c, root, m)
            print(
                "Preflight passed; no mutation. Remote access and host acceptance remain separate."
            )
            return 0
        if args.command == "status":
            print(compose(c, root, m, ["ps", "--format", "json"]))
            acceptance(c, root, m)
            print("Application acceptance passed for", m["commit"])
            return 0
        if args.command == "logs":
            print(compose(c, root, m, ["logs", "--tail", "100"]))
            return 0
        if args.command == "recovery-status":
            verified_backup(c, schema(c, root, m))
            if c.get("offhost_backup_dir"):
                evidence = read_json(
                    Path(c["state_dir"]) / "receipts" / "offhost.json", private=True
                )
                if (
                    evidence["identity"] != c["identity"]
                    or time.time() - evidence["time"]
                    > c.get("backup_max_age_hours", 26) * 3600
                ):
                    raise Blocked("off-host copy evidence stale or missing")
                copied = absolute(evidence["destination"])
                if not copied.is_dir():
                    raise Blocked("off-host destination unavailable")
            print(
                "Verified backup is fresh (local only; off-host protection must be configured separately)."
            )
            return 0
        with lock(c):
            # Re-read trusted state after acquiring the lock.
            c = config(args.config)
            if args.command in ("apply", "rollback"):
                apply(
                    c,
                    root,
                    m,
                    args.manifest_sha256,
                    rollback=args.command == "rollback",
                )
            elif args.command == "boot":
                root, m, value = active(c)
                apply(c, root, m, value["manifest_sha256"], boot=True)
            elif args.command == "stop":
                root, m, value = diagnostic_target(c)
                compose(c, root, m, ["stop"])
            elif args.command == "backup":
                print(backup(c, root, m))
            elif args.command == "verify-restore":
                verify_restore(c, root, m, args.backup)
        return 0
    except (
        Blocked,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.TimeoutExpired,
    ) as exc:
        # Avoid printing arbitrary exceptions containing application secrets.
        print(
            "BLOCKED: "
            + (
                str(exc)
                if isinstance(exc, Blocked)
                else type(exc).__name__ + "; inspect configuration/prerequisites"
            ),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
