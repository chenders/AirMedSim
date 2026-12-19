"""Unit tests for FR24 repository."""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
import pandas as pd

from airmedsim.data.repositories.fr24_repository import FR24Repository
from airmedsim.data.repositories.base import BaseRepository


class TestFR24Repository:
    """Test FR24Repository class."""

    def test_inherits_base_repository(self) -> None:
        """Test FR24Repository inherits from BaseRepository."""
        assert issubclass(FR24Repository, BaseRepository)

    def test_init(self) -> None:
        """Test repository initialization."""
        mock_engine = MagicMock()
        repo = FR24Repository(mock_engine)
        assert repo.engine == mock_engine

    @pytest.mark.asyncio
    async def test_get_fleet_count(self) -> None:
        """Test get_fleet_count method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 256

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        count = await repo.get_fleet_count()

        assert count == 256

    @pytest.mark.asyncio
    async def test_get_fleet_count_none(self) -> None:
        """Test get_fleet_count when result is None."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = None

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        count = await repo.get_fleet_count()

        assert count == 0

    @pytest.mark.asyncio
    async def test_get_fleet(self) -> None:
        """Test get_fleet method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()

        # Mock row data
        mock_rows = [
            (
                1,
                "N135AM",
                "Helicopter",
                "Eurocopter",
                "EC135",
                135,
                350,
                1,
                "Phoenix, AZ",
                "Phoenix",
                "AZ",
                "Air Evac",
                "GMR",
                "EVAC1",
                True,
            ),
            (
                2,
                "N407AE",
                "Helicopter",
                "Bell",
                "407",
                140,
                400,
                1,
                "Tucson, AZ",
                "Tucson",
                "AZ",
                "Air Evac",
                "GMR",
                "EVAC2",
                True,
            ),
        ]
        mock_result.fetchall.return_value = mock_rows

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        fleet = await repo.get_fleet()

        assert len(fleet) == 2
        assert fleet[0]["n_number"] == "N135AM"
        assert fleet[0]["operator"] == "Air Evac"
        assert fleet[1]["n_number"] == "N407AE"

    @pytest.mark.asyncio
    async def test_get_fleet_with_operator_filter(self) -> None:
        """Test get_fleet with operator filter."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.fetchall.return_value = []

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        _fleet = await repo.get_fleet(operator="Air Evac")  # noqa: F841

        # Verify execute was called (query includes operator filter)
        mock_conn.execute.assert_called_once()
        call_args = mock_conn.execute.call_args
        assert "operator" in str(call_args)

    @pytest.mark.asyncio
    async def test_get_fleet_registrations(self) -> None:
        """Test get_fleet_registrations method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()

        mock_rows = [("N135AM",), ("N407AE",), ("N555AE",)]
        mock_result.fetchall.return_value = mock_rows

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        registrations = await repo.get_fleet_registrations()

        assert len(registrations) == 3
        assert "N135AM" in registrations
        assert "N407AE" in registrations

    @pytest.mark.asyncio
    async def test_get_fleet_registrations_with_operators(self) -> None:
        """Test get_fleet_registrations with operator filter."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.fetchall.return_value = [("N135AM",)]

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        registrations = await repo.get_fleet_registrations(operators=["Air Evac"])

        assert len(registrations) == 1
        # Verify operator was in query params
        mock_conn.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_pending_downloads(self) -> None:
        """Test get_pending_downloads method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()

        now = datetime.now(timezone.utc)
        mock_rows = [
            (1, "abc123", "N135AM", "EVAC1", now, now, "KPHX", "KTUS", 45.0),
            (2, "def456", "N407AE", "EVAC2", now, now, "KTUS", "KPHX", 50.0),
        ]
        mock_result.fetchall.return_value = mock_rows

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        pending = await repo.get_pending_downloads(limit=10)

        assert len(pending) == 2
        assert pending[0]["fr24_id"] == "abc123"
        assert pending[0]["n_number"] == "N135AM"
        assert pending[1]["fr24_id"] == "def456"

    @pytest.mark.asyncio
    async def test_get_flights_by_aircraft(self) -> None:
        """Test get_flights_by_aircraft method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()

        now = datetime.now(timezone.utc)
        mock_rows = [
            (
                1,
                "abc123",
                "N135AM",
                "EVAC1",
                now,
                now,
                45.0,
                "KPHX",
                "KTUS",
                5000,
                100.5,
            ),
        ]
        mock_result.fetchall.return_value = mock_rows

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        flights = await repo.get_flights_by_aircraft("N135AM", days=30)

        assert len(flights) == 1
        assert flights[0]["fr24_id"] == "abc123"
        assert flights[0]["max_altitude_ft"] == 5000
        assert flights[0]["total_distance_nm"] == 100.5

    @pytest.mark.asyncio
    async def test_get_flight_positions(self) -> None:
        """Test get_flight_positions method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()

        now = datetime.now(timezone.utc)
        mock_rows = [
            (1, now, 33.4484, -112.0740, 2000, 120.5, 90, 500, False),
            (2, now, 33.2217, -110.9265, 5000, 135.0, 95, 0, False),
        ]
        mock_result.fetchall.return_value = mock_rows

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        positions = await repo.get_flight_positions(flight_log_id=1)

        assert len(positions) == 2
        assert positions[0]["latitude"] == 33.4484
        assert positions[0]["altitude_ft"] == 2000
        assert positions[1]["altitude_ft"] == 5000

    @pytest.mark.asyncio
    async def test_get_flight_log_count(self) -> None:
        """Test get_flight_log_count method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5000

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        count = await repo.get_flight_log_count()

        assert count == 5000

    @pytest.mark.asyncio
    async def test_get_positions_count(self) -> None:
        """Test get_positions_count method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1000000

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        count = await repo.get_positions_count()

        assert count == 1000000

    @pytest.mark.asyncio
    async def test_get_sync_stats(self) -> None:
        """Test get_sync_stats method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()

        # Mock different scalar values for different queries
        call_count = 0

        def mock_scalar():
            nonlocal call_count
            call_count += 1
            # Return different values based on call order
            values = [256, 10000, 8000, 2000, 8000, 500000]
            if call_count <= len(values):
                return values[call_count - 1]
            return 0

        mock_result.scalar = mock_scalar

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = FR24Repository(mock_engine)
        stats = await repo.get_sync_stats()

        assert "fleet_aircraft" in stats
        assert "total_discoveries" in stats
        assert "tracks_downloaded" in stats
        assert "pending_downloads" in stats
        assert "total_flight_logs" in stats
        assert "total_positions" in stats


