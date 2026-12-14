# Proposal (retroactive): Production logging, health checks, and prod Dockerfiles

## Why

Harden operability for deployed and monitored environments.

## What Changes

- Health check endpoints
- Structured logging and request ID middleware
- Production Dockerfiles and nginx prod config
- DB pool configuration

## Capabilities

### New Capabilities

- `service-operability`: Health, logging, and production container packaging for the API/UI stack.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `35534f5`, `094a261`, `49deff5`, `fc79a05`, `1f137df`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
