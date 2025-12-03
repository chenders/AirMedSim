"""
Unit tests for Cochise County, Arizona simulation configuration.

Tests that the configuration loads correctly and has adequate
geographic coverage for realistic simulation of this rural county.

Cochise County Context:
- 6,200 square miles, ~128,000 population
- Rural southeastern Arizona
- Limited hospitals (1 Level III, 2 Level IV, 1 regional referral in Tucson)
- Multiple ground EMS providers plus air ambulance
"""

import yaml
from pathlib import Path
from airmedsim.utils.config import Config


# Cochise County geographic reference points
COCHISE_CENTER_LAT = 31.8
COCHISE_CENTER_LON = -109.9
SIERRA_VISTA_LON = -110.28  # Largest city


def load_cochise_config():
    """Load the Cochise County simulation configuration."""
    config_path = (
        Path(__file__).parent.parent.parent
        / "config"
        / "cochise_county_simulation.yaml"
    )
    with open(config_path) as f:
        config_dict = yaml.safe_load(f)
    return config_dict


def get_lat(item):
    """Get latitude from config item, supporting both 'latitude' and 'lat' keys."""
    return item.get("latitude", item.get("lat", item.get("base_lat")))


def get_lon(item):
    """Get longitude from config item, supporting both 'longitude' and 'lon' keys."""
    return item.get("longitude", item.get("lon", item.get("base_lon")))


class TestCochiseConfigLoading:
    """Test that the Cochise County configuration loads correctly."""

    def test_config_loads_successfully(self):
        """Should load configuration without errors."""
        config_dict = load_cochise_config()

        config = Config.from_dict(config_dict)

        assert config is not None
        assert hasattr(config, "simulation")
        assert hasattr(config, "demand")
        # Config flattens resources.hospitals and resources.ambulances to top level
        assert hasattr(config, "hospitals")
        assert hasattr(config, "ambulances")

    def test_config_has_required_sections(self):
        """Should have all required configuration sections."""
        config_dict = load_cochise_config()

        required_sections = [
            "features",
            "simulation",
            "demand",
            "resources",
            "transfer_origins",
            "operations",
            "routing",
            "dispatch",
        ]

        for section in required_sections:
            assert section in config_dict, f"Missing section: {section}"

    def test_config_has_hospitals(self):
        """Should have hospital definitions."""
        config_dict = load_cochise_config()
        hospitals = config_dict.get("resources", {}).get("hospitals", [])

        assert len(hospitals) >= 3, "Expected at least 3 hospitals for Cochise County"

        for h in hospitals:
            assert "id" in h, "Hospital missing id"
            assert "name" in h, "Hospital missing name"
            assert get_lat(h) is not None, f"Hospital {h.get('name')} missing latitude"
            assert get_lon(h) is not None, f"Hospital {h.get('name')} missing longitude"
            assert "total_beds" in h, f"Hospital {h.get('name')} missing total_beds"

    def test_config_has_ambulances(self):
        """Should have ambulance definitions."""
        config_dict = load_cochise_config()
        ambulances = config_dict.get("resources", {}).get("ambulances", [])

        assert len(ambulances) >= 5, "Expected at least 5 ambulances for Cochise County"

        for a in ambulances:
            assert "id" in a, "Ambulance missing id"
            assert (
                "transport_mode" in a
            ), f"Ambulance {a.get('id')} missing transport_mode"
            assert (
                get_lat(a) is not None
            ), f"Ambulance {a.get('id')} missing base latitude"
            assert (
                get_lon(a) is not None
            ), f"Ambulance {a.get('id')} missing base longitude"

    def test_config_has_transfer_origins(self):
        """Should have transfer origin definitions."""
        config_dict = load_cochise_config()
        origins = config_dict.get("transfer_origins", [])

        assert (
            len(origins) >= 5
        ), "Expected at least 5 transfer origins for Cochise County"

        for o in origins:
            assert "id" in o, "Origin missing id"
            assert "name" in o, "Origin missing name"
            assert get_lat(o) is not None, f"Origin {o.get('name')} missing latitude"
            assert get_lon(o) is not None, f"Origin {o.get('name')} missing longitude"


