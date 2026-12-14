# Proposal (retroactive): Foundation simulation engine (Phase 1)

## Why

Establish SimPy DES core, arrivals, basic dispatch, metrics logging.

## What Changes

- Core SimPy simulation package under src/airmedsim
- Patient arrival (Poisson) and basic ambulance dispatch
- Event logging and KPI collection
- Poetry project scaffolding and config

## Capabilities

### New Capabilities

- `simulation-engine`: Discrete-event patient transfer simulation core used by CLI and API.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `dc33820`, `17c1268`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
