"""
Weather integration for AirMedSim.

Provides NOAA weather data and impact modeling for:
- Air ambulance operational restrictions (icing, visibility, ceiling, wind)
- Ground ambulance travel time adjustments (precipitation, snow, ice)
"""

from .weather_conditions import WeatherConditions, WeatherImpact, PrecipitationType
from .noaa_client import NOAAWeatherClient

__all__ = [
    "WeatherConditions",
    "WeatherImpact",
    "PrecipitationType",
    "NOAAWeatherClient",
]
