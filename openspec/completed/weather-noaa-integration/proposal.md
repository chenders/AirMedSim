# Proposal (retroactive): NOAA weather integration for transport constraints

## Why

Model weather impacts on ground multipliers and air restrictions.

## What Changes

- NOAA client module
- Icing/visibility/precip multipliers
- Integration into multi-hospital engine
- Weather example runner and tests

## Capabilities

### New Capabilities

- `weather-effects`: Weather-informed travel constraints and multipliers in simulation.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `235a4b2`, `dd7b481`, `4bac304`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
