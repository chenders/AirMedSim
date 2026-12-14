# Spec Delta (retroactive)

## Purpose

Maintainable module boundaries for API, data access, and frontend domains.

## ADDED Requirements

### Requirement: Code Modularity

Database access for primary domains SHALL be reachable through repository modules rather than only a single undifferentiated god-module API surface.

#### Scenario: hospital read path
- **WHEN** the API loads hospitals
- **THEN** persistence goes through the hospital/simulation repository layering documented for the data package
