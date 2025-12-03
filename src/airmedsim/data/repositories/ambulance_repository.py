"""Ambulance provider repository for database operations."""

from typing import Any

from sqlalchemy import text

from .base import BaseRepository


class AmbulanceRepository(BaseRepository):
    """Repository for ambulance provider operations."""

    async def upsert_ambulance_provider(
        self,
        name: str,
        agency_type: str,
        base_hospital_id: str,
        total_vehicles: int = 1,
        **kwargs: Any,
    ) -> int:
        """
        Insert or update an ambulance provider.

        Args:
            name: Provider name
            agency_type: Type (BLS, ALS, CCT, Air)
            base_hospital_id: Base hospital CMS ID
            total_vehicles: Number of vehicles
            **kwargs: Additional optional fields (service_area_geom, avg_speed_kmh, etc.)

        Returns:
            Provider ID
        """
        async with self.engine.begin() as conn:
            query = text(
                """
                INSERT INTO ambulance_providers (
                    name, agency_type, base_hospital_id, total_vehicles,
                    available_vehicles, avg_speed_kmh, max_range_km,
                    operating_hours, contact_phone, contact_email, is_active
                ) VALUES (
                    :name, :agency_type, :base_hospital_id, :total_vehicles,
                    :available_vehicles, :avg_speed_kmh, :max_range_km,
                    :operating_hours, :contact_phone, :contact_email, :is_active
                )
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    agency_type = EXCLUDED.agency_type,
                    base_hospital_id = EXCLUDED.base_hospital_id,
                    total_vehicles = EXCLUDED.total_vehicles,
                    available_vehicles = EXCLUDED.available_vehicles,
                    avg_speed_kmh = EXCLUDED.avg_speed_kmh,
                    max_range_km = EXCLUDED.max_range_km,
                    operating_hours = EXCLUDED.operating_hours,
                    contact_phone = EXCLUDED.contact_phone,
                    contact_email = EXCLUDED.contact_email,
                    is_active = EXCLUDED.is_active,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
            """
            )

            result = await conn.execute(
                query,
                {
                    "name": name,
                    "agency_type": agency_type,
                    "base_hospital_id": base_hospital_id,
                    "total_vehicles": total_vehicles,
                    "available_vehicles": kwargs.get(
                        "available_vehicles", total_vehicles
                    ),
                    "avg_speed_kmh": kwargs.get("avg_speed_kmh", 80.0),
                    "max_range_km": kwargs.get("max_range_km"),
                    "operating_hours": kwargs.get("operating_hours", "24/7"),
                    "contact_phone": kwargs.get("contact_phone"),
                    "contact_email": kwargs.get("contact_email"),
                    "is_active": kwargs.get("is_active", True),
                },
            )
            row = result.fetchone()
            if row is None:
                raise RuntimeError(f"Failed to upsert ambulance provider: {name}")
            provider_id = int(row[0])
            self.logger.info(f"Upserted ambulance provider {provider_id}: {name}")
            return provider_id

    async def get_ambulance_providers(
        self, agency_type: str | None = None, is_active: bool = True
    ) -> list[dict[str, Any]]:
        """
        Get ambulance providers.

        Args:
            agency_type: Optional filter by type (BLS, ALS, CCT, Air)
            is_active: Only return active providers

        Returns:
            List of provider dictionaries
        """
        query = """
            SELECT id, name, agency_type, base_hospital_id, total_vehicles,
                   available_vehicles, avg_speed_kmh, max_range_km, operating_hours,
                   contact_phone, contact_email, is_active
            FROM ambulance_providers
            WHERE is_active = :is_active
        """
        params: dict[str, Any] = {"is_active": is_active}

        if agency_type:
            query += " AND agency_type = :agency_type"
            params["agency_type"] = agency_type

        rows = await self.execute_query(query, params)

        providers = []
        for row in rows:
            providers.append(
                {
                    "id": row[0],
                    "name": row[1],
                    "agency_type": row[2],
                    "base_hospital_id": row[3],
                    "total_vehicles": row[4],
                    "available_vehicles": row[5],
                    "avg_speed_kmh": row[6],
                    "max_range_km": row[7],
                    "operating_hours": row[8],
                    "contact_phone": row[9],
                    "contact_email": row[10],
                    "is_active": row[11],
                }
            )

        return providers
