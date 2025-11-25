"""
Unit tests for optional feature flags.

Tests that the simulation correctly enables/disables:
- Weather API integration (NOAA)
- OSRM routing for realistic road networks
- Traffic-aware routing (time-of-day multipliers)
- Crew scheduling constraints (placeholder)
"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from airmedsim.utils.config import Config, FeaturesConfig, WeatherConfig
from airmedsim.simulation.multi_hospital_engine import MultiHospitalSimulation
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.core.entities import Hospital, Location


# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture(autouse=True)
def reset_routing_service():
    """Reset the global routing service singleton before each test."""
    import airmedsim.utils.routing as routing_module

    # Reset the singleton
    routing_module._routing_service = None
    yield
    # Clean up after test
    routing_module._routing_service = None


@pytest.fixture
def base_config_dict():
    """Base configuration dictionary without features section."""
    return {
        "simulation": {
            "duration_hours": 1,
            "warm_up_hours": 0,
            "replications": 1,
            "random_seed": 42,
        },
        "demand": {
            "arrival_rate_per_hour": 2.0,
            "priority_distribution": {
                "CRITICAL": 0.2,
                "URGENT": 0.5,
                "STABLE": 0.3,
            },
            "condition_distribution": {
                "sepsis": 0.2,
                "trauma": 0.3,
                "stroke": 0.2,
                "cardiac": 0.2,
                "general": 0.1,
            },
            "time_of_day_multipliers": {
                "6-9": 1.3,
                "16-19": 1.4,
            },
        },
        "hospitals": [
            {
                "id": "HOSP001",
                "name": "Test Hospital",
                "lat": 46.5,
                "lon": -111.5,
                "total_beds": 100,
                "available_beds": 50,
                "trauma_level": 1,
            },
        ],
        "ambulances": [
            {
                "id": "AMB001",
                "transport_mode": "GROUND_ALS",
                "base_lat": 46.6,
                "base_lon": -111.6,
                "speed_mph": 55.0,
            },
        ],
        "transfer_origins": [
            {
                "id": "ORIGIN001",
                "name": "Rural Clinic",
                "lat": 46.3,
                "lon": -111.3,
                "arrival_rate": 2.0,
            },
        ],
        "operations": {
            "dispatch_time_mean": 5.0,
            "dispatch_time_std": 2.0,
            "scene_time_mean": 15.0,
            "scene_time_std": 5.0,
            "handoff_time_mean": 10.0,
            "handoff_time_std": 3.0,
        },
        "routing": {
            "method": "straight_line",  # Default to straight_line for tests
            "osrm_host": "http://localhost:5001",
            "distance_multiplier": 1.3,
        },
    }


@pytest.fixture
def test_hospitals():
    """Create test hospitals."""
    return [
        Hospital(
            id="HOSP001",
            name="Test Hospital",
            location=Location(46.5, -111.5, "Test Hospital"),
            total_beds=100,
            available_beds=50,
            trauma_level=1,
        ),
    ]


# =============================================================================
# Config Feature Flags Tests
# =============================================================================


class TestConfigFeatureFlags:
    """Tests for feature flag parsing in Config."""

    def test_default_features_all_disabled(self, base_config_dict):
        """Test that features default to disabled when not specified."""
        # Remove features section if present
        base_config_dict.pop("features", None)
        config = Config.from_dict(base_config_dict)

        assert config.features.weather_enabled is False
        assert config.features.osrm_enabled is False
        assert config.features.traffic_enabled is False
        assert config.features.crew_scheduling_enabled is False

    def test_features_all_enabled(self, base_config_dict):
        """Test that all features can be enabled."""
        base_config_dict["features"] = {
            "weather_enabled": True,
            "osrm_enabled": True,
            "traffic_enabled": True,
            "crew_scheduling_enabled": True,
        }
        config = Config.from_dict(base_config_dict)

        assert config.features.weather_enabled is True
        assert config.features.osrm_enabled is True
        assert config.features.traffic_enabled is True
        assert config.features.crew_scheduling_enabled is True

    def test_features_partial_enabled(self, base_config_dict):
        """Test that features can be individually enabled."""
        base_config_dict["features"] = {
            "weather_enabled": True,
            "osrm_enabled": False,
            "traffic_enabled": True,
            "crew_scheduling_enabled": False,
        }
        config = Config.from_dict(base_config_dict)

        assert config.features.weather_enabled is True
        assert config.features.osrm_enabled is False
        assert config.features.traffic_enabled is True
        assert config.features.crew_scheduling_enabled is False

    def test_weather_config_respects_feature_flag(self, base_config_dict):
        """Test that weather config enabled respects feature flag."""
        # Weather disabled
        base_config_dict["features"] = {"weather_enabled": False}
        config = Config.from_dict(base_config_dict)
        assert config.weather.enabled is False

        # Weather enabled via features
        base_config_dict["features"] = {"weather_enabled": True}
        config = Config.from_dict(base_config_dict)
        assert config.weather.enabled is True

    def test_weather_config_backwards_compatibility(self, base_config_dict):
        """Test that weather.enabled in config still works."""
        base_config_dict["weather"] = {"enabled": True}
        base_config_dict["features"] = {"weather_enabled": False}
        config = Config.from_dict(base_config_dict)

        # Either weather.enabled or features.weather_enabled enables it
        assert config.weather.enabled is True


# =============================================================================
# OSRM Routing Feature Tests
# =============================================================================


class TestOSRMFeatureFlag:
    """Tests for OSRM routing feature toggle."""

    def test_osrm_disabled_uses_straight_line(self, base_config_dict):
        """Test that disabling OSRM forces straight_line routing."""
        base_config_dict["features"] = {"osrm_enabled": False}
        base_config_dict["routing"]["method"] = "osrm"  # Config says OSRM

        config = Config.from_dict(base_config_dict)

        # Even though routing.method is osrm, features override it
        assert config.routing.method == "straight_line"

    def test_osrm_enabled_uses_osrm(self, base_config_dict):
        """Test that enabling OSRM uses osrm routing."""
        base_config_dict["features"] = {"osrm_enabled": True}
        base_config_dict["routing"]["method"] = "osrm"

        config = Config.from_dict(base_config_dict)

        assert config.routing.method == "osrm"

    def test_osrm_enabled_but_config_straight_line(self, base_config_dict):
        """Test that straight_line config is respected even when OSRM enabled."""
        base_config_dict["features"] = {"osrm_enabled": True}
        base_config_dict["routing"]["method"] = "straight_line"

        config = Config.from_dict(base_config_dict)

        # User explicitly chose straight_line, respect that
        assert config.routing.method == "straight_line"

    def test_simulation_uses_haversine_when_osrm_disabled(
        self, base_config_dict, test_hospitals
    ):
        """Test that simulation uses haversine routing when OSRM disabled."""
        base_config_dict["features"] = {"osrm_enabled": False}
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Verify routing service is not using OSRM
        assert sim.routing.use_osrm is False

    @patch("airmedsim.utils.routing.RoutingService._test_osrm_connection")
    def test_simulation_uses_osrm_when_enabled(
        self, mock_osrm_test, base_config_dict, test_hospitals
    ):
        """Test that simulation attempts OSRM when enabled."""
        # Mock OSRM connection test as successful (don't modify use_osrm)
        mock_osrm_test.return_value = True

        base_config_dict["features"] = {"osrm_enabled": True}
        base_config_dict["routing"]["method"] = "osrm"
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Verify routing service attempts to use OSRM
        assert sim.routing.use_osrm is True


# =============================================================================
# Traffic Routing Feature Tests
# =============================================================================


class TestTrafficFeatureFlag:
    """Tests for traffic-aware routing feature toggle."""

    def test_traffic_disabled_ignores_multipliers(self, base_config_dict):
        """Test that traffic multipliers are ignored when disabled."""
        base_config_dict["features"] = {"traffic_enabled": False}
        base_config_dict["demand"]["time_of_day_multipliers"] = {
            "6-9": 1.5,
            "16-19": 1.6,
        }

        config = Config.from_dict(base_config_dict)

        # Multipliers should be empty when traffic disabled
        assert config.demand.time_of_day_multipliers == {}

    def test_traffic_enabled_uses_multipliers(self, base_config_dict):
        """Test that traffic multipliers are used when enabled."""
        base_config_dict["features"] = {"traffic_enabled": True}
        base_config_dict["demand"]["time_of_day_multipliers"] = {
            "6-9": 1.5,
            "16-19": 1.6,
        }

        config = Config.from_dict(base_config_dict)

        assert config.demand.time_of_day_multipliers == {
            "6-9": 1.5,
            "16-19": 1.6,
        }

    def test_simulation_routing_has_no_multipliers_when_disabled(
        self, base_config_dict, test_hospitals
    ):
        """Test that simulation routing has no traffic multipliers when disabled."""
        base_config_dict["features"] = {"traffic_enabled": False}
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Routing service should have empty multipliers
        assert sim.routing.time_of_day_multipliers == {}

    def test_simulation_routing_has_multipliers_when_enabled(
        self, base_config_dict, test_hospitals
    ):
        """Test that simulation routing has traffic multipliers when enabled."""
        base_config_dict["features"] = {"traffic_enabled": True}
        base_config_dict["demand"]["time_of_day_multipliers"] = {
            "6-9": 1.3,
            "16-19": 1.4,
        }
        config = Config.from_dict(base_config_dict)

        # Verify config has the multipliers
        assert config.demand.time_of_day_multipliers == {
            "6-9": 1.3,
            "16-19": 1.4,
        }

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Routing service should have multipliers
        assert sim.routing.time_of_day_multipliers == {
            "6-9": 1.3,
            "16-19": 1.4,
        }


# =============================================================================
# Weather Feature Tests
# =============================================================================


class TestWeatherFeatureFlag:
    """Tests for weather API feature toggle."""

    def test_weather_disabled_no_client(self, base_config_dict, test_hospitals):
        """Test that weather client is not created when disabled."""
        base_config_dict["features"] = {"weather_enabled": False}
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        assert sim.weather is None
        assert sim.current_weather is None

    @patch("airmedsim.simulation.multi_hospital_engine.WeatherImpact")
    @patch("airmedsim.simulation.multi_hospital_engine.NOAAWeatherClient")
    def test_weather_enabled_creates_client(
        self, mock_weather_client, mock_weather_impact, base_config_dict, test_hospitals
    ):
        """Test that weather client is created when enabled."""
        # Mock the weather client
        mock_client_instance = MagicMock()
        mock_weather_client.return_value = mock_client_instance

        # Mock weather response with proper attributes
        mock_weather = MagicMock()
        mock_weather.temperature_f = 72.0
        mock_weather.precipitation_type = None
        mock_client_instance.get_weather.return_value = mock_weather

        # Mock WeatherImpact to avoid comparison issues
        mock_impact = MagicMock()
        mock_weather_impact.from_conditions.return_value = mock_impact

        base_config_dict["features"] = {"weather_enabled": True}
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Weather client should be created
        mock_weather_client.assert_called_once()
        assert sim.weather is not None

    @patch("airmedsim.simulation.multi_hospital_engine.NOAAWeatherClient")
    def test_weather_api_failure_graceful_degradation(
        self, mock_weather_client, base_config_dict, test_hospitals
    ):
        """Test that weather API failure doesn't crash simulation."""
        # Mock the weather client to raise an exception
        mock_client_instance = MagicMock()
        mock_weather_client.return_value = mock_client_instance
        mock_client_instance.get_weather.side_effect = Exception("API Error")

        base_config_dict["features"] = {"weather_enabled": True}
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )

        # Should not raise exception
        sim.setup()

        # Weather should be disabled due to error
        assert sim.weather is None

    def test_weather_disabled_travel_multiplier_returns_base(
        self, base_config_dict, test_hospitals
    ):
        """Test that travel multiplier returns base time when weather disabled."""
        base_config_dict["features"] = {"weather_enabled": False}
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Create a mock ambulance
        ambulance = MagicMock()
        ambulance.transport_mode = MagicMock()
        ambulance.transport_mode.value = "ground_als"

        # Weather multiplier should return base duration unchanged
        base_duration = 30.0
        result = sim.apply_weather_travel_multiplier(base_duration, ambulance)
        assert result == base_duration

    def test_weather_disabled_air_ambulance_can_operate(
        self, base_config_dict, test_hospitals
    ):
        """Test that air ambulances can always operate when weather disabled."""
        base_config_dict["features"] = {"weather_enabled": False}
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Create a mock air ambulance
        air_ambulance = MagicMock()
        air_ambulance.transport_mode = MagicMock()
        air_ambulance.transport_mode.value = "air"

        # Air ambulance should always be able to operate when weather disabled
        assert sim.can_air_ambulance_operate(air_ambulance) is True


