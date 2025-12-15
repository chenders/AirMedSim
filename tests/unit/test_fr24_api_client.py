"""Unit tests for FR24 API client."""

import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
import aiohttp

from airmedsim.data.fr24.api_client import (
    FR24APIClient,
    FR24APIError,
    FR24RateLimitError,
    FR24CreditsExhaustedError,
    create_client,
)
from airmedsim.data.fr24.data_models import FR24Config


class TestFR24APIExceptions:
    """Test FR24 API exception classes."""

    def test_fr24_api_error(self) -> None:
        """Test base API error."""
        error = FR24APIError("Test error")
        assert str(error) == "Test error"
        assert isinstance(error, Exception)

    def test_fr24_rate_limit_error(self) -> None:
        """Test rate limit error."""
        error = FR24RateLimitError("Rate limited")
        assert isinstance(error, FR24APIError)

    def test_fr24_credits_exhausted_error(self) -> None:
        """Test credits exhausted error."""
        error = FR24CreditsExhaustedError("No credits")
        assert isinstance(error, FR24APIError)


class TestFR24APIClient:
    """Test FR24APIClient class."""

    def test_init_default_config(self) -> None:
        """Test initialization with default config."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            assert client.config is not None
            assert client._session is None

    def test_init_custom_config(self) -> None:
        """Test initialization with custom config."""
        with patch.dict(
            "os.environ",
            {"FR24_API_KEY_PRODUCTION": "test_key"},
            clear=True,
        ):
            config = FR24Config()
            client = FR24APIClient(config)
            assert client.api_key == "test_key"

    def test_base_url_production(self) -> None:
        """Test base URL for production."""
        with patch.dict(
            "os.environ",
            {"FR24_API_ENVIRONMENT": "production"},
            clear=True,
        ):
            client = FR24APIClient()
            assert client.base_url == "https://fr24api.flightradar24.com/api"

    def test_base_url_sandbox(self) -> None:
        """Test base URL for sandbox."""
        with patch.dict(
            "os.environ",
            {"FR24_API_ENVIRONMENT": "sandbox"},
            clear=True,
        ):
            client = FR24APIClient()
            assert client.base_url == "https://fr24api.flightradar24.com/api/sandbox"

    @pytest.mark.asyncio
    async def test_get_session(self) -> None:
        """Test session creation."""
        with patch.dict(
            "os.environ",
            {"FR24_API_KEY_PRODUCTION": "test_key"},
            clear=True,
        ):
            client = FR24APIClient()
            session = await client.get_session()

            assert session is not None
            assert isinstance(session, aiohttp.ClientSession)
            assert "Bearer test_key" in str(session._default_headers)

            await client.close()

    @pytest.mark.asyncio
    async def test_close(self) -> None:
        """Test client close."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.close = AsyncMock()

            # Create a session
            await client.get_session()
            assert client._session is not None

            # Close
            await client.close()

            assert client._session.closed
            client.credit_manager.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_flight_summary_date_validation(self) -> None:
        """Test date range validation (max 14 days)."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()

            from_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
            to_date = datetime(2024, 1, 20, tzinfo=timezone.utc)  # 19 days

            with pytest.raises(ValueError, match="14 days"):
                await client.get_flight_summary("N135AM", from_date, to_date)

    @pytest.mark.asyncio
    async def test_get_flight_summary_rate_limited(self) -> None:
        """Test rate limit handling for flight summary (HTTP 429)."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.can_make_request = AsyncMock(
                return_value=(True, "OK")
            )

            # Mock _make_request to raise rate limit error
            client._make_request = AsyncMock(
                side_effect=FR24RateLimitError("Rate limit exceeded")
            )

            from_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
            to_date = datetime(2024, 1, 10, tzinfo=timezone.utc)

            with pytest.raises(FR24RateLimitError):
                await client.get_flight_summary("N135AM", from_date, to_date)

    @pytest.mark.asyncio
    async def test_get_flight_summary_credits_exhausted(self) -> None:
        """Test credits exhausted handling for flight summary."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.can_make_request = AsyncMock(
                return_value=(False, "No credits")
            )

            from_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
            to_date = datetime(2024, 1, 10, tzinfo=timezone.utc)

            with pytest.raises(FR24CreditsExhaustedError):
                await client.get_flight_summary("N135AM", from_date, to_date)

    @pytest.mark.asyncio
    async def test_get_flight_summary_success(self) -> None:
        """Test successful flight summary retrieval."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.can_make_request = AsyncMock(
                return_value=(True, "OK")
            )
            client.credit_manager.record_usage = AsyncMock()

            # Mock the API response with correct FR24 API field names
            mock_response = {
                "data": [
                    {
                        "fr24_id": "abc123",
                        "reg": "N135AM",
                        "callsign": "EVAC1",
                        "datetime_takeoff": "2024-01-15T10:00:00Z",
                        "datetime_landed": "2024-01-15T10:45:00Z",
                        "orig_icao": "KPHX",
                        "dest_icao": "KTUS",
                    }
                ]
            }

            client._make_request = AsyncMock(return_value=mock_response)

            from_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
            to_date = datetime(2024, 1, 10, tzinfo=timezone.utc)

            flights = await client.get_flight_summary("N135AM", from_date, to_date)

            assert len(flights) == 1
            assert flights[0].fr24_id == "abc123"
            assert flights[0].n_number == "N135AM"
            assert flights[0].callsign == "EVAC1"
            assert flights[0].origin_airport == "KPHX"
            assert flights[0].destination_airport == "KTUS"

            client.credit_manager.record_usage.assert_called_with("flight_summary")

    @pytest.mark.asyncio
    async def test_get_flight_track_rate_limited(self) -> None:
        """Test rate limit handling for flight track (HTTP 429)."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.can_make_request = AsyncMock(
                return_value=(True, "OK")
            )

            # Mock _make_request to raise rate limit error
            client._make_request = AsyncMock(
                side_effect=FR24RateLimitError("Rate limit exceeded")
            )

            with pytest.raises(FR24RateLimitError):
                await client.get_flight_track("abc123")

    @pytest.mark.asyncio
    async def test_get_flight_track_credits_exhausted(self) -> None:
        """Test credits exhausted handling for flight track."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.can_make_request = AsyncMock(
                return_value=(False, "No credits")
            )

            with pytest.raises(FR24CreditsExhaustedError):
                await client.get_flight_track("abc123")

    @pytest.mark.asyncio
    async def test_get_flight_track_success(self) -> None:
        """Test successful flight track retrieval."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.can_make_request = AsyncMock(
                return_value=(True, "OK")
            )
            client.credit_manager.record_usage = AsyncMock()

            # Mock the API response - FR24 returns a LIST with tracks array
            # Track points use: timestamp (ISO), lat, lon (not lng), alt,
            # gspeed (not spd), track (not hd), vspeed, callsign
            mock_response = [
                {
                    "tracks": [
                        {
                            "timestamp": "2024-01-15T10:00:00Z",
                            "lat": 33.4484,
                            "lon": -112.0740,
                            "alt": 2000,
                            "gspeed": 120,
                            "track": 90,
                            "vspeed": 500,
                            "callsign": "N135AM",
                        },
                        {
                            "timestamp": "2024-01-15T10:15:00Z",
                            "lat": 33.2,
                            "lon": -111.5,
                            "alt": 5000,
                            "gspeed": 135,
                            "track": 95,
                            "vspeed": 0,
                            "callsign": "N135AM",
                        },
                        {
                            "timestamp": "2024-01-15T10:45:00Z",
                            "lat": 32.2217,
                            "lon": -110.9265,
                            "alt": 2000,
                            "gspeed": 100,
                            "track": 100,
                            "vspeed": -500,
                            "callsign": "N135AM",
                        },
                    ],
                }
            ]

            client._make_request = AsyncMock(return_value=mock_response)

            flight_log = await client.get_flight_track("abc123")

            assert flight_log is not None
            assert flight_log.fr24_id == "abc123"
            assert flight_log.n_number == "N135AM"
            assert flight_log.callsign == "N135AM"
            assert len(flight_log.positions) == 3
            assert flight_log.max_altitude_ft == 5000
            assert flight_log.min_altitude_ft == 2000
            assert flight_log.route_geometry is not None
            assert flight_log.route_geometry["type"] == "LineString"

            client.credit_manager.record_usage.assert_called_with("flight_tracks")

    @pytest.mark.asyncio
    async def test_get_flight_track_no_data(self) -> None:
        """Test flight track with no data."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()
            client.credit_manager.can_make_request = AsyncMock(
                return_value=(True, "OK")
            )
            client.credit_manager.record_usage = AsyncMock()

            # Mock empty response
            mock_response = {"data": {}}
            client._make_request = AsyncMock(return_value=mock_response)

            flight_log = await client.get_flight_track("abc123")

            assert flight_log is None

    @pytest.mark.asyncio
    async def test_get_usage_stats(self) -> None:
        """Test getting combined usage stats."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()

            client.credit_manager.get_detailed_stats = AsyncMock(
                return_value={"monthly_used": 10000}
            )

            stats = await client.get_usage_stats()

            assert "rate_limits" in stats
            assert "credits" in stats
            assert stats["rate_limits"]["type"] == "aiolimiter"
            assert stats["credits"]["monthly_used"] == 10000

    def test_parse_flight_summary_valid(self) -> None:
        """Test parsing valid flight summary data."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()

            data = {
                "fr24_id": "abc123",
                "callsign": "EVAC1",
                "type": "EC35",
                "hex": "A12345",
                "reg": "N135AM",
                "datetime_takeoff": "2024-01-15T10:00:00Z",
                "datetime_landed": "2024-01-15T10:45:00Z",
                "orig_icao": "KPHX",
                "dest_icao": "KTUS",
            }

            result = client._parse_flight_summary(data, "N135AM")

            assert result is not None
            assert result.fr24_id == "abc123"
            assert result.n_number == "N135AM"
            assert result.callsign == "EVAC1"
            assert result.aircraft_type_code == "EC35"
            assert result.hex_code == "A12345"
            assert result.flight_duration_minutes == 45.0

    def test_parse_flight_summary_missing_id(self) -> None:
        """Test parsing flight summary with missing ID."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()

            data = {"callsign": "EVAC1"}  # No id field

            result = client._parse_flight_summary(data, "N135AM")

            assert result is None

    def test_parse_flight_summary_fr24_id_field(self) -> None:
        """Test parsing flight summary with fr24_id field."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()

            data = {
                "fr24_id": "xyz789",
                "callsign": "EVAC1",
            }

            result = client._parse_flight_summary(data, "N135AM")

            assert result is not None
            assert result.fr24_id == "xyz789"

    def test_parse_flight_track_valid(self) -> None:
        """Test parsing valid flight track data."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()

            # New API uses ISO timestamps and different field names
            data = [
                {
                    "tracks": [
                        {
                            "timestamp": "2024-01-15T10:00:00Z",
                            "lat": 33.4484,
                            "lon": -112.0740,
                            "alt": 2000,
                            "gspeed": 120,
                            "track": 90,
                            "vspeed": 500,
                            "callsign": "N135AM",
                        },
                        {
                            "timestamp": "2024-01-15T10:30:00Z",
                            "lat": 32.2217,
                            "lon": -110.9265,
                            "alt": 3000,
                            "gspeed": 100,
                            "track": 100,
                            "vspeed": -500,
                            "callsign": "N135AM",
                        },
                    ],
                }
            ]

            result = client._parse_flight_track(data, "abc123")

            assert result is not None
            assert result.fr24_id == "abc123"
            assert result.n_number == "N135AM"
            assert len(result.positions) == 2
            assert result.positions[0].altitude_ft == 2000
            assert result.positions[0].vertical_speed_fpm == 500
            assert result.flight_duration_minutes == 30.0

    def test_parse_flight_track_empty_tracks(self) -> None:
        """Test parsing flight track with empty tracks."""
        with patch.dict("os.environ", {}, clear=True):
            client = FR24APIClient()

            data = [
                {
                    "tracks": [],
                }
            ]

            result = client._parse_flight_track(data, "abc123")

            assert result is None


class TestCreateClient:
    """Test create_client factory function."""

    @pytest.mark.asyncio
    async def test_create_client_default(self) -> None:
        """Test creating client with default config."""
        with patch.dict("os.environ", {}, clear=True):
            client = await create_client()
            assert isinstance(client, FR24APIClient)

    @pytest.mark.asyncio
    async def test_create_client_custom_config(self) -> None:
        """Test creating client with custom config."""
        with patch.dict(
            "os.environ",
            {"FR24_API_KEY_PRODUCTION": "custom_key"},
            clear=True,
        ):
            config = FR24Config()
            client = await create_client(config)
            assert client.api_key == "custom_key"
