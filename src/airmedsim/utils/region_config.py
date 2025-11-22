"""
Region configuration management for multi-region simulations.

Enables simulation of different geographic regions with distinct characteristics,
hospital networks, demand patterns, and operational constraints.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from pathlib import Path
import yaml

from airmedsim.utils.config import Config


@dataclass
class RegionMetadata:
    """Metadata describing a geographic region."""

    region_id: str
    name: str
    state: str
    population: Optional[int] = None
    area_sq_miles: Optional[float] = None
    rural_percentage: Optional[float] = None
    description: str = ""
    timezone: str = "America/Denver"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "region_id": self.region_id,
            "name": self.name,
            "state": self.state,
            "population": self.population,
            "area_sq_miles": self.area_sq_miles,
            "rural_percentage": self.rural_percentage,
            "description": self.description,
            "timezone": self.timezone,
        }


@dataclass
class DemandProfile:
    """
    Region-specific demand characteristics.

    Captures patterns unique to a geographic area.
    """

    base_arrival_rate: float  # Base transfers per hour
    seasonal_variation: Dict[str, float] = field(
        default_factory=dict
    )  # {season: multiplier}
    time_of_day_multipliers: Dict[str, float] = field(
        default_factory=dict
    )  # {hour_range: multiplier}
    acuity_mix: Dict[str, float] = field(
        default_factory=dict
    )  # {critical/urgent/stable: proportion}
    condition_prevalence: Dict[str, float] = field(
        default_factory=dict
    )  # {condition: proportion}

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "base_arrival_rate": self.base_arrival_rate,
            "seasonal_variation": self.seasonal_variation,
            "time_of_day_multipliers": self.time_of_day_multipliers,
            "acuity_mix": self.acuity_mix,
            "condition_prevalence": self.condition_prevalence,
        }


@dataclass
class OperationalProfile:
    """
    Region-specific operational characteristics.

    Captures operational constraints and patterns unique to a region.
    """

    average_response_time: float  # Minutes
    average_transport_speed: float  # MPH
    weather_impact_factor: float = 1.0  # Multiplier for adverse weather
    terrain_difficulty: str = "flat"  # flat, hilly, mountainous
    road_network_quality: str = "good"  # poor, fair, good, excellent

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "average_response_time": self.average_response_time,
            "average_transport_speed": self.average_transport_speed,
            "weather_impact_factor": self.weather_impact_factor,
            "terrain_difficulty": self.terrain_difficulty,
            "road_network_quality": self.road_network_quality,
        }


@dataclass
class RegionConfig:
    """
    Complete configuration for a geographic region.

    Combines standard simulation config with region-specific characteristics.
    """

    metadata: RegionMetadata
    config: Config
    demand_profile: Optional[DemandProfile] = None
    operational_profile: Optional[OperationalProfile] = None

    @property
    def region_id(self) -> str:
        """Get region ID."""
        return self.metadata.region_id

    @property
    def name(self) -> str:
        """Get region name."""
        return self.metadata.name

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = {
            "metadata": self.metadata.to_dict(),
            "config": self.config.to_dict(),
        }

        if self.demand_profile:
            result["demand_profile"] = self.demand_profile.to_dict()

        if self.operational_profile:
            result["operational_profile"] = self.operational_profile.to_dict()

        return result


class RegionConfigLoader:
    """
    Utility for loading and managing region configurations.
    """

    @staticmethod
    def load_from_yaml(config_path: Path | str) -> RegionConfig:
        """
        Load region configuration from YAML file.

        Args:
            config_path: Path to region configuration YAML file

        Returns:
            RegionConfig object with all region-specific settings

        Example YAML structure:
            metadata:
              region_id: MT-01
              name: Montana Rural
              state: Montana
              population: 1000000
              area_sq_miles: 147000
              rural_percentage: 0.8

            demand_profile:
              base_arrival_rate: 5.0
              seasonal_variation:
                winter: 1.2
                spring: 1.0
                summer: 0.9
                fall: 1.0

            operational_profile:
              average_response_time: 45.0
              average_transport_speed: 45.0
              terrain_difficulty: mountainous

            # Standard simulation config follows...
            simulation:
              duration_hours: 168
              ...
        """
        config_path = Path(config_path)
        if not config_path.exists():
            raise FileNotFoundError(f"Region config not found: {config_path}")

        with open(config_path, "r") as f:
            raw_config = yaml.safe_load(f)

        # Parse metadata
        metadata_dict = raw_config.get("metadata", {})
        metadata = RegionMetadata(
            region_id=metadata_dict.get("region_id", "UNKNOWN"),
            name=metadata_dict.get("name", "Unknown Region"),
            state=metadata_dict.get("state", "Unknown"),
            population=metadata_dict.get("population"),
            area_sq_miles=metadata_dict.get("area_sq_miles"),
            rural_percentage=metadata_dict.get("rural_percentage"),
            description=metadata_dict.get("description", ""),
            timezone=metadata_dict.get("timezone", "America/Denver"),
        )

        # Load standard config
        config = Config.from_dict(raw_config)

        # Parse optional demand profile
        demand_profile = None
        if "demand_profile" in raw_config:
            dp_dict = raw_config["demand_profile"]
            demand_profile = DemandProfile(
                base_arrival_rate=dp_dict.get("base_arrival_rate", 1.0),
                seasonal_variation=dp_dict.get("seasonal_variation", {}),
                time_of_day_multipliers=dp_dict.get("time_of_day_multipliers", {}),
                acuity_mix=dp_dict.get("acuity_mix", {}),
                condition_prevalence=dp_dict.get("condition_prevalence", {}),
            )

        # Parse optional operational profile
        operational_profile = None
        if "operational_profile" in raw_config:
            op_dict = raw_config["operational_profile"]
            operational_profile = OperationalProfile(
                average_response_time=op_dict.get("average_response_time", 30.0),
                average_transport_speed=op_dict.get("average_transport_speed", 50.0),
                weather_impact_factor=op_dict.get("weather_impact_factor", 1.0),
                terrain_difficulty=op_dict.get("terrain_difficulty", "flat"),
                road_network_quality=op_dict.get("road_network_quality", "good"),
            )

        return RegionConfig(
            metadata=metadata,
            config=config,
            demand_profile=demand_profile,
            operational_profile=operational_profile,
        )

    @staticmethod
    def load_multiple(config_paths: List[Path | str]) -> Dict[str, RegionConfig]:
        """
        Load multiple region configurations.

        Args:
            config_paths: List of paths to region config files

        Returns:
            Dictionary mapping region_id to RegionConfig
        """
        regions = {}
        for path in config_paths:
            region_config = RegionConfigLoader.load_from_yaml(path)
            regions[region_config.region_id] = region_config
        return regions

    @staticmethod
    def save_to_yaml(region_config: RegionConfig, output_path: Path | str):
        """
        Save region configuration to YAML file.

        Args:
            region_config: RegionConfig to save
            output_path: Path for output file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            yaml.dump(region_config.to_dict(), f, default_flow_style=False, indent=2)


def compare_regions(regions: Dict[str, RegionConfig]) -> Dict[str, Dict[str, Any]]:
    """
    Compare characteristics across multiple regions.

    Args:
        regions: Dictionary of region_id to RegionConfig

    Returns:
        Dictionary with comparative statistics
    """
    comparison = {}

    for region_id, region in regions.items():
        comparison[region_id] = {
            "name": region.name,
            "state": region.metadata.state,
            "population": region.metadata.population,
            "area_sq_miles": region.metadata.area_sq_miles,
            "rural_percentage": region.metadata.rural_percentage,
            "arrival_rate": region.config.demand.arrival_rate_per_hour,
            "num_hospitals": len(region.config.hospitals),
            "num_ambulances": len(region.config.ambulances),
            "num_transfer_origins": len(region.config.transfer_origins),
        }

        if region.demand_profile:
            comparison[region_id][
                "base_arrival_rate"
            ] = region.demand_profile.base_arrival_rate

        if region.operational_profile:
            comparison[region_id][
                "avg_response_time"
            ] = region.operational_profile.average_response_time
            comparison[region_id][
                "avg_transport_speed"
            ] = region.operational_profile.average_transport_speed

    return comparison