class TestFR24RepositoryFleetUpsert:
    """Test FR24Repository fleet upsert operations."""

    @pytest.mark.asyncio
    async def test_upsert_fleet(self) -> None:
        """Test upsert_fleet method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()

        # Mock the begin context manager
        mock_engine.begin = MagicMock()
        mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_conn.execute = AsyncMock()

        repo = FR24Repository(mock_engine)

        # Create test DataFrame
        fleet_df = pd.DataFrame(
            [
                {
                    "n_number": "N135AM",
                    "aircraft_type": "Helicopter",
                    "make": "Eurocopter",
                    "model": "EC135",
                    "cruise_speed_kts": 135,
                    "range_nm": 350,
                    "patient_capacity": 1,
                    "patient_type_limitations": "Adult/Pediatric",
                    "base_location": "Phoenix, AZ",
                    "city": "Phoenix",
                    "state": "AZ",
                    "operator": "Air Evac",
                    "parent_company": "GMR",
                    "hospitals_served": "Banner Health",
                    "callsign": "EVAC1",
                    "year_manufactured": 2015,
                    "camts_accredited": True,
                    "notes": "Test aircraft",
                }
            ]
        )

        count = await repo.upsert_fleet(fleet_df)

        assert count == 1
        mock_conn.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_upsert_fleet_skips_empty_n_number(self) -> None:
        """Test that upsert_fleet skips records with empty N-number."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()

        mock_engine.begin = MagicMock()
        mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_conn.execute = AsyncMock()

        repo = FR24Repository(mock_engine)

        # Create test DataFrame with one valid and one invalid record
        fleet_df = pd.DataFrame(
            [
                {"n_number": "", "operator": "Test"},  # Invalid - empty
                {"n_number": "N135AM", "operator": "Air Evac"},  # Valid
            ]
        )

        count = await repo.upsert_fleet(fleet_df)

        # Returns total count but only executes for valid records
        assert count == 2
        # Should only execute once for the valid record
        assert mock_conn.execute.call_count == 1


