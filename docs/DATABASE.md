# AirMedSim Database Guide

## Overview

AirMedSim uses PostgreSQL with async SQLAlchemy (asyncpg driver) for persistent storage of hospital data, simulation results, and transfer events. The database is managed with Alembic migrations for schema versioning.

## Database Architecture

### Core Tables

**hospitals** - Hospital facilities with geolocation
- Primary key: `cms_id` (CMS hospital identifier)
- Contains: location, trauma level, bed capacity, emergency services
- Indexed: location (lat/long), type, city

**simulation_runs** - Simulation execution metadata
- Stores configuration, dispatch strategy, timing parameters
- Links to results and events via foreign keys
- Status tracking: running, completed, failed

**simulation_results** - Aggregated KPI summary per run
- Average/median wait times, transport times
- Transfer completion rates
- Full results stored as JSONB for flexibility

**transfer_events** - Detailed event stream for each transfer
- Event types: requested, dispatched, completed, failed
- Includes timestamps, hospitals, ambulance, priority
- Event data stored as JSONB for extensibility

**distance_matrix** - Precomputed routes between hospitals
- Stores OSRM-calculated distances and durations
- Optional route geometry as GeoJSON
- Composite primary key: (from_hospital_id, to_hospital_id)

**ambulance_providers** - EMS agencies and resources (new)
- Agency types: BLS, ALS, CCT, Air
- Vehicle capacity, speed, operating hours
- Service area geometry (GeoJSON polygon)

**transfer_states** - State machine transition tracking (new)
- Tracks workflow states: requested → dispatched → enroute → scene → transporting → completed
- Duration tracking for each state
- Enables bottleneck analysis

### Materialized Views

Materialized views provide 1000x faster access to aggregated metrics by precomputing results. Refresh after simulation runs complete.

**mv_simulation_kpis** - Run-level KPI summary
- Total transfers, completion rates, failure rates
- Average and median transfer times
- Priority distribution (critical/urgent/stable)
- Indexed by: run_id (unique), dispatch_strategy

**mv_hospital_utilization** - Hospital-level metrics
- Transfer volumes (inbound/outbound)
- Average wait times
- Simulation participation count
- Indexed by: cms_id (unique), state

**mv_hourly_metrics** - Time-of-day patterns
- Transfer counts and times by hour
- 50th and 95th percentile metrics
- Supports temporal analysis

**mv_route_performance** - Route usage analytics
- Compares estimated vs actual durations
- Identifies most-used routes
- Variance tracking for model calibration

## Connection Pooling

Configured via environment variables (see `.env.example`):

```bash
DB_POOL_SIZE=5           # Connections to maintain
DB_MAX_OVERFLOW=10       # Additional connections beyond pool_size
DB_POOL_TIMEOUT=30       # Seconds to wait for connection
DB_POOL_RECYCLE=3600     # Recycle connections after N seconds
DB_POOL_PRE_PING=true    # Test connections before using
```

**Development settings** (docker-compose.yml):
- Pool size: 3, Max overflow: 5
- Lower concurrency, faster iteration

**Production recommendations**:
- Pool size: 10-20 (based on worker count)
- Max overflow: 20-40
- Enable pre_ping for reliability

## Database Migrations

### Running Migrations

**Initial setup** (first time):
```bash
# Start PostgreSQL
docker-compose up -d postgres

# Set database URL
export DATABASE_URL="postgresql://airmedsim:airmedsim_dev@localhost:9004/airmedsim"

# Run migrations to create schema
poetry run alembic upgrade head
```

**Check migration status**:
```bash
poetry run alembic current
poetry run alembic history --verbose
```

**Upgrade to latest**:
```bash
poetry run alembic upgrade head
```

**Downgrade one revision**:
```bash
poetry run alembic downgrade -1
```

**Downgrade to specific revision**:
```bash
poetry run alembic downgrade daa1bdfee09a
```

### Creating New Migrations

```bash
# Auto-generate migration from model changes
poetry run alembic revision --autogenerate -m "description"

# Create blank migration for manual edits
poetry run alembic revision -m "description"
```

### Migration History

| Revision | Description | Date |
|----------|-------------|------|
| `daa1bdfee09a` | Initial schema (hospitals, runs, events, distance_matrix) | 2025-11-21 |
| `a7b8cb6cb841` | Add ambulance_providers, transfer_states, materialized views | 2025-11-21 |

## Seeding Test Data

```bash
# Seed sample hospitals and ambulance providers
poetry run python scripts/seed_database.py
```

Seeds:
- 5 test hospitals across Montana (Missoula, Billings, Great Falls, Helena, Bozeman)
- 5 ambulance providers (BLS, ALS, CCT, Air agencies)

## Refreshing Materialized Views

Materialized views must be refreshed after simulation runs:

