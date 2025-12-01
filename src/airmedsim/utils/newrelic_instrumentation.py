"""
New Relic custom events instrumentation for AirMedSim simulation metrics.

This module provides instrumentation helpers to record custom events and attributes
to New Relic for simulation lifecycle tracking and KPI analysis.
"""

import os
from typing import Any, Optional

# Conditional New Relic import - gracefully handle if not installed or not configured
try:
    import newrelic.agent

    # Only enable if license key is configured
    NEWRELIC_AVAILABLE = bool(os.getenv("NEW_RELIC_LICENSE_KEY"))
except ImportError:
    NEWRELIC_AVAILABLE = False


def record_custom_event(event_type: str, params: dict[str, Any]) -> None:
    """
    Record a custom event to New Relic.

    Args:
        event_type: Name of the custom event (e.g., "SimulationStarted")
        params: Dictionary of event attributes
    """
    if not NEWRELIC_AVAILABLE:
        return
    try:
        newrelic.agent.record_custom_event(event_type, params)
    except Exception:
        pass  # Don't break simulation for instrumentation failures


def add_custom_attribute(name: str, value: Any) -> None:
    """
    Add a custom attribute to the current New Relic transaction.

    Args:
        name: Attribute name
        value: Attribute value
    """
    if not NEWRELIC_AVAILABLE:
        return
    try:
        newrelic.agent.add_custom_attribute(name, value)
    except Exception:
        pass  # Don't break simulation for instrumentation failures


def record_custom_metric(name: str, value: float) -> None:
    """
    Record a custom metric to New Relic.

    Args:
        name: Metric name (will be prefixed with "Custom/")
        value: Metric value
    """
    if not NEWRELIC_AVAILABLE:
        return
    try:
        newrelic.agent.record_custom_metric(f"Custom/{name}", value)
    except Exception:
        pass  # Don't break simulation for instrumentation failures


