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

## Ambulance Lifecycle Events

The simulation engine emits a complete sequence of events for each patient transfer. These events enable smooth playback animation in the frontend without teleportation.

**Event Sequence (in order):**
1. `ambulance_dispatched` - Ambulance assigned to transfer
   - Fields: transfer_id, ambulance_id, origin_lat/lng, destination_lat/lng, route_geometry
   - **route_geometry**: Base → Scene (for `en_route_to_scene` animation)
2. `ambulance_arrived_at_scene` - Ambulance reaches patient location
   - Fields: transfer_id, ambulance_id
3. `patient_loaded` - Patient loaded into ambulance
   - Fields: transfer_id, ambulance_id
4. `ambulance_departed_scene` - Ambulance leaves for destination
   - Fields: transfer_id, ambulance_id, route_geometry (optional)
   - **route_geometry**: Scene → Hospital (for `en_route_to_hospital` animation)
5. `ambulance_arrived_at_hospital` - Ambulance reaches destination hospital
   - Fields: transfer_id, ambulance_id, destination_lat/lng, travel_time_to_hospital
6. `transfer_completed` - Patient handoff complete
   - Fields: transfer_id, wait_time, total_time
7. `ambulance_returning` - Ambulance starts return to base
   - Fields: transfer_id, ambulance_id, origin_lat/lng (hospital), destination_lat/lng (base), route_geometry
   - **route_geometry**: Hospital → Base (for `returning` animation)
8. `ambulance_returned` - Ambulance back at base, ready for next dispatch
   - Fields: transfer_id, ambulance_id, base_lat/lng, return_travel_time

**Frontend State Machine:**
The `useSimulationPlayer` hook tracks ambulance positions through 6 phases:
- `idle` → `en_route_to_scene` → `at_scene` → `en_route_to_hospital` → `at_hospital` → `returning` → `idle`

**Key Implementation Notes:**
- All events include `transfer_id` for precise event matching in multi-transfer scenarios
- Position is interpolated between waypoints based on elapsed time
- Missing events are handled gracefully with coordinate fallbacks
- Tests: `tests/unit/test_multi_hospital_engine.py::TestAmbulanceLifecycleEvents`
- Frontend tests: `web/frontend/src/hooks/useSimulationPlayer.test.ts`

## Air Ambulance Operations

Air ambulances (helicopters and fixed-wing aircraft) have realistic takeoff/landing simulation with altitude tracking.

**Aircraft Events (in addition to standard lifecycle):**
For air transport modes (`AIR`, `AIR_FIXED_WING`), additional events are emitted:
- `aircraft_startup` - Engine startup sequence begins
- `aircraft_takeoff` - Aircraft leaves ground
- `aircraft_landing` - Aircraft touches down
- `aircraft_shutdown` - Engine shutdown complete

**Flight Phase Timing (configurable in `air_operations` config section):**

| Phase | Helicopter (default) | Fixed-Wing (default) |
|-------|---------------------|---------------------|
| Startup | 2.5 ± 0.5 min | 7.0 ± 2.0 min |
| Takeoff | 2.0 ± 0.5 min | 5.0 ± 1.5 min |
| Landing | 2.0 ± 0.5 min | 7.0 ± 2.0 min |
| Shutdown | 2.0 ± 0.5 min | 5.0 ± 1.5 min |
| Cruise Altitude | 1,500 ft AGL | 8,000 ft AGL |

**Hot Start:** When an aircraft returns from a mission and is immediately re-dispatched (engine still warm), startup time is reduced by 50%.

**Frontend Altitude Visualization:**
- `FlightPhase` type: `"ground" | "climb" | "cruise" | "descent" | "hover"`
- Altitude is calculated based on flight progress:
  - First 10% (helicopter) / 15% (fixed-wing) of flight: climb phase
  - Last 10% / 15%: descent phase
  - Middle portion: cruise at altitude
- `AltitudeLabel` component shows altitude during climb/descent with directional arrows (↑/↓)
- `useSmoothedAltitude` hook provides smooth animation of altitude changes

**AmbulanceState altitude fields:**
```typescript
altitude_agl_feet?: number;   // Current altitude Above Ground Level in feet
flight_phase?: FlightPhase;   // Current flight phase
is_airborne?: boolean;        // Whether aircraft is in flight
```