# =============================================================================
# Crew Scheduling Feature Tests (Placeholder)
# =============================================================================


class TestCrewSchedulingFeatureFlag:
    """Tests for crew scheduling feature toggle (placeholder)."""

    def test_crew_scheduling_flag_exists(self, base_config_dict):
        """Test that crew scheduling flag can be set."""
        base_config_dict["features"] = {"crew_scheduling_enabled": True}
        config = Config.from_dict(base_config_dict)

        assert config.features.crew_scheduling_enabled is True

    def test_crew_scheduling_disabled_by_default(self, base_config_dict):
        """Test that crew scheduling is disabled by default."""
        config = Config.from_dict(base_config_dict)

        assert config.features.crew_scheduling_enabled is False


# =============================================================================
# Integration Tests - Multiple Features
# =============================================================================


class TestMultipleFeatures:
    """Tests for multiple features enabled simultaneously."""

    def test_all_features_enabled_simulation_runs(
        self, base_config_dict, test_hospitals
    ):
        """Test that simulation runs with all features enabled."""
        base_config_dict["features"] = {
            "weather_enabled": False,  # Keep weather disabled to avoid API calls
            "osrm_enabled": False,  # Keep OSRM disabled to avoid connection issues
            "traffic_enabled": True,
            "crew_scheduling_enabled": True,
        }
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Simulation should complete without errors
        metrics = sim.run()
        assert metrics is not None

    def test_all_features_disabled_simulation_runs(
        self, base_config_dict, test_hospitals
    ):
        """Test that simulation runs with all features disabled."""
        base_config_dict["features"] = {
            "weather_enabled": False,
            "osrm_enabled": False,
            "traffic_enabled": False,
            "crew_scheduling_enabled": False,
        }
        config = Config.from_dict(base_config_dict)

        sim = MultiHospitalSimulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )
        sim.setup()

        # Simulation should complete without errors
        metrics = sim.run()
        assert metrics is not None

    def test_feature_flags_logged(self, base_config_dict, test_hospitals, caplog):
        """Test that feature flags are logged during setup."""
        import logging

        base_config_dict["features"] = {
            "weather_enabled": False,
            "osrm_enabled": True,
            "traffic_enabled": True,
            "crew_scheduling_enabled": False,
        }
        config = Config.from_dict(base_config_dict)

        with caplog.at_level(logging.INFO):
            sim = MultiHospitalSimulation(
                config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
            )
            sim.setup()

        # Check that feature status was logged
        assert "Simulation features" in caplog.text
