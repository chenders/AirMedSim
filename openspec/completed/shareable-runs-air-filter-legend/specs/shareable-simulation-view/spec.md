# Spec Delta (retroactive)

## Purpose

URL-addressable simulation playback and map filtering/legend.

## ADDED Requirements

### Requirement: Shareable Simulation View

A completed run SHALL be openable via a shareable frontend route that loads run data from the API.

#### Scenario: open shared url
- **WHEN** a valid run id is present in the path
- **THEN** the simulation page loads that run's playback data