**Configuration Example (`air_operations` section in YAML):**
```yaml
air_operations:
  helicopter_startup_mean: 2.5
  helicopter_startup_std: 0.5
  helicopter_takeoff_mean: 2.0
  helicopter_takeoff_std: 0.5
  helicopter_landing_mean: 2.0
  helicopter_landing_std: 0.5
  helicopter_shutdown_mean: 2.0
  helicopter_shutdown_std: 0.5
  helicopter_cruise_altitude_agl: 1500.0  # feet AGL
  fixed_wing_startup_mean: 7.0
  fixed_wing_startup_std: 2.0
  fixed_wing_takeoff_mean: 5.0
  fixed_wing_takeoff_std: 1.5
  fixed_wing_landing_mean: 7.0
  fixed_wing_landing_std: 2.0
  fixed_wing_shutdown_mean: 5.0
  fixed_wing_shutdown_std: 1.5
  fixed_wing_cruise_altitude_agl: 8000.0  # feet AGL
```

**Tests:**
- Backend: `tests/unit/test_multi_hospital_engine.py::TestAirOperations`
- Frontend: `web/frontend/src/hooks/useSmoothedAltitude.test.ts`
- Frontend: `web/frontend/src/hooks/useSimulationPlayer.test.ts` (Air ambulance altitude section)

## Data Integration

**Routing**: OSRM (free, runs via Docker) for turn-by-turn directions and distance/time matrices. Adjust travel times: weather multipliers (wet 1.15x, snow 1.5x, ice 2.0x), traffic patterns, time-of-day. Use Dijkstra/A* algorithms.

**Weather APIs**:
- NOAA api.weather.gov (free, no key): 7-day forecasts, 2.5km resolution
- Xweather/OpenWeather (paid): 15-min updates, road-specific data (black ice, hydroplaning)

**Hospital/EMS Data**:
- CMS Hospital Compare (data.cms.gov): location, bed count, trauma designation
- NEMSIS 2024 dataset: 10,000+ agencies, response times, equipment (contact TAC for access)
- Note: Data quality varies, requires extensive cleaning and validation

## Region Configuration Generation

**Auto-generate simulation configs for any US county:**

```bash
# Generate config for Montgomery County, PA
poetry run python scripts/generate_region_config.py "Montgomery County" PA

# Generate for Maricopa County, AZ with custom output
poetry run python scripts/generate_region_config.py "Maricopa County" AZ --output config/maricopa.yaml

# Skip OSRM setup (if routing data already exists)
poetry run python scripts/generate_region_config.py "Harris County" TX --no-osrm
```

**What the script does:**
1. Fetches population/area from Census Bureau API
2. Downloads hospital data from CMS Hospital Compare
3. Geocodes hospital addresses using Nominatim
4. Estimates EMS fleet size based on population density
5. Generates demand parameters based on urbanization level
6. Creates complete YAML config ready for simulation
7. Optionally sets up OSRM routing data for the state

**Data sources used:**
- Census Bureau API: Population, geographic data
- CMS Hospital Compare API: Hospital locations, types, emergency services
- OpenStreetMap (via OSRM): Road routing data

## OSRM Routing Setup

**Setup OSRM routing data for any US state:**

```bash
# Setup Pennsylvania routing
bash scripts/setup_osrm_region.sh PA

# Setup Arizona routing
bash scripts/setup_osrm_region.sh AZ

# Show available states
bash scripts/setup_osrm_region.sh
```

**What the script does:**
1. Downloads OSM data from Geofabrik (~100-500MB depending on state)
2. Extracts road network using Docker OSRM backend
3. Partitions and customizes graph for MLD algorithm
4. Cleans up source files to save disk space
5. Final data stored in `data/osrm/<state>-latest.osrm.*`

**To use OSRM routing in simulations:**
1. Start the OSRM server with the appropriate data:
   ```bash
   docker run --rm -p 9001:5000 -v $(pwd)/data/osrm:/data \
     ghcr.io/project-osrm/osrm-backend:latest \
     osrm-routed --algorithm mld /data/pennsylvania-latest.osrm
   ```
