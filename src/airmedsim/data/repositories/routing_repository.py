"""Routing repository for distance matrix operations."""

import json
from typing import Any

from sqlalchemy import text

from .base import BaseRepository


class RoutingRepository(BaseRepository):
    """Repository for distance matrix and routing data."""

    async def upsert_distance_matrix(
        self,
        from_id: str,
        to_id: str,
        distance_km: float,
        duration_minutes: float,
        route_geometry: dict[str, Any] | None = None,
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
        geometry_json = json.dumps(route_geometry) if route_geometry else None

        async with self.engine.begin() as conn:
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

    async def get_distance(self, from_id: str, to_id: str) -> dict[str, Any] | None:
        """
        Get distance and duration between two hospitals.

        Args:
            from_id: Origin hospital CMS ID
            to_id: Destination hospital CMS ID

        Returns:
            Dictionary with distance_km and duration_minutes, or None if not found
        """
        query = """
            SELECT distance_km, duration_minutes, route_geometry
            FROM distance_matrix
            WHERE from_hospital_id = :from_id AND to_hospital_id = :to_id
        """

        rows = await self.execute_query(query, {"from_id": from_id, "to_id": to_id})

        if rows:
            row = rows[0]
            return {
                "distance_km": row[0],
                "duration_minutes": row[1],
                "route_geometry": row[2],
            }
        return None

    async def get_all_distances(self) -> dict[str, dict[str, dict[str, float]]]:
        """
        Get entire distance matrix as nested dict.

        Returns:
            Nested dict: {from_id: {to_id: {"distance_km": ..., "duration_minutes": ...}}}
        """
        query = """
            SELECT from_hospital_id, to_hospital_id, distance_km, duration_minutes
            FROM distance_matrix
            ORDER BY from_hospital_id, to_hospital_id
        """

        rows = await self.execute_query(query)

        matrix: dict[str, dict[str, dict[str, float]]] = {}
        for row in rows:
            from_id, to_id, distance_km, duration_minutes = row
            if from_id not in matrix:
                matrix[from_id] = {}
            matrix[from_id][to_id] = {
                "distance_km": distance_km,
                "duration_minutes": duration_minutes,
            }

        self.logger.info(f"Retrieved distance matrix with {len(rows)} entries")
        return matrix

    async def get_distance_matrix_count(self) -> int:
        """Get total number of precomputed routes."""
        count = await self.execute_scalar("SELECT COUNT(*) FROM distance_matrix")
        return int(count) if count is not None else 0
