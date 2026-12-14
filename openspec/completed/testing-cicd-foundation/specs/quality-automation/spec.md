# Spec Delta (retroactive)

## Purpose

Automated tests and CI gates for engine, API, and frontend.

## ADDED Requirements

### Requirement: Quality Automation

The repository SHALL provide automated unit and E2E test entry points runnable in CI.

#### Scenario: ci run
- **WHEN** a push triggers CI
- **THEN** configured test jobs execute against the codebase
