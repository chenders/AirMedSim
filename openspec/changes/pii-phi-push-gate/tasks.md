# Tasks
- [x] 1. Scanner with masking, allowlist, history (`--range`) and tree (`--all`) modes
- [x] 2. Calibrate on repo: allowlist public CMS hospital directory and lockfiles;
  require digit-heavy MRNs so synthetic IDs pass. `--all` clean (323 files).
- [x] 3. Self-test `tests/unit/test_pii_scan.py` (26 tests after three independent
  review rounds; Windows-safe)
- [x] 4. Pre-push hook rejects SSN added then deleted in later commit (verified in scratch repo)
- [x] 5. CI workflow `pii-scan.yml`
- [x] 6. Hook installed as a copy plus `.git/hooks/pii_scan.py` fallback, so branches
  without the scanner are still gated (verified: SSN on a `main`-based branch rejected)
- [x] 7. Mark "PII/PHI scan" a required status check on `main` (ruleset 29457411 `main: require PII/PHI scan`, added 2026-12-14 at owner request)
- [x] 8. Review rounds 1-3 fixed (parser state, quoting, -diff blobs incl. spaced
  names, card+expiry, bounded email, fail-closed inputs, destination-advertised
  exclusions via `git ls-remote`). Symlinks are intentionally skipped and counted.
- [x] 9. CI: Playwright job pinned to `ubuntu-24.04` (runner image moved to 26.04).
