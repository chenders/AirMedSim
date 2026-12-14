# Spec Delta (retroactive)

## Purpose

Air ambulance flight-phase timing and altitude-aware playback.

## ADDED Requirements

### Requirement: Air Operations

For air transport modes, the simulation SHALL emit aircraft phase events and provide altitude-related playback fields used by the frontend.

#### Scenario: air leg
- **WHEN** an air ambulance mission is simulated
- **THEN** phase events occur and playback can represent non-ground flight phases
