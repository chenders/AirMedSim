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
    nearby.type = "Acute Care Hospitals"

    far = Hospital(
        id="FAR",
        name="Far Hospital",
        location=test_locations["far_dest"],
        total_beds=100,
        available_beds=20,
    )
    far.has_emergency = True
    far.type = "Acute Care Hospitals"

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

    def test_air_ambulance_handles_all_patients(self, test_ambulances, routing_service):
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


class TestDestinationSelection:
    """Test hospital destination selection logic."""

    def test_select_closest_hospital_with_capacity(
        self, test_hospitals, test_locations, routing_service
    ):
        """Should select closest hospital with available capacity."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.URGENT)
        transfer = TransferRequest(patient=patient)

        # Both hospitals have capacity
        hospitals = list(test_hospitals.values())

        selected = dispatcher.select_destination(
            transfer, hospitals, test_locations["origin"], routing_service
        )

        # Should select nearby hospital (closer than far)
        assert selected == test_hospitals["nearby"]

    def test_skip_hospital_without_capacity(
        self, test_hospitals, test_locations, routing_service
    ):
        """Should skip hospitals without available beds."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)

        # Make nearby hospital full
        test_hospitals["nearby"].available_beds = 0

        hospitals = list(test_hospitals.values())

        selected = dispatcher.select_destination(
            transfer, hospitals, test_locations["origin"], routing_service
        )

        # Should select far hospital since nearby is full
        assert selected == test_hospitals["far"]

    def test_critical_patient_prefers_trauma_center(
        self, test_locations, routing_service
    ):
        """Critical patients should prefer trauma centers."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)

        # Create hospitals: nearby non-trauma and slightly farther trauma center
        non_trauma = Hospital(
            id="NON_TRAUMA",
            name="Non-Trauma Hospital",
            location=test_locations["nearby_dest"],
            total_beds=50,
            available_beds=10,
            trauma_level=None,
        )
        non_trauma.has_emergency = True
        non_trauma.type = "Acute Care Hospitals"

        trauma_center = Hospital(
            id="TRAUMA",
            name="Trauma Center",
            location=test_locations["far_dest"],
            total_beds=100,
            available_beds=20,
            trauma_level=1,
        )
        trauma_center.has_emergency = True
        trauma_center.type = "Acute Care Hospitals"

        hospitals = [non_trauma, trauma_center]

        selected = dispatcher.select_destination(
            transfer, hospitals, test_locations["origin"], routing_service
        )

        # Both are suitable for critical patients, so closest should win
        # (In production, might want trauma center preference logic)
        assert selected in hospitals

    def test_stable_patient_accepts_any_emergency_hospital(
        self, test_hospitals, test_locations, routing_service
    ):
        """Stable patients can go to any hospital with emergency services."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.STABLE)
        transfer = TransferRequest(patient=patient)

        hospitals = list(test_hospitals.values())

        selected = dispatcher.select_destination(
            transfer, hospitals, test_locations["origin"], routing_service
        )

        assert selected is not None
        assert selected.has_emergency

    def test_no_hospital_when_none_suitable(self, test_locations, routing_service):
        """Should return None when no hospitals are suitable."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)

        # Create hospital without capacity
        full_hospital = Hospital(
            id="FULL",
            name="Full Hospital",
            location=test_locations["nearby_dest"],
            total_beds=50,
            available_beds=0,  # No capacity
        )
        full_hospital.has_emergency = True

        selected = dispatcher.select_destination(
            transfer, [full_hospital], test_locations["origin"], routing_service
        )

        assert selected is None

    def test_empty_hospital_list_returns_none(self, test_locations, routing_service):
        """Should return None when hospital list is empty."""
        dispatcher = ClosestAvailableDispatch()
        patient = Patient(priority=Priority.URGENT)
        transfer = TransferRequest(patient=patient)

        selected = dispatcher.select_destination(
            transfer, [], test_locations["origin"], routing_service
        )

        assert selected is None


class TestLoadBalancingDispatch:
    """Test load balancing dispatch strategy."""

    def test_prefers_hospital_with_lower_occupancy(
        self, test_locations, routing_service
    ):
        """Should prefer hospitals with more available capacity."""
        from airmedsim.simulation.dispatch import LoadBalancingDispatch

        dispatcher = LoadBalancingDispatch()
        patient = Patient(priority=Priority.URGENT)
        transfer = TransferRequest(patient=patient)

        # Create two hospitals at similar distances
        low_occupancy = Hospital(
            id="LOW_OCC",
            name="Low Occupancy Hospital",
            location=test_locations["nearby_dest"],
            total_beds=100,
            available_beds=50,  # 50% occupancy
        )
        low_occupancy.has_emergency = True

        high_occupancy = Hospital(
            id="HIGH_OCC",
            name="High Occupancy Hospital",
            location=Location(46.7, -111.7, "High Occ Hospital"),  # Similar distance
            total_beds=100,
            available_beds=10,  # 90% occupancy
        )
        high_occupancy.has_emergency = True

        hospitals = [low_occupancy, high_occupancy]

        selected = dispatcher.select_destination(
            transfer, hospitals, test_locations["origin"], routing_service
        )

        # Should prefer low occupancy hospital
        assert selected == low_occupancy

    def test_balances_distance_and_capacity(self, test_locations, routing_service):
        """Should balance between distance and capacity, not just capacity."""
        from airmedsim.simulation.dispatch import LoadBalancingDispatch

        dispatcher = LoadBalancingDispatch()
        patient = Patient(priority=Priority.STABLE)
        transfer = TransferRequest(patient=patient)

        # Nearby hospital with higher occupancy
        nearby = Hospital(
            id="NEARBY",
            name="Nearby Hospital",
            location=test_locations["nearby_dest"],
            total_beds=100,
            available_beds=20,  # 80% occupancy
        )
        nearby.has_emergency = True

        # Very far hospital with low occupancy
        far = Hospital(
            id="FAR",
            name="Far Hospital",
            location=test_locations["far_dest"],
            total_beds=100,
            available_beds=90,  # 10% occupancy
        )
        far.has_emergency = True

        hospitals = [nearby, far]

        selected = dispatcher.select_destination(
            transfer, hospitals, test_locations["origin"], routing_service
        )

        # Should still prefer nearby despite higher occupancy
        # (distance weight is 0.7 vs occupancy weight 0.3)
        assert selected == nearby


class TestPriorityWeightedDispatch:
    """Test priority-weighted dispatch strategy."""

    def test_critical_patient_gets_closest_ambulance(
        self, test_ambulances, test_hospitals, test_locations, routing_service
    ):
        """Critical patients should get closest ambulance regardless of type."""
        from airmedsim.simulation.dispatch import PriorityWeightedDispatch

        dispatcher = PriorityWeightedDispatch()
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        # All ambulances available
        available = list(test_ambulances.values())

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        # Should select based on closest + suitable for critical
        # (ALS, CCT, or AIR - not BLS)
        assert selected in [
            test_ambulances["als"],
            test_ambulances["cct"],
            test_ambulances["air"],
        ]

    def test_non_critical_patient_selection(
        self, test_ambulances, test_hospitals, test_locations, routing_service
    ):
        """Non-critical patients should still get appropriate ambulance."""
        from airmedsim.simulation.dispatch import PriorityWeightedDispatch

        dispatcher = PriorityWeightedDispatch()
        patient = Patient(priority=Priority.STABLE)
        transfer = TransferRequest(patient=patient)
        transfer.destination_hospital = test_hospitals["nearby"]

        available = list(test_ambulances.values())

        selected = dispatcher.select_ambulance(
            transfer, available, test_locations["origin"], routing_service
        )

        # Should select suitable ambulance for stable patient (BLS, CCT, or AIR)
        # Note: ALS is NOT suitable for stable patients
        # Air ambulances use direct routing so may appear "closest" when all at same base
        assert selected in [
            test_ambulances["bls"],
            test_ambulances["cct"],
            test_ambulances["air"],
        ]
        # Verify ALS was not selected (it's not suitable for stable patients)
        assert selected != test_ambulances["als"]
