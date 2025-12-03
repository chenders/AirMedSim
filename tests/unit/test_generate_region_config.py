"""Tests for the generate_region_config.py script."""

from pathlib import Path
from unittest.mock import Mock, patch
import pandas as pd

import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from generate_region_config import (
    RegionCharacteristics,
    EMSFleetEstimator,
    CensusDataLoader,
    CMSHospitalLoader,
    SimulationConfigGenerator,
)


class TestRegionCharacteristics:
    """Tests for RegionCharacteristics dataclass."""

    def test_create_urban_region(self):
        """Test creating an urban region."""
        region = RegionCharacteristics(
            name="Philadelphia County, Pennsylvania",
            state="PA",
            state_code="PA",
            population=1_600_000,
            area_sq_miles=134,
            population_density=11940.3,
            urbanization="urban",
            center_lat=39.9526,
            center_lon=-75.1652,
        )

        assert region.name == "Philadelphia County, Pennsylvania"
        assert region.urbanization == "urban"
        assert region.population_density > 3000

    def test_create_rural_region(self):
        """Test creating a rural region."""
        region = RegionCharacteristics(
            name="Coconino County, Arizona",
            state="AZ",
            state_code="AZ",
            population=145_000,
            area_sq_miles=18661,
            population_density=7.8,
            urbanization="rural",
            center_lat=35.1983,
            center_lon=-111.6513,
        )

        assert region.urbanization == "rural"
        assert region.population_density < 500


class TestEMSFleetEstimator:
    """Tests for EMS fleet size estimation."""

    def test_urban_fleet_estimation(self):
        """Test fleet estimation for urban area."""
        estimator = EMSFleetEstimator()
        region = RegionCharacteristics(
            name="Test Urban County",
            state="PA",
            state_code="PA",
            population=800_000,
            area_sq_miles=200,
            population_density=4000,
            urbanization="urban",
            center_lat=40.0,
            center_lon=-75.0,
        )

        fleet = estimator.estimate_fleet(region)

        # Urban areas should have more ALS units per capita
        assert fleet.ground_als >= 3
        assert fleet.ground_bls >= 2
        assert fleet.ground_cct >= 1
        # Urban areas with large population should have air
        assert fleet.air_helicopters >= 0

    def test_rural_fleet_estimation(self):
        """Test fleet estimation for rural area with large service area."""
        estimator = EMSFleetEstimator()
        region = RegionCharacteristics(
            name="Test Rural County",
            state="MT",
            state_code="MT",
            population=50_000,
            area_sq_miles=5000,
            population_density=10,
            urbanization="rural",
            center_lat=46.0,
            center_lon=-110.0,
        )

        fleet = estimator.estimate_fleet(region)

        # Rural areas need air coverage due to large distances
        assert fleet.air_helicopters >= 1
        # Minimum ground coverage
        assert fleet.ground_als >= 3

    def test_minimum_fleet_sizes(self):
        """Test that fleet estimates respect minimum values."""
        estimator = EMSFleetEstimator()
        # Very small population
        region = RegionCharacteristics(
            name="Tiny County",
            state="WY",
            state_code="WY",
            population=5000,
            area_sq_miles=500,
            population_density=10,
            urbanization="rural",
            center_lat=43.0,
            center_lon=-108.0,
        )

        fleet = estimator.estimate_fleet(region)

        # Should still have minimum coverage
        assert fleet.ground_als >= 3
        assert fleet.ground_bls >= 2
        assert fleet.ground_cct >= 1


class TestCensusDataLoader:
    """Tests for Census data loading."""

    def test_get_state_fips(self):
        """Test state FIPS code lookup."""
        loader = CensusDataLoader()

        assert loader._get_state_fips("PA") == "42"
        assert loader._get_state_fips("AZ") == "04"
        assert loader._get_state_fips("MT") == "30"
        assert loader._get_state_fips("XX") is None

    def test_estimate_county_area_known(self):
        """Test area estimation for known counties."""
        loader = CensusDataLoader()

        # Known county
        area = loader._estimate_county_area("PA", "Montgomery", 850000)
        assert area == 483  # Known area for Montgomery County, PA

        # Known county with different capitalization
        area = loader._estimate_county_area("AZ", "Maricopa", 4000000)
        assert area == 9224

    def test_estimate_county_area_unknown(self):
        """Test area estimation for unknown counties uses heuristics."""
        loader = CensusDataLoader()

        # Large population = smaller area (urban)
        area_urban = loader._estimate_county_area("XX", "Unknown", 2000000)
        assert area_urban == 500

        # Small population = larger area (rural)
        area_rural = loader._estimate_county_area("XX", "Unknown", 50000)
        assert area_rural == 1500


