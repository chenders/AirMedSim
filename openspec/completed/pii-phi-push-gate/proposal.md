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

## Status: COMPLETE 2026-12-14

Merged as PR #69 (merge commit `0fe9453`) after 10 independent review rounds
(`openai-codex/gpt-6.3-astra`, high); final PASS at head `908be17`. The required
status check "PII/PHI scan" is enforced on `main` by ruleset 29457411. Owner
approved completion and archiving on 2026-12-14 ("approve and complete
pii-phi-push-gate and docker-one-command-dev").

Deferred (non-blocking review P3s, follow-up candidates): separate the hook's
message for scanner errors (exit 2) from findings; run `ls-remote` lazily only
when a new branch needs it; extend detectors for the documented known limits.

## Approval
Owner request 2026-12-14: "add a PII/PHI-filter and rejecting pre-push and CI
test before pushing anything" (approval + apply).
