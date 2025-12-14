"""
FlightRadar24 API Integration for Air Ambulance Tracking

This module provides functionality to:
- Download historical flight data for medical air ambulances
- Track real-time flight positions
- Manage API rate limiting and credits
- Sync flight data to the database
"""

from .data_models import (
    AirAmbulanceFleet,
    FlightDiscovery,
    FlightLog,
    FlightPosition,
    FR24Config,
)

__all__ = [
    "AirAmbulanceFleet",
    "FlightDiscovery",
    "FlightLog",
    "FlightPosition",
    "FR24Config",
]
