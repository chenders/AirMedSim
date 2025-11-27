"""
Unit tests for routing service.

Tests both haversine and OSRM routing methods.
"""

import pytest
import requests
from unittest.mock import Mock, patch
from airmedsim.core.entities import Location
from airmedsim.utils.routing import RoutingService, RouteInfo, get_routing_service


class TestHaversineRouting:
    """Tests for haversine distance calculations."""

    def test_haversine_distance_calculation(self):
        """Test basic haversine distance calculation."""
        # Helena, MT to Missoula, MT (approximately 152 km straight line)
        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(use_osrm=False)
        distance = router.haversine_distance(helena, missoula)

        # Should be approximately 152 km
        assert 145 < distance < 160, f"Distance {distance} km not in expected range"

    def test_haversine_same_location(self):
        """Test distance between same location is zero."""
        location = Location(46.5891, -112.0391, "Helena")

        router = RoutingService(use_osrm=False)
        distance = router.haversine_distance(location, location)

        assert distance == 0.0

    def test_haversine_symmetry(self):
        """Test that distance A->B equals distance B->A."""
        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(use_osrm=False)
        distance_ab = router.haversine_distance(helena, missoula)
        distance_ba = router.haversine_distance(missoula, helena)

        assert distance_ab == distance_ba

    def test_calculate_travel_time(self):
        """Test travel time calculation."""
        router = RoutingService(use_osrm=False)

        # 100 km at 50 mph should be about 124 minutes
        time_minutes = router.calculate_travel_time(distance_km=100, speed_mph=50)

        # 100 km = 62.14 miles
        # 62.14 miles / 50 mph = 1.243 hours = 74.6 minutes
        assert 74 < time_minutes < 75

    def test_get_route_haversine_with_multiplier(self):
        """Test route calculation with road distance multiplier."""
        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(use_osrm=False, road_distance_multiplier=1.3)
        route = router.get_route_haversine(helena, missoula, speed_mph=60)

        # Straight line ~152 km * 1.3 = ~198 km
        assert isinstance(route, RouteInfo)
        assert 190 < route.distance_km < 210
        assert route.duration_minutes > 0
        # Haversine now provides straight-line geometry for visualization
        assert route.geometry is not None
        assert route.geometry["type"] == "LineString"
        assert len(route.geometry["coordinates"]) == 2  # Start and end points only


