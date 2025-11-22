"""
Unit tests for multi-region configuration and comparison.

Tests region config loading, validation, and comparative analysis.
"""

import pytest
from pathlib import Path
from datetime import datetime

from airmedsim.utils.region_config import (
    RegionMetadata,
    DemandProfile,
    OperationalProfile,
    RegionConfig,
    RegionConfigLoader,
    compare_regions as compare_region_configs,
)
from airmedsim.analysis.regional_comparison import (
    RegionPerformanceMetrics,
    RegionalComparison,
    calculate_region_metrics,
    compare_regions,
    identify_best_practices,
)
from airmedsim.simulation.engine import SimulationMetrics, TransferRequest
from airmedsim.utils.config import Config


class TestRegionMetadata:
    """Test RegionMetadata data structure."""

    def test_create_metadata(self):
        """Should create region metadata with required fields."""
        metadata = RegionMetadata(
            region_id="TEST-01",
            name="Test Region",
            state="TestState",
        )

        assert metadata.region_id == "TEST-01"
        assert metadata.name == "Test Region"
        assert metadata.state == "TestState"

    def test_metadata_to_dict(self):
        """Should convert metadata to dictionary."""
        metadata = RegionMetadata(
            region_id="TEST-01",
            name="Test Region",
            state="TestState",
            population=100000,
            area_sq_miles=1000.0,
            rural_percentage=0.6,
        )

        data = metadata.to_dict()

        assert data["region_id"] == "TEST-01"
        assert data["population"] == 100000
        assert data["rural_percentage"] == 0.6


class TestDemandProfile:
    """Test DemandProfile data structure."""

    def test_create_demand_profile(self):
        """Should create demand profile with base rate."""
        profile = DemandProfile(base_arrival_rate=5.0)

        assert profile.base_arrival_rate == 5.0
        assert isinstance(profile.seasonal_variation, dict)

    def test_demand_profile_with_variations(self):
        """Should handle seasonal and time variations."""
        profile = DemandProfile(
            base_arrival_rate=5.0,
            seasonal_variation={"winter": 1.2, "summer": 0.9},
            time_of_day_multipliers={"0-6": 0.6, "6-12": 1.2},
        )

        assert profile.seasonal_variation["winter"] == 1.2
        assert profile.time_of_day_multipliers["0-6"] == 0.6

    def test_demand_profile_to_dict(self):
        """Should convert to dictionary."""
        profile = DemandProfile(
            base_arrival_rate=5.0,
            acuity_mix={"CRITICAL": 0.2, "URGENT": 0.5, "STABLE": 0.3},
        )

        data = profile.to_dict()

        assert data["base_arrival_rate"] == 5.0
        assert data["acuity_mix"]["CRITICAL"] == 0.2


class TestOperationalProfile:
    """Test OperationalProfile data structure."""

    def test_create_operational_profile(self):
        """Should create operational profile with required fields."""
        profile = OperationalProfile(
            average_response_time=30.0,
            average_transport_speed=50.0,
        )

        assert profile.average_response_time == 30.0
        assert profile.average_transport_speed == 50.0

    def test_operational_profile_with_terrain(self):
        """Should handle terrain and road quality."""
        profile = OperationalProfile(
            average_response_time=40.0,
            average_transport_speed=45.0,
            terrain_difficulty="mountainous",
            road_network_quality="fair",
        )

        assert profile.terrain_difficulty == "mountainous"
        assert profile.road_network_quality == "fair"


class TestRegionConfig:
    """Test RegionConfig functionality."""

    @pytest.fixture
    def sample_config_dict(self):
        """Sample configuration dictionary for testing."""
        return {
            "simulation": {"duration_hours": 24, "replications": 1, "random_seed": 42},
            "demand": {
                "arrival_rate_per_hour": 5.0,
                "priority_distribution": {},
                "condition_distribution": {},
            },
            "operations": {
                "scene_time_mean": 15.0,
                "handoff_time_mean": 10.0,
                "dispatch_time_mean": 5.0,
            },
            "routing": {"method": "straight_line"},
            "resources": {"ambulances": [], "hospitals": []},
            "transfer_origins": [],
        }

    @pytest.fixture
    def sample_region_config(self, sample_config_dict):
        """Sample region configuration."""
        metadata = RegionMetadata(region_id="TEST-01", name="Test Region", state="Test")
        config = Config.from_dict(sample_config_dict)
        return RegionConfig(metadata=metadata, config=config)

    def test_create_region_config(self, sample_region_config):
        """Should create region config with metadata and config."""
        assert sample_region_config.region_id == "TEST-01"
        assert sample_region_config.name == "Test Region"
        assert sample_region_config.config is not None

    def test_region_config_to_dict(self, sample_region_config):
        """Should convert region config to dictionary."""
        data = sample_region_config.to_dict()

        assert "metadata" in data
        assert "config" in data
        assert data["metadata"]["region_id"] == "TEST-01"


