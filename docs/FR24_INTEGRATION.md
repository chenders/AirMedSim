# FlightRadar24 API Integration

This document describes the FR24 (FlightRadar24) integration for tracking real air ambulance flight data.

## Overview

The FR24 integration enables AirMedSim to:
- Download historical flight data for medical air ambulances
- Track GPS positions along flight paths
- Build a database of real-world flight patterns for simulation validation
- Coordinate API usage with the `phx-helicopter-tracker` project via shared Redis rate limiting

## Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────────┐
│  FR24 API       │────▶│  API Client  │────▶│  Sync Service   │
│  (External)     │     │  (aiohttp)   │     │  (Orchestrator) │
└─────────────────┘     └──────────────┘     └─────────────────┘
                              │                      │
                              ▼                      ▼
                        ┌──────────────┐     ┌─────────────────┐
                        │ Rate Limiter │     │   Repository    │
                        │   (Redis)    │     │  (PostgreSQL)   │
                        └──────────────┘     └─────────────────┘
                              │
                              ▼
                        ┌──────────────┐
                        │Credit Manager│
                        │   (Redis)    │
                        └──────────────┘
```

## Prerequisites

### 1. FR24 API Key

Get an API key from [FlightRadar24 Premium API](https://www.flightradar24.com/premium/api):
- **Essential Plan**: 666,000 credits/month (~$99/month)
- **Flight Summary**: 10 credits per request
- **Flight Tracks**: 20 credits per request

### 2. Redis

Redis is required for rate limiting coordination:
```bash
# Start Redis via Docker Compose
docker compose up -d redis
```

### 3. PostgreSQL

The FR24 tables are created via Alembic migration:
```bash
docker compose exec backend alembic upgrade head
```

## Configuration

Add to your `.env` file:

```bash
# FR24 API Configuration
FR24_API_KEY_PRODUCTION=your_api_key_here
FR24_API_ENVIRONMENT=production  # or "sandbox" for testing
FR24_MONTHLY_CREDIT_LIMIT=666000

# Redis (for rate limiting)
REDIS_URL=redis://localhost:6380
```

## Database Schema

### Tables

| Table | Description |
|-------|-------------|
| `air_ambulance_fleet` | Aircraft metadata (N-number, operator, base location) |
| `fr24_flight_discoveries` | Flights found via API, pending track download |
| `fr24_flight_logs` | Complete flight records with statistics |
| `fr24_flight_positions` | GPS track points (lat, lng, altitude, speed) |

### Entity Relationships

```
air_ambulance_fleet (1) ─────┬───── (N) fr24_flight_discoveries
                             │
                             └───── (N) fr24_flight_logs
                                          │
                                          └───── (N) fr24_flight_positions
```

## Usage

### Step 1: Load Fleet Data

Load the air ambulance fleet from CSV:

```bash
poetry run python scripts/fr24_load_fleet.py

# Or specify a custom CSV:
poetry run python scripts/fr24_load_fleet.py --csv path/to/fleet.csv
```

The CSV should have columns:
- `n_number` (required): FAA registration (e.g., "N135AM")
- `operator`: Operating company name
- `aircraft_type`: "Helicopter" or "Fixed-Wing"
- `make`, `model`: Aircraft manufacturer and model
- `base_location`, `city`, `state`: Base location info
- `callsign`: Radio callsign

### Step 2: Run Historical Backfill

Download historical flight data (up to 6 months):

```bash
# Full backfill for all aircraft
poetry run python scripts/fr24_backfill.py

# Specific operator only
poetry run python scripts/fr24_backfill.py --operator "Air Methods"

# Specific aircraft
poetry run python scripts/fr24_backfill.py --aircraft N135AM N456EV

# Only download tracks for already-discovered flights
poetry run python scripts/fr24_backfill.py --tracks-only
```

### Step 3: Set Up Daily Sync

For ongoing data collection, run daily sync via cron:

```bash
# Add to crontab (runs at 6 AM daily)
0 6 * * * cd /path/to/AirMedSim && poetry run python scripts/fr24_daily_sync.py
```

Or run manually:
```bash
poetry run python scripts/fr24_daily_sync.py
```

## API Endpoints

The web backend exposes FR24 data via REST API:

| Endpoint | Description |
|----------|-------------|
| `GET /api/fr24/fleet` | List fleet with optional filtering |
| `GET /api/fr24/fleet/{n_number}` | Aircraft details with recent flights |
| `GET /api/fr24/aircraft/{n_number}/flights` | Flight history (1-365 days) |
| `GET /api/fr24/flights/{fr24_id}/track` | Complete GPS track |
| `GET /api/fr24/status` | Sync statistics |
| `GET /api/fr24/operators` | Operators with aircraft counts |

### Example Requests

```bash
# List all aircraft
curl http://localhost:9002/api/fr24/fleet