class TestOSRMRouting:
    """Tests for OSRM routing (mocked)."""

    @patch("airmedsim.utils.routing.requests.get")
    def test_osrm_connection_success(self, mock_get):
        """Test successful OSRM connection."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.raise_for_status = Mock()
        mock_response.json.return_value = {"code": "Ok"}
        mock_get.return_value = mock_response

        router = RoutingService(osrm_host="http://localhost:5001", use_osrm=True)

        assert router.use_osrm is True
        mock_get.assert_called_once_with(
            "http://localhost:5001/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721",
            timeout=5,
        )

    @patch("airmedsim.utils.routing.requests.get")
    def test_osrm_connection_failure_fallback(self, mock_get):
        """Test fallback to haversine when OSRM unavailable."""
        # Mock raises RequestException to simulate connection failure
        import requests

        mock_get.side_effect = requests.RequestException("Connection refused")

        # Should not raise, should fall back gracefully
        router = RoutingService(osrm_host="http://localhost:5001", use_osrm=True)

        # Should fall back to haversine
        assert router.use_osrm is False

    @patch("airmedsim.utils.routing.requests.get")
    def test_get_route_osrm_success(self, mock_get):
        """Test successful OSRM route request."""
        # Mock health check (connection test)
        health_response = Mock()
        health_response.status_code = 200
        health_response.raise_for_status = Mock()
        health_response.json.return_value = {"code": "Ok"}

        # Mock route request
        route_response = Mock()
        route_response.status_code = 200
        route_response.raise_for_status = Mock()
        route_response.json.return_value = {
            "code": "Ok",
            "routes": [
                {
                    "distance": 182402.1,  # meters
                    "duration": 7152.4,  # seconds
                    "geometry": "encoded_polyline_here",
                }
            ],
        }

        mock_get.side_effect = [health_response, route_response]

        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(osrm_host="http://localhost:5001", use_osrm=True)
        route = router.get_route_osrm(helena, missoula)

        assert route is not None
        assert isinstance(route, RouteInfo)
        assert route.distance_km == pytest.approx(182.4, rel=0.1)
        assert route.duration_minutes == pytest.approx(119.2, rel=0.1)
        # Geometry will be None since "encoded_polyline_here" is not a valid polyline
        assert route.geometry is None

    @patch("airmedsim.utils.routing.requests.get")
    def test_get_route_osrm_no_routes(self, mock_get):
        """Test OSRM response with no routes found."""
        # Mock health check (connection test)
        health_response = Mock()
        health_response.status_code = 200
        health_response.raise_for_status = Mock()
        health_response.json.return_value = {"code": "Ok"}

        # Mock route request with no routes
        route_response = Mock()
        route_response.status_code = 200
        route_response.raise_for_status = Mock()
        route_response.json.return_value = {"code": "NoRoute", "routes": []}

        mock_get.side_effect = [health_response, route_response]

        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(osrm_host="http://localhost:5001", use_osrm=True)
        route = router.get_route_osrm(helena, missoula)

        assert route is None

    @patch("airmedsim.utils.routing.requests.get")
    def test_get_route_osrm_request_error(self, mock_get):
        """Test OSRM request error handling."""
        import requests

        # Mock health check (connection test)
        health_response = Mock()
        health_response.status_code = 200
        health_response.raise_for_status = Mock()
        health_response.json.return_value = {"code": "Ok"}

        # Mock route request that fails
        mock_get.side_effect = [
            health_response,
            requests.RequestException("Network error"),
        ]

        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(osrm_host="http://localhost:5001", use_osrm=True)
        route = router.get_route_osrm(helena, missoula)

        assert route is None


class TestRoutingFallback:
    """Tests for fallback behavior between OSRM and haversine."""

    @patch("airmedsim.utils.routing.requests.get")
    def test_get_route_uses_osrm_when_available(self, mock_get):
        """Test that get_route prefers OSRM when available."""
        # Mock successful OSRM responses
        health_response = Mock()
        health_response.status_code = 200
        health_response.raise_for_status = Mock()
        health_response.json.return_value = {"code": "Ok"}

        route_response = Mock()
        route_response.status_code = 200
        route_response.raise_for_status = Mock()
        route_response.json.return_value = {
            "code": "Ok",
            "routes": [{"distance": 100000, "duration": 3600, "geometry": "test"}],
        }

        mock_get.side_effect = [health_response, route_response]

        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(osrm_host="http://localhost:5001", use_osrm=True)
        route = router.get_route(helena, missoula)

        # Should use OSRM result (geometry will be None since "test" is not a valid polyline)
        assert route.geometry is None

    @patch("airmedsim.utils.routing.requests.get")
    def test_get_route_raises_error_when_osrm_fails(self, mock_get):
        """Test that get_route raises RuntimeError when OSRM is enabled but fails.

        We no longer fall back to haversine because haversine routes lack geometry,
        which would make visualization invalid.
        """
        # Mock health check success but route request failure
        health_response = Mock()
        health_response.status_code = 200
        health_response.raise_for_status = Mock()
        health_response.json.return_value = {"code": "Ok"}

        mock_get.side_effect = [
            health_response,
            requests.RequestException("Network error"),
        ]

        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        router = RoutingService(osrm_host="http://localhost:5001", use_osrm=True)

        # Should raise RuntimeError, not fall back to haversine
        with pytest.raises(RuntimeError, match="OSRM routing failed"):
            router.get_route(helena, missoula, speed_mph=60)


class TestDistanceMatrix:
    """Tests for distance matrix calculation."""

    def test_distance_matrix_haversine(self):
        """Test distance matrix with haversine."""
        origins = [
            Location(46.5891, -112.0391, "Helena"),
            Location(46.8721, -113.9940, "Missoula"),
        ]
        destinations = [
            Location(45.7833, -108.5007, "Billings"),
            Location(47.5053, -111.3008, "Great Falls"),
        ]

        router = RoutingService(use_osrm=False)
        matrix = router.get_distance_matrix(origins, destinations, speed_mph=60)

        # Should have 2x2 = 4 entries
        assert len(matrix) == 4
        assert (0, 0) in matrix  # Helena -> Billings
        assert (0, 1) in matrix  # Helena -> Great Falls
        assert (1, 0) in matrix  # Missoula -> Billings
        assert (1, 1) in matrix  # Missoula -> Great Falls

        # All distances should be positive
        for route_info in matrix.values():
            assert isinstance(route_info, RouteInfo)
            assert route_info.distance_km > 0
            assert route_info.duration_minutes > 0


class TestRoutingServiceSingleton:
    """Tests for routing service singleton pattern."""

    def test_get_routing_service_singleton(self):
        """Test that get_routing_service returns same instance."""
        service1 = get_routing_service(use_osrm=False)
        service2 = get_routing_service(use_osrm=False)

        assert service1 is service2

    def test_get_routing_service_force_reinit(self):
        """Test force reinitialization of routing service."""
        service1 = get_routing_service(use_osrm=False)
        service2 = get_routing_service(use_osrm=False, force_reinit=True)

        assert service1 is not service2

    @patch("airmedsim.utils.routing.requests.get")
    def test_get_routing_service_with_different_hosts(self, mock_get):
        """Test creating routing service with different OSRM hosts."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.raise_for_status = Mock()
        mock_response.json.return_value = {"code": "Ok"}
        mock_get.return_value = mock_response

        service1 = get_routing_service(
            osrm_host="http://localhost:5000", use_osrm=True, force_reinit=True
        )
        assert service1.osrm_host == "http://localhost:5000"

        service2 = get_routing_service(
            osrm_host="http://localhost:5001", use_osrm=True, force_reinit=True
        )
        assert service2.osrm_host == "http://localhost:5001"


