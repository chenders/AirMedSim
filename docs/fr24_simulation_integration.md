# FR24 Data Integration with AirMedSim Simulation Engine

*Generated: 2025-12-14*

This document provides comprehensive documentation of how FlightRadar24 (FR24) flight data integrates with the AirMedSim simulation engine.

---

## Table of Contents

1. [Data Flow Architecture](#1-data-flow-architecture)
2. [Flight Data Tables & Schema](#2-flight-data-tables--schema)
3. [How FR24 Data Calibrates Simulation Parameters](#3-how-fr24-data-calibrates-simulation-parameters)
4. [Flight Analytics Module](#4-flight-analytics-module)
5. [Analysis Script Integration](#5-analysis-script-integration)
6. [Database Repository Methods](#6-database-repository-methods)
7. [Simulation Engine Integration Points](#7-simulation-engine-integration-points)
8. [Web API Exposure](#8-web-api-exposure)
9. [Calibration Report Summary](#9-calibration-report-summary)
10. [Validation & Testing](#10-validation--testing)
11. [Configuration to Simulation Flow](#11-configuration-to-simulation-flow)
12. [Key Observations](#12-key-observations)
13. [File Manifest](#13-file-manifest)

---

## 1. Data Flow Architecture

FR24 data follows this pipeline:

```
FR24 API → API Client → Sync Service → Repository → Database → Flight Analytics → Simulation Config → Engine
```

**Key Files:**

| Component | File Path | Purpose |
|-----------|-----------|---------|
| API Client | `src/airmedsim/data/fr24/api_client.py` | HTTP client with rate limiting |
| Sync Service | `src/airmedsim/data/fr24/sync_service.py` | Orchestrator for discovery & download |
| Repository | `src/airmedsim/data/repositories/fr24_repository.py` | Database operations |
| Analytics | `src/airmedsim/data/fr24/flight_analytics.py` | Flight metrics extraction |
| Config | `config/simulation_config.yaml` | Calibrated simulation parameters |

---

## 2. Flight Data Tables & Schema

The integration uses 4 PostgreSQL tables:

### Table 1: `air_ambulance_fleet`

Aircraft metadata and tracking information.

| Column | Type | Description |
|--------|------|-------------|
| `n_number` | VARCHAR | Aircraft registration (primary key) |
| `aircraft_type` | VARCHAR | Aircraft type code |
| `make` | VARCHAR | Manufacturer |
| `model` | VARCHAR | Model designation |
| `operator` | VARCHAR | Operating company |
| `parent_company` | VARCHAR | Parent organization |
| `cruise_speed_kts` | INTEGER | Cruise speed in knots |
| `range_nm` | INTEGER | Range in nautical miles |
| `patient_capacity` | INTEGER | Patient transport capacity |
| `priority_score` | INTEGER | Sync priority ranking |
| `flights_found` | INTEGER | Total flights discovered |
| `last_sync_attempt` | TIMESTAMP | Last API query time |
| `fr24_verified` | BOOLEAN | Whether aircraft confirmed in FR24 |
| `base_location` | TEXT | Home base description |
| `city` | VARCHAR | Base city |
| `state` | VARCHAR | Base state |

### Table 2: `fr24_flight_discoveries`

Flights discovered via API query, pending track download.

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `fr24_id` | VARCHAR | FlightRadar24 flight identifier |
| `n_number` | VARCHAR | Aircraft registration |
| `callsign` | VARCHAR | Flight callsign |
| `departure_time` | TIMESTAMP | Departure timestamp |
| `arrival_time` | TIMESTAMP | Arrival timestamp |
| `origin_airport` | VARCHAR | Departure airport code |
| `destination_airport` | VARCHAR | Arrival airport code |
| `track_downloaded` | BOOLEAN | Whether GPS track has been fetched |
| `track_download_attempted_at` | TIMESTAMP | Last download attempt |
| `track_download_error` | TEXT | Error message if download failed |
| `positions_count` | INTEGER | Number of positions in track |

### Table 3: `fr24_flight_logs`

Complete flight records with computed statistics.

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `fr24_id` | VARCHAR | FlightRadar24 flight identifier |
| `n_number` | VARCHAR | Aircraft registration |
| `callsign` | VARCHAR | Flight callsign |
| `departure_time` | TIMESTAMP | Departure timestamp |
| `arrival_time` | TIMESTAMP | Arrival timestamp |
| `flight_duration_minutes` | FLOAT | Total flight duration |
| `departure_airport` | VARCHAR | Departure airport code |
| `arrival_airport` | VARCHAR | Arrival airport code |
| `max_altitude_ft` | INTEGER | Maximum altitude recorded |
| `min_altitude_ft` | INTEGER | Minimum altitude recorded |
| `avg_altitude_ft` | FLOAT | Average altitude |
| `total_distance_nm` | FLOAT | Total distance traveled |
| `route_geometry` | JSON | GeoJSON route representation |
| `raw_data` | JSON | Original FR24 API response |
| `data_source` | VARCHAR | Data source identifier |

### Table 4: `fr24_flight_positions`

GPS track points (millions of records).

| Column | Type | Description |
|--------|------|-------------|
| `id` | BIGINT | Primary key |
| `flight_log_id` | INTEGER | Foreign key to fr24_flight_logs |
| `timestamp` | TIMESTAMP | Position timestamp |
| `latitude` | FLOAT | Latitude in degrees |
| `longitude` | FLOAT | Longitude in degrees |
| `altitude_ft` | INTEGER | Altitude in feet |
| `ground_speed_kts` | FLOAT | Ground speed in knots |
| `heading` | INTEGER | Track heading in degrees |
| `vertical_speed_fpm` | INTEGER | Vertical speed in feet/minute |
| `on_ground` | BOOLEAN | Whether aircraft is on ground |

---

## 3. How FR24 Data Calibrates Simulation Parameters

### Direct Calibration Points

All simulation parameters in `config/simulation_config.yaml` are derived from FR24 flight analysis:

#### Helicopter Parameters

*Calibrated from 2,658 flights, 383,509 position points*

| Parameter | Value | Source |
|-----------|-------|--------|
| `helicopter_startup_mean` | 2.5 min | Observed engine start times |
| `helicopter_startup_std` | 0.5 min | Standard deviation |
| `helicopter_takeoff_mean` | 2.0 min | Ground roll to airborne |
| `helicopter_takeoff_std` | 0.5 min | Standard deviation |
| `helicopter_landing_mean` | 2.0 min | Approach to touchdown |
| `helicopter_landing_std` | 0.5 min | Standard deviation |
| `helicopter_shutdown_mean` | 2.0 min | Engine shutdown duration |
| `helicopter_shutdown_std` | 0.5 min | Standard deviation |
| `helicopter_cruise_altitude_agl` | 2,225 ft | Median cruise altitude (p10=900, p90=6,025) |
| `helicopter_turnaround_mean` | 37.1 min | Median time between flights |
| `helicopter_turnaround_std` | 15.0 min | Standard deviation |
| `cruise_speed_kts` | 115 kts | Median cruise speed (p90=140 kts) |
| `climb_rate_fpm` | 600 fpm | Average from FR24 data |
| `descent_rate_fpm` | 539 fpm | Average from FR24 data |

#### Fixed-Wing Parameters

*Calibrated from 945 flights, 281,862 position points*

| Parameter | Value | Source |
|-----------|-------|--------|
| `fixed_wing_startup_mean` | 7.0 min | Observed engine start times |
| `fixed_wing_startup_std` | 2.0 min | Standard deviation |
| `fixed_wing_takeoff_mean` | 5.0 min | Ground roll to airborne |
| `fixed_wing_takeoff_std` | 1.5 min | Standard deviation |
| `fixed_wing_landing_mean` | 7.0 min | Approach to touchdown |
| `fixed_wing_landing_std` | 2.0 min | Standard deviation |
| `fixed_wing_shutdown_mean` | 5.0 min | Engine shutdown duration |
| `fixed_wing_shutdown_std` | 1.5 min | Standard deviation |
| `fixed_wing_cruise_altitude_agl` | 10,025 ft | Median cruise altitude (p10=3,475, p90=25,000) |
| `fixed_wing_turnaround_mean` | 86.8 min | Median time between flights |
| `fixed_wing_turnaround_std` | 30.0 min | Standard deviation |
| `cruise_speed_kts` | 193 kts | Median cruise speed (p90=303 kts) |
| `climb_rate_fpm` | 1,995 fpm | Average from FR24 data |
| `descent_rate_fpm` | 968 fpm | Average from FR24 data |

#### Calibration Metadata

```yaml
calibration:
  source: "FlightRadar24 API"
  date: "2025-12-14"
  total_flights: 3600
  total_positions: 674384
  unique_aircraft: 16
  date_range: "2025-06-17 to 2025-12-13"
```

---

## 4. Flight Analytics Module

**Module:** `src/airmedsim/data/fr24/flight_analytics.py`

**Purpose:** Analyzes FR24 position data to derive simulation parameters.

### Key Functions

#### `analyze_flight(positions: List[FlightPosition]) -> FlightMetrics`

Processes a single flight's GPS track and extracts:

- **Speed profiles:** cruise speed, minimum speed, maximum speed
- **Climb/descent rates:** average and peak values
- **Route efficiency:** actual distance vs great circle distance
- **Cruise altitude statistics:** mean, median, percentiles
- **Flight phase segmentation:** ground, climb, cruise, descent durations

#### `segment_flight(positions: List[FlightPosition]) -> List[FlightSegment]`

Segments flight by phase based on:
- Vertical speed thresholds (±300 fpm for phase transitions)
- Altitude changes
- Ground speed patterns

#### `classify_phase(position: FlightPosition, prev_position: FlightPosition) -> FlightPhase`

Classifies individual positions into flight phases:
- `GROUND` - Aircraft on ground (on_ground=True or altitude < 100 ft AGL)
- `CLIMB` - Positive vertical speed > 300 fpm
- `CRUISE` - Stable altitude (vertical speed between -300 and +300 fpm)
- `DESCENT` - Negative vertical speed < -300 fpm

#### `calculate_actual_distance(positions: List[FlightPosition]) -> float`

Computes total distance traveled via haversine formula between consecutive positions.

#### `aggregate_statistics(metrics: List[FlightMetrics]) -> AggregateStats`

Aggregates metrics across multiple flights:
- Mean/std for speeds, climb rates, descent rates
- Phase timing distributions
- Route efficiency statistics

### Output Data Model: `FlightMetrics`

```python
@dataclass
class FlightMetrics:
    flight_id: str
    n_number: str
    aircraft_type: str

    # Duration metrics
    total_duration_minutes: float
    ground_time_minutes: float
    climb_time_minutes: float
    cruise_time_minutes: float
    descent_time_minutes: float

    # Speed metrics
    cruise_speed_mean_kts: float
    cruise_speed_std_kts: float
    max_ground_speed_kts: float
    min_ground_speed_kts: float

    # Altitude metrics
    cruise_altitude_mean_ft: float
    cruise_altitude_std_ft: float
    max_altitude_ft: int
    min_altitude_ft: int

    # Vertical speed metrics
    climb_rate_mean_fpm: float
    climb_rate_max_fpm: float
    descent_rate_mean_fpm: float
    descent_rate_max_fpm: float

    # Route metrics
    total_distance_nm: float
    great_circle_distance_nm: float
    route_efficiency: float  # actual / great_circle

    # Position counts
    total_positions: int
    climb_positions: int
    cruise_positions: int
    descent_positions: int
```

---

## 5. Analysis Script Integration

**Script:** `scripts/fr24_analyze_flights.py`

### Workflow

1. **Load flight logs** from database via `db.fr24.get_all_flight_logs()`
2. **For each flight**, fetch GPS positions via `db.fr24.get_flight_positions()`
3. **Analyze** with `analyze_flight()` function, producing `FlightMetrics`
4. **Aggregate** by aircraft type (helicopter vs fixed-wing) using `aggregate_statistics()`
5. **Export** metrics to CSV
6. **Print simulation config recommendations** in YAML-ready format

### Usage

```bash
# Analyze all flights and output by aircraft type
poetry run python scripts/fr24_analyze_flights.py --by-type --csv output/flight_metrics.csv

# Analyze specific operator
poetry run python scripts/fr24_analyze_flights.py --operator "Air Evac Lifeteam" --csv output/air_evac_metrics.csv

# Generate config recommendations only
poetry run python scripts/fr24_analyze_flights.py --config-only
```

### Sample Output

```yaml
# Recommended simulation parameters based on FR24 analysis
# Generated from 3,600 flights (674,384 positions)

air_operations:
  # Helicopter parameters (2,658 flights analyzed)
  helicopter_cruise_altitude_agl: 2225.0
  helicopter_turnaround_mean: 37.1

  helicopter_performance:
    cruise_speed_kts: 115
    climb_rate_fpm: 600
    descent_rate_fpm: 539
    route_efficiency_factor: 1.15

  # Fixed-wing parameters (945 flights analyzed)
  fixed_wing_cruise_altitude_agl: 10025.0
  fixed_wing_turnaround_mean: 86.8

  fixed_wing_performance:
    cruise_speed_kts: 193
    climb_rate_fpm: 1995
    descent_rate_fpm: 968
    route_efficiency_factor: 1.08
```

---

## 6. Database Repository Methods

**Class:** `FR24Repository` in `src/airmedsim/data/repositories/fr24_repository.py`

### Query Methods Used by Analytics

| Method | Description |
|--------|-------------|
| `get_all_flight_logs()` | Retrieves all flight records with position counts, joined to fleet data |
| `get_flight_positions(flight_log_id)` | Fetches ordered positions for a specific flight |
| `get_flights_by_date_range(start, end)` | Filters flights by time period |
| `get_flights_by_operator(operator)` | Filters flights by operating company |

### Query Methods Used by Simulation Config

| Method | Description |
|--------|-------------|
| `get_fleet()` | Gets all aircraft with performance specs |
| `get_flights_by_aircraft(n_number)` | Historical flights for a specific aircraft |
| `get_aircraft_statistics()` | Aggregated stats per aircraft |

### Data Sync Methods

| Method | Description |
|--------|-------------|
| `upsert_flight_discovery(discovery)` | Insert or update discovered flight |
| `save_flight_log(log)` | Save complete flight record |
| `save_flight_positions(positions)` | Bulk insert GPS positions |
| `mark_track_downloaded(fr24_id)` | Update discovery status |
| `get_pending_track_downloads()` | Get discoveries needing track fetch |

---

## 7. Simulation Engine Integration Points

**File:** `src/airmedsim/simulation/multi_hospital_engine.py`

### Configuration Loading

The simulation engine loads FR24-calibrated parameters via the config system:

```python
# src/airmedsim/utils/config.py

@dataclass
class AirOperationsConfig:
    # Helicopter timing
    helicopter_startup_mean: float = 2.5
    helicopter_startup_std: float = 0.5
    helicopter_takeoff_mean: float = 2.0
    helicopter_takeoff_std: float = 0.5
    helicopter_landing_mean: float = 2.0
    helicopter_landing_std: float = 0.5
    helicopter_shutdown_mean: float = 2.0
    helicopter_shutdown_std: float = 0.5
    helicopter_cruise_altitude_agl: float = 2225.0
    helicopter_turnaround_mean: float = 37.1
    helicopter_turnaround_std: float = 15.0

    # Fixed-wing timing
    fixed_wing_startup_mean: float = 7.0
    fixed_wing_startup_std: float = 2.0
    # ... (additional parameters)

    # Performance parameters
    helicopter_performance: PerformanceConfig
    fixed_wing_performance: PerformanceConfig

@dataclass
class PerformanceConfig:
    cruise_speed_kts: float
    climb_rate_fpm: float
    descent_rate_fpm: float
    route_efficiency_factor: float = 1.0
```

### Usage in Engine

```python
# src/airmedsim/simulation/multi_hospital_engine.py

class MultiHospitalSimulation:
    def __init__(self, config: SimulationConfig):
        self.air_ops = config.air_operations

    def calculate_flight_time(self, distance_nm: float, aircraft_type: str) -> float:
        """Calculate realistic flight time using FR24-calibrated parameters."""
        if aircraft_type == "helicopter":
            perf = self.air_ops.helicopter_performance
            cruise_alt = self.air_ops.helicopter_cruise_altitude_agl
        else:
            perf = self.air_ops.fixed_wing_performance
            cruise_alt = self.air_ops.fixed_wing_cruise_altitude_agl

        # Calculate climb time
        climb_time = cruise_alt / perf.climb_rate_fpm

        # Calculate cruise time (accounting for route efficiency)
        actual_distance = distance_nm * perf.route_efficiency_factor
        cruise_time = (actual_distance / perf.cruise_speed_kts) * 60

        # Calculate descent time
        descent_time = cruise_alt / perf.descent_rate_fpm

        return climb_time + cruise_time + descent_time

    def get_turnaround_time(self, aircraft_type: str) -> float:
        """Get realistic turnaround time from FR24-calibrated distribution."""
        if aircraft_type == "helicopter":
            mean = self.air_ops.helicopter_turnaround_mean
            std = self.air_ops.helicopter_turnaround_std
        else:
            mean = self.air_ops.fixed_wing_turnaround_mean
            std = self.air_ops.fixed_wing_turnaround_std

        return max(10.0, np.random.normal(mean, std))
```

---

## 8. Web API Exposure

**File:** `web/backend/routers/fr24.py`

### REST Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/fr24/fleet` | GET | Returns all aircraft with operational specs |
| `/api/fr24/fleet/{n_number}` | GET | Returns single aircraft details |
| `/api/fr24/aircraft/{n_number}/flights` | GET | Returns 30-day flight history for aircraft |
| `/api/fr24/flights/{fr24_id}` | GET | Returns single flight details |
| `/api/fr24/flights/{fr24_id}/track` | GET | Returns complete GPS track with positions |
| `/api/fr24/status` | GET | Sync statistics (flights discovered, downloaded, pending) |
| `/api/fr24/operators` | GET | List of operators with flight counts |
| `/api/fr24/stats` | GET | Aggregate statistics across all flights |

### Example Response: Flight Track

```json
{
  "fr24_id": "abc123",
  "n_number": "N441LF",
  "callsign": "LIFEFLT1",
  "departure_time": "2025-12-14T10:30:00Z",
  "arrival_time": "2025-12-14T11:15:00Z",
  "flight_duration_minutes": 45.0,
  "max_altitude_ft": 3500,
  "avg_altitude_ft": 2200.5,
  "total_distance_nm": 85.3,
  "positions": [
    {
      "timestamp": "2025-12-14T10:30:00Z",
      "latitude": 40.7128,
      "longitude": -74.0060,
      "altitude_ft": 0,
      "ground_speed_kts": 0,
      "heading": 90,
      "on_ground": true
    },
    {
      "timestamp": "2025-12-14T10:32:00Z",
      "latitude": 40.7150,
      "longitude": -74.0020,
      "altitude_ft": 500,
      "ground_speed_kts": 85,
      "heading": 45,
      "on_ground": false
    }
    // ... additional positions
  ]
}
```

### Use Cases

These endpoints enable:
- **Dashboard visualization** of real FR24 data alongside simulation
- **Validation** of simulated flights against actual patterns
- **Historical analysis** of air ambulance operations
- **Comparison tools** for simulation accuracy assessment

---

## 9. Calibration Report Summary

**File:** `docs/simulation_calibration_report.md`

### Data Source

- **Total Flights:** 25,791
- **Total Aircraft:** 108
- **Total Operators:** 14
- **Date Range:** June - December 2025

### Key Findings

| Metric | Mean | Median | P10 | P90 |
|--------|------|--------|-----|-----|
| Flight Duration (min) | 36.4 | 17.4 | 5.2 | 89.3 |
| Ground Speed (kts) | 105.4 | 110.0 | 45.0 | 155.0 |
| Altitude (ft AGL) | 2,427 | 1,925 | 500 | 5,200 |
| Distance (nm) | 62.8 | 28.5 | 8.2 | 165.0 |

### Operational Patterns

| Time Period (UTC) | Flight % | Description |
|-------------------|----------|-------------|
| 00:00-06:00 | 12.3% | Night operations |
| 06:00-12:00 | 22.8% | Morning shift |
| 12:00-18:00 | 30.6% | Afternoon peak |
| 18:00-24:00 | 34.3% | Evening peak |

### Aircraft Utilization

| Metric | Value |
|--------|-------|
| Flights per day per aircraft | 4.73 |
| Average flight hours per aircraft | 2.87 hrs |
| Fleet utilization rate | 68.2% |

### Recommendations Applied

1. **Flight Duration:** Use lognormal distribution (mean 35 min, median 28 min)
2. **Altitude:** Cruise at 1,500-2,500 ft (helicopter), 8,000-12,000 ft (fixed-wing)
3. **Climb Rate:** ~600 fpm (helicopter), ~2,000 fpm (fixed-wing)
4. **Operational Hours:** Weight peak hours 14:00-22:00 UTC higher in demand model

---

## 10. Validation & Testing

### Test Files

| Test File | Coverage |
|-----------|----------|
| `tests/unit/test_fr24_repository.py` | Database operations |
| `tests/unit/test_fr24_api_client.py` | API client functionality |
| `tests/unit/test_fr24_rate_limiter.py` | Rate limiting behavior |
| `tests/unit/test_fr24_credit_manager.py` | Credit tracking |
| `tests/unit/test_flight_analytics.py` | Analytics functions |
| `tests/integration/test_fr24_sync.py` | End-to-end sync process |

### Validation Approach

1. **Parameter Validation:** Compare simulated flight profiles against FR24 actuals
2. **Distribution Testing:** Verify simulated distributions match empirical data
3. **Regression Testing:** Ensure config changes don't break existing behavior

### Example Test

```python
def test_flight_time_calculation_matches_fr24():
    """Verify calculated flight times align with FR24 observations."""
    config = load_config("simulation_config.yaml")
    engine = MultiHospitalSimulation(config)

    # Get actual FR24 flights
    actual_flights = db.fr24.get_flights_by_date_range(
        start="2025-12-01",
        end="2025-12-07"
    )

    errors = []
    for flight in actual_flights:
        # Calculate expected time using engine
        expected_time = engine.calculate_flight_time(
            distance_nm=flight.total_distance_nm,
            aircraft_type=flight.aircraft_type
        )

        # Compare with actual
        actual_time = flight.flight_duration_minutes
        error_pct = abs(expected_time - actual_time) / actual_time * 100
        errors.append(error_pct)

    # Mean error should be < 20%
    assert np.mean(errors) < 20.0
```

---

## 11. Configuration to Simulation Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FR24 Data Pipeline                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  FlightRadar24 API                                                          │
│  - /flight-summary/light (130 credits) → Discover flights                   │
│  - /flight-tracks (40 credits) → Download GPS positions                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  FR24 API Client (api_client.py)                                            │
│  - Rate limiting (25 req/min)                                               │
│  - Credit tracking (666,000/month)                                          │
│  - Retry logic with exponential backoff                                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Sync Service (sync_service.py)                                             │
│  Phase 1: Discovery - Query API for new flights                             │
│  Phase 2: Download - Fetch GPS tracks for discovered flights                │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  FR24 Repository (fr24_repository.py)                                       │
│  - Upsert flight discoveries                                                │
│  - Save flight logs with statistics                                         │
│  - Bulk insert GPS positions                                                │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  PostgreSQL Database                                                        │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────────┐  │
│  │ air_ambulance_  │  │ fr24_flight_    │  │ fr24_flight_positions      │  │
│  │ fleet           │  │ logs            │  │ (3.9M+ records)            │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Flight Analytics (flight_analytics.py)                                     │
│  - Segment flights by phase (ground, climb, cruise, descent)                │
│  - Calculate speed profiles, climb/descent rates                            │
│  - Compute route efficiency metrics                                         │
│  - Aggregate statistics across fleet                                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Analysis Script (fr24_analyze_flights.py)                                  │
│  - Process all flights through analytics                                    │
│  - Generate YAML config recommendations                                     │
│  - Export metrics to CSV                                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  simulation_config.yaml                                                     │
│  - Helicopter parameters (calibrated from 2,658 flights)                    │
│  - Fixed-wing parameters (calibrated from 945 flights)                      │
│  - Performance configs (speeds, climb rates, altitudes)                     │
│  - Calibration metadata (source, date, flight counts)                       │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Config System (config.py)                                                  │
│  - AirOperationsConfig dataclass                                            │
│  - PerformanceConfig dataclass                                              │
│  - YAML parsing and validation                                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  MultiHospitalSimulation (multi_hospital_engine.py)                         │
│  - Initialize with FR24-calibrated config                                   │
│  - Calculate realistic flight times                                         │
│  - Model turnaround times                                                   │
│  - Generate simulation events                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  Simulation Output                                                          │
│  - Transfer events with realistic timing                                    │
│  - KPIs calibrated to real-world operations                                 │
│  - Validated against FR24 historical data                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 12. Key Observations

### 1. Direct Parameter Coupling

Every simulation air operation parameter comes directly from FR24 data analysis. The YAML config file includes comments documenting the source metrics (e.g., "median from FR24 data, p10=900, p90=6025").

### 2. Position-Level Granularity

Analytics work at individual GPS position level (3.9M+ records), enabling precise:
- Flight phase classification
- Speed profile extraction
- Climb/descent rate calculation
- Route efficiency measurement

### 3. Multi-Operator Support

Calibration accounts for 14+ operators, enabling operator-specific tuning if needed. Current implementation uses aggregate statistics, but per-operator configs are possible.

### 4. Aircraft Type Segmentation

Separate calibration chains for:
- **Helicopters:** 2,658 flights, 383,509 positions
- **Fixed-wing:** 945 flights, 281,862 positions

### 5. Continuous Feedback Loop

The `fr24_analyze_flights.py` script enables regenerating config parameters as more FR24 data accumulates. Recommended workflow:
1. Run FR24 sync to collect new flight data
2. Run analysis script to generate updated recommendations
3. Review changes and update `simulation_config.yaml`
4. Validate simulation output against recent FR24 data

### 6. Real-Time Validation Capability

REST API endpoints enable comparing simulated flights against actual FR24 data in real-time, supporting:
- A/B testing of simulation parameters
- Anomaly detection in simulation output
- Continuous calibration refinement

---

## 13. File Manifest

| File | Lines | Purpose |
|------|-------|---------|
| `src/airmedsim/data/fr24/api_client.py` | ~300 | FR24 HTTP client with rate limiting |
| `src/airmedsim/data/fr24/sync_service.py` | ~423 | Two-phase sync orchestrator |
| `src/airmedsim/data/fr24/flight_analytics.py` | ~522 | Flight analysis & metrics extraction |
| `src/airmedsim/data/fr24/rate_limiter.py` | ~150 | Redis-based rate limiting |
| `src/airmedsim/data/fr24/credit_manager.py` | ~200 | Credit usage tracking |
| `src/airmedsim/data/fr24/data_models.py` | ~250 | Pydantic models for FR24 data |
| `src/airmedsim/data/repositories/fr24_repository.py` | ~955 | Database operations |
| `src/airmedsim/data/database.py` | ~150 | Database facade |
| `src/airmedsim/utils/config.py` | ~200 | Configuration dataclasses |
| `src/airmedsim/simulation/multi_hospital_engine.py` | ~1000 | Simulation engine |
| `config/simulation_config.yaml` | ~150 | Calibrated parameters |
| `scripts/fr24_analyze_flights.py` | ~470 | Analysis script |
| `scripts/fr24_backfill.py` | ~300 | Historical data backfill |
| `web/backend/routers/fr24.py` | ~259 | REST API endpoints |
| `docs/simulation_calibration_report.md` | ~300 | Calibration analysis |
| `tests/unit/test_fr24_*.py` | ~500 | Unit tests |
| `tests/integration/test_fr24_sync.py` | ~200 | Integration tests |

---

## Appendix: Quick Reference Commands

### Sync FR24 Data

```bash
# Run discovery and track download
docker exec airmedsim-backend python -m airmedsim.data.fr24.sync_service

# Backfill specific aircraft
docker exec airmedsim-backend python /scripts/fr24_backfill.py \
  --aircraft N441LF N246NE --months 2
```

### Analyze Flights

```bash
# Generate full analysis with CSV export
poetry run python scripts/fr24_analyze_flights.py --by-type --csv output/metrics.csv

# Generate config recommendations only
poetry run python scripts/fr24_analyze_flights.py --config-only
```

### Check Credit Usage

```bash
docker exec airmedsim-backend python -c "
from airmedsim.data.fr24.api_client import FR24APIClient
import asyncio
async def check():
    client = FR24APIClient()
    stats = await client.get_usage_statistics()
    print(f'Credits used: {stats[\"credits_used\"]:,}')
    print(f'Credits remaining: {stats[\"credits_remaining\"]:,}')
    await client.close()
asyncio.run(check())
"
```

### Validate Simulation

```bash
# Run simulation with FR24-calibrated config
poetry run python -m airmedsim.simulation.runner \
  --config config/simulation_config.yaml \
  --validate-against-fr24
```
