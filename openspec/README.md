# OpenSpec — AirMedSim

Tracks capability work for AirMedSim under the tiered OpenSpec work gate.

## Start here

- **[`NOW.md`](NOW.md) — the ordered work queue.** This is the only priority
  list. `changes/` is not a queue; do not browse it to decide what is next.

## Directory contract

- [`NOW.md`](NOW.md) — ordered priority of what matters now (rewrite freely)
- [`changes/`](changes/) — active work only (roughly ≤10 folders)
- [`completed/`](completed/) — shipped/closed history (including git backfill)
- [`changes/archive/`](changes/archive/) — tooling compatibility; prefer `completed/`
- [`specs/`](specs/) — living capability specs after archive/merge
- Portable gate pack for other repos: moved to [`pi-infra/docs/portable-work-gate.md`](https://github.com/chenders/pi-infra/blob/main/docs/portable-work-gate.md)

## Gate

Classify work by tier before acting; when unsure, treat it as **T2**.

| Tier | Work | Gate |
| --- | --- | --- |
| T0 | Read-only investigation, answering questions | None |
| T1 | Small safe reversible fix (≤3 files, no contract change) | Owner may just ask |
| T2 | Behavior/API/schema/config/Docker-contract/process | Change + approval + apply ask |
| T3 | Deploy, secrets, irreversible data loss, unauthorized paid spend | T2 + explicit authorization |

One clear owner go-ahead counts as approval **and** apply. The full policy is in
the global `~/AGENTS.md` and this repo's `AGENTS.md`.

## Historical backfill

See [`completed/README.md`](completed/README.md) for the retroactive epoch index
built from git history after the owner requested a full backfill.

## Applied changes

| Change | Status |
| --- | --- |
| [openspec-gate-and-tracking](completed/openspec-gate-and-tracking/proposal.md) | Applied process setup (`skip_specs`); archived |
| [docker-stack-readiness-audit](completed/docker-stack-readiness-audit/proposal.md) | Complete investigation (`skip_specs`); archived |
| [tiered-work-gate-cross-project](completed/tiered-work-gate-cross-project/proposal.md) | Applied 2026-12-14 — tiered gate + `NOW.md`; archived (2 deferrals in `NOW.md`) |
| [docker-one-command-dev](completed/docker-one-command-dev/proposal.md) | Complete 2026-12-14 — `make up` / `make down` (PRs #70, #71); archived |
| [pii-phi-push-gate](completed/pii-phi-push-gate/proposal.md) | Complete 2026-12-14 — pre-push + required CI PII/PHI gate (PR #69); archived |

Completion is recorded here and in git; `AGENTS.md` deliberately does not keep a
changelog or task list.
