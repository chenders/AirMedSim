"""Negative-path tests do not require Docker and cannot modify primary state."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "deployment", Path(__file__).parents[1] / "deployment.py"
)
assert spec is not None and spec.loader is not None
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.addCleanup(self.temp.cleanup)

    def test_json_errors_are_named(self):
        with self.assertRaises(d.Blocked):
            d.parse_json("{")

    def test_symlink_paths_refused(self):
        (self.root / "link").symlink_to(self.root)
        with self.assertRaises(d.Blocked):
            d.absolute(str(self.root / "link"))

    def test_private_file_permissions(self):
        path = self.root / "secret"
        path.write_text("fixture only")
        path.chmod(0o644)
        with self.assertRaises(d.Blocked):
            d.regular(path, private=True)
        path.chmod(0o600)
        d.regular(path, private=True)

    def test_lock_serializes(self):
        c = {"state_dir": str(self.root)}
        with d.lock(c), self.assertRaises(d.Blocked), d.lock(c):
            self.fail("second lock acquired")

    def test_no_confirmation_no_mutation(self):
        with (
            patch.object(d, "initialize") as initialize,
            patch("sys.argv", ["deploy", "initialize"]),
        ):
            self.assertEqual(d.main(), 1)
            initialize.assert_not_called()

    def make_bundle(self):
        root = self.root / "bundle"
        root.mkdir()
        for name in d.PAYLOAD:
            (root / name).write_text("fixture")
        manifest = {
            "format": 1,
            "commit": "a" * 40,
            "platform": "linux/amd64",
            "schema": "schema1",
            "images": {
                name: f"airmedsim-{name}:aaaaaaaaaaaa-linux-amd64"
                for name in ("backend", "frontend", "postgres", "osrm")
            },
            "image_ids": dict.fromkeys(
                ("backend", "frontend", "postgres", "osrm"), "sha256:" + "a" * 64
            ),
            "files": {n: d.digest(root / n) for n in d.PAYLOAD},
        }
        d.atomic_json(root / "manifest.json", manifest)
        return root, d.digest(root / "manifest.json"), manifest

    def test_payload_mismatch(self):
        root, sha, _ = self.make_bundle()
        (root / "compose.yml").write_text("changed")
        with self.assertRaisesRegex(d.Blocked, "payload SHA"):
            d.bundle(str(root), sha)

    def test_manifest_requires_external_hash(self):
        root, _, _ = self.make_bundle()
        with self.assertRaisesRegex(d.Blocked, "trusted manifest"):
            d.bundle(str(root), None)

    def test_dirty_prepare_refuses_before_build(self):
        with patch.object(d, "run", return_value=" M owner-file") as run:
            with self.assertRaisesRegex(d.Blocked, "clean checkout"):
                d.prepare(
                    str(self.root),
                    str(self.root.parent / "unused-bundle"),
                    "linux/amd64",
                )
            self.assertEqual(run.call_count, 1)

    def test_unknown_restore_identity_no_docker(self):
        folder = self.root / "backups" / "one"
        folder.mkdir(parents=True)
        d.atomic_json(folder / "backup.json", {"identity": "wrong"})
        with patch.object(d, "run") as run, self.assertRaises(d.Blocked):
            d.verify_restore(
                {"identity": "real", "state_dir": str(self.root)},
                self.root,
                {},
                str(folder),
            )
        run.assert_not_called()

    def test_interrupted_backup_never_valid(self):
        (self.root / "backups").mkdir()
        c = {"state_dir": str(self.root)}
        with (
            patch.object(d, "compose", side_effect=d.Blocked("interrupted")),
            self.assertRaises(d.Blocked),
        ):
            d.backup(c, self.root, {})
        self.assertEqual(list(self.root.glob("backups/*/backup.json")), [])

    def test_stale_verification(self):
        (self.root / "receipts").mkdir()
        d.atomic_json(
            self.root / "receipts" / "restore.json",
            {"time": 0, "identity": "x", "schema": "s"},
        )
        with self.assertRaisesRegex(d.Blocked, "stale"):
            d.verified_backup({"state_dir": str(self.root), "identity": "x"}, "s")

    def test_failed_readiness_not_accepted(self):
        root, sha, m = self.make_bundle()
        state = self.root / "state"
        state.mkdir()
        (state / "postgres").mkdir()
        (state / "receipts").mkdir()
        releases = self.root / "releases"
        releases.mkdir()
        c = {"state_dir": str(state), "releases_dir": str(releases), "identity": "x"}
        with (
            patch.object(d, "preflight", return_value="data"),
            patch.object(d, "compose"),
            patch.object(d, "acceptance", side_effect=d.Blocked("OSRM failed")),
            self.assertRaises(d.Blocked),
        ):
            d.apply(c, root, m, sha)
        self.assertFalse((state / "current.json").exists())
        self.assertFalse(
            d.read_json(state / "receipts" / "deployment.json")["accepted"]
        )

    def make_state(self):
        state = self.root / "state"
        releases = self.root / "releases"
        for name in ("postgres", "receipts", "backups", "cache", "results"):
            (state / name).mkdir(parents=True)
        releases.mkdir()
        return state, releases

    def test_failed_first_install_records_diagnostic_identity(self):
        # A first apply that fails after PostgreSQL initialization must stay
        # inspectable and stoppable; otherwise the operator cannot reconcile it.
        root, sha, m = self.make_bundle()
        state, releases = self.make_state()
        c = {"state_dir": str(state), "releases_dir": str(releases), "identity": "x"}
        with (
            patch.object(d, "preflight", return_value="data"),
            patch.object(d, "compose"),
            patch.object(d, "acceptance", side_effect=d.Blocked("readiness")),
            self.assertRaises(d.Blocked),
        ):
            d.apply(c, root, m, sha)
        attempt = d.read_json(state / "receipts" / "attempt.json", private=True)
        self.assertEqual(attempt["manifest_sha256"], sha)
        with patch.object(d, "dataset", return_value="data"):
            target, _, _ = d.diagnostic_target(c)
        self.assertEqual(target.parent, releases)

    def test_partial_install_refuses_a_different_release(self):
        # Reconciliation is only for this tool's own identical payload; it must
        # never adopt pre-existing or substituted database state.
        root, sha, m = self.make_bundle()
        state, releases = self.make_state()
        (state / "postgres" / "PG_VERSION").write_text("16")
        d.atomic_json(
            state / "receipts" / "attempt.json",
            {
                "identity": "x",
                "release": str(releases / "other"),
                "manifest_sha256": "b" * 64,
                "dataset": "data",
            },
        )
        (state / "receipts" / "attempt.json").chmod(0o600)
        c = {"state_dir": str(state), "releases_dir": str(releases), "identity": "x"}
        with (
            patch.object(d, "preflight", return_value="data"),
            patch.object(d, "compose") as compose,
            self.assertRaises(d.Blocked),
        ):
            d.apply(c, root, m, sha)
        compose.assert_not_called()

    def test_restore_waits_for_init_and_uses_an_empty_database(self):
        # pg_isready also accepts the image's temporary bootstrap server, whose
        # shutdown kills an in-flight restore, and the PostGIS image preseeds
        # tiger/topology into the default database, which collides with a dump.
        folder = self.root / "backups" / "one"
        folder.mkdir(parents=True)
        for name in ("database.dump", "globals.sql"):
            (folder / name).write_text("fixture")
            (folder / name).chmod(0o600)
        record = {
            "identity": "x",
            "schema": "schema1",
            "files": {
                n: d.digest(folder / n) for n in ("database.dump", "globals.sql")
            },
        }
        d.atomic_json(folder / "backup.json", record)
        (folder / "backup.json").chmod(0o600)
        (self.root / "receipts").mkdir()
        calls = []
        logs = iter(["starting", "init process complete"])
        names = []

        def fake_run(argv, **kwargs):
            calls.append(list(argv))
            if argv[1] == "volume" and argv[2] == "create":
                names.append(argv[-1])
            if argv[:2] == ["docker", "logs"]:
                return next(logs, "init process complete")
            if argv[1] == "inspect":
                return json.dumps(
                    [
                        {
                            "Config": {"Labels": {"org.airmedsim.restore": "x"}},
                            "HostConfig": {"NetworkMode": "none"},
                            "Mounts": [{"Type": "volume", "Name": names[0]}],
                        }
                    ]
                )
            if argv[1] == "volume" and argv[2] == "inspect":
                return json.dumps([{"Labels": {"org.airmedsim.restore": "x"}}])
            if argv[1] == "create":
                return "a" * 64
            if "alembic_version" in argv[-1]:
                return "schema1"
            return ""

        c = {"state_dir": str(self.root), "identity": "x"}
        m = {"images": {"postgres": "postgres:test"}}
        with patch.object(d, "run", side_effect=fake_run), patch.object(d, "time") as t:
            t.monotonic.side_effect = range(1000)
            t.time.return_value = 0
            d.verify_restore(c, self.root, m, str(folder))
        # Readiness must consult the entrypoint marker, not pg_isready alone.
        self.assertTrue(any(a[:2] == ["docker", "logs"] for a in calls))
        restore = next(a for a in calls if "pg_restore" in a)
        created = next(a for a in calls if "CREATE DATABASE" in a[-1])
        self.assertIn("TEMPLATE template0", created[-1])
        target = restore[restore.index("-d") + 1]
        self.assertNotEqual(target, "airmedsim")
        self.assertIn(target, created[-1])

    def test_preflight_read_only(self):
        root, _, m = self.make_bundle()
        state = self.root / "state"
        (state / "cache").mkdir(parents=True)
        for name in ("cms_hospitals_MT.csv", "geocoded_hospitals.csv"):
            (state / "cache" / name).write_text("fixture")
        c = {"state_dir": str(state), "ingress_port": 49199}
        before = sorted(str(p) for p in self.root.rglob("*"))
        with (
            patch.object(d, "docker_info", return_value="linux/amd64"),
            patch.object(
                d,
                "run",
                return_value=json.dumps(
                    [
                        {
                            "Architecture": "amd64",
                            "Os": "linux",
                            "Id": "sha256:" + "a" * 64,
                        }
                    ]
                ),
            ),
            patch.object(d, "dataset", return_value="fingerprint"),
            patch.object(d, "compose") as compose,
        ):
            d.preflight(c, root, m)
            self.assertEqual(compose.call_args.args[3], ["config", "--quiet"])
        self.assertEqual(before, sorted(str(p) for p in self.root.rglob("*")))


if __name__ == "__main__":
    unittest.main()
