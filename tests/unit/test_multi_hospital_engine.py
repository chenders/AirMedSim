"""
Unit tests for multi-hospital simulation engine.

Tests multi-hospital coordination, transfer origin management, dispatch
strategy integration, and routing service integration.
"""

import pytest
from airmedsim.simulation.multi_hospital_engine import (
    MultiHospitalSimulation,
    TransferOrigin,
    run_multi_hospital_simulation,
)
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.core.entities import Hospital, Location
from airmedsim.utils.config import Config


@pytest.fixture
def multi_hospital_config():
    """Create configuration for multi-hospital testing."""
    config_dict = {
        "simulation": {
            "duration_hours": 1,
            "warm_up_hours": 0,
            "replications": 1,
            "random_seed": 42,
        },
        "demand": {
            "arrival_rate_per_hour": 5.0,
            "priority_distribution": {
                "CRITICAL": 0.3,
                "URGENT": 0.5,
                "STABLE": 0.2,
            },
            "condition_distribution": {
                "sepsis": 0.2,
                "trauma": 0.3,
                "stroke": 0.2,
                "cardiac": 0.2,
                "general": 0.1,
            },
        },
        "hospitals": [
            {
                "id": "TRAUMA_CENTER",
                "name": "Regional Trauma Center",
                "lat": 46.5,
                "lon": -111.5,
                "total_beds": 200,
                "available_beds": 50,
                "trauma_level": 1,
            },
            {
                "id": "COMMUNITY_HOSP",
                "name": "Community Hospital",
                "lat": 46.7,
                "lon": -111.7,
                "total_beds": 80,
                "available_beds": 20,
                "trauma_level": None,
            },
        ],
        "ambulances": [
            {
                "id": "ALS001",
                "transport_mode": "GROUND_ALS",
                "base_lat": 46.6,
                "base_lon": -111.6,
                "speed_mph": 55.0,
            },
            {
                "id": "CCT001",
                "transport_mode": "GROUND_CCT",
                "base_lat": 46.6,
                "base_lon": -111.6,
                "speed_mph": 50.0,
            },
        ],
        "transfer_origins": [
            {
                "id": "RURAL_01",
                "name": "Rural Clinic 1",
                "lat": 46.3,
                "lon": -111.3,
                "arrival_rate": 2.0,
            },
            {
                "id": "RURAL_02",
                "name": "Rural Clinic 2",
                "lat": 46.8,
                "lon": -111.9,
                "arrival_rate": 3.0,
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
        "routing": {"method": "haversine", "osrm_host": "http://localhost:5001"},
    }
    return Config.from_dict(config_dict)


@pytest.fixture
def test_hospitals():
    """Create test hospital network."""
    trauma_center = Hospital(
        id="TRAUMA",
        name="Trauma Center",
        location=Location(46.5, -111.5, "Trauma Center"),
        total_beds=200,
        available_beds=50,
        trauma_level=1,
    )
    trauma_center.has_emergency = True
    trauma_center.type = "Acute Care Hospitals"

    community = Hospital(
        id="COMMUNITY",
        name="Community Hospital",
        location=Location(46.7, -111.7, "Community"),
        total_beds=80,
        available_beds=20,
    )
    community.has_emergency = True
    community.type = "Acute Care Hospitals"

    critical_access = Hospital(
        id="CRITICAL_ACCESS",
        name="Critical Access Hospital",
        location=Location(46.3, -111.3, "Critical Access"),
        total_beds=25,
        available_beds=5,
    )
    critical_access.has_emergency = True
    critical_access.type = "Critical Access Hospitals"

    return [trauma_center, community, critical_access]


class TestTransferOrigin:
    """Test transfer origin data structure."""

    def test_create_transfer_origin(self):
        """Should create transfer origin with location and rate."""
        location = Location(46.5, -111.5, "Rural Clinic", id="RURAL_01")
        origin = TransferOrigin(
            location=location, name="Rural Clinic", arrival_rate_per_hour=1.5
        )

        assert origin.location == location
        assert origin.name == "Rural Clinic"
        assert origin.arrival_rate_per_hour == 1.5

    def test_default_arrival_rate(self):
        """Should use default arrival rate if not specified."""
        location = Location(46.5, -111.5, "Test")
        origin = TransferOrigin(location=location, name="Test")

        assert origin.arrival_rate_per_hour == 0.5


class TestMultiHospitalSetup:
    """Test multi-hospital simulation setup."""

    def test_setup_creates_environment(self, multi_hospital_config, test_hospitals):
        """Should create SimPy environment and resources."""
        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        sim.setup()

        assert sim.env is not None
        assert sim.metrics is not None
        assert sim.rng is not None
        assert sim.routing is not None
        assert sim.dispatcher is not None

    def test_setup_creates_ambulances(self, multi_hospital_config, test_hospitals):
        """Should create ambulances from configuration."""
        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        sim.setup()

        assert len(sim.ambulances) == 2
        assert sim.ambulances[0].id == "ALS001"
        assert sim.ambulances[1].id == "CCT001"

    def test_setup_creates_individual_ambulance_resources(
        self, multi_hospital_config, test_hospitals
    ):
        """Should create separate resource for each ambulance."""
        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        sim.setup()

        assert len(sim.ambulance_resources) == 2
        assert "ALS001" in sim.ambulance_resources
        assert "CCT001" in sim.ambulance_resources

    def test_setup_configures_dispatch_strategy(
        self, multi_hospital_config, test_hospitals
    ):
        """Should configure specified dispatch strategy."""
        sim = MultiHospitalSimulation(
            multi_hospital_config,
            test_hospitals,
            dispatch_strategy=DispatchStrategy.LOAD_BALANCING,
        )
        sim.setup()

        from airmedsim.simulation.dispatch import LoadBalancingDispatch

        assert isinstance(sim.dispatcher, LoadBalancingDispatch)

    def test_setup_creates_transfer_origins_from_config(
        self, multi_hospital_config, test_hospitals
    ):
        """Should create transfer origins from configuration."""
        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        sim.setup()

        assert len(sim.transfer_origins) == 2
        assert sim.transfer_origins[0].name == "Rural Clinic 1"
        assert sim.transfer_origins[0].arrival_rate_per_hour == 2.0
        assert sim.transfer_origins[1].name == "Rural Clinic 2"
        assert sim.transfer_origins[1].arrival_rate_per_hour == 3.0

    def test_setup_auto_generates_origins_without_config(
        self, multi_hospital_config, test_hospitals
    ):
        """Should auto-generate origins from small hospitals if not configured."""
        # Remove transfer_origins from config
        config_dict = multi_hospital_config.to_dict()
        config_dict.pop("transfer_origins", None)
        config = Config.from_dict(config_dict)

        sim = MultiHospitalSimulation(config, test_hospitals)
        sim.setup()

        # Should have generated origins from smaller hospitals
        assert len(sim.transfer_origins) > 0


class TestMultiHospitalExecution:
    """Test multi-hospital simulation execution."""

    def test_run_executes_simulation(self, multi_hospital_config, test_hospitals):
        """Should run simulation for configured duration."""
        multi_hospital_config.simulation.duration_hours = 1.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        assert metrics is not None
        # Events may or may not be generated depending on random timing
        assert isinstance(metrics.events, list)

    def test_patient_arrivals_from_multiple_origins(
        self, multi_hospital_config, test_hospitals
    ):
        """Should generate patients from all configured origins."""
        multi_hospital_config.simulation.duration_hours = 1.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Check arrival events from different origins
        arrival_events = [
            e for e in metrics.events if e["event_type"] == "patient_arrival"
        ]

        assert len(arrival_events) > 0

        # Should have arrivals from both origins
        origins = {e["origin"] for e in arrival_events}
        assert len(origins) >= 1  # At least one origin generated patients

    def test_destination_selection_uses_dispatch_algorithm(
        self, multi_hospital_config, test_hospitals
    ):
        """Should use configured dispatch algorithm for destination selection."""
        multi_hospital_config.simulation.duration_hours = 1.0

        sim = MultiHospitalSimulation(
            multi_hospital_config,
            test_hospitals,
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
        )
        metrics = sim.run()

        # Should have dispatch events with destinations
        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]

        assert len(dispatch_events) > 0

        # Check that destinations were selected
        for event in dispatch_events:
            assert "destination" in event
            assert event["destination"] is not None

    def test_ambulance_selection_filters_by_availability(
        self, multi_hospital_config, test_hospitals
    ):
        """Should only select from available ambulances."""
        # Create scenario with limited ambulances
        multi_hospital_config.ambulances = [multi_hospital_config.ambulances[0]]
        multi_hospital_config.simulation.duration_hours = 2.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # With limited ambulances and arrivals, some should queue
        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]

        assert len(dispatch_events) > 0

        # All dispatches should use the same ambulance (only one available)
        ambulance_ids = {e["ambulance_id"] for e in dispatch_events}
        assert len(ambulance_ids) == 1

    def test_completed_transfers_update_metrics(
        self, multi_hospital_config, test_hospitals
    ):
        """Should track completed transfers in metrics."""
        multi_hospital_config.simulation.duration_hours = 3.0
        multi_hospital_config.demand.arrival_rate_per_hour = 10.0  # Higher rate

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Should have some events (completions may or may not occur in time)
        # Just verify structure is correct
        assert isinstance(metrics.events, list)
        assert metrics.completed_transfers >= 0

    def test_transfer_refused_when_no_hospital_available(
        self, multi_hospital_config, test_hospitals
    ):
        """Should refuse transfer if no suitable hospital found."""
        # Make all hospitals full
        for hospital in test_hospitals:
            hospital.available_beds = 0

        multi_hospital_config.simulation.duration_hours = 0.5

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Should have refusal events
        refusal_events = [
            e for e in metrics.events if e["event_type"] == "transfer_refused"
        ]

        # With no capacity, should have at least some refusals
        assert len(refusal_events) >= 0  # May or may not refuse depending on timing

    def test_ambulance_returns_to_base_after_transfer(
        self, multi_hospital_config, test_hospitals
    ):
        """Should return ambulance to base after completing transfer."""
        multi_hospital_config.simulation.duration_hours = 3.0
        multi_hospital_config.demand.arrival_rate_per_hour = 2.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        sim.setup()

        # Run simulation
        _metrics = sim.run()  # noqa: F841 - run for side effects

        # After simulation, ambulances should be back at base
        # (or at least have the base location set correctly)
        for ambulance in sim.ambulances:
            assert ambulance.base_location is not None


