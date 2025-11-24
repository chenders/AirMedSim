"""
Integration tests for weather integration in simulation.

These tests verify that weather conditions properly affect simulation behavior:
- Air ambulance availability based on icing/visibility/ceiling/wind
- Ground ambulance travel time multipliers for precipitation
- Weather event logging in simulation metrics

Most tests use mocked weather conditions and will always run.
Tests in TestWeatherWithRealAPI require NOAA API and will be skipped if unavailable.
"""

import copy
import pytest
from unittest.mock import patch
from types import SimpleNamespace
from datetime import datetime, timezone

from airmedsim.simulation.multi_hospital_engine import (
    MultiHospitalSimulation,
    run_multi_hospital_simulation,
)
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.core.entities import Hospital, Location, TransportMode
from airmedsim.weather import (
    NOAAWeatherClient,
    WeatherConditions,
    PrecipitationType,
)


def is_noaa_api_available():
    """Check if NOAA Weather API is accessible."""
    try:
        client = NOAAWeatherClient()
        # Test with Helena, MT coordinates
        weather = client.get_current_weather(46.5891, -112.0391)
        return weather is not None
    except Exception:
        return False


class TestWeatherSimulationIntegration:
    """Integration tests for weather effects in multi-hospital simulation."""

    @pytest.fixture
    def minimal_config(self):
        """Create minimal configuration for testing."""
        config = SimpleNamespace()

        # Simulation config
        config.simulation = SimpleNamespace(
            duration_hours=0.5,  # 30 minutes
            random_seed=42,
        )

        # Demand config
        config.demand = SimpleNamespace(
            arrival_rate_per_hour=2.0,  # 2 patients per hour
            priority_distribution={
                "CRITICAL": 0.2,
                "URGENT": 0.5,
                "STABLE": 0.3,
            },
            condition_distribution={
                "cardiac": 0.3,
                "trauma": 0.3,
                "stroke": 0.2,
                "other": 0.2,
            },
        )

        # Routing config
        config.routing = SimpleNamespace(
            method="haversine",
            osrm_host=None,
        )

        # Operations config
        config.operations = SimpleNamespace(
            dispatch_time_mean=5.0,
            dispatch_time_std=1.0,
            scene_time_mean=15.0,
            scene_time_std=3.0,
            handoff_time_mean=10.0,
            handoff_time_std=2.0,
        )

        # Ambulances (both ground and air)
        config.ambulances = [
            {
                "id": "AMB-G1",
                "transport_mode": "ground_bls",
                "base_lat": 46.5891,
                "base_lon": -112.0391,
                "speed_mph": 50.0,
            },
            {
                "id": "AMB-A1",
                "transport_mode": "air",
                "base_lat": 46.5891,
                "base_lon": -112.0391,
                "speed_mph": 120.0,
            },
        ]

        # Transfer origins
        config.transfer_origins = [
            {
                "id": "ORIGIN-1",
                "name": "Rural Clinic",
                "lat": 46.6,
                "lon": -112.1,
                "arrival_rate": 2.0,
            }
        ]

        # Weather config (disabled by default)
        config.weather = SimpleNamespace(enabled=False)

        return config

    @pytest.fixture
    def test_hospitals(self):
        """Create test hospitals."""
        hospitals = []

        # Destination hospital in Helena
        location = Location(
            latitude=46.5891,
            longitude=-112.0391,
            name="Helena Regional Medical Center",
            id="HOSP-1",
        )
        hospital = Hospital(
            id="HOSP-1",
            name="Helena Regional Medical Center",
            location=location,
            total_beds=100,
            available_beds=50,
            trauma_level=2,
        )
        hospital.type = "General Acute Care Hospitals"
        hospital.has_emergency = True
        hospitals.append(hospital)

        return hospitals

    def test_weather_enabled_vs_disabled_comparison(
        self, minimal_config, test_hospitals
    ):
        """
        Test that weather-enabled simulation produces different results.

        Verifies that enabling weather changes simulation outcomes.
        """
        # Run without weather
        config_no_weather = minimal_config
        config_no_weather.weather.enabled = False
        config_no_weather.simulation.duration_hours = 1.0  # 1 hour
        config_no_weather.transfer_origins[0][
            "arrival_rate"
        ] = 5.0  # 5 per hour guaranteed

        metrics_no_weather = run_multi_hospital_simulation(
            config_no_weather, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )

        # Run with weather - create independent copy to avoid mutation
        config_with_weather = copy.deepcopy(minimal_config)
        config_with_weather.weather.enabled = True
        config_with_weather.simulation.duration_hours = 1.0  # 1 hour
        config_with_weather.transfer_origins[0][
            "arrival_rate"
        ] = 5.0  # 5 per hour guaranteed

        # Mock weather with snow to ensure measurable difference
        snow_weather = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5891,
            longitude=-112.0391,
            temperature=-5.0,
            precipitation_probability=80.0,
            precipitation_type=PrecipitationType.SNOW,
        )

        with patch.object(NOAAWeatherClient, "get_weather", return_value=snow_weather):
            metrics_with_weather = run_multi_hospital_simulation(
                config_with_weather, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
            )

        # Both should have run successfully
        assert metrics_no_weather is not None
        assert metrics_with_weather is not None

        # Weather events should only appear in weather-enabled run
        weather_events_no_weather = [
            e for e in metrics_no_weather.events if "weather_temp_f" in e
        ]
        weather_events_with_weather = [
            e for e in metrics_with_weather.events if "weather_temp_f" in e
        ]

        assert len(weather_events_no_weather) == 0
        assert len(weather_events_with_weather) > 0

    def test_air_ambulance_weather_restrictions(self, minimal_config, test_hospitals):
        """
        Test that air ambulances are restricted in poor weather.

        Uses mocked weather conditions to ensure consistent test behavior.
        """
        # Create config with air ambulance only
        config = minimal_config
        config.ambulances = [
            {
                "id": "AMB-A1",
                "transport_mode": "air",
                "base_lat": 46.5891,
                "base_lon": -112.0391,
                "speed_mph": 120.0,
            }
        ]
        config.weather.enabled = True

        # Mock weather with icing conditions (restricts air ambulances)
        icing_weather = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5891,
            longitude=-112.0391,
            temperature=-2.0,  # Below freezing (Celsius)
            ice_accumulation=0.5,  # Ice accumulating
            sky_cover=80.0,  # Cloudy
        )

        with patch.object(NOAAWeatherClient, "get_weather", return_value=icing_weather):
            sim = MultiHospitalSimulation(
                config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
            )
            sim.setup()

            # Verify weather was initialized
            assert sim.weather is not None
            assert sim.current_weather is not None

            # Check that air ambulance is restricted
            air_ambulance = sim.ambulances[0]
            assert air_ambulance.transport_mode == TransportMode.AIR
            can_operate = sim.can_air_ambulance_operate(air_ambulance)
            assert can_operate is False

    def test_ground_ambulance_travel_time_multiplier(
        self, minimal_config, test_hospitals
    ):
        """
        Test that ground ambulance travel times are multiplied by weather.

        Uses mocked weather to ensure consistent precipitation conditions.
        """
        config = minimal_config
        config.weather.enabled = True

        # Mock weather with heavy snow (1.5x multiplier)
        snow_weather = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5891,
            longitude=-112.0391,
            temperature=-2.0,  # Below freezing (Celsius)
            precipitation_probability=80.0,
            precipitation_type=PrecipitationType.SNOW,
        )

        with patch.object(NOAAWeatherClient, "get_weather", return_value=snow_weather):
            sim = MultiHospitalSimulation(
                config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
            )
            sim.setup()

            # Verify weather impact
            from airmedsim.weather import WeatherImpact

            impact = WeatherImpact.from_conditions(sim.current_weather)
            assert impact.ground_travel_multiplier == 1.5

            # Test multiplier application
            ground_ambulance = [
                a
                for a in sim.ambulances
                if a.transport_mode
                in [
                    TransportMode.GROUND_BLS,
                    TransportMode.GROUND_ALS,
                    TransportMode.GROUND_CCT,
                ]
            ][0]

            base_duration = 60.0  # 60 minutes
            adjusted_duration = sim.apply_weather_travel_multiplier(
                base_duration, ground_ambulance
            )

            assert adjusted_duration == 90.0  # 60 * 1.5

    def test_weather_event_logging(self, minimal_config, test_hospitals):
        """
        Test that weather information is logged in simulation events.

        Verifies that dispatch events contain weather data when enabled.
        """
        config = minimal_config
        config.weather.enabled = True

        # Mock weather with rain
        rain_weather = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5891,
            longitude=-112.0391,
            temperature=13.0,  # 55.4°F in Celsius
            precipitation_probability=70.0,
            precipitation_type=PrecipitationType.RAIN,
            wind_speed=6.7,  # 15 mph in m/s
            visibility=12875,  # 8 miles in meters
        )

        with patch.object(NOAAWeatherClient, "get_weather", return_value=rain_weather):
            metrics = run_multi_hospital_simulation(
                config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
            )

            # Find dispatch events with weather data
            dispatch_events = [
                e for e in metrics.events if e.get("event") == "ambulance_dispatched"
            ]

            if dispatch_events:
                event = dispatch_events[0]

                # Verify weather fields are present
                assert "weather_temp_f" in event
                assert "weather_precipitation" in event
                assert "weather_travel_multiplier" in event
                assert "weather_air_available" in event

                # Verify values make sense
                assert event["weather_temp_f"] == pytest.approx(
                    55.4, abs=0.1
                )  # 13°C = 55.4°F
                assert event["weather_precipitation"] == "rain"
                assert event["weather_travel_multiplier"] == 1.15  # Rain multiplier
                assert (
                    event["weather_air_available"] is True
                )  # Rain doesn't restrict air

    def test_air_vs_ground_weather_differential(self, minimal_config, test_hospitals):
        """
        Test that air ambulances are not affected by ground precipitation multipliers.

        Verifies that air transport maintains base duration even in snow/rain.
        """
        config = minimal_config
        config.weather.enabled = True

        # Mock weather with snow (affects ground, not air)
        snow_weather = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5891,
            longitude=-112.0391,
            temperature=-2.0,  # Below freezing (Celsius)
            precipitation_probability=80.0,
            precipitation_type=PrecipitationType.SNOW,
        )

        with patch.object(NOAAWeatherClient, "get_weather", return_value=snow_weather):
            sim = MultiHospitalSimulation(
                config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
            )
            sim.setup()

            ground_ambulance = [
                a
                for a in sim.ambulances
                if a.transport_mode
                in [
                    TransportMode.GROUND_BLS,
                    TransportMode.GROUND_ALS,
                    TransportMode.GROUND_CCT,
                ]
            ][0]
            air_ambulance = [
                a for a in sim.ambulances if a.transport_mode == TransportMode.AIR
            ][0]

            base_duration = 60.0

            # Ground should be multiplied
            ground_duration = sim.apply_weather_travel_multiplier(
                base_duration, ground_ambulance
            )
            assert ground_duration == 90.0  # 1.5x for snow

            # Air should not be affected by precipitation
            air_duration = sim.apply_weather_travel_multiplier(
                base_duration, air_ambulance
            )
            assert air_duration == 60.0  # No multiplier

    def test_weather_api_failure_graceful_degradation(
        self, minimal_config, test_hospitals
    ):
        """
        Test that simulation continues if weather API fails.

        Verifies graceful degradation when weather service is unavailable.
        """
        config = minimal_config
        config.weather.enabled = True

        # Mock weather API to raise exception
        with patch.object(
            NOAAWeatherClient,
            "get_weather",
            side_effect=Exception("API unavailable"),
        ):
            sim = MultiHospitalSimulation(
                config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
            )
            # Don't call setup() here - run() will call it with the mock still active

            # Simulation should still run without errors
            metrics = sim.run()
            assert metrics is not None

            # Weather should be disabled after failure
            assert sim.weather is None
            assert sim.current_weather is None

            # No weather events should be logged
            weather_events = [e for e in metrics.events if "weather_temp_f" in e]
            assert len(weather_events) == 0


