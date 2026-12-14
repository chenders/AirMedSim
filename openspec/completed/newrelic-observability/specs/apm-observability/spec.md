# Spec Delta (retroactive)

## Purpose

Optional New Relic APM/infra monitoring integration.

## ADDED Requirements

### Requirement: Apm Observability

When a New Relic license key is configured, backend processes SHALL be able to run under the New Relic agent wrapper without requiring the key for local dev defaults.

#### Scenario: no key
- **WHEN** NEW_RELIC_LICENSE_KEY is empty
- **THEN** the API still starts normally without APM
