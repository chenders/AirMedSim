"""
FastAPI routers for AirMedSim API.

Organizes endpoints by domain for better maintainability.
"""

from fastapi import APIRouter

from .analytics import router as analytics_router
from .configs import router as configs_router
from .fr24 import router as fr24_router
from .health import router as health_router
from .reports import router as reports_router

__all__ = [
    "analytics_router",
    "configs_router",
    "fr24_router",
    "health_router",
    "reports_router",
]
