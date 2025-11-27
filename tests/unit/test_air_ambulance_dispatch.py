"""
Unit tests for air ambulance dispatch behavior with weather conditions.

Tests that air ambulances (helicopters and fixed-wing) are correctly dispatched
when weather conditions allow, and correctly restricted when they don't.
"""

import pytest
from datetime import datetime
from airmedsim.core.entities import (
    Patient,
    Hospital,
    Ambulance,
    TransferRequest,
    Location,
    Priority,
    TransportMode,
)
from airmedsim.simulation.dispatch import ClosestAvailableDispatch
from airmedsim.utils.routing import RoutingService
from airmedsim.weather.weather_conditions import (
    WeatherConditions,
    WeatherImpact,
    PrecipitationType,
)


@pytest.fixture
def routing_service():
    """Create a routing service for tests (haversine only)."""
    return RoutingService(use_osrm=False)


@pytest.fixture
def test_locations():
    """Create test locations in Montana."""
    return {
        "origin": Location(46.5, -111.5, "Origin Hospital"),
        "nearby_dest": Location(46.6, -111.6, "Nearby Hospital"),
        "air_base": Location(46.5829746, -111.9966801, "Air Base Helena"),
        "ground_base": Location(46.4, -111.3, "Ground Base"),  # Closer to origin
    }


@pytest.fixture
def test_hospitals(test_locations):
    """Create test hospital."""
    nearby = Hospital(
        id="NEARBY",
        name="Nearby Hospital",
        location=test_locations["nearby_dest"],
        total_beds=50,
        available_beds=10,
    )
    nearby.has_emergency = True
    nearby.type = "Acute Care Hospitals"
    return {"nearby": nearby}


@pytest.fixture
def air_ambulance(test_locations):
    """Create an air ambulance (helicopter)."""
    return Ambulance(
        id="AIR001",
        transport_mode=TransportMode.AIR,
        base_location=test_locations["air_base"],
        speed_mph=135.0,  # H125 cruising speed
        max_range_miles=350.0,  # Round-trip mission range
    )


@pytest.fixture
def fixed_wing_ambulance(test_locations):
    """Create a fixed-wing ambulance."""
    return Ambulance(
        id="FW001",
        transport_mode=TransportMode.AIR_FIXED_WING,
        base_location=test_locations["air_base"],
        speed_mph=280.0,  # King Air cruising speed
        max_range_miles=800.0,
    )


@pytest.fixture
def ground_ambulance(test_locations):
    """Create a ground ambulance."""
    return Ambulance(
        id="ALS001",
        transport_mode=TransportMode.GROUND_ALS,
        base_location=test_locations["ground_base"],  # Closer to origin
        speed_mph=55.0,
    )


