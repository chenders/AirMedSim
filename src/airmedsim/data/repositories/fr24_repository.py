"""FR24 repository for FlightRadar24 data operations."""

import json
from datetime import datetime
from typing import Any, Optional

import pandas as pd
from sqlalchemy import text

from .base import BaseRepository


class FR24Repository(BaseRepository):
    """Repository for FR24 flight tracking database operations."""

    # Fleet operations

    async def upsert_fleet(self, fleet_df: pd.DataFrame) -> int:
        """
        Insert or update air ambulance fleet records.

        Args:
            fleet_df: DataFrame with fleet data (from CSV)

        Returns:
            Number of aircraft upserted
        """
        aircraft_list = fleet_df.to_dict("records")

        async with self.engine.begin() as conn:
            for aircraft in aircraft_list:
                data = {
                    "n_number": str(aircraft.get("n_number", "")).strip().upper(),
                    "aircraft_type": str(aircraft.get("aircraft_type", "")),
                    "make": str(aircraft.get("make", "")),
                    "model": str(aircraft.get("model", "")),
                    "cruise_speed_kts": (
                        int(aircraft["cruise_speed_kts"])
                        if pd.notna(aircraft.get("cruise_speed_kts"))
                        else None
                    ),
                    "range_nm": (
                        int(aircraft["range_nm"])
                        if pd.notna(aircraft.get("range_nm"))
                        else None
                    ),
                    "patient_capacity": (
                        int(aircraft["patient_capacity"])
                        if pd.notna(aircraft.get("patient_capacity"))
                        else None
                    ),
                    "patient_type_limitations": str(
                        aircraft.get("patient_type_limitations", "")
                    ),
                    "base_location": str(aircraft.get("base_location", "")),
                    "city": str(aircraft.get("city", "")),
                    "state": str(aircraft.get("state", "")),
                    "operator": str(aircraft.get("operator", "")),
                    "parent_company": str(aircraft.get("parent_company", "")),
                    "hospitals_served": str(aircraft.get("hospitals_served", "")),
                    "callsign": str(aircraft.get("callsign", "")),
                    "year_manufactured": (
                        int(aircraft["year_manufactured"])
                        if pd.notna(aircraft.get("year_manufactured"))
                        else None
                    ),
                    "camts_accredited": bool(aircraft.get("camts_accredited", False)),
                    "notes": str(aircraft.get("notes", "")),
                }

                # Skip if no valid n_number
                if not data["n_number"]:
                    continue

                query = text(
                    """
                    INSERT INTO air_ambulance_fleet (
                        n_number, aircraft_type, make, model, cruise_speed_kts,
                        range_nm, patient_capacity, patient_type_limitations,
                        base_location, city, state, operator, parent_company,
                        hospitals_served, callsign, year_manufactured,
                        camts_accredited, notes, updated_at
                    ) VALUES (
                        :n_number, :aircraft_type, :make, :model, :cruise_speed_kts,
                        :range_nm, :patient_capacity, :patient_type_limitations,
                        :base_location, :city, :state, :operator, :parent_company,
                        :hospitals_served, :callsign, :year_manufactured,
                        :camts_accredited, :notes, CURRENT_TIMESTAMP
                    )
                    ON CONFLICT (n_number) DO UPDATE SET
                        aircraft_type = EXCLUDED.aircraft_type,
                        make = EXCLUDED.make,
                        model = EXCLUDED.model,
                        cruise_speed_kts = EXCLUDED.cruise_speed_kts,
                        range_nm = EXCLUDED.range_nm,
                        patient_capacity = EXCLUDED.patient_capacity,
                        patient_type_limitations = EXCLUDED.patient_type_limitations,
                        base_location = EXCLUDED.base_location,
                        city = EXCLUDED.city,
                        state = EXCLUDED.state,
                        operator = EXCLUDED.operator,
                        parent_company = EXCLUDED.parent_company,
                        hospitals_served = EXCLUDED.hospitals_served,
                        callsign = EXCLUDED.callsign,
                        year_manufactured = EXCLUDED.year_manufactured,
                        camts_accredited = EXCLUDED.camts_accredited,
                        notes = EXCLUDED.notes,
                        updated_at = CURRENT_TIMESTAMP
                    """
                )
                await conn.execute(query, data)

        self.logger.info(f"Upserted {len(aircraft_list)} aircraft to fleet")
        return len(aircraft_list)

    async def get_fleet(
        self,
        operator: Optional[str] = None,
        state: Optional[str] = None,
        is_active: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Get air ambulance fleet aircraft.

        Args:
            operator: Filter by operator name
            state: Filter by state code
            is_active: Filter by active status

        Returns:
            List of aircraft dictionaries
        """
        query = """
            SELECT id, n_number, aircraft_type, make, model, cruise_speed_kts,
                   range_nm, patient_capacity, base_location, city, state,
                   operator, parent_company, callsign, is_active
            FROM air_ambulance_fleet
            WHERE is_active = :is_active
        """
        params: dict[str, Any] = {"is_active": is_active}

        if operator:
            query += " AND operator = :operator"
            params["operator"] = operator

        if state:
            query += " AND state = :state"
            params["state"] = state

        query += " ORDER BY operator, n_number"

        rows = await self.execute_query(query, params)

        return [
            {
                "id": row[0],
                "n_number": row[1],
                "aircraft_type": row[2],
                "make": row[3],
                "model": row[4],
                "cruise_speed_kts": row[5],
                "range_nm": row[6],
                "patient_capacity": row[7],
                "base_location": row[8],
                "city": row[9],
                "state": row[10],
                "operator": row[11],
                "parent_company": row[12],
                "callsign": row[13],
                "is_active": row[14],
            }
            for row in rows
        ]

    async def get_fleet_registrations(
        self, operators: Optional[list[str]] = None
    ) -> list[str]:
        """
        Get list of N-numbers for fleet aircraft.

        Args:
            operators: Optional list of operators to filter

        Returns:
            List of N-numbers
        """
        query = "SELECT n_number FROM air_ambulance_fleet WHERE is_active = true"
        params: dict[str, Any] = {}

        if operators:
            placeholders = ", ".join([f":op{i}" for i in range(len(operators))])
            query += f" AND operator IN ({placeholders})"
            for i, op in enumerate(operators):
                params[f"op{i}"] = op

        query += " ORDER BY operator, n_number"

        rows = await self.execute_query(query, params)
        return [row[0] for row in rows]

    async def get_fleet_count(self) -> int:
        """Get total number of aircraft in fleet."""
        count = await self.execute_scalar(
            "SELECT COUNT(*) FROM air_ambulance_fleet WHERE is_active = true"
        )
        return int(count) if count is not None else 0

    # Flight discovery operations

    async def upsert_flight_discovery(
        self,
        fr24_id: str,
        n_number: str,
        callsign: Optional[str] = None,
        departure_time: Optional[datetime] = None,
        arrival_time: Optional[datetime] = None,
        origin_airport: Optional[str] = None,
        destination_airport: Optional[str] = None,
        flight_duration_minutes: Optional[float] = None,
    ) -> int:
        """
        Insert or update a flight discovery record.

        Returns:
            Discovery ID
        """
        query = text(
            """
            INSERT INTO fr24_flight_discoveries (
                fr24_id, n_number, callsign, departure_time, arrival_time,
                origin_airport, destination_airport, flight_duration_minutes,
                discovered_at, updated_at
            ) VALUES (
                :fr24_id, :n_number, :callsign, :departure_time, :arrival_time,
                :origin_airport, :destination_airport, :flight_duration_minutes,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (fr24_id) DO UPDATE SET
                callsign = COALESCE(EXCLUDED.callsign, fr24_flight_discoveries.callsign),
                departure_time = COALESCE(EXCLUDED.departure_time,
                    fr24_flight_discoveries.departure_time),
                arrival_time = COALESCE(EXCLUDED.arrival_time,
                    fr24_flight_discoveries.arrival_time),
                origin_airport = COALESCE(EXCLUDED.origin_airport,
                    fr24_flight_discoveries.origin_airport),
                destination_airport = COALESCE(EXCLUDED.destination_airport,
                    fr24_flight_discoveries.destination_airport),
                flight_duration_minutes = COALESCE(EXCLUDED.flight_duration_minutes,
                    fr24_flight_discoveries.flight_duration_minutes),
                updated_at = CURRENT_TIMESTAMP
            RETURNING id
            """
        )

        async with self.engine.begin() as conn:
            result = await conn.execute(
                query,
                {
                    "fr24_id": fr24_id,
                    "n_number": n_number,
                    "callsign": callsign,
                    "departure_time": departure_time,
                    "arrival_time": arrival_time,
                    "origin_airport": origin_airport,
                    "destination_airport": destination_airport,
                    "flight_duration_minutes": flight_duration_minutes,
                },
            )
            row = result.fetchone()
            return row[0] if row else 0

    async def get_pending_downloads(self, limit: int = 100) -> list[dict[str, Any]]:
        """
        Get flight discoveries that haven't had their tracks downloaded.

        Args:
            limit: Maximum number to return

        Returns:
            List of discovery dictionaries
        """
        query = """
            SELECT id, fr24_id, n_number, callsign, departure_time, arrival_time,
                   origin_airport, destination_airport, flight_duration_minutes
            FROM fr24_flight_discoveries
            WHERE track_downloaded = false
            ORDER BY departure_time DESC
            LIMIT :limit
        """

        rows = await self.execute_query(query, {"limit": limit})

        return [
            {
                "id": row[0],
                "fr24_id": row[1],
                "n_number": row[2],
                "callsign": row[3],
                "departure_time": row[4],
                "arrival_time": row[5],
                "origin_airport": row[6],
                "destination_airport": row[7],
                "flight_duration_minutes": row[8],
            }
            for row in rows
        ]

    async def mark_track_downloaded(
        self,
        fr24_id: str,
        positions_count: int,
        error: Optional[str] = None,
    ) -> None:
        """Mark a discovery as having its track downloaded (or failed)."""
        query = text(
            """
            UPDATE fr24_flight_discoveries
            SET track_downloaded = :downloaded,
                track_download_attempted_at = CURRENT_TIMESTAMP,
                track_download_error = :error,
                positions_count = :positions_count,
                updated_at = CURRENT_TIMESTAMP
            WHERE fr24_id = :fr24_id
            """
        )

        async with self.engine.begin() as conn:
            await conn.execute(
                query,
                {
                    "fr24_id": fr24_id,
                    "downloaded": error is None,
                    "error": error,
                    "positions_count": positions_count,
                },
            )

    # Flight log operations

    async def save_flight_log(
        self,
        fr24_id: str,
        n_number: str,
        departure_time: datetime,
        arrival_time: Optional[datetime] = None,
        flight_duration_minutes: Optional[float] = None,
        departure_airport: Optional[str] = None,
        arrival_airport: Optional[str] = None,
        callsign: Optional[str] = None,
        max_altitude_ft: Optional[int] = None,
        min_altitude_ft: Optional[int] = None,
        avg_altitude_ft: Optional[float] = None,
        total_distance_nm: Optional[float] = None,
        route_geometry: Optional[dict] = None,
        raw_data: Optional[dict] = None,
        positions: Optional[list[dict]] = None,
    ) -> int:
        """
        Save a complete flight log with positions.

        Returns:
            Flight log ID
        """
        # Insert flight log
        log_query = text(
            """
            INSERT INTO fr24_flight_logs (
                fr24_id, n_number, callsign, departure_time, arrival_time,
                flight_duration_minutes, departure_airport, arrival_airport,
                max_altitude_ft, min_altitude_ft, avg_altitude_ft,
                total_distance_nm, route_geometry, raw_data, updated_at
            ) VALUES (
                :fr24_id, :n_number, :callsign, :departure_time, :arrival_time,
                :flight_duration_minutes, :departure_airport, :arrival_airport,
                :max_altitude_ft, :min_altitude_ft, :avg_altitude_ft,
                :total_distance_nm, :route_geometry, :raw_data, CURRENT_TIMESTAMP
            )
            ON CONFLICT (fr24_id) DO UPDATE SET
                callsign = EXCLUDED.callsign,
                arrival_time = EXCLUDED.arrival_time,
                flight_duration_minutes = EXCLUDED.flight_duration_minutes,
                max_altitude_ft = EXCLUDED.max_altitude_ft,
                min_altitude_ft = EXCLUDED.min_altitude_ft,
                avg_altitude_ft = EXCLUDED.avg_altitude_ft,
                total_distance_nm = EXCLUDED.total_distance_nm,
                route_geometry = EXCLUDED.route_geometry,
                raw_data = EXCLUDED.raw_data,
                updated_at = CURRENT_TIMESTAMP
            RETURNING id
            """
        )

        async with self.engine.begin() as conn:
            result = await conn.execute(
                log_query,
                {
                    "fr24_id": fr24_id,
                    "n_number": n_number,
                    "callsign": callsign,
                    "departure_time": departure_time,
                    "arrival_time": arrival_time,
                    "flight_duration_minutes": flight_duration_minutes,
                    "departure_airport": departure_airport,
                    "arrival_airport": arrival_airport,
                    "max_altitude_ft": max_altitude_ft,
                    "min_altitude_ft": min_altitude_ft,
                    "avg_altitude_ft": avg_altitude_ft,
                    "total_distance_nm": total_distance_nm,
                    "route_geometry": (
                        json.dumps(route_geometry) if route_geometry else None
                    ),
                    "raw_data": json.dumps(raw_data) if raw_data else None,
                },
            )
            row = result.fetchone()
            flight_log_id = row[0] if row else 0

            # Insert positions
            if positions and flight_log_id:
                # Delete existing positions first
                await conn.execute(
                    text("DELETE FROM fr24_flight_positions WHERE flight_log_id = :id"),
                    {"id": flight_log_id},
                )

                for pos in positions:
                    pos_query = text(
                        """
                        INSERT INTO fr24_flight_positions (
                            flight_log_id, timestamp, latitude, longitude,
                            altitude_ft, ground_speed_kts, heading,
                            vertical_speed_fpm, on_ground
                        ) VALUES (
                            :flight_log_id, :timestamp, :latitude, :longitude,
                            :altitude_ft, :ground_speed_kts, :heading,
                            :vertical_speed_fpm, :on_ground
                        )
                        """
                    )
                    await conn.execute(
                        pos_query,
                        {
                            "flight_log_id": flight_log_id,
                            "timestamp": pos.get("timestamp"),
                            "latitude": pos.get("latitude"),
                            "longitude": pos.get("longitude"),
                            "altitude_ft": pos.get("altitude_ft"),
                            "ground_speed_kts": pos.get("ground_speed_kts"),
                            "heading": pos.get("heading"),
                            "vertical_speed_fpm": pos.get("vertical_speed_fpm"),
                            "on_ground": pos.get("on_ground", False),
                        },
                    )

            return flight_log_id

    async def get_flights_by_aircraft(
        self,
        n_number: str,
        days: int = 30,
    ) -> list[dict[str, Any]]:
        """
        Get recent flights for an aircraft.

        Args:
            n_number: Aircraft registration
            days: Number of days to look back

        Returns:
            List of flight dictionaries
        """
        query = (
            """
            SELECT id, fr24_id, n_number, callsign, departure_time, arrival_time,
                   flight_duration_minutes, departure_airport, arrival_airport,
                   max_altitude_ft, total_distance_nm
            FROM fr24_flight_logs
            WHERE n_number = :n_number
              AND departure_time > NOW() - INTERVAL '%s days'
            ORDER BY departure_time DESC
        """
            % days
        )

        rows = await self.execute_query(query, {"n_number": n_number})

        return [
            {
                "id": row[0],
                "fr24_id": row[1],
                "n_number": row[2],
                "callsign": row[3],
                "departure_time": row[4],
                "arrival_time": row[5],
                "flight_duration_minutes": row[6],
                "departure_airport": row[7],
                "arrival_airport": row[8],
                "max_altitude_ft": row[9],
                "total_distance_nm": row[10],
            }
            for row in rows
        ]

    async def get_flight_positions(self, flight_log_id: int) -> list[dict[str, Any]]:
        """
        Get all positions for a flight.

        Args:
            flight_log_id: Flight log ID

        Returns:
            List of position dictionaries
        """
        query = """
            SELECT id, timestamp, latitude, longitude, altitude_ft,
                   ground_speed_kts, heading, vertical_speed_fpm, on_ground
            FROM fr24_flight_positions
            WHERE flight_log_id = :flight_log_id
            ORDER BY timestamp
        """

        rows = await self.execute_query(query, {"flight_log_id": flight_log_id})

        return [
            {
                "id": row[0],
                "timestamp": row[1],
                "latitude": row[2],
                "longitude": row[3],
                "altitude_ft": row[4],
                "ground_speed_kts": row[5],
                "heading": row[6],
                "vertical_speed_fpm": row[7],
                "on_ground": row[8],
            }
            for row in rows
        ]

    async def get_flight_log_count(self) -> int:
        """Get total number of flight logs."""
        count = await self.execute_scalar("SELECT COUNT(*) FROM fr24_flight_logs")
        return int(count) if count is not None else 0

    async def get_positions_count(self) -> int:
        """Get total number of positions."""
        count = await self.execute_scalar("SELECT COUNT(*) FROM fr24_flight_positions")
        return int(count) if count is not None else 0

    async def get_sync_stats(self) -> dict[str, Any]:
        """Get synchronization statistics."""
        fleet_count = await self.get_fleet_count()
        discoveries = await self.execute_scalar(
            "SELECT COUNT(*) FROM fr24_flight_discoveries"
        )
        downloaded = await self.execute_scalar(
            "SELECT COUNT(*) FROM fr24_flight_discoveries WHERE track_downloaded = true"
        )
        pending = await self.execute_scalar(
            "SELECT COUNT(*) FROM fr24_flight_discoveries WHERE track_downloaded = false"
        )
        flight_logs = await self.get_flight_log_count()
        positions = await self.get_positions_count()

        return {
            "fleet_aircraft": fleet_count,
            "total_discoveries": int(discoveries) if discoveries else 0,
            "tracks_downloaded": int(downloaded) if downloaded else 0,
            "pending_downloads": int(pending) if pending else 0,
            "total_flight_logs": flight_logs,
            "total_positions": positions,
        }
