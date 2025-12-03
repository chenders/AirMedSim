"""
Core simulation engine using SimPy.

This module implements the discrete event simulation for patient transfer
coordination using the SimPy framework.
"""

import simpy
import numpy as np
from typing import List, Dict, Any
from dataclasses import dataclass, field

from airmedsim.core.entities import (
    Patient,
    Hospital,
    Ambulance,
    TransferRequest,
    Priority,
    TransportMode,
    TransferState,
    Location,
)
from airmedsim.utils.config import Config


@dataclass
class SimulationMetrics:
    """Container for simulation run metrics."""

    transfer_requests: List[TransferRequest] = field(default_factory=list)
    events: List[Dict[str, Any]] = field(default_factory=list)
    completed_transfers: int = 0
    total_wait_time: float = 0.0
    total_transport_time: float = 0.0

    def record_event(self, event_type: str, timestamp: float, **kwargs):
        """Record a simulation event."""
        event = {"timestamp": timestamp, "event_type": event_type, **kwargs}
        self.events.append(event)

    def add_transfer(self, transfer: TransferRequest):
        """Add a transfer request to metrics."""
        self.transfer_requests.append(transfer)
        if transfer.state == TransferState.COMPLETED:
            self.completed_transfers += 1
            wait_time = transfer.get_wait_time()
            if wait_time is not None:
                self.total_wait_time += wait_time
            transport_time = transfer.get_transport_time()
            if transport_time is not None:
                self.total_transport_time += transport_time

    def get_average_wait_time(self) -> float:
        """Calculate average wait time."""
        if self.completed_transfers == 0:
            return 0.0
        return self.total_wait_time / self.completed_transfers

    def get_average_transport_time(self) -> float:
        """Calculate average transport time."""
        if self.completed_transfers == 0:
            return 0.0
        return self.total_transport_time / self.completed_transfers


