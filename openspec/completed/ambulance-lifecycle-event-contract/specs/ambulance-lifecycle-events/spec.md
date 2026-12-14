# Spec Delta (retroactive)

## Purpose

Ordered simulation events describing ambulance mission phases.

## ADDED Requirements

### Requirement: Ambulance Lifecycle Events

For each completed ground transfer mission, the engine SHALL emit the documented lifecycle event sequence including transfer_id correlation fields required by playback.

#### Scenario: completed transfer
- **WHEN** a transfer finishes and returns to base
- **THEN** playback can traverse en_route_to_scene, at_scene, en_route_to_hospital, at_hospital, returning, idle using emitted events
