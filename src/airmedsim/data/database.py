"""
Database operations for AirMedSim using async SQLAlchemy with asyncpg.

Handles storage and retrieval of hospital data, simulation results, and transfer events.

This module provides backward-compatible access through the AirMedSimDatabase facade class,
while actual operations are handled by domain-specific repositories.
"""

import logging
import os
from typing import Any

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from .repositories import (
    AmbulanceRepository,
    HospitalRepository,
    RoutingRepository,
    SimulationRepository,
    TransferRepository,
)

logger = logging.getLogger(__name__)


class AirMedSimDatabase:
    """
    Async database interface for AirMedSim.

    This is a facade class that provides backward-compatible access to database
    operations while delegating to domain-specific repositories internally.

    Attributes:
        engine: SQLAlchemy async engine
        hospitals: Hospital repository
        simulations: Simulation repository
        transfers: Transfer repository
        routing: Routing repository
        ambulances: Ambulance repository
    """

    def __init__(self, database_url: str | None = None):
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

        # Create engine with connection pooling
        self.engine: AsyncEngine = create_async_engine(
            database_url,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
            pool_recycle=pool_recycle,
            pool_pre_ping=pool_pre_ping,
            echo_pool=os.environ.get("ENVIRONMENT") == "development",
        )

        logger.info(
            f"Database connection pool initialized: pool_size={pool_size}, "
            f"max_overflow={max_overflow}, timeout={pool_timeout}s, recycle={pool_recycle}s"
        )

        self.async_session = async_sessionmaker(self.engine, expire_on_commit=False)

        # Initialize repositories
        self.hospitals = HospitalRepository(self.engine)
        self.simulations = SimulationRepository(self.engine)
        self.transfers = TransferRepository(self.engine)
        self.routing = RoutingRepository(self.engine)
        self.ambulances = AmbulanceRepository(self.engine)

    # =========================================================================
    # Hospital Operations (delegated to HospitalRepository)
    # =========================================================================

    async def upsert_hospitals(self, hospitals_df: pd.DataFrame) -> int:
        """Insert or update hospital records in database."""
        return await self.hospitals.upsert_hospitals(hospitals_df)

    async def get_hospitals(self, state: str | None = None) -> list[dict[str, Any]]:
        """Retrieve hospitals from database."""
        return await self.hospitals.get_hospitals(state)

    async def get_hospital_count(self) -> int:
        """Get total number of hospitals in database."""
        return await self.hospitals.get_hospital_count()

    async def get_hospital_utilization(
        self, state: str | None = None
    ) -> list[dict[str, Any]]:
        """Get hospital utilization metrics from materialized view."""
        return await self.hospitals.get_hospital_utilization(state)

    # =========================================================================
    # Simulation Operations (delegated to SimulationRepository)
    # =========================================================================

    async def create_simulation_run(
        self, config_name: str, dispatch_strategy: str, config: dict[str, Any]
    ) -> int:
        """Create a new simulation run record."""
        return await self.simulations.create_simulation_run(
            config_name, dispatch_strategy, config
        )

    async def complete_simulation_run(
        self, run_id: int, results: dict[str, Any], status: str = "completed"
    ) -> None:
        """Mark simulation run as completed and store results."""
        return await self.simulations.complete_simulation_run(run_id, results, status)

    async def get_simulation_results(
        self, run_id: int | None = None, limit: int = 10
    ) -> list[dict[str, Any]]:
        """Retrieve simulation results."""
        return await self.simulations.get_simulation_results(run_id, limit)

    async def create_simulation_config(
        self,
        name: str,
        config: dict[str, Any],
        description: str | None = None,
        created_by: str | None = None,
    ) -> int:
        """Create a new simulation configuration."""
        return await self.simulations.create_simulation_config(
            name, config, description, created_by
        )

    async def get_simulation_config(
        self, name: str, is_active: bool = True
    ) -> dict[str, Any] | None:
        """Get simulation configuration by name."""
        return await self.simulations.get_simulation_config(name, is_active)

    async def list_simulation_configs(
        self, is_active: bool = True
    ) -> list[dict[str, Any]]:
        """List all simulation configurations."""
        return await self.simulations.list_simulation_configs(is_active)

    async def update_simulation_config(
        self, name: str, config: dict[str, Any], description: str | None = None
    ) -> None:
        """Update an existing simulation configuration."""
        return await self.simulations.update_simulation_config(
            name, config, description
        )

    async def delete_simulation_config(self, name: str) -> None:
        """Soft delete a simulation configuration (mark as inactive)."""
        return await self.simulations.delete_simulation_config(name)

    async def refresh_materialized_views(self, view_name: str | None = None) -> None:
        """Refresh materialized views for updated KPI data."""
        return await self.simulations.refresh_materialized_views(view_name)

    async def get_simulation_kpis(
        self, run_id: int | None = None
    ) -> list[dict[str, Any]]:
        """Get KPI summary from materialized view (fast)."""
        return await self.simulations.get_simulation_kpis(run_id)

    # =========================================================================
    # Transfer Operations (delegated to TransferRepository)
    # =========================================================================

    async def save_transfer_events(
        self, run_id: int, events: list[dict[str, Any]]
    ) -> int:
        """Save transfer events in bulk."""
        return await self.transfers.save_transfer_events(run_id, events)

    async def get_transfer_events(
        self, run_id: int, event_type: str | None = None
    ) -> list[dict[str, Any]]:
        """Retrieve transfer events for a simulation run."""
        return await self.transfers.get_transfer_events(run_id, event_type)

    async def save_transfer_state_transition(
        self,
        run_id: int,
        transfer_id: str,
        from_state: str,
        to_state: str,
        duration_seconds: float,
        timestamp: float,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Record a state transition for a transfer."""
        return await self.transfers.save_transfer_state_transition(
            run_id,
            transfer_id,
            from_state,
            to_state,
            duration_seconds,
            timestamp,
            metadata,
        )

    async def get_transfer_states(
        self, run_id: int, transfer_id: str | None = None
    ) -> list[dict[str, Any]]:
        """Get transfer state transitions for a run."""
        return await self.transfers.get_transfer_states(run_id, transfer_id)

    # =========================================================================
    # Routing Operations (delegated to RoutingRepository)
    # =========================================================================

    async def upsert_distance_matrix(
        self,
        from_id: str,
        to_id: str,
        distance_km: float,
        duration_minutes: float,
        route_geometry: dict[str, Any] | None = None,
    ) -> None:
        """Insert or update a distance matrix entry."""
        return await self.routing.upsert_distance_matrix(
            from_id, to_id, distance_km, duration_minutes, route_geometry
        )

    async def get_distance(self, from_id: str, to_id: str) -> dict[str, Any] | None:
        """Get distance and duration between two hospitals."""
        return await self.routing.get_distance(from_id, to_id)

    async def get_all_distances(self) -> dict[str, dict[str, dict[str, float]]]:
        """Get entire distance matrix as nested dict."""
        return await self.routing.get_all_distances()

    async def get_distance_matrix_count(self) -> int:
        """Get total number of precomputed routes."""
        return await self.routing.get_distance_matrix_count()

    # =========================================================================
    # Ambulance Operations (delegated to AmbulanceRepository)
    # =========================================================================

    async def upsert_ambulance_provider(
        self,
        name: str,
        agency_type: str,
        base_hospital_id: str,
        total_vehicles: int = 1,
        **kwargs: Any,
    ) -> int:
        """Insert or update an ambulance provider."""
        return await self.ambulances.upsert_ambulance_provider(
            name, agency_type, base_hospital_id, total_vehicles, **kwargs
        )

    async def get_ambulance_providers(
        self, agency_type: str | None = None, is_active: bool = True
    ) -> list[dict[str, Any]]:
        """Get ambulance providers."""
        return await self.ambulances.get_ambulance_providers(agency_type, is_active)

    # =========================================================================
    # Connection Management
    # =========================================================================

    async def close(self) -> None:
        """Close database connections."""
        await self.engine.dispose()