2. Update config routing section:
   ```yaml
   routing:
     method: osrm
     osrm_url: http://localhost:9001
   ```

**Available OSRM data (not committed to git):**
- Montana: Pre-configured in docker-compose
- Pennsylvania: Setup via `setup_osrm_region.sh PA`
- Arizona: Setup via `setup_osrm_region.sh AZ`

## Technical Architecture

**Approach**: Start monolithic (MVP for <5 developers), evolve to microservices when runs >1hr, team >10 developers, or concurrent experiments needed.

**Microservices Pattern** (future):
- Simulation Engine (Python/SimPy): REST API, JSON results
- Data Ingestion (FastAPI): Hospital/EMS/weather data, Redis cache
- Visualization (React): WebSocket real-time updates
- API Gateway (Kong/Envoy): Rate limiting, auth
- Communication: REST/HTTP sync, RabbitMQ/Kafka async

**Database**: PostgreSQL with PostGIS extension for spatial queries
- Tables: hospitals (trauma level, beds, location GEOGRAPHY), ambulance_providers (base, service area), transfer_events (timestamp, actor_id, JSONB metadata), transfer_states (from_state, to_state, duration)
- simulation_runs table stores config as JSONB (arrival rates, capacities, policies, seeds)
- Materialized views for KPI aggregation (1000x faster than on-the-fly)
- PostGIS extension enables efficient spatial queries (ST_Distance, ST_DWithin, GIST indexes)

**PostGIS Spatial Queries**:
The `hospitals` table includes a `location` column of type `GEOGRAPHY(POINT, 4326)` for efficient spatial queries:
- Uses WGS84 (SRID 4326) for accurate geodetic distance calculations
- GIST spatial index (`idx_hospitals_location_gist`) enables fast proximity searches
- Database trigger auto-syncs `location` when `latitude`/`longitude` columns change
- Original lat/lon columns retained for backward compatibility

Available spatial methods via `SpatialRepository`:
- `find_hospitals_within_distance(lat, lon, distance_miles)` - Find all hospitals within radius
- `find_nearest_hospitals(lat, lon, limit)` - Find N nearest hospitals sorted by distance
- `calculate_distance_miles(lat1, lon1, lat2, lon2)` - Geodetic distance between two points
- `find_coverage_gaps(bbox, coverage_radius)` - Identify underserved areas
- `get_hospital_coverage_stats(state)` - Coverage statistics by region

Integration tests: `tests/integration/test_spatial_queries.py`

**Repository Pattern** (data layer):
The database layer uses the Repository pattern to separate concerns by domain. The main `AirMedSimDatabase` class acts as a facade that delegates to specialized repositories:

- `src/airmedsim/data/repositories/` - Repository modules:
  - `base.py` - BaseRepository with shared query methods (`execute_query`, `execute_scalar`, `execute_write`)
  - `hospital_repository.py` - Hospital CRUD (`upsert_hospitals`, `get_hospitals`, `get_hospital_count`, `get_hospital_utilization`)
  - `simulation_repository.py` - Runs, configs, results, KPIs (`create_simulation_run`, `complete_simulation_run`, `get_simulation_results`, config CRUD, `refresh_materialized_views`)
  - `transfer_repository.py` - Events and state transitions (`save_transfer_events`, `get_transfer_events`, `save_transfer_state_transition`)
  - `routing_repository.py` - Distance matrix operations (`upsert_distance_matrix`, `get_distance`, `get_all_distances`)
  - `ambulance_repository.py` - Provider management (`upsert_ambulance_provider`, `get_ambulance_providers`)
  - `spatial_repository.py` - PostGIS spatial queries (`find_hospitals_within_distance`, `find_nearest_hospitals`, `calculate_distance_miles`, `find_coverage_gaps`, `get_hospital_coverage_stats`)

- `src/airmedsim/data/database.py` - Facade that initializes repositories:
  ```python
  self.hospitals = HospitalRepository(self.engine)
  self.simulations = SimulationRepository(self.engine)
  self.transfers = TransferRepository(self.engine)
  self.routing = RoutingRepository(self.engine)
  self.ambulances = AmbulanceRepository(self.engine)
  self.spatial = SpatialRepository(self.engine)  # PostGIS spatial queries
  ```

