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
  * path:   add ``<glob>  # <reason>`` to ``.pii-scan-allow``; a reason is
            required and match-everything globs are rejected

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
BINARY_SNIFF = 8192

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
# Not adjacent to word chars or a decimal point: floats like 497.2045333405606
# have long fractional digit runs that can pass Luhn by chance.
# The whole run of digit groups is matched; card_in() then tries every
# contiguous group window, so dates or expiries on either side cannot hide a card.
CARD = re.compile(r"(?<![0-9A-Za-z.])\d+(?:[ -]\d+)*(?![0-9A-Za-z]|\.\d)")
# Bounded and anchored to a token start so a long run without "@" stays linear.
EMAIL = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.){1,8}[A-Za-z]{2,24}"
)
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
    # Case-insensitive label only: the name itself must be capitalized words,
    # so code like `patient_name = name or fallback` is not a finding.
    r"\b(?i:patient[_ ]?name|pt[_ ]?name)"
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


# Kinds whose value is mostly letters: show only the first character, so short
# names (``Li Wu``) are not effectively printed in full.
_WORDY = {"patient-name", "email"}


def _is_card(digits: str) -> bool:
    return (
        13 <= len(digits) <= 19
        and digits[0] in "23456"
        and len(set(digits)) > 1
        and luhn(digits)
    )


def card_in(run: str) -> str:
    """Return a card number inside a run of digit groups, or "".

    Every contiguous window of separator-delimited groups totalling 13-19
    digits is tried (linear: windows stop growing past 19 digits), so adjacent
    numbers such as an expiry before or after the card do not hide it. An
    unseparated run is only tested whole, to keep false positives rare.
    """
    groups = re.split(r"[ -]", run)
    for i in range(len(groups)):
        total = 0
        for j in range(i, len(groups)):
            total += len(groups[j])
            if total > 19:
                break
            if total >= 13 and _is_card("".join(groups[i : j + 1])):
                return " ".join(groups[i : j + 1])
    return ""


def mask(value: str, kind: str = "") -> str:
    v = value.strip()
    if kind in _WORDY:
        return v[:1] + "*" * max(len(v) - 1, 3)
    return v[:2] + "*" * max(len(v) - 4, 1) + v[-2:] if len(v) > 4 else "****"


