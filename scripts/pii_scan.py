#!/usr/bin/env python3
"""Reject PII/PHI before it leaves the machine (pre-push) or lands (CI).

Scans text content for high-signal personal / health identifiers:
SSNs, payment card numbers (Luhn-checked), personal email addresses,
US phone numbers, labelled dates of birth, labelled medical record /
patient identifiers, and labelled patient names.

Usage:
  scripts/pii_scan.py --all                 scan every tracked file
  scripts/pii_scan.py --range BASE..HEAD    scan lines added by every commit in a
                                            range (any git rev-list arguments)
  scripts/pii_scan.py FILE [FILE ...]       scan specific files

Suppression (use sparingly, reviewed in PRs):
  * inline: append ``pii-scan: allow`` in a comment on the same line
  * path:   add a glob to ``.pii-scan-allow`` (one per line, # comments)

Exit status: 0 clean, 1 findings, 2 usage/git error.
Matched values are masked in output so the scan itself never leaks them.
"""

from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

ALLOW_MARK = "pii-scan: allow"
ALLOW_FILE = ".pii-scan-allow"
MAX_BYTES = 2_000_000

# Domains that are never personal: RFC 2606 examples, vendors, our own infra.
SAFE_EMAIL_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "test.com",
    "localhost",
    "users.noreply.github.com",
    "noreply.github.com",
}
SAFE_EMAIL_LOCALS = {"noreply", "no-reply", "donotreply", "admin", "support", "info"}

SSN = re.compile(r"(?<![\d-])(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\d-])")
CARD = re.compile(r"(?<![0-9A-Za-z])(?:\d[ -]?){12,18}\d(?![0-9A-Za-z])")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
PHONE = re.compile(
    r"(?<![\w.-])(?:\+?1[ .-]?)?\(?([2-9]\d{2})\)?[ .-]([2-9]\d{2})[ .-](\d{4})(?![\w-])"
)
LABEL = r"[\"']?\s*[:=]\s*[\"']?"
DOB = re.compile(
    r"(?i)\b(?:dob|date[_ ]?of[_ ]?birth|birth[_ ]?date)"
    + LABEL
    + r"(\d{1,4}[/-]\d{1,2}[/-]\d{1,4})"
)
MRN = re.compile(
    r"(?i)\b(?:mrn|medical[_ ]?record(?:[_ ]?(?:number|no|num))?|patient[_ ]?id)"
    + LABEL
    + r"((?:[A-Za-z]{1,3}-?)?\d{5,}(?![\w-]))"
)
PATIENT_NAME = re.compile(
    r"(?i)\b(?:patient[_ ]?name|pt[_ ]?name)"
    + LABEL
    + r"([A-Z][a-z]+(?:[ ,]+[A-Z][a-z]+)+)"
)


def luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def mask(value: str) -> str:
    v = value.strip()
    return v[:2] + "*" * max(len(v) - 4, 1) + v[-2:] if len(v) > 4 else "****"


