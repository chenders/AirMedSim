"""FR24 repository for FlightRadar24 data operations."""

import json
import re
from datetime import datetime
from typing import Any, Optional

import pandas as pd
from sqlalchemy import text

from .base import BaseRepository


def clean_string(value: Any, max_length: Optional[int] = None) -> str:
    """
    Clean a string value, handling NaN and None.

    Returns empty string for NaN/None/nan values.
    Optionally truncates to max_length.
    """
    if pd.isna(value):
        return ""
    s = str(value).strip()
    if s.lower() == "nan":
        return ""
    if max_length and len(s) > max_length:
        return s[:max_length]
    return s


def parse_int_or_range(value: Any) -> Optional[int]:
    """
    Parse an integer value that may be a range like "1-2".

    Returns the maximum value if a range, or None if invalid.
    """
    if pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    s = str(value).strip()
    if not s:
        return None
    # Handle ranges like "1-2" - take the max
    if "-" in s:
        parts = s.split("-")
        try:
            return max(int(p.strip()) for p in parts if p.strip())
        except ValueError:
            return None
    # Try direct int conversion
    try:
        return int(s)
    except ValueError:
        # Try to extract first number
        match = re.search(r"\d+", s)
        return int(match.group()) if match else None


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
                    "n_number": clean_string(aircraft.get("n_number"), 10).upper(),
                    "aircraft_type": clean_string(aircraft.get("aircraft_type"), 50),
                    "make": clean_string(aircraft.get("make"), 100),
                    "model": clean_string(aircraft.get("model"), 100),
                    "cruise_speed_kts": parse_int_or_range(
                        aircraft.get("cruise_speed_kts")
                    ),
                    "range_nm": parse_int_or_range(aircraft.get("range_nm")),
                    "patient_capacity": parse_int_or_range(
                        aircraft.get("patient_capacity")
                    ),
                    "patient_type_limitations": clean_string(
                        aircraft.get("patient_type_limitations"), 100
                    ),
                    "base_location": clean_string(aircraft.get("base_location")),
                    "city": clean_string(aircraft.get("city"), 100),
                    "state": clean_string(aircraft.get("state"), 2),
                    "operator": clean_string(aircraft.get("operator"), 200),
                    "parent_company": clean_string(aircraft.get("parent_company"), 200),
                    "hospitals_served": clean_string(aircraft.get("hospitals_served")),
                    "callsign": clean_string(aircraft.get("callsign"), 50),
                    "year_manufactured": parse_int_or_range(
                        aircraft.get("year_manufactured")
                    ),
                    "camts_accredited": bool(aircraft.get("camts_accredited", False)),
                    "notes": clean_string(aircraft.get("notes")),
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

    async def get_fleet_by_priority(
        self,
        operators: Optional[list[str]] = None,
        limit: int = 100,
        min_priority: int = 0,
        exclude_recently_synced_hours: int = 24,
    ) -> list[dict[str, Any]]:
        """
        Get aircraft sorted by priority score for backfill processing.

        Args:
            operators: Optional list of operators to filter
            limit: Maximum number of aircraft to return
            min_priority: Minimum priority score (skip lower)
            exclude_recently_synced_hours: Skip aircraft synced within this many hours

        Returns:
            List of aircraft dictionaries sorted by priority (highest first)
        """
        query = """
            SELECT n_number, operator, aircraft_type, make, model,
                   year_manufactured, priority_score, last_flight_date,
                   flights_found, last_sync_attempt, sync_attempts, empty_sync_count
            FROM air_ambulance_fleet
            WHERE is_active = true
              AND priority_score >= :min_priority
        """
        params: dict[str, Any] = {"min_priority": min_priority}

        if exclude_recently_synced_hours > 0:
            query += (
                """
              AND (last_sync_attempt IS NULL
                   OR last_sync_attempt < NOW() - INTERVAL '%s hours')
            """
                % exclude_recently_synced_hours
            )

        if operators:
            placeholders = ", ".join([f":op{i}" for i in range(len(operators))])
            query += f" AND operator IN ({placeholders})"
            for i, op in enumerate(operators):
                params[f"op{i}"] = op

        # Sort by priority DESC, then prefer aircraft never synced, then oldest sync
        query += """
            ORDER BY priority_score DESC,
                     last_sync_attempt ASC NULLS FIRST
            LIMIT :limit
        """
        params["limit"] = limit

        rows = await self.execute_query(query, params)

        return [
            {
                "n_number": row[0],
                "operator": row[1],
                "aircraft_type": row[2],
                "make": row[3],
                "model": row[4],
                "year_manufactured": row[5],
                "priority_score": row[6],
                "last_flight_date": row[7],
                "flights_found": row[8],
                "last_sync_attempt": row[9],
                "sync_attempts": row[10],
                "empty_sync_count": row[11],
            }
            for row in rows
        ]

    async def update_aircraft_sync_status(
        self,
        n_number: str,
        flights_found_in_sync: int,
        most_recent_flight: Optional[datetime] = None,
    ) -> int:
        """
        Update aircraft priority and sync tracking after a sync attempt.

        Args:
            n_number: Aircraft registration
            flights_found_in_sync: Number of flights discovered in this sync
            most_recent_flight: Most recent flight departure time found

        Returns:
            New priority score
        """
        # First get current state
        current = await self.execute_query(
            """
            SELECT priority_score, flights_found, empty_sync_count
            FROM air_ambulance_fleet
            WHERE n_number = :n_number
            """,
            {"n_number": n_number},
        )

        if not current:
            return 0

        current_priority = current[0][0]
        total_flights = current[0][1] + flights_found_in_sync
        empty_count = current[0][2]

        # Calculate new priority
        if flights_found_in_sync > 0:
            # Found flights - boost priority
            score_boost = min(30, flights_found_in_sync * 5)

            if most_recent_flight:
                days_ago = (
                    datetime.now(most_recent_flight.tzinfo) - most_recent_flight
                ).days
                if days_ago < 7:
                    score_boost += 20
                elif days_ago < 30:
                    score_boost += 10
                elif days_ago < 90:
                    score_boost += 5

            new_priority = min(100, current_priority + score_boost)
            new_empty_count = 0  # Reset empty count
        else:
            # No flights found - reduce priority
            new_priority = max(0, current_priority - 10)
            new_empty_count = empty_count + 1

        # Determine fr24_verified status
        # True if we found flights (now or previously), False if checked but no data
        fr24_verified = total_flights > 0

        # Update the record
        update_query = text(
            """
            UPDATE air_ambulance_fleet
            SET priority_score = :priority,
                flights_found = :total_flights,
                last_sync_attempt = CURRENT_TIMESTAMP,
                sync_attempts = sync_attempts + 1,
                empty_sync_count = :empty_count,
                last_flight_date = COALESCE(:most_recent, last_flight_date),
                fr24_verified = :fr24_verified,
                updated_at = CURRENT_TIMESTAMP
            WHERE n_number = :n_number
            """
        )

        async with self.engine.begin() as conn:
            await conn.execute(
                update_query,
                {
                    "n_number": n_number,
                    "priority": new_priority,
                    "total_flights": total_flights,
                    "empty_count": new_empty_count,
                    "most_recent": most_recent_flight,
                    "fr24_verified": fr24_verified,
                },
            )

        self.logger.info(
            f"Updated {n_number}: priority {current_priority} -> {new_priority}, "
            f"flights +{flights_found_in_sync} (total: {total_flights})"
        )

        return new_priority

    async def recalculate_all_priorities(self) -> dict[str, int]:
        """
        Recalculate priority scores for all aircraft based on their sync history.

        Returns:
            Dictionary mapping n_number to new priority score
        """
        results: dict[str, int] = {}

        # Get all aircraft with their current stats
        aircraft = await self.execute_query(
            """
            SELECT n_number, year_manufactured, camts_accredited,
                   operator, flights_found, last_flight_date, empty_sync_count
            FROM air_ambulance_fleet
            WHERE is_active = true
            """,
            {},
        )

        for row in aircraft:
            n_number = row[0]
            year = row[1]
            camts = row[2]
            operator = row[3].lower() if row[3] else ""
            flights_found = row[4] or 0
            last_flight = row[5]
            empty_count = row[6] or 0

            # Base score from year
            if year:
                if year >= 2020:
                    score = 70
                elif year >= 2015:
                    score = 65
                elif year >= 2010:
                    score = 60
                elif year >= 2000:
                    score = 55
                elif year >= 1990:
                    score = 45
                else:
                    score = 30
            else:
                score = 50

            # CAMTS bonus
            if camts:
                score += 10

            # Operator bonus
            if "air methods" in operator or "phi" in operator:
                score += 5
            elif "air evac" in operator:
                score += 3

            # Adjust based on sync history
            if flights_found > 0:
                score += min(20, flights_found)  # Up to +20 for found flights
                if last_flight:
                    days_ago = (datetime.now(last_flight.tzinfo) - last_flight).days
                    if days_ago < 30:
                        score += 15
                    elif days_ago < 90:
                        score += 10
                    elif days_ago < 180:
                        score += 5
            elif empty_count > 0:
                score -= min(30, empty_count * 10)  # Penalty for empty syncs

            score = max(0, min(100, score))
            results[n_number] = score

        # Batch update
        async with self.engine.begin() as conn:
            for n_number, score in results.items():
                await conn.execute(
                    text(
                        """
                        UPDATE air_ambulance_fleet
                        SET priority_score = :score, updated_at = CURRENT_TIMESTAMP
                        WHERE n_number = :n_number
                        """
                    ),
                    {"n_number": n_number, "score": score},
                )

        self.logger.info(f"Recalculated priorities for {len(results)} aircraft")
        return results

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
        query = """
            SELECT id, fr24_id, n_number, callsign, departure_time, arrival_time,
                   flight_duration_minutes, departure_airport, arrival_airport,
                   max_altitude_ft, total_distance_nm
            FROM fr24_flight_logs
            WHERE n_number = :n_number
              AND departure_time > NOW() - make_interval(days => :days)
            ORDER BY departure_time DESC
        """

        rows = await self.execute_query(query, {"n_number": n_number, "days": days})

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

    # Analytics methods

    async def get_all_flight_logs(
        self,
        min_positions: int = 10,
        limit: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """
        Get all flight logs for analytics, optionally filtered by position count.

        Args:
            min_positions: Minimum number of positions required
            limit: Maximum number of flights to return

        Returns:
            List of flight log dictionaries with aircraft info
        """
        query = """
            SELECT fl.id, fl.fr24_id, fl.n_number, fl.callsign,
                   fl.departure_time, fl.arrival_time, fl.flight_duration_minutes,
                   fl.departure_airport, fl.arrival_airport,
                   fl.max_altitude_ft, fl.min_altitude_ft, fl.avg_altitude_ft,
                   fl.total_distance_nm,
                   af.aircraft_type, af.make, af.model, af.operator,
                   (SELECT COUNT(*) FROM fr24_flight_positions fp
                    WHERE fp.flight_log_id = fl.id) as position_count
            FROM fr24_flight_logs fl
            LEFT JOIN air_ambulance_fleet af ON fl.n_number = af.n_number
        """

        params: dict[str, Any] = {}

        if min_positions > 0:
            query += """
            WHERE (SELECT COUNT(*) FROM fr24_flight_positions fp
                   WHERE fp.flight_log_id = fl.id) >= :min_positions
            """
            params["min_positions"] = min_positions

        query += " ORDER BY fl.departure_time DESC"

        if limit:
            query += " LIMIT :limit"
            params["limit"] = limit

        rows = await self.execute_query(query, params)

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
                "min_altitude_ft": row[10],
                "avg_altitude_ft": row[11],
                "total_distance_nm": row[12],
                "aircraft_type": row[13],
                "make": row[14],
                "model": row[15],
                "operator": row[16],
                "position_count": row[17],
            }
            for row in rows
        ]

    async def get_fleet_aircraft_types(self) -> dict[str, str]:
        """
        Get mapping of N-number to aircraft type.

        Returns:
            Dictionary mapping n_number to aircraft_type
        """
        query = """
            SELECT n_number, aircraft_type
            FROM air_ambulance_fleet
            WHERE is_active = true AND aircraft_type IS NOT NULL
        """

        rows = await self.execute_query(query, {})
        return {row[0]: row[1] for row in rows}

    # ========== Analytics Methods for Visualization ==========

    async def get_fleet_summary(self) -> dict[str, Any]:
        """Get fleet summary statistics."""
        total_aircraft = await self.execute_scalar(
            "SELECT COUNT(*) FROM air_ambulance_fleet WHERE is_active = true"
        )
        with_fr24_data = await self.execute_scalar(
            "SELECT COUNT(*) FROM air_ambulance_fleet WHERE fr24_verified = true"
        )
        total_flights = await self.execute_scalar(
            "SELECT COUNT(*) FROM fr24_flight_logs"
        )
        total_discoveries = await self.execute_scalar(
            "SELECT COUNT(*) FROM fr24_flight_discoveries"
        )
        total_positions = await self.execute_scalar(
            "SELECT COUNT(*) FROM fr24_flight_positions"
        )
        pending_downloads = await self.execute_scalar(
            "SELECT COUNT(*) FROM fr24_flight_discoveries WHERE track_downloaded = false"
        )

        total = int(total_aircraft) if total_aircraft else 0
        with_data = int(with_fr24_data) if with_fr24_data else 0
        coverage_pct = round((with_data / total * 100), 1) if total > 0 else 0

        return {
            "total_aircraft": total,
            "with_fr24_data": with_data,
            "coverage_pct": coverage_pct,
            "total_flights": int(total_flights) if total_flights else 0,
            "total_discoveries": int(total_discoveries) if total_discoveries else 0,
            "total_positions": int(total_positions) if total_positions else 0,
            "pending_downloads": int(pending_downloads) if pending_downloads else 0,
        }

    async def get_coverage_by_operator(self) -> list[dict[str, Any]]:
        """Get FR24 coverage statistics grouped by operator."""
        query = """
            SELECT
                COALESCE(f.operator, 'Unknown') as operator,
                COUNT(DISTINCT f.n_number) as aircraft_count,
                SUM(CASE WHEN f.fr24_verified = TRUE THEN 1 ELSE 0 END) as with_data,
                ROUND(SUM(CASE WHEN f.fr24_verified = TRUE THEN 1 ELSE 0 END) * 100.0
                    / COUNT(*), 1) as coverage_pct,
                COALESCE(
                    (SELECT COUNT(*) FROM fr24_flight_logs l
                     WHERE l.n_number IN (
                        SELECT n_number FROM air_ambulance_fleet
                        WHERE operator = f.operator
                     )), 0
                ) as flights
            FROM air_ambulance_fleet f
            WHERE f.is_active = true
            GROUP BY f.operator
            ORDER BY COUNT(*) DESC
        """
        rows = await self.execute_query(query, {})
        return [
            {
                "operator": row[0],
                "aircraft_count": row[1],
                "with_data": row[2],
                "coverage_pct": float(row[3]) if row[3] else 0,
                "flights": row[4],
            }
            for row in rows
        ]

    async def get_coverage_by_state(self) -> list[dict[str, Any]]:
        """Get FR24 coverage statistics grouped by state."""
        query = """
            SELECT
                COALESCE(f.state, 'Unknown') as state,
                COUNT(DISTINCT f.n_number) as aircraft_count,
                SUM(CASE WHEN f.fr24_verified = TRUE THEN 1 ELSE 0 END) as with_data,
                ROUND(SUM(CASE WHEN f.fr24_verified = TRUE THEN 1 ELSE 0 END) * 100.0
                    / COUNT(*), 1) as coverage_pct,
                COALESCE(
                    (SELECT COUNT(*) FROM fr24_flight_logs l
                     WHERE l.n_number IN (
                        SELECT n_number FROM air_ambulance_fleet
                        WHERE state = f.state
                     )), 0
                ) as flights
            FROM air_ambulance_fleet f
            WHERE f.is_active = true AND f.state IS NOT NULL AND f.state != ''
            GROUP BY f.state
            ORDER BY COUNT(*) DESC
        """
        rows = await self.execute_query(query, {})
        return [
            {
                "state": row[0],
                "aircraft_count": row[1],
                "with_data": row[2],
                "coverage_pct": float(row[3]) if row[3] else 0,
                "flights": row[4],
            }
            for row in rows
        ]

    async def get_duration_stats(self) -> dict[str, Any]:
        """Get flight duration statistics."""
        stats_query = """
            SELECT
                ROUND(AVG(flight_duration_minutes)::numeric, 1) as mean,
                ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP
                    (ORDER BY flight_duration_minutes)::numeric, 1) as median,
                ROUND(STDDEV(flight_duration_minutes)::numeric, 1) as std_dev,
                ROUND(PERCENTILE_CONT(0.1) WITHIN GROUP
                    (ORDER BY flight_duration_minutes)::numeric, 1) as p10,
                ROUND(PERCENTILE_CONT(0.25) WITHIN GROUP
                    (ORDER BY flight_duration_minutes)::numeric, 1) as p25,
                ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP
                    (ORDER BY flight_duration_minutes)::numeric, 1) as p75,
                ROUND(PERCENTILE_CONT(0.9) WITHIN GROUP
                    (ORDER BY flight_duration_minutes)::numeric, 1) as p90,
                MIN(flight_duration_minutes) as min_val,
                MAX(flight_duration_minutes) as max_val,
                COUNT(*) as count
            FROM fr24_flight_logs
            WHERE flight_duration_minutes IS NOT NULL
              AND flight_duration_minutes > 0
              AND flight_duration_minutes < 300
        """
        rows = await self.execute_query(stats_query, {})
        row = rows[0] if rows else None

        dist_query = """
            SELECT
                CASE
                    WHEN flight_duration_minutes < 10 THEN '0-10'
                    WHEN flight_duration_minutes < 20 THEN '10-20'
                    WHEN flight_duration_minutes < 30 THEN '20-30'
                    WHEN flight_duration_minutes < 45 THEN '30-45'
                    WHEN flight_duration_minutes < 60 THEN '45-60'
                    WHEN flight_duration_minutes < 90 THEN '60-90'
                    WHEN flight_duration_minutes < 120 THEN '90-120'
                    ELSE '120+'
                END as bucket,
                COUNT(*) as count
            FROM fr24_flight_logs
            WHERE flight_duration_minutes IS NOT NULL AND flight_duration_minutes > 0
            GROUP BY 1
            ORDER BY MIN(flight_duration_minutes)
        """
        dist_rows = await self.execute_query(dist_query, {})

        return {
            "mean": float(row[0]) if row and row[0] else 0,
            "median": float(row[1]) if row and row[1] else 0,
            "std_dev": float(row[2]) if row and row[2] else 0,
            "p10": float(row[3]) if row and row[3] else 0,
            "p25": float(row[4]) if row and row[4] else 0,
            "p75": float(row[5]) if row and row[5] else 0,
            "p90": float(row[6]) if row and row[6] else 0,
            "min": float(row[7]) if row and row[7] else 0,
            "max": float(row[8]) if row and row[8] else 0,
            "count": int(row[9]) if row and row[9] else 0,
            "distribution": [{"bucket": r[0], "count": r[1]} for r in dist_rows],
        }

    async def get_speed_stats(self) -> dict[str, Any]:
        """Get ground speed statistics from flight positions."""
        stats_query = """
            SELECT
                ROUND(AVG(ground_speed_kts)::numeric, 1) as mean,
                ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP
                    (ORDER BY ground_speed_kts)::numeric, 1) as median,
                ROUND(PERCENTILE_CONT(0.1) WITHIN GROUP
                    (ORDER BY ground_speed_kts)::numeric, 1) as p10,
                ROUND(PERCENTILE_CONT(0.9) WITHIN GROUP
                    (ORDER BY ground_speed_kts)::numeric, 1) as p90,
                MAX(ground_speed_kts) as max_val,
                COUNT(*) as count
            FROM fr24_flight_positions
            WHERE ground_speed_kts IS NOT NULL
              AND ground_speed_kts > 0
              AND ground_speed_kts < 250
        """
        rows = await self.execute_query(stats_query, {})
        row = rows[0] if rows else None

        dist_query = """
            SELECT
                CASE
                    WHEN ground_speed_kts < 50 THEN '<50'
                    WHEN ground_speed_kts < 80 THEN '50-80'
                    WHEN ground_speed_kts < 100 THEN '80-100'
                    WHEN ground_speed_kts < 120 THEN '100-120'
                    WHEN ground_speed_kts < 140 THEN '120-140'
                    ELSE '140+'
                END as bucket,
                COUNT(*) as count
            FROM fr24_flight_positions
            WHERE ground_speed_kts IS NOT NULL AND ground_speed_kts > 0
            GROUP BY 1
            ORDER BY MIN(ground_speed_kts)
        """
        dist_rows = await self.execute_query(dist_query, {})

        return {
            "mean": float(row[0]) if row and row[0] else 0,
            "median": float(row[1]) if row and row[1] else 0,
            "p10": float(row[2]) if row and row[2] else 0,
            "p90": float(row[3]) if row and row[3] else 0,
            "max": float(row[4]) if row and row[4] else 0,
            "count": int(row[5]) if row and row[5] else 0,
            "distribution": [{"bucket": r[0], "count": r[1]} for r in dist_rows],
        }

    async def get_altitude_stats(self) -> dict[str, Any]:
        """Get altitude statistics from flight positions."""
        stats_query = """
            SELECT
                ROUND(AVG(altitude_ft)::numeric, 0) as mean,
                ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP
                    (ORDER BY altitude_ft)::numeric, 0) as median,
                ROUND(PERCENTILE_CONT(0.1) WITHIN GROUP
                    (ORDER BY altitude_ft)::numeric, 0) as p10,
                ROUND(PERCENTILE_CONT(0.9) WITHIN GROUP
                    (ORDER BY altitude_ft)::numeric, 0) as p90,
                MAX(altitude_ft) as max_val,
                COUNT(*) as count
            FROM fr24_flight_positions
            WHERE altitude_ft IS NOT NULL
              AND altitude_ft > 0
              AND altitude_ft < 20000
        """
        rows = await self.execute_query(stats_query, {})
        row = rows[0] if rows else None

        dist_query = """
            SELECT
                CASE
                    WHEN altitude_ft < 500 THEN '<500'
                    WHEN altitude_ft < 1000 THEN '500-1000'
                    WHEN altitude_ft < 2000 THEN '1000-2000'
                    WHEN altitude_ft < 3000 THEN '2000-3000'
                    WHEN altitude_ft < 5000 THEN '3000-5000'
                    ELSE '5000+'
                END as bucket,
                COUNT(*) as count
            FROM fr24_flight_positions
            WHERE altitude_ft IS NOT NULL AND altitude_ft > 0
            GROUP BY 1
            ORDER BY MIN(altitude_ft)
        """
        dist_rows = await self.execute_query(dist_query, {})

        return {
            "mean": int(row[0]) if row and row[0] else 0,
            "median": int(row[1]) if row and row[1] else 0,
            "p10": int(row[2]) if row and row[2] else 0,
            "p90": int(row[3]) if row and row[3] else 0,
            "max": int(row[4]) if row and row[4] else 0,
            "count": int(row[5]) if row and row[5] else 0,
            "distribution": [{"bucket": r[0], "count": r[1]} for r in dist_rows],
        }

    async def get_hourly_distribution(self) -> list[dict[str, Any]]:
        """Get flight distribution by hour of day (UTC)."""
        query = """
            SELECT
                EXTRACT(HOUR FROM departure_time) as hour,
                COUNT(*) as flights
            FROM fr24_flight_logs
            WHERE departure_time IS NOT NULL
            GROUP BY 1
            ORDER BY 1
        """
        rows = await self.execute_query(query, {})
        total = sum(r[1] for r in rows) if rows else 1
        return [
            {
                "hour": int(row[0]),
                "flights": row[1],
                "percentage": round(row[1] / total * 100, 1),
            }
            for row in rows
        ]

    async def get_daily_distribution(self) -> list[dict[str, Any]]:
        """Get flight distribution by day of week."""
        query = """
            SELECT
                EXTRACT(DOW FROM departure_time) as day,
                COUNT(*) as flights
            FROM fr24_flight_logs
            WHERE departure_time IS NOT NULL
            GROUP BY 1
            ORDER BY 1
        """
        rows = await self.execute_query(query, {})
        total = sum(r[1] for r in rows) if rows else 1
        day_names = [
            "Sunday",
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
        ]
        return [
            {
                "day": int(row[0]),
                "day_name": day_names[int(row[0])],
                "flights": row[1],
                "percentage": round(row[1] / total * 100, 1),
            }
            for row in rows
        ]

    async def get_monthly_volume(self) -> list[dict[str, Any]]:
        """Get flight volume by month."""
        query = """
            SELECT
                TO_CHAR(departure_time, 'YYYY-MM') as month,
                COUNT(*) as flights,
                SUM(CASE WHEN id IN (
                    SELECT DISTINCT flight_log_id FROM fr24_flight_positions
                ) THEN 1 ELSE 0 END) as tracks
            FROM fr24_flight_logs
            WHERE departure_time IS NOT NULL
            GROUP BY 1
            ORDER BY 1
        """
        rows = await self.execute_query(query, {})
        return [{"month": row[0], "flights": row[1], "tracks": row[2]} for row in rows]

    async def get_top_active_aircraft(self, limit: int = 10) -> list[dict[str, Any]]:
        """Get most active aircraft by flight count."""
        query = """
            SELECT
                l.n_number,
                COALESCE(f.operator, 'Unknown') as operator,
                COUNT(DISTINCT l.id) as flights,
                COALESCE(
                    (SELECT COUNT(*) FROM fr24_flight_positions p
                     WHERE p.flight_log_id IN (
                        SELECT id FROM fr24_flight_logs WHERE n_number = l.n_number
                     )), 0
                ) as positions
            FROM fr24_flight_logs l
            LEFT JOIN air_ambulance_fleet f ON l.n_number = f.n_number
            GROUP BY l.n_number, f.operator
            ORDER BY COUNT(DISTINCT l.id) DESC
            LIMIT :limit
        """
        rows = await self.execute_query(query, {"limit": limit})
        return [
            {
                "n_number": row[0],
                "operator": row[1],
                "flights": row[2],
                "positions": row[3],
            }
            for row in rows
        ]

    async def get_calibration_params(self) -> dict[str, Any]:
        """Get simulation calibration parameters derived from real flight data."""
        duration = await self.get_duration_stats()
        speed = await self.get_speed_stats()
        altitude = await self.get_altitude_stats()
        hourly = await self.get_hourly_distribution()

        peak_hours = [h["hour"] for h in hourly if h["percentage"] > 5]
        fleet_summary = await self.get_fleet_summary()
        total_flights = fleet_summary["total_flights"]
        aircraft_with_data = fleet_summary["with_fr24_data"]

        date_range = await self.execute_query(
            """
            SELECT
                MIN(departure_time)::date as oldest,
                MAX(departure_time)::date as newest,
                (MAX(departure_time)::date - MIN(departure_time)::date) as days
            FROM fr24_flight_logs
            WHERE departure_time IS NOT NULL
            """,
            {},
        )
        days_covered = date_range[0][2] if date_range and date_range[0][2] else 1
        avg_flights_per_day = (
            round(total_flights / days_covered / aircraft_with_data, 2)
            if aircraft_with_data > 0
            else 0
        )

        return {
            "flight_duration": {
                "distribution": "lognormal",
                "mean_minutes": duration["mean"],
                "median_minutes": duration["median"],
                "std_dev_minutes": duration["std_dev"],
                "min_minutes": max(5, duration["p10"]),
                "max_minutes": min(180, duration["p90"]),
            },
            "flight_speed": {
                "cruise_speed_kts": speed["median"],
                "min_speed_kts": speed["p10"],
                "max_speed_kts": speed["p90"],
                "takeoff_landing_speed_kts": 40,
            },
            "altitude": {
                "cruise_altitude_ft": altitude["median"],
                "min_altitude_ft": altitude["p10"],
                "max_altitude_ft": altitude["p90"],
                "climb_rate_fpm": 1000,
                "descent_rate_fpm": 800,
            },
            "operations": {
                "peak_hours_utc": sorted(peak_hours),
                "off_peak_multiplier": 0.5,
                "weekend_multiplier": 0.95,
            },
            "utilization": {
                "avg_flights_per_day": avg_flights_per_day,
                "max_flights_per_day": 8,
                "sample_size": total_flights,
                "aircraft_count": aircraft_with_data,
                "date_range_days": days_covered,
            },
        }
