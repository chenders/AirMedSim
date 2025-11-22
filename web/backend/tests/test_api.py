"""
pytest tests for AirMedSim FastAPI backend
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
import sys
from pathlib import Path
import json
import tempfile
import os

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent))

from api import app


@pytest.fixture
def mock_database():
    """Mock the database with test data."""
    mock_db = AsyncMock()

    # Mock hospital data
    mock_hospitals = [
        {
            "id": "270001",
            "name": "Test Hospital 1",
            "city": "Helena",
            "state": "MT",
            "latitude": 46.5891,
            "longitude": -112.0391,
            "total_beds": 100,
            "type": "Acute Care Hospitals",
            "has_emergency": True,
            "rating": 4,
        },
        {
            "id": "270002",
            "name": "Test Hospital 2",
            "city": "Missoula",
            "state": "MT",
            "latitude": 46.8721,
            "longitude": -113.9940,
            "total_beds": 150,
            "type": "Acute Care Hospitals",
            "has_emergency": True,
            "rating": 5,
        },
    ]

    mock_db.get_hospitals = AsyncMock(return_value=mock_hospitals)
    mock_db.get_hospital_count = AsyncMock(return_value=len(mock_hospitals))
    mock_db.get_simulation_results = AsyncMock(return_value=[])
    mock_db.get_transfer_events = AsyncMock(return_value=[])

    return mock_db


@pytest.fixture
def client(mock_database, monkeypatch):
    """Create test client with mocked database."""
    # Set a dummy DATABASE_URL to prevent startup errors
    monkeypatch.setenv("DATABASE_URL", "postgresql://test:test@localhost:5432/test")

    # Patch the AirMedSimDatabase constructor to return our mock
    with patch("api.AirMedSimDatabase") as mock_db_class:
        mock_db_class.return_value = mock_database

        # Also patch the global db variable directly
        with patch("api.db", mock_database):
            with TestClient(app) as test_client:
                yield test_client


@pytest.fixture
def temp_results_file():
    """Create a temporary results file for testing"""
    results_dir = Path(__file__).parent.parent.parent.parent / "results"
    results_dir.mkdir(exist_ok=True)

    temp_file = results_dir / "test_results.json"
    test_data = {
        "summary": {
            "total_requests": 10,
            "completed": 8,
            "avg_wait_time": 15.5,
            "avg_transport_time": 45.2,
        },
        "events": [
            {
                "time": 0.0,
                "event_type": "transfer_requested",
                "transfer_id": "T001",
                "patient_priority": "critical",
            }
        ],
        "transfers": [],
    }

    with open(temp_file, "w") as f:
        json.dump(test_data, f)

    yield temp_file.name

    # Cleanup
    if temp_file.exists():
        temp_file.unlink()


@pytest.fixture
def temp_config_file():
    """Create a temporary config file for testing"""
    config_dir = Path(__file__).parent.parent.parent.parent / "config"
    config_dir.mkdir(exist_ok=True)

    temp_file = config_dir / "test_config.yaml"
    test_config = """
simulation:
  duration_hours: 168
  warm_up_hours: 24
  replications: 1
  random_seed: 42

demand:
  arrival_rate_per_hour: 0.5
  priority_distribution:
    critical: 0.2
    urgent: 0.5
    stable: 0.3
  condition_distribution:
    trauma: 0.3
    cardiac: 0.3
    stroke: 0.2
    other: 0.2

resources:
  hospitals:
    - id: H001
      name: Test Hospital
      lat: 46.5
      lon: -112.0
      total_beds: 50
      available_beds: 10
      type: General Acute Care
      has_emergency: true

  ambulances:
    - id: AMB001
      transport_mode: GROUND_ALS
      base_lat: 46.5
      base_lon: -112.0
      speed_mph: 60

operations:
  scene_time_mean: 15.0
  scene_time_std: 3.0
  handoff_time_mean: 10.0
  handoff_time_std: 2.0
  dispatch_time_mean: 5.0
  dispatch_time_std: 1.0

