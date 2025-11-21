"""
Unit tests for dispatch algorithms with multiple ambulance types.

Tests vehicle type matching, range limitations, and capability-based selection.
"""

import pytest
from airmedsim.core.entities import (
    Patient,
    Hospital,
    Ambulance,
    TransferRequest,
    Location,
    Priority,
    TransportMode,
)
from airmedsim.simulation.dispatch import (
    ClosestAvailableDispatch,
    DispatchStrategy,
    get_dispatch_algorithm,
)
from airmedsim.utils.routing import RoutingService


@pytest.fixture
def routing_service():
    """Create a routing service for tests (haversine only)."""
    return RoutingService(use_osrm=False)


@pytest.fixture
def test_locations():
    """Create test locations."""
    return {
        "origin": Location(46.5, -111.5, "Origin Hospital"),
        "nearby_dest": Location(46.6, -111.6, "Nearby Hospital"),
        "far_dest": Location(48.5, -114.0, "Far Hospital"),  # ~200 miles away
        "base_helena": Location(46.5829746, -111.9966801, "Helena Base"),
        "base_missoula": Location(46.8751479, -114.0002654, "Missoula Base"),
    }


@pytest.fixture
def test_hospitals(test_locations):
    """Create test hospitals."""
    nearby = Hospital(
        id="NEARBY",
        name="Nearby Hospital",
        location=test_locations["nearby_dest"],
        total_beds=50,
        available_beds=10,
    )
    nearby.has_emergency = True

    far = Hospital(
        id="FAR",
        name="Far Hospital",
        location=test_locations["far_dest"],
        total_beds=100,
        available_beds=20,
    )
    far.has_emergency = True

    return {"nearby": nearby, "far": far}


@pytest.fixture
def test_ambulances(test_locations):
    """Create diverse ambulance fleet."""
    return {
        "bls": Ambulance(
            id="BLS001",
            transport_mode=TransportMode.GROUND_BLS,
            base_location=test_locations["base_helena"],
            speed_mph=45.0,
        ),
        "als": Ambulance(
            id="ALS001",
            transport_mode=TransportMode.GROUND_ALS,
            base_location=test_locations["base_helena"],
            speed_mph=55.0,
        ),
        "cct": Ambulance(
            id="CCT001",
            transport_mode=TransportMode.GROUND_CCT,
            base_location=test_locations["base_helena"],
            speed_mph=50.0,
        ),
        "air": Ambulance(
            id="AIR001",
            transport_mode=TransportMode.AIR,
            base_location=test_locations["base_helena"],
            speed_mph=150.0,
            max_range_miles=175.0,
        ),
    }


class TestAmbulanceSuitability:
    """Test vehicle capability matching for different patient types."""

    def test_air_ambulance_handles_all_patients(
        self, test_ambulances, routing_service
    ):
        """Air ambulances should be suitable for all patient priority levels."""
        dispatcher = ClosestAvailableDispatch()
        air_ambulance = test_ambulances["air"]

        # Test all priority levels
        for priority in [Priority.CRITICAL, Priority.URGENT, Priority.STABLE]:
            patient = Patient(priority=priority)
            assert dispatcher._is_ambulance_suitable(air_ambulance, patient)

    def test_cct_handles_all_ground_patients(self, test_ambulances):
        """CCT should handle all patient types."""
        dispatcher = ClosestAvailableDispatch()
        cct_ambulance = test_ambulances["cct"]

        for priority in [Priority.CRITICAL, Priority.URGENT, Priority.STABLE]:
            patient = Patient(priority=priority)
            assert dispatcher._is_ambulance_suitable(cct_ambulance, patient)

    def test_als_handles_critical_and_urgent(self, test_ambulances):
        """ALS should handle critical and urgent, but not stable (ideally)."""
        dispatcher = ClosestAvailableDispatch()
        als_ambulance = test_ambulances["als"]

        # Should handle critical and urgent
        assert dispatcher._is_ambulance_suitable(
            als_ambulance, Patient(priority=Priority.CRITICAL)
        )
        assert dispatcher._is_ambulance_suitable(
            als_ambulance, Patient(priority=Priority.URGENT)
        )

        # Should NOT handle stable (should use BLS)
        assert not dispatcher._is_ambulance_suitable(
            als_ambulance, Patient(priority=Priority.STABLE)
        )

    def test_bls_handles_only_stable(self, test_ambulances):
        """BLS should only handle stable patients."""
        dispatcher = ClosestAvailableDispatch()
        bls_ambulance = test_ambulances["bls"]

        # Should handle stable
        assert dispatcher._is_ambulance_suitable(
            bls_ambulance, Patient(priority=Priority.STABLE)
        )

        # Should NOT handle critical or urgent
        assert not dispatcher._is_ambulance_suitable(
            bls_ambulance, Patient(priority=Priority.CRITICAL)
        )
        assert not dispatcher._is_ambulance_suitable(
            bls_ambulance, Patient(priority=Priority.URGENT)
        )


