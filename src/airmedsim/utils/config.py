"""
Configuration management for the simulation.

Loads and validates configuration from YAML files.
"""

import yaml
from pathlib import Path
from typing import Any, Dict
from dataclasses import dataclass


@dataclass
class SimulationConfig:
    """Simulation runtime parameters."""

    duration_hours: float
    warm_up_hours: float
    replications: int
    random_seed: int


@dataclass
class DemandConfig:
    """Patient arrival and demand parameters."""

    arrival_rate_per_hour: float
    priority_distribution: Dict[str, float]
    condition_distribution: Dict[str, float]


@dataclass
class OperationsConfig:
    """Operational parameters for transfer process."""

    scene_time_mean: float
    scene_time_std: float
    handoff_time_mean: float
    handoff_time_std: float
    dispatch_time_mean: float
    dispatch_time_std: float


@dataclass
class RoutingConfig:
    """Routing and distance calculation parameters."""

    method: str
    distance_multiplier: float = 1.3
    osrm_host: str = "http://localhost:5000"


class Config:
    """
    Main configuration class that loads and provides access to all config sections.
    """

    config_path: Path | None
    _raw_config: Dict[str, Any]

    def __init__(self, config_path: Path | str):
        """
        Load configuration from YAML file.

        Args:
            config_path: Path to YAML configuration file
        """
        self.config_path = Path(config_path)
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(self.config_path, "r") as f:
            self._raw_config: Dict[str, Any] = yaml.safe_load(f)

        self._validate_and_parse()

    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]):
        """
        Create Config from dictionary (for testing).

        Args:
            config_dict: Configuration dictionary

        Returns:
            Config object
        """
        config = cls.__new__(cls)
        config.config_path = None
        config._raw_config = config_dict
        config._validate_and_parse()
        return config

    def to_dict(self) -> Dict[str, Any]:
        """Return raw configuration dictionary."""
        return self._raw_config

    def _validate_and_parse(self):
        """Validate and parse configuration into typed objects."""
        # Simulation config
        sim_dict = self._raw_config.get("simulation", {})
        self.simulation = SimulationConfig(
            duration_hours=sim_dict.get("duration_hours", 24),
            warm_up_hours=sim_dict.get("warm_up_hours", 2),
            replications=sim_dict.get("replications", 1),
            random_seed=sim_dict.get("random_seed", 42),
        )

        # Demand config
        demand_dict = self._raw_config.get("demand", {})
        self.demand = DemandConfig(
            arrival_rate_per_hour=demand_dict.get("arrival_rate_per_hour", 1.0),
            priority_distribution=demand_dict.get("priority_distribution", {}),
            condition_distribution=demand_dict.get("condition_distribution", {}),
        )

        # Operations config
        ops_dict = self._raw_config.get("operations", {})
        self.operations = OperationsConfig(
            scene_time_mean=ops_dict.get("scene_time_mean", 15.0),
            scene_time_std=ops_dict.get("scene_time_std", 3.0),
            handoff_time_mean=ops_dict.get("handoff_time_mean", 10.0),
            handoff_time_std=ops_dict.get("handoff_time_std", 2.0),
            dispatch_time_mean=ops_dict.get("dispatch_time_mean", 5.0),
            dispatch_time_std=ops_dict.get("dispatch_time_std", 1.0),
        )

        # Routing config
        routing_dict = self._raw_config.get("routing", {})
        self.routing = RoutingConfig(
            method=routing_dict.get("method", "straight_line"),
            distance_multiplier=routing_dict.get("distance_multiplier", 1.3),
            osrm_host=routing_dict.get("osrm_host", "http://localhost:5000"),
        )

        # Store raw resources for simulation initialization
        # Support both nested (resources.ambulances) and root level (ambulances)
        resources = self._raw_config.get("resources", {})
        self.ambulances = resources.get("ambulances") or self._raw_config.get(
            "ambulances", []
        )
        self.hospitals = resources.get("hospitals") or self._raw_config.get(
            "hospitals", []
        )
        self.transfer_origins = self._raw_config.get("transfer_origins", [])

    def __repr__(self) -> str:
        return f"Config(duration={self.simulation.duration_hours}h, arrival_rate={self.demand.arrival_rate_per_hour}/h)"


def load_config(config_path: Path | str = "config/simulation_config.yaml") -> Config:
    """
    Load configuration from file.

    Args:
        config_path: Path to configuration file (default: config/simulation_config.yaml)

    Returns:
        Config object with parsed configuration
    """
    return Config(config_path)