class TestRegionConfigLoader:
    """Test RegionConfigLoader functionality."""

    def test_load_montana_config(self):
        """Should load Montana region configuration."""
        config_path = Path("config/regions/montana_rural.yaml")

        if config_path.exists():
            region_config = RegionConfigLoader.load_from_yaml(config_path)

            assert region_config.region_id == "MT-RURAL-01"
            assert region_config.name == "Montana Rural Network"
            assert region_config.metadata.state == "Montana"
            assert region_config.metadata.rural_percentage == 0.80
            assert region_config.demand_profile is not None
            assert region_config.operational_profile is not None

    def test_load_arizona_config(self):
        """Should load Arizona region configuration."""
        config_path = Path("config/regions/arizona_urban.yaml")

        if config_path.exists():
            region_config = RegionConfigLoader.load_from_yaml(config_path)

            assert region_config.region_id == "AZ-URBAN-01"
            assert region_config.name == "Phoenix Metro Healthcare Network"
            assert region_config.metadata.state == "Arizona"
            assert region_config.metadata.rural_percentage == 0.15
            assert region_config.demand_profile is not None

    def test_load_multiple_regions(self):
        """Should load multiple region configurations."""
        config_paths = [
            "config/regions/montana_rural.yaml",
            "config/regions/arizona_urban.yaml",
        ]

        # Filter to only existing files
        existing_paths = [p for p in config_paths if Path(p).exists()]

        if existing_paths:
            regions = RegionConfigLoader.load_multiple(existing_paths)

            assert len(regions) >= 1
            for region_id, region_config in regions.items():
                assert region_config.region_id == region_id


class TestRegionPerformanceMetrics:
    """Test RegionPerformanceMetrics data structure."""

    def test_create_performance_metrics(self):
        """Should create performance metrics."""
        metrics = RegionPerformanceMetrics(
            region_id="TEST-01",
            region_name="Test Region",
            total_transfers=100,
            completed_transfers=95,
            refused_transfers=5,
            completion_rate=0.95,
            mean_wait_time=25.0,
            median_wait_time=22.0,
            p95_wait_time=45.0,
            mean_transport_time=35.0,
            median_transport_time=32.0,
            mean_total_time=60.0,
            ambulance_utilization=0.75,
            hospital_utilization=0.80,
            mean_distance_miles=50.0,
            median_distance_miles=45.0,
        )

        assert metrics.region_id == "TEST-01"
        assert metrics.completion_rate == 0.95
        assert metrics.mean_wait_time == 25.0

    def test_metrics_to_dict(self):
        """Should convert metrics to dictionary."""
        metrics = RegionPerformanceMetrics(
            region_id="TEST-01",
            region_name="Test Region",
            total_transfers=100,
            completed_transfers=95,
            refused_transfers=5,
            completion_rate=0.95,
            mean_wait_time=25.0,
            median_wait_time=22.0,
            p95_wait_time=45.0,
            mean_transport_time=35.0,
            median_transport_time=32.0,
            mean_total_time=60.0,
            ambulance_utilization=0.75,
            hospital_utilization=0.80,
            mean_distance_miles=50.0,
            median_distance_miles=45.0,
        )

        data = metrics.to_dict()

        assert data["region_id"] == "TEST-01"
        assert data["completion_rate"] == 0.95
        assert "mean_wait_time" in data


