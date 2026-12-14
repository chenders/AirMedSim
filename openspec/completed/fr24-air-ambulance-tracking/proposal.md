# Proposal (retroactive): FlightRadar24 air ambulance tracking integration

## Why

Ingest live/historical FR24 data for air ambulance fleet awareness.

## What Changes

- FR24 API integration paths and docs
- Redis rate-limit coordination hooks
- Related schema/tables and backend wiring on feature branch tip

## Capabilities

### New Capabilities

- `fr24-tracking`: FlightRadar24-backed air ambulance tracking data integration.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `fb04e9c`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Recorded from branch tip feature/fr24-integration @ fb04e9c; treat merge-to-main status as whatever git history shows at archive time.
