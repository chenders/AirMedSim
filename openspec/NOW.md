# AirMedSim — NOW (work queue)

**This file is the priority order. Rewrite it freely whenever priorities move.**
Folder names under `changes/` and `completed/` are stable IDs and are never
renamed to re-rank work.

Read this table, open the change, then work its `tasks.md`. Do not treat a raw
`ls openspec/changes/` as a queue.

## Doing / next (ordered)

| # | Change | State | Why here |
| --- | --- | --- | --- |
| — | *(nothing active)* | — | `docker-one-command-dev` and `tiered-work-gate-cross-project` applied 2026-12-14 |

## Recently applied (2026-12-14)

| Change | Outcome |
| --- | --- |
| `docker-one-command-dev` | `make up`/`make down`; full stack verified healthy; 4 pre-existing defects fixed (migration stamp, OSRM stale-data probe, customize skip, broken healthcheck) |
| `pii-phi-push-gate` | Pre-push + CI reject PII/PHI in every pushed commit (PR #69); owner to make it a required check |
| `tiered-work-gate-cross-project` | Tiered T0–T3 gate in global + repo AGENTS; `NOW.md` queue; portable pack |

## Waiting on owner

| Change | Waiting for |
| --- | --- |
| — | *(none)* |

## Not now

Ideas that are deliberately not ranked. They keep stable folders (or live only
as notes) until promoted into the table above.

| Change / idea | Note |
| --- | --- |
| merge `completed/` deltas into living `openspec/specs/` | Optional archaeology; run `openspec` archive/sync when it matters |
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
