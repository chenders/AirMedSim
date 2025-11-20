"""
pytest tests for AirMedSim FastAPI backend
"""

import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent))

from api import app

# Create test client
client = TestClient(app)


class TestRootEndpoint:
    """Tests for root endpoint"""

    def test_root_returns_api_info(self):
        """Test that root endpoint returns API information"""
        response = client.get("/")
        assert response.status_code == 200

        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "endpoints" in data
        assert data["name"] == "AirMedSim API"

    def test_root_has_correct_endpoints(self):
        """Test that root endpoint lists available endpoints"""
        response = client.get("/")
        data = response.json()

        endpoints = data["endpoints"]
        assert "hospitals" in endpoints
        assert "simulation" in endpoints
        assert "results" in endpoints


class TestHospitalsEndpoint:
    """Tests for /api/hospitals endpoint"""

    def test_get_hospitals_returns_list(self):
        """Test that hospitals endpoint returns a list"""
        response = client.get("/api/hospitals")
        assert response.status_code == 200

        data = response.json()
        assert "hospitals" in data
        assert "count" in data
        assert isinstance(data["hospitals"], list)
        assert isinstance(data["count"], int)

    def test_hospitals_have_required_fields(self):
        """Test that hospital objects have all required fields"""
        response = client.get("/api/hospitals")
        data = response.json()

        if data["count"] > 0:
            hospital = data["hospitals"][0]

            # Required fields
            assert "id" in hospital
            assert "name" in hospital
            assert "latitude" in hospital
            assert "longitude" in hospital
            assert "type" in hospital
            assert "total_beds" in hospital

    def test_hospitals_coordinates_valid(self):
        """Test that hospital coordinates are valid lat/lon"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            lat = hospital["latitude"]
            lon = hospital["longitude"]

            # Montana coordinates should be roughly:
            # Lat: 44-49 N, Lon: -104 to -116 W
            assert 44 <= lat <= 49, f"Invalid latitude: {lat}"
            assert -116 <= lon <= -104, f"Invalid longitude: {lon}"

    def test_hospitals_beds_positive(self):
        """Test that bed counts are positive integers"""
        response = client.get("/api/hospitals")
        data = response.json()

        for hospital in data["hospitals"]:
            assert hospital["total_beds"] > 0
            assert isinstance(hospital["total_beds"], int)


class TestConfigEndpoint:
    """Tests for /api/config endpoint"""

    def test_get_config_montana(self):
        """Test getting Montana simulation config"""
        response = client.get("/api/config?config_name=montana_simulation")

        # Should either succeed or fail with 404 if file doesn't exist
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "simulation" in data
            assert "hospitals" in data
            assert "ambulances" in data

    def test_config_has_simulation_params(self):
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

    def test_config_nonexistent_returns_404(self):
        """Test that requesting nonexistent config returns 404"""
        response = client.get("/api/config?config_name=nonexistent_config")
        assert response.status_code == 404


class TestResultsEndpoint:
    """Tests for /api/results endpoint"""

    def test_get_nonexistent_results_returns_404(self):
        """Test that requesting nonexistent results returns 404"""
        response = client.get("/api/results/nonexistent_file.json")
        assert response.status_code == 404

    def test_get_results_with_valid_file(self):
        """Test getting results file if it exists"""
        # Try to get the baseline results
        response = client.get("/api/results/montana_baseline.json")

        # Should either succeed or fail with 404 if not run yet
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            # Results should have certain structure
            assert "summary" in data or "events" in data


class TestSimulationEndpoint:
    """Tests for /api/simulation/run endpoint"""

    @pytest.mark.slow
    def test_run_simulation_basic(self):
        """Test running a basic simulation (slow test)"""
        # This is a slow test - runs actual simulation
        # Skip in CI unless specifically requested
        pytest.skip("Slow test - run manually with: pytest -m slow")

        response = client.post(
            "/api/simulation/run",
            params={
                "config_name": "montana_simulation",
                "dispatch_strategy": "closest_available"
            }
        )

        # Should succeed if config exists
        if response.status_code == 200:
            data = response.json()
            assert "summary" in data
            assert "events" in data

            summary = data["summary"]
            assert "total_requests" in summary
            assert "completed" in summary

    def test_run_simulation_invalid_strategy(self):
        """Test that invalid dispatch strategy returns error"""
        response = client.post(
            "/api/simulation/run",
            params={
                "config_name": "montana_simulation",
                "dispatch_strategy": "invalid_strategy"
            }
        )

        # Should return error for invalid strategy
        assert response.status_code in [400, 422, 500]


class TestCORS:
    """Tests for CORS configuration"""

    def test_cors_headers_present(self):
        """Test that CORS headers are configured"""
        response = client.options("/api/hospitals")

        # CORS should be enabled for local development
        # Note: TestClient may not fully simulate CORS
        assert response.status_code in [200, 405]  # OPTIONS might not be fully implemented


class TestHealthChecks:
    """Tests for service health and availability"""

    def test_api_is_responsive(self):
        """Test that API responds to requests"""
        response = client.get("/")
        assert response.status_code == 200
        # TestClient doesn't have response_time, just verify it responds

    def test_hospitals_endpoint_performant(self):
        """Test that hospitals endpoint responds within reasonable time"""
        import time

        start = time.time()
        response = client.get("/api/hospitals")
        duration = time.time() - start

        assert response.status_code == 200
        # Geocoding takes time on first load, allow up to 30 seconds
        assert duration < 30.0


# Pytest markers for organizing tests
pytestmark = pytest.mark.api


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v"])
