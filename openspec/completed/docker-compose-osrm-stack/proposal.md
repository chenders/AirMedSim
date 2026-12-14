# Proposal (retroactive): Docker Compose stack with OSRM and nginx

## Why

Run multi-service local/dev stack with routing and reverse proxy.

## What Changes

- docker-compose for app services
- OSRM routing service integration
- nginx reverse proxy and standardized host ports (later 9000-range)

## Capabilities

### New Capabilities

- `local-docker-stack`: Compose-based local runtime for API, UI, DB, routing, and proxy.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `3a0be7b`, `aea8a8f`, `9404113`, `67f920f`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
