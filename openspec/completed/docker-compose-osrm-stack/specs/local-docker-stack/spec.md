# Spec Delta (retroactive)

## Purpose

Compose-based local runtime for API, UI, DB, routing, and proxy.

## ADDED Requirements

### Requirement: Local Docker Stack

The project SHALL provide a Docker Compose definition that can start core web and routing-related services behind a reverse proxy on documented ports.

#### Scenario: compose up
- **WHEN** Docker is available and compose is started with required data/env
- **THEN** proxy and dependent services are reachable on the documented host ports
