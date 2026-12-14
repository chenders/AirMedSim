# Proposal (retroactive): Simulation playback and animation (Phase 4)

## Why

Play back simulation events with animated ambulances and controls.

## What Changes

- Playback engine with play/pause/speed/scrubber
- Ambulance animation using event coordinates
- Events panel and loading UX
- Full journey animation (base → scene → hospital) anti-teleport work

## Capabilities

### New Capabilities

- `simulation-playback`: Time-based playback of simulation events on the map and panels.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `e7a1c2c`, `6391506`, `ee91a1a`, `ffb8326`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
