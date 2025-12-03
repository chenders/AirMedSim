"""
Unit tests for geographic coverage of hospital network.

Tests that the Montana simulation has hospitals distributed across the entire state,
not just concentrated in western Montana. This ensures dispatches can originate
from all directions, not just the west.

Bug context: The original config had all destination hospitals in western Montana
(longitude -114 to -108) while transfer origins spanned the entire state including
eastern Montana (longitude down to -104). This caused ALL dispatches to appear
to come from the west, since ambulances had to travel west->east from hospital
bases to reach eastern origins.
"""

import pytest
import yaml
from pathlib import Path
from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation
from airmedsim.utils.config import Config


# Montana geographic reference point
MONTANA_CENTER_LONGITUDE = -110.0  # Approximate center of state


def load_montana_config():
    """Load the Montana simulation configuration."""
    config_path = (
        Path(__file__).parent.parent.parent / "config" / "montana_simulation.yaml"
    )
    with open(config_path) as f:
        config_dict = yaml.safe_load(f)
    return config_dict


def get_lat(item):
    """Get latitude from config item, supporting both 'latitude' and 'lat' keys."""
    return item.get("latitude", item.get("lat"))


def get_lon(item):
    """Get longitude from config item, supporting both 'longitude' and 'lon' keys."""
    return item.get("longitude", item.get("lon"))


class TestGeographicCoverage:
    """Test that hospital network has adequate geographic distribution."""

    def test_hospitals_exist_in_eastern_montana(self):
        """
        CRITICAL: Destination hospitals must include eastern Montana locations.

        Without eastern hospitals, all dispatches to eastern origins must come
        from western hospitals, making it appear dispatches only come from the west.
        """
        config_dict = load_montana_config()
        hospitals = config_dict.get("resources", {}).get("hospitals", [])

        # Get hospital longitudes
        hospital_lons = [get_lon(h) for h in hospitals]

        # Check for hospitals east of center Montana
        eastern_hospitals = [
            lon for lon in hospital_lons if lon > MONTANA_CENTER_LONGITUDE
        ]

        assert len(eastern_hospitals) > 0, (
            f"No hospitals found in eastern Montana (east of {MONTANA_CENTER_LONGITUDE}). "
            f"Hospital longitudes: {sorted(hospital_lons)}. "
            "This causes all dispatches to appear to come from the west."
        )

    def test_hospitals_cover_full_longitude_range(self):
        """
        Hospitals should be distributed across the full east-west range of transfer origins.

        If transfer origins span -113 to -104 longitude, hospitals should also span
        a similar range to enable realistic dispatch directions.
        """
        config_dict = load_montana_config()
        hospitals = config_dict.get("resources", {}).get("hospitals", [])
        origins = config_dict.get("transfer_origins", [])

        hospital_lons = [get_lon(h) for h in hospitals]
        origin_lons = [get_lon(o) for o in origins]

        hospital_lon_range = max(hospital_lons) - min(hospital_lons)
        origin_lon_range = max(origin_lons) - min(origin_lons)

        # Hospitals should cover at least 70% of the longitude range of origins
        coverage_ratio = (
            hospital_lon_range / origin_lon_range if origin_lon_range > 0 else 0
        )

        assert coverage_ratio >= 0.7, (
            f"Hospital network only covers {coverage_ratio:.1%} of the origin longitude range. "
            f"Hospital range: {min(hospital_lons):.2f} to {max(hospital_lons):.2f} "
            f"({hospital_lon_range:.2f} degrees). "
            f"Origin range: {min(origin_lons):.2f} to {max(origin_lons):.2f} "
            f"({origin_lon_range:.2f} degrees). "
            "Add hospitals in eastern Montana to improve coverage."
        )

    def test_eastern_origins_have_nearby_hospitals(self):
        """
        Eastern transfer origins should have hospitals within reasonable distance.

        Without nearby hospitals, eastern origins face 200+ mile transfers to western
        hospitals, causing unrealistic transfer times and westward-only dispatch patterns.
        """
        config_dict = load_montana_config()
        hospitals = config_dict.get("resources", {}).get("hospitals", [])
        origins = config_dict.get("transfer_origins", [])

        # Find the easternmost origins (those east of -106 longitude)
        eastern_origins = [o for o in origins if get_lon(o) > -106]

        if not eastern_origins:
            pytest.skip("No eastern origins defined in config")

        # Check that each eastern origin has a hospital within 2 degrees longitude
        # (approximately 100 miles in Montana)
        max_lon_gap = 2.0
        problems = []

        for origin in eastern_origins:
            closest_hospital_lon_diff = min(
                abs(get_lon(origin) - get_lon(h)) for h in hospitals
            )
            if closest_hospital_lon_diff > max_lon_gap:
                problems.append(
                    f"{origin['name']} at {get_lon(origin):.2f}: "
                    f"closest hospital is {closest_hospital_lon_diff:.1f} degrees away"
                )

        assert not problems, (
            f"Eastern origins lack nearby hospitals:\n"
            + "\n".join(problems)
            + "\nThis forces long westward transfers and creates dispatch direction bias."
        )