**Containers**: Multi-stage Docker (python:3.11-slim), non-root user, security scanning (Snyk/Trivy), docker-compose for dev

## Docker Services and Ports

**Container Names and Services:**
| Container Name | Service | Internal Port | External Port | Purpose |
|---------------|---------|---------------|---------------|---------|
| `airmedsim-backend` | backend | 8000 | 9002 | FastAPI backend API |
| `airmedsim-frontend` | frontend | 5173 | 9003 | React/Vite frontend |
| `airmedsim-db` | postgres | 5432 | 9004 | PostgreSQL database |
| `airmedsim-nginx` | nginx | 9000 | 9000 | Reverse proxy |
| `airmedsim-osrm` | osrm-montana | 5000 | 9001 | OSRM routing server |

**Database Connection:**
- Database: `airmedsim`
- User: `airmedsim`
- Password: `airmedsim_dev`
- Connection string: `postgresql://airmedsim:airmedsim_dev@postgres:5432/airmedsim`

**Common Docker Commands:**
```bash
# Check running containers
docker compose ps

# Access PostgreSQL database
docker compose exec -T postgres psql -U airmedsim -d airmedsim -c "SELECT * FROM simulation_runs;"

# Restart backend (after config changes)
docker compose restart backend

# View logs
docker compose logs -f backend

# Run database migrations
docker compose exec backend alembic upgrade head
```

## FlightRadar24 (FR24) API Integration

**Account:** Essential subscription (666,000 credits/month)

**Rate Limits (STRICT - do not exceed):**
| Limit | Value | Our Setting | Buffer |
|-------|-------|-------------|--------|
| Requests/minute | 30 (hard limit) | 25 (soft limit) | 17% |
| Min delay between requests | 2.0s | 2.5s | 25% |

**Credit Costs:**
| Endpoint | Credits | Use Case |
|----------|---------|----------|
| `/flight-summary/light` | 10 | Discover flights by registration |
| `/flight-tracks` | 20 | Download GPS track for a flight |

**Implementation Files:**
- `src/airmedsim/data/fr24/rate_limiter.py` - Centralized rate limiting with Redis
- `src/airmedsim/data/fr24/api_client.py` - HTTP client with retry logic
- `src/airmedsim/data/fr24/sync_service.py` - Flight discovery and track download
- `scripts/fr24_backfill.py` - Historical data backfill script

**Key Principles:**
1. NEVER hit the 30 req/min hard limit - stay at 25 or below
2. Always use the rate limiter - never make direct API calls
3. Monitor credit usage - 666,000/month is the hard cap
4. The rate limiter uses Redis for cross-process coordination

**Backfill Command:**
```bash
# Backfill specific aircraft with 2 months of data
docker exec airmedsim-backend python /scripts/fr24_backfill.py \
  --aircraft N441LF N246NE --months 2

# Check credit usage
docker exec airmedsim-backend python -c "
from airmedsim.data.fr24.api_client import FR24APIClient
import asyncio
async def check():
    client = FR24APIClient()
    stats = await client.get_usage_statistics()
    print(stats)
    await client.close()
asyncio.run(check())
"
```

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
- Right Panel (40%): Split into two sections:
  - **MetricsDashboard** (compact): 4 inline KPI cards (Active, Done, Avg Wait, Avg Transport) + 2 mini sparklines for time series
  - **TransfersPanel**: Transfer-centric view grouped by lifecycle stage (active vs completed), with progress bars and timing info

**Performance**:
- Limit animated markers <100 (use clustering)
- Update interval 1-5s (not true real-time)
- WebSocket push, lazy loading with virtualized scrolling
- Interactive: Click markers for details, time scrubber for replay
- WCAG 2.1 AA compliance, colorblind-friendly palettes (ColorBrewer)

