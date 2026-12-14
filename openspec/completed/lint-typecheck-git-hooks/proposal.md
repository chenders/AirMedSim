# Proposal (retroactive): Lint, typecheck, and pre-push quality hooks

## Why

Enforce formatting, lint, and type quality before push.

## What Changes

- flake8 unused var/import enforcement
- mypy in hooks/CI
- black/prettier checks
- Frontend unused detection extensions
- install_git_hooks style tooling

## Capabilities

### New Capabilities

- `developer-quality-gates`: Local and CI static quality gates for Python and TypeScript.

### Modified Capabilities

- (none — retroactive baseline capture)

## Impact

Historical capability captured for tracking. Representative commits: `edb2b0d`, `3e0f17c`, `75c1290`, `ac342e6`, `7cde605`, `9f98c6c`.

## Non-goals

- Re-implementing the work
- Claiming modern OpenSpec gated the original commits (it did not)

## Completion

Shipped in git before OpenSpec adoption. This folder is a retrospective record only.

## Notes

Retroactive record from git history; not an authorization to re-implement.
