# Proposal (retroactive): Alembic migrations and schema evolution

## Why

Version database schema with migrations and materialized views.

## What Changes

- Initial Alembic migrations
- Enhanced schema, views, pooling-related schema work
- Nullable transfer_id and async alembic support fixes

## Capabilities

### New Capabilities

- `database-migrations`: Versioned schema changes for the AirMedSim database.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `8a2d854`, `2f561c0`, `f5c149f`, `2011b89`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
