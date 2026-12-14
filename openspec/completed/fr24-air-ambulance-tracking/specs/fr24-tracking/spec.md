# Spec Delta (retroactive)

## Purpose

FlightRadar24-backed air ambulance tracking data integration.

## ADDED Requirements

### Requirement: Fr24 Tracking

When FR24 credentials and services are configured, the system SHALL be able to query or sync air ambulance tracking data through the FR24 integration paths.

#### Scenario: configured sync
- **WHEN** valid FR24 configuration and redis are available
- **THEN** the integration can perform a bounded tracking data operation without bypassing configured rate limits