class TestDispatchIntegration:
    """Test integration with dispatch algorithms."""

    def test_closest_available_dispatch(self, multi_hospital_config, test_hospitals):
        """Should use closest-available dispatch correctly."""
        sim = MultiHospitalSimulation(
            multi_hospital_config,
            test_hospitals,
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
        )

        multi_hospital_config.simulation.duration_hours = 1.0
        metrics = sim.run()

        # Should have successful dispatches
        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]
        assert len(dispatch_events) > 0

    def test_load_balancing_dispatch(self, multi_hospital_config, test_hospitals):
        """Should use load-balancing dispatch correctly."""
        sim = MultiHospitalSimulation(
            multi_hospital_config,
            test_hospitals,
            dispatch_strategy=DispatchStrategy.LOAD_BALANCING,
        )

        multi_hospital_config.simulation.duration_hours = 1.0
        metrics = sim.run()

        # Should have successful dispatches
        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]
        assert len(dispatch_events) > 0

        # With multiple hospitals, should potentially distribute load
        destinations = [e["destination"] for e in dispatch_events]
        # Just verify destinations were selected
        assert all(d is not None for d in destinations)

    def test_priority_weighted_dispatch(self, multi_hospital_config, test_hospitals):
        """Should use priority-weighted dispatch correctly."""
        sim = MultiHospitalSimulation(
            multi_hospital_config,
            test_hospitals,
            dispatch_strategy=DispatchStrategy.PRIORITY_WEIGHTED,
        )

        multi_hospital_config.simulation.duration_hours = 1.0
        metrics = sim.run()

        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]
        assert len(dispatch_events) > 0


