"""
Database operations for AirMedSim using async SQLAlchemy with asyncpg.

Handles storage and retrieval of hospital data, simulation results, and transfer events.
"""

import os
import logging
from typing import List, Optional, Dict, Any
import pandas as pd
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

logger = logging.getLogger(__name__)


class AirMedSimDatabase:
    """Async database interface for AirMedSim."""

    def __init__(self, database_url: Optional[str] = None):
        """
        Initialize async database connection with connection pooling.

        Args:
            database_url: PostgreSQL connection string (defaults to DATABASE_URL env var)
                         Will be converted from postgresql:// to postgresql+asyncpg://

        Connection Pool Configuration (via environment variables):
            DB_POOL_SIZE: Number of connections to maintain (default: 5)
            DB_MAX_OVERFLOW: Max additional connections beyond pool_size (default: 10)
            DB_POOL_TIMEOUT: Seconds to wait for connection (default: 30)
            DB_POOL_RECYCLE: Recycle connections after N seconds (default: 3600)
            DB_POOL_PRE_PING: Test connection before using (default: True)
        """
        if database_url is None:
            database_url = os.environ.get("DATABASE_URL")
            if not database_url:
                raise ValueError("DATABASE_URL environment variable not set")

        # Convert to async driver
        if database_url.startswith("postgresql://"):
            database_url = database_url.replace(
                "postgresql://", "postgresql+asyncpg://", 1
            )

        # Connection pool configuration
        pool_size = int(os.environ.get("DB_POOL_SIZE", "5"))
        max_overflow = int(os.environ.get("DB_MAX_OVERFLOW", "10"))
        pool_timeout = int(os.environ.get("DB_POOL_TIMEOUT", "30"))
        pool_recycle = int(os.environ.get("DB_POOL_RECYCLE", "3600"))
        pool_pre_ping = os.environ.get("DB_POOL_PRE_PING", "true").lower() == "true"

        # Create engine with connection pooling (QueuePool is default)
        self.engine = create_async_engine(
            database_url,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
            pool_recycle=pool_recycle,
            pool_pre_ping=pool_pre_ping,
            echo_pool=os.environ.get("ENVIRONMENT")
            == "development",  # Log pool events in dev
        )

        logger.info(
            f"Database connection pool initialized: pool_size={pool_size}, "
            f"max_overflow={max_overflow}, timeout={pool_timeout}s, recycle={pool_recycle}s"
        )

        self.async_session = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def upsert_hospitals(self, hospitals_df: pd.DataFrame) -> int:
        """
        Insert or update hospital records in database.

        Args:
            hospitals_df: DataFrame with hospital data

        Returns:
            Number of hospitals upserted
        """
        hospitals = hospitals_df.to_dict("records")

        async with self.engine.begin() as conn:
            for hospital in hospitals:
                # Convert pandas/numpy types to Python types
                hospital_data = {
                    "cms_id": str(hospital["cms_id"]),
                    "name": str(hospital["name"]),
                    "address": str(hospital.get("address", "")),
                    "city": str(hospital.get("city", "")),
                    "state": str(hospital.get("state", "")),
                    "zip_code": str(hospital.get("zip_code", "")),
                    "county": str(hospital.get("county", "")),
                    "phone": str(hospital.get("phone", "")),
                    "type": str(hospital.get("type", "")),
                    "ownership": str(hospital.get("ownership", "")),
                    "has_emergency": bool(hospital.get("has_emergency", True)),
                    "rating": float(hospital["rating"])
                    if pd.notna(hospital.get("rating"))
                    else None,
                    "total_beds": int(hospital["total_beds"]),
                    "trauma_level": str(hospital.get("trauma_level", ""))
                    if pd.notna(hospital.get("trauma_level"))
                    else None,
                    "latitude": float(hospital["latitude"]),
                    "longitude": float(hospital["longitude"]),
                }

                # Upsert query
                query = text(
                    """
                    INSERT INTO hospitals (
                        cms_id, name, address, city, state, zip_code, county, phone,
                        type, ownership, has_emergency, rating, total_beds, trauma_level,
                        latitude, longitude, updated_at
                    ) VALUES (
                        :cms_id, :name, :address, :city, :state, :zip_code, :county, :phone,
                        :type, :ownership, :has_emergency, :rating, :total_beds, :trauma_level,
                        :latitude, :longitude, CURRENT_TIMESTAMP
                    )
                    ON CONFLICT (cms_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        address = EXCLUDED.address,
                        city = EXCLUDED.city,
                        state = EXCLUDED.state,
                        zip_code = EXCLUDED.zip_code,
                        county = EXCLUDED.county,
                        phone = EXCLUDED.phone,
                        type = EXCLUDED.type,
                        ownership = EXCLUDED.ownership,
                        has_emergency = EXCLUDED.has_emergency,
                        rating = EXCLUDED.rating,
                        total_beds = EXCLUDED.total_beds,
                        trauma_level = EXCLUDED.trauma_level,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        updated_at = CURRENT_TIMESTAMP
                """
                )

                await conn.execute(query, hospital_data)

        logger.info(f"Upserted {len(hospitals)} hospitals to database")
        return len(hospitals)

    async def get_hospitals(self, state: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieve hospitals from database.

        Args:
            state: Optional state filter (e.g., "MT")

        Returns:
            List of hospital dictionaries
        """
        query = """
            SELECT cms_id, name, address, city, state, zip_code, county, phone,
                   type, ownership, has_emergency, rating, total_beds, trauma_level,
                   latitude, longitude
            FROM hospitals
        """
        params = {}

        if state:
            query += " WHERE state = :state"
            params["state"] = state

        query += " ORDER BY name"

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        hospitals = []
        for row in rows:
            hospitals.append(
                {
                    "id": row[0],
                    "name": row[1],
                    "address": row[2],
                    "city": row[3],
                    "state": row[4],
                    "zip_code": row[5],
                    "county": row[6],
                    "phone": row[7],
                    "type": row[8],
                    "ownership": row[9],
                    "has_emergency": row[10],
                    "rating": row[11],
                    "total_beds": row[12],
                    "trauma_level": row[13],
                    "latitude": row[14],
                    "longitude": row[15],
                }
            )

        logger.info(f"Retrieved {len(hospitals)} hospitals from database")
        return hospitals

    async def get_hospital_count(self) -> int:
        """Get total number of hospitals in database."""
        async with self.engine.connect() as conn:
            result = await conn.execute(text("SELECT COUNT(*) FROM hospitals"))
            count = result.scalar()
        return int(count) if count is not None else 0

    async def create_simulation_run(
        self, config_name: str, dispatch_strategy: str, config: Dict[str, Any]
    ) -> int:
        """
        Create a new simulation run record.

        Args:
            config_name: Name of configuration
            dispatch_strategy: Dispatch algorithm name
            config: Full configuration dict

        Returns:
            Simulation run ID
        """
        import json

        async with self.engine.begin() as conn:
            query = text(
                """
                INSERT INTO simulation_runs (
                    config_name, dispatch_strategy, duration_hours, warm_up_hours,
                    replications, random_seed, config_json, status
                ) VALUES (
                    :config_name, :dispatch_strategy, :duration_hours, :warm_up_hours,
                    :replications, :random_seed, CAST(:config_json AS jsonb), 'running'
                )
                RETURNING id
            """
            )

            result = await conn.execute(
                query,
                {
                    "config_name": config_name,
                    "dispatch_strategy": dispatch_strategy,
                    "duration_hours": config.get("simulation", {}).get(
                        "duration_hours", 168
                    ),
                    "warm_up_hours": config.get("simulation", {}).get(
                        "warm_up_hours", 24
                    ),
                    "replications": config.get("simulation", {}).get("replications", 1),
                    "random_seed": config.get("simulation", {}).get("random_seed"),
                    "config_json": json.dumps(config),
                },
            )
            row = result.fetchone()
            if row is None:
                raise RuntimeError("Failed to create simulation run")
            run_id = int(row[0])
            logger.info(f"Created simulation run {run_id}")
            return run_id

    async def complete_simulation_run(
        self, run_id: int, results: Dict[str, Any], status: str = "completed"
    ) -> None:
        """
        Mark simulation run as completed and store results.

        Args:
            run_id: Simulation run ID
            results: Results dictionary
            status: 'completed' or 'failed'
        """
        import json

        async with self.engine.begin() as conn:
            # Update run status
            await conn.execute(
                text(
                    """
                    UPDATE simulation_runs
                    SET status = :status, completed_at = CURRENT_TIMESTAMP
                    WHERE id = :run_id
                """
                ),
                {"run_id": run_id, "status": status},
            )

            # Insert results summary
            summary = results.get("summary", {})
            await conn.execute(
                text(
                    """
                    INSERT INTO simulation_results (
                        run_id, total_requests, completed_transfers,
                        avg_wait_time_minutes, avg_transport_time_minutes,
                        median_wait_time_minutes, median_transport_time_minutes,
                        results_json
                    ) VALUES (
                        :run_id, :total_requests, :completed_transfers,
                        :avg_wait_time, :avg_transport_time,
                        :median_wait_time, :median_transport_time,
                        CAST(:results_json AS jsonb)
                    )
                """
                ),
                {
                    "run_id": run_id,
                    "total_requests": summary.get("total_requests", 0),
                    "completed_transfers": summary.get("completed", 0),
                    "avg_wait_time": summary.get("avg_wait_time"),
                    "avg_transport_time": summary.get("avg_transport_time"),
                    "median_wait_time": summary.get("median_wait_time"),
                    "median_transport_time": summary.get("median_transport_time"),
                    "results_json": json.dumps(results),
                },
            )

            logger.info(f"Completed simulation run {run_id} with status {status}")

    async def get_simulation_results(
        self, run_id: Optional[int] = None, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Retrieve simulation results.

        Args:
            run_id: Optional specific run ID to retrieve
            limit: Maximum number of results to return

        Returns:
            List of result dictionaries
        """
        params = {}
        if run_id:
            query = """
                SELECT DISTINCT ON (r.id)
                       r.id, r.config_name, r.dispatch_strategy, r.started_at, r.completed_at,
                       r.status, s.total_requests, s.completed_transfers,
                       s.avg_wait_time_minutes, s.avg_transport_time_minutes,
                       s.results_json
                FROM simulation_runs r
                LEFT JOIN simulation_results s ON r.id = s.run_id
                WHERE r.id = :run_id
                ORDER BY r.id
            """
            params["run_id"] = run_id
        else:
            query = """
                SELECT DISTINCT ON (r.id)
                       r.id, r.config_name, r.dispatch_strategy, r.started_at, r.completed_at,
                       r.status, s.total_requests, s.completed_transfers,
                       s.avg_wait_time_minutes, s.avg_transport_time_minutes,
                       s.results_json
                FROM simulation_runs r
                LEFT JOIN simulation_results s ON r.id = s.run_id
                ORDER BY r.id DESC
                LIMIT :limit
            """
            params["limit"] = limit

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        results = []
        for row in rows:
            results.append(
                {
                    "id": row[0],
                    "config_name": row[1],
                    "dispatch_strategy": row[2],
                    "started_at": row[3].isoformat() if row[3] else None,
                    "completed_at": row[4].isoformat() if row[4] else None,
                    "status": row[5],
                    "total_requests": row[6],
                    "completed_transfers": row[7],
                    "avg_wait_time_minutes": row[8],
                    "avg_transport_time_minutes": row[9],
                    "results": row[10] if row[10] else {},
                }
            )

        return results

    async def upsert_distance_matrix(
        self,
        from_id: str,
        to_id: str,
        distance_km: float,
        duration_minutes: float,
        route_geometry: Optional[Dict] = None,
    ) -> None:
        """
        Insert or update a distance matrix entry.

        Args:
            from_id: Origin hospital CMS ID
            to_id: Destination hospital CMS ID
            distance_km: Distance in kilometers
            duration_minutes: Duration in minutes
            route_geometry: Optional route geometry as GeoJSON
        """
        import json

        async with self.engine.begin() as conn:
            # Convert geometry to JSON string for storage
            geometry_json = json.dumps(route_geometry) if route_geometry else None

            query = text(
                """
                INSERT INTO distance_matrix (
                    from_hospital_id, to_hospital_id, distance_km, duration_minutes, route_geometry
                ) VALUES (
                    :from_id, :to_id, :distance_km, :duration_minutes, CAST(:route_geometry AS jsonb)
                )
                ON CONFLICT (from_hospital_id, to_hospital_id) DO UPDATE SET
                    distance_km = EXCLUDED.distance_km,
                    duration_minutes = EXCLUDED.duration_minutes,
                    route_geometry = EXCLUDED.route_geometry,
                    computed_at = CURRENT_TIMESTAMP
            """
            )

            await conn.execute(
                query,
                {
                    "from_id": from_id,
                    "to_id": to_id,
                    "distance_km": distance_km,
                    "duration_minutes": duration_minutes,
                    "route_geometry": geometry_json,
                },
            )

    async def get_distance(self, from_id: str, to_id: str) -> Optional[Dict[str, Any]]:
        """
        Get distance and duration between two hospitals.

        Args:
            from_id: Origin hospital CMS ID
            to_id: Destination hospital CMS ID

        Returns:
            Dictionary with distance_km and duration_minutes, or None if not found
        """
        async with self.engine.connect() as conn:
            result = await conn.execute(
                text(
                    """
                    SELECT distance_km, duration_minutes, route_geometry
                    FROM distance_matrix
                    WHERE from_hospital_id = :from_id AND to_hospital_id = :to_id
                """
                ),
                {"from_id": from_id, "to_id": to_id},
            )
            row = result.fetchone()

        if row:
            return {
                "distance_km": row[0],
                "duration_minutes": row[1],
                "route_geometry": row[2],
            }
        return None

    async def get_all_distances(self) -> Dict[str, Dict[str, Dict[str, float]]]:
        """
        Get entire distance matrix as nested dict.

        Returns:
            Nested dict: {from_id: {to_id: {"distance_km": ..., "duration_minutes": ...}}}
        """
        async with self.engine.connect() as conn:
            result = await conn.execute(
                text(
                    """
                    SELECT from_hospital_id, to_hospital_id, distance_km, duration_minutes
                    FROM distance_matrix
                    ORDER BY from_hospital_id, to_hospital_id
                """
                )
            )
            rows = result.fetchall()

        matrix: Dict[str, Dict[str, Dict[str, float]]] = {}
        for row in rows:
            from_id, to_id, distance_km, duration_minutes = row
            if from_id not in matrix:
                matrix[from_id] = {}
            matrix[from_id][to_id] = {
                "distance_km": distance_km,
                "duration_minutes": duration_minutes,
            }

        logger.info(f"Retrieved distance matrix with {len(rows)} entries")
        return matrix

    async def get_distance_matrix_count(self) -> int:
        """Get total number of precomputed routes."""
        async with self.engine.connect() as conn:
            result = await conn.execute(text("SELECT COUNT(*) FROM distance_matrix"))
            count = result.scalar()
        return int(count) if count is not None else 0

    async def save_transfer_events(
        self, run_id: int, events: List[Dict[str, Any]]
    ) -> int:
        """
        Save transfer events in bulk.

        Args:
            run_id: Simulation run ID
            events: List of event dictionaries

        Returns:
            Number of events saved
        """
        import json

        if not events:
            return 0

        async with self.engine.begin() as conn:
            # Bulk insert events
            for event in events:
                query = text(
                    """
                    INSERT INTO transfer_events (
                        run_id, transfer_id, event_type, timestamp,
                        from_hospital_id, to_hospital_id, ambulance_id,
                        patient_priority, event_data
                    ) VALUES (
                        :run_id, :transfer_id, :event_type, :timestamp,
                        :from_hospital_id, :to_hospital_id, :ambulance_id,
                        :patient_priority, CAST(:event_data AS jsonb)
                    )
                """
                )

                event_data = {
                    "run_id": run_id,
                    "transfer_id": event.get("transfer_id"),
                    "event_type": event.get("event_type"),
                    "timestamp": event.get("timestamp"),
                    "from_hospital_id": event.get("from_hospital_id"),
                    "to_hospital_id": event.get("to_hospital_id"),
                    "ambulance_id": event.get("ambulance_id"),
                    "patient_priority": event.get("priority"),
                    "event_data": json.dumps(event),
                }

                await conn.execute(query, event_data)

        logger.info(f"Saved {len(events)} transfer events for run {run_id}")
        return len(events)

    async def get_transfer_events(
        self, run_id: int, event_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve transfer events for a simulation run.

        Args:
            run_id: Simulation run ID
            event_type: Optional filter by event type

        Returns:
            List of event dictionaries
        """
        query = """
            SELECT transfer_id, event_type, timestamp, from_hospital_id,
                   to_hospital_id, ambulance_id, patient_priority, event_data
            FROM transfer_events
            WHERE run_id = :run_id
        """
        params: Dict[str, Any] = {"run_id": run_id}

        if event_type:
            query += " AND event_type = :event_type"
            params["event_type"] = event_type

        query += " ORDER BY timestamp ASC"

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        events = []
        for row in rows:
            # Start with the event_data JSON which contains all the rich fields
            # like route_geometry, origin_lat, destination_lat, etc.
            event_data = row[7] if row[7] else {}

            # Start with event_data, then overlay indexed fields
            # Indexed database columns take precedence over JSON blob fields
            event = dict(event_data) if isinstance(event_data, dict) else {}
            event.update(
                {
                    "transfer_id": row[0],
                    "event_type": row[1],
                    "timestamp": row[2],
                    "from_hospital_id": row[3],
                    "to_hospital_id": row[4],
                    "ambulance_id": row[5],
                    "patient_priority": row[6],
                }
            )

            events.append(event)

        logger.info(f"Retrieved {len(events)} events for run {run_id}")
        return events

    async def upsert_ambulance_provider(
        self,
        name: str,
        agency_type: str,
        base_hospital_id: str,
        total_vehicles: int = 1,
        **kwargs,
    ) -> int:
        """
        Insert or update an ambulance provider.

        Args:
            name: Provider name
            agency_type: Type (BLS, ALS, CCT, Air)
            base_hospital_id: Base hospital CMS ID
            total_vehicles: Number of vehicles
            **kwargs: Additional optional fields (service_area_geom, avg_speed_kmh, etc.)

        Returns:
            Provider ID
        """
        async with self.engine.begin() as conn:
            query = text(
                """
                INSERT INTO ambulance_providers (
                    name, agency_type, base_hospital_id, total_vehicles,
                    available_vehicles, avg_speed_kmh, max_range_km,
                    operating_hours, contact_phone, contact_email, is_active
                ) VALUES (
                    :name, :agency_type, :base_hospital_id, :total_vehicles,
                    :available_vehicles, :avg_speed_kmh, :max_range_km,
                    :operating_hours, :contact_phone, :contact_email, :is_active
                )
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    agency_type = EXCLUDED.agency_type,
                    base_hospital_id = EXCLUDED.base_hospital_id,
                    total_vehicles = EXCLUDED.total_vehicles,
                    available_vehicles = EXCLUDED.available_vehicles,
                    avg_speed_kmh = EXCLUDED.avg_speed_kmh,
                    max_range_km = EXCLUDED.max_range_km,
                    operating_hours = EXCLUDED.operating_hours,
                    contact_phone = EXCLUDED.contact_phone,
                    contact_email = EXCLUDED.contact_email,
                    is_active = EXCLUDED.is_active,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
            """
            )

            result = await conn.execute(
                query,
                {
                    "name": name,
                    "agency_type": agency_type,
                    "base_hospital_id": base_hospital_id,
                    "total_vehicles": total_vehicles,
                    "available_vehicles": kwargs.get(
                        "available_vehicles", total_vehicles
                    ),
                    "avg_speed_kmh": kwargs.get("avg_speed_kmh", 80.0),
                    "max_range_km": kwargs.get("max_range_km"),
                    "operating_hours": kwargs.get("operating_hours", "24/7"),
                    "contact_phone": kwargs.get("contact_phone"),
                    "contact_email": kwargs.get("contact_email"),
                    "is_active": kwargs.get("is_active", True),
                },
            )
            row = result.fetchone()
            if row is None:
                raise RuntimeError(f"Failed to upsert ambulance provider: {name}")
            provider_id = int(row[0])
            logger.info(f"Upserted ambulance provider {provider_id}: {name}")
            return provider_id

    async def get_ambulance_providers(
        self, agency_type: Optional[str] = None, is_active: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Get ambulance providers.

        Args:
            agency_type: Optional filter by type (BLS, ALS, CCT, Air)
            is_active: Only return active providers

        Returns:
            List of provider dictionaries
        """
        query = """
            SELECT id, name, agency_type, base_hospital_id, total_vehicles,
                   available_vehicles, avg_speed_kmh, max_range_km, operating_hours,
                   contact_phone, contact_email, is_active
            FROM ambulance_providers
            WHERE is_active = :is_active
        """
        params: Dict[str, Any] = {"is_active": is_active}

        if agency_type:
            query += " AND agency_type = :agency_type"
            params["agency_type"] = agency_type

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        providers = []
        for row in rows:
            providers.append(
                {
                    "id": row[0],
                    "name": row[1],
                    "agency_type": row[2],
                    "base_hospital_id": row[3],
                    "total_vehicles": row[4],
                    "available_vehicles": row[5],
                    "avg_speed_kmh": row[6],
                    "max_range_km": row[7],
                    "operating_hours": row[8],
                    "contact_phone": row[9],
                    "contact_email": row[10],
                    "is_active": row[11],
                }
            )

        return providers

    async def save_transfer_state_transition(
        self,
        run_id: int,
        transfer_id: str,
        from_state: str,
        to_state: str,
        duration_seconds: float,
        timestamp: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Record a state transition for a transfer.

        Args:
            run_id: Simulation run ID
            transfer_id: Transfer identifier
            from_state: Starting state
            to_state: Ending state
            duration_seconds: Time spent in from_state
            timestamp: Simulation time of transition
            metadata: Optional additional data
        """
        import json

        async with self.engine.begin() as conn:
            await conn.execute(
                text(
                    """
                    INSERT INTO transfer_states (
                        run_id, transfer_id, from_state, to_state,
                        duration_seconds, timestamp, metadata
                    ) VALUES (
                        :run_id, :transfer_id, :from_state, :to_state,
                        :duration_seconds, :timestamp, CAST(:metadata AS jsonb)
                    )
                """
                ),
                {
                    "run_id": run_id,
                    "transfer_id": transfer_id,
                    "from_state": from_state,
                    "to_state": to_state,
                    "duration_seconds": duration_seconds,
                    "timestamp": timestamp,
                    "metadata": json.dumps(metadata) if metadata else None,
                },
            )

    async def get_transfer_states(
        self, run_id: int, transfer_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get transfer state transitions for a run.

        Args:
            run_id: Simulation run ID
            transfer_id: Optional specific transfer ID

        Returns:
            List of state transition dictionaries
        """
        query = """
            SELECT transfer_id, from_state, to_state, duration_seconds,
                   timestamp, metadata
            FROM transfer_states
            WHERE run_id = :run_id
        """
        params: Dict[str, Any] = {"run_id": run_id}

        if transfer_id:
            query += " AND transfer_id = :transfer_id"
            params["transfer_id"] = transfer_id

        query += " ORDER BY timestamp ASC"

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        states = []
        for row in rows:
            states.append(
                {
                    "transfer_id": row[0],
                    "from_state": row[1],
                    "to_state": row[2],
                    "duration_seconds": row[3],
                    "timestamp": row[4],
                    "metadata": row[5] if row[5] else {},
                }
            )

        return states

    async def refresh_materialized_views(self, view_name: Optional[str] = None) -> None:
        """
        Refresh materialized views for updated KPI data.

        Args:
            view_name: Specific view to refresh, or None to refresh all

        Note: REFRESH MATERIALIZED VIEW locks the view briefly. Use CONCURRENTLY
              in production for non-blocking refreshes (requires unique index).
        """
        views = [
            "mv_simulation_kpis",
            "mv_hospital_utilization",
            "mv_hourly_metrics",
            "mv_route_performance",
        ]

        if view_name:
            views = [view_name]

        async with self.engine.begin() as conn:
            for view in views:
                # Use CONCURRENTLY to avoid locking (requires unique index)
                await conn.execute(
                    text(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view}")
                )
                logger.info(f"Refreshed materialized view: {view}")

    async def get_simulation_kpis(
        self, run_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get KPI summary from materialized view (fast).

        Args:
            run_id: Optional specific run ID

        Returns:
            List of KPI dictionaries
        """
        query = """
            SELECT run_id, config_name, dispatch_strategy, started_at, completed_at,
                   status, total_transfers, avg_total_time_minutes,
                   median_total_time_minutes, completed_count, failed_count,
                   critical_count, urgent_count, stable_count
            FROM mv_simulation_kpis
        """

        params = {}
        if run_id:
            query += " WHERE run_id = :run_id"
            params["run_id"] = run_id

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        kpis = []
        for row in rows:
            kpis.append(
                {
                    "run_id": row[0],
                    "config_name": row[1],
                    "dispatch_strategy": row[2],
                    "started_at": row[3].isoformat() if row[3] else None,
                    "completed_at": row[4].isoformat() if row[4] else None,
                    "status": row[5],
                    "total_transfers": row[6],
                    "avg_total_time_minutes": row[7],
                    "median_total_time_minutes": row[8],
                    "completed_count": row[9],
                    "failed_count": row[10],
                    "critical_count": row[11],
                    "urgent_count": row[12],
                    "stable_count": row[13],
                }
            )

        return kpis

    async def get_hospital_utilization(
        self, state: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get hospital utilization metrics from materialized view.

        Args:
            state: Optional state filter

        Returns:
            List of utilization dictionaries
        """
        query = """
            SELECT cms_id, name, city, state, trauma_level,
                   transfers_from, transfers_to, avg_wait_time_minutes,
                   simulation_runs_involved
            FROM mv_hospital_utilization
        """

        params = {}
        if state:
            query += " WHERE state = :state"
            params["state"] = state

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        utilization = []
        for row in rows:
            utilization.append(
                {
                    "cms_id": row[0],
                    "name": row[1],
                    "city": row[2],
                    "state": row[3],
                    "trauma_level": row[4],
                    "transfers_from": row[5],
                    "transfers_to": row[6],
                    "avg_wait_time_minutes": row[7],
                    "simulation_runs_involved": row[8],
                }
            )

        return utilization

    async def create_simulation_config(
        self,
        name: str,
        config: Dict[str, Any],
        description: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> int:
        """
        Create a new simulation configuration.

        Args:
            name: Unique configuration name
            config: Full configuration dictionary
            description: Optional description
            created_by: Optional creator identifier

        Returns:
            Configuration ID
        """
        import json

        # Extract fields from config
        sim_config = config.get("simulation", {})
        demand_config = config.get("demand", {})

        async with self.engine.begin() as conn:
            query = text(
                """
                INSERT INTO simulation_configs (
                    name, description, duration_hours, warm_up_hours,
                    replications, random_seed, arrival_rate_per_hour,
                    priority_distribution, condition_distribution,
                    hospitals, ambulances, transfer_origins, config_json, created_by
                ) VALUES (
                    :name, :description, :duration_hours, :warm_up_hours,
                    :replications, :random_seed, :arrival_rate_per_hour,
                    CAST(:priority_distribution AS jsonb), CAST(:condition_distribution AS jsonb),
                    CAST(:hospitals AS jsonb), CAST(:ambulances AS jsonb), CAST(:transfer_origins AS jsonb),
                    CAST(:config_json AS jsonb), :created_by
                )
                RETURNING id
            """
            )

            result = await conn.execute(
                query,
                {
                    "name": name,
                    "description": description,
                    "duration_hours": sim_config.get("duration_hours", 168),
                    "warm_up_hours": sim_config.get("warm_up_hours", 24),
                    "replications": sim_config.get("replications", 1),
                    "random_seed": sim_config.get("random_seed"),
                    "arrival_rate_per_hour": demand_config.get(
                        "arrival_rate_per_hour", 0.5
                    ),
                    "priority_distribution": json.dumps(
                        demand_config.get("priority_distribution", {})
                    ),
                    "condition_distribution": json.dumps(
                        demand_config.get("condition_distribution", {})
                    ),
                    "hospitals": json.dumps(config.get("hospitals", [])),
                    "ambulances": json.dumps(config.get("ambulances", [])),
                    "transfer_origins": json.dumps(config.get("transfer_origins")),
                    "config_json": json.dumps(config),
                    "created_by": created_by,
                },
            )
            row = result.fetchone()
            if row is None:
                raise RuntimeError("Failed to create simulation config")
            config_id = int(row[0])
            logger.info(f"Created simulation config {config_id}: {name}")
            return config_id

    async def get_simulation_config(
        self, name: str, is_active: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Get simulation configuration by name.

        Args:
            name: Configuration name
            is_active: Only return active configs

        Returns:
            Configuration dictionary or None if not found
        """
        query = """
            SELECT id, name, description, duration_hours, warm_up_hours,
                   replications, random_seed, arrival_rate_per_hour,
                   priority_distribution, condition_distribution,
                   hospitals, ambulances, transfer_origins, config_json,
                   created_at, updated_at, created_by, is_active
            FROM simulation_configs
            WHERE name = :name
        """
        params = {"name": name}

        if is_active:
            query += " AND is_active = true"

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            row = result.fetchone()

        if row:
            return {
                "id": row[0],
                "name": row[1],
                "description": row[2],
                "duration_hours": row[3],
                "warm_up_hours": row[4],
                "replications": row[5],
                "random_seed": row[6],
                "arrival_rate_per_hour": row[7],
                "priority_distribution": row[8],
                "condition_distribution": row[9],
                "hospitals": row[10],
                "ambulances": row[11],
                "transfer_origins": row[12],
                "config_json": row[13],
                "created_at": row[14].isoformat() if row[14] else None,
                "updated_at": row[15].isoformat() if row[15] else None,
                "created_by": row[16],
                "is_active": row[17],
            }
        return None

    async def list_simulation_configs(
        self, is_active: bool = True
    ) -> List[Dict[str, Any]]:
        """
        List all simulation configurations.

        Args:
            is_active: Only return active configs

        Returns:
            List of configuration dictionaries
        """
        query = """
            SELECT id, name, description, duration_hours, warm_up_hours,
                   replications, created_at, updated_at, is_active
            FROM simulation_configs
        """
        params: Dict[str, Any] = {}

        if is_active:
            query += " WHERE is_active = true"

        query += " ORDER BY created_at DESC"

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params)
            rows = result.fetchall()

        configs = []
        for row in rows:
            configs.append(
                {
                    "id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "duration_hours": row[3],
                    "warm_up_hours": row[4],
                    "replications": row[5],
                    "created_at": row[6].isoformat() if row[6] else None,
                    "updated_at": row[7].isoformat() if row[7] else None,
                    "is_active": row[8],
                }
            )

        return configs

    async def update_simulation_config(
        self, name: str, config: Dict[str, Any], description: Optional[str] = None
    ) -> None:
        """
        Update an existing simulation configuration.

        Args:
            name: Configuration name
            config: Updated configuration dictionary
            description: Optional updated description
        """
        import json

        sim_config = config.get("simulation", {})
        demand_config = config.get("demand", {})

        async with self.engine.begin() as conn:
            query = text(
                """
                UPDATE simulation_configs SET
                    description = COALESCE(:description, description),
                    duration_hours = :duration_hours,
                    warm_up_hours = :warm_up_hours,
                    replications = :replications,
                    random_seed = :random_seed,
                    arrival_rate_per_hour = :arrival_rate_per_hour,
                    priority_distribution = CAST(:priority_distribution AS jsonb),
                    condition_distribution = CAST(:condition_distribution AS jsonb),
                    hospitals = CAST(:hospitals AS jsonb),
                    ambulances = CAST(:ambulances AS jsonb),
                    transfer_origins = CAST(:transfer_origins AS jsonb),
                    config_json = CAST(:config_json AS jsonb),
                    updated_at = CURRENT_TIMESTAMP
                WHERE name = :name
            """
            )

            await conn.execute(
                query,
                {
                    "name": name,
                    "description": description,
                    "duration_hours": sim_config.get("duration_hours", 168),
                    "warm_up_hours": sim_config.get("warm_up_hours", 24),
                    "replications": sim_config.get("replications", 1),
                    "random_seed": sim_config.get("random_seed"),
                    "arrival_rate_per_hour": demand_config.get(
                        "arrival_rate_per_hour", 0.5
                    ),
                    "priority_distribution": json.dumps(
                        demand_config.get("priority_distribution", {})
                    ),
                    "condition_distribution": json.dumps(
                        demand_config.get("condition_distribution", {})
                    ),
                    "hospitals": json.dumps(config.get("hospitals", [])),
                    "ambulances": json.dumps(config.get("ambulances", [])),
                    "transfer_origins": json.dumps(config.get("transfer_origins")),
                    "config_json": json.dumps(config),
                },
            )
            logger.info(f"Updated simulation config: {name}")

    async def delete_simulation_config(self, name: str) -> None:
        """
        Soft delete a simulation configuration (mark as inactive).

        Args:
            name: Configuration name
        """
        async with self.engine.begin() as conn:
            await conn.execute(
                text(
                    """
                    UPDATE simulation_configs
                    SET is_active = false, updated_at = CURRENT_TIMESTAMP
                    WHERE name = :name
                """
                ),
                {"name": name},
            )
            logger.info(f"Deleted simulation config: {name}")

    async def close(self):
        """Close database connections."""
        await self.engine.dispose()
