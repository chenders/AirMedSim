"""Self-test for scripts/pii_scan.py and hooks/pre-push (stdlib only).

Runs under pytest or ``python -m unittest``. Integration cases build throwaway
git repositories, so they exercise the real git output the gate parses.
"""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCANNER = REPO / "scripts" / "pii_scan.py"
HOOK = REPO / "hooks" / "pre-push"
SSN = "123-45-6789"

_SPEC = importlib.util.spec_from_file_location("pii_scan", SCANNER)
assert _SPEC is not None and _SPEC.loader is not None
pii = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(pii)


def kinds(line):
    return {k for k, _ in pii.scan_line(line)}


class TestDetects(unittest.TestCase):
    def test_ssn(self):
        self.assertIn("ssn", kinds(f"ssn: {SSN}"))

    def test_card_luhn(self):
        self.assertIn("payment-card", kinds("card 4111 1111 1111 1111"))

    def test_card_followed_by_expiry(self):
        self.assertIn("payment-card", kinds("card 4111 1111 1111 1111 12/30"))

    def test_card_preceded_by_date(self):
        self.assertIn("payment-card", kinds("exp 12/2030 4111 1111 1111 1111"))

    def test_many_number_groups_are_fast(self):
        import time

        start = time.monotonic()
        pii.scan_line(" ".join(["1234"] * 50_000))
        self.assertLess(time.monotonic() - start, 2.0)

    def test_mastercard_2_series(self):
        self.assertIn("payment-card", kinds("card 2223003122003222"))

    def test_personal_email(self):
        self.assertIn("email", kinds("contact jane.doe@gmail.com"))

    def test_phone(self):
        self.assertIn("phone", kinds("call (406) 442-2480"))

    def test_dob(self):
        self.assertIn("date-of-birth", kinds('"dob": "1961-04-12"'))

    def test_mrn(self):
        self.assertIn("medical-record-id", kinds("MRN: 00482913"))
        self.assertIn("medical-record-id", kinds('patient_id="MR-4482913"'))

    def test_patient_name(self):
        self.assertIn("patient-name", kinds("patient_name: John Smith"))
        self.assertIn("patient-name", kinds("PATIENT_NAME: John Smith"))


class TestIgnores(unittest.TestCase):
    def test_synthetic_and_code(self):
        for line in (
            'patient_id="patient-123"',
            'patient_id: "test-patient-1"',
            "patient_id=patient.id,",
            "ssn 000-12-3456",
            "card 4111 1111 1111 1112",  # fails Luhn
            "card 2223003122003223",  # fails Luhn
            '"distance_km": 497.2045333405606,',  # float fraction
            "sha256:aa4111111111111111111111bb",
            "user@example.com",
            "phone (406) 555-0100",
            "version 1.2.3",
            "patient_name: not available",
            "patient_name = name or fallback",
            "PATIENT_NAME: unknown person",
        ):
            with self.subTest(line=line):
                self.assertEqual(kinds(line), set())

    def test_mask_exact(self):
        self.assertEqual(pii.mask(SSN), "12*******89")

    def test_mask_hides_short_names(self):
        self.assertEqual(pii.mask("Li Wu", "patient-name"), "L****")

    def test_unquote_git_path(self):
        self.assertEqual(
            pii.unquote_git_path('"b/caf\\303\\251\\"q.csv"'), 'b/café"q.csv'
        )
        self.assertEqual(pii.unquote_git_path("b/plain.txt"), "b/plain.txt")

    def test_long_token_without_at_is_fast(self):
        import time

        start = time.monotonic()
        pii.scan_line("A" * 200_000)
        self.assertLess(time.monotonic() - start, 2.0)