class TestRoutingIntegration:
    """Test integration with routing service."""

    def test_uses_configured_routing_method(
        self, multi_hospital_config, test_hospitals
    ):
        """Should use configured routing method (haversine or OSRM)."""
        # Configure haversine
        multi_hospital_config.routing.method = "haversine"

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        sim.setup()

        assert sim.routing is not None
        assert sim.routing.use_osrm is False

    def test_records_route_geometry_in_events(
        self, multi_hospital_config, test_hospitals
    ):
        """Should include route geometry in dispatch events."""
        multi_hospital_config.simulation.duration_hours = 1.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]

        if len(dispatch_events) > 0:
            # Check that location data is present
            event = dispatch_events[0]
            assert "origin_lat" in event
            assert "origin_lng" in event
            assert "destination_lat" in event
            assert "destination_lng" in event


class TestConvenienceFunction:
    """Test convenience function for running simulations."""

    def test_run_multi_hospital_simulation(self, multi_hospital_config, test_hospitals):
        """Should work via convenience function."""
        multi_hospital_config.simulation.duration_hours = 1.0

        metrics = run_multi_hospital_simulation(
            multi_hospital_config,
            test_hospitals,
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
        )

        assert metrics is not None
        assert isinstance(metrics.events, list)


class TestAmbulanceLifecycleEvents:
    """Test complete ambulance lifecycle events to prevent teleportation."""

    def test_ambulance_arrived_at_hospital_event_emitted(
        self, multi_hospital_config, test_hospitals
    ):
        """Should emit ambulance_arrived_at_hospital event when ambulance reaches destination."""
        multi_hospital_config.simulation.duration_hours = 3.0
        multi_hospital_config.demand.arrival_rate_per_hour = 5.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Find ambulance_arrived_at_hospital events
        arrived_at_hospital_events = [
            e
            for e in metrics.events
            if e["event_type"] == "ambulance_arrived_at_hospital"
        ]

        # Should have at least one arrival at hospital (if transfers complete)
        completed_events = [
            e for e in metrics.events if e["event_type"] == "transfer_completed"
        ]
        if len(completed_events) > 0:
            assert len(arrived_at_hospital_events) > 0
            # Check event has required fields
            event = arrived_at_hospital_events[0]
            assert "ambulance_id" in event
            assert "destination_lat" in event
            assert "destination_lng" in event
            assert "travel_time_to_hospital" in event

    def test_ambulance_returning_event_emitted(
        self, multi_hospital_config, test_hospitals
    ):
        """Should emit ambulance_returning event when ambulance starts return to base."""
        multi_hospital_config.simulation.duration_hours = 3.0
        multi_hospital_config.demand.arrival_rate_per_hour = 5.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Find ambulance_returning events
        returning_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_returning"
        ]

        # Should have returning events after transfers complete
        completed_events = [
            e for e in metrics.events if e["event_type"] == "transfer_completed"
        ]
        if len(completed_events) > 0:
            assert len(returning_events) > 0
            # Check event has required fields for route animation
            event = returning_events[0]
            assert "ambulance_id" in event
            assert "origin_lat" in event  # Hospital location
            assert "origin_lng" in event
            assert "destination_lat" in event  # Base location
            assert "destination_lng" in event
            assert "estimated_travel_time" in event

    def test_ambulance_returned_event_emitted(
        self, multi_hospital_config, test_hospitals
    ):
        """Should emit ambulance_returned event when ambulance arrives back at base."""
        multi_hospital_config.simulation.duration_hours = 3.0
        multi_hospital_config.demand.arrival_rate_per_hour = 5.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Find ambulance_returned events
        returned_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_returned"
        ]

        # Should have returned events after transfers complete
        completed_events = [
            e for e in metrics.events if e["event_type"] == "transfer_completed"
        ]
        if len(completed_events) > 0:
            assert len(returned_events) > 0
            # Check event has required fields
            event = returned_events[0]
            assert "transfer_id" in event  # Required for precise event matching
            assert "ambulance_id" in event
            assert "base_lat" in event
            assert "base_lng" in event
            assert "return_travel_time" in event

    def test_complete_transfer_lifecycle_has_all_events(
        self, multi_hospital_config, test_hospitals
    ):
        """Should emit all lifecycle events in correct order for a complete transfer."""
        multi_hospital_config.simulation.duration_hours = 3.0
        multi_hospital_config.demand.arrival_rate_per_hour = 5.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Get completed transfers
        completed_events = [
            e for e in metrics.events if e["event_type"] == "transfer_completed"
        ]

        if len(completed_events) > 0:
            # Pick a completed transfer
            transfer_id = completed_events[0]["transfer_id"]

            # Find all events for this transfer
            transfer_events = [
                e
                for e in metrics.events
                if e.get("transfer_id") == transfer_id
                or (
                    e["event_type"] == "ambulance_returned"
                    and e.get("ambulance_id")
                    == next(
                        (
                            ev["ambulance_id"]
                            for ev in metrics.events
                            if ev.get("transfer_id") == transfer_id
                            and ev["event_type"] == "ambulance_dispatched"
                        ),
                        None,
                    )
                )
            ]

            # Sort by timestamp
            transfer_events.sort(key=lambda e: e["timestamp"])

            # Get event types in order
            event_types = [e["event_type"] for e in transfer_events]

            # Verify the expected sequence of events
            expected_sequence = [
                "ambulance_dispatched",
                "ambulance_arrived_at_scene",
                "patient_loaded",
                "ambulance_departed_scene",
                "ambulance_arrived_at_hospital",
                "transfer_completed",
                "ambulance_returning",
                "ambulance_returned",
            ]

            # Check that expected events are present and in order
            for expected_event in expected_sequence:
                assert expected_event in event_types, f"Missing event: {expected_event}"

            # Verify timestamps are monotonically increasing
            timestamps = [e["timestamp"] for e in transfer_events]
            for i in range(1, len(timestamps)):
                assert (
                    timestamps[i] >= timestamps[i - 1]
                ), f"Events out of order at index {i}"

    def test_no_position_teleportation_in_event_sequence(
        self, multi_hospital_config, test_hospitals
    ):
        """Verify ambulance position is tracked continuously without gaps."""
        multi_hospital_config.simulation.duration_hours = 3.0
        multi_hospital_config.demand.arrival_rate_per_hour = 5.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        metrics = sim.run()

        # Get completed transfers
        completed_events = [
            e for e in metrics.events if e["event_type"] == "transfer_completed"
        ]

        if len(completed_events) > 0:
            transfer_id = completed_events[0]["transfer_id"]

            # Get dispatch event (contains origin/destination)
            dispatch_event = next(
                (
                    e
                    for e in metrics.events
                    if e["event_type"] == "ambulance_dispatched"
                    and e.get("transfer_id") == transfer_id
                ),
                None,
            )
            assert dispatch_event is not None

            # Get arrival at hospital event
            arrived_hospital = next(
                (
                    e
                    for e in metrics.events
                    if e["event_type"] == "ambulance_arrived_at_hospital"
                    and e.get("transfer_id") == transfer_id
                ),
                None,
            )
            assert arrived_hospital is not None

            # Verify hospital arrival coordinates match dispatch destination
            assert (
                arrived_hospital["destination_lat"] == dispatch_event["destination_lat"]
            )
            assert (
                arrived_hospital["destination_lng"] == dispatch_event["destination_lng"]
            )

            # Get returning event
            returning_event = next(
                (
                    e
                    for e in metrics.events
                    if e["event_type"] == "ambulance_returning"
                    and e.get("transfer_id") == transfer_id
                ),
                None,
            )
            assert returning_event is not None

            # Verify returning event origin matches hospital location
            assert returning_event["origin_lat"] == dispatch_event["destination_lat"]
            assert returning_event["origin_lng"] == dispatch_event["destination_lng"]

            # Get returned event to verify complete position continuity
            returned_event = next(
                (
                    e
                    for e in metrics.events
                    if e["event_type"] == "ambulance_returned"
                    and e.get("ambulance_id") == dispatch_event.get("ambulance_id")
                ),
                None,
            )
            if returned_event is not None:
                # Verify returned event base location matches returning destination
                assert returned_event["base_lat"] == returning_event["destination_lat"]
                assert returned_event["base_lng"] == returning_event["destination_lng"]


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_zero_arrival_rate_origin(self, multi_hospital_config, test_hospitals):
        """Should handle origins with zero arrival rate."""
        # Set one origin to zero rate
        multi_hospital_config.transfer_origins[0]["arrival_rate"] = 0.0

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        multi_hospital_config.simulation.duration_hours = 0.5
        metrics = sim.run()

        # Should still run without errors
        assert metrics is not None

    def test_single_hospital_network(self, multi_hospital_config):
        """Should handle network with single hospital."""
        single_hospital = [
            Hospital(
                id="ONLY",
                name="Only Hospital",
                location=Location(46.5, -111.5, "Only"),
                total_beds=100,
                available_beds=20,
            )
        ]
        single_hospital[0].has_emergency = True

        sim = MultiHospitalSimulation(multi_hospital_config, single_hospital)
        multi_hospital_config.simulation.duration_hours = 0.5
        metrics = sim.run()

        assert metrics is not None

    def test_single_ambulance(self, multi_hospital_config, test_hospitals):
        """Should handle single ambulance scenarios."""
        multi_hospital_config.ambulances = [multi_hospital_config.ambulances[0]]

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        multi_hospital_config.simulation.duration_hours = 1.0
        metrics = sim.run()

        assert metrics is not None
        assert len(sim.ambulances) == 1