class TestCochiseGeographicCoverage:
    """Test geographic distribution of resources in Cochise County."""

    def test_hospitals_are_in_cochise_county(self):
        """Hospitals should be located within Cochise County boundaries."""
        config_dict = load_cochise_config()
        hospitals = config_dict.get("resources", {}).get("hospitals", [])

        # Cochise County approximate boundaries (excluding Tucson referral)
        county_bounds = {
            "lat_min": 31.3,
            "lat_max": 32.5,
            "lon_min": -110.5,
            "lon_max": -109.0,
        }

        for h in hospitals:
            lat = get_lat(h)
            lon = get_lon(h)
            # Skip Tucson regional hospital (it's intentionally outside county)
            if "TUCSON" in h.get("id", "").upper():
                continue

            assert (
                county_bounds["lat_min"] <= lat <= county_bounds["lat_max"]
            ), f"Hospital {h['name']} latitude {lat} outside Cochise County"
            assert (
                county_bounds["lon_min"] <= lon <= county_bounds["lon_max"]
            ), f"Hospital {h['name']} longitude {lon} outside Cochise County"

    def test_has_regional_referral_hospital(self):
        """Should include Tucson Level I trauma center for critical transfers."""
        config_dict = load_cochise_config()
        hospitals = config_dict.get("resources", {}).get("hospitals", [])

        level_1_hospitals = [h for h in hospitals if h.get("trauma_level") == 1]

        assert (
            len(level_1_hospitals) >= 1
        ), "Missing Level I trauma center (Tucson) for critical transfers"

    def test_has_air_ambulance(self):
        """Rural county should have air ambulance for long-distance transfers."""
        config_dict = load_cochise_config()
        ambulances = config_dict.get("resources", {}).get("ambulances", [])

        air_ambulances = [
            a for a in ambulances if a.get("transport_mode", "").upper() == "AIR"
        ]

        assert (
            len(air_ambulances) >= 1
        ), "Missing air ambulance for rural Cochise County"

    def test_ems_providers_distributed_across_county(self):
        """EMS providers should be distributed across major population centers."""
        config_dict = load_cochise_config()
        ambulances = config_dict.get("resources", {}).get("ambulances", [])

        # Check that ambulances are distributed north-south
        ground_ambulances = [
            a for a in ambulances if a.get("transport_mode", "").upper() != "AIR"
        ]

        lats = [get_lat(a) for a in ground_ambulances]

        lat_range = max(lats) - min(lats)

        # Should span at least 0.5 degrees latitude (about 35 miles)
        assert lat_range >= 0.5, (
            f"Ground ambulances only span {lat_range:.2f} degrees latitude. "
            "Expected distribution across the county."
        )


class TestCochiseDemandConfig:
    """Test demand configuration for rural Cochise County."""

    def test_arrival_rate_appropriate_for_population(self):
        """Arrival rate should be reasonable for ~128k population."""
        config_dict = load_cochise_config()
        arrival_rate = config_dict.get("demand", {}).get("arrival_rate_per_hour", 0)

        # Rural county with ~128k population: expect 0.5-2.0 transfers/hour
        assert 0.5 <= arrival_rate <= 3.0, (
            f"Arrival rate {arrival_rate}/hour seems inappropriate for "
            "Cochise County population (~128k). Expected 0.5-2.0/hour."
        )

    def test_priority_distribution_sums_to_one(self):
        """Priority distribution should sum to 1.0."""
        config_dict = load_cochise_config()
        priority_dist = config_dict.get("demand", {}).get("priority_distribution", {})

        total = sum(priority_dist.values())

        assert (
            abs(total - 1.0) < 0.01
        ), f"Priority distribution sums to {total}, expected 1.0"

    def test_condition_distribution_sums_to_one(self):
        """Condition distribution should sum to 1.0."""
        config_dict = load_cochise_config()
        condition_dist = config_dict.get("demand", {}).get("condition_distribution", {})

        total = sum(condition_dist.values())

        assert (
            abs(total - 1.0) < 0.01
        ), f"Condition distribution sums to {total}, expected 1.0"


class TestCochiseOperationalConfig:
    """Test operational parameters are appropriate for rural setting."""

    def test_scene_time_reasonable(self):
        """Scene time should be reasonable for rural EMS."""
        config_dict = load_cochise_config()
        scene_time_mean = config_dict.get("operations", {}).get("scene_time_mean", 0)

        # Rural areas typically have longer scene times (15-25 minutes)
        assert (
            10 <= scene_time_mean <= 30
        ), f"Scene time {scene_time_mean} minutes seems inappropriate for rural EMS"

    def test_distance_multiplier_for_rural_roads(self):
        """Distance multiplier should account for winding rural roads."""
        config_dict = load_cochise_config()
        distance_mult = config_dict.get("routing", {}).get("distance_multiplier", 1.0)

        # Rural areas with winding mountain roads: expect 1.2-1.6x
        assert 1.2 <= distance_mult <= 2.0, (
            f"Distance multiplier {distance_mult} seems inappropriate for "
            "Cochise County's mountainous terrain"
        )


class TestCochiseSimulationRun:
    """Test that simulation can actually run with this configuration."""

    def test_can_run_short_simulation(self):
        """Should be able to run a short simulation without errors."""
        from airmedsim.core.entities import Hospital, Location
        from airmedsim.simulation.dispatch import DispatchStrategy
        from airmedsim.simulation.multi_hospital_engine import (
            run_multi_hospital_simulation,
        )

        config_dict = load_cochise_config()

        # Override for quick test
        config_dict["simulation"]["duration_hours"] = 0.5  # 30 minutes
        config_dict["simulation"]["warm_up_hours"] = 0
        config_dict["simulation"]["replications"] = 1

        # Use haversine routing for test speed
        config_dict["routing"]["method"] = "haversine"

        # Build hospital objects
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

        # Run simulation - should complete without error
        metrics = run_multi_hospital_simulation(
            config, hospitals, DispatchStrategy.CLOSEST_AVAILABLE
        )

        assert metrics is not None
        assert hasattr(metrics, "completed_transfers")