**UI Components** (in `web/frontend/src/components/`):
Key components for simulation playback and visualization. See component JSDoc and test files for detailed props and behavior.
- **SimulationViewer.tsx**: Main view integrating map, filters, legend, playback. Has Normal/Yakety mode.
- **MetricsDashboard.tsx**: 4 KPI cards with sparklines (uses `transport_time` for transport metric)
- **TransfersPanel.tsx**: Transfer list with progress bars, supports `highlightActive` for animations
- **AnimatedAmbulance.tsx**: Animated markers with 911 badge for dual-use vehicles
- **MapLegend.tsx**: Collapsible legend with status colors, vehicle types, hospital markers
- **PlaybackControls.tsx**: Timeline scrubber with speed control
- **SimulationPage.tsx**: URL-routable page (`/simulation/:id`) for shareable simulations

## Frontend Routing

**Library**: React Router DOM v7 for client-side routing

**Routes** (defined in `web/frontend/src/main.tsx`):
- `/` - Redirects to `/map`
- `/map` - Map view with hospital network and simulation runner
- `/analytics` - Analytics dashboard (auto-selects most recent run)
- `/analytics/:runId` - Analytics dashboard with specific run selected (e.g., `/analytics/287`)
- `/scenarios` - What-If scenario builder and comparison
- `/simulation/:id` - Simulation playback page for shareable URLs

**Google Maps Loading**: `LoadScript` is wrapped around all routes in `main.tsx` to ensure Google Maps is loaded once and shared across all pages.

**Flow for Shareable Simulations**:
1. User runs simulation from main page
2. Backend returns `run_id` after saving simulation to database
3. Frontend navigates to `/simulation/{run_id}`
4. SimulationPage fetches complete simulation data via API
5. URL can be copied and shared with others

**API Endpoint**:
- `GET /api/simulation/{run_id}` - Returns complete simulation data including:
  - `run_id`, `config_name`, `dispatch_strategy`
  - `summary` - KPIs (completed, avg_wait_time, etc.)
  - `events` - All simulation events for playback
  - `transfers` - All transfer records
  - `config` - Simulation config including ambulances (falls back to YAML if not in database)

## PDF Report Generation

**Library**: WeasyPrint for HTML-to-PDF conversion with Jinja2 templates and Matplotlib for charts

**Report Types**:
- **Executive Summary**: High-level KPIs, timing charts, priority distribution, and actionable recommendations for leadership
- **Detailed Analysis**: Complete transfer-level data with individual transfer records, timing breakdowns, and cost analysis
- **Comparison Report**: Side-by-side comparison of multiple simulation runs with best performer highlighting

**Features**:
- Auto-generated charts (timing metrics, priority distribution, utilization, comparison bars)
- Smart recommendations based on KPI thresholds (completion rate, wait times, utilization)
- Professional PDF formatting with consistent styling
- Export buttons in AnalyticsDashboard UI

**API Endpoints**:
- `GET /api/reports/executive/{run_id}` - Download executive summary PDF
- `GET /api/reports/detailed/{run_id}` - Download detailed analysis PDF
- `POST /api/reports/comparison` - Download comparison PDF for multiple runs (body: list of run IDs)

**Dependencies** (in web/backend/pyproject.toml):
- weasyprint: HTML-to-PDF conversion
- jinja2: Template rendering
- System packages in Dockerfile: libpango, libcairo, libfontconfig, libgdk-pixbuf

## What-If Scenario Analysis

**Purpose**: Enable users to create, modify, and compare different simulation scenarios to test how changes in parameters affect outcomes.

**UI Components** (in `web/frontend/src/components/`):
- **ScenariosPage.tsx**: Main container with sub-navigation between builder and comparison views
- **ScenarioBuilder.tsx**: Form-based interface for creating/editing scenario configurations
- **ScenarioComparison.tsx**: Run multiple scenarios and compare results side-by-side

**Features**:
- Create and save named scenario configurations
- Modify simulation parameters (duration, warm-up, replications, random seed)
- Adjust demand parameters (arrival rate, priority distribution)
- Select dispatch strategies (closest_available, priority_weighted, load_balancing)
- Run multiple scenarios sequentially and compare results
- Visual comparison with charts (completion rate bars, ROI comparison, timing metrics, radar chart)
- Highlight best-performing scenario for each metric
- Export comparison results to PDF

**Navigation**: Access via "What-If" tab in main application header

