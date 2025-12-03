"""
FastAPI routers for AirMedSim API.

Organizes endpoints by domain for better maintainability.
"""

from fastapi import APIRouter

from .health import router as health_router
from .configs import router as configs_router
from .analytics import router as analytics_router
from .reports import router as reports_router

__all__ = [
    "health_router",
    "configs_router",
    "analytics_router",
    "reports_router",
]