class GitRepo(unittest.TestCase):
    """Throwaway repo with the scanner installed at scripts/pii_scan.py."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.git("config", "core.hooksPath", "/dev/null")
        (self.dir / "scripts").mkdir()
        shutil.copy(SCANNER, self.dir / "scripts" / "pii_scan.py")
        self.commit("base", {"README": "x\n"})

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", *args],
            cwd=cwd or self.dir,
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        ).stdout.strip()

    def commit(self, msg, files=(), remove=()):
        for name, body in dict(files).items():
            (self.dir / name).write_text(body, encoding="utf-8")
            self.git("add", "--", name)
        for name in remove:
            self.git("rm", "-q", "--", name)
        self.git("commit", "-qm", msg)
        return self.git("rev-parse", "HEAD")

    def scan(self, *args):
        return subprocess.run(
            [sys.executable, "-X", "utf8", "scripts/pii_scan.py", *args],
            cwd=self.dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )


class TestHistory(GitRepo):
    def test_add_then_delete_is_caught(self):
        base = self.git("rev-parse", "HEAD")
        self.commit("leak", {"a.txt": f"ssn {SSN}\n"})
        self.commit("hide", remove=["a.txt"])
        r = self.scan("--range", f"{base}..HEAD")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("a.txt:1: ssn", r.stdout)

    def test_content_that_looks_like_a_header(self):
        base = self.git("rev-parse", "HEAD")
        self.commit("leak", {"b.txt": f"++ b/not-a-header\ncommit fake\nssn {SSN}\n"})
        self.commit("hide", remove=["b.txt"])
        r = self.scan("--range", f"{base}..HEAD")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("b.txt:3: ssn", r.stdout)

    def test_noprefix_config_does_not_hide_paths(self):
        self.git("config", "diff.noprefix", "true")
        base = self.git("rev-parse", "HEAD")
        self.commit("leak", {"n.txt": f"ssn {SSN}\n"})
        r = self.scan("--range", f"{base}..HEAD")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("n.txt:1: ssn", r.stdout)

    def test_diff_attribute_does_not_hide_text(self):
        self.commit("attrs", {".gitattributes": "*.csv -diff\n"})
        base = self.git("rev-parse", "HEAD")
        self.commit(
            "leak", {"p.csv": f"id,ssn\n1,{SSN}\n", "patient records.csv": f"{SSN}\n"}
        )
        self.commit("hide", remove=["p.csv", "patient records.csv"])
        r = self.scan("--range", f"{base}..HEAD")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("p.csv:2: ssn", r.stdout)
        self.assertIn("patient records.csv:1: ssn", r.stdout)

    def test_missing_explicit_file_fails_closed(self):
        self.assertEqual(self.scan("no-such-file.txt").returncode, 2)

    @unittest.skipIf(
        os.name == "nt", "quote characters are invalid in Windows filenames"
    )
    def test_quoted_filenames(self):
        base = self.git("rev-parse", "HEAD")
        names = ['we"ird.txt', 'café"x.txt']
        self.commit("leak", dict.fromkeys(names, f"ssn {SSN}\n"))
        r = self.scan("--range", f"{base}..HEAD")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for n in names:
            self.assertIn(f"{n}:1: ssn", r.stdout)

    def test_non_ascii_filenames(self):
        base = self.git("rev-parse", "HEAD")
        names = ["données.csv", "patient données.csv", "patient records.txt"]
        self.commit("leak", dict.fromkeys(names, f"ssn {SSN}\n"))
        r = self.scan("--range", f"{base}..HEAD")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for n in names:
            self.assertIn(f"{n}:1: ssn", r.stdout)
        r = self.scan("--all")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for n in names:
            self.assertIn(f"{n}:1: ssn", r.stdout)

    def test_large_text_file_is_scanned(self):
        self.commit("big", {"big.csv": "a,b\n" * 700_000 + f"x,{SSN}\n"})
        r = self.scan("--all")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("big.csv:700001: ssn", r.stdout)


class TestAllowlist(GitRepo):
    def test_reason_required(self):
        (self.dir / ".pii-scan-allow").write_text("data/*.csv\n")
        self.assertEqual(self.scan("--all").returncode, 2)

    def test_match_everything_rejected(self):
        (self.dir / ".pii-scan-allow").write_text("*  # everything\n")
        r = self.scan("--all")
        self.assertEqual(r.returncode, 2)
        self.assertIn("matches everything", r.stderr)

    def test_history_uses_allowlist_of_pushed_tip(self):
        base = self.git("rev-parse", "HEAD")
        (self.dir / "pub").mkdir()
        self.commit("leak", {"pub/h.csv": f"{SSN}\n"})
        tip = self.git("rev-parse", "HEAD")
        # An uncommitted exemption in the working tree must not suppress it.
        (self.dir / ".pii-scan-allow").write_text("pub/*.csv  # local only\n")
        r = self.scan("--range", f"{base}..{tip}")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        # An exemption committed with the pushed code is honoured even if the
        # working tree (another branch) has none.
        self.commit("allow", {".pii-scan-allow": "pub/*.csv  # public directory\n"})
        tip2 = self.git("rev-parse", "HEAD")
        (self.dir / ".pii-scan-allow").unlink()
        r = self.scan("--range", f"{base}..{tip2}")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_reasoned_entry_suppresses(self):
        (self.dir / ".pii-scan-allow").write_text("pub/*.csv  # public directory\n")
        (self.dir / "pub").mkdir()
        self.commit("pub", {"pub/h.csv": "(406) 442-2480\n"})
        self.assertEqual(self.scan("--all").returncode, 0)


# On Windows runners `bash` is usually the WSL launcher (no distro), not the
# Git-for-Windows bash that actually runs hooks; the scanner tests still run.
@unittest.skipIf(
    os.name == "nt", "hook runs under Git-for-Windows bash, not modelled here"
)
@unittest.skipUnless(shutil.which("bash"), "needs bash")
class TestHook(GitRepo):
    """hooks/pre-push must exclude only commits already on the DESTINATION remote."""

    def run_hook(self, remote, url, local_sha, path=None):
        hooks = self.dir / "hooks"
        hooks.mkdir(exist_ok=True)
        shutil.copy(HOOK, hooks / "pre-push")
        # Only the PII section: the rest of the hook needs the Poetry toolchain.
        text = (hooks / "pre-push").read_text(encoding="utf-8")
        start = text.index("PII_SCANNER=")
        end = text.index('echo "✅ No PII/PHI found"')
        (hooks / "pii-only.sh").write_text(
            text[start:end], encoding="utf-8", newline="\n"
        )
        zero = "0" * 40
        return subprocess.run(
            [shutil.which("bash") or "bash", str(hooks / "pii-only.sh"), remote, url],
            cwd=self.dir,
            input=f"refs/heads/x {local_sha} refs/heads/x {zero}\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={
                **os.environ,
                "LC_ALL": "C",
                "PYTHONUTF8": "1",
                "PYTHONIOENCODING": "utf-8",
                **({"PATH": path} if path else {}),
            },
        )

    def _shim_path(self, name, with_python):
        shim = self.dir / name
        shim.mkdir()
        if with_python:
            os.symlink(sys.executable, shim / "python")
        for tool in ("git", "awk", "sort", "tr"):
            found = shutil.which(tool)
            assert found, f"{tool} not on PATH"
            os.symlink(found, shim / tool)
        return str(shim)

    def test_python_only_path(self):
        """Windows-style installs provide `python`, not `python3`."""
        leak = self.commit("leak", {"d.txt": f"ssn {SSN}\n"})
        nowhere = str(self.dir / "nowhere.git")
        r = self.run_hook("none", nowhere, leak, path=self._shim_path("py", True))
        self.assertIn("d.txt:1: ssn", r.stdout, r.stdout + r.stderr)
        r = self.run_hook("none", nowhere, leak, path=self._shim_path("nopy", False))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("No Python 3 interpreter", r.stdout)

    def test_commit_on_other_remote_is_still_scanned(self):
        other = self.dir.parent / (self.dir.name + "-other.git")
        dest = self.dir.parent / (self.dir.name + "-dest.git")
        self.addCleanup(shutil.rmtree, other, ignore_errors=True)
        self.addCleanup(shutil.rmtree, dest, ignore_errors=True)
        for bare in (other, dest):
            subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
        self.git("remote", "add", "other", str(other))
        self.git("remote", "add", "dest", str(dest))
        leak = self.commit("leak", {"c.txt": f"ssn {SSN}\n"})
        self.git("push", "-q", "other", "main")  # now on refs/remotes/other/*
        r = self.run_hook("dest", str(dest), leak)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("c.txt:1: ssn", r.stdout)
        # Already published to the destination: excluded, clean.
        self.git("push", "-q", "dest", "main")
        r = self.run_hook("dest", str(dest), leak)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # Remote re-pointed at an empty repo: the stale dest/* tracking refs
        # must not exclude anything; only what the destination advertises does.
        fresh = self.dir.parent / (self.dir.name + "-fresh.git")
        self.addCleanup(shutil.rmtree, fresh, ignore_errors=True)
        subprocess.run(["git", "init", "-q", "--bare", str(fresh)], check=True)
        self.git("remote", "set-url", "dest", str(fresh))
        r = self.run_hook("dest", str(fresh), leak)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("c.txt:1: ssn", r.stdout)


if __name__ == "__main__":
    unittest.main()
