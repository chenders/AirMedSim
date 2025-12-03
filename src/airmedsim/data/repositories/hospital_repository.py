"""Hospital repository for database operations."""

from typing import Any

import pandas as pd
from sqlalchemy import text

from .base import BaseRepository


class HospitalRepository(BaseRepository):
    """Repository for hospital-related database operations."""

    async def upsert_hospitals(self, hospitals_df: pd.DataFrame) -> int:
        """
        Insert or update hospital records in database.

        Args:
            hospitals_df: DataFrame with hospital data

        Returns:
            Number of hospitals upserted
        """
        hospitals = hospitals_df.to_dict("records")

        async with self.engine.begin() as conn:
            for hospital in hospitals:
                hospital_data = {
                    "cms_id": str(hospital["cms_id"]),
                    "name": str(hospital["name"]),
                    "address": str(hospital.get("address", "")),
                    "city": str(hospital.get("city", "")),
                    "state": str(hospital.get("state", "")),
                    "zip_code": str(hospital.get("zip_code", "")),
                    "county": str(hospital.get("county", "")),
                    "phone": str(hospital.get("phone", "")),
                    "type": str(hospital.get("type", "")),
                    "ownership": str(hospital.get("ownership", "")),
                    "has_emergency": bool(hospital.get("has_emergency", True)),
                    "rating": (
                        float(hospital["rating"])
                        if pd.notna(hospital.get("rating"))
                        else None
                    ),
                    "total_beds": int(hospital["total_beds"]),
                    "trauma_level": (
                        str(hospital.get("trauma_level", ""))
                        if pd.notna(hospital.get("trauma_level"))
                        else None
                    ),
                    "latitude": float(hospital["latitude"]),
                    "longitude": float(hospital["longitude"]),
                }

                query = text(
                    """
                    INSERT INTO hospitals (
                        cms_id, name, address, city, state, zip_code, county, phone,
                        type, ownership, has_emergency, rating, total_beds, trauma_level,
                        latitude, longitude, updated_at
                    ) VALUES (
                        :cms_id, :name, :address, :city, :state, :zip_code, :county, :phone,
                        :type, :ownership, :has_emergency, :rating, :total_beds, :trauma_level,
                        :latitude, :longitude, CURRENT_TIMESTAMP
                    )
                    ON CONFLICT (cms_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        address = EXCLUDED.address,
                        city = EXCLUDED.city,
                        state = EXCLUDED.state,
                        zip_code = EXCLUDED.zip_code,
                        county = EXCLUDED.county,
                        phone = EXCLUDED.phone,
                        type = EXCLUDED.type,
                        ownership = EXCLUDED.ownership,
                        has_emergency = EXCLUDED.has_emergency,
                        rating = EXCLUDED.rating,
                        total_beds = EXCLUDED.total_beds,
                        trauma_level = EXCLUDED.trauma_level,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        updated_at = CURRENT_TIMESTAMP
                """
                )

                await conn.execute(query, hospital_data)

        self.logger.info(f"Upserted {len(hospitals)} hospitals to database")
        return len(hospitals)

    async def get_hospitals(self, state: str | None = None) -> list[dict[str, Any]]:
        """
        Retrieve hospitals from database.

        Args:
            state: Optional state filter (e.g., "MT")

        Returns:
            List of hospital dictionaries
        """
        query = """
            SELECT cms_id, name, address, city, state, zip_code, county, phone,
                   type, ownership, has_emergency, rating, total_beds, trauma_level,
                   latitude, longitude
            FROM hospitals
        """
        params: dict[str, Any] = {}

        if state:
            query += " WHERE state = :state"
            params["state"] = state

        query += " ORDER BY name"

        rows = await self.execute_query(query, params)

        hospitals = []
        for row in rows:
            hospitals.append(
                {
                    "id": row[0],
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

        self.logger.info(f"Retrieved {len(hospitals)} hospitals from database")
        return hospitals

    async def get_hospital_count(self) -> int:
        """Get total number of hospitals in database."""
        count = await self.execute_scalar("SELECT COUNT(*) FROM hospitals")
        return int(count) if count is not None else 0

    async def get_hospital_utilization(
        self, state: str | None = None
    ) -> list[dict[str, Any]]:
        """
        Get hospital utilization metrics from materialized view.

        Args:
            state: Optional state filter

        Returns:
            List of utilization dictionaries
        """
        query = """
            SELECT cms_id, name, city, state, trauma_level,
                   transfers_from, transfers_to, avg_wait_time_minutes,
                   simulation_runs_involved
            FROM mv_hospital_utilization
        """
        params: dict[str, Any] = {}

        if state:
            query += " WHERE state = :state"
            params["state"] = state

        rows = await self.execute_query(query, params)

        utilization = []
        for row in rows:
            utilization.append(
                {
                    "cms_id": row[0],
                    "name": row[1],
                    "city": row[2],
                    "state": row[3],
                    "trauma_level": row[4],
                    "transfers_from": row[5],
                    "transfers_to": row[6],
                    "avg_wait_time_minutes": row[7],
                    "simulation_runs_involved": row[8],
                }
            )

        return utilization
