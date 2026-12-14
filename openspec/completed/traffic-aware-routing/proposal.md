# Proposal (retroactive): Traffic-aware routing multipliers

## Why

Vary travel times by time-of-day traffic patterns.

## What Changes

- Time-of-day multipliers in region config
- Routing engine integration
- Tests for traffic-aware routing

## Capabilities

### New Capabilities

- `traffic-routing`: Time-dependent travel time adjustment on routed legs.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `18238a9`, `8fd8a44`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
