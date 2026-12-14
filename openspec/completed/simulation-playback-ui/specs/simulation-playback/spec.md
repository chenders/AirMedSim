# Spec Delta (retroactive)

## Purpose

Time-based playback of simulation events on the map and panels.

## ADDED Requirements

### Requirement: Simulation Playback

The web UI SHALL play simulation events over time with animated ambulance positions and playback controls.

#### Scenario: play run
- **WHEN** a simulation with events is loaded and the user presses play
- **THEN** ambulances animate through lifecycle positions without unexplained teleport gaps when events are complete
