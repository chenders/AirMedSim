"""Unit tests for FR24 data models."""

import pytest
from datetime import datetime, timezone

from airmedsim.data.fr24.data_models import (
    FR24Config,
    FR24Environment,
    AirAmbulanceFleet,
    FlightDiscovery,
    FlightPosition,
    FlightLog,
    FlightSummaryResponse,
    FlightTrackResponse,
    CreditUsageStats,
    SyncStatus,
)


class TestFR24Environment:
    """Test FR24Environment enum."""

    def test_sandbox_value(self) -> None:
        """Test sandbox environment value."""
        assert FR24Environment.SANDBOX.value == "sandbox"

    def test_production_value(self) -> None:
        """Test production environment value."""
        assert FR24Environment.PRODUCTION.value == "production"


class TestFR24Config:
    """Test FR24Config settings."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        # Use _env_file=None to prevent reading .env file during tests
        config = FR24Config(_env_file=None)
        assert config.FR24_API_ENVIRONMENT == "production"
        assert config.FR24_MONTHLY_CREDIT_LIMIT == 666000
        assert config.REDIS_URL == "redis://localhost:6380"

    def test_api_key_sandbox(self) -> None:
        """Test API key selection for sandbox environment."""
        config = FR24Config(
            FR24_API_KEY_SANDBOX="sandbox_key",
            FR24_API_KEY_PRODUCTION="prod_key",
            FR24_API_ENVIRONMENT="sandbox",
            _env_file=None,
        )
        assert config.api_key == "sandbox_key"

    def test_api_key_production(self) -> None:
        """Test API key selection for production environment."""
        config = FR24Config(
            FR24_API_KEY_SANDBOX="sandbox_key",
            FR24_API_KEY_PRODUCTION="prod_key",
            FR24_API_ENVIRONMENT="production",
            _env_file=None,
        )
        assert config.api_key == "prod_key"

    def test_api_key_with_prefix(self) -> None:
        """Test API key extraction when using pipe-separated format."""
        config = FR24Config(
            FR24_API_KEY_PRODUCTION="prefix|actual_token_here",
            FR24_API_ENVIRONMENT="production",
            _env_file=None,
        )
        assert config.api_key == "actual_token_here"

    def test_base_url_sandbox(self) -> None:
        """Test base URL for sandbox environment."""
        config = FR24Config(
            FR24_API_ENVIRONMENT="sandbox",
            _env_file=None,
        )
        assert config.base_url == "https://fr24api.flightradar24.com/api/sandbox"

    def test_base_url_production(self) -> None:
        """Test base URL for production environment."""
        config = FR24Config(
            FR24_API_ENVIRONMENT="production",
            _env_file=None,
        )
        assert config.base_url == "https://fr24api.flightradar24.com/api"


class TestAirAmbulanceFleet:
    """Test AirAmbulanceFleet model."""

    def test_required_fields(self) -> None:
        """Test model with only required fields."""
        aircraft = AirAmbulanceFleet(n_number="N135AM")
        assert aircraft.n_number == "N135AM"
        assert aircraft.is_active is True
        assert aircraft.camts_accredited is False

    def test_full_model(self) -> None:
        """Test model with all fields populated."""
        aircraft = AirAmbulanceFleet(
            id=1,
            n_number="N135AM",
            aircraft_type="Helicopter",
            make="Eurocopter",
            model="EC135",
            cruise_speed_kts=135,
            range_nm=350,
            patient_capacity=1,
            patient_type_limitations="Adult/Pediatric",
            base_location="123 Hospital Drive",
            city="Phoenix",
            state="AZ",
            operator="Air Evac Lifeteam",
            parent_company="GMR",
            hospitals_served="Banner Health",
            callsign="EVAC1",
            year_manufactured=2015,
            camts_accredited=True,
            notes="Primary unit",
            is_active=True,
        )
        assert aircraft.aircraft_type == "Helicopter"
        assert aircraft.cruise_speed_kts == 135
        assert aircraft.camts_accredited is True


class TestFlightDiscovery:
    """Test FlightDiscovery model."""

    def test_required_fields(self) -> None:
        """Test model with only required fields."""
        discovery = FlightDiscovery(
            fr24_id="34a1b2c3",
            n_number="N135AM",
        )
        assert discovery.fr24_id == "34a1b2c3"
        assert discovery.n_number == "N135AM"
        assert discovery.track_downloaded is False
        assert discovery.positions_count == 0

    def test_with_flight_times(self) -> None:
        """Test model with departure and arrival times."""
        departure = datetime(2024, 1, 15, 10, 30, tzinfo=timezone.utc)
        arrival = datetime(2024, 1, 15, 11, 15, tzinfo=timezone.utc)

        discovery = FlightDiscovery(
            fr24_id="34a1b2c3",
            n_number="N135AM",
            callsign="EVAC1",
            departure_time=departure,
            arrival_time=arrival,
            origin_airport="KPHX",
            destination_airport="KTUS",
            flight_duration_minutes=45.0,
        )
        assert discovery.departure_time == departure
        assert discovery.arrival_time == arrival
        assert discovery.flight_duration_minutes == 45.0


class TestFlightPosition:
    """Test FlightPosition model."""

    def test_required_fields(self) -> None:
        """Test model with only required fields."""
        pos = FlightPosition(
            timestamp=datetime.now(timezone.utc),
            latitude=33.4484,
            longitude=-112.0740,
        )
        assert pos.latitude == 33.4484
        assert pos.longitude == -112.0740
        assert pos.on_ground is False

    def test_full_position(self) -> None:
        """Test model with all position data."""
        ts = datetime(2024, 1, 15, 10, 30, 15, tzinfo=timezone.utc)
        pos = FlightPosition(
            timestamp=ts,
            latitude=33.4484,
            longitude=-112.0740,
            altitude_ft=5500,
            ground_speed_kts=125.5,
            heading=270,
            vertical_speed_fpm=500,
            on_ground=False,
        )
        assert pos.altitude_ft == 5500
        assert pos.ground_speed_kts == 125.5
        assert pos.heading == 270
        assert pos.vertical_speed_fpm == 500

    def test_to_dict(self) -> None:
        """Test conversion to dictionary."""
        ts = datetime(2024, 1, 15, 10, 30, 15, tzinfo=timezone.utc)
        pos = FlightPosition(
            timestamp=ts,
            latitude=33.4484,
            longitude=-112.0740,
            altitude_ft=5500,
            ground_speed_kts=125.5,
            heading=270,
            vertical_speed_fpm=500,
            on_ground=False,
        )

        result = pos.to_dict()
        # timestamp is kept as datetime for database insertion
        assert result["timestamp"] == ts
        assert result["latitude"] == 33.4484
        assert result["longitude"] == -112.0740
        assert result["altitude_ft"] == 5500
        assert result["ground_speed_kts"] == 125.5
        assert result["heading"] == 270
        assert result["vertical_speed_fpm"] == 500
        assert result["on_ground"] is False


class TestFlightLog:
    """Test FlightLog model."""

    def test_required_fields(self) -> None:
        """Test model with only required fields."""
        log = FlightLog(
            fr24_id="34a1b2c3",
            n_number="N135AM",
            departure_time=datetime.now(timezone.utc),
        )
        assert log.fr24_id == "34a1b2c3"
        assert log.data_source == "fr24_api"
        assert len(log.positions) == 0

    def test_calculate_statistics_empty(self) -> None:
        """Test statistics calculation with no positions."""
        log = FlightLog(
            fr24_id="34a1b2c3",
            n_number="N135AM",
            departure_time=datetime.now(timezone.utc),
        )
        log.calculate_statistics()
        # No positions, should not change anything
        assert log.max_altitude_ft is None
        assert log.min_altitude_ft is None
        assert log.avg_altitude_ft is None

    def test_calculate_statistics_with_positions(self) -> None:
        """Test statistics calculation with positions."""
        departure = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)
        arrival = datetime(2024, 1, 15, 10, 45, tzinfo=timezone.utc)

        positions = [
            FlightPosition(
                timestamp=datetime(2024, 1, 15, 10, 5, tzinfo=timezone.utc),
                latitude=33.0,
                longitude=-112.0,
                altitude_ft=2000,
            ),
            FlightPosition(
                timestamp=datetime(2024, 1, 15, 10, 15, tzinfo=timezone.utc),
                latitude=33.1,
                longitude=-112.1,
                altitude_ft=5000,
            ),
            FlightPosition(
                timestamp=datetime(2024, 1, 15, 10, 30, tzinfo=timezone.utc),
                latitude=33.2,
                longitude=-112.2,
                altitude_ft=3000,
            ),
        ]

        log = FlightLog(
            fr24_id="34a1b2c3",
            n_number="N135AM",
            departure_time=departure,
            arrival_time=arrival,
            positions=positions,
        )

        log.calculate_statistics()

        assert log.max_altitude_ft == 5000
        assert log.min_altitude_ft == 2000
        assert log.avg_altitude_ft == pytest.approx(3333.33, rel=0.01)
        assert log.flight_duration_minutes == 45.0

    def test_to_geojson_linestring_empty(self) -> None:
        """Test GeoJSON conversion with no positions returns None."""
        log = FlightLog(
            fr24_id="34a1b2c3",
            n_number="N135AM",
            departure_time=datetime.now(timezone.utc),
        )

        geojson = log.to_geojson_linestring()
        # Returns None when no positions (need at least 2 for valid LineString)
        assert geojson is None

    def test_to_geojson_linestring_with_positions(self) -> None:
        """Test GeoJSON conversion with positions."""
        positions = [
            FlightPosition(
                timestamp=datetime.now(timezone.utc),
                latitude=33.0,
                longitude=-112.0,
                altitude_ft=2000,
            ),
            FlightPosition(
                timestamp=datetime.now(timezone.utc),
                latitude=33.1,
                longitude=-112.1,
                altitude_ft=5000,
            ),
        ]

        log = FlightLog(
            fr24_id="34a1b2c3",
            n_number="N135AM",
            departure_time=datetime.now(timezone.utc),
            positions=positions,
        )

        geojson = log.to_geojson_linestring()
        assert geojson["type"] == "LineString"
        assert len(geojson["coordinates"]) == 2
        assert geojson["coordinates"][0] == [-112.0, 33.0, 2000]
        assert geojson["coordinates"][1] == [-112.1, 33.1, 5000]


class TestFlightSummaryResponse:
    """Test FlightSummaryResponse model."""

    def test_parse_from_api_response(self) -> None:
        """Test parsing from FR24 API response format."""
        api_data = {
            "id": "34a1b2c3",
            "registration": "N135AM",
            "callsign": "EVAC1",
            "aircraft_type": "EC35",
            "origin": "KPHX",
            "destination": "KTUS",
            "status": "landed",
        }

        response = FlightSummaryResponse.model_validate(api_data)
        assert response.fr24_id == "34a1b2c3"
        assert response.registration == "N135AM"
        assert response.callsign == "EVAC1"


class TestFlightTrackResponse:
    """Test FlightTrackResponse model."""

    def test_empty_positions(self) -> None:
        """Test response with no positions."""
        response = FlightTrackResponse(fr24_id="34a1b2c3")
        assert response.fr24_id == "34a1b2c3"
        assert response.positions == []

    def test_with_positions(self) -> None:
        """Test response with positions."""
        positions = [
            FlightPosition(
                timestamp=datetime.now(timezone.utc),
                latitude=33.0,
                longitude=-112.0,
            )
        ]
        response = FlightTrackResponse(fr24_id="34a1b2c3", positions=positions)
        assert len(response.positions) == 1


class TestCreditUsageStats:
    """Test CreditUsageStats model."""

    def test_default_values(self) -> None:
        """Test default credit stats."""
        stats = CreditUsageStats()
        assert stats.monthly_used == 0
        assert stats.monthly_limit == 666000
        assert stats.monthly_remaining == 666000
        assert stats.monthly_percentage == 0.0
        assert stats.daily_used == 0
        assert stats.daily_average == 0.0
        assert stats.projected_monthly == 0.0

    def test_with_usage(self) -> None:
        """Test credit stats with usage data."""
        stats = CreditUsageStats(
            monthly_used=100000,
            monthly_limit=666000,
            monthly_remaining=566000,
            monthly_percentage=15.01,
            daily_used=5000,
            daily_average=3333.33,
            projected_monthly=100000.0,
        )
        assert stats.monthly_used == 100000
        assert stats.monthly_percentage == pytest.approx(15.01, rel=0.01)


class TestSyncStatus:
    """Test SyncStatus model."""

    def test_default_values(self) -> None:
        """Test default sync status."""
        status = SyncStatus()
        assert status.total_aircraft == 0
        assert status.processed_aircraft == 0
        assert status.total_flights_discovered == 0
        assert status.total_tracks_downloaded == 0
        assert status.pending_track_downloads == 0
        assert status.errors == []

    def test_with_progress(self) -> None:
        """Test sync status with progress data."""
        now = datetime.now(timezone.utc)
        status = SyncStatus(
            total_aircraft=256,
            processed_aircraft=100,
            total_flights_discovered=5000,
            total_tracks_downloaded=4500,
            pending_track_downloads=500,
            last_sync_at=now,
            errors=["Error 1", "Error 2"],
        )
        assert status.total_aircraft == 256
        assert status.processed_aircraft == 100
        assert len(status.errors) == 2
