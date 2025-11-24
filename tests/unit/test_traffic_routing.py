"""
Tests for traffic-aware routing with time-of-day multipliers.
"""

import pytest
from airmedsim.core.entities import Location
from airmedsim.utils.routing import RoutingService


class TestTrafficAwareRouting:
    """Test time-of-day multiplier functionality in routing."""

    def test_time_of_day_multiplier_parsing(self):
        """Test that time-of-day multipliers are parsed correctly."""
        multipliers = {
            "0-6": 0.6,  # Night hours - less traffic
            "6-12": 1.2,  # Morning rush
            "12-18": 1.0,  # Midday normal
            "18-24": 0.8,  # Evening
        }

        routing = RoutingService(time_of_day_multipliers=multipliers)

        # Test each time range
        assert routing.get_time_of_day_multiplier(60) == 0.6  # 1 AM (hour 1)
        assert routing.get_time_of_day_multiplier(180) == 0.6  # 3 AM (hour 3)
        assert routing.get_time_of_day_multiplier(420) == 1.2  # 7 AM (hour 7)
        assert routing.get_time_of_day_multiplier(660) == 1.2  # 11 AM (hour 11)
        assert routing.get_time_of_day_multiplier(780) == 1.0  # 1 PM (hour 13)
        assert routing.get_time_of_day_multiplier(960) == 1.0  # 4 PM (hour 16)
        assert routing.get_time_of_day_multiplier(1140) == 0.8  # 7 PM (hour 19)
        assert routing.get_time_of_day_multiplier(1380) == 0.8  # 11 PM (hour 23)

    def test_time_of_day_wrapping(self):
        """Test that time-of-day calculations wrap correctly across 24 hours."""
        multipliers = {
            "0-6": 0.6,
            "6-12": 1.2,
            "12-18": 1.0,
            "18-24": 0.8,
        }

        routing = RoutingService(time_of_day_multipliers=multipliers)

        # Test wrapping: 25 hours = 1 AM next day
        assert routing.get_time_of_day_multiplier(25 * 60) == 0.6

        # Test wrapping: 30 hours = 6 AM next day
        assert routing.get_time_of_day_multiplier(30 * 60) == 1.2

    def test_no_multipliers_returns_one(self):
        """Test that without multipliers, get_time_of_day_multiplier returns 1.0."""
        routing = RoutingService()

        # Any time should return 1.0 when no multipliers configured
        assert routing.get_time_of_day_multiplier(0) == 1.0
        assert routing.get_time_of_day_multiplier(360) == 1.0
        assert routing.get_time_of_day_multiplier(720) == 1.0
        assert routing.get_time_of_day_multiplier(1440) == 1.0

    def test_none_simulation_time_returns_one(self):
        """Test that None simulation time returns 1.0 multiplier."""
        multipliers = {"0-6": 0.6, "6-12": 1.2}
        routing = RoutingService(time_of_day_multipliers=multipliers)

        # None should return 1.0 (no traffic adjustment)
        assert routing.get_time_of_day_multiplier(None) == 1.0

    def test_travel_time_with_traffic_multiplier(self):
        """Test that travel time calculation applies traffic multipliers."""
        multipliers = {
            "0-6": 0.6,  # 60% of normal time (fast)
            "6-12": 1.5,  # 150% of normal time (slow)
        }

        routing = RoutingService(time_of_day_multipliers=multipliers)

        # Base travel time calculation (100 km at 50 mph = ~124 minutes)
        distance_km = 100.0
        speed_mph = 50.0

        # Night time (3 AM) - should be faster
        night_time = routing.calculate_travel_time(
            distance_km, speed_mph, simulation_time_minutes=3 * 60
        )
        base_time = routing.calculate_travel_time(
            distance_km, speed_mph, simulation_time_minutes=None
        )

        # Night travel should be 60% of base time
        assert night_time == pytest.approx(base_time * 0.6, rel=0.01)

        # Morning rush (8 AM) - should be slower
        morning_time = routing.calculate_travel_time(
            distance_km, speed_mph, simulation_time_minutes=8 * 60
        )

        # Morning travel should be 150% of base time
        assert morning_time == pytest.approx(base_time * 1.5, rel=0.01)

    def test_route_haversine_with_traffic(self):
        """Test that haversine routing applies traffic multipliers."""
        helena = Location(46.5891, -112.0391, "Helena, MT")
        butte = Location(46.0038, -112.5348, "Butte, MT")

        multipliers = {"6-12": 1.5}  # Morning rush
        routing = RoutingService(time_of_day_multipliers=multipliers)

        # Get route without traffic (None time)
        route_no_traffic = routing.get_route_haversine(
            helena, butte, speed_mph=50.0, simulation_time_minutes=None
        )

        # Get route during morning rush
        route_with_traffic = routing.get_route_haversine(
            helena, butte, speed_mph=50.0, simulation_time_minutes=8 * 60
        )

        # Distance should be the same
        assert route_no_traffic.distance_km == route_with_traffic.distance_km

        # Duration should be 1.5x longer during rush hour
        assert route_with_traffic.duration_minutes == pytest.approx(
            route_no_traffic.duration_minutes * 1.5, rel=0.01
        )

    def test_get_route_applies_traffic_to_all_methods(self):
        """Test that get_route applies traffic multipliers regardless of routing method."""
        helena = Location(46.5891, -112.0391, "Helena, MT")
        butte = Location(46.0038, -112.5348, "Butte, MT")

        multipliers = {"12-18": 1.3}  # Afternoon traffic
        routing = RoutingService(
            time_of_day_multipliers=multipliers, use_osrm=False  # Use haversine
        )

        # Get route without traffic
        route_no_traffic = routing.get_route(
            helena, butte, speed_mph=50.0, simulation_time_minutes=None
        )

        # Get route during afternoon
        route_with_traffic = routing.get_route(
            helena, butte, speed_mph=50.0, simulation_time_minutes=14 * 60
        )

        # Duration should be 1.3x longer
        assert route_with_traffic.duration_minutes == pytest.approx(
            route_no_traffic.duration_minutes * 1.3, rel=0.01
        )

    def test_invalid_hour_range_format(self):
        """Test that invalid hour range formats are handled gracefully."""
        # Invalid formats should be ignored and default to 1.0
        multipliers = {
            "invalid": 0.5,
            "6-12": 1.2,  # Valid one
            "bad-format-here": 0.8,
        }

        routing = RoutingService(time_of_day_multipliers=multipliers)

        # Should use valid multiplier
        assert routing.get_time_of_day_multiplier(7 * 60) == 1.2

        # Invalid ranges should not crash, just return 1.0 for non-matching times
        assert routing.get_time_of_day_multiplier(20 * 60) == 1.0

    def test_edge_case_hour_boundaries(self):
        """Test hour range boundaries are handled correctly."""
        multipliers = {
            "0-6": 0.6,
            "6-12": 1.2,
        }

        routing = RoutingService(time_of_day_multipliers=multipliers)

        # Test exact boundaries (hour 0, 6, 12)
        assert routing.get_time_of_day_multiplier(0) == 0.6  # Midnight
        assert (
            routing.get_time_of_day_multiplier(6 * 60) == 1.2
        )  # 6 AM (start of 6-12 range)
        assert (
            routing.get_time_of_day_multiplier(12 * 60) == 1.0
        )  # Noon (no matching range)

        # Test just before boundaries
        assert routing.get_time_of_day_multiplier(5 * 60 + 59) == 0.6  # 5:59 AM
        assert routing.get_time_of_day_multiplier(11 * 60 + 59) == 1.2  # 11:59 AM