```python
from airmedsim.data.database import AirMedSimDatabase

db = AirMedSimDatabase()

# Refresh all views
await db.refresh_materialized_views()

# Refresh specific view
await db.refresh_materialized_views("mv_simulation_kpis")

await db.close()
```

**Refresh strategy**:
- After each simulation run completion
- Use `CONCURRENTLY` to avoid blocking reads (requires unique index)
- Schedule periodic refreshes for long-running systems

## Querying the Database

### Using the Python API

```python
from airmedsim.data.database import AirMedSimDatabase

db = AirMedSimDatabase()

# Get hospitals
hospitals = await db.get_hospitals(state="MT")

# Get KPIs (from materialized view - fast!)
kpis = await db.get_simulation_kpis(run_id=123)

# Get hospital utilization
utilization = await db.get_hospital_utilization(state="MT")

# Get ambulance providers
providers = await db.get_ambulance_providers(agency_type="Air")

await db.close()
```

### Direct SQL Queries

```sql
-- Get recent simulation runs
SELECT id, config_name, dispatch_strategy, started_at, status
FROM simulation_runs
ORDER BY started_at DESC
LIMIT 10;

-- Compare dispatch strategies (using materialized view)
SELECT dispatch_strategy,
       AVG(median_total_time_minutes) as avg_median_time,
       AVG(completed_count::float / total_transfers) as completion_rate
FROM mv_simulation_kpis
WHERE status = 'completed'
GROUP BY dispatch_strategy
ORDER BY avg_median_time ASC;

-- Find busiest routes
SELECT from_hospital_name, to_hospital_name,
       times_used, avg_actual_duration
FROM mv_route_performance
ORDER BY times_used DESC
LIMIT 20;

-- Analyze state transitions for a transfer
SELECT from_state, to_state, duration_seconds
FROM transfer_states
WHERE run_id = 123 AND transfer_id = 'T-001'
ORDER BY timestamp ASC;
```

## Performance Optimization

### Indexes

All frequently-queried columns are indexed:
- Hospital locations (lat/long for spatial queries)
- Foreign keys (run_id, hospital IDs)
- Event types and timestamps
- Materialized view unique keys

### Query Performance

**Slow** (on-the-fly aggregation):
```sql
-- Aggregates millions of rows each query
SELECT AVG(total_time) FROM transfer_events WHERE run_id = 123;
```

**Fast** (materialized view):
```sql
-- Pre-aggregated, indexed lookup
SELECT avg_total_time_minutes FROM mv_simulation_kpis WHERE run_id = 123;
```

**Performance gain**: ~1000x for large datasets

### Table Partitioning (Future)

For multi-year datasets with billions of events:
```sql
-- Partition transfer_events by run_id or timestamp
CREATE TABLE transfer_events_2025 PARTITION OF transfer_events
FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');
```

## Backup and Restore

**Backup**:
```bash
docker exec airmedsim-db pg_dump -U airmedsim airmedsim > backup.sql
```

**Restore**:
```bash
docker exec -i airmedsim-db psql -U airmedsim airmedsim < backup.sql
```

**Automated backups** (production):
- Use pg_dump with cron or scheduled tasks
- Store backups in S3/Azure Blob/GCS
- Test restore procedures regularly

## Troubleshooting

### Connection Issues

```bash
# Check PostgreSQL is running
docker ps | grep postgres

# Check connectivity
psql postgresql://airmedsim:airmedsim_dev@localhost:9004/airmedsim -c "SELECT 1;"

# View connection pool stats
SELECT * FROM pg_stat_activity WHERE datname = 'airmedsim';
```

### Migration Errors

```bash
# Check current revision
poetry run alembic current

# View pending migrations
poetry run alembic heads

# Force revision (careful!)
poetry run alembic stamp head
```

### Materialized View Refresh Locks

If `REFRESH MATERIALIZED VIEW` hangs:
```sql
-- Check for locks
SELECT * FROM pg_locks WHERE relation = 'mv_simulation_kpis'::regclass;

-- Kill blocking query
SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid = <blocking_pid>;
```

## Production Considerations

### PostGIS Extension

For advanced geographic queries:
```sql
CREATE EXTENSION postgis;

-- Convert lat/long to geography
ALTER TABLE hospitals ADD COLUMN geog geography(POINT, 4326);
UPDATE hospitals SET geog = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326);

-- Spatial queries
SELECT * FROM hospitals
WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(-112.0, 46.5), 4326), 50000); -- 50km radius
```

### Connection Limits

PostgreSQL default: 100 connections
```sql
-- Check current connections
SELECT count(*) FROM pg_stat_activity;

-- Adjust max_connections in postgresql.conf
max_connections = 200
```

### Monitoring

- Track slow queries: `pg_stat_statements`
- Monitor table bloat: `pg_stat_user_tables`
- Watch for lock contention: `pg_locks`
- Set up alerts for connection pool exhaustion

## References

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [SQLAlchemy Async Documentation](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [asyncpg Driver](https://magicstack.github.io/asyncpg/)
