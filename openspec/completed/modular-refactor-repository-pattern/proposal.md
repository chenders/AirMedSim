# Proposal (retroactive): Modular API/frontend refactor and repository pattern

## Why

Reduce monolith size and separate DB domain access for maintainability.

## What Changes

- Split FastAPI api.py into routers
- Repository pattern over database facade
- Frontend domain type splits and shared constants/icons
- Dependency updates and documentation/tests for repositories

## Capabilities

### New Capabilities

- `code-modularity`: Maintainable module boundaries for API, data access, and frontend domains.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `3983460`, `51ed195`, `5e51353`, `1c06193`, `e1e2407`, `be45c14`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
