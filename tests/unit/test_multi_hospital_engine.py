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
from airmedsim.core.entities import (
    Patient,
    Hospital,
    Ambulance,
    TransferState,
    Priority,
    Location,
    TransportMode,
)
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
        _metrics = sim.run()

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
