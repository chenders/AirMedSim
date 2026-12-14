# Spec Delta (retroactive)

## Purpose

Typed ambulance fleet with capability and range constraints.

## ADDED Requirements

### Requirement: Ambulance Fleet Types

The simulation SHALL support multiple ambulance types with distinct capabilities and range constraints affecting dispatch eligibility.

#### Scenario: typed dispatch
- **WHEN** a critical patient requires advanced care
- **THEN** only capability-eligible ambulances are considered for assignment