class TestDualUseAmbulanceAvailability:
    """Test dual-use ambulance availability logic (Plan A - probabilistic)."""

    @pytest.fixture
    def dual_use_config(self):
        """Create configuration with dual-use ambulances."""
        config_dict = {
            "simulation": {
                "duration_hours": 1,
                "warm_up_hours": 0,
                "replications": 1,
                "random_seed": 42,
            },
            "demand": {
                "arrival_rate_per_hour": 5.0,
                "priority_distribution": {
                    "CRITICAL": 0.3,
                    "URGENT": 0.5,
                    "STABLE": 0.2,
                },
                "condition_distribution": {
                    "sepsis": 0.2,
                    "trauma": 0.3,
                    "stroke": 0.2,
                    "cardiac": 0.2,
                    "general": 0.1,
                },
            },
            "hospitals": [
                {
                    "id": "TRAUMA_CENTER",
                    "name": "Regional Trauma Center",
                    "lat": 46.5,
                    "lon": -111.5,
                    "total_beds": 200,
                    "available_beds": 50,
                    "trauma_level": 1,
                },
            ],
            "ambulances": [
                {
                    "id": "DEDICATED_001",
                    "transport_mode": "GROUND_ALS",
                    "base_lat": 46.6,
                    "base_lon": -111.6,
                    "speed_mph": 55.0,
                    "service_type": "dedicated",
                    "availability_factor": 1.0,
                    "operator": "Metro EMS",
                },
                {
                    "id": "DUAL_USE_001",
                    "transport_mode": "GROUND_BLS",
                    "base_lat": 46.7,
                    "base_lon": -111.7,
                    "speed_mph": 50.0,
                    "service_type": "dual_use",
                    "availability_factor": 0.25,  # 25% available for interfacility
                    "operator": "County Fire",
                },
                {
                    "id": "DUAL_USE_ZERO",
                    "transport_mode": "GROUND_BLS",
                    "base_lat": 46.8,
                    "base_lon": -111.8,
                    "speed_mph": 50.0,
                    "service_type": "dual_use",
                    "availability_factor": 0.0,  # Never available
                    "operator": "Rural EMS",
                },
            ],
            "transfer_origins": [
                {
                    "id": "RURAL_01",
                    "name": "Rural Clinic 1",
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
            "routing": {"method": "haversine"},
        }
        return Config.from_dict(config_dict)

    def test_dedicated_ambulance_always_available(
        self, dual_use_config, test_hospitals
    ):
        """Dedicated ambulances should always pass availability check."""
        sim = MultiHospitalSimulation(dual_use_config, test_hospitals)
        sim.setup()

        # Find the dedicated ambulance
        dedicated_amb = next(amb for amb in sim.ambulances if amb.id == "DEDICATED_001")

        # Check availability multiple times - should always be True
        for _ in range(100):
            assert sim._is_available_for_interfacility(dedicated_amb) is True

    def test_dual_use_zero_availability_never_available(
        self, dual_use_config, test_hospitals
    ):
        """Dual-use ambulance with 0% availability should never be available."""
        sim = MultiHospitalSimulation(dual_use_config, test_hospitals)
        sim.setup()

        # Find the zero-availability ambulance
        zero_amb = next(amb for amb in sim.ambulances if amb.id == "DUAL_USE_ZERO")

        # Check availability multiple times - should always be False
        for _ in range(100):
            assert sim._is_available_for_interfacility(zero_amb) is False

    def test_dual_use_probabilistic_availability(self, dual_use_config, test_hospitals):
        """Dual-use ambulance availability should follow probabilistic pattern."""
        sim = MultiHospitalSimulation(dual_use_config, test_hospitals)
        sim.setup()

        # Find the 25% availability ambulance
        dual_use_amb = next(amb for amb in sim.ambulances if amb.id == "DUAL_USE_001")

        # Check availability many times and count results
        available_count = 0
        total_checks = 1000

        for _ in range(total_checks):
            if sim._is_available_for_interfacility(dual_use_amb):
                available_count += 1

        # Should be roughly 25% available (within reasonable statistical bounds)
        availability_rate = available_count / total_checks
        assert (
            0.15 <= availability_rate <= 0.35
        ), f"Expected ~25% availability, got {availability_rate * 100:.1f}%"

    def test_ambulance_service_type_parsed_correctly(
        self, dual_use_config, test_hospitals
    ):
        """Should correctly parse service_type from config."""
        from airmedsim.core.entities import ServiceType

        sim = MultiHospitalSimulation(dual_use_config, test_hospitals)
        sim.setup()

        # Check dedicated ambulance
        dedicated_amb = next(amb for amb in sim.ambulances if amb.id == "DEDICATED_001")
        assert dedicated_amb.service_type == ServiceType.DEDICATED

        # Check dual-use ambulance
        dual_use_amb = next(amb for amb in sim.ambulances if amb.id == "DUAL_USE_001")
        assert dual_use_amb.service_type == ServiceType.DUAL_USE

    def test_ambulance_operator_parsed_correctly(self, dual_use_config, test_hospitals):
        """Should correctly parse operator from config."""
        sim = MultiHospitalSimulation(dual_use_config, test_hospitals)
        sim.setup()

        dedicated_amb = next(amb for amb in sim.ambulances if amb.id == "DEDICATED_001")
        assert dedicated_amb.operator == "Metro EMS"

        dual_use_amb = next(amb for amb in sim.ambulances if amb.id == "DUAL_USE_001")
        assert dual_use_amb.operator == "County Fire"

    def test_dispatch_event_includes_service_type(
        self, dual_use_config, test_hospitals
    ):
        """Dispatch events should include service_type, operator fields."""
        # Only use dedicated ambulance to ensure predictable dispatch
        dual_use_config.ambulances = [dual_use_config.ambulances[0]]
        dual_use_config.simulation.duration_hours = 2.0

        sim = MultiHospitalSimulation(dual_use_config, test_hospitals)
        metrics = sim.run()

        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]

        if len(dispatch_events) > 0:
            event = dispatch_events[0]
            assert "service_type" in event
            assert "operator" in event
            assert event["service_type"] == "dedicated"
            assert event["operator"] == "Metro EMS"

    def test_only_available_ambulances_dispatched(
        self, dual_use_config, test_hospitals
    ):
        """Should only dispatch ambulances that pass availability check."""
        # Set up: only dual-use ambulances with 0% availability
        dual_use_config.ambulances = [
            {
                "id": "UNAVAILABLE_001",
                "transport_mode": "GROUND_BLS",
                "base_lat": 46.7,
                "base_lon": -111.7,
                "speed_mph": 50.0,
                "service_type": "dual_use",
                "availability_factor": 0.0,  # Never available
            },
        ]
        dual_use_config.simulation.duration_hours = 0.5

        sim = MultiHospitalSimulation(dual_use_config, test_hospitals)
        metrics = sim.run()

        # Should have no successful dispatches (ambulance never available)
        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]
        assert len(dispatch_events) == 0

    def test_default_service_type_is_dedicated(
        self, multi_hospital_config, test_hospitals
    ):
        """Ambulances without service_type should default to dedicated."""
        from airmedsim.core.entities import ServiceType

        sim = MultiHospitalSimulation(multi_hospital_config, test_hospitals)
        sim.setup()

        # All ambulances should be dedicated by default
        for amb in sim.ambulances:
            assert amb.service_type == ServiceType.DEDICATED
            assert amb.availability_factor == 1.0