class TestDispatchDirectionDiversity:
    """Test that dispatches can go in multiple directions, not just from west."""

    def test_dispatch_direction_diversity(self):
        """
        Run simulation and verify dispatches go in multiple directions.

        This test checks that ambulances don't always travel in the same direction
        (e.g., always west-to-east), which would indicate geographic imbalance.
        """
        from airmedsim.core.entities import Hospital, Location
        from airmedsim.simulation.dispatch import DispatchStrategy

        config_dict = load_montana_config()

        # Override for quick test
        config_dict["simulation"]["duration_hours"] = 2
        config_dict["simulation"]["warm_up_hours"] = 0
        config_dict["simulation"]["replications"] = 1
        config_dict["demand"]["arrival_rate_per_hour"] = 10.0  # Generate more transfers

        # Disable OSRM for test speed
        if "routing" not in config_dict:
            config_dict["routing"] = {}
        config_dict["routing"]["method"] = "haversine"

        # Create hospital objects from config
        hospital_configs = config_dict.get("resources", {}).get("hospitals", [])
        hospitals = []
        for h in hospital_configs:
            hospital = Hospital(
                id=h["id"],
                name=h["name"],
                location=Location(get_lat(h), get_lon(h), h["name"]),
                total_beds=h.get("total_beds", 50),
                available_beds=h.get("available_beds", 10),
                trauma_level=h.get("trauma_level"),
            )
            hospital.has_emergency = h.get("has_emergency", True)
            hospital.type = h.get("type", "Acute Care Hospitals")
            hospitals.append(hospital)

        config = Config.from_dict(config_dict)
        metrics = run_multi_hospital_simulation(
            config, hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )

        # Analyze dispatch directions from events
        events = getattr(metrics, "events", [])
        dispatch_events = [
            e for e in events if e.get("event_type") == "ambulance_dispatched"
        ]

        if len(dispatch_events) < 5:
            pytest.skip(
                f"Not enough dispatch events ({len(dispatch_events)}) to analyze"
            )

        # Calculate travel directions (positive = eastward, negative = westward)
        directions = []
        for event in dispatch_events:
            origin_lon = event.get("origin_lng", event.get("origin_lon", 0))
            dest_lon = event.get("destination_lng", event.get("destination_lon", 0))
            if origin_lon and dest_lon:
                directions.append(dest_lon - origin_lon)

        if not directions:
            pytest.skip("No direction data available in dispatch events")

        # Count eastward vs westward
        eastward = sum(1 for d in directions if d > 0)
        westward = sum(1 for d in directions if d < 0)
        total = eastward + westward

        if total == 0:
            pytest.skip("No directional dispatches found")

        # At least 20% of dispatches should go in each direction
        eastward_pct = eastward / total
        westward_pct = westward / total

        assert eastward_pct >= 0.2, (
            f"Only {eastward_pct:.1%} of dispatches go eastward. "
            f"({eastward} eastward, {westward} westward). "
            "This indicates hospitals are concentrated in western Montana."
        )

        assert westward_pct >= 0.2, (
            f"Only {westward_pct:.1%} of dispatches go westward. "
            f"({eastward} eastward, {westward} westward). "
            "This may indicate hospitals are concentrated in eastern Montana."
        )


class TestHospitalOriginBalance:
    """Test balance between hospitals and origins across the state."""

    def test_hospitals_and_origins_geographic_balance(self):
        """
        For each region of Montana, there should be both hospitals and origins.

        Dividing the state into west/central/east regions, each should have
        infrastructure to avoid forcing cross-state transfers.
        """
        config_dict = load_montana_config()
        hospitals = config_dict.get("resources", {}).get("hospitals", [])
        origins = config_dict.get("transfer_origins", [])

        # Define regions by longitude
        regions = {
            "west": (-116, -112),  # Western Montana
            "central": (-112, -108),  # Central Montana
            "east": (-108, -104),  # Eastern Montana
        }

        results = {}
        for region_name, (west_bound, east_bound) in regions.items():
            region_hospitals = [
                h for h in hospitals if west_bound <= get_lon(h) < east_bound
            ]
            region_origins = [
                o for o in origins if west_bound <= get_lon(o) < east_bound
            ]
            results[region_name] = {
                "hospitals": len(region_hospitals),
                "origins": len(region_origins),
            }

        # Check that regions with origins also have hospitals
        problems = []
        for region_name, counts in results.items():
            if counts["origins"] > 0 and counts["hospitals"] == 0:
                problems.append(
                    f"{region_name.capitalize()} Montana: "
                    f"{counts['origins']} origins but 0 hospitals"
                )

        assert not problems, (
            "Geographic imbalance detected:\n"
            + "\n".join(problems)
            + f"\n\nFull breakdown: {results}"
        )
