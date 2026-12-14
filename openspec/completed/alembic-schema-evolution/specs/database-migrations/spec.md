# Spec Delta (retroactive)

## Purpose

Versioned schema changes for the AirMedSim database.

## ADDED Requirements

### Requirement: Database Migrations

Schema changes SHALL be represented as Alembic migrations applicable to the application database.

#### Scenario: upgrade
- **WHEN** alembic upgrade head is run against a compatible database
- **THEN** the schema reaches the revision head expected by the application
