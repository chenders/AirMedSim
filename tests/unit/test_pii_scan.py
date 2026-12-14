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
        ):
            with self.subTest(line=line):
                self.assertEqual(kinds(line), set())

    def test_mask_exact(self):
        self.assertEqual(pii.mask(SSN), "12*******89")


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
            [sys.executable, "scripts/pii_scan.py", *args],
            cwd=self.dir,
            capture_output=True,
            text=True,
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

    def test_non_ascii_and_quoted_filenames(self):
        base = self.git("rev-parse", "HEAD")
        names = ["données.csv", 'we"ird.txt']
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

    def test_reasoned_entry_suppresses(self):
        (self.dir / ".pii-scan-allow").write_text("pub/*.csv  # public directory\n")
        (self.dir / "pub").mkdir()
        self.commit("pub", {"pub/h.csv": "(406) 442-2480\n"})
        self.assertEqual(self.scan("--all").returncode, 0)


@unittest.skipUnless(shutil.which("bash"), "needs bash")
class TestHook(GitRepo):
    """hooks/pre-push must exclude only commits already on the DESTINATION remote."""

    def run_hook(self, remote, local_sha):
        hooks = self.dir / "hooks"
        hooks.mkdir(exist_ok=True)
        shutil.copy(HOOK, hooks / "pre-push")
        # Only the PII section: the rest of the hook needs the Poetry toolchain.
        text = (hooks / "pre-push").read_text()
        start = text.index("PII_SCANNER=")
        end = text.index('echo "✅ No PII/PHI found"')
        (hooks / "pii-only.sh").write_text(text[start:end])
        zero = "0" * 40
        return subprocess.run(
            ["bash", str(hooks / "pii-only.sh"), remote, "url"],
            cwd=self.dir,
            input=f"refs/heads/x {local_sha} refs/heads/x {zero}\n",
            capture_output=True,
            text=True,
            env={**os.environ, "LC_ALL": "C"},
        )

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
        r = self.run_hook("dest", leak)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("c.txt:1: ssn", r.stdout)
        # Already published to the destination: excluded, clean.
        self.git("push", "-q", "dest", "main")
        r = self.run_hook("dest", leak)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
