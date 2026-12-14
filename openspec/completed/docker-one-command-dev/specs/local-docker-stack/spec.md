# Spec Delta

## Purpose

Compose-based one-command local runtime for the AirMedSim web stack.

## ADDED Requirements

### Requirement: One-command stack lifecycle

Operators SHALL be able to start and stop the full local web stack using documented Makefile targets that wrap Docker Compose.

#### Scenario: start stack
- **WHEN** Docker is available, required env exists or is bootstrapped, and OSRM data prerequisites are met or clearly gated
- **THEN** `make up` (or documented equivalent) brings services up so the app is reachable via the documented proxy URL

#### Scenario: stop stack
- **WHEN** the stack was started via the documented make/compose path
- **THEN** `make down` (or documented equivalent) stops the compose services

### Requirement: Docker-first documentation

Project quick-start documentation SHALL present Docker Compose/Make as the primary way to run the web application, with host Python/Node toolchains documented as local development options rather than required runtime prerequisites.

#### Scenario: readme quick start
- **WHEN** a new operator reads the README Quick Start
- **THEN** the primary path does not require installing Poetry and npm merely to run the packaged web stack
