"""
FlightRadar24 API endpoints for AirMedSim.

Provides access to air ambulance fleet data, flight logs, and sync status.
"""

import logging
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/fr24", tags=["flightradar24"])


def get_db():
    """Get database instance - imported at runtime to avoid circular imports."""
    from api import db

    return db


@router.get("/fleet")
async def get_fleet(
    operator: Optional[str] = Query(None, description="Filter by operator"),
    state: Optional[str] = Query(None, description="Filter by state code"),
) -> JSONResponse:
    """
    Get air ambulance fleet aircraft.

    Returns list of aircraft with registration, type, operator, and base info.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        aircraft = await db.fr24.get_fleet(operator=operator, state=state)
        return JSONResponse(
            content={
                "total": len(aircraft),
                "aircraft": aircraft,
            }
        )
    except Exception as e:
        logger.error(f"Error getting fleet: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fleet/{n_number}")
async def get_aircraft(n_number: str) -> JSONResponse:
    """
    Get details for a specific aircraft.

    Returns aircraft info and recent flight statistics.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Get fleet list and find matching aircraft
        aircraft_list = await db.fr24.get_fleet()
        aircraft = next(
            (a for a in aircraft_list if a["n_number"] == n_number.upper()), None
        )

        if not aircraft:
            raise HTTPException(
                status_code=404, detail=f"Aircraft {n_number} not found"
            )

        # Get recent flights
        flights = await db.fr24.get_flights_by_aircraft(n_number.upper(), days=30)

        return JSONResponse(
            content={
                "aircraft": aircraft,
                "recent_flights": flights,
                "flight_count_30d": len(flights),
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting aircraft {n_number}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/aircraft/{n_number}/flights")
async def get_aircraft_flights(
    n_number: str,
    days: int = Query(30, ge=1, le=365, description="Days to look back"),
) -> JSONResponse:
    """
    Get flight history for an aircraft.

    Returns list of flights with timing and route information.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        flights = await db.fr24.get_flights_by_aircraft(n_number.upper(), days=days)
        return JSONResponse(
            content={
                "n_number": n_number.upper(),
                "days": days,
                "total": len(flights),
                "flights": flights,
            }
        )
    except Exception as e:
        logger.error(f"Error getting flights for {n_number}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/flights/{fr24_id}/track")
async def get_flight_track(fr24_id: str) -> JSONResponse:
    """
    Get GPS track for a specific flight.

    Returns all position points with timestamps, coordinates, and altitude.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # First get the flight log to get its ID
        query = """
            SELECT id, n_number, callsign, departure_time, arrival_time,
                   flight_duration_minutes, departure_airport, arrival_airport,
                   max_altitude_ft, route_geometry
            FROM fr24_flight_logs
            WHERE fr24_id = :fr24_id
        """
        rows = await db.fr24.execute_query(query, {"fr24_id": fr24_id})

        if not rows:
            raise HTTPException(status_code=404, detail=f"Flight {fr24_id} not found")

        row = rows[0]
        flight_log_id = row[0]

        # Get positions
        positions = await db.fr24.get_flight_positions(flight_log_id)

        return JSONResponse(
            content={
                "fr24_id": fr24_id,
                "n_number": row[1],
                "callsign": row[2],
                "departure_time": row[3].isoformat() if row[3] else None,
                "arrival_time": row[4].isoformat() if row[4] else None,
                "flight_duration_minutes": row[5],
                "departure_airport": row[6],
                "arrival_airport": row[7],
                "max_altitude_ft": row[8],
                "route_geometry": row[9],
                "positions_count": len(positions),
                "positions": positions,
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting track for {fr24_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_fr24_status() -> JSONResponse:
    """
    Get FR24 sync status and statistics.

    Returns fleet count, flight counts, and sync progress.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        stats = await db.fr24.get_sync_stats()

        # Get operator breakdown
        fleet = await db.fr24.get_fleet()
        operators: dict[str, int] = {}
        for aircraft in fleet:
            op = aircraft.get("operator", "Unknown")
            operators[op] = operators.get(op, 0) + 1

        # Sort by count descending
        sorted_operators = sorted(operators.items(), key=lambda x: -x[1])

        return JSONResponse(
            content={
                "sync_stats": stats,
                "operators": [
                    {"operator": op, "aircraft_count": count}
                    for op, count in sorted_operators
                ],
            }
        )
    except Exception as e:
        logger.error(f"Error getting FR24 status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/operators")
async def get_operators() -> JSONResponse:
    """
    Get list of air ambulance operators.

    Returns operators with aircraft counts.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        fleet = await db.fr24.get_fleet()

        # Count by operator
        operators: dict[str, dict[str, Any]] = {}
        for aircraft in fleet:
            op = aircraft.get("operator", "Unknown")
            if op not in operators:
                operators[op] = {
                    "operator": op,
                    "parent_company": aircraft.get("parent_company", ""),
                    "aircraft_count": 0,
                    "states": set(),
                }
            operators[op]["aircraft_count"] += 1
            if aircraft.get("state"):
                operators[op]["states"].add(aircraft["state"])

        # Convert sets to lists and sort
        result = []
        for op_data in operators.values():
            op_data["states"] = sorted(list(op_data["states"]))
            result.append(op_data)

        result.sort(key=lambda x: -x["aircraft_count"])

        return JSONResponse(
            content={
                "total_operators": len(result),
                "operators": result,
            }
        )
    except Exception as e:
        logger.error(f"Error getting operators: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========== Analytics Endpoints for Visualization ==========


@router.get("/analytics/fleet-summary")
async def get_fleet_summary() -> JSONResponse:
    """
    Get fleet summary statistics.

    Returns total aircraft, FR24 coverage, flight counts.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        summary = await db.fr24.get_fleet_summary()
        return JSONResponse(content=summary)
    except Exception as e:
        logger.error(f"Error getting fleet summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/coverage-by-operator")
async def get_coverage_by_operator() -> JSONResponse:
    """
    Get FR24 coverage statistics grouped by operator.

    Returns list with aircraft counts and coverage percentages.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        coverage = await db.fr24.get_coverage_by_operator()
        return JSONResponse(content={"operators": coverage})
    except Exception as e:
        logger.error(f"Error getting coverage by operator: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/coverage-by-state")
async def get_coverage_by_state() -> JSONResponse:
    """
    Get FR24 coverage statistics grouped by state.

    Returns list with aircraft counts and coverage percentages.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        coverage = await db.fr24.get_coverage_by_state()
        return JSONResponse(content={"states": coverage})
    except Exception as e:
        logger.error(f"Error getting coverage by state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/flight-patterns")
async def get_flight_patterns() -> JSONResponse:
    """
    Get flight pattern statistics for simulation calibration.

    Returns duration, speed, altitude stats and time distributions.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        duration = await db.fr24.get_duration_stats()
        speed = await db.fr24.get_speed_stats()
        altitude = await db.fr24.get_altitude_stats()
        hourly = await db.fr24.get_hourly_distribution()
        daily = await db.fr24.get_daily_distribution()

        return JSONResponse(
            content={
                "duration": duration,
                "speed": speed,
                "altitude": altitude,
                "hourly_distribution": hourly,
                "daily_distribution": daily,
            }
        )
    except Exception as e:
        logger.error(f"Error getting flight patterns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/calibration-params")
async def get_calibration_params() -> JSONResponse:
    """
    Get simulation calibration parameters derived from real flight data.

    Returns YAML-ready configuration values.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        params = await db.fr24.get_calibration_params()
        return JSONResponse(content=params)
    except Exception as e:
        logger.error(f"Error getting calibration params: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/monthly-volume")
async def get_monthly_volume() -> JSONResponse:
    """
    Get flight volume by month.

    Returns monthly flight and track counts.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        volume = await db.fr24.get_monthly_volume()
        return JSONResponse(content={"months": volume})
    except Exception as e:
        logger.error(f"Error getting monthly volume: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/analytics/active-aircraft")
async def get_active_aircraft(
    limit: int = Query(10, ge=1, le=100, description="Number of aircraft to return"),
) -> JSONResponse:
    """
    Get most active aircraft by flight count.

    Returns top N aircraft with flight and position counts.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        aircraft = await db.fr24.get_top_active_aircraft(limit=limit)
        return JSONResponse(content={"aircraft": aircraft})
    except Exception as e:
        logger.error(f"Error getting active aircraft: {e}")
        raise HTTPException(status_code=500, detail=str(e))