class TestEdgeCases:
    """Tests for edge cases and error conditions."""

    def test_zero_distance_route(self):
        """Test routing between same location."""
        location = Location(46.5891, -112.0391, "Helena")

        router = RoutingService(use_osrm=False)
        route = router.get_route_haversine(location, location, speed_mph=60)

        assert route.distance_km == 0.0
        assert route.duration_minutes == 0.0

    def test_antipodal_points(self):
        """Test routing between antipodal points (opposite sides of Earth)."""
        # Montana and opposite side of Earth
        montana = Location(46.5891, -112.0391, "Montana")
        antipode = Location(-46.5891, 67.9609, "Antipode")

        router = RoutingService(use_osrm=False)
        distance = router.haversine_distance(montana, antipode)

        # Should be approximately half Earth's circumference (20,000 km)
        assert 19000 < distance < 21000

    def test_extreme_speeds(self):
        """Test travel time calculation with extreme speeds."""
        router = RoutingService(use_osrm=False)

        # Very slow speed: 100 km at 1 mph
        # 100 km = 62.14 miles, 62.14 miles / 1 mph = 62.14 hours = 3728 minutes
        time_slow = router.calculate_travel_time(distance_km=100, speed_mph=1)
        assert time_slow > 3700  # Over 60 hours
        assert time_slow < 3800  # Under 63 hours

        # Very fast speed
        time_fast = router.calculate_travel_time(distance_km=100, speed_mph=500)
        assert time_fast < 10  # Under 10 minutes
