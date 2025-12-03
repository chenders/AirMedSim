"""
Routing and distance calculation utilities.

Provides distance and travel time calculations between locations using:
1. Haversine (great-circle) distance for straight-line calculations
2. OSRM (Open Source Routing Machine) for road network routing when available
"""

import math
import requests
from typing import Optional, Tuple, Dict
from dataclasses import dataclass
import logging
import json
from pathlib import Path
import polyline as polyline_decoder

from airmedsim.core.entities import Location

logger = logging.getLogger(__name__)


@dataclass
class RouteInfo:
    """Information about a route between two locations."""

    distance_km: float
    duration_minutes: float
    geometry: Optional[Dict] = None  # GeoJSON LineString with decoded coordinates


class RoutingService:
    """
    Service for calculating distances and travel times between locations.

    Supports multiple backends:
    - Haversine: Fast great-circle distance (straight-line)
    - OSRM: Realistic road network routing
    """

    def __init__(
        self,
        osrm_host: str = "http://localhost:5000",
        use_osrm: bool = False,
        road_distance_multiplier: float = 1.3,
        distance_matrix_path: Optional[str] = None,
        time_of_day_multipliers: Optional[Dict[str, float]] = None,
    ):
        """
        Initialize routing service.

        Args:
            osrm_host: OSRM server URL (if using OSRM backend)
            use_osrm: Whether to use OSRM (requires server running)
            road_distance_multiplier: Multiplier to convert straight-line to road distance
            distance_matrix_path: Path to precomputed distance matrix JSON file
            time_of_day_multipliers: Traffic multipliers by hour range (e.g., {"0-6": 0.6, "6-12": 1.2})
        """
        self.osrm_host = osrm_host
        self.use_osrm = use_osrm
        self.road_distance_multiplier = road_distance_multiplier
        self.distance_matrix: Optional[Dict] = None
        self.time_of_day_multipliers = time_of_day_multipliers or {}

        # Load precomputed distance matrix if available
        if distance_matrix_path:
            self._load_distance_matrix(distance_matrix_path)
        else:
            # Try to load from default location
            default_path = (
                Path(__file__).parent.parent.parent.parent
                / "data"
                / "distance_matrix.json"
            )
            if default_path.exists():
                self._load_distance_matrix(str(default_path))

        # Test OSRM connection if enabled
        if self.use_osrm:
            self._test_osrm_connection()

    def _test_osrm_connection(self) -> bool:
        """Test connection to OSRM server."""
        try:
            # OSRM doesn't have a dedicated health endpoint, test with a simple route query
            # Using Helena, MT coordinates as a test
            response = requests.get(
                f"{self.osrm_host}/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721",
                timeout=5,
            )
            response.raise_for_status()
            data = response.json()
            if data.get("code") == "Ok":
                logger.info(f"Connected to OSRM at {self.osrm_host}")
                return True
            else:
                raise ValueError(f"OSRM returned error: {data.get('code')}")
        except (requests.RequestException, ValueError) as e:
            logger.warning(f"OSRM not available at {self.osrm_host}: {e}")
            logger.warning("Falling back to haversine distance calculations")
            self.use_osrm = False
            return False

    def _load_distance_matrix(self, path: str):
        """Load precomputed distance matrix from JSON file."""
        try:
            with open(path, "r") as f:
                self.distance_matrix = json.load(f)
            logger.info(f"Loaded precomputed distance matrix from {path}")
            logger.info(f"Matrix contains {len(self.distance_matrix)} origin locations")
        except Exception as e:
            logger.warning(f"Failed to load distance matrix from {path}: {e}")
            self.distance_matrix = None

    def _find_hospital_id_by_coords(
        self, lat: float, lon: float, _tolerance: float = 0.001
    ) -> Optional[str]:
        """
        Find hospital ID in distance matrix by matching coordinates.

        Args:
            lat: Latitude
            lon: Longitude
            tolerance: Maximum difference in coordinates to consider a match

        Returns:
            Hospital ID if found, None otherwise
        """
        if not self.distance_matrix:
            return None

        # We need to check coordinates from the matrix keys
        # This requires loading hospital data - for now, we'll use a simple approach
        # The Location object should have an id attribute if it's a hospital
        return None

    def _lookup_cached_route(
        self, origin: Location, dest: Location
    ) -> Optional[RouteInfo]:
        """
        Look up a route from the precomputed distance matrix using location IDs.

        Args:
            origin: Origin location (should have 'id' attribute for hospitals)
            dest: Destination location (should have 'id' attribute for hospitals)

        Returns:
            RouteInfo if found in cache, None otherwise
        """
        if not self.distance_matrix:
            return None

        # Try to get IDs from location name or attributes
        # Locations created from hospital objects should have ID in the name
        origin_id = getattr(origin, "id", None) or str(origin.name).split()[0]
        dest_id = getattr(dest, "id", None) or str(dest.name).split()[0]

        try:
            route_data = self.distance_matrix.get(origin_id, {}).get(dest_id)
            if route_data:
                logger.debug(f"Cache hit: {origin_id} -> {dest_id}")
                return RouteInfo(
                    distance_km=route_data["distance_km"],
                    duration_minutes=route_data["duration_minutes"],
                    geometry=route_data.get("geometry"),
                )
        except (KeyError, TypeError, AttributeError) as e:
            logger.debug(f"Cache lookup failed for {origin_id} -> {dest_id}: {e}")

        return None

    @staticmethod
    def haversine_distance(loc1: Location, loc2: Location) -> float:
        """
        Calculate great-circle distance between two points using Haversine formula.

        Args:
            loc1: First location
            loc2: Second location

        Returns:
            Distance in kilometers
        """
        # Earth's radius in kilometers
        R = 6371.0

        # Convert to radians
        lat1_rad = math.radians(loc1.latitude)
        lat2_rad = math.radians(loc2.latitude)
        delta_lat = math.radians(loc2.latitude - loc1.latitude)
        delta_lon = math.radians(loc2.longitude - loc1.longitude)

        # Haversine formula
        a = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        distance_km = R * c
        return distance_km

    def get_time_of_day_multiplier(
        self, simulation_time_minutes: Optional[float] = None
    ) -> float:
        """
        Get traffic multiplier for the current time of day.

        Args:
            simulation_time_minutes: Current simulation time in minutes (None = no traffic adjustment)

        Returns:
            Traffic multiplier (1.0 = no adjustment)
        """
        if simulation_time_minutes is None or not self.time_of_day_multipliers:
            return 1.0

        # Convert simulation minutes to hour of day (0-23)
        hour_of_day = int((simulation_time_minutes / 60.0) % 24)

        # Find matching hour range
        for hour_range, multiplier in self.time_of_day_multipliers.items():
            # Parse range like "6-12" or "0-6"
            try:
                start_hour, end_hour = map(int, hour_range.split("-"))
                # Handle ranges that wrap around midnight (e.g., "18-24" and "0-6")
                if start_hour <= hour_of_day < end_hour:
                    return multiplier
            except (ValueError, AttributeError):
                logger.warning(f"Invalid hour range format: {hour_range}")
                continue

        # Default to 1.0 if no range matches
        return 1.0

    def calculate_travel_time(
        self,
        distance_km: float,
        speed_mph: float = 50.0,
        simulation_time_minutes: Optional[float] = None,
    ) -> float:
        """
        Calculate travel time based on distance and speed.

        Args:
            distance_km: Distance in kilometers
            speed_mph: Average speed in miles per hour
            simulation_time_minutes: Current simulation time in minutes (for traffic adjustment)

        Returns:
            Travel time in minutes
        """
        # Convert km to miles
        distance_miles = distance_km * 0.621371

        # Calculate time in hours, then convert to minutes
        time_hours = distance_miles / speed_mph
        time_minutes = time_hours * 60

        # Apply time-of-day traffic multiplier
        traffic_multiplier = self.get_time_of_day_multiplier(simulation_time_minutes)
        adjusted_time = time_minutes * traffic_multiplier

        return adjusted_time

    def get_route_haversine(
        self,
        origin: Location,
        destination: Location,
        speed_mph: float = 50.0,
        simulation_time_minutes: Optional[float] = None,
        is_air_transport: bool = False,
    ) -> RouteInfo:
        """
        Get route information using haversine distance.

        For ground transport: Applies road distance multiplier to account for non-straight roads.
        For air transport: Uses straight-line distance with no multiplier.

        Args:
            origin: Starting location
            destination: Ending location
            speed_mph: Average travel speed
            simulation_time_minutes: Current simulation time for traffic adjustment
            is_air_transport: If True, use straight-line distance (no road multiplier)

        Returns:
            RouteInfo with distance, duration, and geometry (straight line for visualization)
        """
        # Calculate straight-line distance
        straight_distance = self.haversine_distance(origin, destination)

        if is_air_transport:
            # Air transport: straight-line distance, no road multiplier, no traffic
            distance = straight_distance
            duration = self.calculate_travel_time(distance, speed_mph, None)
        else:
            # Ground transport: apply road distance multiplier
            distance = straight_distance * self.road_distance_multiplier
            duration = self.calculate_travel_time(
                distance, speed_mph, simulation_time_minutes
            )

        # Generate straight-line geometry for visualization
        geometry = {
            "type": "LineString",
            "coordinates": [
                [origin.longitude, origin.latitude],
                [destination.longitude, destination.latitude],
            ],
        }

        return RouteInfo(
            distance_km=distance, duration_minutes=duration, geometry=geometry
        )

    def get_route_osrm(
        self, origin: Location, destination: Location
    ) -> Optional[RouteInfo]:
        """
        Get route information from OSRM server.

        Args:
            origin: Starting location
            destination: Ending location

        Returns:
            RouteInfo with distance and duration, or None if request fails
        """
        if not self.use_osrm:
            return None

        try:
            # OSRM route API format: /route/v1/driving/lon1,lat1;lon2,lat2
            url = (
                f"{self.osrm_host}/route/v1/driving/"
                f"{origin.longitude},{origin.latitude};"
                f"{destination.longitude},{destination.latitude}"
            )

            params = {
                "overview": "simplified",  # Get route geometry
                "geometries": "polyline",  # Encoded polyline format
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()

            if data.get("code") != "Ok" or not data.get("routes"):
                logger.warning(f"OSRM returned no routes: {data.get('code')}")
                return None

            route = data["routes"][0]
            distance_m = route["distance"]  # meters
            duration_s = route["duration"]  # seconds
            encoded_geometry = route.get("geometry")

            # Decode polyline geometry to coordinates
            geometry_dict = None
            if encoded_geometry:
                try:
                    # Decode polyline to list of (lat, lng) tuples
                    decoded_coords = polyline_decoder.decode(encoded_geometry)
                    # Convert to GeoJSON format: [[lng, lat], ...]
                    geometry_dict = {
                        "type": "LineString",
                        "coordinates": [[lng, lat] for lat, lng in decoded_coords],
                    }
                except Exception as e:
                    logger.warning(f"Failed to decode polyline geometry: {e}")

            return RouteInfo(
                distance_km=distance_m / 1000.0,
                duration_minutes=duration_s / 60.0,
                geometry=geometry_dict,
            )

        except requests.RequestException as e:
            logger.error(f"OSRM request failed: {e}")
            return None

    def get_route(
        self,
        origin: Location,
        destination: Location,
        speed_mph: float = 50.0,
        simulation_time_minutes: Optional[float] = None,
        is_air_transport: bool = False,
    ) -> RouteInfo:
        """
        Get route information using best available method.

        For air transport: Always uses haversine (straight-line flight path).
        For ground transport: Tries cached distance matrix first, then OSRM if enabled.
        When OSRM is enabled for ground transport, it is required - failure raises an error.

        Args:
            origin: Starting location
            destination: Ending location
            speed_mph: Average speed (used for haversine fallback when OSRM disabled)
            is_air_transport: If True, always use haversine (aircraft fly straight)
            simulation_time_minutes: Current simulation time for traffic adjustment

        Returns:
            RouteInfo with distance and duration

        Raises:
            RuntimeError: If OSRM is enabled for ground transport but fails to return a route
        """
        # Air transport always uses haversine (straight-line flight path)
        if is_air_transport:
            return self.get_route_haversine(
                origin,
                destination,
                speed_mph,
                simulation_time_minutes,
                is_air_transport=True,
            )

        # Ground transport: try cached distance matrix first
        cached_route = self._lookup_cached_route(origin, destination)
        if cached_route:
            # Apply traffic multiplier to cached route if simulation time provided
            if simulation_time_minutes is not None:
                traffic_multiplier = self.get_time_of_day_multiplier(
                    simulation_time_minutes
                )
                # Return new RouteInfo to avoid mutating cached object
                return RouteInfo(
                    distance_km=cached_route.distance_km,
                    duration_minutes=cached_route.duration_minutes * traffic_multiplier,
                    geometry=cached_route.geometry,
                )
            return cached_route

        # Ground transport: try OSRM if enabled
        if self.use_osrm:
            route = self.get_route_osrm(origin, destination)
            if route:
                # Apply traffic multiplier to OSRM route if simulation time provided
                if simulation_time_minutes is not None:
                    traffic_multiplier = self.get_time_of_day_multiplier(
                        simulation_time_minutes
                    )
                    # Return new RouteInfo to avoid mutating the route object
                    return RouteInfo(
                        distance_km=route.distance_km,
                        duration_minutes=route.duration_minutes * traffic_multiplier,
                        geometry=route.geometry,
                    )
                return route
            else:
                # OSRM is required when enabled - don't silently fall back to haversine
                # which would produce routes without geometry, making visualization invalid
                raise RuntimeError(
                    f"OSRM routing failed for route from "
                    f"({origin.latitude}, {origin.longitude}) to "
                    f"({destination.latitude}, {destination.longitude}). "
                    "Check that the OSRM server is running and the coordinates "
                    "are within the loaded map data."
                )

        # Ground transport: fall back to haversine only when OSRM is explicitly disabled
        return self.get_route_haversine(
            origin,
            destination,
            speed_mph,
            simulation_time_minutes,
            is_air_transport=False,
        )

    def get_distance_matrix(
        self,
        origins: list[Location],
        destinations: list[Location],
        speed_mph: float = 50.0,
    ) -> Dict[Tuple[int, int], RouteInfo]:
        """
        Calculate distance matrix between multiple origins and destinations.

        Args:
            origins: List of origin locations
            destinations: List of destination locations
            speed_mph: Average speed for calculations

        Returns:
            Dictionary mapping (origin_idx, dest_idx) to RouteInfo
        """
        matrix = {}

        for i, origin in enumerate(origins):
            for j, destination in enumerate(destinations):
                route = self.get_route(origin, destination, speed_mph)
                matrix[(i, j)] = route

        return matrix


# Global singleton instance
_routing_service: Optional[RoutingService] = None


def get_routing_service(
    osrm_host: str = "http://localhost:5000",
    use_osrm: bool = False,
    force_reinit: bool = False,
    time_of_day_multipliers: Optional[Dict[str, float]] = None,
) -> RoutingService:
    """
    Get or create the global routing service instance.

    Args:
        osrm_host: OSRM server URL
        use_osrm: Whether to attempt OSRM usage
        force_reinit: Force reinitialization of the service
        time_of_day_multipliers: Traffic multipliers by hour range

    Returns:
        RoutingService instance
    """
    global _routing_service

    if _routing_service is None or force_reinit:
        _routing_service = RoutingService(
            osrm_host=osrm_host,
            use_osrm=use_osrm,
            time_of_day_multipliers=time_of_day_multipliers,
        )

    return _routing_service


if __name__ == "__main__":
    # Test routing service
    logging.basicConfig(level=logging.INFO)

    # Test locations (Montana cities)
    helena = Location(46.5891, -112.0391, "Helena, MT")
    missoula = Location(46.8721, -113.9940, "Missoula, MT")
    billings = Location(45.7833, -108.5007, "Billings, MT")

    # Create routing service (haversine only for now)
    router = RoutingService(use_osrm=False)

    # Test route calculation
    print("Testing routing service...\n")

    route = router.get_route(helena, missoula, speed_mph=60)
    print(f"Helena to Missoula:")
    print(f"  Distance: {route.distance_km:.1f} km")
    print(
        f"  Duration: {route.duration_minutes:.1f} minutes ({route.duration_minutes/60:.1f} hours)"
    )

    route = router.get_route(helena, billings, speed_mph=70)
    print(f"\nHelena to Billings:")
    print(f"  Distance: {route.distance_km:.1f} km")
    print(
        f"  Duration: {route.duration_minutes:.1f} minutes ({route.duration_minutes/60:.1f} hours)"
    )

    route = router.get_route(missoula, billings, speed_mph=65)
    print(f"\nMissoula to Billings:")
    print(f"  Distance: {route.distance_km:.1f} km")
    print(
        f"  Duration: {route.duration_minutes:.1f} minutes ({route.duration_minutes/60:.1f} hours)"
    )