class TestRangeLimitations:
    """Test air ambulance range checking."""

    def test_ground_ambulance_unlimited_range(
        self, test_ambulances, test_locations, routing_service
    ):
        """Ground ambulances should have unlimited range."""
        dispatcher = ClosestAvailableDispatch()
        ground_ambulance = test_ambulances["als"]

        # Should be able to reach very far destination
        can_reach = dispatcher._can_ambulance_reach(
            ground_ambulance,
            test_locations["origin"],
            test_locations["far_dest"],
            routing_service,
        )
        assert can_reach

    def test_air_ambulance_within_range(
        self, test_ambulances, test_locations, routing_service
    ):
        """Air ambulance should accept missions within range."""
        dispatcher = ClosestAvailableDispatch()
        air_ambulance = test_ambulances["air"]

        # Nearby destination should be within 175 mile range
        can_reach = dispatcher._can_ambulance_reach(
            air_ambulance,
            test_locations["origin"],
            test_locations["nearby_dest"],
            routing_service,
        )
        assert can_reach

    def test_air_ambulance_exceeds_range(
        self, test_ambulances, test_locations, routing_service
    ):
        """Air ambulance should reject missions beyond range."""
        dispatcher = ClosestAvailableDispatch()
        air_ambulance = test_ambulances["air"]

        # Far destination (~200 miles) should exceed 175 mile range
        # Total mission: base -> origin -> dest -> base
        can_reach = dispatcher._can_ambulance_reach(
            air_ambulance,
            test_locations["origin"],
            test_locations["far_dest"],
            routing_service,
        )
        # This should be False because total round trip exceeds 175 miles
        assert not can_reach

    def test_air_ambulance_no_range_limit(self, test_locations, routing_service):
        """Air ambulance without max_range should have unlimited range."""
        dispatcher = ClosestAvailableDispatch()

        # Create air ambulance without range limit
        unlimited_air = Ambulance(
            id="AIR_UNLIMITED",
            transport_mode=TransportMode.AIR,
            base_location=test_locations["base_helena"],
            speed_mph=150.0,
            max_range_miles=None,  # No limit
        )

        can_reach = dispatcher._can_ambulance_reach(
            unlimited_air,
            test_locations["origin"],
            test_locations["far_dest"],
            routing_service,
        )
        assert can_reach


class TestVehicleSelection:
    """Test complete vehicle selection with type and range filtering."""

    def test_critical_patient_prefers_appropriate_vehicle(
        self, test_ambulances, test_hospitals, test_locations, routing_service
    ):
        """Critical patient should get ALS, CCT, or air ambulance."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        # Only BLS and ALS available
        available = [test_ambulances["bls"], test_ambulances["als"]]

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        # Should select ALS, not BLS
        assert selected == test_ambulances["als"]

    def test_stable_patient_gets_bls(
        self, test_ambulances, test_hospitals, test_locations, routing_service
    ):
        """Stable patient should get BLS if available."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.STABLE)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        # BLS and ALS available
        available = [test_ambulances["bls"], test_ambulances["als"]]

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        # Should select BLS for stable patient
        assert selected == test_ambulances["bls"]

    def test_fallback_when_no_suitable_vehicle(
        self, test_ambulances, test_hospitals, test_locations, routing_service
    ):
        """Should fall back to any available vehicle if no perfect match."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        # Only BLS available (not ideal for critical)
        available = [test_ambulances["bls"]]

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        # Should still select BLS as fallback
        assert selected == test_ambulances["bls"]

    def test_air_ambulance_rejected_for_out_of_range(
        self, test_ambulances, test_hospitals, test_locations, routing_service
    ):
        """Air ambulance should be rejected if destination is out of range."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["far"]  # Too far

        # Air and ground available
        available = [test_ambulances["air"], test_ambulances["als"]]

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        # Should select ground ALS because air is out of range
        assert selected == test_ambulances["als"]

    def test_no_vehicle_when_destination_missing(
        self, test_ambulances, test_locations, routing_service
    ):
        """Should return None if destination not set."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        # No destination set

        available = [test_ambulances["als"]]

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        assert selected is None


class TestDispatchStrategyFactory:
    """Test dispatch strategy factory."""

    def test_get_closest_available_strategy(self):
        """Should return ClosestAvailableDispatch for CLOSEST_AVAILABLE."""
        dispatcher = get_dispatch_algorithm(DispatchStrategy.CLOSEST_AVAILABLE)
        assert isinstance(dispatcher, ClosestAvailableDispatch)

    def test_all_strategies_implement_protocol(self):
        """All dispatch strategies should implement required methods."""
        for strategy in DispatchStrategy:
            dispatcher = get_dispatch_algorithm(strategy)
            assert hasattr(dispatcher, "select_ambulance")
            assert hasattr(dispatcher, "select_destination")
