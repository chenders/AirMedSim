# Tasks
- [x] 1. Scanner with masking, allowlist, history (`--range`) and tree (`--all`) modes
- [x] 2. Calibrate on repo: allowlist public CMS hospital directory and lockfiles;
  require digit-heavy MRNs so synthetic IDs pass. `--all` clean (323 files).
- [x] 3. Self-test `tests/unit/test_pii_scan.py` (9 tests, pass)
- [x] 4. Pre-push hook rejects SSN added then deleted in later commit (verified in scratch repo)
- [x] 5. CI workflow `pii-scan.yml`
- [ ] 6. Owner: mark "PII/PHI scan" a required status check on `main` (repo setting)
