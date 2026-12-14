# AirMedSim — Application and Project Overview

_Inventory reviewed 2026-11-07._

## Identity and lineage

- Repository: [`chenders/AirMedSim`](https://github.com/chenders/AirMedSim)
- Checkout at inventory time: `feature/fr24-integration`.
- GitHub metadata: public Python repository, and `fork: false`.
- No parent repository or fork relationship is recorded in GitHub metadata, local remotes, or the reviewed project documents. The README still contains a historical `yourusername/AirMedSim.git` clone placeholder, so that line should not be treated as lineage evidence.

## What the application is

AirMedSim is a discrete-event simulation system for analyzing and optimizing inter-hospital patient-transfer coordination, with special attention to rural, remote, underserved, and Native American populations. It is intended to let operators test coordination policies before changing real operations.

The motivating problem is slow and fragile transfer coordination: long waits, manual phone calls, scarce beds and ambulances, weather constraints, overnight handoffs, and unequal access. The project’s stated goal is to explore policies that could reduce a median transfer time of roughly 17 hours toward under four hours; that is a project target, not a measured production outcome.

## What is implemented or materially present

### Simulation and domain model

- Python 3.12/Poetry project built around SimPy discrete-event simulation.
- Patient-transfer requests, hospitals, beds/capabilities, ambulances, crews, dispatchers, routing, weather, and policy configuration.
- Priority handling for critical/urgent/stable demand and configurable scenario seeds, warm-up periods, durations, and replications.
- Ground and air transport, including BLS/ALS/CCT ground resources, helicopters, and fixed-wing operations.
- Event-sourced transfer lifecycle with dispatch, scene arrival, patient loading, departure, destination arrival, handoff, return, and ready-for-next-dispatch events.
- Air operations with startup/takeoff/landing/shutdown timing, hot starts, altitude, and frontend flight-phase visualization.

### Data, routing, and persistence

- PostgreSQL persistence with SQLAlchemy/asyncpg and Alembic migrations.
- Repository-pattern data access separated into hospital, simulation, transfer, routing, ambulance, and FlightRadar24 repositories.
- CMS hospital data, geocoding, Census-style region configuration, and generated region profiles.
- OSRM road-network routing with Docker setup for regional maps; weather multipliers and time-of-day adjustments are layered into travel estimates.
- NOAA weather integration and a FlightRadar24 integration on the current branch for air-ambulance tracking/data synchronization.
- Validation imports and statistical tests for CSV/Excel historical data, including distribution/comparison tooling.

### Analysis and web visualization

- FastAPI backend and React/Vite frontend.
- Interactive map with hospitals, transfer routes, ambulance movement, vehicle types, weather overlays, and adjustable playback.
- KPI dashboards for wait time, dispatch/arrival, utilization, bed occupancy, queue length, refusal, adverse events, cost, and completion.
- Regional comparison, sensitivity analysis, policy optimization, cost-benefit analysis, demand forecasting, utilization prediction, and resource-positioning modules.
- PDF/report-oriented visualization and export direction.

The repository is best understood as an evolving simulation and decision-support platform. A code path or dashboard is not, by itself, proof that a model has been operationally validated.

## What it will do next

The documented phased roadmap is:

1. Establish a simple end-to-end transfer cycle and validate it against basic queue theory.
2. Add priority queues, resource constraints, hospital capacity, and OSRM routing.
3. Add weather, live vehicle tracking, multiple ambulance classes, and crew scheduling.
4. Validate conceptually with clinicians/EMS/transfer-center stakeholders, verify extreme cases, compare outputs with historical data, and document assumptions and limitations.
5. Optimize dispatch policies, bed reservation, vehicle positioning, and centralized/decentralized coordination with replicated designed experiments and confidence intervals.

The intended strategic path is to start with one high-volume corridor, obtain real data, validate thoroughly, and expand only after the model’s decisions are credible.

## Problems encountered and the design responses

### The first implementation was too coupled

The project refactored the original code into domain entities, scenario components, modular API routers, and repository-pattern database modules. That makes simulations, persistence, and web/API behavior easier to test independently.

### Straight-line travel was too optimistic

The project added OSRM regional routing, Docker setup scripts, route geometry, interpolated ambulance playback, weather multipliers, and configuration generation for new regions. Straight-line estimates remain appropriate only as an early foundation or fallback, not as a validated operational travel model.

### Animated vehicles could teleport or lose state

The lifecycle event sequence now carries transfer IDs and route geometry for base→scene, scene→hospital, and hospital→base. The frontend state machine interpolates between waypoints and handles missing events with documented fallbacks. Air vehicles also expose altitude and flight phase.

### Air transport realism required more than a distance multiplier

Helicopter/fixed-wing startup, takeoff, landing, shutdown, cruise altitude, hot starts, weather restrictions, and separate event types were added so air operations can be analyzed and visualized as a lifecycle rather than an instantaneous mode switch.

### Data quality could invalidate the model before simulation began

CMS hospital data, geocoding, NEMSIS-like historical records, facility capacities, trauma levels, and addresses require validation and reconciliation. The project includes data-import schemas, statistical tests, source-specific configuration, and a research document that calls for completeness, accuracy, consistency, face validity, trace validation, historical validation, and sensitivity analysis.

### Capacity and coordination are system-level constraints

The simulation models hospital beds, ambulance availability, queues, dispatch policies, reservations, weather, and handoff time together. This is intended to avoid optimizing one local metric while worsening system-wide transfer completion or rural access.

### The current feature branch adds live aircraft data but does not make it ground truth

FlightRadar24 integration is present on the current branch. It enriches tracking/synchronization, but external aircraft data still needs rate-limit, freshness, identity, and reconciliation handling before it can be treated as authoritative validation data.

## Current limits and open risks

- The headline 17-hour-to-under-four-hour objective is a target, not evidence of achieved improvement.
- Research documents contain proposed architecture, KPI targets, and external examples; they do not establish that historical validation or clinical stakeholder validation has occurred.
- Weather, routing, fleet, crew, hospital-capacity, and demand assumptions can dominate conclusions; sensitivity analysis is essential.
- Real transfer data may be sparse, inconsistent, privacy-sensitive, or unavailable, especially for rural and tribal contexts.
- Forecasting and optimization recommendations must remain scenario outputs, not autonomous dispatch or clinical decisions.
- The current branch has untracked local data artifacts; do not commit them without reviewing provenance and privacy.[^air-copilot-correction]

## High-signal files

- [`README.md`](README.md) — product problem, features, setup, and architecture summary.
- [`CLAUDE.md`](CLAUDE.md) — domain methodology, lifecycle events, routing, data, and KPI targets.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — system and deployment architecture.
- [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) — phases, completed work, and planned capabilities.
- [`docs/RESEARCH_DOCUMENT.md`](docs/RESEARCH_DOCUMENT.md) — validation, data, optimization, and healthcare-simulation rationale.
- [`src/airmedsim/simulation/`](src/airmedsim/simulation) — simulation engines and dispatch behavior.
- [`src/airmedsim/data/`](src/airmedsim/data) — persistence, source integrations, and repositories.

## Footnotes on correction history

[^air-copilot-correction]: The Git history includes a commit explicitly titled “fix: address PR review feedback from GitHub Copilot,” and the repository has extensive Copilot guidance for recurring typing, lint, and test mistakes. That is evidence of review-driven corrections in an AI-assisted workflow; it is not enough to attribute every historical defect to Copilot or another assistant.
