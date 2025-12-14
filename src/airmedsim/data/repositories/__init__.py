"""Repository pattern for AirMedSim database operations.

This module provides domain-specific repository classes for database access,
improving testability and separation of concerns.

Example usage:
    from airmedsim.data.repositories import (
        HospitalRepository,
        SimulationRepository,
        TransferRepository,
    )

    # Create repositories with engine
    hospital_repo = HospitalRepository(engine)
    simulation_repo = SimulationRepository(engine)

    # Use repositories
    hospitals = await hospital_repo.get_hospitals(state="MT")
    results = await simulation_repo.get_simulation_results(run_id=123)
"""

from .ambulance_repository import AmbulanceRepository
from .base import BaseRepository
from .fr24_repository import FR24Repository
from .hospital_repository import HospitalRepository
from .routing_repository import RoutingRepository
from .simulation_repository import SimulationRepository
from .spatial_repository import SpatialRepository
from .transfer_repository import TransferRepository

__all__ = [
    "BaseRepository",
    "HospitalRepository",
    "SimulationRepository",
    "TransferRepository",
    "RoutingRepository",
    "AmbulanceRepository",
    "SpatialRepository",
    "FR24Repository",
]