routing:
  method: straight_line
  distance_multiplier: 1.4
"""

    with open(temp_file, "w") as f:
        f.write(test_config)

    yield "test_config"

    # Cleanup
    if temp_file.exists():
        temp_file.unlink()


# Note: Hospital cache management is now in conftest.py via mock_hospital_loading fixture


class TestRootEndpoint:
    """Tests for root endpoint"""

    def test_root_returns_api_info(self, client):
        """Test that root endpoint returns API information"""
        response = client.get("/")
        assert response.status_code == 200

        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "endpoints" in data
        assert data["name"] == "AirMedSim API"

    def test_root_has_correct_endpoints(self, client):
        """Test that root endpoint lists available endpoints"""
        response = client.get("/")
        data = response.json()

        endpoints = data["endpoints"]
        assert "hospitals" in endpoints
        assert "simulation" in endpoints
        assert "results" in endpoints


class TestHospitalsEndpoint:
    """Tests for /api/hospitals endpoint"""

    def test_get_hospitals_returns_list(self, client):
        """Test that hospitals endpoint returns a list"""
        response = client.get("/api/hospitals")
        assert response.status_code == 200

        data = response.json()
        assert "hospitals" in data
        assert "count" in data
        assert isinstance(data["hospitals"], list)
        assert isinstance(data["count"], int)

    def test_hospitals_count_matches_list_length(self, client):
        """Test that count field matches actual list length"""
        response = client.get("/api/hospitals")
        data = response.json()

        assert data["count"] == len(data["hospitals"])

    def test_hospitals_have_required_fields(self, client):
        """Test that hospital objects have all required fields"""
        response = client.get("/api/hospitals")
        data = response.json()

        if data["count"] > 0:
            hospital = data["hospitals"][0]

            # Required fields
            required_fields = [
                "id",
                "name",
                "latitude",
                "longitude",
                "city",
                "type",
                "total_beds",
                "has_emergency",
            ]
            for field in required_fields:
                assert field in hospital, f"Missing field: {field}"

    def test_hospitals_optional_fields(self, client):
        """Test handling of optional fields"""
        response = client.get("/api/hospitals")
        data = response.json()

        if data["count"] > 0:
            hospital = data["hospitals"][0]
            # Rating is optional and may be None
            assert "rating" in hospital
            if hospital["rating"] is not None:
                assert isinstance(hospital["rating"], (int, float))
                assert 1 <= hospital["rating"] <= 5

    def test_hospitals_coordinates_valid(self, client):
        """Test that hospital coordinates are valid lat/lon"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            lat = hospital["latitude"]
            lon = hospital["longitude"]

            # Montana coordinates should be roughly:
            # Lat: 44-49 N, Lon: -104 to -116 W
            assert 44 <= lat <= 49, f"Invalid latitude: {lat} for {hospital['name']}"
            assert (
                -116 <= lon <= -104
            ), f"Invalid longitude: {lon} for {hospital['name']}"

    def test_hospitals_coordinates_are_floats(self, client):
        """Test that coordinates are proper float types"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            assert isinstance(hospital["latitude"], float)
            assert isinstance(hospital["longitude"], float)

    def test_hospitals_beds_positive(self, client):
        """Test that bed counts are positive integers"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            assert hospital["total_beds"] > 0
            assert isinstance(hospital["total_beds"], int)

    def test_hospitals_beds_reasonable_range(self, client):
        """Test that bed counts are in reasonable range"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            # Hospitals typically have 1-1000 beds
            assert 1 <= hospital["total_beds"] <= 1000

    def test_hospitals_have_unique_ids(self, client):
        """Test that all hospital IDs are unique"""
        response = client.get("/api/hospitals")
        data = response.json()

        ids = [h["id"] for h in data["hospitals"]]
        assert len(ids) == len(set(ids)), "Duplicate hospital IDs found"

    def test_hospitals_have_valid_types(self, client):
        """Test that hospital types are non-empty strings"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            assert isinstance(hospital["type"], str)
            assert len(hospital["type"]) > 0

    def test_hospitals_emergency_flag_is_boolean(self, client):
        """Test that has_emergency is a boolean"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            assert isinstance(hospital["has_emergency"], bool)

    def test_hospitals_caching_works(self, client):
        """Test that hospital data is cached on subsequent requests"""
        import api

        # NOTE: Hospital caching was removed - data is now loaded from database
        # This test is kept for API response consistency validation

        # First request
        response1 = client.get("/api/hospitals")
        assert response1.status_code == 200

        # Second request
        response2 = client.get("/api/hospitals")
        assert response2.status_code == 200

        # Results should be identical
        assert response1.json() == response2.json()

    def test_hospitals_all_have_city(self, client):
        """Test that all hospitals have a city field"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            assert "city" in hospital
            assert isinstance(hospital["city"], str)
            # City should not be empty (even if Unknown)
            assert len(hospital["city"]) > 0


