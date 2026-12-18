"""Opt-in disposable Docker rehearsal. Uses unique state, never primary volumes.

Run: python3 deploy/tests/integration.py --confirm --osrm-data /absolute/prepared/data
The OSRM source is copied and never altered. No browser/API credential is used.
"""

import argparse
import ast
import importlib.util
import json
import os
import shutil
import socket
import sys
import tempfile
import uuid
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "deployment", Path(__file__).parents[1] / "deployment.py"
)
assert spec and spec.loader
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--osrm-data", required=True)
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("explicit --confirm required for disposable Docker writes")
    source = Path(args.osrm_data).resolve(strict=True)
    repo = Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory(prefix="airmedsim-rehearsal-") as temp:
        base = Path(temp).resolve()
        cfg = base / "config.json"
        password = base / "password"
        password.write_text("synthetic+isolated/credential%")
        password.chmod(0o600)
        if sys.platform == "linux":
            if os.geteuid() != 0:
                raise SystemExit(
                    "Linux rehearsal requires sudo for disposable UID ownership"
                )
            os.chown(password, 10001, 10001)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            ingress_port = listener.getsockname()[1]
        config = {
            "state_dir": str(base / "state"),
            "releases_dir": str(base / "releases"),
            "password_file": str(password),
            "osrm_dir": str(base / "maps"),
            "ingress_port": ingress_port,
        }
        D.atomic_json(cfg, config)
        D.initialize(str(cfg))
        c = D.config(str(cfg))
        project = c["project"]
        # Only resources with this UUID-derived project are ever removed.
        root = base / "bundle"
        root.mkdir()
        images = {}
        unique = uuid.uuid4().hex[:12]
        platform = D.docker_info()
        for name, original in (
            ("backend", "airmedsim-deploy-backend:test"),
            ("frontend", "airmedsim-deploy-frontend:test"),
            ("postgres", D.POSTGRES),
            ("osrm", D.OSRM),
        ):
            arch = "amd64" if name == "postgres" else platform.split("/")[1]
            tag = f"airmedsim-{name}:{unique}-linux-{arch}"
            D.run(["docker", "image", "tag", original, tag])
            images[name] = tag
        image_ids = {
            name: D.parse_json(D.run(["docker", "image", "inspect", tag]))[0]["Id"]
            for name, tag in images.items()
        }
        cdir = Path(c["state_dir"]) / "cache"
        # One synthetic hospital has full source/cache coverage; no network geocoding.
        (cdir / "cms_hospitals_MT.csv").write_text(
            "facility_id,facility_name,address,citytown,state,zip_code,hospital_type,hospital_ownership,emergency_services\n1,Synthetic Hospital,1 Test Way,Helena,MT,59601,Acute Care Hospitals,Government,Yes\n"
        )
        (cdir / "geocoded_hospitals.csv").write_text(
            "cms_id,latitude,longitude\n1,46.5891,-112.0391\n"
        )
        maps = Path(c["osrm_dir"])
        maps.mkdir()
        for src in source.glob("montana-latest.osrm.*"):
            if src.is_file() and not src.is_symlink():
                shutil.copyfile(src, maps / src.name)
                (maps / src.name).chmod(0o644)
        D.seal_dataset(str(maps), image_ids["osrm"])
        for name in D.PAYLOAD:
            shutil.copyfile(repo / "deploy" / name, root / name)
        schema = D.run(
            [
                "docker",
                "run",
                "--rm",
                "--entrypoint",
                "alembic",
                images["backend"],
                "heads",
            ]
        ).split()[0]
        m = {
            "format": 1,
            "commit": "a" * 40,
            "platform": platform,
            "schema": schema,
            "images": images,
            "image_ids": image_ids,
            "files": {name: D.digest(root / name) for name in D.PAYLOAD},
        }
        D.atomic_json(root / "manifest.json", m)
        sha = D.digest(root / "manifest.json")
        try:
            D.preflight(c, root, m)
            # Force first acceptance failure after DB initialization. The tool
            # must still diagnose/stop and reconcile only its same payload.
            from unittest.mock import patch

            with patch.object(
                D, "acceptance", side_effect=D.Blocked("synthetic readiness failure")
            ):
                try:
                    D.apply(c, root, m, sha)
                except D.Blocked:
                    pass
                else:
                    raise AssertionError("failure injection did not fail")
            partial, pm, _ = D.diagnostic_target(c)
            D.compose(c, partial, pm, ["stop"])
            with D.lock(c):
                D.apply(c, root, m, sha)
            accepted, am, record = D.active(c)
            D.compose(
                c,
                accepted,
                am,
                [
                    "exec",
                    "-T",
                    "backend",
                    "python",
                    "-c",
                    "from airmedsim.utils.routing import RoutingService; r=RoutingService(osrm_host='http://osrm-montana:5000', use_osrm=True); assert r.use_osrm",
                ],
            )
            fixture = ast.parse(
                (repo / "web/backend/tests/test_reports.py").read_text()
            )
            sample = next(
                node
                for node in fixture.body
                if isinstance(node, ast.FunctionDef) and node.name == "sample_kpis"
            )
            kpis = ast.literal_eval(
                next(
                    node.value
                    for node in sample.body
                    if isinstance(node, ast.Return) and node.value is not None
                )
            )
            report_probe = (
                "from reports import ReportGenerator; "
                f"kpis={kpis!r}; "
                "assert ReportGenerator().generate_executive_report(1, kpis, 'synthetic', 'closest_available', '2026-12-17').startswith(b'%PDF')"
            )
            D.compose(
                c, accepted, am, ["exec", "-T", "backend", "python", "-c", report_probe]
            )
            # Representative database state must survive stop/boot/upgrade/rollback.
            D.compose(
                c,
                accepted,
                am,
                [
                    "exec",
                    "-T",
                    "postgres",
                    "psql",
                    "-U",
                    "airmedsim",
                    "-d",
                    "airmedsim",
                    "-c",
                    "INSERT INTO simulation_runs (config_name, dispatch_strategy, duration_hours, warm_up_hours, replications, config_json, status) VALUES ('synthetic', 'closest_available', 1, 0, 1, '{}', 'completed')",
                ],
            )
            folder = D.backup(c, accepted, am)
            D.verify_restore(c, accepted, am, str(folder))
            D.verified_backup(c, schema)
            D.compose(c, accepted, am, ["stop"])
            D.apply(c, accepted, am, sha, boot=True)
            # Same-schema upgrade to a distinct source identity and rollback.
            m["commit"] = "b" * 40
            D.atomic_json(root / "manifest.json", m)
            sha2 = D.digest(root / "manifest.json")
            D.apply(c, root, m, sha2)
            D.apply(c, accepted, am, sha, rollback=True)
            count = D.compose(
                c,
                accepted,
                am,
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
                    "SELECT count(*) FROM simulation_runs",
                ],
            )
            if count != "1":
                raise AssertionError("representative record did not survive")
            print(
                json.dumps(
                    {
                        "passed": True,
                        "platform": platform,
                        "schema": schema,
                        "images": image_ids,
                        "checks": [
                            "failed first install reconciliation",
                            "production routing and report templates",
                            "punctuation-bearing credential",
                            "fresh install",
                            "DB/OSRM/SPA/API",
                            "backup restore",
                            "stop/boot",
                            "upgrade",
                            "rollback",
                            "state retention",
                        ],
                    }
                )
            )
        except D.Blocked as exc:
            # This rehearsal has only a fixed synthetic credential and data.
            print(exc.stderr.decode(errors="replace"))
            raise
        finally:
            if c["project"] != project or not project.startswith("airmedsim-"):
                raise AssertionError("cleanup identity mismatch")
            D.compose(c, root, m, ["down", "--remove-orphans"])
            # PostgreSQL data is owned by its container UID. Remove only verified
            # disposable state through an isolated helper; never bypass a primary guard.
            D.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--entrypoint",
                    "sh",
                    "-v",
                    str(base / "state") + ":/test-state",
                    images["postgres"],
                    "-c",
                    "rm -rf /test-state/postgres/*",
                ]
            )


if __name__ == "__main__":
    main()
