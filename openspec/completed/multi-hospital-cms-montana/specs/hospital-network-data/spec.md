# Spec Delta (retroactive)

## Purpose

Real hospital locations, capacity, and metadata for regional simulations.

## ADDED Requirements

### Requirement: Hospital Network Data

The system SHALL load Montana hospital network data from CMS-derived sources with geographic coordinates for simulation and map display.

#### Scenario: load hospitals
- **WHEN** CMS-derived Montana data is available
- **THEN** hospitals are available with coordinates for routing and visualization
