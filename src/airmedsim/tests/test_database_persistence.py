"""Tests for database persistence of simulation results."""

import pytest
import asyncio
from airmedsim.data.database import AirMedSimDatabase


@pytest.fixture
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db():
    """Create test database connection."""
    import os

    # Use test database URL if available
    test_db_url = os.environ.get("TEST_DATABASE_URL", os.environ.get("DATABASE_URL"))
    db = AirMedSimDatabase(test_db_url)
    yield db
    await db.close()


@pytest.mark.asyncio
async def test_save_transfer_events_with_hospital_ids(db):
    """Test that transfer events save hospital IDs correctly within VARCHAR(20) constraint."""
    # Create a simulation run first
    config = {
        "simulation": {
            "duration_hours": 1,
            "warm_up_hours": 0,
            "replications": 1,
            "random_seed": 42,
        },
        "demand": {
            "arrival_rate_per_hour": 1.0,
            "priority_distribution": {"STABLE": 1.0},
            "condition_distribution": {"general": 1.0},
        },
        "hospitals": [],
        "ambulances": [],
    }

    run_id = await db.create_simulation_run(
        config_name="test_config",
        dispatch_strategy="closest_available",
        config=config,
    )

    # Create test events with hospital IDs (should be <= 20 chars)
    events = [
        {
            "transfer_id": "test-transfer-1",
            "event_type": "patient_arrival",
            "timestamp": 0.0,
            "from_hospital_id": "271300",  # CMS ID - short
            "to_hospital_id": None,
            "ambulance_id": None,
            "priority": "STABLE",
        },
        {
            "transfer_id": "test-transfer-1",
            "event_type": "ambulance_dispatched",
            "timestamp": 5.0,
            "from_hospital_id": "271300",  # Origin CMS ID
            "to_hospital_id": "270004",  # Destination CMS ID
            "ambulance_id": "AMB001",
            "priority": "STABLE",
        },
        {
            "transfer_id": "test-transfer-1",
            "event_type": "transfer_completed",
            "timestamp": 60.0,
            "from_hospital_id": "271300",
            "to_hospital_id": "270004",
            "ambulance_id": "AMB001",
            "priority": "STABLE",
        },
    ]

    # Save events - should succeed with short IDs
    count = await db.save_transfer_events(run_id, events)
    assert count == 3

    # Retrieve and verify
    saved_events = await db.get_transfer_events(run_id)
    assert len(saved_events) == 3
    assert saved_events[0]["from_hospital_id"] == "271300"
    assert saved_events[1]["to_hospital_id"] == "270004"


@pytest.mark.asyncio
async def test_save_transfer_events_rejects_long_hospital_names(db):
    """Test that transfer events fail with hospital names that exceed VARCHAR(20)."""
    config = {
        "simulation": {"duration_hours": 1, "warm_up_hours": 0, "replications": 1},
        "demand": {
            "arrival_rate_per_hour": 1.0,
            "priority_distribution": {"STABLE": 1.0},
            "condition_distribution": {"general": 1.0},
        },
        "hospitals": [],
        "ambulances": [],
    }

    run_id = await db.create_simulation_run(
        config_name="test_config",
        dispatch_strategy="closest_available",
        config=config,
    )

    # Create event with hospital NAME instead of ID (too long)
    events = [
        {
            "transfer_id": "test-transfer-1",
            "event_type": "ambulance_dispatched",
            "timestamp": 5.0,
            "from_hospital_id": "FALLON MEDICAL COMPLEX HOSPITAL",  # 33 chars - too long!
            "to_hospital_id": "BILLINGS CLINIC",  # 15 chars
            "ambulance_id": "AMB001",
            "priority": "STABLE",
        }
    ]

    # Should raise an error due to VARCHAR(20) constraint
    with pytest.raises(Exception) as exc_info:
        await db.save_transfer_events(run_id, events)

    assert (
        "too long" in str(exc_info.value).lower()
        or "violates" in str(exc_info.value).lower()
    )


@pytest.mark.asyncio
async def test_save_transfer_events_with_null_transfer_id(db):
    """Test that events can have null transfer_id (pre-transfer events)."""
    config = {
        "simulation": {"duration_hours": 1, "warm_up_hours": 0, "replications": 1},
        "demand": {
            "arrival_rate_per_hour": 1.0,
            "priority_distribution": {"STABLE": 1.0},
            "condition_distribution": {"general": 1.0},
        },
        "hospitals": [],
        "ambulances": [],
    }

    run_id = await db.create_simulation_run(
        config_name="test_config",
        dispatch_strategy="closest_available",
        config=config,
    )

    # Patient arrival event occurs before transfer is created
    events = [
        {
            "transfer_id": None,  # No transfer ID yet
            "event_type": "patient_arrival",
            "timestamp": 0.0,
            "from_hospital_id": None,
            "to_hospital_id": None,
            "ambulance_id": None,
            "priority": "STABLE",
        }
    ]

    # Should succeed with null transfer_id
    count = await db.save_transfer_events(run_id, events)
    assert count == 1

    saved_events = await db.get_transfer_events(run_id)
    assert len(saved_events) == 1
    assert saved_events[0]["transfer_id"] is None


