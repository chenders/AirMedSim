# Spec Delta (retroactive)

## Purpose

Region-specific simulation configs and related operational models.

## ADDED Requirements

### Requirement: Multi Region Scenarios

The system SHALL support multiple named regional configuration profiles selectable for simulation runs.

#### Scenario: select region
- **WHEN** a non-Montana region config is requested
- **THEN** the run uses that region's hospitals/demand settings rather than Montana defaults
