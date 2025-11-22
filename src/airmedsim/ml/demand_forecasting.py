"""
Demand forecasting for patient transfer requests.

Provides time-series forecasting capabilities using multiple approaches:
- ARIMA: Classical statistical time-series model
- Prophet: Facebook's robust forecasting tool
- LSTM: Deep learning approach for complex patterns

Enables proactive resource allocation and capacity planning.
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class ForecastMethod(Enum):
    """Forecasting method types."""

    ARIMA = "arima"
    PROPHET = "prophet"
    LSTM = "lstm"
    SIMPLE_MOVING_AVERAGE = "sma"
    EXPONENTIAL_SMOOTHING = "ets"


@dataclass
class ForecastConfig:
    """Configuration for demand forecasting."""

    method: ForecastMethod = ForecastMethod.SIMPLE_MOVING_AVERAGE
    forecast_horizon_hours: int = 24  # How far ahead to forecast
    historical_window_hours: int = 168  # How much history to use (1 week)
    confidence_level: float = 0.95  # Confidence interval level

    # Method-specific parameters
    arima_order: Tuple[int, int, int] = (1, 1, 1)  # (p, d, q)
    sma_window: int = 24  # Moving average window (hours)
    ets_alpha: float = 0.3  # Smoothing parameter

    # LSTM parameters (if using deep learning)
    lstm_layers: List[int] = field(default_factory=lambda: [50, 25])
    lstm_epochs: int = 50
    lstm_batch_size: int = 32


@dataclass
class DemandForecast:
    """Forecast results for transfer demand."""

    forecast_time: datetime
    horizon_hours: int
    method: ForecastMethod

    # Forecasted values (hourly)
    predicted_arrivals: List[float]  # Expected transfers per hour
    lower_bound: List[float]  # Lower confidence interval
    upper_bound: List[float]  # Upper confidence interval

    # Metadata
    mean_absolute_error: Optional[float] = None
    root_mean_squared_error: Optional[float] = None
    confidence_level: float = 0.95

    def get_total_forecast(self) -> float:
        """Get total forecasted demand over horizon."""
        return sum(self.predicted_arrivals)

    def get_peak_hour(self) -> int:
        """Get hour with highest forecasted demand."""
        return int(np.argmax(self.predicted_arrivals))

    def get_peak_demand(self) -> float:
        """Get maximum forecasted demand in any hour."""
        return max(self.predicted_arrivals)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "forecast_time": self.forecast_time.isoformat(),
            "horizon_hours": self.horizon_hours,
            "method": self.method.value,
            "predicted_arrivals": self.predicted_arrivals,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "total_forecast": self.get_total_forecast(),
            "peak_hour": self.get_peak_hour(),
            "peak_demand": self.get_peak_demand(),
            "mae": self.mean_absolute_error,
            "rmse": self.root_mean_squared_error,
        }


@dataclass
class HistoricalDemand:
    """Historical transfer request data for forecasting."""

    timestamps: List[datetime]
    arrival_counts: List[int]  # Transfers per time period
    acuity_distribution: Optional[Dict[str, List[float]]] = None  # By priority
    location_distribution: Optional[Dict[str, List[float]]] = None  # By origin

    def to_dataframe(self) -> pd.DataFrame:
        """Convert to pandas DataFrame for analysis."""
        df = pd.DataFrame(
            {"timestamp": self.timestamps, "arrivals": self.arrival_counts}
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df.set_index("timestamp", inplace=True)
        return df

    def get_hourly_aggregation(self) -> pd.DataFrame:
        """Aggregate to hourly counts."""
        df = self.to_dataframe()
        hourly = df.resample("h").sum()
        return hourly


class DemandForecaster:
    """Forecaster for patient transfer demand."""

    def __init__(self, config: ForecastConfig):
        """
        Initialize forecaster.

        Args:
            config: Forecasting configuration
        """
        self.config = config
        self.historical_data: Optional[HistoricalDemand] = None
        self.last_forecast: Optional[DemandForecast] = None

    def train(self, historical_data: HistoricalDemand):
        """
        Train forecasting model on historical data.

        Args:
            historical_data: Historical transfer request data
        """
        self.historical_data = historical_data

        logger.info(
            f"Training {self.config.method.value} model with "
            f"{len(historical_data.timestamps)} data points"
        )

        # Method-specific training would go here
        # For now, we'll implement simple moving average and exponential smoothing

    def forecast(
        self, forecast_time: Optional[datetime] = None
    ) -> Optional[DemandForecast]:
        """
        Generate demand forecast.

        Args:
            forecast_time: Time to forecast from (default: now)

        Returns:
            DemandForecast with predictions and confidence intervals
        """
        if self.historical_data is None:
            logger.warning("No historical data available for forecasting")
            return None

        if forecast_time is None:
            forecast_time = datetime.now()

        logger.info(
            f"Generating {self.config.forecast_horizon_hours}h forecast "
            f"using {self.config.method.value}"
        )

        # Get hourly aggregated data
        hourly_data = self.historical_data.get_hourly_aggregation()

        # Use only recent history
        cutoff_time = forecast_time - timedelta(
            hours=self.config.historical_window_hours
        )
        recent_data = hourly_data[hourly_data.index >= cutoff_time]

        if len(recent_data) == 0:
            logger.warning("No recent historical data available")
            return None

        # Generate forecast based on method
        if self.config.method == ForecastMethod.SIMPLE_MOVING_AVERAGE:
            forecast = self._forecast_sma(recent_data, forecast_time)
        elif self.config.method == ForecastMethod.EXPONENTIAL_SMOOTHING:
            forecast = self._forecast_ets(recent_data, forecast_time)
        else:
            logger.warning(f"Method {self.config.method.value} not yet implemented")
            # Fallback to simple average
            forecast = self._forecast_sma(recent_data, forecast_time)

        self.last_forecast = forecast
        return forecast

    def _forecast_sma(
        self, historical_df: pd.DataFrame, forecast_time: datetime
    ) -> DemandForecast:
        """
        Simple moving average forecast.

        Args:
            historical_df: Historical hourly data
            forecast_time: Time to forecast from

        Returns:
            DemandForecast
        """
        # Calculate moving average
        window = min(self.config.sma_window, len(historical_df))
        ma = historical_df["arrivals"].rolling(window=window).mean()

        # Use most recent MA value as forecast for all future hours
        last_ma = ma.iloc[-1] if not ma.empty else 0.0

        # Generate flat forecast (simple approach)
        predicted = [last_ma] * self.config.forecast_horizon_hours

        # Calculate confidence intervals based on historical variance
        std = historical_df["arrivals"].std()
        z_score = 1.96 if self.config.confidence_level == 0.95 else 2.576  # 99%

        lower_bound = [
            max(0, last_ma - z_score * std)
        ] * self.config.forecast_horizon_hours
        upper_bound = [last_ma + z_score * std] * self.config.forecast_horizon_hours

        # Calculate error metrics on recent data
        predictions = [last_ma] * len(historical_df)
        actuals = historical_df["arrivals"].values
        mae = np.mean(np.abs(actuals - predictions))
        rmse = np.sqrt(np.mean((actuals - predictions) ** 2))

        return DemandForecast(
            forecast_time=forecast_time,
            horizon_hours=self.config.forecast_horizon_hours,
            method=ForecastMethod.SIMPLE_MOVING_AVERAGE,
            predicted_arrivals=predicted,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            mean_absolute_error=mae,
            root_mean_squared_error=rmse,
            confidence_level=self.config.confidence_level,
        )

    def _forecast_ets(
        self, historical_df: pd.DataFrame, forecast_time: datetime
    ) -> DemandForecast:
        """
        Exponential smoothing forecast.

        Args:
            historical_df: Historical hourly data
            forecast_time: Time to forecast from

        Returns:
            DemandForecast
        """
        alpha = self.config.ets_alpha
        arrivals = historical_df["arrivals"].values

        # Calculate exponentially smoothed values
        smoothed = [arrivals[0]]
        for i in range(1, len(arrivals)):
            smoothed.append(alpha * arrivals[i] + (1 - alpha) * smoothed[-1])

        # Use most recent smoothed value as forecast
        last_smoothed = smoothed[-1]
        predicted = [last_smoothed] * self.config.forecast_horizon_hours

        # Calculate confidence intervals
        residuals = arrivals - np.array(smoothed)
        std = np.std(residuals)
        z_score = 1.96 if self.config.confidence_level == 0.95 else 2.576

        lower_bound = [
            max(0, last_smoothed - z_score * std)
        ] * self.config.forecast_horizon_hours
        upper_bound = [
            last_smoothed + z_score * std
        ] * self.config.forecast_horizon_hours

        # Calculate error metrics
        mae = np.mean(np.abs(residuals))
        rmse = np.sqrt(np.mean(residuals**2))

        return DemandForecast(
            forecast_time=forecast_time,
            horizon_hours=self.config.forecast_horizon_hours,
            method=ForecastMethod.EXPONENTIAL_SMOOTHING,
            predicted_arrivals=predicted,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            mean_absolute_error=mae,
            root_mean_squared_error=rmse,
            confidence_level=self.config.confidence_level,
        )

    def evaluate_accuracy(
        self, actual_data: HistoricalDemand, forecast: DemandForecast
    ) -> Dict[str, float]:
        """
        Evaluate forecast accuracy against actual data.

        Args:
            actual_data: Actual observed data
            forecast: Previously generated forecast

        Returns:
            Dictionary of accuracy metrics
        """
        # Get actual hourly data
        actual_df = actual_data.get_hourly_aggregation()

        # Align forecast period with actuals
        forecast_start = forecast.forecast_time
        forecast_end = forecast_start + timedelta(hours=forecast.horizon_hours)

        actual_period = actual_df[
            (actual_df.index >= forecast_start) & (actual_df.index < forecast_end)
        ]

        if len(actual_period) == 0:
            logger.warning("No actual data in forecast period")
            return {}

        # Calculate metrics
        actual_values = actual_period["arrivals"].values
        predicted_values = forecast.predicted_arrivals[: len(actual_values)]

        mae = float(np.mean(np.abs(actual_values - predicted_values)))
        rmse = float(np.sqrt(np.mean((actual_values - predicted_values) ** 2)))
        mape = float(
            np.mean(
                np.abs((actual_values - predicted_values) / (actual_values + 1e-10))
            )
            * 100
        )

        return {"mae": mae, "rmse": rmse, "mape": mape, "samples": len(actual_values)}


def generate_synthetic_demand(
    num_days: int = 7,
    base_rate: float = 3.0,
    time_of_day_pattern: bool = True,
    day_of_week_pattern: bool = True,
    random_seed: int = 42,
) -> HistoricalDemand:
    """
    Generate synthetic demand data for testing.

    Args:
        num_days: Number of days to generate
        base_rate: Base arrival rate (transfers per hour)
        time_of_day_pattern: Include time-of-day variation
        day_of_week_pattern: Include day-of-week variation
        random_seed: Random seed for reproducibility

    Returns:
        HistoricalDemand with synthetic data
    """
    np.random.seed(random_seed)

    num_hours = num_days * 24
    start_time = datetime.now() - timedelta(hours=num_hours)

    timestamps = [start_time + timedelta(hours=h) for h in range(num_hours)]
    arrivals = []

    for h, ts in enumerate(timestamps):
        rate = base_rate

        # Time-of-day pattern (higher during day, lower at night)
        if time_of_day_pattern:
            hour_of_day = ts.hour
            if 6 <= hour_of_day < 18:  # Daytime
                rate *= 1.3
            else:  # Nighttime
                rate *= 0.7

        # Day-of-week pattern (higher on weekdays)
        if day_of_week_pattern:
            day_of_week = ts.weekday()
            if day_of_week < 5:  # Monday-Friday
                rate *= 1.1
            else:  # Weekend
                rate *= 0.9

        # Add random noise
        count = int(np.random.poisson(rate))
        arrivals.append(count)

    return HistoricalDemand(timestamps=timestamps, arrival_counts=arrivals)