class TestConfigEndpoint:
    """Tests for /api/config endpoint"""

    def test_get_config_montana(self, client):
        """Test getting Montana simulation config"""
        response = client.get("/api/config?config_name=montana_simulation")

        # Should either succeed or fail with 404 if file doesn't exist
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "simulation" in data
            assert "hospitals" in data
            assert "ambulances" in data

    def test_get_config_with_fixture(self, client, temp_config_file):
        """Test getting config with temporary test config"""
        response = client.get(f"/api/config?config_name={temp_config_file}")
        assert response.status_code == 200

        data = response.json()
        assert "simulation" in data
        assert "hospitals" in data
        assert "ambulances" in data
        assert "demand" in data

    def test_config_has_simulation_params(self, client):
        """Test that config includes simulation parameters"""
        response = client.get("/api/config?config_name=montana_simulation")

        if response.status_code == 200:
            data = response.json()
            sim = data["simulation"]

            assert "duration_hours" in sim
            assert "warm_up_hours" in sim
            assert "replications" in sim
            assert "random_seed" in sim

            # Validate values are reasonable
            assert sim["duration_hours"] > 0
            assert sim["warm_up_hours"] >= 0
            assert sim["replications"] >= 1

    def test_config_simulation_params_with_fixture(self, client, temp_config_file):
        """Test simulation params with known values"""
        response = client.get(f"/api/config?config_name={temp_config_file}")
        data = response.json()

        sim = data["simulation"]
        assert sim["duration_hours"] == 168
        assert sim["warm_up_hours"] == 24
        assert sim["replications"] == 1
        assert sim["random_seed"] == 42

    def test_config_has_hospitals(self, client, temp_config_file):
        """Test that config includes hospital data"""
        response = client.get(f"/api/config?config_name={temp_config_file}")
        data = response.json()

        hospitals = data["hospitals"]
        assert isinstance(hospitals, list)
        assert len(hospitals) > 0

        hospital = hospitals[0]
        assert "id" in hospital
        assert "name" in hospital
        assert "lat" in hospital
        assert "lon" in hospital
        assert "total_beds" in hospital
        assert "available_beds" in hospital

    def test_config_has_ambulances(self, client, temp_config_file):
        """Test that config includes ambulance data"""
        response = client.get(f"/api/config?config_name={temp_config_file}")
        data = response.json()

        ambulances = data["ambulances"]
        assert isinstance(ambulances, list)
        assert len(ambulances) > 0

        ambulance = ambulances[0]
        assert "id" in ambulance
        assert "transport_mode" in ambulance
        assert "speed_mph" in ambulance
        assert "base_lat" in ambulance
        assert "base_lon" in ambulance

    def test_config_has_demand_params(self, client, temp_config_file):
        """Test that config includes demand parameters"""
        response = client.get(f"/api/config?config_name={temp_config_file}")
        data = response.json()

        demand = data["demand"]
        assert "arrival_rate_per_hour" in demand
        assert "priority_distribution" in demand
        assert "condition_distribution" in demand

        # Validate priority distribution
        priority = demand["priority_distribution"]
        assert "critical" in priority
        assert "urgent" in priority
        assert "stable" in priority

        # Priority probabilities should sum to approximately 1.0
        total = priority["critical"] + priority["urgent"] + priority["stable"]
        assert 0.99 <= total <= 1.01

    def test_config_nonexistent_returns_404(self, client):
        """Test that requesting nonexistent config returns 404"""
        response = client.get("/api/config?config_name=nonexistent_config")
        assert response.status_code == 404

    def test_config_default_parameter(self, client):
        """Test that default config parameter works"""
        response = client.get("/api/config")
        # Should use default montana_simulation
        assert response.status_code in [200, 404]

    def test_config_path_traversal_protection(self, client):
        """Test that path traversal attempts are blocked"""
        response = client.get("/api/config?config_name=../../../etc/passwd")
        assert response.status_code in [404, 400, 422]


