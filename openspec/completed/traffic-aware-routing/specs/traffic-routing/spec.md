# Spec Delta (retroactive)

## Purpose

Time-dependent travel time adjustment on routed legs.

## ADDED Requirements

### Requirement: Traffic Routing

When traffic multipliers are configured, routed travel times SHALL be adjusted based on simulation time of day.

#### Scenario: peak hours
- **WHEN** a leg is routed during a peak multiplier window
- **THEN** the effective travel time reflects the configured multiplier
