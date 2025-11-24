"""
NOAA Weather API client for fetching real-time weather data.

Uses the National Weather Service API (api.weather.gov) to retrieve
gridpoint forecasts for specific locations.
"""

import logging
from datetime import datetime, timezone
from typing import Any

import requests

from .weather_conditions import PrecipitationType, WeatherConditions

logger = logging.getLogger(__name__)


class NOAAWeatherClient:
    """
    Client for NOAA National Weather Service API.

    API Documentation: https://www.weather.gov/documentation/services-web-api
    Gridpoint FAQ: https://weather-gov.github.io/api/gridpoints
    """

    BASE_URL = "https://api.weather.gov"
    USER_AGENT = "AirMedSim/1.0 (https://github.com/chenders/AirMedSim)"

    def __init__(self, cache_duration_seconds: int = 1800):
        """
        Initialize NOAA weather client.

        Args:
            cache_duration_seconds: How long to cache weather data (default: 30 min)
        """
        self.cache_duration = cache_duration_seconds
        self._cache: dict[tuple[float, float], tuple[datetime, WeatherConditions]] = {}
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": self.USER_AGENT,
                "Accept": "application/geo+json",
            }
        )

    def get_weather(
        self, latitude: float, longitude: float, timestamp: datetime | None = None
    ) -> WeatherConditions | None:
        """
        Get current weather conditions for a location.

        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees
            timestamp: Time for forecast (default: now)

        Returns:
            WeatherConditions object or None if data unavailable

        Raises:
            requests.RequestException: If API request fails
        """
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)

        # Check cache
        cache_key = (round(latitude, 4), round(longitude, 4))
        if cache_key in self._cache:
            cached_time, cached_weather = self._cache[cache_key]
            age_seconds = (datetime.now(timezone.utc) - cached_time).total_seconds()
            if age_seconds < self.cache_duration:
                logger.debug(
                    f"Using cached weather for {latitude},{longitude} (age: {age_seconds:.0f}s)"
                )
                return cached_weather

        try:
            # Step 1: Get gridpoint metadata
            logger.info(f"Fetching weather for {latitude:.4f}, {longitude:.4f}")
            point_url = f"{self.BASE_URL}/points/{latitude:.4f},{longitude:.4f}"
            response = self.session.get(point_url, timeout=10)
            response.raise_for_status()
            point_data = response.json()

            # Extract grid coordinates
            properties = point_data.get("properties", {})
            forecast_grid_data_url = properties.get("forecastGridData")

            if not forecast_grid_data_url:
                logger.warning(f"No forecast grid data URL for {latitude},{longitude}")
                return None

            # Step 2: Get gridpoint forecast data
            response = self.session.get(forecast_grid_data_url, timeout=10)
            response.raise_for_status()
            grid_data = response.json()

            # Step 3: Parse weather conditions
            conditions = self._parse_grid_data(
                grid_data, latitude, longitude, timestamp
            )

            # Cache the result
            if conditions:
                self._cache[cache_key] = (datetime.now(timezone.utc), conditions)

            return conditions

        except requests.RequestException as e:
            logger.error(f"Error fetching weather data: {e}")
            raise
        except (KeyError, ValueError) as e:
            logger.error(f"Error parsing weather data: {e}")
            return None

    def _parse_grid_data(
        self,
        grid_data: dict[str, Any],
        latitude: float,
        longitude: float,
        timestamp: datetime,
    ) -> WeatherConditions | None:
        """
        Parse NOAA gridpoint data into WeatherConditions.

        Args:
            grid_data: JSON response from gridpoint forecast API
            latitude: Location latitude
            longitude: Location longitude
            timestamp: Forecast time

        Returns:
            WeatherConditions object or None
        """
        properties = grid_data.get("properties", {})

        # Extract values at the requested time (use first available if time not found)
        conditions = WeatherConditions(
            timestamp=timestamp,
            latitude=latitude,
            longitude=longitude,
        )

        # Temperature (convert from Celsius to Celsius - already in SI units)
        conditions.temperature = self._get_value_at_time(
            properties.get("temperature", {})
        )
        conditions.dewpoint = self._get_value_at_time(properties.get("dewpoint", {}))

        # Precipitation
        conditions.precipitation_probability = self._get_value_at_time(
            properties.get("probabilityOfPrecipitation", {})
        )
        conditions.precipitation_amount = self._get_value_at_time(
            properties.get("quantitativePrecipitation", {})
        )
        conditions.snowfall_amount = self._get_value_at_time(
            properties.get("snowfallAmount", {})
        )
        conditions.ice_accumulation = self._get_value_at_time(
            properties.get("iceAccumulation", {})
        )

        # Visibility and ceiling
        conditions.visibility = self._get_value_at_time(
            properties.get("visibility", {})
        )
        conditions.ceiling_height = self._get_value_at_time(
            properties.get("ceilingHeight", {})
        )
        conditions.sky_cover = self._get_value_at_time(properties.get("skyCover", {}))

        # Wind
        conditions.wind_speed = self._get_value_at_time(properties.get("windSpeed", {}))
        conditions.wind_gust = self._get_value_at_time(properties.get("windGust", {}))
        conditions.wind_direction = self._get_value_at_time(
            properties.get("windDirection", {})
        )

        # Infer precipitation type from weather parameters
        conditions.precipitation_type = self._infer_precipitation_type(conditions)

        logger.debug(
            f"Parsed weather: {conditions.temperature}°C, {conditions.precipitation_type.value}"
        )

        return conditions

    def _get_value_at_time(self, data_layer: dict[str, Any]) -> float | None:
        """
        Extract value from NOAA time-series data layer.

        NOAA data is structured as:
        {
            "values": [
                {"validTime": "2025-01-15T12:00:00+00:00/PT1H", "value": 5.0},
                ...
            ]
        }

        Args:
            data_layer: Data layer from gridpoint response

        Returns:
            First available value or None
        """
        values = data_layer.get("values", [])
        if not values:
            return None

        # Use first available forecast value (could enhance to find closest time)
        first_value = values[0].get("value")
        return float(first_value) if first_value is not None else None

    def _infer_precipitation_type(
        self, conditions: WeatherConditions
    ) -> PrecipitationType:
        """
        Infer precipitation type from temperature and weather data.

        Args:
            conditions: Weather conditions with temperature and precip data

        Returns:
            PrecipitationType enum value
        """
        # Check if there's any precipitation
        has_precip = False
        if (
            conditions.precipitation_probability
            and conditions.precipitation_probability > 30
        ):
            has_precip = True
        if conditions.precipitation_amount and conditions.precipitation_amount > 0:
            has_precip = True

        if not has_precip:
            return PrecipitationType.NONE

        # Check for snow
        if conditions.snowfall_amount and conditions.snowfall_amount > 0:
            return PrecipitationType.SNOW

        # Check for ice
        if conditions.ice_accumulation and conditions.ice_accumulation > 0:
            return PrecipitationType.FREEZING_RAIN

        # Use temperature to infer type
        if conditions.temperature is not None:
            if conditions.temperature < -2:
                return PrecipitationType.SNOW
            elif -2 <= conditions.temperature <= 0:
                return PrecipitationType.FREEZING_RAIN
            else:
                return PrecipitationType.RAIN

        # Default to rain if we have precipitation but can't determine type
        return PrecipitationType.RAIN if has_precip else PrecipitationType.NONE

    def get_current_weather(
        self, latitude: float, longitude: float
    ) -> WeatherConditions | None:
        """
        Get current weather conditions for a location (convenience method).

        This is an alias for get_weather() with timestamp=None (current time).

        Args:
            latitude: Latitude in decimal degrees
            longitude: Longitude in decimal degrees

        Returns:
            WeatherConditions object or None if data unavailable
        """
        return self.get_weather(latitude, longitude, timestamp=None)

    def clear_cache(self) -> None:
        """Clear the weather data cache."""
        self._cache.clear()
        logger.debug("Weather cache cleared")