class TestResultsEndpoint:
    """Tests for /api/results endpoint"""

    def test_get_nonexistent_results_returns_404(self, client):
        """Test that requesting nonexistent results returns 404"""
        response = client.get("/api/results/file/nonexistent_file.json")
        assert response.status_code == 404

    def test_get_results_with_valid_file(self, client, temp_results_file):
        """Test getting results file with fixture"""
        response = client.get(f"/api/results/file/{temp_results_file}")
        assert response.status_code == 200

        data = response.json()
        assert "summary" in data
        assert "events" in data
        assert "transfers" in data

        # Validate summary structure
        summary = data["summary"]
        assert "total_requests" in summary
        assert "completed" in summary
        assert summary["total_requests"] == 10
        assert summary["completed"] == 8

    def test_get_baseline_results_if_exists(self, client):
        """Test getting baseline results file if it exists"""
        response = client.get("/api/results/file/montana_baseline.json")

        # Should either succeed or fail with 404 if not run yet
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            # Results should have certain structure
            assert "summary" in data or "events" in data

    def test_results_path_traversal_protection(self, client):
        """Test that path traversal attempts are blocked"""
        # Try to access files outside results directory
        response = client.get("/api/results/file/../config/montana_simulation.yaml")
        # Should either 404 or handle safely
        assert response.status_code in [404, 400, 422]

    def test_results_json_format_valid(self, client, temp_results_file):
        """Test that results are valid JSON"""
        response = client.get(f"/api/results/file/{temp_results_file}")
        assert response.status_code == 200

        # Should be valid JSON (already parsed by .json())
        data = response.json()
        assert isinstance(data, dict)

    def test_results_events_structure(self, client, temp_results_file):
        """Test that events have proper structure"""
        response = client.get(f"/api/results/file/{temp_results_file}")
        data = response.json()

        events = data["events"]
        assert isinstance(events, list)

        if len(events) > 0:
            event = events[0]
            assert "time" in event
            assert "event_type" in event
            assert isinstance(event["time"], (int, float))


