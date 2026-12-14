# Proposal (retroactive): Ambulance lifecycle event contract anti-teleport

## Why

Emit complete lifecycle events so frontend state machine never teleports.

## What Changes

- Full ordered lifecycle event sequence with transfer_id
- route_geometry per leg where applicable
- Frontend state machine tests and coordinate fallbacks

## Capabilities

### New Capabilities

- `ambulance-lifecycle-events`: Ordered simulation events describing ambulance mission phases.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `7b4bdfc`, `6300e29`, `a132b9f`, `1bbf0c2`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
