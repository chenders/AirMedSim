# Spec Delta (retroactive)

## Purpose

Post-run analytics, PDF reporting, and what-if scenario workflows.

## ADDED Requirements

### Requirement: Analytics And Scenarios

Users SHALL be able to view analytics for a run, download PDF report types supported by the API, and manage what-if scenario configurations in the UI.

#### Scenario: export pdf
- **WHEN** a completed run id exists and the executive report endpoint is called
- **THEN** a PDF payload is returned for download