class TestRegionalComparison:
    """Test RegionalComparison functionality."""

    @pytest.fixture
    def sample_metrics_dict(self):
        """Sample metrics for multiple regions."""
        return {
            "REGION-A": RegionPerformanceMetrics(
                region_id="REGION-A",
                region_name="Region A",
                total_transfers=100,
                completed_transfers=95,
                refused_transfers=5,
                completion_rate=0.95,
                mean_wait_time=20.0,
                median_wait_time=18.0,
                p95_wait_time=35.0,
                mean_transport_time=30.0,
                median_transport_time=28.0,
                mean_total_time=50.0,
                ambulance_utilization=0.75,
                hospital_utilization=0.80,
                mean_distance_miles=40.0,
                median_distance_miles=38.0,
            ),
            "REGION-B": RegionPerformanceMetrics(
                region_id="REGION-B",
                region_name="Region B",
                total_transfers=100,
                completed_transfers=90,
                refused_transfers=10,
                completion_rate=0.90,
                mean_wait_time=30.0,
                median_wait_time=28.0,
                p95_wait_time=50.0,
                mean_transport_time=40.0,
                median_transport_time=38.0,
                mean_total_time=70.0,
                ambulance_utilization=0.80,
                hospital_utilization=0.85,
                mean_distance_miles=60.0,
                median_distance_miles=55.0,
            ),
        }

    def test_create_comparison(self, sample_metrics_dict):
        """Should create regional comparison."""
        comparison = RegionalComparison(
            regions=sample_metrics_dict, comparison_date=datetime.now().isoformat()
        )

        assert len(comparison.regions) == 2
        assert "REGION-A" in comparison.regions
        assert "REGION-B" in comparison.regions

    def test_rank_by_metric(self, sample_metrics_dict):
        """Should rank regions by metric."""
        comparison = RegionalComparison(
            regions=sample_metrics_dict, comparison_date=datetime.now().isoformat()
        )

        ranking = comparison.rank_by_metric("mean_wait_time", lower_is_better=True)

        assert ranking[0] == "REGION-A"  # Lower wait time
        assert ranking[1] == "REGION-B"

    def test_get_best_region(self, sample_metrics_dict):
        """Should identify best region for metric."""
        comparison = RegionalComparison(
            regions=sample_metrics_dict, comparison_date=datetime.now().isoformat()
        )

        best = comparison.get_best_region("completion_rate", lower_is_better=False)

        assert best == "REGION-A"  # Higher completion rate

    def test_calculate_relative_performance(self, sample_metrics_dict):
        """Should calculate relative performance."""
        comparison = RegionalComparison(
            regions=sample_metrics_dict, comparison_date=datetime.now().isoformat()
        )

        relative = comparison.calculate_relative_performance(
            "mean_wait_time", baseline_region_id="REGION-A"
        )

        assert relative["REGION-A"] == 0.0  # Baseline
        assert relative["REGION-B"] > 0.0  # Higher wait time = positive %


class TestCalculateRegionMetrics:
    """Test calculate_region_metrics function."""

    @pytest.fixture
    def sample_region_config(self):
        """Sample region configuration."""
        metadata = RegionMetadata(region_id="TEST-01", name="Test Region", state="Test")
        config_dict = {
            "simulation": {"duration_hours": 24},
            "demand": {"arrival_rate_per_hour": 5.0},
            "operations": {},
            "routing": {},
            "resources": {"ambulances": [], "hospitals": []},
        }
        config = Config.from_dict(config_dict)
        return RegionConfig(metadata=metadata, config=config)

    @pytest.fixture
    def sample_simulation_metrics(self):
        """Sample simulation metrics."""
        from airmedsim.core.entities import Patient, Priority

        metrics = SimulationMetrics()
        metrics.completed_transfers = 95

        # Create sample transfer requests with times
        for i in range(100):
            patient = Patient(id=f"PT{i:03d}", priority=Priority.URGENT)
            request = TransferRequest(patient=patient, requested_time=0.0)
            request.id = f"REQ{i:03d}"

            # Set some times
            request.dispatch_time = 5.0
            request.arrival_at_origin_time = 25.0
            request.departure_from_origin_time = 40.0
            request.arrival_at_destination_time = 75.0

            metrics.transfer_requests.append(request)

        return metrics

    def test_calculate_metrics(self, sample_region_config, sample_simulation_metrics):
        """Should calculate performance metrics from simulation."""
        metrics = calculate_region_metrics(
            sample_region_config, sample_simulation_metrics
        )

        assert metrics.region_id == "TEST-01"
        assert metrics.total_transfers == 100
        assert metrics.completed_transfers == 95
        assert metrics.completion_rate == 0.95
        assert metrics.mean_wait_time >= 0.0


