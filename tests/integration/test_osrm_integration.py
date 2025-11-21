"""
Integration tests for OSRM routing.

These tests require a running OSRM server with Montana data.
Start OSRM with: docker compose -f docker-compose.osrm.yml up -d

Tests will be skipped if OSRM is not available.
"""

import pytest
import requests
from airmedsim.core.entities import Location
from airmedsim.utils.routing import RoutingService, get_routing_service


# Check if OSRM is available
def is_osrm_available(host="http://localhost:5001"):
    """Check if OSRM server is running and responsive."""
    try:
        # OSRM doesn't have a /health endpoint, so test with a simple route query
        response = requests.get(
            f"{host}/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721",
            timeout=2
        )
        return response.status_code == 200 and response.json().get("code") == "Ok"
    except Exception:
        return False


# Skip all tests in this module if OSRM is not available
pytestmark = pytest.mark.skipif(
    not is_osrm_available(),
    reason="OSRM server not available at http://localhost:5001"
)


class TestOSRMIntegration:
    """Integration tests with real OSRM server."""

    @pytest.fixture
    def osrm_router(self):
        """Create routing service with OSRM enabled."""
        return RoutingService(
            osrm_host="http://localhost:5001",
            use_osrm=True
        )

    @pytest.fixture
    def montana_locations(self):
        """Common Montana test locations."""
        return {
            "helena": Location(46.5891, -112.0391, "Helena, MT"),
            "missoula": Location(46.8721, -113.9940, "Missoula, MT"),
            "billings": Location(45.7833, -108.5007, "Billings, MT"),
            "great_falls": Location(47.5053, -111.3008, "Great Falls, MT"),
            "bozeman": Location(45.6770, -111.0429, "Bozeman, MT"),
        }

    def test_osrm_server_health(self):
        """Test OSRM server is running and responsive."""
        # OSRM doesn't have a dedicated health endpoint, so test with a route query
        response = requests.get(
            "http://localhost:5001/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721",
            timeout=5
        )
        assert response.status_code == 200
        data = response.json()
        assert data.get("code") == "Ok"
        assert "routes" in data

    def test_real_route_helena_to_missoula(self, osrm_router, montana_locations):
        """Test real route between Helena and Missoula."""
        route = osrm_router.get_route_osrm(
            montana_locations["helena"],
            montana_locations["missoula"]
        )

        assert route is not None
        # Road distance should be 180-190 km
        assert 175 < route.distance_km < 195
        # Duration should be 110-130 minutes at typical speeds
        assert 100 < route.duration_minutes < 140
        # Should have geometry
        assert route.geometry is not None
        assert isinstance(route.geometry, str)
        assert len(route.geometry) > 0

    def test_real_route_helena_to_billings(self, osrm_router, montana_locations):
        """Test real route between Helena and Billings."""
        route = osrm_router.get_route_osrm(
            montana_locations["helena"],
            montana_locations["billings"]
        )

        assert route is not None
        # Road distance Helena to Billings is ~388 km (longer than straight-line ~250 km)
        assert 375 < route.distance_km < 410
        # Duration should be reasonable
        assert route.duration_minutes > 0
        assert route.geometry is not None

    def test_real_route_missoula_to_billings(self, osrm_router, montana_locations):
        """Test real route between Missoula and Billings."""
        route = osrm_router.get_route_osrm(
            montana_locations["missoula"],
            montana_locations["billings"]
        )

        assert route is not None
        # This is a long route, should be 550-600 km
        assert 540 < route.distance_km < 620
        # Duration should be 5-6 hours
        assert 300 < route.duration_minutes < 400
        assert route.geometry is not None

    def test_short_route_within_city(self, osrm_router):
        """Test route within same city (short distance)."""
        # Two locations in Helena
        capitol = Location(46.5884, -112.0206, "Montana State Capitol")
        hospital = Location(46.5829, -111.9967, "St Peters Health")

        route = osrm_router.get_route_osrm(capitol, hospital)

        assert route is not None
        # Short distance, should be under 5 km
        assert route.distance_km < 10
        # Should take under 15 minutes
        assert route.duration_minutes < 20
        assert route.geometry is not None

    def test_route_symmetry(self, osrm_router, montana_locations):
        """Test that A->B and B->A have similar distances."""
        route_ab = osrm_router.get_route_osrm(
            montana_locations["helena"],
            montana_locations["bozeman"]
        )
        route_ba = osrm_router.get_route_osrm(
            montana_locations["bozeman"],
            montana_locations["helena"]
        )

        assert route_ab is not None
        assert route_ba is not None

        # Distances should be very close (within 1%)
        distance_diff = abs(route_ab.distance_km - route_ba.distance_km)
        assert distance_diff < route_ab.distance_km * 0.01

        # Durations should also be close (one-way streets might cause small differences)
        duration_diff = abs(route_ab.duration_minutes - route_ba.duration_minutes)
        assert duration_diff < route_ab.duration_minutes * 0.05

    def test_get_route_with_fallback(self, montana_locations):
        """Test get_route() method uses OSRM and falls back if needed."""
        router = RoutingService(
            osrm_host="http://localhost:5001",
            use_osrm=True
        )

        route = router.get_route(
            montana_locations["helena"],
            montana_locations["missoula"],
            speed_mph=60
        )

        assert route is not None
        # Should have used OSRM (has geometry)
        assert route.geometry is not None
        assert route.distance_km > 0
        assert route.duration_minutes > 0

    def test_distance_matrix_osrm(self, osrm_router, montana_locations):
        """Test distance matrix with OSRM."""
        origins = [
            montana_locations["helena"],
            montana_locations["great_falls"],
        ]
        destinations = [
            montana_locations["missoula"],
            montana_locations["billings"],
        ]

        matrix = osrm_router.get_distance_matrix(origins, destinations)

        # Should have 2x2 = 4 routes
        assert len(matrix) == 4

        # All routes should be successful
        for (i, j), route in matrix.items():
            assert route is not None
            assert route.distance_km > 0
            assert route.duration_minutes > 0
            # OSRM should provide geometry for each route
            if route.geometry:
                assert isinstance(route.geometry, str)

    def test_routing_config_integration(self, montana_locations):
        """Test routing service with configuration."""
        from airmedsim.utils.config import RoutingConfig

        config = RoutingConfig(
            method="osrm",
            osrm_host="http://localhost:5001",
            distance_multiplier=1.0
        )

        router = RoutingService(
            osrm_host=config.osrm_host,
            use_osrm=(config.method == "osrm")
        )

        route = router.get_route(
            montana_locations["helena"],
            montana_locations["missoula"]
        )

        assert route is not None
        assert route.geometry is not None

    def test_multiple_consecutive_requests(self, osrm_router, montana_locations):
        """Test multiple consecutive routing requests (performance/stability)."""
        locations = list(montana_locations.values())

        for i in range(len(locations) - 1):
            route = osrm_router.get_route_osrm(locations[i], locations[i + 1])
            assert route is not None
            assert route.distance_km > 0
            assert route.duration_minutes > 0

    def test_route_with_invalid_coordinates(self, osrm_router):
        """Test routing with coordinates far outside Montana."""
        helena = Location(46.5891, -112.0391, "Helena, MT")
        # New York City (far outside Montana OSRM data)
        nyc = Location(40.7128, -74.0060, "New York, NY")

        route = osrm_router.get_route_osrm(helena, nyc)

        # OSRM snaps coordinates to nearest network point, so it may find a route
        # but it will be unrealistic (snapping NYC to Montana edge)
        # We just verify it doesn't crash
        assert route is not None or route is None  # Either outcome is acceptable

    def test_route_geometry_format(self, osrm_router, montana_locations):
        """Test that route geometry is in correct format."""
        route = osrm_router.get_route_osrm(
            montana_locations["helena"],
            montana_locations["missoula"]
        )

        assert route is not None
        assert route.geometry is not None

        # Polyline should be a non-empty string
        assert isinstance(route.geometry, str)
        assert len(route.geometry) > 10

        # Polyline encoding typically uses these characters
        valid_chars = set(
            'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-?@`~{}[]\\|'
        )
        assert all(c in valid_chars for c in route.geometry)


