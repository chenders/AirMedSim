# Proposal (retroactive): PostgreSQL persistence for hospitals and simulations (Phase 6)

## Why

Persist hospitals, distance matrix, configs, and simulation results.

## What Changes

- PostgreSQL + async SQLAlchemy/asyncpg
- Simulation results and distance matrix in DB
- Config migration path YAML → database
- Makefile helpers for DB-backed runs

## Capabilities

### New Capabilities

- `simulation-persistence`: Durable storage of hospitals, runs, events, and configs.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `00d08d2`, `4704f7d`, `58be2f0`, `cae33ce`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
