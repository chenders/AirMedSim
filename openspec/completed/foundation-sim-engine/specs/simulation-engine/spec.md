# Spec Delta (retroactive)

## Purpose

Discrete-event patient transfer simulation core used by CLI and API.

## ADDED Requirements

### Requirement: Simulation Engine

The system SHALL run a configurable discrete-event simulation of inter-hospital transfers with logged timing metrics.

#### Scenario: baseline run
- **WHEN** a valid simulation config is provided
- **THEN** the engine completes a run and emits transfer timing metrics
