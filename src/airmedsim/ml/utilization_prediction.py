"""
Utilization prediction for ambulances and hospitals.

Predicts future resource utilization to enable proactive capacity management,
prevent bottlenecks, and optimize resource allocation.
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import numpy as np
import pandas as pd

from airmedsim.ml.demand_forecasting import DemandForecast

logger = logging.getLogger(__name__)


class ResourceType(Enum):
    """Resource types for utilization prediction."""

    AMBULANCE_GROUND = "ambulance_ground"
    AMBULANCE_AIR = "ambulance_air"
    HOSPITAL_BED = "hospital_bed"
    STAFF = "staff"


@dataclass
class UtilizationForecast:
    """Predicted resource utilization."""

    resource_type: ResourceType
    forecast_time: datetime
    horizon_hours: int

    # Predicted utilization (0.0 to 1.0 or higher if over-capacity)
    predicted_utilization: List[float]  # Hourly values
    predicted_busy_count: List[float]  # Number of resources in use
    total_capacity: int  # Total available resources

    # Capacity warnings
    overutilized_hours: List[int] = field(
        default_factory=list
    )  # Hours exceeding capacity
    bottleneck_probability: List[float] = field(
        default_factory=list
    )  # P(bottleneck) per hour

    def get_peak_utilization(self) -> float:
        """Get maximum predicted utilization."""
        return max(self.predicted_utilization)

    def get_peak_hour(self) -> int:
        """Get hour with highest utilization."""
        return int(np.argmax(self.predicted_utilization))

    def get_average_utilization(self) -> float:
        """Get average utilization over forecast period."""
        return float(np.mean(self.predicted_utilization))

    def is_capacity_exceeded(self, threshold: float = 1.0) -> bool:
        """Check if utilization exceeds threshold."""
        return any(u > threshold for u in self.predicted_utilization)

    def get_capacity_shortage_hours(self, threshold: float = 0.95) -> int:
        """Count hours with utilization above threshold."""
        return sum(1 for u in self.predicted_utilization if u > threshold)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "resource_type": self.resource_type.value,
            "forecast_time": self.forecast_time.isoformat(),
            "horizon_hours": self.horizon_hours,
            "total_capacity": self.total_capacity,
            "predicted_utilization": self.predicted_utilization,
            "predicted_busy_count": self.predicted_busy_count,
            "peak_utilization": self.get_peak_utilization(),
            "peak_hour": self.get_peak_hour(),
            "average_utilization": self.get_average_utilization(),
            "capacity_exceeded": self.is_capacity_exceeded(),
            "shortage_hours": self.get_capacity_shortage_hours(),
            "overutilized_hours": self.overutilized_hours,
        }


@dataclass
class HistoricalUtilization:
    """Historical resource utilization data."""

    resource_type: ResourceType
    timestamps: List[datetime]
    utilization_values: List[float]  # 0.0 to 1.0+
    busy_count: List[int]  # Number of resources in use
    total_capacity: int

    def to_dataframe(self) -> pd.DataFrame:
        """Convert to pandas DataFrame."""
        df = pd.DataFrame(
            {
                "timestamp": self.timestamps,
                "utilization": self.utilization_values,
                "busy": self.busy_count,
            }
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        return df

    def get_hourly_aggregation(self) -> pd.DataFrame:
        """Aggregate to hourly averages."""
        df = self.to_dataframe()
        hourly = df.resample("h").mean()
        return hourly


@dataclass
class UtilizationConfig:
    """Configuration for utilization prediction."""

    forecast_horizon_hours: int = 24
    historical_window_hours: int = 168  # 1 week

    # Service time estimates (minutes)
    avg_ambulance_service_time: float = 120.0  # 2 hours per transfer
    avg_hospital_stay_hours: float = 48.0  # 2 days average stay

    # Capacity thresholds
    warning_threshold: float = 0.85  # Warn at 85% utilization
    critical_threshold: float = 0.95  # Critical at 95%

    # Smoothing parameter for predictions
    smoothing_alpha: float = 0.3


class UtilizationPredictor:
    """Predictor for resource utilization."""

    def __init__(self, config: UtilizationConfig):
        """
        Initialize utilization predictor.

        Args:
            config: Configuration for prediction
        """
        self.config = config
        self.historical_data: Dict[ResourceType, HistoricalUtilization] = {}

    def add_historical_data(self, historical_util: HistoricalUtilization):
        """
        Add historical utilization data.

        Args:
            historical_util: Historical utilization for a resource type
        """
        self.historical_data[historical_util.resource_type] = historical_util
        logger.info(
            f"Added {len(historical_util.timestamps)} data points for "
            f"{historical_util.resource_type.value}"
        )

    def predict_from_demand(
        self,
        demand_forecast: DemandForecast,
        resource_type: ResourceType,
        total_capacity: int,
        avg_service_time_hours: Optional[float] = None,
    ) -> UtilizationForecast:
        """
        Predict utilization based on demand forecast.

        Args:
            demand_forecast: Forecasted transfer demand
            resource_type: Type of resource to predict
            total_capacity: Total number of resources available
            avg_service_time_hours: Average service time (hours)

        Returns:
            UtilizationForecast
        """
        if avg_service_time_hours is None:
            # Use defaults from config
            if resource_type == ResourceType.AMBULANCE_GROUND:
                avg_service_time_hours = self.config.avg_ambulance_service_time / 60.0
            elif resource_type == ResourceType.AMBULANCE_AIR:
                avg_service_time_hours = self.config.avg_ambulance_service_time / 60.0
            elif resource_type == ResourceType.HOSPITAL_BED:
                avg_service_time_hours = self.config.avg_hospital_stay_hours
            else:
                avg_service_time_hours = 2.0  # Default

        # Simple M/M/c queueing approximation
        # Utilization = λ * S / c
        # where λ = arrival rate, S = service time, c = capacity

        predicted_utilization = []
        predicted_busy = []
        overutilized_hours = []

        for hour, arrivals in enumerate(demand_forecast.predicted_arrivals):
            # Calculate utilization using queueing theory
            lambda_rate = arrivals  # arrivals per hour
            rho = (lambda_rate * avg_service_time_hours) / total_capacity

            # Adjust for queueing effects (higher utilization = more delays = higher effective utilization)
            if rho > 0.7:
                # Add congestion factor
                rho = rho * (1 + 0.1 * (rho - 0.7) / 0.3)

            predicted_utilization.append(float(rho))
            predicted_busy.append(float(min(rho * total_capacity, total_capacity)))

            if rho > 1.0:
                overutilized_hours.append(hour)

        # Calculate bottleneck probabilities using Erlang C formula approximation
        bottleneck_prob = []
        for util in predicted_utilization:
            if util >= 1.0:
                prob = 1.0  # Certain bottleneck
            elif util > 0.5:
                # Simplified probability model
                prob = (util - 0.5) / 0.5  # Linear increase from 50% to 100%
            else:
                prob = 0.0
            bottleneck_prob.append(prob)

        return UtilizationForecast(
            resource_type=resource_type,
            forecast_time=demand_forecast.forecast_time,
            horizon_hours=demand_forecast.horizon_hours,
            predicted_utilization=predicted_utilization,
            predicted_busy_count=predicted_busy,
            total_capacity=total_capacity,
            overutilized_hours=overutilized_hours,
            bottleneck_probability=bottleneck_prob,
        )

    def predict_from_historical(
        self, resource_type: ResourceType, forecast_time: Optional[datetime] = None
    ) -> Optional[UtilizationForecast]:
        """
        Predict utilization based on historical patterns.

        Args:
            resource_type: Type of resource to predict
            forecast_time: Time to forecast from (default: now)

        Returns:
            UtilizationForecast or None if no historical data
        """
        if resource_type not in self.historical_data:
            logger.warning(f"No historical data for {resource_type.value}")
            return None

        historical = self.historical_data[resource_type]

        if forecast_time is None:
            forecast_time = datetime.now()

        # Get hourly aggregated data
        hourly_data = historical.get_hourly_aggregation()

        # Use only recent history
        cutoff_time = forecast_time - timedelta(
            hours=self.config.historical_window_hours
        )
        recent_data = hourly_data[hourly_data.index >= cutoff_time]

        if len(recent_data) == 0:
            logger.warning("No recent historical data")
            return None

        # Apply exponential smoothing
        alpha = self.config.smoothing_alpha
        utilization_values = recent_data["utilization"].values
        busy_values = recent_data["busy"].values

        smoothed_util = [utilization_values[0]]
        smoothed_busy = [busy_values[0]]

        for i in range(1, len(utilization_values)):
            smoothed_util.append(
                alpha * utilization_values[i] + (1 - alpha) * smoothed_util[-1]
            )
            smoothed_busy.append(
                alpha * busy_values[i] + (1 - alpha) * smoothed_busy[-1]
            )

        # Use most recent smoothed value as forecast
        last_util = smoothed_util[-1]
        last_busy = smoothed_busy[-1]

        predicted_util = [last_util] * self.config.forecast_horizon_hours
        predicted_busy = [last_busy] * self.config.forecast_horizon_hours

        # Identify overutilized hours
        overutilized = [h for h, u in enumerate(predicted_util) if u > 1.0]

        # Calculate bottleneck probabilities
        bottleneck_prob = []
        for util in predicted_util:
            if util >= 1.0:
                prob = 1.0
            elif util > 0.5:
                prob = (util - 0.5) / 0.5
            else:
                prob = 0.0
            bottleneck_prob.append(prob)

        return UtilizationForecast(
            resource_type=resource_type,
            forecast_time=forecast_time,
            horizon_hours=self.config.forecast_horizon_hours,
            predicted_utilization=predicted_util,
            predicted_busy_count=predicted_busy,
            total_capacity=historical.total_capacity,
            overutilized_hours=overutilized,
            bottleneck_probability=bottleneck_prob,
        )

    def identify_capacity_gaps(
        self, forecasts: List[UtilizationForecast]
    ) -> Dict[str, Any]:
        """
        Identify capacity gaps across multiple resources.

        Args:
            forecasts: List of utilization forecasts

        Returns:
            Dictionary with capacity gap analysis
        """
        gaps: Dict[str, List[Any]] = {
            "critical_resources": [],
            "warning_resources": [],
            "recommendations": [],
        }

        for forecast in forecasts:
            peak_util = forecast.get_peak_utilization()
            avg_util = forecast.get_average_utilization()
            shortage_hours = forecast.get_capacity_shortage_hours(
                self.config.critical_threshold
            )

            if peak_util > self.config.critical_threshold:
                gaps["critical_resources"].append(
                    {
                        "resource": forecast.resource_type.value,
                        "peak_utilization": peak_util,
                        "current_capacity": forecast.total_capacity,
                        "shortage_hours": shortage_hours,
                    }
                )

                # Calculate needed capacity
                needed_capacity = int(
                    np.ceil(
                        peak_util
                        * forecast.total_capacity
                        / self.config.critical_threshold
                    )
                )
                additional_needed = needed_capacity - forecast.total_capacity

                gaps["recommendations"].append(
                    f"Add {additional_needed} {forecast.resource_type.value} units "
                    f"(peak utilization: {peak_util*100:.1f}%)"
                )

            elif peak_util > self.config.warning_threshold:
                gaps["warning_resources"].append(
                    {
                        "resource": forecast.resource_type.value,
                        "peak_utilization": peak_util,
                        "average_utilization": avg_util,
                    }
                )

        return gaps


def generate_synthetic_utilization(
    resource_type: ResourceType,
    total_capacity: int,
    num_days: int = 7,
    base_utilization: float = 0.65,
    random_seed: int = 42,
) -> HistoricalUtilization:
    """
    Generate synthetic utilization data for testing.

    Args:
        resource_type: Type of resource
        total_capacity: Total capacity
        num_days: Number of days to generate
        base_utilization: Base utilization rate
        random_seed: Random seed

    Returns:
        HistoricalUtilization
    """
    np.random.seed(random_seed)

    num_hours = num_days * 24
    start_time = datetime.now() - timedelta(hours=num_hours)

    timestamps = [start_time + timedelta(hours=h) for h in range(num_hours)]
    utilization_values = []
    busy_counts = []

    for h, ts in enumerate(timestamps):
        util = base_utilization

        # Time-of-day pattern
        hour_of_day = ts.hour
        if 8 <= hour_of_day < 20:  # Daytime higher
            util *= 1.2
        else:
            util *= 0.8

        # Add noise
        util += np.random.normal(0, 0.1)
        util = max(0.0, min(1.2, util))  # Clamp to [0, 1.2]

        busy = int(util * total_capacity)

        utilization_values.append(util)
        busy_counts.append(busy)

    return HistoricalUtilization(
        resource_type=resource_type,
        timestamps=timestamps,
        utilization_values=utilization_values,
        busy_count=busy_counts,
        total_capacity=total_capacity,
    )
