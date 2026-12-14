# Proposal (retroactive): New Relic full-stack observability

## Why

Optional APM/infrastructure visibility for the stack.

## What Changes

- New Relic agent wiring for backend
- Compose profile for infra agent
- Config via env license key

## Capabilities

### New Capabilities

- `apm-observability`: Optional New Relic APM/infra monitoring integration.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `91eb69a`, `09d1c82`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