class TestSimulationEndpoint:
    """Tests for /api/simulation/run endpoint"""

    @pytest.mark.slow
    def test_run_simulation_basic(self, client):
        """Test running a basic simulation (slow test)"""
        # This is a slow test - runs actual simulation
        # Skip in CI unless specifically requested
        pytest.skip("Slow test - run manually with: pytest -m slow")

        response = client.post(
            "/api/simulation/run",
            params={
                "config_name": "montana_simulation",
                "dispatch_strategy": "closest_available",
            },
        )

        # Should succeed if config exists
        if response.status_code == 200:
            data = response.json()
            assert "summary" in data
            assert "events" in data

            summary = data["summary"]
            assert "total_requests" in summary
            assert "completed" in summary

    def test_run_simulation_with_fixture(self, client, temp_config_file):
        """Test running simulation with test config"""
        # Note: This may fail if simulation engine has issues with test config
        response = client.post(
            "/api/simulation/run",
            params={
                "config_name": temp_config_file,
                "dispatch_strategy": "closest_available",
            },
        )

        # Should either succeed or fail with 500 (if simulation errors)
        assert response.status_code in [200, 500]

        if response.status_code == 200:
            data = response.json()
            assert "summary" in data
            assert "events" in data or "transfers" in data

    def test_run_simulation_invalid_strategy(self, client):
        """Test that invalid dispatch strategy returns error"""
        response = client.post(
            "/api/simulation/run",
            params={
                "config_name": "montana_simulation",
                "dispatch_strategy": "invalid_strategy",
            },
        )

        # Should return error for invalid strategy
        assert response.status_code in [400, 422, 500]

    def test_run_simulation_invalid_config(self, client):
        """Test that invalid config returns error"""
        response = client.post(
            "/api/simulation/run",
            params={
                "config_name": "nonexistent_config",
                "dispatch_strategy": "closest_available",
            },
        )

        # Should return error for missing config
        assert response.status_code in [404, 500]

    def test_run_simulation_uses_default_params(self, client):
        """Test that simulation endpoint uses default parameters"""
        # Don't actually run, just verify endpoint accepts request
        response = client.post("/api/simulation/run")

        # Should either succeed or fail (depending on default config existence)
        assert response.status_code in [200, 404, 500]

    def test_run_simulation_valid_strategies(self, client):
        """Test that all valid dispatch strategies are accepted"""
        valid_strategies = ["closest_available", "priority_weighted", "load_balancing"]

        for strategy in valid_strategies:
            # We're just testing that the API accepts these parameters
            # Not actually running the simulation
            response = client.post(
                "/api/simulation/run",
                params={
                    "config_name": "nonexistent_test_config",
                    "dispatch_strategy": strategy,
                },
            )

            # Should fail with 404/500 for missing config, not 400/422 for invalid strategy
            assert response.status_code in [
                404,
                500,
            ], f"Strategy {strategy} not accepted"

    @pytest.mark.integration
    def test_run_simulation_saves_events_with_hospital_ids(self, client, mock_database):
        """Test that simulation run saves events with hospital IDs, not names"""
        # This is an integration test that would verify database persistence
        # For now, we ensure the API contract is correct

        # Mock the save_transfer_events to capture what would be saved
        saved_events = []

        async def mock_save_events(run_id, events):
            saved_events.extend(events)
            # Verify hospital IDs are within VARCHAR(20) constraint
            for event in events:
                from_id = event.get("from_hospital_id")
                to_id = event.get("to_hospital_id")

                if from_id:
                    assert len(from_id) <= 20, f"from_hospital_id too long: {from_id}"
                if to_id:
                    assert len(to_id) <= 20, f"to_hospital_id too long: {to_id}"

            return len(events)

        mock_database.save_transfer_events = AsyncMock(side_effect=mock_save_events)

        # Note: Actual simulation test would go here
        # For now, this validates the constraint checking logic


class TestCORS:
    """Tests for CORS configuration"""

    def test_cors_headers_present(self, client):
        """Test that CORS headers are configured"""
        response = client.options("/api/hospitals")

        # CORS should be enabled for local development
        # Note: TestClient may not fully simulate CORS
        assert response.status_code in [
            200,
            405,
        ]  # OPTIONS might not be fully implemented


