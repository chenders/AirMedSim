"""
Configuration management for the simulation.

Loads and validates configuration from YAML files.
"""

import yaml
from pathlib import Path
from typing import Any, Dict
from dataclasses import dataclass, field


@dataclass
class SimulationConfig:
    """Simulation runtime parameters."""

    duration_hours: float
    warm_up_hours: float
    replications: int
    random_seed: int


@dataclass
class FeaturesConfig:
    """Feature flags for optional simulation components."""

    # Weather integration (NOAA API)
    weather_enabled: bool = False

    # Air ambulance weather restrictions (icing, visibility, ceiling, wind)
    # When False, air ambulances can operate in any weather
    # When True, air ambulances are restricted by VFR weather minimums
    # Note: Ground travel time multipliers still apply when weather_enabled=True
    air_weather_restrictions_enabled: bool = False

    # OSRM routing for realistic road networks
    # When False, uses straight-line (haversine) distance with multiplier
    osrm_enabled: bool = False

    # Traffic-aware routing (time-of-day multipliers)
    traffic_enabled: bool = False

    # Crew scheduling constraints (shift limits, availability)
    # Note: Not yet fully implemented in simulation engine
    crew_scheduling_enabled: bool = False


@dataclass
class WeatherConfig:
    """Weather API configuration."""

    enabled: bool = False
    # Future: could add api_key, cache_duration, etc.


@dataclass
class DemandConfig:
    """Patient arrival and demand parameters."""

    arrival_rate_per_hour: float
    priority_distribution: Dict[str, float]
    condition_distribution: Dict[str, float]
    # Traffic multipliers by hour range (e.g., {"6-9": 1.3, "16-19": 1.4})
    time_of_day_multipliers: Dict[str, float] = field(default_factory=dict)


@dataclass
class AirOperationsConfig:
    """Air ambulance operational timing parameters (in minutes)."""

    # Helicopter timing
    helicopter_startup_mean: float = 2.5
    helicopter_startup_std: float = 0.5
    helicopter_takeoff_mean: float = 2.0
    helicopter_takeoff_std: float = 0.5
    helicopter_landing_mean: float = 2.0
    helicopter_landing_std: float = 0.5
    helicopter_shutdown_mean: float = 2.0
    helicopter_shutdown_std: float = 0.5
    helicopter_cruise_altitude_agl: float = 1500.0  # AGL in feet

    # Fixed-wing timing (longer ground ops due to runway requirements)
    fixed_wing_startup_mean: float = 7.0
    fixed_wing_startup_std: float = 2.0
    fixed_wing_takeoff_mean: float = 5.0
    fixed_wing_takeoff_std: float = 1.5
    fixed_wing_landing_mean: float = 7.0
    fixed_wing_landing_std: float = 2.0
    fixed_wing_shutdown_mean: float = 5.0
    fixed_wing_shutdown_std: float = 1.5
    fixed_wing_cruise_altitude_agl: float = 8000.0  # AGL in feet


@dataclass
class OperationsConfig:
    """Operational parameters for transfer process."""

    scene_time_mean: float
    scene_time_std: float
    handoff_time_mean: float
    handoff_time_std: float
    dispatch_time_mean: float
    dispatch_time_std: float
    # Hospital length of stay parameters (in hours)
    # After admission, patients are discharged after this randomized period
    # This allows bed turnover and more realistic capacity modeling
    length_of_stay_mean_hours: float = 72.0  # 3 days default
    length_of_stay_std_hours: float = 24.0  # 1 day std default


@dataclass
class RoutingConfig:
    """Routing and distance calculation parameters."""

    method: str  # "straight_line" or "osrm"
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
        # Features config (optional components)
        features_dict = self._raw_config.get("features", {})
        self.features = FeaturesConfig(
            weather_enabled=features_dict.get("weather_enabled", False),
            air_weather_restrictions_enabled=features_dict.get(
                "air_weather_restrictions_enabled", False
            ),
            osrm_enabled=features_dict.get("osrm_enabled", False),
            traffic_enabled=features_dict.get("traffic_enabled", False),
            crew_scheduling_enabled=features_dict.get("crew_scheduling_enabled", False),
        )

        # Weather config
        weather_dict = self._raw_config.get("weather", {})
        self.weather = WeatherConfig(
            enabled=weather_dict.get("enabled", False) or self.features.weather_enabled,
        )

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
            time_of_day_multipliers=(
                demand_dict.get("time_of_day_multipliers", {})
                if self.features.traffic_enabled
                else {}
            ),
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
            length_of_stay_mean_hours=ops_dict.get("length_of_stay_mean_hours", 72.0),
            length_of_stay_std_hours=ops_dict.get("length_of_stay_std_hours", 24.0),
        )

        # Air operations config (timing for aircraft operations)
        air_ops_dict = self._raw_config.get("air_operations", {})
        self.air_operations = AirOperationsConfig(
            # Helicopter timing
            helicopter_startup_mean=air_ops_dict.get("helicopter_startup_mean", 2.5),
            helicopter_startup_std=air_ops_dict.get("helicopter_startup_std", 0.5),
            helicopter_takeoff_mean=air_ops_dict.get("helicopter_takeoff_mean", 2.0),
            helicopter_takeoff_std=air_ops_dict.get("helicopter_takeoff_std", 0.5),
            helicopter_landing_mean=air_ops_dict.get("helicopter_landing_mean", 2.0),
            helicopter_landing_std=air_ops_dict.get("helicopter_landing_std", 0.5),
            helicopter_shutdown_mean=air_ops_dict.get("helicopter_shutdown_mean", 2.0),
            helicopter_shutdown_std=air_ops_dict.get("helicopter_shutdown_std", 0.5),
            helicopter_cruise_altitude_agl=air_ops_dict.get(
                "helicopter_cruise_altitude_agl", 1500.0
            ),
            # Fixed-wing timing
            fixed_wing_startup_mean=air_ops_dict.get("fixed_wing_startup_mean", 7.0),
            fixed_wing_startup_std=air_ops_dict.get("fixed_wing_startup_std", 2.0),
            fixed_wing_takeoff_mean=air_ops_dict.get("fixed_wing_takeoff_mean", 5.0),
            fixed_wing_takeoff_std=air_ops_dict.get("fixed_wing_takeoff_std", 1.5),
            fixed_wing_landing_mean=air_ops_dict.get("fixed_wing_landing_mean", 7.0),
            fixed_wing_landing_std=air_ops_dict.get("fixed_wing_landing_std", 2.0),
            fixed_wing_shutdown_mean=air_ops_dict.get("fixed_wing_shutdown_mean", 5.0),
            fixed_wing_shutdown_std=air_ops_dict.get("fixed_wing_shutdown_std", 1.5),
            fixed_wing_cruise_altitude_agl=air_ops_dict.get(
                "fixed_wing_cruise_altitude_agl", 8000.0
            ),
        )

        # Routing config - respect features.osrm_enabled
        routing_dict = self._raw_config.get("routing", {})
        routing_method = routing_dict.get("method", "straight_line")
        # Override to straight_line if OSRM is disabled in features
        if not self.features.osrm_enabled and routing_method == "osrm":
            routing_method = "straight_line"
        self.routing = RoutingConfig(
            method=routing_method,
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