**API Endpoints** (scenario configuration management):
- `GET /api/configs` - List all scenario configurations
- `GET /api/configs/{config_name}` - Get specific configuration
- `POST /api/configs` - Create new configuration
- `PUT /api/configs/{config_name}` - Update configuration
- `DELETE /api/configs/{config_name}` - Delete (soft delete) configuration

**Types** (in `web/frontend/src/types/index.ts`):
- `ScenarioConfig`: Full configuration structure with simulation, demand, and infrastructure settings
- `ScenarioListItem`: Summary info for listing scenarios
- `DispatchStrategy`: Union type for dispatch algorithm options
- `ScenarioRunRequest`: Parameters for running a scenario

**Workflow**:
1. Create or select a scenario configuration in Scenario Builder
2. Modify parameters as needed (simulation duration, arrival rates, priority distribution)
3. Switch to Compare Scenarios view
4. Add multiple scenarios with different configs/dispatch strategies
5. Run all scenarios to generate results
6. Review comparison table and charts
7. Export comparison PDF for stakeholder review


## Development Standards

### Python Style

- Follow PEP 8 conventions
- Use type hints for function signatures
- Docstrings for all public functions and classes
- Maximum line length: 120 characters (flake8 standard, 88 for black)

### DRY Principle (Don't Repeat Yourself)

- **Avoid code duplication**: If the same logic appears more than once, extract it into a function or variable
- **Consolidate conditional branches**: When multiple if/else branches have identical code, restructure to have a single fallback
- **Extract common patterns**: Look for repeated patterns across files and consider shared utilities
- **Refactor when you see duplication**: Don't leave duplicated code "for later" - fix it immediately

**Example - Before (bad):**
```typescript
if (condition1) {
  // unique logic for condition1
} else {
  position = { lat: a + (b - a) * progress, lng: c + (d - c) * progress };
}
if (condition2) {
  // unique logic for condition2
} else {
  position = { lat: a + (b - a) * progress, lng: c + (d - c) * progress };  // DUPLICATE!
}
```

**Example - After (good):**
```typescript
const result = condition1 ? getCondition1Result() : condition2 ? getCondition2Result() : null;
if (result) {
  position = result;
} else {
  // Single fallback
  position = { lat: a + (b - a) * progress, lng: c + (d - c) * progress };
}
```

### Code Quality & Linting

**Python (Flake8)**:
- Configuration: `.flake8` at project root
- Enforced checks:
  - F841: Unused variables (catches `x = foo()` never used)
  - F401: Unused imports (strict in `src/`, lenient in `tests/`, `examples/`)
  - E722: Bare except clauses (must specify exception types)
  - E501: Line too long (120 char limit)
- Per-file exceptions:
  - `__init__.py`: Allow F401 (re-exports)
  - `tests/**/*.py`: Allow F401, F841 (test fixtures, pytest imports)
  - `examples/*.py`: E501 only (long lines for readability)
  - `scripts/*.py`: E501 only (long lines for readability)
- **IMPORTANT - Test file imports**: While F401 is ignored by flake8 in test files for pytest fixtures, **you must still remove genuinely unused imports**. The pre-push hook enforces this with pyflakes. Use `# noqa: F401` only for imports that appear unused but are needed:
  ```python
  import pytest  # noqa: F401 - needed for fixture discovery
  from conftest import some_fixture  # noqa: F401 - pytest fixture via dependency injection
  ```
- **IMPORTANT - Unused variables**: Use `_` prefix for intentionally unused variables everywhere (including tests). The pre-push hook enforces this.
  ```python
  _metrics = sim.run()  # Only care about side effects, not return value
  ```
- Pre-push hook: Automatically runs before `git push` (installed via `scripts/install_git_hooks.sh`)
  - Runs flake8 (respects config)
  - Checks for unprefixed unused variables with pyflakes (catches test files)
  - Checks for unused imports in test files with pyflakes (catches what flake8 allows)
  - **Runs mypy type checker** (currently checks web/backend/ only)
- Manual checks:
  - `poetry run flake8 src/ tests/ examples/ scripts/`
  - `poetry run mypy web/backend/`
- CI/CD enforcement: Fails build on critical errors

