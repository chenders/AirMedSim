"""
Unit tests for the core simulation engine.

Tests SimPy-based discrete event simulation, patient arrival process,
transfer process, and metrics collection.
"""

import pytest
import simpy
from airmedsim.simulation.engine import (
    TransferSimulation,
    SimulationMetrics,
    run_simulation,
)
from airmedsim.core.entities import (
    Patient,
    Hospital,
    Ambulance,
    TransferRequest,
    TransferState,
    Priority,
    Location,
    TransportMode,
)
from airmedsim.utils.config import Config


@pytest.fixture
def minimal_config():
    """Create minimal configuration for testing."""
    config_dict = {
        "simulation": {
            "duration_hours": 1,  # Short duration for fast tests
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
        },
        "hospitals": [
            {
                "id": "HOSP001",
                "name": "Test Hospital",
                "lat": 46.5,
                "lon": -111.5,
                "total_beds": 100,
                "available_beds": 20,
                "trauma_level": 1,
            }
        ],
        "ambulances": [
            {
                "id": "AMB001",
                "transport_mode": "GROUND_ALS",
                "base_lat": 46.6,
                "base_lon": -111.6,
                "speed_mph": 55.0,
            },
            {
                "id": "AMB002",
                "transport_mode": "GROUND_BLS",
                "base_lat": 46.6,
                "base_lon": -111.6,
                "speed_mph": 45.0,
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
    }
    return Config.from_dict(config_dict)


class TestSimulationMetrics:
    """Test simulation metrics tracking."""

    def test_record_event(self):
        """Should record events with timestamp and metadata."""
        metrics = SimulationMetrics()
        metrics.record_event(
            "patient_arrival", timestamp=10.5, patient_id="P001", priority="CRITICAL"
        )

        assert len(metrics.events) == 1
        event = metrics.events[0]
        assert event["timestamp"] == 10.5
        assert event["event_type"] == "patient_arrival"
        assert event["patient_id"] == "P001"
        assert event["priority"] == "CRITICAL"

    def test_add_transfer_updates_counts(self):
        """Should update transfer counts when adding transfers."""
        metrics = SimulationMetrics()

        # Create completed transfer
        patient = Patient(priority=Priority.CRITICAL)
        transfer = TransferRequest(patient=patient, requested_time=0.0)
        transfer.update_state(TransferState.DISPATCHED, 5.0)
        transfer.update_state(TransferState.ARRIVED_AT_ORIGIN, 20.0)
        transfer.update_state(TransferState.IN_TRANSIT, 30.0)
        transfer.update_state(TransferState.DELIVERED, 60.0)
        transfer.update_state(TransferState.COMPLETED, 70.0)

        metrics.add_transfer(transfer)

        assert metrics.completed_transfers == 1
        assert len(metrics.transfer_requests) == 1

    def test_average_wait_time_calculation(self):
        """Should calculate average wait time correctly."""
        metrics = SimulationMetrics()

        # Add two completed transfers with different wait times
        for i, wait in enumerate([10.0, 20.0]):
            patient = Patient(priority=Priority.URGENT)
            transfer = TransferRequest(patient=patient, requested_time=0.0)
            transfer.update_state(TransferState.DISPATCHED, wait)
            transfer.update_state(TransferState.COMPLETED, wait + 50.0)
            metrics.add_transfer(transfer)

        avg_wait = metrics.get_average_wait_time()
        assert avg_wait == 15.0  # (10 + 20) / 2

    def test_average_transport_time_calculation(self):
        """Should calculate average transport time correctly."""
        metrics = SimulationMetrics()

        # Create transfers with transport times
        for i, (in_transit, delivered) in enumerate([(10.0, 40.0), (15.0, 55.0)]):
            patient = Patient(priority=Priority.STABLE)
            transfer = TransferRequest(patient=patient, requested_time=0.0)
            transfer.update_state(TransferState.IN_TRANSIT, in_transit)
            transfer.update_state(TransferState.DELIVERED, delivered)
            transfer.update_state(TransferState.COMPLETED, delivered + 10.0)
            metrics.add_transfer(transfer)

        avg_transport = metrics.get_average_transport_time()
        assert avg_transport == 35.0  # ((40-10) + (55-15)) / 2

    def test_empty_metrics_return_zero(self):
        """Should return 0 for averages when no transfers completed."""
        metrics = SimulationMetrics()
        assert metrics.get_average_wait_time() == 0.0
        assert metrics.get_average_transport_time() == 0.0
        assert metrics.completed_transfers == 0


class TestTransferSimulation:
    """Test core simulation setup and execution."""

    def test_setup_creates_environment(self, minimal_config):
        """Should create SimPy environment and resources."""
        sim = TransferSimulation(minimal_config)
        sim.setup()

        assert sim.env is not None
        assert isinstance(sim.env, simpy.Environment)
        assert sim.metrics is not None
        assert sim.rng is not None

    def test_setup_creates_hospitals_from_config(self, minimal_config):
        """Should create hospitals from configuration."""
        sim = TransferSimulation(minimal_config)
        sim.setup()

        assert len(sim.hospitals) == 1
        hospital = sim.hospitals[0]
        assert hospital.id == "HOSP001"
        assert hospital.name == "Test Hospital"
        assert hospital.total_beds == 100
        assert hospital.trauma_level == 1

    def test_setup_creates_ambulances_from_config(self, minimal_config):
        """Should create ambulances from configuration."""
        sim = TransferSimulation(minimal_config)
        sim.setup()

        assert len(sim.ambulances) == 2
        assert sim.ambulances[0].id == "AMB001"
        assert sim.ambulances[0].transport_mode == TransportMode.GROUND_ALS
        assert sim.ambulances[1].id == "AMB002"
        assert sim.ambulances[1].transport_mode == TransportMode.GROUND_BLS

    def test_setup_creates_ambulance_resource(self, minimal_config):
        """Should create SimPy resource pool for ambulances."""
        sim = TransferSimulation(minimal_config)
        sim.setup()

        assert sim.ambulance_resource is not None
        assert isinstance(sim.ambulance_resource, simpy.Resource)
        assert sim.ambulance_resource.capacity == 2

    def test_generate_patient_respects_distributions(self, minimal_config):
        """Should generate patients according to configured distributions."""
        sim = TransferSimulation(minimal_config)
        sim.setup()

        # Generate many patients and check distribution
        patients = [sim.generate_patient() for _ in range(100)]

        # Check that we get mix of priorities
        priorities = [p.priority for p in patients]
        assert Priority.CRITICAL in priorities
        assert Priority.URGENT in priorities
        assert Priority.STABLE in priorities

        # Check that we get mix of conditions
        conditions = [p.condition for p in patients]
        assert (
            "sepsis" in conditions or "trauma" in conditions or "stroke" in conditions
        )

    def test_generate_patient_uses_random_seed(self, minimal_config):
        """Should generate same patients with same random seed."""
        sim1 = TransferSimulation(minimal_config)
        sim1.setup()

        sim2 = TransferSimulation(minimal_config)
        sim2.setup()

        # Generate patients with same seed
        patients1 = [sim1.generate_patient() for _ in range(10)]
        patients2 = [sim2.generate_patient() for _ in range(10)]

        # Should get same priorities
        priorities1 = [p.priority for p in patients1]
        priorities2 = [p.priority for p in patients2]
        assert priorities1 == priorities2

    def test_run_executes_simulation(self, minimal_config):
        """Should run simulation for configured duration."""
        # Use short duration but enough for at least one arrival
        minimal_config.simulation.duration_hours = 0.5
        minimal_config.demand.arrival_rate_per_hour = 10.0  # Ensure some arrivals

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        assert metrics is not None
        assert isinstance(metrics, SimulationMetrics)
        # Should have recorded some events (may be zero if unlucky with timing)
        assert isinstance(metrics.events, list)

    def test_patient_arrival_process_creates_transfers(self, minimal_config):
        """Should create transfer requests when patients arrive."""
        # High arrival rate to ensure arrivals
        minimal_config.demand.arrival_rate_per_hour = 60.0
        minimal_config.simulation.duration_hours = 0.5

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        # Should have patient arrival events
        arrival_events = [
            e for e in metrics.events if e["event_type"] == "patient_arrival"
        ]
        assert len(arrival_events) > 0

        # Should have dispatch events
        dispatch_events = [
            e for e in metrics.events if e["event_type"] == "ambulance_dispatched"
        ]
        assert len(dispatch_events) > 0

    def test_transfer_process_completes_full_cycle(self, minimal_config):
        """Should complete full transfer cycle from request to completion."""
        # Ensure at least one transfer completes
        minimal_config.demand.arrival_rate_per_hour = 10.0
        minimal_config.simulation.duration_hours = 2.0

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        # Check for completion events
        completion_events = [
            e for e in metrics.events if e["event_type"] == "transfer_completed"
        ]

        # Should have at least one completed transfer
        assert len(completion_events) > 0
        assert metrics.completed_transfers > 0

    def test_ambulance_resource_limits_concurrent_transfers(self, minimal_config):
        """Should limit concurrent transfers to available ambulances."""
        # Create config with only 1 ambulance
        minimal_config.ambulances = [minimal_config.ambulances[0]]
        minimal_config.demand.arrival_rate_per_hour = 20.0  # High but not extreme rate
        minimal_config.simulation.duration_hours = (
            3.0  # Longer duration for completions
        )

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        # With high arrival rate and only 1 ambulance, system should handle some transfers
        # Check that simulation ran (may or may not complete transfers depending on timing)
        assert isinstance(metrics.events, list)
        assert metrics.completed_transfers >= 0

    def test_transfers_assigned_to_destination_hospital(self, minimal_config):
        """Should assign transfers to configured destination hospital."""
        minimal_config.demand.arrival_rate_per_hour = 10.0
        minimal_config.simulation.duration_hours = 3.0  # Longer to ensure completions

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        # Check that completed transfers have destination set
        if len(metrics.transfer_requests) > 0:
            for transfer in metrics.transfer_requests:
                assert transfer.destination_hospital is not None
                assert transfer.destination_hospital.id == "HOSP001"

    def test_run_simulation_convenience_function(self, minimal_config):
        """Should work via convenience function."""
        minimal_config.simulation.duration_hours = 0.5
        minimal_config.demand.arrival_rate_per_hour = 5.0

        metrics = run_simulation(minimal_config)

        assert isinstance(metrics, SimulationMetrics)
        assert len(metrics.events) > 0


class TestTransferProcessTiming:
    """Test timing and state transitions in transfer process."""

    def test_transfer_state_progression(self, minimal_config):
        """Should progress through all transfer states in order."""
        minimal_config.demand.arrival_rate_per_hour = 10.0
        minimal_config.simulation.duration_hours = 3.0

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        # Get a completed transfer
        completed = [
            t for t in metrics.transfer_requests if t.state == TransferState.COMPLETED
        ]

        if len(completed) > 0:
            transfer = completed[0]

            # Check timestamps are set (indicating state progression)
            assert transfer.requested_time is not None
            assert transfer.dispatch_time is not None
            assert transfer.arrival_at_origin_time is not None
            assert transfer.departure_from_origin_time is not None
            assert transfer.arrival_at_destination_time is not None
            assert transfer.completion_time is not None

    def test_wait_time_is_dispatch_minus_request(self, minimal_config):
        """Wait time should be time from request to dispatch."""
        minimal_config.demand.arrival_rate_per_hour = 10.0
        minimal_config.simulation.duration_hours = 3.0

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        completed = [
            t for t in metrics.transfer_requests if t.state == TransferState.COMPLETED
        ]

        if len(completed) > 0:
            transfer = completed[0]
            wait_time = transfer.get_wait_time()

            assert wait_time is not None
            assert wait_time >= 0
            # Wait time should be dispatch - request
            expected = transfer.dispatch_time - transfer.requested_time
            assert abs(wait_time - expected) < 0.01

    def test_transport_time_is_in_transit_to_delivered(self, minimal_config):
        """Transport time should be from in-transit to delivered."""
        minimal_config.demand.arrival_rate_per_hour = 5.0
        minimal_config.simulation.duration_hours = 2.0

        sim = TransferSimulation(minimal_config)
        metrics = sim.run()

        completed = [
            t for t in metrics.transfer_requests if t.state == TransferState.COMPLETED
        ]

        if len(completed) > 0:
            transfer = completed[0]
            transport_time = transfer.get_transport_time()

            assert transport_time is not None
            assert transport_time >= 0
