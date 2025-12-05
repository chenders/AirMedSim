# GitHub Copilot Instructions for AirMedSim

## Project Overview

Inter-hospital patient transfer simulation system optimizing coordination strategies for rural and underserved populations. Goal: reduce median transfer time from 17 hours to under 4 hours through systematic policy optimization.

## Tech Stack

- **Backend**: Python 3.12, SimPy (discrete event simulation), FastAPI, SQLAlchemy (async), PostgreSQL
- **Frontend**: React, TypeScript, @vis.gl/react-google-maps, deck.gl
- **Infrastructure**: Docker, OSRM (routing), Poetry (Python deps), npm (frontend deps)
- **Testing**: pytest, pytest-asyncio, React Testing Library, Playwright

## Domain Context

This is an **EMS/healthcare simulation** focused on:
- Patient transfers between hospitals
- Ambulance dispatch and routing
- Resource constraints (beds, ambulances, crews)
- Weather impacts on transport
- Clinical priorities (critical/urgent/stable)
- Regulatory compliance (EMTALA, HIPAA)

**Key entities**: Patients, Ambulances, Hospitals, Transfer Requests, Dispatchers

## Python Code Standards

### Style and Formatting

- Follow PEP 8 conventions
- Use Black formatter (88 char line length)
- Type hints required for all function signatures
- Docstrings for all public functions and classes
- Use `ruff` for linting

### Type Safety

**MANDATORY: All code must pass mypy type checking before committing**

- **CRITICAL**: Always use type hints: `def func(param: Type) -> ReturnType:`
- **CRITICAL**: Use `Type | None` for nullable values, NOT bare types assigned to None:
  ```python
  # Correct
  db: MyClass | None = None

  # Incorrect - mypy error
  db: MyClass = None
  ```

#### Mandatory None Check Pattern

**ALWAYS check for None before accessing methods/attributes on Optional types**

```python
# CORRECT - Check for None first
if db is None:
    raise HTTPException(status_code=503, detail="Database not initialized")
result = await db.get_data()  # Safe after None check

# INCORRECT - Will cause mypy error
result = await db.get_data()  # ERROR: Item "None" has no attribute "get_data"
```

**This pattern is REQUIRED for:**
- Global variables that might be None (`db`, `config`, etc.)
- Function parameters with `Type | None` annotations
- Dictionary `.get()` results
- Any variable that could be None

#### Common Type Error Fixes

- **Nullable lists**: `variable: list[float] = [x for x in raw if x is not None]`
- **SQL results**: `int(value) if value is not None else 0`
- **Safe attribute access**: `getattr(obj, 'attr', default_value)`
- **Alembic imports**: Use `# type: ignore[attr-defined]` for dynamic imports:
  ```python
  from alembic import context  # type: ignore[attr-defined]
  from alembic import op  # type: ignore[attr-defined]
  ```

#### Type Checking Enforcement

- **Pre-push hook**: Automatically runs `mypy web/backend/` before every push
- **Zero tolerance**: Fix ALL mypy errors before committing
- **No bypassing**: Don't use `--no-verify` unless emergency

### SimPy Patterns

- Use generator functions with `yield` for processes
- Resources: `simpy.Resource`, `simpy.PriorityResource` for urgency-based dispatch
- Time in minutes throughout simulation
- Context managers for resource requests: `with resource.request() as req:`
- Record events in metrics: `self.metrics.record_event(event_type, timestamp, **kwargs)`

### Database Patterns

- Use async SQLAlchemy: `async with engine.begin() as conn:`
- Store config as JSONB in simulation_runs table
- Event sourcing for transfer_events table
- Always handle None from `scalar()` and `fetchone()`
- Type annotations for complex structures: `Dict[str, Dict[str, float]]`

### PostGIS Spatial Queries

The database uses PostGIS extension for efficient spatial queries. Use `SpatialRepository` for geographic operations:

```python
from airmedsim.data.repositories.spatial_repository import SpatialRepository

# Find hospitals within 50 miles
hospitals = await spatial_repo.find_hospitals_within_distance(
    latitude=33.4484, longitude=-112.0740, distance_miles=50.0, state="AZ"
)

# Find 5 nearest hospitals
nearest = await spatial_repo.find_nearest_hospitals(
    latitude=33.4484, longitude=-112.0740, limit=5
)

# Calculate geodetic distance
distance = await spatial_repo.calculate_distance_miles(lat1, lon1, lat2, lon2)
```

