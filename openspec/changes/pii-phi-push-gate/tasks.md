# Tasks
- [x] 1. Scanner with masking, allowlist, history (`--range`) and tree (`--all`) modes
- [x] 2. Calibrate on repo: allowlist public CMS hospital directory and lockfiles;
  require digit-heavy MRNs so synthetic IDs pass. `--all` clean (323 files).
- [x] 3. Self-test `tests/unit/test_pii_scan.py` (9 tests, pass)
- [x] 4. Pre-push hook rejects SSN added then deleted in later commit (verified in scratch repo)
- [x] 5. CI workflow `pii-scan.yml`
- [x] 6. Hook installed as a copy plus `.git/hooks/pii_scan.py` fallback, so branches
  without the scanner are still gated (verified: SSN on a `main`-based branch rejected)
- [x] 7. Mark "PII/PHI scan" a required status check on `main` (ruleset 29457411 `main: require PII/PHI scan`, added 2026-12-14 at owner request)