**Python (Black)**:
- Auto-formatter for consistent code style
- Run before committing: `poetry run black src/ tests/ examples/ scripts/`
- Line length: 88 characters
- CI/CD check: `poetry run black --check src/ tests/ examples/ scripts/`

**Frontend (Prettier)**:
- Configuration: Uses project defaults
- Formats: TypeScript, TSX, JavaScript, JSX, JSON, CSS, Markdown
- Check formatting: `npm run format:check` (in `web/frontend/`)
- Auto-fix: `npm run format` (in `web/frontend/`)
- CI/CD enforcement: Fails build if code not formatted

**Frontend (ESLint)**:
- Configuration: `web/frontend/eslint.config.js`
- TypeScript-specific checks via `@typescript-eslint` plugin
- Enforced rules:
  - `@typescript-eslint/no-unused-vars`: Catches unused variables and imports (error)
  - Exception: Variables/parameters prefixed with `_` are allowed
  - `no-console`: Warns on console.log (allow console.warn, console.error)
- Per-file exceptions:
  - Test files (`*.spec.ts`, `*.test.ts`): Allow unused vars, explicit any
- Manual check: `npm run lint` (in `web/frontend/`)
- CI/CD enforcement: Fails build on errors

**Frontend (TypeScript)**:
- Configuration: `tsconfig.app.json`, `tsconfig.node.json`
- Strict mode enabled: `strict: true`
- Additional checks:
  - `noUnusedLocals: true` (catches unused variables)
  - `noUnusedParameters: true` (catches unused function params)
  - `noFallthroughCasesInSwitch: true`
- Type check: `npm run type-check` (in `web/frontend/`)
- CI/CD enforcement: `tsc -b --noEmit` must pass

**Git Hooks**:
- Pre-push hook location: `.git/hooks/pre-push`
- Installation: `bash scripts/install_git_hooks.sh`
- Runs before allowing push:
  1. Flake8 (code quality and style)
  2. Pyflakes (unprefixed unused variables, unused imports in tests)
  3. **Mypy (type checking on web/backend/)**
- Override: Not recommended, fix issues instead

**Best Practices**:
- Run formatters before committing: `poetry run black .` and `npm run format`
- Fix linting errors immediately: Don't accumulate technical debt
- Use `_` prefix for intentionally unused variables to signal intent to both tools and reviewers:
  ```python
  _result = call_with_side_effects()  # Return value not needed
  _n, _bins, _patches = ax.hist(data)  # Only care about side effect (plotting)
  for _i in range(10):  # Loop variable not used
  ```
  Note: Flake8's F841 check doesn't always catch tuple unpacking, so this convention is critical
- Remove imports when removing code: Automated via autoflake for Python
- Test files can be more lenient, but production code must be strict

### Testing

- Write unit tests for new functionality
- Maintain test coverage for critical paths
- Use pytest as the testing framework
- Python tests: `poetry run pytest tests/ -v`
- Frontend unit tests: `npx vitest run` (in `web/frontend/`)
- Frontend E2E tests: `npm test` (requires backend API running)

**CRITICAL: Tests must test production code, not helper functions**
- Tests MUST import and test the actual production code
- If a test file doesn't import the module being tested, that's a bug
- Helper functions in test files should ONLY create fixtures/test data
- NEVER reimplement business logic in test files - test the real code
- Ask before writing: "Am I testing actual code, or a copy of it?"

**Bad example (DO NOT DO THIS):**
```typescript
// BAD: Reimplementing the hook logic in the test file
function calculateAmbulanceState(...) { /* reimplementation */ }

it("should work", () => {
  const result = calculateAmbulanceState(...);  // Testing the reimplementation!
  expect(result).toBe(...);
});
```

**Good example:**
```typescript
// GOOD: Import and test the actual hook
import { useSimulationPlayer } from "./useSimulationPlayer";

it("should work", () => {
  const { result } = renderHook(() => useSimulationPlayer(...));
  expect(result.current.ambulances.get("AMB001")?.status).toBe("idle");
});
```

**CRITICAL: Frontend tests MUST use `data-testid` or `id` attributes for element selection**

