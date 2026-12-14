# Proposal (retroactive): Road-following ambulance visualization

## Why

Animate ambulances along OSRM route geometry instead of straight lines only.

## What Changes

- Route geometry on lifecycle events
- Frontend interpolation along polylines
- Preservation of route_geometry through event pipeline

## Capabilities

### New Capabilities

- `road-following-animation`: Map animation that follows road network geometry when provided.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `fc6d86d`, `0f8689f`, `cb284f0`, `67bb79d`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