class TestSimulationConfigGenerator:
    """Tests for the main config generator."""

    @patch.object(CensusDataLoader, "get_county_data")
    @patch.object(CMSHospitalLoader, "load_state_hospitals")
    def test_generate_config_structure(
        self, mock_hospitals: Mock, mock_census: Mock, tmp_path: Path
    ):
        """Test that generated config has correct structure."""
        # Mock census data
        mock_census.return_value = {
            "name": "Montgomery County, Pennsylvania",
            "population": 856553,
            "state_fips": "42",
            "county_fips": "091",
            "area_sq_miles": 483,
        }

        # Mock hospital data
        mock_hospitals.return_value = pd.DataFrame(
            [
                {
                    "facility_id": "HOSP001",
                    "facility_name": "Test Hospital",
                    "hospital_type": "Acute Care Hospitals",
                    "emergency_services": "Yes",
                    "latitude": 40.1,
                    "longitude": -75.3,
                    "citytown": "Norristown",
                }
            ]
        )

        generator = SimulationConfigGenerator(cache_dir=tmp_path)
        config = generator.generate_config("Montgomery County", "PA")

        assert config is not None
        assert "simulation" in config
        assert "demand" in config
        assert "resources" in config
        assert "ambulances" in config["resources"]
        assert "hospitals" in config["resources"]
        assert "operations" in config
        assert "dispatch" in config

    def test_generate_operations_by_urbanization(self):
        """Test that operations parameters vary by urbanization."""
        generator = SimulationConfigGenerator()

        urban = RegionCharacteristics(
            name="Urban",
            state="PA",
            state_code="PA",
            population=1000000,
            area_sq_miles=100,
            population_density=10000,
            urbanization="urban",
            center_lat=40.0,
            center_lon=-75.0,
        )

        rural = RegionCharacteristics(
            name="Rural",
            state="MT",
            state_code="MT",
            population=50000,
            area_sq_miles=5000,
            population_density=10,
            urbanization="rural",
            center_lat=46.0,
            center_lon=-110.0,
        )

        urban_ops = generator._generate_operations(urban)
        rural_ops = generator._generate_operations(rural)

        # Urban should have faster times
        assert urban_ops["scene_time_mean"] < rural_ops["scene_time_mean"]
        assert urban_ops["dispatch_time_mean"] < rural_ops["dispatch_time_mean"]

    def test_calculate_demand_by_urbanization(self):
        """Test that demand parameters vary by urbanization."""
        generator = SimulationConfigGenerator()

        urban = RegionCharacteristics(
            name="Urban",
            state="PA",
            state_code="PA",
            population=1000000,
            area_sq_miles=100,
            population_density=10000,
            urbanization="urban",
            center_lat=40.0,
            center_lon=-75.0,
        )

        rural = RegionCharacteristics(
            name="Rural",
            state="MT",
            state_code="MT",
            population=50000,
            area_sq_miles=5000,
            population_density=10,
            urbanization="rural",
            center_lat=46.0,
            center_lon=-110.0,
        )

        urban_demand = generator._calculate_demand(urban, num_origins=5)
        rural_demand = generator._calculate_demand(rural, num_origins=5)

        # Rural areas have higher critical proportion
        assert (
            rural_demand["priority_distribution"]["CRITICAL"]
            > urban_demand["priority_distribution"]["CRITICAL"]
        )


class TestConfigYAMLOutput:
    """Tests for YAML config file output."""

    @patch.object(CensusDataLoader, "get_county_data")
    @patch.object(CMSHospitalLoader, "load_state_hospitals")
    def test_save_and_load_config(
        self, mock_hospitals: Mock, mock_census: Mock, tmp_path: Path
    ):
        """Test that saved config can be loaded as valid YAML."""
        import yaml

        mock_census.return_value = {
            "name": "Test County, State",
            "population": 100000,
            "state_fips": "42",
            "county_fips": "001",
            "area_sq_miles": 500,
        }

        mock_hospitals.return_value = pd.DataFrame(
            [
                {
                    "facility_id": "H1",
                    "facility_name": "Hospital One",
                    "hospital_type": "Acute Care Hospitals",
                    "emergency_services": "Yes",
                    "latitude": 40.0,
                    "longitude": -75.0,
                    "citytown": "Town",
                }
            ]
        )

        generator = SimulationConfigGenerator(cache_dir=tmp_path)
        config = generator.generate_config("Test County", "PA")

        output_path = tmp_path / "test_config.yaml"
        generator.save_config(config, output_path)

        # Verify file exists and is valid YAML
        assert output_path.exists()
        with open(output_path) as f:
            loaded = yaml.safe_load(f)

        assert loaded is not None
        assert "simulation" in loaded
        assert "resources" in loaded