class TestCompareRegions:
    """Test compare_regions function."""

    @pytest.fixture
    def sample_region_results(self):
        """Sample region results for comparison."""
        # Create two simple region configs
        metadata_a = RegionMetadata(region_id="A", name="Region A", state="StateA")
        config_a = Config.from_dict(
            {
                "simulation": {},
                "demand": {"arrival_rate_per_hour": 5.0},
                "operations": {},
                "routing": {},
                "resources": {"ambulances": [], "hospitals": []},
            }
        )
        region_a = RegionConfig(metadata=metadata_a, config=config_a)

        metadata_b = RegionMetadata(region_id="B", name="Region B", state="StateB")
        config_b = Config.from_dict(
            {
                "simulation": {},
                "demand": {"arrival_rate_per_hour": 8.0},
                "operations": {},
                "routing": {},
                "resources": {"ambulances": [], "hospitals": []},
            }
        )
        region_b = RegionConfig(metadata=metadata_b, config=config_b)

        # Create sample metrics for each
        from airmedsim.core.entities import Patient, Priority

        metrics_a = SimulationMetrics()
        metrics_a.completed_transfers = 95
        for i in range(100):
            patient = Patient(id=f"PA{i}", priority=Priority.URGENT)
            req = TransferRequest(patient=patient, requested_time=0.0)
            req.id = f"A{i}"
            req.dispatch_time = 5.0
            req.arrival_at_destination_time = 50.0
            metrics_a.transfer_requests.append(req)

        metrics_b = SimulationMetrics()
        metrics_b.completed_transfers = 90
        for i in range(100):
            patient = Patient(id=f"PB{i}", priority=Priority.URGENT)
            req = TransferRequest(patient=patient, requested_time=0.0)
            req.id = f"B{i}"
            req.dispatch_time = 8.0
            req.arrival_at_destination_time = 60.0
            metrics_b.transfer_requests.append(req)

        return {"A": (region_a, metrics_a), "B": (region_b, metrics_b)}

    def test_compare_multiple_regions(self, sample_region_results):
        """Should compare multiple regions."""
        comparison = compare_regions(sample_region_results)

        assert len(comparison.regions) == 2
        assert "A" in comparison.regions
        assert "B" in comparison.regions
        assert comparison.summary != ""
        assert len(comparison.rankings) > 0


class TestIdentifyBestPractices:
    """Test identify_best_practices function."""

    def test_identify_practices(self):
        """Should identify best practices from top performers."""
        # Create sample comparison
        metrics_dict = {
            "GOOD": RegionPerformanceMetrics(
                region_id="GOOD",
                region_name="Good Region",
                total_transfers=100,
                completed_transfers=98,
                refused_transfers=2,
                completion_rate=0.98,
                mean_wait_time=15.0,
                median_wait_time=14.0,
                p95_wait_time=25.0,
                mean_transport_time=30.0,
                median_transport_time=28.0,
                mean_total_time=45.0,
                ambulance_utilization=0.75,
                hospital_utilization=0.70,
                mean_distance_miles=35.0,
                median_distance_miles=32.0,
            )
        }

        comparison = RegionalComparison(
            regions=metrics_dict, comparison_date=datetime.now().isoformat()
        )
        comparison.rank_by_metric("mean_wait_time")
        comparison.rank_by_metric("completion_rate", lower_is_better=False)

        # Create sample configs
        metadata = RegionMetadata(region_id="GOOD", name="Good Region", state="State")
        config = Config.from_dict(
            {
                "simulation": {},
                "demand": {},
                "operations": {},
                "routing": {},
                "dispatch": {"strategy": "load_balancing"},
                "resources": {"ambulances": [{}, {}, {}], "hospitals": [{}, {}]},
            }
        )
        region_config = RegionConfig(metadata=metadata, config=config)

        best_practices = identify_best_practices(comparison, {"GOOD": region_config})

        assert "wait_time_leaders" in best_practices
        assert "completion_rate_leaders" in best_practices
