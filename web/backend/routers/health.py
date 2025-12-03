"""
Health check endpoints for AirMedSim API.

Provides liveness and readiness probes for Kubernetes/monitoring.
"""

import logging
import os
import time
from datetime import datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


def get_db():
    """Get database instance - imported at runtime to avoid circular imports."""
    from api import db

    return db


@router.get("/")
async def root():
    """API root endpoint."""
    return {
        "name": "AirMedSim API",
        "version": "1.0.0",
        "status": "healthy",
        "endpoints": {
            "health": "/health",
            "hospitals": "/api/hospitals",
            "simulation": "/api/simulation",
            "results": "/api/results",
        },
    }


@router.get("/health")
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.

    Returns service health status including database connectivity.
    """
    db = get_db()

    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "checks": {},
    }

    # Check database connection
    try:
        start = time.time()
        count = await db.get_hospital_count()
        db_latency = (time.time() - start) * 1000  # ms

        health_status["checks"]["database"] = {
            "status": "healthy",
            "latency_ms": round(db_latency, 2),
            "hospital_count": count,
        }
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["checks"]["database"] = {"status": "unhealthy", "error": str(e)}

    # Check OSRM service (optional)
    osrm_url = os.environ.get("OSRM_URL")
    if osrm_url:
        try:
            import httpx

            start = time.time()
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{osrm_url}/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721",
                    timeout=5.0,
                )
                osrm_latency = (time.time() - start) * 1000

                health_status["checks"]["osrm"] = {
                    "status": "healthy" if response.status_code == 200 else "degraded",
                    "latency_ms": round(osrm_latency, 2),
                }
        except Exception as e:
            health_status["checks"]["osrm"] = {"status": "unavailable", "error": str(e)}

    # Return appropriate status code
    status_code = 200 if health_status["status"] == "healthy" else 503
    return JSONResponse(content=health_status, status_code=status_code)


@router.get("/health/live")
async def liveness_check():
    """
    Kubernetes liveness probe endpoint.

    Simple check that the application is running.
    """
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness_check():
    """
    Kubernetes readiness probe endpoint.

    Checks if the application is ready to serve traffic.
    """
    db = get_db()
    try:
        # Quick database check
        await db.get_hospital_count()
        return {"status": "ready"}
    except Exception as e:
        return JSONResponse(
            content={"status": "not ready", "error": str(e)}, status_code=503
        )
