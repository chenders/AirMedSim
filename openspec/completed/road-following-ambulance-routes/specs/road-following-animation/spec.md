# Spec Delta (retroactive)

## Purpose

Map animation that follows road network geometry when provided.

## ADDED Requirements

### Requirement: Road Following Animation

When route_geometry is present on transport events, ambulance animation SHALL follow that geometry between endpoints.

#### Scenario: en route
- **WHEN** an event includes route_geometry waypoints
- **THEN** the rendered path tracks the polyline rather than only a straight geodesic
