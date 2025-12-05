"""Spatial repository for PostGIS-powered geographic queries.

This module provides spatial query capabilities using PostGIS functions.
All distances are in meters unless otherwise specified.
"""

from typing import Any

from .base import BaseRepository


class SpatialRepository(BaseRepository):
    """Repository for spatial/geographic database operations using PostGIS."""

    # Conversion constants
    METERS_PER_MILE = 1609.34
    METERS_PER_KM = 1000.0

    async def find_hospitals_within_distance(
        self,
        latitude: float,
        longitude: float,
        distance_miles: float,
        state: str | None = None,
        has_emergency: bool | None = None,
        min_beds: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Find all hospitals within a given distance of a point.

        Uses PostGIS ST_DWithin for efficient spatial indexing.

        Args:
            latitude: Center point latitude
            longitude: Center point longitude
            distance_miles: Search radius in miles
            state: Optional state filter (e.g., "MT", "AZ")
            has_emergency: Optional filter for emergency services
            min_beds: Optional minimum bed count filter

        Returns:
            List of hospital dicts with distance_miles included
        """
        distance_meters = distance_miles * self.METERS_PER_MILE

        query = """
            SELECT
                cms_id, name, address, city, state, zip_code, county, phone,
                type, ownership, has_emergency, rating, total_beds, trauma_level,
                latitude, longitude,
                ST_Distance(
                    location,
                    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
                ) / :meters_per_mile AS distance_miles
            FROM hospitals
            WHERE ST_DWithin(
                location,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :distance_meters
            )
        """
        params: dict[str, Any] = {
            "lat": latitude,
            "lon": longitude,
            "distance_meters": distance_meters,
            "meters_per_mile": self.METERS_PER_MILE,
        }

        # Add optional filters
        if state:
            query += " AND state = :state"
            params["state"] = state

        if has_emergency is not None:
            query += " AND has_emergency = :has_emergency"
            params["has_emergency"] = has_emergency

        if min_beds is not None:
            query += " AND total_beds >= :min_beds"
            params["min_beds"] = min_beds

        query += " ORDER BY distance_miles ASC"

        rows = await self.execute_query(query, params)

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
                    "distance_miles": row[16],
                }
            )

        self.logger.info(
            f"Found {len(hospitals)} hospitals within {distance_miles} miles "
            f"of ({latitude}, {longitude})"
        )
        return hospitals

    async def find_nearest_hospitals(
        self,
        latitude: float,
        longitude: float,
        limit: int = 5,
        state: str | None = None,
        has_emergency: bool | None = None,
        trauma_level: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Find the N nearest hospitals to a point.

        Uses PostGIS for efficient distance calculation with proper geodetic distance.

        Args:
            latitude: Point latitude
            longitude: Point longitude
            limit: Maximum number of results (default 5)
            state: Optional state filter
            has_emergency: Optional filter for emergency services
            trauma_level: Optional trauma level filter (e.g., "I", "II", "III")

        Returns:
            List of hospital dicts with distance_miles, ordered by distance
        """
        query = """
            SELECT
                cms_id, name, address, city, state, zip_code, county, phone,
                type, ownership, has_emergency, rating, total_beds, trauma_level,
                latitude, longitude,
                ST_Distance(
                    location,
                    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography
                ) / :meters_per_mile AS distance_miles
            FROM hospitals
            WHERE location IS NOT NULL
        """
        params: dict[str, Any] = {
            "lat": latitude,
            "lon": longitude,
            "meters_per_mile": self.METERS_PER_MILE,
        }

        if state:
            query += " AND state = :state"
            params["state"] = state

        if has_emergency is not None:
            query += " AND has_emergency = :has_emergency"
            params["has_emergency"] = has_emergency

        if trauma_level:
            query += " AND trauma_level = :trauma_level"
            params["trauma_level"] = trauma_level

        query += " ORDER BY location <-> ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)"
        query += " LIMIT :limit"
        params["limit"] = limit

        rows = await self.execute_query(query, params)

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
                    "distance_miles": row[16],
                }
            )

        return hospitals

    async def calculate_distance_miles(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> float:
        """
        Calculate geodetic distance between two points in miles.

        Uses PostGIS ST_Distance on GEOGRAPHY type for accurate Earth-surface distance.

        Args:
            lat1, lon1: First point coordinates
            lat2, lon2: Second point coordinates

        Returns:
            Distance in miles
        """
        query = """
            SELECT ST_Distance(
                ST_SetSRID(ST_MakePoint(:lon1, :lat1), 4326)::geography,
                ST_SetSRID(ST_MakePoint(:lon2, :lat2), 4326)::geography
            ) / :meters_per_mile AS distance_miles
        """
        params = {
            "lat1": lat1,
            "lon1": lon1,
            "lat2": lat2,
            "lon2": lon2,
            "meters_per_mile": self.METERS_PER_MILE,
        }

        result = await self.execute_scalar(query, params)
        return float(result) if result else 0.0

    async def find_coverage_gaps(
        self,
        min_lon: float,
        min_lat: float,
        max_lon: float,
        max_lat: float,
        coverage_radius_miles: float = 50.0,
        grid_size_miles: float = 10.0,
    ) -> list[dict[str, Any]]:
        """
        Find areas within a bounding box that are far from any hospital.

        Creates a grid of points and checks which are outside the coverage radius
        of all hospitals.

        Args:
            min_lon, min_lat: Southwest corner of bounding box
            max_lon, max_lat: Northeast corner of bounding box
            coverage_radius_miles: Distance defining "covered" area
            grid_size_miles: Resolution of the analysis grid

        Returns:
            List of point dicts representing coverage gaps with:
            - latitude, longitude: Gap center point
            - nearest_hospital_id: CMS ID of closest hospital
            - nearest_hospital_name: Name of closest hospital
            - distance_to_nearest_miles: Distance to nearest hospital
        """
        coverage_meters = coverage_radius_miles * self.METERS_PER_MILE

        query = """
            WITH grid_points AS (
                SELECT
                    x::float AS lon,
                    y::float AS lat
                FROM generate_series(:min_lon::float, :max_lon::float,
                    (:grid_size * :meters_per_mile / 111319.9)::float) AS x,
                     generate_series(:min_lat::float, :max_lat::float,
                    (:grid_size * :meters_per_mile / 111319.9)::float) AS y
            ),
            nearest AS (
                SELECT
                    g.lat,
                    g.lon,
                    h.cms_id AS nearest_hospital_id,
                    h.name AS nearest_hospital_name,
                    ST_Distance(
                        h.location,
                        ST_SetSRID(ST_MakePoint(g.lon, g.lat), 4326)::geography
                    ) / :meters_per_mile AS distance_miles,
                    ROW_NUMBER() OVER (
                        PARTITION BY g.lat, g.lon
                        ORDER BY h.location <-> ST_SetSRID(ST_MakePoint(g.lon, g.lat), 4326)
                    ) AS rn
                FROM grid_points g
                CROSS JOIN hospitals h
                WHERE h.location IS NOT NULL
            )
            SELECT
                lat AS latitude,
                lon AS longitude,
                nearest_hospital_id,
                nearest_hospital_name,
                distance_miles AS distance_to_nearest_miles
            FROM nearest
            WHERE rn = 1
            AND distance_miles > :coverage_radius
            ORDER BY distance_miles DESC
        """
        params = {
            "min_lon": min_lon,
            "min_lat": min_lat,
            "max_lon": max_lon,
            "max_lat": max_lat,
            "coverage_radius": coverage_radius_miles,
            "grid_size": grid_size_miles,
            "coverage_meters": coverage_meters,
            "meters_per_mile": self.METERS_PER_MILE,
        }

        rows = await self.execute_query(query, params)

        gaps = []
        for row in rows:
            gaps.append(
                {
                    "latitude": row[0],
                    "longitude": row[1],
                    "nearest_hospital_id": row[2],
                    "nearest_hospital_name": row[3],
                    "distance_to_nearest_miles": row[4],
                }
            )

        self.logger.info(
            f"Found {len(gaps)} coverage gaps (>{coverage_radius_miles} mi from hospital)"
        )
        return gaps

    async def get_hospital_coverage_stats(
        self,
        coverage_radius_miles: float = 50.0,
        state: str | None = None,
    ) -> dict[str, Any]:
        """
        Get statistics about hospital coverage in a state or region.

        Args:
            coverage_radius_miles: Radius defining covered area around each hospital
            state: Optional state filter (e.g., "MT")

        Returns:
            Dict with coverage statistics:
            - total_hospitals: Number of hospitals
            - total_coverage_area_sq_miles: Combined coverage area (with overlap)
            - hospitals_by_trauma_level: Count by trauma level
        """
        # coverage_meters can be used for future spatial calculations
        _coverage_meters = coverage_radius_miles * self.METERS_PER_MILE  # noqa: F841

        query = """
            SELECT
                COUNT(*) AS total_hospitals,
                COUNT(*) FILTER (WHERE trauma_level = 'I') AS trauma_level_1,
                COUNT(*) FILTER (WHERE trauma_level = 'II') AS trauma_level_2,
                COUNT(*) FILTER (WHERE trauma_level = 'III') AS trauma_level_3,
                COUNT(*) FILTER (WHERE has_emergency = true) AS with_emergency,
                AVG(total_beds) AS avg_beds
            FROM hospitals
            WHERE location IS NOT NULL
        """
        params: dict[str, Any] = {}

        if state:
            query = query.replace(
                "WHERE location IS NOT NULL",
                "WHERE location IS NOT NULL AND state = :state",
            )
            params["state"] = state

        rows = await self.execute_query(query, params)
        row = rows[0] if rows else None

        if not row:
            return {
                "total_hospitals": 0,
                "coverage_radius_miles": coverage_radius_miles,
                "hospitals_by_trauma_level": {},
                "with_emergency": 0,
                "avg_beds": 0,
            }

        return {
            "total_hospitals": row[0],
            "coverage_radius_miles": coverage_radius_miles,
            "hospitals_by_trauma_level": {
                "I": row[1],
                "II": row[2],
                "III": row[3],
            },
            "with_emergency": row[4],
            "avg_beds": float(row[5]) if row[5] else 0,
        }
