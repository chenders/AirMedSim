# Proposal (retroactive): Air operations takeoff/landing and altitude tracking

## Why

Simulate realistic air mission phases and expose altitude in playback.

## What Changes

- Aircraft startup/takeoff/landing/shutdown events
- Configurable phase timings and hot-start behavior
- Frontend altitude/flight phase visualization hooks

## Capabilities

### New Capabilities

- `air-operations`: Air ambulance flight-phase timing and altitude-aware playback.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `055ea5d`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
