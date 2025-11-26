"""
Tests for route_geometry preservation in simulation events.

Verifies that route_geometry (OSRM road-following coordinates) is preserved
throughout the event lifecycle: from simulation engine -> persistence -> API response.
"""

import pytest


class TestFormatEventsForDB:
    """Tests for format_events_for_db preserving route_geometry."""

    def test_preserves_route_geometry(self):
        """Test that format_events_for_db preserves route_geometry field."""
        from airmedsim.data.persistence import format_events_for_db

        route_geometry = {
            "type": "LineString",
            "coordinates": [
                [-108.51347, 45.78977],
                [-108.42877, 45.80702],
                [-108.35687, 45.8606],
                [-108.24711, 45.90989],
            ],
        }

        events = [
            {
                "event_type": "ambulance_dispatched",
                "timestamp": 60.0,  # minutes
                "transfer_id": "test-123",
                "ambulance_id": "AMB-01",
                "origin": "H1",
                "destination": "H2",
                "origin_lat": 45.78977,
                "origin_lng": -108.51347,
                "destination_lat": 45.90989,
                "destination_lng": -108.24711,
                "route_geometry": route_geometry,
            }
        ]

        formatted = format_events_for_db(events)

        assert len(formatted) == 1
        event = formatted[0]

        # Verify route_geometry is preserved
        assert "route_geometry" in event, "route_geometry should be preserved"
        assert event["route_geometry"]["type"] == "LineString"
        assert len(event["route_geometry"]["coordinates"]) == 4

        # Verify coordinates are preserved
        assert "origin_lat" in event
        assert event["origin_lat"] == 45.78977
        assert "destination_lng" in event
        assert event["destination_lng"] == -108.24711

        # Verify timestamp is converted from minutes to hours
        assert event["timestamp"] == 1.0  # 60 min / 60 = 1 hour

    def test_preserves_route_geometry_for_departed_scene(self):
        """Test that departed_scene events preserve route_geometry."""
        from airmedsim.data.persistence import format_events_for_db

        route_geometry = {
            "type": "LineString",
            "coordinates": [
                [-110.5262714, 45.6753133],
                [-110.60008, 45.64752],
                [-111.020895, 45.6696572],
            ],
        }

        events = [
            {
                "event_type": "ambulance_departed_scene",
                "timestamp": 120.0,
                "transfer_id": "test-456",
                "ambulance_id": "AMB-02",
                "origin_lat": 45.6753133,
                "origin_lng": -110.5262714,
                "destination_lat": 45.6696572,
                "destination_lng": -111.020895,
                "route_geometry": route_geometry,
                "estimated_travel_time": 35.98,
            }
        ]

        formatted = format_events_for_db(events)
        event = formatted[0]

        assert "route_geometry" in event
        assert len(event["route_geometry"]["coordinates"]) == 3
        assert "estimated_travel_time" in event
        assert event["estimated_travel_time"] == 35.98

    def test_preserves_route_geometry_for_ambulance_returning(self):
        """Test that ambulance_returning events preserve route_geometry."""
        from airmedsim.data.persistence import format_events_for_db

        route_geometry = {
            "type": "LineString",
            "coordinates": [
                [-111.020895, 45.6696572],
                [-110.80863, 45.66742],
                [-110.5262714, 45.6753133],
            ],
        }

        events = [
            {
                "event_type": "ambulance_returning",
                "timestamp": 180.0,
                "transfer_id": "test-789",
                "ambulance_id": "AMB-02",
                "origin_lat": 45.6696572,
                "origin_lng": -111.020895,
                "destination_lat": 45.6753133,
                "destination_lng": -110.5262714,
                "route_geometry": route_geometry,
                "estimated_travel_time": 35.98,
            }
        ]

        formatted = format_events_for_db(events)
        event = formatted[0]

        assert "route_geometry" in event
        assert event["route_geometry"]["type"] == "LineString"
        assert len(event["route_geometry"]["coordinates"]) == 3

    def test_handles_missing_route_geometry_gracefully(self):
        """Test that events without route_geometry are handled correctly."""
        from airmedsim.data.persistence import format_events_for_db

        events = [
            {
                "event_type": "patient_arrival",
                "timestamp": 30.0,
                "patient_id": "patient-123",
                "origin": "H1",
                "priority": "URGENT",
            }
        ]

        formatted = format_events_for_db(events)
        event = formatted[0]

        # Should not have route_geometry since original didn't
        assert event.get("route_geometry") is None
        assert event["event_type"] == "patient_arrival"
        assert event["timestamp"] == 0.5  # 30 min / 60 = 0.5 hour

    def test_preserves_all_coordinate_fields(self):
        """Test that all coordinate-related fields are preserved."""
        from airmedsim.data.persistence import format_events_for_db

        events = [
            {
                "event_type": "ambulance_dispatched",
                "timestamp": 60.0,
                "transfer_id": "test-coord",
                "ambulance_id": "AMB-01",
                "origin_lat": 45.789606,
                "origin_lng": -108.5136577,
                "destination_lat": 46.8751479,
                "destination_lng": -114.0002654,
                "route_geometry": {
                    "type": "LineString",
                    "coordinates": [[0, 0], [1, 1]],
                },
                "wait_time": 0.0,
                "weather_temp_f": 27.0,
                "weather_travel_multiplier": 1.0,
            }
        ]

        formatted = format_events_for_db(events)
        event = formatted[0]

        # All these fields should be preserved
        assert event["origin_lat"] == 45.789606
        assert event["origin_lng"] == -108.5136577
        assert event["destination_lat"] == 46.8751479
        assert event["destination_lng"] == -114.0002654
        assert event["wait_time"] == 0.0
        assert event["weather_temp_f"] == 27.0
        assert event["weather_travel_multiplier"] == 1.0


