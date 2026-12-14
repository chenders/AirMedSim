# Spec Delta (retroactive)

## Purpose

Offline analysis, validation, and optimization tooling over simulation outputs.

## ADDED Requirements

### Requirement: Analysis And Validation

The codebase SHALL provide runnable analysis modules for sensitivity, historical validation, regional comparison, policy optimization, and ML-assisted workflows.

#### Scenario: run example
- **WHEN** dependencies are installed and an example script is executed
- **THEN** the corresponding analysis path produces structured output without requiring the web UI
