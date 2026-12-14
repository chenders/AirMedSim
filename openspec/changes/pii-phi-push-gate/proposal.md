# pii-phi-push-gate

## Why
AirMedSim models patients, transfers and hospitals. Nothing stopped real
personal or health identifiers from being committed and pushed.

## What
- `scripts/pii_scan.py` (stdlib only): detects SSNs, Luhn-valid card numbers,
  personal emails, US phone numbers, and labelled DOB / MRN / patient-name
  values. Output masks matched values.
- `hooks/pre-push`: runs the scan first, over the lines **added by every pushed
  commit** (history, not just the tip), and rejects the push on findings.
- `.github/workflows/pii-scan.yml`: unfiltered CI job (tree + PR/push commits)
  plus scanner self-test, suitable as a required check.
- Suppression: inline `pii-scan: allow`, or a reasoned glob in `.pii-scan-allow`.

## Non-goals
Not a DLP product. Known undetected forms: compact phone numbers without
separators (`+14064422480`), compact SSNs without dashes, names or dates of
birth without a label, identifiers inside binary files. Synthetic simulator IDs
(`patient-123`) are intentionally ignored. Adding patterns is follow-up work,
not part of this change.

## Approval
Owner request 2026-12-14: "add a PII/PHI-filter and rejecting pre-push and CI
test before pushing anything" (approval + apply).
