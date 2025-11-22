# AirMedSim Project Instructions

## Project Overview

Inter-hospital patient transfer simulation system to optimize coordination strategies for rural and underserved populations. Goal: reduce median transfer time from 17 hours to under 4 hours through systematic optimization and testing of coordination policies.

## Domain Context

Key constraints to model:
- **Weather**: Air transport restricted by icing, IMC, fog; impacts ground transport times (wet 1.15x, snow 1.5x, ice 2.0x)
- **Regulatory**: EMTALA requirements, HIPAA compliance for PHI, insurance authorization delays
- **Clinical**: Priority levels (critical/urgent/stable), patient condition types, adverse event risks during transfer
- **Resources**: Ambulance types (BLS/ALS/CCT ground, air), crew availability, hospital bed capacity

Success case: Arizona Surge Line (59 min median transfer time, 84% placement rate, 58% rural hospitals)

## Simulation Methodology

**Tech Stack**:
- **SimPy** (Python DES framework): Generator functions with yield, PriorityResource for urgency dispatch
- **Entities**: Patients (severity, location), ambulances (availability, equipment), hospitals (beds, specialties), dispatchers
- **Best practices**: Start simple (Poisson arrivals, closest-available dispatch), add complexity incrementally, run 15-30 replications with different seeds, discard first 100 entities as warm-up
- **Hybrid ABM+DES**: Use ABM for strategic decisions (dispatch policies), DES for operational flows (transport timing)
- **Queue theory**: M/M/c model for validation (ρ = λ/(cμ), Erlang C formula)

## Data Integration

**Routing**: OSRM (free, runs via Docker) for turn-by-turn directions and distance/time matrices. Adjust travel times: weather multipliers (wet 1.15x, snow 1.5x, ice 2.0x), traffic patterns, time-of-day. Use Dijkstra/A* algorithms.

**Weather APIs**:
- NOAA api.weather.gov (free, no key): 7-day forecasts, 2.5km resolution
- Xweather/OpenWeather (paid): 15-min updates, road-specific data (black ice, hydroplaning)

**Hospital/EMS Data**:
- CMS Hospital Compare (data.cms.gov): location, bed count, trauma designation
- NEMSIS 2024 dataset: 10,000+ agencies, response times, equipment (contact TAC for access)
- Note: Data quality varies, requires extensive cleaning and validation

## Technical Architecture

**Approach**: Start monolithic (MVP for <5 developers), evolve to microservices when runs >1hr, team >10 developers, or concurrent experiments needed.

**Microservices Pattern** (future):
- Simulation Engine (Python/SimPy): REST API, JSON results
- Data Ingestion (FastAPI): Hospital/EMS/weather data, Redis cache
- Visualization (React): WebSocket real-time updates
- API Gateway (Kong/Envoy): Rate limiting, auth
- Communication: REST/HTTP sync, RabbitMQ/Kafka async

**Database**: PostgreSQL with event sourcing
- Tables: hospitals (trauma level, beds), ambulance_providers (base, service area), transfer_events (timestamp, actor_id, JSONB metadata), transfer_states (from_state, to_state, duration)
- simulation_runs table stores config as JSONB (arrival rates, capacities, policies, seeds)
- Materialized views for KPI aggregation (1000x faster than on-the-fly)

**Containers**: Multi-stage Docker (python:3.11-slim), non-root user, security scanning (Snyk/Trivy), docker-compose for dev

## KPIs and Configuration

**Time Metrics** (targets):
- Call-to-dispatch: <10 min
- Dispatch-to-arrival: <30 min
- Scene time: <15 min
- Total transfer: <4 hrs (critical cases)

**Utilization**: Ambulance occupancy %, bed occupancy (target 85-95%), vehicle queue length

**Quality**: Transfer refusal rate, adverse events per 1000, appropriate transfer rate

**Config Files** (YAML/JSON):
- Duration: 168 hrs (1 week), warm-up: 24 hrs, replications: 15-30
- Demand: Arrival rate (Poisson λ), urgency distribution, time-of-day multipliers
- Infrastructure: Hospital locations/trauma levels/beds, ambulance counts/speeds/ranges
- Policies: Dispatch algorithms (closest_available, predictive, priority_based), bed reservation timeouts

## Visualization

**Library**: @vis.gl/react-google-maps (official, reactive patterns) with deck.gl for heat maps/arc layers/clustering

