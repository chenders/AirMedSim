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
- **AmbulanceFilter.tsx**: Collapsible filter panel to show/hide ambulance types by category
  - Types: Air (🚁), CCT (🚑), ALS (🚑), BLS (🚐)
  - Show All / Hide All bulk toggle buttons
  - Props: `visibleTypes: Set<AmbulanceType>`, `onToggle: (type) => void`
  - Tests: `AmbulanceFilter.test.tsx`
- **MapLegend.tsx**: Collapsible legend showing map symbology
  - Ambulance Status Colors: Idle (light blue), En Route (yellow), At Scene (green), Transporting (red), At Hospital (purple), Returning (gray) - displayed as rectangles
  - Vehicle Types: Air/CCT+ALS/BLS with icons and descriptions
  - 911 Badge: Indicates dual-use ambulances that also respond to 911 calls
  - Hospital Markers: Acute Care (red), Critical Access (blue), Veterans (green), Other (purple)
  - Tests: `MapLegend.test.tsx`
- **MetricsDashboard.tsx**: Compact metrics display with inline KPI cards and mini sparklines
  - 4 metrics: Active Transfers, Completed, Avg Wait Time, Avg Transport Time
  - Mini sparkline charts always visible (prevent layout shift): "Avg Wait" and "Avg Transport"
  - Sparkline values displayed below chart, left-aligned
  - Uses `transport_time` field (not `total_time`) for transport metric
  - Tests: `MetricsDashboard.test.tsx`
- **TransfersPanel.tsx**: Transfer-centric view grouped by lifecycle stage
  - Active transfers with progress bars, route info, timing details
  - Completed transfers in collapsible section (compact view)
  - Limits: 50 active, 20 completed shown
  - `highlightActive` prop: Triggers attention animations (header pulse, shimmer border on first card)
  - Tests: `TransfersPanel.test.tsx`
- **TransferCard.tsx**: Individual transfer card with full and compact views
  - Full view: progress bar, priority badge, route, timing info
  - Compact view: checkmark, ID, route, total time
  - Tests: `TransferCard.test.tsx`
- **TransferProgressBar.tsx**: Visual progress indicator for transfer lifecycle stages
  - Stages: Requested → Dispatched → At Scene → In Transit → At Hospital → Completed
- **PlaybackControls.tsx**: Compact simulation playback controls with timeline scrubber
- **AnimatedAmbulance.tsx**: Animated ambulance marker on map
  - 911 badge: Black badge with white text, rotated 90° to fit along vehicle length
  - Displayed on dual-use ambulances (`service_type: "dual_use"`)
  - Tests: `AnimatedAmbulance.test.tsx`
- **SimulationViewer.tsx**: Main simulation view integrating map, filters, legend, and playback
  - Mode dropdown: Normal/Yakety - plays Yakety Sax audio during playback
  - Auto-scroll: Scrolls to transfers panel when 2+ transfers exist, with attention animations
  - CSS animations: `animate-header-attention` (blue pulse), `animate-shimmer-border` (border glow)
- **SimulationPage.tsx**: URL-routable page for loading saved simulations by ID
  - Enables shareable URLs like `/simulation/123`
  - Fetches simulation data via `GET /api/simulation/{run_id}`
  - Tests: `SimulationPage.test.tsx`

## Frontend Routing

**Library**: React Router DOM v7 for client-side routing

**Routes** (defined in `web/frontend/src/main.tsx`):
- `/` - Main application (App.tsx) with Map, Analytics, and What-If tabs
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