class TestFR24RepositoryDiscovery:
    """Test FR24Repository discovery operations."""

    @pytest.mark.asyncio
    async def test_upsert_flight_discovery(self) -> None:
        """Test upsert_flight_discovery method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.fetchone.return_value = (42,)

        mock_engine.begin = MagicMock()
        mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_conn.execute = AsyncMock(return_value=mock_result)

        repo = FR24Repository(mock_engine)

        now = datetime.now(timezone.utc)
        discovery_id = await repo.upsert_flight_discovery(
            fr24_id="abc123",
            n_number="N135AM",
            callsign="EVAC1",
            departure_time=now,
            arrival_time=now,
            origin_airport="KPHX",
            destination_airport="KTUS",
            flight_duration_minutes=45.0,
        )

        assert discovery_id == 42
        mock_conn.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_mark_track_downloaded(self) -> None:
        """Test mark_track_downloaded method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()

        mock_engine.begin = MagicMock()
        mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_conn.execute = AsyncMock()

        repo = FR24Repository(mock_engine)

        await repo.mark_track_downloaded(
            fr24_id="abc123",
            positions_count=150,
        )

        mock_conn.execute.assert_called_once()
        call_args = mock_conn.execute.call_args
        params = call_args[0][1]
        assert params["fr24_id"] == "abc123"
        assert params["downloaded"] is True
        assert params["positions_count"] == 150
        assert params["error"] is None

    @pytest.mark.asyncio
    async def test_mark_track_downloaded_with_error(self) -> None:
        """Test mark_track_downloaded with error."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()

        mock_engine.begin = MagicMock()
        mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_conn.execute = AsyncMock()

        repo = FR24Repository(mock_engine)

        await repo.mark_track_downloaded(
            fr24_id="abc123",
            positions_count=0,
            error="Failed to download",
        )

        mock_conn.execute.assert_called_once()
        call_args = mock_conn.execute.call_args
        params = call_args[0][1]
        assert params["downloaded"] is False
        assert params["error"] == "Failed to download"


class TestFR24RepositoryFlightLog:
    """Test FR24Repository flight log operations."""

    @pytest.mark.asyncio
    async def test_save_flight_log_without_positions(self) -> None:
        """Test save_flight_log without positions."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.fetchone.return_value = (99,)

        mock_engine.begin = MagicMock()
        mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_conn.execute = AsyncMock(return_value=mock_result)

        repo = FR24Repository(mock_engine)

        now = datetime.now(timezone.utc)
        flight_log_id = await repo.save_flight_log(
            fr24_id="abc123",
            n_number="N135AM",
            departure_time=now,
            arrival_time=now,
            flight_duration_minutes=45.0,
            departure_airport="KPHX",
            arrival_airport="KTUS",
            callsign="EVAC1",
            max_altitude_ft=5000,
            min_altitude_ft=2000,
            avg_altitude_ft=3500.0,
            total_distance_nm=100.5,
            route_geometry={"type": "LineString", "coordinates": []},
        )

        assert flight_log_id == 99
        # Only one call for the flight log insert (no positions)
        assert mock_conn.execute.call_count == 1

    @pytest.mark.asyncio
    async def test_save_flight_log_with_positions(self) -> None:
        """Test save_flight_log with positions."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.fetchone.return_value = (99,)

        mock_engine.begin = MagicMock()
        mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_conn.execute = AsyncMock(return_value=mock_result)

        repo = FR24Repository(mock_engine)

        now = datetime.now(timezone.utc)
        positions = [
            {
                "timestamp": now.isoformat(),
                "latitude": 33.4484,
                "longitude": -112.0740,
                "altitude_ft": 2000,
                "ground_speed_kts": 120.5,
                "heading": 90,
                "vertical_speed_fpm": 500,
                "on_ground": False,
            },
            {
                "timestamp": now.isoformat(),
                "latitude": 32.2217,
                "longitude": -110.9265,
                "altitude_ft": 5000,
                "ground_speed_kts": 135.0,
                "heading": 95,
                "vertical_speed_fpm": 0,
                "on_ground": False,
            },
        ]

        flight_log_id = await repo.save_flight_log(
            fr24_id="abc123",
            n_number="N135AM",
            departure_time=now,
            positions=positions,
        )

        assert flight_log_id == 99
        # Should call: 1 for insert + 1 for delete + 2 for positions = 4
        assert mock_conn.execute.call_count == 4