**Key concepts:**
- Hospitals have `location GEOGRAPHY(POINT, 4326)` column for spatial queries
- Use `ST_DWithin` for radius queries (uses GIST index)
- Use `<->` operator for K-nearest queries
- Distances are in meters in PostGIS, convert to miles: `distance / 1609.34`
- Always use WGS84 (SRID 4326) for accurate geodetic calculations

### Testing

- Write unit tests for all new functionality using pytest
- Use session fixtures for slow operations
- Async tests: use `@pytest.mark.asyncio` decorator
- Keep tests focused and fast
- Minimum coverage for critical paths
- **CRITICAL - Test file imports**: Remove ALL genuinely unused imports from test files. The pre-push hook enforces this with pyflakes (catches what flake8 allows). Only use `# noqa: F401` for imports that appear unused but are actually needed:
  ```python
  import pytest  # noqa: F401 - needed for fixture discovery
  from conftest import db_fixture  # noqa: F401 - pytest fixture via dependency injection
  ```
  Common mistake: Importing `numpy as np` or `datetime` but never using them - remove these
- **CRITICAL - Unused variables**: Always prefix intentionally unused variables with `_`:
  ```python
  _metrics = sim.run()  # Only care about side effects
  for _i in range(10):  # Loop variable not used
  ```
  The pre-push hook will fail if you have unprefixed unused variables

## Frontend Code Standards

### TypeScript

- Strict type checking enabled
- Use interfaces for data structures
- No `any` types without justification
- Prefer functional components with hooks

### React Patterns

- Use hooks: useState, useEffect, useMemo, useCallback
- Custom hooks for shared logic
- Lazy loading with virtualization for large lists
- WebSocket updates at 1-5s intervals (not real-time)

### Visualization

- Use @vis.gl/react-google-maps for maps
- deck.gl for heat maps, arc layers, clustering
- Limit animated markers to <100 (use clustering)
- Color-blind friendly palettes (ColorBrewer)
- WCAG 2.1 AA compliance

### Performance

- Memoize expensive calculations
- Debounce user input
- Virtualize long lists
- Lazy load components

## Key Simulation Concepts

### Discrete Event Simulation (DES)

- Poisson arrivals: `inter_arrival_time = rng.exponential(60.0 / lambda_per_hour)`
- Queue theory validation: M/M/c model
- Warm-up period: discard first 100 entities
- Multiple replications: 15-30 with different seeds

### Metrics and KPIs

**Time metrics** (minutes):
- Wait time: call received → dispatch
- Response time: dispatch → arrival at scene
- Scene time: arrival at origin → departure
- Transport time: departed scene → arrived at destination
- Total time: call received → transfer complete

**Targets**:
- Call-to-dispatch: <10 min
- Dispatch-to-arrival: <30 min
- Total transfer: <4 hrs (critical cases)

**Utilization**:
- Ambulance occupancy %
- Bed occupancy (target 85-95%)
- Vehicle queue length

### Weather Impacts

Travel time multipliers:
- Wet conditions: 1.15x
- Snow: 1.5x
- Ice: 2.0x
- Air transport restricted by: icing, IMC, fog

### Routing

- OSRM for actual road routes
- Haversine for straight-line distances (fallback)
- Return distance in miles, time in minutes
- Cache distance matrices for performance

## Code Organization

- Keep business logic separate from UI/presentation
- Use clear, descriptive variable and function names
- Avoid deep nesting; prefer early returns
- Don't over-engineer: only implement what's requested
- No backwards-compatibility hacks for unused code

## Common Patterns

### Configuration Loading

```python
from airmedsim.utils.config import Config

config = Config("config/montana.yaml")
arrival_rate = config.demand.arrival_rate_per_hour
```

### Transfer Request Processing

```python
transfer = TransferRequest(
    patient=patient,
    origin_hospital=origin,
    destination_hospital=dest,
    requested_time=env.now,
)
transfer.update_state(TransferState.DISPATCHED, env.now)
```

### Dispatch Strategy

```python
from airmedsim.simulation.dispatch import DispatchStrategy

if strategy == DispatchStrategy.CLOSEST_AVAILABLE:
    ambulance = find_closest_available(ambulances, location)
elif strategy == DispatchStrategy.PRIORITY_BASED:
    ambulance = find_best_for_priority(ambulances, patient.priority)
```

### Database Operations