class TestWeatherConditionsImpact:
    """Test how different weather conditions affect air ambulance availability."""

    def test_clear_weather_allows_air_ambulance(self):
        """Clear weather should allow air ambulance operations."""
        weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=20.0,  # 20°C (68°F) - warm
            precipitation_type=PrecipitationType.NONE,
            visibility=16000,  # 10 miles - excellent
            ceiling_height=3000,  # ~10,000 feet - high ceiling
            wind_speed=5.0,  # Light wind
            sky_cover=20,  # Partly cloudy
        )

        impact = WeatherImpact.from_conditions(weather)
        assert not impact.air_ambulance_restricted
        assert impact.air_restriction_reason is None

    def test_cold_with_moisture_causes_icing_restriction(self):
        """Cold temperatures with moisture should restrict air ambulances."""
        weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=-5.0,  # -5°C (23°F) - freezing
            precipitation_type=PrecipitationType.NONE,
            visibility=16000,
            ceiling_height=3000,
            wind_speed=5.0,
            sky_cover=60,  # Overcast - moisture present
        )

        impact = WeatherImpact.from_conditions(weather)
        assert impact.air_ambulance_restricted
        assert impact.air_restriction_reason == "Icing conditions"

    def test_low_visibility_restricts_air_ambulance(self):
        """Low visibility should restrict air ambulance operations."""
        weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=15.0,
            precipitation_type=PrecipitationType.NONE,
            visibility=3000,  # ~2 miles - below 3 mile VFR minimum
            ceiling_height=3000,
            wind_speed=5.0,
        )

        impact = WeatherImpact.from_conditions(weather)
        assert impact.air_ambulance_restricted
        assert "Visibility" in impact.air_restriction_reason

    def test_low_ceiling_restricts_air_ambulance(self):
        """Low ceiling should restrict air ambulance operations."""
        weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=15.0,
            precipitation_type=PrecipitationType.NONE,
            visibility=16000,
            ceiling_height=200,  # ~650 feet - below 1000 foot VFR minimum
            wind_speed=5.0,
        )

        impact = WeatherImpact.from_conditions(weather)
        assert impact.air_ambulance_restricted
        assert "Ceiling" in impact.air_restriction_reason

    def test_high_wind_restricts_air_ambulance(self):
        """High winds should restrict air ambulance operations."""
        weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=15.0,
            precipitation_type=PrecipitationType.NONE,
            visibility=16000,
            ceiling_height=3000,
            wind_speed=20.0,  # ~45 mph - above 30 knot threshold
        )

        impact = WeatherImpact.from_conditions(weather)
        assert impact.air_ambulance_restricted
        assert "Wind" in impact.air_restriction_reason

    def test_mild_cold_without_moisture_allows_air_ambulance(self):
        """Cold but dry weather should allow air ambulance operations."""
        weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=-5.0,  # -5°C (23°F) - freezing
            precipitation_type=PrecipitationType.NONE,
            visibility=16000,
            ceiling_height=3000,
            wind_speed=5.0,
            sky_cover=30,  # Low cloud cover - minimal moisture
            precipitation_probability=10,  # Low probability
        )

        impact = WeatherImpact.from_conditions(weather)
        # Should NOT be restricted because sky_cover < 50 and precip_prob < 30
        assert not impact.air_ambulance_restricted

    def test_above_freezing_with_clouds_allows_air_ambulance(self):
        """Above freezing temperatures with clouds should allow operations."""
        weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=5.0,  # 5°C (41°F) - above freezing
            precipitation_type=PrecipitationType.NONE,
            visibility=16000,
            ceiling_height=3000,
            wind_speed=5.0,
            sky_cover=70,  # Overcast
        )

        impact = WeatherImpact.from_conditions(weather)
        # Should NOT be restricted because temp > 0°C
        assert not impact.air_ambulance_restricted


class TestAirAmbulanceIsAirTransport:
    """Test the is_air_transport() method on TransportMode."""

    def test_helicopter_is_air_transport(self):
        """Helicopter (AIR) should be identified as air transport."""
        assert TransportMode.AIR.is_air_transport()

    def test_fixed_wing_is_air_transport(self):
        """Fixed-wing should be identified as air transport."""
        assert TransportMode.AIR_FIXED_WING.is_air_transport()

    def test_ground_bls_is_not_air_transport(self):
        """Ground BLS should not be identified as air transport."""
        assert not TransportMode.GROUND_BLS.is_air_transport()

    def test_ground_als_is_not_air_transport(self):
        """Ground ALS should not be identified as air transport."""
        assert not TransportMode.GROUND_ALS.is_air_transport()

    def test_ground_cct_is_not_air_transport(self):
        """Ground CCT should not be identified as air transport."""
        assert not TransportMode.GROUND_CCT.is_air_transport()


