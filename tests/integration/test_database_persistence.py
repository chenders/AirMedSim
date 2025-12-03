"""
Integration tests for database persistence of simulation results.

Tests the full flow of saving and retrieving simulation results from PostgreSQL.
"""

import pytest
import os
from airmedsim.data.database import AirMedSimDatabase
from airmedsim.data.persistence import (
    save_simulation_to_database,
    metrics_to_results_dict,
)
from airmedsim.simulation.engine import SimulationMetrics
from airmedsim.core.entities import (
    Patient,
    TransferRequest,
    Priority,
    TransferState,
)


# Skip if database not available
pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL not set - skipping database tests",
)


@pytest.fixture
async def test_db():
    """Create test database connection."""
    db = AirMedSimDatabase()
    yield db
    await db.close()


@pytest.fixture
def sample_metrics():
    """Create sample simulation metrics for testing."""
    metrics = SimulationMetrics()

    # Add some events
    metrics.record_event("patient_arrival", timestamp=10.0, patient_id="P001")
    metrics.record_event(
        "ambulance_dispatched",
        timestamp=15.0,
        transfer_id="T001",
        ambulance_id="AMB001",
    )
    metrics.record_event("transfer_completed", timestamp=60.0, transfer_id="T001")

    # Add a completed transfer
    patient = Patient(priority=Priority.URGENT, condition="cardiac")
    transfer = TransferRequest(patient=patient, requested_time=10.0)
    transfer.update_state(TransferState.DISPATCHED, 15.0)
    transfer.update_state(TransferState.ARRIVED_AT_ORIGIN, 30.0)
    transfer.update_state(TransferState.IN_TRANSIT, 40.0)
    transfer.update_state(TransferState.DELIVERED, 55.0)
    transfer.update_state(TransferState.COMPLETED, 60.0)

    metrics.add_transfer(transfer)

    return metrics


@pytest.mark.asyncio
async def test_metrics_to_results_dict(sample_metrics):
    """Should convert metrics to database-compatible dict."""
    results = metrics_to_results_dict(sample_metrics)

    assert "summary" in results
    assert "events" in results
    assert "transfers" in results

    # Check summary
    assert results["summary"]["total_requests"] == 1
    assert results["summary"]["completed"] == 1
    assert results["summary"]["avg_wait_time"] == 5.0  # 15 - 10


@pytest.mark.asyncio
async def test_save_and_retrieve_simulation(test_db, sample_metrics):
    """Should save simulation results and retrieve them."""
    config = {
        "simulation": {
            "duration_hours": 1,
            "warm_up_hours": 0,
            "replications": 1,
            "random_seed": 42,
        }
    }

    # Save simulation
    run_id = await save_simulation_to_database(
        test_db, "test_config", "closest_available", config, sample_metrics
    )

    assert run_id is not None
    assert isinstance(run_id, int)

    # Retrieve results
    results = await test_db.get_simulation_results(run_id=run_id)

    assert len(results) == 1
    result = results[0]

    assert result["id"] == run_id
    assert result["config_name"] == "test_config"
    assert result["dispatch_strategy"] == "closest_available"
    assert result["status"] == "completed"
    assert result["completed_transfers"] == 1


@pytest.mark.asyncio
async def test_retrieve_transfer_events(test_db, sample_metrics):
    """Should save and retrieve transfer events."""
    config = {
        "simulation": {
            "duration_hours": 1,
            "warm_up_hours": 0,
            "replications": 1,
            "random_seed": 42,
        }
    }

    # Save simulation
    run_id = await save_simulation_to_database(
        test_db, "test_events", "priority_weighted", config, sample_metrics
    )

    # Retrieve events
    events = await test_db.get_transfer_events(run_id)

    assert len(events) > 0
    assert all("event_type" in e for e in events)
    assert all("timestamp" in e for e in events)


@pytest.mark.asyncio
async def test_filter_events_by_type(test_db, sample_metrics):
    """Should filter events by type."""
    config = {"simulation": {"duration_hours": 1, "random_seed": 42}}

    # Save simulation
    run_id = await save_simulation_to_database(
        test_db, "test_filter", "load_balancing", config, sample_metrics
    )

    # Retrieve only arrival events
    arrival_events = await test_db.get_transfer_events(
        run_id, event_type="patient_arrival"
    )

    assert all(e["event_type"] == "patient_arrival" for e in arrival_events)


@pytest.mark.asyncio
async def test_get_simulation_results_no_duplicates(test_db, sample_metrics):
    """Should return unique simulation runs even with duplicate result rows.

    Tests the DISTINCT ON fix that prevents duplicate rows in the results
    when the simulation_results table has multiple rows per run_id.
    """
    from sqlalchemy import text

    config = {"simulation": {"duration_hours": 1, "random_seed": 42}}

    # Save simulation (creates one run + one result row)
    run_id = await save_simulation_to_database(
        test_db, "test_distinct", "closest_available", config, sample_metrics
    )

    # Manually insert a duplicate result row for the same run_id
    # This simulates the production bug where multiple result rows exist
    async with test_db.engine.begin() as conn:
        await conn.execute(
            text(
                """
                INSERT INTO simulation_results (
                    run_id, total_requests, completed_transfers,
                    avg_wait_time_minutes, avg_transport_time_minutes,
                    results_json
                )
                SELECT run_id, total_requests, completed_transfers,
                       avg_wait_time_minutes, avg_transport_time_minutes,
                       results_json
                FROM simulation_results
                WHERE run_id = :run_id
                """
            ),
            {"run_id": run_id},
        )

    # Verify there are now 2 result rows for this run_id
    async with test_db.engine.connect() as conn:
        result = await conn.execute(
            text("SELECT COUNT(*) FROM simulation_results WHERE run_id = :run_id"),
            {"run_id": run_id},
        )
        count = result.scalar()
        assert count == 2, f"Expected 2 duplicate rows, got {count}"

    # Get results - should return only 1 result (not 2 duplicates)
    results = await test_db.get_simulation_results(run_id=run_id)
    assert len(results) == 1, f"Expected 1 result with DISTINCT ON, got {len(results)}"
    assert results[0]["id"] == run_id

    # Also test the list query (no run_id filter)
    all_results = await test_db.get_simulation_results(limit=100)
    # Count how many times our run_id appears
    matching_runs = [r for r in all_results if r["id"] == run_id]
    assert (
        len(matching_runs) == 1
    ), f"Expected run_id {run_id} to appear once in list, got {len(matching_runs)}"
