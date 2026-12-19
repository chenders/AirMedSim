# AirMedSim — NOW (work queue)

**This file is the priority order. Rewrite it freely whenever priorities move.**
Folder names under `changes/` and `completed/` are stable IDs and are never
renamed to re-rank work.

Read this table, open the change, then work its `tasks.md`. Do not treat a raw
`ls openspec/changes/` as a queue.

## Doing / next (ordered)

| # | Change | State | Why here |
| --- | --- | --- | --- |
| 1 | [`linux-deployment`](changes/linux-deployment/proposal.md) | Approved; implementation and local rehearsal complete, review/CI pending | Production `deploy/` tooling, private ingress and verified recovery; megadude acceptance remains separately gated |

## Recently applied (2026-12-14)

| Change | Outcome |
| --- | --- |
| [`docker-one-command-dev`](completed/docker-one-command-dev/proposal.md) | Complete, archived: `make up`/`make down`, fresh-volume boot, OSRM data protection (PRs #70, #71) |
| [`pii-phi-push-gate`](completed/pii-phi-push-gate/proposal.md) | Complete, archived: pre-push + CI reject PII/PHI in every pushed commit (PR #69); required check enforced (ruleset 29457411) |
| `tiered-work-gate-cross-project` | Tiered T0–T3 gate in global + repo AGENTS; `NOW.md` queue; portable pack |

## Waiting on owner

| Change | Waiting for |
| --- | --- |
| [`linux-deployment`](changes/linux-deployment/proposal.md) | Independent PR review and hosted checks before merge; authorized megadude inventory and live T3 deployment remain separate gates |

## Not now

Ideas that are deliberately not ranked. They keep stable folders (or live only
as notes) until promoted into the table above.

| Change / idea | Note |
| --- | --- |
| merge `completed/` deltas into living `openspec/specs/` | Optional archaeology; run `openspec` archive/sync when it matters |
| pii-scan follow-ups | Hook: distinct message for scanner errors vs findings; lazy `ls-remote`; detectors for documented known limits (see `completed/pii-phi-push-gate`) |
| docker/hybrid follow-ups | Atomic PBF download in `setup_osrm_region.sh`; port 5000 text in `setup_osrm.sh`; `VITE_API_URL` for test targets; Maps-key inline comments; host-mode simulation OSRM config (see `completed/docker-one-command-dev`) |
| pre-existing Playwright map e2e failures | 2 tests (ambulance icons, journey-phase markers) fail on CI since the runner was repaired; no frontend change in the 2026-12-14 stack |
| pi-infra `evaluate-openspec-as-universal-work-gate` | Deferred from `completed/tiered-work-gate-cross-project` task 8; owner has not asked |
| portable gate rollout to other repos | Use the pack in [pi-infra](https://github.com/chenders/pi-infra/blob/main/docs/portable-work-gate.md) when the owner names a repo |

## How to use this file

1. Read only this table.
2. Open `openspec/changes/<id>/proposal.md`.
3. Check `tasks.md` for the next unchecked task; `openspec status --change <id>`.
4. When the work ships, move the folder to `openspec/completed/` (or archive it)
   and remove its row here or strike it with a date.

**Rules of thumb:** keep `changes/` small (active work only, roughly ≤10 folders);
push finished work straight to `completed/`; never encode priority in a folder
name; never keep a second competing priority list next to this one.