class TestAirAmbulanceDispatchSelection:
    """Test air ambulance selection in dispatch algorithm."""

    def test_air_ambulance_selected_when_only_option(
        self,
        air_ambulance,
        test_hospitals,
        test_locations,
        routing_service,
    ):
        """Air ambulance should be selected when it's the only option."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        # Only air ambulance available
        available = [air_ambulance]

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        assert selected == air_ambulance

    def test_fixed_wing_ambulance_selected_when_only_option(
        self,
        fixed_wing_ambulance,
        test_hospitals,
        test_locations,
        routing_service,
    ):
        """Fixed-wing ambulance should be selected when it's the only option."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        # Only fixed-wing ambulance available
        available = [fixed_wing_ambulance]

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        assert selected == fixed_wing_ambulance

    def test_air_ambulance_is_suitable_for_all_priorities(
        self,
        air_ambulance,
    ):
        """Air ambulance should be suitable for all patient priority levels."""
        dispatcher = ClosestAvailableDispatch()

        for priority in [Priority.CRITICAL, Priority.URGENT, Priority.STABLE]:
            patient = Patient(priority=priority)
            assert dispatcher._is_ambulance_suitable(air_ambulance, patient)

    def test_fixed_wing_is_suitable_for_all_priorities(
        self,
        fixed_wing_ambulance,
    ):
        """Fixed-wing ambulance should be suitable for all patient priority levels."""
        dispatcher = ClosestAvailableDispatch()

        for priority in [Priority.CRITICAL, Priority.URGENT, Priority.STABLE]:
            patient = Patient(priority=priority)
            assert dispatcher._is_ambulance_suitable(fixed_wing_ambulance, patient)

    def test_closest_ambulance_selected_among_air_options(
        self,
        test_hospitals,
        test_locations,
        routing_service,
    ):
        """When multiple air ambulances available, closest should be selected."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        # Create two air ambulances at different locations
        air_close = Ambulance(
            id="AIR_CLOSE",
            transport_mode=TransportMode.AIR,
            base_location=Location(46.55, -111.55, "Close Air Base"),  # Closer
            speed_mph=135.0,
            max_range_miles=350.0,
        )
        air_far = Ambulance(
            id="AIR_FAR",
            transport_mode=TransportMode.AIR,
            base_location=Location(47.0, -112.0, "Far Air Base"),  # Farther
            speed_mph=135.0,
            max_range_miles=350.0,
        )

        available = [air_far, air_close]  # Intentionally put far one first

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        # Should select the closer air ambulance
        assert selected == air_close


class TestAirAmbulanceRangeCheck:
    """Test air ambulance range limitations."""

    def test_air_ambulance_within_range_is_reachable(
        self,
        air_ambulance,
        test_locations,
        routing_service,
    ):
        """Air ambulance should reach destinations within its range."""
        dispatcher = ClosestAvailableDispatch()

        can_reach = dispatcher._can_ambulance_reach(
            air_ambulance,
            test_locations["origin"],
            test_locations["nearby_dest"],
            routing_service,
        )
        assert can_reach

    def test_air_ambulance_beyond_range_is_not_reachable(
        self,
        test_locations,
        routing_service,
    ):
        """Air ambulance should not reach destinations beyond its range."""
        dispatcher = ClosestAvailableDispatch()

        # Create air ambulance with short range
        short_range_air = Ambulance(
            id="AIR_SHORT",
            transport_mode=TransportMode.AIR,
            base_location=test_locations["air_base"],
            speed_mph=135.0,
            max_range_miles=10.0,  # Very short range
        )

        # Far destination - should exceed 10 mile range
        far_dest = Location(48.5, -114.0, "Far Hospital")

        can_reach = dispatcher._can_ambulance_reach(
            short_range_air,
            test_locations["origin"],
            far_dest,
            routing_service,
        )
        assert not can_reach


class TestSimulationEngineAirDispatch:
    """Test air ambulance dispatch in the simulation engine context."""

    def test_air_ambulance_dispatch_without_weather_service(self):
        """Air ambulances should be dispatchable without weather service."""
        from airmedsim.simulation.multi_hospital_engine import (
            MultiHospitalSimulation,
        )
        from airmedsim.utils.config import Config

        # Create minimal config without weather using from_dict
        config = Config.from_dict(
            {
                "simulation": {
                    "duration_hours": 1.0,
                    "warm_up_hours": 0.0,
                    "replications": 1,
                    "random_seed": 42,
                },
                "demand": {
                    "arrival_rate_per_hour": 1.0,
                    "priority_distribution": {
                        "critical": 0.5,
                        "urgent": 0.3,
                        "stable": 0.2,
                    },
                    "condition_distribution": {
                        "cardiac": 0.3,
                        "trauma": 0.3,
                        "stroke": 0.2,
                        "respiratory": 0.1,
                        "other": 0.1,
                    },
                },
                "routing": {"method": "haversine"},
                "features": {"weather_enabled": False},  # No weather
                # Provide transfer_origins to avoid auto-generation that requires h.type
                "transfer_origins": [
                    {
                        "id": "origin_1",
                        "name": "Origin Hospital",
                        "lat": 46.4,
                        "lon": -111.4,
                        "arrival_rate": 0.5,
                    }
                ],
            }
        )

        # Create hospitals and ambulances
        hospital = Hospital(
            id="TEST_HOSPITAL",
            name="Test Hospital",
            location=Location(46.5, -111.5, "Test Hospital"),
            total_beds=50,
            available_beds=10,
        )

        # Create engine without weather
        engine = MultiHospitalSimulation(config, [hospital])
        engine.setup()

        # Create an air ambulance
        air_ambulance = Ambulance(
            id="AIR001",
            transport_mode=TransportMode.AIR,
            base_location=Location(46.5829746, -111.9966801, "Air Base"),
            speed_mph=135.0,
            max_range_miles=350.0,
        )

        # Check that air ambulance can operate (no weather = no restrictions)
        can_operate = engine.can_air_ambulance_operate(air_ambulance)
        assert can_operate, "Air ambulance should be able to operate without weather"

    def test_air_ambulance_restricted_by_bad_weather_when_restrictions_enabled(self):
        """Air ambulances should be restricted when weather is bad AND restrictions enabled."""
        from airmedsim.simulation.multi_hospital_engine import (
            MultiHospitalSimulation,
        )
        from airmedsim.utils.config import Config

        config = Config.from_dict(
            {
                "simulation": {
                    "duration_hours": 1.0,
                    "warm_up_hours": 0.0,
                    "replications": 1,
                    "random_seed": 42,
                },
                "demand": {
                    "arrival_rate_per_hour": 1.0,
                    "priority_distribution": {
                        "critical": 0.5,
                        "urgent": 0.3,
                        "stable": 0.2,
                    },
                    "condition_distribution": {
                        "cardiac": 0.3,
                        "trauma": 0.3,
                        "stroke": 0.2,
                        "respiratory": 0.1,
                        "other": 0.1,
                    },
                },
                "routing": {"method": "haversine"},
                "features": {
                    "weather_enabled": False,
                    "air_weather_restrictions_enabled": True,  # Enable air weather restrictions
                },
                "transfer_origins": [
                    {
                        "id": "origin_1",
                        "name": "Origin Hospital",
                        "lat": 46.4,
                        "lon": -111.4,
                        "arrival_rate": 0.5,
                    }
                ],
            }
        )

        hospital = Hospital(
            id="TEST_HOSPITAL",
            name="Test Hospital",
            location=Location(46.5, -111.5, "Test Hospital"),
            total_beds=50,
            available_beds=10,
        )

        engine = MultiHospitalSimulation(config, [hospital])
        engine.setup()

        # Enable weather checking by setting a truthy value
        # (normally this is the NOAAWeatherClient, but any truthy value works for the check)
        engine.weather = True  # Enable weather path in can_air_ambulance_operate

        # Manually set bad weather (simulating icing conditions)
        engine.current_weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=-10.0,  # Freezing
            precipitation_type=PrecipitationType.SNOW,  # Active precipitation
            visibility=16000,
            ceiling_height=3000,
            wind_speed=5.0,
        )

        air_ambulance = Ambulance(
            id="AIR001",
            transport_mode=TransportMode.AIR,
            base_location=Location(46.5829746, -111.9966801, "Air Base"),
            speed_mph=135.0,
            max_range_miles=350.0,
        )

        can_operate = engine.can_air_ambulance_operate(air_ambulance)
        assert (
            not can_operate
        ), "Air ambulance should be restricted in icing conditions when restrictions enabled"

    def test_air_ambulance_operates_in_bad_weather_when_restrictions_disabled(self):
        """Air ambulances should operate in bad weather when restrictions are disabled (default)."""
        from airmedsim.simulation.multi_hospital_engine import (
            MultiHospitalSimulation,
        )
        from airmedsim.utils.config import Config

        config = Config.from_dict(
            {
                "simulation": {
                    "duration_hours": 1.0,
                    "warm_up_hours": 0.0,
                    "replications": 1,
                    "random_seed": 42,
                },
                "demand": {
                    "arrival_rate_per_hour": 1.0,
                    "priority_distribution": {
                        "critical": 0.5,
                        "urgent": 0.3,
                        "stable": 0.2,
                    },
                    "condition_distribution": {
                        "cardiac": 0.3,
                        "trauma": 0.3,
                        "stroke": 0.2,
                        "respiratory": 0.1,
                        "other": 0.1,
                    },
                },
                "routing": {"method": "haversine"},
                "features": {
                    "weather_enabled": True,
                    # air_weather_restrictions_enabled defaults to False
                },
                "transfer_origins": [
                    {
                        "id": "origin_1",
                        "name": "Origin Hospital",
                        "lat": 46.4,
                        "lon": -111.4,
                        "arrival_rate": 0.5,
                    }
                ],
            }
        )

        hospital = Hospital(
            id="TEST_HOSPITAL",
            name="Test Hospital",
            location=Location(46.5, -111.5, "Test Hospital"),
            total_beds=50,
            available_beds=10,
        )

        engine = MultiHospitalSimulation(config, [hospital])
        engine.setup()

        # Enable weather checking
        engine.weather = True

        # Set bad weather (icing conditions) - would restrict if restrictions were enabled
        engine.current_weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=-10.0,  # Freezing
            precipitation_type=PrecipitationType.SNOW,  # Active precipitation
            visibility=16000,
            ceiling_height=3000,
            wind_speed=5.0,
        )

        air_ambulance = Ambulance(
            id="AIR001",
            transport_mode=TransportMode.AIR,
            base_location=Location(46.5829746, -111.9966801, "Air Base"),
            speed_mph=135.0,
            max_range_miles=350.0,
        )

        can_operate = engine.can_air_ambulance_operate(air_ambulance)
        assert (
            can_operate
        ), "Air ambulance should operate in bad weather when restrictions disabled"

    def test_ground_ambulance_not_affected_by_air_weather_restrictions(self):
        """Ground ambulances should not be affected by air weather restrictions."""
        from airmedsim.simulation.multi_hospital_engine import (
            MultiHospitalSimulation,
        )
        from airmedsim.utils.config import Config

        config = Config.from_dict(
            {
                "simulation": {
                    "duration_hours": 1.0,
                    "warm_up_hours": 0.0,
                    "replications": 1,
                    "random_seed": 42,
                },
                "demand": {
                    "arrival_rate_per_hour": 1.0,
                    "priority_distribution": {
                        "critical": 0.5,
                        "urgent": 0.3,
                        "stable": 0.2,
                    },
                    "condition_distribution": {
                        "cardiac": 0.3,
                        "trauma": 0.3,
                        "stroke": 0.2,
                        "respiratory": 0.1,
                        "other": 0.1,
                    },
                },
                "routing": {"method": "haversine"},
                "features": {"weather_enabled": False},
                "transfer_origins": [
                    {
                        "id": "origin_1",
                        "name": "Origin Hospital",
                        "lat": 46.4,
                        "lon": -111.4,
                        "arrival_rate": 0.5,
                    }
                ],
            }
        )

        hospital = Hospital(
            id="TEST_HOSPITAL",
            name="Test Hospital",
            location=Location(46.5, -111.5, "Test Hospital"),
            total_beds=50,
            available_beds=10,
        )

        engine = MultiHospitalSimulation(config, [hospital])
        engine.setup()

        # Enable weather checking
        engine.weather = True

        # Set weather that restricts air ambulances
        engine.current_weather = WeatherConditions(
            timestamp=datetime.now(),
            latitude=46.5,
            longitude=-111.5,
            temperature=-10.0,
            precipitation_type=PrecipitationType.SNOW,
            visibility=16000,
            ceiling_height=3000,
            wind_speed=5.0,
        )

        ground_ambulance = Ambulance(
            id="ALS001",
            transport_mode=TransportMode.GROUND_ALS,
            base_location=Location(46.4, -111.3, "Ground Base"),
            speed_mph=55.0,
        )

        # Ground ambulance should be able to operate regardless of air restrictions
        can_operate = engine.can_air_ambulance_operate(ground_ambulance)
        assert (
            can_operate
        ), "Ground ambulance should not be affected by air restrictions"
