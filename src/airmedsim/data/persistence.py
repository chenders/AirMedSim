"""
Helper functions for persisting simulation results to database.

Converts simulation metrics and events into database-compatible format.
"""

import logging
from typing import Dict, Any, List
import numpy as np
from airmedsim.simulation.engine import SimulationMetrics
from airmedsim.data.database import AirMedSimDatabase

logger = logging.getLogger(__name__)


def metrics_to_results_dict(metrics: SimulationMetrics) -> Dict[str, Any]:
    """
    Convert SimulationMetrics to database results format.

    Args:
        metrics: SimulationMetrics object from simulation run

    Returns:
        Dictionary with summary statistics and full results
    """
    # Calculate median times (convert from minutes to hours)
    wait_times = [
        wt / 60.0
        for t in metrics.transfer_requests
        if (wt := t.get_wait_time()) is not None
    ]
    transport_times = [
        tt / 60.0
        for t in metrics.transfer_requests
        if (tt := t.get_transport_time()) is not None
    ]

    median_wait = float(np.median(wait_times)) if wait_times else None
    median_transport = float(np.median(transport_times)) if transport_times else None

    # Build summary (convert average times from minutes to hours)
    avg_wait = metrics.get_average_wait_time()
    avg_transport = metrics.get_average_transport_time()

    summary = {
        "total_requests": len(metrics.transfer_requests),
        "completed": metrics.completed_transfers,
        "avg_wait_time": avg_wait / 60.0 if avg_wait else None,
        "avg_transport_time": avg_transport / 60.0 if avg_transport else None,
        "median_wait_time": median_wait,
        "median_transport_time": median_transport,
    }

    # Convert events timestamps from minutes to hours
    events_in_hours = []
    for event in metrics.events:
        event_copy = event.copy()
        if "timestamp" in event_copy:
            event_copy["timestamp"] = event_copy["timestamp"] / 60.0
        events_in_hours.append(event_copy)

    # Build full results
    results = {
        "summary": summary,
        "events": events_in_hours,
        "transfers": [
            {
                "id": t.id,
                "patient_priority": t.patient.priority.name,
                "patient_condition": t.patient.condition,
                "requested_time": t.requested_time / 60.0 if t.requested_time else None,
                "dispatch_time": t.dispatch_time / 60.0 if t.dispatch_time else None,
                "arrival_at_origin_time": (
                    t.arrival_at_origin_time / 60.0
                    if t.arrival_at_origin_time
                    else None
                ),
                "departure_from_origin_time": (
                    t.departure_from_origin_time / 60.0
                    if t.departure_from_origin_time
                    else None
                ),
                "arrival_at_destination_time": (
                    t.arrival_at_destination_time / 60.0
                    if t.arrival_at_destination_time
                    else None
                ),
                "completion_time": (
                    t.completion_time / 60.0 if t.completion_time else None
                ),
                "state": t.state.name,
                "ambulance_id": (
                    t.assigned_ambulance.id if t.assigned_ambulance else None
                ),
                "origin_hospital_id": (
                    t.origin_hospital.id if t.origin_hospital else None
                ),
                "destination_hospital_id": (
                    t.destination_hospital.id if t.destination_hospital else None
                ),
                "wait_time": wt / 60.0 if (wt := t.get_wait_time()) else None,
                "transport_time": tt / 60.0 if (tt := t.get_transport_time()) else None,
                "total_time": tot / 60.0 if (tot := t.get_total_time()) else None,
            }
            for t in metrics.transfer_requests
        ],
    }

    return results


def format_events_for_db(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Format simulation events for database storage.

    Preserves all event fields (including route_geometry, coordinates, etc.)
    while extracting key indexed fields and converting timestamp to hours.

    Args:
        events: List of raw simulation events

    Returns:
        List of formatted events ready for database insertion
    """
    formatted = []

    for event in events:
        # Start with a copy of all event data to preserve route_geometry,
        # coordinates, and other visualization-critical fields
        formatted_event = event.copy()

        # Convert timestamp from minutes to hours
        formatted_event["timestamp"] = event["timestamp"] / 60.0

        # Ensure required fields exist for database insertion
        formatted_event.setdefault("transfer_id", None)
        formatted_event.setdefault("ambulance_id", None)
        formatted_event.setdefault("priority", None)

        # Initialize hospital ID fields
        formatted_event["from_hospital_id"] = None
        formatted_event["to_hospital_id"] = None

        # Extract hospital IDs based on event type
        event_type = event["event_type"]
        if event_type == "ambulance_dispatched":
            formatted_event["from_hospital_id"] = event.get("origin")
            formatted_event["to_hospital_id"] = event.get("destination")
        elif event_type == "transfer_completed":
            formatted_event["from_hospital_id"] = event.get("origin")
            formatted_event["to_hospital_id"] = event.get("destination")

        formatted.append(formatted_event)

    return formatted


async def save_simulation_to_database(
    db: AirMedSimDatabase,
    config_name: str,
    dispatch_strategy: str,
    config: Dict[str, Any],
    metrics: SimulationMetrics,
) -> int:
    """
    Save complete simulation run and results to database.

    Args:
        db: Database instance
        config_name: Name of configuration used
        dispatch_strategy: Dispatch algorithm name
        config: Full configuration dictionary
        metrics: SimulationMetrics from run

    Returns:
        Simulation run ID
    """
    # Create simulation run record
    run_id = await db.create_simulation_run(config_name, dispatch_strategy, config)

    logger.info(f"Created simulation run {run_id}")

    try:
        # Convert metrics to results format
        results = metrics_to_results_dict(metrics)

        # Save results summary
        await db.complete_simulation_run(run_id, results, status="completed")

        # Save transfer events
        formatted_events = format_events_for_db(metrics.events)
        await db.save_transfer_events(run_id, formatted_events)

        logger.info(
            f"Saved simulation run {run_id}: {results['summary']['completed']} "
            f"transfers, {len(formatted_events)} events"
        )

        return run_id

    except Exception as e:
        logger.error(f"Error saving simulation run {run_id}: {e}")
        # Mark run as failed
        await db.complete_simulation_run(
            run_id, {"summary": {}, "error": str(e)}, status="failed"
        )
        raise


async def load_simulation_results(
    db: AirMedSimDatabase, run_id: int, include_events: bool = False
) -> Dict[str, Any]:
    """
    Load simulation results from database.

    Args:
        db: Database instance
        run_id: Simulation run ID
        include_events: Whether to include full event list

    Returns:
        Dictionary with simulation results
    """
    # Get run metadata and results
    results = await db.get_simulation_results(run_id=run_id)

    if not results:
        raise ValueError(f"No simulation run found with ID {run_id}")

    result = results[0]

    # Optionally load events
    if include_events:
        events = await db.get_transfer_events(run_id)
        result["events"] = events

    logger.info(f"Loaded simulation run {run_id}")
    return result
