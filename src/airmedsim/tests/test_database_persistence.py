"""Tests for database persistence of simulation results."""

import pytest
import asyncio
from typing import Dict, Any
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

    assert "too long" in str(exc_info.value).lower() or "violates" in str(
        exc_info.value
    ).lower()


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


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