@pytest.mark.asyncio
async def test_create_simulation_config_with_complete_data(db):
    """Test creating simulation config with all required fields."""
    config = {
        "simulation": {
            "duration_hours": 168,
            "warm_up_hours": 24,
            "replications": 1,
            "random_seed": 42,
        },
        "demand": {
            "arrival_rate_per_hour": 5.0,
            "priority_distribution": {"CRITICAL": 0.15, "URGENT": 0.5, "STABLE": 0.35},
            "condition_distribution": {"trauma": 0.2, "cardiac": 0.3, "general": 0.5},
        },
        "routing": {
            "method": "osrm",
            "osrm_host": "http://osrm-montana:5000",
            "distance_multiplier": 1.4,
        },
        "operations": {
            "scene_time_mean": 15.0,
            "scene_time_std": 3.0,
            "handoff_time_mean": 10.0,
            "handoff_time_std": 2.0,
            "dispatch_time_mean": 5.0,
            "dispatch_time_std": 1.0,
        },
        "hospitals": [
            {
                "id": "270004",
                "name": "BILLINGS CLINIC",
                "lat": 45.789606,
                "lon": -108.5136577,
                "total_beds": 150,
                "available_beds": 30,
            }
        ],
        "ambulances": [
            {
                "id": "AMB001",
                "transport_mode": "GROUND_ALS",
                "base_lat": 46.5829746,
                "base_lon": -111.9966801,
                "speed_mph": 55.0,
            }
        ],
        "transfer_origins": [
            {
                "id": "271300",
                "name": "POPLAR COMMUNITY HOSPITAL",
                "lat": 48.1148285,
                "lon": -105.1945563,
                "arrival_rate": 0.5,
            }
        ],
    }

    config_id = await db.create_simulation_config(
        name="test_complete_config",
        config=config,
        description="Test config with all sections",
    )

    assert config_id > 0

    # Retrieve and verify
    retrieved = await db.get_simulation_config("test_complete_config")
    assert retrieved is not None
    assert retrieved["duration_hours"] == 168
    assert retrieved["arrival_rate_per_hour"] == 5.0
    assert len(retrieved["hospitals"]) == 1
    assert len(retrieved["ambulances"]) == 1
    assert len(retrieved["transfer_origins"]) == 1


@pytest.mark.asyncio
async def test_event_timestamps_stored_in_hours(db):
    """Test that event timestamps are stored in hours, not minutes."""
    config = {
        "simulation": {"duration_hours": 168, "warm_up_hours": 0, "replications": 1},
        "demand": {
            "arrival_rate_per_hour": 1.0,
            "priority_distribution": {"STABLE": 1.0},
            "condition_distribution": {"general": 1.0},
        },
        "hospitals": [],
        "ambulances": [],
    }

    run_id = await db.create_simulation_run(
        config_name="test_timestamp_units",
        dispatch_strategy="closest_available",
        config=config,
    )

    # Events with timestamps in hours (as they should be after conversion)
    events = [
        {
            "transfer_id": "test-transfer-1",
            "event_type": "patient_arrival",
            "timestamp": 4.5,  # 4.5 hours, NOT 270 minutes
            "from_hospital_id": None,
            "to_hospital_id": None,
            "ambulance_id": None,
            "priority": "STABLE",
        },
        {
            "transfer_id": "test-transfer-1",
            "event_type": "ambulance_dispatched",
            "timestamp": 12.3,  # 12.3 hours, NOT 738 minutes
            "from_hospital_id": "271300",
            "to_hospital_id": "270004",
            "ambulance_id": "AMB001",
            "priority": "STABLE",
        },
        {
            "transfer_id": "test-transfer-1",
            "event_type": "transfer_completed",
            "timestamp": 15.7,  # 15.7 hours, NOT 942 minutes
            "from_hospital_id": "271300",
            "to_hospital_id": "270004",
            "ambulance_id": "AMB001",
            "priority": "STABLE",
        },
    ]

    await db.save_transfer_events(run_id, events)

    # Retrieve and verify timestamps are in reasonable hour range
    saved_events = await db.get_transfer_events(run_id)
    assert len(saved_events) == 3

    for event in saved_events:
        timestamp = event["timestamp"]
        # For a 168-hour simulation, all timestamps should be < 200
        # If they were in minutes, they'd be > 10,000
        assert (
            timestamp < 200
        ), f"Timestamp {timestamp} appears to be in minutes, not hours"
        assert timestamp >= 0, f"Timestamp {timestamp} should be non-negative"


