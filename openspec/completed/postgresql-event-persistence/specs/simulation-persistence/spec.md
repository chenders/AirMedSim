# Spec Delta (retroactive)

## Purpose

Durable storage of hospitals, runs, events, and configs.

## ADDED Requirements

### Requirement: Simulation Persistence

The system SHALL persist simulation runs and hospital data in PostgreSQL for later retrieval via the API.

#### Scenario: save run
- **WHEN** a simulation completes successfully with DB configured
- **THEN** the run can be listed and loaded later from the database