def scan_line(line: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for m in SSN.finditer(line):
        found.append(("ssn", m.group(0)))
    for m in CARD.finditer(line):
        digits = re.sub(r"\D", "", m.group(0))
        if (
            13 <= len(digits) <= 19
            and digits[0] in "3456"
            and luhn(digits)
            and len(set(digits)) > 1
        ):
            found.append(("payment-card", m.group(0)))
    for m in EMAIL.finditer(line):
        local, _, domain = m.group(0).lower().partition("@")
        if domain in SAFE_EMAIL_DOMAINS or any(
            domain.endswith("." + d) for d in SAFE_EMAIL_DOMAINS
        ):
            continue
        if local in SAFE_EMAIL_LOCALS or domain.endswith(
            (".png", ".jpg", ".svg", ".js", ".css")
        ):
            continue
        found.append(("email", m.group(0)))
    for m in PHONE.finditer(line):
        if m.group(2) == "555":  # reserved fictional exchange
            continue
        found.append(("phone", m.group(0)))
    for rx, kind in (
        (DOB, "date-of-birth"),
        (MRN, "medical-record-id"),
        (PATIENT_NAME, "patient-name"),
    ):
        for m in rx.finditer(line):
            found.append((kind, m.group(1)))
    return found


def load_allow_globs(root: Path) -> list[str]:
    p = root / ALLOW_FILE
    if not p.exists():
        return []
    return [
        ln.strip()
        for ln in p.read_text().splitlines()
        if ln.strip() and not ln.startswith("#")
    ]


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def scan_file(path: Path) -> list[tuple[int, str, str]]:
    try:
        data = path.read_bytes()
    except OSError:
        return []
    if len(data) > MAX_BYTES or b"\0" in data[:8192]:
        return []  # binary or huge artefact; not scanned as text
    out = []
    for n, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
        if ALLOW_MARK in line:
            continue
        out.extend((n, kind, val) for kind, val in scan_line(line))
    return out


def scan_history(root: Path, revs: list[str], globs: list[str]) -> tuple[int, int]:
    """Scan the added lines of every commit selected by ``revs``."""
    log = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "log",
            "-p",
            "-m",
            "--unified=0",
            "--no-color",
            "--no-ext-diff",
            "--format=commit %h",
            *revs,
        ],
        check=True,
        capture_output=True,
        text=True,
        errors="replace",
    ).stdout
    commit, path, lineno, findings, commits = "", "", 0, 0, 0
    for raw in log.splitlines():
        if raw.startswith("commit "):
            commit, commits = raw.split()[1], commits + 1
        elif raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else ""
        elif raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            lineno = int(m.group(1)) if m else 0
        elif raw.startswith("+") and path:
            if (
                not any(fnmatch.fnmatch(path, g) for g in globs)
                and ALLOW_MARK not in raw
            ):
                for kind, val in scan_line(raw[1:]):
                    findings += 1
                    print(f"{commit} {path}:{lineno}: {kind}: {mask(val)}")
            lineno += 1
    return findings, commits


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all", action="store_true", help="scan all tracked files")
    ap.add_argument("--range", help="scan files changed in BASE..HEAD")
    a = ap.parse_args()

    try:
        root = Path(git("rev-parse", "--show-toplevel").strip())
        if a.all:
            files = git("-C", str(root), "ls-files").splitlines()
        elif a.range:
            files = []
        else:
            files = [str(Path(f).resolve().relative_to(root)) for f in a.files]
    except (subprocess.CalledProcessError, ValueError) as e:
        print(f"pii-scan: cannot determine files: {e}", file=sys.stderr)
        return 2

    globs = load_allow_globs(root) + [
        ALLOW_FILE,
        "scripts/pii_scan.py",
        "tests/unit/test_pii_scan.py",
    ]
    findings = 0
    if a.range:
        try:
            findings, commits = scan_history(root, a.range.split(), globs)
        except subprocess.CalledProcessError as e:
            print(f"pii-scan: git log failed: {e.stderr.strip()}", file=sys.stderr)
            return 2
        files = [f"{commits} commit"]
    for rel in files if not a.range else []:
        if any(fnmatch.fnmatch(rel, g) for g in globs):
            continue
        for n, kind, val in scan_file(root / rel):
            findings += 1
            print(f"{rel}:{n}: {kind}: {mask(val)}")

    if findings:
        print(
            f"\npii-scan: {findings} possible PII/PHI finding(s). Remove the data, or if it is"
            f"\nnot personal (e.g. a public facility number), mark the line '{ALLOW_MARK}'"
            f"\nor add the path to {ALLOW_FILE}.",
            file=sys.stderr,
        )
        return 1
    print(
        f"pii-scan: clean ({files[0] + '(s)' if a.range else str(len(files)) + ' file(s)'} checked)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
