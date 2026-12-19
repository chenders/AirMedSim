"""
Rural Healthcare API endpoints for AirMedSim.

Provides access to IHS facilities, Critical Access Hospitals, and rural healthcare coverage analysis.
"""

import logging
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/rural-healthcare", tags=["rural-healthcare"])

# State bounding boxes for coverage gap analysis
STATE_BOUNDS = {
    "AZ": {"min_lat": 31.3, "max_lat": 37.0, "min_lon": -114.8, "max_lon": -109.0},
    "NM": {"min_lat": 31.3, "max_lat": 37.0, "min_lon": -109.0, "max_lon": -103.0},
    "MT": {"min_lat": 44.4, "max_lat": 49.0, "min_lon": -116.0, "max_lon": -104.0},
    "SD": {"min_lat": 42.5, "max_lat": 46.0, "min_lon": -104.0, "max_lon": -96.4},
    "PA": {"min_lat": 39.7, "max_lat": 42.3, "min_lon": -80.5, "max_lon": -74.7},
}


def get_db():
    """Get database instance - imported at runtime to avoid circular imports."""
    from api import db

    return db


@router.get("/hospitals")
async def get_hospitals(
    type: Optional[str] = Query(
        None,
        description="Filter by hospital type (e.g., 'Critical Access Hospitals', 'IHS Hospital')",
    ),
    state: Optional[str] = Query(None, description="Filter by state code"),
    has_emergency: Optional[bool] = Query(
        None, description="Filter by emergency services"
    ),
) -> JSONResponse:
    """
    Get hospitals filtered by type, state, and services.

    Returns list of hospitals matching the specified criteria.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Build query with filters
        query = """
            SELECT cms_id, name, address, city, state, zip_code, county, phone,
                   type, ownership, has_emergency, rating, total_beds, trauma_level,
                   latitude, longitude
            FROM hospitals
            WHERE 1=1
        """
        params: dict[str, Any] = {}

        if type:
            query += " AND type ILIKE :type"
            params["type"] = f"%{type}%"

        if state:
            query += " AND state = :state"
            params["state"] = state.upper()

        if has_emergency is not None:
            query += " AND has_emergency = :has_emergency"
            params["has_emergency"] = has_emergency

        query += " ORDER BY state, name"

        rows = await db.hospitals.execute_query(query, params)

        hospitals = []
        for row in rows:
            hospitals.append(
                {
                    "cms_id": row[0],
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

        return JSONResponse(content={"total": len(hospitals), "hospitals": hospitals})

    except Exception as e:
        logger.error(f"Error getting hospitals: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ihs-facilities")
async def get_ihs_facilities() -> JSONResponse:
    """
    Get all IHS (Indian Health Service) facilities.

    Returns IHS hospitals and health centers with details.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Query for IHS facilities
        query = """
            SELECT cms_id, name, address, city, state, zip_code, county, phone,
                   type, ownership, has_emergency, rating, total_beds, trauma_level,
                   latitude, longitude
            FROM hospitals
            WHERE type ILIKE '%IHS%'
            ORDER BY type, state, name
        """
        rows = await db.hospitals.execute_query(query, {})

        hospitals = []
        health_centers = []

        for row in rows:
            facility = {
                "cms_id": row[0],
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

            if "Hospital" in (row[8] or ""):
                hospitals.append(facility)
            else:
                health_centers.append(facility)

        return JSONResponse(
            content={
                "total_hospitals": len(hospitals),
                "total_health_centers": len(health_centers),
                "hospitals": hospitals,
                "health_centers": health_centers,
            }
        )

    except Exception as e:
        logger.error(f"Error getting IHS facilities: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/other-hospitals")
async def get_other_hospitals(
    state: Optional[str] = Query(None, description="Filter by state code"),
    has_emergency: Optional[bool] = Query(
        None, description="Filter by emergency services"
    ),
) -> JSONResponse:
    """
    Get hospitals that are NOT IHS and NOT Critical Access (rural).

    Returns general/acute care hospitals, VA hospitals, psychiatric, children's, etc.
    These are typically larger, urban hospitals.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Query for non-IHS, non-Critical Access hospitals
        query = """
            SELECT cms_id, name, address, city, state, zip_code, county, phone,
                   type, ownership, has_emergency, rating, total_beds, trauma_level,
                   latitude, longitude
            FROM hospitals
            WHERE type NOT ILIKE '%IHS%'
              AND type NOT ILIKE '%Critical Access%'
        """
        params: dict[str, Any] = {}

        if state:
            query += " AND state = :state"
            params["state"] = state.upper()

        if has_emergency is not None:
            query += " AND has_emergency = :has_emergency"
            params["has_emergency"] = has_emergency

        query += " ORDER BY state, name"

        rows = await db.hospitals.execute_query(query, params)

        hospitals = []
        for row in rows:
            hospitals.append(
                {
                    "cms_id": row[0],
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

        return JSONResponse(content={"total": len(hospitals), "hospitals": hospitals})

    except Exception as e:
        logger.error(f"Error getting other hospitals: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/coverage-gaps")
async def get_coverage_gaps(
    state: Optional[str] = Query(None, description="State code to analyze (required)"),
    radius_miles: float = Query(
        50.0, ge=10, le=100, description="Coverage radius in miles"
    ),
    grid_size_miles: float = Query(
        20.0, ge=5, le=50, description="Analysis grid resolution in miles"
    ),
) -> JSONResponse:
    """
    Find areas far from any hospital (coverage gaps).

    Uses PostGIS spatial analysis to identify underserved areas.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    if not state:
        raise HTTPException(status_code=400, detail="State parameter is required")

    state = state.upper()
    if state not in STATE_BOUNDS:
        raise HTTPException(
            status_code=400,
            detail=f"State {state} not supported. Supported: {', '.join(STATE_BOUNDS.keys())}",
        )

    try:
        bounds = STATE_BOUNDS[state]
        gaps = await db.spatial.find_coverage_gaps(
            min_lon=bounds["min_lon"],
            min_lat=bounds["min_lat"],
            max_lon=bounds["max_lon"],
            max_lat=bounds["max_lat"],
            coverage_radius_miles=radius_miles,
            grid_size_miles=grid_size_miles,
        )

        # Calculate statistics
        if gaps:
            avg_distance = sum(g["distance_to_nearest_miles"] for g in gaps) / len(gaps)
            max_distance = max(g["distance_to_nearest_miles"] for g in gaps)
        else:
            avg_distance = 0
            max_distance = 0

        return JSONResponse(
            content={
                "state": state,
                "coverage_radius_miles": radius_miles,
                "grid_size_miles": grid_size_miles,
                "total_gaps": len(gaps),
                "avg_distance_to_nearest_miles": round(avg_distance, 1),
                "max_distance_to_nearest_miles": round(max_distance, 1),
                "gaps": gaps,
            }
        )

    except Exception as e:
        logger.error(f"Error finding coverage gaps for {state}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/coverage-stats")
async def get_coverage_stats(
    state: Optional[str] = Query(None, description="State code to analyze"),
) -> JSONResponse:
    """
    Get hospital coverage statistics for a state.

    Returns aggregate statistics about hospitals and coverage.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        stats = await db.spatial.get_hospital_coverage_stats(
            state=state.upper() if state else None
        )

        return JSONResponse(content=stats)

    except Exception as e:
        logger.error(f"Error getting coverage stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/type-distribution")
async def get_type_distribution(
    state: Optional[str] = Query(None, description="Filter by state code"),
) -> JSONResponse:
    """
    Get hospital distribution by type.

    Returns count and bed statistics for each hospital type.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT type, COUNT(*) as count,
                   COALESCE(SUM(total_beds), 0) as total_beds,
                   ROUND(AVG(total_beds)::numeric, 1) as avg_beds
            FROM hospitals
            WHERE 1=1
        """
        params: dict[str, Any] = {}

        if state:
            query += " AND state = :state"
            params["state"] = state.upper()

        query += " GROUP BY type ORDER BY count DESC"

        rows = await db.hospitals.execute_query(query, params)

        distribution = []
        for row in rows:
            distribution.append(
                {
                    "type": row[0],
                    "count": row[1],
                    "total_beds": row[2],
                    "avg_beds": float(row[3]) if row[3] else 0,
                }
            )

        return JSONResponse(
            content={
                "state": state.upper() if state else "ALL",
                "distribution": distribution,
            }
        )

    except Exception as e:
        logger.error(f"Error getting type distribution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ownership-distribution")
async def get_ownership_distribution(
    state: Optional[str] = Query(None, description="Filter by state code"),
) -> JSONResponse:
    """
    Get hospital distribution by ownership type.

    Returns count and bed statistics for each ownership type.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT ownership, COUNT(*) as count,
                   COALESCE(SUM(total_beds), 0) as total_beds,
                   ROUND(AVG(total_beds)::numeric, 1) as avg_beds
            FROM hospitals
            WHERE 1=1
        """
        params: dict[str, Any] = {}

        if state:
            query += " AND state = :state"
            params["state"] = state.upper()

        query += " GROUP BY ownership ORDER BY count DESC"

        rows = await db.hospitals.execute_query(query, params)

        distribution = []
        for row in rows:
            distribution.append(
                {
                    "ownership": row[0],
                    "count": row[1],
                    "total_beds": row[2],
                    "avg_beds": float(row[3]) if row[3] else 0,
                }
            )

        return JSONResponse(
            content={
                "state": state.upper() if state else "ALL",
                "distribution": distribution,
            }
        )

    except Exception as e:
        logger.error(f"Error getting ownership distribution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/state-summary")
async def get_state_summary() -> JSONResponse:
    """
    Get summary statistics for each state.

    Returns hospital counts, bed counts, and rural healthcare breakdown by state.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT
                state,
                COUNT(*) as total_hospitals,
                COALESCE(SUM(total_beds), 0) as total_beds,
                COUNT(*) FILTER (WHERE type ILIKE '%Critical Access%') as cah_count,
                COUNT(*) FILTER (WHERE type ILIKE '%IHS%') as ihs_count,
                COUNT(*) FILTER (WHERE has_emergency = true) as with_emergency,
                ROUND(AVG(total_beds)::numeric, 1) as avg_beds
            FROM hospitals
            GROUP BY state
            ORDER BY total_hospitals DESC
        """

        rows = await db.hospitals.execute_query(query, {})

        states = []
        for row in rows:
            states.append(
                {
                    "state": row[0],
                    "total_hospitals": row[1],
                    "total_beds": row[2],
                    "cah_count": row[3],
                    "ihs_count": row[4],
                    "with_emergency": row[5],
                    "avg_beds": float(row[6]) if row[6] else 0,
                }
            )

        return JSONResponse(content={"states": states})

    except Exception as e:
        logger.error(f"Error getting state summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/nearby")
async def get_nearby_hospitals(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    radius_miles: float = Query(
        50.0, ge=1, le=200, description="Search radius in miles"
    ),
    type: Optional[str] = Query(None, description="Filter by hospital type"),
) -> JSONResponse:
    """
    Find hospitals near a location.

    Returns hospitals within the specified radius, sorted by distance.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        hospitals = await db.spatial.find_hospitals_within_distance(
            latitude=lat,
            longitude=lon,
            distance_miles=radius_miles,
        )

        # Filter by type if specified
        if type:
            hospitals = [
                h for h in hospitals if type.lower() in (h.get("type") or "").lower()
            ]

        return JSONResponse(
            content={
                "center": {"latitude": lat, "longitude": lon},
                "radius_miles": radius_miles,
                "total": len(hospitals),
                "hospitals": hospitals,
            }
        )

    except Exception as e:
        logger.error(f"Error finding nearby hospitals: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =========== FR24 Air Ambulance Integration ===========


@router.get("/air-ambulance-bases")
async def get_air_ambulance_bases(
    state: Optional[str] = Query(None, description="Filter by state code"),
    operator: Optional[str] = Query(None, description="Filter by operator name"),
) -> JSONResponse:
    """
    Get air ambulance bases with derived locations from flight data.

    Returns bases grouped by location with aircraft details and estimated coverage.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Query to get bases with derived coordinates from flight position data
        # Uses the first position of each aircraft's flights to approximate base location
        query = """
            WITH aircraft_bases AS (
                -- Get first position (likely departure point) for each flight
                SELECT DISTINCT ON (fl.n_number)
                    fl.n_number,
                    fp.latitude,
                    fp.longitude
                FROM fr24_flight_logs fl
                JOIN fr24_flight_positions fp ON fp.flight_log_id = fl.id
                WHERE fp.timestamp = (
                    SELECT MIN(fp2.timestamp)
                    FROM fr24_flight_positions fp2
                    WHERE fp2.flight_log_id = fl.id
                )
                ORDER BY fl.n_number, fl.departure_time DESC
            ),
            -- Group aircraft by approximate location (within 0.1 degrees = ~7 miles)
            base_clusters AS (
                SELECT
                    ab.n_number,
                    ROUND(ab.latitude::numeric, 1) as base_lat_approx,
                    ROUND(ab.longitude::numeric, 1) as base_lon_approx,
                    ab.latitude as base_lat,
                    ab.longitude as base_lon
                FROM aircraft_bases ab
            )
            SELECT
                f.n_number,
                f.aircraft_type,
                f.make,
                f.model,
                f.cruise_speed_kts,
                f.range_nm,
                f.city,
                f.state,
                f.operator,
                f.hospitals_served,
                f.camts_accredited,
                bc.base_lat,
                bc.base_lon,
                (SELECT COUNT(*) FROM fr24_flight_logs WHERE n_number = f.n_number) as flight_count
            FROM air_ambulance_fleet f
            LEFT JOIN base_clusters bc ON f.n_number = bc.n_number
            WHERE f.is_active = true
        """
        params: dict[str, Any] = {}

        if state:
            query += " AND f.state = :state"
            params["state"] = state.upper()

        if operator:
            query += " AND f.operator ILIKE :operator"
            params["operator"] = f"%{operator}%"

        query += " ORDER BY f.operator, f.n_number"

        rows = await db.hospitals.execute_query(query, params)

        # Group by base location
        bases: dict[str, Any] = {}
        aircraft_list = []

        for row in rows:
            aircraft = {
                "n_number": row[0],
                "aircraft_type": row[1],
                "make": row[2],
                "model": row[3],
                "cruise_speed_kts": row[4],
                "range_nm": row[5],
                "city": row[6],
                "state": row[7],
                "operator": row[8],
                "hospitals_served": row[9],
                "camts_accredited": row[10],
                "base_lat": float(row[11]) if row[11] else None,
                "base_lon": float(row[12]) if row[12] else None,
                "flight_count": row[13],
            }
            aircraft_list.append(aircraft)

            # Group by base location if we have coordinates
            if aircraft["base_lat"] and aircraft["base_lon"]:
                base_key = (
                    f"{round(aircraft['base_lat'], 1)},{round(aircraft['base_lon'], 1)}"
                )
                if base_key not in bases:
                    bases[base_key] = {
                        "latitude": aircraft["base_lat"],
                        "longitude": aircraft["base_lon"],
                        "city": aircraft["city"],
                        "state": aircraft["state"],
                        "aircraft": [],
                        "operators": set(),
                        "total_aircraft": 0,
                    }
                bases[base_key]["aircraft"].append(aircraft["n_number"])
                bases[base_key]["operators"].add(aircraft["operator"])
                bases[base_key]["total_aircraft"] += 1

        # Convert bases to list and handle set serialization
        bases_list = []
        for key, base in bases.items():
            bases_list.append(
                {
                    "latitude": base["latitude"],
                    "longitude": base["longitude"],
                    "city": base["city"],
                    "state": base["state"],
                    "aircraft": base["aircraft"],
                    "operators": list(base["operators"]),
                    "total_aircraft": base["total_aircraft"],
                }
            )

        # Calculate coverage statistics
        total_with_coords = len([a for a in aircraft_list if a["base_lat"]])
        avg_range = (
            sum(a["range_nm"] or 0 for a in aircraft_list if a["range_nm"])
            / len(aircraft_list)
            if aircraft_list
            else 0
        )
        avg_speed = (
            sum(
                a["cruise_speed_kts"] or 0
                for a in aircraft_list
                if a["cruise_speed_kts"]
            )
            / len(aircraft_list)
            if aircraft_list
            else 0
        )

        return JSONResponse(
            content={
                "total_aircraft": len(aircraft_list),
                "aircraft_with_coordinates": total_with_coords,
                "total_bases": len(bases_list),
                "avg_range_nm": round(avg_range, 1),
                "avg_cruise_speed_kts": round(avg_speed, 1),
                "bases": bases_list,
                "aircraft": aircraft_list,
            }
        )

    except Exception as e:
        logger.error(f"Error getting air ambulance bases: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/air-coverage-analysis")
async def get_air_coverage_analysis(
    state: str = Query(..., description="State code to analyze"),
    max_response_minutes: int = Query(
        60, ge=15, le=120, description="Maximum air response time in minutes"
    ),
) -> JSONResponse:
    """
    Analyze which coverage gaps can be reached by air ambulance.

    Calculates which underserved areas (beyond ground ambulance range)
    can be reached by helicopter within the specified time.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    state = state.upper()
    if state not in STATE_BOUNDS:
        raise HTTPException(
            status_code=400,
            detail=f"State {state} not supported. Supported: {', '.join(STATE_BOUNDS.keys())}",
        )

    try:
        # Get coverage gaps first
        bounds = STATE_BOUNDS[state]
        gaps = await db.spatial.find_coverage_gaps(
            min_lon=bounds["min_lon"],
            min_lat=bounds["min_lat"],
            max_lon=bounds["max_lon"],
            max_lat=bounds["max_lat"],
            coverage_radius_miles=50.0,
            grid_size_miles=20.0,
        )

        # Get air ambulance bases with flight-derived locations
        bases_query = """
            WITH aircraft_bases AS (
                SELECT DISTINCT ON (fl.n_number)
                    fl.n_number,
                    fp.latitude,
                    fp.longitude
                FROM fr24_flight_logs fl
                JOIN fr24_flight_positions fp ON fp.flight_log_id = fl.id
                WHERE fp.timestamp = (
                    SELECT MIN(fp2.timestamp)
                    FROM fr24_flight_positions fp2
                    WHERE fp2.flight_log_id = fl.id
                )
                ORDER BY fl.n_number, fl.departure_time DESC
            )
            SELECT
                f.n_number,
                f.cruise_speed_kts,
                f.range_nm,
                f.operator,
                ab.latitude,
                ab.longitude
            FROM air_ambulance_fleet f
            JOIN aircraft_bases ab ON f.n_number = ab.n_number
            WHERE f.is_active = true
              AND f.cruise_speed_kts IS NOT NULL
              AND ab.latitude BETWEEN :min_lat - 3 AND :max_lat + 3
              AND ab.longitude BETWEEN :min_lon - 3 AND :max_lon + 3
        """

        base_rows = await db.hospitals.execute_query(
            bases_query,
            {
                "min_lat": bounds["min_lat"],
                "max_lat": bounds["max_lat"],
                "min_lon": bounds["min_lon"],
                "max_lon": bounds["max_lon"],
            },
        )

        air_bases = [
            {
                "n_number": row[0],
                "cruise_speed_kts": row[1],
                "range_nm": row[2],
                "operator": row[3],
                "latitude": float(row[4]),
                "longitude": float(row[5]),
            }
            for row in base_rows
        ]

        # For each gap, calculate if it's reachable by air
        import math

        def haversine_distance_nm(
            lat1: float, lon1: float, lat2: float, lon2: float
        ) -> float:
            """Calculate distance in nautical miles between two points."""
            R = 3440.065  # Earth radius in nautical miles
            lat1_rad = math.radians(lat1)
            lat2_rad = math.radians(lat2)
            dlat = math.radians(lat2 - lat1)
            dlon = math.radians(lon2 - lon1)
            a = (
                math.sin(dlat / 2) ** 2
                + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
            )
            c = 2 * math.asin(math.sqrt(a))
            return R * c

        gaps_with_air_analysis = []
        gaps_reachable_by_air = 0
        gaps_unreachable = 0

        for gap in gaps:
            gap_lat = gap["latitude"]
            gap_lon = gap["longitude"]

            # Find nearest air ambulance base
            nearest_base = None
            min_response_time = float("inf")

            for base in air_bases:
                distance_nm = haversine_distance_nm(
                    gap_lat, gap_lon, base["latitude"], base["longitude"]
                )
                # Response time = startup (10 min) + flight time
                speed = base["cruise_speed_kts"] or 120  # Default helicopter speed
                flight_time_min = (distance_nm / speed) * 60
                total_response = 10 + flight_time_min  # 10 min startup time

                if total_response < min_response_time:
                    min_response_time = total_response
                    nearest_base = {
                        "n_number": base["n_number"],
                        "operator": base["operator"],
                        "distance_nm": round(distance_nm, 1),
                        "response_time_min": round(total_response, 1),
                    }

            is_air_reachable = min_response_time <= max_response_minutes

            if is_air_reachable:
                gaps_reachable_by_air += 1
            else:
                gaps_unreachable += 1

            gaps_with_air_analysis.append(
                {
                    **gap,
                    "air_reachable": is_air_reachable,
                    "nearest_air_base": nearest_base,
                    "air_response_time_min": (
                        round(min_response_time, 1) if nearest_base else None
                    ),
                }
            )

        coverage_improvement_pct = (
            (gaps_reachable_by_air / len(gaps) * 100) if gaps else 0
        )

        return JSONResponse(
            content={
                "state": state,
                "max_response_minutes": max_response_minutes,
                "total_coverage_gaps": len(gaps),
                "gaps_reachable_by_air": gaps_reachable_by_air,
                "gaps_unreachable": gaps_unreachable,
                "coverage_improvement_pct": round(coverage_improvement_pct, 1),
                "air_bases_in_range": len(air_bases),
                "gaps": gaps_with_air_analysis,
                "air_bases": air_bases,
            }
        )

    except Exception as e:
        logger.error(f"Error analyzing air coverage for {state}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/air-ambulance-actual-coverage")
async def get_air_ambulance_actual_coverage(
    operator: Optional[str] = Query(None, description="Filter by operator name"),
    state: Optional[str] = Query(None, description="Filter by state code"),
) -> JSONResponse:
    """
    Get actual coverage data based on real flight positions.

    Returns:
    - Coverage polygons (convex hull of all flight positions per operator)
    - Origin/destination points (unique flight start/end locations)

    This uses real FR24 flight tracking data rather than theoretical range circles.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Build filter conditions
        filter_conditions = ""
        params: dict[str, Any] = {}

        if operator:
            filter_conditions += " AND f.operator ILIKE :operator"
            params["operator"] = f"%{operator}%"

        if state:
            filter_conditions += " AND f.state = :state"
            params["state"] = state.upper()

        # Query 1: Get coverage polygons per operator using PostGIS ST_ConvexHull
        # This creates a polygon boundary around all flight positions for each operator
        polygon_query = f"""
            WITH operator_positions AS (
                SELECT
                    f.operator,
                    p.latitude,
                    p.longitude
                FROM fr24_flight_positions p
                JOIN fr24_flight_logs l ON l.id = p.flight_log_id
                JOIN air_ambulance_fleet f ON f.n_number = l.n_number
                WHERE f.is_active = true
                    AND f.operator IS NOT NULL
                    {filter_conditions}
            ),
            operator_hulls AS (
                SELECT
                    operator,
                    COUNT(*) as position_count,
                    ST_AsGeoJSON(
                        ST_ConvexHull(
                            ST_Collect(
                                ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)
                            )
                        )
                    )::json as coverage_polygon
                FROM operator_positions
                GROUP BY operator
                HAVING COUNT(*) >= 10
            )
            SELECT
                operator,
                position_count,
                coverage_polygon
            FROM operator_hulls
            ORDER BY position_count DESC
        """

        polygon_rows = await db.hospitals.execute_query(polygon_query, params)

        coverage_polygons = []
        for row in polygon_rows:
            if row[2]:  # Has polygon data
                coverage_polygons.append(
                    {
                        "operator": row[0],
                        "position_count": row[1],
                        "polygon": row[2],  # GeoJSON polygon
                    }
                )

        # Query 2: Get unique origin/destination points
        # These are the first and last positions of each flight
        points_query = f"""
            WITH flight_endpoints AS (
                SELECT
                    l.id as flight_id,
                    f.operator,
                    f.n_number,
                    -- First position (origin)
                    FIRST_VALUE(p.latitude) OVER w_asc as origin_lat,
                    FIRST_VALUE(p.longitude) OVER w_asc as origin_lng,
                    -- Last position (destination)
                    FIRST_VALUE(p.latitude) OVER w_desc as dest_lat,
                    FIRST_VALUE(p.longitude) OVER w_desc as dest_lng
                FROM fr24_flight_positions p
                JOIN fr24_flight_logs l ON l.id = p.flight_log_id
                JOIN air_ambulance_fleet f ON f.n_number = l.n_number
                WHERE f.is_active = true
                    AND f.operator IS NOT NULL
                    {filter_conditions}
                WINDOW
                    w_asc AS (PARTITION BY l.id ORDER BY p.timestamp ASC),
                    w_desc AS (PARTITION BY l.id ORDER BY p.timestamp DESC)
            ),
            unique_endpoints AS (
                SELECT DISTINCT
                    operator,
                    origin_lat,
                    origin_lng,
                    dest_lat,
                    dest_lng
                FROM flight_endpoints
            ),
            all_points AS (
                -- Origins
                SELECT
                    operator,
                    origin_lat as lat,
                    origin_lng as lng,
                    'origin' as point_type
                FROM unique_endpoints
                UNION
                -- Destinations
                SELECT
                    operator,
                    dest_lat as lat,
                    dest_lng as lng,
                    'destination' as point_type
                FROM unique_endpoints
            ),
            clustered_points AS (
                -- Cluster nearby points (within ~0.01 degrees ≈ 1km)
                SELECT
                    operator,
                    ROUND(lat::numeric, 2) as lat,
                    ROUND(lng::numeric, 2) as lng,
                    COUNT(*) as flight_count,
                    bool_or(point_type = 'origin') as is_origin,
                    bool_or(point_type = 'destination') as is_destination
                FROM all_points
                GROUP BY operator, ROUND(lat::numeric, 2), ROUND(lng::numeric, 2)
            )
            SELECT
                operator,
                lat,
                lng,
                flight_count,
                is_origin,
                is_destination,
                CASE
                    WHEN is_origin AND is_destination THEN 'both'
                    WHEN is_origin THEN 'origin'
                    ELSE 'destination'
                END as location_type
            FROM clustered_points
            WHERE flight_count >= 2
            ORDER BY operator, flight_count DESC
        """

        points_rows = await db.hospitals.execute_query(points_query, params)

        # Group points by operator
        points_by_operator: dict[str, list] = {}
        for row in points_rows:
            op = row[0]
            if op not in points_by_operator:
                points_by_operator[op] = []
            points_by_operator[op].append(
                {
                    "latitude": float(row[1]),
                    "longitude": float(row[2]),
                    "flight_count": row[3],
                    "is_origin": row[4],
                    "is_destination": row[5],
                    "location_type": row[6],
                }
            )

        # Get operator summaries
        summary_query = f"""
            SELECT
                f.operator,
                COUNT(DISTINCT l.id) as total_flights,
                COUNT(DISTINCT f.n_number) as aircraft_count
            FROM air_ambulance_fleet f
            JOIN fr24_flight_logs l ON l.n_number = f.n_number
            WHERE f.is_active = true
                AND f.operator IS NOT NULL
                {filter_conditions}
            GROUP BY f.operator
            ORDER BY total_flights DESC
        """

        summary_rows = await db.hospitals.execute_query(summary_query, params)

        operator_summaries = []
        for row in summary_rows:
            op = row[0]
            operator_summaries.append(
                {
                    "operator": op,
                    "total_flights": row[1],
                    "aircraft_count": row[2],
                    "has_polygon": any(p["operator"] == op for p in coverage_polygons),
                    "location_count": len(points_by_operator.get(op, [])),
                }
            )

        # Query 3: Get flight routes when filtering by operator
        # Only return routes when a specific operator is selected (otherwise too much data)
        flight_routes = []
        if operator:
            routes_query = f"""
                SELECT
                    l.id as flight_id,
                    l.n_number,
                    l.departure_time,
                    l.route_geometry
                FROM fr24_flight_logs l
                JOIN air_ambulance_fleet f ON f.n_number = l.n_number
                WHERE f.is_active = true
                    AND l.route_geometry IS NOT NULL
                    {filter_conditions}
                ORDER BY l.departure_time DESC
                LIMIT 500
            """

            routes_rows = await db.hospitals.execute_query(routes_query, params)

            for row in routes_rows:
                if row[3]:  # Has route geometry
                    flight_routes.append(
                        {
                            "flight_id": row[0],
                            "n_number": row[1],
                            "departure_time": str(row[2]) if row[2] else None,
                            "route": row[3],  # GeoJSON LineString
                        }
                    )

        return JSONResponse(
            content={
                "coverage_polygons": coverage_polygons,
                "locations_by_operator": points_by_operator,
                "operator_summaries": operator_summaries,
                "flight_routes": flight_routes,
                "total_operators_with_coverage": len(coverage_polygons),
                "total_routes": len(flight_routes),
                "data_source": "FR24 flight tracking data",
            }
        )

    except Exception as e:
        logger.error(f"Error getting actual coverage: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/air-ambulance-fleet-summary")
async def get_air_ambulance_fleet_summary() -> JSONResponse:
    """
    Get summary statistics for the air ambulance fleet.

    Returns total aircraft, coverage by operator/state, and flight statistics.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Use FR24 repository methods if available
        if hasattr(db, "fr24"):
            summary = await db.fr24.get_fleet_summary()
            by_operator = await db.fr24.get_coverage_by_operator()
            by_state = await db.fr24.get_coverage_by_state()

            return JSONResponse(
                content={
                    "summary": summary,
                    "by_operator": by_operator,
                    "by_state": by_state,
                }
            )

        # Fallback: Direct query
        query = """
            SELECT
                COUNT(*) as total_aircraft,
                COUNT(*) FILTER (WHERE fr24_verified = true) as with_flight_data,
                COUNT(DISTINCT operator) as unique_operators,
                COUNT(DISTINCT state) as unique_states
            FROM air_ambulance_fleet
            WHERE is_active = true
        """
        rows = await db.hospitals.execute_query(query, {})
        row = rows[0] if rows else None

        return JSONResponse(
            content={
                "summary": {
                    "total_aircraft": row[0] if row else 0,
                    "with_flight_data": row[1] if row else 0,
                    "unique_operators": row[2] if row else 0,
                    "unique_states": row[3] if row else 0,
                }
            }
        )

    except Exception as e:
        logger.error(f"Error getting fleet summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =========== Healthcare Disparity Statistics ===========


@router.get("/disparities/stats")
async def get_disparity_stats(
    category: Optional[str] = Query(
        None,
        description="Filter by category (funding, life_expectancy, beds, insurance, distance, population, facilities)",
    ),
) -> JSONResponse:
    """
    Get healthcare disparity statistics.

    Returns statistics from authoritative sources comparing IHS/AI/AN populations
    to general US population. All data includes proper citations.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT id, category, metric_name, metric_label, value, unit,
                   population_group, comparison_group, year,
                   source_name, source_citation, source_url, notes, display_order
            FROM healthcare_disparity_stats
            WHERE is_active = true
        """
        params: dict[str, Any] = {}

        if category:
            query += " AND category = :category"
            params["category"] = category.lower()

        query += " ORDER BY category, display_order"

        rows = await db.hospitals.execute_query(query, params)

        stats = []
        for row in rows:
            stats.append(
                {
                    "id": row[0],
                    "category": row[1],
                    "metric_name": row[2],
                    "metric_label": row[3],
                    "value": float(row[4]) if row[4] else None,
                    "unit": row[5],
                    "population_group": row[6],
                    "comparison_group": row[7],
                    "year": row[8],
                    "source_name": row[9],
                    "source_citation": row[10],
                    "source_url": row[11],
                    "notes": row[12],
                    "display_order": row[13],
                }
            )

        # Group by category for convenience
        by_category: dict[str, list] = {}
        for stat in stats:
            cat = stat["category"]
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(stat)

        return JSONResponse(
            content={
                "total": len(stats),
                "stats": stats,
                "by_category": by_category,
            }
        )

    except Exception as e:
        logger.error(f"Error getting disparity stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/sources")
async def get_disparity_sources() -> JSONResponse:
    """
    Get all source citations for disparity statistics.

    Returns metadata for all sources used in the disparity dashboard,
    including URLs and descriptions.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT citation_key, source_name, source_type, publication_date,
                   url, description
            FROM healthcare_disparity_sources
            ORDER BY citation_key
        """
        rows = await db.hospitals.execute_query(query, {})

        sources = []
        for row in rows:
            sources.append(
                {
                    "citation_key": row[0],
                    "source_name": row[1],
                    "source_type": row[2],
                    "publication_date": str(row[3]) if row[3] else None,
                    "url": row[4],
                    "description": row[5],
                }
            )

        return JSONResponse(
            content={
                "total": len(sources),
                "sources": sources,
            }
        )

    except Exception as e:
        logger.error(f"Error getting disparity sources: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/funding-comparison")
async def get_funding_comparison() -> JSONResponse:
    """
    Get per capita funding comparison data for charts.

    Returns funding data formatted for bar chart visualization,
    showing IHS spending vs other federal healthcare programs.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT metric_label, value, population_group, source_citation, notes
            FROM healthcare_disparity_stats
            WHERE category = 'funding' AND is_active = true
            ORDER BY display_order
        """
        rows = await db.hospitals.execute_query(query, {})

        data = []
        for row in rows:
            data.append(
                {
                    "label": row[0],
                    "value": float(row[1]) if row[1] else 0,
                    "population_group": row[2],
                    "source": row[3],
                    "notes": row[4],
                    "is_ihs": "IHS" in row[0] or "Indian Health Service" in row[0],
                }
            )

        # Calculate comparison metrics
        ihs_value = next((d["value"] for d in data if d["is_ihs"]), 0)
        medicare_value = next((d["value"] for d in data if "Medicare" in d["label"]), 0)
        funding_gap_multiplier = (
            round(medicare_value / ihs_value, 1) if ihs_value > 0 else 0
        )

        return JSONResponse(
            content={
                "data": data,
                "ihs_per_capita": ihs_value,
                "medicare_per_capita": medicare_value,
                "funding_gap_multiplier": funding_gap_multiplier,
                "source_citation": "GAO-19-74R",
                "data_year": 2017,
            }
        )

    except Exception as e:
        logger.error(f"Error getting funding comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/life-expectancy")
async def get_life_expectancy_comparison() -> JSONResponse:
    """
    Get life expectancy comparison data for charts.

    Returns life expectancy by demographic group, formatted for
    lollipop/dot chart visualization.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT metric_label, value, population_group, source_citation, notes
            FROM healthcare_disparity_stats
            WHERE category = 'life_expectancy' AND is_active = true
            ORDER BY value DESC
        """
        rows = await db.hospitals.execute_query(query, {})

        data = []
        for row in rows:
            data.append(
                {
                    "label": row[0],
                    "value": float(row[1]) if row[1] else 0,
                    "population_group": row[2],
                    "source": row[3],
                    "notes": row[4],
                    "is_aian": row[2] == "AI/AN",
                }
            )

        # Calculate life expectancy gap
        aian_value = next((d["value"] for d in data if d["is_aian"]), 0)
        us_avg_value = next(
            (d["value"] for d in data if d["population_group"] == "US Average"), 0
        )
        life_expectancy_gap = round(us_avg_value - aian_value, 1)

        return JSONResponse(
            content={
                "data": data,
                "aian_life_expectancy": aian_value,
                "us_average_life_expectancy": us_avg_value,
                "life_expectancy_gap_years": life_expectancy_gap,
                "source_citation": "CDC-NVSS-2023",
                "data_year": 2023,
            }
        )

    except Exception as e:
        logger.error(f"Error getting life expectancy comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/hospital-beds")
async def get_hospital_beds_comparison() -> JSONResponse:
    """
    Get hospital beds per 1,000 population comparison.

    Returns bed density data formatted for pictogram/icon array visualization.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT metric_label, value, population_group, source_citation, notes
            FROM healthcare_disparity_stats
            WHERE category = 'beds' AND is_active = true
            ORDER BY value DESC
        """
        rows = await db.hospitals.execute_query(query, {})

        data = []
        for row in rows:
            data.append(
                {
                    "label": row[0],
                    "value": float(row[1]) if row[1] else 0,
                    "population_group": row[2],
                    "source": row[3],
                    "notes": row[4],
                    "is_navajo": row[2] == "Navajo Nation",
                }
            )

        # Calculate bed gap
        navajo_value = next((d["value"] for d in data if d["is_navajo"]), 0)
        az_value = next(
            (d["value"] for d in data if d["population_group"] == "Arizona"), 0
        )
        us_avg_value = next(
            (d["value"] for d in data if d["population_group"] == "US Average"), 0
        )
        bed_gap_vs_az = round(az_value / navajo_value, 1) if navajo_value > 0 else 0
        bed_gap_vs_us = round(us_avg_value / navajo_value, 1) if navajo_value > 0 else 0

        return JSONResponse(
            content={
                "data": data,
                "navajo_beds_per_1000": navajo_value,
                "arizona_beds_per_1000": az_value,
                "us_average_beds_per_1000": us_avg_value,
                "bed_gap_multiplier_vs_az": bed_gap_vs_az,
                "bed_gap_multiplier_vs_us": bed_gap_vs_us,
            }
        )

    except Exception as e:
        logger.error(f"Error getting hospital beds comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/insurance-coverage")
async def get_insurance_coverage_comparison() -> JSONResponse:
    """
    Get insurance coverage comparison data.

    Returns insurance rates formatted for stacked bar chart visualization.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT metric_label, value, population_group, source_citation, notes
            FROM healthcare_disparity_stats
            WHERE category = 'insurance' AND is_active = true
            ORDER BY display_order
        """
        rows = await db.hospitals.execute_query(query, {})

        # Organize data for stacked bar chart
        us_data = {"private": 0, "public": 0, "uninsured": 0}
        aian_data = {"private": 0, "public": 0, "uninsured": 0}

        raw_data = []
        for row in rows:
            item = {
                "label": row[0],
                "value": float(row[1]) if row[1] else 0,
                "population_group": row[2],
                "source": row[3],
                "notes": row[4],
            }
            raw_data.append(item)

            # Categorize for stacked chart
            if "US Average" in row[2]:
                if "Private" in row[0]:
                    us_data["private"] = item["value"]
                elif "Public" in row[0]:
                    us_data["public"] = item["value"]
                elif "Uninsured" in row[0]:
                    us_data["uninsured"] = item["value"]
            elif "AI/AN" in row[2]:
                if "Private" in row[0]:
                    aian_data["private"] = item["value"]
                elif "Public" in row[0]:
                    aian_data["public"] = item["value"]
                elif "Uninsured" in row[0]:
                    aian_data["uninsured"] = item["value"]

        # Calculate uninsured gap
        uninsured_gap_multiplier = (
            round(aian_data["uninsured"] / us_data["uninsured"], 1)
            if us_data["uninsured"] > 0
            else 0
        )

        return JSONResponse(
            content={
                "raw_data": raw_data,
                "us_coverage": us_data,
                "aian_coverage": aian_data,
                "uninsured_gap_multiplier": uninsured_gap_multiplier,
                "source_citation": "ACS-2024",
                "data_year": 2024,
            }
        )

    except Exception as e:
        logger.error(f"Error getting insurance coverage comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/distance-to-care")
async def get_distance_to_care_comparison() -> JSONResponse:
    """
    Get distance to nearest hospital comparison.

    Returns distance data by community type, formatted for visualization.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        query = """
            SELECT metric_label, value, population_group, source_citation, notes
            FROM healthcare_disparity_stats
            WHERE category = 'distance' AND is_active = true
            ORDER BY display_order
        """
        rows = await db.hospitals.execute_query(query, {})

        data = []
        for row in rows:
            data.append(
                {
                    "label": row[0],
                    "value": float(row[1]) if row[1] else 0,
                    "population_group": row[2],
                    "source": row[3],
                    "notes": row[4],
                }
            )

        # Calculate distance gap
        rural_value = next(
            (d["value"] for d in data if d["population_group"] == "Rural"), 0
        )
        urban_value = next(
            (d["value"] for d in data if d["population_group"] == "Urban"), 0
        )
        distance_gap_multiplier = (
            round(rural_value / urban_value, 1) if urban_value > 0 else 0
        )

        return JSONResponse(
            content={
                "data": data,
                "rural_distance_miles": rural_value,
                "urban_distance_miles": urban_value,
                "distance_gap_multiplier": distance_gap_multiplier,
                "source_citation": "Pew-2018",
                "data_year": 2018,
            }
        )

    except Exception as e:
        logger.error(f"Error getting distance to care comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/key-metrics")
async def get_key_disparity_metrics() -> JSONResponse:
    """
    Get key disparity metrics for dashboard header cards.

    Returns pre-calculated disparity gaps for the main visualization cards.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Get all stats to calculate key metrics
        query = """
            SELECT category, metric_name, value, population_group, source_citation
            FROM healthcare_disparity_stats
            WHERE is_active = true
        """
        rows = await db.hospitals.execute_query(query, {})

        # Build lookup dict
        stats: dict[str, float] = {}
        for row in rows:
            key = f"{row[0]}_{row[1]}"
            stats[key] = float(row[2]) if row[2] else 0

        # Calculate key disparity metrics
        # 1. Life expectancy gap
        aian_life_exp = stats.get("life_expectancy_life_exp_aian", 0)
        us_life_exp = stats.get("life_expectancy_life_exp_all_races", 0)
        life_expectancy_gap = round(us_life_exp - aian_life_exp, 1)

        # 2. Funding gap
        ihs_funding = stats.get("funding_per_capita_ihs", 0)
        medicare_funding = stats.get("funding_per_capita_medicare", 0)
        funding_gap_multiplier = (
            round(medicare_funding / ihs_funding, 1) if ihs_funding > 0 else 0
        )

        # 3. Hospital beds gap
        navajo_beds = stats.get("beds_beds_navajo", 0)
        az_beds = stats.get("beds_beds_arizona", 0)
        beds_gap_multiplier = round(az_beds / navajo_beds, 1) if navajo_beds > 0 else 0

        # 4. Uninsured gap
        aian_uninsured = stats.get("insurance_uninsured_aian", 0)
        us_uninsured = stats.get("insurance_uninsured_us", 0)
        uninsured_gap_multiplier = (
            round(aian_uninsured / us_uninsured, 1) if us_uninsured > 0 else 0
        )

        key_metrics = [
            {
                "title": "Life Expectancy Gap",
                "value": life_expectancy_gap,
                "unit": "years",
                "description": "AI/AN vs US Average",
                "source": "CDC",
                "comparison": f"{aian_life_exp} vs {us_life_exp} years",
                "severity": "high",
            },
            {
                "title": "Per Capita Funding Gap",
                "value": funding_gap_multiplier,
                "unit": "x less",
                "description": "IHS vs Medicare",
                "source": "GAO",
                "comparison": f"${int(ihs_funding):,} vs ${int(medicare_funding):,}",
                "severity": "high",
            },
            {
                "title": "Hospital Beds Gap",
                "value": beds_gap_multiplier,
                "unit": "x fewer",
                "description": "Navajo Nation vs Arizona",
                "source": "AZ DHS",
                "comparison": f"{navajo_beds} vs {az_beds} per 1,000",
                "severity": "high",
            },
            {
                "title": "Uninsured Rate Gap",
                "value": uninsured_gap_multiplier,
                "unit": "x higher",
                "description": "AI/AN vs US Average",
                "source": "ACS",
                "comparison": f"{aian_uninsured}% vs {us_uninsured}%",
                "severity": "high",
            },
        ]

        return JSONResponse(
            content={
                "metrics": key_metrics,
            }
        )

    except Exception as e:
        logger.error(f"Error getting key disparity metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/disparities/ihs-facility-density")
async def get_ihs_facility_density() -> JSONResponse:
    """
    Get IHS facility density by state from our hospital database.

    Calculates IHS facility counts and bed density per state,
    combining our database data with external population statistics.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Get IHS facility counts by state from our database
        query = """
            SELECT
                state,
                COUNT(*) as facility_count,
                COUNT(*) FILTER (WHERE type ILIKE '%Hospital%') as hospital_count,
                COUNT(*) FILTER (WHERE type NOT ILIKE '%Hospital%') as clinic_count,
                COALESCE(SUM(total_beds), 0) as total_beds
            FROM hospitals
            WHERE type ILIKE '%IHS%'
            GROUP BY state
            ORDER BY facility_count DESC
        """
        rows = await db.hospitals.execute_query(query, {})

        # Estimated AI/AN populations by state (from Census data)
        # This would ideally come from database but using estimates here
        aian_population_estimates = {
            "AZ": 316_000,
            "NM": 204_000,
            "MT": 68_000,
            "SD": 75_000,
            "OK": 387_000,
            "AK": 107_000,
            "CA": 445_000,
            "WA": 133_000,
        }

        state_data = []
        for row in rows:
            state = row[0]
            facility_count = row[1]
            hospital_count = row[2]
            clinic_count = row[3]
            total_beds = row[4]

            # Get estimated population
            est_population = aian_population_estimates.get(state, 50_000)

            # Calculate beds per 10,000 population
            beds_per_10k = (
                round((total_beds / est_population) * 10_000, 2)
                if est_population > 0
                else 0
            )

            state_data.append(
                {
                    "state": state,
                    "facility_count": facility_count,
                    "hospital_count": hospital_count,
                    "clinic_count": clinic_count,
                    "total_beds": total_beds,
                    "estimated_aian_population": est_population,
                    "beds_per_10k_population": beds_per_10k,
                }
            )

        # Summary statistics
        total_facilities = sum(d["facility_count"] for d in state_data)
        total_beds = sum(d["total_beds"] for d in state_data)
        total_hospitals = sum(d["hospital_count"] for d in state_data)

        return JSONResponse(
            content={
                "state_data": state_data,
                "summary": {
                    "total_facilities": total_facilities,
                    "total_hospitals": total_hospitals,
                    "total_beds": total_beds,
                    "states_with_ihs": len(state_data),
                },
                "data_source": "Our hospital database (CMS Hospital Compare + IHS data)",
            }
        )

    except Exception as e:
        logger.error(f"Error getting IHS facility density: {e}")
        raise HTTPException(status_code=500, detail=str(e))