class TransferSimulation:
    """
    Main simulation class for inter-hospital patient transfers.

    This implements a discrete event simulation where:
    - Patients arrive according to a Poisson process
    - Ambulances serve as limited resources
    - Transfers progress through states (requested, dispatched, in-transit, completed)
    """

    def __init__(self, config: Config):
        """
        Initialize the simulation.

        Args:
            config: Configuration object with simulation parameters
        """
        self.config = config
        self.env: simpy.Environment | None = None
        self.metrics: SimulationMetrics | None = None

        # Resources
        self.ambulances: List[Ambulance] = []
        self.ambulance_resource: simpy.Resource | None = None
        self.hospitals: List[Hospital] = []

        # Random number generator (for reproducibility)
        self.rng: np.random.Generator | None = None

    def setup(self):
        """Set up the simulation environment and resources."""
        # Create SimPy environment
        self.env = simpy.Environment()

        # Initialize random number generator with seed
        self.rng = np.random.default_rng(self.config.simulation.random_seed)

        # Initialize metrics
        self.metrics = SimulationMetrics()

        # Create hospitals from config
        self.hospitals = []
        for hosp_config in self.config.hospitals:
            # Support both 'latitude'/'longitude' and 'lat'/'lon' key names
            lat = hosp_config.get("latitude", hosp_config.get("lat"))
            lon = hosp_config.get("longitude", hosp_config.get("lon"))
            location = Location(
                latitude=lat,
                longitude=lon,
                name=hosp_config["name"],
            )
            hospital = Hospital(
                id=hosp_config["id"],
                name=hosp_config["name"],
                location=location,
                total_beds=hosp_config["total_beds"],
                available_beds=hosp_config["available_beds"],
                trauma_level=hosp_config.get("trauma_level"),
            )
            self.hospitals.append(hospital)

        # Create ambulances from config
        self.ambulances = []
        for amb_config in self.config.ambulances:
            location = Location(
                latitude=amb_config["base_lat"],
                longitude=amb_config["base_lon"],
                name=f"Base for {amb_config['id']}",
            )
            ambulance = Ambulance(
                id=amb_config["id"],
                transport_mode=TransportMode(amb_config["transport_mode"].lower()),
                base_location=location,
                speed_mph=amb_config.get("speed_mph", 50.0),
            )
            self.ambulances.append(ambulance)

        # Create SimPy resource for ambulances (limited capacity)
        self.ambulance_resource = simpy.Resource(
            self.env, capacity=len(self.ambulances)
        )

    def generate_patient(self) -> Patient:
        """
        Generate a patient with random characteristics based on config.

        Returns:
            Patient object with assigned priority and condition
        """
        assert self.rng is not None, "Simulation not set up - call setup() first"
        # Sample priority from distribution
        priorities = list(Priority)
        priority_probs = [
            self.config.demand.priority_distribution.get(p.name, 0.0)
            for p in priorities
        ]
        priority_idx = self.rng.choice(len(priorities), p=priority_probs)
        priority = priorities[priority_idx]

        # Sample condition from distribution
        conditions = list(self.config.demand.condition_distribution.keys())
        condition_probs = list(self.config.demand.condition_distribution.values())
        condition_idx = self.rng.choice(len(conditions), p=condition_probs)
        condition = conditions[condition_idx]

        return Patient(priority=priority, condition=condition)

    def patient_arrival_process(self):
        """
        Generator process for patient arrivals (Poisson process).

        Patients arrive according to exponential inter-arrival times.
        Each arrival creates a transfer request and starts the transfer process.
        """
        assert self.env is not None, "Simulation not set up - call setup() first"
        assert self.rng is not None, "Simulation not set up - call setup() first"
        assert self.metrics is not None, "Simulation not set up - call setup() first"
        while True:
            # Wait for next arrival (exponential inter-arrival time)
            lambda_per_hour = self.config.demand.arrival_rate_per_hour
            inter_arrival_time = self.rng.exponential(
                60.0 / lambda_per_hour
            )  # Convert to minutes
            yield self.env.timeout(inter_arrival_time)

            # Generate patient
            patient = self.generate_patient()
            patient.arrival_time = self.env.now

            # Create transfer request
            # For Phase 1: assume origin is implicit, destination is the single hospital
            transfer = TransferRequest(
                patient=patient,
                destination_hospital=self.hospitals[0] if self.hospitals else None,
                requested_time=self.env.now,
            )

            # Log event
            self.metrics.record_event(
                "patient_arrival",
                timestamp=self.env.now,
                patient_id=patient.id,
                priority=patient.priority.name,
                condition=patient.condition,
            )

            # Start transfer process for this patient
            self.env.process(self.transfer_process(transfer))

    def transfer_process(self, transfer: TransferRequest):
        """
        Process a single patient transfer from request to completion.

        Args:
            transfer: The transfer request to process

        This generator process:
        1. Waits for ambulance availability (resource request)
        2. Dispatches ambulance
        3. Travels to destination
        4. Delivers patient
        5. Releases ambulance resource
        """
        assert self.env is not None, "Simulation not set up - call setup() first"
        assert (
            self.ambulance_resource is not None
        ), "Simulation not set up - call setup() first"
        assert self.rng is not None, "Simulation not set up - call setup() first"
        assert self.metrics is not None, "Simulation not set up - call setup() first"
        # Request ambulance resource
        request_time = self.env.now
        with self.ambulance_resource.request() as ambulance_request:
            # Wait for ambulance to become available
            yield ambulance_request

            # Ambulance assigned - update state
            dispatch_time = self.env.now
            transfer.update_state(TransferState.DISPATCHED, dispatch_time)
            transfer.assigned_ambulance = (
                self.ambulances[0] if self.ambulances else None
            )

            # Log dispatch event
            self.metrics.record_event(
                "ambulance_dispatched",
                timestamp=dispatch_time,
                transfer_id=transfer.id,
                wait_time=dispatch_time - request_time,
                ambulance_id=(
                    transfer.assigned_ambulance.id
                    if transfer.assigned_ambulance
                    else None
                ),
            )

            # Simulate dispatch delay (time to assign and notify)
            dispatch_delay = max(
                0,
                self.rng.normal(
                    self.config.operations.dispatch_time_mean,
                    self.config.operations.dispatch_time_std,
                ),
            )
            yield self.env.timeout(dispatch_delay)

            # For Phase 1: simplified travel time (assume 30 minute average)
            # This will be replaced with actual routing in Phase 2
            travel_time = max(5, self.rng.normal(30, 10))  # minutes
            yield self.env.timeout(travel_time)

            # Arrival at origin (in Phase 1, we simplify this step)
            arrival_origin_time = self.env.now
            transfer.update_state(TransferState.ARRIVED_AT_ORIGIN, arrival_origin_time)

            # Scene time (loading patient)
            scene_time = max(
                0,
                self.rng.normal(
                    self.config.operations.scene_time_mean,
                    self.config.operations.scene_time_std,
                ),
            )
            yield self.env.timeout(scene_time)

            # Depart from origin
            departure_time = self.env.now
            transfer.update_state(TransferState.IN_TRANSIT, departure_time)

            # Transport to destination
            transport_time = max(5, self.rng.normal(30, 10))  # minutes
            yield self.env.timeout(transport_time)

            # Arrival at destination
            arrival_dest_time = self.env.now
            transfer.update_state(TransferState.DELIVERED, arrival_dest_time)

            # Handoff time at destination
            handoff_time = max(
                0,
                self.rng.normal(
                    self.config.operations.handoff_time_mean,
                    self.config.operations.handoff_time_std,
                ),
            )
            yield self.env.timeout(handoff_time)

            # Transfer complete
            completion_time = self.env.now
            transfer.update_state(TransferState.COMPLETED, completion_time)

            # Log completion
            self.metrics.record_event(
                "transfer_completed",
                timestamp=completion_time,
                transfer_id=transfer.id,
                total_time=transfer.get_total_time(),
                wait_time=transfer.get_wait_time(),
                transport_time=transfer.get_transport_time(),
            )

            # Add to metrics
            self.metrics.add_transfer(transfer)

            # Ambulance now released (resource context manager handles this)

    def run(self) -> SimulationMetrics:
        """
        Run the simulation.

        Returns:
            SimulationMetrics object with results
        """
        # Set up simulation
        self.setup()

        # These are guaranteed to be set after setup()
        assert self.env is not None
        assert self.metrics is not None

        # Start patient arrival process
        self.env.process(self.patient_arrival_process())

        # Run simulation for configured duration
        duration_minutes = self.config.simulation.duration_hours * 60
        self.env.run(until=duration_minutes)

        return self.metrics


def run_simulation(config: Config) -> SimulationMetrics:
    """
    Convenience function to create and run a simulation.

    Args:
        config: Configuration object

    Returns:
        SimulationMetrics with results
    """
    sim = TransferSimulation(config)
    return sim.run()