# Filter by operator
curl "http://localhost:9002/api/fr24/fleet?operator=Air%20Methods"

# Get flight track
curl http://localhost:9002/api/fr24/flights/abc123/track

# Check sync status
curl http://localhost:9002/api/fr24/status
```

## Rate Limiting

The FR24 API has strict rate limits enforced by the integration:

| Limit | Value | Enforcement |
|-------|-------|-------------|
| Per minute | 30 requests | Wait for reset |
| Per hour | 1,000 requests | Fail immediately |
| Per day | 10,000 requests | Fail immediately |
| Monthly credits | 666,000 | Fail immediately |

### Shared Rate Limiting

Rate limits are coordinated via Redis with the `phx-helicopter-tracker` project:
- Key prefix: `fr24_shared_rate_limit:*`
- Both projects share the same monthly credit pool
- Minimum 3-second delay between requests (safe under 30/min)

### Credit Costs

| Endpoint | Credits |
|----------|---------|
| Flight Summary (Light) | 10 |
| Flight Tracks | 20 |
| Live Positions (Light) | 5 |
| Live Positions (Full) | 10 |
| Historic Positions (Light) | 50 |
| Historic Positions (Full) | 100 |

## Error Handling

The integration handles common errors gracefully:

| Error | Behavior |
|-------|----------|
| 429 Rate Limited | Increases delay, retries after backoff |
| Credits Exhausted | Stops sync, logs warning |
| Network Error | Retries 3 times with exponential backoff |
| Invalid Response | Logs error, continues with next aircraft |

## Monitoring

### Credit Usage Alerts

The credit manager logs alerts at thresholds:
- **70%**: INFO - Monitor usage closely
- **85%**: WARNING - Reduce request frequency
- **95%**: CRITICAL - Near limit, operations may be paused

### Check Usage

```python
from airmedsim.data.fr24 import FR24Config
from airmedsim.data.fr24.credit_manager import CreditManager

async def check_usage():
    manager = CreditManager(FR24Config())
    stats = await manager.get_usage_stats()
    print(f"Used: {stats.monthly_used}/{stats.monthly_limit}")
    print(f"Remaining: {stats.monthly_remaining}")
    print(f"Percentage: {stats.monthly_percentage:.1f}%")
```

## Development

### Running Tests

```bash
# Run all FR24 tests
poetry run pytest tests/unit/test_fr24*.py -v

# Run specific test file
poetry run pytest tests/unit/test_fr24_api_client.py -v
```

### Using Sandbox Mode

For development without using production credits:

```bash
FR24_API_ENVIRONMENT=sandbox
FR24_API_KEY_SANDBOX=your_sandbox_key
```

Note: Sandbox mode returns mock data and is useful for testing integration logic.

## Troubleshooting

### "Redis connection refused"

Ensure Redis is running:
```bash
docker compose up -d redis
docker compose logs redis
```

### "Credits exhausted"

Check current usage:
```bash
redis-cli -p 6380 GET "fr24_shared_credits:$(date +%Y-%m)"
```

Reset for testing (not recommended in production):
```bash
redis-cli -p 6380 DEL "fr24_shared_credits:$(date +%Y-%m)"
```

### "Rate limited"

The integration automatically backs off on 429 errors. If persistent:
1. Check if other services are also hitting the API
2. Verify rate limit counters in Redis
3. Wait for the minute/hour window to reset

### Migration Errors

If the migration fails:
```bash
# Check current migration state
docker compose exec backend alembic current

# Show migration history
docker compose exec backend alembic history

# Downgrade if needed
docker compose exec backend alembic downgrade -1
```

## Data Model Reference

### AirAmbulanceFleet

| Field | Type | Description |
|-------|------|-------------|
| n_number | str | FAA registration (unique) |
| aircraft_type | str | Helicopter/Fixed-Wing |
| operator | str | Operating company |
| base_location | str | Base address |
| city, state | str | Base city and state |
| callsign | str | Radio callsign |
| is_active | bool | Currently in fleet |

### FlightLog

| Field | Type | Description |
|-------|------|-------------|
| fr24_id | str | FR24 flight identifier |
| n_number | str | Aircraft registration |
| departure_time | datetime | Takeoff time |
| arrival_time | datetime | Landing time |
| departure_airport | str | Origin ICAO code |
| arrival_airport | str | Destination ICAO code |
| max_altitude_ft | int | Maximum altitude |
| total_distance_nm | float | Total distance flown |
| route_geometry | GeoJSON | Flight path LineString |

### FlightPosition

| Field | Type | Description |
|-------|------|-------------|
| timestamp | datetime | Position time |
| latitude | float | Latitude in degrees |
| longitude | float | Longitude in degrees |
| altitude_ft | int | Altitude in feet |
| ground_speed_kts | float | Ground speed in knots |
| heading | int | Heading in degrees |
| on_ground | bool | Aircraft on ground |
