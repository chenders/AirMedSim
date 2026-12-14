# Spec Delta (retroactive)

## Purpose

Weather-informed travel constraints and multipliers in simulation.

## ADDED Requirements

### Requirement: Weather Effects

When weather integration is enabled, the simulation SHALL adjust transport feasibility or travel time using weather-derived conditions.

#### Scenario: adverse weather
- **WHEN** weather data indicates conditions that restrict air transport
- **THEN** air assignments are constrained according to configured weather rules