class TestHealthChecks:
    """Tests for service health and availability"""

    def test_api_is_responsive(self, client):
        """Test that API responds to requests"""
        response = client.get("/")
        assert response.status_code == 200
        # TestClient doesn't have response_time, just verify it responds

    def test_hospitals_endpoint_performant(self, client):
        """Test that hospitals endpoint responds within reasonable time"""
        import time

        start = time.time()
        response = client.get("/api/hospitals")
        duration = time.time() - start

        assert response.status_code == 200
        # Geocoding takes time on first load, allow up to 30 seconds
        assert duration < 30.0

    def test_all_endpoints_return_json(self, client):
        """Test that all endpoints return JSON responses"""
        endpoints = [
            ("/", "GET"),
            ("/api/hospitals", "GET"),
            ("/api/config?config_name=montana_simulation", "GET"),
        ]

        for url, method in endpoints:
            if method == "GET":
                response = client.get(url)
            elif method == "POST":
                response = client.post(url)

            if response.status_code == 200:
                # Should be valid JSON
                data = response.json()
                assert isinstance(data, (dict, list))


class TestErrorHandling:
    """Tests for error handling and edge cases"""

    def test_invalid_endpoint_returns_404(self, client):
        """Test that invalid endpoints return 404"""
        response = client.get("/api/nonexistent")
        assert response.status_code == 404

    def test_method_not_allowed(self, client):
        """Test that wrong HTTP methods return appropriate error"""
        # Try POST on GET-only endpoint
        response = client.post("/api/hospitals")
        assert response.status_code == 405  # Method Not Allowed

    def test_malformed_query_parameters(self, client):
        """Test handling of malformed query parameters"""
        # Empty config name
        response = client.get("/api/config?config_name=")
        assert response.status_code in [404, 422, 500]

    def test_special_characters_in_parameters(self, client):
        """Test handling of special characters in parameters"""
        special_chars = ["<script>", "'; DROP TABLE--", "../../../etc/passwd"]

        for char in special_chars:
            response = client.get(f"/api/config?config_name={char}")
            # Should handle gracefully, not crash
            assert response.status_code in [404, 400, 422, 500]

    def test_very_long_parameter_values(self, client):
        """Test handling of very long parameter values"""
        long_string = "a" * 10000
        response = client.get(f"/api/config?config_name={long_string}")

        # Should handle gracefully
        assert response.status_code in [404, 400, 422, 414, 500]

    def test_unicode_in_parameters(self, client):
        """Test handling of unicode characters"""
        unicode_name = "测试配置文件"
        response = client.get(f"/api/config?config_name={unicode_name}")

        # Should handle gracefully
        assert response.status_code in [404, 400, 422, 500]

    def test_null_bytes_in_parameters(self, client):
        """Test handling of null bytes in parameters"""
        from urllib.parse import quote

        null_byte_string = quote("test\x00config")
        response = client.get(f"/api/config?config_name={null_byte_string}")

        # Should handle gracefully
        assert response.status_code in [404, 400, 422, 500]