@pytest.mark.skipif(
    not is_noaa_api_available(),
    reason="NOAA Weather API not available",
)
class TestWeatherWithRealAPI:
    """Integration tests using real NOAA API (when available)."""

    @pytest.fixture
    def minimal_config(self):
        """Create minimal configuration."""
        config = SimpleNamespace()
        config.simulation = SimpleNamespace(duration_hours=0.1, random_seed=42)
        config.demand = SimpleNamespace(
            arrival_rate_per_hour=1.0,
            priority_distribution={"CRITICAL": 0.2, "URGENT": 0.5, "STABLE": 0.3},
            condition_distribution={
                "cardiac": 0.3,
                "trauma": 0.3,
                "stroke": 0.2,
                "other": 0.2,
            },
        )
        config.routing = SimpleNamespace(method="haversine", osrm_host=None)
        config.operations = SimpleNamespace(
            dispatch_time_mean=5.0,
            dispatch_time_std=1.0,
            scene_time_mean=15.0,
            scene_time_std=3.0,
            handoff_time_mean=10.0,
            handoff_time_std=2.0,
        )
        config.ambulances = [
            {
                "id": "AMB-1",
                "transport_mode": "ground_bls",
                "base_lat": 46.5891,
                "base_lon": -112.0391,
                "speed_mph": 50.0,
            }
        ]
        config.transfer_origins = [
            {
                "id": "ORIGIN-1",
                "name": "Rural Clinic",
                "lat": 46.6,
                "lon": -112.1,
                "arrival_rate": 1.0,
            }
        ]
        config.weather = SimpleNamespace(enabled=True)
        return config

    @pytest.fixture
    def test_hospitals(self):
        """Create test hospitals."""
        location = Location(46.5891, -112.0391, "Helena Hospital", "HOSP-1")
        hospital = Hospital(
            id="HOSP-1",
            name="Helena Hospital",
            location=location,
            total_beds=100,
            available_beds=50,
            trauma_level=2,
        )
        hospital.type = "General"
        hospital.has_emergency = True
        return [hospital]

    def test_real_weather_data_retrieval(self, minimal_config, test_hospitals):
        """
        Test simulation with real NOAA weather data.

        This test uses the actual NOAA API to verify end-to-end integration.
        """
        config = minimal_config
        config.weather.enabled = True

        # Run simulation with real weather
        metrics = run_multi_hospital_simulation(
            config, test_hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )

        assert metrics is not None

        # Check if any dispatch events occurred
        dispatch_events = [
            e for e in metrics.events if e.get("event") == "ambulance_dispatched"
        ]

        # If events occurred, verify weather data is present
        if dispatch_events:
            event = dispatch_events[0]

            # Should have weather fields
            assert "weather_temp_f" in event
            assert "weather_travel_multiplier" in event
            assert "weather_air_available" in event

            # Temperature should be reasonable (Montana: -40F to 110F)
            temp = event["weather_temp_f"]
            assert -50 < temp < 120

            # Multiplier should be 1.0-2.0 range
            multiplier = event["weather_travel_multiplier"]
            assert 1.0 <= multiplier <= 2.0
