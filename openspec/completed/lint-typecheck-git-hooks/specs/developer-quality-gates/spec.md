# Spec Delta (retroactive)

## Purpose

Local and CI static quality gates for Python and TypeScript.

## ADDED Requirements

### Requirement: Developer Quality Gates

The project SHALL provide pre-push or CI checks that fail on configured lint and type errors for production paths.

#### Scenario: hook run
- **WHEN** a disallowed unused variable is introduced in a gated path
- **THEN** the quality check reports failure before or during push/CI