class TestRouteGeometryCoordinateCount:
    """Tests verifying OSRM routes have multiple coordinates for road-following."""

    def test_osrm_route_has_multiple_coordinates(self):
        """Test that OSRM routes have multiple coordinates for road following."""
        from unittest.mock import Mock, patch
        from airmedsim.utils.routing import RoutingService
        from airmedsim.core.entities import Location

        # Create a realistic mock OSRM response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.raise_for_status = Mock()
        # Encoded polyline for a real route
        mock_response.json.return_value = {
            "code": "Ok",
            "routes": [
                {
                    "distance": 50000,  # 50 km
                    "duration": 2400,  # 40 minutes
                    # Real polyline encoding for multiple waypoints
                    "geometry": "_p~iF~ps|U_ulLnnqC_mqNvxq`@",
                }
            ],
        }

        with patch("airmedsim.utils.routing.requests.get") as mock_get:
            # First call is health check, second is route
            health_response = Mock()
            health_response.status_code = 200
            health_response.raise_for_status = Mock()
            health_response.json.return_value = {"code": "Ok"}

            mock_get.side_effect = [health_response, mock_response]

            router = RoutingService(osrm_host="http://localhost:5000", use_osrm=True)
            helena = Location(46.5891, -112.0391, "Helena")
            missoula = Location(46.8721, -113.9940, "Missoula")

            route = router.get_route_osrm(helena, missoula)

            assert route is not None
            assert route.geometry is not None
            assert route.geometry["type"] == "LineString"
            # A real route should have multiple coordinates for road following
            assert len(route.geometry["coordinates"]) > 1


class TestOSRMFailureBehavior:
    """Tests verifying OSRM failure raises error instead of silent fallback."""

    def test_raises_error_when_osrm_enabled_but_fails(self):
        """Test that RuntimeError is raised when OSRM is enabled but fails."""
        from unittest.mock import Mock, patch
        from airmedsim.utils.routing import RoutingService
        from airmedsim.core.entities import Location

        with patch("airmedsim.utils.routing.requests.get") as mock_get:
            # Health check succeeds but route fails
            health_response = Mock()
            health_response.status_code = 200
            health_response.raise_for_status = Mock()
            health_response.json.return_value = {"code": "Ok"}

            route_response = Mock()
            route_response.status_code = 200
            route_response.raise_for_status = Mock()
            route_response.json.return_value = {"code": "NoRoute", "routes": []}

            mock_get.side_effect = [health_response, route_response]

            router = RoutingService(osrm_host="http://localhost:5000", use_osrm=True)
            helena = Location(46.5891, -112.0391, "Helena")
            missoula = Location(46.8721, -113.9940, "Missoula")

            with pytest.raises(RuntimeError, match="OSRM routing failed"):
                router.get_route(helena, missoula)

    def test_haversine_allowed_when_osrm_disabled(self):
        """Test that haversine is used when OSRM is explicitly disabled."""
        from airmedsim.utils.routing import RoutingService
        from airmedsim.core.entities import Location

        router = RoutingService(use_osrm=False)
        helena = Location(46.5891, -112.0391, "Helena")
        missoula = Location(46.8721, -113.9940, "Missoula")

        # Should work without error when OSRM disabled
        route = router.get_route(helena, missoula)

        assert route is not None
        assert route.distance_km > 0
        assert route.duration_minutes > 0
        # Haversine now provides straight-line geometry for visualization
        assert route.geometry is not None
        assert route.geometry["type"] == "LineString"
        assert len(route.geometry["coordinates"]) == 2  # Start and end points only