```python
async with engine.begin() as conn:
    result = await conn.execute(query)
    row = result.fetchone()
    if row is None:
        raise ValueError("Record not found")
    return int(row[0])
```

## Validation Approach

- **Conceptual**: Walk through logic with domain experts (EMs physicians, dispatchers)
- **Data**: Fit distributions to empirical data (chi-square, K-S tests)
- **Operational**: Face validity, trace validation, historical comparison
- **Sensitivity**: Vary parameters ±20%, create tornado diagrams

## Avoid These Patterns

- Don't use `print()` for logging (use `logging` module)
- Don't use bare `except:` clauses
- Don't add features beyond what's requested
- Don't create abstractions for one-time operations
- Don't add error handling for scenarios that can't happen
- Don't use `time.sleep()` in simulation (use `yield env.timeout()`)
- Don't hard-code values that should be in config

## Intentionally Unused Variables

Always use `_` prefix for intentionally unused variables to signal intent to tools and reviewers:

```python
# Return value not needed (side effect only)
_result = call_with_side_effects()

# Tuple unpacking - only care about plotting side effect
_n, _bins, _patches = ax.hist(data)

# Loop variable not used
for _i in range(10):
    do_something()
```

**Why this matters:**
- Flake8's F841 check doesn't always catch tuple unpacking with unused variables
- GitHub Copilot and other code review tools will flag unprefixed unused variables
- The `_` prefix explicitly documents that variables are intentionally unused
- Prevents confusion during code review

## Dependencies

- Document new dependencies in requirements.txt or pyproject.toml
- Pin major versions for stability
- Justify all new dependencies
- Use poetry for Python: `poetry add package-name`
- Use npm for frontend: `npm install package-name`

## Git Practices

- Clear, descriptive commit messages
- Focused commits (single logical change)
- Don't commit IDE-specific files
- Run tests before committing
- Format with Black before committing Python code
- Format with Prettier before committing frontend code

## Domain-Specific Terminology

- **EMS**: Emergency Medical Services
- **EMTALA**: Emergency Medical Treatment and Labor Act (transfer requirements)
- **BLS/ALS/CCT**: Basic/Advanced/Critical Care Transport levels
- **Trauma level**: Hospital capability (Level I-IV)
- **Scene time**: Time spent at origin loading patient
- **Handoff time**: Time spent at destination transferring care
- **Acuity**: Patient severity (critical/urgent/stable)
- **NEMSIS**: National EMS Information System (data standard)

## Example Code Snippets

### SimPy Transfer Process

```python
def transfer_process(self, transfer: TransferRequest):
    """Process a single patient transfer."""
    with self.ambulance_resource.request() as req:
        yield req  # Wait for ambulance

        dispatch_time = self.env.now
        transfer.update_state(TransferState.DISPATCHED, dispatch_time)

        travel_time = calculate_travel_time(origin, destination)
        yield self.env.timeout(travel_time)

        transfer.update_state(TransferState.COMPLETED, self.env.now)
        self.metrics.add_transfer(transfer)
```

### Async Database Query

```python
async def get_hospital_count(engine: AsyncEngine) -> int:
    """Get total hospital count."""
    async with engine.begin() as conn:
        result = await conn.execute(
            text("SELECT COUNT(*) FROM hospitals")
        )
        count = result.scalar()
        return int(count) if count is not None else 0
```

### React Component with Map

```typescript
function TransferMap({ events }: { events: SimulationEvent[] }) {
  const [selectedEvent, setSelectedEvent] = useState<SimulationEvent | null>(null);

  const ambulanceMarkers = useMemo(() =>
    events
      .filter(e => e.event_type === 'ambulance_dispatched')
      .map(e => ({
        position: { lat: e.latitude, lng: e.longitude },
        key: e.transfer_id,
      })),
    [events]
  );

  return (
    <Map>
      {ambulanceMarkers.map(marker => (
        <Marker key={marker.key} position={marker.position} />
      ))}
    </Map>
  );
}
```

## When Suggesting Code

1. Consider the simulation context (SimPy, discrete events, queuing)
2. Use proper type hints and None handling
3. Follow the async patterns for database operations
4. Record events in metrics for analysis
5. Use configuration objects instead of hard-coded values
6. Think about statistical validity (multiple replications, warm-up periods)
7. Consider domain constraints (weather, regulatory, clinical)
8. Optimize for clarity over cleverness