**Dashboard Layout**:
- Map (60% width): Hospital markers color-coded by beds (green >20%, yellow 10-20%, red <10%), ambulance markers, route polylines, weather overlays
- Metrics sidebar (20%): KPI cards, sparkline trends (24hr)
- Event feed (20%): Scrolling log, filterable

**Performance**:
- Limit animated markers <100 (use clustering)
- Update interval 1-5s (not true real-time)
- WebSocket push, lazy loading with virtualized scrolling
- Interactive: Click markers for details, time scrubber for replay
- WCAG 2.1 AA compliance, colorblind-friendly palettes (ColorBrewer)

## Implementation Phases

**Phase 1 (weeks 1-4)**: SimPy setup, basic Poisson arrivals, closest-available dispatch, straight-line distances. One complete transfer cycle end-to-end.

**Phase 2 (weeks 5-8)**: Priority queues, resource constraints, OSRM routing, dynamic bed availability. Validate against queue theory patterns.

**Phase 3 (weeks 9-12)**: Weather APIs (NOAA), vehicle tracking, multiple ambulance types (BLS/ALS/CCT/air), crew scheduling. Compare to historical data (paired t-tests, K-S tests).

**Phase 4 (weeks 13-16)**: Validation - stakeholder review, unit tests, extreme conditions, sensitivity analysis (vary arrival rate ±20%, ambulance speed 35-55 mph).

**Phase 5 (weeks 17-20)**: Policy optimization - test dispatch algorithms, bed reservation strategies, vehicle positioning. Designed experiments with confidence intervals.

## Validation

**Conceptual**: Walk through model logic with emergency physicians, EMS coordinators, nurses, dispatchers. Document all assumptions (vehicle speeds, decision delays, etc.).

**Data**: Check completeness/accuracy/consistency. Fit distributions to empirical data (chi-square for Poisson, log-normal for service times). Cross-check sources (CMS vs facility reports).

**Operational**: Face validity (reasonable times?), trace validation (correct state changes?), historical validation (compare to actual outcomes with K-S tests).

**Sensitivity**: Vary parameters ±20%, test ranges (speed 35-55 mph, dispatch 5-20 min). Create tornado diagrams. If small changes flip optimal policy, collect more data.

## Historical Data Requirements

**Timestamps**: Call received, dispatch, departure, arrival at scene, departure from scene, arrival at destination, completion, return to service. Enables all KPI calculations.

**Geographic**: Origin/destination lat/long, base locations, actual routes (GPS breadcrumbs if available), distance traveled.

**Patient**: Chief complaint, acuity (critical/urgent/stable), age category, transport vs treat-and-release, destination type, outcomes (mortality, complications, LOS).

**Sample Size**: Minimum 6-12 months (preferably 2-3 years) to capture seasonality. At least 10,000+ incidents for distribution fitting. If limited data, use Delphi method for expert estimates.

## Strategy

**Stakeholder Engagement**: Work with emergency physicians, EMS coordinators, nurses, dispatchers. Understand clinical/operational reality vs policy.

**Start Small**: Begin with single high-volume corridor (1 trauma center + 5 referring hospitals). Validate thoroughly, demonstrate value, then expand.

**Value Proposition**: Test policies before implementation, quantify improvements with confidence intervals. ~$50k dev cost vs commercial platforms requiring multi-year contracts.

## Development Standards

### Python Style

- Follow PEP 8 conventions
- Use type hints for function signatures
- Docstrings for all public functions and classes
- Maximum line length: 88 characters (Black formatter standard)

### Testing

- Write unit tests for new functionality
- Maintain test coverage for critical paths
- Use pytest as the testing framework

### Code Organization

- Keep business logic separate from UI/presentation
- Use clear, descriptive variable and function names
- Avoid deep nesting; prefer early returns

### Dependencies

- Document all dependencies in requirements.txt
- Pin major versions for stability
- Keep dependencies minimal and justified

## Git Practices

- Write clear, descriptive commit messages
- Keep commits focused on single logical changes
- Don't commit IDE-specific files (already configured in .gitignore)

## Notes

- This is a Python 3.14 project
- Virtual environment is located in .venv/
- Whenever you add a new feature, add tests for it
- Make sure all python code is formatted with `black` as the github ci/cd tests will fail otherwise
- Use session fixtures in pytests for anything that would slow down tests to use every time, as long as it doesn't compromise the test quality
- Make sure that all frontend code is passing the linter `prettier` since otherwise they will fail github ci/cd tests
- After completing a feature request, please list the next steps automatically after committing to git
- Before commits, please make sure documents and tests are up to date