@pytest.mark.asyncio
async def test_timestamps_exceed_minutes_threshold_fails(db):
    """Test that timestamps in minutes range are caught (validation test)."""
    config = {
        "simulation": {"duration_hours": 168, "warm_up_hours": 0, "replications": 1},
        "demand": {
            "arrival_rate_per_hour": 1.0,
            "priority_distribution": {"STABLE": 1.0},
            "condition_distribution": {"general": 1.0},
        },
        "hospitals": [],
        "ambulances": [],
    }

    run_id = await db.create_simulation_run(
        config_name="test_bad_timestamps",
        dispatch_strategy="closest_available",
        config=config,
    )

    # This test validates that if someone accidentally stores timestamps in minutes,
    # our validation would catch it (this would be a bug in persistence.py)
    bad_events = [
        {
            "transfer_id": "test-transfer-1",
            "event_type": "patient_arrival",
            "timestamp": 9972.0,  # 9972 hours - clearly wrong (should be ~166)
            "from_hospital_id": None,
            "to_hospital_id": None,
            "ambulance_id": None,
            "priority": "STABLE",
        }
    ]

    # Save bad events (database won't reject, it's just a float)
    await db.save_transfer_events(run_id, bad_events)

    # But when we retrieve them, our tests should flag this as suspicious
    saved_events = await db.get_transfer_events(run_id)
    assert len(saved_events) == 1

    # This assertion would FAIL if timestamps were accidentally in minutes
    # That's the point - it catches the bug
    timestamp = saved_events[0]["timestamp"]

    # For a 168-hour simulation, timestamps > 200 suggest minutes instead of hours
    if timestamp > 200:
        pytest.fail(
            f"Timestamp {timestamp} is suspiciously high for a 168-hour simulation. "
            f"This suggests timestamps are being stored in minutes instead of hours. "
            f"Check persistence.py for proper conversion (divide by 60.0)."
        )


@pytest.mark.asyncio
async def test_summary_statistics_in_hours(db):
    """Test that summary statistics are stored in hours, not minutes."""
    config = {
        "simulation": {"duration_hours": 168, "warm_up_hours": 0, "replications": 1},
        "demand": {
            "arrival_rate_per_hour": 1.0,
            "priority_distribution": {"STABLE": 1.0},
            "condition_distribution": {"general": 1.0},
        },
        "hospitals": [],
        "ambulances": [],
    }

    run_id = await db.create_simulation_run(
        config_name="test_summary_units",
        dispatch_strategy="closest_available",
        config=config,
    )

    # Realistic summary statistics in hours
    # Target: total transfer time < 4 hours (call-to-dispatch < 10 min, transport < 2 hours)
    results = {
        "summary": {
            "total_requests": 50,
            "completed": 48,
            "avg_wait_time": 0.5,  # 30 minutes average wait time
            "avg_transport_time": 1.5,  # 90 minutes average transport time
            "median_wait_time": 0.3,  # 18 minutes median wait time
            "median_transport_time": 1.2,  # 72 minutes median transport time
        },
        "events": [],
        "transfers": [],
    }

    await db.complete_simulation_run(run_id, results, status="completed")

    # Retrieve and verify
    saved_results = await db.get_simulation_results(run_id=run_id)
    assert len(saved_results) == 1

    result = saved_results[0]

    # Check that average times are in reasonable hour ranges
    avg_wait = result["avg_wait_time_minutes"]  # Column name is misleading
    assert (
        avg_wait < 100
    ), f"Average wait time {avg_wait} appears to be in minutes, not hours"

    avg_transport = result["avg_transport_time_minutes"]  # Column name is misleading
    assert (
        avg_transport < 50
    ), f"Average transport time {avg_transport} appears to be in minutes, not hours"

    median_wait = result["median_wait_time_minutes"]
    assert (
        median_wait < 100
    ), f"Median wait time {median_wait} appears to be in minutes, not hours"

    median_transport = result["median_transport_time_minutes"]
    assert (
        median_transport < 50
    ), f"Median transport time {median_transport} appears to be in minutes, not hours"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