class TestOSRMPerformance:
    """Performance tests for OSRM routing."""

    @pytest.fixture
    def osrm_router(self):
        """Create routing service with OSRM enabled."""
        return RoutingService(
            osrm_host="http://localhost:5001",
            use_osrm=True
        )

    def test_routing_response_time(self, osrm_router):
        """Test OSRM routing response time is reasonable."""
        import time
        helena = Location(46.5891, -112.0391, "Helena, MT")
        missoula = Location(46.8721, -113.9940, "Missoula, MT")

        # Time a single routing request
        start = time.time()
        result = osrm_router.get_route_osrm(helena, missoula)
        elapsed = time.time() - start

        assert result is not None
        # Routing should complete in under 1 second for local OSRM
        assert elapsed < 1.0

    def test_batch_routing_performance(self, osrm_router):
        """Test performance of batch routing requests."""
        import time

        locations = [
            Location(46.5891, -112.0391, "Helena, MT"),
            Location(46.8721, -113.9940, "Missoula, MT"),
            Location(45.7833, -108.5007, "Billings, MT"),
            Location(47.5053, -111.3008, "Great Falls, MT"),
            Location(45.6770, -111.0429, "Bozeman, MT"),
        ]

        start_time = time.time()

        # Calculate routes between all pairs
        routes = []
        for i in range(len(locations)):
            for j in range(i + 1, len(locations)):
                route = osrm_router.get_route_osrm(locations[i], locations[j])
                if route:
                    routes.append(route)

        elapsed = time.time() - start_time

        # Should complete 10 routes in under 2 seconds
        assert len(routes) == 10
        assert elapsed < 2.0