class SimulationInstrumentation:
    """
    Helper class for instrumenting simulation runs with New Relic custom events.

    Usage:
        instrumentation = SimulationInstrumentation(
            run_id="sim_123",
            config_name="montana_simulation",
            dispatch_strategy="closest_available"
        )
        instrumentation.record_started(duration_hours=168, ...)
        # ... run simulation ...
        instrumentation.record_completed(total_transfers=84, ...)
    """

    def __init__(self, run_id: str, config_name: str, dispatch_strategy: str) -> None:
        """
        Initialize simulation instrumentation.

        Args:
            run_id: Unique simulation run identifier
            config_name: Name of the simulation configuration
            dispatch_strategy: Dispatch algorithm used
        """
        self.run_id = run_id
        self.config_name = config_name
        self.dispatch_strategy = dispatch_strategy

    def record_started(
        self,
        duration_hours: float,
        ambulance_count: int,
        hospital_count: int,
        arrival_rate: float,
        warm_up_hours: float = 0,
        replications: int = 1,
        random_seed: Optional[int] = None,
    ) -> None:
        """
        Record simulation start event.

        Args:
            duration_hours: Total simulation duration in hours
            ambulance_count: Number of ambulances in simulation
            hospital_count: Number of hospitals in simulation
            arrival_rate: Patient arrival rate per hour
            warm_up_hours: Warm-up period in hours
            replications: Number of simulation replications
            random_seed: Random seed used
        """
        record_custom_event(
            "SimulationStarted",
            {
                "run_id": self.run_id,
                "config_name": self.config_name,
                "dispatch_strategy": self.dispatch_strategy,
                "duration_hours": duration_hours,
                "warm_up_hours": warm_up_hours,
                "replications": replications,
                "random_seed": random_seed,
                "ambulance_count": ambulance_count,
                "hospital_count": hospital_count,
                "arrival_rate_per_hour": arrival_rate,
            },
        )

    def record_completed(
        self,
        total_transfers: int,
        completed: int,
        avg_wait_min: float,
        avg_transport_min: float,
        completion_rate: float,
        exec_seconds: float,
        refused: int = 0,
        median_wait_min: Optional[float] = None,
        median_transport_min: Optional[float] = None,
        p95_total_min: Optional[float] = None,
    ) -> None:
        """
        Record simulation completion event.

        Args:
            total_transfers: Total number of transfer requests
            completed: Number of completed transfers
            avg_wait_min: Average wait time in minutes
            avg_transport_min: Average transport time in minutes
            completion_rate: Fraction of completed transfers (0-1)
            exec_seconds: Wall-clock execution time in seconds
            refused: Number of refused transfers
            median_wait_min: Median wait time in minutes
            median_transport_min: Median transport time in minutes
            p95_total_min: 95th percentile total time in minutes
        """
        event_data = {
            "run_id": self.run_id,
            "config_name": self.config_name,
            "dispatch_strategy": self.dispatch_strategy,
            "status": "completed",
            "total_transfers": total_transfers,
            "completed_transfers": completed,
            "refused_transfers": refused,
            "avg_wait_time_minutes": avg_wait_min,
            "avg_transport_time_minutes": avg_transport_min,
            "completion_rate": completion_rate,
            "execution_duration_seconds": exec_seconds,
        }
        if median_wait_min is not None:
            event_data["median_wait_time_minutes"] = median_wait_min
        if median_transport_min is not None:
            event_data["median_transport_time_minutes"] = median_transport_min
        if p95_total_min is not None:
            event_data["p95_total_time_minutes"] = p95_total_min

        record_custom_event("SimulationCompleted", event_data)

    def record_failed(
        self,
        error_type: str,
        error_message: str,
        exec_seconds: float,
        events_before_failure: int = 0,
        transfers_before_failure: int = 0,
    ) -> None:
        """
        Record simulation failure event.

        Args:
            error_type: Exception class name
            error_message: Error message
            exec_seconds: Execution time before failure
            events_before_failure: Number of events processed before failure
            transfers_before_failure: Number of transfers processed before failure
        """
        record_custom_event(
            "SimulationFailed",
            {
                "run_id": self.run_id,
                "config_name": self.config_name,
                "dispatch_strategy": self.dispatch_strategy,
                "status": "failed",
                "error_type": error_type,
                "error_message": error_message[:500],  # Truncate long messages
                "execution_duration_seconds": exec_seconds,
                "events_before_failure": events_before_failure,
                "transfers_before_failure": transfers_before_failure,
            },
        )

    def record_transfer_dispatched(
        self,
        transfer_id: str,
        ambulance_id: str,
        transport_mode: str,
        wait_time_min: float,
        patient_priority: str,
        origin_id: Optional[str] = None,
        destination_id: Optional[str] = None,
        estimated_travel_min: Optional[float] = None,
        distance_km: Optional[float] = None,
    ) -> None:
        """
        Record ambulance dispatch event for a transfer.

        Args:
            transfer_id: Unique transfer identifier
            ambulance_id: Ambulance assigned
            transport_mode: Type of transport (air, ground_als, etc.)
            wait_time_min: Time from request to dispatch in minutes
            patient_priority: Patient priority (critical, urgent, stable)
            origin_id: Origin hospital/facility ID
            destination_id: Destination hospital ID
            estimated_travel_min: Estimated travel time in minutes
            distance_km: Distance to destination in km
        """
        event_data = {
            "run_id": self.run_id,
            "transfer_id": transfer_id,
            "ambulance_id": ambulance_id,
            "transport_mode": transport_mode,
            "wait_time_minutes": wait_time_min,
            "patient_priority": patient_priority,
        }
        if origin_id:
            event_data["origin_id"] = origin_id
        if destination_id:
            event_data["destination_id"] = destination_id
        if estimated_travel_min is not None:
            event_data["estimated_travel_minutes"] = estimated_travel_min
        if distance_km is not None:
            event_data["distance_km"] = distance_km

        record_custom_event("TransferDispatched", event_data)

    def record_transfer_completed(
        self,
        transfer_id: str,
        wait_min: float,
        transport_min: float,
        total_min: float,
        patient_priority: str,
        ambulance_id: Optional[str] = None,
        origin_id: Optional[str] = None,
        destination_id: Optional[str] = None,
        outcome: str = "success",
    ) -> None:
        """
        Record transfer completion event.

        Args:
            transfer_id: Unique transfer identifier
            wait_min: Wait time from request to dispatch in minutes
            transport_min: Transport time from scene to hospital in minutes
            total_min: Total transfer time in minutes
            patient_priority: Patient priority
            ambulance_id: Ambulance that completed the transfer
            origin_id: Origin facility ID
            destination_id: Destination hospital ID
            outcome: Transfer outcome (success, refused, etc.)
        """
        event_data = {
            "run_id": self.run_id,
            "transfer_id": transfer_id,
            "wait_time_minutes": wait_min,
            "transport_time_minutes": transport_min,
            "total_time_minutes": total_min,
            "patient_priority": patient_priority,
            "outcome": outcome,
        }
        if ambulance_id:
            event_data["ambulance_id"] = ambulance_id
        if origin_id:
            event_data["origin_id"] = origin_id
        if destination_id:
            event_data["destination_id"] = destination_id

        record_custom_event("TransferCompleted", event_data)

    def record_transfer_refused(
        self,
        transfer_id: str,
        patient_priority: str,
        reason: str,
        origin_id: Optional[str] = None,
        available_hospitals: int = 0,
        available_ambulances: int = 0,
    ) -> None:
        """
        Record transfer refusal event.

        Args:
            transfer_id: Unique transfer identifier
            patient_priority: Patient priority
            reason: Refusal reason (no_ambulance, no_capacity, etc.)
            origin_id: Origin facility ID
            available_hospitals: Number of available hospitals at time of refusal
            available_ambulances: Number of available ambulances at time of refusal
        """
        event_data = {
            "run_id": self.run_id,
            "transfer_id": transfer_id,
            "patient_priority": patient_priority,
            "reason": reason,
            "available_hospitals_count": available_hospitals,
            "available_ambulances_count": available_ambulances,
        }
        if origin_id:
            event_data["origin_id"] = origin_id

        record_custom_event("TransferRefused", event_data)

    def record_utilization_snapshot(
        self,
        sim_time_min: float,
        total_ambulances: int,
        idle: int,
        busy: int,
        utilization_rate: float,
        queue_length: int,
        air_busy: int = 0,
        ground_busy: int = 0,
    ) -> None:
        """
        Record ambulance utilization snapshot.

        Args:
            sim_time_min: Simulation time in minutes
            total_ambulances: Total ambulance count
            idle: Number of idle ambulances
            busy: Number of busy ambulances
            utilization_rate: Utilization rate (0-1)
            queue_length: Number of transfers waiting in queue
            air_busy: Number of busy air ambulances
            ground_busy: Number of busy ground ambulances
        """
        record_custom_event(
            "AmbulanceUtilization",
            {
                "run_id": self.run_id,
                "simulation_time_minutes": sim_time_min,
                "total_ambulances": total_ambulances,
                "ambulances_idle": idle,
                "ambulances_busy": busy,
                "utilization_rate": utilization_rate,
                "queue_length": queue_length,
                "air_ambulances_busy": air_busy,
                "ground_ambulances_busy": ground_busy,
            },
        )


# Convenience instance for direct use
def create_simulation_instrumentation(
    run_id: str, config_name: str, dispatch_strategy: str
) -> SimulationInstrumentation:
    """
    Factory function to create simulation instrumentation.

    Args:
        run_id: Unique simulation run identifier
        config_name: Name of the simulation configuration
        dispatch_strategy: Dispatch algorithm used

    Returns:
        SimulationInstrumentation instance
    """
    return SimulationInstrumentation(
        run_id=run_id,
        config_name=config_name,
        dispatch_strategy=dispatch_strategy,
    )