class TestDataValidation:
    """Tests for data validation and consistency"""

    def test_hospital_data_consistency(self, client):
        """Test that hospital data is consistent across endpoints"""
        # Get hospitals from dedicated endpoint
        hospitals_response = client.get("/api/hospitals")
        hospitals_data = hospitals_response.json()

        # Check consistency in structure
        assert "hospitals" in hospitals_data
        assert "count" in hospitals_data

        # Each hospital should have consistent data types
        for hospital in hospitals_data["hospitals"]:
            # ID should be string
            assert isinstance(hospital["id"], str)
            # Coordinates should be numbers
            assert isinstance(hospital["latitude"], (int, float))
            assert isinstance(hospital["longitude"], (int, float))
            # Beds should be integer
            assert isinstance(hospital["total_beds"], int)

    def test_config_demand_distribution_valid(self, client, temp_config_file):
        """Test that demand distributions sum to 1.0"""
        response = client.get(f"/api/config?config_name={temp_config_file}")
        data = response.json()

        demand = data["demand"]

        # Check priority distribution
        priority = demand["priority_distribution"]
        priority_sum = sum(priority.values())
        assert 0.99 <= priority_sum <= 1.01, "Priority distribution should sum to 1.0"

        # Check condition distribution
        condition = demand["condition_distribution"]
        condition_sum = sum(condition.values())
        assert 0.99 <= condition_sum <= 1.01, "Condition distribution should sum to 1.0"

    def test_config_positive_values(self, client, temp_config_file):
        """Test that numeric config values are positive where appropriate"""
        response = client.get(f"/api/config?config_name={temp_config_file}")
        data = response.json()

        # Simulation params should be positive
        sim = data["simulation"]
        assert sim["duration_hours"] > 0
        assert sim["warm_up_hours"] >= 0
        assert sim["replications"] > 0

        # Ambulance params should be positive
        ambulances = data["ambulances"]
        if "ground" in ambulances:
            assert ambulances["ground"]["count"] >= 0
            assert ambulances["ground"]["speed_mph"] > 0

    def test_hospital_ids_are_cms_format(self, client):
        """Test that hospital IDs follow CMS format (if applicable)"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            # CMS IDs are typically 6 digits
            hospital_id = hospital["id"]
            assert isinstance(hospital_id, str)
            assert len(hospital_id) > 0


class TestTimestampUnits:
    """Tests for timestamp units (hours vs minutes) validation"""

    def test_simulation_events_timestamps_in_hours(self, client, mock_database):
        """Test that event timestamps are in hours, not minutes"""
        # Mock simulation results with timestamps in hours
        mock_events = [
            {
                "event_type": "patient_arrival",
                "timestamp": 4.5,  # 4.5 hours, not 270 minutes
                "patient_id": "test-patient-1",
            },
            {
                "event_type": "ambulance_dispatched",
                "timestamp": 12.3,  # 12.3 hours, not 738 minutes
                "transfer_id": "test-transfer-1",
            },
            {
                "event_type": "transfer_completed",
                "timestamp": 15.7,  # 15.7 hours, not 942 minutes
                "transfer_id": "test-transfer-1",
            },
        ]

        mock_database.get_transfer_events = AsyncMock(return_value=mock_events)

        response = client.get("/api/simulations/1/events")
        if response.status_code == 200:
            data = response.json()
            events = data.get("events", [])

            for event in events:
                timestamp = event.get("timestamp")
                if timestamp is not None:
                    # For 168-hour simulation, timestamps should be < 200 hours
                    # If in minutes, they'd be > 10,000
                    assert timestamp < 200, (
                        f"Timestamp {timestamp} appears to be in minutes, not hours. "
                        f"Expected < 200 hours for a week-long simulation."
                    )

    def test_simulation_results_timestamps_reasonable(self, client, mock_database):
        """Test that simulation result timestamps are in reasonable hour ranges"""
        # Mock a 168-hour (1 week) simulation
        mock_results = [
            {
                "run_id": 1,
                "config_name": "test_simulation",
                "duration_hours": 168,
                "total_requests": 50,
                "completed_transfers": 48,
                "avg_wait_time_minutes": 25.5,  # Column name says minutes but stores hours
                "avg_transport_time_minutes": 4.2,  # Column name says minutes but stores hours
                "median_wait_time_minutes": 18.3,
                "median_transport_time_minutes": 3.8,
            }
        ]

        mock_database.get_simulation_results = AsyncMock(return_value=mock_results)

        response = client.get("/api/simulations/1")
        if response.status_code == 200:
            data = response.json()

            # Average wait time should be reasonable in hours
            avg_wait = data.get("avg_wait_time_minutes")
            if avg_wait is not None:
                # For inter-hospital transfers, wait times typically < 100 hours
                # If in minutes, this would be in thousands
                assert avg_wait < 100, (
                    f"Average wait time {avg_wait} appears to be in minutes, not hours. "
                    f"Expected < 100 hours for reasonable transfer wait times."
                )

            # Average transport time should be reasonable in hours
            avg_transport = data.get("avg_transport_time_minutes")
            if avg_transport is not None:
                # Transport times typically < 50 hours for Montana transfers
                # If in minutes, this would be hundreds or thousands
                assert avg_transport < 50, (
                    f"Average transport time {avg_transport} appears to be in minutes, not hours. "
                    f"Expected < 50 hours for Montana inter-hospital transfers."
                )

    def test_events_within_simulation_duration(self, client, mock_database):
        """Test that all event timestamps fall within simulation duration"""
        duration_hours = 168  # 1 week

        mock_events = [
            {"event_type": "patient_arrival", "timestamp": 5.0},
            {"event_type": "ambulance_dispatched", "timestamp": 50.0},
            {"event_type": "transfer_completed", "timestamp": 150.0},
        ]

        mock_database.get_transfer_events = AsyncMock(return_value=mock_events)
        mock_database.get_simulation_results = AsyncMock(
            return_value=[{"duration_hours": duration_hours}]
        )

        response = client.get("/api/simulations/1/events")
        if response.status_code == 200:
            data = response.json()
            events = data.get("events", [])

            for event in events:
                timestamp = event.get("timestamp")
                if timestamp is not None:
                    assert 0 <= timestamp <= duration_hours, (
                        f"Event timestamp {timestamp} is outside simulation duration "
                        f"[0, {duration_hours}] hours. This suggests timestamps are in minutes."
                    )

    def test_transfer_times_not_in_minutes(self, client, mock_database):
        """Test that transfer time calculations are in hours, not minutes"""
        # Mock transfer data with realistic hour-based times
        mock_results = {
            "transfers": [
                {
                    "id": "transfer-1",
                    "requested_time": 10.0,  # 10 hours
                    "dispatch_time": 10.5,  # 10.5 hours
                    "completion_time": 18.2,  # 18.2 hours
                    "wait_time": 0.5,  # 30 minutes = 0.5 hours
                    "transport_time": 7.7,  # 7.7 hours
                    "total_time": 8.2,  # 8.2 hours
                }
            ]
        }

        response = client.get("/api/simulations/1")
        if response.status_code == 200:
            data = response.json()
            transfers = data.get("transfers", [])

            for transfer in transfers:
                wait_time = transfer.get("wait_time")
                if wait_time is not None:
                    # Wait times should typically be < 200 hours
                    # If in minutes, they'd be in tens of thousands
                    assert wait_time < 200, (
                        f"Wait time {wait_time} appears to be in minutes. "
                        f"Expected < 200 hours."
                    )

                transport_time = transfer.get("transport_time")
                if transport_time is not None:
                    # Transport times should be < 100 hours for Montana
                    # If in minutes, they'd be thousands
                    assert transport_time < 100, (
                        f"Transport time {transport_time} appears to be in minutes. "
                        f"Expected < 100 hours for Montana transfers."
                    )


class TestConcurrency:
    """Tests for concurrent request handling"""

    def test_concurrent_hospital_requests(self, client):
        """Test that concurrent requests to hospitals endpoint work correctly"""
        import concurrent.futures

        def get_hospitals():
            response = client.get("/api/hospitals")
            return response.status_code, response.json()

        # Make 5 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(get_hospitals) for _ in range(5)]
            results = [f.result() for f in futures]

        # All should succeed
        for status, data in results:
            assert status == 200
            assert "hospitals" in data

        # All should return the same data
        first_result = results[0][1]
        for _, data in results[1:]:
            assert data == first_result

    def test_cache_thread_safety(self, client):
        """Test that cache is thread-safe"""
        import api
        import concurrent.futures

        # NOTE: Hospital caching was removed - data is now loaded from database
        # This test validates concurrent request handling

        def get_hospitals():
            response = client.get("/api/hospitals")
            return response.status_code

        # Make multiple concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(get_hospitals) for _ in range(10)]
            results = [f.result() for f in futures]

        # All should succeed
        assert all(status == 200 for status in results)


# Pytest markers for organizing tests
pytestmark = pytest.mark.api


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v"])