All frontend tests (unit tests and E2E tests) MUST use stable selectors:
- ✅ `data-testid` attributes (preferred): `[data-testid="submit-button"]`
- ✅ `id` attributes: `#submit-button`
- ✅ Semantic roles: `getByRole("button", { name: "Submit" })`
- ✅ Text content for labels: `getByText("Submit")`
- ❌ **NEVER use CSS/Tailwind classes**: `.bg-red-500`, `.flex-1`, `.cursor-pointer`

**Why this matters:**
- CSS classes are for styling, not element identification
- Tailwind classes change frequently during UI refinement
- Class-based selectors make tests brittle and hard to maintain
- `data-testid` attributes explicitly mark elements for testing

**Example - Adding test IDs to components:**
```tsx
// Component
<button
  className="px-4 py-2 bg-primary-600 hover:bg-primary-500"
  data-testid="load-simulation-button"
>
  Load Simulation
</button>

// Test
const button = page.locator('[data-testid="load-simulation-button"]');
await button.click();
```

**Exception:** Checking computed styles (e.g., dark mode tests) may verify style properties via `getComputedStyle()`, but element selection must still use `data-testid`.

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

### CI/CD Monitoring

**IMPORTANT**: After every push, actively monitor GitHub Actions workflows for failures.

**Workflow**:
1. After pushing changes, immediately run `gh run list --branch <branch-name> --limit 5` to check workflow status
2. Start a background monitoring process that periodically checks for workflow failures
3. If any workflow fails:
   - Immediately inform the user about the failure
   - Retrieve the failure details with `gh run view <run-id> --log-failed`
   - If a todo list exists, add an item to fix the CI/CD failure
   - If no todo list exists, immediately begin investigating and fixing the issue
4. Continue monitoring until all workflows complete successfully

**Commands**:
- List recent runs: `gh run list --branch <branch> --limit 5`
- View run details: `gh run view <run-id>`
- View failure logs: `gh run view <run-id> --log-failed`
- Watch run progress: `gh run watch <run-id>`

**Best Practice**: Be proactive about CI/CD monitoring - don't wait for the user to report failures

### GitHub CLI (gh) Usage

**IMPORTANT**: Always use `gh api` directly instead of high-level `gh` commands for modifying PRs/issues.

The `gh pr edit` and similar commands can fail silently due to deprecated GitHub features (e.g., Projects Classic). Use the API directly for reliable operations:

```bash
# Update PR description - USE THIS
gh api repos/OWNER/REPO/pulls/PR_NUMBER -X PATCH -f body="New description"

# DON'T use: gh pr edit PR_NUMBER --body "New description"

# Update PR title
gh api repos/OWNER/REPO/pulls/PR_NUMBER -X PATCH -f title="New title"

# Add labels
gh api repos/OWNER/REPO/issues/PR_NUMBER/labels -X POST -f labels[]="bug"

# Create PR comment
gh api repos/OWNER/REPO/issues/PR_NUMBER/comments -X POST -f body="Comment text"
```

**Read operations** can still use high-level commands:
```bash
gh pr view 25 --json title,body
gh pr list --state open
gh issue list
```

## Notes

- This is a **Python 3.12** project
- Virtual environment is located in .venv/
- Whenever you add a new feature, add tests for it
- Use session fixtures in pytests for anything that would slow down tests to use every time, as long as it doesn't compromise the test quality
- After completing a feature request, please list the next steps automatically after committing to git
- Before commits, please make sure documents and tests are up to date

**Pre-Commit Checklist**:
1. Run formatters: `poetry run black .` and `cd web/frontend && npm run format`
2. Run linters: `poetry run flake8 src/` and `npm run lint`
3. **IMPORTANT - Run type checks**: `poetry run mypy web/backend/` (Python) and `npm run type-check` (frontend)
4. Run tests: `poetry run pytest tests/` and verify key tests pass
5. Update documentation if adding new features or changing APIs
6. Git hooks will automatically run flake8, pyflakes, and mypy on push
- Whenever you install a new package or modify `pyproject.toml`, make sure to update the `poetry.lock` file by running `poetry lock`
- Don't add or use psycopg2 unless you have verified that it's absolutely necessary, prefer using asyncpg
- When monitoring a CI run, please check its status at least once per minute
- Always run tests locally before pushing to github