def scan_line(line: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for m in SSN.finditer(line):
        found.append(("ssn", m.group(0)))
    for m in CARD.finditer(line):
        card = card_in(m.group(0))
        if card:
            found.append(("payment-card", card))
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


class AllowlistError(ValueError):
    pass


def load_allow_globs(root: Path, rev: str | None = None) -> list[str]:
    """Parse ``.pii-scan-allow``: each entry is ``<glob>  # <reason>``.

    With ``rev``, the allowlist is read from that commit (absent = empty), so a
    history scan honours the exemptions committed with the pushed code, not
    whatever happens to be in the working tree.
    """
    if rev is None:
        p = root / ALLOW_FILE
        if not p.exists():
            return []
        text = p.read_text(encoding="utf-8")
    else:
        try:
            text = git_bytes(root, "show", f"{rev}:{ALLOW_FILE}").decode("utf-8")
        except subprocess.CalledProcessError:
            return []  # no allowlist committed at that revision
    globs = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        glob, sep, reason = line.partition("#")
        glob = glob.strip()
        if not sep or not reason.strip():
            raise AllowlistError(f"{ALLOW_FILE}:{n}: entry needs an inline '# reason'")
        if fnmatch.fnmatch("a/b/c.txt", glob) and fnmatch.fnmatch("x.py", glob):
            raise AllowlistError(f"{ALLOW_FILE}:{n}: glob {glob!r} matches everything")
        globs.append(glob)
    return globs


def git_bytes(root: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True
    ).stdout


_C_ESCAPES = {
    "a": 7,
    "b": 8,
    "t": 9,
    "n": 10,
    "v": 11,
    "f": 12,
    "r": 13,
    '"': 34,
    "\\": 92,
}


def unquote_git_path(raw: str) -> str:
    """Undo git's C-style path quoting (run with ``core.quotePath=true``, so the
    quoted body is pure ASCII with octal escapes for every non-ASCII byte)."""
    if not (raw.startswith('"') and raw.endswith('"')):
        return raw
    body, out, i = raw[1:-1], bytearray(), 0
    while i < len(body):
        ch = body[i]
        if ch != "\\":
            out += ch.encode("utf-8")
            i += 1
        elif body[i + 1 : i + 4].isdigit() and len(body[i + 1 : i + 4]) == 3:
            out.append(int(body[i + 1 : i + 4], 8))
            i += 4
        else:
            out.append(
                _C_ESCAPES.get(body[i + 1 : i + 2], ord(body[i + 1 : i + 2] or "\\"))
            )
            i += 2
    return out.decode("utf-8", "replace")


def is_binary(path: Path) -> bool:
    with path.open("rb") as fh:
        return b"\0" in fh.read(BINARY_SNIFF)


def scan_file(path: Path) -> list[tuple[int, str, str]] | None:
    """Scan a working-tree file line by line. ``None`` means binary (skipped).

    Read errors propagate (fail closed) rather than reporting clean.
    """
    if is_binary(path):
        return None
    out: list[tuple[int, str, str]] = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            if ALLOW_MARK not in line:
                out.extend((n, kind, val) for kind, val in scan_line(line))
    return out


INDEX = re.compile(r"^index [0-9a-f]+\.\.([0-9a-f]+)")
# The new side is the final `and <path> differ`; git leaves spaces unquoted.
BINARY = re.compile(r'^Binary files .* and ("b/(?:[^"\\]|\\.)*"|b/.*) differ$')
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")


def scan_history(root: Path, revs: list[str], globs: list[str]) -> tuple[int, int]:
    """Scan the lines added by every commit selected by ``revs``.

    Parses ``git log -p`` with explicit header/hunk state, so added content that
    itself starts with ``++`` or ``commit`` is never mistaken for a header.
    """
    log = git_bytes(
        root,
        "-c",
        "core.quotePath=true",
        "-c",
        "diff.noprefix=false",
        "log",
        "-p",
        "-m",
        "--unified=0",
        "--no-color",
        "--no-ext-diff",
        "--no-textconv",
        "--full-index",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        "--format=commit %h",
        *revs,
    ).decode("utf-8", "replace")
    commit, path, lineno, findings, commits = "", "", 0, 0, 0
    in_hunk, new_blob = False, ""
    for raw in log.split("\n"):
        if in_hunk and raw[:1] in ("+", "-", " ", "\\"):
            if raw.startswith("+"):
                if path and ALLOW_MARK not in raw:
                    for kind, val in scan_line(raw[1:]):
                        findings += 1
                        print(f"{commit} {path}:{lineno}: {kind}: {mask(val, kind)}")
                lineno += 1
            continue
        in_hunk = False
        if raw.startswith("commit "):
            commit, commits, path = raw.split()[1], commits + 1, ""
        elif raw.startswith("diff --git "):
            path, new_blob = "", ""
        elif raw.startswith("index "):
            m = INDEX.match(raw)
            new_blob = m.group(1) if m else ""
        elif raw.startswith("Binary files "):
            # Git suppressed the text (binary content or a `-diff` attribute):
            # read the blob itself and scan it unless it really is binary.
            m = BINARY.match(raw)
            target = unquote_git_path(m.group(1)) if m else ""
            # Path unparsable: still scan the blob (conservative), label "?".
            bpath = target[2:] if target.startswith("b/") else "?"
            if new_blob.strip("0") and not any(
                fnmatch.fnmatch(bpath, g) for g in globs
            ):
                data = git_bytes(root, "cat-file", "blob", new_blob)
                if b"\0" not in data[:BINARY_SNIFF]:
                    text = data.decode("utf-8", "replace")
                    for n, line in enumerate(text.splitlines(), 1):
                        if ALLOW_MARK in line:
                            continue
                        for kind, val in scan_line(line):
                            findings += 1
                            print(f"{commit} {bpath}:{n}: {kind}: {mask(val, kind)}")
        elif raw.startswith("+++ "):
            # git appends a tab to paths that contain spaces
            target = unquote_git_path(raw[4:].rstrip("\t"))
            path = target[2:] if target.startswith("b/") else ""
            if path and any(fnmatch.fnmatch(path, g) for g in globs):
                path = ""
        elif raw.startswith("@@"):
            m = HUNK.match(raw)
            lineno, in_hunk = (int(m.group(1)) if m else 0), True
    return findings, commits


def report(findings: int) -> int:
    if findings:
        print(
            f"\npii-scan: {findings} possible PII/PHI finding(s). Remove the data, or if it"
            f"\nis not personal (e.g. a public facility number), mark the line"
            f"\n'{ALLOW_MARK}' or add '<glob>  # <reason>' to {ALLOW_FILE}.",
            file=sys.stderr,
        )
        return 1
    return 0


def main() -> int:
    # Paths and values are UTF-8 regardless of the console code page (Windows).
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all", action="store_true", help="scan all tracked files")
    ap.add_argument("--range", help="scan lines added by commits (git rev-list args)")
    a = ap.parse_args()

    try:
        root = Path(
            git_bytes(Path.cwd(), "rev-parse", "--show-toplevel").decode().strip()
        )
        if a.range:
            revs = a.range.split()
            tip = revs[0].split("..")[-1] or "HEAD"
            globs = load_allow_globs(root, tip)
            findings, commits = scan_history(root, revs, globs)
            if not report(findings):
                print(f"pii-scan: clean ({commits} commit(s) checked)")
            return 1 if findings else 0
        globs = load_allow_globs(root)
        if a.all:
            files = [
                f.decode("utf-8", "surrogateescape")
                for f in git_bytes(root, "ls-files", "-z").split(b"\0")
                if f
            ]
        else:
            files = [str(Path(f).resolve().relative_to(root)) for f in a.files]
    except AllowlistError as e:
        print(f"pii-scan: {e}", file=sys.stderr)
        return 2
    except (subprocess.CalledProcessError, ValueError, OSError) as e:
        print(f"pii-scan: cannot determine what to scan: {e}", file=sys.stderr)
        return 2

    findings = scanned = binary = links = 0
    for rel in files:
        if any(fnmatch.fnmatch(rel, g) for g in globs):
            continue
        path = root / rel
        if path.is_symlink():
            links += 1  # a link's content is its target path, not data
            continue
        if not path.is_file():
            print(f"pii-scan: cannot scan {rel}: not a readable file", file=sys.stderr)
            return 2
        try:
            result = scan_file(path)
        except OSError as e:
            print(f"pii-scan: cannot read {rel}: {e}", file=sys.stderr)
            return 2
        if result is None:
            binary += 1
            continue
        scanned += 1
        for n, kind, val in result:
            findings += 1
            print(f"{rel}:{n}: {kind}: {mask(val, kind)}")
    if report(findings):
        return 1
    print(
        f"pii-scan: clean ({scanned} text file(s) scanned, {binary} binary"
        f" and {links} symlink(s) skipped)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
